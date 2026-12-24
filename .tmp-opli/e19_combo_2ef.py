#!/usr/bin/env python3
"""E-opli-19: blob148-minus-RPC52 combo + ServiceStart order variants.

Established (E-opli-12/13/16/17/18):
  - RPC-6 x3 register writes (0x4050f058/c8/40): inert, app ALIVE.
  - ServiceStart 0x1491B (blob89 id): kills app silently ~5-20 s.
  - ServiceStart 0x142EF (blob148 id): inert, app ALIVE (E-opli-12).
  - RPC-52 RF table: patch_transport_mgr timeout -> assert storm -> death.
  - RPC-2(ffff): inert.
Never tested as a unit: RPC-6x3 + ServiceStart(0x142EF) + RPC-2(ffff) WITHOUT
the fatal RPC-52 table -- i.e. blob148 minus its RF table.

Run (fresh gen, bridge restart w/ health polling on death):
  A: combo frame seq=3 flags=0 (blob148 envelope), payload = rpc6x3 +
     rpc55(0x142EF) + rpc2(ffff) = 68 B.  Passive 15 s capture (NO probes so
     every gnss-rx file is unsolicited), then alive probe; if alive, 30 s
     instrumented window.
  B: order variant -- ServiceStart(0x142EF) frame first, RPC-6x3 frame 5 s
     later; passive capture; alive probe.
  If anything survives -> CONTROL IDLE(4)/SETUP(1) + RPC-30 nav probe.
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
LOG = open(EVID + "/e19-out.log", "w", buffering=1)


def log(*a):
    line = " ".join(str(x) for x in a)
    print(line, flush=True)
    LOG.write(line + "\n")


sys.path.insert(0, "/usr/libexec/nuxel")
sys.path.insert(0, "/usr/lib/nuxel/nuxel-gnss")
sys.path.insert(0, "/usr/lib/nuxel/nuxel-orientation")
t0 = time.time()
results = []

AUTOBAUD = b"\x80" * 16
RPC6_A = bytes.fromhex("58f050400200000002000000")
RPC6_B = bytes.fromhex("c8f050400000000001000000")
RPC6_C = bytes.fromhex("40f050408000000080000000")
RPC55_2EF = bytes.fromhex("ef42010000000000000000000000000000000000")
RPC6X3 = (bytes.fromhex("060c58f050400200000002000000")
          + bytes.fromhex("060cc8f050400000000001000000")
          + bytes.fromhex("060c40f050408000000080000000"))


def rpc(rec_id, data):
    # mirror build_rpc_packet: [id varint-style][len varint-style][data]
    out = bytearray()

    def put(v):
        hi = (v >> 8) & 0x7F
        lo = v & 0xFF
        if hi or lo & 0x80:
            out.append(hi | 0x80)
            out.append(lo)
        else:
            out.append(lo)
    put(rec_id)
    put(len(data))
    out += data
    return bytes(out)


def rec(tag, r):
    results.append({"step": tag, "t": round(time.time() - t0, 1), "raw": r})
    log("[%6.1fs] %-24s %s" % (round(time.time() - t0, 1), tag,
                               json.dumps(r)[:1800]))


def rx_files():
    out = {}
    for p in glob.glob("/run/nuxel-ssp-bridge/gnss-rx-*.bin"):
        try:
            out[p] = open(p, "rb").read()
        except OSError:
            pass
    return out


def rx_dump_new(tag, before):
    now = rx_files()
    new = 0
    for p in sorted(now):
        if p in before:
            continue
        data = now[p]
        log("rx[%s] %s size=%d hex=%s"
            % (tag, os.path.basename(p), len(data), data.hex()))
        new += 1
    if not new:
        log("rx[%s]: (no new files)" % tag)
    return now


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
            token="e19-%s" % tag, rpc_id=1, payload=b"", u16_prefix=False,
            wait=wait, firmware_generation=state["gen"], timeout=wait + 2.0,
            expected_rpc_id=4)
        rec(tag, r)
        return bool(r.get("correlated") and r.get("response_observed"))

    def ctrl(tag, state_n, wait=10.0):
        r = state["client"].request_init(
            token="e19-%s" % tag, seq=0, wire=b"", meif_msg_id=3,
            ctrl_state=state_n, firmware_generation=state["gen"],
            timeout=wait + 3.0, wait=wait)
        rec(tag, r)
        return r

    def raw(tag, wire, wait):
        r = state["client"].request_raw(
            token="e19-%s" % tag, wire=wire, wait=wait - 2.0,
            firmware_generation=state["gen"], timeout=wait)
        rec(tag, r)
        log("%s: replies=%d rpc24=%s" % (tag, len(r.get("replies") or []),
                                         r.get("rpc24_count")))
        return r

    def restart_bridge():
        log("restarting bridge; polling health until ok...")
        subprocess.run(["systemctl", "restart", "nuxel-ssp-bridge"], timeout=30)
        deadline = time.time() + 150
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
        log("no healthy new generation within 150 s")
        return False

    def instrumented(tag, seconds):
        died_at = None
        end = time.time() + seconds
        n = 0
        while time.time() < end:
            n += 1
            alive = probe("%s_poll%d" % (tag, n), wait=1.5)
            if not alive:
                died_at = round(time.time() - t0, 1)
                log(">>> MEIF app DIED at +%.1fs during %s" % (died_at, tag))
                break
            time.sleep(2.0)
        return died_at

    if not probe("health"):
        log("ABORT: baseline health failed")
        json.dump({"gen": gen, "aborted": True, "results": results},
                  open(EVID + "/e19-results.json", "w"), indent=1)
        return

    # --- A: blob148-minus-RPC52 combo ------------------------------------
    payload = (rpc(6, RPC6_A) + rpc(6, RPC6_B) + rpc(6, RPC6_C)
               + rpc(55, RPC55_2EF) + rpc(2, b"\xff\xff"))
    assert len(payload) == 68, len(payload)
    before = rx_files()
    pk_before = peer_rx()
    raw("a_combo_no_rpc52", AUTOBAUD + build_frame(3, payload, 0), 15.0)
    after = rx_dump_new("a+15s_passive", before)
    pk_after = peer_rx()
    log("peer_rx[a]: %s -> %s" % (pk_before, pk_after))
    alive_a = probe("alive_after_a")
    log("A (combo 0x142EF no RPC-52): %s" % ("ALIVE" if alive_a else "DEAD"))

    died = None
    if alive_a:
        died = instrumented("a", 30)
        alive_a = died is None
        log("A instrumented 30 s: %s" % ("ALIVE" if alive_a else "DEAD at +%s" % died))

    # --- B: order variant (ServiceStart first, then RPC-6x3) --------------
    if not alive_a:
        if not restart_bridge():
            return
    before = rx_files()
    raw("b1_servicestart_first", AUTOBAUD + build_frame(5, rpc(55, RPC55_2EF), 0), 8.0)
    time.sleep(5.0)
    raw("b2_rpc6x3_second", AUTOBAUD + build_frame(6, RPC6X3, 0), 10.0)
    rx_dump_new("b_passive", before)
    alive_b = probe("alive_after_b")
    log("B (order variant): %s" % ("ALIVE" if alive_b else "DEAD"))

    survivor = None
    if alive_a:
        survivor = "A"
    elif alive_b:
        survivor = "B"

    if survivor:
        ctrl("ctrl_idle_4", 4)
        rx_dump_new("after_idle", rx_files())
        time.sleep(2.0)
        probe("alive_after_idle")
        ctrl("ctrl_setup_1", 1)
        rx_dump_new("after_setup", rx_files())
        raw("rpc30_nav_probe", AUTOBAUD + build_frame(9, rpc(
            30, b"\x2c\x01" + b"\x00" * 8), 0), 8.0)
        rx_dump_new("after_nav", rx_files())
        alive = probe("alive_final")
        log("final MEIF app -> %s" % ("ALIVE" if alive else "DEAD"))

    gen_end = _tlgen()
    log("generation at end: %s (changed=%s)" % (gen_end, gen_end != state["gen"]))
    json.dump({"gen_start": gen, "gen_end": gen_end, "a_alive": alive_a,
               "b_alive": alive_b, "survivor": survivor, "results": results},
              open(EVID + "/e19-results.json", "w"), indent=1)
    log("E-opli-19 DONE at +%.1fs" % (time.time() - t0))


if __name__ == "__main__":
    main()
