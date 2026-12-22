#!/usr/bin/env python3
"""E17 — RPC-24 extinction battery.

Fresh gen (rail-cycled by caller) -> unlock -> passive burst timeline ->
RPC-36 ReadDataRecord drains at exact vendor widths -> MemoryRead sweep ->
unprobed global ids 46/52/54/55/57/60 -> Reset variants + re-unlock ->
SleepCycles values. All bare records (E5/E16 verified working form).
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
print("gen=%s detail=%s serial=%s" % (gen, st.get("detail"), st.get("serial")))
time.sleep(2)
client = SharedOwnerVersionClient()

def probe(rid, payload=b"", wait=2.0, u16=False, tag=""):
    tok = "e17-%s-%d-%d" % (tag, rid, int(time.time() * 1000))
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
            src = hx[38:].split(b"\x00")[0].decode("ascii", "replace") if len(hx) > 38 else "?"
            extra = "[%s:%d]" % (src, line)
        parts.append("rpc-%d(%dB@%dms:%s)%s" % (x.get("rpc_id"), x.get("n", 0),
                     x.get("dt_ms", -1), hx[:48].hex(), extra))
    row = {"t": round(time.time() - T0, 1), "tag": tag, "id": rid,
           "payload": payload.hex(), "u16": u16, "corr": r.get("correlated"),
           "app": len(app), "r24": n24, "replies": replies}
    RESULTS.append(row)
    print("[%6.1fs] id=%-3d p=%-28s corr=%s app=%d r24=%d :: %s"
          % (row["t"], rid, payload.hex() or "-", r.get("correlated"),
             len(app), n24, ", ".join(parts) or "(none)"))
    return r

def u32(v): return v.to_bytes(4, "little")

# P1 unlock
probe(0, wait=3.0, tag="u1")
probe(0, wait=2.0, tag="u2")
probe(1, wait=2.0, tag="state")

# P2 passive burst timeline (GetState probes as observers)
for i in range(3):
    probe(1, wait=5.0, tag="obs%d" % i)

# P3 RPC-36 ReadDataRecord drains — exact vendor format: offset u32 + chunk u16 + type 4
drains = [
    ("d_ptr256",   b"\x78\xae\x8f\x00" + b"\x00\x01" + b"\x04"),   # off=0x8FAE78 chunk=256
    ("d_ptr16",    b"\x78\xae\x8f\x00" + b"\x10\x00" + b"\x04"),   # chunk=16
    ("d_ram256",   u32(0x800000) + b"\x00\x01" + b"\x04"),         # RAM base
    ("d_zero256",  u32(0) + b"\x00\x01" + b"\x04"),                # offset 0
    ("d_e5b255",   u32(0) + b"\xff\x00" + b"\x04"),                # E13-B exact (chunk=255)
    ("d_ptr256u16", None),                                          # u16-prefix variant below
]
for name, pay in drains:
    if pay is None: continue
    probe(36, payload=pay, wait=2.0, tag=name)
probe(36, payload=u32(0x8FAE78) + b"\x00\x01" + b"\x04", wait=2.0, u16=True, tag="d_ptr256_u16p")

# P4 MemoryRead sweep — map readable region around exception ptr
for addr in range(0x8FA800, 0x8FB200, 0x100):
    probe(7, payload=b"\x01" + u32(addr), wait=1.0, tag="mr_%x" % addr)
for flag in (0x00, 0x02, 0x03):
    probe(7, payload=bytes([flag]) + u32(0x8FAE78), wait=1.0, tag="mrf_%02x" % flag)

# P5 unprobed global ids
probe(46, payload=u32(0x8137e4), wait=1.5, tag="i46_me")     # LoadMeasEngine entry?
probe(46, payload=u32(1), wait=1.5, tag="i46_1")
probe(46, payload=u32(0), wait=1.5, tag="i46_0")
probe(52, payload=b"\x00\x00", wait=1.5, tag="i52_00")
probe(52, payload=b"\x00\x01", wait=1.5, tag="i52_01")
probe(52, payload=b"\x01\x01", wait=1.5, tag="i52_11")
probe(54, payload=b"\x01", wait=1.5, tag="i54_1")
probe(54, payload=b"\x00", wait=1.5, tag="i54_0")
probe(55, payload=u32(0)*5, wait=1.5, tag="i55_z")
probe(55, payload=u32(0x8137e4)+u32(0)*4, wait=1.5, tag="i55_me")
probe(57, payload=b"\x01", wait=1.5, tag="i57_1")
probe(60, payload=u32(1), wait=1.5, tag="i60_1")

# P6 Reset variants + re-unlock
probe(26, payload=b"\x00", wait=2.0, tag="rst00")
probe(0, wait=2.0, tag="post_rst00_u1")
probe(1, wait=2.0, tag="post_rst00_state")
probe(58, wait=3.0, tag="post_rst00_vext")
probe(26, payload=b"\x01", wait=2.0, tag="rst01")
probe(0, wait=2.0, tag="post_rst01_u1")
probe(0, wait=2.0, tag="post_rst01_u2")
probe(1, wait=2.0, tag="post_rst01_state")
probe(7, payload=b"\x01" + u32(0x8FAE78), wait=2.0, tag="post_rst01_mr")

# P7 SleepCycles values (bare u8 and u16 forms)
for v in (b"\x01", b"\x0a", b"\xc8"):
    probe(2, payload=v, wait=1.5, tag="sc_u8_%s" % v.hex())
probe(2, payload=b"\x0a\x00", wait=1.5, tag="sc_u16_10")
probe(2, payload=u32(10), wait=1.5, tag="sc_u32_10")

json.dump({"gen": gen, "results": RESULTS}, open("/var/lib/nuxel/evidence/opxl/e17-results.json", "w"), indent=1)
print("E17 BATTERY DONE at +%.1fs — %d probes" % (time.time() - T0, len(RESULTS)))
