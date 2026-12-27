#!/usr/bin/env python3
"""Decoder fixtures only. No sample is evidence of physical camera or microphone use."""
import importlib.util
from pathlib import Path
import subprocess
import tempfile
import unittest

spec = importlib.util.spec_from_file_location('check_media', Path(__file__).resolve().parents[1] /
                                             'camera-check-media.py')
media = importlib.util.module_from_spec(spec)
spec.loader.exec_module(media)


class Files(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.photo = Path(temp.name) / 'still.png'
        self.video = Path(temp.name) / 'movie.mkv'
        self.ffmpeg('-f', 'lavfi', '-i', 'testsrc2=s=160x120', '-frames:v', '1', str(self.photo))

    def ffmpeg(self, *args):
        subprocess.run(['ffmpeg', '-v', 'error', '-nostdin', *args], check=True)

    def clip(self, video='testsrc2=s=160x120:r=15', audio='sine=frequency=400', duration=2):
        args = ['-f', 'lavfi', '-i', video]
        if audio:
            args += ['-f', 'lavfi', '-i', audio]
        self.ffmpeg(*args, '-t', str(duration), '-c:v', 'mpeg4', '-c:a', 'pcm_s16le', str(self.video))

    def test_motion_and_sound(self):
        self.clip(duration=31)
        self.assertEqual(media.check(self.photo, self.video)['file_checks'], 'pass')

    def test_missing_audio(self):
        self.clip(audio=None)
        with self.assertRaisesRegex(ValueError, 'audio stream'):
            media.check(self.photo, self.video, 1)

    def test_silence(self):
        self.clip(audio='anullsrc=r=44100')
        with self.assertRaisesRegex(ValueError, 'silent'):
            media.check(self.photo, self.video, 1)

    def test_frozen(self):
        self.clip(video='color=gray:s=160x120:r=15')
        with self.assertRaisesRegex(ValueError, 'frozen'):
            media.check(self.photo, self.video, 1)

    def test_short(self):
        self.clip()
        with self.assertRaisesRegex(ValueError, 'short'):
            media.check(self.photo, self.video)


if __name__ == '__main__':
    unittest.main()
