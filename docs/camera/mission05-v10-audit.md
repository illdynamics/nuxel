# Mission 05 v10: source corrections and guarded qualification

Status: preparation, **no physical DQBUF**. This supersedes the interpretation of
`src1=0x200` in the earlier clock report. Historical measurements remain intact.

## The error was decoded from the wrong register

In the exact #13 tree, `sensor/csi2/fimc-is-hw-csi-v5_2.h` defines
`ERR_LOST_FE[3:0]` in **SRC0[11:8]**, while **SRC1[11:8]** is
`HRESOL_MISMATCH[3:0]`. Thus SRC1=0x200 is **horizontal resolution mismatch on
receiver channel 1**, not lost frame end. The matching `.c` decoder confirms it.
It does not prove a missing VC1 DMA consumer.

The watchdog after the previous `pdaf_vc1=1` run remains a prohibited baseline.
The retained pstore's cumulative IRQ count of 518 does not establish that an IRQ
storm caused that panic. No repeat of that configuration was performed here.

## Exact mode5 contract

Source: `sensor/module_framework/modules/fimc-is-device-module-2l4.c`, entry 5,
and `fimc-is-device-csi_v4.c:1584` in `/root/usbc-kernel-candidate/drivers/media/platform/exynos/fimc-is2`.
Mode5 is 2016x1512 at 30 fps, four lanes at 1352 Mbps, `CSI_MODE_VC_ONLY=2`,
`PD_MOD3`. Receiver pixel modes come from `csi_hw_s_config()`.

| Receiver | Map | Incoming type | Size | Pixel mode | Config word |
|---|---:|---|---|---|---|
| CH0 | 0 | RAW10 (0x2b) | 2016x1512 | dual | 0x10ac |
| CH1 | 1 | RAW10 (0x2b) | 2016x378 | quad | 0x20ad |
| CH2 | 2 | UNKNOWN (0x3f) | 0x0 | dual | 0x10fe |
| CH3 | 3 | UNKNOWN (0x3f) | 0x0 | dual | 0x10ff |

Stock programs **all four receiver inputs** in VC_ONLY mode. Previously native
CH2/3 retained reset mappings to VC0 and reset dimensions. v10 uses the full
table and restricts STREAMON to this exact rear-main mode and lane contract.
The old `pdaf_vc1` toggle is removed. No sensor setfile, regulator or lane-rate
change is made.

Stock mode5 VC1 **output** is UNKNOWN / VC_NOTHING / 0x0. Its internal DMA setup
and buffer paths explicitly skip VC_NOTHING/VC_PRIVATE outputs
(`fimc-is-device-csi_v4.c:106,233,369`). This supports configuring reception
without allocating a VC1 capture DMA buffer. It does **not** justify leaving the
receiver unconfigured or claiming hardware filtering has been proven. PD_NONE
modes 12/13 change dimensions/frame rate and are not a mode5 PDAF-disable bit.

VC0 keeps the previously qualified SC_CON2 route 0, RAW10 OTF input and 16-bit
container format (BA10), two bytes per pixel. The 0x280 SRAM split and TOP DMA
clock 385 remain. The hazardous 0x480 split is not retried.

## IRQ and DMA ownership changes

Stock receiver acknowledgement writes SRC0/SRC1 back before decoding. Stock
`csi_hw_g_dma_irq_src_vc()` first selects the physical VC's status plus common
error/abort bits; native had acknowledged the entire shared bank and enabled
overlap errors for all four VCs.

v10 acknowledges VC0 start/end/line/overlap/drop plus common error/abort status,
flushes posted W1C writes by readback, and enables only its own event/error bits.
The two exclusive IRQs share `qlock` for frame/error state and buffer ownership.
On a fatal event, both controller IRQs are disabled with `disable_irq_nosync`,
device masks are cleared with readback, and DMA/receiver enables are cleared.
STREAMOFF synchronizes both IRQs without adding a second disable depth. No
register reads or repeated snapshots occur in subsequent fatal-state handlers.
Receiver errors stop at 16; a DMA error or ambiguous completion stops immediately.
There is no printk loop in hard IRQ context.

The v8/v9 lazy scratch change avoided a fourth CMA allocation, but with all slots
initially filled it left `scratch_dma=0`. The first completion with no queued
replacement could then arm zero. v10 uses **two slots plus one queued replacement**
within the same three-buffer allocation budget. If no replacement is available,
the slot remains driver-owned and that frame is dropped. It cannot be returned
to userspace while still armed. A completion requires a preceding frame-start
event, valid slot and nonzero timestamp. The diagnostic now requires three
buffers. Hardware DMA ordering and successful-stream teardown still require
physical verification; software simulation does not establish either.

## Clock lifecycle: safe refusal, not a completed clock fix

The earlier `cmu_set.ko` bypassed runtime PM, provider and firmware coordination,
restoration and partial-failure cleanup. It is not installed for startup.
All ISPPRE register access remains behind runtime PM and the existing domain
hold. v10 checks all five CCF rates against the measured requirement of 400 MHz
before DMA/PHY/sensor streaming. It unwinds clock references and restores the
prior bus rate on failure. The arbitrary writable bus-rate parameter is removed.

A bounded standalone qualification module tried the stock rev26
`rear_capture_int_cam` / `rear_preview_full_int_cam` QoS level **660000** through
`PM_QOS_INTCAM_THROUGHPUT`. This is an ACPM level, not a 660 MHz ISPPRE request.
The aggregate became 660000, but the existing CCF resume path still reported
bus/csis/dma/top_dma/mmu = **26000000**. The helper returned -ERANGE, released
runtime PM, and removed its QoS request; INTCAM returned to 630000. No sensor
stream or direct CMU write occurred. Its module SHA256 is
`9d80e830f803e1e43ca8bfc5c99f4d06d3fb8db1013d48d9fba9f9ea00343543`.

Correction to the earlier API audit: `ra_set_rate` **is exported** in #13
(`Module.symvers`, CRC 0x3413248f), although `cal_clk_setrate` and
`cal_dfs_set_rate` are not. An exported low-level setter alone does not solve
ownership: CCF calls CAL under the private `composite.c` provider spinlock;
devfreq calls CAL/ACPM under its own mutex, with firmware managing DVFS. A private
camera lock or direct call to `ra_set_rate` does not serialize those writers.
No such bypass is used.

Remaining clock work: establish a provider/firmware-owned ISPPRE divider request
and restoration path that survives domain/reboot transitions. The single
successful manual register correction is insufficient evidence of this lifecycle.
If that needs a kernel change, build and qualify a concrete artifact before
requesting artifact-specific approval for any boot-partition write.

## Build and software checks

Built natively in `/root/cam-m05-astra-v10` with #13's existing build tree:

```
make -C /root/usbc-kernel-candidate M=/root/cam-m05-astra-v10 \
  CC=gcc LD=ld OBJDUMP=objdump NM=nm AR=ar STRIP=strip modules
```

CSIS v10 SHA256: `17518c9724b2d575f7fe740af15c7276bac8d6add2af0ca46e33c7f29afa667a`.
Source SHA256: `fe9bccffdcab51457dd57f7892738188d6172bc286044834186cdc660bf08464`.
All **122 versioned symbols** match the exact build tree's Module.symvers;
no unresolved symbols. Vermagic matches `4.14.253-g73727632c863-dirty SMP preempt
mod_unload modversions aarch64`. Build has only the pre-existing clamp-type
warnings. Sensor, overlay, hold module and kernel artifacts are unchanged.

`test-camera-csis-irq.py` compiles the driver's actual callbacks into a bounded
register/CCF model. It exercises repeated receiver errors, foreign VC status,
abort/drop/unknown IRQs, starvation, buffer ownership, missing/duplicate SOF,
invalid slots, timestamps, all four mode5 config words and clock failure unwind.
PASS. The first-light/runtime/handoff tests pass 16 cases on macOS, with their
Linux UAPI case separately PASS on the handset (17 total). These are software
checks, not camera first light.

## Source fingerprints

Files below were read from the exact running kernel's build tree. Paths under
`drivers/media/platform/exynos/fimc-is2/`:

| File | SHA256 |
|---|---|
| sensor/csi2/fimc-is-hw-csi-v5_2.h | 5058ac1e40fc5a4da79512e5fda3c184d9ffc54562e4a3f4de1fc4b1da618b35 |
| sensor/csi2/fimc-is-hw-csi-v5_2.c | b25f8948ebe32941379082cf2fd0857c193186744469c5f4bc9cb66c03013b59 |
| fimc-is-device-csi_v4.c | bf2231ef4a7063de91183bf7882724a555bc162e05989ef3267c75bcc9cae0f9 |
| sensor/module_framework/modules/fimc-is-device-module-2l4.c | 8e8674240c2201a11bf9cfaf3e08a70b6cf79ac4d0d520a5d215637d96c7b963 |

Other kernel paths:

| File | SHA256 |
|---|---|
| drivers/clk/samsung/composite.c | 47a822159ada207d68b8bf8d00c8ece8e52e52b007d234c59e26589514861c9f |
| drivers/soc/samsung/cal-if/ra.c | 87e860500b5cee5afefcae28e008864c4262f9e888a2e9e12ae3a30ec946b818 |
| drivers/devfreq/exynos/exynos-devfreq.c | ff6745c836d28cc9306d258efae8a1d83d64ae3b504444236521811ac85d27a4 |
| Module.symvers | 8ac5bd5cb78759cc4b92592d2719672f826ad3e3dfba5b234a0fb3e4490f472c |
