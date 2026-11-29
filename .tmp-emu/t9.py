import sys; sys.path.insert(0,'.tmp-emu')
import emu
STR=emu.STR
A=STR+0x400; A2=STR+0x500
# apn is x2 (w2? no: h1=cid,x2=apn). The strlen-checked field is x3(apn). Try cid as w1 (x1).
def pre(u): u.mem_write(A,b"ims.mnc008.mcc204.gprs\0"); u.mem_write(A2,b"ims\0")
for args in ([2,A,0,0,0],[2,A,1,0,0],[2,A,0,1,0],[2,A,0,0,1],[2,A2,0,0,0],[2,A,0,2],[2,A,0,3]):
  res=emu.run('IpcTxSetPdpContext',args,pre=pre)
  print(args[0],'x3=',args[2],'x4=',args[3],'x5=',args[4] if len(args)>4 else None, res if res[0]!='OK' else (res[0],res[1][0][:44].hex()))
