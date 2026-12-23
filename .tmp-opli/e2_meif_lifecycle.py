#!/usr/bin/env python3
"""E-opli-2: full vendor BRI chain on a fresh generation, then MEIF state.

Vendor GlMeSrdAsicinit order: bri_startup_asic -> hwver -> nvram word7 ->
flow control -> esw load, THEN app responds.  E1 proved CONTROL msg (0x0003)
is ACKed and the chip answers STATE_REPORT(RESET, requested=PASSTHROUGH) but
never transitions; e1 skipped hwver + NVRAM word7 entirely and its serial
ladder got polluted by async STATE_REPORTs.

E2 on a fresh firmware generation (clean MEIF serial domain):
  0. MCU health probe (RPC-1 -> RPC-4).
  1. RPC-28 Start(1) alone (opens the navigation window).
  2. bri_startup_asic v94 stream (gpsd 0x1556e2, byte-exact 148B) via RPC-30 u16.
  3. hwver record ff00fd09000000c0fc via RPC-30 u16.
  4. NVRAM word7 read x3 (read-only Bri_RequestNvRamWord7 records) via RPC-30 u16.
  5. CONTROL -> PASSTHROUGH, serial 1 (single clean lifecycle).
  6. get_version under 0x8002, serial 2.
Every correlated reply captured raw; no synthetic acks; timeouts explicit.
"""
import json, os, sys, time

EVID = "/var/lib/nuxel/evidence/opli"
os.makedirs(EVID, exist_ok=True)
LOG = open(EVID + "/e2-out.log", "w", buffering=1)

def log(*a):
    line = " ".join(str(x) for x in a)
    print(line, flush=True)
    LOG.write(line + "\n")

sys.path.insert(0, "/usr/libexec/nuxel")
sys.path.insert(0, "/usr/lib/nuxel/nuxel-gnss")
sys.path.insert(0, "/usr/lib/nuxel/nuxel-orientation")
import nuxel_bbd_tl as _tl
import struct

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

HWVER = bytes.fromhex("ff00fd09000000c0fc")
NVRAM_W7 = [bytes.fromhex(h) for h in (
    "fe00fd436c0000c007000000fc",
    "ff00fd096c0000c0fc",
    "ff00fd09680000c0fc")]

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
        r = client.request_probe(token="e2-%s" % tag, rpc_id=rid,
                                 payload=payload, u16_prefix=u16,
                                 wait=wait, firmware_generation=gen,
                                 timeout=wait + 2.0, expected_rpc_id=expected)
        rec(tag, r)
        return r

    def bri(tag, record, wait=4.0):
        r = client.request_bri(token="e2-%s" % tag, seq=0, records=[record],
                               rpc_id=30, u16_prefix=True,
                               firmware_generation=gen, timeout=wait + 2.0)
        rec(tag, r)
        return r

    def ctrl(tag, state, wait=4.0):
        r = client.request_init(token="e2-%s" % tag, seq=0, wire=b"",
                                meif_msg_id=3, ctrl_state=state,
                                firmware_generation=gen, timeout=wait + 3.0,
                                wait=wait)
        rec(tag, r)
        return r

    def ver(tag, wait=5.0):
        r = client.request_version(token="e2-%s" % tag, seq=0,
                                   firmware_generation=gen,
                                   timeout=wait + 3.0, wait=wait)
        rec(tag, r)
        return r

    # 0. MCU health.
    probe("health", 1, b"", u16=False, expected=4)
    # 1. Navigation Start(1).
    probe("start28", 28, b"\x01", wait=2.5)
    time.sleep(0.5)
    # 2. Vendor BRI startup stream.
    bri("bri_v94", startup_v94())
    time.sleep(0.3)
    # 3. Hardware version read (stage between bri_startup and nvram).
    bri("hwver", HWVER)
    time.sleep(0.3)
    # 4. NVRAM word-7 read-only retrieval x3 (ACK-chained RPC-30 records).
    r = client.request_nvram(token="e2-nvram_w7", seq=0, records=NVRAM_W7,
                             firmware_generation=gen, timeout=12.0)
    rec("nvram_w7", r)
    time.sleep(0.5)
    # 5. CONTROL -> PASSTHROUGH on the clean serial domain (serial 1).
    ctrl("ctrl_pt", 0x0A)
    time.sleep(0.3)
    # 6. get_version under 0x8002 (serial 2).
    ver("version_8002")

    log("generation at end: %s" % gen_now())
    json.dump({"gen_start": gen, "gen_end": gen_now(), "results": results},
              open(EVID + "/e2-results.json", "w"), indent=1)
    log("E-opli-2 DONE at +%.1fs" % (time.time() - t0))

if __name__ == "__main__":
    main()
