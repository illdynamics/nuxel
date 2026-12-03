'use strict';
// A source-ordering regression check, NOT systemd's complete transaction solver.
// Scope: coupled permission, GUI and audio services. All nodes are assumed
// co-started; WantedBy is potential target ordering, not actual enablement.
const PATHS = [
  'shell/nuxel-shell/nuxel-permissions/systemd/nuxel-permd.service',
  'services/nuxel-portal/systemd/nuxel-portal.service',
  'services/nuxel-bridge/systemd/nuxel-bridge.service',
  'services/nuxel-bridge/systemd/nuxel-http-bridge.service',
  'services/nuxel-notifications/systemd/nuxel-notifications.service',
  'services/nuxel-web.service',
  'services/nuxel-session/systemd/nuxel-wayland.service',
  'services/nuxel-session/systemd/nuxel-wl-fb.service',
  'services/nuxel-session/systemd/nuxel-touch-arm.service',
  'services/nuxel-session/systemd/seatd.service',
  'services/nuxel-s10/systemd/nuxel-abox-firmware-reload.timer',
  'services/nuxel-s10/systemd/nuxel-abox-firmware-reload.service',
  'services/nuxel-s10/systemd/nuxel-audio-session.service'
];
const name = p => p.split('/').pop();
function parse(text) {
  const sections = {}; let section = '';
  for (const raw of text.split(/\r?\n/)) {
    const line = raw.trim();
    if (!line || /^[#;]/.test(line)) continue;
    if (/^\[.*\]$/.test(line)) { section = line.slice(1,-1); continue; }
    const i = line.indexOf('=');
    if(i < 0) continue;
    const k = line.slice(0,i).trim(), v = line.slice(i+1).trim();
    const d = sections[section] || (sections[section] = {});
    (d[k] || (d[k] = [])).push(v);
  }
  return sections;
}
function refs(u,key,section='Unit') {
  return (u[section]?.[key] || []).flatMap(x=>x.split(/\s+/).filter(Boolean));
}
function graph(files) {
  const g = new Map(), add = (a,b) => {
    if(!g.has(a))g.set(a,new Set());
    if(!g.has(b))g.set(b,new Set());
    g.get(a).add(b);
  };
  add('sysinit.target','basic.target');
  // systemd 257: basic.target WANTS timers.target but does NOT order
  // after it (timers.target has DefaultDependencies=no). Do not invent
  // a mandatory timer barrier; the installed target may have overrides.
  for(const a of ['paths.target','sockets.target'])add(a,'basic.target');
  add('basic.target','multi-user.target');add('multi-user.target','graphical.target');
  for(const [p,src] of Object.entries(files)) {
    const n=name(p), u=parse(src);
    if(!g.has(n))g.set(n,new Set());
    for(const a of refs(u,'After'))add(a,n);
    for(const b of refs(u,'Before'))add(n,b);
    const defaults=(u.Unit?.DefaultDependencies || []).slice(-1)[0]!=='no';
    if(defaults&&n.endsWith('.service')) {add('sysinit.target',n);add('basic.target',n);}
    if(n.endsWith('.timer')) {
      if(defaults){add('sysinit.target',n);add(n,'timers.target');}
      const target=(u.Timer?.Unit || []).slice(-1)[0] || n.replace(/\.timer$/,'.service');
      add(n,target);
    }
    for(const t of [...refs(u,'WantedBy','Install'),...refs(u,'RequiredBy','Install')])
      if(t.endsWith('.target'))add(n,t);
  }
  return g;
}
function cycles(g) {
  const color=new Map(), stack=[], found=[];
  function visit(n) {
    color.set(n,1);stack.push(n);
    for(const m of g.get(n)||[]) {
      if(color.get(m)===1)found.push(stack.slice(stack.indexOf(m)).concat(m));
      else if(!color.has(m))visit(m);
    }
    stack.pop();color.set(n,2);
  }
  for(const n of g.keys())if(!color.has(n))visit(n);
  return found;
}
function reachable(g,a,b) {
  const seen=new Set(), todo=[a];
  while(todo.length){const n=todo.pop();if(n===b)return true;if(seen.has(n))continue;seen.add(n);todo.push(...(g.get(n)||[]));}
  return false;
}
function run(files) {
  const checks=[];function check(msg,ok){if(!ok)throw Error(msg);checks.push(msg);}
  const g=graph(files); const c=cycles(g);
  check('scoped ordering graph is acyclic: '+JSON.stringify(c),c.length===0);
  const pd=PATHS[0], timer=PATHS[10], svc=PATHS[11];
  const permd=parse(files[pd]), t=parse(files[timer]), abox=parse(files[svc]);
  check('permd still starts before portal and bridge',reachable(g,'nuxel-permd.service','nuxel-portal.service')&&reachable(g,'nuxel-permd.service','nuxel-bridge.service'));
  check('existing permission daemon bridge pull-in retained',refs(permd,'Wants').includes('nuxel-bridge.service'));
  check('timer still fires at 20s with existing target and accuracy',t.Timer.OnBootSec[0]==='20s'&&t.Timer.Unit[0]==='nuxel-abox-firmware-reload.service'&&t.Timer.AccuracySec[0]==='1s'&&refs(t,'WantedBy','Install').includes('timers.target'));
  check('original timer display order retained', ['nuxel-wayland.service','nuxel-wl-fb.service'].every(n=>refs(t,'After').includes(n)));
  check('reload still orders after Wayland and audio session', ['nuxel-wayland.service','nuxel-audio-session.service'].every(n=>refs(abox,'After').includes(n)));
  check('reload does not newly pull in framebuffer',!refs(abox,'Wants').includes('nuxel-wl-fb.service'));
  for(const [a,b] of [['nuxel-touch-arm.service','nuxel-wayland.service'],['seatd.service','nuxel-wayland.service'],['nuxel-web.service','nuxel-wayland.service'],['nuxel-wayland.service','nuxel-wl-fb.service'],['nuxel-portal.service','nuxel-bridge.service'],['nuxel-notifications.service','nuxel-bridge.service'],['nuxel-bridge.service','nuxel-http-bridge.service']])check('retained '+a+' -> '+b,reachable(g,a,b));
  const inject=(p,line)=>({...files,[p]:files[p].replace('[Unit]','[Unit]\n'+line)});
  check('mutation: reintroducing reverse permission order detects cycle',cycles(graph(inject(pd,'After=nuxel-bridge.service'))).some(c=>c.includes('nuxel-permd.service')&&c.includes('nuxel-portal.service')));
  check('standard asynchronous timers.target is not a fabricated boot barrier',!reachable(g,'timers.target','basic.target'));
  const overridden={...files,'basic.target':'[Unit]\nAfter=timers.target\n'};
  check('mutation: an explicit timer barrier in basic.target would create a cycle',cycles(graph(overridden)).some(c=>c.includes('basic.target')&&c.includes('nuxel-abox-firmware-reload.timer')));
  return checks;
}
if(typeof require==='function'&&typeof module!=='undefined'&&require.main===module){
  const fs=require('node:fs'),path=require('node:path');
  const files=Object.fromEntries(PATHS.map(p=>[p,fs.readFileSync(path.resolve(__dirname,'../..',p),'utf8')]));
  try{for(const c of run(files))console.log('PASS '+c);}
  catch(e){console.error(e.message);process.exitCode=1;}
}
