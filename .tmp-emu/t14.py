import sys; sys.path.insert(0,'.tmp-emu')
import emu
STR=emu.STR
A=STR+0x400; B=STR+0x500
def pre(u): u.mem_write(A,b"ims.mnc008.mcc204.gprs\0"); u.mem_write(B,b"ims\0")
res=emu.run('IpcTxSetPdpContext',[2,0,0,A,5],pre=pre)  # x5=5 activates
print('apn x3 with x5=5:',res if res[0]!='OK' else (res[0],len(res[1][0]),res[1][0][:56].hex()))
if res[0]=='OK':
  b=res[1][0]; print('payload',b[7:7+40].hex())
res=emu.run('IpcTxSetPdpContext',[2,3,0,A,5],pre=pre)  # also set x2<-proto?
print('apn x3 proto x2=3 x5=5:',res if res[0]!='OK' else (res[0],len(res[1][0]),res[1][0][:56].hex()))
if res[0]=='OK':
  b=res[1][0]; print('payload',b[7:7+40].hex())
