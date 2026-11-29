import sys; sys.path.insert(0,'.tmp-emu')
import emu
STR=emu.STR
U=STR+0x100  # user string
P=STR+0x300  # pass string
PR=STR+0x500 # proxy string
proxy=b"2a02:a47e:e000:100::116\0"
user=b"123456789012345@ims.mnc008.mcc204.3gppnetwork.org\0"
def pre(u):
    u.mem_write(STR,proxy); u.mem_write(U,user); u.mem_write(P,b"\0")
# normal IMS SIP config: (proxy,user,pass,auth,proto)
res=emu.run('IpcTxSetSipParam',[STR,U,P,0,3],pre=pre)
print('res',res[0] if isinstance(res,tuple) else res)
if res[0]=='OK':
    fr=res[1][0]
    print('len',len(fr))
    print('hex',fr.hex())
