#!/usr/bin/env python3
"""E14 — isolate the RPC-1 unlock trigger on a fresh generation.

Usage: e14_unlock.py T1|T2|T3   (rail-cycle beforehand for freshness)
T1: id=0(w3) -> sleep 20s -> id=1(w2)          [pure time]
T2: id=0(w3) -> id=0(w2) -> id=1(w2)           [double RPC-0]
T3: id=0(w3) -> 6x rpc-36(w2) -> id=0(w2) -> id=1(w2)   [E13 exact]
"""
import json, sys, time
sys.path.insert(0, "/usr/libexec/nuxel")
sys.path.insert(0, "/usr/lib/nuxel/nuxel-gnss")
from nuxel_gnss_transport import SharedOwnerVersionClient
from nuxel_mcu_owner import tl_session_generation

def probe(client, rid, payload=b"", wait=2.0, u16=False, gen="", tag=""):
    tok = "e14-%s-%d-%d" % (tag, rid, int(time.time() * 1000))
    r = client.request_probe(token=tok, rpc_id=rid, payload=payload,
                             wait=wait, u16_prefix=u16, firmware_generation=gen)
    replies = r.get("replies") or []
    app = [x for x in replies if x.get("rpc_id") != 24]
    n24 = len(replies) - len(app)
    summ = ", ".join("rpc-%d(%dB@%dms:%s)" % (x.get("rpc_id"), x.get("n", 0),
                       x.get("dt_ms", -1), bytes.fromhex(x.get("hex","")).hex())
                     for x in replies) or "(none)"
    print("[%6.1fs] id=%-3d p=%-20s corr=%s app=%d r24=%d :: %s"
          % (time.time() - T0, rid, payload.hex(), r.get("correlated"),
             len(app), n24, summ))
    return r

T0 = time.time()
mode = sys.argv[1] if len(sys.argv) > 1 else "T3"
st = json.load(open("/run/nuxel-mcu/state.json"))
assert st.get("firmware_loaded"), "MCU not loaded: %s" % st
gen = tl_session_generation()
print("mode=%s gen=%s detail=%s" % (mode, gen, st.get("detail")))
time.sleep(3)
client = SharedOwnerVersionClient()

probe(client, 0, wait=3.0, tag="a")
if mode == "T1":
    print("... sleeping 20s ...")
    time.sleep(20)
elif mode == "T2":
    probe(client, 0, wait=2.0, tag="b")
else:
    for i in range(6):
        probe(client, 36, payload=b"\x00\x00\x00\x00\xff\x04", wait=2.0, tag="c%d" % i)
    probe(client, 0, wait=2.0, tag="d")
probe(client, 1, wait=2.0, tag="final")
# extra: try a few more ids once unlocked
for rid in (2, 3, 4, 5, 7):
    probe(client, rid, wait=1.5, tag="post")
print("E14 %s DONE at +%.1fs" % (mode, time.time() - T0))
