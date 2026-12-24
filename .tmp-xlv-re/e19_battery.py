#!/usr/bin/env python3
"""E19 — RAM read/write via id5, bulk dumps around exception ptrs, logging RPCs
34/35 trace capture, cmd.c sweep, Reset(01)+init-send with raw RX strings.

Fresh gen rail-cycled by caller. Bare records.
  id7 MemoryRead: flag(u8) + addr(u32LE) + len(u16LE); resp = [addr u32][len u16][data]
  id5: arg1(u32) + len(u16) + bytes[len]   (write/upload candidate)
"""
import json, os, subprocess, sys, time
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
    tok = "e19-%s-%d-%d" % (tag, rid, int(time.time() * 1000))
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
                     x.get("dt_ms", -1), hx[:64].hex(), extra))
    row = {"t": round(time.time() - T0, 1), "tag": tag, "id": rid,
           "payload": payload.hex(), "corr": r.get("correlated"),
           "app": len(app), "r24": n24, "replies": replies}
    RESULTS.append(row)
    print("[%6.1fs] id=%-4d p=%-30s corr=%s app=%d r24=%d :: %s"
          % (row["t"], rid, payload.hex() or "-", r.get("correlated"),
             len(app), n24, ", ".join(parts) or "(none)"))
    return r

def rx_snapshot(label):
    """Grab newest gnss-rx raw capture; report size + ASCII strings."""
    try:
        files = sorted(subprocess.run(["sh", "-c",
            "ls -t /run/nuxel-ssp-bridge/gnss-rx-*.bin 2>/dev/null | head -5"],
            capture_output=True, text=True).stdout.split())
        out = []
        for f in files[:3]:
            data = open(f, "rb").read()
            asc = "".join(chr(b) if 32 <= b < 127 else "." for b in data)
            words = [w for w in bytes(data).split(b"\x00") if len(w) >= 4 and
                     all(32 <= c < 127 for c in w)]
            out.append({"file": f, "size": len(data),
                        "ascii": asc[:200], "words": [w.decode() for w in words][:20]})
        print("[%6.1fs] RX %s: %s" % (time.time() - T0, label,
              json.dumps(out)[:600]))
        RESULTS.append({"t": round(time.time() - T0, 1), "tag": "rx_" + label, "rx": out})
    except Exception as e:
        print("RX snapshot failed:", e)

# P1 unlock
probe(0, wait=3.0, tag="u1")
probe(0, wait=2.0, tag="u2")
probe(1, wait=2.0, tag="state")

# P2 id5 write-verify: write DEADBEEF pattern to zero RAM 0x8FA800
probe(5, payload=u32(0x8FA800) + u16(4) + b"\xef\xbe\xad\xde", wait=2.0, tag="w_deadbeef")
r = probe(7, payload=b"\x01" + u32(0x8FA800) + u16(64), wait=2.0, tag="verify_8fa800")
for x in r.get("replies", []):
    if x.get("rpc_id") == 8:
        hx = bytes.fromhex(x["hex"])
        print("   VERIFY 0x8FA800 data:", hx[6:38].hex())

# P2b id5 alt shapes (in case arg1 is a queue/type not addr)
probe(5, payload=u32(0x8FAE78) + u16(4) + b"\x00\x00\x00\x00", wait=2.0, tag="w_ptr_zero")
probe(5, payload=u32(1) + u16(4) + b"\xef\xbe\xad\xde", wait=1.5, tag="w_id1")

# P3 large-len read test
probe(7, payload=b"\x01" + u32(0x8F0000) + u16(1024), wait=3.0, tag="big_1024")
probe(7, payload=b"\x01" + u32(0x8F0000) + u16(4096), wait=3.0, tag="big_4096")

# P4 bulk dumps around exception ptrs (256B chunks)
for base in (0x8FA000, 0x8FB000, 0x91C000, 0x919000, 0x91D000):
    probe(7, payload=b"\x01" + u32(base) + u16(256), wait=1.5, tag="dump_%x" % base)

# P5 logging RPCs 34/35 — watch for trace stream
rx_snapshot("pre_logging")
probe(34, payload=b"", wait=6.0, tag="log_on_empty")
rx_snapshot("post_log34")
probe(34, payload=u32(1), wait=4.0, tag="log_on_1")
rx_snapshot("post_log34_u32")
probe(35, payload=b"", wait=4.0, tag="log_off_empty")
rx_snapshot("post_log35")

# P6 cmd.c sweep via id 48/49 (u32,u32)
for c in range(1, 13):
    probe(48, payload=u32(c) + u32(0), wait=1.2, tag="cmd48_%d" % c)
probe(49, payload=u32(1) + u32(0x8FAE78), wait=1.5, tag="cmd49_1")

# P7 RPC-36 type/chunk variants (post-write activation)
for t in (0, 1, 2, 3, 5):
    probe(36, payload=u32(0x8FAE78) + u16(256) + bytes([t]), wait=1.5, tag="d_type%d" % t)
probe(36, payload=u32(0x8FAE78) + u16(1024) + b"\x04", wait=2.0, tag="d_chunk1024")

# P8 Reset(01) -> init-send with RX capture
probe(26, payload=b"\x01", wait=2.0, tag="rst01")
probe(0, wait=2.0, tag="post_u1")
probe(1, wait=2.0, tag="post_state")
txns = json.load(open("/usr/lib/nuxel/nuxel-gnss/nuxel_gnss_init_transactions.json"))["transactions"]
for i, txn in enumerate(txns):
    wire = bytes.fromhex(txn["wire_hex"])
    tok = "e19-init-%d-%d" % (i, int(time.time() * 1000))
    try:
        res = client.request_init(token=tok, seq=i, wire=wire,
                                  firmware_generation=gen, timeout=15.0)
        corr = isinstance(res, dict) and res.get("correlated") is True
        reps = res.get("replies") if isinstance(res, dict) else []
        print("[%6.1fs] INIT %d/%d wire=%dB corr=%s replies=%s"
              % (time.time() - T0, i + 1, len(txns), len(wire), corr,
                 json.dumps(reps)[:200] if reps else "none"))
        RESULTS.append({"t": round(time.time() - T0, 1), "tag": "init%d" % i,
                        "id": 30, "corr": corr, "replies": reps or []})
    except Exception as e:
        print("[%6.1fs] INIT %d/%d EXC: %s" % (time.time() - T0, i + 1, len(txns), e))
rx_snapshot("post_init")

# P9 post-reset RAM state at exception ptrs
probe(7, payload=b"\x01" + u32(0x8FAE78) + u16(256), wait=2.0, tag="post_rst_ptr")
probe(1, wait=2.0, tag="final_state")

json.dump({"gen": gen, "results": RESULTS},
          open("/var/lib/nuxel/evidence/opxl/e19-results.json", "w"), indent=1)
print("E19 BATTERY DONE at +%.1fs — %d probes" % (time.time() - T0, len(RESULTS)))
