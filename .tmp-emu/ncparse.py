# Synthetic model of IpcRxNetCellInfoList payload -> LTE serving ECI, built
# from the EFUJ2 disassembly layout. Used only to validate layout arithmetic.
import struct
def parse(p):
    total = p[0] | (p[1]<<8)
    n_gsm_g, n_gsm, n_wcd_umts, n_umts, n_lte = p[7],p[8],p[9],p[10],p[11]
    off = 12
    lte=[]
    off += n_gsm_g*20 + n_gsm*20 + n_wcd_umts*32 + n_umts*31
    for _ in range(n_lte):
        d = p[off:off+20]
        gid = d[0]
        plmn = (d[1]<<16)|(d[2]<<8)|d[3]
        tac = d[4] | (d[5]<<8)
        cid = d[6] | (d[7]<<8) | (d[8]<<16) | (d[9]<<24)
        lte.append(dict(gid=gid, plmn=plmn, tac=tac, eci=cid,
                        pci=d[10]|(d[11]<<8), earfcn=d[12]|(d[13]<<16)))
        off += 20
    return total, lte, off
frame=bytes([0x07,0x00,0x00,0x00,0x08,0x11,0x03])
p=bytearray(64)
total=12+20
p[0]=total&0xff; p[1]=total>>8; p[6]=3
p[7]=0;p[8]=0;p[9]=0;p[10]=0;p[11]=1   # 1 LTE
o=12
p[o]=0x02           # gid = ECI (0x02)
p[o+1]=0x08; p[o+2]=0x08; p[o+3]=0x02   # MNC low 0x08, MCC 08, MNC high 02 -> 20408
p[o+4]=0x11; p[o+5]=0x22               # tac
p[o+6]=0x5a; p[o+7]=0xbc; p[o+8]=0x04; p[o+9]=0x00  # eci=0x0004bc5a
p[o+10]=0x2e; p[o+11]=0x00             # pci 46
print('total,lte,consumed =', parse(bytes(p[:total])))
