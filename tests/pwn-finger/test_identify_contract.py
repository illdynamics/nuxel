"""Non-unlocking, isolated driver transcript tests. No device I/O."""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "services/nuxel-bridge/src"))
import native_tee_backend as backend

OPEN = "bauth_open result=0x00000000 origin=4"
OK = " result=0x00000000 origin=4 status2=0x00000000"
INIT = "bauth_identify_init" + OK
DO = "bauth_identify_do" + OK
FINAL = "bauth_identify_final" + OK
SUCCESS = "MATCH_SUCCESS"


class TranscriptTests(unittest.TestCase):
    def identify(self, *lines, code=0):
        with tempfile.TemporaryDirectory() as root:
            token = Path(root) / 'fixture'
            token.write_bytes(bytes(69))
            token.chmod(0o600)
            with patch.object(backend, 'GK_TOKEN', str(token)), \
                 patch.object(backend, '_exists_x', return_value=True), \
                 patch.object(backend, '_run', return_value={
                     'stdout': '\n'.join(lines), 'code': code}) as run:
                result = backend.fingerprint_identify()
                run.assert_called_once()
                self.assertFalse(token.exists())
                return result

    def test_driver_order(self):
        self.assertTrue(self.identify(OPEN, INIT, 'TOUCH pass=1', DO, FINAL, SUCCESS)['matched'])
        for bad in [(INIT, FINAL), (FINAL, DO, INIT), (INIT, INIT, DO, FINAL),
                    (INIT, DO, FINAL, FINAL), (INIT, DO, FINAL, 'MATCH_FAILED'),
                    (INIT, DO.replace('origin=4', 'origin=1'), FINAL),
                    (INIT, DO, FINAL, SUCCESS), (INIT, DO, FINAL + ' status2=0')]:
            with self.subTest(lines=bad):
                self.assertFalse(self.identify(OPEN, *bad, SUCCESS)['matched'])

    def test_missing_init_is_inconclusive(self):
        for lines in [(), (OPEN,), (OPEN, 'bauth_identify_init result=0x')]:
            self.assertEqual(self.identify(*lines, code=4)['error'], 'identify_incomplete')

    def test_api_origin_and_timeout(self):
        line = 'bauth_identify_init result=0xffff0006 origin=1 status2=0'
        result = self.identify(OPEN, line, code=4)
        self.assertEqual(result['error'], 'identify_api_error')
        self.assertEqual(result['diagnostic']['reply']['result'], '0xffff0006')
        self.assertEqual(self.identify(OPEN, code=-9)['error'], 'recognition_timeout')

    def test_no_cross_stage_words(self):
        self.assertEqual(backend.identify_reply_words(INIT + ' out1=0x01\n' + FINAL),
                         dict(result='0x00000000', origin='0x00000004', status2='0x00000000'))
        self.assertIsNone(backend.identify_reply_words(OPEN + '\nbauth_identify_init origin=4 origin=1'))


if __name__ == '__main__':
    unittest.main()
