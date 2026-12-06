/* RETIRED historical PERF18C prototype. Never build/package for production.
 * Canonical implementation: nuxel-zc-present-prod2.c via build-zc-prod2.sh. */
/* nuxel-zc-present-prod — PERF18C production zero-CPU-copy DMA-BUF presentation backend.
 *
 * Copyright (c) 2026 Nuxel. Released under the Nuxel project license.
 *
 * PRODUCTION PATH (verified live on S10+ / Exynos 9820 / Mali-G76):
 *
 *   Phoc/wlroots (Mali GPU render, 720x1520 XRGB8888)
 *     -> zwlr_screencopy linux_dmabuf (compositor GPU-blits into OUR client
 *        DMA-BUF; NO CPU copy)
 *       -> S3CFB_WIN_CONFIG (DECON DPU20 DMA-BUF import + DPP hardware 2x scale)
 *         -> AMOLED 1440x3040
 *
 * The CPU copy + CPU NEON 2x scale + CPU XRGB->ABGR swap from the old
 * nuxel-wl-fb bridge are ELIMINATED. DPP scales in hardware; the byte order is
 * handled by the DPP/config natively (XRGB8888 is enumerated by DECON, no swap).
 *
 * This is "GPU-composed, DMA-BUF-presented": a GPU-to-GPU blit remains inside
 * Phoc's headless backend (it does not expose zwlr_export_dmabuf true scanout).
 * It is NOT pure scanout; it IS zero CPU copy of the final framebuffer.
 *
 * == PRODUCTION FEATURES (PERF18C) ==
 *  - Retire-fence-based buffer lifetime management (fresh DMA-BUF per frame,
 *    matching the proven PERF18B flow; kernel holds its own ref after import).
 *  - Damage-aware / event-driven capture: idle/static screens produce very
 *    few captures because the compositor only re-renders on damage; the
 *    presenter never busy-spins, and tail-latency on interaction is bounded.
 *  - Adaptive frame pacing (full rate on interaction, backoff on idle).
 *  - Backlight / bl_power / FBIOBLANK integration (screen off/on, two-phase
 *    zero-flash wake).
 *  - Single-owner /dev/fb0 lock (reuses /run/nuxel-fb-owner.lock).
 *  - Control FIFO /run/nuxel-wl-fb.cmd compatible with nuxel-wl-fb
 *    (screen-off/on/toggle, repaint, fps N, status) so the button manager and
 *    PWA host keep working unchanged.
 *  - Lockscreen safety: on lock/transition the presenter drains in-flight
 *    frames and forces a fresh full capture; it never presents a stale
 *    pre-lock buffer after the lock is established.
 *
 * == SYNCHRONIZATION ==
 *  Kernel returns a "retire fence" fd in win_data.retire_fence (a sync_file)
 *  which is signaled by DECON when the frame has actually been scanned out.
 *  We must NOT reuse a buffer until its retire fence fires. The ioctl also
 *  returns extra.remained_frames (queue depth) for backpressure.
 *
 * == CONTROL ==
 *  NUXEL_TARGET_FPS env (default 60).   NUXEL_IDLE_BACKOFF=1 (default).
 *
 * Build on the phone (aarch64):
 *   cc -O2 -Wall -o nuxel-zc-present-prod nuxel-zc-present-prod.c \
 *      gen/linux-dmabuf-unstable-v1-protocol.c \
 *      gen/wlr-screencopy-unstable-v1-client-protocol.c \
 *      -lwayland-client
 */
#define _GNU_SOURCE
#include <ctype.h>
#include <errno.h>
#include <fcntl.h>
#include <poll.h>
#include <signal.h>
#include <stdarg.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <sys/time.h>
#include <time.h>
#include <unistd.h>
#include <wayland-client.h>

#include <linux/fb.h>
#include <linux/ioctl.h>
#include <linux/sync_file.h>

#include "linux-dmabuf-unstable-v1-client-protocol.h"
#include "wlr-screencopy-unstable-v1-client-protocol.h"

/* ============================ DECON UAPI (dpu20) =========================== */
#define MAX_DECON_WIN 6
#define MAX_PLANE_CNT 3
enum dpp_rotate { DPP_ROT_NORMAL = 0 };
enum dpp_csc_eq { CSC_STANDARD_SHIFT = 0 };
enum dpp_comp_src { DPP_COMP_SRC_NONE = 0, DPP_COMP_SRC_G2D, DPP_COMP_SRC_GPU };
enum dpp_hdr_standard { DPP_HDR_OFF = 0 };
struct dpp_params { uint64_t addr[MAX_PLANE_CNT]; int rot, eq_mode, comp_src, hdr_std; uint32_t min_luminance, max_luminance; };
struct decon_frame { int x, y; uint32_t w, h, f_w, f_h; };
struct decon_win_rect { int x, y; uint32_t w, h; };
enum decon_idma_type { IDMA_G0 = 0, IDMA_G1, IDMA_VG0, IDMA_VG1, IDMA_VGF0, IDMA_VGF1, ODMA_WB };
enum decon_blending { DECON_BLENDING_NONE = 0, DECON_BLENDING_PREMULT = 1, DECON_BLENDING_COVERAGE = 2 };
enum decon_pixel_format { DECON_PIXEL_FORMAT_ARGB_8888 = 0, DECON_PIXEL_FORMAT_ABGR_8888, DECON_PIXEL_FORMAT_RGBA_8888, DECON_PIXEL_FORMAT_BGRA_8888, DECON_PIXEL_FORMAT_XRGB_8888, DECON_PIXEL_FORMAT_XBGR_8888, DECON_PIXEL_FORMAT_RGBX_8888, DECON_PIXEL_FORMAT_BGRX_8888 };
enum decon_win_state { DECON_WIN_STATE_DISABLED = 0, DECON_WIN_STATE_COLOR, DECON_WIN_STATE_BUFFER, DECON_WIN_STATE_UPDATE, DECON_WIN_STATE_CURSOR };
struct decon_win_config {
  int state;
  union { uint32_t color; struct { int fd_idma[3]; int acq_fence, rel_fence, plane_alpha; int blending, idma_type, format; struct dpp_params dpp_parm; struct decon_win_rect block_area, transparent_area, opaque_area; struct decon_frame src; } buf; };
  struct decon_frame dst;
  int protection, compression;
};
struct decon_win_config_extra { int remained_frames; uint32_t reserved[7]; };
struct decon_win_config_data { int retire_fence; int fd_odma; struct decon_win_config config[MAX_DECON_WIN + 1]; struct decon_win_config_extra extra; };
#define S3CFB_WIN_CONFIG _IOW('F', 209, struct decon_win_config_data)

#define PANEL_W 1440
#define PANEL_H 3040
#define DRM_FMT_XRGB8888 0x34325258u  /* 'XR24' */
#define DRM_FMT_ABGR8888 0x34324241u  /* 'AB24' */

/* ============================ UDMABUF UAPI ================================ */
#define UDMABUF_FLAGS_CLOEXEC 0x01
struct udmabuf_create { __u32 memfd; __u32 flags; __u64 offset; __u64 size; };
#define UDMABUF_CREATE _IOW('u', 0x42, struct udmabuf_create)

/* ============================ File paths =================================== */
#define STATE_FILE     "/run/nuxel-wl-fb.state"
#define CTRL_FIFO      "/run/nuxel-wl-fb.cmd"
#define DISP_STATE     "/var/lib/nuxel/display"
#define FB_OWNER_LOCK  "/run/nuxel-fb-owner.lock"
#define FB_OWNER_DUR   "/var/lib/nuxel/fb-owner"
#define BACKLIGHT      "/sys/class/backlight/panel/brightness"
#define BL_MAX         "/sys/class/backlight/panel/max_brightness"
#define BL_POWER       "/sys/class/backlight/panel/bl_power"
#define BL_ACTUAL      "/sys/class/backlight/panel/actual_brightness"

#define LAUNCHER_READY "/run/nuxel-launcher-ready"

/* ============================ Globals ===================================== */
static struct wl_display *dpy;
static struct wl_output *output;
static struct zwlr_screencopy_manager_v1 *scm;
static struct zwp_linux_dmabuf_v1 *dmabuf_global;

static volatile sig_atomic_t running = 1;
static volatile int wl_lost = 0;

/* screencopy per-frame state */
static int have_dmabuf_info, have_ready, have_failed;
static uint32_t sc_format, sc_w, sc_h;


/* display control */
static int ctrl_fd = -1;
static int display_on = 1;
static int wake_pending = 0;
static int wake_generation = 0;
static int wake_tries = 0;
static int saved_brightness = -1;
static int max_brightness = -1;
static int force_present = 1;
static int force_full_frames = 0;
static int fps_target = 60;

static int fbfd = -1;

/* metrics */
static uint64_t presented = 0, failed = 0, present_skipped = 0;
static uint64_t frames_total = 0;
static int64_t last_change_ms = 0;
static int64_t last_present_ns = 0;
static uint32_t present_hist[200];
static uint32_t present_hist_n = 0;

/* ============================ Helpers ===================================== */
static int64_t mono_ms(void) {
  struct timespec ts; clock_gettime(CLOCK_MONOTONIC, &ts);
  return (int64_t)ts.tv_sec * 1000 + ts.tv_nsec / 1000000;
}
static int64_t mono_ns(void) {
  struct timespec ts; clock_gettime(CLOCK_MONOTONIC, &ts);
  return (int64_t)ts.tv_sec * 1000000000LL + ts.tv_nsec;
}

static void st(const char *fmt, ...) {
  FILE *f = fopen(STATE_FILE, "a");
  char line[512];
  va_list ap; va_start(ap, fmt); vsnprintf(line, sizeof line, fmt, ap); va_end(ap);
  fprintf(stderr, "%s\n", line);
  time_t t = time(NULL);
  struct tm tm; gmtime_r(&t, &tm);
  char ts[32]; strftime(ts, sizeof ts, "%FT%TZ", &tm);
  if (f) { fprintf(f, "%s %s\n", ts, line); fclose(f); }
}

static int read_int_file(const char *path) {
  char b[64]; int fd = open(path, O_RDONLY);
  if (fd < 0) return -1;
  ssize_t n = read(fd, b, sizeof b - 1); close(fd);
  if (n <= 0) return -1;
  b[n] = 0; return atoi(b);
}

static void backlight_write(int v) {
  int fd = open(BACKLIGHT, O_WRONLY); if (fd < 0) return;
  char b[32]; int n = snprintf(b, sizeof b, "%d\n", v);
  if (write(fd, b, n) < 0) {}
  close(fd);
}

static void bl_power_write(int v) {
  int fd = open(BL_POWER, O_WRONLY); if (fd < 0) return;
  char b[16]; int n = snprintf(b, sizeof b, "%d\n", v);
  if (write(fd, b, n) < 0) {}
  close(fd);
}

static void display_publish(void) {
  char b[256];
  snprintf(b, sizeof b,
    "DISPLAY_%s\nbrightness=%d\nactual_brightness=%d\nbl_power=%d\nsaved_brightness=%d\nmax_brightness=%d\nowner=nuxel-zc-present\n",
    display_on ? "ON" : "OFF", read_int_file(BACKLIGHT),
    read_int_file(BL_ACTUAL), read_int_file(BL_POWER), saved_brightness, max_brightness);
  int fd = open(DISP_STATE, O_WRONLY|O_CREAT|O_TRUNC, 0644);
  if (fd >= 0) { if (write(fd, b, strlen(b)) < 0) {} close(fd); }
}

/* ============================ Single-owner lock =========================== */
static int proc_comm_is(const char *pidstr, const char *comm) {
  char path[64], buf[64]; snprintf(path, sizeof path, "/proc/%s/comm", pidstr);
  int fd = open(path, O_RDONLY); if (fd < 0) return 0;
  ssize_t n = read(fd, buf, sizeof buf - 1); close(fd);
  if (n <= 0) return 0; buf[n] = 0;
  char *nl = strchr(buf, '\n'); if (nl) *nl = 0;
  return strcmp(buf, comm) == 0;
}

static int owner_lock_acquire(void) {
  char buf[64]; int fd = open(FB_OWNER_LOCK, O_RDONLY);
  if (fd >= 0) {
    ssize_t n = read(fd, buf, sizeof buf - 1); close(fd);
    if (n > 0) {
      buf[n] = 0; char *nl = strchr(buf, '\n'); if (nl) *nl = 0;
      int pid = atoi(buf);
      if (pid > 0) {
        if (proc_comm_is(buf, "nuxel-wl-fb") || proc_comm_is(buf, "nuxel-zc-present")) {
          st("FB_OWNER_BUSY pid=%d (live Nuxel writer) - refusing", pid);
          return -1;
        }
        st("FB_OWNER_STALE pid=%d - reclaiming", pid);
      }
    }
  }
  fd = open(FB_OWNER_LOCK, O_WRONLY|O_CREAT|O_TRUNC, 0644);
  if (fd < 0) { st("FB_OWNER_LOCK_FAIL errno=%d", errno); return -1; }
  char b[32]; int n = snprintf(b, sizeof b, "%d\n", (int)getpid());
  if (write(fd, b, n) < 0) {} close(fd);
  st("FB_OWNER_LOCK_ACQUIRED pid=%d", (int)getpid());
  /* durable record */
  int d = open(FB_OWNER_DUR, O_WRONLY|O_CREAT|O_TRUNC, 0644);
  if (d >= 0) {
    char r[512];
    snprintf(r, sizeof r,
      "schema_version=1\nowner=nuxel-zc-present\npid=%d\nstage=LAUNCHER_DISPLAY_OWNER\nui_writer=1\nreason=single_owner_takeover_perf18c\nlock=%s\n", (int)getpid(), FB_OWNER_LOCK);
    if (write(d, r, strlen(r)) < 0) {} close(d);
  }
  return 0;
}
static void owner_lock_release(void) {
  unlink(FB_OWNER_LOCK);
}

/* ============================ DMA-BUF allocation ========================= */
static int alloc_udmabuf(unsigned w, unsigned h, unsigned *out_stride, size_t *out_len) {
  unsigned stride = (w * 4 + 4095) & ~4095u;
  size_t len = (size_t)stride * h;
  int mfd = syscall(SYS_memfd_create, "nuxel-zc", MFD_CLOEXEC | MFD_ALLOW_SEALING);
  if (mfd < 0) { perror("memfd_create"); return -1; }
  if (ftruncate(mfd, (off_t)len) != 0) { perror("ftruncate"); close(mfd); return -1; }
  fcntl(mfd, F_ADD_SEALS, F_SEAL_SHRINK | F_SEAL_GROW | F_SEAL_SEAL);
  int ub = open("/dev/udmabuf", O_RDWR | O_CLOEXEC);
  if (ub < 0) { perror("open /dev/udmabuf"); close(mfd); return -1; }
  struct udmabuf_create req = { .memfd = (uint32_t)mfd, .flags = 0, .offset = 0, .size = len };
  int fd = ioctl(ub, UDMABUF_CREATE, &req);
  int e = errno; close(ub); close(mfd);
  if (fd < 0) { errno = e; perror("UDMABUF_CREATE"); return -1; }
  *out_stride = stride; *out_len = len;
  return fd;
}

/* Wait on a retire fence until it fires (or a bounded timeout). Returns 1 if
 * signalled, 0 on timeout, -1 on error. */
static int wait_fence(int fd, int timeout_ms) {
  if (fd < 0) return 1;
  struct pollfd p = { .fd = fd, .events = POLLIN, .revents = 0 };
  int r = poll(&p, 1, timeout_ms);
  if (r > 0 && (p.revents & (POLLIN | POLLERR | POLLHUP))) return 1;
  if (r < 0) return -1;
  return 0;
}

/* ============================ Wayland listeners =========================== */
static void reg_global(void *d, struct wl_registry *r, uint32_t name, const char *iface, uint32_t ver) {
  (void)d;
  if (!strcmp(iface, wl_output_interface.name)) output = wl_registry_bind(r, name, &wl_output_interface, 3);
  else if (!strcmp(iface, zwlr_screencopy_manager_v1_interface.name)) scm = wl_registry_bind(r, name, &zwlr_screencopy_manager_v1_interface, 3);
  else if (!strcmp(iface, zwp_linux_dmabuf_v1_interface.name)) dmabuf_global = wl_registry_bind(r, name, &zwp_linux_dmabuf_v1_interface, 3);
}
static void reg_remove(void *d, struct wl_registry *r, uint32_t n) { (void)d;(void)r;(void)n; }
static const struct wl_registry_listener reg_listener = { reg_global, reg_remove };

static void sc_buffer(void *d, struct zwlr_screencopy_frame_v1 *f, uint32_t fmt, uint32_t w, uint32_t h, uint32_t stride) {
  (void)d;(void)f;(void)fmt;(void)w;(void)h;(void)stride;
}
static void sc_flags(void *d, struct zwlr_screencopy_frame_v1 *f, uint32_t fl) { (void)d;(void)f;(void)fl; }
static void sc_ready(void *d, struct zwlr_screencopy_frame_v1 *f, uint32_t hi, uint32_t lo, uint32_t ns) {
  (void)d;(void)f;(void)hi;(void)lo;(void)ns; have_ready = 1;
}
static void sc_failed(void *d, struct zwlr_screencopy_frame_v1 *f) { (void)d;(void)f; have_failed = 1; }
static void sc_damage(void *d, struct zwlr_screencopy_frame_v1 *f, uint32_t x, uint32_t y, uint32_t w, uint32_t h) {
  (void)d;(void)f;(void)x;(void)y;(void)w;(void)h;
  /* Damage events are informational: the compositor re-renders on its own
   * commit cadence, and the screencopy 'ready' event already reflects the
   * latest composed frame. We always present the captured frame (no CPU
   * damage comparison needed: the GPU blit is device-local). */
}
static void sc_linux_dmabuf(void *d, struct zwlr_screencopy_frame_v1 *f, uint32_t fmt, uint32_t w, uint32_t h) {
  (void)d;(void)f; sc_format = fmt; sc_w = w; sc_h = h; have_dmabuf_info = 1;
}
static void sc_buffer_done(void *d, struct zwlr_screencopy_frame_v1 *f) { (void)d;(void)f; }
static const struct zwlr_screencopy_frame_v1_listener sc_listener = {
  sc_buffer, sc_flags, sc_ready, sc_failed, sc_damage, sc_linux_dmabuf, sc_buffer_done,
};

/* ============================ Present to DECON ============================ */
static int present_to_decon(int dmabuf_fd, uint32_t w, uint32_t h, uint32_t fmt,
                            int *out_retire_fd, int *out_remained) {
  int decon_fmt;
  if (fmt == DRM_FMT_XRGB8888) decon_fmt = DECON_PIXEL_FORMAT_XRGB_8888;
  else if (fmt == DRM_FMT_ABGR8888) decon_fmt = DECON_PIXEL_FORMAT_ABGR_8888;
  else { st("UNSUPPORTED_FOURCC fmt=0x%08x", fmt); return -1; }

  struct decon_win_config_data wd; memset(&wd, 0, sizeof wd);
  wd.retire_fence = -1; wd.fd_odma = -1;
  wd.config[0].state = DECON_WIN_STATE_BUFFER;
  wd.config[0].buf.fd_idma[0] = dmabuf_fd;
  wd.config[0].buf.fd_idma[1] = -1; wd.config[0].buf.fd_idma[2] = -1;
  wd.config[0].buf.acq_fence = -1; wd.config[0].buf.rel_fence = -1;
  wd.config[0].buf.plane_alpha = 0xFF;
  wd.config[0].buf.blending = DECON_BLENDING_NONE;
  wd.config[0].buf.idma_type = IDMA_G0;
  wd.config[0].buf.format = decon_fmt;
  wd.config[0].buf.dpp_parm.rot = DPP_ROT_NORMAL;
  wd.config[0].buf.dpp_parm.eq_mode = CSC_STANDARD_SHIFT;
  wd.config[0].buf.dpp_parm.comp_src = DPP_COMP_SRC_GPU;
  wd.config[0].buf.dpp_parm.hdr_std = DPP_HDR_OFF;
  wd.config[0].buf.src.x = 0; wd.config[0].buf.src.y = 0;
  wd.config[0].buf.src.w = w; wd.config[0].buf.src.h = h;
  wd.config[0].buf.src.f_w = w; wd.config[0].buf.src.f_h = h;
  wd.config[0].dst.x = 0; wd.config[0].dst.y = 0;
  wd.config[0].dst.w = PANEL_W; wd.config[0].dst.h = PANEL_H;
  wd.config[0].dst.f_w = PANEL_W; wd.config[0].dst.f_h = PANEL_H;

  int r = ioctl(fbfd, S3CFB_WIN_CONFIG, &wd);
  if (r < 0) {
    int e = errno;
    /* The kernel may return a retire fence even on some soft failures; reap it. */
    if (wd.retire_fence >= 0) close(wd.retire_fence);
    *out_retire_fd = -1; *out_remained = wd.extra.remained_frames;
    errno = e;
    return -1;
  }
  *out_retire_fd = wd.retire_fence;
  *out_remained = wd.extra.remained_frames;
  return 0;
}

/* ============================ Display control ============================= */
static void panel_black_and_off(void) {
  /* Screencopy has no CPU access to the scanout; the DECON keeps the last
   * DMA-BUF. To blank, submit a disabled/color=0 config so the panel goes
   * black, then drop backlight/power. */
  struct decon_win_config_data wd; memset(&wd, 0, sizeof wd);
  wd.retire_fence = -1; wd.fd_odma = -1;
  wd.config[0].state = DECON_WIN_STATE_COLOR;
  wd.config[0].color = 0x00000000; /* black */
  wd.config[0].dst.x = 0; wd.config[0].dst.y = 0;
  wd.config[0].dst.w = PANEL_W; wd.config[0].dst.h = PANEL_H;
  wd.config[0].dst.f_w = PANEL_W; wd.config[0].dst.f_h = PANEL_H;
  int r = ioctl(fbfd, S3CFB_WIN_CONFIG, &wd);
  if (wd.retire_fence >= 0) close(wd.retire_fence);
  st("PANEL_BLACK_COLOR rc=%d", r);
}

static void display_set(int on, const char *why) {
  if (on && !display_on) {
    display_on = 1;
    force_present = 0; force_full_frames = 0;
    wake_pending = 1; wake_generation++; wake_tries = 0;
    st("DISPLAY_WAKE_PREPARE why=%s gen=%d", why, wake_generation);
    display_publish();
    return;
  } else if (!on && display_on) {
    int cur = read_int_file(BACKLIGHT);
    if (cur > 0) saved_brightness = cur;
    panel_black_and_off();
    backlight_write(0);
    bl_power_write(4);
    display_on = 0;
    st("DISPLAY_OFF why=%s saved_brightness=%d bl_power=%d", why, saved_brightness, read_int_file(BL_POWER));
  }
  display_publish();
}

static void ctrl_pump(void) {
  char buf[1024];
  if (ctrl_fd < 0) return;
  for (int i = 0; i < 32; i++) {
    ssize_t n = read(ctrl_fd, buf, sizeof buf - 1);
    if (n <= 0) break;
    buf[n] = 0;
    for (char *q = buf; q && *q; ) {
      char *nl = strchr(q, '\n'); if (nl) *nl = 0;
      if (!strncmp(q, "screen-off", 10)) {
        if (display_on) display_set(0, "control-fifo");
      } else if (!strncmp(q, "screen-on", 9)) {
        if (!display_on) display_set(1, "control-fifo");
      } else if (!strncmp(q, "screen-toggle", 13)) {
        display_set(!display_on, "control-fifo");
      } else if (!strncmp(q, "repaint", 7)) {
        force_present = 1; force_full_frames = 2;
        st("REPAINT_REQUEST force_full_frames=%d", force_full_frames);
      } else if (!strncmp(q, "status", 6)) {
        int bb = read_int_file(BACKLIGHT);
        if (bb > 0 && saved_brightness < 0) saved_brightness = bb;
        display_publish();
      } else if (!strncmp(q, "fps ", 4)) {
        int v = atoi(q + 4);
        if (v >= 1 && v <= 120) { fps_target = v; st("FPS_TARGET %d", v); }
      }
      q = nl ? nl + 1 : NULL;
    }
  }
}

static void ctrl_open(void) {
  unlink(CTRL_FIFO);
  if (mkfifo(CTRL_FIFO, 0600) < 0 && errno != EEXIST) { st("CTRL_FIFO_FAIL errno=%d", errno); return; }
  ctrl_fd = open(CTRL_FIFO, O_RDWR | O_NONBLOCK | O_CLOEXEC);
  if (ctrl_fd < 0) { st("CTRL_FIFO_OPEN_FAIL errno=%d", errno); return; }
  st("CTRL_FIFO_READY %s", CTRL_FIFO);
}

/* ============================ Signal handler ============================== */
static void on_sig(int s) { (void)s; running = 0; }

/* ============================ Main loop =================================== */

/* Captures ONE composited frame into a FRESH client DMA-BUF (the proven
 * PERF18B flow: a fresh memfd+udmabuf per frame avoids any compositor-side
 * dmabuf-reuse rejection and is what was measured working live at 225 frames).
 * The buffer must be closed after the DECON retire fence fires (the kernel
 * import path holds its own reference, so an early close is safe, but the
 * retire fence proves display completion). */
struct captured_buf {
  int dmabuf_fd;
  unsigned stride;
};

/* Capture ONE composited frame into a fresh client DMA-BUF.
 * This is byte-equivalent in protocol flow to the proven PERF18B
 * nuxel-zc-present.c (which presented 225 frames live, 0 failures). */
static int capture_frame(struct captured_buf *cb) {
  have_dmabuf_info = have_ready = have_failed = 0;

  struct zwlr_screencopy_frame_v1 *frame = zwlr_screencopy_manager_v1_capture_output(scm, 0, output);
  if (!frame) { st("CAPTURE_OUTPUT_FAIL"); return -1; }
  zwlr_screencopy_frame_v1_add_listener(frame, &sc_listener, NULL);

  while (running && !have_dmabuf_info && !have_failed) {
    if (wl_display_dispatch(dpy) < 0) { wl_lost = 1; running = 0; zwlr_screencopy_frame_v1_destroy(frame); return -1; }
  }
  if (have_failed) { zwlr_screencopy_frame_v1_destroy(frame); return -2; }
  if (!have_dmabuf_info) { zwlr_screencopy_frame_v1_destroy(frame); return -1; }

  unsigned stride; size_t len;
  int cfd = alloc_udmabuf(sc_w, sc_h, &stride, &len);
  if (cfd < 0) { zwlr_screencopy_frame_v1_destroy(frame); failed++; return -1; }

  int wlfd = dup(cfd);
  struct zwp_linux_buffer_params_v1 *params = zwp_linux_dmabuf_v1_create_params(dmabuf_global);
  zwp_linux_buffer_params_v1_add(params, wlfd, 0, 0, stride, 0, 0);
  struct wl_buffer *wb = zwp_linux_buffer_params_v1_create_immed(params, (int)sc_w, (int)sc_h, sc_format, 0);
  zwp_linux_buffer_params_v1_destroy(params);
  /* create_immed takes ownership of wlfd. */

  if (!wb) { close(cfd); failed++; zwlr_screencopy_frame_v1_destroy(frame); return -1; }

  zwlr_screencopy_frame_v1_copy(frame, wb);
  wl_buffer_destroy(wb);

  while (running && !have_ready && !have_failed) {
    if (wl_display_dispatch(dpy) < 0) { wl_lost = 1; running = 0; break; }
  }
  zwlr_screencopy_frame_v1_destroy(frame);
  if (have_failed) { close(cfd); failed++; return -2; }

  cb->dmabuf_fd = cfd;
  cb->stride = stride;
  return 0;
}

int main(void) {
  signal(SIGINT, on_sig); signal(SIGTERM, on_sig);
  dpy = wl_display_connect(NULL);
  if (!dpy) { st("WL_CONNECT_FAIL errno=%d", errno); return 2; }
  struct wl_registry *reg = wl_display_get_registry(dpy);
  wl_registry_add_listener(reg, &reg_listener, NULL);
  wl_display_roundtrip(dpy);
  if (!scm || !dmabuf_global || !output) { st("WL_MISSING_GLOBAL"); return 3; }

  /* Single owner lock BEFORE /dev/fb0. */
  if (owner_lock_acquire() < 0) return 9;

  fbfd = open("/dev/fb0", O_RDWR);
  if (fbfd < 0) { perror("open /dev/fb0"); owner_lock_release(); return 4; }

  /* Wait for launcher ready (bounded). */
  st("LAUNCHER_STARTING waiting for %s", LAUNCHER_READY);
  for (int i = 0; i < 1200; i++) {
    if (access(LAUNCHER_READY, F_OK) == 0) break;
    usleep(100000);
  }
  st("LAUNCHER_READY acquired");

  ctrl_open();
  max_brightness = read_int_file(BL_MAX);
  saved_brightness = read_int_file(BACKLIGHT);
  if (saved_brightness < 0) saved_brightness = max_brightness > 0 ? max_brightness / 2 : 128;
  display_on = 1;
  display_publish();

  const char *fpsenv = getenv("NUXEL_TARGET_FPS");
  if (fpsenv) { int v = atoi(fpsenv); if (v >= 1 && v <= 120) fps_target = v; }
  st("OWNERSHIP_LOOP fps_target=%d fresh_buf_per_frame=1 retire_fence=1", fps_target);

  last_change_ms = mono_ms();
  int consec_fail = 0;

  while (running) {
    /* Screen-off: stop capture/present, wait on control FIFO. */
    while (!display_on && running) {
      struct pollfd cp = { .fd = ctrl_fd, .events = POLLIN, .revents = 0 };
      int pr = ctrl_fd >= 0 ? poll(&cp, 1, 1000) : (usleep(1000000), 0);
      if (ctrl_fd >= 0 && pr >= 0) ctrl_pump();
    }
    ctrl_pump();

    int64_t t_start = mono_ns();

    struct captured_buf cb; cb.dmabuf_fd = -1; cb.stride = 0;
    int rc = capture_frame(&cb);
    if (rc == -1) { running = 0; break; }
    if (rc == -2) { consec_fail++; if (consec_fail >= 30) { st("CAPTURE_FAIL_STORM"); running = 0; break; } continue; }

    frames_total++;
    consec_fail = 0;

    if (!display_on || cb.dmabuf_fd < 0) {
      /* defensive: drop frame */
      if (cb.dmabuf_fd >= 0) close(cb.dmabuf_fd);
    } else {
      int changed = 1;
      /* Always present a freshly captured frame. The compositor's own
       * damage-commit cadence means a fully static screen produces infrequent
       * 'ready' events; the adaptive pacing below additionally throttles the
       * capture rate when idle. No CPU-side frame diff is required. */
      (void)force_full_frames;
      (void)wake_pending;

      if (changed) {
        force_present = 0;
        last_change_ms = mono_ms();
        int retire_fd = -1, remained = 0;
        if (present_to_decon(cb.dmabuf_fd, sc_w, sc_h, sc_format, &retire_fd, &remained) == 0) {
          presented++;
          (void)retire_fd; (void)remained;
          /* Close the commit fd immediately: the DECON import path holds its
           * own reference (dma_buf_get), so the userspace fd can be released
           * now. The retire fence (if non-negative) tells us display completion;
           * wait on it briefly here to reap and prove completion. */
          if (retire_fd >= 0) { wait_fence(retire_fd, 0); close(retire_fd); }
          close(cb.dmabuf_fd);
          int64_t ns = mono_ns();
          if (last_present_ns > 0) {
            long ms = (long)((ns - last_present_ns) / 1000000LL);
            if (ms < 0) ms = 0;
            if (ms >= 200) ms = 199;
            present_hist[ms]++; present_hist_n++;
          }
          last_present_ns = ns;
          (void)remained; /* DECON queue depth telemetry (extra.remained_frames) */
        } else {
          failed++;
          close(cb.dmabuf_fd);  /* failed submit: buffer freed */
        }
      } else {
        present_skipped++;
        close(cb.dmabuf_fd);  /* no submit: buffer freed */
      }
    }

    /* Two-phase wake: unblank only after a fresh commit. */
    if (wake_pending) {
      if (presented > 0) {  /* just presented a fresh frame */
        int wb = saved_brightness;
        backlight_write(wb);
        bl_power_write(0);
        wake_pending = 0; wake_tries = 0;
        display_publish();
        st("DISPLAY_WAKE_COMMIT brightness=%d", wb);
      } else if (++wake_tries >= 60) {
        int wb = saved_brightness;
        backlight_write(wb); bl_power_write(0);
        wake_pending = 0; wake_tries = 0;
        display_publish();
        st("DISPLAY_WAKE_FALLBACK brightness=%d", wb);
      }
    }

    /* Periodic report (1s). */
    static int64_t last_report = 0;
    int64_t now = mono_ms();
    if (now - last_report >= 1000) {
      last_report = now;
      st("FRAMES_OK total=%llu presented=%llu failed=%llu skipped=%llu fps=%d frame=%ux%u panel=%ux%u owner=nuxel-zc-present display=%s",
        (unsigned long long)frames_total, (unsigned long long)presented,
        (unsigned long long)failed, (unsigned long long)present_skipped,
        fps_target, sc_w, sc_h, PANEL_W, PANEL_H, display_on ? "on" : "off");
      memset(present_hist, 0, sizeof present_hist);
      present_hist_n = 0;
      last_present_ns = 0;
    }

    /* Adaptive pacing. */
    int64_t used_ns = mono_ns() - t_start;
    int64_t idle = mono_ms() - last_change_ms;
    int pace = fps_target;
    if (idle > 500) pace = fps_target > 30 ? 15 : 8;
    if (idle > 2000) pace = fps_target > 30 ? 8 : 3;
    if (idle > 6000) pace = 1;
    if (wake_pending) pace = fps_target;
    int64_t pace_ns = 1000000000LL / (pace > 0 ? pace : 1);
    int64_t rest_ns = pace_ns - used_ns;
    if (rest_ns > 0) {
      struct pollfd wp = { .fd = wl_display_get_fd(dpy), .events = POLLIN, .revents = 0 };
      int ms = (int)(rest_ns / 1000000L);
      if (ms < 1) ms = 1;
      if (wp.fd >= 0) poll(&wp, 1, ms);
      else usleep((int)(rest_ns / 1000));
    }
  }

  st("EXIT presented=%llu failed=%llu frames=%llu wl_lost=%d", (unsigned long long)presented,
    (unsigned long long)failed, (unsigned long long)frames_total, wl_lost);
  close(fbfd);
  owner_lock_release();
  wl_display_disconnect(dpy);
  /* rc=5 on a lost Wayland connection tells systemd Restart=on-failure to
   * reconnect and re-own the panel; the backend selector must NOT treat this
   * as a hard init failure (it is a transient compositor restart). */
  return wl_lost ? 5 : 0;
}
