'use strict';
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const vm=require('node:vm');
const source=fs.readFileSync(path.resolve(__dirname,'../../pwa/nuxel-home/js/launcher.js'),'utf8');
const timers=new Map(), listeners=new Map();
let serial=0, renders=0, resets=0, layout=0, force=0;
const window={innerWidth:360,innerHeight:760,devicePixelRatio:2,
    addEventListener(type,fn){listeners.set(type,fn);},
    dispatchEvent(ev){if(listeners.has(ev.type))listeners.get(ev.type)();},
    NuxelZoomPolicy:{reset(){resets++;}}};
const context={window,document:{documentElement:{style:{setProperty(){}}},dispatchEvent(){},addEventListener(){}},
    Event:class{constructor(type){this.type=type;}},CustomEvent:class{},
    setTimeout(fn){timers.set(++serial,fn);return serial;},clearTimeout(id){timers.delete(id);}};
vm.runInNewContext(source+'\nthis.TestLauncher=Launcher;',context);
const h=Object.create(context.TestLauncher.prototype);
h.settings={drawerColumns:3};h.drawerOpen=true;
h.drawerList={style:{},scrollTop:99};
h._applyLayout=()=>layout++;
h._renderDrawerApps=f=>{renders++;if(f)force++;};
h._bindOrientation();
function flush(){const queued=[...timers.values()];timers.clear();queued.forEach(fn=>fn());}
listeners.get('resize')();listeners.get('resize')();flush();
assert.equal(renders,0);assert.equal(resets,0);assert.equal(h.drawerList.scrollTop,99);
window.innerWidth=760;window.innerHeight=360;listeners.get('resize')();flush();
assert.equal(layout,1);assert.equal(renders,1);assert.equal(force,0);assert.equal(resets,1);
listeners.get('resize')();flush();assert.equal(renders,1);
console.log('PASS duplicate viewport notifications are inert; real resize preserves drawer nodes');
