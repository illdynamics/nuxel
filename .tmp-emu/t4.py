import sys; sys.path.insert(0,'.tmp-emu')
import emu
STR=emu.STR
A=STR+0x400
def pre(u): u.mem_write(A,b"ims\0")
for args in ([2,0x11,A],[2,0,A],[1,0x11,A]):
  res=emu.run('IpcTxSetPdpContext',args,pre=pre)
  print('set',args,res if res[0]!='OK' else (res[0],res[1][0][:40].hex()))
