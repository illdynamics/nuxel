#!/usr/bin/env python3
"""Restore a prior jack-audio deployment backup by exact path."""
import argparse
import json
import shlex
import subprocess
from pathlib import Path

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--host',default='root@10.11.12.99')
    p.add_argument('--key',default=str(Path.home()/'.ssh/wicked_wqn_id_rsa'))
    p.add_argument('backup')
    a=p.parse_args()
    remote=r'''
import json,pathlib,shutil,subprocess,sys
backup=pathlib.Path(sys.argv[1]); manifest=backup/'manifest.json'
if not manifest.exists():
    raise SystemExit('backup manifest not found: '+str(manifest))
doc=json.loads(manifest.read_text())
for row in doc:
    dst=pathlib.Path(row['target']); saved=backup/str(dst).lstrip('/')
    if 'old_sha256' in row and saved.exists():
        temp=dst.with_name(dst.name+'.jack-rollback'); shutil.copy2(saved,temp)
        os.chmod(temp,row['mode']); os.chown(temp,row['uid'],row['gid']); os.replace(temp,dst)
    elif not dst.exists():
        # No prior file: remove the deployed copy so the path returns to absent.
        dst.unlink(missing_ok=True)
subprocess.run(['systemctl','restart','nuxel-usb-audio','nuxel-soundd'],check=True)
print(json.dumps({'restored':len(doc),'backup':str(backup)}))
'''
    ssh=['ssh','-i',a.key,a.host]
    subprocess.run(ssh+['python3 - '+shlex.quote(a.backup)],input=remote,text=True,check=True)
if __name__=='__main__': main()
