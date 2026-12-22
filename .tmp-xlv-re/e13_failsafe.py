#!/usr/bin/env python3
"""E13 — RPC-24 failsafe consumption experiment.

Fresh generation -> probe id=0 (starts :222 storm) -> fire vendor-shaped
RPC-36 ReadDataRecord drains in candidate wire formats -> observe RPC-37/38
responses and whether the engine recovers (ids 1+ answer).
"""
import json, os, sys, time
sys.path.insert(0, "/usr/libexec/nuxel")
sys.path.insert(0, "/usr/lib/nuxel/nuxel-gnss")
from nuxel_gnss_transport import SharedOwnerVersionClient
from nuxel_mcu_owner import firmware_generation, tl_session_generation

MCU_STATE = "/run/nuxel-mcu/state.json"

def wait_ready(deadline=180.0):
    t0 = time.time()
    while time.time() - t0 < deadline:
        try:
            d = json.load(open(MCU_STATE))
            if d.get("firmware_loaded"):
                return d
        except Exception:
            pass
        time.sleep(2)
    raise SystemExit("MCU not ready")

def probe(client, rid, payload=b"", wait=2.0, u16=False, gen=""):
    tok = "e13-%d-%d" % (rid, int(time.time() * 1000))
    r = client.request_probe(token=tok, rpc_id=rid, payload=payload,
                             wait=wait, u16_prefix=u16, firmware_generation=gen)
    replies = r.get("replies") or []
    app = [x for x in replies if x.get("rpc_id") != 24]
    n24 = len(replies) - len(app)
    summ = ", ".join("rpc-%d(%dB@%dms)" % (x.get("rpc_id"), x.get("n", 0),
                                           x.get("dt_ms", -1)) for x in replies) or "(none)"
    print("PROBE id=%-3d payload=%-24s -> corr=%s app=%d rpc24=%d :: %s"
          % (rid, payload.hex(), r.get("correlated"), len(app), n24, summ))
    for x in replies:
        if x.get("rpc_id") in (37, 38) or x.get("rpc_id") not in (3, 24):
            print("   INTERESTING:", json.dumps(x)[:400])
    return r

def main():
    st = wait_ready()
    gen = ""
    try:
        gen = tl_session_generation()
    except Exception:
        pass
    time.sleep(3)  # let flash settle + sensors attach
    client = SharedOwnerVersionClient()
    print("gen:", gen, "state:", st.get("detail"))

    # Phase 1: baseline RPC-0 -> expect RPC-3 + :222 storm start
    probe(client, 0, wait=3.0)

    # Phase 2: RPC-36 ReadDataRecord candidates (offset, size, type=4)
    cands = [
        ("A u32off0/u8sz/u8type", b"\x00\x00\x00\x00\xff\x04"),
        ("B u32off0/u16sz/u8type", b"\x00\x00\x00\x00\xff\x00\x04"),
        ("C u16off0/u8sz/u8type", b"\x00\x00\xff\x04"),
        ("D u32ptr/u8sz/u8type", b"\x78\xae\x8f\x00\xff\x04"),
        ("E u32off0/u8sz0/u8type", b"\x00\x00\x00\x00\x00\x04"),
        ("F u32off256/u8sz/u8type", b"\x00\x01\x00\x00\xff\x04"),
    ]
    for name, pay in cands:
        probe(client, 36, payload=pay, wait=2.0)

    # Phase 3: recovery check — do other ids answer now?
    probe(client, 0, wait=2.0)
    probe(client, 1, wait=2.0)
    probe(client, 3, wait=2.0)
    print("E13 DONE")

if __name__ == "__main__":
    main()
