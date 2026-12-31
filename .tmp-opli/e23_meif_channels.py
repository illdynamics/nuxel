#!/usr/bin/env python3
"""E-opli-23: probe the three untested MEIF dispatch channels on a fresh gen.

Established (e20-e22):
  - MEIF control transitions drive SSI traffic; ON-stick yields periodic
    ASIC-originated `040400000000` heartbeat (~30 s) + peer_rx growth.
  - JD receiver params via msg_id=0x8002 (PASS_THRU_MODE): silent drop, zero
    peer_rx movement -> gate/checksum at vtable+0x118.
  - MCU dispatcher catalog: id 6 = MEIF_CONFIG_SET_MSG (vtable+0xf4),
    id 7 = MEIF_CONFIG_GET_MSG, id 0x10 = MEIF_SW_UPLOAD_MSG (vtable+0x108).

Sequence (fresh gen): health -> SETUP(1) -> ON(5) ->
  P3 CONFIG_GET (id 7, empty wire)      -- does the ASIC/MCU answer a config query?
  P4 CONFIG_SET (id 6, JD 110B wire)    -- receiver params via the config channel
  P5 SW_UPLOAD (id 0x10, Add-framed BRI startup: rpc6x3+rpc55(0x142EF)+rpc2(ffff)
     + rpc52x14 as Add records)         -- measurement-engine upload trigger
  P6 passive 30 s rx capture
  P7 IDLE(4) -> passive 20 s -> final health.
Every step: peer_rx delta, new rx files, app liveness.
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
LOG = open(EVID + "/e23-out.log", "w", buffering=1)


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


def main():
    from nuxel_mcu_owner import tl_session_generation as _tlgen
    from nuxel_gnss_transport import SharedOwnerVersionClient
    from nuxel_gnss_transaction import (RpcRecord, verified_jd_records,
                                        records_to_wire, _method_header)

    state = {"client": None, "gen": None}
    client = SharedOwnerVersionClient()
    gen = _tlgen()
    state["client"], state["gen"] = client, gen

    def probe(tag, wait=2.5):
        r = state["client"].request_probe(
            token="e23-%s" % tag, rpc_id=1, payload=b"", u16_prefix=False,
            wait=wait, firmware_generation=state["gen"], timeout=wait + 2.0,
            expected_rpc_id=4)
        rec(tag, r)
        return bool(r.get("correlated") and r.get("response_observed"))

    def ctrl(tag, state_n, wait=10.0):
        r = state["client"].request_init(
            token="e23-%s" % tag, seq=0, wire=b"", meif_msg_id=3,
            ctrl_state=state_n, firmware_generation=state["gen"],
            timeout=wait + 3.0, wait=wait)
        rec(tag, r)
        return r

    def restart_bridge():
        log("restarting bridge for fresh generation...")
        subprocess.run(["systemctl", "restart", "nuxel-ssp-bridge"], timeout=30)
        deadline = time.time() + 150
        old_gen = state["gen"]
        while time.time() < deadline:
            time.sleep(5.0)
            g = _tlgen()
            if g != old_gen:
                state["gen"] = g
                state["client"] = SharedOwnerVersionClient()
                log("new generation: %s" % g)
                if probe("health_after_restart"):
                    return True
        log("no healthy new generation within 150 s")
        return False

    # P0 --------------------------------------------------------------------
    if not restart_bridge():
        json.dump({"gen": gen, "aborted": True, "results": results},
                  open(EVID + "/e23-results.json", "w"), indent=1)
        return
    before = rx_files()
    pk_prev = peer_rx()[0]

    # P1 SETUP / P2 ON ---------------------------------------------------------
    ctrl("p1_ctrl_setup_1", 1, wait=8.0)
    pk1 = peer_rx()
    log("after setup: peer_rx %s -> %s" % (pk_prev, pk1))
    before = rx_dump_new("p1_after_setup", before)
    ctrl("p2_ctrl_on_5", 5, wait=8.0)
    pk2 = peer_rx()
    log("after on: peer_rx %s -> %s" % (pk1, pk2))
    before = rx_dump_new("p2_after_on", before)

    jd_wire = records_to_wire(verified_jd_records())
    log("jd wire len=%d" % len(jd_wire))

    # Add-framed BRI startup: mirror BBD ids into the Add namespace -----------
    RPC6_A = bytes.fromhex("58f050400200000002000000")
    RPC6_B = bytes.fromhex("c8f050400000000001000000")
    RPC6_C = bytes.fromhex("40f050408000000080000000")
    RPC55_2EF = bytes.fromhex("ef420100000000000000000000000000000000")
    rpc52_rows = ["0003", "0103", "0203", "0303", "0403", "0702", "0801",
                  "0b01", "2501", "2805", "2905", "2a05", "2b05", "2c05"]
    sw_recs = [
        RpcRecord(6, 0x0C, RPC6_A),
        RpcRecord(6, 0x0C, RPC6_B),
        RpcRecord(6, 0x0C, RPC6_C),
        RpcRecord(55 & 0x1F, 0x2E, RPC55_2EF),   # method 23 (55&0x1f), sub 0x2e
        RpcRecord(2, 0x00, b"\xff\xff"),
    ] + [RpcRecord(0x34 & 0x1F, int(r[:2], 16), bytes.fromhex(r[2:]))
         for r in rpc52_rows]                      # method 0x14 (52&0x1f)
    sw_wire = records_to_wire(sw_recs)
    log("sw_upload wire len=%d hex=%s" % (len(sw_wire), sw_wire.hex()))

    def init_msg(tag, msg_id, wire, wait=12.0):
        r = state["client"].request_init(
            token="e23-%s" % tag, seq=0, wire=wire, meif_msg_id=msg_id,
            firmware_generation=state["gen"], timeout=wait + 5.0, wait=wait)
        rec(tag, r)
        pk = peer_rx()
        log("after %s: peer_rx -> %s" % (tag, pk))
        return r

    # P3 CONFIG_GET (id 7) ------------------------------------------------------
    init_msg("p3_config_get_7", 0x07, b"", wait=8.0)
    before = rx_dump_new("p3_after_cfgget", before)

    # P4 CONFIG_SET (id 6) with JD wire ------------------------------------------
    init_msg("p4_config_set_6_jd", 0x06, jd_wire, wait=12.0)
    before = rx_dump_new("p4_after_cfgset", before)

    # P5 SW_UPLOAD (id 0x10) with Add-framed BRI startup --------------------------
    init_msg("p5_swupload_10_bri", 0x10, sw_wire, wait=15.0)
    pk5 = peer_rx()
    log("after sw_upload: peer_rx %s" % (pk5,))
    before = rx_dump_new("p5_after_swupload", before)

    # P6 passive 30 s -------------------------------------------------------------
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

    # P7 IDLE + passive -------------------------------------------------------------
    if died is None:
        ctrl("p7_ctrl_idle_4", 4, wait=10.0)
        pk7 = peer_rx()
        log("after idle: peer_rx %s" % (pk7,))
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
                log(">>> DIED at +%.1fs during post-idle" % died)
                break
            time.sleep(2.0)

    final_alive = probe("final_health") if died is None else False
    json.dump({"gen": state["gen"], "died_at": died, "final_alive": final_alive,
               "results": results}, open(EVID + "/e23-results.json", "w"), indent=1)
    log("DONE died=%s final_alive=%s" % (died, final_alive))


if __name__ == "__main__":
    main()
