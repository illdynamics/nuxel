#!/usr/bin/env python3
"""E-opli-21: genuine NV-RAM word-7 read + verified JD parameter programming.

Established (e20):
  - CONTROL SETUP(1) on fresh gen: NO MEIF ACK this session ("init response
    timeout"), but peer_rx 3/42 -> 6/76 (+3 pkts/+34 B) -> SSI activity.
  - request_init(meif_msg_id=0x8002) requires a genuine Add-record stream:
    3-byte bit-packed headers (plen u11 | method u5 in b1, sub in b2).
    combo68 RPC-style bytes failed boundary parsing -> nothing sent.
  - IDLE(4) -> peer_rx +15/+347 B burst; ON(5) -> unsolicited `040400000000`
    record; app alive throughout. ASIC side IS moving; no correlated MEIF
    response reaches the client yet.

Verified native assets (deployed on device):
  - nuxel_rf_subtype.NvRamQueryPlan.pike_full(): Bri_RequestNvRamWord7 full
    ordering = word7(13B) + 0x80 selector word(16B) + word7(9B) x2, each
    0xe0-stuffed; vendor's FIRST genuine ASIC transaction during InitializeAsic.
  - nuxel_gnss_transaction.verified_jd_records(): ten byte-exact JD Add records
    (Session XX capture of the real object-graph walk); records_to_wire() emits
    the 3-byte-header wire stream (110 B).

Run (fresh gen):
  P0 health (restart bridge if unhealthy).
  P1 request_nvram(pike_full) -> does the ASIC answer a BRI NV-RAM read AT ALL?
     (genuine firmware-originated reply = direct baseband-response evidence)
  P2 CONTROL SETUP(1).
  P3 request_init(meif_msg_id=0x8002, wire=JD wire 110 B) -> ProgramReceiver-
     Parameters transaction through the full MEIF/RPC-30 path. Observe ERROR
     code / ACK / STATE_REPORT / unsolicited rx.
  P4 passive + death-aware polling (45 s).
  P5 if alive: CONTROL IDLE(4), ON(5); watch receiver-originated records.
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
LOG = open(EVID + "/e21-out.log", "w", buffering=1)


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
    from nuxel_gnss_transport import SharedOwnerVersionClient
    from nuxel_rf_subtype import NvRamQueryPlan
    from nuxel_gnss_transaction import verified_jd_records, records_to_wire

    state = {"client": None, "gen": None}
    client = SharedOwnerVersionClient()
    gen = _tlgen()
    state["client"], state["gen"] = client, gen
    pk0, by0 = peer_rx()
    log("generation: %s  peer_rx baseline: %s/%s" % (gen, pk0, by0))

    nvram_recs = NvRamQueryPlan.pike_full().serialize()
    jd_wire = records_to_wire(verified_jd_records())
    log("nvram records (%d): %s" % (len(nvram_recs),
                                    [r.hex() for r in nvram_recs]))
    log("jd wire len=%d hex=%s" % (len(jd_wire), jd_wire.hex()))

    def probe(tag, wait=2.5):
        r = state["client"].request_probe(
            token="e21-%s" % tag, rpc_id=1, payload=b"", u16_prefix=False,
            wait=wait, firmware_generation=state["gen"], timeout=wait + 2.0,
            expected_rpc_id=4)
        rec(tag, r)
        return bool(r.get("correlated") and r.get("response_observed"))

    def ctrl(tag, state_n, wait=10.0):
        r = state["client"].request_init(
            token="e21-%s" % tag, seq=0, wire=b"", meif_msg_id=3,
            ctrl_state=state_n, firmware_generation=state["gen"],
            timeout=wait + 3.0, wait=wait)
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
                state["client"] = SharedOwnerVersionClient()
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

    # P0 --------------------------------------------------------------------
    if not probe("health"):
        log("baseline unhealthy; restarting bridge")
        if not restart_bridge():
            json.dump({"gen": gen, "aborted": True, "results": results},
                      open(EVID + "/e21-results.json", "w"), indent=1)
            return

    before = rx_files()
    pk_prev = peer_rx()[0]

    # P1 NV-RAM word-7 (Pike full ordering) ----------------------------------
    r_nv = state["client"].request_nvram(
        token="e21-p1_nvram_word7", seq=0, records=nvram_recs,
        firmware_generation=state["gen"], timeout=15.0)
    rec("p1_nvram_word7", r_nv)
    pk1, by1 = peer_rx()
    log("after nvram: peer_rx %s -> %s/%s" % (pk_prev, pk1, by1))
    time.sleep(6.0)  # passive: genuine replies may lag the document window
    before = rx_dump_new("p1_after_nvram", before)

    # P2 CONTROL SETUP --------------------------------------------------------
    r_setup = ctrl("p2_ctrl_setup_1", 1, wait=10.0)
    pk2, by2 = peer_rx()
    log("after setup: peer_rx %s -> %s/%s" % (pk1, pk2, by2))
    before = rx_dump_new("p2_after_setup", before)

    # P3 JD receiver-parameter programming via MEIF 0x8002 ---------------------
    r_init = state["client"].request_init(
        token="e21-p3_init_jd", seq=0, wire=jd_wire, meif_msg_id=0x8002,
        firmware_generation=state["gen"], timeout=20.0, wait=15.0)
    rec("p3_init_jd_8002", r_init)
    pk3, by3 = peer_rx()
    log("after init: peer_rx %s -> %s/%s" % (pk2, pk3, by3))
    before = rx_dump_new("p3_after_init", before)

    # P4 passive + death-aware -------------------------------------------------
    time.sleep(8.0)
    before = rx_dump_new("p4_passive", before)
    died_at = instrumented("p4", 45.0)

    if died_at is not None:
        json.dump({"gen": _tlgen(), "died_at": died_at,
                   "peer_rx_seq": [pk0, pk1, pk2, pk3], "results": results},
                  open(EVID + "/e21-results.json", "w"), indent=1)
        log("E-opli-21 DONE (app dead) at +%.1fs" % (time.time() - t0))
        return

    # P5 state transitions ------------------------------------------------------
    before = rx_files()
    r_idle = ctrl("p5_ctrl_idle_4", 4, wait=12.0)
    pk4, by4 = peer_rx()
    log("after idle: peer_rx %s -> %s/%s" % (pk3, pk4, by4))
    before = rx_dump_new("p5_after_idle", before)

    if probe("p5_alive_after_idle"):
        r_on = ctrl("p5_ctrl_on_5", 5, wait=10.0)
        pk5, by5 = peer_rx()
        log("after on: peer_rx %s -> %s/%s" % (pk4, pk5, by5))
        before = rx_dump_new("p5_after_on", before)
        time.sleep(6.0)
        before = rx_dump_new("p5_passive_watch", before)
        probe("p5_final_health")

    json.dump({"gen": _tlgen(), "peer_rx_seq": [pk0, pk1, pk2, pk3],
               "results": results},
              open(EVID + "/e21-results.json", "w"), indent=1)
    log("E-opli-21 DONE at +%.1fs" % (time.time() - t0))


if __name__ == "__main__":
    main()
