'use strict';
// Run with node tests/perf18d/test_display_off_race.js.
// Exercise the actual Home methods, not a duplicate implementation.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const source = fs.readFileSync(path.resolve(__dirname, '../../pwa/nuxel-home/js/app.js'), 'utf8');
const start = source.indexOf('class NuxelHome {');
const end = source.indexOf('// The offline regression harness', start);
assert.ok(start >= 0 && end > start);
const drain = async () => { for (let i = 0; i < 30; i++) await Promise.resolve(); };
const deferred = () => { let resolve; const promise = new Promise(r => { resolve = r; }); return {promise, resolve}; };
const on = {ok:true,text:'DISPLAY_ON\ndisplay=on\nowner=native-decon\nwake_pending=0\n'};
const off = {ok:true,text:'DISPLAY_OFF\ndisplay=off\nowner=native-decon\nwake_pending=1\n'};
function fixture() {
    let now = 1000, serial = 0, cssOff = false;
    const timers = new Map(), reads = [], configs = [];
    const win = {NuxelHost: {available:true, statusRead() { const d = deferred(); reads.push(d); return d.promise; },
        configGet() { const d = deferred(); configs.push(d); return d.promise; }, action: async () => ({ok:true})}};
    const doc = {body:{dataset:{},classList:{toggle(k,v){assert.equal(k,'display-off'); cssOff=v;}}},dispatchEvent(){}};
    const set = (fn, delay) => {const id=++serial;timers.set(id,{fn,at:now+delay});return id;};
    const clear = id => timers.delete(id);
    const Home = new Function('window','document','setTimeout','clearTimeout','performance','CustomEvent',
        source.slice(start,end)+'\nreturn NuxelHome;')(win,doc,set,clear,{now:()=>now},class {});
    const h = Object.create(Home.prototype);
    h.lockscreen={locked:false,isLocked(){return this.locked;},show(){this.locked=true;}};
    h._inputTrace=()=>{}; h._blurActiveField=()=>{};
    h._lock=function(){this.locks=(this.locks||0)+1;this._clearDisplayOffLock();this._lockStateEpoch=(this._lockStateEpoch||0)+1;this.lockscreen.locked=true;};
    async function advance(ms) {
        const target=now+ms;
        for (;;) {
            const next=[...timers].filter(([,t])=>t.at<=target).sort((a,b)=>a[1].at-b[1].at)[0];
            if (!next) break;
            now=next[1].at;timers.delete(next[0]);next[1].fn();await drain();
        }
        now=target;await drain();
    }
    return {h,reads,configs,advance,css:()=>cssOff,timers};
}
(async()=>{
    {
        const f=fixture(),h=f.h;
        assert.equal(h._parseDisplayOff({ok:false,text:off.text}),null);
        assert.equal(h._parseDisplayOff({ok:true,text:''}),null);
        assert.equal(h._parseDisplayOff({ok:true,text:'DISPLAY_ON\ndisplay=off'}),null);
        assert.equal(h._parseDisplayOff(on),false);
        assert.equal(h._parseDisplayOff(off),true);
        h._watchDisplayForLock();h._watchDisplayForLock();
        assert.equal(f.reads.length,1);
        await f.advance(10000);assert.equal(f.reads.length,1,'no overlapping polls');
        f.reads[0].resolve({ok:false,timeout:true});await drain();
        assert.equal(h._lastDisplayOff,null);
        await f.advance(5000);assert.equal(f.reads.length,2,'initial read failure retries');
        f.reads[1].resolve(on);await drain();
        await f.advance(5000);f.reads[2].resolve(off);await drain();
        assert.equal(f.css(),true);assert.equal(f.configs.length,1);
        await f.advance(500);f.reads[3].resolve(on);await drain();
        f.configs[0].resolve({ok:true,text:'{"lock_after_off_ms":5000}'});await drain();
        assert.equal(f.css(),false);
        await f.advance(6000);assert.equal(h.locks,undefined,'late config cannot re-arm cancelled lock');
    }
    {
        const f=fixture(),h=f.h;
        h._lastDisplayOff=true;h._scheduleDisplayOffLock();await drain();
        f.configs[0].resolve({ok:true,text:'{"lock_after_off_ms":5000}'});await drain();
        await f.advance(4999);assert.equal(f.reads.length,0);
        await f.advance(1);assert.equal(f.reads.length,1);
        f.reads[0].resolve(on);await drain();
        assert.equal(h.locks,undefined,'expiry must not lock an already awake display');
    }
    {
        const f=fixture(),h=f.h;
        h._lastDisplayOff=true;h._scheduleDisplayOffLock();await drain();
        f.configs[0].resolve({ok:true,text:'{"lock_after_off_ms":5000}'});await drain();
        await f.advance(5000);f.reads[0].resolve(off);await drain();
        assert.equal(h.locks,1,'a sustained confirmed OFF interval still locks');
    }
    {
        const f=fixture(),h=f.h;
        h._watchDisplayForLock();f.reads[0].resolve(on);await drain();
        await f.advance(5000);h._lockStateEpoch=1;f.reads[1].resolve(off);await drain();
        assert.equal(f.css(),false,'stale pre-auth reply ignored');
        await f.advance(5000);f.reads[2].resolve(off);await drain();
        h.lockscreen.locked=true;await f.advance(500);f.reads[3].resolve(on);await drain();
        assert.equal(f.css(),false,'locked wake clears stale display-off CSS');
        assert.equal(h.lockscreen.locked,true,'display observation does not authenticate');
    }
    console.log('PASS display polling, stale generation, quick wake, expiry recheck, and locked wake');
})().catch(err=>{console.error(err);process.exitCode=1;});
