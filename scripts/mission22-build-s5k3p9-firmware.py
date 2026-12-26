#!/usr/bin/env python3
"""Append stock full-resolution 3P9 mode before the existing master table."""
import hashlib
import pathlib
import re
import struct
ROOT=pathlib.Path(__file__).resolve().parents[1]
source=(ROOT/'pwn/camera-tables-src/fimc-is-cis-3p9-setA.h').read_text()
name='sensor_3p9_setfile_A_4608x3456_30fps'
match=re.search(r'const u32 '+name+r'\[\] = \{(.*?)\};',source,re.S)
assert match
values=[int(x,16) for x in re.findall(r'0x[0-9A-Fa-f]+',match.group(1))]
assert len(values)%3==0
ops=b''.join(struct.pack('<HHB',*values[i:i+3]) for i in range(0,len(values),3))
path=ROOT/'pwn/s5k-firmware-out/s5k3p9.s5k'
old=path.read_bytes()
oldsha='23632888525d5cb24cf3a4fdb5cede3065eb7f445e291a9aa3f3bf7dde662a9c'
if struct.unpack_from('<H',old,14)[0]==4:
    print('Already generated:',hashlib.sha256(old).hexdigest()); raise SystemExit(0)
assert hashlib.sha256(old).hexdigest()==oldsha
assert struct.unpack_from('<HH',old,14)==(3,1)
global_desc=struct.unpack_from('<HHII',old,24)
mode_desc=struct.unpack_from('<HHII',old,36)
master_desc=struct.unpack_from('<HHII',old,48)
burst=struct.unpack_from('<II',old,60)
assert [global_desc[0],mode_desc[0],master_desc[0]]==[0,256,1]
new=bytearray(old[:24]); struct.pack_into('<H',new,14,4)
struct.pack_into('<I',new,20,len(old)+12+len(ops))
for ident,res,offset,count in (global_desc,mode_desc):
    new+=struct.pack('<HHII',ident,res,offset+12,count)
new+=struct.pack('<HHII',257,0,master_desc[2]+12,len(ops)//5)
new+=struct.pack('<HHII',master_desc[0],master_desc[1],master_desc[2]+12+len(ops),master_desc[3])
new+=struct.pack('<II',burst[0]+12+len(ops),burst[1])
new+=old[68:master_desc[2]]+ops+old[master_desc[2]:]
assert len(new)==struct.unpack_from('<I',new,20)[0]
sha=hashlib.sha256(new).hexdigest(); path.write_bytes(new)
for target in ('pwn/s5k-firmware-out/s5k-fw-manifest.h','drivers/s10-camera-v4l2/s5k-fw-manifest.h'):
    p=ROOT/target; data=p.read_text().replace(oldsha,sha); assert sha in data; p.write_text(data)
print(name,len(ops)//5,'writes',sha)
