import sys; sys.path.insert(0,'.tmp-emu')
import emu
STR=emu.STR
A=STR+0x400; B=STR+0x500
def pre(u): u.mem_write(A,b"ims.mnc008.mcc204.gprs\0"); u.mem_write(B,b"ims\0")
seen={}
# x1=cid, x2=?, x3=logapn, x4=?, x5=proto, x6=?
for x3 in (0,A):
  for x5 in (0,1,2,3,4,5,6,8):
    for x4 in (0,1,2):
      args=[2,0, x3, x4, x5]
      res=emu.run('IpcTxSetPdpContext',args,pre=pre)
      if res[0]=='OK':
        b=res[1][0]; key=(b[7],b[8],b[9],b[10:14].hex())
        seen.setdefault(key,[]).append((x3,x4,x5))
for k,v in seen.items(): print(k,'<=',v[:4])
