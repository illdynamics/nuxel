// SPDX-License-Identifier: GPL-2.0-only
/* Bounded #13 clock qualification, no sensor stream or direct register writes.
 * Stock rev26 rear_capture_int_cam / rear_preview_full_int_cam = 660000.
 * The value is an ACPM QoS level in kHz, not the ISPPRE ACLK frequency.
 * Build standalone: obj-m := camera-m05-clock-check.o
 */
#include <linux/clk.h>
#include <linux/delay.h>
#include <linux/module.h>
#include <linux/of_platform.h>
#include <linux/pm_qos.h>
#include <linux/pm_runtime.h>

static int __init clock_check_init(void)
{
	static const char * const names[] = { "bus", "csis", "dma", "top_dma", "mmu" };
	struct pm_qos_request qos = { };
	struct platform_device *pdev;
	struct device_node *np;
	struct clk *clk;
	unsigned long rate;
	int ret, i, result = 0;

	if (!of_machine_is_compatible("samsung,exynos9820") ||
	    IS_ENABLED(CONFIG_VIDEO_EXYNOS_FIMC_IS2))
		return -ENODEV;
	np = of_find_node_by_path("/camera-csis@17030000");
	pdev = np ? of_find_device_by_node(np) : NULL;
	of_node_put(np);
	if (!pdev)
		return -ENODEV;
	if (!pdev->dev.driver || !pm_runtime_suspended(&pdev->dev)) {
		ret = -EBUSY;
		goto put;
	}
	pm_qos_add_request(&qos, PM_QOS_INTCAM_THROUGHPUT, 660000);
	msleep(50);
	pr_info("m05-clock-check: INTCAM request=660000 aggregate=%d\n",
		pm_qos_request(PM_QOS_INTCAM_THROUGHPUT));
	ret = pm_runtime_get_sync(&pdev->dev);
	if (ret < 0) {
		pm_runtime_put_noidle(&pdev->dev);
		goto remove;
	}
	for (i = 0; i < ARRAY_SIZE(names); i++) {
		clk = clk_get(&pdev->dev, names[i]);
		if (IS_ERR(clk)) {
			result = PTR_ERR(clk);
			break;
		}
		rate = clk_get_rate(clk);
		pr_info("m05-clock-check: %s=%lu Hz\n", names[i], rate);
		if (rate != 400000000)
			result = -ERANGE;
		clk_put(clk);
	}
	ret = pm_runtime_put_sync(&pdev->dev);
	if (ret < 0)
		result = ret;
	ret = result;
remove:
	pm_qos_remove_request(&qos);
	pr_info("m05-clock-check: result=%d suspended=%d restored_INTCAM=%d\n",
		ret, pm_runtime_suspended(&pdev->dev),
		pm_qos_request(PM_QOS_INTCAM_THROUGHPUT));
put:
	put_device(&pdev->dev);
	return ret;
}

static void __exit clock_check_exit(void) { }
module_init(clock_check_init);
module_exit(clock_check_exit);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Bounded provider-owned rev26 camera clock qualification");
