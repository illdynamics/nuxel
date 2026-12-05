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
#include <glob.h>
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
    struct wl_event_source *retire_event, *release_event, *deadline, *kick, *stats, *completion_idle;
    struct wlr_drm_format_set formats;
    struct wlr_buffer *front, *pending, *authorized;
    struct wl_list tracked;
    int fb, owner, retire, release, brightness;
    uint32_t commit_seq;
    uint64_t generation, pending_generation, wake, pending_wake;
    uint64_t submitted, completed, buffers_seen, reuse, timeouts, failures;
    bool active, black_pending, black_needed, powered, panel_on, wake_pending, failed, started;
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
static void panel_attribute_write(const char *path, int value) {
    int fd = open(path, O_WRONLY | O_CLOEXEC);
    if (fd >= 0) { char buf[24]; int n = snprintf(buf, sizeof buf, "%d\n", value);
        if (write(fd, buf, n) != n) wlr_log_errno(WLR_ERROR, "DECON panel attribute %s", path);
        close(fd); }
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
static void brightness_write(int value) { panel_attribute_write(BRIGHTNESS, value); }
static void decon_pm_hold(void) {
    sysfs_write(DECON_PM_CONTROL, "on");
    sysfs_write(PANEL_PM_CONTROL, "on");
}
/* Establish (or re-establish) physical scanout. On this command-mode DSI DECON,
 * FBIOBLANK(UNBLANK) alone transitions OFF->ON but does not latch a frame; a
 * controller that is idle immediately re-suspends. The complete, measured
 * sequence used by the known-good nuxel-wl-fb bridge is UNBLANK + a full-mode
 * VSCREENINFO assertion + FBIOPAN_DISPLAY. The pan latches offset 0 so DECON
 * starts continuous scanout of the (subsequently WIN_CONFIG-configured) pipe. */
static void decon_assert_on(struct decon_backend *b, const char *why) {
    struct fb_var_screeninfo v;
    memset(&v, 0, sizeof v);
    if (ioctl(b->fb, FBIOGET_VSCREENINFO, &v) < 0) {
        wlr_log_errno(WLR_ERROR, "DECON vinfo read (%s)", why); return;
    }
    decon_pm_hold();
    if (ioctl(b->fb, FBIOBLANK, FB_BLANK_UNBLANK) < 0)
        wlr_log_errno(WLR_ERROR, "DECON unblank (%s)", why);
    v.activate = FB_ACTIVATE_NOW; v.xoffset = 0; v.yoffset = 0;
    if (ioctl(b->fb, FBIOPUT_VSCREENINFO, &v) < 0)
        wlr_log_errno(WLR_ERROR, "DECON vinfo assert (%s)", why);
    if (ioctl(b->fb, FBIOPAN_DISPLAY, &v) < 0)
        wlr_log_errno(WLR_ERROR, "DECON pan assert (%s)", why);
    wlr_log(WLR_INFO, "DECON scanout asserted (%s)", why);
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
    if (b->completion_idle) wl_event_source_remove(b->completion_idle);
    b->completion_idle = NULL;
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
static void check_fences_idle(void *data) {
    struct decon_backend *b = data;
    b->completion_idle = NULL;
    check_fences(b->retire, 0, b);
}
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
        c->plane_alpha = 255; c->blending = DECON_BLENDING_NONE;
        /* The logical output is 720x1520 and the panel is 1440x3040, so the
         * DPP must scale 2x. DPU20 DPP aliases do NOT follow address order:
         * IDMA_VGRFS(=IDMA_VGF1=5)->ch1->dpp1 which is the SCALE-capable VGF
         * pipeline (kernel dpp_drv rejects scaling on non-VGF DPPs). Use
         * IDMA_VGF1 for the 720->1440 upscale. */
        c->idma_type = IDMA_VGF1;
        /* SAMPLED FROM THE KNOWN-GOOD A32+ nuxel-wl-fb BRIDGE (golden-bytes
         * test tools/s10plus/a33/tests/test-colour-order.py). On the S10+ the
         * DECON register format DECON_PIXEL_FORMAT_ABGR_8888 means R in the LOW
         * byte: memory word A[31:24] B[23:16] G[15:8] R[7:0]. DRM XRGB8888 is
         * B,G,R,X in little-endian memory, so XRGB/ARGB MUST map to the DECON
         * ABGR_8888 enum (R/G/B byte lanes line up) and XBGR/ABGR (R,G,B,A in
         * memory) map to DECON ARGB_8888. "Matching by enum name" is WRONG on
         * this hardware: it swaps red/blue and tints the whole frame red. */
        switch (a.format) {
        case DRM_FORMAT_XRGB8888: c->format = DECON_PIXEL_FORMAT_ABGR_8888; break;
        case DRM_FORMAT_ARGB8888: c->format = DECON_PIXEL_FORMAT_ABGR_8888; break;
        case DRM_FORMAT_XBGR8888: c->format = DECON_PIXEL_FORMAT_ARGB_8888; break;
        case DRM_FORMAT_ABGR8888: c->format = DECON_PIXEL_FORMAT_ARGB_8888; break;
        default: return false;
        }
        /* DPP parameters the known-good presenter sets and the kernel's VGF
         * pipeline needs for a GPU RGB source: no rotation, standard (identity)
         * CSC, GPU composition source, HDR off. Leaving these zeroed made the
         * DPP apply BT.601 limited-range CSC to RGB, shifting colors red. */
        c->dpp_parm.rot = DPP_ROT_NORMAL;
        c->dpp_parm.eq_mode = CSC_STANDARD_SHIFT;
        c->dpp_parm.comp_src = DPP_COMP_SRC_GPU;
        c->dpp_parm.hdr_std = DPP_HDR_OFF;
        /* src.f_w is the padded source width in pixels, not bytes. wlroots
         * dmabuf stride for tight XRGB8888 equals width*4, but reporting
         * stride/4 as a "framebuffer width" is wrong whenever stride is padded;
         * the pitch is carried by the DMA buffer, so f_w is just logical width. */
        c->src = (struct decon_frame){ .w=a.width, .h=a.height, .f_w=a.width, .f_h=a.height };
        b->pending = wlr_buffer_lock(buffer);
    } else { c->state = DECON_WIN_STATE_COLOR; c->color = 0; }
    int rc = ioctl(b->fb, S3CFB_WIN_CONFIG, &wd);
    b->retire = wd.retire_fence; b->release = buffer?c->rel_fence:-1;
    /* A release fence is optional. However, the pinned kernel sets its returned
     * remained_frames from atomic_inc(remaining_frame) for every queued update.
     * Zero plus a signalled retire fence is its OFF/bypass/TUI skip path, not a
     * physical presentation. Patch 0032 makes that path fail with EHOSTDOWN. */
    /* A zero remained_frames on a BUFFER update is the kernel's OFF/bypass
     * skip path (synthetic fence, no scanout) and must fail. A COLOR (black)
     * window does not queue a buffer update, so remained_frames is legitimately
     * zero there; the hardware applies the color window directly. */
    if (rc < 0 || b->retire < 0) {
        fail(b, "submission failed/skipped or missing retire fence"); return false;
    }
    /* remained_frames==0 on a BUFFER update is the kernel's OFF/bypass/TUI skip
     * path (synthetic fence, no scanout). It is a transient power/idle state,
     * NOT a permanent backend fault; failing the whole backend here used to
     * leave the compositor permanently unable to present (the 'unresponsive for
     * the rest' defect). Decline this one commit and let the kick timer re-assert
     * scanout and retry the next composed frame instead. */
    if (buffer && wd.extra.remained_frames == 0) {
        wlr_log(WLR_INFO, "DECON transient OFF/bypass skip (remained_frames=0); retry next frame");
        if (wd.retire_fence >= 0) close(wd.retire_fence);
        b->retire = -1;
        wl_event_source_timer_update(b->kick, 4);
        return false;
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
static int kick(void *data) {
    struct decon_backend *b = data;
    /* Keep the kick alive while the backend is powered and not actively awaiting
     * a fence. The fence-completion path re-arms this timer after each present,
     * but a failed/cancelled commit returns from output_commit() without ever
     * creating a fence, so nothing re-arms kick and the frame loop silently
     * halts (the 0.5 FPS animation stall). Re-arming here makes the loop robust
     * to a commit that declined to submit. */
    if (!b->failed && b->powered) {
        wl_event_source_timer_update(b->kick, 4);
    }
    if (b->failed || b->active) return 0;
    /* Black replacement is a state transition; content frames are driven by the
     * compositor. wlr_output_send_frame() only emits the frame event; a real
     * compositor declines the render when there is no damage, so an idle output
     * does not busy-render. This matches the headless backend contract. */
    if (b->black_needed && b->panel_on) submit(b, NULL, 0);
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
        b->black_needed = b->pending_generation != b->generation || b->pending_wake != b->wake;
        if (!b->powered && ioctl(b->fb, FBIOBLANK, FB_BLANK_POWERDOWN) < 0) {
            fail(b, "panel powerdown"); return 0;
        }
        if (!b->powered) { b->panel_on = false; panel_attribute_write(BL_POWER, FB_BLANK_POWERDOWN); }
    } else {
        b->completed++;
        struct timespec when; clock_gettime(CLOCK_MONOTONIC, &when);
        struct wlr_output_event_present event = { .commit_seq=b->commit_seq,
            .presented=true, .when=when, .seq=b->completed, .refresh=16666667,
            .flags=WLR_OUTPUT_PRESENT_HW_COMPLETION };
        wlr_log(WLR_DEBUG, "DECON complete seq=%u applied=%u at=%"PRId64,
            b->commit_seq, b->output.commit_seq, monotonic_ms());
        wlr_output_send_present(&b->output, &event);
        /* Keep the command-mode DECON latched on the just-presented page. The
         * S3CFB_WIN_CONFIG accepted a window only because the controller is
         * live; a lightweight FBIOGET/PAN (offset 0, no full mode reset) keeps
         * it from re-entering runtime suspend between transactions. */
        if (b->powered && !b->failed) {
            struct fb_var_screeninfo v;
            if (ioctl(b->fb, FBIOGET_VSCREENINFO, &v) < 0 ||
                ioctl(b->fb, FBIOPAN_DISPLAY, &v) < 0)
                wlr_log_errno(WLR_ERROR, "DECON post-submit pan latch");
        }
        if (b->powered && b->generation && b->pending_generation == b->generation &&
                b->pending_wake == b->wake && !b->black_needed && b->wake_pending) {
            panel_attribute_write(BL_POWER, FB_BLANK_UNBLANK);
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
    if (enabled) {
        decon_assert_on(b, "set_power on");
        b->panel_on = true;
        wlr_output_update_needs_frame(out);
    }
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
        if (!b->panel_on) wlr_nuxel_decon_set_power(out, true);
        if (b->failed) return false;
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
    /* Stop scanout before releasing the swapchain and physical ownership.
     * Samsung's disable flushes the update worker and retires its DMA-BUFs. */
    if (b->panel_on && ioctl(b->fb, FBIOBLANK, FB_BLANK_POWERDOWN) < 0)
        wlr_log_errno(WLR_ERROR, "DECON teardown powerdown");
    panel_attribute_write(BL_POWER, FB_BLANK_POWERDOWN);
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
    b->fb=b->owner=b->retire=b->release=-1; b->loop=loop; b->brightness=128;
    b->owner=nuxel_display_acquire("/run/nuxel-fb-owner.lock");
    if (b->owner < 0) goto error;
    b->fb=open("/dev/fb0", O_RDWR | O_CLOEXEC);
    if (b->fb < 0) goto error;
    struct fb_var_screeninfo v;
    if (ioctl(b->fb, FBIOGET_VSCREENINFO, &v) < 0 || v.xres != PANEL_W || v.yres != PANEL_H) goto error;
    /* Samsung's scale is 0..48600, not 0..255. An off outgoing owner must
     * not make wake restore 128 (nearly dark on this panel). Default to half
     * the panel max, then only adopt the current brightness if it is a
     * plausible Samsung-panel value (>255: a 0..255-scale leftover like 128
     * is near-black on this panel and must never be trusted). */
    FILE *f=fopen(MAX_BRIGHTNESS,"re");
    if (f) { int n; if (fscanf(f,"%d",&n)==1 && n>1) b->brightness=n/2; fclose(f); }
    f=fopen(BRIGHTNESS,"re");
    if (f) { int n; if (fscanf(f,"%d",&n)==1 && n>255) b->brightness=n; fclose(f); }
    /* The outgoing fbdev owner may power the panel down. Brightness does not
     * unblank DECON: OFF WIN_CONFIG used to return a synthetic signalled fence
     * without scanning out. Complete power-on before starting any fence timer. */
    brightness_write(0);
    decon_pm_hold();
    if (ioctl(b->fb, FBIOBLANK, FB_BLANK_UNBLANK) < 0) goto error;
    /* Establish continuous scanout before any frame fence timer is armed. */
    {
        struct fb_var_screeninfo v;
        memset(&v, 0, sizeof v);
        if (ioctl(b->fb, FBIOGET_VSCREENINFO, &v) < 0) goto error;
        v.activate = FB_ACTIVATE_NOW; v.xoffset = 0; v.yoffset = 0;
        if (ioctl(b->fb, FBIOPUT_VSCREENINFO, &v) < 0) goto error;
        if (ioctl(b->fb, FBIOPAN_DISPLAY, &v) < 0) goto error;
    }
    b->powered=true; b->panel_on=true; b->wake_pending=true; b->black_needed=true;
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
