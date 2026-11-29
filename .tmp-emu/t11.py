import sys; sys.path.insert(0,'.tmp-emu')
import emu
STR=emu.STR
A=STR+0x400
def pre(u): u.mem_write(A,b"ims\0")
for cid in (1,2,3):
  res=emu.run('IpcTxSetPdpContext',[cid,0,A,0,0,0],pre=pre)
  print('cid',cid,res if res[0]!='OK' else (res[0],res[1][0][:44].hex()))
# define proto variants full
for proto in (2,3,4):
  res=emu.run('IpcTxDefinePdpContext',[A,0,proto,1,0,0],pre=pre)
  b=res[1][0]
  print('define',proto,'len',len(b),'hex',b[:20].hex())
