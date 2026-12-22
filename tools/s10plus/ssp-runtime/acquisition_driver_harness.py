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

# Real object-graph constructors recovered from the matched DTK9 gpsd
# (.gnu_debugdata demangled symbols):
#   GlMeSrdTransactionManager(GlMeSrdTransportCallbackIf&, GlMeSrdAsicConfigIfc const&, GlEventPump*)
#       -- builds the real GlMeSrdTransactionBuilder (+0x20), GlMeSrdPacketManager (+0x48),
#          EswRpcEnc (+0x3ba0) and GllRpcDec (+0x3c40) with relocated vtables.
#   GlMeSrdReceiverParametersProgrammer(GlMeReceiverParametersIfc&, GlMeSrdAsicConfigIfc const&, bool)
#       -- stores receiver-params ifc at +8, asic config ifc at +0x10, bool at +0x65.
FN_TXN_MANAGER_CTOR = 0x494A98
FN_RP_PROGRAMMER_CTOR = 0x5497D4

# GlMeSrdAsicConfig::[+8] "asic family" enum, set *only* by SetRfType's switch.
# Session XX verified by direct execution of SetRfType over the GL_RF_TYPE
# enum table that the gps.xml value GL_RF_4755_BRCM_EXT_LNA = 0x23 hits the
# "not supported" log branch (0x4a6be0) and leaves the family at 0; the
# Pike (BCM47752) family is selected by 0x22 (GL_RF_4755_BRCM) or 0x24
# (GL_RF_4755_BRCM_1P3V).  IsPikeAsicType()==1 then populates the full
# per-chip parameter set, including GetMaxNumSats=70 / GetMaxNumCarriers=3.
ASIC_FAMILY_SARDINE = 1
ASIC_FAMILY_CARP = 2
ASIC_FAMILY_PIKE = 3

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

ACCESSORS_INV = {v: k for k, v in ACCESSORS.items()}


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
        self._add_complete_hook = self.uc.hook_add(UC_HOOK_CODE, hook)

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
        if not os.path.exists(p):
            alt = os.path.expanduser("~/nuxel-gnss-artifacts-DTK9/gps.xml")
            if os.path.exists(alt):
                p = alt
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
                                         UC_ARM64_REG_X2, UC_ARM64_REG_X3,
                                         UC_ARM64_REG_X4, UC_ARM64_REG_PC,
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
        #
        # Two different consumers:
        #   iface->vtable[+0x48]()  is called with x0=iface and must RETURN a
        #       pointer to the GlMeSrdTransactionBuilderIfc-style object.
        #   builder->vtable[+0x10]() is called from the reliable-transaction
        #       ctor (0x495418) as a void 'init/reset' step.
        # The ARM64 stub must encode `movz x0, #lo ; movk x0, #hi, lsl #16`.
        # NOTE: movk uses bits 5..20 for the imm16 (not bits 0..15); the
        # Session XIX encoding put hi in bits 0..15 of movk, so x0 came back
        # as 0x140 instead of 0x300042800 and the next br jumped into data.
        stub_ret = self.STUBPAGE + 0x100
        # Encode the full 64-bit builder address (movz + 3 movk).  ARM64:
        #   movz x0, #imm16          = 0xD2800000 | imm16<<5 | Rd
        #   movk x0, #imm16, lsl hw  = 0xF2800000 | hw<<21 | imm16<<5 | Rd
        # (0xF2A00000 is movk for 32-bit w0; x0 needs sf=1 => 0xF2800000.)
        movz = 0xD2800000 | ((builder & 0xFFFF) << 5)
        m1 = 0xF2800000 | (1 << 21) | (((builder >> 16) & 0xFFFF) << 5)
        m2 = 0xF2800000 | (2 << 21) | (((builder >> 32) & 0xFFFF) << 5)
        m3 = 0xF2800000 | (3 << 21) | (((builder >> 48) & 0xFFFF) << 5)
        uc.mem_write(stub_ret,
                     struct.pack("<I", movz) + struct.pack("<I", m1)
                     + struct.pack("<I", m2) + struct.pack("<I", m3)
                     + struct.pack("<I", 0xD65F03C0))  # ret
        self._put64(iface_vt + 0x48, stub_ret)
        stub_zero = self.STUBPAGE + 0x140
        uc.mem_write(stub_zero, struct.pack("<I", 0x2A1F03E0)
                     + struct.pack("<I", 0xD65F03C0))
        self._put64(builder_vt + 40, stub_zero)
        # builder vtable+0x10: called by the reliable-transaction ctor
        # (0x495418 br x2).  Real builder's slot does a virtual init; model as
        # a no-op ret for the bounded walk (documented, not a value).
        self._put64(builder_vt + 0x10, stub_zero)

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



    # -- Session XX: real transaction-manager / programmer object graph ------
    # The Session XIX `run_receiver_parameters()` used a hand-built fake
    # "iface" whose vtable was a stub.  Two encoding bugs in that stub made it
    # crash before the walk began (X3/X4 not imported; `movk` encoded with the
    # wrong opcode, so the builder pointer was truncated to 0x140), and even
    # after fixing those the builder had empty vtable slots.  The real product
    # constructs a GlMeSrdTransactionManager whose ctor builds the
    # GlMeSrdTransactionBuilder / GlMeSrdPacketManager / EswRpcEnc / GllRpcDec
    # objects with the relocated vtables.  `run_real_object_graph()` does that
    # and drives the real 0x54ade8 walk with the real programmer object.

    def _call_fn(self, fn, x0, x1=0, x2=0, x3=0, x4=0, count=4000000):
        """Run `fn` at fresh SP with the given args; return (err, returned)."""
        from unicorn import UC_HOOK_CODE
        from unicorn.arm64_const import (
            UC_ARM64_REG_SP, UC_ARM64_REG_LR, UC_ARM64_REG_X0,
            UC_ARM64_REG_X1, UC_ARM64_REG_X2, UC_ARM64_REG_X3,
            UC_ARM64_REG_X4, UC_ARM64_REG_PC,
        )
        uc = self.uc
        uc.reg_write(UC_ARM64_REG_SP, self.STACK + self.STACKSZ - 0x8000)
        stop = self.STUBPAGE + 0x40
        uc.mem_write(stop, b"\x00" * 16)
        uc.reg_write(UC_ARM64_REG_LR, stop)
        for reg, val in ((UC_ARM64_REG_X0, x0), (UC_ARM64_REG_X1, x1),
                         (UC_ARM64_REG_X2, x2), (UC_ARM64_REG_X3, x3),
                         (UC_ARM64_REG_X4, x4)):
            uc.reg_write(reg, val)
        self._returned = False

        def ret_hook(uc_, addr, sz, user):
            if stop <= addr < stop + 16:
                self._returned = True
                uc_.emu_stop()
        hd = uc.hook_add(UC_HOOK_CODE, ret_hook)
        err = None
        try:
            uc.emu_start(fn, 0, count=count)
        except Exception as exc:  # noqa: BLE001 - reported, never hidden
            err = "%r at %#x" % (exc, uc.reg_read(UC_ARM64_REG_PC))
        finally:
            uc.hook_del(hd)
        if err is None and not self._returned:
            err = "instruction budget exhausted at %#x" % uc.reg_read(UC_ARM64_REG_PC)
        return err

    def probe_rf_type_switch(self):
        """Drive SetRfType over the GL_RF_TYPE enum and record the family.

        Returns {enum: (asic_family_at_+8, max_sats, max_carriers)}.  This is
        the Session XX evidence that 0x23 (GL_RF_4755_BRCM_EXT_LNA, the real
        beyond2lte gps.xml value) is *not* handled by SetRfType's switch while
        0x22/0x24 (the 4755 Pike family) are.
        """
        from unicorn.arm64_const import UC_ARM64_REG_X0
        out = {}
        for rft in range(0x12, 0x12 + 0x13):
            obj = self.construct_asic_config(self.asic_version)
            self._run_fn(FN_SET_HW_ASIC_VERSION, obj, self.asic_version,
                         count=2000000)
            self.set_rf_type(obj, rft)
            fam = struct.unpack("<I", self.uc.mem_read(obj + 8, 4))[0]
            self._run_fn(ACCESSORS_INV["GetMaxNumSats"], obj, 0, count=400000)
            sats = self.uc.reg_read(UC_ARM64_REG_X0)
            self._run_fn(ACCESSORS_INV["GetMaxNumCarriers"], obj, 0,
                         count=400000)
            carr = self.uc.reg_read(UC_ARM64_REG_X0)
            out[rft] = (fam, sats, carr)
        return out

    def construct_real_transaction_manager(self, cfg, heap_off=0x50000):
        """Construct the real GlMeSrdTransactionManager over `cfg`."""
        HEAP = self.HEAP
        mgr = HEAP + heap_off
        cb_obj = mgr + 0x6000
        pump_obj = mgr + 0x7000
        self.uc.mem_write(mgr, b"\x00" * 0x5000)
        self.uc.mem_write(cb_obj, b"\x00" * 0x1000)
        self.uc.mem_write(pump_obj, b"\x00" * 0x1000)
        err = self._call_fn(FN_TXN_MANAGER_CTOR, mgr, cb_obj, cfg, pump_obj,
                            count=4000000)
        return mgr, err

    def construct_real_programmer(self, cfg, recv_params, heap_off=0x58000):
        """Construct the real GlMeSrdReceiverParametersProgrammer over `cfg`.

        `recv_params` is a GlMeReceiverParametersIfc* (see the Session XX
        boundary: constructing it needs the receiver-parameters object graph
        that ProgramCommonParameters calls at vtable+0x78).  Pass a zeroed
        object to record that exact boundary without fabricating values.
        """
        HEAP = self.HEAP
        prog = HEAP + heap_off
        recv = HEAP + heap_off + 0x1000
        self.uc.mem_write(prog, b"\x00" * 0x200)
        if recv_params is None:
            self.uc.mem_write(recv, b"\x00" * 0x2000)
        else:
            recv = recv_params
        err = self._call_fn(FN_RP_PROGRAMMER_CTOR, prog, recv, cfg, 1,
                            count=4000000)
        return prog, recv, err

    def construct_receiver_adapter(self, cfg, heap_off=0x80000):
        """Execute rRxIfc and its integrity checks against the real config.

        Only the outer interface header is supplied: relocated vtable, null
        lazy adapter, and config reference. rRxIfc (0x475924) writes the entire
        inline adapter and points it at the relocated chip-specific tables.
        This is a bounded function slice, not a full production initialization.
        No parameter fields or accessor return values are substituted.
        """
        recv = self.HEAP + heap_off
        self.uc.mem_write(recv, b"\x00" * 0x100)
        self._put64(recv, 0x79DFB0)
        self._put64(recv + 0x10, cfg)
        err = self._call_fn(0x475924, recv)
        return recv, err

    def run_receiver_parameters_real(self, chip_type="pike",
                                     count=80000000, receiver_adapter=False):
        """Drive the real 0x54ade8 walk with the real object graph.

        Returns (adds, completed, err, chip_type_value).  `chip_type` selects
        the SetRfType branch used to populate the config:
          'pike'       -> GL_RF_4755_BRCM (0x22), asic family 3 (BCM47752)
          'ext_lna'    -> GL_RF_4755_BRCM_EXT_LNA (0x23), the gps.xml literal,
                          which SetRfType does NOT handle (family stays 0)
          'production' -> the real beyond2lte path: gps.xml 0x23 normalized to
                          0x22 by the vendor's own GlDbgCodec /
                          GlPeAsicCfgData::Deserialize behaviour (see
                          asic_config_tables.normalize_rf_type_for_config).
                          Drives SetRfType(0x22) -> Pike family 3.
        No value is fabricated: Add() calls are captured from the real
        GlMeSrdTransaction::Add (0x49541c).
        """
        from asic_config_tables import normalize_rf_type_for_config
        if chip_type == "pike":
            rf_enum = 0x22
        elif chip_type == "ext_lna":
            rf_enum = 0x23
        elif chip_type == "production":
            rf_enum = normalize_rf_type_for_config(0x23)
        else:
            raise ValueError("unknown chip_type %r" % (chip_type,))
        cfg = self.construct_asic_config(self.asic_version)
        self._run_fn(FN_SET_HW_ASIC_VERSION, cfg, self.asic_version,
                     count=2000000)
        self.set_rf_type(cfg, rf_enum)
        self.set_config_parameters(cfg, self._load_gps_xml())
        family = struct.unpack("<I", self.uc.mem_read(cfg + 8, 4))[0]
        mgr, err = self.construct_real_transaction_manager(cfg)
        if err:
            return [], False, "manager ctor: %s" % err, family
        recv = None
        if receiver_adapter:
            recv, err = self.construct_receiver_adapter(cfg)
            if err:
                return [], False, "receiver adapter: %s" % err, family
        prog, recv, err = self.construct_real_programmer(cfg, recv)
        if err:
            return [], False, "programmer ctor: %s" % err, family
        self.add_calls = []
        self.completed = False
        err = self._call_fn(FN_PROGRAM_RECEIVER_PARAMETERS, prog, mgr, cfg,
                            0, 0, count=count)
        return list(self.add_calls), self.completed, err, family

    def run_receiver_parameters_real_with_bitstream(self, chip_type="pike",
                                                    count=80000000,
                                                    receiver_adapter=False):
        """As run_receiver_parameters_real, but also returns the flushed
        PacketManager inner-packet bitstream (5-tuple: adds, completed, err,
        family, bitstream_bytes)."""
        from asic_config_tables import normalize_rf_type_for_config
        if chip_type == "pike":
            rf_enum = 0x22
        elif chip_type == "ext_lna":
            rf_enum = 0x23
        elif chip_type == "production":
            rf_enum = normalize_rf_type_for_config(0x23)
        else:
            raise ValueError("unknown chip_type %r" % (chip_type,))
        cfg = self.construct_asic_config(self.asic_version)
        self._run_fn(FN_SET_HW_ASIC_VERSION, cfg, self.asic_version,
                     count=2000000)
        self.set_rf_type(cfg, rf_enum)
        self.set_config_parameters(cfg, self._load_gps_xml())
        family = struct.unpack("<I", self.uc.mem_read(cfg + 8, 4))[0]
        mgr, err = self.construct_real_transaction_manager(cfg)
        if err:
            return [], False, "manager ctor: %s" % err, family, b""
        recv = None
        if receiver_adapter:
            recv, err = self.construct_receiver_adapter(cfg)
            if err:
                return [], False, "receiver adapter: %s" % err, family, b""
        prog, recv, err = self.construct_real_programmer(cfg, recv)
        if err:
            return [], False, "programmer ctor: %s" % err, family, b""
        self.add_calls = []
        self.completed = False
        err = self._call_fn(FN_PROGRAM_RECEIVER_PARAMETERS, prog, mgr, cfg,
                            0, 0, count=count)
        bitstream = self.capture_packet_manager_output(mgr)
        return list(self.add_calls), self.completed, err, family, bitstream

    def capture_packet_manager_output(self, mgr: int) -> bytes:
        """Read the PacketManager's flushed inner-packet buffer after the walk.

        The transaction manager builds the GlMeSrdPacketManager at +0x48; its
        output buffer starts at +0x10aa and the current write end is tracked at
        +0x1690 (a pointer). SendTransaction (0x496c64) uses x20 = this+0x10aa
        and the end = [this+0x1690]. Returns the flushed 0xe0-framed inner
        packet bytes produced by the real machine code (may be empty if the
        walk did not complete a transaction).
        """
        # The transaction manager embeds the builder at mgr+0x20 (vtable
        # 0x79e530); the builder's +8 is the PacketManager (verified: the ctor
        # writes the PacketManager pointer into mgr+0x28 == mgr+0x48).
        builder = mgr + 0x20
        pm = struct.unpack("<Q", self.uc.mem_read(builder + 8, 8))[0]
        if not pm:
            return b""
        start = pm + 0x10aa
        # The written-end pointer lives at +0x1690 (x19+5776); if null, fall
        # back to a bounded read of the buffer.
        endp = struct.unpack("<Q", self.uc.mem_read(pm + 0x1690, 8))[0]
        if endp and endp >= start:
            n = endp - start
        else:
            n = 0
        if n <= 0 or n > 0x1000:
            return b""
        return bytes(self.uc.mem_read(start, n))

    def run_receiver_parameters_capture_transport(self, chip_type="production",
                                                   count=80000000,
                                                   receiver_adapter=True):
        """Drive the walk capturing the FINAL transport send (buffer, length).

        Unlike run_receiver_parameters_real, this does NOT short-circuit
        GlMeSrdTransaction::Complete: Complete runs for real and flushes the
        bit-packed body through SendTransaction (0x496c64) to the transport
        send (vtable +24 on [pm+152]). The transport send is stubbed to capture
        (buffer_ptr, length) without emitting hardware bytes.

        Returns (adds, completed, err, family, send_captures) where
        send_captures is a list of (buffer_ptr, length, bytes) tuples.
        """
        from unicorn import UC_HOOK_CODE
        from unicorn.arm64_const import (UC_ARM64_REG_X0, UC_ARM64_REG_X1,
                                         UC_ARM64_REG_X2, UC_ARM64_REG_X3,
                                         UC_ARM64_REG_X4, UC_ARM64_REG_X30,
                                         UC_ARM64_REG_PC)
        from asic_config_tables import normalize_rf_type_for_config
        if chip_type == "pike":
            rf_enum = 0x22
        elif chip_type == "ext_lna":
            rf_enum = 0x23
        elif chip_type == "production":
            rf_enum = normalize_rf_type_for_config(0x23)
        else:
            raise ValueError("unknown chip_type %r" % (chip_type,))
        cfg = self.construct_asic_config(self.asic_version)
        self._run_fn(FN_SET_HW_ASIC_VERSION, cfg, self.asic_version,
                     count=2000000)
        self.set_rf_type(cfg, rf_enum)
        self.set_config_parameters(cfg, self._load_gps_xml())
        family = struct.unpack("<I", self.uc.mem_read(cfg + 8, 4))[0]
        mgr, err = self.construct_real_transaction_manager(cfg)
        if err:
            return [], False, "manager ctor: %s" % err, family, []
        recv = None
        if receiver_adapter:
            recv, err = self.construct_receiver_adapter(cfg)
            if err:
                return [], False, "receiver adapter: %s" % err, family, []
        prog, recv, err = self.construct_real_programmer(cfg, recv)
        if err:
            return [], False, "programmer ctor: %s" % err, family, []
        self.add_calls = []
        self.completed = False
        sends = []
        self.last_capture_append_calls = []

        # Remove the short-circuit Add/Complete hook so the real bit-packer
        # executes; install a non-short-circuiting Add-capture + transport
        # send capture hook instead.
        self.uc.hook_del(self._add_complete_hook)

        def capture_hook(uc_, addr, sz, user):
            # The generic harness leaves the process-wide debug logger at
            # 0x7aa7b0 null, so the real PacketManager's constructor-time
            # timestamp helper (2fcd6c: ldr x0,[0x7aa7b0]; ldr x8,[x0,#0x30])
            # would call address 0 and obscure the transaction output.  The
            # logger is a non-protocol dependency; skip that helper exactly as
            # the existing harness skips 2fd008/2fd15c.
            if addr == 0x2FCD6C:
                from unicorn.arm64_const import UC_ARM64_REG_X30, UC_ARM64_REG_PC
                uc_.reg_write(UC_ARM64_REG_PC, uc_.reg_read(UC_ARM64_REG_X30))
                return
            if addr == ADDR_ADD:
                m = uc_.reg_read(UC_ARM64_REG_X1) & 0xFFFFFFFF
                sp_ = uc_.reg_read(UC_ARM64_REG_X2) & 0xFFFFFFFF
                pp = uc_.reg_read(UC_ARM64_REG_X3)
                pl = uc_.reg_read(UC_ARM64_REG_X4) & 0xFFFFFFFF
                p = bytes(uc_.mem_read(pp, pl)) if pl and pp else b""
                self.add_calls.append((m, sp_, p, pl))
                return  # do NOT short-circuit; let Add execute
            if addr == ADDR_COMPLETE:
                self.completed = True
                return  # do NOT short-circuit; let Complete flush
            if addr == 0x496a98:
                n_ = uc_.reg_read(UC_ARM64_REG_X2) & 0xFFFFFFFF
                p_ = uc_.reg_read(UC_ARM64_REG_X1)
                pm_ = uc_.reg_read(UC_ARM64_REG_X0)
                cursor_ = struct.unpack(
                    "<Q", uc_.mem_read(pm_ + 0x1690, 8))[0]
                before_ = bytes(uc_.mem_read(pm_ + 0x10aa, 12))
                self.last_capture_append_calls.append(
                    (len(self.last_capture_append_calls), n_,
                     bytes(uc_.mem_read(p_, n_)),
                     cursor_, before_))
                return
            if addr == 0x496e00:  # the `blr x8` transport-send (buffer/len set)
                from unicorn.arm64_const import UC_ARM64_REG_PC as _PC
                x1 = uc_.reg_read(UC_ARM64_REG_X1)
                x2 = uc_.reg_read(UC_ARM64_REG_X2) & 0xFFFFFFFF
                sends.append((x1, x2, bytes(uc_.mem_read(x1, x2))))
                # Skip the blr entirely: continue at the next instruction
                # (0x496e04), NOT the stale LR (which is SendTransaction's
                # own return address).
                uc_.reg_write(_PC, 0x496e04)
                return
        hd = self.uc.hook_add(UC_HOOK_CODE, capture_hook)
        try:
            err = self._call_fn(FN_PROGRAM_RECEIVER_PARAMETERS, prog, mgr, cfg,
                                0, 0, count=count)
        finally:
            self.uc.hook_del(hd)
            # Re-install the short-circuit hook for subsequent runs.
            self._install_add_hook()
        return list(self.add_calls), self.completed, err, family, sends


if __name__ == "__main__":
    import json
    import os
    import sys
    path = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser(
        "~/nuxel-gnss-artifacts-DTK9/gpsd")
    h = AcquisitionDriverHarness(path)
    acc = h.capture_config_accessors()
    print(json.dumps({"%s" % k: hex(v) for k, v in acc.items()}, indent=2))
