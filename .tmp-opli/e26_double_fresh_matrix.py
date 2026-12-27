#!/usr/bin/env python3
"""E-opli-26: DOUBLE-FRESH MEIF state (MCU power cycle + bridge restart) + matrix.

Justification (e25):
  - Power cycling GPS_PWR_EN reboots the BCM47752 MCU in <14 s and the live
    bridge re-handshakes without restart (gen unchanged). Fresh MCU: RESET(0),
    SETUP(1) both wire-silent with ZERO peer_rx delta; PASSTHROUGH(10) +5/+54 B.
  - e10's provisional ACK+STATE_REPORT on SETUP occurred when BOTH sides were
    fresh (pre-seed gen). e23 restarted the bridge but MCU persisted ON-stick;
    e25 power-cycled the MCU but kept the stale bridge MEIF RX serial state
    (_gnss_meif_seq persisted per generation, gen unchanged). Hypothesis: the
    bridge drops MCU responses as out-of-order because its RX serial counter is
    stale relative to the rebooted MCU's fresh TX counter.
  - Fix: power-cycle MCU -> recover health -> restart bridge (fresh gen + fresh
    _gnss_meif_seq store) -> wait for serial-bearing healthy gen -> run matrix.

Sequence: pre-health -> POWER CYCLE -> recovery loop -> bridge restart ->
  serial-bearing gen wait -> RESET(0) -> SETUP(1) [expect ACK+STATE_REPORT] ->
  PASSTHROUGH(10) -> CONFIG_GET(7)/CONFIG_SET(6) JD wire -> SW_UPLOAD(0x10)
  Add-framed BRI startup + ESW block as RpcRecord(6,0x0C,stuffed FE/FD4C/addr/FC)
  -> TEST_REQUEST(0xe) -> AIDING(9) -> ON(5) passive 30 s (watch for non-heartbeat
  rx = measurement/version stream) -> IDLE(4) passive 20 s -> final health.
"""
import glob
import json
import os
import re
import struct
import subprocess
import sys
import time

EVID = "/var/lib/nuxel/evidence/opli"
os.makedirs(EVID, exist_ok=True)
LOG = open(EVID + "/e26-out.log", "w", buffering=1)
RAIL = "/sys/devices/virtual/sec/gps/GPS_PWR_EN/value"
ACCEL_RAW = "/sys/class/sensors/accelerometer_sensor/raw_data"
GYRO_RAW = "/sys/class/sensors/gyro_sensor/raw_data"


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
    parts = gen.split(":")
    return len(parts) == 3 and parts[1] != ""


def main():
    from nuxel_mcu_owner import tl_session_generation as _tlgen
    from nuxel_gnss_transport import SharedOwnerVersionClient, TransportError
    from nuxel_gnss_transaction import RpcRecord, verified_jd_records, \
        records_to_wire

    client = SharedOwnerVersionClient()
    gen = _tlgen()
    ok_s, a_raw, g_raw = sensors_streaming()
    log("generation: %s  peer_rx baseline: %s  rail=%s  sensors=%s"
        % (gen, peer_rx(), read_text(RAIL), ok_s))

    def probe(tag, wait=2.5):
        try:
            r = client.request_probe(
                token="e26-%s" % tag, rpc_id=1, payload=b"", u16_prefix=False,
                wait=wait, firmware_generation=_tlgen(), timeout=wait + 2.0,
                expected_rpc_id=4)
        except TransportError as e:
            r = {"error": str(e)}
        rec(tag, r)
        return bool(r.get("correlated") and r.get("response_observed")), \
               int(r.get("rpc24_count") or 0)

    def ctrl(tag, state_n, seq=0, wait=10.0):
        try:
            r = client.request_init(
                token="e26-%s" % tag, seq=seq, wire=b"", meif_msg_id=3,
                ctrl_state=state_n, firmware_generation=_tlgen(),
                timeout=wait + 3.0, wait=wait)
        except TransportError as e:
            r = {"error": str(e)}
        rec(tag, r)
        return r

    def init_msg(tag, msg_id, wire, seq=0, wait=12.0):
        try:
            r = client.request_init(
                token="e26-%s" % tag, seq=seq, wire=wire, meif_msg_id=msg_id,
                firmware_generation=_tlgen(), timeout=wait + 5.0, wait=wait)
        except TransportError as e:
            r = {"error": str(e)}
        rec(tag, r)
        log("after %s: peer_rx -> %s" % (tag, peer_rx()))
        return r

    # P0 pre-health -----------------------------------------------------------
    alive, _ = probe("p0_health")
    if not alive:
        log("baseline unhealthy; bridge restart recovery...")
        subprocess.run(["systemctl", "restart", "nuxel-ssp-bridge"], timeout=30)
        deadline = time.time() + 150
        while time.time() < deadline:
            time.sleep(5.0)
            g2 = _tlgen()
            if serial_bearing_gen(g2):
                client = SharedOwnerVersionClient()
                alive, _ = probe("p0_health_after_restart")
                if alive:
                    break
    before = rx_files()

    # STEP 1 POWER CYCLE -------------------------------------------------------
    log("=== POWER CYCLE ===")
    try:
        with open(RAIL, "w") as fh:
            fh.write("0")
    except OSError as e:
        log("rail write failed: %s" % e)
    time.sleep(2.5)
    try:
        with open(RAIL, "w") as fh:
            fh.write("1")
    except OSError as e:
        log("rail restore failed: %s" % e)
    t_pw = time.time()
    recovered = False
    polls = 0
    while time.time() - t_pw < 90.0:
        polls += 1
        alive, _ = probe("pw_poll%d" % polls, wait=2.0)
        log("power-cycle poll%d gen=%s alive=%s peer_rx=%s"
            % (polls, _tlgen(), alive, peer_rx()))
        if alive:
            recovered = True
            break
        time.sleep(3.0)
    rec("p1_powercycle", {"recovered": recovered, "polls": polls})
    before = rx_dump_new("p1_after_powercycle", before)

    # STEP 2 BRIDGE RESTART (fresh RX serial state + fresh gen) -----------------
    log("=== BRIDGE RESTART for fresh MEIF RX serial state ===")
    old_gen = _tlgen()
    subprocess.run(["systemctl", "restart", "nuxel-ssp-bridge"], timeout=30)
    deadline = time.time() + 150
    new_alive = False
    while time.time() < deadline:
        time.sleep(5.0)
        g2 = _tlgen()
        if serial_bearing_gen(g2):
            client = SharedOwnerVersionClient()
            alive, _ = probe("br_poll", wait=2.5)
            log("bridge-restart poll gen=%s alive=%s peer_rx=%s"
                % (g2, alive, peer_rx()))
            if alive:
                new_alive = True
                break
    rec("p2_bridge_restart", {"recovered": new_alive, "gen": _tlgen()})
    before = rx_dump_new("p2_after_restart", before)

    # STEP 3 CONTROL RESET(0) + SETUP(1) ----------------------------------------
    pk = peer_rx()
    ctrl("p3_ctrl_reset_0", 0, seq=0, wait=8.0)
    log("after reset: peer_rx %s -> %s" % (pk, peer_rx()))
    before = rx_dump_new("p3_after_reset", before)

    pk = peer_rx()
    r_setup = ctrl("p4_ctrl_setup_1", 1, seq=0, wait=10.0)
    log("after setup: peer_rx %s -> %s  state_reports=%s provisional=%s"
        % (pk, peer_rx(), r_setup.get("state_reports"), r_setup.get("provisional")))
    before = rx_dump_new("p4_after_setup", before)

    # STEP 4 PASSTHROUGH(10) -----------------------------------------------------
    pk = peer_rx()
    ctrl("p5_ctrl_passthrough_10", 10, seq=0, wait=8.0)
    log("after passthrough: peer_rx %s -> %s" % (pk, peer_rx()))
    before = rx_dump_new("p5_after_passthru", before)

    # STEP 5 CONFIG_GET(7) + CONFIG_SET(6), JD wire -------------------------------
    jd_wire = records_to_wire(verified_jd_records())
    pk = peer_rx()
    init_msg("p6a_cfgget_7_seq0", 0x07, jd_wire, seq=0, wait=10.0)
    log("after cfgget: peer_rx %s -> %s" % (pk, peer_rx()))
    before = rx_dump_new("p6a_after_cfgget", before)

    pk = peer_rx()
    init_msg("p6b_cfgset_6_seq1", 0x06, jd_wire, seq=1, wait=10.0)
    log("after cfgset: peer_rx %s -> %s" % (pk, peer_rx()))
    before = rx_dump_new("p6b_after_cfgset", before)

    # STEP 6 SW_UPLOAD(0x10): Add-framed BRI startup + ESW block ------------------
    RPC6_A = bytes.fromhex("58f050400200000002000000")
    RPC6_B = bytes.fromhex("c8f050400000000001000000")
    RPC6_C = bytes.fromhex("40f050408000000080000000")
    RPC55_2EF = bytes.fromhex("ef420100000000000000000000000000000000")
    rpc52_rows = ["0003", "0103", "0203", "0303", "0403", "0702", "0801",
                  "0b01", "2501", "2805", "2905", "2a05", "2b05", "2c05"]
    sw_recs = [RpcRecord(6, 0x0C, RPC6_A), RpcRecord(6, 0x0C, RPC6_B),
               RpcRecord(6, 0x0C, RPC6_C), RpcRecord(23, 0x2E, RPC55_2EF),
               RpcRecord(2, 0x00, b"\xff\xff")] + \
              [RpcRecord(0x14, int(r[:2], 16), bytes.fromhex(r[2:]))
               for r in rpc52_rows]
    sw_wire = records_to_wire(sw_recs)

    pk = peer_rx()
    init_msg("p7a_swupload_addframed_seq0", 0x10, sw_wire, seq=0, wait=12.0)
    log("after swupload add: peer_rx %s -> %s" % (pk, peer_rx()))
    before = rx_dump_new("p7a_after_swadd", before)

    # ESW block in Add framing: Bri_EswLoadBlockAndRequestCrc wire bytes stuffed.
    def stuff(b):
        out = bytearray()
        for x in b:
            if x == 0xE0:
                out += b"\xe0\x02"
            else:
                out.append(x)
        return bytes(out)

    size = 0x3FC
    hdr8 = bytes([0xFE, (((size + 3) >> 2) - 1) & 0xFF, 0xFD, 0x4C]) + \
           (0x5FFF0).to_bytes(4, "little")
    esw_block = stuff(hdr8) + stuff(b"\x00" * 64) + stuff(b"\xFC")
    log("ESW block wire len=%d hex=%s" % (len(esw_block), esw_block.hex()))
    esw_wire = records_to_wire([RpcRecord(6, 0x0C, esw_block)])
    pk = peer_rx()
    init_msg("p7b_swupload_eswblock_seq1", 0x10, esw_wire, seq=1, wait=12.0)
    log("after swupload esw: peer_rx %s -> %s" % (pk, peer_rx()))
    before = rx_dump_new("p7b_after_swwesw", before)

    # STEP 7 TEST_REQUEST(0xe) + AIDING(9) ----------------------------------------
    init_msg("p8a_testreq_e_seq2", 0x0E, jd_wire, seq=2, wait=10.0)
    before = rx_dump_new("p8a_after_testreq", before)
    init_msg("p8b_aiding_9_seq3", 0x09, jd_wire, seq=3, wait=10.0)
    before = rx_dump_new("p8b_after_aiding", before)

    # STEP 8 ON(5) passive 30 s + IDLE(4) passive 20 s -----------------------------
    died = None
    pk = peer_rx()
    ctrl("p9_ctrl_on_5", 5, seq=0, wait=10.0)
    log("after on: peer_rx %s -> %s" % (pk, peer_rx()))
    before = rx_dump_new("p9_after_on", before)

    end = time.time() + 30.0
    n = 0
    while time.time() < end:
        n += 1
        alive, rpc24 = probe("p9_poll%d" % n, wait=2.5)
        pk = peer_rx()
        log("passive poll%d alive=%s rpc24=%d peer_rx=%s/%s" % (n, alive, rpc24, pk[0], pk[1]))
        before = rx_dump_new("p9_poll%d" % n, before)
        if not alive:
            died = round(time.time() - t0, 1)
            log(">>> DIED at +%.1fs (post-ON passive)" % died)
            break
        if rpc24 > 0:
            log(">>> RPC-24 assertion; stopping traffic")
            died = round(time.time() - t0, 1)
            break
        time.sleep(2.0)

    if died is None:
        pk = peer_rx()
        ctrl("p10_ctrl_idle_4", 4, seq=0, wait=10.0)
        log("after idle: peer_rx %s -> %s" % (pk, peer_rx()))
        before = rx_dump_new("p10_after_idle", before)
        end = time.time() + 20.0
        n = 0
        while time.time() < end:
            n += 1
            alive, rpc24 = probe("p10_poll%d" % n, wait=2.5)
            pk = peer_rx()
            log("post-idle poll%d alive=%s rpc24=%d peer_rx=%s/%s" % (n, alive, rpc24, pk[0], pk[1]))
            before = rx_dump_new("p10_poll%d" % n, before)
            if not alive:
                died = round(time.time() - t0, 1)
                log(">>> DIED at +%.1fs (post-IDLE)" % died)
                break
            time.sleep(2.0)

    ok_s2, a2, g2r = sensors_streaming()
    final_alive = False
    if died is None:
        final_alive, _ = probe("p11_final_health")
    log("final: alive=%s sensors=%s accel=%s gyro=%s" % (final_alive, ok_s2, a2, g2r))
    json.dump({"gen": _tlgen(), "died_at": died, "final_alive": final_alive,
               "powercycle_recovered": recovered, "restart_recovered": new_alive,
               "results": results},
              open(EVID + "/e26-results.json", "w"), indent=1)
    log("DONE died=%s final_alive=%s" % (died, final_alive))


if __name__ == "__main__":
    main()
