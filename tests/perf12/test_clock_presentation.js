'use strict';
const fs = require('node:fs');
const path = require('node:path');
async function verifyClock(source) {
  function check(v,msg){if(!v)throw Error(msg);}
  let now=Date.UTC(2026,0,1), nextId=0, statusCalls=0, snapshot={success:true,alarms:[],timer:null,occurrences:[],settings:{snooze_minutes:9,snooze_enabled:true},revision:1};
  const intervals=new Map(), listeners={}, elements=new Map(), store=new Map();
  class FakeDate extends Date {constructor(...a){super(...(a.length?a:[now]));}static now(){return now;}}
  function element(){return {writes:0,handlers:{},children:[],classList:{add(){},remove(){},toggle(){}},style:{},value:'',checked:false,addEventListener(k,f){this.handlers[k]=f;},appendChild(n){this.children.push(n);},set textContent(v){this.writes++;this.text=v;if(v==='')this.children=[];},get textContent(){return this.text;}};}
  const document={hidden:false,getElementById(id){if(!elements.has(id))elements.set(id,element());return elements.get(id);},querySelectorAll(){return [];},querySelector(){return null;},createElement(){return element();},addEventListener(k,f){listeners[k]=f;}};
  const window={NuxelBridge:{call(ns,verb){if(verb==='status'){statusCalls++;return Promise.resolve(snapshot);}throw Error('Unexpected verb '+verb);}}};
  const localStorage={getItem:k=>store.get(k)||null,setItem:(k,v)=>store.set(k,v),removeItem:k=>store.delete(k)};
  const performance={now:()=>now-Date.UTC(2026,0,1)};
  const setInterval=(f,ms)=>{intervals.set(++nextId,{f,ms});return nextId;};
  const clearInterval=id=>intervals.delete(id);
  const setTimeout=()=>++nextId, clearTimeout=()=>{};
  const flush=async()=>{for(let i=0;i<10;i++)await Promise.resolve();};
  function fire(ms){for(const x of [...intervals.values()])if(x.ms===ms)x.f();}
  const writes=id=>elements.get(id).writes;
  const count=ms=>[...intervals.values()].filter(x=>x.ms===ms).length;
  new Function('document','window','localStorage','performance','setInterval','clearInterval','setTimeout','clearTimeout','Date',source)(document,window,localStorage,performance,setInterval,clearInterval,setTimeout,clearTimeout,FakeDate);
  await flush();
  check(count(250)===1&&count(500)===1&&count(1000)===1,'initial timer ownership');
  const cities=writes('cities'), timer=writes('tm-time'), stopwatch=writes('sw-time');
  now+=500;fire(500);fire(250);
  check(writes('cities')===cities,'same-second world clock rebuild');
  check(writes('tm-time')===timer,'idle timer should not repaint periodically');
  check(writes('sw-time')===stopwatch,'idle stopwatch should not repaint periodically');
  now+=500;fire(500);
  check(writes('cities')===cities+1,'next-second face update');
  elements.get('sw-start').handlers.click();
  const runningSw=writes('sw-time');now+=500;fire(500);
  check(writes('sw-time')===runningSw+1,'running stopwatch cadence');
  snapshot={...snapshot,revision:2,timer:{state:'running',deadline_ms:now+30000}};
  fire(1000);await flush();
  const runningTimer=writes('tm-time');fire(500);
  check(writes('tm-time')===runningTimer,'duplicate timer paint on face tick');
  now+=250;fire(250);check(writes('tm-time')===runningTimer+1,'running timer paint cadence');
  document.hidden=true;listeners.visibilitychange();listeners.visibilitychange();
  check(count(250)===0&&count(500)===0&&count(1000)===1,'hidden presentation intervals removed; status preserved');
  const requests=statusCalls;fire(1000);await flush();check(statusCalls===requests+1,'hidden scheduler poll');
  now+=3000;document.hidden=false;listeners.visibilitychange();listeners.visibilitychange();await flush();
  check(count(250)===1&&count(500)===1&&count(1000)===1,'resume must not duplicate intervals');
  check(statusCalls===requests+2,'exactly one resume refresh');
  check(window.nuxelClock.state.timer.state==='running','authoritative timer state retained');
  const before=writes('tm-time');window.nuxelClock.tick();check(writes('tm-time')===before+1,'public tick still immediately paints timer');
  return 'PASS: 14 assertions (timer ownership, idle and running paints, visibility, resume, scheduler, public hook)';
}
verifyClock(fs.readFileSync(path.join(__dirname, '../../pwa/nuxel-apps/clock/js/clock.js'), 'utf8')).then(console.log, error => { console.error(error); process.exitCode = 1; });
