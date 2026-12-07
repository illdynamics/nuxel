#!/usr/bin/env python3
"""Opt-in registration for the Nuxel v0.9.5-beta launcher registry.
Run only after installing Nuxel Book Player; does not change security registry.
"""
import argparse,json,os,stat,tempfile,shutil
from pathlib import Path
ENTRY={"id":"org.nuxel.BookPlayer","name":"Nuxel Book Player","icon":"📚","iconAsset":"/api/v1/apps/icon/org.nuxel.BookPlayer","color":"#00DFF7","category":"media","type":"native","url":"org.nuxel.BookPlayer://","native_binary":"/usr/bin/nuxel-bookplayer","desktop_entry":"org.nuxel.BookPlayer.desktop","description":"Native GTK4 audiobook player","capabilities":[],"bridge_version":"1","docked":False,"status":"installed","runtime_state":"Native GTK4 RPM; device verification pending","install_source":"/usr/bin/nuxel-bookplayer","package":"nuxel-bookplayer","icon_origin":"gtk"}
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--registry",type=Path,default=Path("/etc/nuxel/app-registry/app_registry.json"))
    parser.add_argument("--remove",action="store_true")
    parser.add_argument("--apply",action="store_true",help="Without this option, only show the proposed change")
    a=parser.parse_args();p=a.registry
    if p.is_symlink():raise SystemExit("Refusing symlink registry")
    doc=json.loads(p.read_text())
    if doc.get("schema")!="nuxel.app-registry/1" or not isinstance(doc.get("apps"),list) or doc.get("bridge_version")!="1":
        raise SystemExit("Not the expected launcher registry; no change made")
    if not a.remove and not Path("/usr/bin/nuxel-bookplayer").is_file() and a.apply:raise SystemExit("Install RPM first")
    old=[x for x in doc["apps"] if x.get("id")==ENTRY["id"]]
    if a.remove and not old or not a.remove and old==[ENTRY]:print("No changes");return
    if old and not a.remove:raise SystemExit("Existing registration differs; review manually")
    doc["apps"]=[x for x in doc["apps"] if x.get("id")!=ENTRY["id"]]
    if not a.remove:doc["apps"].append(ENTRY)
    print(("Remove" if a.remove else "Add")+" org.nuxel.BookPlayer in "+str(p))
    if not a.apply:return
    info=p.stat()
    backup=p.with_name(p.name+".pre-nuxel-bookplayer")
    if not backup.exists():shutil.copy2(p,backup)
    fd,tmp=tempfile.mkstemp(prefix=".bookplayer-registry-",dir=p.parent)
    try:
        os.fchmod(fd,stat.S_IMODE(info.st_mode))
        if os.geteuid()==0:os.fchown(fd,info.st_uid,info.st_gid)
        with os.fdopen(fd,"w") as f:json.dump(doc,f,indent=2,ensure_ascii=False);f.write("\n");f.flush();os.fsync(f.fileno())
        os.replace(tmp,p)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)
    print("Registry changed; refresh the launcher. Backup: "+str(backup))
if __name__=="__main__":main()
