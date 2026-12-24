#!/usr/bin/env python3
"""E-opli-14: MEIF SETUP first, then the BRI startup records.

Established so far (E-opli-11..13): RPC-2/RPC-55/RPC-6 are inert fire-and-forget;
the RPC-52 x14 RF-config family makes patch_transport_mgr time out (~20-25 s)
and assert at line 232 (args vary: (54,1), (54,40), (56,2); arg4=0x904e00
constant), killing the MEIF app.  Priming via RPC-6 did not help; the ASIC
never answers the RF write.

Hypothesis here: the baseband is only powered/clocked in MEIF state SETUP, so
the vendor BRI records must land AFTER a SETUP transition.  Sequence on one
fresh generation:
  health -> CONTROL SETUP(1) -> raw RPC-6 x3 -> alive probe
  -> raw RPC-52 x14 -> 25 s delayed-storm window -> rx dump -> alive probe
  -> if alive: CONTROL IDLE(4)  (BAM A moment of truth).
"""
import glob
import json
import os
import sys
import time

EVID = "/var/lib/nuxel/evidence/opli"
os.makedirs(EVID, exist_ok=True)
LOG = open(EVID + "/e14-out.log", "w", buffering=1)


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
        r = client.request_probe(token="e14-%s" % tag, rpc_id=rid,
                                 payload=payload, u16_prefix=False, wait=wait,
                                 firmware_generation=gen,
                                 timeout=wait + 2.0, expected_rpc_id=expected)
        rec(tag, r)
        return r

    def ctrl(tag, state, wait=6.0):
        r = client.request_init(token="e14-%s" % tag, seq=0, wire=b"",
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
                  open(EVID + "/e14-results.json", "w"), indent=1)
        return

    # 1. MEIF SETUP first: power/clock the baseband.
    ctrl("ctrl_setup", 0x01)
    time.sleep(1.0)
    if not alive("after_setup"):
        rx_dump("post_setup_death")
        json.dump({"gen_start": gen, "dead_at": "setup", "results": results},
                  open(EVID + "/e14-results.json", "w"), indent=1)
        return

    # 2. Baseband register priming.
    wire6 = AUTOBAUD + build_frame(
        3, build_rpc_packet(6, RPC6_A) + build_rpc_packet(6, RPC6_B)
        + build_rpc_packet(6, RPC6_C), 0)
    rec("rpc6x3", client.request_raw(token="e14-rpc6x3", wire=wire6,
                                     wait=5.0, firmware_generation=gen,
                                     timeout=7.5))
    if not alive("after_rpc6"):
        rx_dump("post_rpc6_death")
        json.dump({"gen_start": gen, "dead_at": "rpc6x3", "results": results},
                  open(EVID + "/e14-results.json", "w"), indent=1)
        return

    # 3. RF table seed; delayed storm window.
    wire52 = AUTOBAUD + build_frame(
        4, b"".join(build_rpc_packet(52, bytes.fromhex(h))
                     for h in RPC52_PAIRS), 0)
    rec("rpc52x14_after_setup", client.request_raw(
        token="e14-rpc52x14", wire=wire52, wait=5.0,
        firmware_generation=gen, timeout=7.5))
    log("waiting 25 s for the delayed patch_transport_mgr storm window...")
    time.sleep(25.0)
    rx_dump("post_rpc52")
    if not alive("after_rpc52"):
        json.dump({"gen_start": gen, "dead_at": "rpc52x14",
                   "results": results},
                  open(EVID + "/e14-results.json", "w"), indent=1)
        return

    # 4. BAM A: SETUP -> IDLE on the seeded baseband.
    time.sleep(0.5)
    ctrl("ctrl_idle", 0x04)
    rx_dump("post_idle")

    gen_end = _tlgen()
    log("generation at end: %s" % gen_end)
    json.dump({"gen_start": gen, "gen_end": gen_end, "dead_at": None,
               "results": results},
              open(EVID + "/e14-results.json", "w"), indent=1)
    log("E-opli-14 DONE at +%.1fs" % (time.time() - t0))


if __name__ == "__main__":
    main()
