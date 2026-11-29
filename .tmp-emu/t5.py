import sys; sys.path.insert(0,'.tmp-emu')
import emu
STR=emu.STR
A=STR+0x400
def pre(u): u.mem_write(A,b"ims\0")
# IpcTxSetPdpContext(cid=h1, apn=string x2, char x3, int x4, int x5)
for x3 in (0,):
  for x4 in (0,1):
    for x5 in (0,1):
      res=emu.run('IpcTxSetPdpContext',[2,A,x3,x4,x5],pre=pre)
      print('x3',x3,'x4',x4,'x5',x5, res if res[0]!='OK' else (res[0],res[1][0][:36].hex()))
# GetPdpContext
res=emu.run('IpcTxGetPdpContext',[],pre=pre)
print('getpdp',res[0] if isinstance(res,tuple) else res, '' if res[0]!='OK' else res[1][0][:20].hex())
