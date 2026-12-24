#!/usr/bin/env python3
"""E-opli-15: RPC-52 pair-level bisection and ASIC response hunt.

Invariant so far (E-opli-11..14): any RPC-52 RF-table frame -> patch_transport_mgr
times out (~20-25 s) -> assert line 232 (arg4=0x904e00 constant, arg2/arg3 vary:
(54,1),(54,40),(56,2),(54,18)) -> MEIF app dead.  SETUP-first and RPC-6 priming
do not help; the ASIC never answers.

This run on one fresh generation:
  health
  -> raw SINGLE pair #1 (34 02 0003), 8 s window, rx dump, alive probe
     [does one write get a response? does one write kill?]
  -> if alive: pairs 2-5 in one frame, 8 s window, rx dump, alive probe
  -> if alive: remaining 9 pairs in one frame, 25 s storm window, rx dump,
     alive probe.
Every received record is dumped raw so an ASIC reply (or NACK) cannot hide.
"""
import glob
import json
import os
import sys
import time

EVID = "/var/lib/nuxel/evidence/opli"
os.makedirs(EVID, exist_ok=True)
LOG = open(EVID + "/e15-out.log", "w", buffering=1)


def log(*a):
    line = " ".join(str(x) for x in a)
    print(line, flush=True)
    LOG.write(line + "\n")


sys.path.insert(0, "/usr/libexec/nuxel")
sys.path.insert(0, "/usr/lib/nuxel/nuxel-gnss")
sys.path.insert(0, "/usr/lib/nuxel/nuxel-orientation")
t0 = time.time()
results = []
_seen_rx = set()


def rec(tag, r):
    results.append({"step": tag, "t": round(time.time() - t0, 1), "raw": r})
    log("[%6.1fs] %-24s %s" % (round(time.time() - t0, 1), tag,
                               json.dumps(r)[:1800]))


from nuxel_mcu_owner import tl_session_generation as _tlgen
from nuxel_bbd_tl import build_frame, build_rpc_packet

AUTOBAUD = b"\x80" * 16
PAIRS = ["0003", "0103", "0203", "0303", "0403", "0702", "0801",
         "0b01", "2501", "2805", "2905", "2a05", "2b05", "2c05"]


def rx_dump(tag):
    for p in sorted(glob.glob("/run/nuxel-ssp-bridge/gnss-rx-*.bin")):
        try:
            st = os.stat(p)
            if st.st_mtime < t0 - 5 or p in _seen_rx:
                continue
            _seen_rx.add(p)
            data = open(p, "rb").read()
            log("rx[%s] %s size=%d hex=%s"
                % (tag, os.path.basename(p), len(data), data[:160].hex()))
        except OSError:
            pass


def alive(tag):
    from nuxel_gnss_transport import SharedOwnerVersionClient
    client = SharedOwnerVersionClient._last or None
    return tag


def main():
    from nuxel_gnss_transport import SharedOwnerVersionClient
    client = SharedOwnerVersionClient()

    def probe(tag, rid, payload=b"", wait=2.5, expected=None):
        r = client.request_probe(token="e15-%s" % tag, rpc_id=rid,
                                 payload=payload, u16_prefix=False, wait=wait,
                                 firmware_generation=gen,
                                 timeout=wait + 2.0, expected_rpc_id=expected)
        rec(tag, r)
        return r

    gen = _tlgen()
    log("generation at start: %s" % gen)

    h = probe("health", 1, b"", expected=4)
    if not (h.get("correlated") and h.get("response_observed")):
        log("ABORT: baseline health failed")
        json.dump({"gen_start": gen, "aborted": True, "results": results},
                  open(EVID + "/e15-results.json", "w"), indent=1)
        return

    def check_alive(tag):
        a = probe("alive_%s" % tag, 1, b"", expected=4, wait=2.0)
        ok = bool(a.get("correlated") and a.get("response_observed"))
        log("%s -> MEIF app %s" % (tag, "ALIVE" if ok else "DEAD"))
        return ok

    stages = [
        ("pair1", PAIRS[0:1], 3, 8.0),
        ("pairs2_5", PAIRS[1:5], 4, 8.0),
        ("pairs6_14", PAIRS[5:14], 5, 25.0),
    ]
    dead_at = None
    for name, ps, seq, wait in stages:
        payload = b"".join(build_rpc_packet(52, bytes.fromhex(h)) for h in ps)
        wire = AUTOBAUD + build_frame(seq, payload, 0)
        r = client.request_raw(token="e15-%s" % name, wire=wire, wait=wait - 2.0,
                               firmware_generation=gen, timeout=wait)
        rec(name, r)
        log("%s: replies=%d rpc24=%d" % (name, len(r.get("replies") or []),
                                         r.get("rpc24_count")))
        time.sleep(max(0.0, wait - 5.0))
        rx_dump(name)
        if not check_alive(name):
            dead_at = name
            break

    gen_end = _tlgen()
    log("generation at end: %s (dead_at=%s)" % (gen_end, dead_at))
    json.dump({"gen_start": gen, "gen_end": gen_end, "dead_at": dead_at,
               "results": results},
              open(EVID + "/e15-results.json", "w"), indent=1)
    log("E-opli-15 DONE at +%.1fs" % (time.time() - t0))


if __name__ == "__main__":
    main()
