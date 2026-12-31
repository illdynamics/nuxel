#!/usr/bin/env python3
"""E-opli-24: MEIF state RESET + the three untested dispatch channels.

Established (e22/e23):
  - MCU firmware state PERSISTS across bridge restarts (MCU never reboots).
    e23's "fresh gen" inherited e22's ON-stick state -> SETUP/ON were same-state
    no-ops (zero peer_rx delta, no ACK). A true fresh MEIF state needs CONTROL
    RESET(0) (state 0) or an MCU power cycle.
  - request_init(meif_msg_id != 3) requires NON-EMPTY wire (TransportError otherwise).
  - Dispatcher: id 7 -> vtable+0xf8 (CONFIG_GET), id 6 -> +0xf4 (CONFIG_SET),
    id 0x10 -> +0x108 (SW_UPLOAD), id 9 -> +0xfc, id 0xa log-only, id 0xe -> +0x104.

Sequence: health -> RESET(0) -> SETUP(1) [baseline ACK?] ->
  P3 CONFIG_GET(7, zero-len record)   fallback JD wire on error
  P4 CONFIG_SET(6, JD 110B wire)
  P5 SW_UPLOAD(0x10, Add-framed BRI startup 128B: rpc6x3+rpc55(0x142EF)+rpc2(ffff)+rpc52x14)
  P6 passive 30 s -> IDLE(4) [does BB respond now?] -> passive 20 s -> health.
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
LOG = open(EVID + "/e24-out.log", "w", buffering=1)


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


def main():
    from nuxel_mcu_owner import tl_session_generation as _tlgen
    from nuxel_gnss_transport import SharedOwnerVersionClient, TransportError
    from nuxel_gnss_transaction import (RpcRecord, verified_jd_records,
                                        records_to_wire)

    client = SharedOwnerVersionClient()
    gen = _tlgen()
    log("generation: %s  peer_rx baseline: %s" % (gen, peer_rx()))

    def probe(tag, wait=2.5):
        r = client.request_probe(
            token="e24-%s" % tag, rpc_id=1, payload=b"", u16_prefix=False,
            wait=wait, firmware_generation=gen, timeout=wait + 2.0,
            expected_rpc_id=4)
        rec(tag, r)
        return bool(r.get("correlated") and r.get("response_observed"))

    def ctrl(tag, state_n, wait=10.0):
        try:
            r = client.request_init(
                token="e24-%s" % tag, seq=0, wire=b"", meif_msg_id=3,
                ctrl_state=state_n, firmware_generation=gen,
                timeout=wait + 3.0, wait=wait)
        except TransportError as e:
            r = {"error": str(e)}
        rec(tag, r)
        return r

    def init_msg(tag, msg_id, wire, wait=12.0):
        try:
            r = client.request_init(
                token="e24-%s" % tag, seq=0, wire=wire, meif_msg_id=msg_id,
                firmware_generation=gen, timeout=wait + 5.0, wait=wait)
        except TransportError as e:
            r = {"error": str(e)}
        rec(tag, r)
        log("after %s: peer_rx -> %s" % (tag, peer_rx()))
        return r

    if not probe("health"):
        log("baseline unhealthy; aborting")
        json.dump({"gen": gen, "aborted": True, "results": results},
                  open(EVID + "/e24-results.json", "w"), indent=1)
        return
    before = rx_files()

    # P1 RESET(0) -------------------------------------------------------------
    ctrl("p1_ctrl_reset_0", 0, wait=8.0)
    log("after reset: peer_rx %s" % (peer_rx(),))
    before = rx_dump_new("p1_after_reset", before)

    # P2 SETUP(1) baseline ------------------------------------------------------
    ctrl("p2_ctrl_setup_1", 1, wait=8.0)
    log("after setup: peer_rx %s" % (peer_rx(),))
    before = rx_dump_new("p2_after_setup", before)

    jd_wire = records_to_wire(verified_jd_records())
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
    log("sw_upload wire len=%d" % len(sw_wire))

    # P3 CONFIG_GET(7): zero-len record first, JD fallback ----------------------
    r3 = init_msg("p3_config_get_7", 0x07, bytes.fromhex("000000"), wait=8.0)
    if not r3.get("correlated") and "error" in r3:
        r3b = init_msg("p3b_config_get_7_jd", 0x07, jd_wire, wait=8.0)
    before = rx_dump_new("p3_after_cfgget", before)

    # P4 CONFIG_SET(6) with JD wire ---------------------------------------------
    init_msg("p4_config_set_6_jd", 0x06, jd_wire, wait=12.0)
    before = rx_dump_new("p4_after_cfgset", before)

    # P5 SW_UPLOAD(0x10) ----------------------------------------------------------
    init_msg("p5_swupload_10_bri", 0x10, sw_wire, wait=15.0)
    before = rx_dump_new("p5_after_swupload", before)

    # P6 passive 30 s -----------------------------------------------------------------
    died = None
    end = time.time() + 30.0
    n = 0
    while time.time() < end:
        n += 1
        alive = probe("p6_poll%d" % n, wait=2.5)
        pk = peer_rx()
        log("passive poll%d alive=%s peer_rx=%s/%s" % (n, alive, pk[0], pk[1]))
        before = rx_dump_new("p6_poll%d" % n, before)
        if not alive:
            died = round(time.time() - t0, 1)
            log(">>> DIED at +%.1fs" % died)
            break
        time.sleep(2.0)

    # P7 IDLE ------------------------------------------------------------------------
    if died is None:
        ctrl("p7_ctrl_idle_4", 4, wait=10.0)
        log("after idle: peer_rx %s" % (peer_rx(),))
        before = rx_dump_new("p7_after_idle", before)
        end = time.time() + 20.0
        n = 0
        while time.time() < end:
            n += 1
            alive = probe("p7_poll%d" % n, wait=2.5)
            pk = peer_rx()
            log("post-idle poll%d alive=%s peer_rx=%s/%s" % (n, alive, pk[0], pk[1]))
            before = rx_dump_new("p7_poll%d" % n, before)
            if not alive:
                died = round(time.time() - t0, 1)
                log(">>> DIED at +%.1fs post-idle" % died)
                break
            time.sleep(2.0)

    final_alive = probe("final_health") if died is None else False
    json.dump({"gen": gen, "died_at": died, "final_alive": final_alive,
               "results": results}, open(EVID + "/e24-results.json", "w"), indent=1)
    log("DONE died=%s final_alive=%s" % (died, final_alive))


if __name__ == "__main__":
    main()
