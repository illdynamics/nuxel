/* Restricted lockscreen media controls + Winamp-style visualizer.
 * Security contract (unchanged): only explicit transport/call verbs, never
 * hide the lock, never raise an app, and every gesture must be isTrusted.
 * The visualizer is read-only spectrum + metadata over the existing
 * 'lock-controls' RPC; it exposes no launch, URI or filesystem surface. */
(function () {
  'use strict';
  const root = document.getElementById('lockscreen-controls');
  if (!root) return;
  let busy = false, callId = null;
  let vizOn = false;
  let bars = null, barNodes = [];
  const el = id => document.getElementById('lockscreen-' + id);
  let displayOn = true;
  const visible = () => {
    const lock = document.getElementById('lockscreen');
    return displayOn && !(window.nuxel && window.nuxel.isDisplayOff && window.nuxel.isDisplayOff()) &&
      lock && !lock.hidden &&
      !lock.classList.contains('lockscreen-panel-open') &&
      getComputedStyle(lock).display !== 'none';
  };
  async function rpc(verb, params) {
    if (!window.bridge) return { success: false };
    return window.bridge.call('lock-controls', verb, params || {});
  }

  function buildBars() {
    const container = el('viz-canvas');
    if (!container) return;
    if (bars) { try { container.removeChild(bars); } catch (e) {} }
    bars = document.createElement('canvas');
    bars.className = 'lockscreen-viz-bars';
    bars.setAttribute('aria-hidden', 'true');
    container.appendChild(bars);
    drawBars(new Array(24).fill(0));
  }

  function drawBars(levels) {
    if (!bars) return;
    const ctx = bars.getContext('2d');
    const dpr = (window.devicePixelRatio || 1);
    const w = bars.clientWidth || 260;
    const h = bars.clientHeight || 72;
    if (bars.width !== Math.floor(w * dpr) || bars.height !== Math.floor(h * dpr)) {
      bars.width = Math.floor(w * dpr);
      bars.height = Math.floor(h * dpr);
    }
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, w, h);
    ctx.fillStyle = 'rgba(0,20,28,0.95)';
    ctx.fillRect(0, 0, w, h);
    const n = levels.length || 24;
    const bw = w / n;
    for (let i = 0; i < n; i++) {
      const v = Math.max(0, Math.min(1, Number(levels[i]) || 0));
      const bh = Math.max(1.5, v * (h - 4));
      const grad = ctx.createLinearGradient(0, h - bh, 0, h);
      grad.addColorStop(0, 'rgba(84,220,233,0.95)');
      grad.addColorStop(1, 'rgba(16,51,59,0.35)');
      ctx.fillStyle = grad;
      ctx.fillRect(i * bw + bw * 0.16, h - bh - 2, bw * 0.68, bh);
    }
  }

  function setViz(on) {
    vizOn = !!on;
    const canvas = el('viz-canvas');
    if (canvas) canvas.hidden = !vizOn;
    if (vizOn) buildBars();
    try { localStorage.setItem('nuxel.lockscreen.viz', vizOn ? '1' : '0'); } catch (e) {}
    rpc('set-visualization', { on: vizOn });
  }

  async function refresh() {
    if (!visible()) { root.hidden = true; return; }
    if (busy) return;
    busy = true;
    try {
      const s = await rpc('status');
      if (!visible()) { root.hidden = true; return; }
      if (!s || !s.success) { root.hidden = true; return; }
      const calls = s.calls || [], call = calls[0];
      callId = call ? call.id : null;
      const playing = s.playback === 'Playing';
      el('amp').hidden = !['Playing', 'Paused'].includes(s.playback);
      el('play').disabled = !!call || playing;
      el('pause').disabled = !playing;
      el('call').hidden = !call;
      el('answer').hidden = !call || !['incoming', 'ringing'].includes(call.state);
      el('call-state').textContent = call ? 'Call · ' + call.state : '';

      const meta = s.metadata || {};
      const titleEl = el('track-title');
      const artistEl = el('track-artist');
      if (titleEl) titleEl.textContent = meta.title || 'Nuxel Amp';
      if (artistEl) artistEl.textContent = meta.artist ? meta.artist + (meta.album ? ' · ' + meta.album : '') : '';

      const levels = Array.isArray(s.spectrum) && s.spectrum.length ? s.spectrum : new Array(24).fill(0);
      if (vizOn && playing) drawBars(levels); else if (bars) drawBars(new Array(24).fill(0));
      root.hidden = el('amp').hidden && el('call').hidden;
    } catch (_) { root.hidden = true; }
    finally { busy = false; }
  }

  ['pointerdown', 'pointerup', 'touchstart', 'touchend'].forEach(type =>
    root.addEventListener(type, ev => ev.stopPropagation()));
  ['play', 'pause', 'answer', 'hangup'].forEach(verb => {
    el(verb).addEventListener('click', async ev => {
      ev.stopPropagation();
      if (!ev.isTrusted || busy || !visible()) return;
      busy = true;
      try {
        const r = await rpc(verb, { call_id: callId });
        el('control-error').textContent = r && r.success ? '' : 'Control unavailable. Try again.';
      } catch (_) { el('control-error').textContent = 'Control unavailable.'; }
      finally { busy = false; refresh(); }
    });
  });
  const vizToggle = el('viz-toggle');
  if (vizToggle) vizToggle.addEventListener('click', ev => {
    ev.stopPropagation();
    if (!ev.isTrusted || busy || !visible()) return;
    setViz(!vizOn);
    refresh();
  });

  try {
    vizOn = localStorage.getItem('nuxel.lockscreen.viz') !== '0';
  } catch (e) { vizOn = true; }
  const canvas = el('viz-canvas');
  if (canvas) canvas.hidden = !vizOn;
  if (vizOn) { buildBars(); rpc('set-visualization', { on: true }); }

  new MutationObserver(refresh).observe(document.getElementById('lockscreen'),
    { attributes: true, attributeFilter: ['hidden', 'class'] });
  document.addEventListener('visibilitychange', refresh);
  ['nuxel:display-sleep', 'nuxel:screen-off'].forEach(name =>
    document.addEventListener(name, () => { displayOn = false; refresh(); }));
  document.addEventListener('nuxel:display-on', () => { displayOn = true; refresh(); });
  setInterval(refresh, 350);
  refresh();
})();
