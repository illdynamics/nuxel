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



# ---------------------------------------------------------------------------
# Session XII follow-up: receiver-parameter transaction driver slice
#
# ProgramReceiverParameters (0x54ade8) is the real driver that composes the
# standalone acquisition transaction: it creates a GlMeSrdTransaction, runs
# ProgramCommonJobManagers (0x54aff8), ProgramCommonParameters (0x54b2c8),
# then ProgramSearchParameters (0x54d190) and ProgramBinningSteps (0x54d560)
# in 28-byte / 100-byte chunks, and destroys the transaction.
#
# The slice below runs the *vendor machine code* with all-stub synthetic
# interface objects and records the call order.  It never invents a value or
# a wire byte: it proves which interface slots the driver calls, in which
# order, and the exact byte-range arithmetic it hands to the transaction
# builder.  The data the vendor's real interfaces would return is the
# remaining un-emulated piece (GlMeSrdAsicConfigIfc / transport objects).
# ---------------------------------------------------------------------------
@unittest.skipUnless(_have_deps(), "vendor gpsd or unicorn/pyelftools absent")
class ReceiverParametersDriverSliceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import reference_harness as rh
        cls.rh = rh
        cls.slice = rh.ReceiverParametersDriverSlice(GPSD)
        cls.calls, cls.stopped_at = cls.slice.run()

    def test_driver_balanced_through_common_job_managers_to_common_parameters(self):
        # The driver is entered at 0x54ade8 and must reach the entry of
        # ProgramCommonParameters (0x54b2c8) with the 37-call sequence.
        self.assertEqual(self.stopped_at, 0x54B2C8)
        self.assertEqual(len(self.calls), 37)

    def test_call_order_through_transaction_interface(self):
        lrs = [c[0] for c in self.calls]
        self.assertEqual(lrs[:10], [
            0x54AE38,   # iface vtable+72 -> transaction id/interface object
            0x54AE5C,   # transaction ctor tail-call: txn iface vtable+16
            0x54B048,   # AsicConfig vtable+64 (descriptor byte 0)
            0x54B05C,   # AsicConfig vtable+72 (byte 1)
            0x54B070,   # AsicConfig vtable+64 (byte 2)
            0x54B084,   # txn iface vtable+48 -> builder stage 1
            0x54B090,   # builder stage 1 vtable+48 -> builder stage 2
            0x54B0A4,   # builder stage 2 vtable+32 -> emit 0x4001 descriptor
            0x54B0BC,   # AsicConfig vtable+32 -> bool selects .rodata table
            0x54B108,   # owner+16 vtable+712 -> bool sets byte overrides
        ])

    def test_common_job_manager_rows_are_emitted_as_nine_seven_byte_rows(self):
        # Each loop iteration goes txn+48 / builder+48 / emit, and the emit
        # argument is the 7-byte row at owner+0x25+7*i (i=0..8).
        emit = [c[2] for c in self.calls if c[0] == 0x54B278]
        self.assertEqual(len(emit), 9)
        self.assertEqual([r - emit[0] for r in emit], [7 * i for i in range(9)])
        owner = self.slice._drv_owner
        self.assertEqual(emit[0], owner + 0x25)

    def test_rodata_common_job_tables_are_two_variants_of_the_same_rows(self):
        a, b = self.slice.rodata_common_job_tables()
        self.assertEqual(len(a), 63)
        self.assertEqual(len(b), 63)
        # rows 0..8 are {index, u8, u8, u8, u8, u8, u8} at 7 bytes each
        self.assertEqual([a[i * 7] for i in range(9)], list(range(9)))
        # the two tables differ only in bytes 3 and 4 of row 2 (0x2d vs 0x0f)
        diffs = [i for i in range(63) if a[i] != b[i]]
        self.assertEqual(diffs, [17, 18])
        self.assertEqual((a[17], b[17]), (0x2D, 0x0F))
        self.assertEqual((a[18], b[18]), (0x2D, 0x0F))


if __name__ == "__main__":
    unittest.main(verbosity=2)


@unittest.skipUnless(_have_deps(), "vendor gpsd or unicorn/pyelftools absent")
class CommonParametersBoundaryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import reference_harness as rh
        cls.rh = rh
        cls.slice = rh.ReceiverParametersDriverSlice(GPSD)

    def test_synthetic_graph_reaches_search_parameter_entry(self):
        calls, stopped_at = self.slice.run_past_common_parameters()
        self.assertEqual(stopped_at, self.rh.FN_PROGRAM_SEARCH_PARAMETERS)
        # ProgramCommonParameters itself makes the first emission through the
        # transaction interface and never claims receiver state from the stubs.
        self.assertGreater(len(calls), 37)
        self.assertTrue(any(lr == 0x54CEB8 for lr, *_ in calls))
