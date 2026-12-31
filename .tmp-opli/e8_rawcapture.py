#!/usr/bin/env python3
"""E-opli-8: fresh generation; capture raw rpc31_hex for START28->IDLE.

Static: RPC-28 Start(1) puts the ME in SETUP; CONTROL IDLE(4) from SETUP
hits the 0x81c470 branch that calls vtable+0x8c and emits error 0x8006 when
the callback status byte is 0.  Capture the raw ERROR frame to compare the
emitted code/operands with that path.
"""
import json, os, sys, time

EVID = "/var/lib/nuxel/evidence/opli"
os.makedirs(EVID, exist_ok=True)
LOG = open(EVID + "/e8-out.log", "w", buffering=1)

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
    log("[%6.1fs] %-18s %s" % (round(time.time() - t0, 1), tag,
                               json.dumps(r)[:1800]))

from nuxel_mcu_owner import tl_session_generation as _tlgen

def main():
    from nuxel_gnss_transport import SharedOwnerVersionClient
    client = SharedOwnerVersionClient()
    gen = _tlgen()
    log("generation at start: %s" % gen)

    def probe(tag, rid, payload=b"", wait=2.5, expected=None):
        r = client.request_probe(token="e8-%s" % tag, rpc_id=rid,
                                 payload=payload, u16_prefix=False, wait=wait,
                                 firmware_generation=gen,
                                 timeout=wait + 2.0, expected_rpc_id=expected)
        rec(tag, r)
        return r

    def ctrl(tag, state, wait=6.0):
        r = client.request_init(token="e8-%s" % tag, seq=0, wire=b"",
                                meif_msg_id=3, ctrl_state=state,
                                firmware_generation=gen, timeout=wait + 3.0,
                                wait=wait)
        rec(tag, r)
        return r

    def ver(tag, wait=5.0):
        r = client.request_version(token="e8-%s" % tag, seq=0,
                                   firmware_generation=gen,
                                   timeout=wait + 3.0, wait=wait)
        rec(tag, r)
        return r

    probe("health", 1, b"", expected=4)
    if _tlgen() != gen:
        log("ABORT: gen changed"); return
    probe("start28", 28, b"\x01", wait=2.5)
    time.sleep(0.5)
    if _tlgen() != gen:
        log("ABORT: gen changed"); return
    # same-state SETUP echo: if state is SETUP this should return STATE_REPORT
    ctrl("ctrl_setup_probe", 0x01)
    time.sleep(0.5)
    if _tlgen() != gen:
        log("ABORT: gen changed"); return
    # IDLE from SETUP (the 0x81c470 branch)
    ctrl("ctrl_idle", 0x04)
    time.sleep(0.5)
    if _tlgen() != gen:
        log("ABORT: gen changed"); return
    ver("version_8002")
    log("generation at end: %s" % _tlgen())
    json.dump({"gen_start": gen, "gen_end": _tlgen(), "results": results},
              open(EVID + "/e8-results.json", "w"), indent=1)
    log("E-opli-8 DONE at +%.1fs" % (time.time() - t0))

if __name__ == "__main__":
    main()
