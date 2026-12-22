#!/usr/bin/env python3
"""E22: unlock -> BRI startup -> MEIF serial sweep (correct order).

E20 proved: unlock, then BRI startup (v94/v59), then init RPC-30 -> receiver
answers MEIF NACK 0x0600 (alive). E21 proved: without BRI startup, unlock
re-triggers rpc_engine.cpp:222 and receiver dies.

E22 repeats the successful activation then sweeps MEIF serial to find the
accepted value (target msg_id==0 MEIF ACK).
"""
import json, os, sys, time, struct, subprocess

EVID = "/var/lib/nuxel/evidence/opxl"
os.makedirs(EVID, exist_ok=True)
LOG = open(EVID + "/e22-out.log", "w", buffering=1)
def log(*a):
    line = " ".join(str(x) for x in a)
    print(line, flush=True); LOG.write(line+"\n")

sys.path.insert(0, "/usr/libexec/nuxel")
sys.path.insert(0, "/usr/lib/nuxel/nuxel-gnss")
sys.path.insert(0, "/usr/lib/nuxel/nuxel-orientation")

import nuxel_meif_8002 as _meif
import nuxel_bbd_tl as _tl
import struct

def _rpc(rid, data): return _tl.build_rpc_packet(rid, data)

def startup_v94():
    writes = ((0x4050F058,2,2),(0x4050F0C8,0,1),(0x4050F040,0x80,0x80))
    p = b"".join(_rpc(6, struct.pack("<III",*w)) for w in writes)
    p += _rpc(55, struct.pack("<IIIII",0x142EF,0,0,0,0))
    p += _rpc(2, struct.pack("<H",0xFFFF))
    for c in ("0003","0103","0203","0303","0403","0702","0801","0b01","2501","2805","2905","2a05","2b05","2c05"):
        p += _rpc(52, bytes.fromhex(c))
    return b"\x80"*16 + _tl.build_frame(3, p, 0, {})

def startup_v59():
    writes = ((0x4050F058,2,2),(0x4050F0C8,0,1),(0x4050F040,0x80,0x80))
    p = b"".join(_rpc(6, struct.pack("<III",*w)) for w in writes)
    p += _rpc(55, struct.pack("<IIIII",0x1491B,0,0,0,0))
    return b"\x80"*16 + _tl.build_frame(2, p, 1, {1:2})

HWVER = bytes.fromhex("ff00fd09000000c0fc")

results=[]
t0=time.time()
def record(tag, **kw):
    kw["t"]=round(time.time()-t0,1); kw["tag"]=tag
    results.append(kw)
    log("[%6.1fs] %-16s %s" % (kw["t"], tag, json.dumps({k:v for k,v in kw.items() if k not in ("t","tag")})))

def main():
    from nuxel_gnss_transport import SharedOwnerVersionClient
    from nuxel_mcu_owner import tl_session_generation
    client = SharedOwnerVersionClient()
    gen = tl_session_generation()
    txns = json.load(open("/usr/lib/nuxel/nuxel-gnss/nuxel_gnss_init_transactions.json"))["transactions"]
    wire = bytes.fromhex(txns[0]["wire_hex"])

    def probe(tag, rpc_id, payload=b"", u16=True, wait=2.0, expected=None):
        token="e22-%s-%d"%(tag,int(time.time()*1000))
        r=client.request_probe(token=token,rpc_id=rpc_id,payload=payload,u16_prefix=u16,
                               wait=wait,firmware_generation=gen,timeout=wait+2.0,
                               expected_rpc_id=expected)
        reps=[(rp.get("rpc_id"),rp.get("n"),rp.get("hex","")[:60]) for rp in r.get("replies",[])]
        record(tag, id=rpc_id, corr=r.get("correlated"), replies=reps or None, err=r.get("error"), n=len(payload))
        return r

    def bri(tag, rec):
        token="e22-%s-%d"%(tag,int(time.time()*1000))
        r=client.request_bri(token=token,seq=0,records=[rec],rpc_id=30,u16_prefix=True,
                             firmware_generation=gen,timeout=6.0)
        record(tag, corr=r.get("correlated"), rx=r.get("nvram_rx_hex"), err=r.get("error"), n=len(rec))
        return r

    # 1. unlock
    probe("unlock0", 0)
    probe("unlock0b", 0)
    probe("state", 1)
    probe("ver_ext", 58)

    # 2. BRI startup
    bri("startup_v94", startup_v94())
    bri("startup_v59", startup_v59())
    bri("hwver", HWVER)

    # 3. confirm alive (should NOT assert now)
    probe("alive0", 0)
    probe("alive1", 1)

    # 4. serial sweep via RPC-30 init txn0 with controlled serial
    for s in list(range(0,8)) + [0x0205, 0x100, 0x101, 0x0100]:
        meif = _meif.build_full_meif_8002(s, s, wire)
        payload = struct.pack("<H", len(meif)) + meif
        token="e22-s%04x-%d"%(s,int(time.time()*1000))
        r = client.request_probe(token=token, rpc_id=30, payload=payload, u16_prefix=False,
                                 wait=2.0, firmware_generation=gen, timeout=4.0, expected_rpc_id=31)
        reps=[(rp.get("rpc_id"),rp.get("n"),rp.get("hex","")[:100]) for rp in r.get("replies",[])]
        record("serial_0x%04x"%s, corr=r.get("correlated"), replies=reps or None, err=r.get("error"))
        time.sleep(0.15)

    json.dump({"gen":gen,"results":results}, open(EVID+"/e22-results.json","w"), indent=1)
    log("E22 DONE at +%.1fs"%(time.time()-t0))

if __name__=="__main__":
    main()
