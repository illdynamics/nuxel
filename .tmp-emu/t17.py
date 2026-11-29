import sys; sys.path.insert(0,'.tmp-emu')
import emu
STR=emu.STR
A=STR+0x400
def pre(u): u.mem_write(A,b"ims.mnc008.mcc204.gprs\0")
for proto in (0,2,3,4):
  res=emu.run('IpcTxSetPdpContext',[2,A,0,proto],pre=pre)
  print('proto',proto, res[0] if res[0]!='OK' else (res[0],res[1][0][:9].hex(), res[1][0][9:9+22]))
