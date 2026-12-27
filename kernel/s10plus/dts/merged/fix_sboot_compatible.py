#!/usr/bin/env python3
"""Fix the Samsung S-Boot DTBO incompatibilities in a decompiled overlay .dts:

1. The `compatible` string must be the EXACT board string S-Boot matches on
   (case-sensitive): `"samsung,BEYOND2LTE EUR OPEN 26", "samsung,EXYNOS9820"`.
   The merge scripts emitted `"samsung,beyond2lte", "samsung,exynos9820"`.

2. Samsung's patched dtc (and S-Boot's parser) requires BOTH the legacy
   `linux,phandle` AND the modern `phandle` property on every phandle-bearing
   node. Standard dtc -@ emits only `phandle`; S-Boot rejects the result.

Usage: python3 fix_sboot_compatible.py <input.dts> <output.dts>
Then: dtc -I dts -O dtb -@ -o <out.dtbo> <output.dts>
"""
import re, sys

def main(inp, outp):
    d = open(inp).read()
    old = 'compatible = "samsung,beyond2lte", "samsung,exynos9820";'
    new = 'compatible = "samsung,BEYOND2LTE EUR OPEN 26", "samsung,EXYNOS9820";'
    if old in d:
        d = d.replace(old, new)
        print("fixed compatible string")
    else:
        print("NOTE: exact-vendor compatible not found; leaving as-is (may already be correct)")

    # Add linux,phandle before every phandle = <0xNN>;
    lines = d.split('\n')
    out = []
    added = 0
    for line in lines:
        m = re.match(r'^(\s*)phandle\s*=\s*<(0x[0-9a-fA-F]+)>;', line)
        if m:
            indent, val = m.group(1), m.group(2)
            out.append(indent + 'linux,phandle = <' + val + '>;')
            out.append(indent + 'phandle = <' + val + '>;')
            added += 1
        else:
            out.append(line)
    d = '\n'.join(out)
    open(outp, 'w').write(d)
    print(f"added {added} linux,phandle properties; wrote {outp}")

if __name__ == '__main__':
    if len(sys.argv) != 3:
        print(__doc__)
        sys.exit(1)
    main(sys.argv[1], sys.argv[2])
