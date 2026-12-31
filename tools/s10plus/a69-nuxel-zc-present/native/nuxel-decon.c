/* SPDX-License-Identifier: MIT
 * Native Samsung Exynos9820 output for pinned wlroots 0.19.3.
 * Composition -> wlroots persistent udmabuf swapchain -> DPP -> panel.
 * No CPU pixel access, screencopy, export/reimport, or GBM device spoofing.
 * A completed commit releases ONLY the previous front buffer. The current
 * front remains locked until the next successful replacement or black commit.
 */
#define _GNU_SOURCE
#include <assert.h>
#include <errno.h>
#include <dirent.h>
#include <fcntl.h>
#include <glob.h>
#include <inttypes.h>
#include <poll.h>
#include <stddef.h>
#include <sys/socket.h>
#include <sys/un.h>
#include <stdlib.h>
#include <stdio.h>
#include <string.h>
#include <time.h>
#include <unistd.h>
#include <linux/fb.h>
#include <sys/stat.h>
#include <drm_fourcc.h>
#include <wlr/backend/interface.h>
#include <wlr/backend/nuxel_decon.h>
#include <wlr/interfaces/wlr_output.h>
#include <wlr/types/wlr_buffer.h>
#include <wlr/render/dmabuf.h>
#include <wlr/render/drm_format_set.h>
#include <wlr/util/log.h>
#include <wlr/util/addon.h>
#include "types/wlr_output.h"
#include "nuxel/decon-uapi.h"
#include "nuxel/present-fence.h"
#include "nuxel/nuxel-display-owner.h"

#define CONTROL_FIFO "/run/nuxel-wl-fb.cmd"
#define PANEL_W 1440
#define PANEL_H 3040
#define DEADLINE_MS 250
/* Bounded wake retries before hard failure (PERF18S). */
#define WAKEMAX_RETRIES 5
#define BRIGHTNESS "/sys/class/backlight/panel/brightness"
#define MAX_BRIGHTNESS "/sys/class/backlight/panel/max_brightness"
#define BL_POWER "/sys/class/backlight/panel/bl_power"
/* Command-mode DSI DECON must not runtime-suspend while we own scanout. The
 * vendor kernel puts this device under runtime PM autosuspend; when it
 * suspends, IS_DECON_OFF_STATE() becomes true and every S3CFB_WIN_CONFIG is
 * silently skipped with a synthetic immediately-signalled fence (the false
 * 611 "completions" that prove nothing). Holding power/control=on keeps the
 * controller active so the HWC scanout path actually configures DPP windows.
 * The panel PM domain is held identically so DPU/DSIM stay powered. */
#define DECON_PM_CONTROL "/sys/devices/platform/19030000.decon_f/power/control"
#define PANEL_PM_CONTROL "/sys/devices/platform/panel@0/power/control"
struct tracked_buffer {
    struct wl_list link;
    struct wl_listener destroy;
    struct wlr_buffer *buffer;
};
struct decon_backend {
    struct wlr_backend base;
    struct wlr_output output;
    struct wl_event_loop *loop;
    struct wl_listener loop_destroy;
    struct wl_event_source *control_event;
    int control;
    char control_line[256];
    size_t control_used;
    bool control_overflow, power_requested, requested_power;
    struct wl_event_source *retire_event, *release_event, *deadline, *kick, *stats, *completion_idle;
    struct wlr_drm_format_set formats;
    struct wlr_buffer *front, *pending, *authorized;
    struct wl_list tracked;
    int fb, owner, retire, release, producer, brightness;
    uint32_t commit_seq;
    uint64_t generation, pending_generation, wake, pending_wake;
    /* First content buffer per backend instance. A fence cannot identify
     * the surface or prove that lockscreen input is ready. */
    int64_t first_submit_ms, first_retire_ms;
    bool boot_pending, boot_transfer;
    int64_t boot_acquire_ms, boot_lock_ms;
    uint64_t submitted, completed, buffers_seen, reuse, timeouts, failures;
    uint64_t acquire_fences, synchronous_producers;
    /* Bounded rolling presentation pacing (section 14). Timestamps of the last
     * N completed presentations, plus the most recent inter-frame gap, so the
     * stats emitter can report real cadence rather than only counters. */
    int64_t present_ts[512]; /* >= 5 seconds at the panel's 60 Hz ceiling */
    unsigned present_head, present_count;
    int64_t last_present_ms, max_gap_ms;
    unsigned skipped;
    bool recover_needed;
    bool active, black_pending, black_needed, powered, panel_on, wake_pending, failed, started;
    /* powered is logical output intent. panel_on means WIN_CONFIG remains
     * usable until the black frame retires and FBIOBLANK powers down.
     * Never clear panel_on just because an OFF request was received. Wake
     * completion additionally requires a retired, current-generation
     * authorized buffer and successful panel attribute writes. */
    bool controller_on, panel_blanked;      /* actual hardware state */
    int wake_retries, panel_attr_errno;      /* bounded nonblocking recovery */
};
static const struct wlr_output_impl output_impl;
static const struct wlr_backend_impl backend_impl;
static struct decon_backend *from_output(struct wlr_output *out) {
    assert(wlr_output_is_nuxel_decon(out));
    struct decon_backend *b = wl_container_of(out, b, output);
    return b;
}
bool wlr_output_is_nuxel_decon(struct wlr_output *out) {
    return out && out->impl == &output_impl;
}
/* Returns 0 on success, or the negative errno of the failed operation.
 * Handles failed open and short/interrupted write and preserves the actual
 * error so callers can make real wake-completion decisions. */
static int panel_attribute_write(const char *path, int value) {
    int fd = open(path, O_WRONLY | O_CLOEXEC);
    if (fd < 0) {
        int e = -errno;
        wlr_log_errno(WLR_ERROR, "DECON panel attribute open %s", path);
        return e;
    }
    char buf[24];
    int n = snprintf(buf, sizeof buf, "%d\n", value);
    if (n <= 0 || n >= (int)sizeof buf) { close(fd); return -EINVAL; }
    /* A sysfs store is one transaction: never submit a short-write suffix
     * as a second attribute value. Retry only an interrupted transaction. */
    ssize_t written;
    do { written = write(fd, buf, (size_t)n); } while (written < 0 && errno == EINTR);
    int error = written < 0 ? -errno : written != n ? -EIO : 0;
    if (error) {
        close(fd);
        return error;
    }
    close(fd);
    return 0;
}
static void sysfs_write(const char *path, const char *value) {
    int fd = open(path, O_WRONLY | O_CLOEXEC);
    if (fd >= 0) {
        size_t n = strlen(value);
        if (write(fd, value, n) != (ssize_t)n)
            wlr_log_errno(WLR_ERROR, "DECON sysfs write %s", path);
        close(fd);
    } else wlr_log_errno(WLR_DEBUG, "DECON sysfs open %s", path);
}
static int brightness_write(int value) { return panel_attribute_write(BRIGHTNESS, value); }
static void decon_pm_hold(void) {
    sysfs_write(DECON_PM_CONTROL, "on");
    sysfs_write(PANEL_PM_CONTROL, "on");
}
/* WIN_CONFIG owns the command-mode trigger and DPP programming. Unblank
 * exits OFF; never pan the legacy framebuffer while native output owns it. */
static bool decon_assert_on(struct decon_backend *b, const char *why) {
    decon_pm_hold();
    if (ioctl(b->fb, FBIOBLANK, FB_BLANK_UNBLANK) < 0) {
        int error = errno;
        b->panel_attr_errno = -error;
        wlr_log_errno(WLR_ERROR, "DECON unblank (%s)", why);
        errno = error;
        return false;
    }
    return true;
}
static void close_fd(int *fd) { if (*fd >= 0) close(*fd); *fd = -1; }
/* Fence ownership follows the buffer, never the renderer's last submission.
 * One prepared pass produces one acquire fence. A rejected commit retains it
 * until the next render or destruction; a submitted ioctl borrows it only. */
struct producer_sync {
    struct wlr_addon addon;
    int fd;
    bool prepared, ready;
};
static void producer_destroy(struct wlr_addon *addon) {
    struct producer_sync *p = wl_container_of(addon, p, addon);
    close_fd(&p->fd);
    wlr_addon_finish(addon);
    free(p);
}
static const struct wlr_addon_interface producer_impl = {
    .name = "nuxel-decon-producer", .destroy = producer_destroy,
};
static struct producer_sync *producer_get(struct wlr_buffer *buffer) {
    struct wlr_addon *addon = wlr_addon_find(&buffer->addons, NULL, &producer_impl);
    if (!addon) return NULL;
    struct producer_sync *p = wl_container_of(addon, p, addon);
    return p;
}
bool wlr_nuxel_decon_prepare_buffer(struct wlr_output *out, struct wlr_buffer *buffer) {
    if (!wlr_output_is_nuxel_decon(out) || !buffer) return false;
    struct decon_backend *b = from_output(out);
    if (b->failed || b->active || buffer == b->front) return false;
    struct producer_sync *p = producer_get(buffer);
    if (!p) {
        p = calloc(1, sizeof *p);
        if (!p) return false;
        p->fd = -1;
        wlr_addon_init(&p->addon, &buffer->addons, NULL, &producer_impl);
    }
    close_fd(&p->fd);
    p->prepared = true;
    p->ready = false;
    return true;
}
bool wlr_nuxel_decon_buffer_prepared(struct wlr_buffer *buffer) {
    struct producer_sync *p = producer_get(buffer);
    return p && p->prepared && !p->ready;
}
void wlr_nuxel_decon_buffer_ready(struct wlr_buffer *buffer, int fd) {
    struct producer_sync *p = producer_get(buffer);
    assert(p && p->prepared && !p->ready);
    p->fd = fd;
    p->ready = true;
}
static int64_t monotonic_ms(void) {
    struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t);
    return (int64_t)t.tv_sec * 1000 + t.tv_nsec / 1000000;
}

/* Record one completed presentation timestamp and maintain the rolling gap. */
static void pace_record(struct decon_backend *b, int64_t now_ms) {
    if (b->last_present_ms > 0 && now_ms >= b->last_present_ms) {
        int64_t gap = now_ms - b->last_present_ms;
        if (gap > b->max_gap_ms) b->max_gap_ms = gap;
    }
    b->last_present_ms = now_ms;
    b->present_ts[b->present_head] = now_ms;
    const unsigned capacity = sizeof b->present_ts / sizeof b->present_ts[0];
    b->present_head = (b->present_head + 1) % capacity;
    if (b->present_count < capacity) b->present_count++;
}

static int cmp_i64(const void *a, const void *b) {
    int64_t x = *(const int64_t *)a, y = *(const int64_t *)b;
    return (x > y) - (x < y);
}

/* Compute rolling cadence over the active ring window (now_ms .. now_ms-win).
 * Returns frame-time p50/p95/p99 in milliseconds via the out params and the
 * number of completed presentations inside the half-open window (start, now].
 * Percentiles describe adjacent completion intervals, which may include idle.
 * A workload harness must delimit active scrolling; do not infer it from FPS. */
static unsigned pace_measure(struct decon_backend *b, int64_t now_ms,
        unsigned win_ms, int64_t *p50_ms, int64_t *p95_ms, int64_t *p99_ms) {
    int64_t gaps[sizeof b->present_ts / sizeof b->present_ts[0]];
    const unsigned capacity = sizeof b->present_ts / sizeof b->present_ts[0];
    unsigned n = 0, frames = 0;
    int64_t prev = -1;
    /* Iterate the ring in chronological order. */
    for (unsigned i = 0; i < b->present_count; i++) {
        unsigned idx = (b->present_head + capacity - b->present_count + i) % capacity;
        int64_t ts = b->present_ts[idx];
        if (ts <= now_ms - (int64_t)win_ms || ts > now_ms) continue;
        frames++;
        if (prev >= 0) gaps[n++] = ts - prev;
        prev = ts;
    }
    if (n == 0) { *p50_ms = *p95_ms = *p99_ms = 0; return frames; }
    qsort(gaps, n, sizeof(gaps[0]), cmp_i64);
    *p50_ms = gaps[n/2];
    *p95_ms = gaps[(unsigned)(n * 0.95)];
    *p99_ms = gaps[(unsigned)(n * 0.99)];
    return frames;
}
/* The boot player owns PAN_DISPLAY until an explicit stop request. */
static bool boot_stop_marker(const char *path) {
    int fd = open(path, O_WRONLY | O_CREAT | O_EXCL | O_CLOEXEC | O_NOFOLLOW, 0600);
    if (fd < 0) {
        struct stat st;
        return errno == EEXIST && lstat(path, &st) == 0 && S_ISREG(st.st_mode);
    }
    const char message[] = "NATIVE_DECON_HANDOFF_REQUESTED\n";
    bool ok = write(fd, message, sizeof message - 1) == sizeof message - 1;
    int saved = errno;
    close(fd);
    if (!ok) { errno = saved; return false; }
    return true;
}

/* Linux comm is truncated at 15 bytes. Do not rely on stale PID files;
 * include the executable basename (which can end in " (deleted)" after
 * switch_root). No process is signalled by this scan. */
static bool boot_painter_name(const char *name) {
    static const char *names[] = {
        "nuxel-anim-player", "nuxel-anim-play", "nuxel-anim", "nuxel-fb-phone"
    };
    for (size_t i = 0; i < sizeof names / sizeof names[0]; i++) {
        size_t n = strlen(names[i]);
        if (!strncmp(name, names[i], n) &&
                (!name[n] || !strcmp(name+n, " (deleted)"))) return true;
    }
    return false;
}

/* Inspect live proc entries and fd device identities, not path spelling.
 * An unknown owner is a refusal, not permission to kill that process.
 * Return -1 on a failed scan, 0 when quiescent, 1 when busy. */
static int boot_panel_busy(const char *proc_root, const struct stat *panel) {
    char pattern[512];
    glob_t entries = {0};
    if (snprintf(pattern, sizeof pattern, "%s/[0-9]*/comm", proc_root) >= (int)sizeof pattern)
        return -1;
    int rc = glob(pattern, 0, NULL, &entries);
    if (rc != 0) { globfree(&entries); return -1; }
    int busy = 0;
    for (size_t i = 0; i < entries.gl_pathc && !busy; i++) {
        const char *comm_path = entries.gl_pathv[i];
        char name[256] = {0}, exe[512], fd_pattern[512];
        FILE *f = fopen(comm_path, "re");
        if (f) {
            if (fgets(name, sizeof name, f)) name[strcspn(name, "\n")] = 0;
            fclose(f);
        } else if (errno != ENOENT && errno != ESRCH) { busy = -1; break; }
        size_t base = strlen(comm_path) - strlen("comm");
        if (base + sizeof "fd/[0-9]*" >= sizeof fd_pattern) { busy = -1; break; }
        snprintf(fd_pattern, sizeof fd_pattern, "%.*sexe", (int)base, comm_path);
        ssize_t n = readlink(fd_pattern, exe, sizeof exe - 1);
        int exe_errno = errno;
        bool painter = boot_painter_name(name);
        if (n > 0) {
            exe[n] = 0;
            const char *slash = strrchr(exe, '/');
            painter = painter || boot_painter_name(slash ? slash+1 : exe);
        }
        /* Zombies may retain comm but have no executable or open fds. */
        if (painter && n > 0) { busy = 1; break; }
        if (painter && exe_errno != ENOENT && exe_errno != ESRCH) { busy = -1; break; }
        snprintf(fd_pattern, sizeof fd_pattern, "%.*sfd", (int)base, comm_path);
        DIR *fds = opendir(fd_pattern);
        if (!fds) {
            if (errno != ENOENT && errno != ESRCH && errno != ENOTDIR) busy = -1;
            continue;
        }
        while (!busy) {
            errno = 0;
            struct dirent *entry = readdir(fds);
            if (!entry) {
                if (errno) busy = -1;
                break;
            }
            if (entry->d_name[0] == '.') continue;
            struct stat st;
            if (fstatat(dirfd(fds), entry->d_name, &st, 0) == 0) {
                if (S_ISCHR(st.st_mode) && st.st_rdev == panel->st_rdev) busy = 1;
            } else if (errno != ENOENT && errno != ESRCH && errno != ENOTDIR) {
                busy = -1;
            }
        }
        closedir(fds);
    }
    globfree(&entries);
    return busy;
}

/* No PID-file trust or signals. For an fd transfer the socket queue owns
 * the file while the player exits, so it cannot appear in our own fd scan. */
static bool boot_panel_stop_painters(const struct stat *panel) {
    if (!boot_stop_marker("/var/lib/nuxel/anim-stop") ||
            !boot_stop_marker("/var/lib/nuxel/fb-hold-stop")) {
        wlr_log_errno(WLR_ERROR, "DECON boot painter stop request");
        return false;
    }
    int64_t until = monotonic_ms() + 4000;
    unsigned quiet = 0;
    do {
        int busy = boot_panel_busy("/proc", panel);
        if (busy < 0) {
            wlr_log(WLR_ERROR, "DECON boot handoff: cannot inspect framebuffer owners");
            return false;
        }
        /* Require consecutive quiet scans to cover process exit/fd teardown. */
        if (!busy) {
            if (++quiet == 2) {
                wlr_log(WLR_INFO, "DECON boot handoff: early painters stopped, fb0 quiescent");
                return true;
            }
            continue;
        } else quiet = 0;
        struct timespec delay = { .tv_nsec = 50000000 };
        nanosleep(&delay, NULL);
    } while (monotonic_ms() < until);
    wlr_log(WLR_ERROR, "DECON boot handoff refused: framebuffer still busy");
    errno = EBUSY;
    return false;
}

static int boot_panel_listener(void) {
    const struct sockaddr_un addr = {.sun_family=AF_UNIX, .sun_path="\0nuxel.decon.boot.v1"};
    int fd = socket(AF_UNIX, SOCK_SEQPACKET | SOCK_CLOEXEC | SOCK_NONBLOCK, 0);
    if (fd < 0) return -1;
    if (bind(fd, (const struct sockaddr *)&addr,
            offsetof(struct sockaddr_un, sun_path) + sizeof("\0nuxel.decon.boot.v1") - 1) ||
            listen(fd, 1)) close_fd(&fd);
    return fd;
}

static int boot_panel_receive(int peer, const struct stat *panel) {
    struct ucred cred;
    socklen_t len = sizeof cred;
    if (getsockopt(peer, SOL_SOCKET, SO_PEERCRED, &cred, &len) ||
            len != sizeof cred || cred.uid != 0 || cred.pid <= 1) return -1;
    char tag;
    struct iovec vec = { &tag, 1 };
    union { struct cmsghdr align; char data[CMSG_SPACE(sizeof(int))]; } control = {0};
    struct msghdr msg = { .msg_iov=&vec, .msg_iovlen=1,
        .msg_control=control.data, .msg_controllen=sizeof control.data };
    ssize_t n = recvmsg(peer, &msg, MSG_CMSG_CLOEXEC | MSG_DONTWAIT);
    if (n < 0) return -1;
    int fd = -1;
    unsigned count = 0;
    for (struct cmsghdr *c = CMSG_FIRSTHDR(&msg); c; c = CMSG_NXTHDR(&msg, c)) {
        if (c->cmsg_level != SOL_SOCKET || c->cmsg_type != SCM_RIGHTS) continue;
        size_t bytes = c->cmsg_len - CMSG_LEN(0);
        for (size_t i = 0; i < bytes / sizeof(int); i++) {
            int got = ((int *)CMSG_DATA(c))[i];
            if (count++) close(got); else fd = got;
        }
    }
    struct stat st;
    if (n != 1 || tag != 'F' || count != 1 || (msg.msg_flags & (MSG_TRUNC | MSG_CTRUNC)) ||
            fstat(fd, &st) || !S_ISCHR(st.st_mode) || st.st_rdev != panel->st_rdev ||
            (fcntl(fd, F_GETFL) & O_ACCMODE) != O_RDWR) close_fd(&fd);
    return fd;
}

static bool boot_panel_handoff(struct decon_backend *b) {
    struct stat panel;
    if (stat("/dev/fb0", &panel) < 0 || !S_ISCHR(panel.st_mode)) return false;
    int listener = -1;
    if (b->boot_transfer) {
        listener = boot_panel_listener();
        if (listener < 0) return false;
        /* Wait on the transfer itself. No sleep in the normal handoff. */
        struct pollfd event = { .fd=listener, .events=POLLIN };
        if (!boot_stop_marker("/var/lib/nuxel/anim-stop") ||
                poll(&event, 1, 500) != 1 || !(event.revents & POLLIN)) {
            close(listener);
            return false;
        }
    }
    if (!boot_panel_stop_painters(&panel)) {
        close_fd(&listener);
        return false;
    }
    if (listener >= 0) {
        int peer = accept4(listener, NULL, NULL, SOCK_CLOEXEC);
        close(listener);
        if (peer < 0) return false;
        b->fb = boot_panel_receive(peer, &panel);
        close(peer);
    } else {
        b->fb = open("/dev/fb0", O_RDWR | O_CLOEXEC);
    }
    struct fb_var_screeninfo v;
    if (b->fb < 0 || ioctl(b->fb, FBIOGET_VSCREENINFO, &v) < 0 ||
            v.xres != PANEL_W || v.yres != PANEL_H) return false;
    if (b->boot_transfer) {
        /* Same file description, panel and last frame. Do not blank or pan. */
        decon_pm_hold();
    } else {
        brightness_write(0);
        if (!decon_assert_on(b, "initial acquisition")) return false;
    }
    b->panel_on = b->controller_on = true;
    b->boot_acquire_ms = monotonic_ms();
    return true;
}

static int stats(void *data) {
    struct decon_backend *b = data;
    FILE *f = fopen("/run/nuxel-zc-present.json.tmp", "we");
    if (f) {
        int64_t now_ms = monotonic_ms();
        /* Actual presentation cadence over the active window. Rolling 1s and
         * 5s completed-presentation FPS plus frame-time p50/p95/p99 in
         * milliseconds, and the largest inter-frame gap since the last reset
         * (never fabricate idle frames to inflate the count). */
        int64_t p50_5, p95_5, p99_5;
        unsigned n1 = pace_measure(b, now_ms, 1000, &p50_5, &p95_5, &p99_5);
        unsigned n5 = pace_measure(b, now_ms, 5000, &p50_5, &p95_5, &p99_5);
        fprintf(f, "{\"pid\":%d,\"backend\":\"native-decon\",\"monotonic_ms\":%"PRId64
            ",\"first_submit_ms\":%"PRId64",\"first_retire_ms\":%"PRId64
            ",\"boot_acquire_ms\":%"PRId64",\"boot_lock_ms\":%"PRId64",\"boot_fd_transfer\":%s"
            ",\"buffers_seen\":%"PRIu64",\"reuse\":%"PRIu64",\"submitted\":%"PRIu64
            ",\"completed\":%"PRIu64",\"display_owned\":%d,\"fence_timeouts\":%"PRIu64
            ",\"failed_commits\":%"PRIu64",\"lock_generation\":%"PRIu64",\"wake_generation\":%"PRIu64
            ",\"acquire_fences\":%"PRIu64",\"synchronous_producers\":%"PRIu64
            ",\"fps_1s\":%u,\"fps_5s\":%u,\"ft_ms_p50_5s\":%"PRId64",\"ft_ms_p95_5s\":%"PRId64",\"ft_ms_p99_5s\":%"PRId64
            ",\"max_gap_ms\":%"PRId64
            ",\"display_on\":%s,\"secure_authorized\":%s,\"wake_pending\":%s,\"fatal\":%s}\n",
            getpid(), now_ms, b->first_submit_ms, b->first_retire_ms,
            b->boot_acquire_ms, b->boot_lock_ms, b->boot_transfer && b->boot_acquire_ms ? "true":"false",
            b->buffers_seen, b->reuse, b->submitted, b->completed,
            !!b->front + !!b->pending, b->timeouts, b->failures, b->generation, b->wake,
            b->acquire_fences, b->synchronous_producers,
            n1, n5 / 5, p50_5, p95_5, p99_5,
            b->max_gap_ms,
            b->powered && !b->wake_pending && !b->failed?"true":"false", b->generation && !b->boot_pending && !b->failed?"true":"false",
            b->wake_pending?"true":"false", b->failed?"true":"false");
        fclose(f); rename("/run/nuxel-zc-present.json.tmp", "/run/nuxel-zc-present.json");
    }
    wl_event_source_timer_update(b->stats, 1000);
    return 0;
}
static void fence_events_clear(struct decon_backend *b) {
    if (b->completion_idle) wl_event_source_remove(b->completion_idle);
    b->completion_idle = NULL;
    if (b->retire_event) wl_event_source_remove(b->retire_event);
    if (b->release_event) wl_event_source_remove(b->release_event);
    b->retire_event = b->release_event = NULL;
    wl_event_source_timer_update(b->deadline, 0);
    close_fd(&b->retire); close_fd(&b->release);
    close_fd(&b->producer);
}
static void fail(struct decon_backend *b, const char *why) {
    wlr_log(WLR_ERROR, "DECON stopped: %s", why);
    b->failed = true; b->failures++; brightness_write(0);
    fence_events_clear(b);
    /* Do not unlock either buffer: uncertain hardware ownership is quarantined
     * until backend teardown. Kernel DMA-BUF references survive process exit. */
    stats(b);
}
static bool layout(struct wlr_buffer *buffer, struct wlr_dmabuf_attributes *a) {
    if (!wlr_buffer_get_dmabuf(buffer, a) || a->n_planes != 1 ||
            a->modifier != DRM_FORMAT_MOD_LINEAR || a->offset[0] != 0 ||
            a->stride[0] % 4 || a->stride[0] / 4 > 65535 || a->stride[0] < (uint32_t)a->width * 4 ||
            a->width < 16 || a->height < 16 || a->width > PANEL_W || a->height > PANEL_H)
        return false;
    return a->format == DRM_FORMAT_XRGB8888 || a->format == DRM_FORMAT_ARGB8888 ||
        a->format == DRM_FORMAT_XBGR8888 || a->format == DRM_FORMAT_ABGR8888;
}
static void buffer_gone(struct wl_listener *listener, void *data) {
    (void)data;
    struct tracked_buffer *t = wl_container_of(listener, t, destroy);
    wl_list_remove(&t->destroy.link); wl_list_remove(&t->link); free(t);
}
static bool track(struct decon_backend *b, struct wlr_buffer *buffer) {
    struct tracked_buffer *t;
    wl_list_for_each(t, &b->tracked, link) {
        if (t->buffer == buffer) { b->reuse++; return true; }
    }
    t = calloc(1, sizeof *t); if (!t) return false;
    t->buffer = buffer; t->destroy.notify = buffer_gone;
    wl_signal_add(&buffer->events.destroy, &t->destroy);
    wl_list_insert(&b->tracked, &t->link); b->buffers_seen++;
    return true;
}
static int check_fences(int fd, uint32_t mask, void *data);
static bool finish_wake(struct decon_backend *b);
static void schedule_wake_retry(struct decon_backend *b);
static void check_fences_idle(void *data) {
    struct decon_backend *b = data;
    b->completion_idle = NULL;
    check_fences(b->retire, 0, b);
}
static bool submit(struct decon_backend *b, struct wlr_buffer *buffer, uint32_t seq) {
    if (b->active || b->failed) return false;
    struct wlr_dmabuf_attributes a;
    if (buffer && !layout(buffer, &a)) return false;
    struct producer_sync *producer = buffer ? producer_get(buffer) : NULL;
    if (producer && (!producer->prepared || !producer->ready)) return false;
    if (b->fb < 0 && b->boot_pending) {
        if (!buffer || !producer || !b->generation || !b->powered ||
                (b->power_requested && !b->requested_power)) return false;
        if (!boot_panel_handoff(b)) {
            fail(b, "boot panel transfer refused");
            return false;
        }
    }
    struct decon_win_config_data wd = { .retire_fence = -1, .fd_odma = -1 };
    for (int i = 0; i <= MAX_DECON_WIN; i++) {
        wd.config[i].acq_fence = wd.config[i].rel_fence = -1;
        for (int p = 0; p < 3; p++) wd.config[i].fd_idma[p] = -1;
    }
    struct decon_win_config *c = &wd.config[0];
    c->dst = (struct decon_frame){ .w=PANEL_W, .h=PANEL_H, .f_w=PANEL_W, .f_h=PANEL_H };
    if (buffer) {
        if (!track(b, buffer)) return false;
        c->state = DECON_WIN_STATE_BUFFER; c->fd_idma[0] = a.fd[0];
        c->plane_alpha = 255; c->blending = DECON_BLENDING_NONE;
        /* The logical output is 720x1520 and the panel is 1440x3040, so the
         * DPP must scale 2x. DPU20 DPP aliases do NOT follow address order:
         * IDMA_VGRFS(=IDMA_VGF1=5)->ch1->dpp1 which is the SCALE-capable VGF
         * pipeline (kernel dpp_drv rejects scaling on non-VGF DPPs). Use
         * IDMA_VGF1 for the 720->1440 upscale. */
        c->idma_type = IDMA_VGF1;
        /* WIN_CONFIG UAPI names bytes, while DRM names little-endian words.
         * decon_prepare_win_config calls dpu_translate_fmt_to_dpp: BGRX ->
         * XRGB and RGBX -> XBGR before dma_dpp_reg_set_format. fbdev pan
         * bypasses that translation, so its ABGR setting is not a UAPI model.
         * Select opaque X variants: the fully composed output must not expose
         * a lower hardware window through client alpha. */
        switch (a.format) {
        case DRM_FORMAT_XRGB8888:
        case DRM_FORMAT_ARGB8888: c->format = DECON_PIXEL_FORMAT_BGRX_8888; break;
        case DRM_FORMAT_XBGR8888:
        case DRM_FORMAT_ABGR8888: c->format = DECON_PIXEL_FORMAT_RGBX_8888; break;
        default: return false;
        }
        /* DPP parameters the known-good presenter sets and the kernel's VGF
         * pipeline needs for a GPU RGB source: no rotation, GPU composition source and HDR off. DPP bypasses YUV conversion
         * for RGB formats (dma_dpp_reg_set_format sets is_yuv=0). */
        c->dpp_parm.rot = DPP_ROT_NORMAL;
        c->dpp_parm.eq_mode = CSC_STANDARD_SHIFT;
        c->dpp_parm.comp_src = DPP_COMP_SRC_GPU;
        c->dpp_parm.hdr_std = DPP_HDR_OFF;
        /* DPU20 idma_reg_set_coordinates writes f_w to IDMA_SRC_SIZE,
         * independently of the logical crop in IDMA_IMG_SIZE. RGB pitch is
         * full width times four bytes; there is no separate RGB pitch field. */
        c->src = (struct decon_frame){ .w=a.width, .h=a.height,
            .f_w=a.stride[0]/4, .f_h=a.height };
        b->pending = wlr_buffer_lock(buffer);
        if (producer) c->acq_fence = producer->fd;
    } else { c->state = DECON_WIN_STATE_COLOR; c->color = 0; }
    int rc = ioctl(b->fb, S3CFB_WIN_CONFIG, &wd);
    int submit_errno = errno;
    if (rc == 0 && buffer && wd.extra.remained_frames != 0) {
        if (producer && producer->fd >= 0) b->acquire_fences++;
        else b->synchronous_producers++;
    }
    /* WIN_CONFIG imports its own fence reference before returning. */
    if (producer) {
        /* Retain our reference until completion so producer errors cannot be
         * hidden by the vendor kernel's successful retire fence on skip. */
        b->producer = producer->fd;
        producer->fd = -1;
        producer->prepared = producer->ready = false;
    }
    b->retire = wd.retire_fence; b->release = buffer?c->rel_fence:-1;
    /* 0032 returns EHOSTDOWN before allocating/queuing anything. Older
     * kernels return a synthetic fence with remained_frames=0. COLOR updates
     * also go through the queue and increment remaining_frame. Only these
     * proven nonqueued paths permit releasing the new lock. Other failures
     * quarantine both buffers because hardware ownership is uncertain. */
    if ((rc < 0 && submit_errno == EHOSTDOWN) ||
            (rc == 0 && wd.extra.remained_frames == 0)) {
        fence_events_clear(b);
        if (b->pending) wlr_buffer_unlock(b->pending);
        b->pending = NULL;
        b->authorized = NULL;
        b->black_pending = false;
        b->pending_generation = b->pending_wake = 0;
        b->commit_seq = 0;
        b->recover_needed = true;
        if (b->skipped < 6) b->skipped++;
        /* Bounded backoff (up to 256 ms), no fabricated presentation. Damage
         * remains with the compositor after this rejected output commit. */
        wl_event_source_timer_update(b->kick, 4 << b->skipped);
        return false;
    }
    if (rc < 0 || b->retire < 0) {
        fail(b, "submission failed or missing retire fence"); return false;
    }
    b->skipped = 0; b->recover_needed = false;
    b->active = true; b->black_pending = !buffer; b->commit_seq = seq;
    b->pending_generation = b->generation; b->pending_wake = b->wake;
    b->retire_event = wl_event_loop_add_fd(b->loop, b->retire, WL_EVENT_READABLE, check_fences, b);
    if (b->release >= 0)
        b->release_event = wl_event_loop_add_fd(b->loop, b->release, WL_EVENT_READABLE, check_fences, b);
    if (!b->retire_event || (b->release >= 0 && !b->release_event)) {
        fail(b, "fence event allocation"); return false;
    }
    wl_event_source_timer_update(b->deadline, DEADLINE_MS);
    if (buffer) {
        if (!b->submitted) b->first_submit_ms = monotonic_ms();
        b->submitted++;
    }
    /* wlroots applies commit_seq/frame_pending and emits its commit event
     * AFTER impl->commit returns. Even an already-ready fence must complete
     * from the event loop, never inside this transaction. The idle probe also
     * handles vendor fences which report ready without readable poll state. */
    b->completion_idle = wl_event_loop_add_idle(b->loop, check_fences_idle, b);
    if (!b->completion_idle) { fail(b, "completion event allocation"); return false; }
    wlr_log(WLR_DEBUG, "DECON submit seq=%u at=%"PRId64" queued=%u buffer=%p",
        seq, monotonic_ms(), wd.extra.remained_frames, (void *)buffer);
    return true;
}
static void publish_power(struct decon_backend *b) {
    const char *paths[] = {"/var/lib/nuxel/display", "/run/nuxel-wl-fb.state"};
    for (size_t i=0; i<2; i++) {
        char tmp[128]; snprintf(tmp, sizeof tmp, "%s.native-tmp", paths[i]);
        FILE *f = fopen(tmp, "we");
        if (!f) continue;
        fprintf(f, "DISPLAY_%s\ndisplay=%s\nowner=native-decon\nwake_pending=%d\n",
            b->powered && !b->wake_pending && !b->failed ? "ON" : "OFF",
            b->powered && !b->wake_pending && !b->failed ? "on" : "off", b->wake_pending);
        fclose(f); rename(tmp, paths[i]);
    }
}
static void control_command(struct decon_backend *b, const char *line) {
    if (!strcmp(line, "repaint")) {
        wlr_output_update_needs_frame(&b->output);
        return;
    }
    bool on;
    if (!strcmp(line, "screen-off")) on = false;
    else if (!strcmp(line, "screen-on")) on = true;
    else if (!strcmp(line, "screen-toggle"))
        on = !(b->power_requested ? b->requested_power : b->powered);
    else return;
    b->power_requested = true; b->requested_power = on;
    wl_event_source_timer_update(b->kick, 1);
}
static int control_read(int fd, uint32_t mask, void *data) {
    (void)mask;
    struct decon_backend *b = data;
    char bytes[1024]; ssize_t n;
    for (int batch=0; batch<16 && (n=read(fd, bytes, sizeof bytes))>0; batch++) {
        for (ssize_t i=0; i<n; i++) {
            if (bytes[i]=='\n') {
                if (!b->control_overflow) {
                    b->control_line[b->control_used]=0;
                    control_command(b, b->control_line);
                }
                b->control_used=0; b->control_overflow=false;
            } else if (b->control_used+1<sizeof b->control_line && !b->control_overflow)
                b->control_line[b->control_used++]=bytes[i];
            else b->control_overflow=true;
        }
    }
    return 0;
}
static int kick(void *data) {
    struct decon_backend *b = data;
    if (b->failed || b->active) return 0;
    if (b->power_requested) {
        /* Drive the backend power state directly from the validated FIFO
         * command. The previous wlr_output_send_request_state round-trip
         * desynchronised out->enabled from b->powered: a screen-off commit did
         * not clear out->enabled, so the screen-on commit was treated as a
         * no-op and wake deadlocked with b->powered stuck false (PERF18K
         * power-button wake defect). set_power() runs FBIOBLANK and the native
         * black/wake transaction directly, then we align out->enabled. */
        if (b->powered != b->requested_power) {
            wlr_nuxel_decon_set_power(&b->output, b->requested_power);
            if (b->failed || b->powered != b->requested_power)
                return 0; /* keep pending request and its bounded retry timer */
        }
        b->output.enabled = b->powered;
        b->power_requested=false;
        if (!b->powered) b->wake_retries = 0;
        wl_event_source_timer_update(b->kick, 1);
        if (b->active) return 0;
    }
    if (b->recover_needed && b->panel_on) {
        if (!decon_assert_on(b, "nonqueued retry")) {
            wl_event_source_timer_update(b->kick, 256);
            return 0;
        }
        b->recover_needed = false;
        b->controller_on = true;
    }
    /* A previously interrupted wake: retry the hardware panel operations now
     * that no fence is outstanding, without busy-waiting. */
    if (b->powered && b->wake_pending && b->panel_on && !b->black_needed &&
            !b->black_pending && b->front &&
            b->generation && b->pending_generation == b->generation &&
            b->pending_wake == b->wake) {
        if (!b->active) {
            if (finish_wake(b)) {
                publish_power(b);
                wl_event_source_timer_update(b->kick, 1);
            }
        } else {
            wl_event_source_timer_update(b->kick, 32);
        }
        return 0;
    }
    if (b->black_needed && b->panel_on) submit(b, NULL, 0);
    else if (b->powered && b->output.enabled) wlr_output_send_frame(&b->output);
    return 0;
}
/* Genuine panel wake completion (PERF18S).
 *
 * Returns true only when every required hardware operation has truly
 * succeeded: the panel is unblanked (BL_POWER -> FB_BLANK_UNBLANK) and the
 * brightness is restored. On any failure the actual errno is preserved in
 * b->panel_attr_errno, wake_pending stays set, and a bounded nonblocking
 * retry is scheduled via the kick timer. A stale security/wake generation,
 * a new screen-off request, or a repeated permanent failure makes this decline
 * rather than ever declaring a failed wake as complete. */
static bool finish_wake(struct decon_backend *b) {
    if (!b->powered || b->failed || !b->panel_on ||
            b->black_pending || !b->front ||
            (b->power_requested && !b->requested_power)) return false;
    /* A new screen-off or security generation invalidates this wake work. */
    if (b->wake_pending == false) return false;
    if (!b->generation || b->pending_generation != b->generation ||
            b->pending_wake != b->wake || b->black_needed) {
        return false;
    }
    int r = panel_attribute_write(BL_POWER, FB_BLANK_UNBLANK);
    if (r < 0) {
        b->panel_attr_errno = r;
        wlr_log(WLR_ERROR, "DECON wake unblank failed (%d); retry %u",
            r, b->wake_retries);
        schedule_wake_retry(b);
        return false;
    }
    /* Only restore brightness once the panel is genuinely unblanked. */
    r = brightness_write(b->brightness);
    if (r < 0) {
        b->panel_attr_errno = r;
        wlr_log(WLR_ERROR, "DECON wake brightness restore failed (%d); retry %u",
            r, b->wake_retries);
        schedule_wake_retry(b);
        return false;
    }
    /* Fully completed physical wake. */
    b->controller_on = true;
    b->panel_on = true;
    b->panel_blanked = false;
    b->wake_pending = false;
    if (b->boot_pending) {
        b->boot_lock_ms = monotonic_ms();
        b->boot_pending = false;
        wlr_log(WLR_INFO, "DECON lock presented seq=%u at=%"PRId64, b->commit_seq, b->boot_lock_ms);
    }
    b->wake_retries = 0;
    b->panel_attr_errno = 0;
    wlr_log(WLR_INFO, "DECON wake complete (generation=%"PRIu64" wake=%"PRIu64")",
        b->generation, b->wake);
    return true;
}

/* Bounded, generation-aware, nonblocking wake recovery. Never busy-waits and
 * never creates an endless retry loop: after WAKEMAX_RETRIES the backend
 * declares a genuine hardware failure instead of silently continuing. */
static void schedule_wake_retry(struct decon_backend *b) {
    if (b->failed) return;
    b->wake_retries++;
    if (b->wake_retries >= WAKEMAX_RETRIES) {
        wlr_log(WLR_ERROR,
            "DECON panel wake failed permanently (errno=%d) after %u attempts",
            b->panel_attr_errno, b->wake_retries);
        fail(b, "panel wake permanent failure");
        return;
    }
    /* Exponential backoff capped at 256 ms; nonblocking. */
    unsigned delay = (b->wake_retries >= 6) ? 256 : (16u << b->wake_retries);
    wl_event_source_timer_update(b->kick, (int)delay);
}

static int check_fences(int fd, uint32_t mask, void *data) {
    (void)fd;
    struct decon_backend *b = data;
    if (!b->active || b->failed) return 0;
    int r = nuxel_fence_status(b->retire);
    int s = b->release < 0 ? 1 : nuxel_fence_status(b->release);
    int p = b->producer < 0 ? 1 : nuxel_fence_status(b->producer);
    if (r < 0 || s < 0 || p < 0 || (mask & (WL_EVENT_ERROR | WL_EVENT_HANGUP))) {
        fail(b, "fence error"); return 0;
    }
    /* A signalled sync_file stays readable. Disarm each completed watcher
     * while waiting for the other fence; retain both fds and buffer locks. */
    if (r == 1 && b->retire_event) {
        wl_event_source_remove(b->retire_event);
        b->retire_event = NULL;
    }
    if (s == 1 && b->release_event) {
        wl_event_source_remove(b->release_event);
        b->release_event = NULL;
    }
    if (r != 1 || s != 1) return 0;
    if (p != 1) { fail(b, "display retired before producer completion"); return 0; }
    fence_events_clear(b); b->active = false;
    if (b->front) wlr_buffer_unlock(b->front);
    b->front = b->pending; b->pending = NULL;
    if (b->black_pending) {
        b->black_needed = b->pending_generation != b->generation || b->pending_wake != b->wake;
        if (!b->powered && ioctl(b->fb, FBIOBLANK, FB_BLANK_POWERDOWN) < 0) {
            fail(b, "panel powerdown"); return 0;
        }
        if (!b->powered) {
            b->panel_on = false;
            b->controller_on = false;
            b->panel_blanked = true;
            panel_attribute_write(BL_POWER, FB_BLANK_POWERDOWN);
            publish_power(b);
        }
    } else {
        b->completed++;
        struct timespec when; clock_gettime(CLOCK_MONOTONIC, &when);
        int64_t when_ms = (int64_t)when.tv_sec * 1000 + when.tv_nsec / 1000000;
        if (b->completed == 1) b->first_retire_ms = when_ms;
        pace_record(b, when_ms);
        struct wlr_output_event_present event = { .commit_seq=b->commit_seq,
            .presented=true, .when=when, .seq=b->completed, .refresh=16666667,
            .flags=WLR_OUTPUT_PRESENT_HW_COMPLETION };
        wlr_log(WLR_DEBUG, "DECON complete seq=%u applied=%u at=%"PRId64,
            b->commit_seq, b->output.commit_seq, monotonic_ms());
        wlr_output_send_present(&b->output, &event);
        /* WIN_CONFIG's update worker starts DECON and latches its DPP state.
         * FBIOPAN_DISPLAY would replace it with fix.smem_start (the persistent
         * legacy fbdev allocation), undoing this native presentation. */
        if (b->powered && b->generation && b->pending_generation == b->generation &&
                b->pending_wake == b->wake && !b->black_needed && b->wake_pending &&
                !(b->power_requested && !b->requested_power)) {
            /* Genuine wake completion: never clear wake_pending until the
             * panel is actually unblanked AND brightness restored. A failed
             * write leaves the panel in its previous (blank) state and the
             * wake retried on the next safe completion. */
            if (finish_wake(b)) {
                publish_power(b);
            } else {
                /* finish_wake already scheduled bounded retry (or failed).
                 * Do not overwrite that backoff with the normal 1 ms kick. */
                return 0;
            }
        }
    }
    /* Commit fences pace normal rendering. Idle compositors decline frames
     * without damage; no periodic framebuffer submission or idle refresh. */
    wl_event_source_timer_update(b->kick, 1);
    return 0;
}
static int deadline(void *data) {
    struct decon_backend *b = data;
    /* The timer and fence may be ready in the same dispatch cycle. */
    if (!b->active || b->failed) return 0;
    check_fences(b->retire, 0, b);
    if (b->active && !b->failed) {
        b->timeouts++;
        fail(b, "fence deadline");
    }
    return 0;
}
void wlr_nuxel_decon_set_generation(struct wlr_output *out, uint64_t generation) {
    if (!wlr_output_is_nuxel_decon(out)) return;
    struct decon_backend *b = from_output(out);
    b->generation = generation; b->authorized = NULL;
    b->wake++; b->wake_pending = true;
    b->wake_retries = 0; b->panel_attr_errno = 0;
    if (b->boot_pending && b->fb < 0) return;
    b->black_needed = true;
    brightness_write(0); wl_event_source_timer_update(b->kick, 1);
}
bool wlr_nuxel_decon_boot_pending(struct wlr_output *out) {
    return wlr_output_is_nuxel_decon(out) && from_output(out)->boot_pending;
}
static bool authorize(struct wlr_output *out, struct wlr_buffer *buffer, uint64_t generation, bool boot) {
    if (!wlr_output_is_nuxel_decon(out)) return false;
    struct decon_backend *b = from_output(out);
    b->authorized = NULL;
    if (!buffer || b->boot_pending != boot || !generation || generation != b->generation ||
            !b->powered || b->failed || b->black_needed || (b->power_requested && !b->requested_power))
        return false;
    b->authorized = buffer; return true;
}
bool wlr_nuxel_decon_authorize(struct wlr_output *out, struct wlr_buffer *buffer, uint64_t generation) {
    return authorize(out, buffer, generation, false);
}
bool wlr_nuxel_decon_authorize_boot(struct wlr_output *out, struct wlr_buffer *buffer, uint64_t generation) {
    return authorize(out, buffer, generation, true);
}
void wlr_nuxel_decon_set_power(struct wlr_output *out, bool enabled) {
    if (!wlr_output_is_nuxel_decon(out)) return;
    struct decon_backend *b = from_output(out);
    if (b->powered == enabled) return;
    if (enabled) {
        /* Drive the controller on first. Do NOT advertise display-on until
         * the unblank genuinely succeeded; a failed ioctl leaves `powered`
         * false so the compositor retries via the bounded kick path. */
        if (!decon_assert_on(b, "set_power on")) {
            /* Bounded, generation-aware, nonblocking recovery for legitimate
             * transient errors (e.g. panel readiness during suspend/resume). */
            b->panel_attr_errno = -errno;
            wlr_log_errno(WLR_ERROR, "DECON wake unblank failed; scheduling recovery");
            b->power_requested = true;
            b->requested_power = true;
            schedule_wake_retry(b);
            return;
        }
        b->powered = true;
        b->controller_on = true;
        b->panel_on = true;
        b->recover_needed = false;
        wlr_nuxel_decon_set_generation(out, b->generation);
        wlr_output_update_needs_frame(out);
    } else {
        if (b->boot_pending && b->fb < 0 && !boot_panel_handoff(b)) {
            fail(b, "power-off boot handoff refused");
            return;
        }
        b->powered = false;
        wlr_nuxel_decon_set_generation(out, b->generation);
        /* Keep the actual controller/panel state until kick submits hardware
         * black and its fence retires. Clearing panel_on here prevents kick
         * from submitting that black frame, leaving hardware powered on. */
    }
    b->wake_retries = 0;
    publish_power(b);
}
static bool output_test(struct wlr_output *out, const struct wlr_output_state *s) {
    struct decon_backend *b = from_output(out);
    const uint32_t allowed = WLR_OUTPUT_STATE_BACKEND_OPTIONAL | WLR_OUTPUT_STATE_BUFFER |
        WLR_OUTPUT_STATE_ENABLED | WLR_OUTPUT_STATE_MODE;
    if (b->failed || (s->committed & ~allowed)) return false;
    if ((s->committed & WLR_OUTPUT_STATE_MODE) &&
        (s->mode_type != WLR_OUTPUT_STATE_MODE_CUSTOM || s->custom_mode.width < 16 ||
         s->custom_mode.height < 16 || s->custom_mode.width > PANEL_W || s->custom_mode.height > PANEL_H ||
         s->custom_mode.refresh > 60000)) return false;
    if (s->committed & WLR_OUTPUT_STATE_BUFFER) {
        struct wlr_dmabuf_attributes a;
        if (!s->buffer || !layout(s->buffer, &a)) return false;
    }
    return true;
}
static bool output_commit(struct wlr_output *out, const struct wlr_output_state *s) {
    struct decon_backend *b = from_output(out);
    if (!output_test(out, s)) return false;
    /* wlroots supplies an empty buffer for initial enable/modeset. It has no
     * compositor authorization and is never scanned out: commit hardware black
     * instead, then request the first explicitly authorized composition. */
    if ((s->committed & WLR_OUTPUT_STATE_ENABLED) && b->power_requested &&
            b->requested_power != s->enabled) {
        b->power_requested = false;
        b->wake_retries = 0;
    }
    if (!out->enabled && (s->committed & WLR_OUTPUT_STATE_ENABLED) && s->enabled) {
        if (b->boot_pending && b->fb < 0) {
            b->authorized = NULL;
            wl_event_source_timer_update(b->kick, 1);
            return true;
        }
        if (!b->powered || !b->panel_on) wlr_nuxel_decon_set_power(out, true);
        if (b->failed || !b->powered || !b->panel_on) return false;
        b->black_needed = true; b->authorized = NULL;
        return submit(b, NULL, out->commit_seq + 1);
    }
    if ((s->committed & WLR_OUTPUT_STATE_ENABLED) && s->enabled != b->powered) {
        wlr_nuxel_decon_set_power(out, s->enabled);
        if (b->failed || s->enabled != b->powered) return false;
    }
    if (s->committed & WLR_OUTPUT_STATE_BUFFER) {
        bool authorized = b->authorized == s->buffer && b->generation && b->powered;
        b->authorized = NULL; /* authorization is single-use */
        if (!authorized || b->black_needed) return false;
        return submit(b, s->buffer, out->commit_seq + 1);
    }
    wl_event_source_timer_update(b->kick, 1);
    return true;
}
static const struct wlr_drm_format_set *formats(struct wlr_output *out, uint32_t caps) {
    return (caps & WLR_BUFFER_CAP_DMABUF) ? &from_output(out)->formats : NULL;
}
static void output_destroy(struct wlr_output *out) {
    struct decon_backend *b = from_output(out);
    if (b->fb >= 0) brightness_write(0);
    fence_events_clear(b);
    if (b->control_event) wl_event_source_remove(b->control_event);
    close_fd(&b->control);
    /* Stop scanout before releasing the swapchain and physical ownership.
     * Samsung's disable flushes the update worker and retires its DMA-BUFs. */
    if (b->panel_on && ioctl(b->fb, FBIOBLANK, FB_BLANK_POWERDOWN) < 0)
        wlr_log_errno(WLR_ERROR, "DECON teardown powerdown");
    if (b->fb >= 0) panel_attribute_write(BL_POWER, FB_BLANK_POWERDOWN);
    if (b->front) wlr_buffer_unlock(b->front);
    if (b->pending) wlr_buffer_unlock(b->pending);
    b->front = b->pending = NULL;
    struct tracked_buffer *t, *tmp;
    wl_list_for_each_safe(t, tmp, &b->tracked, link) buffer_gone(&t->destroy, NULL);
    wlr_output_finish(out);
    wl_event_source_remove(b->deadline); wl_event_source_remove(b->kick); wl_event_source_remove(b->stats);
    wlr_drm_format_set_finish(&b->formats);
    close_fd(&b->fb); close_fd(&b->owner);
}
static const struct wlr_output_impl output_impl = {
    .test=output_test, .commit=output_commit, .destroy=output_destroy, .get_primary_formats=formats,
};
static bool start(struct wlr_backend *base) {
    struct decon_backend *b = wl_container_of(base, b, base);
    b->started = true;
    wl_signal_emit_mutable(&base->events.new_output, &b->output);
    wl_event_source_timer_update(b->kick, 1); wl_event_source_timer_update(b->stats, 1);
    return true;
}
static void destroy(struct wlr_backend *base) {
    struct decon_backend *b = wl_container_of(base, b, base);
    wlr_backend_finish(base); wlr_output_destroy(&b->output);
    wl_list_remove(&b->loop_destroy.link); free(b);
}
static const struct wlr_backend_impl backend_impl = { .start=start, .destroy=destroy };
static void loop_destroy(struct wl_listener *listener, void *data) {
    (void)data;
    struct decon_backend *b = wl_container_of(listener, b, loop_destroy);
    destroy(&b->base);
}
struct wlr_backend *wlr_nuxel_decon_backend_create(struct wl_event_loop *loop) {
    /* Older kernels can panic when retiring udmabuf or silently skip OFF
     * updates. Patches 0030 (persistent fb backing) and 0031 (non-ION
     * contiguous IOVMM map) are the correctness requirements and are always
     * present on the deployed tree; 0032 adds a bounded audit parameter that
     * is useful but not required for safe scanout. The submit path already
     * rejects the fake "remained_frames==0" skip up front, so a missing audit
     * knob must not disable the whole backend. Warn and continue. */
    glob_t capability = {0};
    int found = glob("/sys/module/*/parameters/nuxel_dmabuf_trace_budget", 0, NULL, &capability);
    bool audit_ready = found == 0 && capability.gl_pathc == 1;
    globfree(&capability);
    if (!audit_ready)
        wlr_log(WLR_INFO, "Native DECON: 0032 audit knob absent; using 0030/0031-only runtime");
    struct decon_backend *b = calloc(1, sizeof *b); if (!b) return NULL;
    b->fb=b->owner=b->retire=b->release=b->producer=b->control=-1; b->loop=loop; b->brightness=128;
    b->owner=nuxel_display_acquire("/run/nuxel-fb-owner.lock");
    if (b->owner < 0) goto error;
    /* A real boot player keeps painting through GTK/WebKit startup. Session
     * restarts after the handoff keep the established black/wake sequence. */
    FILE *ready = fopen("/var/lib/nuxel/fb-anim-ready", "re");
    if (ready) {
        char marker[80] = {0};
        size_t n = fread(marker, 1, sizeof marker - 1, ready);
        fclose(ready);
        b->boot_pending = n && access("/var/lib/nuxel/anim-stop", F_OK) < 0 && errno == ENOENT;
        b->boot_transfer = b->boot_pending && strstr(marker, "\nDECON_FD_V1\n") != NULL;
    }
    /* Samsung's scale is 0..48600, not 0..255. An off outgoing owner must
     * not make wake restore 128 (nearly dark on this panel). Default to half
     * the panel max, then only adopt the current brightness if it is a
     * plausible Samsung-panel value (>255: a 0..255-scale leftover like 128
     * is near-black on this panel and must never be trusted). */
    FILE *f=fopen(MAX_BRIGHTNESS,"re");
    if (f) { int n; if (fscanf(f,"%d",&n)==1 && n>1) b->brightness=n/2; fclose(f); }
    f=fopen(BRIGHTNESS,"re");
    if (f) { int n; if (fscanf(f,"%d",&n)==1 && n>255) b->brightness=n; fclose(f); }
    if (!b->boot_pending && !boot_panel_handoff(b)) goto error;
    b->powered=true; b->wake_pending=true; b->black_needed=!b->boot_pending;
    b->deadline=wl_event_loop_add_timer(loop,deadline,b);
    b->kick=wl_event_loop_add_timer(loop,kick,b); b->stats=wl_event_loop_add_timer(loop,stats,b);
    if (!b->deadline || !b->kick || !b->stats) goto error;
    const uint32_t fourcc[]={ DRM_FORMAT_XRGB8888, DRM_FORMAT_ARGB8888, DRM_FORMAT_XBGR8888, DRM_FORMAT_ABGR8888 };
    for (size_t i=0;i<4;i++) if (!wlr_drm_format_set_add(&b->formats,fourcc[i],DRM_FORMAT_MOD_LINEAR)) goto error;
    wl_list_init(&b->tracked);
    wlr_backend_init(&b->base,&backend_impl); b->base.buffer_caps=WLR_BUFFER_CAP_DMABUF;
    struct wlr_output_state state; wlr_output_state_init(&state);
    wlr_output_state_set_custom_mode(&state,720,1520,60000);
    wlr_output_init(&b->output,&b->base,&output_impl,loop,&state); wlr_output_state_finish(&state);
    wlr_output_set_name(&b->output,"NUXEL-DECON-1");
    wlr_output_set_description(&b->output,"Samsung S10+ AMOLED via DPU20");
    /* The existing button manager writes this root-only compatibility FIFO.
     * Commands request output state through Phoc; no second framebuffer owner. */
    if (mkfifo(CONTROL_FIFO, 0600) < 0 && errno != EEXIST) goto error_output;
    struct stat control_stat;
    if (lstat(CONTROL_FIFO, &control_stat) < 0 || !S_ISFIFO(control_stat.st_mode) ||
            control_stat.st_uid != geteuid() || (control_stat.st_mode & 0077)) goto error_output;
    b->control=open(CONTROL_FIFO, O_RDWR | O_NONBLOCK | O_CLOEXEC | O_NOFOLLOW);
    if (b->control < 0) goto error_output;
    b->control_event=wl_event_loop_add_fd(loop,b->control,WL_EVENT_READABLE,control_read,b);
    if (!b->control_event) goto error_output;
    publish_power(b);
    b->loop_destroy.notify=loop_destroy; wl_event_loop_add_destroy_listener(loop,&b->loop_destroy);
    wlr_log(WLR_INFO,"Native Nuxel DECON output: secure generation required");
    return &b->base;
error_output:
    wlr_output_finish(&b->output);
    wlr_backend_finish(&b->base);
error:
    wlr_log_errno(WLR_ERROR,"Creating Nuxel DECON backend");
    if (b->deadline) wl_event_source_remove(b->deadline);
    if (b->kick) wl_event_source_remove(b->kick);
    if (b->stats) wl_event_source_remove(b->stats);
    if (b->control_event) wl_event_source_remove(b->control_event);
    close_fd(&b->control);
    wlr_drm_format_set_finish(&b->formats); close_fd(&b->fb); close_fd(&b->owner); free(b); return NULL;
}
