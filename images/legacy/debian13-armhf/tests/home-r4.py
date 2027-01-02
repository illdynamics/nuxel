import sys
import threading
from http.client import HTTPConnection
from pathlib import Path
from types import SimpleNamespace

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
import home

profile = Path(sys.argv[1]).name.rsplit("-", 1)[-1]
suffix = {"r4": "", "r5": "R5", "r6": "R6"}[profile]
assert home.SELF == "org.nuxel.HomeLegacy" + suffix
assert home.BRIDGE == (profile != "r4")
assert home.R6 == (profile == "r6")

class Entry:
    def __init__(self, key, visible=True):
        self.key = key
        self.visible = visible

    def get_id(self):
        return self.key

    def get_display_name(self):
        return self.key

    def should_show(self):
        return self.visible


items = [Entry("Z"), Entry("A"), Entry("hidden", False), Entry(home.SELF + ".desktop")]
gio = SimpleNamespace(AppInfo=SimpleNamespace(get_all=lambda: items))
assert [a.id for a in home.installed(gio)] == ["A", "Z"]
with home.ThreadingHTTPServer(("127.0.0.1", 0), home.assets.Assets) as server:
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        origin = "%s:%d" % server.server_address
        url = "http://" + origin + home.INDEX
        assert home.allowed(url + "#home", origin)
        for bad in ["file:///etc/passwd", url + "/extra", url.replace(origin, "example.org")]:
            assert not home.allowed(bad, origin)
        for path, host, status in [(home.INDEX, origin, 200), (home.INDEX, "invalid", 404),
                                   ("/%2e%2e/home.py", origin, 404)]:
            conn = HTTPConnection(*server.server_address, timeout=5)
            conn.request("GET", path, headers={"Host": host})
            response = conn.getresponse()
            assert response.status == status and response.read()
            conn.close()
    finally:
        server.shutdown()
print("PASS R4 Home content, navigation and native app filtering")
