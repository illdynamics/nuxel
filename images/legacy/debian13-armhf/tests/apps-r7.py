from pathlib import Path
import sys
import tempfile

base = Path(sys.argv[1])
sys.path.insert(0, str(base))
from model import APPS, Records, entries, preview, https

desktop = base.parents[1] / "share/applications"
for app in APPS:
    entry = desktop / f"org.nuxel.LegacyR7.{app}.desktop"
    assert f"Exec=/usr/lib/nuxel-apps-r7/apps.py {app}" in entry.read_text().splitlines()
assert "bridge.js" not in (base / "calculator/index.html").read_text()
assert https("https://example.org/a?q=3")
for bad in ("http://example.org", "file:///etc/passwd", "javascript:void(0)",
            "https://u@host", "https://[", "https://a:0", "https://host name"):
    assert not https(bad)

with tempfile.TemporaryDirectory() as tmp:
    home = Path(tmp)
    for app in ("Contacts", "Notes"):
        store = Records(home / ".data", app)
        assert not list(store.search(""))
        key = store.save(None, "O'Neil", "🐧")
        store.db.close()
        store = Records(home / ".data", app)
        assert list(store.search("o'neil")) == [(key, "O'Neil")]
        assert store.read(key) == ("O'Neil", "🐧")
        store.save(key, "Changed", "Hello")
        assert list(store.search("hello")) == [(key, "Changed")]
        for title, body in ((" ", "ok"), ("test", "x" * 65537)):
            try:
                store.save(key, title, body)
            except ValueError:
                pass
            else:
                raise AssertionError("invalid input saved")
        assert store.read(key) == ("Changed", "Hello")
        store.delete(key)
        assert not list(store.search(""))
        store.db.close()
    (home / "file").write_text("hello")
    (home / "dir").mkdir()
    (home / "link").symlink_to(home / "file")
    assert entries(home) == [(False, "dir"), (True, "file")]
    assert preview(home / "file") == "hello"
    for name, data in [("link", None), ("big", b"x"*65537), ("binary", b"\x00")]:
        if data:
            (home / name).write_bytes(data)
        try:
            preview(home / name)
        except (ValueError, OSError):
            pass
        else:
            raise AssertionError(name)
print("PASS R7 launchers, CRUD, persistence, file previews and URL policy")
