'use strict';
// Source wiring checks, not a physical boot or a full systemd solver.
const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const paths = {
  "builder": "images/s10plus/build-phone-rootfs-inside-fedora.sh",
  "firstlight": "images/s10plus/nuxel-firstlight.service",
  "animation": "services/nuxel-animation/systemd/nuxel-animation.service",
  "graph": "tools/s10plus/a33/verify-service-graph.py",
  "init": "boot/initramfs/init.sh",
  "fallback": "services/nuxel-session/systemd/nuxel-fallback.service",
  "docs": "docs/service-graph.md"
};
function check(f) {
 const errors=[], assert=(ok,msg)=>{if(!ok)errors.push(msg);};
 const a=f.builder,u=f.firstlight,m=f.animation;
 const active=(src,line)=>src.split(/\r?\n/).some(l=>l.trim()===line);
 const animationLink='ln -sf ../nuxel-animation.service "$STAGE/etc/systemd/system/multi-user.target.wants/nuxel-animation.service"';
 const guarded='if [ "${NUXEL_ENABLE_LAUNCHER:-1}" != "1" ]; then\n  '+animationLink+'\nfi';
 assert(a.includes(guarded)&&a.split('multi-user.target.wants/nuxel-animation.service').length===2,"animation boot link is legacy-only");
 assert(a.includes('"$STAGE/etc/systemd/system/nuxel-animation.service"'),"animation unit provisioned");
 assert(a.includes('"$STAGE/etc/systemd/system/nuxel-firstlight.service"'),"firstlight unit provisioned");
 assert(!a.includes('multi-user.target.wants/nuxel-firstlight.service'),"firstlight boot link absent");
 assert(!/^\s*(?:WantedBy|RequiredBy|Alias|Also)\s*=/m.test(u),"firstlight manual-only");
 assert(active(u,'ExecStart=/usr/bin/nuxel-fb-phone')&&active(u,'ConditionPathExists=/dev/fb0'),"manual diagnostic preserved");
 assert(active(m,'ConditionPathExists=!/usr/lib/nuxel/nuxel-wl-fb')&&active(m,'ExecCondition=/usr/lib/nuxel/nuxel-animation-claim')&&active(m,'Conflicts=nuxel-wl-fb.service'),"animation guards preserved");
 assert(a.includes('multi-user.target.wants/nuxel-fallback.service')&&active(f.fallback,'ExecCondition=/usr/lib/nuxel/nuxel-launcher-ready-wait 60')&&active(f.fallback,'ExecStart=/usr/bin/nuxel-ui'),"real fallback preserved");
 assert(a.includes('multi-user.target.wants/nuxel-wl-fb.service')&&a.includes('multi-user.target.wants/nuxel-wayland.service'),"launcher display enabled");
 assert(f.init.includes('/opt/nuxel/nuxel-fb-phone --firstlight=/opt/nuxel/nuxel-firstlight.rawspl')&&f.init.includes('FIRSTLIGHT_PAINTER_RETIRED'),"initramfs owner and migration preserved");
 assert(f.graph.includes('"nuxel-firstlight.service":\n        "initramfs owns first light'),"graph guards firstlight retirement");
 return errors;
}
function mutations(f){return [
  [{...f,builder:f.builder+'\nln -s ../nuxel-firstlight.service "$STAGE/etc/systemd/system/multi-user.target.wants/nuxel-firstlight.service"\n'},'firstlight boot link absent'],
  [{...f,builder:f.builder.replace('if [ "${NUXEL_ENABLE_LAUNCHER:-1}" != "1" ]; then','if true; then')},'animation boot link is legacy-only'],
  [{...f,firstlight:f.firstlight+'\n[Install]\nWantedBy=multi-user.target\n'},'firstlight manual-only'],
  [{...f,animation:f.animation.replace(/^ConditionPathExists=!\/usr\/lib\/nuxel\/nuxel-wl-fb$/m,'')},'animation guards preserved'],
  [{...f,fallback:f.fallback.replace(/^ExecStart=\/usr\/bin\/nuxel-ui$/m,'')},'real fallback preserved'],
  [{...f,init:f.init.replaceAll('FIRSTLIGHT_PAINTER_RETIRED','OTHER')},'initramfs owner and migration preserved'],
  [{...f,graph:f.graph.replace('"nuxel-firstlight.service":\n        "initramfs owns first light','"other.service":\n        "initramfs owns first light')},'graph guards firstlight retirement']
];}
const f = Object.fromEntries(Object.entries(paths).map(([k,p]) =>
    [k,fs.readFileSync(path.resolve(__dirname,'../..',p),'utf8')]));
assert.deepEqual(check(f),[]);
for (const [candidate, expected] of mutations(f)) assert.ok(check(candidate).includes(expected), expected);
console.log('PASS: 11 source checks and 7 mutation guards');
