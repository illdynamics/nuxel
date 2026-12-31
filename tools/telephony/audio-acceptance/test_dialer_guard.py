import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT / "shell/nuxel-shell/nuxel-dialer/main.c"

class DialerGuardContract(unittest.TestCase):
    def test_dialer_refuses_non_1200_before_native_dial(self):
        text = SOURCE.read_text()
        guard = text.index('strcmp(number, "1200")')
        dial = text.index('native_command(dialer, "Dial"', guard)
        self.assertLess(guard, dial)
        self.assertIn("Only 1200 is permitted in this qualification build", text)

if __name__ == "__main__":
    unittest.main()
