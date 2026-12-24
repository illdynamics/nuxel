#!/usr/bin/env python3
"""E27: post-sync RPC-28 handshake and TL seq alignment diagnostic."""
import json,os,sys,time
sys.path.insert(0,"/usr/libexec/nuxel"); sys.path.insert(0,"/usr/lib/nuxel/nuxel-gnss"); sys.path.insert(0,"/usr/lib/nuxel/nuxel-orientation")
from nuxel_gnss_transport import SharedOwnerVersionClient
from nuxel_mcu_owner import tl_session_generation
EVID="/var/lib/nuxel/evidence/opxl"
client=SharedOwnerVersionClient(); gen=tl_session_generation()
res=[]
def probe(tag,rid,payload=b"",u16=False,wait=3.0,expected=None):
    tok="e27-%s-%d"%(tag,int(time.time()*1000))
    r=client.request_probe(token=tok,rpc_id=rid,payload=payload,u16_prefix=u16,wait=wait,firmware_generation=gen,timeout=wait+3.0,expected_rpc_id=expected)
    e={"tag":tag,"t":round(time.time()-t0,2),"corr":r.get("correlated"),"app":r.get("app_reply_count"),"r24":r.get("rpc24_count"),
       "tl_seq":r.get("tl_seq"),"reliable_seq":r.get("reliable_seq"),"req_rpc":r.get("req_rpc_id"),
       "replies":[{"rpc":x.get("rpc_id"),"n":x.get("n"),"hex":x.get("hex","")[:120],"frame":x.get("frame")} for x in r.get("replies",[])],"err":r.get("error")}
    res.append(e); print(json.dumps(e),flush=True); return r
t0=time.time()
# first probe forces TL internal sync; state response lets owner seed seq from sync result
probe("state_pre",1,expected=4)
probe("nav_start_28",28,b"\x01",expected=None)
probe("state_post",1,expected=4)
json.dump({"gen":gen,"results":res},open(EVID+"/e27-results.json","w"),indent=1)
print("E27 done",flush=True)
