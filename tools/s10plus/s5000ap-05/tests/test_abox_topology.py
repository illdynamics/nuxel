#!/usr/bin/env python3
"""Source-level contract for the beyond2lte ABOX duplex finding.

The strings below are direct references into the pinned Samsung/LineageOS
exynos9820 driver snapshot used during offline investigation.  They do not
claim live register state or acoustic operation.
"""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
REF = ROOT / "docs" / "ear-archive"


class TopologyContract(unittest.TestCase):
    def test_reference_snapshot_present(self):
        self.assertTrue((REF / "abox_cmpnt_v20.sha256").exists())

    def test_nsrc_instances_and_dt_nodes_are_explicit(self):
        dts = (REF / "exynos9820-beyond2lte_common.dtsi").read_text()
        self.assertIn("uaif0 {", dts)
        self.assertIn("uaif1 {", dts)
        self.assertRegex(dts, r"nsrc0\s*\{")
        self.assertRegex(dts, r"nsrc1\s*\{")
        self.assertIn("format = \"dsp_a\";", dts)
        self.assertIn("bitclock-inversion;", dts)

    def test_nsrc0_and_nsrc1_mux_enumerations(self):
        src = (REF / "abox_cmpnt_v20.c").read_text()
        self.assertIn('"UAIF0", "UAIF1", "UAIF2", "UAIF3"', src)
        self.assertIn('{"NSRC0", "UAIF0", "UAIF0 CAP"}', src)
        self.assertIn('{"NSRC1", "UAIF0", "UAIF0 CAP"}', src)
        self.assertIn('{"SPUM ASRC1", NULL, "NSRC0"}', src)
        self.assertIn('{"SPUM ASRC2", NULL, "NSRC1"}', src)
        self.assertIn('{"SIFM0", NULL, "SPUM ASRC1"}', src)
        self.assertIn('{"SIFM1", NULL, "SPUM ASRC2"}', src)
        self.assertIn('{"WDMA%d Capture", "WDMA", "SIFM0"}', src)
        self.assertIn('{"WDMA%d Capture", "WDMA", "SIFM1"}', src)

    def test_receiver_feedback_and_speaker_share_spus_feed(self):
        src = (REF / "abox_cmpnt_v20.c").read_text()
        self.assertIn('{"SPUS IN%d", "RDMA", "RDMA%d Playback"}', src)
        for needle in (
            '{"SPUS ASRC1", NULL, "SPUS IN1"}',
            '{"SPUS OUT1", NULL, "SPUS ASRC1"}',
            '{"SPUS OUT1-SIFS1", "SIFS1", "SPUS OUT1"}',
            '{"SIFS1", "SPUS OUT1", "SPUS OUT1-SIFS1"}',
            '{"UAIF1 SPK", "SIFS1", "SIFS1 OUT"}',
        ):
            self.assertIn(needle, src)

    def test_other_capture_and_receiver_candidates_are_not_selected(self):
        src = (REF / "abox_cmpnt_v20.c").read_text()
        self.assertIn('{"NSRC1", "SIFS1", "SIFS1 OUT"}', src)
        self.assertIn('{"NSRC6", "UAIF1", "UAIF1 CAP"}', src)
        # The receiver call must keep feedback on NSRC0/UAIF1 while using the
        # board's independent NSRC1/UAIF0 -> SIFM1/WDMA1 capture path.
        audio = (ROOT / "tools/s10plus/s5000ap-05/src/audio_call.c").read_text()
        self.assertIn("static bool duplex_capture_route_apply", audio)
        self.assertIn('enum_set_verify("ABOX NSRC0", "9")', audio)
        self.assertIn('enum_set_verify("ABOX NSRC1", "8")', audio)
        self.assertIn('enum_set_verify("ABOX SIFM1", "0")', audio)
        self.assertIn('enum_set_verify("ABOX WDMA1_EN", "1")', audio)
        self.assertIn("NUXEL_NSRC0_DUPLEX_CANDIDATE", audio)
        self.assertIn("duplex_candidate = !duplex_env || strcmp(duplex_env, \"0\") != 0", audio)

    def test_receiver_duplex_path_is_default_contract(self):
        audio = (ROOT / "tools/s10plus/s5000ap-05/src/audio_call.c").read_text()
        block = audio[audio.index("static bool duplex_capture_route_apply"):audio.index("static bool route_apply", audio.index("static bool duplex_capture_route_apply"))]
        for needle in (
            'enum_set_verify("ABOX NSRC0", "9")',
            'enum_set_verify("ABOX NSRC1", "8")',
            'enum_set_verify("ABOX SIFM1", "0")',
            'enum_set_verify("ABOX WDMA1_EN", "1")',
        ):
            self.assertIn(needle, block)


if __name__ == "__main__":
    unittest.main()
