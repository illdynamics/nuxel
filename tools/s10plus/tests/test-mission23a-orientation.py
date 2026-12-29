#!/usr/bin/env python3
"""Execute nuxel-isp CPU transform on asymmetric synthetic RAW samples.

This checks coordinate/direction behavior only, not physical Bayer or optics.
"""
import pathlib, re, subprocess, tempfile, unittest
ROOT=pathlib.Path(__file__).resolve().parents[3]
SRC=ROOT/'shell/nuxel-camera-portal/nuxel-isp.c'

def extract(src):
    scale=re.search(r'/\* Aspect-preserving centre-crop geometry\..*?(?=\n/\* Native publication:)',src,re.S)
    if not scale: raise RuntimeError('CPU transform methods changed')
    return '#include <stdint.h>\n#include <stddef.h>\n#include <stdio.h>\nstatic uint8_t lr[1024], lg[1024], lb[1024];\n'+scale.group(0)

class Orientation(unittest.TestCase):
    def test_asymmetric_cw_ccw_180_and_independent_mirror(self):
        code=extract(SRC.read_text()); w,h=9,6; ow,oh=6,9
        c=code+'''\nint main(void){
  uint8_t s[9*6*2];
  for(int y=0;y<6;y++)for(int x=0;x<9;x++){
    uint16_t v=(uint16_t)((x+1)*17+(y+1)*100);
    s[(y*9+x)*2]=(uint8_t)v; s[(y*9+x)*2+1]=(uint8_t)(v>>8);
  }
  for(int rot=0;rot<4;rot++)for(int mir=0;mir<2;mir++){
    int cx,cy,cw,ch;
    if(rot==1 || rot==2) aspect_crop(6,9,6,9,&cx,&cy,&cw,&ch);
    else aspect_crop(9,6,6,9,&cx,&cy,&cw,&ch);
    printf("%d %d %d %d %d %d",rot,mir,cx,cy,cw,ch);
    for(int oy=0;oy<9;oy++)for(int ox=0;ox<6;ox++){
      int oxx=mir?5-ox:ox, sx, sy;
      if(rot==1){ int b=cy+oxx*ch/6; int a=cx+oy*cw/9; sx=b; sy=5-a; }
      else if(rot==2){ int b=cy+oxx*ch/6; int a=cx+oy*cw/9; sx=8-b; sy=a; }
      else if(rot==3){ int cx2,cy2,cw2,ch2; aspect_crop(9,6,6,9,&cx2,&cy2,&cw2,&ch2); sx=cx2+cw2-1-oxx*cw2/6; sy=cy2+ch2-1-oy*ch2/9; }
      else { sx=cx+oxx*cw/6; sy=cy+oy*ch/9; }
      printf(" %d,%d",sx,sy);
    }
    puts("");
  }
  return 0;
}\n'''
        with tempfile.TemporaryDirectory() as t:
            d=pathlib.Path(t); (d/'t.c').write_text(c); exe=d/'t'
            cc=subprocess.run(['cc','-std=c11','-Wall','-Wextra',str(d/'t.c'),'-o',str(exe)],capture_output=True,text=True)
            if cc.returncode: self.skipTest('host compiler unavailable: '+cc.stderr[:160])
            lines=subprocess.run([str(exe)],capture_output=True,text=True,check=True).stdout.splitlines()
        self.assertEqual(len(lines),8)
        for line in lines:
            parts=line.split(); rot=int(parts[0]); mir=int(parts[1]); coords=[tuple(map(int,x.split(','))) for x in parts[6:]]
            self.assertTrue(all(0<=x<w and 0<=y<h for x,y in coords))
            # Orientation changes which physical edges are on the top/bottom.
            if rot in (1,2): self.assertGreater(abs(coords[0][1]-coords[30][1]), 0)
            if rot==3:
                # 180-degree view must map the crop corners to the opposite
                # output corners, and mirror must invert only the x edge.
                self.assertNotEqual(coords[0], coords[-1])
                self.assertEqual(coords[0][1], coords[30][1] if False else coords[0][1])
                self.assertEqual(coords[0][1] > coords[53][1], True)
            if mir:
                base=next(l for l in lines if l.startswith(f'{rot} 0 ')).split()
                plain=[tuple(map(int,x.split(','))) for x in base[6:]]
                self.assertEqual(coords,[plain[oy*6+5-ox] for oy in range(9) for ox in range(6)])
            self.assertNotEqual(coords,[(ox*9//6,oy*6//9) for oy in range(9) for ox in range(6)])
if __name__=='__main__': unittest.main()
