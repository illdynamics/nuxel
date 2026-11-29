import sys; sys.path.insert(0,'.tmp-emu')
import emu
STR=emu.STR
A=STR+0x400
def pre(u): u.mem_write(A,b"ims\0")
for args in ([2,A,0,0,0],[2,0,A,0,0],[2,A,0,0,0,0]):
  res=emu.run('IpcTxSetPdpContext',args,pre=pre)
  print(args, res if res[0]!='OK' else (res[0],res[1][0][:36].hex()))
