import sys; sys.path.insert(0,'.tmp-emu')
import emu
STR=emu.STR
A=STR+0x400; B=STR+0x500
def pre(u): u.mem_write(A,b"ims.mnc008.mcc204.gprs\0"); u.mem_write(B,b"ims\0")
for args in ([2,0,A],[2,0,A,B],[2,0,A,0,0],[2,0,A,0,0,0]):
  res=emu.run('IpcTxSetPdpContext',args,pre=pre)
  print(len(args),'args x4=',args[3] if len(args)>3 else None, res if res[0]!='OK' else (res[0],res[1][0][:44].hex()))
