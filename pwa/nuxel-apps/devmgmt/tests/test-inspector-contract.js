'use strict';
// Source-contract checks for the DevMgmt inspector + bridge collector.  They
// pin the fixed paths, the "never open device nodes" rule and the RPC
// allowlist so a later edit cannot silently widen the privileged surface.
const assert=require('assert');
const fs=require('fs');
const path=require('path');
const ROOT=path.resolve(__dirname,'../../../..');
const js=fs.readFileSync(path.join(ROOT,'pwa/nuxel-apps/devmgmt/js/hardware-inspector.js'),'utf8');
const api=fs.readFileSync(path.join(ROOT,'services/nuxel-bridge/src/api.py'),'utf8');

assert(js.includes('nuxel.devmgmt-hardware/2'),'inspector accepts only schema v2');
assert(js.includes('PAGE = 4096'),'page size is explicit');
assert(js.includes('function policyOf'),'cpufreq policy resolution present');
assert(js.includes('/sys/class/misc/mali0/device/'),'mali sysfs path used');
assert(js.includes("'Live chain'")||js.includes('Live chain'),'live chain row labels present');
assert(js.includes('redactFields'),'export is redacted');

// bridge: fixed reads only, no path parameter
assert(api.includes('def devmgmt_hardware_snapshot(section):'));
assert(api.includes('if section not in ("cpu", "gpu"):'));
assert(!/open\(\s*params/.test(api),'collector never opens a caller path');
assert(api.includes('"/proc/mfc"'),'MFC inventory path is the proc dir');
assert(!api.includes('open("/dev/video'),'never opens /dev/video*');
assert(!api.includes('open("/dev/fb0'),'never opens /dev/fb0');
assert(/mounted by us|never mounts|Do not mount/.test(api),'debugfs is not mounted');
assert(api.includes("set(params) == {'section'}"),'hardware verb accepts exactly one param');

// lifecycle: one in-flight request, pause when hidden, drop stale responses.
assert(js.includes('if(!visible()||busy)return;'));
assert(js.includes("doc.addEventListener('visibilitychange',changed)"));
assert(js.includes("w.addEventListener('pagehide'"));
assert(js.includes('epoch!==version'),'stale responses are dropped');
console.log('inspector contract assertions passed');

// ---- runtime lifecycle harness (fake window/document) ---------------------
// Loads the browser half with a stubbed DOM and drives tab switches, hiding and
// pagehide.  It must issue exactly one request per refresh, none while hidden
// and none after pagehide; a CPU-tab refresh must not also fetch graphics.
const MOD=path.join(ROOT,'pwa/nuxel-apps/devmgmt/js/hardware-inspector.js');
const raw=fs.readFileSync(MOD,'utf8');
const start=raw.indexOf('function (w) {');
const body=raw.slice(start+'function (w) {'.length, raw.lastIndexOf('}'));
const browser=body;

function harness(){
  const els={}, timers=new Set(), listeners={};
  const mk=id=>({id,innerHTML:'',textContent:'',open:false,dataset:{},addEventListener(){},querySelectorAll(){return[];}});
  ['device-graphics','device-details','cpu-inspector','gpu-inspector','graphics-verdict','graphics-stages','graphics-detail','refresh','graphics-refresh','copy-report','export-report','close','sb-time'].forEach(i=>els[i]=mk(i));
  let onTabClick=null;
  const tabs=[{dataset:{tab:'device'},addEventListener(t,f){onTabClick=f;}},{dataset:{tab:'cpu'},addEventListener(t,f){onTabClick=f;}}];
  let active=0;
  const doc={hidden:false,getElementById:i=>els[i]||mk(i),querySelector:sel=>sel==='.tab.active'?tabs[active]:null,
    querySelectorAll:sel=>sel==='.tab'?tabs:[],addEventListener(t,f){listeners[t]=f;},createElement:()=>({})};
  const requests=[];
  const w={document:doc,NuxelBridge:{call:async(ns,verb)=>{requests.push(verb);return {success:false};}},
    setTimeout:(fn)=>{timers.add(fn);return timers.size;},clearTimeout(){},
    URL:{createObjectURL(){return'blob:'},revokeObjectURL(){}},navigator:{},addEventListener(t,f){listeners[t]=f;}};
  const __fn=new Function('window','document','navigator','URL',browser.replace(/\bw\b(?!indow)/g,'window'));
  __fn(w,doc,w.navigator,w.URL);
  return {doc,tabs,els,requests,listeners,timers,tabClick:()=>onTabClick&&onTabClick(),
    setActive(i){active=i;},drain(){const fns=[...timers];timers.clear();return fns;},
    async settle(){ // run the scheduled refresh + its continuation
      const fns=this.drain();
      for(const fn of fns) fn();
      await new Promise(r=>global.setTimeout(r,0));
      await new Promise(r=>global.setTimeout(r,0));
    }};
}
(async()=>{
  const h=harness();
  await h.settle();                       // device tab: graphics only
  assert.deepStrictEqual(h.requests,['graphics'],'device tab fetches graphics only');
  h.requests.length=0; h.setActive(1);
  h.tabClick && h.tabClick();            // tab click bumps the epoch
  await h.settle();                       // cpu tab: hardware only
  assert.deepStrictEqual(h.requests,['hardware'],'cpu tab fetches hardware only, no graphics');
  h.requests.length=0; h.doc.hidden=true;
  h.listeners.visibilitychange && h.listeners.visibilitychange();
  await h.settle();
  assert.deepStrictEqual(h.requests,[],'hidden document never polls');
  h.doc.hidden=false; h.setActive(0);
  h.listeners.visibilitychange && h.listeners.visibilitychange();
  await h.settle();
  assert.deepStrictEqual(h.requests,['graphics'],'resumes on the visible tab only');
  h.requests.length=0;
  h.listeners.pagehide && h.listeners.pagehide();
  await h.settle();
  assert.deepStrictEqual(h.requests,[],'pagehide stops polling');
  console.log('inspector lifecycle assertions passed');
})().catch(e=>{console.error(e);process.exit(1);});
