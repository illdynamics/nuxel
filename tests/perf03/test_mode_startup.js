'use strict';
// Run with node tests/perf03/test_mode_startup.js. No network or npm dependency.
async function runTests(source, lockscreenSource, securitySource) {
  function check(name, ok) { if (!ok) throw Error(name); checks.push(name); }
  const checks = [];
  const defer = () => { let resolve; const promise = new Promise(r => resolve = r); return {promise, resolve}; };
  const make = () => ({hidden: true, dataset: {}, style:{}, textContent: '', setAttribute(){},removeAttribute(){},classList: {add(){},remove(){},toggle(){}}});
  function fixture(call) {
    const elems = {};
    const doc = {getElementById: id => elems[id] || (elems[id] = make()), body:make(), dispatchEvent(){}};
    const timers = new Map(), intervals = new Map();
    let next = 1;
    const win = {NuxelSecurityLock:{call},
      AbortController: class { constructor(){this.signal={aborted:false};} abort(){this.signal.aborted=true;} },
      setTimeout(fn){const id=next++;timers.set(id,fn);return id;},clearTimeout(id){timers.delete(id);},
      clearInterval(id){intervals.delete(id);},setInterval(fn){const id=next++;intervals.set(id,fn);return id;}};

    new Function('window','document',source)(win,doc);
    const auth = Object.create(win.NuxelLockscreenAuth.prototype);
    for (const [k,v] of Object.entries({el:'lockscreen-auth', patternEl:'lockscreen-pattern', pinpad:'lockscreen-pinpad', fpEl:'lockscreen-fingerprint', pinFallback:'lockscreen-pin-fallback', errorEl:'lockscreen-auth-error'})) auth[k] = doc.getElementById(v);
    Object.assign(auth, {mode:'unknown',effectiveMode:'unknown',status:null,_active:false,_modeEpoch:0,_modeFlight:null,_openRequested:false,_explicitPinFallback:false,panelOpen:false,pin:'',sequence:[],busy:false,drawing:false,pinFallbackSet:false});
    auth._resetPattern = function(){this.sequence=[];};
    auth._paintPin = auth._positionScanner = auth._trace = auth.tryFingerprint = () => {};
    return {auth,win,doc,timers,intervals};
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
  {
    let calls=0, signal; const stalled=defer();
    const f=fixture((ns,verb,params,opts)=>{calls++;signal=opts.signal;return calls===1?stalled.promise:Promise.resolve(status('pattern'));});
    const pending=f.auth.show(); const firstSignal=signal;
    [...f.timers.values()][0](); await pending;
    check('hung mode request is bounded and aborted',firstSignal.aborted && f.auth._modeFlight===null && f.auth.effectiveMode==='unknown');
    f.auth.openPanel(); await f.auth.reconcileMode();
    stalled.resolve(status('pin')); await Promise.resolve();
    check('timeout recovery ignores late response',calls===2 && visible(f.auth,'patternEl') && !visible(f.auth,'pinpad'));
  }
  {
    const p=defer(); const f=fixture(()=>p.promise);
    new Function('window','document',lockscreenSource)(f.win,f.doc);
    const ls=Object.create(f.win.NuxelLockscreen.prototype);
    for(const [k,id] of Object.entries({el:'lockscreen',handle:'lockscreen-handle',wrap:'lockscreen-handle-wrap',hint:'lockscreen-hint'}))ls[k]=f.doc.getElementById(id);
    Object.assign(ls,{auth:f.auth,mode:'swipe',panelOpen:false,locked:false,state:'IDLE'});
    for(const method of ['_positionHandle','_previewPanelOverlap','_blurInputs','_updateClock','_updateBattery','_updateTouchWarning','_startIndicators','_stopIndicators','_wiggleOnce','_trace'])ls[method]=()=>{};
    ls._displayOff=()=>false;ls._effectiveThreshold=()=>100;
    f.auth.onModeChange=mode=>ls._onModeChange(mode);
    f.auth.onPanelMode=(open,mode)=>ls._onPanelMode(open,mode);
    ls.show('boot');
    check('real lockhead receives neutral mode immediately',ls.mode==='unknown' && ls.locked && ls.hint.textContent.includes('Checking') && f.intervals.size===1);
    ls._openCredentialPanel(); const pending=f.auth._modeFlight;
    p.resolve(status('pattern'));await pending;
    check('real callbacks open confirmed pattern and hide existing handle',ls.mode==='pattern' && ls.panelOpen && ls.wrap.hidden && visible(f.auth,'patternEl'));
    ls.show('display-on');await f.auth._modeFlight;
    check('wake does not create second reconcile interval',f.intervals.size===1 && ls.panelOpen);
    ls.hide();
    check('hide stops mode reconcile and removes credential surface',f.intervals.size===0 && !ls.locked && f.auth.el.hidden);
  }
  {
    // Actual security-lock client: cancellation reaches only status fetch;
    // a credential submission with the same options never receives a signal.
    const seen=[];
    const w={NuxelBridge:{_appBoundToken:async()=> 'fixture-token'}};
    new Function('window','fetch',securitySource)(w,async(url,opts)=>{
      seen.push({verb:JSON.parse(opts.body).verb,signal:opts.signal});
      return {ok:true,status:200,json:async()=>({result:{success:true,locked:true,mode:'pattern'}})};
    });
    const signal={aborted:false};
    await w.NuxelSecurityLock.call('security','status',{}, {signal});
    await w.NuxelSecurityLock.call('security','unlock',{secret:'fixture-only'}, {signal});
    check('cancel signal is scoped to status, not unlock',seen.length===2 && seen[0].signal===signal && seen[1].signal===undefined);
    signal.aborted=true;
    const rejected=await w.NuxelSecurityLock.call('security','status',{}, {signal});
    check('cancelled status cannot send another RPC',seen.length===2 && rejected.success===false);
  }
  return checks;
}
if(typeof require==='function' && typeof module!=='undefined' && require.main===module){
  const fs=require('node:fs'),path=require('node:path');
  const read=name=>fs.readFileSync(path.resolve(__dirname,'../../pwa/nuxel-home/js',name),'utf8');
  runTests(read('lockscreen-auth.js'),read('lockscreen.js'),read('security-lock.js')).then(c=>c.forEach(x=>console.log('PASS '+x))).catch(e=>{console.error(e);process.exitCode=1;});
}
