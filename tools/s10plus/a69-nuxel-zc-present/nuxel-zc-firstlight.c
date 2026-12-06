/* Nuxel PERF18B — zero-copy DECON DMA-BUF first-light test.
 *
 * Proves the native Samsung DECON/DPU20 window-config path can scan out a
 * user-allocated DMA-BUF (udmabuf-backed) WITHOUT any CPU copy.
 *
 * Flow:
 *   1. memfd_create + seals + /dev/udmabuf UDMABUF_CREATE -> DMA-BUF fd
 *   2. mmap the DMA-BUF and paint a full-screen ABGR8888 test pattern
 *   3. open /dev/fb0 and issue S3CFB_WIN_CONFIG with fd_idma[0] = dmabuf fd,
 *      state=DECON_WIN_STATE_BUFFER, format=DECON_PIXEL_FORMAT_ABGR_8888,
 *      idma_type=IDMA_G0, dst=1440x3040 (full panel), src=1440x3040 (1:1).
 *
 * This is isolated: it runs, presents one static frame, then returns the
 * panel to the existing owner (nuxel-wl-fb) on exit. It NEVER becomes a second
 * long-lived /dev/fb0 writer; it opens, presents, and closes.
 *
 * Build on the phone (aarch64) with:
 *   cc -O2 -Wall -o nuxel-zc-firstlight nuxel-zc-firstlight.c
 */
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <sys/syscall.h>
#include <unistd.h>

#include <linux/fb.h>
#include <linux/ioctl.h>

/* --- udmabuf UAPI (backported to 4.14; matches patch 0005) --- */
#define UDMABUF_FLAGS_CLOEXEC 0x01
struct udmabuf_create { __u32 memfd; __u32 flags; __u64 offset; __u64 size; };
#define UDMABUF_CREATE _IOW('u', 0x42, struct udmabuf_create)

/* --- DECON UAPI subset (verbatim from dpu20/decon.h + cal_9820) --- */
#define MAX_DECON_WIN 6
#define MAX_PLANE_CNT 3

enum dpp_rotate { DPP_ROT_NORMAL = 0 };
enum dpp_csc_eq { CSC_STANDARD_SHIFT = 0 };
enum dpp_comp_src { DPP_COMP_SRC_NONE = 0, DPP_COMP_SRC_G2D, DPP_COMP_SRC_GPU };
enum dpp_hdr_standard { DPP_HDR_OFF = 0, DPP_TRANSFER_UNSPECIFIED = 0 };

struct dpp_params {
  uint64_t addr[MAX_PLANE_CNT];
  int rot;           /* enum dpp_rotate */
  int eq_mode;       /* enum dpp_csc_eq */
  int comp_src;      /* enum dpp_comp_src */
  int hdr_std;       /* enum dpp_hdr_standard */
  uint32_t min_luminance;
  uint32_t max_luminance;
};

struct decon_frame { int x, y; uint32_t w, h, f_w, f_h; };
struct decon_win_rect { int x, y; uint32_t w, h; };

enum decon_idma_type { IDMA_G0 = 0, IDMA_G1, IDMA_VG0, IDMA_VG1, IDMA_VGF0, IDMA_VGF1, ODMA_WB };
enum decon_blending { DECON_BLENDING_NONE = 0, DECON_BLENDING_PREMULT = 1, DECON_BLENDING_COVERAGE = 2 };
enum decon_pixel_format {
  DECON_PIXEL_FORMAT_ARGB_8888 = 0,
  DECON_PIXEL_FORMAT_ABGR_8888,
  DECON_PIXEL_FORMAT_RGBA_8888,
  DECON_PIXEL_FORMAT_BGRA_8888,
  DECON_PIXEL_FORMAT_XRGB_8888,
  DECON_PIXEL_FORMAT_XBGR_8888,
  DECON_PIXEL_FORMAT_RGBX_8888,
  DECON_PIXEL_FORMAT_BGRX_8888,
};

enum decon_win_state {
  DECON_WIN_STATE_DISABLED = 0,
  DECON_WIN_STATE_COLOR,
  DECON_WIN_STATE_BUFFER,
  DECON_WIN_STATE_UPDATE,
  DECON_WIN_STATE_CURSOR,
};

struct decon_win_config {
  int state;
  union {
    uint32_t color;
    struct {
      int fd_idma[3];
      int acq_fence;
      int rel_fence;
      int plane_alpha;
      int blending;
      int idma_type;
      int format;
      struct dpp_params dpp_parm;
      struct decon_win_rect block_area;
      struct decon_win_rect transparent_area;
      struct decon_win_rect opaque_area;
      struct decon_frame src;
    } buf;
  };
  struct decon_frame dst;
  int protection;
  int compression;
};

struct decon_win_config_extra { int remained_frames; uint32_t reserved[7]; };
struct decon_win_config_data {
  int retire_fence;
  int fd_odma;
  struct decon_win_config config[MAX_DECON_WIN + 1];
  struct decon_win_config_extra extra;
};

#define S3CFB_WIN_CONFIG _IOW('F', 209, struct decon_win_config_data)

#define PANEL_W 1440
#define PANEL_H 3040

static int memfd_create_impl(const char *name, unsigned int flags) {
  return syscall(SYS_memfd_create, name, flags);
}

/* Allocate an ABGR8888 DMA-BUF of panel size via udmabuf. Returns fd >=0. */
static int alloc_dmabuf_panel(uint32_t **out_map, size_t *out_len) {
  size_t stride = PANEL_W * 4;
  size_t len = stride * PANEL_H;
  int mfd = memfd_create_impl("nuxel-zc", MFD_CLOEXEC | MFD_ALLOW_SEALING);
  if (mfd < 0) { perror("memfd_create"); return -1; }
  if (ftruncate(mfd, (off_t)len) != 0) { perror("ftruncate"); close(mfd); return -1; }
  /* udmabuf requires shrink+grow seals to be absent/set: set shrink+grow only */
  fcntl(mfd, F_ADD_SEALS, F_SEAL_SHRINK | F_SEAL_GROW | F_SEAL_SEAL);
  int ub = open("/dev/udmabuf", O_RDWR | O_CLOEXEC);
  if (ub < 0) { perror("open /dev/udmabuf"); close(mfd); return -1; }
  struct udmabuf_create req = { .memfd = (uint32_t)mfd, .flags = 0, .offset = 0, .size = len };
  int fd = ioctl(ub, UDMABUF_CREATE, &req);
  int saved = errno;
  close(ub); close(mfd);
  if (fd < 0) { errno = saved; perror("UDMABUF_CREATE"); return -1; }
  void *map = mmap(NULL, len, PROT_READ | PROT_WRITE, MAP_SHARED, fd, 0);
  if (map == MAP_FAILED) { perror("mmap dmabuf"); close(fd); return -1; }
  *out_map = (uint32_t *)map;
  *out_len = len;
  return fd;
}

/* Paint a distinct ABGR8888 test pattern (top red, middle green, bottom blue,
 * with a white horizontal band) so the physical panel shows unmistakably. */
static void paint_pattern(uint32_t *px) {
  for (int y = 0; y < PANEL_H; y++) {
    uint32_t v;
    if (y < PANEL_H / 3)            v = 0xFF0000FFu; /* ABGR: R=0xFF -> red */
    else if (y < 2 * PANEL_H / 3)   v = 0xFF00FF00u; /* G=0xFF -> green */
    else                            v = 0xFFFF0000u; /* B=0xFF -> blue */
    /* white band in the middle third for readability */
    if (y > PANEL_H/3 - 40 && y < PANEL_H/3 + 40) v = 0xFFFFFFFFu;
    for (int x = 0; x < PANEL_W; x++) px[y * PANEL_W + x] = v;
  }
}

int main(int argc, char **argv) {
  uint32_t *map = NULL; size_t len = 0;
  int dfd = alloc_dmabuf_panel(&map, &len);
  if (dfd < 0) return 2;
  paint_pattern(map);
  msync(map, len, MS_SYNC);

  int fbfd = open("/dev/fb0", O_RDWR);
  if (fbfd < 0) { perror("open /dev/fb0"); close(dfd); return 3; }

  struct decon_win_config_data wd;
  memset(&wd, 0, sizeof(wd));
  memset(&wd.config[0], 0, sizeof(wd.config[0]));

  wd.retire_fence = -1;
  wd.fd_odma = -1;
  wd.config[0].state = DECON_WIN_STATE_BUFFER;
  wd.config[0].buf.fd_idma[0] = dfd;
  wd.config[0].buf.fd_idma[1] = -1;
  wd.config[0].buf.fd_idma[2] = -1;
  wd.config[0].buf.acq_fence = -1;
  wd.config[0].buf.rel_fence = -1;
  wd.config[0].buf.plane_alpha = 0xFF;
  wd.config[0].buf.blending = DECON_BLENDING_NONE;
  wd.config[0].buf.idma_type = IDMA_G0;
  wd.config[0].buf.format = DECON_PIXEL_FORMAT_ABGR_8888;
  wd.config[0].buf.dpp_parm.rot = DPP_ROT_NORMAL;
  wd.config[0].buf.dpp_parm.eq_mode = CSC_STANDARD_SHIFT;
  wd.config[0].buf.dpp_parm.comp_src = DPP_COMP_SRC_GPU;
  wd.config[0].buf.dpp_parm.hdr_std = DPP_HDR_OFF;
  /* source: full 1440x3040 (1:1, no scaling for first light) */
  wd.config[0].buf.src.x = 0; wd.config[0].buf.src.y = 0;
  wd.config[0].buf.src.w = PANEL_W; wd.config[0].buf.src.h = PANEL_H;
  wd.config[0].buf.src.f_w = PANEL_W; wd.config[0].buf.src.f_h = PANEL_H;
  wd.config[0].dst.x = 0; wd.config[0].dst.y = 0;
  wd.config[0].dst.w = PANEL_W; wd.config[0].dst.h = PANEL_H;
  wd.config[0].dst.f_w = PANEL_W; wd.config[0].dst.f_h = PANEL_H;

  printf("Issuing S3CFB_WIN_CONFIG: fd_idma[0]=%d format=ABGR_8888 idma=IDMA_G0 dst=%dx%d\n",
         dfd, PANEL_W, PANEL_H);

  int r = ioctl(fbfd, S3CFB_WIN_CONFIG, &wd);
  if (r < 0) {
    perror("S3CFB_WIN_CONFIG");
    close(fbfd); close(dfd);
    return 4;
  }
  printf("S3CFB_WIN_CONFIG OK (ret=%d). Panel should now show red/green/blue pattern.\n", r);
  printf("Holding for 5s then returning panel to owner (nuxel-wl-fb).\n");
  sleep(5);

  /* Close: returns panel to prior owner on next nuxel-wl-fb pan. */
  close(fbfd);
  munmap(map, len);
  close(dfd);
  printf("PASS: zero-copy DECON DMA-BUF first light presented + released cleanly.\n");
  return 0;
}
