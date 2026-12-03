'use strict';
// Run with node tests/perf03/test_mode_startup.js. No network or npm dependency.
async function runTests(source) {
  function check(name, ok) { if (!ok) throw Error(name); checks.push(name); }
  const checks = [];
  const defer = () => { let resolve; const promise = new Promise(r => resolve = r); return {promise, resolve}; };
  const make = () => ({hidden: true, dataset: {}, textContent: '', classList: {add(){},remove(){},toggle(){}}});
  function fixture(call) {
    const elems = {};
    const doc = {getElementById: id => elems[id] || (elems[id] = make())};
    const win = {NuxelSecurityLock:{call}, clearInterval(){}, setInterval(){return 1;}};
    new Function('window','document',source)(win,doc);
    const auth = Object.create(win.NuxelLockscreenAuth.prototype);
    for (const [k,v] of Object.entries({el:'lockscreen-auth', patternEl:'lockscreen-pattern', pinpad:'lockscreen-pinpad', fpEl:'lockscreen-fingerprint', pinFallback:'lockscreen-pin-fallback', errorEl:'lockscreen-auth-error'})) auth[k] = doc.getElementById(v);
    Object.assign(auth, {mode:'unknown',effectiveMode:'unknown',status:null,_active:false,_modeEpoch:0,_modeFlight:null,_openRequested:false,_explicitPinFallback:false,panelOpen:false,pin:'',sequence:[],busy:false,drawing:false,pinFallbackSet:false});
    auth._resetPattern = function(){this.sequence=[];};
    auth._paintPin = auth._positionScanner = auth._trace = auth.tryFingerprint = () => {};
    return {auth,win};
  }
  const status = (mode, fp={}) => ({success:true,locked:true,mode,pin_fallback_set:true,fingerprint:fp});
  const visible = (a,m) => !a.el.hidden && !a[m].hidden;
  {
    const p = defer(); let count=0;
    const {auth:a}=fixture(()=>{count++;return p.promise;});
    const shown=a.show();
    check('cold start renders neither keypad nor pattern', a.effectiveMode==='unknown' && !visible(a,'pinpad') && !visible(a,'patternEl') && !a.swipeDirect);
    a.openPanel();
    const poll=a.reconcileMode();
    check('early gesture and poll share one status call',count===1 && shown===poll);
    p.resolve(status('pattern')); await shown;
    check('first credential paint is pattern with queued open',visible(a,'patternEl') && !visible(a,'pinpad') && a.pinFallbackSet);
  }
  {
    let reply=null;
    const {auth:a}=fixture(async()=>reply);
    await a.show(); a.openPanel(); await a.reconcileMode();
    check('outage stays neutral without guessed PIN',a.effectiveMode==='unknown' && !visible(a,'pinpad'));
    reply={success:true,mode:'pin'}; await a.reconcileMode();
    check('partial status is not authoritative',a.effectiveMode==='unknown');
    reply=status('pattern'); await a.reconcileMode();
    check('recovery opens correct queued pattern',visible(a,'patternEl') && !visible(a,'pinpad'));
  }
  {
    const {auth:a}=fixture(async()=>status('pattern'));
    await a.show(); a.openPanel(); a.showPinFallback(); a.pin='42';
    await a.reconcileMode(); await a.show();
    check('explicit PIN fallback and partial digits survive poll and wake',visible(a,'pinpad') && a.pin==='42' && a.mode==='pattern');
    a.cancelToLockhead(); a.openPanel();
    check('cancel restores configured pattern',visible(a,'patternEl') && !visible(a,'pinpad'));
  }
  {
    let reply=status('pattern');
    const {auth:a}=fixture(async()=>reply);
    await a.show(); a.openPanel(); a.showPinFallback();
    reply=status('pin'); await a.reconcileMode();
    check('real mode change clears temporary fallback',a.mode==='pin' && visible(a,'pinpad') && !a._explicitPinFallback);
  }
  {
    const p=defer(); let count=0;
    const {auth:a}=fixture(()=>++count===1?p.promise:Promise.resolve(status('pin')));
    const stale=a.show(); a.openPanel(); a.hide();
    await a.show(); a.openPanel();
    p.resolve(status('pattern')); await stale;
    check('late response after hide/relock cannot repaint new PIN',a.mode==='pin' && visible(a,'pinpad'));
  }
  {
    const p=defer(); let count=0;
    const {auth:a}=fixture(()=>++count===1?Promise.resolve(status('pattern')):p.promise);
    await a.show(); a.openPanel();
    const poll=a.reconcileMode(); a.drawing=true; a.sequence=[1,4];
    p.resolve(status('pin')); await poll;
    check('in-flight status cannot interrupt pattern drawing',visible(a,'patternEl') && a.sequence.length===2);
  }
  {
    const p=defer(); const {auth:a}=fixture(()=>p.promise);
    const shown=a.show(); a.openPanel(); p.resolve(status('swipe')); await shown;
    check('queued gesture never auto-unlocks confirmed swipe',a.swipeDirect && !a.panelOpen && a.el.hidden);
  }
  for(const [mode,fp,want] of [['pin',{},'pinpad'],['fingerprint',{},'pinpad'],['fingerprint',{provider_ready:true,enrolled:true},'fpEl']]){
    const {auth:a}=fixture(async()=>status(mode,fp)); await a.show(); a.openPanel();
    check(mode+' '+want+' confirmed surface',visible(a,want));
  }
  return checks;
}
if(typeof require==='function' && typeof module!=='undefined' && require.main===module){
  const fs=require('node:fs'),path=require('node:path');
  runTests(fs.readFileSync(path.resolve(__dirname,'../../pwa/nuxel-home/js/lockscreen-auth.js'),'utf8')).then(c=>c.forEach(x=>console.log('PASS '+x))).catch(e=>{console.error(e);process.exitCode=1;});
}
