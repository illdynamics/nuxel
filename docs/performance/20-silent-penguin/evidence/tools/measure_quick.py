import os, re, sys, time
from pathlib import Path
sys.path.insert(0, str(Path("docs/performance/20-silent-penguin/evidence").resolve()))
import importlib.util
spec = importlib.util.spec_from_file_location("rm", "docs/performance/20-silent-penguin/evidence/reboot-measure.py")
rm = importlib.util.module_from_spec(spec); spec.loader.exec_module(rm)
# avoid main() side-effects: reuse primitives
label = sys.argv[1]; out = Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
pre = rm.pre_capture(); (out/"pre.txt").write_text(pre)
wall = time.time(); t0 = time.monotonic()
rm.reboot()
t_port, boot_id, up = rm.poll_until_reachable(t0)
res = {"label": label, "request_utc": time.strftime("%FT%TZ", time.gmtime(wall)),
       "new_boot_id": boot_id, "reachable": t_port is not None,
       "req_to_ssh_port_open_s": round(t_port-t0, 3) if t_port else None}
if t_port is None:
    (out/"measure.json").write_text(__import__("json").dumps(res, indent=1)); print("UNREACHABLE"); raise SystemExit(2)
time.sleep(6)
post = rm.ssh(rm.POST_CMD, 120); (out/"post.txt").write_text(post)
journal = rm.ssh("journalctl -b -o short-monotonic --no-pager", 180); (out/"journal-boot.txt").write_text(journal)
clocks = rm.clock_model(); res["device_clocks"] = clocks
res.update(rm.analyse(str(out), clocks.get("kernel_boot_epoch_s")))
(out/"measure.json").write_text(__import__("json").dumps(res, indent=1))
print(__import__("json").dumps(res, indent=1))
