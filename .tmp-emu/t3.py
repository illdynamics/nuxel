import sys; sys.path.insert(0,'.tmp-emu')
import emu
STR=emu.STR
A=STR+0x400
def pre(u): u.mem_write(A,b"ims\0")
# IpcTxDefinePdpContext(apn, char, proto, bool, ph, ph)
for proto in (2,3,4):
  res=emu.run('IpcTxDefinePdpContext',[A,0,proto,1,0,0],pre=pre)
  print('define proto',proto,res[0] if isinstance(res,tuple) else res)
  if res[0]=='OK': print('  ',res[1][0][:40].hex())
# IpcTxSetPdpContext(cid, flag, apn)
res=emu.run('IpcTxSetPdpContext',[2,0x11,A],pre=pre)
print('set',res[0] if isinstance(res,tuple) else res)
if res[0]=='OK': print('  ',res[1][0][:40].hex())
