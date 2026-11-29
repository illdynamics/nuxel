import sys; sys.path.insert(0,'.tmp-emu')
import emu
STR=emu.STR
A=STR+0x400
def pre(u): u.mem_write(A,b"ims\0")
C=((STR+0x800))
# proto is x4 (int). cid h1. apn x2. x3 maybe other string.
seen=set()
for proto in range(0,9):
  for x4 in (proto,):
    res=emu.run('IpcTxSetPdpContext',[2,0,A,x4,0,0],pre=pre)
    print('proto',proto,res if res[0]!='OK' else (res[0],res[1][0][:44].hex()))
