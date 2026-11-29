import sys; sys.path.insert(0,'.tmp-emu')
import emu
STR=emu.STR
A=STR+0x400
def pre(u): u.mem_write(A,b"ims.mnc008.mcc204.gprs\0")
# x5 = int controlling open flag; try values; need x5 non-zero to hit +0x178 logic
for x5 in (1,2,3):
  res=emu.run('IpcTxSetPdpContext',[2,0,A,0,x5],pre=pre)
  print('x5=',x5,res if res[0]!='OK' else (res[0],len(res[1][0]),res[1][0][:56].hex()))
  if res[0]=='OK':
    b=res[1][0]
    # dump payload region offsets 8..40
    print('  payload[0..32]',b[7:7+32].hex())
    print('  tail0x100..0x110',b[0x100:0x110].hex() if len(b)>0x110 else 'short')
