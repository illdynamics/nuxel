#!/usr/bin/env python3
"""E16 — vendor-style startup + memory scan + flow control + prep for init.

Fresh gen -> unlock (GetVersion x2) -> GetState -> GetVersionExt ->
MemoryRead scan of failsafe/RAM regions -> SleepCycles formats ->
SetFlowControl byte variants. Then the caller runs --init-send on same gen.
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
    tok = "e16-%s-%d-%d" % (tag, rid, int(time.time() * 1000))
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
            extra = " [%s:%d]" % (src, line)
        parts.append("rpc-%d(%dB@%dms:%s)%s" % (x.get("rpc_id"), x.get("n", 0),
                     x.get("dt_ms", -1), hx[:40].hex(), extra))
    print("[%6.1fs] id=%-3d p=%-24s corr=%s app=%d r24=%d :: %s"
          % (time.time() - T0, rid, payload.hex(), r.get("correlated"),
             len(app), n24, ", ".join(parts) or "(none)"))
    return r

# --- vendor-style startup ---
probe(0, wait=3.0, tag="u1")            # GetVersion
probe(0, wait=2.0, tag="u2")            # GetVersion again -> unlock
probe(1, wait=2.0, tag="state")         # GetState -> RPC-4
probe(58, wait=4.0, tag="vext")         # GetVersionExt -> RPC-59 155B

# --- MemoryRead scan (flag u8=01 + addr u32 LE) ---
for name, addr in (("failsafe_ptr", 0x8FAE78), ("hcx_ptr", 0x8FAE50),
                   ("fs_minus_0x78", 0x8FAE00), ("ram_base", 0x800000),
                   ("entry", 0x800161), ("rom_hi", 0x8FB000)):
    probe(7, payload=b"\x01" + addr.to_bytes(4, "little"), wait=2.0, tag="mr_" + name)

# --- SleepCycles formats (bare records) ---
probe(2, payload=b"\x0a\x00", wait=1.5, u16=False, tag="sc_u16_10")
probe(2, payload=b"\xc8\x00", wait=1.5, u16=False, tag="sc_u16_200")
probe(2, payload=b"\x10\x27\x00\x00", wait=1.5, u16=False, tag="sc_u32_10000")

# --- SetFlowControl byte variants (bare record 2f 01 b) ---
for b in (0x01, 0x02, 0x03):
    probe(47, payload=bytes([b]), wait=2.0, u16=False, tag="fc_%d" % b)

print("E16 startup DONE at +%.1fs — now run --init-send on this generation"
      % (time.time() - T0))
