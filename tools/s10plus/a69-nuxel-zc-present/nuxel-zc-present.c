/* Nuxel PERF18B — zero-CPU-copy display presentation backend.
 *
 * Path (confirmed live on S10+):
 *   Phoc/wlroots (Mali GPU render, 720x1520 XRGB8888)
 *     -> zwlr_screencopy linux_dmabuf (compositor GPU-copies into OUR DMA-BUF;
 *        NO CPU copy)
 *       -> S3CFB_WIN_CONFIG (DECON DPU20 DMA-BUF import + DPP hardware 2x scale)
 *         -> AMOLED 1440x3040
 *
 * CPU copy + CPU NEON 2x scale are ELIMINATED. The compositor performs a GPU
 * blit into a client DMA-BUF (udmabuf), and the DPP scales in hardware.
 *
 * Note on terminology: this is "GPU-composed, DMA-BUF-presented" (a GPU-to-GPU
 * blit remains inside the compositor because Phoc's HEADLESS backend does not
 * expose zwlr_export_dmabuf true scanout). It is NOT the pure zero-copy
 * scanout that a DRM backend would give. The CPU bridge (nuxel-wl-fb) copy is
 * genuinely removed from this path.
 */
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <sys/syscall.h>
#include <unistd.h>
#include <wayland-client.h>

#include <linux/udmabuf.h>
#include "wlr-screencopy-unstable-v1-client-protocol.h"
#include "linux-dmabuf-unstable-v1-client-protocol.h"

/* ---- DECON UAPI ---- */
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
#define DRM_FMT_XRGB8888 0x34325258u

/* ---- Wayland state ---- */
static struct wl_output *output;
static struct zwlr_screencopy_manager_v1 *scm;
static struct zwp_linux_dmabuf_v1 *dmabuf_global;

static volatile sig_atomic_t running = 1;
static void on_sig(int s) { (void)s; running = 0; }

static void reg_global(void *d, struct wl_registry *r, uint32_t name, const char *iface, uint32_t ver) {
  (void)d;
  if (!strcmp(iface, wl_output_interface.name)) output = wl_registry_bind(r, name, &wl_output_interface, 3);
  else if (!strcmp(iface, zwlr_screencopy_manager_v1_interface.name)) scm = wl_registry_bind(r, name, &zwlr_screencopy_manager_v1_interface, 3);
  else if (!strcmp(iface, zwp_linux_dmabuf_v1_interface.name)) dmabuf_global = wl_registry_bind(r, name, &zwp_linux_dmabuf_v1_interface, 3);
}
static void reg_remove(void *d, struct wl_registry *r, uint32_t n) { (void)d; (void)r; (void)n; }
static const struct wl_registry_listener reg_listener = { reg_global, reg_remove };

/* ---- screencopy frame state ---- */
static int have_dmabuf_info, have_ready, have_failed;
static uint32_t sc_format, sc_w, sc_h;

static void sc_buffer(void *d, struct zwlr_screencopy_frame_v1 *f, uint32_t fmt, uint32_t w, uint32_t h, uint32_t stride) {
  (void)d; (void)f; (void)fmt; (void)w; (void)h; (void)stride; /* SHM path not used */
}
static void sc_flags(void *d, struct zwlr_screencopy_frame_v1 *f, uint32_t fl) { (void)d; (void)f; (void)fl; }
static void sc_ready(void *d, struct zwlr_screencopy_frame_v1 *f, uint32_t hi, uint32_t lo, uint32_t ns) {
  (void)d; (void)f; (void)hi; (void)lo; (void)ns; have_ready = 1;
}
static void sc_failed(void *d, struct zwlr_screencopy_frame_v1 *f) { (void)d; (void)f; have_failed = 1; }
static void sc_damage(void *d, struct zwlr_screencopy_frame_v1 *f, uint32_t x, uint32_t y, uint32_t w, uint32_t h) {
  (void)d; (void)f; (void)x; (void)y; (void)w; (void)h;
}
static void sc_linux_dmabuf(void *d, struct zwlr_screencopy_frame_v1 *f, uint32_t fmt, uint32_t w, uint32_t h) {
  (void)d; (void)f; sc_format = fmt; sc_w = w; sc_h = h; have_dmabuf_info = 1;
}
static void sc_buffer_done(void *d, struct zwlr_screencopy_frame_v1 *f) { (void)d; (void)f; }
static const struct zwlr_screencopy_frame_v1_listener sc_listener = {
  sc_buffer, sc_flags, sc_ready, sc_failed, sc_damage, sc_linux_dmabuf, sc_buffer_done,
};

/* ---- udmabuf allocation (client DMA-BUF, GPU-copy target) ---- */
static int alloc_udmabuf(unsigned w, unsigned h, unsigned *out_stride, int *out_len) {
  unsigned stride = (w * 4 + 4095) & ~4095u; /* 4K-aligned, like nuxel-dmabuf-neg */
  size_t len = (size_t)stride * h;
  int mfd = syscall(SYS_memfd_create, "nuxel-zc", MFD_CLOEXEC | MFD_ALLOW_SEALING);
  if (mfd < 0) { perror("memfd_create"); return -1; }
  if (ftruncate(mfd, (off_t)len) != 0) { perror("ftruncate"); close(mfd); return -1; }
  fcntl(mfd, F_ADD_SEALS, F_SEAL_SHRINK | F_SEAL_GROW | F_SEAL_SEAL);
  int ub = open("/dev/udmabuf", O_RDWR | O_CLOEXEC);
  if (ub < 0) { perror("open /dev/udmabuf"); close(mfd); return -1; }
  struct udmabuf_create req = { .memfd = (uint32_t)mfd, .flags = 0, .offset = 0, .size = len };
  int fd = ioctl(ub, UDMABUF_CREATE, &req);
  int e = errno;
  close(ub); close(mfd);
  if (fd < 0) { errno = e; perror("UDMABUF_CREATE"); return -1; }
  *out_stride = stride; *out_len = (int)len;
  return fd;
}

/* Present the DMA-BUF to DECON with DPP hardware 2x scaling. */
static int present_to_decon(int fbfd, int dmabuf_fd, uint32_t w, uint32_t h, uint32_t fmt) {
  int decon_fmt;
  if (fmt == DRM_FMT_XRGB8888) decon_fmt = DECON_PIXEL_FORMAT_XRGB_8888;
  else if (fmt == 0x34324241u) decon_fmt = DECON_PIXEL_FORMAT_ABGR_8888;
  else { fprintf(stderr, "unsupported fourcc 0x%08x\n", fmt); return -1; }

  struct decon_win_config_data wd; memset(&wd, 0, sizeof(wd));
  wd.retire_fence = -1; wd.fd_odma = -1;
  wd.config[0].state = DECON_WIN_STATE_BUFFER;
  wd.config[0].buf.fd_idma[0] = dmabuf_fd;
  wd.config[0].buf.fd_idma[1] = -1; wd.config[0].buf.fd_idma[2] = -1;
  wd.config[0].buf.acq_fence = -1; wd.config[0].buf.rel_fence = -1;
  wd.config[0].buf.plane_alpha = 0xFF; wd.config[0].buf.blending = DECON_BLENDING_NONE;
  wd.config[0].buf.idma_type = IDMA_G0; wd.config[0].buf.format = decon_fmt;
  wd.config[0].buf.dpp_parm.rot = DPP_ROT_NORMAL; wd.config[0].buf.dpp_parm.eq_mode = CSC_STANDARD_SHIFT;
  wd.config[0].buf.dpp_parm.comp_src = DPP_COMP_SRC_GPU; wd.config[0].buf.dpp_parm.hdr_std = DPP_HDR_OFF;
  wd.config[0].buf.src.x = 0; wd.config[0].buf.src.y = 0;
  wd.config[0].buf.src.w = w; wd.config[0].buf.src.h = h;
  wd.config[0].buf.src.f_w = w; wd.config[0].buf.src.f_h = h;
  wd.config[0].dst.x = 0; wd.config[0].dst.y = 0;
  wd.config[0].dst.w = PANEL_W; wd.config[0].dst.h = PANEL_H;
  wd.config[0].dst.f_w = PANEL_W; wd.config[0].dst.f_h = PANEL_H;
  int r = ioctl(fbfd, S3CFB_WIN_CONFIG, &wd);
  if (r < 0) { perror("S3CFB_WIN_CONFIG"); return -1; }
  return 0;
}

int main(void) {
  signal(SIGINT, on_sig); signal(SIGTERM, on_sig);
  struct wl_display *dpy = wl_display_connect(NULL);
  if (!dpy) { perror("wl_display_connect"); return 2; }
  struct wl_registry *reg = wl_display_get_registry(dpy);
  wl_registry_add_listener(reg, &reg_listener, NULL);
  wl_display_roundtrip(dpy);
  if (!scm) { fprintf(stderr, "no screencopy manager\n"); return 3; }
  if (!dmabuf_global) { fprintf(stderr, "no linux-dmabuf global\n"); return 3; }
  if (!output) { fprintf(stderr, "no wl_output\n"); return 3; }

  int fbfd = open("/dev/fb0", O_RDWR);
  if (fbfd < 0) { perror("open /dev/fb0"); return 4; }

  uint64_t presented = 0, failed = 0;
  while (running) {
    have_dmabuf_info = have_ready = have_failed = 0;
    struct zwlr_screencopy_frame_v1 *frame = zwlr_screencopy_manager_v1_capture_output(scm, 0, output);
    if (!frame) { fprintf(stderr, "capture_output failed\n"); break; }
    zwlr_screencopy_frame_v1_add_listener(frame, &sc_listener, NULL);

    while (running && !have_dmabuf_info && !have_failed) {
      if (wl_display_dispatch(dpy) < 0) { running = 0; break; }
    }
    if (have_failed) { zwlr_screencopy_frame_v1_destroy(frame); usleep(1000); continue; }
    if (!have_dmabuf_info) { zwlr_screencopy_frame_v1_destroy(frame); break; }

    /* allocate a client DMA-BUF at the compositor resolution */
    unsigned stride; int blen;
    int cfd = alloc_udmabuf(sc_w, sc_h, &stride, &blen);
    if (cfd < 0) { zwlr_screencopy_frame_v1_destroy(frame); failed++; break; }

    /* dup the dmabuf fd: one goes to the wl_buffer, we keep cfd for DECON */
    int wlfd = dup(cfd);
    struct zwp_linux_buffer_params_v1 *params = zwp_linux_dmabuf_v1_create_params(dmabuf_global);
    zwp_linux_buffer_params_v1_add(params, wlfd, 0, 0, stride, 0, 0); /* LINEAR plane 0 */
    struct wl_buffer *wb = zwp_linux_buffer_params_v1_create_immed(params, (int)sc_w, (int)sc_h, sc_format, 0);
    zwp_linux_buffer_params_v1_destroy(params);
    /* create_immed takes ownership of wlfd; do not close it again */

    if (!wb) { close(cfd); failed++; zwlr_screencopy_frame_v1_destroy(frame); usleep(1000); continue; }

    zwlr_screencopy_frame_v1_copy(frame, wb); /* compositor GPU-copies into the DMA-BUF */
    wl_buffer_destroy(wb);

    /* wait for ready: the DMA-BUF now holds the GPU-written composited frame */
    while (running && !have_ready && !have_failed) {
      if (wl_display_dispatch(dpy) < 0) { running = 0; break; }
    }
    zwlr_screencopy_frame_v1_destroy(frame);
    if (have_failed) { close(cfd); failed++; usleep(1000); continue; }

    /* present cfd (the DMA-BUF now containing GPU-written frame) to DECON */
    if (present_to_decon(fbfd, cfd, sc_w, sc_h, sc_format) == 0) {
      presented++;
    } else {
      failed++;
    }
    close(cfd);

    if ((presented % 120) == 0)
      fprintf(stderr, "presented=%llu failed=%llu (%ux%u fmt=0x%08x)\n",
              (unsigned long long)presented, (unsigned long long)failed, sc_w, sc_h, sc_format);
    usleep(16000);
  }

  fprintf(stderr, "exiting: presented=%llu failed=%llu\n", (unsigned long long)presented, (unsigned long long)failed);
  close(fbfd);
  wl_display_disconnect(dpy);
  return 0;
}
