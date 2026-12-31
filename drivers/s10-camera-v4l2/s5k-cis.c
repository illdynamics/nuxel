// SPDX-License-Identifier: GPL-2.0-only
/*
 * Samsung S5K image sensors of the Galaxy S10 (SM-G973F):
 *
 *   samsung,s5k3p9   ultra-wide rear camera, 2304x1728 @ 60 fps
 *   samsung,s5k3m3   tele rear camera, 4032x3024 and 2016x1512 @ 30 fps
 *   samsung,s5k3j1   front camera, 3648x2736 and 1824x1368 @ 30 fps
 *   samsung,s5k2l4   main rear camera (added for beyond2lte)
 *
 * Ported from s10-linux post-6.x driver to the 4.14.253 downstream kernel.
 * The register tables are externally supplied runtime data (.s5k).
 */
#include <linux/firmware.h>
#include <linux/kernel.h>
#include <linux/slab.h>
#include <linux/clk.h>
#include <linux/crypto.h>
#include <crypto/hash.h>
#include <crypto/sha.h>
#include <linux/delay.h>
#include <linux/gpio/consumer.h>
#include <linux/gpio.h>
#include <linux/i2c.h>
#include <linux/of_gpio.h>
#include <linux/module.h>
#include <linux/mux/consumer.h>
#include <linux/of.h>
#include <linux/of_device.h>
#include <linux/pinctrl/consumer.h>
#include <linux/pm_runtime.h>
#include <linux/regulator/consumer.h>
#include <linux/unaligned/be_byteshift.h>
#include <media/v4l2-ctrls.h>
#include <media/v4l2-device.h>
#include <media/v4l2-fwnode.h>
#include <media/v4l2-subdev.h>

#include "s10-compat.h"

#define S5K_REG_MODEL		0x0000
#define S5K_REG_REVISION	0x0002
#define S5K_REG_FRAME_COUNT	0x0005
#define S5K_REG_MODE_SELECT	0x0100
#define S5K_REG_COARSE_INTEG	0x0202
#define S5K_REG_ANALOG_GAIN	0x0204
/* Vendor sensor_4ha_cis_set_exposure_time: fine integration at 0x0200
 * (line_length - 0xf0), coarse at 0x0202, group-parameter hold at 0x0104. */
#define S5K_REG_FINE_INTEG	0x0200
#define S5K_REG_GROUP_HOLD	0x0104
#define S5K_REG_FRAME_LENGTH	0x0340
#define S5K_REG_PAGE		0xfcfc

#define S5K_XCLK_FREQ		26000000
#define S5K_GAIN_MIN		0x20
#define S5K_GAIN_MAX		0x200

#define S5K_DELAY		0xffff
#define S5K_BURST		0xfffe

struct s5k_reg {
	u16 reg;
	u16 val;
	u8 len;
};

struct s5k_burst {
	const u8 *data;
	size_t len;
};

struct s5k_mode {
	u32 width, height;
	u32 line_length;
	u32 frame_length;
	s64 pixel_rate;
	s64 link_freq;
	struct v4l2_rect crop;
	const struct s5k_reg *regs;
	unsigned int num_regs;
	/* Entered only by the static switch allowlist below. A mode parsed
	 * from .s5k remains available to TRY but cannot start hardware. */
	bool stream_mode;
	/* Stock module-cfg PD tail geometry (VC_IN(1)) for this mode, in
	 * sensor pixels. 0x0 means the row is PD_NONE/identity: the CSIS
	 * receiver programs CH1..CH3 as unknown-resolution identity inputs.
	 * A non-zero tail is received on VC1 and programmed into
	 * ISP_RESOL_CH1 by the receiver from the exported RO controls. */
	u32 pd_tail_w, pd_tail_h;
};

struct s5k_model {
	const char *name;
	const char *firmware_name, *firmware_sha256;
	bool has_master;
	u16 model_id;
	u16 revision;
	u32 native_width, native_height;
	/* Source-backed MIPI data lanes (0 = default 4). */
	u8 data_lanes;
	/* Optional vendor rev register override (DT rev_reg: addr, bytes, value).
	 * 0 = read the default 16-bit revision at S5K_REG_REVISION and compare
	 * the full word. The rev26 S5K4HA node declares rev_reg = <0x18 0x01
	 * 0x04>: an 8-bit read at 0x0018 that must equal 0x04. */
	u16 rev_addr;
	u8 rev_bytes;
	u8 rev_value;
	u32 mbus_code;
	u8 orientation;
	const char * const *supplies;
	unsigned int num_supplies;
	/* Optional per-supply settle delay (microseconds) in supply order. */
	const u16 *supply_delays;
	unsigned int retention_uv;
	int mux_state;
	/* Optional settle delay after selecting the sub-camera mux. */
	u16 mux_delay_us;
	bool reset_before_clk;
	/* Vendor 3M3 NORMAL ON releases the OIS MCU reset after sensor reset. */
	const char *ois_reset_node;
	/* CIS_CLK/DFTMUX pair is shared with another sensor. The name is also the
	 * physical resource class used by the driver arbitration lock. */
	bool shared_mclk;
	const char *mclk_resource;
	unsigned int exposure_min, exposure_margin;
	/* S5K4HA exposes exposure through a group-param hold with fine
	 * integration (0x0200 = line_length - 0xf0); a bare 0x0202 write is
	 * ignored by the sensor (vendor sensor_4ha_cis_set_exposure_time). */
	bool fine_integration;

	const struct s5k_reg *global;
	unsigned int num_global;
	const struct s5k_reg *master;
	unsigned int num_master;
	const struct s5k_burst *bursts;
	unsigned int num_bursts;
	const struct s5k_mode *modes;
	unsigned int num_modes;
};

#include "s5k-fw.h"
#include "s5k-fw-manifest.h"

#define S5K_MBUS_CODE		MEDIA_BUS_FMT_SGRBG10_1X10

static const char * const s5k3p9_supplies[] = {
	"pre", "avdd", "dvdd", "iovdd", "vtio",
};
static const char * const s5k3m3_supplies[] = {
	"pre", "avdd", "dvdd",
	"VDDAF_2.8V_SUB", "VDD_VM_2.8V_OIS", "VDDD_1.8V_OIS",
	"VDDIO_1.8V_CAM", "VDDIO_1.8V_FRONTSUB", "iovdd",
};
/* Stock fimc-is-device-module-3m3.c NORMAL ON settle delays (us), one per
 * entry above: PB02 0, VDDA 0, VDDD 0, VDDAF 2000, VM_OIS 100, VDDD_OIS 0,
 * VDDIO_CAM 100, VDDIO_FRONTSUB 100, VDDIO_SUB 100. */
static const u16 s5k3m3_supply_delays[] = {
	0, 0, 0, 2000, 100, 0, 100, 100, 100,
};
/* Stock fimc-is-device-module-3j1.c NORMAL ON (rev26 power_seq_id = 1):
 * PB02 -> subcam_sel high -> VDDA_2.8V_SUB -> VDDD_1.05V_SUB -> VDDA_2.95V_VT
 * -> VDDD_1.05V_VT -> VDDIO_1.8V_VT -> VDDIO_1.8V_FRONTSUB -> VDDIO_1.8V_SUB
 * -> on_i2c -> MCLK -> sen_rst high. The four node-phandle rails are first;
 * the five remaining are the vendor-only typeless rails (by-name, fail-closed
 * on a dummy) shared with the 3M3 front-sub power contract. */
static const char * const s5k3j1_supplies[] = {
	"pre", "avdd", "iovdd", "dvdd",
	"VDDA_2.95V_VT", "VDDD_1.05V_VT", "VDDIO_1.8V_VT",
	"VDDIO_1.8V_FRONTSUB", "VDDIO_1.8V_SUB",
};
/* Per-rail settle delays (us): PB02 0, VDDA 0, VDDIO 0, VDDD 0, VDDA_VT 2000,
 * VDDD_VT 100, VDDIO_VT 0, VDDIO_FRONTSUB 100, VDDIO_SUB 100. */
static const u16 s5k3j1_supply_delays[] = {
	0, 0, 0, 0, 2000, 100, 0, 100, 100,
};
/* Stock fimc-is-device-module-4ha.c NORMAL ON (rev26):
 * sen_rst low -> VDDA_2.8V_FRONTSUB -> VDDD_1.2V_FRONTSUB
 * -> VDDIO_1.8V_FRONTSUB (+2000 us) -> on_i2c -> MCLK (+1000 us)
 * -> sen_rst high (+2000 us). The three FRONTSUB rails are typeless on the
 * rev26 sensor-module node (no <name>-supply phandles), resolved by exact
 * vendor regulator name and fail-closed on a dummy. The board-level pre
 * (VDD_EXT_1P3_PB02) and sensor-node avdd/dvdd/iovdd phandles are the four
 * node supplies already carried by the rev26 4HA overlay node. */
static const char * const s5k4ha_supplies[] = {
	"pre", "avdd", "dvdd", "iovdd",
	"VDDA_2.8V_FRONTSUB", "VDDD_1.2V_FRONTSUB", "VDDIO_1.8V_FRONTSUB",
};
/* Per-rail settle delays (us) following stock 4HA NORMAL ON: pre 0, avdd 0,
 * dvdd 0, iovdd 0, VDDA_FRONTSUB 0, VDDD_FRONTSUB 0, VDDIO_FRONTSUB 2000. */
static const u16 s5k4ha_supply_delays[] = {
	0, 0, 0, 0, 0, 0, 2000,
};
static const char * const s5k2l4_supplies[] = {
	"retention", "avdd28", "avdd24", "core", "af", "iovdd", "vddq",
};

#define MODE(_w, _h, _llp, _fll, _pclk, _link, _cx, _cy, _cw, _ch, _ptw, _pth) { \
	.width = _w, .height = _h, .line_length = _llp, .frame_length = _fll, \
	.pixel_rate = _pclk, .link_freq = _link, \
	.crop = { .left = _cx, .top = _cy, .width = _cw, .height = _ch }, \
	.pd_tail_w = _ptw, .pd_tail_h = _pth }

/* Full native-size modes are negotiated for format validation only until
 * separately qualified. Only mode entries explicitly marked below may start
 * hardware; the .s5k mode table itself is not a switch qualification. */
#define MODE_ENUM(_w, _h, _llp, _fll, _pclk, _link, _cx, _cy, _cw, _ch, _ptw, _pth) \
	{ .width = _w, .height = _h, .line_length = _llp, .frame_length = _fll, \
	  .pixel_rate = _pclk, .link_freq = _link, \
	  .crop = { .left = _cx, .top = _cy, .width = _cw, .height = _ch }, \
	  .pd_tail_w = _ptw, .pd_tail_h = _pth, .stream_mode = false }
#define MODE_STREAM(_w, _h, _llp, _fll, _pclk, _link, _cx, _cy, _cw, _ch, _ptw, _pth) \
	{ .width = _w, .height = _h, .line_length = _llp, .frame_length = _fll, \
	  .pixel_rate = _pclk, .link_freq = _link, \
	  .crop = { .left = _cx, .top = _cy, .width = _cw, .height = _ch }, \
	  .pd_tail_w = _ptw, .pd_tail_h = _pth, .stream_mode = true }

/* S5K3P9 setA: 14 source-backed modes (fimc-is-cis-3p9-setA.h). All rows
 * share pclk 559.619048 MHz, 5088-line length, 1027 MHz DDR link and the
 * full-native 4608x3456 crop window (mission07 convention); frame lengths
 * select 30/24/60/112 fps. Module cfg rows are all PD_NONE: identity VC1.
 * Array order matches .s5k table slots: A10 (id 0x100), A00 (0x101), then
 * the remaining pointer-order modes A01..A13 (0x102..0x10D). Same-geometry
 * pairs (4608x3456: A00@30 before A05@24; 4608x2592/2240/2184, 3456x3456:
 * 30fps before 24fps) resolve to the first entry unless MODE_SELECT picks
 * the variant. */
static const struct s5k_mode s5k3p9_modes[] = {
	/* A10 - preserved 2304x1728@60 baseline. */
	MODE_STREAM(2304, 1728, 5088, 1832, 559619048, 1027000000,
	     0, 0, 4608, 3456, 0, 0),
	/* A00 - full-resolution 4608x3456@30 still mode (maximum_modes gate). */
	MODE_STREAM(4608, 3456, 5088, 3666, 559619048, 1027000000,
	     0, 0, 4608, 3456, 0, 0),
	/* A01..A04 - 30 fps binned/cropped variants. */
	MODE_STREAM(4608, 2592, 5088, 3666, 559619048, 1027000000,
	     0, 0, 4608, 3456, 0, 0),
	MODE_STREAM(4608, 2240, 5088, 3666, 559619048, 1027000000,
	     0, 0, 4608, 3456, 0, 0),
	MODE_STREAM(4608, 2184, 5088, 3666, 559619048, 1027000000,
	     0, 0, 4608, 3456, 0, 0),
	MODE_STREAM(3456, 3456, 5088, 3666, 559619048, 1027000000,
	     0, 0, 4608, 3456, 0, 0),
	/* A05..A09 - 24 fps variants of the same geometries. */
	MODE_STREAM(4608, 3456, 5088, 4582, 559619048, 1027000000,
	     0, 0, 4608, 3456, 0, 0),
	MODE_STREAM(4608, 2592, 5088, 4582, 559619048, 1027000000,
	     0, 0, 4608, 3456, 0, 0),
	MODE_STREAM(4608, 2240, 5088, 4582, 559619048, 1027000000,
	     0, 0, 4608, 3456, 0, 0),
	MODE_STREAM(4608, 2184, 5088, 4582, 559619048, 1027000000,
	     0, 0, 4608, 3456, 0, 0),
	MODE_STREAM(3456, 3456, 5088, 4582, 559619048, 1027000000,
	     0, 0, 4608, 3456, 0, 0),
	/* A11..A13 - 60 fps binned and 112 fps high-speed. */
	MODE_STREAM(2304, 1296, 5088, 1832, 559619048, 1027000000,
	     0, 0, 4608, 3456, 0, 0),
	MODE_STREAM(1728, 1728, 5088, 1832, 559619048, 1027000000,
	     0, 0, 4608, 3456, 0, 0),
	MODE_STREAM(1152, 864, 5088, 982, 559619048, 1027000000,
	     0, 0, 4608, 3456, 0, 0),
};

/* S5K3M3 setA: 10 source-backed modes (fimc-is-cis-3m3-setA.h): the 9 M22A
 * rows plus the §39 gated special-purpose A08 1344x756@120 (source index 8,
 * appended at slot 0x109). All rows
 * share pclk 481 MHz and the 598 MHz DDR link; module cfg rows carry DUAL
 * PD tails of varying geometry. Crop left/top are the register values
 * verbatim (0x0344/0x0346), crop size is the output geometry. Array order
 * matches .s5k table slots: A00 (id 0x100), preserved A05 (0x101), then
 * appended pointer-order modes A01,A02,A03,A04,A06,A07,A09 (0x102..0x108).
 * All geometries are unique; no MODE_SELECT disambiguation needed. */
static const struct s5k_mode s5k3m3_modes[] = {
	/* A00 - full-resolution 4032x3024@30 still mode (maximum_modes gate). */
	MODE_STREAM(4032, 3024, 4712, 3400, 481000000, 598000000,
	     96, 56, 4032, 3024, 128, 736),
	/* A05 - preserved 2016x1512@30 telephoto baseline. */
	MODE_STREAM(2016, 1512, 9768, 1639, 481000000, 598000000,
	     96, 56, 4032, 3024, 128, 736),
	/* A01..A04 - 30 fps binned/cropped variants. */
	MODE_STREAM(4032, 2268, 4712, 3400, 481000000, 598000000,
	     96, 432, 4032, 2268, 128, 544),
	MODE_STREAM(4032, 1960, 4712, 3400, 481000000, 598000000,
	     96, 592, 4032, 1960, 128, 480),
	MODE_STREAM(4032, 1908, 4712, 3400, 481000000, 598000000,
	     96, 616, 4032, 1908, 128, 448),
	MODE_STREAM(3024, 3024, 4712, 3400, 481000000, 598000000,
	     600, 56, 3024, 3024, 96, 736),
	/* A06 - 1504x1504@30 square crop. */
	MODE_STREAM(1504, 1504, 9822, 1631, 481000000, 598000000,
	     608, 64, 1504, 1504, 96, 704),
	/* A07 - genuine 1920x1080@60. */
	MODE_STREAM(1920, 1080, 4712, 1694, 481000000, 598000000,
	     1152, 1024, 1920, 1080, 60, 256),
	/* A09 - 2016x1134@30 wide crop (line length 13002). */
	MODE_STREAM(2016, 1134, 13002, 1232, 481000000, 598000000,
	     96, 432, 2016, 1134, 128, 544),
	/* M24A §39 SPECIAL_PURPOSE_MODE gated row: A08 1344x756@120 (source
	 * index 8). Exact pllinfo {mipi 1196 MHz, pclk 481 MHz, fll 0x0382,
	 * llp 0x1168}; PD_NONE identity tail; crop start regs verbatim
	 * {0x0344=96, 0x0346=432}. Enum-only unless maximum_modes arms it. */
	MODE_ENUM(1344, 756, 4456, 898, 481000000, 598000000,
	     96, 432, 1344, 756, 0, 0),
};

/* S5K3J1 setA: 22 source-backed modes (fimc-is-cis-3j1-setA.h): the 19 M22A
 * rows plus the three §39 gated special-purpose high-speed rows A09@120,
 * A10@240 and A11@120 (source indices 9..11, appended at slots 0x113..0x115).
 * The PD
 * rows (module cfg idx0..8, 15..18) run at pclk 807.72/806 MHz with a
 * 903.5 MHz DDR link and QUAD PD tails; the nonPD rows A12/A13/A14 use the
 * longer 359/359/356-op tables at the same link; A19/A20@60 run pclk
 * 812 MHz with a 936 MHz DDR link and no tail. Crop left/top are the
 * register values halved (0x0344/0x0346, verified against the preserved
 * A12 entry: reg 328 -> driver 164); Y-halving follows the X unit
 * convention -- flagged for M22B Bayer-phase alignment check. Array order
 * matches .s5k table slots: preserved A12 (id 0x100), preserved A14
 * (0x101), then appended pointer-order modes A00,A01,A02,A03,A04,A05,
 * A06,A07,A08,A13,A15,A16,A17,A18,A19,A20,A21 (0x102..0x112). Same-geometry
 * defaults: 3648x2736@903.5 -> A12 (A00 via MODE_SELECT=3); 3968x2232@903.5
 * -> A02 PD (A13 nonPD via MODE_SELECT=12; A20@60@936 via MODE_SELECT=18);
 * 1824x1368@903.5 -> A14 no tail (A08 PD tail via MODE_SELECT=11). */
static const struct s5k_mode s5k3j1_modes[] = {
	/* A12 - preserved full-resolution 3648x2736@30 nonPD still mode
	 * (maximum_modes gate). The duplicate face-recognition cfg row backs
	 * the 3648x684 QUAD tail for any 3648x2736@903.5 stream. */
	MODE_STREAM(3648, 2736, 9384, 2864, 807720000, 903500000,
	     164, 0, 3648, 2736, 3648, 684),
	/* A14 - preserved 1824x1368@30 front-main baseline, nonPD identity. */
	MODE_STREAM(1824, 1368, 18752, 1431, 806000000, 903500000,
	     164, 0, 3648, 2736, 0, 0),
	/* A00 - PD twin of A12: same geometry/timing, 326-op PD table,
	 * identical 3648x684 QUAD tail. */
	MODE_STREAM(3648, 2736, 9384, 2864, 807720000, 903500000,
	     164, 0, 3648, 2736, 3648, 684),
	/* A01 - 2736x2736@30 square crop. */
	MODE_STREAM(2736, 2736, 9384, 2864, 807720000, 903500000,
	     620, 0, 2736, 2736, 2736, 684),
	/* A02 - 3968x2232@30 PD (default variant at this geometry). */
	MODE_STREAM(3968, 2232, 11328, 2372, 807720000, 903500000,
	     4, 120, 3968, 2232, 3968, 558),
	/* A03 - 3968x1880@30. */
	MODE_STREAM(3968, 1880, 13032, 2062, 807720000, 903500000,
	     4, 200, 3968, 1880, 3968, 470),
	/* A04 - 2944x2208@30. */
	MODE_STREAM(2944, 2208, 9384, 2864, 807720000, 903500000,
	     164, 0, 2944, 2208, 2944, 552),
	/* A05 - 3216x1808@30. */
	MODE_STREAM(3216, 1808, 11328, 2372, 807720000, 903500000,
	     4, 120, 3216, 1808, 3216, 452),
	/* A06 - 3216x1528@30. */
	MODE_STREAM(3216, 1528, 13032, 2062, 807720000, 903500000,
	     4, 200, 3216, 1528, 3216, 382),
	/* A07 - 2208x2208@30 square crop. */
	MODE_STREAM(2208, 2208, 9384, 2864, 807720000, 903500000,
	     620, 0, 2208, 2208, 2208, 552),
	/* A08 - PD twin of the preserved A14 baseline: same geometry/timing,
	 * 326-op PD table with a 1824x342 QUAD tail. */
	MODE_STREAM(1824, 1368, 18752, 1431, 806000000, 903500000,
	     160, 0, 1824, 1368, 1824, 342),
	/* A13 - nonPD twin of A02 at 3968x2232@30 (identity VC1). */
	MODE_STREAM(3968, 2232, 11328, 2372, 807720000, 903500000,
	     4, 120, 3968, 2232, 0, 0),
	/* A15..A18 - small PD crops at pclk 806 MHz. */
	MODE_STREAM(1472, 1104, 18752, 1431, 806000000, 903500000,
	     160, 0, 1472, 1104, 1472, 276),
	MODE_STREAM(1616, 904, 18752, 1431, 806000000, 903500000,
	     0, 120, 1616, 904, 1616, 226),
	MODE_STREAM(1616, 768, 18752, 1431, 806000000, 903500000,
	     0, 200, 1616, 768, 1616, 192),
	MODE_STREAM(1104, 1104, 18752, 1431, 806000000, 903500000,
	     616, 0, 1104, 1104, 1104, 276),
	/* A19/A20 - genuine 60 fps at pclk 812 MHz / 936 MHz DDR link, no tail. */
	MODE_STREAM(3648, 2736, 4736, 2856, 812000000, 936000000,
	     164, 0, 3648, 2736, 0, 0),
	MODE_STREAM(3968, 2232, 4736, 2856, 812000000, 936000000,
	     4, 120, 3968, 2232, 0, 0),
	/* A21 - 3216x2208@30 PD. The forensic doc claims no array entry for
	 * A21; the pinned source does carry one (pointer[21] references it) --
	 * sherlonq error documented in the register audit. */
	MODE_STREAM(3216, 2208, 9384, 2864, 807720000, 903500000,
	     164, 0, 3216, 2208, 3216, 552),
	/* M24A §39 SPECIAL_PURPOSE_MODE gated high-speed rows (source indices
	 * 9..11). All PD_NONE identity tails; crop start regs halved per the
	 * verified 3J1 convention. Enum-only unless maximum_modes arms them. */
	/* A09 - 1988x1120@120 (pclk 806 MHz, fll 1222, llp 5480); default
	 * 1988x1120 variant. */
	MODE_ENUM(1988, 1120, 5480, 1222, 806000000, 903500000,
	     0, 124, 1988, 1120, 0, 0),
	/* A10 - 1988x1120@240 (pclk 812.2 MHz, fll 1251, llp 2704);
	 * MODE_SELECT=21. */
	MODE_ENUM(1988, 1120, 2704, 1251, 812200000, 903500000,
	     0, 124, 1988, 1120, 0, 0),
	/* A11 - 912x684@120 (pclk 807.24 MHz, fll 746, llp 8984). */
	MODE_ENUM(912, 684, 8984, 746, 807240000, 903500000,
	     160, 2, 912, 684, 0, 0),
};

/* Stock fimc-is-cis-4ha-setA.h pllinfos: mipi_datarate 977 Mbit/s per lane
 * -> V4L2 link frequency 488.5 MHz DDR (vendor module cfg mipi_speed 977),
 * 278.2 MHz pixel clock, 2 data lanes; sensor_4ha_* geometry (16x10 margins). */
/* S5K4HA setA: all seven source-backed modes (fimc-is-cis-4ha-setA.h) at
 * pclk 278.2 MHz / 488.5 MHz DDR link on 2 data lanes; module cfg rows are
 * all PD_NONE identity (no tail). A01..A05 stay enumeration-only by default
 * and are armed under maximum_modes at firmware load (Section 39 assigns
 * their FIRMWARE_TABLE_UPDATE to M23; the tables now exist in the rebuilt
 * container, so M22A exposes them behind the gate for physical
 * qualification). Crop left/top are the BE u16 pairs at 0x344/0x346 and
 * match every preserved driver entry exactly. */
static const struct s5k_mode s5k4ha_modes[] = {
	/* A00 - preserved 3104x2326@24 front-auxiliary baseline. */
	MODE_STREAM(3104, 2326, 4880, 2375, 278200000, 488500000,
	     88, 68, 3104, 2326, 0, 0),
	MODE(2744, 2056, 4336, 2138, 278200000, 488500000,
	     268, 204, 2744, 2056, 0, 0),
	MODE(3104, 1746, 4880, 2368, 278200000, 488500000,
	     88, 358, 3104, 1746, 0, 0),
	MODE(3104, 1746, 4880, 1898, 278200000, 488500000,
	     88, 358, 3104, 1746, 0, 0),
	MODE(3104, 1472, 4880, 2368, 278200000, 488500000,
	     88, 496, 3104, 1472, 0, 0),
	MODE(2328, 2328, 4880, 2368, 278200000, 488500000,
	     476, 68, 2328, 2328, 0, 0),
	/* A06 - preserved 768x576@120 high-speed auxiliary mode. */
	MODE_STREAM(768, 576, 3688, 628, 278200000, 488500000,
	     104, 80, 3104, 2328, 0, 0),
};

/* S5K2L4 setA: 18 source-backed modes (fimc-is-cis-2l4-setA.h): the 12
 * M22A operational rows plus the six §39 special-purpose gated rows
 * A12..A17 (source pointer indices 12..17).
 * All rows share pclk 4321.776 MHz (1080444000*4); the link frequency and
 * frame length select the mode. Module cfg PD tails are QUAD for every
 * streaming row (PD_MOD3, VC_ONLY); the special-purpose SSM/mode2 rows
 * (A12..A17) and the DRAM factory rows (A18/A19) stay outside this array:
 * A18/A19 are INSUFFICIENT_EVIDENCE per Section 39 and the SSM rows have no
 * PD tail contract. Array order matches .s5k table slots: stock A00 table
 * preserved byte-exact (id 0x100, CONFIGURATION_CONFLICT vs the 294-op source
 * expansion -- documented in the register audit), preserved A05 (0x101),
 * preserved A01@60 (0x102), then appended pointer-order modes
 * A02,A08,A04,A11,A03,A10,A09,A06,A07 (0x103..0x10B). 2L4 has no crop
 * registers: every mode carries the full-native 4032x3024 window except the
 * preserved A01 entry, which keeps its historically qualified 4032x2268
 * selection. Same-geometry groups resolve by first match unless MODE_SELECT
 * picks the variant: 4032x3024 -> A00 enum (A08@24 via MODE_SELECT=5);
 * 4032x2268 -> A01@60 gated (A02@30 via MODE_SELECT=4, A09@24 via
 * MODE_SELECT=10); 3024x3024 -> A04@30 (A11@24 via MODE_SELECT=7);
 * 4032x1908 -> A03@30 (A10@24 via MODE_SELECT=8). M24A appends the six
 * §39 special-purpose gated rows at slots 0x10C..0x111 (array indices
 * 12..17): 2016x1134 first match stays A06@30; A12@240 via MODE_SELECT=13,
 * A14 SSM_960@60 via MODE_SELECT=15, A15 SSM_480@60 via MODE_SELECT=16;
 * 1280x720 first match is A16 SSM_960 (A17 SSM_480 via MODE_SELECT=18).
 * All six are PD_NONE identity tails with the full-native readout window and
 * stay enum-only unless maximum_modes arms them for physical qualification. */
static const struct s5k_mode s5k2l4_modes[] = {
	/* A00 - full-resolution 4032x3024@30. Enumeration-only: the preserved
	 * stock table conflicts with the source expansion (298 vs 294 ops);
	 * streaming qualification of this row is deferred to M22B. Link fixed
	 * from the historical 923 MHz to the source-backed 1027 MHz DDR. */
	MODE_ENUM(4032, 3024, 11392, 12640, 4321776000LL, 1027000000,
	     0, 0, 4032, 3024, 4032, 756),
	/* A05 - preserved 2016x1512@30 rear-main baseline (676 MHz link). */
	MODE_STREAM(2016, 1512, 5696, 25280, 4321776000LL, 676000000,
	     0, 0, 4032, 3024, 2016, 378),
	/* A01 - genuine rear-main 4032x2268@60 (rear_main_60 gate). Stock
	 * setA mode 1: VT pixel clock is specified as 1080444000 * 4. */
	MODE_STREAM(4032, 2268, 14880, 4836, 4321776000LL, 1088750000,
	     0, 0, 4032, 2268, 4032, 566),
	/* A02 - 4032x2268@30 at the 1027 MHz link. */
	MODE_STREAM(4032, 2268, 14880, 9664, 4321776000LL, 1027000000,
	     0, 0, 4032, 3024, 4032, 566),
	/* A08 - full-resolution 4032x3024@24 (source table; streamable twin of
	 * the enumeration-only A00). */
	MODE_STREAM(4032, 3024, 11392, 15800, 4321776000LL, 1027000000,
	     0, 0, 4032, 3024, 4032, 756),
	/* A04 - 3024x3024@30 square crop. */
	MODE_STREAM(3024, 3024, 11392, 12640, 4321776000LL, 1027000000,
	     0, 0, 4032, 3024, 3024, 756),
	/* A11 - 3024x3024@24 (EX_LIVEFOCUS). */
	MODE_STREAM(3024, 3024, 11392, 15800, 4321776000LL, 1027000000,
	     0, 0, 4032, 3024, 3024, 756),
	/* A03 - 4032x1908@30. */
	MODE_STREAM(4032, 1908, 14880, 9664, 4321776000LL, 1027000000,
	     0, 0, 4032, 3024, 4032, 476),
	/* A10 - 4032x1908@24 (EX_LIVEFOCUS). */
	MODE_STREAM(4032, 1908, 14880, 12096, 4321776000LL, 1027000000,
	     0, 0, 4032, 3024, 4032, 476),
	/* A09 - 4032x2268@24 (EX_LIVEFOCUS). */
	MODE_STREAM(4032, 2268, 14880, 12096, 4321776000LL, 1027000000,
	     0, 0, 4032, 3024, 4032, 566),
	/* A06 - 2016x1134@30 at the 676 MHz link. */
	MODE_STREAM(2016, 1134, 5696, 25280, 4321776000LL, 676000000,
	     0, 0, 4032, 3024, 2016, 282),
	/* A07 - 1504x1504@30 square crop. */
	MODE_STREAM(1504, 1504, 5696, 25280, 4321776000LL, 676000000,
	     0, 0, 4032, 3024, 1504, 376),
	/* M24A §39 SPECIAL_PURPOSE_MODE gated rows (source indices 12..17).
	 * Exact pllinfo/setfile values from fimc-is-cis-2l4-setA.h; all PD_NONE
	 * identity tails; enum-only unless maximum_modes arms them. */
	/* A12 - 2016x1134@240 mode2 HSR (fll 0x13F8, llp 0x0370*4). */
	MODE_ENUM(2016, 1134, 3520, 5112, 4321776000LL, 1027000000,
	     0, 0, 4032, 3024, 0, 0),
	/* A13 - 1008x756@120 mode2 HSR (fll 0x1C80, llp 0x04D0*4). */
	MODE_ENUM(1008, 756, 4928, 7296, 4321776000LL, 1027000000,
	     0, 0, 4032, 3024, 0, 0),
	/* A14 - 2016x1134@60 SSM_960 (fll 0x4FC0, llp 0x0370*4); default
	 * 2016x1134@60 variant via MODE_SELECT=15. */
	MODE_ENUM(2016, 1134, 3520, 20416, 4321776000LL, 1027000000,
	     0, 0, 4032, 3024, 0, 0),
	/* A15 - 2016x1134@60 SSM_480 twin (same output timing; embedded data
	 * window differs); MODE_SELECT=16. */
	MODE_ENUM(2016, 1134, 3520, 20416, 4321776000LL, 1027000000,
	     0, 0, 4032, 3024, 0, 0),
	/* A16 - 1280x720@60 SSM_960 (fll 0x3900, llp 0x04D0*4); default
	 * 1280x720 variant. */
	MODE_ENUM(1280, 720, 4928, 14592, 4321776000LL, 1027000000,
	     0, 0, 4032, 3024, 0, 0),
	/* A17 - 1280x720@60 SSM_480 twin; MODE_SELECT=18. */
	MODE_ENUM(1280, 720, 4928, 14592, 4321776000LL, 1027000000,
	     0, 0, 4032, 3024, 0, 0),
};

static const struct s5k_model s5k3p9_model = {
	.name = "s5k3p9",
	.firmware_name = "samsung/s10/s5k3p9.s5k",
	.firmware_sha256 = S5K3P9_FW_SHA256,
	.has_master = true,
	.model_id = 0x3109, .revision = 0xa101,
	.native_width = 4608, .native_height = 3456,
	.mbus_code = S5K_MBUS_CODE,
	.supplies = s5k3p9_supplies, .num_supplies = ARRAY_SIZE(s5k3p9_supplies),
	.mux_state = -1,
	.reset_before_clk = true,
	.exposure_min = 7, .exposure_margin = 8,
	.modes = s5k3p9_modes, .num_modes = ARRAY_SIZE(s5k3p9_modes),
};

static const struct s5k_model s5k3m3_model = {
	.name = "s5k3m3",
	.firmware_name = "samsung/s10/s5k3m3.s5k",
	.firmware_sha256 = S5K3M3_FW_SHA256,
	.has_master = false,
	.model_id = 0x30d3, .revision = 0xa301,
	.native_width = 4208, .native_height = 3120,
	.mbus_code = S5K_MBUS_CODE,
	.supplies = s5k3m3_supplies, .num_supplies = ARRAY_SIZE(s5k3m3_supplies),
	.supply_delays = s5k3m3_supply_delays,
	.mux_state = 1,
	.mux_delay_us = 2000,
	.reset_before_clk = false,
	.ois_reset_node = "/fimc-is_sensor_3m3@5A",
	.shared_mclk = true,
	.mclk_resource = "CIS_CLK0/DFTMUX0",
	.exposure_min = 7, .exposure_margin = 28,
	.modes = s5k3m3_modes, .num_modes = ARRAY_SIZE(s5k3m3_modes),
};

static const struct s5k_model s5k3j1_model = {
	.name = "s5k3j1",
	.firmware_name = "samsung/s10/s5k3j1.s5k",
	.firmware_sha256 = S5K3J1_FW_SHA256,
	/* The 3J1 .s5k carries a second "master" table holding the vendor AF
	 * init writes; the vendor CIS driver does not write it at stream start,
	 * so the native path must not either. */
	.has_master = false,
	.model_id = 0x30a1, .revision = 0xa101,
	.native_width = 3976, .native_height = 2736,
	.mbus_code = S5K_MBUS_CODE,
	.supplies = s5k3j1_supplies, .num_supplies = ARRAY_SIZE(s5k3j1_supplies),
	.supply_delays = s5k3j1_supply_delays,
	.mux_state = 0,
	.mux_delay_us = 2000,
	.reset_before_clk = true,
	.exposure_min = 2, .exposure_margin = 4,
	.modes = s5k3j1_modes, .num_modes = ARRAY_SIZE(s5k3j1_modes),
};

static const struct s5k_model s5k4ha_model = {
	.name = "s5k4ha",
	.firmware_name = "samsung/s10/s5k4ha.s5k",
	.firmware_sha256 = S5K4HA_FW_SHA256,
	/* The vendor 4HA container carries the dual-sync master table (id 1)
	 * but the native streaming path does not write it (probe-only). */
	.has_master = false,
	/* Genuine silicon read on the rev26 6-0010 handset: model register
	 * 0x0000 returns 0x48ab, and the vendor rev_reg <0x18,1,0x04> returns
	 * 0x04 (the generic 0x0002 revision reads 0). */
	.model_id = 0x48ab, .revision = 0x0004,
	.native_width = 3104, .native_height = 2326,
	.data_lanes = 2,
	.rev_addr = 0x0018, .rev_bytes = 1, .rev_value = 0x04,
	.mbus_code = S5K_MBUS_CODE,
	.supplies = s5k4ha_supplies, .num_supplies = ARRAY_SIZE(s5k4ha_supplies),
	.supply_delays = s5k4ha_supply_delays,
	.mux_state = -1,
	.reset_before_clk = true,
	.exposure_min = 4, .exposure_margin = 6,
	.fine_integration = true,
	.modes = s5k4ha_modes, .num_modes = ARRAY_SIZE(s5k4ha_modes),
};

static const struct s5k_model s5k2l4_model = {
	.name = "s5k2l4",
	.firmware_name = "samsung/s10/s5k2l4.s5k",
	.firmware_sha256 = S5K2L4_FW_SHA256,
	.has_master = false,
	.model_id = 0x20c4, .revision = 0xa102,
	.native_width = 4032, .native_height = 3024,
	.mbus_code = S5K_MBUS_CODE,
	.orientation = 0x03,
	.supplies = s5k2l4_supplies, .num_supplies = ARRAY_SIZE(s5k2l4_supplies),
	/* rev26 vendor NORMAL ON and HW INIT request 1.025 V. */
	.retention_uv = 1025000,
	.mux_state = -1,
	.reset_before_clk = false,
	.shared_mclk = true,
	.mclk_resource = "CIS_CLK0/DFTMUX0",
	.exposure_min = 16, .exposure_margin = 48,
	.modes = s5k2l4_modes, .num_modes = ARRAY_SIZE(s5k2l4_modes),
};

struct s5k {
	struct v4l2_subdev sd;
	struct media_pad pad;
	struct i2c_client *client;
	const struct s5k_model *model;

	struct regulator_bulk_data *supplies;
	unsigned int enabled;
	struct mux_control *mux;
	bool mux_selected;
	struct pinctrl *pins;
	struct pinctrl_state *pins_idle, *pins_active;
	/* I2C adapter bus pinctrl: on_i2c muxes the bus pins to the I2C
	 * function; the adapter's own "default" state is the GPIO-input
	 * recovery state, so the sensor selects on_i2c explicitly. */
	struct pinctrl *i2c_pins;
	struct pinctrl_state *i2c_on, *i2c_off;
	struct gpio_desc *reset;
	/* Optional vendor OIS MCU reset (rev26 3M3 NORMAL ON releases it high
	 * 8 ms after sensor reset). Legacy integer GPIO: raw physical level. */
	int ois_reset;
	bool ois_reset_valid;
	bool stream_active;
	bool mclk_mux_enabled;
	struct clk *xclk;
	/* GATE_DFTMUX_TOP_CIS_CLKn: the DFTMUX QCH gate that routes the
	 * CIS_CLKn VCLK out to the physical sensor MCLK pin. The vendor
	 * FIMC-IS mclk_on() enables this gate alongside CIS_CLKn; without it
	 * the sensor never sees a clock and NAKs on I2C. */
	struct clk *mclk_mux;

	struct v4l2_ctrl_handler ctrl_handler;
	struct v4l2_ctrl *link_freq;
	struct v4l2_ctrl *pixel_rate;
	struct v4l2_ctrl *hblank;
	struct v4l2_ctrl *vblank;
	struct v4l2_ctrl *exposure;
	struct v4l2_ctrl *gain;
	/* Mission 22A receiver contract exports. PD_TAIL_W/H report the stock
	 * module-cfg VC_IN(1) tail geometry of the active mode (0 = identity);
	 * the CSIS receiver reads them through the remote control handler and
	 * programs ISP_RESOL_CH1 accordingly. MODE_SELECT disambiguates modes
	 * that share a geometry: 0 = nearest-match auto selection, 1..num_modes
	 * pins the exact array slot (geometry must match exactly). */
	struct v4l2_ctrl *pd_tail_w;
	struct v4l2_ctrl *pd_tail_h;
	struct v4l2_ctrl *mode_select;
	s64 *link_freq_menu;
	unsigned int num_link_freqs;

	const struct s5k_mode *mode;
};

static inline struct s5k *to_s5k(struct v4l2_subdev *sd)
{
	return container_of(sd, struct s5k, sd);
}

/* ------------------------------------------------------------------ I2C */

static int s5k_read(struct s5k *s, u16 reg, void *data, int len)
{
	u8 address[] = { reg >> 8, reg & 0xff };
	struct i2c_msg msgs[] = {
		{ .addr = s->client->addr, .len = 2, .buf = address },
		{ .addr = s->client->addr, .flags = I2C_M_RD, .len = len,
		  .buf = data },
	};
	int ret = i2c_transfer(s->client->adapter, msgs, ARRAY_SIZE(msgs));

	return ret == ARRAY_SIZE(msgs) ? 0 : ret < 0 ? ret : -EIO;
}

static int s5k_read16(struct s5k *s, u16 reg, u16 *value)
{
	u8 data[2];
	int ret = s5k_read(s, reg, data, sizeof(data));

	if (!ret)
		*value = get_unaligned_be16(data);
	return ret;
}

static int s5k_write(struct s5k *s, u16 reg, u16 value, unsigned int len)
{
	u8 bytes[] = { reg >> 8, reg & 0xff, value >> 8, value & 0xff };
	unsigned int size = 2 + len;
	int ret;

	if (len == 1)
		bytes[2] = value & 0xff;
	ret = i2c_master_send(s->client, bytes, size);
	return ret == size ? 0 : ret < 0 ? ret : -EIO;
}

static int s5k_write16(struct s5k *s, u16 reg, u16 value)
{
	return s5k_write(s, reg, value, 2);
}

static int s5k_write_table(struct s5k *s, const struct s5k_reg *t, size_t n)
{
	const struct s5k_burst *b;
	size_t i;
	int ret;

	usleep_range(3000, 3500);
	for (i = 0; i < n; i++) {
		if (t[i].reg == S5K_DELAY) {
			usleep_range(t[i].val, t[i].val + 500);
			continue;
		}
		if (t[i].reg == S5K_BURST) {
			if (t[i].val >= s->model->num_bursts)
				return -EINVAL;
			b = &s->model->bursts[t[i].val];
			ret = i2c_master_send(s->client, b->data, b->len);
			ret = ret == b->len ? 0 : ret < 0 ? ret : -EIO;
		} else {
			ret = s5k_write(s, t[i].reg, t[i].val, t[i].len);
		}
		if (ret) {
			dev_err(&s->client->dev,
				"table[%zu] register %#06x failed: %d\n",
				i, t[i].reg, ret);
			return ret;
		}
	}
	return 0;
}

/* ---------------------------------------------------------------- power */

/* The first probe uses the 2L4 HW_INIT sequence without OIS control.
 * Do not let another sensor park shared MCLK0 or seize the sub-camera mux.
 * Expanding coverage requires an explicit module load choice. */
static bool rear_only = true;
module_param(rear_only, bool, 0444);
MODULE_PARM_DESC(rear_only, "Restrict probing to rear main 2L4 (default)");

/* 3P9 is qualified only on the rev26 1-002d physical board node. */
static bool rear_extra;
module_param(rear_extra, bool, 0444);
MODULE_PARM_DESC(rear_extra, "Allow rear auxiliary sensors on their explicit board nodes");

/* Candidate mode requires owner-approved physical receiver qualification. */
static bool rear_main_60;
module_param(rear_main_60, bool, 0444);
MODULE_PARM_DESC(rear_main_60, "Allow stock 2L4 4032x2268@60 candidate (default off)");
static bool maximum_modes;
module_param(maximum_modes, bool, 0444);
MODULE_PARM_DESC(maximum_modes, "Allow source-backed full-resolution and high-speed candidates (default off)");

/* 3M3 is qualified only on the rev26 6-002d physical board node. It shares
 * CIS_CLK0/DFTMUX0 (gpc1-4) with the rear-main 2L4, so the guarded runtime
 * hands the shared clock pin over by unloading 2L4 before this probe. */
static bool rear_tele;
module_param(rear_tele, bool, 0644);
MODULE_PARM_DESC(rear_tele, "Allow the rear telephoto S5K3M3 on rev26 6-002d only");

/* 3J1 is the front camera on the rev26 2-0010 board node (I2C adapter 2,
 * address 0x10). It owns CIS_CLK1/DFTMUX1 (exclusive, gpc1-5) and the shared
 * sub-camera select mux gpg4-3 (state 0). */
static bool front_main;
module_param(front_main, bool, 0644);
MODULE_PARM_DESC(front_main, "Allow the front S5K3J1 on rev26 2-0010 only");

/* 4HA is the front auxiliary/depth sensor on the rev26 6-0010 board node
 * (I2C adapter 6, address 0x10). It shares CIS_CLK1/DFTMUX1 (gpc1-5) with
 * the front main 3J1, so only one of them may be powered at a time; the
 * guarded runtime serializes the hand-off through CIS_CLK1. */
static bool front_aux;
module_param(front_aux, bool, 0644);
MODULE_PARM_DESC(front_aux, "Allow the front auxiliary S5K4HA on rev26 6-0010 only");

/* The shared csis2 receiver (17050000) serves both the front 3J1 and the
 * rear tele 3M3. 4.14 v4l2-async only calls notifier->complete() when every
 * listed endpoint is bound, so the CSIS driver must wait only for the
 * endpoint(s) whose policy is actually armed at probe time. These getters
 * expose the live policy without giving CSIS a dependency on the internals. */
bool s5k_cis_front_main_armed(void)
{
	return front_main;
}
EXPORT_SYMBOL_GPL(s5k_cis_front_main_armed);

bool s5k_cis_rear_tele_armed(void)
{
	return rear_tele;
}
EXPORT_SYMBOL_GPL(s5k_cis_rear_tele_armed);

bool s5k_cis_front_aux_armed(void)
{
	return front_aux;
}
EXPORT_SYMBOL_GPL(s5k_cis_front_aux_armed);

/* CSIS2 must parse both of its board endpoints once either shared policy is
 * armed; an absent front/tele endpoint at stream start is still rejected by
 * s5k_check_endpoint() (bus/address plus model) and the explicit bind policy. */
bool s5k_cis_shared_tele_front_armed(void)
{
	return rear_tele || front_main;
}
EXPORT_SYMBOL_GPL(s5k_cis_shared_tele_front_armed);

/* One lock class covers every shared fixed resource: CIS_CLK0/DFTMUX0
 * (2L4, 3M3), CIS_CLK1/DFTMUX1 (3J1, 4HA), the subcamera selector and the
 * shared CSIS2 receiver. The 3P9 has an independent receiver/clock but is
 * covered too because the camera provider uses one CMA stream at a time.
 * A second client is rejected by the streaming owner; it never waits while
 * holding a V4L2 device lock. */
static DEFINE_MUTEX(s5k_arbitration_lock);
static struct s5k *s5k_stream_owner;

static void s5k_arbitration_release(struct s5k *s)
{
	mutex_lock(&s5k_arbitration_lock);
	if (s->stream_active) {
		s->stream_active = false;
		if (s5k_stream_owner == s)
			s5k_stream_owner = NULL;
	}
	mutex_unlock(&s5k_arbitration_lock);
}

static int s5k_arbitration_acquire(struct s5k *s)
{
	if (!mutex_trylock(&s5k_arbitration_lock))
		return -EBUSY;
	if (s5k_stream_owner) {
		mutex_unlock(&s5k_arbitration_lock);
		return -EBUSY;
	}
	s5k_stream_owner = s;
	s->stream_active = true;
	/* STREAMOFF/close may run on another task. A mutex cannot be held
	 * across the stream lifetime; the protected owner records that lease. */
	mutex_unlock(&s5k_arbitration_lock);
	return 0;
}

static int s5k_power_on(struct device *dev)
{
	struct v4l2_subdev *sd = dev_get_drvdata(dev);
	struct s5k *s = to_s5k(sd);
	const struct s5k_model *m = s->model;
	int i, ret;

	if ((!!s->mux) != (m->mux_state >= 0))
		return -EINVAL;
	if (s->mux) {
		ret = mux_control_select(s->mux, m->mux_state);
		if (ret)
			goto err_mux_lock;
		s->mux_selected = true;
		if (m->mux_delay_us)
			usleep_range(m->mux_delay_us, m->mux_delay_us + 100);
	}

	for (i = 0; i < m->num_supplies; i++) {
		/* Set the dedicated retention rail before enabling it. Refuse
		 * power-up if the PMIC cannot honor the vendor voltage.
		 */
		if (m->retention_uv && !strcmp(s->supplies[i].supply, "retention")) {
			ret = regulator_set_voltage(s->supplies[i].consumer,
						    m->retention_uv, m->retention_uv);
			if (ret) {
				dev_err(dev, "retention voltage %u uV: %d\n",
					m->retention_uv, ret);
				goto err_supplies;
			}
		}
		ret = regulator_enable(s->supplies[i].consumer);
		if (ret) {
			dev_err(dev, "supply %s: %d\n", s->supplies[i].supply, ret);
			goto err_supplies;
		}
		s->enabled++;
		if (m->supply_delays) {
			if (m->supply_delays[i])
				usleep_range(m->supply_delays[i],
					     m->supply_delays[i] + 100);
		} else if (!strcmp(s->supplies[i].supply, "vddq")) {
			usleep_range(1000, 1500);
		} else {
			usleep_range(500, 1000);
		}
	}

	ret = pinctrl_select_state(s->i2c_pins, s->i2c_on);
	if (ret)
		goto err_bus;
	ret = pinctrl_select_state(s->pins, s->pins_active);
	if (ret)
		goto err_reset;
	udelay(10);

	if (m->reset_before_clk)
		gpiod_set_value_cansleep(s->reset, 0);

	/* Exynos9820 is_sensor_mclk_on: CIS clock, divider, then DFTMUX.
	 * The pre-enable cached rate is not a valid hardware check. */
	ret = clk_prepare_enable(s->xclk);
	if (ret)
		goto err_reset;
	ret = clk_set_rate(s->xclk, S5K_XCLK_FREQ);
	if (!ret && clk_get_rate(s->xclk) != S5K_XCLK_FREQ)
		ret = -ERANGE;
	if (ret) {
		dev_err(dev, "cannot establish 26 MHz MCLK: %d\n", ret);
		goto err_clk;
	}
	/* If the DFTMUX gate enable fails, its consumer reference was not
	 * acquired. Do not call clk_disable_unprepare() on that failed handle;
	 * only disable it in the common unwind after a successful enable. */
	ret = clk_prepare_enable(s->mclk_mux);
	if (ret) {
		dev_err(dev, "DFTMUX enable: %d\n", ret);
		clk_disable_unprepare(s->xclk);
		goto err_reset;
	}
	s->mclk_mux_enabled = true;
	if (!m->reset_before_clk) {
		usleep_range(1500, 2000);
		gpiod_set_value_cansleep(s->reset, 0);
	}
	if (s->ois_reset_valid) {
		/* Stock 3M3 NORMAL ON: sen_rst high + 8 ms, then ois_rst high
		 * (raw high = deasserted) + 20 ms. */
		usleep_range(8000, 8100);
		gpio_set_value_cansleep(s->ois_reset, 1);
		usleep_range(20000, 22000);
	} else {
		usleep_range(20000, 22000);
	}
	return 0;

err_clk:
	if (s->mclk_mux_enabled) {
		clk_disable_unprepare(s->mclk_mux);
		s->mclk_mux_enabled = false;
	}
	clk_disable_unprepare(s->xclk);
err_reset:
	gpiod_set_value_cansleep(s->reset, 1);
	pinctrl_select_state(s->pins, s->pins_idle);
err_bus:
	pinctrl_select_state(s->i2c_pins, s->i2c_off);
err_supplies:
	while (s->enabled)
		regulator_disable(s->supplies[--s->enabled].consumer);
	if (s->mux_selected) {
		mux_control_deselect(s->mux);
		s->mux_selected = false;
	}
err_mux_lock:
	return ret;
}

static int s5k_power_off(struct device *dev)
{
	struct v4l2_subdev *sd = dev_get_drvdata(dev);
	struct s5k *s = to_s5k(sd);

	/* Stock power-off: sub-camera select low first, then resets, then the
	 * clock, bus pin state and rails in reverse enable order. */
	if (s->mux_selected) {
		mux_control_deselect(s->mux);
		s->mux_selected = false;
	}
	gpiod_set_value_cansleep(s->reset, 1);
	if (s->ois_reset_valid)
		gpio_set_value_cansleep(s->ois_reset, 0);
	clk_disable_unprepare(s->mclk_mux);
	clk_disable_unprepare(s->xclk);
	if (pinctrl_select_state(s->pins, s->pins_idle))
		dev_err(dev, "failed to restore idle pins\n");
	if (pinctrl_select_state(s->i2c_pins, s->i2c_off))
		dev_err(dev, "failed to restore I2C pins\n");
	while (s->enabled)
		regulator_disable(s->supplies[--s->enabled].consumer);
	return 0;
}

/* ------------------------------------------------------------- controls */

static unsigned int s5k_exposure_default(const struct s5k_mode *mode,
					 unsigned int exp_max)
{
	u64 lines = div_u64((u64)mode->pixel_rate * 16, 1000 * mode->line_length);

	return min_t(u64, lines, exp_max);
}

static int s5k_mode_ranges(struct s5k *s, const struct s5k_mode *mode)
{
	const struct s5k_model *m = s->model;
	unsigned int vblank = mode->frame_length - mode->height;
	unsigned int hblank = mode->line_length - mode->width;
	unsigned int exp_max = mode->frame_length - m->exposure_margin;
	unsigned int exp_def = s5k_exposure_default(mode, exp_max);
	unsigned int vblank_max = 0xffff - mode->height;
	int ret;

	if (!vblank_max || vblank > vblank_max || exp_max < m->exposure_min ||
	    hblank > INT_MAX || vblank > INT_MAX || exp_max > INT_MAX)
		return -EINVAL;
	ret = __v4l2_ctrl_modify_range(s->pixel_rate, mode->pixel_rate,
				       mode->pixel_rate, 1, mode->pixel_rate);
	ret = ret ?: __v4l2_ctrl_modify_range(s->hblank, hblank, hblank, 1, hblank);
	ret = ret ?: __v4l2_ctrl_modify_range(s->vblank, vblank, vblank_max, 1,
					      vblank);
	ret = ret ?: __v4l2_ctrl_s_ctrl(s->vblank, vblank);
	ret = ret ?: __v4l2_ctrl_modify_range(s->exposure, m->exposure_min,
					      exp_max, 1, exp_def);
	ret = ret ?: __v4l2_ctrl_s_ctrl(s->exposure, exp_def);
	/* Export the active mode's PD tail geometry to the receiver before it
	 * programs the CSIS channel contract. */
	if (s->pd_tail_w && s->pd_tail_h) {
		ret = ret ?: __v4l2_ctrl_s_ctrl(s->pd_tail_w, mode->pd_tail_w);
		ret = ret ?: __v4l2_ctrl_s_ctrl(s->pd_tail_h, mode->pd_tail_h);
	}
	return ret;
}

static int s5k_set_ctrl(struct v4l2_ctrl *ctrl)
{
	struct s5k *s = container_of(ctrl->handler, struct s5k, ctrl_handler);
	struct device *dev = &s->client->dev;
	int ret = 0;

	if (ctrl->id == V4L2_CID_VBLANK) {
		/* A user-supplied VBLANK must not underflow the exposure
		 * maximum below its minimum before v4l2_ctrl_modify_range(). */
		int max = s->mode->height + ctrl->val - s->model->exposure_margin;
		int def;

		if (max < s->exposure->minimum)
			return -EINVAL;
		def = s5k_exposure_default(s->mode, max);
		ret = __v4l2_ctrl_modify_range(s->exposure,
					       s->exposure->minimum, max,
					       s->exposure->step, def);
		if (ret)
			return ret;
	}

	if (pm_runtime_get_if_in_use(dev) <= 0)
		return 0;

	if (s->model->fine_integration &&
	    (ctrl->id == V4L2_CID_EXPOSURE || ctrl->id == V4L2_CID_ANALOGUE_GAIN)) {
		/* Vendor 4HA AE: hold parameter group, write fine + coarse
		 * integration (or gain), then release. */
		ret = s5k_write16(s, S5K_REG_GROUP_HOLD, 1);
		if (!ret && ctrl->id == V4L2_CID_EXPOSURE) {
			unsigned int fine = s->mode->line_length > 0xf0
				? s->mode->line_length - 0xf0 : 0;
			ret = s5k_write16(s, S5K_REG_FINE_INTEG, fine);
			if (!ret)
				ret = s5k_write16(s, S5K_REG_COARSE_INTEG, ctrl->val);
		} else if (!ret) {
			ret = s5k_write16(s, S5K_REG_ANALOG_GAIN, ctrl->val);
		}
		if (!ret)
			ret = s5k_write16(s, S5K_REG_GROUP_HOLD, 0);
		pm_runtime_put(dev);
		return ret;
	}

	switch (ctrl->id) {
	case V4L2_CID_ANALOGUE_GAIN:
		ret = s5k_write16(s, S5K_REG_ANALOG_GAIN, ctrl->val);
		break;
	case V4L2_CID_EXPOSURE:
		ret = s5k_write16(s, S5K_REG_COARSE_INTEG, ctrl->val);
		break;
	case V4L2_CID_VBLANK:
		ret = s5k_write16(s, S5K_REG_FRAME_LENGTH,
				  s->mode->height + ctrl->val);
		break;
	default:
		break;
	}

	pm_runtime_put(dev);
	return ret;
}

static const struct v4l2_ctrl_ops s5k_ctrl_ops = {
	.s_ctrl = s5k_set_ctrl,
};

/* s5k_mode_ranges() is also used on live switches.  V4L2 core asserts
 * non-negative signed ranges, while a vblank write can transiently compute a
 * negative exposure max before the range is clamped.  Keep the control range
 * safe and close any device-memory window before returning. */
static int s5k_init_controls(struct s5k *s)
{
	const struct s5k_mode *mode = s->mode;
	const struct s5k_model *m = s->model;
	struct v4l2_ctrl_handler *hdl = &s->ctrl_handler;
	unsigned int vblank = mode->frame_length - mode->height;
	unsigned int hblank = mode->line_length - mode->width;
	unsigned int exp_max = mode->frame_length - m->exposure_margin;
	int ret;
	unsigned int link_index;

	for (link_index = 0; link_index < s->num_link_freqs; link_index++)
		if (s->link_freq_menu[link_index] == mode->link_freq)
			break;
	if (link_index == s->num_link_freqs)
		return -EINVAL;
	v4l2_ctrl_handler_init(hdl, 12);

	s->link_freq = v4l2_ctrl_new_int_menu(hdl, NULL, V4L2_CID_LINK_FREQ,
					      s->num_link_freqs - 1, link_index,
					      s->link_freq_menu);
	if (s->link_freq)
		s->link_freq->flags |= V4L2_CTRL_FLAG_READ_ONLY;

	s->pixel_rate = v4l2_ctrl_new_std(hdl, NULL, V4L2_CID_PIXEL_RATE,
					  mode->pixel_rate, mode->pixel_rate,
					  1, mode->pixel_rate);
	s->hblank = v4l2_ctrl_new_std(hdl, NULL, V4L2_CID_HBLANK, hblank,
				      hblank, 1, hblank);
	if (s->hblank)
		s->hblank->flags |= V4L2_CTRL_FLAG_READ_ONLY;
	s->vblank = v4l2_ctrl_new_std(hdl, &s5k_ctrl_ops, V4L2_CID_VBLANK,
				      vblank, 0xffff - mode->height, 1, vblank);
	s->exposure = v4l2_ctrl_new_std(hdl, &s5k_ctrl_ops, V4L2_CID_EXPOSURE,
					m->exposure_min, exp_max, 1,
					s5k_exposure_default(mode, exp_max));
	s->gain = v4l2_ctrl_new_std(hdl, &s5k_ctrl_ops, V4L2_CID_ANALOGUE_GAIN,
				    S5K_GAIN_MIN, S5K_GAIN_MAX, 1, 0x80);

	/* Receiver-contract exports (read-only) and the mode disambiguator.
	 * These are driver-private CIDs, so they must go through
	 * v4l2_ctrl_new_custom(): v4l2_ctrl_new_std() looks the control name up
	 * from v4l2_ctrl_get_name(), which returns NULL for any non-standard id
	 * and v4l2_ctrl_new() then rejects the registration with -ERANGE. */
	{
		struct v4l2_ctrl_config cfg = {
			.ops = NULL,
			.type = V4L2_CTRL_TYPE_INTEGER,
			.step = 1,
		};

		cfg.id = S10_CID_PD_TAIL_W;
		cfg.name = "pd_tail_w";
		cfg.max = 0xffff;
		cfg.def = mode->pd_tail_w;
		cfg.flags = V4L2_CTRL_FLAG_READ_ONLY;
		s->pd_tail_w = v4l2_ctrl_new_custom(hdl, &cfg, NULL);

		cfg.id = S10_CID_PD_TAIL_H;
		cfg.name = "pd_tail_h";
		cfg.max = 0xffff;
		cfg.def = mode->pd_tail_h;
		cfg.flags = V4L2_CTRL_FLAG_READ_ONLY;
		s->pd_tail_h = v4l2_ctrl_new_custom(hdl, &cfg, NULL);

		cfg.id = S10_CID_MODE_SELECT;
		cfg.name = "mode_select";
		cfg.max = m->num_modes ? m->num_modes : 1;
		cfg.def = 0;
		cfg.flags = 0;
		s->mode_select = v4l2_ctrl_new_custom(hdl, &cfg, NULL);
	}

	if (hdl->error) {
		ret = hdl->error;
		dev_err(&s->client->dev, "%s: control init failed (%d): %s\n", m->name, ret,
			!s->link_freq ? "link-freq" : !s->pixel_rate ? "pixel-rate" :
			!s->hblank ? "hblank" : !s->vblank ? "vblank" :
			!s->exposure ? "exposure" : !s->gain ? "analogue-gain" :
			!s->pd_tail_w ? "pd-tail-w" : !s->pd_tail_h ? "pd-tail-h" :
			!s->mode_select ? "mode-select" : "unknown");
		goto err;
	}

	/* 4.14 has no v4l2_fwnode_device_parse / ctrl_new_fwnode_properties;
	 * beyond2lte carries no per-device fwnode controls, so this is a no-op. */
	s->sd.ctrl_handler = hdl;
	return 0;
err:
	v4l2_ctrl_handler_free(hdl);
	return ret;
}

/* --------------------------------------------------------------- subdev */

static int s5k_stream_wait(struct s5k *s, bool on)
{
	u8 counter;
	int i, ret;

	for (i = 0; i < 25; i++) {
		usleep_range(10000, 11000);
		ret = s5k_read(s, S5K_REG_FRAME_COUNT, &counter, 1);
		if (ret)
			return ret;
		if (on ? counter != 0xff : counter == 0xff)
			return 0;
	}
	return -ETIMEDOUT;
}

static int s5k_check_id(struct s5k *s)
{
	const struct s5k_model *m = s->model;
	u16 model, revision;
	int ret;

	ret = s5k_read16(s, S5K_REG_MODEL, &model);
	if (ret) {
		dev_err(&s->client->dev, "%s: model read failed: %d\n", m->name, ret);
		return ret;
	}
	if (m->rev_addr) {
		/* Vendor rev_reg contract: read rev_bytes (1 or 2) at rev_addr
		 * and require the exact value. */
		if (m->rev_bytes == 1) {
			u8 r8;

			ret = s5k_read(s, m->rev_addr, &r8, 1);
			revision = r8;
		} else {
			ret = s5k_read16(s, m->rev_addr, &revision);
		}
		if (ret) {
			dev_err(&s->client->dev, "%s: rev_reg read failed: %d\n",
				m->name, ret);
			return ret;
		}
		dev_info(&s->client->dev, "%s: model %#06x rev_reg[%#06x]=%#06x\n",
			 m->name, model, m->rev_addr, revision);
		if (revision != m->rev_value) {
			dev_err(&s->client->dev,
				"sensor %#06x rev_reg=%#06x is not supported (need %#06x)\n",
				model, revision, m->rev_value);
			return -ENODEV;
		}
		return 0;
	}
	ret = s5k_read16(s, S5K_REG_REVISION, &revision);
	if (ret) {
		dev_err(&s->client->dev, "%s: revision read failed: %d\n", m->name, ret);
		return ret;
	}
	dev_info(&s->client->dev, "%s: model %#06x revision %#06x\n", m->name,
		 model, revision);
	if ((m->model_id && model != m->model_id) || revision != m->revision) {
		dev_err(&s->client->dev,
			"sensor %#06x/%#06x is not supported (need %#06x/%#06x)\n",
			model, revision, m->model_id, m->revision);
		return -ENODEV;
	}
	return 0;
}

/* A switchable sensor is identified by the exact board endpoint at probe:
 * the bus/address match alone is insufficient if the DT compatible changed.
 * Re-check at stream start so stale bindings fail closed after an overlay
 * replacement instead of driving an unrelated client. */
static int s5k_check_endpoint(struct s5k *s)
{
	struct device *dev = &s->client->dev;
	const struct s5k_model *m = s->model;
	unsigned int adapter = i2c_adapter_id(s->client->adapter);
	const char *compatible;
	bool match;

	/* s5k_load_firmware() gives each probe a kmemdup of the model, so the
	 * static pointer identity is not available here; the source-backed
	 * model_id and the exact board client/adapter tuple form the contract. */
	switch (m->model_id) {
	case 0x20c4: /* S5K2L4 rear-main */
		compatible = "samsung,s5k2l4";
		match = s->client->addr == 0x10 && adapter == 0;
		break;
	case 0x3109: /* S5K3P9 rear-ultrawide */
		compatible = "samsung,s5k3p9";
		match = s->client->addr == 0x2d && adapter == 1;
		break;
	case 0x30d3: /* S5K3M3 rear-tele */
		compatible = "samsung,s5k3m3";
		match = s->client->addr == 0x2d && adapter == 6 &&
			(s->mux && m->mux_state == 1 && m->shared_mclk);
		break;
	case 0x30a1: /* S5K3J1 front-main */
		compatible = "samsung,s5k3j1";
		match = s->client->addr == 0x10 && adapter == 2 &&
			(s->mux && m->mux_state == 0 && m->mux_delay_us == 2000);
		break;
	case 0x48ab: /* S5K4HA front-aux */
		compatible = "samsung,s5k4ha";
		match = s->client->addr == 0x10 && adapter == 6 &&
			(!s->mux && m->mux_state < 0 && m->data_lanes == 2);
		break;
	default:
		compatible = NULL;
		match = false;
	}
	if (match && (!dev->of_node ||
		     !of_device_is_compatible(dev->of_node, compatible)))
		match = false;
	if (!match) {
		dev_err(dev, "%s: endpoint %u-%04x does not match the qualified board\n",
			m->name, adapter, s->client->addr);
		return -ENODEV;
	}
	return 0;
}

static int s5k_validate_mode(const struct s5k *s, const struct s5k_mode *mode);

static int s5k_start_streaming(struct s5k *s)
{
	const struct s5k_model *m = s->model;
	struct device *dev = &s->client->dev;
	u16 val;
	int ret;

	ret = s5k_validate_mode(s, s->mode);
	if (ret)
		return ret;
	ret = s5k_check_endpoint(s);
	if (ret)
		return ret;
	ret = s5k_arbitration_acquire(s);
	if (ret)
		return ret;
	ret = pm_runtime_resume_and_get(dev);
	if (ret < 0) {
		s5k_arbitration_release(s);
		return ret;
	}

	ret = s5k_check_id(s);
	if (ret)
		goto err_rpm;
	ret = s5k_read16(s, S5K_REG_MODE_SELECT, &val);
	if (ret)
		goto err_rpm;
	if (val >> 8) {
		ret = -EBUSY;
		goto err_rpm;
	}

	ret = s5k_write_table(s, m->global, m->num_global);
	ret = ret ?: s5k_write_table(s, s->mode->regs, s->mode->num_regs);
	if (m->master)
		ret = ret ?: s5k_write_table(s, m->master, m->num_master);
	ret = ret ?: s5k_write16(s, S5K_REG_PAGE, 0x4000);
	if (ret)
		goto err_rpm;

	ret = __v4l2_ctrl_handler_setup(&s->ctrl_handler);
	if (ret)
		goto err_rpm;

	ret = s5k_write16(s, S5K_REG_PAGE, 0x4000);
	ret = ret ?: s5k_write16(s, S5K_REG_MODE_SELECT, 0x0100 | m->orientation);
	ret = ret ?: s5k_stream_wait(s, true);
	if (ret) {
		dev_err(dev, "failed to start streaming: %d\n", ret);
		goto err_rpm;
	}

	return 0;

err_rpm:
	pm_runtime_put_sync(dev);
	s5k_arbitration_release(s);
	return ret;
}

static int s5k_stop_streaming(struct s5k *s)
{
	struct device *dev = &s->client->dev;
	int ret;

	ret = s5k_write16(s, S5K_REG_PAGE, 0x4000);
	ret = ret ?: s5k_write16(s, S5K_REG_MODE_SELECT, s->model->orientation);
	ret = ret ?: s5k_stream_wait(s, false);
	if (ret)
		dev_err(dev, "sensor stop not confirmed: %d\n", ret);

	/* Bus 6 and the front clock are shared. Finish power-off, including
	 * I2C pinctrl and mux release, before another sensor can acquire them. */
	pm_runtime_put_sync_suspend(dev);
	if (!pm_runtime_suspended(dev))
		return ret ?: -EBUSY;
	return ret;
}

static int s5k_s_stream(struct v4l2_subdev *sd, int enable)
{
	struct s5k *s = to_s5k(sd);
	int ret = 0;

	/* __v4l2_ctrl_handler_setup requires the handler lock. A released
	 * previous stream keeps its V4L2 lock order: CSIS stops before this
	 * subdev is asked to stop, so ownership is handed back only here. */
	mutex_lock(s->ctrl_handler.lock);
	if (enable) {
		if (s->stream_active)
			ret = -EBUSY;
		else
			ret = s5k_start_streaming(s);
	} else if (s->stream_active) {
		ret = s5k_stop_streaming(s);
		if (pm_runtime_suspended(&s->client->dev))
			s5k_arbitration_release(s);
	}
	mutex_unlock(s->ctrl_handler.lock);
	return ret;
}

static int s5k_enum_mbus_code(struct v4l2_subdev *sd,
			      struct v4l2_subdev_pad_config *cfg,
			      struct v4l2_subdev_mbus_code_enum *code)
{
	struct s5k *s = to_s5k(sd);

	if (code->index)
		return -EINVAL;
	code->code = s->model->mbus_code;
	return 0;
}

static int s5k_enum_frame_size(struct v4l2_subdev *sd,
			       struct v4l2_subdev_pad_config *cfg,
			       struct v4l2_subdev_frame_size_enum *fse)
{
	struct s5k *s = to_s5k(sd);

	if (fse->index >= s->model->num_modes ||
	    fse->code != s->model->mbus_code)
		return -EINVAL;
	fse->min_width = fse->max_width = s->model->modes[fse->index].width;
	fse->min_height = fse->max_height = s->model->modes[fse->index].height;
	return 0;
}

static int s5k_enum_frame_interval(struct v4l2_subdev *sd,
				struct v4l2_subdev_pad_config *cfg,
				struct v4l2_subdev_frame_interval_enum *fie)
{
	struct s5k *s = to_s5k(sd);
	unsigned int i, found = 0;

	if (fie->code != s->model->mbus_code || fie->pad)
		return -EINVAL;
	for (i = 0; i < s->model->num_modes; i++) {
		const struct s5k_mode *mode = &s->model->modes[i];

		if (mode->width != fie->width || mode->height != fie->height ||
		    !mode->stream_mode ||
		    (s->model->model_id == 0x20c4 && mode->width == 4032 &&
		     mode->height == 2268 && !rear_main_60))
			continue;
		if (found++ != fie->index)
			continue;
		fie->interval.numerator = 1000000;
		fie->interval.denominator = div_u64((u64)mode->pixel_rate * 1000000,
						   (u64)mode->line_length * mode->frame_length);
		return 0;
	}
	return -EINVAL;
}

static void s5k_fill_format(struct s5k *s, const struct s5k_mode *mode,
			    struct v4l2_mbus_framefmt *fmt)
{
	fmt->width = mode->width;
	fmt->height = mode->height;
	fmt->code = s->model->mbus_code;
	fmt->field = V4L2_FIELD_NONE;
	fmt->colorspace = V4L2_COLORSPACE_RAW;
	fmt->ycbcr_enc = V4L2_YCBCR_ENC_601;
	fmt->quantization = V4L2_QUANTIZATION_FULL_RANGE;
	fmt->xfer_func = V4L2_XFER_FUNC_NONE;
}

static const struct s5k_mode *s5k_find_mode(struct s5k *s, u32 width, u32 height)
{
	const struct s5k_mode *best = &s->model->modes[0];
	u64 best_diff = U64_MAX;
	unsigned int i;

	for (i = 0; i < s->model->num_modes; i++) {
		const struct s5k_mode *mode = &s->model->modes[i];
		s64 dw = (s64)mode->width - width, dh = (s64)mode->height - height;
		u64 diff = dw * dw + dh * dh;

		if (diff < best_diff) {
			best_diff = diff;
			best = mode;
		}
	}
	return best;
}

/* Validate the selected mode's sensor timing before it can reach the
 * hardware.  This is intentionally conservative: any arithmetic overflow,
 * impossible frame window or missing stream qualification is EINVAL, not a
 * device-memory write. */
static int s5k_validate_mode(const struct s5k *s, const struct s5k_mode *mode)
{
	const struct s5k_model *m = s->model;
	u64 exposure_lines;

	if (!mode || !mode->stream_mode || !mode->regs || !mode->num_regs)
		return -EOPNOTSUPP;
	if (s->model->model_id == 0x20c4 && mode->width == 4032 &&
	    mode->height == 2268 && !rear_main_60)
		return -EOPNOTSUPP;
	if (mode->width == 0 || mode->height == 0 ||
	    mode->line_length < mode->width || mode->frame_length < mode->height)
		return -EINVAL;
	if (mode->frame_length <= m->exposure_margin ||
	    mode->pixel_rate == 0 || mode->link_freq <= 0)
		return -EINVAL;
	exposure_lines = div_u64((u64)mode->pixel_rate * 16,
				 1000ULL * mode->line_length);
	if (exposure_lines > mode->frame_length - m->exposure_margin)
		exposure_lines = mode->frame_length - m->exposure_margin;
	if (exposure_lines < m->exposure_min)
		return -EINVAL;
	/* A mode is accepted only if the 16-bit gain/exposure registers and
	 * the current board endpoint agree with the model contract. */
	if (m->data_lanes && (m->data_lanes != 2 && m->data_lanes != 4))
		return -EINVAL;
	return 0;
}

static int s5k_get_fmt(struct v4l2_subdev *sd, struct v4l2_subdev_pad_config *cfg,
		       struct v4l2_subdev_format *fmt)
{
	struct s5k *s = to_s5k(sd);

	if (fmt->which == V4L2_SUBDEV_FORMAT_TRY) {
		if (!cfg)
			return -EINVAL;
		fmt->format = *v4l2_subdev_get_try_format(sd, cfg, 0);
		return 0;
	}
	mutex_lock(s->ctrl_handler.lock);
	s5k_fill_format(s, s->mode, &fmt->format);
	mutex_unlock(s->ctrl_handler.lock);
	return 0;
}

static int s5k_set_fmt(struct v4l2_subdev *sd, struct v4l2_subdev_pad_config *cfg,
		       struct v4l2_subdev_format *fmt)
{
	struct s5k *s = to_s5k(sd);
	const struct s5k_mode *mode;
	unsigned int i;
	int ret = 0;

	/* MODE_SELECT pins an exact array slot for geometries that carry more
	 * than one source-backed variant (PD vs nonPD twins, 30/24/60 fps rows
	 * at identical geometry). When set it must match the requested
	 * geometry exactly -- no silent substitution. When zero, the historical
	 * nearest-match first-wins selection is preserved. */
	if (s->mode_select && s->mode_select->val >= 1) {
		unsigned int idx = s->mode_select->val - 1;

		if (idx >= s->model->num_modes ||
		    s->model->modes[idx].width != fmt->format.width ||
		    s->model->modes[idx].height != fmt->format.height) {
			dev_err(&s->client->dev,
				"%s: MODE_SELECT=%u does not match %ux%u\n",
				s->model->name, s->mode_select->val,
				fmt->format.width, fmt->format.height);
			return -EINVAL;
		}
		mode = &s->model->modes[idx];
	} else {
		mode = s5k_find_mode(s, fmt->format.width, fmt->format.height);
	}
	s5k_fill_format(s, mode, &fmt->format);
	if (fmt->which == V4L2_SUBDEV_FORMAT_TRY) {
		if (!cfg)
			return -EINVAL;
		*v4l2_subdev_get_try_format(sd, cfg, 0) = fmt->format;
		return 0;
	}
	mutex_lock(s->ctrl_handler.lock);
	if (media_pad_is_streaming(&s->pad)) {
		ret = -EBUSY;
		goto out;
	}
	if (!mode->stream_mode) {
		ret = -EOPNOTSUPP;
		goto out;
	}
	for (i = 0; i < s->num_link_freqs; i++)
		if (s->link_freq_menu[i] == mode->link_freq)
			break;
	if (i == s->num_link_freqs) {
		ret = -EINVAL;
		goto out;
	}
	ret = s5k_mode_ranges(s, mode);
	if (!ret)
		ret = __v4l2_ctrl_s_ctrl(s->link_freq, i);
	if (!ret && mode != s->mode)
		s->mode = mode;
out:
	mutex_unlock(s->ctrl_handler.lock);
	return ret;
}

static int s5k_get_selection(struct v4l2_subdev *sd,
			     struct v4l2_subdev_pad_config *cfg,
			     struct v4l2_subdev_selection *sel)
{
	struct s5k *s = to_s5k(sd);
	const struct s5k_mode *mode = s->mode;

	switch (sel->target) {
	case V4L2_SEL_TGT_CROP:
	case V4L2_SEL_TGT_CROP_DEFAULT:
		sel->r = mode->crop;
		return 0;
	case V4L2_SEL_TGT_CROP_BOUNDS:
	case V4L2_SEL_TGT_NATIVE_SIZE:
		sel->r.top = 0;
		sel->r.left = 0;
		sel->r.width = s->model->native_width;
		sel->r.height = s->model->native_height;
		return 0;
	}
	return -EINVAL;
}

static int s5k_init_cfg(struct v4l2_subdev *sd, struct v4l2_subdev_pad_config *cfg)
{
	struct s5k *s = to_s5k(sd);

	s5k_fill_format(s, &s->model->modes[0],
			v4l2_subdev_get_try_format(sd, cfg, 0));
	return 0;
}

static const struct v4l2_subdev_video_ops s5k_video_ops = {
	.s_stream = s5k_s_stream,
};

static const struct v4l2_subdev_pad_ops s5k_pad_ops = {
	.init_cfg = s5k_init_cfg,
	.enum_mbus_code = s5k_enum_mbus_code,
	.enum_frame_size = s5k_enum_frame_size,
	.enum_frame_interval = s5k_enum_frame_interval,
	.get_fmt = s5k_get_fmt,
	.set_fmt = s5k_set_fmt,
	.get_selection = s5k_get_selection,
};

static const struct v4l2_subdev_ops s5k_subdev_ops = {
	.video = &s5k_video_ops,
	.pad = &s5k_pad_ops,
};

/* ---------------------------------------------------------------- probe */

static void s5k_pinctrl_put(void *data)
{
	pinctrl_put(data);
}

static void s5k_release_firmware(void *data)
{
	release_firmware(data);
}

static int s5k_decode_table(struct device *dev, const struct s5k_fw_view *view,
			   unsigned int index, const struct s5k_reg **result,
			   unsigned int *num)
{
	const u8 *d = s5k_fw_table(view, index);
	u32 offset = s5k_fw_u32(d + 4), count = s5k_fw_u32(d + 8);
	struct s5k_reg *regs;
	unsigned int i;

	regs = devm_kcalloc(dev, count, sizeof(*regs), GFP_KERNEL);
	if (!regs)
		return -ENOMEM;
	for (i = 0; i < count; i++) {
		const u8 *op = view->data + offset + 5 * i;

		regs[i].reg = s5k_fw_u16(op);
		regs[i].val = s5k_fw_u16(op + 2);
		regs[i].len = op[4];
	}
	*result = regs;
	*num = count;
	return 0;
}

/* SHA-256 via the 4.14 async crypto shash API (no crypto/sha2.h sha256()). */
static int s5k_fw_sha256(struct device *dev, const u8 *data, size_t size,
			 u8 *digest)
{
	struct crypto_shash *tfm;
	struct shash_desc *desc;
	u8 *ctx;
	int ret;

	tfm = crypto_alloc_shash("sha256", 0, 0);
	if (IS_ERR(tfm))
		return PTR_ERR(tfm);

	ctx = kzalloc(crypto_shash_descsize(tfm) + sizeof(*desc), GFP_KERNEL);
	if (!ctx) {
		crypto_free_shash(tfm);
		return -ENOMEM;
	}
	desc = (struct shash_desc *)ctx;
	desc->tfm = tfm;
	desc->flags = 0;
	ret = crypto_shash_digest(desc, data, size, digest);
	kfree(ctx);
	crypto_free_shash(tfm);
	return ret;
}

static int s5k_load_firmware(struct s5k *s, const struct s5k_model *base)
{
	struct device *dev = &s->client->dev;
	const struct firmware *fw;
	struct s5k_fw_view view;
	struct s5k_model *model;
	struct s5k_mode *modes;
	struct s5k_burst *bursts;
	u8 digest[SHA256_DIGEST_SIZE], expected[SHA256_DIGEST_SIZE];
	unsigned int i;
	int ret;

	if (!base)
		return -ENODEV;
	ret = request_firmware_direct(&fw, base->firmware_name, dev);
	if (ret)
		return ret;
	ret = s5k_fw_validate(fw->data, fw->size, base->model_id, base->revision,
			      base->num_modes, base->has_master, &view);
	if (ret)
		goto release;
	ret = hex2bin(expected, base->firmware_sha256, sizeof(expected));
	if (ret)
		goto release;
	ret = s5k_fw_sha256(dev, fw->data, fw->size, digest);
	if (ret)
		goto release;
	if (memcmp(digest, expected, sizeof(digest))) {
		ret = -EINVAL;
		goto release;
	}
	ret = devm_add_action_or_reset(dev, s5k_release_firmware, (void *)fw);
	if (ret)
		return ret;
	model = devm_kmemdup(dev, base, sizeof(*model), GFP_KERNEL);
	modes = devm_kmemdup(dev, base->modes,
			     base->num_modes * sizeof(*modes), GFP_KERNEL);
	if (!model || !modes)
		return -ENOMEM;
	model->modes = modes;
	/* Keep the new mode unavailable to ACTIVE format negotiation until
	 * explicitly armed for a guarded physical qualification session. */
	if (base == &s5k2l4_model) {
		modes[2].stream_mode = rear_main_60;
		/* M24A §39 special-purpose gated rows A12..A17 (indices 12..17):
		 * enum-only by default, armed for guarded physical qualification. */
		if (maximum_modes)
			for (i = 12; i < 18; i++)
				modes[i].stream_mode = true;
	}
	if (base == &s5k3p9_model)
		modes[1].stream_mode = maximum_modes;
	if (base == &s5k3m3_model || base == &s5k3j1_model)
		modes[0].stream_mode = maximum_modes;
	if (base == &s5k3m3_model && maximum_modes)
		modes[9].stream_mode = true;  /* A08 1344x756@120 */
	if (base == &s5k3j1_model && maximum_modes)
		for (i = 19; i < 22; i++)    /* A09/A10/A11 high-speed */
			modes[i].stream_mode = true;
	if (base == &s5k4ha_model) {
		/* Section 39 assigns the 4HA A01..A05 FIRMWARE_TABLE_UPDATE to
		 * M23; their tables now exist in the rebuilt container, so arm
		 * them behind maximum_modes for physical qualification while
		 * keeping the ordinary selection on the preserved A00/A06. */
		for (i = 1; i <= 5; i++)
			modes[i].stream_mode = maximum_modes;
		modes[6].stream_mode = maximum_modes;
	}
	ret = s5k_decode_table(dev, &view, 0, &model->global, &model->num_global);
	if (ret)
		return ret;
	for (i = 0; i < model->num_modes; i++) {
		ret = s5k_decode_table(dev, &view, i + 1,
				       &modes[i].regs, &modes[i].num_regs);
		if (ret)
			return ret;
	}
	if (base->has_master) {
		ret = s5k_decode_table(dev, &view, view.tables - 1,
				       &model->master, &model->num_master);
		if (ret)
			return ret;
	}
	bursts = devm_kcalloc(dev, view.bursts, sizeof(*bursts), GFP_KERNEL);
	if (view.bursts && !bursts)
		return -ENOMEM;
	for (i = 0; i < view.bursts; i++) {
		const u8 *d = s5k_fw_burst(&view, i);

		bursts[i].data = fw->data + s5k_fw_u32(d);
		bursts[i].len = s5k_fw_u32(d + 4);
	}
	model->bursts = bursts;
	model->num_bursts = view.bursts;
	s->model = model;
	return 0;
release:
	release_firmware(fw);
	return ret;
}

static int s5k_probe(struct i2c_client *client)
{
	struct device *dev = &client->dev;
	struct s5k *s;
	int i, ret;

	if (rear_only && of_device_get_match_data(dev) != &s5k2l4_model &&
	    !(rear_extra && of_device_get_match_data(dev) == &s5k3p9_model &&
	      client->addr == 0x2d) &&
	    !(rear_tele && of_device_get_match_data(dev) == &s5k3m3_model &&
	      client->addr == 0x2d && i2c_adapter_id(client->adapter) == 6) &&
	    !(front_main && of_device_get_match_data(dev) == &s5k3j1_model &&
	      client->addr == 0x10 && i2c_adapter_id(client->adapter) == 2) &&
	    !(front_aux && of_device_get_match_data(dev) == &s5k4ha_model &&
	      client->addr == 0x10 && i2c_adapter_id(client->adapter) == 6))
		return -ENODEV;

	s = devm_kzalloc(dev, sizeof(*s), GFP_KERNEL);
	if (!s)
		return -ENOMEM;
	s->client = client;
	ret = s5k_load_firmware(s, of_device_get_match_data(dev));
	if (ret)
		return dev_err_probe(dev, ret, "sensor runtime data unavailable or invalid\n");
	/* Rebinding must restore a stream-qualified format, not a full-size
	 * enumeration-only mode that the receiver cannot start. */
	for (i = 0; i < s->model->num_modes; i++)
		if (s->model->modes[i].stream_mode)
			break;
	if (i == s->model->num_modes)
		return -EOPNOTSUPP;
	s->mode = &s->model->modes[i];
	v4l2_i2c_subdev_init(&s->sd, client, &s5k_subdev_ops);
	snprintf(s->sd.name, sizeof(s->sd.name), "%s %d-%04x", s->model->name,
		 i2c_adapter_id(client->adapter), client->addr);

	/* Build the unique link-frequency menu from the same source-backed
	 * model table as stream modes.  Endpoint lane/link validation is done
	 * from the binding's live topology before v4l2_async_register_subdev:
	 * the DT remains the single authority.  (The old probe helper parsed
	 * the *local* sensor endpoint; its link-frequencies live on the CSIS
	 * endpoint, so it made every switchable sensor fail before probe.) */
	s->link_freq_menu = devm_kcalloc(dev, s->model->num_modes,
					 sizeof(s64), GFP_KERNEL);
	if (!s->link_freq_menu)
		return -ENOMEM;
	for (i = 0; i < s->model->num_modes; i++) {
		unsigned int j;

		for (j = 0; j < s->num_link_freqs; j++)
			if (s->link_freq_menu[j] == s->model->modes[i].link_freq)
				break;
		if (j == s->num_link_freqs)
			s->link_freq_menu[s->num_link_freqs++] =
				s->model->modes[i].link_freq;
	}

	s->xclk = devm_clk_get(dev, "mclk");
	if (IS_ERR(s->xclk))
		return dev_err_probe(dev, PTR_ERR(s->xclk), "mclk\n");
	s->mclk_mux = devm_clk_get(dev, "mclk-mux");
	if (IS_ERR(s->mclk_mux))
		return dev_err_probe(dev, PTR_ERR(s->mclk_mux),
				     "missing required mclk-mux (check live overlay)\n");

	s->supplies = devm_kcalloc(dev, s->model->num_supplies,
				   sizeof(*s->supplies), GFP_KERNEL);
	if (!s->supplies)
		return -ENOMEM;
	/* Never power a sensor with missing explicit board supply bindings:
	 * the downstream regulator core can otherwise return dummy regulators.
	 * A supply is resolved either from the sensor node's <name>-supply
	 * phandle, or -- for the rev26 3M3 AF/OIS/IO rails that the native
	 * node does not carry as phandles -- by the exact vendor regulator
	 * name from the stock NORMAL ON sequence. The optional getter rejects
	 * a missing rail instead of returning a dummy regulator. */
	for (i = 0; i < s->model->num_supplies; i++) {
		char property[48];
		struct device_node *rail;
		struct regulator *reg;

		s->supplies[i].supply = s->model->supplies[i];
		snprintf(property, sizeof(property), "%s-supply",
			 s->supplies[i].supply);
		rail = of_parse_phandle(dev->of_node, property, 0);
		if (rail) {
			if (!of_device_is_available(rail)) {
				of_node_put(rail);
				return dev_err_probe(dev, -EINVAL,
						     "disabled %s provider\n",
						     property);
			}
			of_node_put(rail);
			reg = devm_regulator_get(dev, s->supplies[i].supply);
		} else {
			reg = devm_regulator_get_optional(dev,
							  s->supplies[i].supply);
		}
		if (IS_ERR(reg))
			return dev_err_probe(dev, PTR_ERR(reg),
					     "missing supply %s\n",
					     s->supplies[i].supply);
		s->supplies[i].consumer = reg;
	}

	s->reset = devm_gpiod_get(dev, "reset", GPIOD_ASIS);
	if (IS_ERR(s->reset))
		return dev_err_probe(dev, PTR_ERR(s->reset), "reset GPIO\n");
	if (!gpiod_is_active_low(s->reset))
		return dev_err_probe(dev, -EINVAL, "reset must be active low\n");

	/* Stock 3M3 NORMAL ON also releases the OIS MCU reset after sensor
	 * reset. The rev26 board keeps that GPIO on the vendor sensor-module
	 * node (gpio_ois_reset = <&gpg0 6 1>); read it from that pinned node
	 * instead of guessing a controller/pin here. */
	if (s->model->ois_reset_node) {
		struct device_node *mod = of_find_node_by_path(s->model->ois_reset_node);
		enum of_gpio_flags oflags = 0;
		int gpio;

		if (!mod)
			return dev_err_probe(dev, -ENODEV, "missing %s\n",
					     s->model->ois_reset_node);
		gpio = of_get_named_gpio_flags(mod, "gpio_ois_reset", 0, &oflags);
		of_node_put(mod);
		if (gpio < 0)
			return dev_err_probe(dev, gpio, "ois reset GPIO\n");
		ret = devm_gpio_request_one(dev, gpio, GPIOF_OUT_INIT_LOW,
					    "s5k-ois-reset");
		if (ret)
			return dev_err_probe(dev, ret, "ois reset request\n");
		s->ois_reset = gpio;
		s->ois_reset_valid = true;
	}

	if (s->model->mux_state >= 0) {
		s->mux = devm_mux_control_get(dev, NULL);
		if (IS_ERR(s->mux))
			return dev_err_probe(dev, PTR_ERR(s->mux), "mux\n");
	}
	if ((!!s->mux) != (s->model->mux_state >= 0))
		return dev_err_probe(dev, -EINVAL, "missing required shared mux\n");

	s->pins = pinctrl_get(dev);
	if (IS_ERR(s->pins))
		return dev_err_probe(dev, PTR_ERR(s->pins), "MCLK pinctrl\n");
	ret = devm_add_action_or_reset(dev, s5k_pinctrl_put, s->pins);
	if (ret)
		return ret;
	s->pins_idle = pinctrl_lookup_state(s->pins, "default");
	s->pins_active = pinctrl_lookup_state(s->pins, "camera-on");
	if (IS_ERR(s->pins_idle) || IS_ERR(s->pins_active))
		return dev_err_probe(dev, -EINVAL, "MCLK pin states\n");

	/* Tie this reference to the sensor lifetime, not the long-lived
	 * adapter. Repeated failed probes must not accumulate references. */
	if (!client->adapter->dev.parent)
		return -ENODEV;
	s->i2c_pins = pinctrl_get(client->adapter->dev.parent);
	if (IS_ERR(s->i2c_pins))
		return dev_err_probe(dev, PTR_ERR(s->i2c_pins), "I2C pinctrl\n");
	ret = devm_add_action_or_reset(dev, s5k_pinctrl_put, s->i2c_pins);
	if (ret)
		return ret;
	s->i2c_on = pinctrl_lookup_state(s->i2c_pins, "on_i2c");
	s->i2c_off = pinctrl_lookup_state(s->i2c_pins, "off_i2c");
	if (IS_ERR(s->i2c_on) || IS_ERR(s->i2c_off))
		return dev_err_probe(dev, -EINVAL, "I2C on/off pin states\n");

	/* All resources acquired. Logical one asserts the active-low reset. */
	ret = gpiod_direction_output(s->reset, 1);
	if (ret)
		return dev_err_probe(dev, ret, "assert reset\n");
	ret = s5k_power_on(dev);
	if (ret)
		return ret;

	ret = s5k_check_id(s);
	if (ret)
		goto err_power_off;

	ret = s5k_init_controls(s);
	if (ret) {
		dev_err(dev, "%s: control setup failed: %d\n", s->model->name, ret);
		goto err_power_off;
	}

	s->sd.flags |= V4L2_SUBDEV_FL_HAS_DEVNODE;
	s->sd.entity.function = MEDIA_ENT_F_CAM_SENSOR;
	s->pad.flags = MEDIA_PAD_FL_SOURCE;
	ret = media_entity_pads_init(&s->sd.entity, 1, &s->pad);
	if (ret) {
		dev_err(dev, "%s: media pad init failed: %d\n", s->model->name, ret);
		goto err_ctrls;
	}

	pm_runtime_set_active(dev);
	pm_runtime_get_noresume(dev);
	pm_runtime_enable(dev);
	pm_runtime_set_autosuspend_delay(dev, 1000);
	pm_runtime_use_autosuspend(dev);

	ret = v4l2_async_register_subdev(&s->sd);
	if (ret) {
		dev_err(dev, "%s: async subdev registration failed: %d\n", s->model->name, ret);
		goto err_subdev;
	}

	pm_runtime_put_autosuspend(dev);
	return 0;

err_subdev:
	pm_runtime_disable(dev);
	pm_runtime_put_noidle(dev);
	pm_runtime_set_suspended(dev);
	media_entity_cleanup(&s->sd.entity);
err_ctrls:
	v4l2_ctrl_handler_free(&s->ctrl_handler);
err_power_off:
	if (pm_runtime_status_suspended(dev) || !pm_runtime_enabled(dev))
		s5k_power_off(dev);
	return ret;
}

static int s5k_remove(struct i2c_client *client)
{
	struct v4l2_subdev *sd = i2c_get_clientdata(client);
	struct s5k *s = to_s5k(sd);
	struct device *dev = &client->dev;

	v4l2_async_unregister_subdev(sd);
	/* The CSIS host registers this subdev into its own v4l2 device on async
	 * bind. Drop that registration if it is still held so unloading this module
	 * cannot leave a dangling media entity in the host's media device. */
	if (sd->v4l2_dev)
		v4l2_device_unregister_subdev(sd);
	media_entity_cleanup(&sd->entity);
	v4l2_ctrl_handler_free(&s->ctrl_handler);

	pm_runtime_disable(dev);
	if (!pm_runtime_status_suspended(dev))
		s5k_power_off(dev);
	pm_runtime_set_suspended(dev);
	return 0;
}

static const struct of_device_id s5k_of_match[] = {
	{ .compatible = "samsung,s5k3p9", .data = &s5k3p9_model },
	{ .compatible = "samsung,s5k3m3", .data = &s5k3m3_model },
	{ .compatible = "samsung,s5k3j1", .data = &s5k3j1_model },
	{ .compatible = "samsung,s5k4ha", .data = &s5k4ha_model },
	{ .compatible = "samsung,s5k2l4", .data = &s5k2l4_model },
	{ }
};
MODULE_DEVICE_TABLE(of, s5k_of_match);

static const struct dev_pm_ops s5k_pm_ops = {
	SET_RUNTIME_PM_OPS(s5k_power_off, s5k_power_on, NULL)
};

static struct i2c_driver s5k_driver = {
	.driver = {
		.name = "s5k-cis",
		.of_match_table = s5k_of_match,
		.pm = &s5k_pm_ops,
	},
	.probe_new = s5k_probe,
	.remove = s5k_remove,
};
module_i2c_driver(s5k_driver);

MODULE_DESCRIPTION("Samsung S5K image sensor driver (Galaxy S10)");
MODULE_LICENSE("GPL");

MODULE_FIRMWARE("samsung/s10/s5k3p9.s5k");
MODULE_FIRMWARE("samsung/s10/s5k3m3.s5k");
MODULE_FIRMWARE("samsung/s10/s5k3j1.s5k");
MODULE_FIRMWARE("samsung/s10/s5k2l4.s5k");
MODULE_FIRMWARE("samsung/s10/s5k4ha.s5k");
