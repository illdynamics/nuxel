#!/usr/bin/env python3
"""Transform the staged camera overlay .dtso into a runtime kernel-overlay blob
for Linux 4.14 of_overlay_create():
 - bake live tree phandles for regulators and sensor-module nodes (not in live __symbols__)
 - drop labels on the 5 existing-vendor I2C sensor nodes (avoid phandle conflict when merging)
 - convert sensor-module disable (target-path) fragments (only if requested)
"""
import re, sys

src=open(sys.argv[1]).read()
out=sys.argv[2]
keep_fimc_disable = '--keep-fimc-disable' in sys.argv

# 1. bake live-tree phandles for labels absent from live __symbols__
ph = {
 '__ldo1_reg':0x3aa,'__ldo2_reg':0x3ab,'__ldo3_reg':0x3ac,'__ldo4_reg':0x3ad,'__ldo5_reg':0x3ae,'__ldo6_reg':0x3af,
 '_buck2_reg':0x398,'_ldo3_reg':0x39a,'_ldo4_reg':0x39b,'_ldo5_reg':0x39c,'_ldo6_reg':0x39d,'_ldo7_reg':0x39e,
 '_ldo8_reg':0x39f,'_ldo11_reg':0x3a1,'_ldo13_reg':0x3a3,'_ldo14_reg':0x3a4,'_ldo15_reg':0x3a5,
 'fimc_is_sensor_2l4':0x361,'fimc_is_sensor_3m3':0x362,'fimc_is_sensor_3p9':0x363,'fimc_is_sensor_3j1':0x365,'fimc_is_sensor_4ha':0x366,
}
# the &fimc_is_sensor_* are used in '&fimc_is_sensor_2l4 { status="disabled"; };' node-ref form too.
# We handle those separately (target-path fragments). So first convert those 5 node-ref blocks
# to target-path fragments inside root.  We do that by replacing the top-level forms.
for lbl,path in [('fimc_is_sensor_2l4','/fimc-is_sensor_2l4@20'),('fimc_is_sensor_3m3','/fimc-is_sensor_3m3@5A'),
                 ('fimc_is_sensor_3p9','/fimc-is_sensor_3p9@2D'),('fimc_is_sensor_3j1','/fimc-is_sensor_3j1@10'),
                 ('fimc_is_sensor_4ha','/fimc-is_sensor_4ha@10')]:
    # match  &fimc_is_sensor_xxx { ... };
    pat = re.compile(r'&'+lbl+r'\s*\{[^}]*\}\s*;\s*', re.S)
    d_tmp = pat.sub('', src)
    if d_tmp != src:
        src = d_tmp
        # add a target-path fragment inside root
        frag = ('\tfragment@0x%X {\n\t\ttarget-path = "%s";\n\t\t__overlay__ { status = "disabled"; };\n\t};\n'
                % (hash(lbl)&0xffff, path))
        # insert after the 'dtbo-hw_rev_end' property if it exists, else after '{'
        m=re.search(r'(dtbo-hw_rev_end = <0xff>;\n)', src)
        if m: src = src[:m.end()] + frag + src[m.end():]
        else: src = src.replace('/ {\n', '/ {\n'+frag, 1)

# now bake the regulator + sensor-module phandles (skip those already converted)
for lbl,val in ph.items():
    src = re.sub(r'&'+re.escape(lbl)+r'(?![A-Za-z0-9_])', '0x%x'%val, src)

# 2. drop labels on the 5 existing vendor I2C sensor nodes
for lbl in ['s5k2l4','s5k3m3','s5k3p9','s5k3j1','s5k4ha']:
    src = re.sub(r'\b'+lbl+r'\s*:\s*(fimc-is-[0-9a-z]+@[0-9A-Fa-f]+)\s*\{', r'\1 {', src)

# 3. optionally drop FIMC platform-node disables (the ones that crash the vendor driver notifier)
if not keep_fimc_disable:
    src = re.sub(r'&fimc_is\s*\{\s*status\s*=\s*"disabled";\s*\};', '', src)
    src = re.sub(r'&fimc_is_sensor[0-5]\s*\{\s*status\s*=\s*"disabled";\s*\};\s*', '', src)
    src = re.sub(r'\tfragment@0x[0-9A-Fa-f]+\s*\{\s*target-path\s*=\s*"/fimc-is_sensor_[^"]*";\s*__overlay__\s*\{\s*status\s*=\s*"disabled";\s*\};\s*\};\s*', '', src)

open(out,'w').write(src)
print('wrote',out)
