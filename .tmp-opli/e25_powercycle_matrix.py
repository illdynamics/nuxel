#!/usr/bin/env python3
"""E-opli-25: POWER-CYCLE fresh MEIF state + full control/data channel matrix.

Justification (e22/e23/e24 + MCU RE):
  - MCU firmware state PERSISTS across bridge restarts; e23/e24 inherited an
    ON-stick state where SETUP/ON are same-state no-ops and every data channel
    (CONFIG_GET id7, CONFIG_SET id6, SW_UPLOAD id0x10) timed out with zero or
    ambiguous SSI activity. Only CONTROL transitions drove peer_rx deltas.
  - MCU receive path RE (ram_image): a593 unstuff -> parse @0x812e3c requires
    len>=8; serial tracking at obj+0xf18 seeded from first frame's next_meif;
    dispatch ONLY when obj+8 != NULL; dispatcher variant selected by obj+4
    (==0xa -> variant1: id3 gated [r5+6]==4, id6, 0x8002, 0x8005 only; else
    variant2 full catalog incl. ids 7/9/0xe/0x10). 0x8002 failure string:
    "Must be in passthrough mode to send passthrough packets stat %d, tran %d".
  - Control frame serial (+4 u16) with constant seq=0 keeps lo-byte stable and
    passes the MCU check; data envelope next_meif=(seq&0xFF00)|((seq+1)&0xFF).
  - GPS_PWR_EN (GPIO145, /sys/devices/virtual/sec/gps/GPS_PWR_EN/value) is a
    plain exported output GPIO; toggling it power-cycles the BCM47752 MCU ->
    fresh obj+4/obj+8/serial state. Never run before.

Sequence: pre-health + sensors -> POWER CYCLE (0->1) -> health recovery loop ->
  RESET(0) -> SETUP(1) [expect ACK+STATE_REPORT] -> PASSTHROUGH(10) ->
  CONFIG_GET(7) seq0/seq1 -> SW_UPLOAD(0x10) Add-framed + raw FE/FC block ->
  TEST_REQUEST(0xe) -> AIDING(9) -> ON(5) passive 45s -> IDLE(4) passive 20s ->
  final health + sensor recheck. Death detection throughout; one bridge-restart
  recovery allowed. RPC-24 assertion => stop traffic, recover, log.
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
LOG = open(EVID + "/e25-out.log", "w", buffering=1)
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
    a = [int(v) for v in read_text(ACCEL_RAW).split(",")] if read_text(ACCEL_RAW) else []
    g = [int(v) for v in read_text(GYRO_RAW).split(",")] if read_text(GYRO_RAW) else []
    try:
        return any(a) or any(g), ",".join(map(str, a)), ",".join(map(str, g))
    except ValueError:
        return False, read_text(ACCEL_RAW), read_text(GYRO_RAW)


def journal_meif_counts():
    try:
        out = subprocess.run(
            ["journalctl", "-u", "nuxel-ssp-bridge", "--no-pager", "-n", "400"],
            capture_output=True, text=True, timeout=15).stdout
        m = re.findall(r"meif_rx_frames=(\d+) meif_dropped=(\d+)", out)
        return m[-1] if m else None
    except Exception:
        return None


def main():
    from nuxel_mcu_owner import tl_session_generation as _tlgen
    from nuxel_gnss_transport import SharedOwnerVersionClient, TransportError
    from nuxel_gnss_transaction import (RpcRecord, verified_jd_records,
                                        records_to_wire)

    client = SharedOwnerVersionClient()
    gen = _tlgen()
    ok_s, a_raw, g_raw = sensors_streaming()
    log("generation: %s  peer_rx baseline: %s  rail=%s  sensors=%s accel=%s gyro=%s"
        % (gen, peer_rx(), read_text(RAIL), ok_s, a_raw[:40], g_raw[:40]))
    log("meif counters pre: %s" % journal_meif_counts())

    def probe(tag, wait=2.5):
        try:
            r = client.request_probe(
                token="e25-%s" % tag, rpc_id=1, payload=b"", u16_prefix=False,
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
                token="e25-%s" % tag, seq=seq, wire=b"", meif_msg_id=3,
                ctrl_state=state_n, firmware_generation=_tlgen(),
                timeout=wait + 3.0, wait=wait)
        except TransportError as e:
            r = {"error": str(e)}
        rec(tag, r)
        return r

    def init_msg(tag, msg_id, wire, seq=0, wait=12.0):
        try:
            r = client.request_init(
                token="e25-%s" % tag, seq=seq, wire=wire, meif_msg_id=msg_id,
                firmware_generation=_tlgen(), timeout=wait + 5.0, wait=wait)
        except TransportError as e:
            r = {"error": str(e)}
        rec(tag, r)
        log("after %s: peer_rx -> %s" % (tag, peer_rx()))
        return r

    # P0 health pre-check ----------------------------------------------------
    alive, rpc24 = probe("p0_health")
    if not alive:
        log("baseline unhealthy; attempting bridge restart recovery...")
        subprocess.run(["systemctl", "restart", "nuxel-ssp-bridge"], timeout=30)
        deadline = time.time() + 150
        while time.time() < deadline:
            time.sleep(5.0)
            g2 = _tlgen()
            if g2 != gen and ":" in g2 and len(g2.split(":")) == 3:
                client = SharedOwnerVersionClient()
                alive, rpc24 = probe("p0_health_after_restart")
                if alive:
                    break
    if not alive:
        log("baseline still unhealthy; aborting without power cycle")
        json.dump({"gen": gen, "aborted": True, "results": results},
                  open(EVID + "/e25-results.json", "w"), indent=1)
        return

    before = rx_files()

    # STEP 1 POWER CYCLE ------------------------------------------------------
    log("=== POWER CYCLE: rail 1 -> 0 (2.5s) -> 1 ===")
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
    while time.time() - t_pw < 150.0:
        polls += 1
        g2 = _tlgen()
        if ":" in g2 and len(g2.split(":")) == 3:
            client = SharedOwnerVersionClient()
        alive, rpc24 = probe("pw_poll%d" % polls, wait=2.0)
        log("power-cycle poll%d gen=%s alive=%s peer_rx=%s rail=%s"
            % (polls, g2, alive, peer_rx(), read_text(RAIL)))
        if alive:
            recovered = True
            break
        time.sleep(3.0)
    rec("p1_powercycle_recovered", {"recovered": recovered, "polls": polls})
    before = rx_dump_new("p1_after_powercycle", before)
    log("meif counters post-powercycle: %s" % journal_meif_counts())

    if not recovered:
        log("no recovery within 150 s; bridge restart attempt...")
        subprocess.run(["systemctl", "restart", "nuxel-ssp-bridge"], timeout=30)
        deadline = time.time() + 150
        while time.time() < deadline:
            time.sleep(5.0)
            g2 = _tlgen()
            if ":" in g2 and len(g2.split(":")) == 3:
                client = SharedOwnerVersionClient()
                alive, rpc24 = probe("pw_restart_poll", wait=2.5)
                if alive:
                    recovered = True
                    break
        rec("p1b_bridge_restart_recovery", {"recovered": recovered})

    # STEP 2 CONTROL RESET(0) --------------------------------------------------
    pk0 = peer_rx()
    ctrl("p2_ctrl_reset_0", 0, seq=0, wait=8.0)
    log("after reset: peer_rx %s -> %s" % (pk0, peer_rx()))
    before = rx_dump_new("p2_after_reset", before)

    # STEP 3 CONTROL SETUP(1) -- expect ACK + STATE_REPORT on fresh MCU --------
    pk1 = peer_rx()
    r_setup = ctrl("p3_ctrl_setup_1", 1, seq=0, wait=10.0)
    log("after setup: peer_rx %s -> %s  state_reports=%s"
        % (pk1, peer_rx(), r_setup.get("state_reports")))
    before = rx_dump_new("p3_after_setup", before)

    # STEP 4 CONTROL PASSTHROUGH(10) -------------------------------------------
    pk2 = peer_rx()
    ctrl("p4_ctrl_passthrough_10", 10, seq=0, wait=8.0)
    log("after passthrough: peer_rx %s -> %s" % (pk2, peer_rx()))
    before = rx_dump_new("p4_after_passthru", before)

    # STEP 5 DATA CONFIG_GET(7): constant vs incrementing serial ---------------
    jd_wire = records_to_wire(verified_jd_records())
    pk3 = peer_rx()
    init_msg("p5a_cfgget_7_seq0", 0x07, jd_wire, seq=0, wait=10.0)
    log("after p5a: peer_rx %s -> %s" % (pk3, peer_rx()))
    before = rx_dump_new("p5a_after_cfgget0", before)

    pk4 = peer_rx()
    init_msg("p5b_cfgget_7_seq1", 0x07, jd_wire, seq=1, wait=10.0)
    log("after p5b: peer_rx %s -> %s" % (pk4, peer_rx()))
    before = rx_dump_new("p5b_after_cfgget1", before)

    init_msg("p5c_cfgget_7_zerowire_seq2", 0x07, bytes.fromhex("000000"),
             seq=2, wait=8.0)
    before = rx_dump_new("p5c_after_cfggetz", before)

    # STEP 6 DATA SW_UPLOAD(0x10): Add-framed + raw FE/FC ESW block ------------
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
    log("sw_upload Add wire len=%d" % len(sw_wire))

    pk5 = peer_rx()
    init_msg("p6a_swupload_addframed_seq3", 0x10, sw_wire, seq=3, wait=12.0)
    log("after p6a: peer_rx %s -> %s" % (pk5, peer_rx()))
    before = rx_dump_new("p6a_after_swadd", before)

    # Raw Bri_EswLoadBlockAndRequestCrc form: 8B header FE|(size+3>>2)-1|FD 4C|addr
    # + data chunk + FC crc request, e0-stuffed (0xe0->e0 02 only).
    def stuff(b):
        out = bytearray()
        for x in b:
            if x == 0xE0:
                out += b"\xe0\x02"
            else:
                out.append(x)
        return bytes(out)

    size = 0x3FC
    # Bri_EswLoadBlockAndRequestCrc header: FE | ((size+3)>>2)-1 | FD 4C | addr u32 LE
    hdr8 = bytes([0xFE, (((size + 3) >> 2) - 1) & 0xFF, 0xFD, 0x4C]) + \
           (0x5FFF0).to_bytes(4, "little")
    raw_block = stuff(hdr8) + stuff(b"\x00" * 64) + stuff(b"\xFC")
    log("raw ESW block wire len=%d hex=%s" % (len(raw_block), raw_block.hex()))
    pk6 = peer_rx()
    init_msg("p6b_swupload_rawesw_seq4", 0x10, raw_block, seq=4, wait=12.0)
    log("after p6b: peer_rx %s -> %s" % (pk6, peer_rx()))
    before = rx_dump_new("p6b_after_swwraw", before)

    # STEP 7 TEST_REQUEST(0xe) + AIDING(9) --------------------------------------
    init_msg("p7a_testreq_e_seq5", 0x0E, jd_wire, seq=5, wait=10.0)
    before = rx_dump_new("p7a_after_testreq", before)
    init_msg("p7b_aiding_9_seq6", 0x09, jd_wire, seq=6, wait=10.0)
    before = rx_dump_new("p7b_after_aiding", before)

    # STEP 8 ON(5) passive + IDLE(4) passive ------------------------------------
    died = None
    pk7 = peer_rx()
    ctrl("p8_ctrl_on_5", 5, seq=0, wait=10.0)
    log("after on: peer_rx %s -> %s" % (pk7, peer_rx()))
    before = rx_dump_new("p8_after_on", before)

    end = time.time() + 45.0
    n = 0
    while time.time() < end:
        n += 1
        alive, rpc24 = probe("p8_poll%d" % n, wait=2.5)
        pk = peer_rx()
        log("passive poll%d alive=%s rpc24=%d peer_rx=%s/%s" % (n, alive, rpc24, pk[0], pk[1]))
        before = rx_dump_new("p8_poll%d" % n, before)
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
        pk8 = peer_rx()
        ctrl("p9_ctrl_idle_4", 4, seq=0, wait=10.0)
        log("after idle: peer_rx %s -> %s" % (pk8, peer_rx()))
        before = rx_dump_new("p9_after_idle", before)
        end = time.time() + 20.0
        n = 0
        while time.time() < end:
            n += 1
            alive, rpc24 = probe("p9_poll%d" % n, wait=2.5)
            pk = peer_rx()
            log("post-idle poll%d alive=%s rpc24=%d peer_rx=%s/%s" % (n, alive, rpc24, pk[0], pk[1]))
            before = rx_dump_new("p9_poll%d" % n, before)
            if not alive:
                died = round(time.time() - t0, 1)
                log(">>> DIED at +%.1fs (post-IDLE)" % died)
                break
            time.sleep(2.0)

    ok_s2, a2, g2r = sensors_streaming()
    final_alive = False
    if died is None:
        final_alive, _ = probe("p10_final_health")
    log("final: alive=%s sensors=%s accel=%s gyro=%s meif_counters=%s"
        % (final_alive, ok_s2, a2[:40], g2r[:40], journal_meif_counts()))
    json.dump({"gen": _tlgen(), "died_at": died, "final_alive": final_alive,
               "recovered_powercycle": recovered, "results": results},
              open(EVID + "/e25-results.json", "w"), indent=1)
    log("DONE died=%s final_alive=%s" % (died, final_alive))


import struct  # used in raw block builder

if __name__ == "__main__":
    main()
