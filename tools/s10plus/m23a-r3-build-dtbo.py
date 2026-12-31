#!/usr/bin/env python3
"""Build a deterministic *reference* rev26 runtime camera DTBO offline.

The real runtime overlay workflow (kernel/s10plus/dts/runtime-overlay-readme.md)
requires the operator's live /sys/firmware/devicetree/base export because S-Boot
merge assigns phandles at boot.  Offline we can only prove the packaging and
parse path against a *synthetic* live tree using the documented, board-pinned
rail names from mk_runtime_overlay.py (identical to test-camera-runtime.py's
synthetic fixture).  The output is explicitly marked REFERENCE, never a device
observation; loader acceptance remains a separate M23B check.
"""
import importlib.util, pathlib, struct, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location(
    'overlay', ROOT / 'kernel/s10plus/dts/merged/mk_runtime_overlay.py')
overlay = importlib.util.module_from_spec(spec); spec.loader.exec_module(overlay)

out = pathlib.Path(__import__('os').environ.get('M23A_DTBO_OUT','/tmp/m23a-build/dtbo'))
live = out / 'reference-live-tree'
if live.exists():
    import shutil; shutil.rmtree(live)
live.mkdir(parents=True)
(live / 'model').write_bytes(overlay.MODEL.encode())
for i, (node_name, (output, name)) in enumerate(sorted(overlay.RAILS.items()), 1):
    node = live / output
    node.mkdir(parents=True, exist_ok=True)
    (node / 'regulator-name').write_bytes(name.encode() + b'\0')
    (node / 'phandle').write_bytes(struct.pack('>I', 0x300 + i))

src = (ROOT / 'kernel/s10plus/dts/nuxel-camera-v4l2.dtso').read_text()
rendered = overlay.render(src, live)
header = '''/* M23A R3 reference runtime overlay: rendered by mk_runtime_overlay.py
 * against a SYNTHETIC rev26 rail tree (documented PMIC names, not a live
 * handset dump).  For physical M23B, re-run mk_runtime_overlay.py with the
 * operator's read-only live FDT; never treat this file as that evidence.
 */
'''
dts = out / 'beyond2lte-rev26-runtime-camera-REFERENCE.dts'
dts.write_text(header + rendered)
dtbo = out / 'beyond2lte-rev26-runtime-camera-REFERENCE.dtbo'
if dtbo.exists():
    dtbo.unlink()
cp = subprocess.run(['dtc', '-q', '-q', '-@', '-I', 'dts', '-O', 'dtb',
                     '-o', str(dtbo), str(dts)], capture_output=True, text=True)
if cp.returncode:
    print('DTC_FAIL', cp.stderr); sys.exit(1)
print('DTBO_REFERENCE_OK', dtbo, dtbo.stat().st_size)
