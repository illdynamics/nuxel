#!/usr/bin/env python3
"""E20: BRI startup + ESW activation probe (Solarflare).

Hypothesis: RPC-30 init gets no app reply because the receiver app (ME/ESW)
was never activated — the BRI ASIC-init sequence (bri_startup_asic -> hw
version -> NVRAM word7 -> flow control) never ran natively.

Byte-exact records extracted from hash-matched DTK9 gpsd .rodata.

Phases:
  P0 unlock: GetVersion(0) x2 -> RPC-3, GetState(1) -> RPC-4, GetVersionExt(58)->59
  P1 bri_startup_asic (4755 148B variant) via kind=bri rpc_id=30
  P2 bri_startup_asic (89B variant) via kind=bri rpc_id=30 (fallback)
  P3 hw version request (ff00fd09000000c0fc)
  P4 NVRAM word7 (3 records)
  P5 re-probe RPC-0/1 to confirm engine still alive
  P6 re-probe init RPC-30 txn0 to check if ME now replies
"""
import json, os, sys, time, struct, subprocess

EVID = "/var/lib/nuxel/evidence/opxl"
os.makedirs(EVID, exist_ok=True)
LOG = open(EVID + "/e20-out.log", "w", buffering=1)
def log(*a):
    line = " ".join(str(x) for x in a)
    print(line, flush=True)
    LOG.write(line + "\n")

sys.path.insert(0, "/usr/libexec/nuxel")
sys.path.insert(0, "/usr/lib/nuxel/nuxel-gnss")
sys.path.insert(0, "/usr/lib/nuxel/nuxel-orientation")

import nuxel_bbd_tl as _tl

def _rpc(rpc_id, data):
    return _tl.build_rpc_packet(rpc_id, data)

def startup_v59():
    writes = ((0x4050F058,2,2),(0x4050F0C8,0,1),(0x4050F040,0x80,0x80))
    p = b"".join(_rpc(6, struct.pack("<III",*w)) for w in writes)
    p += _rpc(55, struct.pack("<IIIII",0x1491B,0,0,0,0))
    return b"\x80"*16 + _tl.build_frame(2, p, 1, {1:2})

def startup_v94():
    writes = ((0x4050F058,2,2),(0x4050F0C8,0,1),(0x4050F040,0x80,0x80))
    p = b"".join(_rpc(6, struct.pack("<III",*w)) for w in writes)
    p += _rpc(55, struct.pack("<IIIII",0x142EF,0,0,0,0))
    p += _rpc(2, struct.pack("<H",0xFFFF))
    for c in ("0003","0103","0203","0303","0403","0702","0801","0b01","2501","2805","2905","2a05","2b05","2c05"):
        p += _rpc(52, bytes.fromhex(c))
    return b"\x80"*16 + _tl.build_frame(3, p, 0, {})

HWVER = bytes.fromhex("ff00fd09000000c0fc")
NVRAM = [bytes.fromhex(h) for h in ("fe00fd436c0000c007000000fc","ff00fd096c0000c0fc","ff00fd09680000c0fc")]

def state():
    try:
        return json.load(open("/run/nuxel-mcu/state.json"))
    except: return {}

def rx_snapshot():
    import glob
    files = sorted(glob.glob("/run/nuxel-ssp-bridge/gnss-rx-*.bin"), key=os.path.getmtime)[-3:]
    out = []
    for fp in files:
        try:
            b = open(fp,'rb').read()
            ascii_words = []
            for chunk in b.split(b'\x00'):
                try:
                    s = chunk.decode('ascii','ignore')
                except: s=""
                for w in s.split():
                    if any(c.isalpha() for c in w) and len(w) > 3:
                        ascii_words.append(w)
            out.append({"file": os.path.basename(fp), "size": len(b), "words": ascii_words[:20]})
        except OSError:
            pass
    return out

results = []
def record(tag, **kw):
    kw["t"] = round(time.time()-t0, 1)
    kw["tag"] = tag
    results.append(kw)
    extra = ""
    if "replies" in kw:
        # extract rpc ids
        rids = [(r.get("rpc_id"), r.get("n"), r.get("dt_ms")) for r in kw["replies"]]
        extra = " :: " + ", ".join("rpc-%s(%dB@%sms)" % x for x in rids)
    elif "rx" in kw:
        extra = " :: rx=%s" % kw["rx"]
    log("[%6.1fs] %-14s %s" % (kw["t"], tag, extra))

def main():
    global t0
    t0 = time.time()
    log("E20 BRI startup probe — gen=%s" % subprocess.run(["cat","/run/nuxel-mcu/gnss-reliable-gen.txt"],capture_output=True,text=True).stdout.strip())
    log("state=%s" % json.dumps(state()))
    from nuxel_gnss_transport import SharedOwnerVersionClient
    from nuxel_mcu_owner import tl_session_generation
    client = SharedOwnerVersionClient()
    gen = tl_session_generation()

    def probe(tag, rpc_id, payload=b"", u16=False, wait=3.0):
        token = "e20-%s-%d" % (tag, int(time.time()*1000))
        r = client.request_probe(token=token, rpc_id=rpc_id, payload=payload,
                                 u16_prefix=u16, wait=wait, firmware_generation=gen,
                                 timeout=wait+2.0)
        record(tag, id=rpc_id, corr=r.get("correlated"), app=r.get("app"),
               r24=r.get("r24"), replies=r.get("replies", []),
               payload=payload.hex())
        return r

    def bri(tag, record_bytes, rpc_id=30, u16=True):
        token = "e20-%s-%d" % (tag, int(time.time()*1000))
        r = client.request_bri(token=token, seq=0, records=[record_bytes],
                               rpc_id=rpc_id, u16_prefix=u16,
                               firmware_generation=gen, timeout=6.0)
        record(tag, corr=r.get("correlated"), rx=r.get("nvram_rx_hex"), 
               n=len(record_bytes), error=r.get("error"))
        return r

    # P0 unlock
    probe("unlock1", 0, wait=3)
    probe("unlock2", 0, wait=3)
    probe("getstate", 1, wait=3)
    probe("version_ext", 58, wait=3)

    # P1/P2 startup records
    bri("startup_v94", startup_v94(), rpc_id=30, u16=True)
    bri("startup_v59", startup_v59(), rpc_id=30, u16=True)

    # P3 hw version
    bri("hwver", HWVER, rpc_id=30, u16=True)

    # P4 NVRAM word7 (3 records)
    for i, rec in enumerate(NVRAM):
        bri("nvram_w7_%d" % i, rec, rpc_id=30, u16=True)

    # P5 confirm engine alive
    probe("alive0", 0, wait=3)
    probe("alive1", 1, wait=3)

    # P6 re-probe init txn0
    init_path = "/usr/lib/nuxel/nuxel-gnss/nuxel_gnss_init_transactions.json"
    try:
        txns = json.load(open(init_path))["transactions"]
        wire = bytes.fromhex(txns[0]["wire_hex"])
        token = "e20-init0-%d" % int(time.time()*1000)
        r = client.request_init(token=token, seq=0, wire=wire, firmware_generation=gen, timeout=15.0)
        record("init0_reprobe", corr=r.get("correlated"), error=r.get("error"),
               meif=r.get("meif_msg_id"), rpc31=r.get("rpc31_hex"))
    except Exception as e:
        log("init0 reprobe skipped: %s" % e)

    # final rx snapshot
    record("rx_final", rx=rx_snapshot())

    json.dump({"gen": gen, "results": results}, open(EVID+"/e20-results.json","w"), indent=1)
    log("E20 DONE at +%.1fs" % (time.time()-t0))

if __name__ == "__main__":
    main()
