#!/usr/bin/env python3
"""E-opli-22: ON-stick passive capture — does the ASIC stream anything on its own?

Established (e20/e21):
  - MEIF control transitions drive real SSI traffic (SETUP +6 pkts, IDLE +20,
    ON +12) but no correlated wire responses reach the client.
  - RPC-1 health -> RPC-4 `00000000` is firmware-local (peer_rx unmoved).
  - Post-ON unsolicited `040400000000` + peer_rx burst => likely ASIC-originated
    emission (partial BAM A evidence).

This experiment: fresh generation, SETUP(1) -> ON(5), then a LONG passive window
with wide-wait health probes (wait=8) watching for:
  - unsolicited rx records (every non-ACK payload frame lands in /run/.../gnss-rx-*),
  - peer_rx growth trend (ASIC-side SSI activity),
  - RPC-4 reply content changes or delayed correlated records.
Then IDLE(4) + passive 30 s. Decision tree:
  - measurement/version stream appears -> first-light territory;
  - single record then silence -> meas engine not loaded -> pursue MEIF_SW_UPLOAD_MSG.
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
LOG = open(EVID + "/e22-out.log", "w", buffering=1)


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

    state = {"client": None, "gen": None}
    client = SharedOwnerVersionClient()
    gen = _tlgen()
    state["client"], state["gen"] = client, gen

    def probe(tag, wait=2.5):
        r = state["client"].request_probe(
            token="e22-%s" % tag, rpc_id=1, payload=b"", u16_prefix=False,
            wait=wait, firmware_generation=state["gen"], timeout=wait + 2.0,
            expected_rpc_id=4)
        rec(tag, r)
        return bool(r.get("correlated") and r.get("response_observed"))

    def ctrl(tag, state_n, wait=10.0):
        r = state["client"].request_init(
            token="e22-%s" % tag, seq=0, wire=b"", meif_msg_id=3,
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
                pk, by = peer_rx()
                log("new generation: %s (peer_rx %s/%s)" % (g, pk, by))
                if probe("health_after_restart"):
                    return True
        log("no healthy new generation within 150 s")
        return False

    def passive(tag, seconds):
        """Wide-wait polling + rx collection; returns died_at or None."""
        died_at = None
        before = rx_files()
        pk_prev = peer_rx()[0]
        trend = []
        end = time.time() + seconds
        n = 0
        while time.time() < end:
            n += 1
            alive = probe("%s_poll%d" % (tag, n), wait=8.0)
            pk, by = peer_rx()
            trend.append((n, pk, by))
            log("passive[%s] poll%d alive=%s peer_rx=%s/%s (prev_pk=%s)"
                % (tag, n, alive, pk, by, pk_prev))
            before = rx_dump_new("%s_poll%d" % (tag, n), before)
            if not alive:
                died_at = round(time.time() - t0, 1)
                log(">>> MEIF app DIED at +%.1fs during passive[%s]" % (died_at, tag))
                break
            time.sleep(2.0)
        return died_at, trend

    # P0 fresh generation ----------------------------------------------------
    if not restart_bridge():
        json.dump({"gen": gen, "aborted": True, "results": results},
                  open(EVID + "/e22-results.json", "w"), indent=1)
        return
    pk0, by0 = peer_rx()
    log("fresh generation: %s  baseline peer_rx %s/%s" % (state["gen"], pk0, by0))

    # P1 SETUP ----------------------------------------------------------------
    r_setup = ctrl("p1_ctrl_setup_1", 1, wait=10.0)
    pk1, by1 = peer_rx()
    log("after setup: peer_rx %s/%s -> %s/%s" % (pk0, by0, pk1, by1))

    # P2 ON --------------------------------------------------------------------
    r_on = ctrl("p2_ctrl_on_5", 5, wait=10.0)
    pk2, by2 = peer_rx()
    log("after on: peer_rx %s/%s -> %s/%s" % (pk1, by1, pk2, by2))

    # P3 passive ON-stick window ------------------------------------------------
    died1, trend_on = passive("on_stick", 75)

    # P4 IDLE --------------------------------------------------------------------
    r_idle = ctrl("p4_ctrl_idle_4", 4, wait=10.0) if died1 is None else {"skipped": "dead"}
    rec("p4_ctrl_idle_4", r_idle)
    pk3, by3 = peer_rx()
    log("after idle: peer_rx %s/%s" % (pk3, by3))

    # P5 passive after IDLE -------------------------------------------------------
    died2, trend_idle = (None, []) if died1 is not None else passive("post_idle", 30)

    # Final health ------------------------------------------------------------------
    final_alive = probe("final_health") if died2 is None else False
    summary = {
        "gen": state["gen"],
        "peer_rx_baseline": [pk0, by0],
        "after_setup": [pk1, by1],
        "after_on": [pk2, by2],
        "on_stick_trend": trend_on,
        "post_idle_trend": trend_idle,
        "died_at_on_stick": died1,
        "died_at_post_idle": died2,
        "final_alive": final_alive,
    }
    json.dump({"gen": state["gen"], "summary": summary, "results": results},
              open(EVID + "/e22-results.json", "w"), indent=1)
    log("DONE. summary: %s" % json.dumps(summary))


if __name__ == "__main__":
    main()
