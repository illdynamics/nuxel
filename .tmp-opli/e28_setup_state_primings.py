#!/usr/bin/env python3
"""E-opli-28: data-channel priming in LIVE SETUP state; BB-response test.

Evidence driving this experiment (e27):
  - Double-fresh (power cycle + bridge restart) WITHOUT RESET(0) first keeps the
    MEIF application alive: SETUP(1)=>STATE_REPORT{cur=1,req=1}; IDLE(4)=>MEIF error
    0x8000 "GPS BB not responding -- ERR" + STATE_REPORT{cur=1,req=9 ERROR}; PASSTHROUGH(10)
    => msg-0 ACK + STATE_REPORT{cur=0 RESET,req=10}.
  - ROOT CAUSE of e25/e26 silence: RESET(0) commits obj+8:=0 and every later control frame
    hits the current==0 silent gate in GlMe_PeIfImpl's CONTROL handler (ram_image 0x81c17c).
  - Serial regime: wire serials 0,1,2 accepted; 3 rejected NACK reason-0 rx_serial=2. The
    bridge resync formula pins TX low byte at 0 for small rx_serial values.

H28a: With the receiver in SETUP and data channels (CONFIG_GET/SW_UPLOAD/ESW/AIDING) driven,
  the ASIC/baseband gets initialized enough that IDLE(4)'s baseband transaction (T->vtable[0x8c]
  via the IDLE handler @0x81c470) gets a real response instead of CommunicationBreakdown 0x8000.
H28b: Data messages dispatch in SETUP state even though control frames needed obj+8!=0.

Sequence: pre-health -> POWER CYCLE -> recovery -> BRIDGE RESTART -> serial-bearing gen ->
  SETUP(1) confirm -> CONFIG_GET(7) JD wire -> SW_UPLOAD(0x10) Add-framed BRI startup ->
  SW_UPLOAD(0x10) ESW block RpcRecord(6,0x0C,stuffed FE/len/FD4C/addr@0x5FFF0/zeros/FC) ->
  AIDING(9) JD wire -> passive 20 s (post-ESW ASIC emissions?) -> IDLE(4) BB test ->
  PASSTHROUGH(10)/ON(5) serial-regime mapping -> passive 60 s measurement listen -> final health.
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
LOG = open(EVID + "/e28-out.log", "w", buffering=1)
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
                               json.dumps(r)[:2500]))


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


def stats_snapshot(tag, n=10):
    try:
        d = json.load(open(STATS))
    except (OSError, ValueError):
        log("stats[%s]: unavailable" % tag)
        return
    pkts = d.get("recent_packets", [])[-n:]
    log("--- stats[%s] tl=%s last_rx_rpc=%s ---"
        % (tag, d.get("tl_packets"), d.get("last_rx_rpc")))
    for p in pkts:
        if p.get("ack") and not p.get("payload_hex"):
            continue
        log("  pkt seq=%s psz=%s ack=%s rack=%s rnack=%s hex=%s"
            % (p.get("seq_id"), p.get("payload_size"), p.get("ack"),
               p.get("reliable_ack_seq"), p.get("reliable_nack_seq"),
               p.get("payload_hex", "")[:160]))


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

    def probe(tag, rid=1, payload=b"", wait=2.5, expected=None):
        r = client.request_probe(token="e28-%s" % tag, rpc_id=rid,
                                 payload=payload, u16_prefix=False, wait=wait,
                                 firmware_generation=_tlgen(),
                                 timeout=wait + 2.0, expected_rpc_id=expected)
        rec(tag, r)
        return r

    def ctrl(tag, state, wait=10.0):
        try:
            r = client.request_init(token="e28-%s" % tag, seq=0, wire=b"",
                                    meif_msg_id=3, ctrl_state=state,
                                    firmware_generation=_tlgen(),
                                    timeout=wait + 3.0, wait=wait)
        except TransportError as e:
            r = {"error": str(e)}
        rec(tag, r)
        return r

    def init_msg(tag, msg_id, wire, wait=12.0):
        try:
            r = client.request_init(token="e28-%s" % tag, seq=0, wire=wire,
                                    meif_msg_id=msg_id,
                                    firmware_generation=_tlgen(),
                                    timeout=wait + 5.0, wait=wait)
        except TransportError as e:
            r = {"error": str(e)}
        rec(tag, r)
        return r

    # STEP 0 baseline health -----------------------------------------------
    if not bool(probe("p0_health", expected=4).get("correlated")):
        log("baseline unhealthy; bridge restart recovery...")
        subprocess.run(["systemctl", "restart", "nuxel-ssp-bridge"], timeout=30)
        deadline = time.time() + 150
        ok = False
        while time.time() < deadline:
            time.sleep(5.0)
            if serial_bearing_gen(_tlgen()):
                client = SharedOwnerVersionClient()
                if bool(probe("p0_health_after_restart", expected=4).get("correlated")):
                    ok = True
                    break
        if not ok:
            log("FATAL: baseline never healthy")
            json.dump({"gen": _tlgen(), "aborted": True, "results": results},
                      open(EVID + "/e28-results.json", "w"), indent=1)
            return

    # STEP 1 POWER CYCLE ----------------------------------------------------
    log("=== POWER CYCLE ===")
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
        log("power-cycle poll%d gen=%s alive=%s peer_rx=%s"
            % (polls, _tlgen(), bool(r.get("correlated")), peer_rx()))
        if r.get("correlated"):
            recovered = True
            break
    rec("p1_powercycle", {"recovered": recovered, "polls": polls})
    before = rx_dump_new("p1_after_powercycle", {})

    # STEP 2 BRIDGE RESTART --------------------------------------------------
    log("=== BRIDGE RESTART ===")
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

    # STEP 3 SETUP(1) confirm -------------------------------------------------
    pk = peer_rx()
    r_setup = ctrl("p3_ctrl_setup_1", 1, wait=8.0)
    log("after setup: peer_rx %s -> %s state_reports=%s"
        % (pk, peer_rx(), r_setup.get("state_reports")))
    before = rx_dump_new("p3_after_setup", before)
    stats_snapshot("after_setup")
    meif_seq_state("post_setup")

    # STEP 4 CONFIG_GET(7): JD wire -------------------------------------------
    from nuxel_gnss_transaction import RpcRecord, verified_jd_records, \
        records_to_wire
    jd_wire = records_to_wire(verified_jd_records())
    log("JD wire len=%d hex=%s" % (len(jd_wire), jd_wire.hex()))
    pk = peer_rx()
    r_cfg = init_msg("p4_cfgget_7", 7, jd_wire, wait=10.0)
    log("after cfgget: peer_rx %s -> %s" % (pk, peer_rx()))
    before = rx_dump_new("p4_after_cfgget", before)
    stats_snapshot("after_cfgget")

    # STEP 5 SW_UPLOAD(0x10): Add-framed BRI startup stream --------------------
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
    log("SW_UPLOAD wire len=%d" % len(sw_wire))
    pk = peer_rx()
    r_sw = init_msg("p5_swupload_addframed", 0x10, sw_wire, wait=12.0)
    log("after swupload add: peer_rx %s -> %s" % (pk, peer_rx()))
    before = rx_dump_new("p5_after_swadd", before)
    stats_snapshot("after_swadd")

    # STEP 6 SW_UPLOAD(0x10): ESW block ---------------------------------------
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
    r_esw = init_msg("p6_swupload_eswblock", 0x10, esw_wire, wait=12.0)
    log("after swupload esw: peer_rx %s -> %s" % (pk, peer_rx()))
    before = rx_dump_new("p6_after_swwesw", before)
    stats_snapshot("after_esw")

    # STEP 7 AIDING(9): JD wire -------------------------------------------------
    pk = peer_rx()
    r_aid = init_msg("p7_aiding_9", 9, jd_wire, wait=10.0)
    log("after aiding: peer_rx %s -> %s" % (pk, peer_rx()))
    before = rx_dump_new("p7_after_aiding", before)
    stats_snapshot("after_aiding")

    # STEP 8 passive 20 s: post-ESW ASIC emissions ------------------------------
    log("=== passive listen 20 s (post-priming) ===")
    deadline = time.time() + 20
    n = 0
    while time.time() < deadline:
        time.sleep(5.0)
        n += 1
        before = rx_dump_new("pre%d" % n, before)
    log("peer_rx after pre-listen: %s" % peer_rx())

    # STEP 9 IDLE(4): THE BB RESPONSE TEST --------------------------------------
    pk = peer_rx()
    r_idle = ctrl("p9_ctrl_idle_4", 4, wait=12.0)
    log("after idle: peer_rx %s -> %s error=%s state_reports=%s"
        % (pk, peer_rx(), r_idle.get("error"), r_idle.get("state_reports")))
    before = rx_dump_new("p9_after_idle", before)
    stats_snapshot("after_idle")
    meif_seq_state("post_idle")

    # STEP 10 serial-regime mapping: PASSTHROUGH(10), ON(5) ---------------------
    pk = peer_rx()
    r_pt = ctrl("p10_ctrl_passthrough_10", 10, wait=8.0)
    log("after passthrough: peer_rx %s -> %s error=%s state_reports=%s"
        % (pk, peer_rx(), r_pt.get("error"), r_pt.get("state_reports")))
    before = rx_dump_new("p10_after_passthrough", before)
    stats_snapshot("after_passthrough")

    pk = peer_rx()
    r_on = ctrl("p11_ctrl_on_5", 5, wait=8.0)
    log("after on: peer_rx %s -> %s error=%s state_reports=%s"
        % (pk, peer_rx(), r_on.get("error"), r_on.get("state_reports")))
    before = rx_dump_new("p11_after_on", before)
    stats_snapshot("after_on")

    # STEP 12 passive 60 s measurement listen ------------------------------------
    log("=== passive listen 60 s (measurement stream?) ===")
    deadline = time.time() + 60
    n = 0
    while time.time() < deadline:
        time.sleep(10.0)
        n += 1
        r = probe("passive_poll%d" % n, wait=2.5, expected=4)
        log("passive poll%d alive=%s peer_rx=%s rpc24=%s"
            % (n, bool(r.get("correlated")), peer_rx(), r.get("rpc24_count")))
        before = rx_dump_new("passive%d" % n, before)
    stats_snapshot("after_passive", n=16)

    # STEP 13 final health --------------------------------------------------------
    r_fin = probe("p12_final_health", wait=2.5, expected=4)
    streaming, a_raw, g_raw = sensors_streaming()
    log("final: alive=%s sensors=%s accel=%s gyro=%s peer_rx=%s"
        % (bool(r_fin.get("correlated")), streaming, a_raw, g_raw, peer_rx()))
    rec("p12_final_health", {"alive": bool(r_fin.get("correlated")),
                             "sensors": streaming})
    json.dump({"gen_start": gen, "gen_end": _tlgen(), "results": results},
              open(EVID + "/e28-results.json", "w"), indent=1)
    log("E-opli-28 DONE at +%.1fs" % (time.time() - t0))


if __name__ == "__main__":
    main()
