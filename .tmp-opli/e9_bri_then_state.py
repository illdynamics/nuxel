#!/usr/bin/env python3
"""E-opli-9: vendor BRI startup BEFORE the Start/IDLE state moves.

Hypothesis (LII): the SETUP->IDLE transition rejects with ERROR 0x8000
"GPS BB not responding" because the GNSS baseband/ESW was never brought up.
The matched gpsd order is bri_startup_asic (ESW/BRI bring-up) then the ME
state moves.  Send the vendor 148-byte BRI startup stream first, then
RPC-28 Start(1), then observe SETUP, then IDLE.
"""
import json, os, sys, time

EVID = "/var/lib/nuxel/evidence/opli"
os.makedirs(EVID, exist_ok=True)
LOG = open(EVID + "/e9-out.log", "w", buffering=1)

def log(*a):
    line = " ".join(str(x) for x in a)
    print(line, flush=True)
    LOG.write(line + "\n")

sys.path.insert(0, "/usr/libexec/nuxel")
sys.path.insert(0, "/usr/lib/nuxel/nuxel-gnss")
sys.path.insert(0, "/usr/lib/nuxel/nuxel-orientation")

import nuxel_bbd_tl as _tl

def _rpc(rid, d):
    return _tl.build_rpc_packet(rid, d)

def startup_v94():
    """Byte-exact gpsd bri_startup_asic 4755 stream (148 B).
    Same builder as E-opli-1 (from nuxel_gnss_lifecycle.bri_startup_asic_record_4755)."""
    from nuxel_gnss_lifecycle import bri_startup_asic_record_4755
    return bri_startup_asic_record_4755()

t0 = time.time()
results = []

def rec(tag, r):
    results.append({"step": tag, "t": round(time.time() - t0, 1), "raw": r})
    log("[%6.1fs] %-18s %s" % (round(time.time() - t0, 1), tag,
                               json.dumps(r)[:1500]))

from nuxel_mcu_owner import tl_session_generation as _tlgen

def main():
    from nuxel_gnss_transport import SharedOwnerVersionClient
    client = SharedOwnerVersionClient()
    gen = _tlgen()
    log("generation at start: %s" % gen)

    def probe(tag, rid, payload=b"", wait=2.5, expected=None):
        r = client.request_probe(token="e9-%s" % tag, rpc_id=rid,
                                 payload=payload, u16_prefix=False, wait=wait,
                                 firmware_generation=gen,
                                 timeout=wait + 2.0, expected_rpc_id=expected)
        rec(tag, r)
        return r

    def ctrl(tag, state, wait=6.0):
        r = client.request_init(token="e9-%s" % tag, seq=0, wire=b"",
                                meif_msg_id=3, ctrl_state=state,
                                firmware_generation=gen, timeout=wait + 3.0,
                                wait=wait)
        rec(tag, r)
        return r

    probe("health", 1, b"", expected=4)
    if _tlgen() != gen:
        log("ABORT: gen changed"); return
    # 1. vendor BRI startup stream (148 B) via RPC-30 with u16 prefix.
    r = client.request_bri(token="e9-bri_v94", seq=0, records=[startup_v94()],
                           rpc_id=30, u16_prefix=True, firmware_generation=gen,
                           timeout=10.0)
    rec("bri_v94", r)
    time.sleep(0.5)
    if _tlgen() != gen:
        log("ABORT: gen changed"); return
    # 2. start28 takes the ME out of RESET into SETUP (state 1).
    probe("start28", 28, b"\x01", wait=2.5)
    time.sleep(0.5)
    if _tlgen() != gen:
        log("ABORT: gen changed"); return
    # 3. same-state SETUP observation (provisional STATE_REPORT expected).
    ctrl("ctrl_setup_probe", 0x01)
    time.sleep(0.5)
    if _tlgen() != gen:
        log("ABORT: gen changed"); return
    # 4. IDLE from SETUP — does the GPS BB respond now?
    ctrl("ctrl_idle", 0x04)
    log("generation at end: %s" % _tlgen())
    json.dump({"gen_start": gen, "gen_end": _tlgen(), "results": results},
              open(EVID + "/e9-results.json", "w"), indent=1)
    log("E-opli-9 DONE at +%.1fs" % (time.time() - t0))

if __name__ == "__main__":
    main()
