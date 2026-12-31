"""Offline tests for the recovered twelve-state esw_wait4initasic lifecycle."""
import sys
import hashlib
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from nuxel_gnss_lifecycle import (
    STATE_HANDLERS, INIT_STAGE_B_DETAILS, stage_b_next, stage_b_complete,
    RECOVERY_ORDER,
    bri_startup_asic_record,
)


class LifecycleTests(unittest.TestCase):
    def test_17_slot_qhsm_table(self):
        self.assertEqual(len(STATE_HANDLERS), 16)
        self.assertEqual(STATE_HANDLERS[0][0], 'initial')
        self.assertEqual(STATE_HANDLERS[14][1], 0x48BB84)
        self.assertEqual(RECOVERY_ORDER[-1], 'esw_wait4initasic')

    def test_twelve_detail_switch(self):
        self.assertEqual(len(INIT_STAGE_B_DETAILS), 10)
        self.assertEqual(stage_b_next(1), ('nvram_received', 0x002))
        self.assertEqual(stage_b_next(4), ('heartbeat_received', 0x010))
        self.assertEqual(stage_b_next(5), ('sub_heartbeat_received', 0x020))
        self.assertEqual(stage_b_next(6), ('rtc_received', 0x040))
        self.assertEqual(stage_b_next(10), ('ack_received', 0x400))
        self.assertEqual(stage_b_next(9, rtc_hits=1), ('rtc_counter_3', 0))

    def test_completion_gate(self):
        self.assertTrue(stage_b_complete(0x452))
        self.assertFalse(stage_b_complete(0x450))
        self.assertFalse(stage_b_complete(0x410, config_ready=0))

    def test_matched_bri_startup_asic_stream(self):
        # SHA-256 of gpsd .rodata[0x155689:0x1556e2], the 89-byte variant
        # selected by the matched config constructor.  No vendor binary is
        # needed at runtime or in the test suite.
        record = bri_startup_asic_record()
        self.assertEqual(len(record), 89)
        self.assertEqual(record[:16], b"\x80" * 16)
        self.assertEqual(hashlib.sha256(record).hexdigest(),
                         "5c82f573373c3a27e4e5810df62255b62692764314d696d4ebb6435c700e1f9d")


if __name__ == '__main__':
    unittest.main()


class BriStartup4755Tests(unittest.TestCase):
    def test_4755_stream(self):
        # SHA-256 of gpsd .rodata[0x1556e2:0x155776], the 148-byte 4755
        # variant (config+0x3b4 != 2) with the 14 RPC-52 config records.
        import hashlib as _h
        from nuxel_gnss_lifecycle import bri_startup_asic_record_4755
        rec = bri_startup_asic_record_4755()
        self.assertEqual(len(rec), 148)
        self.assertEqual(rec[:16], b"\x80" * 16)
        self.assertEqual(_h.sha256(rec).hexdigest(),
                         "03a244b324735e2822091efa3eeb5926b3daacbb97ec3c77c03e5806e7646741")
