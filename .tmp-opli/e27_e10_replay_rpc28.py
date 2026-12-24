#!/usr/bin/env python3
"""E-opli-27: e10 exact replay on double-fresh state; RPC-28 discrimination.

Evidence driving this experiment:
  - e26 (double-fresh, NO RPC-28): every control transition timed out with zero
    RPC-31 replies.  The MCU still produced TL ACK-class traffic: PASSTHROUGH(10)
    +6 pkt/+72 B, SW_UPLOAD Add-framed +3/+30, AIDING +3/+30, IDLE(4) +9/+108 over
    heartbeat baseline.  RPC-1 probes answered with RPC-4 throughout.
  - e10 (Dec 23 morning, working gen): health -> RPC-28 payload \\x01 (no reply,
    timeout) -> SETUP(1) => STATE_REPORT(current=1, requested=1, rx_serial=1) +
    provisional control ACK; IDLE(4) => MEIF error 0x8000 "GPS BB not responding".

H27a: RPC-28 starts/registers the navigation application on the MCU; without it
  RPC-30 records reach the RPC engine but no MEIF app reply is ever generated.
H27b: e10's working state was simply a healthier post-boot ordering that the
  power cycle + bridge restart reproduces only when RPC-28 (or its effect) runs.

Sequence: pre-health+sensors -> POWER CYCLE -> recovery loop -> BRIDGE RESTART ->
  serial-bearing gen wait -> health probe -> stats snapshot -> RPC-28(\\x01) ->
  stats snapshot -> SETUP(1) [expect STATE_REPORT] -> IDLE(4) [expect 0x8000 or BB]
  -> if SETUP correlated: PASSTHROUGH(10), ON(5), IDLE(4), passive listen 60 s ->
  final health+sensors.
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
LOG = open(EVID + "/e27-out.log", "w", buffering=1)
RAIL = "/sys/devices/virtual/sec/gps/GPS_PWR_EN/value"
ACCEL_RAW = "/sys/class/sensors/accelerometer_sensor/raw_data"
GYRO_RAW = "/sys/class/sensors/gyro_sensor/raw_data"
STATS = "/run/nuxel-ssp-bridge/stats.json"
MEIF_SEQ = "/run/nuxel-mcu/gnss-meif-seq.json"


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
    for p in sorted(now):
        if p in before:
            continue
        data = now[p]
        log("rx[%s] %s size=%d hex=%s"
            % (tag, os.path.basename(p), len(data), data.hex()))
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


def read_text(path):
    try:
        with open(path) as fh:
            return fh.read().strip()
    except OSError:
        return ""


def sensors_streaming():
    a_raw = read_text(ACCEL_RAW)
    g_raw = read_text(GYRO_RAW)
    try:
        a = [int(v) for v in a_raw.split(",")] if a_raw else []
        g = [int(v) for v in g_raw.split(",")] if g_raw else []
        return (any(a) or any(g)), a_raw[:40], g_raw[:40]
    except ValueError:
        return False, a_raw[:40], g_raw[:40]


def serial_bearing_gen(gen):
    parts = str(gen).split(":")
    return len(parts) == 3 and all(p for p in parts)


def stats_snapshot(tag, n=14):
    try:
        d = json.load(open(STATS))
    except (OSError, ValueError):
        log("stats[%s]: unavailable" % tag)
        return
    pkts = d.get("recent_packets", [])[-n:]
    evs = d.get("gnss_events", [])[-6:]
    log("--- stats[%s] tl=%s last_rx_rpc=%s pending=%s ---"
        % (tag, d.get("tl_packets"), d.get("last_rx_rpc"), d.get("pending")))
    for p in pkts:
        log("  pkt seq=%s flags=%s psz=%s ack=%s rack=%s rnack=%s hex=%s"
            % (p.get("seq_id"), p.get("flags"), p.get("payload_size"),
               p.get("ack"), p.get("reliable_ack_seq"),
               p.get("reliable_nack_seq"), p.get("payload_hex", "")[:96]))
    for e in evs:
        log("  ev %s" % json.dumps(e)[:220])


def meif_seq_state(tag):
    try:
        d = json.load(open(MEIF_SEQ))
        log("meif-seq[%s]: %r" % (tag, d))
    except (OSError, ValueError):
        log("meif-seq[%s]: unavailable" % tag)


def main():
    from nuxel_mcu_owner import tl_session_generation as _tlgen
    from nuxel_gnss_transport import SharedOwnerVersionClient, TransportError

    client = SharedOwnerVersionClient()
    gen = _tlgen()
    log("generation: %s  peer_rx baseline: %s  rail=%s sensors=%s"
        % (gen, peer_rx(), read_text(RAIL), sensors_streaming()[0]))
    meif_seq_state("pre")

    def probe(tag, rid=1, payload=b"", wait=2.5, expected=None):
        r = client.request_probe(token="e27-%s" % tag, rpc_id=rid,
                                 payload=payload, u16_prefix=False, wait=wait,
                                 firmware_generation=_tlgen(),
                                 timeout=wait + 2.0, expected_rpc_id=expected)
        rec(tag, r)
        return r

    def ctrl(tag, state, wait=10.0):
        try:
            r = client.request_init(token="e27-%s" % tag, seq=0, wire=b"",
                                    meif_msg_id=3, ctrl_state=state,
                                    firmware_generation=_tlgen(),
                                    timeout=wait + 3.0, wait=wait)
        except TransportError as e:
            r = {"error": str(e)}
        rec(tag, r)
        return r

    # STEP 0 baseline health -----------------------------------------------
    alive = bool(probe("p0_health", expected=4).get("correlated"))
    if not alive:
        log("baseline unhealthy; bridge restart recovery...")
        subprocess.run(["systemctl", "restart", "nuxel-ssp-bridge"], timeout=30)
        deadline = time.time() + 150
        while time.time() < deadline:
            time.sleep(5.0)
            g2 = _tlgen()
            if serial_bearing_gen(g2):
                client = SharedOwnerVersionClient()
                if probe("p0_health_after_restart", expected=4).get("correlated"):
                    alive = True
                    break
        if not alive:
            log("FATAL: baseline never healthy")
            json.dump({"gen": _tlgen(), "aborted": True, "results": results},
                      open(EVID + "/e27-results.json", "w"), indent=1)
            return

    # STEP 1 POWER CYCLE ----------------------------------------------------
    log("=== POWER CYCLE ===")
    read_rail = lambda: read_text(RAIL)
    try:
        with open(RAIL, "w") as fh:
            fh.write("0")
    except OSError as e:
        log("rail off failed: %s" % e)
    time.sleep(2.5)
    try:
        with open(RAIL, "w") as fh:
            fh.write("1")
    except OSError as e:
        log("rail on failed: %s" % e)
    recovered = False
    deadline = time.time() + 150
    polls = 0
    while time.time() < deadline:
        time.sleep(4.0)
        polls += 1
        client = SharedOwnerVersionClient()
        r = probe("pw_poll%d" % polls, wait=2.5, expected=4)
        log("power-cycle poll%d gen=%s alive=%s peer_rx=%s rail=%s"
            % (polls, _tlgen(), bool(r.get("correlated")), peer_rx(), read_rail()))
        if r.get("correlated"):
            recovered = True
            break
    rec("p1_powercycle", {"recovered": recovered, "polls": polls})
    before = rx_dump_new("p1_after_powercycle", {})

    # STEP 2 BRIDGE RESTART --------------------------------------------------
    log("=== BRIDGE RESTART for fresh MEIF RX serial state ===")
    subprocess.run(["systemctl", "restart", "nuxel-ssp-bridge"], timeout=30)
    deadline = time.time() + 150
    new_alive = False
    while time.time() < deadline:
        time.sleep(5.0)
        g2 = _tlgen()
        if serial_bearing_gen(g2):
            client = SharedOwnerVersionClient()
            r = probe("br_poll", wait=2.5, expected=4)
            log("bridge-restart poll gen=%s alive=%s peer_rx=%s"
                % (g2, bool(r.get("correlated")), peer_rx()))
            if r.get("correlated"):
                new_alive = True
                break
    rec("p2_bridge_restart", {"recovered": new_alive, "gen": _tlgen()})
    meif_seq_state("post_restart")
    before = rx_dump_new("p2_after_restart", before)
    stats_snapshot("after_restart")

    # STEP 3 RPC-28 START (e10 exact replay) ---------------------------------
    log("=== RPC-28 start (e10 replay) ===")
    pk = peer_rx()
    r28 = probe("p3_start28", rid=28, payload=b"\x01", wait=4.0)
    log("after rpc28: peer_rx %s -> %s replies=%s"
        % (pk, peer_rx(), len(r28.get("replies") or [])))
    before = rx_dump_new("p3_after_rpc28", before)
    stats_snapshot("after_rpc28")
    time.sleep(0.5)

    # STEP 4 SETUP(1) ---------------------------------------------------------
    pk = peer_rx()
    r_setup = ctrl("p4_ctrl_setup_1", 1, wait=10.0)
    log("after setup: peer_rx %s -> %s state_reports=%s provisional=%s"
        % (pk, peer_rx(), r_setup.get("state_reports"), r_setup.get("provisional")))
    before = rx_dump_new("p4_after_setup", before)
    stats_snapshot("after_setup")
    meif_seq_state("post_setup")

    # STEP 5 IDLE(4) ----------------------------------------------------------
    pk = peer_rx()
    r_idle = ctrl("p5_ctrl_idle_4", 4, wait=10.0)
    log("after idle: peer_rx %s -> %s error=%s state_reports=%s"
        % (pk, peer_rx(), r_idle.get("error"), r_idle.get("state_reports")))
    before = rx_dump_new("p5_after_idle", before)
    stats_snapshot("after_idle")

    setup_worked = bool(r_setup.get("correlated") or r_setup.get("provisional")
                        or r_setup.get("state_reports"))

    # STEP 6 conditional continuation ----------------------------------------
    if setup_worked:
        log("=== SETUP correlated; continuing lifecycle ===")
        pk = peer_rx()
        ctrl("p6_ctrl_passthrough_10", 10, wait=8.0)
        log("after passthrough: peer_rx %s -> %s" % (pk, peer_rx()))
        before = rx_dump_new("p6_after_passthrough", before)
        stats_snapshot("after_passthrough")

        pk = peer_rx()
        ctrl("p7_ctrl_on_5", 5, wait=8.0)
        log("after on: peer_rx %s -> %s" % (pk, peer_rx()))
        before = rx_dump_new("p7_after_on", before)

        # passive listen 60 s for measurement/version stream
        log("=== passive listen 60 s ===")
        deadline = time.time() + 60
        n = 0
        while time.time() < deadline:
            time.sleep(10.0)
            n += 1
            r = probe("passive_poll%d" % n, wait=2.5, expected=4)
            log("passive poll%d alive=%s peer_rx=%s rpc24=%s"
                % (n, bool(r.get("correlated")), peer_rx(), r.get("rpc24_count")))
            before = rx_dump_new("passive%d" % n, before)
        stats_snapshot("after_passive", n=20)

        pk = peer_rx()
        ctrl("p8_ctrl_idle_4_again", 4, wait=10.0)
        log("after idle-again: peer_rx %s -> %s" % (pk, peer_rx()))
        before = rx_dump_new("p8_after_idle2", before)
    else:
        log("=== SETUP silent; RPC-28 hypothesis NOT confirmed by continuation ===")
        # Still try the data channels once on this state for completeness.
        from nuxel_gnss_transaction import RpcRecord, records_to_wire
        jd = None
        try:
            from nuxel_gnss_transaction import verified_jd_records
            wire = records_to_wire(verified_jd_records())
        except Exception as e:
            wire = b"\x08\x04\x02" + b"\x00" * 32
        try:
            r = client.request_init(token="e27-p9_cfgget_7", seq=0, wire=wire,
                                    meif_msg_id=7, firmware_generation=_tlgen(),
                                    timeout=15.0, wait=12.0)
        except TransportError as e:
            r = {"error": str(e)}
        rec("p9_cfgget_7", r)
        before = rx_dump_new("p9_after_cfgget", before)
        stats_snapshot("after_cfgget")

    # STEP 7 final health -----------------------------------------------------
    r_fin = probe("p10_final_health", wait=2.5, expected=4)
    streaming, a_raw, g_raw = sensors_streaming()
    log("final: alive=%s sensors=%s accel=%s gyro=%s peer_rx=%s"
        % (bool(r_fin.get("correlated")), streaming, a_raw, g_raw, peer_rx()))
    rec("p10_final_health", {"alive": bool(r_fin.get("correlated")),
                             "sensors": streaming})
    json.dump({"gen_start": gen, "gen_end": _tlgen(), "results": results},
              open(EVID + "/e27-results.json", "w"), indent=1)
    log("E-opli-27 DONE at +%.1fs" % (time.time() - t0))


if __name__ == "__main__":
    main()
