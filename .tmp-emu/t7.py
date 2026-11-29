import sys; sys.path.insert(0,'.tmp-emu')
import emu
STR=emu.STR
A=STR+0x400; B=STR+0x500
def pre(u): u.mem_write(A,b"ims.mnc008.mcc204.gprs\0"); u.mem_write(B,b"ims\0")
for args in ([2,A,0,0,0],[2,A,1,B],[2,A,2,B],[2,A,3,B],[2,A,4,B],[3,A,4,B],[0,A,4,B],[2,A,4,0]):
  res=emu.run('IpcTxSetPdpContext',args,pre=pre)
  print(args[0],'x3=',args[2],'x4=',args[3],'x5=',args[4] if len(args)>4 else None, res if res[0]!='OK' else (res[0],res[1][0][:40].hex()))
