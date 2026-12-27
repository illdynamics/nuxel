#!/usr/bin/env python3
"""E-opli-6: establish the true current state via same-state CONTROL echo.

From E4: CONTROL SETUP(1) got ACK; CONTROL IDLE(4) got ERROR 0x8000.
From E5: CONTROL SETUP(1) now times out. So state != SETUP.
Same-state requests may only echo state. Request IDLE(4) once (read-only
state inquiry: if already IDLE this should echo STATE_REPORT, or ACK).
Also capture raw rpc31_hex on every reply.
"""
import json, os, sys, time

EVID = "/var/lib/nuxel/evidence/opli"
os.makedirs(EVID, exist_ok=True)
LOG = open(EVID + "/e6-out.log", "w", buffering=1)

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

    def ctrl(tag, state, wait=5.0):
        r = client.request_init(token="e6-%s" % tag, seq=0, wire=b"",
                                meif_msg_id=3, ctrl_state=state,
                                firmware_generation=gen, timeout=wait + 3.0,
                                wait=wait)
        rec(tag, r)
        return r

    def ver(tag, wait=5.0):
        r = client.request_version(token="e6-%s" % tag, seq=0,
                                   firmware_generation=gen,
                                   timeout=wait + 3.0, wait=wait)
        rec(tag, r)
        return r

    # If currently IDLE: same-state IDLE should echo state or ACK.
    ctrl("ctrl_idle_observe", 0x04)
    time.sleep(0.3)
    # try a second same-state IDLE to see if the first changed anything
    ctrl("ctrl_idle_observe2", 0x04, wait=4.0)
    time.sleep(0.3)
    # version under IDLE if that is where we are
    ver("version_8002")
    log("generation at end: %s" % _tlgen())
    json.dump({"gen_start": gen, "gen_end": _tlgen(), "results": results},
              open(EVID + "/e6-results.json", "w"), indent=1)
    log("E-opli-6 DONE at +%.1fs" % (time.time() - t0))

if __name__ == "__main__":
    main()
