# SPDX-License-Identifier: GPL-2.0-only
# Separate modules: each driver defines its own module_init/module_exit.
obj-$(CONFIG_VIDEO_S10_CAMERA) += exynos9820-csis.o
obj-$(CONFIG_VIDEO_S10_CAMERA) += s5k-cis.o
obj-$(CONFIG_VIDEO_S10_CAMERA) += ak7374.o
obj-$(CONFIG_VIDEO_S10_CAMERA) += s10-isppre-hold.o
ifeq ($(CONFIG_OF_OVERLAY),y)
ifeq ($(filter y m,$(CONFIG_VIDEO_EXYNOS_FIMC_IS2)),)
obj-$(CONFIG_VIDEO_S10_CAMERA) += s10-dt-overlay.o
endif
endif
