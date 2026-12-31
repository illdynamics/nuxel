#!/usr/bin/env python3
"""E24: FULL BRI startup FIRST (vendor order), then unlock + init probe.

Vendor order (GlMeSrdAsicinit): bri_startup_asic -> hwver -> nvram word7 ->
flow control -> esw load, THEN app responds. E23 failed because it sent only
v94 (dropped v59/hwver/nvram). E24 sends the FULL BRI sequence before any
RPC-0/1, then probes.
"""
import json, os, sys, time, struct

EVID="/var/lib/nuxel/evidence/opxl"
os.makedirs(EVID, exist_ok=True)
LOG=open(EVID+"/e24-out.log","w",buffering=1)
def log(*a):
    line=" ".join(str(x) for x in a); print(line,flush=True); LOG.write(line+"\n")
sys.path.insert(0,"/usr/libexec/nuxel"); sys.path.insert(0,"/usr/lib/nuxel/nuxel-gnss"); sys.path.insert(0,"/usr/lib/nuxel/nuxel-orientation")
import nuxel_bbd_tl as _tl
import struct
def _rpc(rid,d): return _tl.build_rpc_packet(rid,d)
def startup_v94():
    w=((0x4050F058,2,2),(0x4050F0C8,0,1),(0x4050F040,0x80,0x80))
    p=b"".join(_rpc(6,struct.pack("<III",*x)) for x in w)
    p+=_rpc(55,struct.pack("<IIIII",0x142EF,0,0,0,0))+_rpc(2,struct.pack("<H",0xFFFF))
    for c in ("0003","0103","0203","0303","0403","0702","0801","0b01","2501","2805","2905","2a05","2b05","2c05"):
        p+=_rpc(52,bytes.fromhex(c))
    return b"\x80"*16+_tl.build_frame(3,p,0,{})
def startup_v59():
    w=((0x4050F058,2,2),(0x4050F0C8,0,1),(0x4050F040,0x80,0x80))
    p=b"".join(_rpc(6,struct.pack("<III",*x)) for x in w)
    p+=_rpc(55,struct.pack("<IIIII",0x1491B,0,0,0,0))
    return b"\x80"*16+_tl.build_frame(2,p,1,{1:2})
HWVER=bytes.fromhex("ff00fd09000000c0fc")
NVRAM=[bytes.fromhex(h) for h in ("fe00fd436c0000c007000000fc","ff00fd096c0000c0fc","ff00fd09680000c0fc")]

results=[]; t0=time.time()
def record(tag,**kw):
    kw["t"]=round(time.time()-t0,1); kw["tag"]=tag; results.append(kw)
    log("[%6.1fs] %-16s %s"%(kw["t"],tag,json.dumps({k:v for k,v in kw.items() if k not in("t","tag")})))

def main():
    from nuxel_gnss_transport import SharedOwnerVersionClient
    from nuxel_mcu_owner import tl_session_generation
    client=SharedOwnerVersionClient(); gen=tl_session_generation()
    wire=bytes.fromhex(json.load(open("/usr/lib/nuxel/nuxel-gnss/nuxel_gnss_init_transactions.json"))["transactions"][0]["wire_hex"])

    def bri(tag,rec):
        token="e24-%s-%d"%(tag,int(time.time()*1000))
        r=client.request_bri(token=token,seq=0,records=[rec],rpc_id=30,u16_prefix=True,firmware_generation=gen,timeout=6.0)
        record(tag,corr=r.get("correlated"),rx=r.get("nvram_rx_hex"),err=r.get("error"),n=len(rec))
        return r
    def probe(tag,rid,payload=b"",u16=True,wait=2.0,expected=None):
        token="e24-%s-%d"%(tag,int(time.time()*1000))
        r=client.request_probe(token=token,rpc_id=rid,payload=payload,u16_prefix=u16,wait=wait,firmware_generation=gen,timeout=wait+2.0,expected_rpc_id=expected)
        reps=[(rp.get("rpc_id"),rp.get("n"),rp.get("hex","")[:80]) for rp in r.get("replies",[])]
        record(tag,corr=r.get("correlated"),replies=reps or None,err=r.get("error"),n=len(payload))
        return r

    # 1. FULL BRI sequence FIRST (vendor order, before any RPC-0/1)
    bri("startup_v94",startup_v94())
    bri("startup_v59",startup_v59())
    bri("hwver",HWVER)
    for i,rec in enumerate(NVRAM):
        bri("nvram%d"%i,rec)

    # 2. unlock
    probe("unlock0",0); probe("unlock0b",0); probe("state",1); probe("ver",58)

    # 3. init probe (receiver should answer now)
    meif_wire=None
    try:
        import nuxel_meif_8002 as _meif
        meif_wire=_meif.build_full_meif_8002(0,0,wire)
    except Exception as e:
        log("meif import fail %s"%e)
    if meif_wire:
        payload=struct.pack("<H",len(meif_wire))+meif_wire
        token="e24-init0-%d"%int(time.time()*1000)
        r=client.request_probe(token=token,rpc_id=30,payload=payload,u16_prefix=False,wait=3.0,firmware_generation=gen,timeout=6.0,expected_rpc_id=31)
        reps=[(rp.get("rpc_id"),rp.get("n"),rp.get("hex","")[:120]) for rp in r.get("replies",[])]
        record("init0",corr=r.get("correlated"),replies=reps or None,err=r.get("error"))

    json.dump({"gen":gen,"results":results},open(EVID+"/e24-results.json","w"),indent=1)
    log("E24 DONE at +%.1fs"%(time.time()-t0))

if __name__=="__main__":
    main()
