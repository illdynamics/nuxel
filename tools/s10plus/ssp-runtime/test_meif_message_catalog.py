#!/usr/bin/env python3
"""Independent tests for the disassembly-verified MEIF message-id catalog.

The assertions below encode facts read directly from the matched gpsd binary;
they are hand-written here as a second source of truth so a regression in the
catalog module cannot silently relabel a direction or a producer.
"""
import unittest

from meif_message_catalog import (
    PEX_HOST_ENCODER, MEIF_CODEC, RECEIVER_PARAMETER_IDS,
    RX_MESSAGE_HANDLERS, rx_handler, producers_for, catalog,
)


class CatalogFacts(unittest.TestCase):
    def test_pex_message_ids(self):
        # read from GlPePexHostEncoder (0x47d490..0x47e2f8)
        self.assertEqual(PEX_HOST_ENCODER[0x8183][0], "SendMicroNavConfig")
        self.assertEqual(PEX_HOST_ENCODER[0x8183][1], 0x47D974)
        self.assertEqual(PEX_HOST_ENCODER[0x818C][0], "SendMicroNavFixStatus")
        self.assertEqual(PEX_HOST_ENCODER[0x81D0][0], "SendNvMemInfoToMicroNav")
        # the 0x8183 config id maps to the exact encoder that passes j/t through
        self.assertIn("passthrough", PEX_HOST_ENCODER[0x8183][2])

    def test_codec_message_ids(self):
        self.assertEqual(MEIF_CODEC[0x8183][1], 0x487208)
        self.assertEqual(MEIF_CODEC[0x8185][0], "SetHeartbeat")
        self.assertEqual(MEIF_CODEC[0x8002][0], "EncodeData")
        # heartbeat checksum constant is +0x112 (not a CRC)
        self.assertIn("0x112", MEIF_CODEC[0x8185][2])

    def test_full_range_present(self):
        # the receiver programmer serializes the 0x8101..0x81f9 blocks
        for mid in (0x8101, 0x8115, 0x813E, 0x81B2, 0x81F9):
            self.assertIn(mid, RECEIVER_PARAMETER_IDS)

    def test_0x81b5_is_explicitly_unknown(self):
        # never claim a semantic for the id we have not reduced
        self.assertIn("unknown", producers_for(0x81B5))

    def test_no_passthrough_confusion(self):
        # SendMicroNavConfig's j/t are opaque passthrough values; the catalog
        # must not assert bit meanings for them.
        self.assertNotIn("bits", PEX_HOST_ENCODER[0x8183][2])

    def test_receive_branch_is_not_a_send_encoder(self):
        c = catalog()
        self.assertEqual(c[0x8004]["codec"]["direction"], "rx")
        self.assertEqual(c[0x818C]["codec"]["direction"], "rx")
        self.assertEqual(c[0x8185]["codec"]["direction"], "tx")
        self.assertIn("pex", c[0x818C])  # independent send-side producer

    def test_rx_message_ids_recovered(self):
        # Receive-direction dispatch (GlPe_MeIfImpl::ProcessData 0x47aaf8,
        # small-id table at 0x154bbc, names from MeIfMsgId2Str 0x47b180).
        self.assertEqual(RX_MESSAGE_HANDLERS[0x00][0], "MEIF_ACK_MSG")
        self.assertEqual(RX_MESSAGE_HANDLERS[0x01][0], "MEIF_NACK_MSG")
        self.assertEqual(RX_MESSAGE_HANDLERS[0x0B][0], "MEIF_MEASUREMENT_MSG")
        self.assertEqual(RX_MESSAGE_HANDLERS[0x0B][1], 0x47EE28)
        self.assertEqual(RX_MESSAGE_HANDLERS[0x0B][2], 0x47B0C0)
        self.assertEqual(RX_MESSAGE_HANDLERS[0x0C][0], "MEIF_DATA_MSG")
        self.assertEqual(RX_MESSAGE_HANDLERS[0x13][0], "MEIF_SENSOR_MEASUREMENT_MSG")
        self.assertEqual(len(RX_MESSAGE_HANDLERS), 23)  # ids 0x00..0x16
        self.assertEqual(rx_handler(0x0B)[0], "MEIF_MEASUREMENT_MSG")
        self.assertIsNone(rx_handler(0x99))

    def test_catalog_is_serializable_and_sorted(self):
        c = catalog()
        ids = list(c)
        self.assertEqual(ids, sorted(ids))
        for entry in c.values():
            self.assertIn("producers", entry)
            self.assertGreaterEqual(len(entry["producers"]), 1)


if __name__ == "__main__":
    unittest.main()
