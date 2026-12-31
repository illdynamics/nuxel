"""Cross-check the units against both shipped launch scripts."""
from pathlib import Path
import subprocess

import pytest

ROOT = Path(__file__).resolve().parents[2]


@pytest.mark.parametrize("directory", ["tools/s10plus/a45", "release/s10plus/gpu"])
def test_consumers_follow_session_bus(directory):
    path = ROOT / directory / "nuxel-session.sh"
    subprocess.run(["sh", "-n", path], check=True)
    session = path.read_text()
    bus = session.index('if [ -S "$USER_BUS" ]; then')
    launcher = session.index("exec /usr/lib/nuxel/nuxel-pwa-host")
    name = "nuxel-consent-agent.service"
    text = (ROOT / "services/nuxel-consent/systemd" / name).read_text()
    assert "ConditionPathExists=/run/user/1000/bus" in text.split("[Service]")[0]
    assert bus < session.index("systemctl --no-block start " + name) < launcher
    assert bus < session.index("systemctl --no-block start nuxel-radio-bridge.service") < launcher
    relay = "nuxel-callaudio-bridge.service"
    enabled = session.index("if [ -e /etc/systemd/system/multi-user.target.wants/" + relay + " ]; then")
    assert bus < enabled < session.index("systemctl --no-block start " + relay) < session.index("  fi", enabled)
    assert not (ROOT / "services/nuxel-callaudio-bridge/systemd" / relay).exists()
    assert session.index("nuxel-security-state-rpc 20") < session.index("starting supervised shell chrome")
    frontend = session.index("$PORTAL_ENVV /usr/libexec/xdg-desktop-portal ")
    for backend in ("nuxel", "gtk"):
        wait = session.index("gdbus wait --session org.freedesktop.impl.portal.desktop." + backend)
        assert bus < wait < frontend < launcher
