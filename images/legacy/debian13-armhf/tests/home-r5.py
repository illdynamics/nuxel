import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

sys.dont_write_bytecode = True
sys.path.insert(0, sys.argv[1])
import services as s

for invalid in ("", "[]", "true", "{", '{"id":"x"}', "9"*1025):
    assert s.parse(invalid) is None
assert s.parse('{"id":"7","method":"status.read","name":"battery-status"}') == (
    "7", "status.read", "battery-status")
assert s.parse('{"id":"1","method":"native","action":"notify"}') == ("1", "", "")
assert s.parse('{"id":"1","method":"system.action","action":"volume-up","cmd":"x"}') == ("1", "", "")
assert s.parse('{"id":"1","method":"system.action","action":"unlock"}') == ("1", "", "")
assert s.parse('{"id":"2","method":"status.read","name":"unknown"}') == ("2", "", "")
assert s.parse('{"id":"3","method":"system.action","action":"volume-up"}') == ("3", "system.action", "volume-up")
for method, key in [("term.open", ""), ("config.set", "a"), ("status.read", "/etc/passwd"),
                    ("system.action", "notify"), ("system.action", "volume-up; reboot")]:
    assert not s.dispatch(method, key)[0]
with tempfile.TemporaryDirectory() as tmp:
    s.SYS = Path(tmp)
    bat = s.SYS / "power_supply/BAT0"
    bat.mkdir(parents=True)
    (bat / "type").write_text("Battery")
    for value, valid in [("0", True), ("100", True), ("101", False), ("", False)]:
        (bat / "capacity").write_text(value)
        assert s.dispatch("status.read", "battery-capacity")[0] == valid
    assert not s.dispatch("system.action", "brightness-down")[0]
    panel = s.SYS / "backlight/panel"
    panel.mkdir(parents=True)
    (panel / "max_brightness").write_text("100")
    (panel / "brightness").write_text("3")
    with patch.object(s, "bus", return_value=(70,)) as call:
        assert s.network() == "online"
        assert s.light(-1) == "1%"
        assert call.call_args.args[5][1] == ("backlight", "panel", 1)
        assert s.dispatch("native", "notify")[0]
    with patch.object(s, "bus", side_effect=OSError):
        assert not s.dispatch("status.read", "network-state")[0]
with patch.object(s.subprocess, "run") as run:
    assert s.dispatch("system.action", "volume-up")[0]
    assert run.call_args.args[0][-2:] == [s.SINK, "5%+"]
    run.side_effect = FileNotFoundError
    assert not s.dispatch("status.read", "volume")[0]
print("PASS R5 RPC, unavailable devices, battery limits, logind, NM, notifications and audio")

with tempfile.TemporaryDirectory() as tmp, patch.object(s, "bus") as call, \
        patch.object(s, "audio", side_effect=FileNotFoundError):
    s.SYS = Path(tmp)
    panel = s.SYS / "backlight/a"
    panel.mkdir(parents=True)
    (panel / "max_brightness").write_text("255")
    assert not s.dispatch("system.action", "brightness-up")[0]
    call.assert_not_called()
    (panel / "brightness").write_text("invalid")
    second = s.SYS / "backlight/b"
    second.mkdir()
    (second / "max_brightness").write_text("200")
    (second / "brightness").write_text("100")
    call.return_value = (70,)
    assert s.dispatch("status.read", "capabilities") == (True, {"text": "brightness,network-state"})
    assert s.light() == "50%"
    assert call.call_count == 1
