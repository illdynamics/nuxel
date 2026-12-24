#!/usr/bin/env python3
"""E-opli-12: bisect the vendor BRI startup payload record family by record.

E-opli-11 proved the verbatim 148 B artifact reaches patch_transport_mgr and
asserts there (RPC-24 line=232 arg2=54 arg3=1 arg4=0x00904e00), silencing the
MEIF app.  This run isolates WHICH record family causes it, on one fresh
generation: each subset is emitted as its own verbatim TL frame (seq=3,
flags=0, same envelope as the vendor artifact) with a health probe after it.
The first family that kills MEIF is the culprit; families before it ran clean.

Order: RPC-2(ffff) -> RPC-55(ServiceStart 0x142EF) -> RPC-52 x14 (RF table)
-> RPC-6 x3 (baseband register writes).  If all survive, continue with the
SETUP->IDLE transition on the now-BRI-seeded receiver.
"""
import glob
import json
import os
import sys
import time

EVID = "/var/lib/nuxel/evidence/opli"
os.makedirs(EVID, exist_ok=True)
LOG = open(EVID + "/e12-out.log", "w", buffering=1)


def log(*a):
    line = " ".join(str(x) for x in a)
    print(line, flush=True)
    LOG.write(line + "\n")


sys.path.insert(0, "/usr/libexec/nuxel")
sys.path.insert(0, "/usr/lib/nuxel/nuxel-gnss")
sys.path.insert(0, "/usr/lib/nuxel/nuxel-orientation")
t0 = time.time()
results = []


def rec(tag, r):
    results.append({"step": tag, "t": round(time.time() - t0, 1), "raw": r})
    log("[%6.1fs] %-22s %s" % (round(time.time() - t0, 1), tag,
                               json.dumps(r)[:1800]))


from nuxel_mcu_owner import tl_session_generation as _tlgen
from nuxel_bbd_tl import build_frame, build_rpc_packet

AUTOBAUD = b"\x80" * 16

# Exact vendor record bytes (gpsd .rodata @ 0x1556e2, verified E-opli-11).
RPC6_A = bytes.fromhex("58f050400200000002000000")
RPC6_B = bytes.fromhex("c8f050400000000001000000")
RPC6_C = bytes.fromhex("40f050408000000080000000")
RPC55 = bytes.fromhex("ef42010000000000000000000000000000000000")
RPC2 = b"\xff\xff"
RPC52_PAIRS = ["0003", "0103", "0203", "0303", "0403", "0702", "0801",
               "0b01", "2501", "2805", "2905", "2a05", "2b05", "2c05"]

FULL_PAYLOAD = (build_rpc_packet(6, RPC6_A) + build_rpc_packet(6, RPC6_B)
                + build_rpc_packet(6, RPC6_C) + build_rpc_packet(55, RPC55)
                + build_rpc_packet(2, RPC2)
                + b"".join(build_rpc_packet(52, bytes.fromhex(h))
                           for h in RPC52_PAIRS))
assert len(FULL_PAYLOAD) == 124, len(FULL_PAYLOAD)

SUBSETS = [
    ("s3_rpc2", build_rpc_packet(2, RPC2)),
    ("s2_rpc55", build_rpc_packet(55, RPC55)),
    ("s4_rpc52x14", b"".join(build_rpc_packet(52, bytes.fromhex(h))
                             for h in RPC52_PAIRS)),
    ("s1_rpc6x3", (build_rpc_packet(6, RPC6_A) + build_rpc_packet(6, RPC6_B)
                   + build_rpc_packet(6, RPC6_C))),
]


def main():
    from nuxel_gnss_transport import SharedOwnerVersionClient
    client = SharedOwnerVersionClient()
    gen = _tlgen()
    log("generation at start: %s" % gen)

    def probe(tag, rid, payload=b"", wait=2.5, expected=None):
        r = client.request_probe(token="e12-%s" % tag, rpc_id=rid,
                                 payload=payload, u16_prefix=False, wait=wait,
                                 firmware_generation=gen,
                                 timeout=wait + 2.0, expected_rpc_id=expected)
        rec(tag, r)
        return r

    def ctrl(tag, state, wait=6.0):
        r = client.request_init(token="e12-%s" % tag, seq=0, wire=b"",
                                meif_msg_id=3, ctrl_state=state,
                                firmware_generation=gen, timeout=wait + 3.0,
                                wait=wait)
        rec(tag, r)
        return r

    # Baseline: transport + MEIF app alive on this generation?
    h = probe("health", 1, b"", expected=4)
    if not (h.get("correlated") and h.get("response_observed")):
        log("ABORT: baseline health failed; generation unusable")
        json.dump({"gen_start": gen, "aborted": True, "results": results},
                  open(EVID + "/e12-results.json", "w"), indent=1)
        return

    dead_at = None
    for name, payload in SUBSETS:
        wire = AUTOBAUD + build_frame(3, payload, 0)
        r = client.request_raw(token="e12-%s" % name, wire=wire, wait=5.0,
                               firmware_generation=gen, timeout=7.5)
        rec(name, r)
        alive = probe("alive_after_%s" % name, 1, b"", expected=4, wait=2.0)
        ok = bool(alive.get("correlated") and alive.get("response_observed"))
        log("%s -> MEIF app %s (rpc24_count=%s replies=%d)"
            % (name, "ALIVE" if ok else "DEAD",
               r.get("rpc24_count"), len(r.get("replies") or [])))
        if not ok:
            dead_at = name
            break

    if dead_at is None:
        log("all record families survived; continuing lifecycle on seeded app")
        time.sleep(0.5)
        ctrl("ctrl_setup", 0x01)
        time.sleep(0.5)
        ctrl("ctrl_idle", 0x04)

    gen_end = _tlgen()
    log("generation at end: %s" % gen_end)
    if gen_end != gen:
        log("WARNING: firmware generation changed mid-run")
    for p in sorted(glob.glob("/run/nuxel-ssp-bridge/gnss-rx-*.bin")):
        try:
            st = os.stat(p)
            if st.st_mtime >= t0 - 5:
                data = open(p, "rb").read()
                log("rx-capture %s size=%d hex=%s"
                    % (p, len(data), data[:160].hex()))
        except OSError:
            pass
    json.dump({"gen_start": gen, "gen_end": gen_end, "dead_at": dead_at,
               "results": results},
              open(EVID + "/e12-results.json", "w"), indent=1)
    log("E-opli-12 DONE at +%.1fs (dead_at=%s)" % (time.time() - t0, dead_at))


if __name__ == "__main__":
    main()
