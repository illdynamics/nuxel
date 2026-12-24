#!/usr/bin/env python3
"""E-opli-18: blob89 record bisection, instrumented death timing.

E-opli-16/17 established: blob89 (RPC-6x3 + ServiceStart 0x1491B) kills the
MEIF app silently ~7-15 s after delivery -- NO RPC-24 storm (unlike the
blob148/RPC-52 family), and each delivery is accompanied by an unsolicited
async TL record `040400000000` (RPC-4 len-4 zeros).  PASSTHROUGH(10) control
itself times out at the control layer but triggers 4 kernel async packets and
leaves the app alive.

This run on one generation (bridge restart with proper health polling on
death):
  B2: RPC-6 x3 alone            (e13 said inert/ALIVE; reconfirm + rx capture)
  B1: ServiceStart 0x1491B alone (never tested; e12 only tested 0x142EF=inert)
  B3: verbatim blob89, 60 s instrumented window: health poll every 2 s to
      timestamp exact death, rx dump each round, peer_rx deltas.
  If alive after 60 s -> CONTROL IDLE(4), SETUP(1), RPC-30 nav probe.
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
LOG = open(EVID + "/e18-out.log", "w", buffering=1)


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
            return int(m[-1][0]), int(m[-1][1])
    except Exception:
        pass
    return None, None


def main():
    from nuxel_mcu_owner import tl_session_generation as _tlgen
    from nuxel_bbd_tl import build_frame
    from nuxel_gnss_transport import SharedOwnerVersionClient

    state = {"client": None, "gen": None}

    def fresh_client():
        return SharedOwnerVersionClient()

    client = fresh_client()
    gen = _tlgen()
    state["client"], state["gen"] = client, gen
    pk0, by0 = peer_rx()
    log("generation: %s  peer_rx baseline: %s/%s" % (gen, pk0, by0))

    def probe(tag, wait=2.5):
        r = state["client"].request_probe(
            token="e18-%s" % tag, rpc_id=1, payload=b"", u16_prefix=False,
            wait=wait, firmware_generation=state["gen"], timeout=wait + 2.0,
            expected_rpc_id=4)
        rec(tag, r)
        return bool(r.get("correlated") and r.get("response_observed"))

    def ctrl(tag, state_n, wait=8.0):
        r = state["client"].request_init(
            token="e18-%s" % tag, seq=0, wire=b"", meif_msg_id=3,
            ctrl_state=state_n, firmware_generation=state["gen"],
            timeout=wait + 3.0, wait=wait)
        rec(tag, r)
        return r

    def raw(tag, wire, wait):
        r = state["client"].request_raw(
            token="e18-%s" % tag, wire=wire, wait=wait - 2.0,
            firmware_generation=state["gen"], timeout=wait)
        rec(tag, r)
        log("%s: replies=%d rpc24=%s" % (tag, len(r.get("replies") or []),
                                         r.get("rpc24_count")))
        return r

    def restart_bridge():
        log("restarting bridge; polling health until ok (flash ~51 s)...")
        subprocess.run(["systemctl", "restart", "nuxel-ssp-bridge"], timeout=30)
        deadline = time.time() + 120
        old_gen = state["gen"]
        while time.time() < deadline:
            time.sleep(5.0)
            g = _tlgen()
            if g != old_gen:
                state["gen"] = g
                state["client"] = fresh_client()
                pk, by = peer_rx()
                log("new generation: %s (peer_rx %s/%s)" % (g, pk, by))
                if probe("health_after_restart"):
                    return True
        log("no healthy new generation within 120 s")
        return False

    def instrumented_window(tag, seconds):
        """Poll health every 2 s; timestamp death; dump rx each round."""
        died_at = None
        n = 0
        while time.time() - t0 < tag[1] + seconds and n < seconds // 2:
            n += 1
            time.sleep(2.0)
            alive = probe("%s_poll%d" % (tag[0], n), wait=1.5)
            rx_dump("%s_poll%d" % (tag[0], n))
            if not alive and died_at is None:
                died_at = round(time.time() - t0, 1)
                log(">>> MEIF app DIED at +%.1fs during %s" % (died_at, tag[0]))
                break
        pk, by = peer_rx()
        log("peer_rx[%s]: %s/%s" % (tag[0], pk, by))
        return died_at

    if not probe("health"):
        log("ABORT: baseline health failed")
        json.dump({"gen": gen, "aborted": True, "results": results},
                  open(EVID + "/e18-results.json", "w"), indent=1)
        return

    # --- B2: RPC-6 x3 alone ---------------------------------------------
    raw("b2_rpc6x3", AUTOBAUD + build_frame(2, RPC6X3, 1, {1: 2}), 10.0)
    died = instrumented_window(("b2", time.time() - t0), 12)
    alive_b2 = died is None
    log("B2 (RPC-6x3): %s" % ("ALIVE" if alive_b2 else "DEAD at +%s" % died))

    # --- B1: ServiceStart 0x1491B alone ----------------------------------
    if not alive_b2:
        if not restart_bridge():
            return
    raw("b1_servicestart_1491b", AUTOBAUD + build_frame(2, RPC55_91B, 1, {1: 2}), 12.0)
    died = instrumented_window(("b1", time.time() - t0), 20)
    alive_b1 = died is None
    log("B1 (ServiceStart 0x1491B): %s" % ("ALIVE" if alive_b1 else "DEAD at +%s" % died))

    # --- B3: verbatim blob89, 60 s instrumented --------------------------
    if not alive_b1:
        if not restart_bridge():
            return
    raw("b3_blob89_verbatim", BLOB89, 12.0)
    died = instrumented_window(("b3", time.time() - t0), 60)
    alive_b3 = died is None
    log("B3 (blob89 verbatim): %s" % ("ALIVE 60s" if alive_b3 else "DEAD at +%s" % died))

    if alive_b3:
        ctrl("ctrl_idle_4", 4, wait=10.0)
        rx_dump("after_idle")
        time.sleep(2.0)
        probe("alive_after_idle", wait=2.0)
        ctrl("ctrl_setup_1", 1, wait=10.0)
        rx_dump("after_setup")
        # RPC-30 nav probe with empty-ish payload to see if nav path answers
        from nuxel_bbd_tl import build_rpc_packet
        raw("rpc30_nav_probe", AUTOBAUD + build_frame(9, build_rpc_packet(
            30, b"\x2c\x01" + b"\x00" * 8), 0), 8.0)
        rx_dump("after_nav")
        alive = probe("alive_final", wait=2.5)
        log("final MEIF app -> %s" % ("ALIVE" if alive else "DEAD"))

    gen_end = _tlgen()
    log("generation at end: %s (changed=%s)" % (gen_end, gen_end != state["gen"]))
    json.dump({"gen_start": gen, "gen_end": gen_end,
               "b2_alive": alive_b2, "b1_alive": alive_b1, "b3_alive": alive_b3,
               "results": results},
              open(EVID + "/e18-results.json", "w"), indent=1)
    log("E-opli-18 DONE at +%.1fs" % (time.time() - t0))


if __name__ == "__main__":
    main()
