# MISSION 05 clock-tree root-cause analysis (revision)

## Prior hypothesis was WRONG
Previous run claimed MUX_CLKCMU_ISPPRE_BUS_USER (clock 380 parent) is
"undefined" in the downstream clock driver. This is factually incorrect.
Both MUX_CLKCMU_ISPPRE_BUS (cmucal-node.h:118) and
MUX_CLKCMU_ISPPRE_BUS_USER (cmucal-node.h:296) are defined, and 380's
calid MUX_CLKCMU_ISPPRE_BUS_USER is a full CMUCAL MUX node registered in
cmucal-node.c:1188 with parents {OSCCLK_ISPPRE, CLKCMU_ISPPRE_BUS}.

## Actual architecture (Nuxel downstream, clk-exynos9820.c + CAL)
- clk-exynos9820.c registers everything as CAL VCLKs (samsung_register_vclk),
  NOT standard CCF mux/gate. cal_clk_* -> cal-if -> vclk.c/ra.c.
- cal_clk_is_enabled() is a hardcoded 0 stub (cal-if.c:32).
- clk 380 = UMUX_CLKCMU_ISPPRE_BUS, calid = MUX_CLKCMU_ISPPRE_BUS_USER.
  It is NOT a VCLK-typed id (no 0x0Bxxxxxx high bits), so IS_VCLK() is false
  and set/get_rate go to ra_set_mux_rate/ra_recalc_rate (register access).

## Clock chain (source-verified)
MUX_CLKCMU_ISPPRE_BUS (CMU_CMU 0x1094) parents:
  {PLL_SHARED4, PLL_SHARED0_DIV4, PLL_SHARED1_DIV4, PLL_SHARED2_DIV2}
  -> this mux is a member of cmucal_vclk_vddi = DVFS(VDDI) domain (ACPM dvfs_int)
  -> CLKCMU_ISPPRE_BUS (gate)
      -> MUX_CLKCMU_ISPPRE_BUS_USER (CMU_ISPPRE 0x100) parents:
           {OSCCLK_ISPPRE=26MHz, CLKCMU_ISPPRE_BUS}
          -> GOUT gates: ACLK_CSIS0(381), ACLK_PDP_TOP_DMA(385),
             ACLK_SYSMMU_ISPPRE(386), ACLK_CSISX4_PDP_DMA(394), XIU_D, etc.
          -> DIV_CLK_ISPPRE_BUSP

## Why clk_set_rate(380, 400MHz) is a no-op that returns 0
ra_set_mux_rate(MUX_CLKCMU_ISPPRE_BUS_USER, 400MHz) iterates its 2 parents.
OSCCLK_ISPPRE=26MHz, CLKCMU_ISPPRE_BUS=26MHz (because its parent mux is on
lowest DVFS state). Neither is 400MHz -> "approximately select" nearest ->
returns 0 with no effective change. This exactly matches observed behavior.

## Root cause of ERR_OVER / 0 frames — TWO concrete defects
1. MISSING TOP DMA GATE: overlay binds dma clock to 394 (CSISX4_PDP_DMA =
   write gasket) but NEVER acquires/enables 385 (GATE_IS_ISPPRE_PDP_TOP_DMA).
   Stock v7 (fimc-is-v7_0_0/setup-fimc-is.c:54) REGISTER_CLKs
   "GATE_IS_ISPPRE_PDP_TOP_DMA" as the DMA gate. Without ACLK_PDP_TOP_DMA the
   TOP DMA master never drains the receiver SRAM -> ERR_OVER flood, 0 FRAMEEND.
2. BUS RATE: 400MHz must come from ACPM dvfs_int/intcam (pm_qos
   PM_QOS_INTCAM_THROUGHPUT), not a direct mux write. clk_set_rate(380) is
   semantically wrong for this DVFS-coupled design.

## Fix ordering
A. Add clock 385 (top_dma) to driver clk_names + overlay; enable before CSIS.
B. Add PM_QOS INTCAM throughput request to match stock (or verify dvfs_int).

## HARDWARE-VERIFIED REGISTER STATE (cmu_peek.ko, read-only)
CMU_CMU=0x1a240000, CMU_ISPPRE=0x17000000 (source: cmucal-sfr.c)
- VDDI mux  0x1a241094 = 0x00000003  SEL[1:0]=3 -> PLL_SHARED2_DIV2 = 400 MHz (OK)
- ISPPRE_BUS div 0x1a241884 = 0x0000000f  DIVRATIO[3:0]=15 -> /16 (WRONG, should be 0 for 400MHz)
- ISPPRE_BUS gate 0x1a2420a0 = 0x00200000  CG_VAL=1 (clock flowing, not gated)
- USER mux 0x17000100 = 0x00000000  MUX_SEL[4]=0 -> OSCCLK_ISPPRE 26 MHz (WRONG, should be 1 = CLKCMU_ISPPRE_BUS)

## DEFINITIVE ROOT CAUSE
The ISPPRE bus chain reaches the CSIS0/PDP_TOP_DMA/SYSMMU ACLKs through:
MUX_CLKCMU_ISPPRE_BUS(400MHz, OK) -> GATE(OK) -> CLKCMU_ISPPRE_BUS DIV(/16, WRONG=15)
  -> MUX_CLKCMU_ISPPRE_BUS_USER(SELECTS OSC, WRONG=0)
Both the divider (15 instead of 0) and the USER mux select (OSC instead of
CLKCMU_ISPPRE_BUS) are wrong, so every ISPPRE ACLK runs at 26 MHz instead of
400 MHz -> receiver FIFO overflow (ERR_OVER) at 1352 Mbps D-PHY -> 0 frames.

## Why clk_set_rate(380,400MHz) cannot fix it
Clock 380 -> calid MUX_CLKCMU_ISPPRE_BUS_USER -> ra_set_mux_rate sees only
{OSCCLK_ISPPRE=26MHz, CLKCMU_ISPPRE_BUS=25MHz(/16)}. Neither is 400 MHz, so
it "approximately selects" and returns 0 with no effective change. The DVFS
(ACPM dvfs_int) path that would program DIVRATIO=0 + USER_SEL=1 is NOT exposed
to modules: cal_dfs_set_rate / cal_clk_setrate / cal_clk_getrate are NOT
exported (no Module.symvers entry). devfreq shows dvfs_int @200MHz and
intcam @630MHz, confirming the domains run but the ISPPRE bus mux/div are not
following (the ECT-derived DVFS LUT was never applied for this domain on this
kernel, which disables the vendor FIMC-IS2 stack).

## FIX (built-in clock-driver, Task #6)
Minimal correct fix: when the ISPPRE bus clock is enabled/rate-set, program the
ISPPRE bus USER mux to CLKCMU_ISPPRE_BUS (bit 4 = 1) and DIVRATIO to 0 (/1 ->
400 MHz), preserving the already-correct VDDI mux (SEL 3 = 400 MHz). This is
the hardware-appropriate 400 MHz config source-verified against the parent list
{PLL_SHARED4=666, SHARED0_DIV4=533, SHARED1_DIV4=466, SHARED2_DIV2=400}.

## HARDWARE-VERIFIED RESULT (this session)
1. TOP DMA gate (385) added -> still 26 MHz (gate needed but clock rate was the blocker).
2. Corrected USER mux (0x17000100 bit4=1) + DIVRATIO (0x1a241884 = 0) via a source-verified
   module -> all 5 clocks now 400 MHz. ERR_OVER GONE.
3. New error: src1=0x200 = ERR_LOST_FE_CH1 (VC1 PDAF lost frame end). The S5K2L4 mode5
   native output includes a VC1 PDAF stream (2016x378) that the receiver (CH1 unconfigured,
   pdaf_vc1 default off) does not accept -> LOST_FE_CH1.
4. Enabling pdaf_vc1=1 at 400 MHz -> CSIS interrupt storm (irq 162 = 518 hits) -> watchdog
   panic (sec_debug 0x66262564, upload cause 0xc8). DO NOT REPEAT pdaf_vc1=1.

## CURRENT STATUS
Clock-tree blocker RESOLVED (hardware-verified 400 MHz). Physical first light still NOT
achieved: remaining blocker is VC1 PDAF receiver framing (ERR_LOST_FE_CH1) which needs
receiver CH1 config/VC-routing work, and the naive CH1-enable is unsafe (panic).


## Astra reconciliation and source audit — 2026-12-18 (no capture)

Reconciled HEAD `34935a48173cb2e36d108ae3a2a7ec3d2e8d11a7`, branch
`cs/pwn-cam-final`; PR #126 remains OPEN/draft. Existing untracked work preserved.
SSH confirms kernel #13 and boot `a7e67882-ed88-43ad-a59f-65e1c900a817`,
no camera/CMU modules loaded, native service inactive, no failed systemd units.
Installed CSIS SHA256 `bb8295756df5045ea56bd18e9388885675b58cf64580db33aaeb2b2c6a059c39`;
overlay `50427cb4d347b316d8d548348e2d38e4cd804a34c5e781372d47a881be226be2`.
Rollback directory verified: v8 module `25ebe652d2ab32dc2566b4f27a2fbcda4a0b32e511e980d0fa1b52288c67095b`,
overlay `5bf9e6e90f4d6ed25907073c72ce4d6667a6edf6ca662ca65c2f26d09bd3fed3`,
manifest `b4eec08ed00be2ff5725a80ffcd2932edcc3fa934513f0ca5bd0188ad1e7259d`.

Read `/root/cmupeek/cmu_set.c`: diagnostic helper has no runtime-PM ownership,
no coordination with CAL/DVFS locking, no parent-rate validation, no restoration
on partial failure, and returns -EINVAL even after successful writes. Partial
ioremap failure also leaves the successful mapping unfreed. Its measured success
is preserved as evidence, but it is NOT a reproducible production clock lifecycle.
Do not install it as a boot service. A private driver mutex alone cannot serialize
against the clock provider/firmware. Clock integration remains unresolved.

Stock source inspected directly in `/root/usbc-kernel-candidate/drivers/media/platform/exynos/fimc-is2/`:
`module_framework/modules/fimc-is-device-module-2l4.c` mode 5 specifies
2016x1512@30, four lanes at 1352 Mbps, CSI_MODE_VC_ONLY, PD_MOD3;
VC0 RAW10 2016x1512 and VC1 RAW10 2016x378. VC1 output is
HW_FORMAT_UNKNOWN/VC_NOTHING/0x0. This distinction does not by itself prove
that the incoming VC1 packets can be discarded. `sensor/csi2/fimc-is-hw-csi-v5_2.c`
`csi_hw_s_config()` selects dual pixels for VC0 and quad pixels for VC1 with
PD_MOD3. Native optional CH1 config already uses quad pixels/RAW10/map1 and
height/4; simply enabling it again is not a new correction.
Stock modes 12 and 13 declare PD_NONE but change resolution/frame rate/lane speed;
they are not evidence of a safe PDAF-disable bit for mode5.

Native IRQ audit: receiver acknowledges SRC0/SRC1 before accounting, fails after
256 errors, masks receiver and DMA interrupts, and calls vb2_queue_error.
DMA acknowledges only when DMA_IRQ_MASK matches and fails after 16 errors.
The prior watchdog proves these bounds are insufficient evidence of safe IRQ
quiescence. Pending: audit shared DMA status ownership, masked-pending behavior,
concurrent receiver/DMA handlers, and acknowledgement readback against stock.
No new channel configuration is qualified for deployment.

No modules built/deployed, no register writes, no capture, no reboot or flash in
this audit. Zero physical DQBUF remains the exact acceptance blocker. Next work:
resolve provider-owned clock lifecycle and IRQ quiescence, then complete stock
routing/DMA comparison before selecting a minimal correction and ABI build.
Optical participation and all physical acceptance checks remain pending.
Mission 06 not started.
