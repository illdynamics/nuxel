#!/usr/bin/env python3
"""Connect the real relocated GlMeSrdAsicConfig to the serializer boundary.

Session XIX Gate A.  Two layers are recovered here, both hardware-denied:

1. ``capture_config_accessors()`` drives the *real* beyond2lte config object
   (ctor 0x4a6538 + SetHwAsicVersion 0x4a7210 + SetRfType 0x4a6a38 with the
   gps.xml enum 0x23 + SetConfigParameters 0x4a8c68) and records every relevant
   accessor return value that the Program* serializers consume.  This proves
   which config fields are populated by the offline construction and which
   remain firmware-capability-gated.

2. ``run_receiver_parameters()`` attempts the full 0x54ade8 programmer walk
   with the real config object as the x2 argument.  The driver's *interface*
   (x1) is a synthetic object because the real one lives in the GlReqSm /
   GlMeSrdCtrlSm graph, but the config values it consumes are real.  The walk
   is bounded and reports the first missing dependent dispatch rather than
   fabricating a result.

Offline, hardware-denied: nothing is transmitted.  No config value is invented;
   accessors that return unpopulated defaults are reported as such.
"""
from __future__ import annotations

import struct

from asic_config_harness import AsicConfigHarness, ASIC_CONFIG_SIZE
from asic_config_harness import FN_SET_HW_ASIC_VERSION

ADDR_ADD = 0x49541C
ADDR_COMPLETE = 0x495674
FN_PROGRAM_RECEIVER_PARAMETERS = 0x54ADE8

# Accessors the Program* serializers consume, with their recovered addresses
# (demangled from gpsd .gnu_debugdata, see extend_gnss_symbols.py).
ACCESSORS = {
    0x4A6D98: "GetRfType",
    0x4A71D0: "GetHwAsicVersion",
    0x40F07C: "GetImageAsicVersion",
    0x4A88D0: "GetClockFrequencyHz",
    0x4AD470: "GetSampleClockHz",
    0x4AD95C: "GetMaxNumSats",
    0x4ADA4C: "GetMaxNumCarriers",
    0x4AD458: "GetMaxNumParallelAcqs",
    0x4AD460: "GetMaxNumParallelTrks",
    0x4AD468: "GetMaxNumParallelSnfs",
    0x4AD450: "GetNumMemoryBins",
    0x4AD448: "IsMiniMe",
    0x4AD268: "GetMILengthsMs",
    0x4AD0AC: "IsConstellationSupported_teGNSS",
    0x4AD22C: "GetCarrierSupported",
    0x4AD7F4: "IsMultiCarrSatSupported",
}


class AcquisitionDriverHarness(AsicConfigHarness):
    """Real-config serializer-boundary harness (relocated image)."""

    def __init__(self, gpsd_path: str, asic_version: int = 0x004775B0):
        super().__init__(gpsd_path)
        self.asic_version = asic_version
        self.add_calls = []
        self.completed = False
        self._install_add_hook()

    def _install_add_hook(self):
        from unicorn import UC_HOOK_CODE
        from unicorn.arm64_const import (UC_ARM64_REG_X0, UC_ARM64_REG_X1,
                                         UC_ARM64_REG_X2, UC_ARM64_REG_X3,
                                         UC_ARM64_REG_X4, UC_ARM64_REG_X30,
                                         UC_ARM64_REG_PC)

        def hook(uc, addr, size, user):
            if addr == ADDR_ADD:
                m = uc.reg_read(UC_ARM64_REG_X1) & 0xFFFFFFFF
                s = uc.reg_read(UC_ARM64_REG_X2) & 0xFFFFFFFF
                pp = uc.reg_read(UC_ARM64_REG_X3)
                pl = uc.reg_read(UC_ARM64_REG_X4) & 0xFFFFFFFF
                p = bytes(uc.mem_read(pp, pl)) if pl and pp else b""
                self.add_calls.append((m, s, p, pl))
                uc.reg_write(UC_ARM64_REG_PC, uc.reg_read(UC_ARM64_REG_X30))
                return
            if addr == ADDR_COMPLETE:
                self.completed = True
                uc.reg_write(UC_ARM64_REG_PC, uc.reg_read(UC_ARM64_REG_X30))
                return
        self.uc.hook_add(UC_HOOK_CODE, hook)

    def construct_real_config(self) -> int:
        """Build the real beyond2lte config object (ctr + identity + gps.xml)."""
        obj = self.construct_asic_config(self.asic_version)
        self._run_fn(FN_SET_HW_ASIC_VERSION, obj, self.asic_version,
                     count=2000000)
        self.set_rf_type(obj, 0x23)  # GL_RF_4755_BRCM_EXT_LNA
        return obj

    def capture_config_accessors(self) -> dict:
        """Return each accessor's real return value for the driven config."""
        from unicorn.arm64_const import UC_ARM64_REG_X0
        obj = self.construct_real_config()
        self.set_config_parameters(obj, self._load_gps_xml())
        out = {}
        for fn, name in ACCESSORS.items():
            self._run_fn(fn, obj, 0, count=400000)
            out[name] = self.uc.reg_read(UC_ARM64_REG_X0)
        return out

    @staticmethod
    def _load_gps_xml() -> bytes:
        import os
        p = os.path.expanduser(
            os.environ.get("GPS_XML", "/tmp/gps.xml"))
        with open(p, "rb") as f:
            return f.read()

    def run_receiver_parameters(self, count=4000000):
        """Bound the 0x54ade8 walk and return (adds, completed, stopped, err).

        The x1 interface is synthetic (real one is in GlReqSm).  The x2 config
        is real.  Returns without fabricating; records the first unhandled
        dispatch boundary if the walk cannot complete under the bounded slice.
        """
        from unicorn.arm64_const import (UC_ARM64_REG_SP, UC_ARM64_REG_LR,
                                         UC_ARM64_REG_X0, UC_ARM64_REG_X1,
                                         UC_ARM64_REG_X2, UC_ARM64_REG_PC,
                                         UC_ARM64_REG_X30)
        uc = self.uc
        self.add_calls = []
        self.completed = False
        cfg = self.construct_real_config()

        HEAP = self.HEAP
        drv = HEAP + 0x40000
        iface = HEAP + 0x41000
        iface_vt = HEAP + 0x41800
        txn = HEAP + 0x42000
        builder = HEAP + 0x42800
        builder_vt = HEAP + 0x43000
        for a, n in ((drv, 0x100), (iface, 0x100), (iface_vt, 0x400),
                     (txn, 0x80), (builder, 0x100), (builder_vt, 0x200)):
            uc.mem_write(a, b"\x00" * n)
        self._put64(iface, iface_vt)
        self._put64(txn + 24, builder)
        self._put64(builder, builder_vt)

        # iface vtable+0x48 -> builder; builder vtable+40 -> little-endian 0.
        stub_ret = self.STUBPAGE + 0x100
        hi = (builder >> 16) & 0xFFFF
        lo = builder & 0xFFFF
        uc.mem_write(stub_ret,
                     struct.pack("<I", 0xD2800000 | lo)
                     + struct.pack("<I", 0xF2A00000 | hi)
                     + struct.pack("<I", 0xD65F03C0))
        self._put64(iface_vt + 0x48, stub_ret)
        stub_zero = self.STUBPAGE + 0x140
        uc.mem_write(stub_zero, struct.pack("<I", 0x2A1F03E0)
                     + struct.pack("<I", 0xD65F03C0))
        self._put64(builder_vt + 40, stub_zero)

        stop = self.STUBPAGE + 0x20
        uc.mem_write(stop, b"\x00" * 16)
        uc.reg_write(UC_ARM64_REG_SP, self.STACK + self.STACKSZ - 0x4000)
        uc.reg_write(UC_ARM64_REG_LR, stop)
        uc.reg_write(UC_ARM64_REG_X0, drv)
        uc.reg_write(UC_ARM64_REG_X1, iface)
        uc.reg_write(UC_ARM64_REG_X2, cfg)
        uc.reg_write(UC_ARM64_REG_X3, 0)
        uc.reg_write(UC_ARM64_REG_X4, 0)
        self._returned = False

        def ret_hook(uc, addr, sz, user):
            if stop <= addr < stop + 16:
                self._returned = True
                uc.emu_stop()
        from unicorn import UC_HOOK_CODE
        h = self.uc.hook_add(UC_HOOK_CODE, ret_hook)
        err = None
        try:
            try:
                uc.emu_start(FN_PROGRAM_RECEIVER_PARAMETERS, 0, count=count)
            except Exception as exc:
                err = "%r at %#x" % (exc, uc.reg_read(UC_ARM64_REG_PC))
        finally:
            self.uc.hook_del(h)
        return list(self.add_calls), self.completed, err


if __name__ == "__main__":
    import json
    import os
    import sys
    path = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser(
        "~/nuxel-gnss-artifacts-DTK9/gpsd")
    h = AcquisitionDriverHarness(path)
    acc = h.capture_config_accessors()
    print(json.dumps({"%s" % k: hex(v) for k, v in acc.items()}, indent=2))
