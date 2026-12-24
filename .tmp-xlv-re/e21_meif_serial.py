#!/usr/bin/env python3
"""E21: MEIF serial sweep to find the accepted serial (receiver now alive).

After E20 the receiver answers RPC-30 with MEIF NACK 0x0600 (unexpected serial)
— receiver is ALIVE, serial mismatch remains. Sweep candidate serial values
0..15, 0x205, 0x206, 0xff, 0x100 etc. and observe which the firmware ACCEPTS
(msg_id==0 MEIF ACK) vs NACKs.
"""
import json, os, sys, time, subprocess

EVID = "/var/lib/nuxel/evidence/opxl"
os.makedirs(EVID, exist_ok=True)
LOG = open(EVID + "/e21-out.log", "w", buffering=1)
def log(*a):
    line = " ".join(str(x) for x in a)
    print(line, flush=True); LOG.write(line+"\n")

sys.path.insert(0, "/usr/libexec/nuxel")
sys.path.insert(0, "/usr/lib/nuxel/nuxel-gnss")
sys.path.insert(0, "/usr/lib/nuxel/nuxel-orientation")

import nuxel_meif_8002 as _meif
import nuxel_bbd_tl as _tl
import struct

results = []
t0 = time.time()
def record(tag, **kw):
    kw["t"] = round(time.time()-t0,1); kw["tag"]=tag
    results.append(kw)
    log("[%6.1fs] %-16s %s" % (kw["t"], tag, json.dumps({k:v for k,v in kw.items() if k not in ("t","tag")})))

def main():
    from nuxel_gnss_transport import SharedOwnerVersionClient
    from nuxel_mcu_owner import tl_session_generation
    client = SharedOwnerVersionClient()
    gen = tl_session_generation()

    # load init txn0 wire
    txns = json.load(open("/usr/lib/nuxel/nuxel-gnss/nuxel_gnss_init_transactions.json"))["transactions"]
    wire = bytes.fromhex(txns[0]["wire_hex"])

    # P0 unlock first (receiver must be freshly activated via BRI)
    def probe(tag, rpc_id, payload=b"", u16=True, wait=2.0, expected=None):
        token = "e21-%s-%d" % (tag, int(time.time()*1000))
        r = client.request_probe(token=token, rpc_id=rpc_id, payload=payload,
                                 u16_prefix=u16, wait=wait, firmware_generation=gen,
                                 timeout=wait+2.0, expected_rpc_id=expected)
        record(tag, id=rpc_id, corr=r.get("correlated"),
               replies=[(rp.get("rpc_id"),rp.get("n")) for rp in r.get("replies",[])] or None,
               err=r.get("error"), n=len(payload))
        return r

    probe("unlock0", 0)
    probe("unlock0b", 0)
    probe("state", 1)

    # Now sweep serial values. Build full MEIF 8002 with (packet_seq=serial, meif_seq=serial)
    # and send as RPC-30 probe (u16 prefix). Observe response.
    candidates = list(range(0, 8)) + [0x0205, 0x0206, 0xffff, 0x0100, 0x100, 0x101]
    for s in candidates:
        meif = _meif.build_full_meif_8002(s, s, wire)
        # RPC-30 data = u16(len) + meif  (exactly what kind=init sends)
        payload = struct.pack("<H", len(meif)) + meif
        # use rpc_probe with u16_prefix=False so payload is sent raw as RPC-30 data
        token = "e21-s%04x-%d" % (s, int(time.time()*1000))
        r = client.request_probe(token=token, rpc_id=30, payload=payload,
                                 u16_prefix=False, wait=2.5, firmware_generation=gen,
                                 timeout=5.0, expected_rpc_id=31)
        reps = r.get("replies", [])
        summary = []
        for rp in reps:
            # decode MEIF response if present
            rid = rp.get("rpc_id"); n = rp.get("n"); hx = rp.get("hex","")
            meif_r = None
            try:
                from nuxel_ssp_bridge import _parse_gnss_meif_reply
            except Exception:
                _parse_gnss_meif_reply = None
            summary.append((rid, n, hx[:80]))
        record("serial_0x%04x" % s, corr=r.get("correlated"),
               replies=summary or None, err=r.get("error"))
        time.sleep(0.2)

    json.dump({"gen":gen,"results":results}, open(EVID+"/e21-results.json","w"), indent=1)
    log("E21 DONE at +%.1fs" % (time.time()-t0))

if __name__ == "__main__":
    main()
