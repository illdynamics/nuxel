"""Generate the camera-only CLI update from the R9 c003e9e6 handset CLI."""
import hashlib
from pathlib import Path
import sys
import textwrap

base = Path(sys.argv[1]).read_bytes()
if hashlib.sha256(base).hexdigest() != "d1f4f538bc71ba1140b0f6e0c162000abcdf73da1d27aa5284a8c558fc46b50c":
    raise SystemExit("CLI base changed, review before merging")
cli = base.decode()
service = Path("shell/nuxel-shell/nuxel-permissions/nuxel-permd.py").read_text()
start = "    def revoke(self, app_id,"
body = "        grants = self.get_grants(app_id)"
end = "    def revoke_all(self,"
suffix = "class UnsupportedCapability("
legacy = cli[cli.index(body, cli.index(start)):cli.index(end)]
merged = (cli[:cli.index(body, cli.index(start))] +
          '        if cap_id != "camera":\n' + textwrap.indent(legacy, "    ") +
          service[service.index(body, service.index(start)):service.index(suffix)] +
          cli[cli.index(suffix):])
compile(merged, "<merged>", "exec")
Path(sys.argv[2]).write_text(merged)
