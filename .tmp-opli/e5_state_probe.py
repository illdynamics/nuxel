#!/usr/bin/env python3
"""E-opli-5: capture raw MEIF replies and observe the true receiver state.

Does not send CONTROL. Sends only the read-only RPC-1 GetState probe and
a same-state CONTROL SETUP(1) observation to see whether SETUP was left.
Captures rpc31_hex raw for every reply.
"""
import json, os, sys, time

EVID = "/var/lib/nuxel/evidence/opli"
os.makedirs(EVID, exist_ok=True)
LOG = open(EVID + "/e5-out.log", "w", buffering=1)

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
                               json.dumps(r)[:1500]))

from nuxel_mcu_owner import tl_session_generation as _tlgen

def main():
    from nuxel_gnss_transport import SharedOwnerVersionClient
    client = SharedOwnerVersionClient()
    gen = _tlgen()
    log("generation at start: %s" % gen)

    def probe(tag, rid, payload=b"", wait=2.5, expected=None):
        r = client.request_probe(token="e5-%s" % tag, rpc_id=rid,
                                 payload=payload, u16_prefix=False, wait=wait,
                                 firmware_generation=gen,
                                 timeout=wait + 2.0, expected_rpc_id=expected)
        rec(tag, r)
        return r

    def ctrl(tag, state, wait=5.0):
        r = client.request_init(token="e5-%s" % tag, seq=0, wire=b"",
                                meif_msg_id=3, ctrl_state=state,
                                firmware_generation=gen, timeout=wait + 3.0,
                                wait=wait)
        rec(tag, r)
        return r

    def ver(tag, wait=5.0):
        r = client.request_version(token="e5-%s" % tag, seq=0,
                                   firmware_generation=gen,
                                   timeout=wait + 3.0, wait=wait)
        rec(tag, r)
        return r

    probe("health", 1, b"", expected=4)
    # re-observe SETUP state via same-state CONTROL(1): expects STATE_REPORT
    ctrl("ctrl_setup_observe", 0x01)
    time.sleep(0.3)
    # probe the receiver state with RPC-1 again
    probe("health_after", 1, b"", expected=4)
    # ask for STATE_REPORT without changing: use a PASSTHROUGH request? No --
    # instead just try version 0x8002 to see if it is still NACKed.
    ver("version_8002")
    log("generation at end: %s" % _tlgen())
    json.dump({"gen_start": gen, "gen_end": _tlgen(), "results": results},
              open(EVID + "/e5-results.json", "w"), indent=1)
    log("E-opli-5 DONE at +%.1fs" % (time.time() - t0))

if __name__ == "__main__":
    main()
