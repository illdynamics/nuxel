#!/usr/bin/env python3
"""E-opli-1: MEIF RESET-exit discrimination on a fresh supervised generation.

Sequence (smallest vendor-supported startup):
  0. MCU health probe (RPC-1 zero-length -> RPC-4 reply).
  1. RPC-28 Start(1) alone (established: opens the navigation window).
  2. CONTROL msg requesting PASSTHROUGH *before* any BRI startup (baseline;
     reproduces the RESET observation with the corrected STATE_REPORT decode).
  3. Vendor bri_startup_asic raw stream (gpsd 0x1556e2, byte-exact 148B:
     16x0x80 autobaud + TL frame seq=3 carrying RPC-6 register writes
     @0x4050F0xx, RPC-55(0x142EF), RPC-2(0xFFFF), RPC-52 x14 config
     selectors) delivered via RPC-30 with the vendor u16 length prefix.
  4. CONTROL msg requesting PASSTHROUGH *after* BRI startup.
  5. get_version (0x8002 envelope) - does ERROR 0x1007 persist?
  6. State ladder CONTROL -> SETUP(1), IDLE(4), ON(5); then version again.
  7. Message-id discrimination: same inner payload under 0x8004 DAC,
     0x000c DATA, 0x0014 ASIC_CFG.
Every correlated reply is captured raw and decoded by the bridge (ACK/NACK/
ERROR/STATE_REPORT).  No synthetic acknowledgements; timeouts are explicit.
"""
import json, os, sys, time, struct

EVID = "/var/lib/nuxel/evidence/opli"
os.makedirs(EVID, exist_ok=True)
LOG = open(EVID + "/e1-out.log", "w", buffering=1)

def log(*a):
    line = " ".join(str(x) for x in a)
    print(line, flush=True)
    LOG.write(line + "\n")

sys.path.insert(0, "/usr/libexec/nuxel")
sys.path.insert(0, "/usr/lib/nuxel/nuxel-gnss")
sys.path.insert(0, "/usr/lib/nuxel/nuxel-orientation")
import nuxel_bbd_tl as _tl

def _rpc(rid, d):
    return _tl.build_rpc_packet(rid, d)

def startup_v94():
    w = ((0x4050F058, 2, 2), (0x4050F0C8, 0, 1), (0x4050F040, 0x80, 0x80))
    p = b"".join(_rpc(6, struct.pack("<III", *x)) for x in w)
    p += _rpc(55, struct.pack("<IIIII", 0x142EF, 0, 0, 0, 0))
    p += _rpc(2, struct.pack("<H", 0xFFFF))
    for c in ("0003", "0103", "0203", "0303", "0403", "0702", "0801",
              "0b01", "2501", "2805", "2905", "2a05", "2b05", "2c05"):
        p += _rpc(52, bytes.fromhex(c))
    return b"\x80" * 16 + _tl.build_frame(3, p, 0, {})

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
    log("[%6.1fs] %-18s %s" % (slim["t"], tag, json.dumps(slim)))

from nuxel_mcu_owner import tl_session_generation as _tlgen

def gen_now():
    # The bridge compares against state.json boot_id:serial:updated_at; this
    # helper is the single client-side source of that exact token.
    try:
        return _tlgen()
    except Exception:
        return ""

def main():
    from nuxel_gnss_transport import SharedOwnerVersionClient
    client = SharedOwnerVersionClient()
    gen = gen_now()
    log("generation at start: %s" % gen)

    def probe(tag, rid, payload=b"", u16=False, wait=2.5, expected=None):
        r = client.request_probe(token="e1-%s" % tag, rpc_id=rid,
                                 payload=payload, u16_prefix=u16,
                                 wait=wait, firmware_generation=gen,
                                 timeout=wait + 2.0, expected_rpc_id=expected)
        rec(tag, r)
        return r

    def ctrl(tag, state, wait=4.0):
        r = client.request_init(token="e1-%s" % tag, seq=0, wire=b"",
                                meif_msg_id=3, ctrl_state=state,
                                firmware_generation=gen, timeout=wait + 3.0,
                                wait=wait)
        rec(tag, r)
        return r

    def ver(tag, wait=5.0):
        r = client.request_version(token="e1-%s" % tag, seq=0,
                                   firmware_generation=gen,
                                   timeout=wait + 3.0, wait=wait)
        rec(tag, r)
        return r

    def init_id(tag, mid, wire=b"\x00\x00\x00\x00", wait=4.0):
        r = client.request_init(token="e1-%s" % tag, seq=0, wire=wire,
                                meif_msg_id=mid, firmware_generation=gen,
                                timeout=wait + 3.0, wait=wait)
        rec(tag, r)
        return r

    # 0. MCU health (zero-length RPC-1 query; reply is RPC-4).
    probe("health", 1, b"", u16=False, expected=4)
    # 1. Navigation Start(1) alone.
    probe("start28", 28, b"\x01", wait=2.5)
    time.sleep(0.5)
    # 2. Baseline CONTROL->PASSTHROUGH before BRI startup.
    ctrl("ctrl_pt_pre", 0x0A)
    # 3. Vendor bri_startup_asic raw stream via RPC-30 (u16 prefix).
    r = client.request_bri(token="e1-bri_v94", seq=0, records=[startup_v94()],
                           rpc_id=30, u16_prefix=True, firmware_generation=gen,
                           timeout=8.0)
    rec("bri_v94", r)
    time.sleep(0.5)
    # 4. CONTROL->PASSTHROUGH after BRI startup.
    ctrl("ctrl_pt_post", 0x0A)
    # 5. get_version under 0x8002.
    ver("version_8002")
    # 6. State ladder then version again.
    ctrl("ctrl_setup", 0x01, wait=3.0)
    time.sleep(0.3)
    ctrl("ctrl_idle", 0x04, wait=3.0)
    time.sleep(0.3)
    ctrl("ctrl_on", 0x05, wait=3.0)
    ver("version_after_ladder")
    # 7. Message-id discrimination with the same inner payload.
    init_id("dac_8004", 0x8004)
    time.sleep(0.3)
    init_id("data_000c", 0x000C)
    time.sleep(0.3)
    init_id("asiccfg_0014", 0x0014)

    log("generation at end: %s" % gen_now())
    json.dump({"gen_start": gen, "gen_end": gen_now(), "results": results},
              open(EVID + "/e1-results.json", "w"), indent=1)
    log("E-opli-1 DONE at +%.1fs" % (time.time() - t0))

if __name__ == "__main__":
    main()
