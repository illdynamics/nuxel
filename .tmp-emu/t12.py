import sys; sys.path.insert(0,'.tmp-emu')
import emu
STR=emu.STR
A=STR+0x400; B=STR+0x500; C=STR+0x600
def pre(u): u.mem_write(A,b"ims.mnc008.mcc204.gprs\0"); u.mem_write(B,b"ims\0"); u.mem_write(C,b"\0")
# try x3=apn when x1 (cid) is w1, x2 maybe proto?
for x2 in (0,2,3,4):
  res=emu.run('IpcTxSetPdpContext',[2,x2,A,0,5],pre=pre)
  print('x1=2 x2=',x2,'x3=apn x4=0 x5=5',res if res[0]!='OK' else (res[0],len(res[1][0]),res[1][0][:44].hex()))
# try x5 selecting profile
for x5 in (1,2,4,10,20):
  res=emu.run('IpcTxSetPdpContext',[2,A,0,0,x5],pre=pre)
  print('x5=',x5,res if res[0]!='OK' else (res[0],res[1][0][:44].hex()))
