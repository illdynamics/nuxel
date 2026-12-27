#!/usr/bin/env python3
"""E-opli-4: minimal justified SETUP -> IDLE transition probe.

Starts from a clean firmware-generation check. Sequence:
  1. health RPC-1 (correlate RPC-4)
  2. START RPC-28(1)  (vendor-supported Start(1))
  3. CONTROL SETUP(1)  (observe same-state STATE_REPORT; establishes true state)
  4. CONTROL IDLE(4)   (the first unverified transition)
  5. version 0x8002    (does IDLE admit the MEIF pass-through message?)
Every step waits for its transaction to close. Aborts if generation changes.
No blind sweeps: only vendor-supported RPC-28 Start(1) and MEIF CONTROL.
"""
import json, os, sys, time

EVID = "/var/lib/nuxel/evidence/opli"
os.makedirs(EVID, exist_ok=True)
LOG = open(EVID + "/e4-out.log", "w", buffering=1)

def log(*a):
    line = " ".join(str(x) for x in a)
    print(line, flush=True)
    LOG.write(line + "\n")

sys.path.insert(0, "/usr/libexec/nuxel")
sys.path.insert(0, "/usr/lib/nuxel/nuxel-gnss")
sys.path.insert(0, "/usr/lib/nuxel/nuxel-orientation")

results = []
t0 = time.time()

def rec(tag, r):
    slim = {k: v for k, v in (r or {}).items()
            if k in ("ok", "correlated", "response_observed", "timed_out",
                     "error", "response_type", "meif_msg_id",
                     "meif_rx_serial", "meif_tx_serial", "meif_nack_code",
                     "meif_nack_reason", "meif_nack_detail",
                     "meif_error_code", "unsupported_message",
                     "state_from", "state_to", "meif_state_current",
                     "meif_state_current_name", "meif_state_requested",
                     "meif_state_requested_name", "state_reports",
                     "app_reply_count", "rpc24_count", "replies",
                     "wire_hex", "firmware_generation")}
    slim["t"] = round(time.time() - t0, 1)
    results.append({"step": tag, **slim})
    log("[%6.1fs] %-18s %s" % (slim["t"], tag, json.dumps(slim)))

from nuxel_mcu_owner import tl_session_generation as _tlgen

def main():
    from nuxel_gnss_transport import SharedOwnerVersionClient
    client = SharedOwnerVersionClient()
    gen = _tlgen()
    log("generation at start: %s" % gen)

    def probe(tag, rid, payload=b"", wait=2.5, expected=None):
        r = client.request_probe(token="e4-%s" % tag, rpc_id=rid,
                                 payload=payload, u16_prefix=False, wait=wait,
                                 firmware_generation=gen,
                                 timeout=wait + 2.0, expected_rpc_id=expected)
        rec(tag, r)
        return r

    def ctrl(tag, state, wait=5.0):
        r = client.request_init(token="e4-%s" % tag, seq=0, wire=b"",
                                meif_msg_id=3, ctrl_state=state,
                                firmware_generation=gen, timeout=wait + 3.0,
                                wait=wait)
        rec(tag, r)
        return r

    def ver(tag, wait=5.0):
        r = client.request_version(token="e4-%s" % tag, seq=0,
                                   firmware_generation=gen,
                                   timeout=wait + 3.0, wait=wait)
        rec(tag, r)
        return r

    # 1. health
    probe("health", 1, b"", expected=4)
    if _tlgen() != gen:
        log("ABORT: generation changed after health")
        return
    # 2. vendor-supported Start(1)
    probe("start28", 28, b"\x01", wait=2.5)
    time.sleep(0.3)
    if _tlgen() != gen:
        log("ABORT: generation changed after start28")
        return
    # 3. clean-generation confirmation: request SETUP (same-state echo)
    ctrl("ctrl_setup_confirm", 0x01)
    time.sleep(0.3)
    if _tlgen() != gen:
        log("ABORT: generation changed after ctrl_setup")
        return
    # 4. first unverified transition: IDLE(4)
    ctrl("ctrl_idle", 0x04)
    time.sleep(0.3)
    if _tlgen() != gen:
        log("ABORT: generation changed after ctrl_idle")
        return
    # 5. does IDLE now admit 0x8002?
    ver("version_8002_idle")
    log("generation at end: %s" % _tlgen())
    json.dump({"gen_start": gen, "gen_end": _tlgen(), "results": results},
              open(EVID + "/e4-results.json", "w"), indent=1)
    log("E-opli-4 DONE at +%.1fs" % (time.time() - t0))

if __name__ == "__main__":
    main()
