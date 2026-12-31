import sys
W,H=2016,1512
OW,OH=1080,1920
rot=1
# aspect_crop(H,W,OW,OH) for rot 1
def aspect_crop(W,H,OW,OH):
    cw,ch,cx,cy=W,H,0,0
    if W*OH > OW*H:
        cw=((H*OW+OH//2)//OH)&~1
        if cw<2: cw=2
        if cw>W: cw=W&~1
        cx=((W-cw)//2)&~1
    elif W*OH < OW*H:
        ch=((W*OH+OW//2)//OW)&~1
        if ch<2: ch=2
        if ch>H: ch=H&~1
        cy=((H-ch)//2)&~1
    return cx,cy,cw,ch
cx,cy,cw,ch=aspect_crop(H,W,OW,OH)
print("crop",cx,cy,cw,ch, file=sys.stderr)
raw=open("/root/m21-isp-build/raw.bin","rb").read(W*H*2)
black,white=65,1023
range_=white-black
# LUTs: gamma 2.2 on (v-black)/range
lut=[int(255*(max(0,min(1,(v-black)/range_))**(1/2.2))+0.5) for v in range(1024)]
def R16(off): return raw[off] | (raw[off+1]<<8)
Y=bytearray(OW*OH); UV=bytearray(OW*OH//2)
for oy in range(OH):
    for ox in range(OW):
        a=cx+(ox*cw)//OW
        b=cy+(oy*ch)//OH
        sx=b; sy=H-1-a
        if sx>=W: sx=W-1
        if sy>=H: sy=H-1
        x0=sx-1 if sx else sx; x1=sx+1 if sx+1<W else sx
        y0=sy-1 if sy else sy; y1=sy+1 if sy+1<H else sy
        c=R16((sy*W+sx)*2)&0x3ff
        if not(sy&1) and not(sx&1):
            gv=c; rr=R16((sy*W+x1)*2)&0x3ff; bb=R16((y1*W+sx)*2)&0x3ff
            yv=lut[gv]; ru=lut[rr]; bv=lut[bb]
        elif not(sy&1) and (sx&1):
            rr=c; ga=(R16((sy*W+x0)*2)+R16((sy*W+x1)*2)+R16((y0*W+sx)*2)+R16((y1*W+sx)*2)+2)>>2
            gv=lut[ga&0x3ff]; bb=lut[R16((y1*W+x0)*2)&0x3ff]; yv=gv; ru=lut[rr]; bv=bb
        elif (sy&1) and not(sx&1):
            bb=c; ga=(R16((sy*W+x0)*2)+R16((sy*W+x1)*2)+R16((y0*W+sx)*2)+R16((y1*W+sx)*2)+2)>>2
            gv=lut[ga&0x3ff]; rr=lut[R16((y0*W+x1)*2)&0x3ff]; yv=gv; ru=rr; bv=lut[bb]
        else:
            gv=c; rr=R16((y0*W+sx)*2)&0x3ff; bb=R16((sy*W+x0)*2)&0x3ff
            yv=lut[gv]; ru=lut[rr]; bv=lut[bb]
        yy=(66*ru+129*yv+25*bv)>>8
        Y[oy*OW+ox]=max(0,min(255,yy+16))
        if not(ox&1) and not(oy&1):
            U=(-38*ru-74*yv+112*bv)>>8
            V=(112*ru-94*yv-18*bv)>>8
            UV[(oy//2)*OW+ox]=max(0,min(255,U+128))
            UV[(oy//2)*OW+ox+1]=max(0,min(255,V+128))
open("/root/m21-isp-build/ref_nv12.bin","wb").write(bytes(Y)+bytes(UV))
print("done", file=sys.stderr)
