/* SPDX-License-Identifier: GPL-2.0-only
 * Samsung Exynos9820 DPU20 userspace ABI, extracted from kernel
 * 73727632c863 drivers/video/fbdev/exynos/dpu20/{decon.h,cal_9820/decon_cal.h}.
 * CONFIG_EXYNOS_MCD_HDR=y, CONFIG_SUPPORT_LEGACY_FENCE=n (installed kernel #5).
 * Layout verified against that kernel's vmlinux DWARF with pahole.
 * Keep this shared by the presenter, diagnostics and native backend.
 */
#ifndef NUXEL_DECON_UAPI_H
#define NUXEL_DECON_UAPI_H
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <sys/ioctl.h>
#define MAX_DECON_WIN 6
#define MAX_PLANE_CNT 3
enum dpp_rotate { DPP_ROT_NORMAL = 0, DPP_ROT_XFLIP, DPP_ROT_YFLIP,
  DPP_ROT_180, DPP_ROT_90, DPP_ROT_90_XFLIP, DPP_ROT_90_YFLIP, DPP_ROT_270 };
enum dpp_csc_eq { CSC_STANDARD_SHIFT = 0 };
enum dpp_comp_src { DPP_COMP_SRC_NONE = 0, DPP_COMP_SRC_G2D, DPP_COMP_SRC_GPU };
enum dpp_hdr_standard { DPP_HDR_OFF = 0 };
enum decon_idma_type { IDMA_G0 = 0, IDMA_G1, IDMA_VG0, IDMA_VG1,
  IDMA_VGF0, IDMA_VGF1, ODMA_WB };
enum decon_blending { DECON_BLENDING_NONE = 0, DECON_BLENDING_PREMULT,
  DECON_BLENDING_COVERAGE };
enum decon_pixel_format { DECON_PIXEL_FORMAT_ARGB_8888 = 0,
  DECON_PIXEL_FORMAT_ABGR_8888, DECON_PIXEL_FORMAT_RGBA_8888,
  DECON_PIXEL_FORMAT_BGRA_8888, DECON_PIXEL_FORMAT_XRGB_8888,
  DECON_PIXEL_FORMAT_XBGR_8888, DECON_PIXEL_FORMAT_RGBX_8888,
  DECON_PIXEL_FORMAT_BGRX_8888 };
enum decon_win_state { DECON_WIN_STATE_DISABLED = 0, DECON_WIN_STATE_COLOR,
  DECON_WIN_STATE_BUFFER, DECON_WIN_STATE_UPDATE, DECON_WIN_STATE_CURSOR,
  DECON_WIN_STATE_MRESOL = 0x10000 };
struct dpp_params {
  uint64_t addr[MAX_PLANE_CNT];
  enum dpp_rotate rot;
  enum dpp_csc_eq eq_mode;
  enum dpp_comp_src comp_src;
  enum dpp_hdr_standard hdr_std;
  uint32_t min_luminance, max_luminance;
};
struct decon_frame { int x, y; uint32_t w, h, f_w, f_h; };
struct decon_win_rect { int x, y; uint32_t w, h; };
struct decon_win_config {
  enum decon_win_state state;
  union {
    uint32_t color;
    struct {
      int fd_idma[3], acq_fence, rel_fence, plane_alpha;
      enum decon_blending blending;
      enum decon_idma_type idma_type;
      enum decon_pixel_format format;
      struct dpp_params dpp_parm;
      struct decon_win_rect block_area, transparent_area, opaque_area;
      struct decon_frame src;
    };
  };
  struct decon_frame dst;
  bool protection, compression;
  uint32_t wcg_mode;
};
struct decon_win_config_extra { int remained_frames; uint32_t reserved[7]; };
struct decon_win_config_data {
  int retire_fence, fd_odma;
  struct decon_win_config config[MAX_DECON_WIN + 1];
  struct decon_win_config_extra extra;
};
#define S3CFB_WIN_CONFIG _IOW('F', 209, struct decon_win_config_data)
_Static_assert(sizeof(struct dpp_params) == 48, "DPU20 dpp_params ABI");
_Static_assert(sizeof(struct decon_win_config) == 200, "DPU20 window ABI");
_Static_assert(offsetof(struct decon_win_config, acq_fence) == 20, "acquire ABI");
_Static_assert(offsetof(struct decon_win_config, rel_fence) == 24, "release ABI");
_Static_assert(offsetof(struct decon_win_config, src) == 144, "source ABI");
_Static_assert(offsetof(struct decon_win_config, dst) == 168, "destination ABI");
_Static_assert(offsetof(struct decon_win_config, protection) == 192, "protection ABI");
_Static_assert(offsetof(struct decon_win_config, compression) == 193, "compression ABI");
_Static_assert(offsetof(struct decon_win_config, wcg_mode) == 196, "HDR ABI");
_Static_assert(sizeof(struct decon_win_config_data) == 1440, "WIN_CONFIG ABI");
_Static_assert(offsetof(struct decon_win_config_data, extra) == 1408, "extra ABI");
#endif
