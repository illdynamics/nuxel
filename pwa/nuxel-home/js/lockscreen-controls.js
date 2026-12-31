/* Only explicit transport/call actions. Never hide the lock or raise an app. */
(function () {
  'use strict';
  const root = document.getElementById('lockscreen-controls');
  if (!root) return;
  let busy = false, callId = null;
  const el = id => document.getElementById('lockscreen-' + id);
  const visible = () => {
    const lock = document.getElementById('lockscreen');
    return lock && !lock.hidden && getComputedStyle(lock).display !== 'none';
  };
  async function rpc(verb, params) {
    /* The native display host owns the locked surface and talks directly to
     * the system-bus Radio1Control relay.  The HTTP bridge is not reachable
     * here on the handset, so it is only a development fallback. */
    if (window.NuxelHost && window.NuxelHost.available &&
        typeof window.NuxelHost.call === 'function') {
      const callId = params && Number.isInteger(Number(params.call_id)) &&
        Number(params.call_id) > 0 ? Number(params.call_id) : 0;
      const r = await window.NuxelHost.call('lock-call.' + verb, { call_id: callId });
      return r && r.ok === true && r.success !== false ?
        (r.calls ? r : { success: true }) : { success: false };
    }
    if (!window.bridge) return { success: false };
    return window.bridge.call('lock-controls', verb, params || {});
  }
  async function refresh() {
    if (busy || !visible()) return;
    busy = true;
    try {
      const s = await rpc('status');
      if (!s || !s.success) { root.hidden = true; return; }
      const calls = s.calls || [];
      const offered = c => c.incoming === true &&
        ['incoming', 'ringing', 'waiting'].includes(c.state);
      // The exact inbound leg wins, not an arbitrary active/outbound row.
      const call = calls.find(offered) || calls[0];
      callId = call ? call.id : null;
      el('amp').hidden = true;
      el('call').hidden = !call;
      el('answer').hidden = !call || !offered(call);
      el('hangup').textContent = call && offered(call) ? 'Decline' : 'End call';
      el('call-state').textContent = call ? 'Call · ' + call.state : '';
      root.hidden = el('call').hidden;
    } catch (_) { root.hidden = true; }
    finally { busy = false; }
  }
  ['pointerdown', 'pointerup', 'touchstart', 'touchend'].forEach(type =>
    root.addEventListener(type, ev => ev.stopPropagation()));
  ['answer', 'hangup'].forEach(verb => {
    el(verb).addEventListener('click', async ev => {
      ev.stopPropagation();
      if (!ev.isTrusted || busy) return;
      busy = true;
      try {
        const r = await rpc(verb, { call_id: callId });
        el('control-error').textContent = r && r.success ? '' : 'Control unavailable. Try again.';
      } catch (_) { el('control-error').textContent = 'Control unavailable.'; }
      finally { busy = false; refresh(); }
    });
  });
  new MutationObserver(refresh).observe(document.getElementById('lockscreen'),
    { attributes: true, attributeFilter: ['hidden', 'class'] });
  setInterval(refresh, 2000);
  refresh();
})();
