'use strict';
// Source wiring checks, not a physical boot or a full systemd solver.
const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const paths = {
  "builder": "images/s10plus/build-phone-rootfs-inside-fedora.sh",
  "manifest": "tools/beta/live/nuxel-31000-preload-cinema-manifest.json",
  "verifier": "tools/pwnage31000/verify-preload-cinema.py",
  "graph": "tools/s10plus/a33/verify-service-graph.py",
  "unit": "services/nuxel-preload-cinema/nuxel-preload-cinema.service",
  "session": "tools/s10plus/a45/nuxel-session.sh",
  "gpu": "release/s10plus/gpu/nuxel-session.sh"
};
function check(f) {
 const errors=[], assert=(ok,msg)=>{if(!ok)errors.push(msg);};
 const builder=f.builder, unit=f.unit, manifest=JSON.parse(f.manifest);
 const live=manifest.groups[0], link="multi-user.target.wants/nuxel-preload-cinema.service";
 assert(builder.includes('"/nuxel/services/nuxel-preload-cinema/nuxel-preload-cinema"')||builder.includes('/nuxel/services/nuxel-preload-cinema/nuxel-preload-cinema \\' ),"controller still provisioned");
 assert(builder.includes('"$STAGE/etc/systemd/system/nuxel-preload-cinema.service"'),"unit still provisioned");
 assert(builder.includes('"$STAGE/etc/nuxel/boot/preload-cinema.json"'),"config still provisioned");
 assert(!builder.includes(link),"duplicate builder trigger absent");
 assert(!/^\s*(?:WantedBy|RequiredBy|Alias|Also)\s*=/m.test(unit),"manual unit not install-enabled");
 assert(live.declared_reload==="systemctl daemon-reload" && live.restart_service===null,"manifest activation is reload only");
 assert(live.health_check.includes("test ! -L /etc/systemd/system/"+link)&&live.health_check.includes("test ! -e /etc/systemd/system/"+link),"manifest detects stale or dangling link");
 assert(live.health_check.includes("nuxel-preload-cinema --early"),"manifest checks session launch command");
 assert(f.graph.includes('"nuxel-preload-cinema.service":\n        "PWNAGE-36000'),"graph validator forbids enablement");
 for(const k of ["session","gpu"]){
   const s=f[k], owner=s.indexOf(": > /run/nuxel-preload-session.owner"), early=s.indexOf("nohup /usr/lib/nuxel/nuxel-preload-cinema --early"), launcher=s.indexOf("exec /usr/lib/nuxel/nuxel-pwa-host");
   assert(owner>=0 && owner<early && early<launcher,k+" retains early owner before launcher");
 }
 return errors;
}
const f = Object.fromEntries(Object.entries(paths).map(([k,p]) =>
    [k,fs.readFileSync(path.resolve(__dirname,'../..',p),'utf8')]));
assert.deepEqual(check(f),[]);
const link = 'multi-user.target.wants/nuxel-preload-cinema.service';
const bad = JSON.parse(f.manifest);
bad.groups[0].declared_reload += ' && systemctl enable nuxel-preload-cinema.service';
const mutations = [
  [{...f,builder:f.builder+'\n'+link},'duplicate builder trigger absent'],
  [{...f,manifest:JSON.stringify(bad)},'manifest activation is reload only'],
  [{...f,session:f.session.replace(': > /run/nuxel-preload-session.owner',': > /run/other')},'session retains early owner before launcher'],
  [{...f,gpu:f.gpu.replace('nohup /usr/lib/nuxel/nuxel-preload-cinema --early','nohup /usr/lib/nuxel/nuxel-preload-cinema')},'gpu retains early owner before launcher'],
  [{...f,unit:f.unit+'\n[Install]\nWantedBy=multi-user.target\n'},'manual unit not install-enabled'],
  [{...f,graph:f.graph.replace('"nuxel-preload-cinema.service":\n        "PWNAGE-36000','"other.service":\n        "PWNAGE-36000')},'graph validator forbids enablement']
];
for (const [candidate, expected] of mutations) assert.ok(check(candidate).includes(expected), expected);
console.log('PASS: 11 source wiring checks and 6 mutation guards');
