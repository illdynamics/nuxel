#!/usr/bin/env python3
"""Scoped userspace deployment with hashes, backups, atomic replacement and rollback.
No kernel/module/partition writes and no modem or compositor restart.
"""
import argparse
import hashlib
import json
from pathlib import Path
import shlex
import subprocess
import tarfile
import tempfile
import time

ROOT = Path(__file__).resolve().parents[3]
FILES = {
    'tools/hardware/usb-c-audio/audio-status.py': '/usr/lib/nuxel/nuxel-audio-status.py',
    'services/nuxel-s10/bin/nuxel-audio-status': '/usr/bin/nuxel-audio-status',
    'services/nuxel-bridge/src/api.py': '/usr/lib/nuxel/nuxel-bridge/api.py',
    'services/nuxel-bridge/src/lock_controls.py': '/usr/lib/nuxel/nuxel-bridge/lock_controls.py',
    'services/nuxel-sound/nuxel_audio_outputs.py': '/usr/lib/nuxel/nuxel_audio_outputs.py',
    'services/nuxel-sound/nuxel-usb-audio': '/usr/libexec/nuxel/nuxel-usb-audio',
    'services/nuxel-incoming-call/nuxel-incoming-call-watch.service': '/etc/systemd/system/nuxel-incoming-call-watch.service',
}
for rel in ('index.html', 'js/lockscreen.js', 'js/lockscreen-controls.js', 'css/lockscreen.css'):
    FILES['pwa/nuxel-home/' + rel] = '/usr/share/nuxel/pwa/nuxel-home/' + rel

REMOTE = r'''
import hashlib,json,os,pathlib,shutil,subprocess,sys
stage=pathlib.Path(sys.argv[1]); backup=pathlib.Path(sys.argv[2])
assert os.uname().machine=='aarch64'
assert pathlib.Path('/sys/devices/platform/10c00000.usb').exists()
doc=json.loads((stage/'manifest.json').read_text())
backup.mkdir(parents=True,exist_ok=False)
for row in doc:
    src=stage/row['source']; dst=pathlib.Path(row['target'])
    assert hashlib.sha256(src.read_bytes()).hexdigest()==row['sha256']
    row['existed']=dst.exists()
    if dst.exists():
        saved=backup/str(dst).lstrip('/'); saved.parent.mkdir(parents=True,exist_ok=True)
        shutil.copy2(dst,saved)
        st=dst.stat(); row['mode']=st.st_mode&0o777; row['uid']=st.st_uid; row['gid']=st.st_gid
        row['old_sha256']=hashlib.sha256(dst.read_bytes()).hexdigest()
    else:
        row.update(uid=0,gid=0)
(backup/'manifest.json').write_text(json.dumps(doc,indent=2))
for row in doc:
    src=stage/row['source']; dst=pathlib.Path(row['target']); dst.parent.mkdir(parents=True,exist_ok=True)
    temp=dst.with_name(dst.name+'.usbc-new'); shutil.copyfile(src,temp)
    os.chmod(temp,row['mode']); os.chown(temp,row['uid'],row['gid']); os.replace(temp,dst)
    assert hashlib.sha256(dst.read_bytes()).hexdigest()==row['sha256']
subprocess.run(['systemctl','daemon-reload'],check=True)
subprocess.run(['systemctl','restart','nuxel-http-bridge','nuxel-incoming-call-watch','nuxel-usb-audio','nuxel-soundd'],check=True)
print(json.dumps({'backup':str(backup),'files':len(doc),'verified':True}))
'''

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--host',default='root@10.11.12.99')
    p.add_argument('--key',default=str(Path.home()/'.ssh/wicked_wqn_id_rsa'))
    p.add_argument('--apply',action='store_true')
    p.add_argument('--watcher-binary',type=Path,required=True)
    a=p.parse_args()
    files=dict(FILES); files[str((ROOT/'services/nuxel-s10/bin/nuxel-audio-status').resolve())]='/usr/local/bin/nuxel-audio-status'; files[str(a.watcher_binary.resolve())]='/usr/libexec/nuxel/nuxel-incoming-call-watch'
    stamp=time.strftime('%Y%m%dT%H%M%SZ',time.gmtime())
    remote='/root/usbc-deploy-'+stamp
    backup='/var/lib/nuxel/rollback/usbc-'+stamp
    with tempfile.TemporaryDirectory() as d:
        d=Path(d); manifest=[]
        for i,(src,target) in enumerate(files.items()):
            path=ROOT/src
            manifest.append(dict(source=str(i),target=target,sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                                 mode=0o755 if '/libexec/' in target or '/bin/' in target else 0o644))
        (d/'manifest.json').write_text(json.dumps(manifest,indent=2))
        (d/'install.py').write_text(REMOTE)
        with tarfile.open(d/'payload.tar','w') as archive:
            archive.add(d/'manifest.json',arcname='manifest.json'); archive.add(d/'install.py',arcname='install.py')
            for i,src in enumerate(files): archive.add(ROOT/src,arcname=str(i))
        print(json.dumps({'backup':backup,'manifest':manifest},indent=2))
        if not a.apply: return
        ssh=['ssh','-i',a.key,a.host]
        subprocess.run(ssh+['mkdir -p '+shlex.quote(remote)],check=True)
        subprocess.run(['scp','-i',a.key,str(d/'payload.tar'),a.host+':'+remote+'/payload.tar'],check=True)
        command='tar -xf '+shlex.quote(remote+'/payload.tar')+' -C '+shlex.quote(remote)
        command+=' && python3 '+shlex.quote(remote+'/install.py')+' '+shlex.quote(remote)+' '+shlex.quote(backup)
        subprocess.run(ssh+[command],check=True)
if __name__=='__main__': main()
