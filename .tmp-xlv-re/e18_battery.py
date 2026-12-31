#!/usr/bin/env python3
"""E18 — MemoryRead with len field (bulk RAM dump), full unprobed id surface,
RPC-36 drain retry post-activation, Reset(01) -> RPC-30 init ME-load attempt.

Fresh gen rail-cycled by caller. All bare records unless noted.
Record layouts verified from lhd encoders:
  id7  MemoryRead: flag(u8&1) + addr(u32LE) + len(u16LE)
  id5:  u32 + u16 (+third field unknown)
  id6:  3 x u32
  id11/12/13: single u32
  id28: bool u8
  id29: u8 + u8 + u16 + u16
  id32/61: u16 + raw bytes
  id34/35: empty
  id48/49: 2 x u32
  id1025: u16 + u8
"""
import json, sys, time
sys.path.insert(0, "/usr/libexec/nuxel")
sys.path.insert(0, "/usr/lib/nuxel/nuxel-gnss")
from nuxel_gnss_transport import SharedOwnerVersionClient
from nuxel_mcu_owner import tl_session_generation

T0 = time.time()
RESULTS = []
st = json.load(open("/run/nuxel-mcu/state.json"))
assert st.get("firmware_loaded"), "MCU not loaded: %s" % st
gen = tl_session_generation()
print("gen=%s serial=%s detail=%s" % (gen, st.get("serial"), st.get("detail")))
time.sleep(2)
client = SharedOwnerVersionClient()

def u32(v): return v.to_bytes(4, "little")
def u16(v): return v.to_bytes(2, "little")

def probe(rid, payload=b"", wait=2.0, u16=False, tag=""):
    tok = "e18-%s-%d-%d" % (tag, rid, int(time.time() * 1000))
    r = client.request_probe(token=tok, rpc_id=rid, payload=payload,
                             wait=wait, u16_prefix=u16, firmware_generation=gen)
    replies = r.get("replies") or []
    app = [x for x in replies if x.get("rpc_id") != 24]
    n24 = len(replies) - len(app)
    parts = []
    for x in replies:
        hx = bytes.fromhex(x.get("hex", ""))
        extra = ""
        if x.get("rpc_id") == 24 and len(hx) >= 10:
            line = int.from_bytes(hx[2:6], "little")
            ptr = int.from_bytes(hx[10:14], "little")
            src = hx[38:].split(b"\x00")[0].decode("ascii", "replace") if len(hx) > 38 else "?"
            extra = "[%s:%d ptr=%#x]" % (src, line, ptr)
        parts.append("rpc-%d(%dB@%dms:%s)%s" % (x.get("rpc_id"), x.get("n", 0),
                     x.get("dt_ms", -1), hx[:96].hex(), extra))
    row = {"t": round(time.time() - T0, 1), "tag": tag, "id": rid,
           "payload": payload.hex(), "u16": u16, "corr": r.get("correlated"),
           "app": len(app), "r24": n24, "replies": replies}
    RESULTS.append(row)
    print("[%6.1fs] id=%-4d p=%-30s corr=%s app=%d r24=%d :: %s"
          % (row["t"], rid, payload.hex() or "-", r.get("correlated"),
             len(app), n24, ", ".join(parts) or "(none)"))
    return r

# P1 unlock
probe(0, wait=3.0, tag="u1")
probe(0, wait=2.0, tag="u2")
probe(1, wait=2.0, tag="state")

# P2 MemoryRead BULK with len field — map exception node + RAM
probe(7, payload=b"\x01" + u32(0x8FAE78) + u16(256), wait=3.0, tag="mr_ptr_256")
probe(7, payload=b"\x01" + u32(0x8FAE78) + u16(64), wait=2.0, tag="mr_ptr_64")
probe(7, payload=b"\x01" + u32(0x8FA800) + u16(256), wait=2.0, tag="mr_8fa800_256")
probe(7, payload=b"\x01" + u32(0x800000) + u16(256), wait=2.0, tag="mr_ram_256")
probe(7, payload=b"\x01" + u32(0x813400) + u16(256), wait=2.0, tag="mr_strarea_256")
probe(7, payload=b"\x00" + u32(0x8FAE78) + u16(256), wait=2.0, tag="mr_flag0_256")

# P3 RPC-36 drain retry (post MemoryRead activation)
probe(36, payload=u32(0x8FAE78) + u16(256) + b"\x04", wait=2.0, tag="d_ptr_again")
probe(36, payload=u32(0x8FA800) + u16(256) + b"\x04", wait=2.0, tag="d_8fa800")
probe(36, payload=u32(0x800000) + u16(256) + b"\x04", wait=2.0, tag="d_ram_again")

# P4 unprobed ids — exact encoder formats
probe(5,  payload=u32(0) + u16(0), wait=1.5, tag="i5_z")
probe(5,  payload=u32(0x8FAE78) + u16(256), wait=1.5, tag="i5_ptr")
probe(6,  payload=u32(0)*3, wait=1.5, tag="i6_z")
probe(6,  payload=u32(0x8137e4) + u32(0) + u32(0), wait=1.5, tag="i6_me")
probe(11, payload=u32(0), wait=1.5, tag="i11_0")
probe(11, payload=u32(1), wait=1.5, tag="i11_1")
probe(12, payload=u32(0), wait=1.5, tag="i12_0")
probe(12, payload=u32(1), wait=1.5, tag="i12_1")
probe(13, payload=u32(0), wait=1.5, tag="i13_0")
probe(13, payload=u32(1), wait=1.5, tag="i13_1")
probe(28, payload=b"\x01", wait=1.5, tag="i28_1")
probe(28, payload=b"\x00", wait=1.5, tag="i28_0")
probe(29, payload=b"\x00\x00" + u16(0) + u16(0), wait=1.5, tag="i29_z")
probe(29, payload=b"\x01\x00" + u16(1) + u16(0), wait=1.5, tag="i29_1")
probe(32, payload=u16(0) + b"\x00\x00\x00\x00", wait=1.5, tag="i32_z")
probe(34, payload=b"", wait=1.5, tag="i34_e")
probe(35, payload=b"", wait=1.5, tag="i35_e")
probe(48, payload=u32(0)*2, wait=1.5, tag="i48_z")
probe(49, payload=u32(0x8FAE78) + u32(0), wait=1.5, tag="i49_ptr")
probe(61, payload=u16(0) + b"\xde\x00\x00\x00", wait=1.5, tag="i61_z")
probe(1025, payload=u16(0) + b"\x00", wait=1.5, tag="i1025_0")
probe(1025, payload=u16(1) + b"\x01", wait=1.5, tag="i1025_1")

# P5 Reset(01) -> engine re-init -> RPC-30 init transactions (ME load attempt)
probe(26, payload=b"\x01", wait=2.0, tag="rst01")
probe(0, wait=2.0, tag="post_u1")
probe(1, wait=2.0, tag="post_state")

import os
paths = [p for p in ("/usr/lib/nuxel/nuxel-gnss/nuxel_gnss_init_transactions.json",
                     "/usr/lib/nuxel/nuxel-gnss/init-transactions.json",
                     "/var/lib/nuxel/pwn-gnss-final/init-transactions.json") if os.path.exists(p)]
txns = []
if paths:
    txns = json.load(open(paths[0]))["transactions"]
print("init transactions loaded from %s: %d" % (paths[:1], len(txns)))
for i, txn in enumerate(txns):
    wire = bytes.fromhex(txn["wire_hex"])
    tok = "e18-init-%d-%d" % (i, int(time.time() * 1000))
    try:
        res = client.request_init(token=tok, seq=i, wire=wire,
                                  firmware_generation=gen, timeout=15.0)
        corr = isinstance(res, dict) and res.get("correlated") is True
        reps = res.get("replies") if isinstance(res, dict) else []
        print("[%6.1fs] INIT %d/%d wire=%dB corr=%s replies=%s"
              % (time.time() - T0, i + 1, len(txns), len(wire), corr,
                 json.dumps(reps)[:300] if reps else "none"))
        RESULTS.append({"t": round(time.time() - T0, 1), "tag": "init%d" % i,
                        "id": 30, "corr": corr, "replies": reps or []})
    except Exception as e:
        print("[%6.1fs] INIT %d/%d EXC: %s" % (time.time() - T0, i + 1, len(txns), e))
        RESULTS.append({"t": round(time.time() - T0, 1), "tag": "init%d" % i,
                        "id": 30, "exc": str(e)})

# P6 post-init state check: does anything answer now? MemoryRead new ptr?
probe(7, payload=b"\x01" + u32(0x8FAE78) + u16(256), wait=2.0, tag="post_init_mr")
probe(1, wait=2.0, tag="post_init_state")

json.dump({"gen": gen, "results": RESULTS},
          open("/var/lib/nuxel/evidence/opxl/e18-results.json", "w"), indent=1)
print("E18 BATTERY DONE at +%.1fs — %d probes" % (time.time() - T0, len(RESULTS)))
