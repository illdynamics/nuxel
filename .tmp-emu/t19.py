import sys; sys.path.insert(0,'.tmp-emu')
import emu
STR=emu.STR
A=STR+0x400; B=STR+0x500
def pre(u): u.mem_write(A,b"ims.mnc008.mcc204.gprs\0"); u.mem_write(B,b"\0")
# x1=cid, x2=apn string, x3=?,x4=?,x5=? test by keeping apn at x2
for v3 in (0,1):
  for v4 in (0,1,2,3):
    res=emu.run('IpcTxSetPdpContext',[2,A,v3,v4],pre=pre)
    if res[0]=='OK':
      b=res[1][0]; print('v3',v3,'v4',v4,'hdr',b[:9].hex(),'apn',bytes(b[9:9+22]))
    else: print('v3',v3,'v4',v4,res)
