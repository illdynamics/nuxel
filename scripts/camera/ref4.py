import sys
import os
W=int(os.environ.get("SW",2016)); H=int(os.environ.get("SH",1512)); OW,OH=1080,1920
TONE=[0,21,29,34,39,43,47,50,53,56,59,62,64,66,69,71,73,75,77,79,81,82,84,86,88,89,91,92,94,95,97,98,100,101,103,104,105,107,108,109,110,112,113,114,115,116,118,119,120,121,122,123,124,125,126,127,129,130,131,132,133,134,135,136,137,137,138,139,140,141,142,143,144,145,146,147,148,148,149,150,151,152,153,154,154,155,156,157,158,159,159,160,161,162,163,163,164,165,166,166,167,168,169,169,170,171,172,172,173,174,175,175,176,177,177,178,179,179,180,181,182,182,183,184,184,185,186,186,187,188,188,189,190,190,191,191,192,193,193,194,195,195,196,197,197,198,198,199,200,200,201,201,202,203,203,204,204,205,206,206,207,207,208,209,209,210,210,211,211,212,213,213,214,214,215,215,216,217,217,218,218,219,219,220,220,221,221,222,223,223,224,224,225,225,226,226,227,227,228,228,229,229,230,230,231,231,232,232,233,233,234,234,235,235,236,236,237,237,238,238,239,239,240,240,241,241,242,242,243,243,244,244,245,245,246,246,247,247,248,248,249,249,250,250,250,251,251,252,252,253,253,254,254,255,255,255]
black,white=65,1023; rng=white-black
LUT=[0]*1024
for v in range(1024):
    d=v-black
    r=0 if d<=0 else min(255,(d*65536)//(rng*256))
    LUT[v]=TONE[r]
def aspect_crop(W,H,OW,OH):
    cw,ch,cx,cy=W,H,0,0
    if W*OH>OW*H:
        cw=((H*OW+OH//2)//OH)&~1; cw=max(2,min(cw,W&~1)); cx=max(0,((W-cw)//2)&~1)
    elif W*OH<OW*H:
        ch=((W*OH+OW//2)//OW)&~1; ch=max(2,min(ch,H&~1)); cy=max(0,((H-ch)//2)&~1)
    return cx,cy,cw,ch
cx,cy,cw,ch=aspect_crop(H,W,OW,OH)
idx=int(sys.argv[3]) if len(sys.argv)>3 else 0
f=open(sys.argv[1],"rb"); f.seek(idx*W*H*2); raw=f.read(W*H*2); f.close()
def R16(off): return raw[off] | (raw[off+1]<<8)
Y=bytearray(OW*OH); UV=bytearray(OW*OH//2)
for oy in range(OH):
    for ox in range(OW):
        a=cx+(ox*cw)//OW; b=cy+(oy*ch)//OH
        sx=b; sy=H-1-a
        if sx>=W: sx=W-1
        if sy>=H: sy=H-1
        x0=sx-1 if sx else sx; x1=sx+1 if sx+1<W else sx
        y0=sy-1 if sy else sy; y1=sy+1 if sy+1<H else sy
        c=R16((sy*W+sx)*2)&0x3ff
        if not(sy&1) and not(sx&1):
            gv=c; rr=R16((sy*W+x1)*2)&0x3ff; bb=R16((y1*W+sx)*2)&0x3ff
            yv=LUT[gv]; ru=LUT[rr]; bv=LUT[bb]
        elif not(sy&1) and (sx&1):
            ga=(R16((sy*W+x0)*2)+R16((sy*W+x1)*2)+R16((y0*W+sx)*2)+R16((y1*W+sx)*2)+2)>>2
            yv=LUT[ga&0x3ff]; ru=LUT[c]; bv=LUT[R16((y1*W+x0)*2)&0x3ff]
        elif (sy&1) and not(sx&1):
            ga=(R16((sy*W+x0)*2)+R16((sy*W+x1)*2)+R16((y0*W+sx)*2)+R16((y1*W+sx)*2)+2)>>2
            yv=LUT[ga&0x3ff]; ru=LUT[R16((y0*W+x1)*2)&0x3ff]; bv=LUT[c]
        else:
            yv=LUT[c]; ru=LUT[R16((y0*W+sx)*2)&0x3ff]; bv=LUT[R16((sy*W+x0)*2)&0x3ff]
        yy=(66*ru+129*yv+25*bv)>>8
        Y[oy*OW+ox]=max(0,min(255,yy+16))
        if not(ox&1) and not(oy&1):
            U=(-38*ru-74*yv+112*bv)>>8; V=(112*ru-94*yv-18*bv)>>8
            UV[(oy//2)*OW+ox]=max(0,min(255,U+128)); UV[(oy//2)*OW+ox+1]=max(0,min(255,V+128))
open(sys.argv[2],"wb").write(bytes(Y)+bytes(UV))
print(sys.argv[2],"done")
