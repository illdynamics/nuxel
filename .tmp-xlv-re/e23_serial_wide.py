#!/usr/bin/env python3
"""E23: full activation + wide MEIF serial sweep (fresh MCU, correct order).

Key facts:
- unlock -> BRI startup v94 -> receiver alive (E20). init RPC-30 -> MEIF NACK
  0x0600 "unexpected serial", rx_serial=0x0205.
- Serial validation (SetInputPacket 0x486584): first packet ALWAYS accepted
  (expected==0x100 skip); later packets need next_meif low byte == expected+1.
- Sweep serial values including high-byte=0x02 (matching rx_serial) to find ACK.
"""
import json, os, sys, time, struct

EVID = "/var/lib/nuxel/evidence/opxl"
os.makedirs(EVID, exist_ok=True)
LOG = open(EVID + "/e23-out.log", "w", buffering=1)
def log(*a):
    line=" ".join(str(x) for x in a); print(line, flush=True); LOG.write(line+"\n")

sys.path.insert(0,"/usr/libexec/nuxel"); sys.path.insert(0,"/usr/lib/nuxel/nuxel-gnss"); sys.path.insert(0,"/usr/lib/nuxel/nuxel-orientation")
import nuxel_meif_8002 as _meif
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
    wire=bytes.fromhex(json.load(open("/usr/lib/nuxel/nuxel-gnss/nuxel_gnss_init_transactions.json"))["transactions"][0]["wire_hex"])

    def probe(tag,rid,payload=b"",u16=True,wait=2.0,expected=None):
        token="e23-%s-%d"%(tag,int(time.time()*1000))
        r=client.request_probe(token=token,rpc_id=rid,payload=payload,u16_prefix=u16,wait=wait,
                               firmware_generation=gen,timeout=wait+2.0,expected_rpc_id=expected)
        reps=[(rp.get("rpc_id"),rp.get("n"),rp.get("hex","")[:80]) for rp in r.get("replies",[])]
        record(tag,corr=r.get("correlated"),replies=reps or None,err=r.get("error"),n=len(payload))
        return r

    def bri(tag,rec):
        token="e23-%s-%d"%(tag,int(time.time()*1000))
        r=client.request_bri(token=token,seq=0,records=[rec],rpc_id=30,u16_prefix=True,firmware_generation=gen,timeout=6.0)
        record(tag,corr=r.get("correlated"),err=r.get("error"),n=len(rec))
        return r

    probe("unlock0",0); probe("unlock0b",0); probe("state",1); probe("ver",58)
    bri("startup_v94",startup_v94())
    probe("alive0",0)

    # sweep serials: low byte 0..15 with high byte 0, plus high byte 1,2,0xff
    serials = list(range(0,16)) + [0x0100,0x0101,0x0102,0x0103,0x0200,0x0201,0x0202,0x0203,0x0204,0x0205,0x0206,0x0207,0xff00,0xff01]
    for s in serials:
        meif=_meif.build_full_meif_8002(s,s,wire)
        payload=struct.pack("<H",len(meif))+meif
        token="e23-s%04x-%d"%(s,int(time.time()*1000))
        r=client.request_probe(token=token,rpc_id=30,payload=payload,u16_prefix=False,wait=1.5,
                               firmware_generation=gen,timeout=3.5,expected_rpc_id=31)
        reps=[(rp.get("rpc_id"),rp.get("n"),rp.get("hex","")[:80]) for rp in r.get("replies",[])]
        record("serial_0x%04x"%s,corr=r.get("correlated"),replies=reps or None,err=r.get("error"))
        time.sleep(0.1)

    json.dump({"gen":gen,"results":results},open(EVID+"/e23-results.json","w"),indent=1)
    log("E23 DONE at +%.1fs"%(time.time()-t0))

if __name__=="__main__":
    main()
