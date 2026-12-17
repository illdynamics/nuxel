// SPDX-License-Identifier: GPL-2.0-only
/*
 * s10-dt-overlay.c — runtime device-tree overlay loader for the native
 * Exynos9820 camera stack on Nuxel (Linux 4.14).
 *
 * S-Boot on the Samsung S10+ validates its DTBO entries with a proprietary
 * parser that rejects overlays recompiled by any available dtc.  Instead of
 * modifying the bootloader DTBO partition (which hangs S-Boot on a mismatch),
 * this module asks the *kernel* to apply the camera overlay at run time, after
 * boot, against the already-merged live vendor device tree.
 *
 * Usage:
 *   modprobe s10_dt_overlay (once per clean boot)
 *
 * The overlay blob is read with request_firmware_direct(), unflattened with
 * of_fdt_unflatten_tree(), resolved against the live /__symbols__ with
 * of_resolve_phandles(), and applied with of_overlay_create().
 */
#include <linux/module.h>
#include <linux/kernel.h>
#include <linux/init.h>
#include <linux/firmware.h>
#include <linux/of.h>
#include <linux/of_fdt.h>
#include <linux/slab.h>

#include <linux/sizes.h>
#include <linux/libfdt.h>

/* In this 4.14 implementation unflattened properties refer to blob memory.
 * Keep both allocations for the lifetime of the live tree. No module_exit:
 * detaching instantiated I2C clients and the ISPPRE hold is not supported. */
static const struct firmware *overlay_fw;
static void *overlay_mem;

static int __init s10_dt_overlay_init(void)
{
	static const char * const paths[] = {
		"/camera-isppre-hold", "/subcam-mux", "/camera-csis@17030000",
		"/camera-csis@17040000", "/camera-csis@17050000", "/camera-csis@17090000",
	};
	struct device_node *node, *overlay = NULL;
	const char *model;
	unsigned int i;
	int ret;

	node = of_find_node_by_path("/");
	if (!node)
		return -ENODEV;
	ret = of_property_read_string(node, "model", &model);
	of_node_put(node);
	if (IS_ENABLED(CONFIG_VIDEO_EXYNOS_FIMC_IS2) || ret ||
	    strcmp(model, "Samsung BEYOND2LTE EUR OPEN 26 board based on EXYNOS9820"))
		return -ENODEV;
	for (i = 0; i < ARRAY_SIZE(paths); i++) {
		node = of_find_node_by_path(paths[i]);
		if (node) {
			of_node_put(node);
			pr_err("s10-dt-overlay: %s exists, refusing duplicate apply\n", paths[i]);
			return -EBUSY;
		}
	}
	ret = request_firmware_direct(&overlay_fw, "camera-runtime.dtbo", NULL);
	if (ret)
		return ret;
	ret = -EINVAL;
	if (overlay_fw->size < sizeof(struct fdt_header) ||
	    overlay_fw->size > SZ_1M ||
	    fdt_magic(overlay_fw->data) != FDT_MAGIC ||
	    fdt_totalsize(overlay_fw->data) != overlay_fw->size)
		goto fail;
	overlay_mem = of_fdt_unflatten_tree((const unsigned long *)overlay_fw->data,
					    NULL, &overlay);
	if (!overlay_mem || !overlay)
		goto fail;
	ret = of_resolve_phandles(overlay);
	if (ret)
		goto fail;
	ret = of_overlay_create(overlay);
	if (ret < 0)
		goto fail;
	pr_info("s10-dt-overlay: applied id=%d until reboot\n", ret);
	return 0;

fail:
	pr_err("s10-dt-overlay: camera-runtime.dtbo rejected: %d\n", ret);
	kfree(overlay_mem);
	release_firmware(overlay_fw);
	return ret;
}
module_init(s10_dt_overlay_init);

MODULE_DESCRIPTION("Nuxel S10+ runtime camera device-tree overlay loader");
MODULE_LICENSE("GPL");
