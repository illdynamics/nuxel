import sys; sys.path.insert(0,'.tmp-emu')
import emu
STR=emu.STR
A=STR+0x400
def pre(u): u.mem_write(A,b"ims.mnc008.mcc204.gprs\0")
# try apn in each of x2,x3,x4,x5 positions (with 5 args, cid=2)
for pos in (1,2,3,4):
  res=emu.run('IpcTxSetPdpContext',[2,A,0,0,0,0],pre=pre) if pos==1 else None
  args=[2,0,0,0,0]
  # shift so apn at register pos (1..4) using ('x',N,val) markers
  vals=[('x',1,2)]
  # place A at desired reg, fill others 0 (x2..x5)
  for r in (2,3,4,5):
    vals.append(('x',r, A if r==pos+1 else 0))
  res=emu.run('IpcTxSetPdpContext',vals,pre=pre)
  print('apn@x%d'%(pos+1), res[0] if res[0]!='OK' else (res[0],res[1][0][:9].hex(), res[1][0][9:9+22]))
