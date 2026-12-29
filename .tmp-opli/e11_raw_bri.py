#!/usr/bin/env python3
"""E-opli-11: verbatim vendor BRI startup artifact, then MEIF lifecycle.

Fresh generation on the raw-capable bridge (deployed 7e08b0ef).  Sequence:
  health(RPC-1->RPC-4) -> RAW bri_startup_asic_record_4755 (148 B verbatim)
  -> health2 aliveness check -> start28(RPC-28) -> CONTROL SETUP(1)
  -> CONTROL IDLE(4).

E-opli-9 double-framed the artifact inside RPC-30 and silenced MEIF.  This run
puts the complete vendor wire artifact on /dev/ttyBCM byte for byte:
16x 0x80 UART autobaud + B0 00 <seq=3|len=0x7c|flags=0> <RPC-6 x3, RPC-55,
RPC-2, RPC-52 x14> <crc=0x97> B0 01.  Questions: does the GPS baseband answer
it inside the window, and does the MEIF control app survive afterwards?
"""
import glob
import hashlib
import json
import os
import sys
import time

EVID = "/var/lib/nuxel/evidence/opli"
os.makedirs(EVID, exist_ok=True)
LOG = open(EVID + "/e11-out.log", "w", buffering=1)


def log(*a):
    line = " ".join(str(x) for x in a)
    print(line, flush=True)
    LOG.write(line + "\n")


sys.path.insert(0, "/usr/libexec/nuxel")
sys.path.insert(0, "/usr/lib/nuxel/nuxel-gnss")
sys.path.insert(0, "/usr/lib/nuxel/nuxel-orientation")
t0 = time.time()
results = []

# Fallback copy of the verified gpsd .rodata artifact (DTK9 gpsd @ 0x1556e2).
BRI_V94_HEX = (
    "80808080808080808080808080808080"
    "b000037c00060c58f0504002000000"
    "02000000060cc8f050400000000001000000060c40f05040800000008000000"
    "03714ef42010000000000000000000000000000000000"
    "0202ffff340200033402010334020203340203033402040334020702340208013402"
    "0b0134022501340228053402290534022a0534022b0534022c0597b001"
)


def rec(tag, r):
    results.append({"step": tag, "t": round(time.time() - t0, 1), "raw": r})
    log("[%6.1fs] %-18s %s" % (round(time.time() - t0, 1), tag,
                               json.dumps(r)[:2000]))


from nuxel_mcu_owner import tl_session_generation as _tlgen


def get_bri_record():
    try:
        from nuxel_gnss_lifecycle import bri_startup_asic_record_4755
        rec_bytes = bri_startup_asic_record_4755()
        src = "nuxel_gnss_lifecycle.bri_startup_asic_record_4755"
    except Exception as exc:  # noqa: BLE001 - explicit fallback is fine here
        rec_bytes = bytes.fromhex(BRI_V94_HEX)
        src = "embedded-fallback (%r)" % (exc,)
    assert len(rec_bytes) == 148, "artifact length %d != 148" % len(rec_bytes)
    assert rec_bytes[:16] == b"\x80" * 16, "autobaud prefix mismatch"
    log("BRI artifact source=%s len=%d sha256=%s"
        % (src, len(rec_bytes), hashlib.sha256(rec_bytes).hexdigest()[:16]))
    return rec_bytes


def main():
    from nuxel_gnss_transport import SharedOwnerVersionClient
    client = SharedOwnerVersionClient()
    gen = _tlgen()
    log("generation at start: %s" % gen)

    def probe(tag, rid, payload=b"", wait=2.5, expected=None):
        r = client.request_probe(token="e11-%s" % tag, rpc_id=rid,
                                 payload=payload, u16_prefix=False, wait=wait,
                                 firmware_generation=gen,
                                 timeout=wait + 2.0, expected_rpc_id=expected)
        rec(tag, r)
        return r

    def ctrl(tag, state, wait=6.0):
        r = client.request_init(token="e11-%s" % tag, seq=0, wire=b"",
                                meif_msg_id=3, ctrl_state=state,
                                firmware_generation=gen, timeout=wait + 3.0,
                                wait=wait)
        rec(tag, r)
        return r

    probe("health", 1, b"", expected=4)
    wire = get_bri_record()
    r = client.request_raw(token="e11-bri_v94", wire=wire, wait=6.0,
                           firmware_generation=gen, timeout=9.0)
    rec("raw_bri_v94", r)
    # MEIF aliveness after the raw artifact:
    probe("health2", 1, b"", expected=4)
    probe("start28", 28, b"\x01", wait=2.5)
    time.sleep(0.5)
    ctrl("ctrl_setup", 0x01)
    time.sleep(0.5)
    ctrl("ctrl_idle", 0x04)
    gen_end = _tlgen()
    log("generation at end: %s" % gen_end)
    if gen_end != gen:
        log("WARNING: firmware generation changed mid-run")
    # Bridge-side raw RX captures written during this window.
    for p in sorted(glob.glob("/run/nuxel-ssp-bridge/gnss-rx-*.bin")):
        try:
            st = os.stat(p)
            if st.st_mtime >= t0 - 5:
                data = open(p, "rb").read()
                log("rx-capture %s size=%d hex=%s"
                    % (p, len(data), data[:256].hex()))
        except OSError:
            pass
    json.dump({"gen_start": gen, "gen_end": gen_end, "results": results},
              open(EVID + "/e11-results.json", "w"), indent=1)
    log("E-opli-11 DONE at +%.1fs" % (time.time() - t0))


if __name__ == "__main__":
    main()
