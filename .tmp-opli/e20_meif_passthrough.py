#!/usr/bin/env python3
"""E-opli-20: clean 3-layer MEIF 0x8002 pass-through in SETUP state.

Established:
  - e9's RPC-30 blob148 was a GARBAGE MEIF frame (msg_id 0x0c06, declared len
    0xf058=61528) -> incremental parser wedged waiting for bytes -> control
    silence. NOT a successful pass-through.
  - RPC-30 record contract: data = [u16 LE len][exactly len bytes]; mismatch
    -> rpc_engine.cpp:222 assert -> death (e19).
  - MEIF stack: inner e0-packet (pseq, etype=01, eid, Add wire, crc) inside a
    msg_id envelope; WrapPacketAndSend a5 93/a5 68; chunked as RPC-30 records
    [u16 len][chunk] with reliable per-chunk ACK progression.
  - Prior session: receiver answered 0x8002 in RESET with ERROR 0x1007 -> data
    dispatch reachable. 0x8002 in SETUP never tested.
  - CONTROL PASSTHROUGH(10) pre-seed produced genuine peer SSI traffic
    (+4 pkts/+52B) and app survived (e17).

Run (fresh unseeded gen, no prior RPC-30 this generation):
  P0 health; if unhealthy restart bridge + wait healthy.
  P1 CONTROL SETUP(1) -> expect provisional ACK + STATE_REPORT (e10 baseline).
  P2 request_init(meif_msg_id=0x8002, wire=combo68 Add stream: RPC-6x3 +
     ServiceStart(0x142EF) + RPC-2(ffff), 68 B) -> full frame via RPC-30 chunk.
     Observe ERROR code / ACK / unsolicited rx / peer_rx delta / liveness.
  P3 passive capture + death-aware polling (up to 45 s).
  P4 if alive: CONTROL IDLE(4) wait=12 -> does the GPS BB respond now?
     Then CONTROL ON(5); RPC-1 health; watch receiver-originated rx records.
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
LOG = open(EVID + "/e20-out.log", "w", buffering=1)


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


def rpc(rec_id, data):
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


COMBO68 = (rpc(6, RPC6_A) + rpc(6, RPC6_B) + rpc(6, RPC6_C)
           + rpc(55, RPC55_2EF) + rpc(2, b"\xff\xff"))
assert len(COMBO68) == 68, len(COMBO68)


def rec(tag, r):
    results.append({"step": tag, "t": round(time.time() - t0, 1), "raw": r})
    log("[%6.1fs] %-24s %s" % (round(time.time() - t0, 1), tag,
                               json.dumps(r)[:2000]))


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
            token="e20-%s" % tag, rpc_id=1, payload=b"", u16_prefix=False,
            wait=wait, firmware_generation=state["gen"], timeout=wait + 2.0,
            expected_rpc_id=4)
        rec(tag, r)
        return bool(r.get("correlated") and r.get("response_observed"))

    def ctrl(tag, state_n, wait=10.0):
        r = state["client"].request_init(
            token="e20-%s" % tag, seq=0, wire=b"", meif_msg_id=3,
            ctrl_state=state_n, firmware_generation=state["gen"],
            timeout=wait + 3.0, wait=wait)
        rec(tag, r)
        return r

    def init8002(tag, wire, wait=15.0):
        r = state["client"].request_init(
            token="e20-%s" % tag, seq=0, wire=wire, meif_msg_id=0x8002,
            firmware_generation=state["gen"], timeout=wait + 5.0, wait=wait)
        rec(tag, r)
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

    # P0 health -------------------------------------------------------------
    if not probe("health"):
        log("baseline unhealthy; restarting bridge")
        if not restart_bridge():
            json.dump({"gen": gen, "aborted": True, "results": results},
                      open(EVID + "/e20-results.json", "w"), indent=1)
            return

    before = rx_files()

    # P1 CONTROL SETUP(1) ----------------------------------------------------
    r_setup = ctrl("p1_ctrl_setup_1", 1, wait=10.0)
    pk1, by1 = peer_rx()
    log("after SETUP: peer_rx %s/%s -> %s/%s" % (pk0, by0, pk1, by1))
    before = rx_dump_new("p1_after_setup", before)

    # P2 MEIF 0x8002 pass-through in SETUP ------------------------------------
    r_init = init8002("p2_init_8002_combo68", COMBO68, wait=15.0)
    pk2, by2 = peer_rx()
    log("after init8002: peer_rx %s/%s -> %s/%s" % (pk1, by1, pk2, by2))
    before = rx_dump_new("p2_after_init", before)

    # P3 passive + death-aware window -----------------------------------------
    time.sleep(8.0)  # passive: no polls so every rx file is unsolicited
    before = rx_dump_new("p3_passive", before)
    pk3, by3 = peer_rx()
    log("passive end: peer_rx %s/%s" % (pk3, by3))
    died_at = instrumented("p3", 45.0)

    if died_at is not None:
        json.dump({"gen": _tlgen(), "died_at": died_at,
                   "peer_rx": [pk0, pk1, pk2, pk3], "results": results},
                  open(EVID + "/e20-results.json", "w"), indent=1)
        log("E-opli-20 DONE (app dead) at +%.1fs" % (time.time() - t0))
        return

    # P4 IDLE from SETUP after pass-through ------------------------------------
    pk_before_idle = peer_rx()[0]
    before = rx_files()
    r_idle = ctrl("p4_ctrl_idle_4", 4, wait=12.0)
    pk4, by4 = peer_rx()
    log("after IDLE: peer_rx %s -> %s/%s" % (pk_before_idle, pk4, by4))
    before = rx_dump_new("p4_after_idle", before)

    if probe("p4_alive_after_idle"):
        r_on = ctrl("p4_ctrl_on_5", 5, wait=10.0)
        before = rx_dump_new("p4_after_on", before)
        # watch for receiver-originated records passively
        time.sleep(6.0)
        before = rx_dump_new("p4_passive_watch", before)
        pk5, by5 = peer_rx()
        log("end: peer_rx %s/%s" % (pk5, by5))

    json.dump({"gen": _tlgen(), "peer_rx_seq": [pk0, pk1, pk2, pk3],
               "results": results},
              open(EVID + "/e20-results.json", "w"), indent=1)
    log("E-opli-20 DONE at +%.1fs" % (time.time() - t0))


if __name__ == "__main__":
    main()
