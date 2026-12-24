#!/usr/bin/env python3
"""E-opli-16: vendor BRI variant blob89 (gpsd .rodata @0x155689, config+0x3b4==2
branch) sent verbatim on one fresh generation.

blob89 differs from the blob148 used in E-opli-11..15:
  - TL seq=2, flags=0x01 with detail byte 0x02 (vs seq=3 flags=0)
  - RPC-6 x3 identical baseband register writes (0x4050f058/0x4050f0c8/0x4050f040)
  - RPC-55 ServiceStart id 0x0001491B (vs 0x000142EF in blob148)
  - NO RPC-2(ffff), NO RPC-52 RF table -- the record family that killed MEIF
    via patch_transport_mgr transport timeout in E-opli-12..15.

Hypothesis under test: this ASIC revision takes the config+0x3b4==2 startup
branch; blob148's RPC-52 RF table is fatal for it, blob89 is not.

Run: health -> verbatim 89 B raw -> rx dump + RPC-24 count -> alive probe ->
25 s storm window -> dmesg SSI diag delta (rx counter) -> final state.
"""
import glob
import json
import os
import sys
import time

EVID = "/var/lib/nuxel/evidence/opli"
os.makedirs(EVID, exist_ok=True)
LOG = open(EVID + "/e16-out.log", "w", buffering=1)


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

# gpsd .rodata @0x155689, 89 bytes verbatim (autobaud prefix + TL frame).
BLOB89 = bytes.fromhex(
    "80808080808080808080808080808080b00002400102060c58f050400200000002000000060cc8f050400000000001000000060c40f05040800000008000000037141b4901000000000000000000000000000000000009b001")
assert len(BLOB89) == 89, len(BLOB89)


def rec(tag, r):
    results.append({"step": tag, "t": round(time.time() - t0, 1), "raw": r})
    log("[%6.1fs] %-22s %s" % (round(time.time() - t0, 1), tag,
                               json.dumps(r)[:1800]))


def rx_dump(tag):
    for p in sorted(glob.glob("/run/nuxel-ssp-bridge/gnss-rx-*.bin")):
        try:
            st = os.stat(p)
            if st.st_mtime < t0 - 5 or p in _seen_rx:
                continue
            _seen_rx.add(p)
            data = open(p, "rb").read()
            log("rx[%s] %s size=%d hex=%s"
                % (tag, os.path.basename(p), len(data), data[:240].hex()))
        except OSError:
            pass


def ssi_diag():
    try:
        out = os.popen("dmesg | grep 'nuxel diag' | tail -1").read().strip()
        return out.split("] ", 1)[-1] if out else ""
    except OSError:
        return ""


def main():
    from nuxel_mcu_owner import tl_session_generation as _tlgen
    from nuxel_gnss_transport import SharedOwnerVersionClient
    client = SharedOwnerVersionClient()

    gen = _tlgen()
    log("generation at start: %s" % gen)
    d0 = ssi_diag()
    log("ssi diag before: %s" % d0)

    def probe(tag, wait=2.5):
        r = client.request_probe(token="e16-%s" % tag, rpc_id=1, payload=b"",
                                 u16_prefix=False, wait=wait,
                                 firmware_generation=gen, timeout=wait + 2.0,
                                 expected_rpc_id=4)
        rec(tag, r)
        return bool(r.get("correlated") and r.get("response_observed"))

    if not probe("health"):
        log("ABORT: baseline health failed")
        json.dump({"gen_start": gen, "aborted": True, "results": results},
                  open(EVID + "/e16-results.json", "w"), indent=1)
        return

    r = client.request_raw(token="e16-blob89", wire=BLOB89, wait=10.0,
                           firmware_generation=gen, timeout=13.0)
    rec("blob89_verbatim", r)
    log("blob89: replies=%d rpc24_count=%s" % (len(r.get("replies") or []),
                                               r.get("rpc24_count")))
    rx_dump("blob89+10s")

    time.sleep(5.0)
    alive = probe("alive_after_blob89", wait=2.0)
    log("MEIF app -> %s" % ("ALIVE" if alive else "DEAD"))

    # storm window: e11/e12 asserts arrived delayed; watch 25 s.
    time.sleep(20.0)
    rx_dump("blob89+35s")
    d1 = ssi_diag()
    log("ssi diag after: %s" % d1)
    alive2 = probe("alive_final", wait=2.0)
    log("MEIF app final -> %s" % ("ALIVE" if alive2 else "DEAD"))

    gen_end = _tlgen()
    log("generation at end: %s (changed=%s)" % (gen_end, gen_end != gen))
    json.dump({"gen_start": gen, "gen_end": gen_end, "alive": alive2,
               "ssi_diag_before": d0, "ssi_diag_after": d1,
               "results": results},
              open(EVID + "/e16-results.json", "w"), indent=1)
    log("E-opli-16 DONE at +%.1fs" % (time.time() - t0))


if __name__ == "__main__":
    main()
