#!/usr/bin/env python3
"""Offline verification of the relocated-vtable GlMeSrdAsicConfig harness.

These tests prove the *root cause* of Session XVII's zero-Add() blocker and its
fix: the earlier reference harness loaded the matched DTK9 gpsd by copying
PT_LOAD segments verbatim, which left every .data.rel.ro vtable slot as an
all-zero relocation placeholder.  With R_AARCH64_RELATIVE relocations applied
(gnss_elf_reloc), the real vtable/function pointers are populated, so the
actual vendor ``GlMeSrdAsicConfig`` construction path executes under Unicorn
without synthetic interface stubs.

Skipped when the owner-local gpsd artifact or unicorn/pyelftools are absent.
Nothing here opens a device or transmits to hardware.
"""
import os
import struct
import unittest

GPSD = os.path.expanduser("~/nuxel-gnss-artifacts-DTK9/gpsd")
GPS_XML = "/tmp/gps.xml"


def _have_all():
    try:
        import unicorn  # noqa: F401
        import elftools  # noqa: F401
    except ImportError:
        return False
    return os.path.exists(GPSD)


@unittest.skipUnless(_have_all(), "vendor gpsd or analysis deps absent")
class RelocatingLoaderTests(unittest.TestCase):
    def test_relocations_are_applied_and_vtable_is_populated(self):
        import gnss_elf_reloc as gr
        mem, phdrs, data = gr.load_image(os.path.expanduser(
            "~/nuxel-gnss-artifacts-DTK9/gpsd"))
        lo = min(p["vaddr"] & ~0xFFF for p in phdrs if p["type"] == 1)
        # The static GlMeSrdAsicConfigIfc vtable (0x7ab888) must no longer be
        # all zeros after relocation.  Its slot 2 is a secondary vtable pointer
        # (0x79eda0), not a leaf function; assert it is a real mapped pointer.
        slot2 = struct.unpack_from("<Q", mem, 0x7AB888 + 16 - lo)[0]
        self.assertNotEqual(slot2, 0)
        self.assertTrue(0x70000 <= slot2 <= 0x800000)

    def test_unrelocated_image_leaves_vtable_zero(self):
        # Regression pin: the OLD loader (no relocations) leaves the vtable null.
        import gnss_elf_reloc as gr
        data, phdrs, by_name, relas = gr._read_elf(os.path.expanduser(
            "~/nuxel-gnss-artifacts-DTK9/gpsd"))
        lo = min(p["vaddr"] & ~0xFFF for p in phdrs if p["type"] == 1)
        hi = max((p["vaddr"] + p["memsz"] + 0xFFF) & ~0xFFF
                 for p in phdrs if p["type"] == 1)
        mem = bytearray(hi - lo)
        for p in phdrs:
            if p["type"] != 1:
                continue
            base = p["vaddr"] - lo
            src = data[p["offset"]:p["offset"] + p["filesz"]]
            mem[base:base + p["filesz"]] = src
        slot2 = struct.unpack_from("<Q", mem, 0x7AB888 + 16 - lo)[0]
        self.assertEqual(slot2, 0)  # unrelocated placeholder, exactly the bug


@unittest.skipUnless(_have_all(), "vendor gpsd or analysis deps absent")
class AsicConfigConstructionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from asic_config_harness import AsicConfigHarness
        cls.Harness = AsicConfigHarness
        cls.h = AsicConfigHarness(GPSD)

    def test_constructor_runs_and_stores_real_vtable(self):
        obj = self.h.construct_asic_config()
        vtable = struct.unpack("<Q", self.h.read_cfg_bytes(obj, 8))[0]
        # The ctor stores the relocated GlMeSrdAsicConfig vtable (base 0x7ab888
        # adjusted by the interface offset); assert it is a real mapped pointer,
        # not zero and within the image.
        self.assertNotEqual(vtable, 0)
        self.assertTrue(0x70000 <= vtable <= 0x800000)

    def test_rf_type_setter_stores_enum(self):
        obj = self.h.construct_asic_config()
        for ev in (0x0, 0x12, 0x1E):
            self.h.set_rf_type(obj, ev)
            raw = self.h.read_cfg_bytes(obj)
            rf = struct.unpack_from("<I", raw, 828)[0]
            self.assertEqual(rf, ev)

    def test_drive_real_config_resolves_rf_type_and_asic_version(self):
        """The real beyond2lte config drive sets RfType=0x23 (4755 EXT_LNA)."""
        obj = self.h.construct_asic_config(0x004775B0)
        self.h.drive_real_config(obj)
        # GetRfType accessor (0x4a6d98) must now return 0x23.
        self.h._run_fn(0x4A6D98, obj, 0, count=200000)
        from unicorn.arm64_const import UC_ARM64_REG_X0
        rf = self.h.uc.reg_read(UC_ARM64_REG_X0)
        self.assertEqual(rf, 0x23)
        # GetHwAsicVersion (0x4a71d0) must return the BCM47752 image version.
        self.h._run_fn(0x4A71D0, obj, 0, count=200000)
        hw = self.h.uc.reg_read(UC_ARM64_REG_X0)
        self.assertEqual(hw & 0xFFFFFF, 0x4775B0)

    def test_frequency_plan_execution_distinguishes_both_clocks(self):
        # Execute SetFrequencyPlan itself, rather than supplying a number to
        # SetClockFrequency and merely observing it returned unchanged.
        from acquisition_driver_harness import AcquisitionDriverHarness
        h = AcquisitionDriverHarness(GPSD)
        settings = h.HEAP + 0xC0000
        self.assertIsNone(h._call_fn(0x386E6C, settings))
        self.assertTrue(h._returned)
        self.assertIsNone(h._call_fn(0x387300, settings, 0x2F))
        self.assertTrue(h._returned)
        raw = bytes(h.uc.mem_read(settings, 0x78))
        self.assertEqual(struct.unpack_from("<I", raw, 0x10)[0], 0x2F)
        self.assertEqual(struct.unpack_from("<I", raw, 0x50)[0], 26000000)
        self.assertEqual(struct.unpack_from("<I", raw, 0x60)[0], 49152000)
        self.assertAlmostEqual(struct.unpack_from("<d", raw, 0x58)[0], 2e-6)
        self.assertAlmostEqual(struct.unpack_from("<d", raw, 0x68)[0], 300e-9)
        self.assertEqual(raw[0x70], 1)
        self.assertEqual(struct.unpack_from("<H", raw, 0x72)[0], 1000)
        # Proves distinct configuration slots, not propagation into ASIC
        # config or production CNTIN values (those remain unrecovered).

    def test_set_asic_params_clock_dispatch_uses_distinct_settings_fields(self):
        from acquisition_driver_harness import AcquisitionDriverHarness
        from unicorn import UC_HOOK_CODE
        from unicorn.arm64_const import (
            UC_ARM64_REG_X0, UC_ARM64_REG_X1, UC_ARM64_REG_X2,
            UC_ARM64_REG_X3, UC_ARM64_REG_X30, UC_ARM64_REG_PC)
        h = AcquisitionDriverHarness(GPSD)
        settings, req, receiver = [h.HEAP + n for n in (0xC0000, 0xD0000, 0xE0000)]
        self.assertIsNone(h._call_fn(0x386E6C, settings))
        self.assertIsNone(h._call_fn(0x387300, settings, 0x2F))
        h.uc.mem_write(req + 0xD90, struct.pack("<Q", settings))
        h.uc.mem_write(req + 0x138, struct.pack("<Q", receiver))
        h.uc.mem_write(receiver, struct.pack("<Q", 0x79DCE0))
        calls = []
        stops = []
        def capture(uc, pc, size, user):
            if pc in (0x4814D4, 0x48157C):
                calls.append((pc, tuple(uc.reg_read(r) for r in
                                       (UC_ARM64_REG_X1, UC_ARM64_REG_X2, UC_ARM64_REG_X3))))
                uc.reg_write(UC_ARM64_REG_PC, uc.reg_read(UC_ARM64_REG_X30))
            elif pc in (0x3A46D0, 0x3A4870):
                stops.append(pc)
                uc.emu_stop()
        hook = h.uc.hook_add(UC_HOOK_CODE, capture)
        try:
            # Bounded caller slices; receiver setters are capture boundaries,
            # not claims of a constructed complete engine or wire transaction.
            h._call_fn(0x3A460C, req)
            self.assertEqual(stops, [0x3A46D0])
            h.uc.emu_start(0x3A482C, 0, count=10000)
            self.assertEqual(stops, [0x3A46D0, 0x3A4870])
        finally:
            h.uc.hook_del(hook)
        self.assertEqual(calls, [(0x4814D4, (26000000, 2000, 300)),
                                (0x48157C, (49152000, 300, 1000))])

    def test_frq_plan_clock_frequency_materializes_to_49_152_mhz(self):
        """Setter/getter round trip only; not frequency-plan propagation proof."""
        import asic_config_tables as act
        obj = self.h.construct_asic_config(0x004775B0)
        self.h.drive_real_config(obj)
        # SetClockFrequency(this, w1=clock_hz, w2=u16)
        self.h._run_fn(0x4A88C4, obj, act.CLOCK_HZ_26MHZ_49_152MHZ_300PPB,
                       count=100000)
        self.h._run_fn(0x4A88D0, obj, 0, count=100000)
        from unicorn.arm64_const import UC_ARM64_REG_X0
        self.assertEqual(self.h.uc.reg_read(UC_ARM64_REG_X0), 0x2EE0000)

    def test_config_parameters_parses_gps_xml(self):
        if not os.path.exists(GPS_XML):
            self.skipTest("gps.xml fixture not present")
        obj = self.h.construct_asic_config()
        with open(GPS_XML, "rb") as f:
            xml = f.read()
        # Must return without an unhandled PLT/execution fault.
        self.h.set_config_parameters(obj, xml)
        # The parsed config must at least be readable (a 1024-byte object).
        raw = self.h.read_cfg_bytes(obj, 1024)
        self.assertEqual(len(raw), 1024)


if __name__ == "__main__":
    unittest.main(verbosity=2)
