// SPDX-License-Identifier: GPL-2.0-only
/*
 * Exynos 9820 MIPI CSI-2 receiver (CSIS) with its CSISX4 write DMA.
 *
 * Ported from s10-linux post-6.x driver to the 4.14.253 downstream kernel.
 * Media graph: sensor [0] ---> [0] csis [1] ---> [0] video capture node.
 *
 * The write DMA has a ring of address slots; each finished slot is handed
 * back to userspace only after a replacement is armed. On starvation the
 * slot remains owned by the driver, the frame is dropped and sequence skips.
 *
 * s10-isppre-hold.ko retains the qualified runtime power-domain lifetime.
 * The downstream kernel restores CMU state through CAL/pmucal on power-up.
 */
#include <linux/bitfield.h>
#include <linux/clk.h>
#include <linux/debugfs.h>
#include <linux/delay.h>
#include <linux/dma-mapping.h>
#include <linux/interrupt.h>
#include <linux/io.h>
#include <linux/iommu.h>
#include <linux/of_platform.h>
#include <linux/ktime.h>
#include <linux/mfd/syscon.h>
#include <linux/mm.h>
#include <linux/module.h>
#include <linux/of.h>
#include <linux/platform_device.h>
#include <linux/pm_runtime.h>
#include <linux/regmap.h>
#include <linux/seq_file.h>
#include <linux/sizes.h>
#include <media/media-device.h>
#include <media/v4l2-async.h>
#include <media/v4l2-common.h>
#include <media/v4l2-device.h>
#include <media/v4l2-dev.h>
#include <media/v4l2-fwnode.h>
#include <media/v4l2-ioctl.h>
#include <media/v4l2-mc.h>
#include <media/v4l2-subdev.h>
#include <media/videobuf2-dma-contig.h>
#include <media/videobuf2-v4l2.h>

#include "exynos9820-csis-settle.h"
#include "s10-compat.h"

#define DRV_NAME "exynos9820-csis"

#define CSIS_BUS_HZ 400000000UL
/* Next source-supported ISPPRE bus parent (PLL_SHARED0_DIV4). The 400 MHz
 * parent cannot drain a 4032/4608-pixel line in time: the receiver raises
 * ERR_OVER (bit 4) and aborts after 16 receiver errors. Raising the bus to
 * this parent removes the overflow for those wide lines without touching
 * any other register contract. */
#define CSIS_BUS_HZ_WIDE 533000000UL
#define CSIS_WIDE_LINE_PX 3024

/* The downstream clk-exynos9820 omits the ISPPRE bus divider (CLKCMU_ISPPRE_BUS)
 * and drives "UMUX_CLKCMU_ISPPRE_BUS" (clock 380) through a user mux whose only
 * high-rate parent is that divider. At power-on the divider stays at /16 and the
 * user mux selects OSC, so every ISPPRE ACLK runs at 26 MHz and the receiver
 * overflows. The built-in CCF clock (VCLK) cannot reach the divider, but the
 * documented CAL RA entry point (ra_set_rate) is exported and programs exactly
 * the mux/divider fields the CCF provider itself uses. The divider is not driven
 * by any DVFS governor in this kernel (verified), so this is the supported,
 * provider-consistent way to request the source-verified 400 MHz (PLL_SHARED2_DIV2)
 * before streaming, with restore on suspend. */
extern int ra_set_rate(unsigned int id, unsigned int rate);
extern unsigned int ra_recalc_rate(unsigned int id);

#define CAL_ISPPRE_BUS_DIV    0x05000033 /* CLKCMU_ISPPRE_BUS divider */
#define CAL_ISPPRE_BUS_USER   0x040100ce /* MUX_CLKCMU_ISPPRE_BUS_USER */
#define CAL_ISPPRE_BUS_PARENT 0x0400001c /* MUX_CLKCMU_ISPPRE_BUS (parent select) */
#define CAL_ISPPRE_OSC_HZ     26000000UL
/* ISPPRE bus rate experiment knob (default: the qualified 400 MHz
 * PLL_SHARED2_DIV2 parent). The parent mux can also select PLL_SHARED0_DIV4
 * (533 MHz), PLL_SHARED1_DIV4 (466 MHz) and PLL_SHARED4 (666 MHz) - the
 * only rates exposed by cmucal_mux_clkcmu_isppre_bus_parents. 0 = default. */
static unsigned int bus_hz;
module_param(bus_hz, uint, 0644);
MODULE_PARM_DESC(bus_hz, "ISPPRE bus rate override in Hz (0: auto by line width)");
static unsigned long csis_bus_hz_for_width(u32 width)
{
	return width > CSIS_WIDE_LINE_PX ? CSIS_BUS_HZ_WIDE : CSIS_BUS_HZ;
}
static unsigned int settle;
module_param(settle, uint, 0644);
MODULE_PARM_DESC(settle, "D-PHY T_HS_SETTLE override (0: Samsung's table for the lane rate)");
static int dc_combo = -1;
module_param(dc_combo, int, 0644);
MODULE_PARM_DESC(dc_combo, "D/C-combo PHY lane setup: -1 from the device tree, 0 off, 1 on");
static unsigned int vc0_pixel_mode = 1;
module_param(vc0_pixel_mode, uint, 0644);
MODULE_PARM_DESC(vc0_pixel_mode, "CSIS image channel pixels per clock: 0 single, 1 dual (Samsung), 2 quad");
/* Keep the previously bounded 10 KiB split. The downstream dynamic 0x480
 * setting caused a hang in Mission 05 and is not qualified for this path. */
static unsigned int sram_split = 0x280;
module_param(sram_split, uint, 0644);
static unsigned int interleave = 2;
module_param(interleave, uint, 0644);

/* ---- CSIS v5.2 registers ------------------------------------------------- */
#define CSIS_CMN_CTRL		0x004
#define   CMN_CSI_EN		BIT(0)
#define   CMN_SW_RESET		BIT(1)
#define   CMN_LANE_SHIFT	8
#define   CMN_INTERLEAVE_SHIFT	10
#define   CMN_UPDATE_SHADOW	GENMASK(19, 16)
#define   CMN_QCHANNEL_EN	BIT(20)
#define   CMN_PHY_SEL		BIT(21)
#define CSIS_INT_MSK0		0x010
#define CSIS_INT_SRC0		0x014
#define CSIS_INT_MSK1		0x018
#define CSIS_INT_SRC1		0x01c
#define CSIS_ISP_CONFIG_CH0	0x040
#define   ISP_DUAL_PIXEL	BIT(12)
#define CSIS_ISP_RESOL_CH0	0x044
#define CSIS_ISP_CONFIG_CH1	0x050
#define CSIS_ISP_RESOL_CH1	0x054
#define   ISP_QUAD_PIXEL	(2 << 12)
#define CSIS_DEBUG_OPTION	0x500
#define CSIS_PHY_CMN_CTRL	0x704
/* Stock v5_2 receiver masks: MSK0 additionally unmasks FRAMEEND lane 0
 * (SRC0 bit 20) and FRAMESTART lane 0 (SRC0 bit 24); MSK1 is 0xFFF0. */
#define CSIS_ERR_MASK0		0x011fff1f
#define CSIS_ERR_MASK1		0x0000fff0
#define MIPI_DT_RAW10		0x2b

/* ---- CSISX4 write-DMA channel registers --------------------------------- */
#define DMA_CTRL		0x000
#define   DMA_ENABLE		BIT(0)
#define DMA_FMT_PACK12	0x0008
#define   DMA_UPDT_PTR_EN	BIT(1)
#define   DMA_UPDT_FRAMEPTR	GENMASK(6, 2)
#define DMA_FMT			0x004
#define DMA_ADDR(n)		(0x010 + 4 * (n))
#define DMA_ACT_CTRL		0x090
#define   DMA_ACT_FRAMEPTR	GENMASK(6, 2)
#define DMA_RESOL		0x0a4
#define DMA_FCNTSEQ		0x0b0
#define DMA_DATA_CTRL		0x400
/* Exact v7 chain: SCM_WO_PAF_HW routes CSI-A/B/C/E directly to DMA0/1/2/3
 * with SC_CON2/3/4/5[2:0] = 0. No PDP or DSP routing is needed. */
#define ISPPRE_GLUE_PA          0x17020000UL
#define ISPPRE_DMA_MUX_MASK     GENMASK(2, 0)
#define DMA_INT_MASK		0x404
#define DMA_INT_SRC		0x408
#define   DMA_INT_FRM_START	BIT(4)
#define   DMA_INT_FRM_END	BIT(8)
#define   DMA_INT_ERROR		BIT(12)
#define   DMA_INT_ABORT_DONE	BIT(16)
#define   DMA_INT_OVERLAP	BIT(20) /* only VC0 belongs to this capture queue */
#define   DMA_INT_DROP		BIT(24)
#define DMA_OWNED_STATUS		(DMA_IRQ_MASK | DMA_INT_ABORT_DONE | BIT(0))
#define DMA_CMN_CTRL		0x414
#define DMA_ERR_CODE            0x418
#define DMA_OTF_FORMAT		0x41c
#define DMA_IRQ_MASK		(DMA_INT_FRM_START | DMA_INT_FRM_END | \
				 DMA_INT_ERROR | DMA_INT_OVERLAP | DMA_INT_DROP)

/* ---- CSISX4 PDP DMA top -------------------------------------------------- */
#define TOP_ARB_PRI		0x00
#define TOP_CTRL		0x08
#define   TOP_IP_PROCESSING	BIT(1)
#define TOP_SRAM_SPLIT		0x0c
#define TOP_MATRIX		0x10

#define CSIS_PAD_SINK		0
#define CSIS_PAD_SRC		1
#define CSIS_NUM_PADS		2
#define CSIS_NUM_SLOTS		3
/* The DMA top is shared by all receiver instances. Serialize streams until
 * a common resource manager can arbitrate SRAM, clocks and routing. */
static DEFINE_MUTEX(csis_stream_lock);
static struct csis *csis_stream_owner;
static bool csis_handoff, csis_stop_failed;

/* Fence STREAMON before media graph traversal as well as before clocks/PHY.
 * The runtime holds its flock across this bounded bind transaction. */
static int csis_set_handoff(const char *val, const struct kernel_param *kp)
{
	bool requested;
	int ret = kstrtobool(val, &requested);

	if (ret)
		return ret;
	mutex_lock(&csis_stream_lock);
	if (csis_stop_failed)
		ret = -EIO;
	else if (csis_stream_owner)
		ret = -EBUSY;
	else
		csis_handoff = requested;
	mutex_unlock(&csis_stream_lock);
	return ret;
}

static const struct kernel_param_ops csis_handoff_ops = {
	.set = csis_set_handoff,
	.get = param_get_bool,
};
module_param_cb(handoff, &csis_handoff_ops, &csis_handoff, 0600);
MODULE_PARM_DESC(handoff, "Fence streams during an idle sensor binding transaction");

static int csis_claim_stream(struct csis *c)
{
	int ret = 0;

	mutex_lock(&csis_stream_lock);
	if (csis_stop_failed)
		ret = -EIO;
	else if (csis_handoff || csis_stream_owner)
		ret = -EBUSY;
	else
		csis_stream_owner = c;
	mutex_unlock(&csis_stream_lock);
	return ret;
}

static void csis_release_stream(struct csis *c)
{
	mutex_lock(&csis_stream_lock);
	if (csis_stream_owner == c)
		csis_stream_owner = NULL;
	mutex_unlock(&csis_stream_lock);
}

#define CSIS_MIN_WIDTH		64
#define CSIS_MAX_WIDTH		4608
#define CSIS_MIN_HEIGHT		64
#define CSIS_MAX_HEIGHT		3456
#define CSIS_WIDTH_ALIGN	8
#define CSIS_IOVA_BASE 0x10000000UL
#define CSIS_IOVA_STRIDE SZ_32M

enum { C_CSIS, C_DMA, C_TOP_DMA, C_MMU, C_BUS, C_NUM };

struct csis_format {
	u32 mbus_code;
	u32 fourcc;
};

static const struct csis_format csis_formats[] = {
	{ MEDIA_BUS_FMT_SBGGR10_1X10, V4L2_PIX_FMT_SBGGR10 },
	{ MEDIA_BUS_FMT_SGBRG10_1X10, V4L2_PIX_FMT_SGBRG10 },
	{ MEDIA_BUS_FMT_SGRBG10_1X10, V4L2_PIX_FMT_SGRBG10 },
	{ MEDIA_BUS_FMT_SRGGB10_1X10, V4L2_PIX_FMT_SRGGB10 },
};

struct csis_buffer {
	struct vb2_v4l2_buffer vb;
	struct list_head list;
	dma_addr_t dma;
	size_t mapped_size;
};
#define to_csis_buffer(v) container_of(v, struct csis_buffer, vb)

/* One notifier per alternative endpoint: 4.14 complete() otherwise waits
 * for both 3M3 and 3J1, although only one may own the shared receiver. */
struct csis_route {
	struct v4l2_async_notifier notifier;
	struct csis *csis;
};

/* Source-backed receiver contracts (Section 39 matrix / stock module cfgs).
 * One sensor class per remote compatible. The PD tail geometry is not a
 * hardcoded table: the sensor exports it as RO user controls for its active
 * mode, and the receiver programs ISP_RESOL_CH1 from those values. */
enum csis_sensor {
	CSIS_SENSOR_NONE = 0,
	CSIS_SENSOR_2L4,	/* rear main, 4 lanes, PD_MOD3 QUAD tails */
	CSIS_SENSOR_3P9,	/* rear ultrawide, 4 lanes, identity */
	CSIS_SENSOR_3M3,	/* rear telephoto, 4 lanes, DUAL tails */
	CSIS_SENSOR_3J1,	/* front main, 4 lanes, QUAD tails (nonPD rows: none) */
	CSIS_SENSOR_4HA,	/* front auxiliary, 2 lanes, identity */
};

struct csis {
	struct device *dev;
	struct device *dma_master, *sysmmu;
	struct iommu_domain *domain;
	bool iommu_active, sysmmu_powered;
	struct dentry *dbg;
	void __iomem *regs, *top, *rst, *phy, *dma, *isppre;
	struct regmap *pmu;
	u32 pmu_phy_offset, phy_reset_bit;
	bool phy_dc_combo;
	bool phy_split_2lane;
	unsigned int sensor;	/* enum csis_sensor of the bound remote */
	bool pd_tail;		/* active mode carries a VC_IN(1) PD tail */
	u32 tail_w, tail_h;	/* tail geometry from the sensor RO controls */
	unsigned int lanes, nr_sensors;
	struct clk *clk[C_NUM];
	unsigned long old_bus_rate;
	bool rate_set;
	unsigned long old_div_rate, old_mux_rate, old_parent_rate;
	unsigned long bus_want;
	int irq_csis, irq_dma;

	struct media_device mdev;
	struct v4l2_device v4l2_dev;
	/* The shared receiver can have multiple registered peers (3M3 + 3J1).
	 * Only the most-recently bound peer owns the hardware route; keeping the
	 * full array prevents an old peer from reserving the single active slot. */
	struct v4l2_subdev **remotes;
	unsigned int max_sensors, nr_bound, active_remote;
	struct v4l2_async_notifier notifier;
	struct csis_route *routes;
	unsigned int registered_routes;
	struct v4l2_subdev sd;
	struct media_pad pads[CSIS_NUM_PADS];
	/* 4.14 has no subdev active-state tracking; keep the sink format here. */
	struct v4l2_mbus_framefmt fmt_sink;
	bool registered;

	struct video_device vdev;
	struct media_pad vdev_pad;
	struct media_pipeline vdev_pipe;
	struct vb2_queue queue;
	struct mutex lock;		/* video node and vb2 */
	struct v4l2_pix_format fmt;

	spinlock_t qlock;
	struct list_head queued;
	struct csis_buffer *slot[CSIS_NUM_SLOTS];
	unsigned int cur_slot;
	u64 frame_ts;
	u32 sequence;
	bool frame_error, frame_active, irqs_quiesced;
	bool running;

	unsigned long n_done, n_dropped, n_errors, n_csis_errors;
	unsigned long n_rx_frames;
	unsigned int num_slots;
	u32 mux_offset, saved_mux;
	u32 last_rx0, last_rx1, last_dma, last_dma_error;
	u32 dma_log[16];	/* ring of raw DMA_INT_SRC reads (diagnostics) */
	u32 dma_log_idx;
	u32 start_ctrl, start_active, start_mux;
	u32 diag_cmn, diag_phy, diag_cfg[4], diag_res[4], diag_frame[4];
	u32 diag_dma_ctrl, diag_dma_act, diag_dma_seq, diag_top[8];
	bool fatal_error, route_saved;
	u32 fail_reason;
};

static inline struct csis *sd_to_csis(struct v4l2_subdev *sd)
{
	return container_of(sd, struct csis, sd);
}

/* Kernel #13 uses a downstream unmanaged SysMMU domain. Native overlay
 * devices are absent from its boot-time domain-clients list. Use the existing
 * unbound sensor master, whose ISPPRE SysMMU was resolved at boot, with a
 * private domain through the exported generic IOMMU API. No vendor driver
 * runs, no DT mutation, and the original domain's mappings are untouched. */
static void csis_iommu_release(void *data)
{
	struct csis *c = data;

	iommu_domain_free(c->domain);
	put_device(c->sysmmu);
	put_device(c->dma_master);
}

static int csis_iommu_init(struct csis *c, resource_size_t receiver)
{
	struct device_node *node, *mmu;
	struct platform_device *master, *provider;
	char path[64];
	int ret;

	if (!IS_ENABLED(CONFIG_EXYNOS_IOMMU) ||
	    IS_ENABLED(CONFIG_VIDEO_EXYNOS_FIMC_IS2))
		return -ENODEV;
	snprintf(path, sizeof(path), "/fimc_is_sensor@%llx", (unsigned long long)receiver);
	node = of_find_node_by_path(path);
	if (!node)
		return -ENODEV;
	master = of_find_device_by_node(node);
	mmu = of_parse_phandle(node, "iommus", 0);
	of_node_put(node);
	provider = mmu ? of_find_device_by_node(mmu) : NULL;
	of_node_put(mmu);
	if (!master || !provider) {
		if (master) put_device(&master->dev);
		if (provider) put_device(&provider->dev);
		return -EPROBE_DEFER;
	}
	if (master->dev.driver || !provider->dev.driver) {
		put_device(&provider->dev);
		put_device(&master->dev);
		return -EBUSY;
	}
	/* With FIMC disabled the original master has never probed, so its
	 * standard OF DMA setup may still be pending. Resolve its unchanged
	 * boot-time iommus/domain-clients through the exported core helper. */
	if (!master->dev.archdata.iommu) {
		ret = of_dma_configure(&master->dev, master->dev.of_node);
		if (ret || !master->dev.archdata.iommu) {
			put_device(&provider->dev);
			put_device(&master->dev);
			return ret ?: -ENODEV;
		}
	}
	/* vb2 uses identity DMA allocations here; the private domain translates
	 * their physical addresses for the 32-bit hardware. */
	if (c->dev->dma_pfn_offset || c->dev->archdata.iommu) {
		put_device(&provider->dev);
		put_device(&master->dev);
		return -EINVAL;
	}
	c->domain = iommu_domain_alloc(&platform_bus_type);
	if (!c->domain) {
		put_device(&provider->dev);
		put_device(&master->dev);
		return -ENOMEM;
	}
	c->dma_master = &master->dev;
	c->sysmmu = &provider->dev;
	return devm_add_action_or_reset(c->dev, csis_iommu_release, c);
}

static int csis_iommu_start(struct csis *c)
{
	int ret;

	/* The common stream mutex and disabled vendor driver protect this owner.
	 * Refuse a SysMMU already powered by another consumer. */
	if (c->dma_master->driver || !pm_runtime_suspended(c->sysmmu))
		return -EBUSY;
	ret = iommu_attach_device(c->domain, c->dma_master);
	if (ret)
		return ret;
	c->iommu_active = true;
	ret = pm_runtime_resume_and_get(c->sysmmu);
	if (ret < 0) {
		iommu_detach_device(c->domain, c->dma_master);
		c->iommu_active = false;
		return ret;
	}
	c->sysmmu_powered = true;
	return 0;
}

static void csis_iommu_stop(struct csis *c)
{
	if (c->iommu_active) {
		iommu_detach_device(c->domain, c->dma_master);
		c->iommu_active = false;
	}
	if (c->sysmmu_powered) {
		pm_runtime_put_sync(c->sysmmu);
		c->sysmmu_powered = false;
	}
}

static void rmw(void __iomem *p, u32 mask, u32 val)
{
	writel((readl(p) & ~mask) | (val & mask), p);
}

static const struct csis_format *csis_find_code(u32 code)
{
	unsigned int i;

	for (i = 0; i < ARRAY_SIZE(csis_formats); i++)
		if (csis_formats[i].mbus_code == code)
			return &csis_formats[i];
	return NULL;
}

static const struct csis_format *csis_find_fourcc(u32 fourcc)
{
	unsigned int i;

	for (i = 0; i < ARRAY_SIZE(csis_formats); i++)
		if (csis_formats[i].fourcc == fourcc)
			return &csis_formats[i];
	return NULL;
}

/* ------------------------------------------------------------- hardware */

static int csis_runtime_resume(struct device *dev)
{
	struct csis *c = dev_get_drvdata(dev);
	unsigned long want = bus_hz ?: (c->bus_want ?: CSIS_BUS_HZ);
	int ret, i;

	/* genpd has powered ISPPRE before this callback. Program the ISPPRE
	 * bus divider then the user mux through the exported CAL RA entry point
	 * so all ISPPRE ACLKs reach the qualified 400 MHz (PLL_SHARED2_DIV2).
	 * When the bus_hz experiment knob asks for another rate, also select
	 * the matching parent of MUX_CLKCMU_ISPPRE_BUS (PLL_SHARED0_DIV4 =
	 * 533 MHz, PLL_SHARED1_DIV4 = 466 MHz, PLL_SHARED4 = 666 MHz).
	 * Record the prior rates for exact restore on suspend. */
	c->old_bus_rate = clk_get_rate(c->clk[C_BUS]);
	c->old_div_rate = ra_recalc_rate(CAL_ISPPRE_BUS_DIV);
	c->old_mux_rate = ra_recalc_rate(CAL_ISPPRE_BUS_USER);
	c->old_parent_rate = 0;
	ret = clk_prepare_enable(c->clk[C_BUS]);
	if (ret)
		return ret;
	c->rate_set = true;
	if (want != CSIS_BUS_HZ) {
		c->old_parent_rate = ra_recalc_rate(CAL_ISPPRE_BUS_PARENT);
		ret = ra_set_rate(CAL_ISPPRE_BUS_PARENT, want);
	}
	if (!ret)
		ret = ra_set_rate(CAL_ISPPRE_BUS_DIV, want);
	if (!ret)
		ret = ra_set_rate(CAL_ISPPRE_BUS_USER, want);
	if (ret || ra_recalc_rate(CAL_ISPPRE_BUS_USER) != want ||
	    clk_get_rate(c->clk[C_BUS]) != want) {
		dev_err(dev, "STREAMON blocked: ISPPRE bus=%lu needs %lu Hz (ra=%d div=%u mux=%u parent=%u)\n",
			clk_get_rate(c->clk[C_BUS]), want, ret,
			ra_recalc_rate(CAL_ISPPRE_BUS_DIV), ra_recalc_rate(CAL_ISPPRE_BUS_USER),
			ra_recalc_rate(CAL_ISPPRE_BUS_PARENT));
		ret = ret ?: -ERANGE;
		i = C_CSIS;
		goto err;
	}
	for (i = C_CSIS; i <= C_MMU; i++) {
		ret = clk_prepare_enable(c->clk[i]);
		if (ret)
			goto err;
	}
	for (i = C_CSIS; i <= C_MMU; i++) {
		if (clk_get_rate(c->clk[i]) != want) {
			ret = -ERANGE;
			i = C_MMU + 1;
			goto err;
		}
	}
	return 0;
err:
	while (i-- > C_CSIS)
		clk_disable_unprepare(c->clk[i]);
	if (c->rate_set) {
		ra_set_rate(CAL_ISPPRE_BUS_USER, c->old_mux_rate);
		ra_set_rate(CAL_ISPPRE_BUS_DIV, c->old_div_rate);
		if (c->old_parent_rate)
			ra_set_rate(CAL_ISPPRE_BUS_PARENT, c->old_parent_rate);
		clk_set_rate(c->clk[C_BUS], c->old_bus_rate);
	}
	c->rate_set = false;
	clk_disable_unprepare(c->clk[C_BUS]);
	return ret;
}

static int csis_runtime_suspend(struct device *dev)
{
	struct csis *c = dev_get_drvdata(dev);
	int i;

	for (i = C_MMU; i >= C_CSIS; i--)
		clk_disable_unprepare(c->clk[i]);
	if (c->rate_set) {
		ra_set_rate(CAL_ISPPRE_BUS_USER, c->old_mux_rate);
		ra_set_rate(CAL_ISPPRE_BUS_DIV, c->old_div_rate);
		if (c->old_parent_rate)
			ra_set_rate(CAL_ISPPRE_BUS_PARENT, c->old_parent_rate);
		clk_set_rate(c->clk[C_BUS], c->old_bus_rate);
	}
	c->rate_set = false;
	clk_disable_unprepare(c->clk[C_BUS]);
	return 0;
}

static void phy_bits(void __iomem *a, unsigned int start, unsigned int width, u32 val)
{
	u32 mask = width >= 32 ? ~0U : (1U << width) - 1;
	u32 cfg = readl(a);

	cfg &= ~(mask << start);
	cfg |= (val & mask) << start;
	writel(cfg, a);
}

static u32 csis_settle_for(u32 speed)
{
	speed = clamp(roundup(speed, 10), CSIS_SETTLE_MIN_RATE, CSIS_SETTLE_MAX_RATE);
	return csis_settle_table[(CSIS_SETTLE_MAX_RATE - speed) / 10];
}

static void csis_phy_configure(struct csis *c, u32 speed)
{
	u32 hs_settle = settle ?: csis_settle_for(speed);
	void __iomem *regs = c->phy;
	u32 settle_clk_sel = 1, skew_delay_sel = 0, skew_cal_en = 0, t_clk_miss = 3;
	u32 clk_div;
	int i;

	if (speed >= 1500) {
		settle_clk_sel = 0;
		skew_cal_en = 1;
		if (speed < 4000)
			skew_delay_sel = speed >= 3000 ? 1 : speed >= 2000 ? 2 : 3;
	}
	writel(0x00000001, regs + 0x0000);
	writel(0x00001450, regs + 0x0004);
	writel(speed > 4500 ? 0 : 4, regs + 0x0008);
	writel(speed > 4500 ? 0x8000 : 0x9000, regs + 0x000c);
	writel(0x00000005, regs + 0x0010);
	clk_div = max(0, (int)(5 - DIV_ROUND_UP(((t_clk_miss - 1) * speed) >> 2, 26)));
	phy_bits(regs + 0x0010, 8, 2, clk_div);
	writel(0x00000600, regs + 0x0014);
	writel(0x00000301, regs + 0x0030);
	for (i = 0; i < 4; i++) {
		void __iomem *l = regs + i * 0x100;

		writel(0x00000001, l + 0x0100);
		writel(0x00001450, l + 0x0104);
		writel(speed > 4500 ? 0 : 4, l + 0x0108);
		writel(speed > 4500 ? 0x8260 : speed == 4500 ? 0x9260 : 0x9000, l + 0x010c);
		writel(0x00000005, l + 0x0110);
		phy_bits(l + 0x0110, 8, 2, skew_delay_sel);
		writel(0x00000600, l + 0x0114);
		if ((dc_combo < 0 ? c->phy_dc_combo : dc_combo) && i < 3)
			writel(0x00000040, l + 0x0124);
		phy_bits(l + 0x0130, 0, 8, hs_settle);
		phy_bits(l + 0x0130, 8, 1, settle_clk_sel);
		writel(0x00000003, l + 0x0134);
		phy_bits(l + 0x0140, 0, 1, skew_cal_en);
		writel(0x0000081a, l + 0x0150);
	}
}

/* Vendor 0502_0003 "split 2-lane" D-PHY layout for the 4HA receiver
 * (CSI_ID_E, m0s4s4s4_mod). Unlike the 4-lane layout above, the clock-lane
 * SC_* block lives at regs + 0x500 and the two data lanes SD0/SD1 start at
 * regs + 0x000/0x100, and SD_ANA_CON2 (+0x010) must set RESETN_CFG_SEL
 * (bit 15) and RXDDRCLKHS_SEL (bit 7). Source: phy-exynos-mipi.c
 * __set_phy_cfg_0502_0003_dphy / csi_hw_s_phy_set (instance == CSI_ID_E). */
static void csis_phy_configure_split2(struct csis *c, u32 speed)
{
	u32 hs_settle = settle ?: csis_settle_for(speed);
	void __iomem *regs = c->phy;
	u32 settle_clk_sel = 1, skew_delay_sel = 0, skew_cal_en = 0, t_clk_miss = 3;
	u32 clk_div, clk = speed > 4500 ? 0x8000 : 0x9000;
	u32 ana1 = speed > 4500 ? 0x8260 : speed == 4500 ? 0x9260 : 0x9000;
	int i;

	if (speed >= 1500) {
		settle_clk_sel = 0;
		skew_cal_en = 1;
		if (speed < 4000)
			skew_delay_sel = speed >= 3000 ? 1 : speed >= 2000 ? 2 : 3;
	}
	/* SC_* clock-lane block at +0x500. */
	writel(0x00000001, regs + 0x0500);
	writel(0x00001450, regs + 0x0504);
	writel(speed > 4500 ? 0 : 4, regs + 0x0508);
	writel(clk, regs + 0x050c);
	writel(0x00000005, regs + 0x0510);
	clk_div = max(0, (int)(5 - DIV_ROUND_UP(((t_clk_miss - 1) * speed) >> 2, 26)));
	phy_bits(regs + 0x0510, 8, 2, clk_div);
	writel(0x00000600, regs + 0x0514);
	writel(0x00000301, regs + 0x0530);

	/* SD0/SD1 data lanes at +0x000/+0x100 (2 lanes). */
	for (i = 0; i < 2; i++) {
		void __iomem *l = regs + i * 0x100;

		writel(0x00000001, l + 0x0000);
		writel(0x00001450, l + 0x0004);
		writel(speed > 4500 ? 0 : 4, l + 0x0008);
		writel(ana1, l + 0x000c);
		writel(0x00000005, l + 0x0010);
		phy_bits(l + 0x0010, 8, 2, skew_delay_sel);
		phy_bits(l + 0x0010, 15, 1, 1); /* RESETN_CFG_SEL */
		phy_bits(l + 0x0010, 7, 1, 1);  /* RXDDRCLKHS_SEL */
		writel(0x00000600, l + 0x0014);
		phy_bits(l + 0x0030, 0, 8, hs_settle);
		phy_bits(l + 0x0030, 8, 1, settle_clk_sel);
		writel(0x00000003, l + 0x0034);
		phy_bits(l + 0x0040, 0, 1, skew_cal_en);
		writel(0x0000081a, l + 0x0050);
	}
}

static int csis_phy_on(struct csis *c, u32 speed)
{
	int ret;

	ret = regmap_update_bits(c->pmu, c->pmu_phy_offset, 1, 1);
	if (ret)
		return ret;
	writel(readl(c->rst) & ~BIT(c->phy_reset_bit), c->rst);
	udelay(10);
	writel(readl(c->rst) | BIT(c->phy_reset_bit), c->rst);
	udelay(10);
	if (c->phy_split_2lane)
		csis_phy_configure_split2(c, speed);
	else
		csis_phy_configure(c, speed);
	return 0;
}

static void csis_phy_off(struct csis *c)
{
	writel(readl(c->rst) & ~BIT(c->phy_reset_bit), c->rst);
	regmap_update_bits(c->pmu, c->pmu_phy_offset, 1, 0);
}

/* Accept a (sensor, lanes, geometry, link frequency) tuple only when it is
 * one of the source-backed contracts from the stock module cfgs. Geometry
 * sets per link frequency:
 *  - 2L4 @1088.75 MHz: 4032x2268@60 (A01). @1027 MHz: 4032x3024/2268/1908,
 *    3024x3024. @676 MHz: 2016x1512 (preserved), 2016x1134, 1504x1504.
 *  - 3P9 @1027 MHz: the full setA geometry family (identity VC1).
 *  - 3M3 @598 MHz: the full setA geometry family (DUAL tails).
 *  - 3J1 @903.5 MHz: PD/nonPD twins plus the preserved baselines; @936 MHz:
 *    the genuine 60 fps rows A19/A20 (no tail).
 *  - 4HA @488.5 MHz on 2 lanes: the full setA geometry family (identity). */
static bool csis_contract_ok(unsigned int sensor, unsigned int lanes,
			     u32 width, u32 height, s64 link_freq)
{
	switch (sensor) {
	case CSIS_SENSOR_2L4:
		if (lanes != 4)
			return false;
		if (link_freq == 1088750000)
			return width == 4032 && height == 2268;
		if (link_freq == 1027000000)
			return (width == 4032 &&
				(height == 3024 || height == 2268 ||
				 height == 1908)) ||
			       (width == 3024 && height == 3024);
		if (link_freq == 676000000)
			return (width == 2016 &&
				(height == 1512 || height == 1134)) ||
			       (width == 1504 && height == 1504);
		return false;
	case CSIS_SENSOR_3P9:
		if (lanes != 4 || link_freq != 1027000000)
			return false;
		return (width == 2304 && height == 1728) ||
		       (width == 4608 && (height == 3456 || height == 2592 ||
					 height == 2240 || height == 2184)) ||
		       (width == 3456 && height == 3456) ||
		       (width == 2304 && height == 1296) ||
		       (width == 1728 && height == 1728) ||
		       (width == 1152 && height == 864);
	case CSIS_SENSOR_3M3:
		if (lanes != 4 || link_freq != 598000000)
			return false;
		return (width == 2016 && height == 1512) ||
		       (width == 4032 && (height == 3024 || height == 2268 ||
					 height == 1960 || height == 1908)) ||
		       (width == 3024 && height == 3024) ||
		       (width == 1504 && height == 1504) ||
		       (width == 1920 && height == 1080) ||
		       (width == 2016 && height == 1134);
	case CSIS_SENSOR_3J1:
		if (lanes != 4)
			return false;
		if (link_freq == 936000000)
			return (width == 3648 && height == 2736) ||
			       (width == 3968 && height == 2232);
		if (link_freq != 903500000)
			return false;
		return (width == 3648 && height == 2736) ||
		       (width == 2736 && height == 2736) ||
		       (width == 3968 && (height == 2232 || height == 1880)) ||
		       (width == 2944 && height == 2208) ||
		       (width == 3216 && (height == 1808 || height == 1528 ||
					 height == 2208)) ||
		       (width == 2208 && height == 2208) ||
		       (width == 1824 && height == 1368) ||
		       (width == 1472 && height == 1104) ||
		       (width == 1616 && (height == 904 || height == 768)) ||
		       (width == 1104 && height == 1104);
	case CSIS_SENSOR_4HA:
		return lanes == 2 && link_freq == 488500000 &&
		       ((width == 3104 && (height == 2326 || height == 1746 ||
					 height == 1472)) ||
			(width == 2744 && height == 2056) ||
			(width == 2328 && height == 2328) ||
			(width == 768 && height == 576));
	default:
		return false;
	}
}

static void csis_csi_enable(struct csis *c, u32 width, u32 height)
{
	u32 v;
	int i;

	rmw(c->regs + CSIS_CMN_CTRL, CMN_SW_RESET, CMN_SW_RESET);
	for (i = 0; i < 20 && (readl(c->regs + CSIS_CMN_CTRL) & CMN_SW_RESET); i++)
		udelay(10);

	v = readl(c->regs + CSIS_CMN_CTRL);
	v &= ~(GENMASK(1, 0) << CMN_LANE_SHIFT);
	v |= (c->lanes - 1) << CMN_LANE_SHIFT;
	v &= ~(GENMASK(1, 0) << CMN_INTERLEAVE_SHIFT);
	v |= (interleave & 3) << CMN_INTERLEAVE_SHIFT;
	writel(v, c->regs + CSIS_CMN_CTRL);
	rmw(c->regs + CSIS_PHY_CMN_CTRL, GENMASK(4, 1), GENMASK(c->lanes, 1));
	writel(1, c->regs + CSIS_DEBUG_OPTION);

	writel((min(vc0_pixel_mode, 2U) << 12) | (MIPI_DT_RAW10 << 2), c->regs + CSIS_ISP_CONFIG_CH0);
	writel((height << 16) | width, c->regs + CSIS_ISP_RESOL_CH0);
	if (c->pd_tail && c->sensor == CSIS_SENSOR_3M3) {
		/* Stock config_module_3m3 rows: VC_ONLY with a DUAL PD tail on
		 * VC1 (PD_NONE does not select QUAD). The preserved 2016x1512 /
		 * 4032x3024 modes carry the historical fixed 128x736 tail; the
		 * new setA rows export their own per-mode tail geometry through
		 * the sensor RO controls. VC2/VC3 identity. */
		writel(ISP_DUAL_PIXEL | (MIPI_DT_RAW10 << 2) | 1,
		       c->regs + CSIS_ISP_CONFIG_CH1);
		writel(((c->sensor == CSIS_SENSOR_3M3 && width == 1504 && height == 1504 &&
			c->tail_w == 96 && c->tail_h == 704 ? 736 : c->tail_h) << 16) | c->tail_w,
		       c->regs + CSIS_ISP_RESOL_CH1);
		for (i = 2; i < 4; i++) {
			writel((0x3f << 2) | i,
			       c->regs + CSIS_ISP_CONFIG_CH0 + 0x10 * i);
			writel(0, c->regs + CSIS_ISP_RESOL_CH0 + 0x10 * i);
		}
	} else if (c->pd_tail) {
		/* Stock config_module_2l4[5] / 3j1 PD rows: PD_MOD3 QUAD tail
		 * on VC1; the tail has no DMA consumer (VC_NOTHING), but the
		 * receiver must be configured for it. CH2/3 mappings alias VC0. */
		writel(ISP_QUAD_PIXEL | (MIPI_DT_RAW10 << 2) | 1,
		       c->regs + CSIS_ISP_CONFIG_CH1);
		writel((c->tail_h << 16) | c->tail_w,
		       c->regs + CSIS_ISP_RESOL_CH1);
		for (i = 2; i < 4; i++) {
			writel(ISP_DUAL_PIXEL | (0x3f << 2) | i,
			       c->regs + CSIS_ISP_CONFIG_CH0 + 0x10 * i);
			writel(0, c->regs + CSIS_ISP_RESOL_CH0 + 0x10 * i);
		}
	} else {
		/* Stock config_module_3p9[10] / 3j1 nonPD rows / 4ha[0..6]:
		 * VC_ONLY, PD_NONE. Only VC0 carries RAW10; the other three
		 * inputs are HW_FORMAT_UNKNOWN (0x3f) with zero resolution,
		 * mapped as identity channels. 4HA is 2 lanes; the lane count
		 * is taken from c->lanes. */
		for (i = 1; i < 4; i++) {
			writel((0x3f << 2) | i,
			       c->regs + CSIS_ISP_CONFIG_CH0 + 0x10 * i);
			writel(0, c->regs + CSIS_ISP_RESOL_CH0 + 0x10 * i);
		}
	}

	writel(readl(c->regs + CSIS_INT_SRC0), c->regs + CSIS_INT_SRC0);
	writel(readl(c->regs + CSIS_INT_SRC1), c->regs + CSIS_INT_SRC1);
	writel(0, c->regs + CSIS_INT_MSK0);
	writel(0, c->regs + CSIS_INT_MSK1);

	rmw(c->regs + CSIS_CMN_CTRL, CMN_UPDATE_SHADOW, CMN_UPDATE_SHADOW);
	rmw(c->regs + CSIS_CMN_CTRL, CMN_PHY_SEL, 0);
	rmw(c->regs + CSIS_PHY_CMN_CTRL, BIT(0), 1);
	rmw(c->regs + CSIS_CMN_CTRL, CMN_QCHANNEL_EN, 0);
	rmw(c->regs + CSIS_CMN_CTRL, CMN_CSI_EN, CMN_CSI_EN);
}

static void csis_csi_disable(struct csis *c)
{
	rmw(c->regs + CSIS_PHY_CMN_CTRL, GENMASK(4, 0), 0);
	rmw(c->regs + CSIS_CMN_CTRL, CMN_CSI_EN, 0);
	writel(0, c->regs + CSIS_INT_MSK0);
	writel(0, c->regs + CSIS_INT_MSK1);
}

static void csis_dma_abort(struct csis *c)
{
	u32 src = 0;
	int i;

	writel(1, c->dma + DMA_CMN_CTRL);
	for (i = 0; i < 100; i++) {
		src = readl(c->dma + DMA_INT_SRC);
		if (src & DMA_INT_ABORT_DONE)
			break;
		udelay(10);
	}
	writel(src & DMA_OWNED_STATUS, c->dma + DMA_INT_SRC);
	readl(c->dma + DMA_INT_SRC);
	writel(0, c->dma + DMA_CMN_CTRL);
}

static void csis_dma_start(struct csis *c, u32 width)
{
	unsigned int i;
	u32 split = min(sram_split, 0x280U);

	csis_dma_abort(c);
	c->saved_mux = readl(c->isppre + c->mux_offset);
	c->route_saved = true;
	rmw(c->isppre + c->mux_offset, ISPPRE_DMA_MUX_MASK, 0);
	c->start_mux = readl(c->isppre + c->mux_offset);

	writel((1 << 2) | 2, c->top + TOP_ARB_PRI);
	rmw(c->top + TOP_CTRL, TOP_IP_PROCESSING, TOP_IP_PROCESSING);

	writel((split << 16) | split, c->top + TOP_SRAM_SPLIT);
	writel(0, c->top + TOP_MATRIX);

	writel(0, c->dma + DMA_OTF_FORMAT);
	writel(0, c->dma + DMA_DATA_CTRL); /* OTF input path (stock: CSIS_REG_DMA_INPUT_OTF=0) */
	writel(0, c->dma + DMA_INT_MASK);
	writel(readl(c->dma + DMA_INT_SRC) & DMA_OWNED_STATUS, c->dma + DMA_INT_SRC);
	readl(c->dma + DMA_INT_SRC);
	/* All advertised formats use 10 valid bits in a 16-bit container. */
	writel(0, c->dma + DMA_FMT);
	writel(width, c->dma + DMA_RESOL);

	writel(0, c->dma + DMA_FCNTSEQ);
	rmw(c->dma + DMA_CTRL, DMA_UPDT_FRAMEPTR, 0);
	for (i = 0; i < c->num_slots; i++) {
		dma_addr_t addr = c->slot[i]->dma;

		writel(lower_32_bits(addr), c->dma + DMA_ADDR(i));
	}
	writel(GENMASK(c->num_slots - 1, 0), c->dma + DMA_FCNTSEQ);
	/* csi_hw_s_dma_addr clears UPDT_FRAMEPTR on arm. These fields are
	 * write-only commands, not a readable bitmap of available buffers. */
	rmw(c->dma + DMA_CTRL, DMA_ENABLE | DMA_UPDT_PTR_EN | DMA_UPDT_FRAMEPTR,
	    DMA_ENABLE | DMA_UPDT_PTR_EN);
	dev_info(c->dev, "dma addresses: slot0=%pad bus=%lu csis=%lu dma=%lu top_dma=%lu mmu=%lu\n",
		 &c->slot[0]->dma,
		 clk_get_rate(c->clk[C_BUS]), clk_get_rate(c->clk[C_CSIS]),
		 clk_get_rate(c->clk[C_DMA]), clk_get_rate(c->clk[C_TOP_DMA]),
		 clk_get_rate(c->clk[C_MMU]));
	c->start_ctrl = readl(c->dma + DMA_CTRL);
	c->start_active = readl(c->dma + DMA_ACT_CTRL);
	dev_info(c->dev, "dma start: slots=%u ctrl=%08x active=%08x mux=%08x split=%08x\n",
		 c->num_slots, c->start_ctrl, c->start_active, c->start_mux,
		 readl(c->top + TOP_SRAM_SPLIT));
}

static void csis_dma_stop(struct csis *c)
{
	rmw(c->dma + DMA_CTRL, DMA_ENABLE | DMA_UPDT_PTR_EN, 0);
	writel(0, c->dma + DMA_INT_MASK);
}

static void csis_restore_route(struct csis *c)
{
	if (c->route_saved) {
		rmw(c->isppre + c->mux_offset, ISPPRE_DMA_MUX_MASK, c->saved_mux);
		c->route_saved = false;
	}
}

static void csis_snapshot(struct csis *c)
{
	unsigned int i;

	c->diag_cmn = readl(c->regs + CSIS_CMN_CTRL);
	c->diag_phy = readl(c->regs + 0x700);
	for (i = 0; i < 4; i++) {
		c->diag_cfg[i] = readl(c->regs + 0x80 + 0x10 * i);
		c->diag_res[i] = readl(c->regs + 0x84 + 0x10 * i);
		c->diag_frame[i] = readl(c->regs + 0x100 + 4 * i);
	}
	c->diag_dma_ctrl = readl(c->dma + DMA_CTRL);
	c->diag_dma_act = readl(c->dma + DMA_ACT_CTRL);
	c->diag_dma_seq = readl(c->dma + DMA_FCNTSEQ);
	/* The eight documented common DMA registers, through VOTF_CFG. */
	for (i = 0; i < 8; i++)
		c->diag_top[i] = readl(c->top + i * 4);
}

/* qlock serializes the two handlers, buffer ownership and fatal transition.
 * Mask the interrupt controller too: a stuck level must not starve STREAMOFF.
 * Both IRQs are exclusive (not IRQF_SHARED). Balance this depth on restart. */
static void csis_quiesce_irqs(struct csis *c)
{
	if (c->irqs_quiesced)
		return;
	c->irqs_quiesced = true;
	disable_irq_nosync(c->irq_csis);
	disable_irq_nosync(c->irq_dma);
}

static void csis_sync_irqs(struct csis *c)
{
	unsigned long flags;

	spin_lock_irqsave(&c->qlock, flags);
	csis_quiesce_irqs(c);
	spin_unlock_irqrestore(&c->qlock, flags);
	synchronize_irq(c->irq_csis);
	synchronize_irq(c->irq_dma);
}

static void csis_fail_stream(struct csis *c)
{
	if (c->fatal_error)
		return;
	c->fatal_error = true;
	csis_quiesce_irqs(c);
	writel(0, c->regs + CSIS_INT_MSK0);
	writel(0, c->regs + CSIS_INT_MSK1);
	writel(0, c->dma + DMA_INT_MASK);
	readl(c->dma + DMA_INT_MASK);
	readl(c->regs + CSIS_INT_MSK1);
	rmw(c->dma + DMA_CTRL, DMA_ENABLE | DMA_UPDT_PTR_EN, 0);
	rmw(c->regs + CSIS_CMN_CTRL, CMN_CSI_EN, 0);
	csis_snapshot(c);
	vb2_queue_error(&c->queue);
}

/* Complete the in-flight frame: hand its buffer back (or drop it when no
 * replacement is queued) and advance the sequence. Returns false when the
 * bookkeeping is inconsistent (caller fails the stream). */
static bool csis_dma_frame_end(struct csis *c)
{
	unsigned int slot = c->cur_slot;
	struct csis_buffer *done, *next;
	bool err;

	if (!c->frame_active || !c->frame_ts || slot >= c->num_slots)
		return false;
	done = c->slot[slot];
	next = list_first_entry_or_null(&c->queued, struct csis_buffer, list);
	if (next) {
		list_del(&next->list);
		c->slot[slot] = next;
		writel(lower_32_bits(next->dma), c->dma + DMA_ADDR(slot));
		readl(c->dma + DMA_ADDR(slot));
	} else {
		/* Retain the completed buffer as DMA-owned and drop this frame.
		 * Never arm address zero or return a still-armed buffer to VB2. */
		done = NULL;
	}

	err = c->frame_error;
	c->frame_error = false;
	c->frame_active = false;
	if (done) {
		done->vb.vb2_buf.timestamp = c->frame_ts;
		done->vb.sequence = c->sequence;
		done->vb.field = V4L2_FIELD_NONE;
		vb2_buffer_done(&done->vb.vb2_buf,
				err ? VB2_BUF_STATE_ERROR : VB2_BUF_STATE_DONE);
		c->n_done++;
	} else {
		c->n_dropped++;
	}
	c->sequence++;
	return true;
}

/* ----------------------------------------------------------- interrupts */

static irqreturn_t csis_dma_irq(int irq, void *data)
{
	struct csis *c = data;
	u32 src;
	unsigned long flags;
	bool first;

	spin_lock_irqsave(&c->qlock, flags);
	if (!c->running || c->fatal_error)
		goto out;
	/* The bank contains four VCs. Do not clear another VC's status.
	 * Abort/line status is owned even though it is not normally unmasked.
	 * Re-read after every W1C: an event that lands between the read and
	 * the clear would otherwise be cleared without being processed (a lost
	 * FRM_END leaves frame_active set and the next FRM_START aborts).
	 * An exclusive IRQ asserted with no owned status at all is still
	 * treated as fatal (fail-closed). */
	src = readl(c->dma + DMA_INT_SRC) & DMA_OWNED_STATUS;
	first = true;
	for (;;) {
	if (!src) {
		if (first) {
			c->fail_reason = 1;
			csis_fail_stream(c);
		}
		break;
	}
	first = false;
	c->dma_log[c->dma_log_idx++ & 15] = src;
	writel(src, c->dma + DMA_INT_SRC);
	readl(c->dma + DMA_INT_SRC); /* flush the posted W1C */
	if (!(src & (DMA_IRQ_MASK | DMA_INT_ABORT_DONE))) {
		/* Only the (masked) LINE_END bit: clear it and keep reading. */
		src = readl(c->dma + DMA_INT_SRC) & DMA_OWNED_STATUS;
		continue;
	}

	if (src & (DMA_INT_ERROR | DMA_INT_OVERLAP | DMA_INT_DROP | DMA_INT_ABORT_DONE)) {
		c->frame_error = true;
		c->last_dma = src;
		c->last_dma_error = readl(c->dma + DMA_ERR_CODE);
		c->n_errors++;
		/* DMA ownership is ambiguous after any error; return no good frame. */
		c->fail_reason = 2;
		csis_fail_stream(c);
		goto out;
	}

	/* The status word can hold both FRM_START and FRM_END of the same frame
	 * (the IRQ is serviced after a whole frame elapsed: these bits are level
	 * status, not a queue). With no frame active the START belongs to that
	 * END and must be applied first; with a frame active the END belongs to
	 * it and the START to the next frame. */
	if ((src & DMA_INT_FRM_END) && !c->frame_active &&
	    (src & DMA_INT_FRM_START)) {
		c->cur_slot = FIELD_GET(DMA_ACT_FRAMEPTR, readl(c->dma + DMA_ACT_CTRL));
		if (c->cur_slot >= c->num_slots) {
			c->fail_reason = 5;
			csis_fail_stream(c);
			goto out;
		}
		c->frame_ts = ktime_get_ns();
		c->frame_active = true;
	}

	if (src & DMA_INT_FRM_END) {
		if (!csis_dma_frame_end(c)) {
			c->fail_reason = 3;
			csis_fail_stream(c);
			goto out;
		}
	}

	if (src & DMA_INT_FRM_START) {
		if (c->frame_active) {
			/* A FRM_END was lost: the status bits coalesce when the
			 * IRQ is serviced late. Complete the in-flight frame and
			 * start the new one instead of aborting the stream
			 * (same recovery the vendor chain applies on LOST_FE). */
			if (!csis_dma_frame_end(c)) {
				c->fail_reason = 4;
				csis_fail_stream(c);
				goto out;
			}
		}
		c->cur_slot = FIELD_GET(DMA_ACT_FRAMEPTR, readl(c->dma + DMA_ACT_CTRL));
		if (c->cur_slot >= c->num_slots) {
			c->fail_reason = 5;
			csis_fail_stream(c);
			goto out;
		}
		c->frame_ts = ktime_get_ns();
		c->frame_active = true;
	}
		if (c->fatal_error)
			break;
		src = readl(c->dma + DMA_INT_SRC) & DMA_OWNED_STATUS;
	}
out:
	spin_unlock_irqrestore(&c->qlock, flags);
	return IRQ_HANDLED;
}

static irqreturn_t csis_csi_irq(int irq, void *data)
{
	struct csis *c = data;
	u32 src0, src1;
	u32 frame_ev, err0;
	unsigned long flags;
	bool first;

	spin_lock_irqsave(&c->qlock, flags);
	if (!c->running || c->fatal_error)
		goto out;
	/* Re-read after the W1C (same read/clear race as the DMA status).
	 * A first read with no status at all is a spurious IRQ (fail-closed);
	 * an empty re-read after processing simply ends the handler. */
	src0 = readl(c->regs + CSIS_INT_SRC0);
	src1 = readl(c->regs + CSIS_INT_SRC1);
	first = true;
	for (;;) {
	if (!src0 && !src1) {
		if (first) {
			c->fail_reason = 6;
			csis_fail_stream(c);
		}
		break;
	}
	first = false;
	writel(src0, c->regs + CSIS_INT_SRC0);
	writel(src1, c->regs + CSIS_INT_SRC1);
	readl(c->regs + CSIS_INT_SRC0);
	readl(c->regs + CSIS_INT_SRC1);
	if (!(src0 & CSIS_ERR_MASK0) && !(src1 & CSIS_ERR_MASK1)) {
		c->fail_reason = 6;
		csis_fail_stream(c);
		goto out;
	}

	/* Stock v5_2 unmasks receiver FRAMEEND/FRAMESTART lane 0 (SRC0 bits
	 * 20 and 24): frame boundaries independent of the DMA write path. */
	frame_ev = src0 & 0x00f00000;
	err0 = src0 & 0x000fff1f;

	if (frame_ev)
		c->n_rx_frames++;
	if (err0 || (src1 & CSIS_ERR_MASK1)) {
		c->last_rx0 = src0;
		c->last_rx1 = src1;
		c->frame_error = true;
		c->n_csis_errors++;
	}
	if (c->n_csis_errors >= 16) {
		c->fail_reason = 7;
		csis_fail_stream(c);
	}
		if (c->fatal_error)
			break;
		src0 = readl(c->regs + CSIS_INT_SRC0);
		src1 = readl(c->regs + CSIS_INT_SRC1);
	}
out:
	spin_unlock_irqrestore(&c->qlock, flags);
	return IRQ_HANDLED;
}

/* --------------------------------------------- live register dump (diag) -- */

/* Cached diagnostics only: never read unclocked or undocumented registers. */
static int csis_regs_show(struct seq_file *m, void *v)
{
	struct csis *c = m->private;
	unsigned int i;

	seq_printf(m, "running=%d fatal=%d reason=%u active=%d slots=%u sequence=%u done=%lu dropped=%lu dma_errors=%lu receiver_errors=%lu rx_ends=%lu\n",
		c->running, c->fatal_error, c->fail_reason, c->frame_active,
		c->num_slots, c->sequence, c->n_done,
		c->n_dropped, c->n_errors, c->n_csis_errors, c->n_rx_frames);
	seq_printf(m, "rx0=%08x rx1=%08x dma_src=%08x dma_error=%08x start_ctrl=%08x start_active=%08x mux=%08x saved_mux=%08x\n",
		c->last_rx0, c->last_rx1, c->last_dma, c->last_dma_error,
		c->start_ctrl, c->start_active, c->start_mux, c->saved_mux);
	seq_printf(m, "cmn=%08x phy_status=%08x dma_ctrl=%08x dma_active=%08x dma_seq=%08x\n",
		c->diag_cmn, c->diag_phy, c->diag_dma_ctrl, c->diag_dma_act, c->diag_dma_seq);
	for (i = 0; i < 4; i++)
		seq_printf(m, "vc%u shadow_config=%08x shadow_resolution=%08x frames=%u\n",
			i, c->diag_cfg[i], c->diag_res[i], c->diag_frame[i]);
	for (i = 0; i < 8; i++)
		seq_printf(m, "top_%02x=%08x\n", i * 4, c->diag_top[i]);
	seq_printf(m, "dma_log_idx=%u log:", c->dma_log_idx);
	for (i = 0; i < 16; i++)
		seq_printf(m, " %08x", c->dma_log[(c->dma_log_idx + i) & 15]);
	seq_printf(m, "\n");
	return 0;
}

static int csis_regs_open(struct inode *inode, struct file *file)
{
	return single_open(file, csis_regs_show, inode->i_private);
}

static const struct file_operations csis_regs_fops = {
	.owner = THIS_MODULE,
	.open = csis_regs_open,
	.read = seq_read,
	.llseek = seq_lseek,
	.release = single_release,
};

/* ------------------------------------------------------- CSIS subdevice */

static void csis_fill_format(struct v4l2_mbus_framefmt *f, u32 code, u32 w, u32 h)
{
	f->width = w;
	f->height = h;
	f->code = code;
	f->field = V4L2_FIELD_NONE;
	f->colorspace = V4L2_COLORSPACE_RAW;
	f->ycbcr_enc = V4L2_YCBCR_ENC_601;
	f->quantization = V4L2_QUANTIZATION_FULL_RANGE;
	f->xfer_func = V4L2_XFER_FUNC_NONE;
}

/* Downstream subdev ioctls pass the filehandle pad config even for
 * ACTIVE requests. Only use the per-handle copy for explicit TRY. */
static struct v4l2_mbus_framefmt *csis_get_sink_fmt(struct csis *c,
						    struct v4l2_subdev_pad_config *cfg)
{
	if (cfg)
		return v4l2_subdev_get_try_format(&c->sd, cfg, CSIS_PAD_SINK);
	return &c->fmt_sink;
}

static int csis_init_cfg(struct v4l2_subdev *sd, struct v4l2_subdev_pad_config *cfg)
{
	unsigned int i;

	for (i = 0; i < CSIS_NUM_PADS; i++)
		csis_fill_format(v4l2_subdev_get_try_format(sd, cfg, i),
				 MEDIA_BUS_FMT_SGRBG10_1X10, 2304, 1728);
	return 0;
}

static int csis_enum_mbus_code(struct v4l2_subdev *sd, struct v4l2_subdev_pad_config *cfg,
			       struct v4l2_subdev_mbus_code_enum *code)
{
	struct csis *c = sd_to_csis(sd);

	if (code->which != V4L2_SUBDEV_FORMAT_TRY)
		cfg = NULL;
	else if (!cfg)
		return -EINVAL;

	if (code->pad == CSIS_PAD_SRC) {
		if (code->index)
			return -EINVAL;
		code->code = csis_get_sink_fmt(c, cfg)->code;
		return 0;
	}
	if (code->index >= ARRAY_SIZE(csis_formats))
		return -EINVAL;
	code->code = csis_formats[code->index].mbus_code;
	return 0;
}

static int csis_enum_frame_size(struct v4l2_subdev *sd, struct v4l2_subdev_pad_config *cfg,
				struct v4l2_subdev_frame_size_enum *fse)
{
	struct csis *c = sd_to_csis(sd);

	if (fse->which != V4L2_SUBDEV_FORMAT_TRY)
		cfg = NULL;
	else if (!cfg)
		return -EINVAL;

	if (fse->index || !csis_find_code(fse->code))
		return -EINVAL;
	if (fse->pad == CSIS_PAD_SRC) {
		const struct v4l2_mbus_framefmt *f = csis_get_sink_fmt(c, cfg);

		if (fse->code != f->code)
			return -EINVAL;
		fse->min_width = fse->max_width = f->width;
		fse->min_height = fse->max_height = f->height;
		return 0;
	}
	fse->min_width = CSIS_MIN_WIDTH;
	fse->max_width = CSIS_MAX_WIDTH;
	fse->min_height = CSIS_MIN_HEIGHT;
	fse->max_height = CSIS_MAX_HEIGHT;
	return 0;
}

static int csis_get_fmt(struct v4l2_subdev *sd, struct v4l2_subdev_pad_config *cfg,
			struct v4l2_subdev_format *fmt)
{
	struct csis *c = sd_to_csis(sd);

	if (fmt->which != V4L2_SUBDEV_FORMAT_TRY)
		cfg = NULL;
	else if (!cfg)
		return -EINVAL;

	if (fmt->pad == CSIS_PAD_SRC) {
		fmt->format = *csis_get_sink_fmt(c, cfg);
		return 0;
	}
	fmt->format = *csis_get_sink_fmt(c, cfg);
	return 0;
}

static int csis_set_fmt(struct v4l2_subdev *sd, struct v4l2_subdev_pad_config *cfg,
			struct v4l2_subdev_format *fmt)
{
	struct csis *c = sd_to_csis(sd);
	const struct csis_format *f;
	struct v4l2_mbus_framefmt *sink, *src;
	u32 w, h;

	if (fmt->which != V4L2_SUBDEV_FORMAT_TRY)
		cfg = NULL;
	else if (!cfg)
		return -EINVAL;

	if (fmt->pad == CSIS_PAD_SRC)
		return csis_get_fmt(sd, cfg, fmt);

	if (!cfg) {
		mutex_lock(&c->lock);
		if (c->running || vb2_is_busy(&c->queue)) {
			mutex_unlock(&c->lock);
			return -EBUSY;
		}
	}

	f = csis_find_code(fmt->format.code) ?: &csis_formats[0];
	w = clamp_t(u32, ALIGN(fmt->format.width, CSIS_WIDTH_ALIGN), CSIS_MIN_WIDTH, CSIS_MAX_WIDTH);
	h = clamp_t(u32, fmt->format.height, CSIS_MIN_HEIGHT, CSIS_MAX_HEIGHT);

	sink = csis_get_sink_fmt(c, cfg);
	csis_fill_format(sink, f->mbus_code, w, h);
	if (cfg)
		src = v4l2_subdev_get_try_format(sd, cfg, CSIS_PAD_SRC);
	else
		src = sink;	/* source follows sink in active mode */
	if (src != sink)
		*src = *sink;
	fmt->format = *sink;
	if (!cfg)
		mutex_unlock(&c->lock);
	return 0;
}

static int csis_s_stream(struct v4l2_subdev *sd, int enable)
{
	struct csis *c = sd_to_csis(sd);

	if (enable)
		return c->running ? 0 : -EPIPE; /* enable belongs to vb2 */
	return 0;
}

static int csis_start_streaming(struct csis *c)
{
	const struct v4l2_mbus_framefmt *fmt = &c->fmt_sink;
	struct media_pad *remote = media_pad_remote_pad_unique(&c->pads[CSIS_PAD_SINK]);
	struct device_node *rnode;
	unsigned long flags;
	s64 link_freq;
	unsigned int sensor = CSIS_SENSOR_NONE, i;
	s32 tail_w = 0, tail_h = 0;
	int ret;

	if (IS_ERR(remote))
		return PTR_ERR(remote);

	link_freq = v4l2_get_link_freq(remote, 10, c->lanes * 2);
	if (link_freq <= 0) {
		dev_err(c->dev, "the sensor does not report its link frequency\n");
		return link_freq ? link_freq : -EINVAL;
	}

	rnode = media_entity_to_v4l2_subdev(remote->entity)->dev->of_node;
	if (of_device_is_compatible(rnode, "samsung,s5k2l4"))
		sensor = CSIS_SENSOR_2L4;
	else if (of_device_is_compatible(rnode, "samsung,s5k3p9"))
		sensor = CSIS_SENSOR_3P9;
	else if (of_device_is_compatible(rnode, "samsung,s5k3m3"))
		sensor = CSIS_SENSOR_3M3;
	else if (of_device_is_compatible(rnode, "samsung,s5k3j1"))
		sensor = CSIS_SENSOR_3J1;
	else if (of_device_is_compatible(rnode, "samsung,s5k4ha"))
		sensor = CSIS_SENSOR_4HA;

	/* Only source-backed physical contracts are accepted here: the sensor
	 * class, lane count, output geometry and negotiated DDR link frequency
	 * must all match one of the module-cfg families in csis_contract_ok(). */
	if (!csis_contract_ok(sensor, c->lanes, fmt->width, fmt->height,
			      link_freq) || vc0_pixel_mode != 1 || interleave != 2)
		return -EOPNOTSUPP;

	c->sensor = sensor;
	/* The active mode's PD tail geometry comes from the sensor's exported
	 * RO user controls (updated by its set_fmt). A missing control or a
	 * zero tail means the row is PD_NONE: identity CH1..CH3. */
	if (!s10_remote_user_ctrl(remote, S10_CID_PD_TAIL_W, &tail_w) &&
	    !s10_remote_user_ctrl(remote, S10_CID_PD_TAIL_H, &tail_h)) {
		c->pd_tail = tail_w > 0 && tail_h > 0;
		c->tail_w = (u32)tail_w;
		c->tail_h = (u32)tail_h;
	} else {
		c->pd_tail = false;
		c->tail_w = c->tail_h = 0;
	}
	/* The 400 MHz ISPPRE parent is qualified up to a 3024-pixel line.
	 * Wider lines (2L4 4032-wide, 3P9 4608-wide) need the next source
	 * ISPPRE parent so the receiver line buffer drains in time. */
	c->bus_want = csis_bus_hz_for_width(fmt->width);
	ret = pm_runtime_resume_and_get(c->dev);
	if (ret < 0)
		goto err_unlock;

	/* Two hardware slots plus one queued replacement fit in the already
	 * qualified three-buffer CMA budget. No fourth scratch allocation.
	 * On starvation the IRQ retains ownership of a slot and drops it. */
	spin_lock_irqsave(&c->qlock, flags);
	{
		struct csis_buffer *tmp;
		i = 0;
		list_for_each_entry(tmp, &c->queued, list)
			i++;
	}
	if (i < CSIS_NUM_SLOTS + 1) {
		spin_unlock_irqrestore(&c->qlock, flags);
		ret = -ENOBUFS;
		goto err_pm;
	}
	c->num_slots = CSIS_NUM_SLOTS;
	for (i = 0; i < c->num_slots; i++) {
		c->slot[i] = list_first_entry(&c->queued, struct csis_buffer, list);
		list_del(&c->slot[i]->list);
	}
	spin_unlock_irqrestore(&c->qlock, flags);

	c->cur_slot = 0;
	c->sequence = 0;
	c->frame_ts = 0;
	c->frame_error = false;
	c->frame_active = false;
	c->n_done = c->n_dropped = c->n_errors = c->n_csis_errors = 0;
	c->n_rx_frames = 0;
	c->fatal_error = false;
	c->fail_reason = 0;
	c->dma_log_idx = 0;
	c->last_rx0 = c->last_rx1 = c->last_dma = c->last_dma_error = 0;

	ret = csis_iommu_start(c);
	if (ret)
		goto err_slots;
	ret = csis_phy_on(c, div_u64(link_freq * 2, 1000000));
	if (ret)
		goto err_slots;
	csis_dma_start(c, fmt->width);
	csis_csi_enable(c, fmt->width, fmt->height);
	enable_irq(c->irq_dma);
	enable_irq(c->irq_csis);
	spin_lock_irqsave(&c->qlock, flags);
	c->running = true;
	c->irqs_quiesced = false;
	writel(DMA_IRQ_MASK, c->dma + DMA_INT_MASK);
	writel(CSIS_ERR_MASK0, c->regs + CSIS_INT_MSK0);
	writel(CSIS_ERR_MASK1, c->regs + CSIS_INT_MSK1);
	spin_unlock_irqrestore(&c->qlock, flags);

	/* Start the sensor (remote subdev) */
	ret = v4l2_subdev_call(media_entity_to_v4l2_subdev(remote->entity),
			       video, s_stream, 1);
	if (ret) {
		dev_err(c->dev, "cannot start the sensor: %d\n", ret);
		goto err_hw;
	}
	return 0;

err_hw:
	csis_sync_irqs(c);
	/* Never publish the next streaming client until the IRQ owner has
	 * observed running=false; otherwise the next STREAMON could be raced by
	 * an old DMA/CISIS handler after its resources were reinitialised. */
	spin_lock_irqsave(&c->qlock, flags);
	c->running = false;
	spin_unlock_irqrestore(&c->qlock, flags);
	csis_csi_disable(c);
	csis_dma_stop(c);
	csis_dma_abort(c);
	csis_restore_route(c);
	csis_phy_off(c);
	csis_iommu_stop(c);
err_slots:
	csis_iommu_stop(c);
	spin_lock_irqsave(&c->qlock, flags);
	for (i = CSIS_NUM_SLOTS; i-- > 0;)
		if (c->slot[i]) {
			list_add(&c->slot[i]->list, &c->queued);
			c->slot[i] = NULL;
		}
	spin_unlock_irqrestore(&c->qlock, flags);
err_pm:
	pm_runtime_put(c->dev);
err_unlock:
	return ret;
}

static void csis_stop_streaming(struct csis *c)
{
	struct media_pad *remote = media_pad_remote_pad_unique(&c->pads[CSIS_PAD_SINK]);
	unsigned long flags;
	unsigned int i;
	int ret = -ENOLINK;

	if (!IS_ERR(remote))
		ret = v4l2_subdev_call(media_entity_to_v4l2_subdev(remote->entity),
				     video, s_stream, 0);
	if (ret) {
		dev_err(c->dev, "sensor shutdown failed: %d; handoff fenced\n", ret);
		mutex_lock(&csis_stream_lock);
		csis_stop_failed = true;
		mutex_unlock(&csis_stream_lock);
	}
	msleep(40);

	csis_sync_irqs(c);
	/* Never publish the next streaming client until the IRQ owner has
	 * observed running=false; otherwise the next STREAMON could be raced by
	 * an old DMA/CISIS handler after its resources were reinitialised. */
	spin_lock_irqsave(&c->qlock, flags);
	c->running = false;
	spin_unlock_irqrestore(&c->qlock, flags);
	csis_csi_disable(c);
	csis_dma_stop(c);
	csis_dma_abort(c);
	csis_restore_route(c);
	csis_phy_off(c);
	csis_iommu_stop(c);

	spin_lock_irqsave(&c->qlock, flags);
	for (i = 0; i < CSIS_NUM_SLOTS; i++) {
		if (c->slot[i])
			list_add_tail(&c->slot[i]->list, &c->queued);
		c->slot[i] = NULL;
	}
	spin_unlock_irqrestore(&c->qlock, flags);

	dev_dbg(c->dev, "stopped: %lu frames, %lu dropped, %lu DMA errors, %lu receiver errors\n",
		c->n_done, c->n_dropped, c->n_errors, c->n_csis_errors);
	if (c->n_errors || c->n_csis_errors)
		dev_info(c->dev, "%lu frames, %lu dropped, %lu DMA errors, %lu receiver errors\n",
			 c->n_done, c->n_dropped, c->n_errors, c->n_csis_errors);

	pm_runtime_put(c->dev);
}

static const struct v4l2_subdev_video_ops csis_video_ops = {
	.s_stream = csis_s_stream,
};

static const struct v4l2_subdev_pad_ops csis_pad_ops = {
	.init_cfg = csis_init_cfg,
	.enum_mbus_code = csis_enum_mbus_code,
	.enum_frame_size = csis_enum_frame_size,
	.get_fmt = csis_get_fmt,
	.set_fmt = csis_set_fmt,
	.link_validate = v4l2_subdev_link_validate_default,
};

static const struct v4l2_subdev_ops csis_subdev_ops = {
	.video = &csis_video_ops,
	.pad = &csis_pad_ops,
};

static int csis_link_setup(struct media_entity *entity, const struct media_pad *local,
			   const struct media_pad *remote, u32 flags)
{
	struct media_link *link;

	if (local->index != CSIS_PAD_SINK || !(flags & MEDIA_LNK_FL_ENABLED))
		return 0;
	list_for_each_entry(link, &entity->links, list)
		if (link->sink == local && link->source != remote &&
		    (link->flags & MEDIA_LNK_FL_ENABLED))
			return -EBUSY;
	return 0;
}

static const struct media_entity_operations csis_entity_ops = {
	.link_setup = csis_link_setup,
	.link_validate = v4l2_subdev_link_validate,
};

/* ----------------------------------------------------------- video node */

static int csis_vb2_queue_setup(struct vb2_queue *q, unsigned int *nbuffers,
				unsigned int *nplanes, unsigned int sizes[],
				struct device *alloc_devs[])
{
	struct csis *c = vb2_get_drv_priv(q);

	if (*nplanes)
		return sizes[0] < c->fmt.sizeimage ? -EINVAL : 0;
	*nplanes = 1;
	sizes[0] = c->fmt.sizeimage;
	return 0;
}

static int csis_vb2_buf_prepare(struct vb2_buffer *vb)
{
	struct csis *c = vb2_get_drv_priv(vb->vb2_queue);
	struct csis_buffer *buf = to_csis_buffer(to_vb2_v4l2_buffer(vb));
	dma_addr_t physical = vb2_dma_contig_plane_dma_addr(vb, 0);
	size_t size = PAGE_ALIGN(vb2_plane_size(vb, 0));
	int ret;

	if (vb2_plane_size(vb, 0) < c->fmt.sizeimage ||
	    size > CSIS_IOVA_STRIDE || vb->index >= 32)
		return -EINVAL;
	if (!buf->mapped_size) {
		buf->dma = CSIS_IOVA_BASE + (vb->index + 1) * CSIS_IOVA_STRIDE;
		ret = iommu_map(c->domain, buf->dma, physical, size, IOMMU_WRITE);
		if (ret)
			return ret;
		buf->mapped_size = size;
		if (iommu_iova_to_phys(c->domain, buf->dma) != physical) {
			iommu_unmap(c->domain, buf->dma, size);
			buf->mapped_size = 0;
			return -EIO;
		}
		dev_info(c->dev, "buffer %u: physical=%pad iova=%pad size=%zu\n",
			vb->index, &physical, &buf->dma, size);
	}
	if (upper_32_bits(buf->dma))
		return -ERANGE;
	vb2_set_plane_payload(vb, 0, c->fmt.sizeimage);
	return 0;
}

static void csis_vb2_buf_cleanup(struct vb2_buffer *vb)
{
	struct csis *c = vb2_get_drv_priv(vb->vb2_queue);
	struct csis_buffer *buf = to_csis_buffer(to_vb2_v4l2_buffer(vb));

	if (buf->mapped_size) {
		iommu_unmap(c->domain, buf->dma, buf->mapped_size);
		buf->mapped_size = 0;
	}
}

static void csis_vb2_buf_queue(struct vb2_buffer *vb)
{
	struct csis *c = vb2_get_drv_priv(vb->vb2_queue);
	struct csis_buffer *buf = to_csis_buffer(to_vb2_v4l2_buffer(vb));
	unsigned long flags;

	spin_lock_irqsave(&c->qlock, flags);
	list_add_tail(&buf->list, &c->queued);
	spin_unlock_irqrestore(&c->qlock, flags);
}

static void csis_return_buffers(struct csis *c, enum vb2_buffer_state state)
{
	struct csis_buffer *buf, *tmp;
	unsigned long flags;
	LIST_HEAD(list);

	spin_lock_irqsave(&c->qlock, flags);
	list_splice_init(&c->queued, &list);
	spin_unlock_irqrestore(&c->qlock, flags);
	list_for_each_entry_safe(buf, tmp, &list, list) {
		list_del(&buf->list);
		vb2_buffer_done(&buf->vb.vb2_buf, state);
	}
}

static int csis_vb2_start_streaming(struct vb2_queue *q, unsigned int count)
{
	struct csis *c = vb2_get_drv_priv(q);
	int ret = csis_claim_stream(c);

	if (ret)
		goto err_buffers;
	/* The media core shares this stable handle with every graph entity,
	 * validates enabled links, and clears the pointers on stop/unwind. */
	ret = video_device_pipeline_start(&c->vdev, &c->vdev_pipe);
	if (ret) {
		dev_err(c->dev, "cannot start the pipeline: %d\n", ret);
		goto err_owner;
	}
	ret = csis_start_streaming(c);
	if (ret)
		goto err_pipeline;
	return 0;

err_pipeline:
	video_device_pipeline_stop(&c->vdev);
err_owner:
	csis_release_stream(c);
err_buffers:
	csis_return_buffers(c, VB2_BUF_STATE_QUEUED);
	return ret;
}

static void csis_vb2_stop_streaming(struct vb2_queue *q)
{
	struct csis *c = vb2_get_drv_priv(q);

	csis_stop_streaming(c);
	video_device_pipeline_stop(&c->vdev);
	csis_return_buffers(c, VB2_BUF_STATE_ERROR);
	csis_release_stream(c);
}

static const struct vb2_ops csis_vb2_ops = {
	.queue_setup = csis_vb2_queue_setup,
	.buf_prepare = csis_vb2_buf_prepare,
	.buf_cleanup = csis_vb2_buf_cleanup,
	.buf_queue = csis_vb2_buf_queue,
	.wait_prepare = vb2_ops_wait_prepare,
	.wait_finish = vb2_ops_wait_finish,
	.start_streaming = csis_vb2_start_streaming,
	.stop_streaming = csis_vb2_stop_streaming,
};

static void csis_try_pix(struct v4l2_pix_format *p)
{
	const struct csis_format *f = csis_find_fourcc(p->pixelformat) ?: &csis_formats[0];

	p->pixelformat = f->fourcc;
	p->width = clamp_t(u32, ALIGN(p->width, CSIS_WIDTH_ALIGN), CSIS_MIN_WIDTH, CSIS_MAX_WIDTH);
	p->height = clamp_t(u32, p->height, CSIS_MIN_HEIGHT, CSIS_MAX_HEIGHT);
	p->field = V4L2_FIELD_NONE;
	p->colorspace = V4L2_COLORSPACE_RAW;
	p->ycbcr_enc = V4L2_YCBCR_ENC_601;
	p->quantization = V4L2_QUANTIZATION_FULL_RANGE;
	p->xfer_func = V4L2_XFER_FUNC_NONE;
	p->bytesperline = p->width * 2;
	p->sizeimage = p->bytesperline * p->height;
}

static int csis_querycap(struct file *file, void *priv, struct v4l2_capability *cap)
{
	struct csis *c = video_drvdata(file);

	strscpy(cap->driver, DRV_NAME, sizeof(cap->driver));
	strscpy(cap->card, "Exynos 9820 CSIS camera", sizeof(cap->card));
	snprintf(cap->bus_info, sizeof(cap->bus_info), "platform:%s", dev_name(c->dev));
	return 0;
}

static int csis_enum_fmt(struct file *file, void *priv, struct v4l2_fmtdesc *f)
{
	if (f->index >= ARRAY_SIZE(csis_formats))
		return -EINVAL;
	f->pixelformat = csis_formats[f->index].fourcc;
	return 0;
}

static int csis_enum_framesizes(struct file *file, void *priv,
				struct v4l2_frmsizeenum *fsize)
{
	if (fsize->index || !csis_find_fourcc(fsize->pixel_format))
		return -EINVAL;
	fsize->type = V4L2_FRMSIZE_TYPE_STEPWISE;
	fsize->stepwise.min_width = CSIS_MIN_WIDTH;
	fsize->stepwise.max_width = CSIS_MAX_WIDTH;
	fsize->stepwise.step_width = CSIS_WIDTH_ALIGN;
	fsize->stepwise.min_height = CSIS_MIN_HEIGHT;
	fsize->stepwise.max_height = CSIS_MAX_HEIGHT;
	fsize->stepwise.step_height = 1;
	return 0;
}

static int csis_enum_frameintervals(struct file *file, void *priv,
				    struct v4l2_frmivalenum *fival)
{
	struct csis *c = video_drvdata(file);
	const struct csis_format *format = csis_find_fourcc(fival->pixel_format);
	struct media_pad *remote;
	struct v4l2_subdev_frame_interval_enum fie = { 0 };
	int ret;

	if (!format)
		return -EINVAL;
	remote = media_pad_remote_pad_unique(&c->pads[CSIS_PAD_SINK]);
	if (IS_ERR(remote))
		return PTR_ERR(remote);
	fie.index = fival->index;
	fie.pad = 0;
	fie.which = V4L2_SUBDEV_FORMAT_ACTIVE;
	fie.code = format->mbus_code;
	fie.width = fival->width;
	fie.height = fival->height;
	ret = v4l2_subdev_call(media_entity_to_v4l2_subdev(remote->entity), pad,
			       enum_frame_interval, NULL, &fie);
	if (ret)
		return ret;
	fival->type = V4L2_FRMIVAL_TYPE_DISCRETE;
	fival->discrete = fie.interval;
	return 0;
}

static int csis_g_fmt(struct file *file, void *priv, struct v4l2_format *f)
{
	f->fmt.pix = ((struct csis *)video_drvdata(file))->fmt;
	return 0;
}

static int csis_try_fmt(struct file *file, void *priv, struct v4l2_format *f)
{
	csis_try_pix(&f->fmt.pix);
	return 0;
}

static int csis_s_fmt(struct file *file, void *priv, struct v4l2_format *f)
{
	struct csis *c = video_drvdata(file);

	if (vb2_is_busy(&c->queue))
		return -EBUSY;
	csis_try_pix(&f->fmt.pix);
	c->fmt = f->fmt.pix;
	return 0;
}

static const struct v4l2_ioctl_ops csis_ioctl_ops = {
	.vidioc_querycap = csis_querycap,
	.vidioc_enum_fmt_vid_cap = csis_enum_fmt,
	.vidioc_enum_framesizes = csis_enum_framesizes,
	.vidioc_enum_frameintervals = csis_enum_frameintervals,
	.vidioc_g_fmt_vid_cap = csis_g_fmt,
	.vidioc_s_fmt_vid_cap = csis_s_fmt,
	.vidioc_try_fmt_vid_cap = csis_try_fmt,
	.vidioc_reqbufs = vb2_ioctl_reqbufs,
	.vidioc_create_bufs = vb2_ioctl_create_bufs,
	.vidioc_prepare_buf = vb2_ioctl_prepare_buf,
	.vidioc_querybuf = vb2_ioctl_querybuf,
	.vidioc_qbuf = vb2_ioctl_qbuf,
	.vidioc_dqbuf = vb2_ioctl_dqbuf,
	.vidioc_expbuf = vb2_ioctl_expbuf,
	.vidioc_streamon = vb2_ioctl_streamon,
	.vidioc_streamoff = vb2_ioctl_streamoff,
};

static const struct v4l2_file_operations csis_fops = {
	.owner = THIS_MODULE,
	.open = v4l2_fh_open,
	.release = vb2_fop_release,
	.poll = vb2_fop_poll,
	.unlocked_ioctl = video_ioctl2,
	.mmap = vb2_fop_mmap,
};

static int csis_video_link_validate(struct media_link *link)
{
	struct video_device *vdev = media_entity_to_video_device(link->sink->entity);
	struct csis *c = video_get_drvdata(vdev);
	const struct v4l2_mbus_framefmt *f = &c->fmt_sink;

	if (f->width != c->fmt.width || f->height != c->fmt.height ||
	    !csis_find_code(f->code) ||
	    csis_find_code(f->code)->fourcc != c->fmt.pixelformat) {
		dev_err(c->dev, "video format %ux%u %p4cc does not match pipeline %ux%u code %#x\n",
			c->fmt.width, c->fmt.height, &c->fmt.pixelformat,
			f->width, f->height, f->code);
		return -EPIPE;
	}
	return 0;
}

static const struct media_entity_operations csis_video_entity_ops = {
	.link_validate = csis_video_link_validate,
};

/* ------------------------------------------------------ registration */

static void csis_unregister(struct csis *c)
{
	if (!c->registered)
		return;
	c->registered = false;
	media_device_unregister(&c->mdev);
}

/*
 * Create a single link from the bound sensor subdev's source pad (pad 0) to
 * the CSIS sink pad. 4.14 has no v4l2_create_fwnode_links_to_pad(); the sensor
 * driver registers a single source pad and csis has a single sink pad, so the
 * topological link is unambiguous here.
 */
static int csis_create_sensor_link(struct v4l2_subdev *sd, struct media_pad *sink,
				   u32 flags)
{
	int ret;

	ret = media_create_pad_link(&sd->entity, 0, sink->entity, sink->index, flags);
	if (ret && ret != -EEXIST)
		return ret;
	return 0;
}

/* 4.14's media-core keeps disabled peer links after a rebind.  Select the
 * newest peer explicitly so a disabled front/tele edge cannot win link
 * validation or leave STREAMON pointed at the previous sensor. */
static int csis_select_active_link(struct csis *c)
{
	unsigned int i;
	int ret;

	for (i = 0; i < c->nr_bound; i++) {
		struct v4l2_subdev *sd = c->remotes[i];
		struct media_pad *src, *sink = &c->pads[CSIS_PAD_SINK];
		struct media_link *link;

		if (!sd)
			continue;
		src = &sd->entity.pads[0];
		link = media_entity_find_link(src, sink);
		if (!link) {
			ret = csis_create_sensor_link(sd, sink, 0);
			if (ret)
				return ret;
			link = media_entity_find_link(src, sink);
		}
		if (!link)
			return -ENOLINK;
		ret = __media_entity_setup_link(link, i == c->active_remote ? MEDIA_LNK_FL_ENABLED : 0);
		if (ret)
			return ret;
	}
	return 0;
}

/*
 * Record the remote. v4l2_async_test_notify() registers it into our v4l2 device
 * only *after* this callback returns, and that registration is what runs
 * INIT_LIST_HEAD(&entity->links) inside media_device_register_entity(). The
 * sensor allocates its entity with devm_kzalloc(), so before that point
 * entity.links is a zeroed pair of pointers and any media_add_link() on it
 * aborts. Initialise the head here as well, so linking can never hit a NULL
 * head even if the ordering ever changes; the real links are created in
 * csis_notify_complete(), once every remote entity is registered.
 */
static int csis_notify_bound(struct v4l2_async_notifier *n, struct v4l2_subdev *sd,
			     struct v4l2_async_subdev *asd)
{
	struct csis *c = container_of(n, struct csis_route, notifier)->csis;

	/* A shared CSIS2 receiver can retain an idle peer (for example the
	 * front-main 3J1 while the rear telephoto 3M3 is selected).  The latest
	 * binding is the requested route; it must not be rejected merely
	 * because an older, idle sensor remains registered. */
	if (c->nr_bound >= c->max_sensors) {
		dev_err(c->dev, "too many peer sensors on shared receiver\n");
		return -EBUSY;
	}
	c->remotes[c->nr_bound] = sd;
	c->active_remote = c->nr_bound;
	c->nr_bound++;
	INIT_LIST_HEAD(&sd->entity.links);
	return 0;
}

static void csis_notify_unbind(struct v4l2_async_notifier *n, struct v4l2_subdev *sd,
			       struct v4l2_async_subdev *asd)
{
	struct csis *c = container_of(n, struct csis_route, notifier)->csis;
	unsigned int i;

	for (i = 0; i < c->nr_bound; i++) {
		if (c->remotes[i] == sd) {
			/* Compact the live peers, but remember the last survivor as
			 * the active route if the selected peer is being unbound. */
			c->remotes[i] = c->remotes[c->nr_bound - 1];
			c->remotes[--c->nr_bound] = NULL;
			if (c->active_remote == i || c->active_remote >= c->nr_bound)
				c->active_remote = c->nr_bound ? c->nr_bound - 1 : 0;
			else if (c->active_remote == c->nr_bound && i < c->nr_bound)
				c->active_remote = i;
			break;
		}
	}
	/* test_notify() registered the remote into our v4l2 device; drop it before
	 * the media device goes away. Keep the media device itself registered:
	 * the 4.14 media core cannot re-register the CSIS entity (its pads' graph
	 * objects are destroyed by media_device_unregister and not restored by
	 * media_device_register), so a later rebind through the shared-clock
	 * hand-off would BUG_ON(!mdev) in media_gobj_create. The unbind already
	 * unregistered the sensor entity and removed its links. */
	v4l2_device_unregister_subdev(sd);
}

static int csis_notify_complete(struct v4l2_async_notifier *n)
{
	struct csis *c = container_of(n, struct csis_route, notifier)->csis;
	struct v4l2_subdev_format fmt = { .which = V4L2_SUBDEV_FORMAT_ACTIVE };
	const struct csis_format *format;
	unsigned int i;
	int ret;

	if (!c->nr_bound || vb2_is_busy(&c->queue))
		return -EBUSY;
	if (c->active_remote >= c->nr_bound)
		c->active_remote = c->nr_bound - 1;
	ret = v4l2_subdev_call(c->remotes[c->active_remote], pad, get_fmt, NULL, &fmt);
	if (ret)
		return ret;
	format = csis_find_code(fmt.format.code);
	if (!format)
		return -EINVAL;
	/* A new sensor has its qualified default mode. Align all three
	 * ACTIVE formats before publishing the graph; retain link validation. */
	c->fmt_sink = fmt.format;
	c->fmt.width = fmt.format.width;
	c->fmt.height = fmt.format.height;
	c->fmt.pixelformat = format->fourcc;
	csis_try_pix(&c->fmt);

	ret = v4l2_device_register_subdev_nodes(&c->v4l2_dev);
	if (ret)
		return ret;
	/* The media device stays registered across a sensor unbind/rebind
	 * hand-off (see csis_notify_unbind); only register it the first time. */
	if (!c->registered) {
		ret = media_device_register(&c->mdev);
		if (ret)
			return ret;
	}

	/* Links are created only now: every remote entity is registered, so its link
	 * list is initialised and its graph objects belong to this media device. */
	for (i = 0; i < c->nr_bound; i++) {
		struct v4l2_subdev *sd = c->remotes[i];
		if (!sd)
			continue;
		ret = csis_create_sensor_link(sd, &c->pads[CSIS_PAD_SINK], 0);
		if (ret) {
			dev_err(c->dev, "cannot link %s to the sink pad: %d\n", sd->name, ret);
			return ret;
		}
	}
	ret = csis_select_active_link(c);
	if (ret) {
		dev_err(c->dev, "cannot select the active sensor link: %d\n", ret);
		return ret;
	}

	c->registered = true;
	dev_info(c->dev, "camera ready: %s\n", video_device_node_name(&c->vdev));
	return 0;
}

static void csis_put_remote(void *data)
{
	fwnode_handle_put(data);
}

/* The s5k-cis driver exports the live policy booleans; csis may load before
 * s5k-cis, so resolve them on demand (NULL = module not loaded = policy off)
 * instead of hard-linking, which would create a load-order dependency. */
typedef bool (*s5k_policy_fn)(void);

static bool csis_policy_armed(const char *symbol)
{
	s5k_policy_fn fn = (s5k_policy_fn)__symbol_get(symbol);
	bool armed;

	if (!fn)
		return false;
	armed = fn();
	__symbol_put(symbol);
	return armed;
}

/* Native CSIS routes only the qualified sensors. The shared csis2 node
 * (17050000) lists both the front 3J1 and the rear tele 3M3 endpoints; 4.14
 * v4l2-async only calls notifier->complete() after EVERY listed endpoint is
 * bound, so the notifier must wait only for the policy that is actually
 * armed (front_main and/or rear_tele). An unarmed endpoint is not waited
 * for; otherwise a valid graph could never complete. 4HA stays unsupported. */
static bool csis_endpoint_supported(struct fwnode_handle *ep)
{
	struct fwnode_handle *remote;
	struct device_node *np;
	bool ok;
	bool shared_policy;

	remote = fwnode_graph_get_remote_port_parent(ep);
	if (!remote)
		return false;
	np = to_of_node(remote);
	/* Both 3M3 and 3J1 endpoints are physically on CSIS2; parse them as a
	 * pair whenever the boot policy arms either shared endpoint. The peer
	 * remains unbound while inactive (v4l2-async list only), so this does not
	 * make a non-selected camera appear in the media graph. */
	shared_policy = csis_policy_armed("s5k_cis_shared_tele_front_armed");
	ok = np && (of_device_is_compatible(np, "samsung,s5k2l4") ||
		    of_device_is_compatible(np, "samsung,s5k3p9") ||
		    (of_device_is_compatible(np, "samsung,s5k3m3") && shared_policy) ||
		    (of_device_is_compatible(np, "samsung,s5k3j1") && shared_policy) ||
		    (of_device_is_compatible(np, "samsung,s5k4ha") &&
		     csis_policy_armed("s5k_cis_front_aux_armed")));
	fwnode_handle_put(remote);
	return ok;
}

static int csis_parse_dt(struct csis *c)
{
	struct fwnode_handle *ep = NULL;
	unsigned int count = 0;
	int ret;

	/* The 4.14 OF iterator consumes the previous reference. Only an
	 * early exit from the loop requires a separate put of ep. */
	while ((ep = fwnode_graph_get_next_endpoint(dev_fwnode(c->dev), ep)))
		if (csis_endpoint_supported(ep))
			count++;
	if (!count)
		return dev_err_probe(c->dev, -EINVAL, "no supported sensor endpoint in the device tree\n");

	c->notifier.subdevs = devm_kcalloc(c->dev, count,
					   sizeof(*c->notifier.subdevs), GFP_KERNEL);
	if (!c->notifier.subdevs)
		return -ENOMEM;

	c->remotes = devm_kcalloc(c->dev, count, sizeof(*c->remotes), GFP_KERNEL);
	if (!c->remotes)
		return -ENOMEM;
	c->max_sensors = count;

	while ((ep = fwnode_graph_get_next_endpoint(dev_fwnode(c->dev), ep))) {
		struct v4l2_fwnode_endpoint desc = { };
		struct fwnode_handle *remote;
		struct v4l2_async_subdev *asd;
		unsigned int lanes;

		if (!csis_endpoint_supported(ep))
			continue;
		if (c->nr_sensors >= count) {
			ret = -EINVAL;
			goto err_ep;
		}
		ret = v4l2_fwnode_endpoint_parse(ep, &desc);
		if (ret)
			goto err_ep;
		lanes = desc.bus.mipi_csi2.num_data_lanes;
		if (lanes < 1 || lanes > 4 || (c->lanes && c->lanes != lanes)) {
			ret = -EINVAL;
			goto err_ep;
		}
		c->lanes = lanes;
		asd = devm_kzalloc(c->dev, sizeof(*asd), GFP_KERNEL);
		if (!asd) {
			ret = -ENOMEM;
			goto err_ep;
		}

		/* v4l2-async.c matches pointer identity against dev_fwnode(sd->dev).
		 * Matching the child endpoint would wait forever after a good ID. */
		remote = fwnode_graph_get_remote_port_parent(ep);
		if (!remote) {
			ret = -ENOLINK;
			goto err_ep;
		}
		ret = devm_add_action_or_reset(c->dev, csis_put_remote, remote);
		if (ret)
			goto err_ep;
		asd->match_type = V4L2_ASYNC_MATCH_FWNODE;
		asd->match.fwnode.fwnode = remote;
		c->notifier.subdevs[c->notifier.num_subdevs++] = asd;
		c->nr_sensors++;
	}
	if (count != c->nr_sensors)
		return -EINVAL;
	c->notifier.bound = csis_notify_bound;
	c->notifier.unbind = csis_notify_unbind;
	c->notifier.complete = csis_notify_complete;
	return 0;

err_ep:
	fwnode_handle_put(ep);
	return dev_err_probe(c->dev, ret, "invalid sensor endpoint\n");
}

static void __iomem *csis_map(struct platform_device *pdev, const char *name)
{
	return devm_platform_ioremap_resource_byname(pdev, name);
}

static void __iomem *csis_map_shared(struct platform_device *pdev, const char *name)
{
	struct resource *res = platform_get_resource_byname(pdev, IORESOURCE_MEM, name);

	if (!res)
		return IOMEM_ERR_PTR(-ENODEV);
	return devm_ioremap(&pdev->dev, res->start, resource_size(res)) ?:
	       IOMEM_ERR_PTR(-ENOMEM);
}

static int csis_probe(struct platform_device *pdev)
{
	static const char * const clk_names[C_NUM] = { "csis", "dma", "top_dma", "mmu", "bus" };
	struct device *dev = &pdev->dev;
	struct csis *c;
	int ret, i;

	c = devm_kzalloc(dev, sizeof(*c), GFP_KERNEL);
	if (!c)
		return -ENOMEM;
	c->dev = dev;
	platform_set_drvdata(pdev, c);
	mutex_init(&c->lock);
	spin_lock_init(&c->qlock);
	INIT_LIST_HEAD(&c->queued);
	c->irqs_quiesced = true;

	c->regs = csis_map(pdev, "csis");
	c->top = csis_map_shared(pdev, "dma-top");
	c->rst = csis_map_shared(pdev, "phy-reset");
	/* The vendor exynos-mipi-phy driver owns the PHY region (it cannot be
	 * unbound via sysfs).  Map the PHY window shared (ioremap without an
	 * exclusive region claim) so the native CSIS can drive the DPHY directly. */
	c->phy = csis_map_shared(pdev, "phy");
	c->dma = csis_map(pdev, "dma");
	if (IS_ERR(c->regs) || IS_ERR(c->top) || IS_ERR(c->rst) || IS_ERR(c->phy) ||
	    IS_ERR(c->dma))
		return dev_err_probe(dev, -ENODEV, "register windows\n");

	/* Derive only documented CSI-to-DMA routes from the qualified resource. */
	{
		struct resource *r = platform_get_resource_byname(pdev, IORESOURCE_MEM, "csis");

		ret = csis_iommu_init(c, r->start);
		if (ret)
			return dev_err_probe(dev, ret, "ISPPRE DMA owner/domain\n");
		switch (r->start) {
		case 0x17030000: c->mux_offset = 0x40c; break;
		case 0x17040000: c->mux_offset = 0x410; break;
		case 0x17050000: c->mux_offset = 0x414; break;
		case 0x17090000: c->mux_offset = 0x418; break;
		default: return -ENODEV;
		}
	}
	c->isppre = devm_ioremap(dev, ISPPRE_GLUE_PA, 0x500);
	if (!c->isppre)
		return -ENOMEM;

	if (of_property_read_u32(dev->of_node, "samsung,pmu-phy-offset", &c->pmu_phy_offset) ||
	    of_property_read_u32(dev->of_node, "samsung,phy-reset-bit", &c->phy_reset_bit) ||
	    c->phy_reset_bit > 31)
		return dev_err_probe(dev, -EINVAL,
				     "samsung,pmu-phy-offset / samsung,phy-reset-bit missing\n");
	c->phy_dc_combo = of_property_read_bool(dev->of_node, "samsung,phy-dc-combo");
	c->phy_split_2lane = of_property_read_bool(dev->of_node, "samsung,phy-split-2lane");
	c->pmu = syscon_regmap_lookup_by_phandle(dev->of_node, "samsung,pmu-syscon");
	if (IS_ERR(c->pmu))
		return dev_err_probe(dev, PTR_ERR(c->pmu), "PMU syscon\n");
	for (i = 0; i < C_NUM; i++) {
		c->clk[i] = devm_clk_get(dev, clk_names[i]);
		if (IS_ERR(c->clk[i]))
			return dev_err_probe(dev, PTR_ERR(c->clk[i]), "clock %s\n", clk_names[i]);
	}

	ret = dma_set_mask_and_coherent(dev, DMA_BIT_MASK(32));
	if (ret)
		return ret;
	dma_set_max_seg_size(dev, UINT_MAX);

	c->irq_csis = platform_get_irq_byname(pdev, "csis");
	c->irq_dma = platform_get_irq_byname(pdev, "dma");
	if (c->irq_csis < 0 || c->irq_dma < 0)
		return dev_err_probe(dev, -ENODEV, "interrupts\n");
	ret = devm_request_irq_noautoen(dev, c->irq_csis, csis_csi_irq, 0, DRV_NAME "-csis", c);
	if (ret)
		return ret;
	ret = devm_request_irq_noautoen(dev, c->irq_dma, csis_dma_irq, 0, DRV_NAME "-dma", c);
	if (ret)
		return ret;

	ret = devm_pm_runtime_enable(dev);
	if (ret)
		return ret;

	c->mdev.dev = dev;
	strscpy(c->mdev.model, "Exynos 9820 camera", sizeof(c->mdev.model));
	snprintf(c->mdev.bus_info, sizeof(c->mdev.bus_info), "platform:%s", dev_name(dev));
	media_device_init(&c->mdev);
	/* A loadable driver can be unloaded/reloaded while the platform device
	 * stays.  The previous mdev->devnode is released by csis_remove when
	 * the module unloads; never reuse a stale media registration handle. */
	c->v4l2_dev.mdev = &c->mdev;
	ret = v4l2_device_register(dev, &c->v4l2_dev);
	if (ret)
		goto err_mdev;

	v4l2_subdev_init(&c->sd, &csis_subdev_ops);
	c->sd.owner = THIS_MODULE;
	c->sd.dev = dev;
	c->sd.flags |= V4L2_SUBDEV_FL_HAS_DEVNODE;
	c->sd.entity.function = MEDIA_ENT_F_VID_IF_BRIDGE;
	c->sd.entity.ops = &csis_entity_ops;
	snprintf(c->sd.name, sizeof(c->sd.name), "csis-%s", dev_name(dev));
	v4l2_set_subdevdata(&c->sd, c);
	c->pads[CSIS_PAD_SINK].flags = MEDIA_PAD_FL_SINK | MEDIA_PAD_FL_MUST_CONNECT;
	c->pads[CSIS_PAD_SRC].flags = MEDIA_PAD_FL_SOURCE | MEDIA_PAD_FL_MUST_CONNECT;
	ret = media_entity_pads_init(&c->sd.entity, CSIS_NUM_PADS, c->pads);
	if (ret)
		goto err_v4l2;

	/* default active sink format */
	csis_fill_format(&c->fmt_sink, MEDIA_BUS_FMT_SGRBG10_1X10, 2304, 1728);

	c->fmt.width = 2304;
	c->fmt.height = 1728;
	c->fmt.pixelformat = V4L2_PIX_FMT_SGRBG10;
	csis_try_pix(&c->fmt);

	c->queue.type = V4L2_BUF_TYPE_VIDEO_CAPTURE;
	c->queue.io_modes = VB2_MMAP;
	c->queue.drv_priv = c;
	c->queue.buf_struct_size = sizeof(struct csis_buffer);
	c->queue.ops = &csis_vb2_ops;
	c->queue.mem_ops = &vb2_dma_contig_memops;
	c->queue.timestamp_flags = V4L2_BUF_FLAG_TIMESTAMP_MONOTONIC | V4L2_BUF_FLAG_TSTAMP_SRC_SOE;
	c->queue.lock = &c->lock;
	c->queue.dev = dev;
	c->queue.min_buffers_needed = CSIS_NUM_SLOTS + 1;
	ret = vb2_queue_init(&c->queue);
	if (ret)
		goto err_entity;

	strscpy(c->vdev.name, "exynos9820-csis capture", sizeof(c->vdev.name));
	c->vdev.fops = &csis_fops;
	c->vdev.ioctl_ops = &csis_ioctl_ops;
	c->vdev.release = video_device_release_empty;
	c->vdev.v4l2_dev = &c->v4l2_dev;
	c->vdev.queue = &c->queue;
	c->vdev.lock = &c->lock;
	c->vdev.vfl_dir = VFL_DIR_RX;
	c->vdev.device_caps = V4L2_CAP_VIDEO_CAPTURE | V4L2_CAP_STREAMING;
	c->vdev.entity.ops = &csis_video_entity_ops;
	c->vdev_pad.flags = MEDIA_PAD_FL_SINK | MEDIA_PAD_FL_MUST_CONNECT;
	ret = media_entity_pads_init(&c->vdev.entity, 1, &c->vdev_pad);
	if (ret)
		goto err_entity;
	video_set_drvdata(&c->vdev, c);

	ret = v4l2_device_register_subdev(&c->v4l2_dev, &c->sd);
	if (ret)
		goto err_vdev_entity;
	ret = video_register_device(&c->vdev, VFL_TYPE_GRABBER, -1);
	if (ret)
		goto err_reg_sd;
	ret = media_create_pad_link(&c->sd.entity, CSIS_PAD_SRC, &c->vdev.entity, 0,
				    MEDIA_LNK_FL_ENABLED | MEDIA_LNK_FL_IMMUTABLE);
	if (ret)
		goto err_reg_video;

	ret = csis_parse_dt(c);
	if (ret)
		goto err_reg_video;
	c->active_remote = c->nr_bound ? c->nr_bound - 1 : 0;
	c->routes = devm_kcalloc(dev, c->nr_sensors, sizeof(*c->routes), GFP_KERNEL);
	if (!c->routes) {
		ret = -ENOMEM;
		goto err_reg_video;
	}
	for (i = 0; i < c->nr_sensors; i++) {
		struct csis_route *route = &c->routes[i];

		route->csis = c;
		route->notifier.subdevs = &c->notifier.subdevs[i];
		route->notifier.num_subdevs = 1;
		route->notifier.bound = csis_notify_bound;
		route->notifier.unbind = csis_notify_unbind;
		route->notifier.complete = csis_notify_complete;
		ret = v4l2_async_notifier_register(&c->v4l2_dev, &route->notifier);
		if (ret)
			goto err_notifiers;
		c->registered_routes++;
	}
	dev_info(dev, "shared stream owner arbitration enabled (one camera at a time)\n");
	c->dbg = debugfs_create_dir(dev_name(dev), NULL);
	debugfs_create_file("regs", 0444, c->dbg, c, &csis_regs_fops);
	dev_info(dev, "waiting for the sensor (needs s10-isppre-hold.ko to keep the ISPPRE domain on)\n");
	return 0;

err_notifiers:
	while (c->registered_routes)
		v4l2_async_notifier_unregister(&c->routes[--c->registered_routes].notifier);
	csis_unregister(c);
err_reg_video:
	video_unregister_device(&c->vdev);
err_reg_sd:
	v4l2_device_unregister_subdev(&c->sd);
err_vdev_entity:
	media_entity_cleanup(&c->vdev.entity);
err_entity:
	media_entity_cleanup(&c->sd.entity);
err_v4l2:
	v4l2_device_unregister(&c->v4l2_dev);
err_mdev:
	media_device_cleanup(&c->mdev);
	return ret;
}

static int csis_remove(struct platform_device *pdev)
{
	struct csis *c = platform_get_drvdata(pdev);

	debugfs_remove_recursive(c->dbg);

	while (c->registered_routes)
		v4l2_async_notifier_unregister(&c->routes[--c->registered_routes].notifier);
	csis_unregister(c);
	video_unregister_device(&c->vdev);
	v4l2_device_unregister_subdev(&c->sd);
	media_entity_cleanup(&c->vdev.entity);
	media_entity_cleanup(&c->sd.entity);
	v4l2_device_unregister(&c->v4l2_dev);
	media_device_cleanup(&c->mdev);
	return 0;
}

static const struct dev_pm_ops csis_pm_ops = {
	SET_RUNTIME_PM_OPS(csis_runtime_suspend, csis_runtime_resume, NULL)
};

static const struct of_device_id csis_of_match[] = {
	{ .compatible = "samsung,exynos9820-csis" },
	{ }
};
MODULE_DEVICE_TABLE(of, csis_of_match);

static struct platform_driver csis_driver = {
	.probe = csis_probe,
	.remove = csis_remove,
	.driver = {
		.name = DRV_NAME,
		.of_match_table = csis_of_match,
		.pm = &csis_pm_ops,
		.suppress_bind_attrs = true,
	},
};
module_platform_driver(csis_driver);

MODULE_DESCRIPTION("Exynos 9820 MIPI CSI-2 receiver and write DMA");
MODULE_LICENSE("GPL");
