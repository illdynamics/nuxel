/* PERF-02: actual Home prototype methods, deterministic browser/RPC fixture. */
async function runTests(source) {
    const start = source.indexOf('class NuxelHome {');
    const end = source.indexOf('// The offline regression harness', start);
    if (start < 0 || end < 0) throw new Error('Home class not found');
    const checks = [];
    function check(name, ok) { if (!ok) throw new Error(name); checks.push(name); }
    function defer() {
        let resolve;
        const promise = new Promise(r => { resolve = r; });
        return { promise, resolve };
    }
    const drain = async () => { for (let i = 0; i < 30; i++) await Promise.resolve(); };
    function fixture(sec) {
        const win = { NuxelSecurityLock: sec };
        const cls = { contains: () => false, add() {}, remove() {} };
        const doc = { documentElement: { classList: cls }, body: { classList: cls } };
        class Lock {
            constructor() { this.locked = true; this.el = {hidden:false}; this.auth = {}; }
            isLocked() { return this.locked; }
            show() { this.locked = true; this.el.hidden = false; }
        }
        win.NuxelLockscreen = Lock;
        const Home = new Function('window', 'document', 'setInterval', 'setTimeout',
            source.slice(start, end) + '\nreturn NuxelHome;')(
            win, doc, () => 1, fn => { fn(); return 1; });
        const h = Object.create(Home.prototype);
        h._inputTrace = h._setNavDock = h._applyBootOrientation =
            h._watchDisplayForLock = h._watchForegroundVisibility = () => {};
        h._unlock = function () {
            this.unlocks = (this.unlocks || 0) + 1;
            this._lockStateEpoch = (this._lockStateEpoch || 0) + 1;
            this._lockWritePending = false;
            this.lockscreen.locked = false;
        };
        return {h, win, Lock};
    }
    const unlocked = async () => ({success:true, locked:false});
    const locked = async () => ({success:true, locked:true});
    {
        const calls = [];
        const f = fixture({call: async (ns, verb) => {
            calls.push([ns, verb]); return unlocked();
        }, status: unlocked, lock: () => { throw new Error('boot must not lock'); }});
        f.h._initLockscreen(); await drain();
        check('warm reload requests only ensure-state and reconciles unlocked',
            calls.length === 1 && calls[0].join('/') === 'security/ensure-state' && f.h.unlocks === 1);
    }
    {
        const f = fixture({call: locked, status: locked});
        f.h._initLockscreen(); await drain();
        check('cold boot remains locked', f.h._isLocked() && !f.h.unlocks);
    }
    {
        const failure = async () => ({success:false, locked:false});
        const f = fixture({call: failure, status: failure});
        f.h._initLockscreen(); await drain();
        check('failed boot authority does not unlock', f.h._isLocked() && !f.h.unlocks);
    }
    {
        const pending = defer();
        const f = fixture({call: () => pending.promise, status: locked});
        f.h._initLockscreen(); f.h._lockStateEpoch = 1;
        pending.resolve({success:true, locked:false}); await drain();
        check('stale boot response cannot undo a newer lock', f.h._isLocked() && !f.h.unlocks);
    }
    {
        const pending = defer();
        const f = fixture({status: () => pending.promise});
        f.h.lockscreen = new f.Lock();
        let replayed = false;
        f.h._reconcileLockThenRetry(() => { replayed = true; });
        f.h._lockStateEpoch = 1;
        pending.resolve({success:true, locked:false}); await drain();
        check('stale launch response cannot clear new lock or replay launch', !replayed && f.h._isLocked());
    }
    {
        const f = fixture({status: unlocked});
        f.h.lockscreen = new f.Lock();
        let replayed = false;
        f.h._reconcileLockThenRetry(() => { replayed = true; }); await drain();
        check('confirmed unlocked reconciles stale local state and retries launch', replayed && f.h.unlocks === 1);
    }
    {
        const f = fixture({status: unlocked});
        f.h.lockscreen = new f.Lock();
        f.h._startLockReconcile();
        f.h._lockWritePending = true;
        await f.h._reconcileLockFromProvider();
        check('unlocked observation cannot clear pending explicit lock', f.h._lockWritePending && f.h._isLocked());
        f.win.NuxelSecurityLock.status = locked;
        await f.h._reconcileLockFromProvider();
        check('confirmed locked observation settles pending write', !f.h._lockWritePending && f.h._isLocked());
    }
    return checks;
}
if (typeof require === 'function' && typeof module !== 'undefined' && require.main === module) {
    const fs = require('node:fs');
    const path = require('node:path');
    runTests(fs.readFileSync(path.resolve(__dirname, '../../pwa/nuxel-home/js/app.js'), 'utf8'))
        .then(checks => { for (const c of checks) console.log('PASS ' + c); })
        .catch(e => { console.error(e); process.exitCode = 1; });
}
