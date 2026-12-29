#!/usr/bin/env python3
"""E-opli-3: Bri_GetOutOfLegacy escape + wire-form discrimination.

Recovered vendor contract (gpsd 0x489b08 GlMeSrdAsicinit::Bri_GetOutOfLegacy):
  state OFF(2)/SLEEP(3): record ff 00 fd 05 55 aa 00 ff fc   (9B)
  state SETUP(1):        record fe 00 fd 00 00 55 aa 00 ff fc (10B)
  sent via Bri_Send 0x48e330: optional u16 len prefix ([obj+0x2fd]) and
  per-byte 0xe0-pair stuffing ([obj+0x2e2]): out = e0 XX for every byte.

E2 proved raw BRI records inside RPC-30 (u16 prefix) get ZERO response from
the chip in RESET.  E3 tests both wire forms of GetOutOfLegacy plus hwver,
with CONTROL->OFF / CONTROL->SETUP state moves first (GetOutOfLegacy is
state-matched), then version_8002.
"""
import json, os, sys, time

EVID = "/var/lib/nuxel/evidence/opli"
os.makedirs(EVID, exist_ok=True)
LOG = open(EVID + "/e3-out.log", "w", buffering=1)

def log(*a):
    line = " ".join(str(x) for x in a)
    print(line, flush=True)
    LOG.write(line + "\n")

sys.path.insert(0, "/usr/libexec/nuxel")
sys.path.insert(0, "/usr/lib/nuxel/nuxel-gnss")
sys.path.insert(0, "/usr/lib/nuxel/nuxel-orientation")

GOL_OFF_RAW = bytes.fromhex("ff00fd0555aa00fffc")          # 9B
GOL_SETUP_RAW = bytes.fromhex("fe00fd000055aa00fffc")      # 10B
HWVER_RAW = bytes.fromhex("ff00fd09000000c0fc")            # 9B

def stuff(rec):
    return b"".join(b"\xe0" + bytes([b]) for b in rec)

results = []
t0 = time.time()

def rec(tag, r):
    slim = {k: v for k, v in (r or {}).items()
            if k in ("ok", "correlated", "response_observed", "timed_out",
                     "error", "response_type", "meif_msg_id",
                     "meif_rx_serial", "meif_tx_serial", "meif_nack_code",
                     "meif_nack_reason", "meif_nack_detail",
                     "meif_error_code", "unsupported_message",
                     "state_from", "state_to", "meif_state_current",
                     "meif_state_current_name", "meif_state_requested",
                     "meif_state_requested_name", "state_reports",
                     "app_reply_count", "rpc24_count", "replies",
                     "nvram_rx_hex", "wire_hex", "packet_len")}
    slim["t"] = round(time.time() - t0, 1)
    results.append({"step": tag, **slim})
    log("[%6.1fs] %-22s %s" % (slim["t"], tag, json.dumps(slim)))

from nuxel_mcu_owner import tl_session_generation as _tlgen

def main():
    from nuxel_gnss_transport import SharedOwnerVersionClient
    client = SharedOwnerVersionClient()
    gen = _tlgen()
    log("generation at start: %s" % gen)

    def probe(tag, rid, payload=b"", u16=False, wait=2.5, expected=None):
        r = client.request_probe(token="e3-%s" % tag, rpc_id=rid,
                                 payload=payload, u16_prefix=u16,
                                 wait=wait, firmware_generation=gen,
                                 timeout=wait + 2.0, expected_rpc_id=expected)
        rec(tag, r)
        return r

    def bri(tag, record, rpc_id=30, u16=True, wait=3.5):
        r = client.request_bri(token="e3-%s" % tag, seq=0, records=[record],
                               rpc_id=rpc_id, u16_prefix=u16,
                               firmware_generation=gen, timeout=wait + 2.0)
        rec(tag, r)
        return r

    def ctrl(tag, state, wait=4.0):
        r = client.request_init(token="e3-%s" % tag, seq=0, wire=b"",
                                meif_msg_id=3, ctrl_state=state,
                                firmware_generation=gen, timeout=wait + 3.0,
                                wait=wait)
        rec(tag, r)
        return r

    def ver(tag, wait=5.0):
        r = client.request_version(token="e3-%s" % tag, seq=0,
                                   firmware_generation=gen,
                                   timeout=wait + 3.0, wait=wait)
        rec(tag, r)
        return r

    probe("health", 1, b"", u16=False, expected=4)
    probe("start28", 28, b"\x01", wait=2.5)
    time.sleep(0.4)
    # Move host/chip state toward OFF so GetOutOfLegacy matches.
    ctrl("ctrl_off", 0x02)
    time.sleep(0.3)
    # GetOutOfLegacy OFF/SLEEP variant, raw form via RPC-30 u16.
    bri("gol_off_raw", GOL_OFF_RAW)
    time.sleep(0.3)
    # Same record in e0-pair stuffed form (u16 len covers stuffed length).
    bri("gol_off_stuffed", stuff(GOL_OFF_RAW))
    time.sleep(0.3)
    # hwver both forms.
    bri("hwver_raw", HWVER_RAW)
    time.sleep(0.3)
    bri("hwver_stuffed", stuff(HWVER_RAW))
    time.sleep(0.4)
    # SETUP state move + its GetOutOfLegacy variant.
    ctrl("ctrl_setup", 0x01)
    time.sleep(0.3)
    bri("gol_setup_raw", GOL_SETUP_RAW)
    time.sleep(0.3)
    bri("gol_setup_stuffed", stuff(GOL_SETUP_RAW))
    time.sleep(0.4)
    # Version request under 0x8002 after the escape attempts.
    ver("version_8002")

    log("generation at end: %s" % _tlgen())
    json.dump({"gen_start": gen, "results": results},
              open(EVID + "/e3-results.json", "w"), indent=1)
    log("E-opli-3 DONE at +%.1fs" % (time.time() - t0))

if __name__ == "__main__":
    main()
