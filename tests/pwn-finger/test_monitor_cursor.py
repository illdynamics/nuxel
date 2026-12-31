"""Exercise the actual monitor with isolated temporary JSONL streams."""
import json
import runpy
import tempfile
import unittest
from pathlib import Path

Cursor = runpy.run_path(str(Path(__file__).resolve().parents[2] /
                            'tools/fingerprint/live-monitor.py'))['Cursor']
EVENT = dict(operation_id='a' * 32, stage='completed', matched=False)
LINE = json.dumps(EVENT).encode() + b'\n'


class CursorTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / 'events'
        self.cursor = Cursor()

    def poll(self):
        return list(self.cursor.poll(self.path))

    def append(self, data):
        with self.path.open('ab') as stream:
            stream.write(data)

    def test_tail_and_history(self):
        self.append(LINE + LINE[:-1])
        self.assertEqual(self.poll(), [])
        self.assertEqual(list(Cursor(history=True).poll(self.path)), [EVENT])
        self.append(b'\n' + LINE)
        self.assertEqual(self.poll(), [EVENT])
        self.assertEqual(self.poll(), [])

    def test_missing_partial_rotation_and_truncate(self):
        self.assertEqual(self.poll(), [])
        self.append(LINE[:10])
        self.assertEqual(self.poll(), [])
        self.append(LINE[10:])
        self.assertEqual(self.poll(), [EVENT])
        self.path.rename(self.path.with_suffix('.old'))
        self.append(LINE * 2)
        self.assertEqual(self.poll(), [EVENT, EVENT])
        self.path.write_bytes(LINE)
        self.assertEqual(self.poll(), [EVENT])

    def test_redaction_and_recovery(self):
        self.assertEqual(self.poll(), [])
        self.append(b'\xff\n' + b'x' * 6000 + b'\n')
        self.append(json.dumps(dict(EVENT, secret='hidden', error='unsafe payload',
                                    reply=dict(origin='0x00000001', other='private'))).encode() + b'\n')
        self.assertEqual(self.poll(), [dict(EVENT, reply=dict(origin='0x00000001'))])


if __name__ == '__main__':
    unittest.main()
