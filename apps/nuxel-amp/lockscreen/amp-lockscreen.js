/* Live Nuxel Amp lockscreen card: fixed media operations + audio-reactive
 * visualization.  No unlock, credentials, app launch, metadata URIs or raw PCM.
 *
 * The card subscribes to MPRIS Nuxel Amp through the same restricted
 * `lock-controls` bridge namespace used by the play/pause card.  The frame is
 * the compact opt-in 24-band FFT + 128-sample waveform served by
 * org.nuxel.Amp.Visualizer1.GetFrame; it is NOT a security boundary and only
 * renders while the lock screen is visible, display-on and Amp is playing.
 */
(function () {
  'use strict';
  const lock = document.getElementById('lockscreen');
  const meta = lock && lock.querySelector('.lockscreen-meta');
  const auth = document.getElementById('lockscreen-auth');
  if (window.parent !== window || !meta || !window.bridge) return;

  const card = document.createElement('div');
  card.id = 'amp-lock-media'; card.hidden = true;
  card.setAttribute('role', 'group'); card.setAttribute('aria-label', 'Nuxel Amp playback');

  const header = document.createElement('div'); header.className = 'amp-lock-head';
  const label = document.createElement('span'); label.className = 'amp-lock-title'; label.textContent = 'Nuxel Amp';
  const track = document.createElement('span'); track.className = 'amp-lock-track';
  const controls = document.createElement('div'); controls.className = 'amp-lock-controls';
  const prev = document.createElement('button'); prev.type = 'button'; prev.textContent = '‹';
  const play = document.createElement('button'); play.type = 'button'; play.textContent = 'Pause';
  const next = document.createElement('button'); next.type = 'button'; next.textContent = '›';
  const mode = document.createElement('button'); mode.type = 'button'; mode.className = 'amp-lock-mode'; mode.textContent = 'Spectrum';
  const canvas = document.createElement('canvas');
  canvas.hidden = true; canvas.width = 320; canvas.height = 120;
  canvas.setAttribute('aria-hidden', 'true');
  const ctx = canvas.getContext('2d');
  header.append(label, track);
  controls.append(prev, play, next, mode);
  card.append(header, canvas, controls);
  meta.after(card);

  let playing = false, timer = null, busy = false, epoch = 0, phase = 0, lastStatus = 0;
  let history = [], modeIndex = 0;
  // Lockscreen visualization modes (compact): spectrum bars, bars + peak,
  // oscilloscope, off.  The full 14 Studio presets are still selectable from
  // Amp; this compact set keeps the lock screen cheap and safe.
  const lockModes = ['spectrum', 'oscilloscope', 'off'];
  const colors = ['#14efff', '#f42bda', '#5966ff', '#80ff45'];

  const active = () => !lock.hidden && document.body.classList.contains('lockscreen-active') &&
    !document.body.classList.contains('display-off') && !lock.classList.contains('lockscreen-panel-open') &&
    (!auth || auth.hidden) && !document.hidden;

  const rpc = (verb, params) => {
    if (!window.bridge) return Promise.resolve({ success: false });
    return window.bridge.call('lock-controls', verb, params || {});
  };

  function clearFrame(){ canvas.hidden = true; history = []; if (ctx) ctx.clearRect(0, 0, 320, 120); }
  function schedule(delay){ clearTimeout(timer); timer = active() ? setTimeout(refresh, delay) : null; }

  const valid = (a, n) => Array.isArray(a) && a.length === n && a.every(v => Number.isInteger(v) && v >= 0 && v <= 255);

  function render(frame) {
    if (!ctx || !frame || !frame.available || !valid(frame.levels, 24) || !valid(frame.wave, 128)) {
      clearFrame(); return false;
    }
    const lv = frame.levels.map(v => v / 255);
    const wave = frame.wave.map(v => v / 127.5 - 1);
    const bass = (lv[0] + lv[1] + lv[2]) / 3;
    phase = (phase + 0.07 + bass * 0.14) % (Math.PI * 2);
    history.push(wave); if (history.length > 18) history.shift();
    const w = 320, h = 120;
    ctx.fillStyle = '#020510'; ctx.fillRect(0, 0, w, h);
    ctx.lineWidth = 1.5;
    if (modeIndex === 0) { // segmented spectrum (classic cyan)
      const n = 24, dx = w / n;
      for (let i = 0; i < n; i++) {
        const v = lv[i];
        const hh = Math.max(0, Math.min(1, v)) * h * 0.92;
        ctx.fillStyle = 'rgba(20,239,255,' + (0.35 + 0.6 * v) + ')';
        ctx.fillRect(i * dx + 1, h - hh, dx - 2, hh);
        ctx.fillStyle = 'rgba(89,102,255,0.18)';
        ctx.fillRect(i * dx + 1, h - Math.min(hh + 2, v * h * 0.2), dx - 2, 2);
      }
    } else if (modeIndex === 1) { // oscilloscope / waveform
      const n = 128;
      ctx.strokeStyle = '#14efff'; ctx.beginPath();
      for (let i = 0; i < n; i++) {
        const x = i * w / (n - 1);
        const y = h / 2 + wave[i] * h * 0.46;
        i ? ctx.lineTo(x, y) : ctx.moveTo(x, y);
      }
      ctx.stroke();
      ctx.strokeStyle = 'rgba(128,255,69,0.5)'; ctx.beginPath();
      for (let i = 0; i < n; i += 4) {
        const x = i * w / (n - 1), y = h / 2 + wave[i] * h * 0.46;
        i ? ctx.lineTo(x, y) : ctx.moveTo(x, y);
      }
      ctx.stroke();
    }
    canvas.hidden = false;
    return true;
  }

  async function refresh() {
    if (!active()) { card.hidden = true; clearFrame(); return; }
    if (busy) { schedule(200); return; }
    busy = true; const generation = epoch; let delay = 1500;
    try {
      if (Date.now() - lastStatus > 1500 || card.hidden) {
        const r = await rpc('status');
        if (generation !== epoch || !active()) { return; }
        lastStatus = Date.now();
        if (r && r.success && typeof r.playback === 'string' && r.playback !== 'Unavailable') {
          card.hidden = false;
          playing = r.playback === 'Playing';
          play.textContent = playing ? 'Pause' : 'Play';
          track.textContent = (r.metadata && r.metadata.title) ? r.metadata.title : '';
          prev.disabled = !(r.can_go_previous === true);
          next.disabled = !(r.can_go_next === true);
        } else {
          card.hidden = true;
        }
      }
      if (!card.hidden && playing) {
        const fr = await rpc('frame');
        if (generation !== epoch || !active()) return;
        const f = fr && fr.frame;
        delay = render(f) ? 110 : 1500;
      } else clearFrame();
    } catch (_) { card.hidden = true; clearFrame(); }
    finally { busy = false; schedule(delay); }
  }

  function reconcile(){ epoch++; lastStatus = 0; if (!active()){ card.hidden = true; clearFrame(); } schedule(0); }

  for (const name of ['pointerdown', 'pointerup', 'pointermove', 'pointercancel']) {
    card.addEventListener(name, e => e.stopPropagation());
  }
  async function doTransport(v) {
    if (!active() || card.hidden) return;
    epoch++; const generation = epoch; play.disabled = true;
    try { await rpc(v); }
    finally { play.disabled = false; if (generation === epoch) { lastStatus = 0; clearFrame(); schedule(0); } }
  }
  play.addEventListener('click', async e => { e.stopPropagation(); if (!e.isTrusted) return; await doTransport(playing ? 'pause' : 'play'); });
  prev.addEventListener('click', async e => { e.stopPropagation(); if (!e.isTrusted) return; await doTransport('previous'); });
  next.addEventListener('click', async e => { e.stopPropagation(); if (!e.isTrusted) return; await doTransport('next'); });
  mode.addEventListener('click', e => {
    e.stopPropagation(); if (!e.isTrusted) return;
    modeIndex = (modeIndex + 1) % lockModes.length;
    mode.textContent = { 0: 'Spectrum', 1: 'Oscilloscope', 2: 'Off' }[modeIndex];
    if (modeIndex === 2) clearFrame();
  });

  const observer = new MutationObserver(reconcile);
  observer.observe(lock, { attributes: true, attributeFilter: ['hidden', 'class'] });
  observer.observe(document.body, { attributes: true, attributeFilter: ['class'] });
  if (auth) observer.observe(auth, { attributes: true, attributeFilter: ['hidden', 'class'] });
  document.addEventListener('visibilitychange', reconcile);
  document.addEventListener('nuxel:lockscreen-shown', reconcile);
  document.addEventListener('nuxel:lockscreen-hidden', reconcile);
  reconcile();
})();
