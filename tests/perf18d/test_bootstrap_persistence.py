"""Exercise the actual restore-only boot helper without touching the live root."""
import os
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "services/nuxel-s10/bin/nuxel-apply-pwnage36000.sh"


def test_bootstrap_never_overwrites_installed_asset(tmp_path):
    source = SCRIPT.read_text()
    helper = source.split("restore_missing_preload_asset() {", 1)[1].split("\ninstall_preload() {", 1)[0]
    runner = 'say() { printf "%s\\n" "$*"; }\ninst() { cp "$1" "$2" && chmod "$3" "$2"; }\nrestore_missing_preload_asset() {' + helper + '\nrestore_missing_preload_asset "$1" "$2" 0755\n'
    staged = tmp_path / "staged"
    installed = tmp_path / "installed"
    staged.write_text("obsolete stage")
    installed.write_text("qualified deployment")
    os.utime(staged, (2000000000, 2000000000))
    os.utime(installed, (1000000000, 1000000000))
    def run():
        return subprocess.run(["sh", "-c", runner, "test", str(staged), str(installed)],
                              check=True, text=True, capture_output=True)
    assert "restore-only" in run().stdout
    assert installed.read_text() == "qualified deployment"
    installed.unlink()
    run()
    assert installed.read_text() == "obsolete stage"
    assert installed.stat().st_mode & 0o777 == 0o755
    installed.unlink()
    installed.symlink_to(tmp_path / "missing-target")
    run()
    assert installed.is_symlink()
