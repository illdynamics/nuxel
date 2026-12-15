#!/usr/bin/env python3
"""Offline validation of our MEIF encoder against the emulated vendor gpsd.

These tests run the owner-local, hash-matched vendor `gpsd` serializer machine
code under AArch64 Unicorn (reference_harness.py) and compare the exact bytes
it hands to the transport against meif_command_frame.py.  They are skipped if
the owner-local gpsd artifact or unicorn/pyelftools are unavailable.

This is hardware-denied: no device is opened and nothing is sent.
"""
import os
import unittest

GPSD = os.path.expanduser("~/nuxel-gnss-artifacts-DTK9/gpsd")


def _have_deps():
    try:
        import unicorn  # noqa: F401
        import elftools  # noqa: F401
    except ImportError:
        return False
    return os.path.exists(GPSD)


@unittest.skipUnless(_have_deps(), "vendor gpsd or unicorn/pyelftools absent")
class VendorEncoderAgreementTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import reference_harness as rh
        cls.rh = rh
        cls.h = rh.GpsdSerializerHarness(GPSD)

    def test_micro_nav_config_matches_vendor(self):
        import meif_command_frame as mcf
        for seq, j, t in [(0, 0, 0), (0x1234, 0x11223344, 0x5566),
                          (0x12FF, 0xDEADBEEF, 0xA5A5)]:
            vendor = self.h.capture_micro_nav_config(seq, j, t)
            ours = mcf.wrap_packet_and_send(mcf.build_micro_nav_config(seq, j, t))
            self.assertEqual(vendor, ours, "seq=%#x j=%#x t=%#x" % (seq, j, t))

    def test_heartbeat_matches_vendor(self):
        import meif_command_frame as mcf
        for seq, j in [(0, 0), (0x1234, 0x11223344), (0xFFFF, 0xFFFFFFFE)]:
            vendor = self.h.capture_heartbeat(seq, j)
            ours = mcf.wrap_packet_and_send(mcf.build_heartbeat(seq, j))
            self.assertEqual(vendor, ours, "seq=%#x j=%#x" % (seq, j))

    def test_encode_data_matches_vendor_including_header_checksum(self):
        import meif_command_frame as mcf
        for seq, payload in [(0x1234, bytes(range(8))),
                             (0x1, b"\xa5\xa5\x00"),
                             (0x77, b"hello-meif")]:
            vendor = self.h.capture_encode_data(seq, payload)
            ours = mcf.encode_meif_command(payload, seq)
            self.assertEqual(vendor, ours, "seq=%#x payload=%s" % (seq, payload.hex()))

    def test_sequence_advance_matches_vendor(self):
        for seq, expected in [(0, 1), (1, 2), (0x12FF, 0x1200),
                              (0xFFFF, 0xFF00)]:
            self.h.capture_heartbeat(seq, 0)
            self.assertEqual(self.h.read_seq(), expected)

    def test_encode_data_checksum_includes_envelope_header(self):
        """Regression: the old payload-only checksum was wrong vs vendor."""
        import meif_command_frame as mcf
        payload = bytes(range(8))
        frame = mcf.encode_meif_command(payload, 0x1234)
        # raw envelope after unframing: header 8 + payload 8 + checksum 2
        raw = bytearray()
        body = frame[2:-2]
        i = 0
        while i < len(body):
            b = body[i]; i += 1
            raw.append(b)
            if b == 0xA5:
                i += 1
        checksum = int.from_bytes(raw[-2:], "little")
        self.assertEqual(checksum, sum(raw[:-2]) & 0xFFFF)
        self.assertNotEqual(checksum, sum(payload) & 0xFFFF)



# ---------------------------------------------------------------------------
# State-machine slice probes (2026-12-15 session XII follow-up)
#
# The standalone acquisition transaction builder (GlReqSm::CreateMeJob,
# 0x3a5a64) is a large function that walks an uninitialised runtime graph;
# whole-object emulation needs the vendor's interface objects.  What is
# recoverable without inventing any state is the *edge contract*:
#
#   * GlMeSrdTransaction ctor 0x4953e8 stores (x2,x3) at +0,+8, x1 at +24,
#     zeroes +0x20 and sets the 3-byte field at +0x10/+0x11 to {flag,1,{0,0}}
#     then tail-calls [x1 vtable +16] with x1=1.
#   * Complete 0x495674 and destructor 0x495718 both test byte +0x12 and
#     return immediately when it is 0 (the initial value written by ctor).
#   * StartCntin 0x3ec610 builds a two-byte sub-message (0x0040) on the
#     stack and sends it through the object's +0x20 owner callback
#     vtable+0x??; the exact wire bytes depend on the uninitialised owner.
#
# These tests pin only the machine-code side effects we did observe.
# ---------------------------------------------------------------------------
@unittest.skipUnless(_have_deps(), "vendor gpsd or unicorn/pyelftools absent")
class TransactionEdgeContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import reference_harness as rh
        cls.rh = rh
        cls.h = rh.GpsdSerializerHarness(GPSD)

    def _setup_stub_object(self):
        h = self.h
        heap = h.HEAP
        obj = heap + 0x20000
        iface = heap + 0x21000
        vt = heap + 0x22000
        h._put64(iface, vt)
        h._put64(vt + 16, h._stub_stop)
        return obj, iface

    def test_transaction_ctor_initial_layout_and_vtable_dispatch(self):
        from unicorn.arm64_const import (UC_ARM64_REG_SP, UC_ARM64_REG_LR,
                                         UC_ARM64_REG_X0, UC_ARM64_REG_X1,
                                         UC_ARM64_REG_X2, UC_ARM64_REG_X3,
                                         UC_ARM64_REG_X4, UC_ARM64_REG_PC)
        h = self.h
        obj, iface = self._setup_stub_object()
        u = h.uc
        u.mem_write(obj, b"\x00" * 48)
        u.reg_write(UC_ARM64_REG_SP, h.STACK + h.STACKSZ - 0x1000)
        u.reg_write(UC_ARM64_REG_LR, h._stub_stop)
        u.reg_write(UC_ARM64_REG_X0, obj)
        u.reg_write(UC_ARM64_REG_X1, iface)
        u.reg_write(UC_ARM64_REG_X2, 0x1111222233334444)
        u.reg_write(UC_ARM64_REG_X3, 0x5555666677778888)
        u.reg_write(UC_ARM64_REG_X4, 1)
        u.emu_start(0x4953E8, 0, count=200)
        self.assertEqual(u.reg_read(UC_ARM64_REG_PC), h._stub_stop)
        raw = bytes(u.mem_read(obj, 40))
        self.assertEqual(int.from_bytes(raw[0:8], "little"), 0x1111222233334444)
        self.assertEqual(int.from_bytes(raw[8:16], "little"), 0x5555666677778888)
        self.assertEqual(raw[0x10], 1)          # x4 flag byte
        self.assertEqual(raw[0x11], 1)          # ctor constant (sturh #1)
        self.assertEqual(raw[0x12], 0)          # Complete/dtor early-return gate
        self.assertEqual(int.from_bytes(raw[0x18:0x20], "little"), iface)
        self.assertEqual(int.from_bytes(raw[0x20:0x24], "little"), 0)

    def test_complete_and_destructor_gate_byte(self):
        from unicorn.arm64_const import (UC_ARM64_REG_SP, UC_ARM64_REG_LR,
                                         UC_ARM64_REG_X0, UC_ARM64_REG_PC)
        h = self.h
        obj, iface = self._setup_stub_object()
        u = h.uc
        u.mem_write(obj, b"\x00" * 48)
        h._put64(obj + 24, iface)
        # Complete at 0x495674 with gate byte 0 reaches 0x4956a8 and then
        # dispatches through iface vtable slot +32 (0x4956f0).
        vt = h.HEAP + 0x22000
        for slot in (24, 32, 40, 48, 56):
            h._put64(vt + slot, h._stub_stop)
        u.reg_write(UC_ARM64_REG_SP, h.STACK + h.STACKSZ - 0x1000)
        u.reg_write(UC_ARM64_REG_LR, h._stub_stop)
        u.reg_write(UC_ARM64_REG_X0, obj)
        u.emu_start(0x495674, 0, count=200)
        self.assertEqual(u.reg_read(UC_ARM64_REG_PC), h._stub_stop)
        # Destructor gate 0x495718: byte +0x12 == 0 -> logging failure path
        # (tail branch 0x495724 -> 0x2fd008); 1 -> plain return at 0x495720.
        # Exact branch polarity (cbz, 1 -> ret) is pinned directly.
        self.assertEqual(bytes(u.mem_read(0x49571C, 4)), b"\x48\x00\x00\x34")



if __name__ == "__main__":
    unittest.main(verbosity=2)
