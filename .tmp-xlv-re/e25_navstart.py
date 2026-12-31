#!/usr/bin/env python3
"""E25: RPC-28 Navigation Start -> RPC-30 Data handshake.

Ledger: RpcTxNavigationEncoder Start->RPC-28(bool), Data->RPC-30(u16+blob).
The AP must send RPC-28 Start to establish the navigation transaction; the MCU
answers RPC-24 StartTransactionNotification which grants the RPC-30 window.
Test: send RPC-28 Start(bool) then RPC-30 Data(BRI startup v94), observe RPC-24
notification and whether receiver responds.
"""
import json, os, sys, time, struct
EVID="/var/lib/nuxel/evidence/opxl"
os.makedirs(EVID,exist_ok=True)
LOG=open(EVID+"/e25-out.log","w",buffering=1)
def log(*a):
    l=" ".join(str(x) for x in a); print(l,flush=True); LOG.write(l+"\n")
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
results=[]; t0=time.time()
def record(tag,**kw):
    kw["t"]=round(time.time()-t0,1); kw["tag"]=tag; results.append(kw)
    log("[%6.1fs] %-16s %s"%(kw["t"],tag,json.dumps({k:v for k,v in kw.items() if k not in("t","tag")})))
def main():
    from nuxel_gnss_transport import SharedOwnerVersionClient
    from nuxel_mcu_owner import tl_session_generation
    client=SharedOwnerVersionClient(); gen=tl_session_generation()
    def probe(tag,rid,payload=b"",u16=True,wait=2.0,expected=None):
        token="e25-%s-%d"%(tag,int(time.time()*1000))
        r=client.request_probe(token=token,rpc_id=rid,payload=payload,u16_prefix=u16,wait=wait,firmware_generation=gen,timeout=wait+2.0,expected_rpc_id=expected)
        reps=[(rp.get("rpc_id"),rp.get("n"),rp.get("hex","")[:80]) for rp in r.get("replies",[])]
        record(tag,corr=r.get("correlated"),replies=reps or None,err=r.get("error"),n=len(payload))
        return r
    # unlock first (warm)
    probe("unlock0",0); probe("unlock0b",0); probe("state",1)
    # RPC-28 Start (bool=1)
    probe("nav_start",28,b"\x01",u16=False)
    # RPC-30 Data with BRI startup v94
    v94=startup_v94()
    payload=struct.pack("<H",len(v94))+v94
    probe("nav_data_v94",30,payload,u16=False)
    # confirm
    probe("alive0",0)
    json.dump({"gen":gen,"results":results},open(EVID+"/e25-results.json","w"),indent=1)
    log("E25 DONE at +%.1fs"%(time.time()-t0))
if __name__=="__main__":
    main()
