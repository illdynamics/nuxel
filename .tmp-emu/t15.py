import sys; sys.path.insert(0,'.tmp-emu')
import emu
STR=emu.STR
A=STR+0x400
def pre(u): u.mem_write(A,b"ims.mnc008.mcc204.gprs\0")
# we want the full frame, not just first bytes
res=emu.run('IpcTxSetPdpContext',[2,0,A,0,0,0],pre=pre)
print('res', res[0])
b=res[1][0]
print('len', len(b))
print(full:=b.hex())
# pretty: dispatch by offset
print('hdr total',b[0]|(b[1]<<8))
for off in range(0,len(b),16):
  print(f'{off:03x} ', ' '.join(f'{x:02x}' for x in b[off:off+16]))
