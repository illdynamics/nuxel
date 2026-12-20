"""Offline tests for the recovered twelve-state esw_wait4initasic lifecycle."""
import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from nuxel_gnss_lifecycle import (
    STATE_HANDLERS, INIT_STAGE_B_DETAILS, stage_b_next, stage_b_complete,
    RECOVERY_ORDER,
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


if __name__ == '__main__':
    unittest.main()
