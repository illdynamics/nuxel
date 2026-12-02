#!/usr/bin/env python3
"""Run on device with the exact backup directory printed by deploy.py."""
import hashlib,json,os
from pathlib import Path
import shutil,subprocess,sys
root=Path(sys.argv[1]).resolve()
assert root.parent==Path('/var/lib/nuxel/rollback') and root.name.startswith('usbc-')
doc=json.loads((root/'manifest.json').read_text())
# Refuse to overwrite modifications made after our deployment.
for row in doc:
    dst=Path(row['target'])
    assert hashlib.sha256(dst.read_bytes()).hexdigest()==row['sha256'], str(dst)+' changed since deployment'
    if row['existed']:
        saved=root/str(dst).lstrip('/')
        assert hashlib.sha256(saved.read_bytes()).hexdigest()==row['old_sha256']
for row in reversed(doc):
    dst=Path(row['target'])
    if row['existed']:
        temp=dst.with_name(dst.name+'.usbc-rollback'); shutil.copy2(root/str(dst).lstrip('/'),temp)
        os.chown(temp,row['uid'],row['gid']); os.replace(temp,dst)
    else: dst.unlink()
subprocess.run(['systemctl','daemon-reload'],check=True)
subprocess.run(['systemctl','restart','nuxel-http-bridge','nuxel-incoming-call-watch','nuxel-usb-audio','nuxel-soundd'],check=True)
