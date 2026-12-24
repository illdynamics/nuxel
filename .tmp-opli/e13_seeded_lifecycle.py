#!/usr/bin/env python3
"""E-opli-13: prime the ASIC, then seed the RF table, then run the lifecycle.

E-opli-12 bisected the vendor BRI startup payload: RPC-2 and RPC-55 are inert;
the RPC-52 x14 RF-config family kills patch_transport_mgr (assert at line 232,
args (54, 40, 0x904e00), delayed ~25 s = transport timeout to a non-responding
ASIC).  E-opli-11's full vendor-order stream died too, but as ONE frame burst.

This run tests the priming hypothesis on one fresh generation:
  health -> RPC-28 start (ASIC power/start attempt)
  -> raw RPC-6 x3 baseband register writes (0x4050f040/58/c8)
  -> raw RPC-52 x14 RF table, then a 25 s delayed-storm wait
  -> aliveness probe; if alive all the way through, SETUP->IDLE on the seeded
     receiver (the BAM A moment of truth).
"""
import glob
import json
import os
import sys
import time

EVID = "/var/lib/nuxel/evidence/opli"
os.makedirs(EVID, exist_ok=True)
LOG = open(EVID + "/e13-out.log", "w", buffering=1)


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
    log("[%6.1fs] %-24s %s" % (round(time.time() - t0, 1), tag,
                               json.dumps(r)[:1800]))


from nuxel_mcu_owner import tl_session_generation as _tlgen
from nuxel_bbd_tl import build_frame, build_rpc_packet

AUTOBAUD = b"\x80" * 16
RPC6_A = bytes.fromhex("58f050400200000002000000")
RPC6_B = bytes.fromhex("c8f050400000000001000000")
RPC6_C = bytes.fromhex("40f050408000000080000000")
RPC52_PAIRS = ["0003", "0103", "0203", "0303", "0403", "0702", "0801",
               "0b01", "2501", "2805", "2905", "2a05", "2b05", "2c05"]


def rx_dump(tag):
    for p in sorted(glob.glob("/run/nuxel-ssp-bridge/gnss-rx-*.bin")):
        try:
            st = os.stat(p)
            if st.st_mtime >= t0 - 5:
                data = open(p, "rb").read()
                log("rx[%s] %s size=%d hex=%s"
                    % (tag, p, len(data), data[:160].hex()))
        except OSError:
            pass


def main():
    from nuxel_gnss_transport import SharedOwnerVersionClient
    client = SharedOwnerVersionClient()
    gen = _tlgen()
    log("generation at start: %s" % gen)

    def probe(tag, rid, payload=b"", wait=2.5, expected=None):
        r = client.request_probe(token="e13-%s" % tag, rpc_id=rid,
                                 payload=payload, u16_prefix=False, wait=wait,
                                 firmware_generation=gen,
                                 timeout=wait + 2.0, expected_rpc_id=expected)
        rec(tag, r)
        return r

    def ctrl(tag, state, wait=6.0):
        r = client.request_init(token="e13-%s" % tag, seq=0, wire=b"",
                                meif_msg_id=3, ctrl_state=state,
                                firmware_generation=gen, timeout=wait + 3.0,
                                wait=wait)
        rec(tag, r)
        return r

    def alive(tag):
        a = probe("alive_%s" % tag, 1, b"", expected=4, wait=2.0)
        ok = bool(a.get("correlated") and a.get("response_observed"))
        log("%s -> MEIF app %s" % (tag, "ALIVE" if ok else "DEAD"))
        return ok

    h = probe("health", 1, b"", expected=4)
    if not (h.get("correlated") and h.get("response_observed")):
        log("ABORT: baseline health failed")
        json.dump({"gen_start": gen, "aborted": True, "results": results},
                  open(EVID + "/e13-results.json", "w"), indent=1)
        return

    # 1. ASIC start attempt via the established RPC-28 endpoint.
    probe("start28", 28, b"\x01", wait=2.5)
    time.sleep(1.0)

    # 2. Baseband register priming: RPC-6 x3 verbatim frame (seq=3, flags=0).
    wire6 = AUTOBAUD + build_frame(
        3, build_rpc_packet(6, RPC6_A) + build_rpc_packet(6, RPC6_B)
        + build_rpc_packet(6, RPC6_C), 0)
    r6 = client.request_raw(token="e13-rpc6x3", wire=wire6, wait=5.0,
                            firmware_generation=gen, timeout=7.5)
    rec("rpc6x3", r6)
    if not alive("after_rpc6"):
        rx_dump("post_rpc6_death")
        json.dump({"gen_start": gen, "dead_at": "rpc6x3", "results": results},
                  open(EVID + "/e13-results.json", "w"), indent=1)
        return

    # 3. RF table seed after priming; then the delayed-storm window.
    wire52 = AUTOBAUD + build_frame(
        4, b"".join(build_rpc_packet(52, bytes.fromhex(h))
                     for h in RPC52_PAIRS), 0)
    r52 = client.request_raw(token="e13-rpc52x14", wire=wire52, wait=5.0,
                             firmware_generation=gen, timeout=7.5)
    rec("rpc52x14_after_priming", r52)
    log("waiting 25 s for the delayed patch_transport_mgr storm window...")
    time.sleep(25.0)
    rx_dump("post_rpc52")
    if not alive("after_rpc52"):
        json.dump({"gen_start": gen, "dead_at": "rpc52x14",
                   "results": results},
                  open(EVID + "/e13-results.json", "w"), indent=1)
        return

    # 4. All survived: run the lifecycle on the seeded receiver (BAM A).
    time.sleep(0.5)
    ctrl("ctrl_setup", 0x01)
    time.sleep(0.5)
    ctrl("ctrl_idle", 0x04)
    rx_dump("post_lifecycle")

    gen_end = _tlgen()
    log("generation at end: %s" % gen_end)
    json.dump({"gen_start": gen, "gen_end": gen_end, "dead_at": None,
               "results": results},
              open(EVID + "/e13-results.json", "w"), indent=1)
    log("E-opli-13 DONE at +%.1fs" % (time.time() - t0))


if __name__ == "__main__":
    main()
