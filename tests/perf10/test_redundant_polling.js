// PERF10: deterministic timer and request lifecycle regression checks.
'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const path = require('node:path');
const root = path.resolve(__dirname, '../..');
const read = p => fs.readFileSync(path.join(root, p), 'utf8');
const flush = async () => { for (let i=0;i<20;i++) await Promise.resolve(); };
function clock() {
  let id=0; const pending=new Map();
  return {pending, setTimeout(fn,ms){pending.set(++id,{fn,ms});return id;},
    clearTimeout(id){pending.delete(id);},
    fire(ms){const entry=[...pending].find(([,v])=>v.ms===ms);assert.ok(entry,'timer '+ms);pending.delete(entry[0]);entry[1].fn();},
    count(ms){return [...pending.values()].filter(v=>v.ms===ms).length;}};
}
async function monitor() {
  const c=clock(), events={}, samples=[];
  let graphics=0;
  const widget={dataset:{},querySelector(){return null;}};
  const document={readyState:'complete',visibilityState:'visible',body:{dataset:{},classList:{contains(){return false;}}},
    getElementById(id){return id==='system-monitor'?widget:null;},
    addEventListener(name,fn){events[name]=fn;}};
  const w={document,localStorage:{getItem(){return '{}';}},AbortController,
    setTimeout:c.setTimeout,clearTimeout:c.clearTimeout,
    NuxelBridge:{call(){graphics++;return Promise.resolve({verdict:'PARTIAL'});}},
    fetch(url,opts){return new Promise(resolve=>samples.push({resolve,signal:opts.signal}));}};
  vm.runInNewContext(read('pwa/nuxel-home/js/system-monitor.js'),{window:w,document,Date,Promise});
  await flush(); assert.equal(samples.length,1); assert.equal(graphics,1);
  events['app:lifecycle']();events['nuxel:overlay-changed']();
  assert.equal(samples.length,1,'unchanged lifecycle must not restart sample');
  document.visibilityState='hidden';events.visibilitychange();
  assert.ok(samples[0].signal.aborted);assert.equal(c.count(5000),0);
  document.visibilityState='visible';events.visibilitychange();await flush();
  assert.equal(samples.length,2);assert.equal(graphics,1,'graphics freshness window');
  const ok={ok:true,json:()=>Promise.resolve({})};
  samples[0].resolve(ok);await flush();assert.equal(c.count(10000),0,'stale completion cannot schedule');
  samples[1].resolve(ok);await flush();assert.equal(c.count(10000),1);
  events['app:lifecycle']();assert.equal(c.count(10000),1);
  w.NuxelSystemMonitor.configure({systemMonitorInterval:5});assert.equal(c.count(10000),0);
  assert.equal(samples.length,3);samples[2].resolve(ok);await flush();assert.equal(c.count(5000),1);
  // A missed hide notification must not leave the loop marked running.
  document.visibilityState='hidden';c.fire(5000);assert.equal(c.pending.size,0);
  document.visibilityState='visible';events.visibilitychange();assert.equal(samples.length,4);
  w.NuxelSystemMonitor.configure({systemMonitorEnabled:false});assert.equal(c.pending.size,0);
}
async function models() {
  const c=clock(), nodes=[];
  const document={createElement(tag){const n={tag,append(){},setAttribute(){}};nodes.push(n);return n;},createTextNode(t){return t;}};
  const container={replaceChildren(){},append(){}};
  const code=read('pwa/nuxel-apps/settings/penguru-models.js').replace('export function modelLibrary','function modelLibrary');
  const ctx={document,setTimeout:c.setTimeout,clearTimeout:c.clearTimeout,Promise,Map};
  vm.createContext(ctx);vm.runInContext(code,ctx);
  let reads=0;
  const lib=ctx.modelLibrary(container,async (verb)=>verb==='start_download'?{job_id:'one'}:(reads++,{job:{progress:1,state:'ready'}}));
  const variant={format:'gguf',quantization:'q4',size_bytes:1,engine:'llama.cpp',source_repo:'a/b',source_revision:'x',license:{spdx:'MIT'},status:'not_installed',download_allowed:true};
  lib.render([{model_id:'test',variants:[variant]}],true);
  assert.equal(c.pending.size,0,'idle model library has no timer');
  const checkbox=nodes.find(n=>n.tag==='input'),button=nodes.find(n=>n.textContent==='Download from Hugging Face');
  checkbox.checked=true;checkbox.onchange();await button.onclick();
  assert.equal(c.count(1500),1);c.fire(1500);await flush();
  assert.equal(reads,1);assert.equal(c.pending.size,0,'terminal job stops polling');
  assert.equal(button.textContent,'Verified & ready');
}
(async()=>{await monitor();await models();console.log('PERF10 timer lifecycle PASS');})().catch(e=>{console.error(e);process.exitCode=1;});
