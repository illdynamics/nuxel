#!/usr/bin/env python3
"""E15 — post-unlock endpoint mapping + storm clearing.

Fresh gen -> unlock (RPC-0 x2) -> GetState -> map global endpoints:
  RPC-58 GetVersionExt, RPC-7 MemoryRead variants, RPC-2 SleepCycles variants,
  RPC-26 Reset(bool), RPC-27 ResetTransportLayer; observe :222 storm behavior.
"""
import json, sys, time
sys.path.insert(0, "/usr/libexec/nuxel")
sys.path.insert(0, "/usr/lib/nuxel/nuxel-gnss")
from nuxel_gnss_transport import SharedOwnerVersionClient
from nuxel_mcu_owner import tl_session_generation

T0 = time.time()
st = json.load(open("/run/nuxel-mcu/state.json"))
assert st.get("firmware_loaded"), "MCU not loaded: %s" % st
gen = tl_session_generation()
print("gen=%s detail=%s" % (gen, st.get("detail")))
time.sleep(3)
client = SharedOwnerVersionClient()

def probe(rid, payload=b"", wait=2.0, u16=False, tag=""):
    tok = "e15-%s-%d-%d" % (tag, rid, int(time.time() * 1000))
    r = client.request_probe(token=tok, rpc_id=rid, payload=payload,
                             wait=wait, u16_prefix=u16, firmware_generation=gen)
    replies = r.get("replies") or []
    app = [x for x in replies if x.get("rpc_id") != 24]
    n24 = len(replies) - len(app)
    summ = ", ".join("rpc-%d(%dB@%dms:%s)" % (x.get("rpc_id"), x.get("n", 0),
                       x.get("dt_ms", -1), bytes.fromhex(x.get("hex",""))[:48].hex())
                     for x in replies) or "(none)"
    print("[%6.1fs] id=%-3d p=%-22s corr=%s app=%d r24=%d :: %s"
          % (time.time() - T0, rid, payload.hex(), r.get("correlated"),
             len(app), n24, summ))
    return r

# unlock
probe(0, wait=3.0, tag="u1")
probe(0, wait=2.0, tag="u2")
probe(1, wait=2.0, tag="state")

# GetVersionExt (RPC-58) -> RPC-59?
probe(58, wait=4.0, tag="vext")

# MemoryRead RPC-7 variants against failsafe ptr 0x8FAE78
probe(7, payload=b"\x01\x78\xae\x8f\x00", wait=2.0, tag="mr1")   # flag u8 + addr u32
probe(7, payload=b"\x78\xae\x8f\x00\x01", wait=2.0, tag="mr2")   # addr first
probe(7, payload=b"\x01\x78\xae\x8f\x00\xff\x00\x00\x00", wait=2.0, tag="mr3")  # +u32 len 255

# SleepCycles RPC-2 variants
probe(2, payload=b"\x0a", wait=1.5, u16=False, tag="sc1")   # bare u8
probe(2, payload=b"\x0a\x00", wait=1.5, tag="sc2")          # u16 prefix path: data=0a00+... hmm u16=True adds len prefix
probe(2, payload=b"\x0a\x00\x00\x00", wait=1.5, u16=False, tag="sc3")  # bare u32

# Reset RPC-26 (bool byte) — storm clearer?
probe(26, payload=b"\x01", wait=2.0, u16=False, tag="rst1")
time.sleep(2)
probe(0, wait=2.0, tag="post-rst-0")
probe(1, wait=2.0, tag="post-rst-1")

# ResetTransportLayer RPC-27 (empty)
probe(27, wait=2.0, tag="rtl")
time.sleep(2)
probe(0, wait=3.0, tag="post-tl-0")
probe(1, wait=2.0, tag="post-tl-1")
print("E15 DONE at +%.1fs" % (time.time() - T0))
