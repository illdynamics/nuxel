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
#include <fcntl.h>
#include <inttypes.h>
#include <stdlib.h>
#include <stdio.h>
#include <string.h>
#include <time.h>
#include <unistd.h>
#include <linux/fb.h>
#include <drm_fourcc.h>
#include <wlr/backend/interface.h>
#include <wlr/backend/nuxel_decon.h>
#include <wlr/interfaces/wlr_output.h>
#include <wlr/types/wlr_buffer.h>
#include <wlr/render/dmabuf.h>
#include <wlr/render/drm_format_set.h>
#include <wlr/util/log.h>
#include "types/wlr_output.h"
#include "nuxel/decon-uapi.h"
#include "nuxel/present-fence.h"
#include "nuxel/nuxel-display-owner.h"

#define PANEL_W 1440
#define PANEL_H 3040
#define DEADLINE_MS 250
#define BRIGHTNESS "/sys/class/backlight/panel/brightness"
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
    struct wl_event_source *retire_event, *release_event, *deadline, *kick, *stats;
    struct wlr_drm_format_set formats;
    struct wlr_buffer *front, *pending, *authorized;
    struct wl_list tracked;
    int fb, owner, retire, release, brightness;
    uint32_t commit_seq;
    uint64_t generation, pending_generation, wake, pending_wake;
    uint64_t submitted, completed, buffers_seen, reuse, timeouts, failures;
    bool active, black_pending, black_needed, powered, wake_pending, failed, started;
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
static void brightness_write(int value) {
    int fd = open(BRIGHTNESS, O_WRONLY | O_CLOEXEC);
    if (fd >= 0) { char buf[24]; int n = snprintf(buf, sizeof buf, "%d\n", value);
        if (write(fd, buf, n) != n) wlr_log_errno(WLR_ERROR, "DECON brightness");
        close(fd); }
}
static void close_fd(int *fd) { if (*fd >= 0) close(*fd); *fd = -1; }
static int64_t monotonic_ms(void) {
    struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t);
    return (int64_t)t.tv_sec * 1000 + t.tv_nsec / 1000000;
}
static int stats(void *data) {
    struct decon_backend *b = data;
    FILE *f = fopen("/run/nuxel-zc-present.json.tmp", "we");
    if (f) {
        fprintf(f, "{\"pid\":%d,\"backend\":\"native-decon\",\"monotonic_ms\":%"PRId64
            ",\"buffers_seen\":%"PRIu64",\"reuse\":%"PRIu64",\"submitted\":%"PRIu64
            ",\"completed\":%"PRIu64",\"display_owned\":%d,\"fence_timeouts\":%"PRIu64
            ",\"failed_commits\":%"PRIu64",\"lock_generation\":%"PRIu64",\"wake_generation\":%"PRIu64
            ",\"display_on\":%s,\"secure_authorized\":%s,\"wake_pending\":%s,\"fatal\":%s}\n",
            getpid(), monotonic_ms(), b->buffers_seen, b->reuse, b->submitted, b->completed,
            !!b->front + !!b->pending, b->timeouts, b->failures, b->generation, b->wake,
            b->powered?"true":"false", b->generation && !b->failed?"true":"false",
            b->wake_pending?"true":"false", b->failed?"true":"false");
        fclose(f); rename("/run/nuxel-zc-present.json.tmp", "/run/nuxel-zc-present.json");
    }
    wl_event_source_timer_update(b->stats, 1000);
    return 0;
}
static void fence_events_clear(struct decon_backend *b) {
    if (b->retire_event) wl_event_source_remove(b->retire_event);
    if (b->release_event) wl_event_source_remove(b->release_event);
    b->retire_event = b->release_event = NULL;
    wl_event_source_timer_update(b->deadline, 0);
    close_fd(&b->retire); close_fd(&b->release);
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
            a->stride[0] % 4 || a->stride[0] < (uint32_t)a->width * 4 ||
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
static bool submit(struct decon_backend *b, struct wlr_buffer *buffer, uint32_t seq) {
    if (b->active || b->failed) return false;
    struct wlr_dmabuf_attributes a;
    if (buffer && !layout(buffer, &a)) return false;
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
        c->plane_alpha = 255; c->blending = DECON_BLENDING_NONE; c->idma_type = IDMA_G0;
        /* Samsung enum names describe register channel ordering, not a byte
         * string. DRM XRGB/ARGB are B,G,R,[A] in little-endian memory. */
        c->format = (a.format == DRM_FORMAT_ABGR8888 || a.format == DRM_FORMAT_XBGR8888) ?
            DECON_PIXEL_FORMAT_ABGR_8888 : DECON_PIXEL_FORMAT_ARGB_8888;
        c->src = (struct decon_frame){ .w=a.width, .h=a.height, .f_w=a.stride[0]/4, .f_h=a.height };
        b->pending = wlr_buffer_lock(buffer);
    } else { c->state = DECON_WIN_STATE_COLOR; c->color = 0; }
    int rc = ioctl(b->fb, S3CFB_WIN_CONFIG, &wd);
    b->retire = wd.retire_fence; b->release = buffer?c->rel_fence:-1;
    /* The Samsung command-mode panel legitimately returns retire_fence>=0 with
     * rel_fence=-1 (no release fence) and remained_frames=0 (empty queue-depth
     * telemetry). Only a failed ioctl (rc<0) or missing retire fence indicate a
     * failed/skipped submission. rel_fence and remained_frames are informational.
     * See the live-correction e68cb762 and decon_core.c:decon_set_win_config(). */
    if (rc < 0 || b->retire < 0) {
        fail(b, "submission failed/skipped or missing retire fence"); return false;
    }
    b->active = true; b->black_pending = !buffer; b->commit_seq = seq;
    b->pending_generation = b->generation; b->pending_wake = b->wake;
    b->retire_event = wl_event_loop_add_fd(b->loop, b->retire, WL_EVENT_READABLE, check_fences, b);
    if (b->release >= 0)
        b->release_event = wl_event_loop_add_fd(b->loop, b->release, WL_EVENT_READABLE, check_fences, b);
    if (!b->retire_event || (b->release >= 0 && !b->release_event)) {
        fail(b, "fence event allocation"); return false;
    }
    wl_event_source_timer_update(b->deadline, DEADLINE_MS);
    if (buffer) b->submitted++;
    /* The Samsung command-mode panel retires a COLOR (black) frame
     * synchronously: S3CFB_WIN_CONFIG returns an already-signalled retire
     * fence (verified live: fence_status==1 immediately after the ioctl).
     * wl_event_loop_add_fd() will therefore never fire for that first frame,
     * and the 250ms deadline would spuriously fail the backend. Probe the
     * fence right now so an already-completed commit completes immediately;
     * check_fences() is idempotent for still-pending fences. */
    check_fences(b->retire, WL_EVENT_READABLE, b);
    return true;
}
static int kick(void *data) {
    struct decon_backend *b = data;
    if (b->failed || b->active) return 0;
    if (b->black_needed) submit(b, NULL, 0);
    else if (b->powered && b->output.enabled) wlr_output_send_frame(&b->output);
    return 0;
}
static int check_fences(int fd, uint32_t mask, void *data) {
    (void)fd;
    struct decon_backend *b = data;
    if (!b->active || b->failed) return 0;
    int r = nuxel_fence_status(b->retire);
    int s = b->release < 0 ? 1 : nuxel_fence_status(b->release);
    if (r < 0 || s < 0 || (mask & (WL_EVENT_ERROR | WL_EVENT_HANGUP))) {
        fail(b, "fence error"); return 0;
    }
    if (r != 1 || s != 1) return 0;
    fence_events_clear(b); b->active = false;
    if (b->front) wlr_buffer_unlock(b->front);
    b->front = b->pending; b->pending = NULL;
    if (b->black_pending) {
        b->black_needed = false;
    } else {
        b->completed++;
        struct timespec when; clock_gettime(CLOCK_MONOTONIC, &when);
        struct wlr_output_event_present event = { .commit_seq=b->commit_seq,
            .presented=true, .when=when, .seq=b->completed, .refresh=16666667,
            .flags=WLR_OUTPUT_PRESENT_VSYNC | WLR_OUTPUT_PRESENT_HW_COMPLETION };
        wlr_output_send_present(&b->output, &event);
        if (b->powered && b->generation && b->pending_generation == b->generation &&
                b->pending_wake == b->wake && !b->black_needed && b->wake_pending) {
            brightness_write(b->brightness); b->wake_pending = false;
        }
    }
    /* Commit fences pace normal rendering. Idle compositors decline frames
     * without damage; no periodic framebuffer submission or idle refresh. */
    wl_event_source_timer_update(b->kick, 1);
    return 0;
}
static int deadline(void *data) {
    struct decon_backend *b = data;
    b->timeouts++; fail(b, "fence deadline"); return 0;
}
void wlr_nuxel_decon_set_generation(struct wlr_output *out, uint64_t generation) {
    if (!wlr_output_is_nuxel_decon(out)) return;
    struct decon_backend *b = from_output(out);
    b->generation = generation; b->authorized = NULL;
    b->wake++; b->wake_pending = true; b->black_needed = true;
    brightness_write(0); wl_event_source_timer_update(b->kick, 1);
}
bool wlr_nuxel_decon_authorize(struct wlr_output *out, struct wlr_buffer *buffer, uint64_t generation) {
    if (!wlr_output_is_nuxel_decon(out)) return false;
    struct decon_backend *b = from_output(out);
    if (!generation || generation != b->generation || !b->powered || b->failed || b->black_needed)
        return false;
    b->authorized = buffer; return true;
}
void wlr_nuxel_decon_set_power(struct wlr_output *out, bool enabled) {
    if (!wlr_output_is_nuxel_decon(out)) return;
    struct decon_backend *b = from_output(out);
    b->powered = enabled;
    wlr_nuxel_decon_set_generation(out, b->generation);
    if (enabled) wlr_output_update_needs_frame(out);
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
    if (!out->enabled && (s->committed & WLR_OUTPUT_STATE_ENABLED) && s->enabled) {
        b->powered = true; b->black_needed = true; b->authorized = NULL;
        return submit(b, NULL, out->commit_seq + 1);
    }
    if ((s->committed & WLR_OUTPUT_STATE_ENABLED) && s->enabled != b->powered)
        wlr_nuxel_decon_set_power(out, s->enabled);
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
    brightness_write(0); fence_events_clear(b);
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
    struct decon_backend *b = calloc(1, sizeof *b); if (!b) return NULL;
    b->fb=b->owner=b->retire=b->release=-1; b->loop=loop; b->brightness=128;
    b->owner=nuxel_display_acquire("/run/nuxel-fb-owner.lock");
    if (b->owner < 0) goto error;
    b->fb=open("/dev/fb0", O_RDWR | O_CLOEXEC);
    if (b->fb < 0) goto error;
    struct fb_var_screeninfo v;
    if (ioctl(b->fb, FBIOGET_VSCREENINFO, &v) < 0 || v.xres != PANEL_W || v.yres != PANEL_H) goto error;
    FILE *f=fopen(BRIGHTNESS,"re");
    if (f) { int n; if (fscanf(f,"%d",&n)==1 && n>0) b->brightness=n; fclose(f); }
    /* Soft-darken only (backlight off, panel power untouched), matching the
     * proven external presenter and the 6acba824 "backlight-only darken" fix.
     * Do NOT issue FBIOBLANK UNBLANK here: on the command-mode panel it triggers
     * a full panel power-on sequence that can outlive the first commit's fence
     * deadline and permanently fail the backend. The boot splash / prior display
     * owner already holds the panel unblanked; the first real frame restores it. */
    brightness_write(0);
    b->powered=true; b->wake_pending=true; b->black_needed=true;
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
    b->loop_destroy.notify=loop_destroy; wl_event_loop_add_destroy_listener(loop,&b->loop_destroy);
    wlr_log(WLR_INFO,"Native Nuxel DECON output: secure generation required");
    return &b->base;
error:
    wlr_log_errno(WLR_ERROR,"Creating Nuxel DECON backend");
    if (b->deadline) wl_event_source_remove(b->deadline);
    if (b->kick) wl_event_source_remove(b->kick);
    if (b->stats) wl_event_source_remove(b->stats);
    wlr_drm_format_set_finish(&b->formats); close_fd(&b->fb); close_fd(&b->owner); free(b); return NULL;
}
