import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

sys.dont_write_bytecode = True
sys.path.insert(0, sys.argv[1])
import session
import services

assert services.RUNTIME == "legacy-r6"
assert session.switch("apps", 500, 60) == "home"
assert session.switch("apps", -500, 60) == "system"
assert session.switch("apps", 500, 600) == "apps"
assert session.switch("home", 500, 60) == "home"
with tempfile.TemporaryDirectory() as tmp:
    entry = Path(tmp) / "autostart/org.nuxel.HomeLegacyR6.desktop"
    for enable in (True, True, False, False):
        session.autostart(enable, tmp)
        assert entry.exists() == enable
        if enable:
            assert "OnlyShowIn=Phosh;" in entry.read_text()
    entry.write_text("custom")
    for enable in (True, False):
        try:
            session.autostart(enable, tmp)
        except ValueError:
            pass
        else:
            raise AssertionError("unmanaged entry accepted")
        assert entry.read_text() == "custom"
with patch.object(services, "bus") as bus:
    session.request_lock()
    assert bus.call_args.args[4] == "Lock"
    bus.reset_mock()
    for action in ("lock", "unlock", "session.lock", "session.unlock"):
        assert not services.dispatch("system.action", action)[0]
    bus.assert_not_called()
print("PASS R6 opt-in, rollback, gestures and native-only lock request")
