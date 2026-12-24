#!/usr/bin/env python3
"""E-opli-17: PASSTHROUGH(10) tunnel test + blob89 record bisection with
async-RX attribution.

Facts driving this run (E-opli-16): verbatim blob89 (RPC-6x3 + ServiceStart
0x1491B, no RPC-52 table) produced the FIRST genuine receiver-originated async
RX of the whole operation (peer_rx_packets 3->5, captured record
040400000000 = RPC-4 len-4 zeros), yet MEIF app died ~15 s later with NO
RPC-24 storm -- a different death mode than blob148's patch_transport_mgr
assert.  Reference hardware: lhd owns the ASIC link directly; on S10+ the MCU
firmware fronts it and MEIF state PASSTHROUGH(10) has a dedicated path
(RAM image ~0x81c35e) that was never tested.

One generation, internal bridge restart on death (established recovery):
  health -> peer_rx baseline
  P: CONTROL PASSTHROUGH(10); if accepted -> blob89 verbatim through the
     tunnel + RPC-6x3/ServiceStart records; watch ASIC replies.
  B1: RPC-55 ServiceStart 0x1491B alone (blob89 framing seq=2 flags=1 det=2)
  B2: RPC-6 x3 alone, same envelope
  B3: verbatim blob89 full 89 B, 40 s storm window
Every step: rx file dump (full hex), dmesg peer_rx delta, MCU_REQ_RESP/assert
grep, alive probe.
"""
import glob
import json
import os
import re
import subprocess
import sys
import time

EVID = "/var/lib/nuxel/evidence/opli"
os.makedirs(EVID, exist_ok=True)
LOG = open(EVID + "/e17-out.log", "w", buffering=1)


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

AUTOBAUD = b"\x80" * 16
BLOB89 = bytes.fromhex(
    "80808080808080808080808080808080"
    "b00002400102"
    "060c58f050400200000002000000"
    "060cc8f050400000000001000000"
    "060c40f050408000000080000000"
    "37141b49010000000000000000000000000000000000"
    "09b001")
assert len(BLOB89) == 89, len(BLOB89)
RPC6X3 = (bytes.fromhex("060c58f050400200000002000000")
          + bytes.fromhex("060cc8f050400000000001000000")
          + bytes.fromhex("060c40f050408000000080000000"))
RPC55_91B = bytes.fromhex("3714") + bytes.fromhex(
    "1b49010000000000000000000000000000000000")


def rec(tag, r):
    results.append({"step": tag, "t": round(time.time() - t0, 1), "raw": r})
    log("[%6.1fs] %-24s %s" % (round(time.time() - t0, 1), tag,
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
                % (tag, os.path.basename(p), len(data), data.hex()))
        except OSError:
            pass


def peer_rx():
    try:
        out = subprocess.run(["dmesg"], capture_output=True, text=True,
                             timeout=10).stdout
        m = re.findall(r"peer_rx_packets=(\d+) peer_rx_bytes=(\d+)", out)
        if m:
            pkts, byts = m[-1]
            return int(pkts), int(byts)
    except Exception:
        pass
    return None, None


def kernel_noise(tag):
    try:
        out = subprocess.run(
            ["dmesg"], capture_output=True, text=True, timeout=10).stdout
        lines = [l for l in out.splitlines()
                 if re.search(r"MCU_REQ_RESP|patch_transport|assert|line=", l)]
        log("kmsg[%s] %s" % (tag, " | ".join(lines[-3:]) or "(none)"))
    except Exception:
        pass


def main():
    from nuxel_mcu_owner import tl_session_generation as _tlgen
    from nuxel_bbd_tl import build_frame
    from nuxel_gnss_transport import SharedOwnerVersionClient

    def fresh_client():
        return SharedOwnerVersionClient()

    client = fresh_client()
    gen = _tlgen()
    log("generation at start: %s" % gen)
    pk0, by0 = peer_rx()
    log("peer_rx baseline: packets=%s bytes=%s" % (pk0, by0))

    def probe(tag, wait=2.5):
        r = client.request_probe(token="e17-%s" % tag, rpc_id=1, payload=b"",
                                 u16_prefix=False, wait=wait,
                                 firmware_generation=gen, timeout=wait + 2.0,
                                 expected_rpc_id=4)
        rec(tag, r)
        return bool(r.get("correlated") and r.get("response_observed"))

    def ctrl(tag, state, wait=8.0):
        r = client.request_init(token="e17-%s" % tag, seq=0, wire=b"",
                                meif_msg_id=3, ctrl_state=state,
                                firmware_generation=gen, timeout=wait + 3.0,
                                wait=wait)
        rec(tag, r)
        return r

    def raw(tag, wire, wait):
        r = client.request_raw(token="e17-%s" % tag, wire=wire, wait=wait - 2.0,
                               firmware_generation=gen, timeout=wait)
        rec(tag, r)
        log("%s: replies=%d rpc24=%s" % (tag, len(r.get("replies") or []),
                                         r.get("rpc24_count")))
        return r

    def snapshot(tag):
        pk1, by1 = peer_rx()
        log("peer_rx[%s]: packets=%s bytes=%s (delta %s/%s)"
            % (tag, pk1, by1,
               None if pk0 is None else pk1 - pk0,
               None if by0 is None else by1 - by0))
        rx_dump(tag)
        kernel_noise(tag)

    def restart_bridge():
        nonlocal client, gen, pk0, by0
        log("restarting bridge for fresh generation...")
        subprocess.run(["systemctl", "restart", "nuxel-ssp-bridge"], timeout=30)
        deadline = time.time() + 120
        while time.time() < deadline:
            time.sleep(5.0)
            g = _tlgen()
            if g != gen:
                gen = g
                client = fresh_client()
                pk0, by0 = peer_rx()
                log("new generation: %s (peer_rx baseline %s/%s)" % (gen, pk0, by0))
                return probe("health_after_restart")
        log("bridge restart did not yield a new generation in 120 s")
        return False

    if not probe("health"):
        log("ABORT: baseline health failed")
        json.dump({"gen_start": gen, "aborted": True, "results": results},
                  open(EVID + "/e17-results.json", "w"), indent=1)
        return

    # --- P: PASSTHROUGH(10) tunnel -------------------------------------
    r = ctrl("ctrl_passthrough_10", 10)
    snapshot("passthrough")
    alive = probe("alive_after_passthrough", wait=2.0)
    log("MEIF app after PASSTHROUGH -> %s" % ("ALIVE" if alive else "DEAD"))
    if alive:
        raw("blob89_via_tunnel", BLOB89, 15.0)
        snapshot("blob89_tunnel")
        time.sleep(3.0)
        alive = probe("alive_after_tunnel_blob89", wait=2.0)
        log("MEIF app after tunnel blob89 -> %s" % ("ALIVE" if alive else "DEAD"))

    # --- B1: ServiceStart 0x1491B alone --------------------------------
    if not alive:
        if not restart_bridge():
            return
    wire = AUTOBAUD + build_frame(2, RPC55_91B, 1, {1: 2})
    raw("b1_servicestart_1491b", wire, 12.0)
    snapshot("b1")
    alive = probe("alive_after_b1", wait=2.0)
    log("MEIF app after B1 -> %s" % ("ALIVE" if alive else "DEAD"))

    # --- B2: RPC-6 x3 alone --------------------------------------------
    if not alive:
        if not restart_bridge():
            return
    wire = AUTOBAUD + build_frame(2, RPC6X3, 1, {1: 2})
    raw("b2_rpc6x3", wire, 12.0)
    snapshot("b2")
    alive = probe("alive_after_b2", wait=2.0)
    log("MEIF app after B2 -> %s" % ("ALIVE" if alive else "DEAD"))

    # --- B3: verbatim blob89, storm window ------------------------------
    if not alive:
        if not restart_bridge():
            return
    raw("b3_blob89_verbatim", BLOB89, 40.0)
    snapshot("b3+40s")
    time.sleep(10.0)
    rx_dump("b3+50s")
    pk_end = peer_rx()
    log("peer_rx final: %s" % (pk_end,))
    alive = probe("alive_final", wait=2.0)
    log("MEIF app final -> %s" % ("ALIVE" if alive else "DEAD"))

    gen_end = _tlgen()
    log("generation at end: %s (changed=%s)" % (gen_end, gen_end != gen))
    json.dump({"gen_start": gen, "gen_end": gen_end, "alive_final": alive,
               "peer_rx_baseline": [pk0, by0], "results": results},
              open(EVID + "/e17-results.json", "w"), indent=1)
    log("E-opli-17 DONE at +%.1fs" % (time.time() - t0))


if __name__ == "__main__":
    main()
