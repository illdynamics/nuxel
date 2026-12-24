/*
 * Behavioural regression for the Settings fingerprint enrollment lifecycle.
 *
 * Runs the REAL pwa/nuxel-apps/settings/pwange45000-settings.js inside a tiny
 * in-process DOM/Node harness (no browser, no device) and drives the actual
 * backend RPC responses to prove:
 *   - successful enrollment + Done closes WITHOUT calling cancel/delete;
 *   - successful enrollment + Back closes WITHOUT calling cancel/delete;
 *   - cancel before completion calls cancel exactly once and ends cancelled;
 *   - late cancel after completion never calls cancel and stays complete;
 *   - duplicate completion events keep the job complete;
 *   - stale poll responses from an older generation are dropped;
 *   - timeout shows a failure, not a live wait or fake success;
 *   - Settings refreshes the authoritative status after closing.
 */
'use strict';
const fs = require('fs');
const path = require('path');
const vm = require('vm');
const assert = require('assert');

const ROOT = path.resolve(__dirname, '../..');
const SCRIPT = fs.readFileSync(path.join(ROOT, 'pwa/nuxel-apps/settings/pwange45000-settings.js'), 'utf8');

// ---- minimal DOM ----------------------------------------------------------
let byId = new Map();
function makeEl(id, tag) {
    const classes = new Set();
    const el = {
        id: id || '', tagName: (tag || 'div').toUpperCase(),
        hidden: false, disabled: false, value: '', textContent: '', className: '',
        style: {}, dataset: {}, _listeners: {},
        addEventListener(t, fn) { (this._listeners[t] = this._listeners[t] || []).push(fn); },
        removeEventListener() {},
        click() { (this._listeners.click || []).forEach(fn => fn({ target: this, preventDefault(){} })); },
        dispatch(t, ev) { (this._listeners[t] || []).forEach(fn => fn(ev || { target: this, preventDefault(){} })); },
        focus() {},
        setAttribute(k, v) { this[k] = v; },
        querySelectorAll() { return []; },
        querySelector() { return null; },
        classList: {
            add(c) { classes.add(c); },
            remove(c) { classes.delete(c); },
            toggle(c, on) { on ? classes.add(c) : classes.delete(c); },
            contains(c) { return classes.has(c); }
        },
        _classes: classes
    };
    return el;
}

function installDom() {
    byId = new Map();
    // Elements the fingerprint code touches.
    const ids = [
        'fp-enroll-overlay', 'fp-enroll-auth', 'fp-enroll-sensor-view',
        'fp-enroll-step', 'fp-enroll-instruction', 'fp-enroll-detail',
        'fp-enroll-progress', 'fp-enroll-progress-fill', 'fp-enroll-progress-label',
        'fp-enroll-sensor-anchor', 'fp-enroll-cancel', 'fp-enroll-done',
        'fp-enroll-close', 'fp-enroll-terminal', 'fp-enroll-success-badge',
        'sec-fp-cred', 'sec-fp-cred-continue', 'sec-fp-cred-cancel',
        'sec-fp-start', 'sec-fp-state', 'sec-fp-result', 'sec-fp-why',
        'sec-fp-verify', 'sec-fp-verify-run', 'sec-fp-verify-cancel', 'sec-fp-verify-cred', 'sec-fp-verify-box',
        'sec-fp-delete', 'sec-fp-unlock-enable', 'sec-fp-state', 'fp-state', 'fp-detail',
        'tab-security', 'sec-pattern-dots', 'sec-pattern-trail', 'sec-pattern-trail-glow',
        'sec-pattern-set', 'sec-pattern-wizard-status'
    ];
    ids.forEach(id => byId.set(id, makeEl(id)));
    byId.get('fp-enroll-overlay').hidden = true;
    byId.get('fp-enroll-auth').hidden = true;
    byId.get('fp-enroll-sensor-view').hidden = true;
    // The script binds loaders to `.tab` elements at init; provide the
    // Security tab so a click mirrors the live UI.
    const tabs = [makeEl('tab-security', 'button')];
    tabs[0].dataset = { tab: 'security' };
    tabs[0].classList.add('tab');
    return {
        getElementById: id => byId.get(id) || null,
        querySelector: () => null,
        querySelectorAll: sel => sel === '.tab' ? tabs : [],
        addEventListener: () => {},
        documentElement: makeEl('html', 'html'),
        _tabs: tabs
    };
}

// ---- controllable bridge / timers -----------------------------------------
let statusResponse = {
    success: true, state: 'READY', ready: true, enrollment_supported: true,
    enrolled: false, unlock_supported: false, deletion_supported: false,
    sensor_geometry: { verified: true, top_fraction: 0.78, width_fraction: 0.60, height_fraction: 0.20 }
};
let calls = [];
let pollResponses = [];      // queue consumed per enrollment-status poll
let startResponse = null;
let cancelResponse = { success: true, cancelled: true };
let timerId = 0;
let timers = new Map();

function flush() { return new Promise(res => setImmediate(res)); }
async function settle(n) { for (let i = 0; i < (n || 6); i++) await flush(); }

function makeSandbox() {
    const document = installDom();
    const windowObj = {
        location: { origin: 'http://127.0.0.1:8000' },
        innerWidth: 720, innerHeight: 1520, devicePixelRatio: 2,
        addEventListener: () => {},
        parent: null,
        NuxelBridge: {
            appId: 'nuxel-settings',
            call(ns, verb, params) {
                calls.push({ ns, verb, params: params || {} });
                if (ns === 'fingerprint' && verb === 'status') return Promise.resolve(Object.assign({}, statusResponse));
                if (ns === 'security' && verb === 'status') return Promise.resolve({ success: true, fingerprint: { enrolled: statusResponse.enrolled } });
                if (ns === 'fingerprint' && verb === 'delete') return Promise.resolve({ success: false, deleted: false });
                return Promise.resolve({ success: true });
            },
            authorityCall(ns, verb, params) {
                calls.push({ ns, verb, params: params || {}, authority: true });
                if (ns === 'fingerprint' && verb === 'start-enrollment') return Promise.resolve(startResponse || { success: true, job_id: 'job-1' });
                if (ns === 'fingerprint' && verb === 'enrollment-status') {
                    const r = pollResponses.length ? pollResponses.shift() : { success: true, status: 'running', stage: 'acquisition', message: 'waiting', progress: null };
                    return Promise.resolve(r);
                }
                if (ns === 'fingerprint' && verb === 'cancel') return Promise.resolve(cancelResponse);
                return Promise.resolve({ success: true });
            }
        }
    };
    windowObj.parent = windowObj;
    const sandbox = {
        window: windowObj, document,
        console: { log() {}, warn() {}, error() {} },
        setTimeout(fn, ms) { const id = ++timerId; timers.set(id, { fn, ms }); return id; },
        clearTimeout(id) { timers.delete(id); },
        Date, Number, String, Math, JSON, Array, Object, Promise, RegExp, Error,
        CustomEvent: function (t, o) { this.type = t; this.detail = o && o.detail; },
        fetch: () => Promise.resolve({ ok: false }),
        localStorage: { getItem: () => null, setItem() {}, removeItem() {} }
    };
    sandbox.window.setTimeout = sandbox.setTimeout;
    sandbox.window.clearTimeout = sandbox.clearTimeout;
    vm.createContext(sandbox);
    vm.runInContext(SCRIPT, sandbox, { filename: 'pwange45000-settings.js' });
    return sandbox;
}

function runTimers() {
    // Execute every pending short poll timer once (advancing the fake clock).
    const pending = Array.from(timers.entries());
    timers.clear();
    pending.forEach(([, t]) => { if (t.ms <= 500) t.fn(); });
}

async function startEnrollment(sb) {
    // Click the Security tab (loads fingerprint + security status), then open.
    sb.document._tabs[0].click();
    await settle(6);
    byId.get('sec-fp-start').click();
    await settle();
    assert.strictEqual(byId.get('fp-enroll-overlay').hidden, false, 'overlay opens');
    byId.get('sec-fp-cred').value = '1234';
    byId.get('sec-fp-cred-continue').click();
    await settle(10);
}

(async () => {
    // 1. Successful enrollment followed by Done --------------------------------
    {
        const sb = makeSandbox();
        calls = []; pollResponses = []; timers.clear();
        startResponse = { success: true, job_id: 'job-A' };
        pollResponses = [
            { success: true, status: 'running', stage: 'starting_sensor', message: 'sensor', progress: null },
            { success: true, status: 'running', stage: 'acquisition', message: 'touch', progress: 100 },
            { success: true, status: 'succeeded', stage: 'complete', message: 'Fingerprint enrolled in secure storage.', progress: 100, event: { type: 'success', message: 'Fingerprint enrolled in secure storage.' } }
        ];
        await startEnrollment(sb);
        // Poll once to consume start state, then run the pending timer.
        runTimers(); await settle(10);
        runTimers(); await settle(10);
        assert.strictEqual(byId.get('fp-enroll-done').hidden, false, 'Done visible after success');
        assert.strictEqual(byId.get('fp-enroll-cancel').hidden, true, 'Cancel hidden after success');
        assert.strictEqual(byId.get('fp-enroll-instruction').textContent, 'Fingerprint enrolled');
        assert.strictEqual(byId.get('fp-enroll-progress-label').textContent, '100%');
        calls = [];
        byId.get('fp-enroll-done').click();
        await settle(10);
        assert.strictEqual(byId.get('fp-enroll-overlay').hidden, true, 'overlay closed after Done');
        const cancels = calls.filter(c => c.verb === 'cancel');
        const deletes = calls.filter(c => c.verb === 'delete');
        assert.strictEqual(cancels.length, 0, 'Done must never invoke cancel');
        assert.strictEqual(deletes.length, 0, 'Done must never invoke delete');
        assert.ok(calls.some(c => c.verb === 'status'), 'status refreshed from backend after close');
    }

    // 2. Successful enrollment followed by Back --------------------------------
    let backApi2 = null;
    {
        const sb = makeSandbox();
        calls = []; pollResponses = []; timers.clear();
        startResponse = { success: true, job_id: 'job-B' };
        pollResponses = [
            { success: true, status: 'succeeded', stage: 'complete', message: 'done', progress: 100 }
        ];
        await startEnrollment(sb);
        runTimers(); await settle(10);
        assert.strictEqual(byId.get('fp-enroll-done').hidden, false, 'Done visible');
        assert.ok(sb.window.NuxelBack && typeof sb.window.NuxelBack.back === 'function', 'NuxelBack exposed');
        calls = [];
        assert.strictEqual(sb.window.NuxelBack.back(), true, 'Back handled');
        await settle(10);
        assert.strictEqual(byId.get('fp-enroll-overlay').hidden, true, 'Back closes completed overlay');
        assert.strictEqual(calls.filter(c => c.verb === 'cancel').length, 0, 'Back after success must never cancel');
        assert.ok(calls.some(c => c.verb === 'status'), 'Back refreshes authoritative status');
    }

    // 3. Cancellation before completion ---------------------------------------
    {
        const sb = makeSandbox();
        calls = []; pollResponses = []; timers.clear();
        startResponse = { success: true, job_id: 'job-C' };
        pollResponses = [
            { success: true, status: 'running', stage: 'acquisition', message: 'touch', progress: 50 }
        ];
        await startEnrollment(sb);
        calls = [];
        byId.get('fp-enroll-cancel').click();
        await settle(10);
        assert.strictEqual(byId.get('fp-enroll-overlay').hidden, true, 'cancel closes overlay');
        assert.strictEqual(calls.filter(c => c.verb === 'cancel').length, 1, 'cancel invoked exactly once');
        assert.strictEqual(byId.get('sec-fp-result').textContent, 'Enrollment cancelled. Nothing was enrolled.');
    }

    // 4. Late cancellation after completion ------------------------------------
    {
        const sb = makeSandbox();
        calls = []; pollResponses = []; timers.clear();
        startResponse = { success: true, job_id: 'job-D' };
        pollResponses = [
            { success: true, status: 'succeeded', stage: 'complete', message: 'done', progress: 100 }
        ];
        await startEnrollment(sb);
        runTimers(); await settle(10);
        calls = [];
        // A late launcher cancel message must not cancel or rewrite a completed screen.
        sb.window.dispatchEvent ? sb.window.dispatchEvent({}) : null; // noop, harness has no dispatcher
        // Directly invoke the cancel path (as a late click on a hidden button would).
        byId.get('fp-enroll-cancel').click();
        await settle(10);
        assert.strictEqual(calls.filter(c => c.verb === 'cancel').length, 0, 'late cancel after completion is a no-op');
        assert.strictEqual(byId.get('fp-enroll-overlay').hidden, true, 'completed screen closed normally');
        assert.strictEqual(byId.get('sec-fp-result').textContent.includes('Fingerprint enrolled'), true, 'success message retained');
    }

    // 5. Duplicate completion events ------------------------------------------
    {
        const sb = makeSandbox();
        calls = []; pollResponses = []; timers.clear();
        startResponse = { success: true, job_id: 'job-E' };
        pollResponses = [
            { success: true, status: 'succeeded', stage: 'complete', message: 'done', progress: 100 },
            { success: true, status: 'succeeded', stage: 'complete', message: 'dup', progress: 100 }
        ];
        await startEnrollment(sb);
        runTimers(); await settle(10);
        const doneVisible1 = byId.get('fp-enroll-done').hidden === false;
        // Force a duplicate poll: no timer should have been scheduled after terminal.
        assert.strictEqual(timers.size, 0, 'no polling after terminal success');
        assert.strictEqual(doneVisible1, true);
        const callCount = calls.filter(c => c.verb === 'enrollment-status').length;
        assert.strictEqual(callCount, 1, 'exactly one terminal status response consumed');
    }

    // 6. Stale polling response ------------------------------------------------
    {
        const sb = makeSandbox();
        calls = []; pollResponses = []; timers.clear();
        startResponse = { success: true, job_id: 'job-F' };
        pollResponses = [
            { success: true, status: 'running', stage: 'acquisition', message: 'touch', progress: 30 }
        ];
        await startEnrollment(sb);
        // Cancel before the pending poll timer fires: the old generation is dead.
        byId.get('fp-enroll-cancel').click();
        await settle(10);
        const labelBefore = byId.get('fp-enroll-instruction').textContent;
        runTimers(); await settle(10);
        assert.strictEqual(byId.get('fp-enroll-overlay').hidden, true, 'stale poll does not reopen');
        assert.strictEqual(byId.get('fp-enroll-instruction').textContent, labelBefore, 'stale poll does not repaint');
    }

    // 7. Timeout recovery ------------------------------------------------------
    {
        const sb = makeSandbox();
        calls = []; pollResponses = []; timers.clear();
        startResponse = { success: true, job_id: 'job-G' };
        pollResponses = [
            { success: true, status: 'running', stage: 'acquisition', message: 'touch', progress: 10 }
        ];
        await startEnrollment(sb);
        // Simulate the hard timeout by advancing Date.now far past the window.
        const realNow = Date.now;
        Date.now = () => realNow() + 400000;
        runTimers(); await settle(10);
        Date.now = realNow;
        assert.strictEqual(byId.get('fp-enroll-terminal').textContent.includes('did not answer in time'), true, 'timeout is reported honestly');
        assert.notStrictEqual(byId.get('fp-enroll-done').hidden, false, 'timeout never shows Done');
        assert.strictEqual(timers.size, 0, 'no polling after timeout');
    }

    // Duplicate UI dispatch must not queue a second private credential RPC.
    {
        statusResponse.enrolled = true;
        const sb = makeSandbox();
        calls = []; timers.clear();
        sb.document._tabs[0].click(); await settle();
        let resolveVerify;
        sb.window.NuxelBridge.authorityCall = (ns, verb, params) => {
            calls.push({ ns, verb });
            if (verb === 'verify') return new Promise(resolve => { resolveVerify = resolve; });
            return Promise.resolve({ success: true });
        };
        byId.get('sec-fp-verify').click();
        byId.get('sec-fp-verify-cred').value = '1234';
        byId.get('sec-fp-verify-run').click();
        byId.get('sec-fp-verify-cred').value = '1234';
        byId.get('sec-fp-verify-run').click();
        assert.strictEqual(calls.filter(c => c.verb === 'verify').length, 1);
        assert.strictEqual(byId.get('sec-fp-verify-cred').value, '');
        assert.strictEqual(byId.get('sec-fp-verify-run').disabled, true);
        resolveVerify({ success: false, error: 'secure_world_identify_failed',
            diagnostic: { exit_code: 4, reply: { result: '0x00000000', origin: '0x00000004', status2: '0x0000002a', token: 'SECRET' } },
            detail: 'SECRET' }); await settle();
        assert.match(byId.get('sec-fp-result').textContent, /driver exit 4/);
        assert.match(byId.get('sec-fp-result').textContent, /status2=0x0000002a/);
        assert.ok(!byId.get('sec-fp-result').textContent.includes('SECRET'));
        runTimers(); await settle();
        byId.get('sec-fp-verify-cred').value = '1234';
        byId.get('sec-fp-verify-run').click();
        assert.strictEqual(calls.filter(c => c.verb === 'verify').length, 1, 'failure stops future attempts');
        assert.match(byId.get('sec-fp-result').textContent, /Do not retry/);
    }

    console.log('FP_ENROLL_UI_TESTS_PASS');
})().catch(err => {
    console.error('FP_ENROLL_UI_TESTS_FAIL', err && err.stack || err);
    process.exit(1);
});
