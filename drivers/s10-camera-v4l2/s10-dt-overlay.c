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
 *   insmod s10-dt-overlay.ko overlay_file=camera-runtime.dtbo
 *   (or default firmware name "camera-runtime.dtbo")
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

static char *overlay_file = "camera-runtime.dtbo";
module_param(overlay_file, charp, 0444);
MODULE_PARM_DESC(overlay_file, "firmware name of the overlay dtbo to apply");

/* Overlay id returned by of_overlay_create(), for teardown on unload. */
static int applied_overlay_id = -1;

static int __init s10_dt_overlay_init(void)
{
	const struct firmware *fw;
	struct device_node *overlay = NULL;
	void *mem;
	int ret;
	int id;

	ret = request_firmware_direct(&fw, overlay_file, NULL);
	if (ret) {
		pr_err("s10-dt-overlay: request_firmware_direct(%s) failed: %d\n",
		       overlay_file, ret);
		return ret;
	}
	pr_info("s10-dt-overlay: loaded %s (%zu bytes)\n", overlay_file, fw->size);

	mem = of_fdt_unflatten_tree((const unsigned long *)fw->data, NULL, &overlay);
	if (!overlay) {
		pr_err("s10-dt-overlay: of_fdt_unflatten_tree failed\n");
		release_firmware(fw);
		return -EINVAL;
	}

	ret = of_resolve_phandles(overlay);
	if (ret) {
		pr_err("s10-dt-overlay: of_resolve_phandles failed: %d\n", ret);
		release_firmware(fw);
		return ret;
	}

	id = of_overlay_create(overlay);
	if (id < 0) {
		pr_err("s10-dt-overlay: of_overlay_create failed: %d\n", id);
		release_firmware(fw);
		return id;
	}
	applied_overlay_id = id;
	pr_info("s10-dt-overlay: overlay applied, id=%d\n", id);

	release_firmware(fw);
	return 0;
}

static void __exit s10_dt_overlay_exit(void)
{
	int ret;

	if (applied_overlay_id >= 0) {
		ret = of_overlay_destroy(applied_overlay_id);
		if (ret)
			pr_err("s10-dt-overlay: of_overlay_destroy(%d) failed: %d\n",
			       applied_overlay_id, ret);
		else
			pr_info("s10-dt-overlay: overlay %d destroyed\n",
				applied_overlay_id);
		applied_overlay_id = -1;
	}
	pr_info("s10-dt-overlay: unloaded\n");
}

module_init(s10_dt_overlay_init);
module_exit(s10_dt_overlay_exit);

MODULE_DESCRIPTION("Nuxel S10+ runtime camera device-tree overlay loader");
MODULE_LICENSE("GPL");
