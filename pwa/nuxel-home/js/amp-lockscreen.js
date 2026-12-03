/* Live Nuxel Amp lockscreen card: fixed media operations + audio-reactive
 * visualization.  No unlock, credentials, app launch, metadata URIs or raw PCM.
 *
 * The card subscribes to MPRIS Nuxel Amp through the same restricted
 * `lock-controls` bridge namespace used by the play/pause card.  The frame is
 * the compact 24-band FFT + 128-sample waveform served by
 * org.nuxel.Amp.Visualizer1.GetFrame; it is NOT a security boundary and only
 * renders while the lock screen is visible, display-on and Amp is playing.
 *
 * APP-AMP-MULTIMEDIA-05 fixes over the previous card:
 *   - the card renders whenever an Amp session exists (not only when the
 *     visualization opt-in is on), so unlock-free play/pause always works;
 *   - visualization mode + enable/disable are persisted by the owner and sent
 *     back to Amp as ``mode:<m>|auto`` so the player's analysis actually runs
 *     while the lockscreen is visible (previously the player's lease never
 *     armed, so GetFrame always returned available=false);
 *   - audio-reactive modes: spectrum, peak-hold spectrum, mirrored spectrum
 *     and oscilloscope, plus Off.  Rendering stops on display-off / lock
 *     hidden / auth overlay and resumes on wake without touching playback.
 */
(function () {
  'use strict';
  const lock = document.getElementById('lockscreen');
  const meta = lock && lock.querySelector('.lockscreen-meta');
  const auth = document.getElementById('lockscreen-auth');
  if (window.parent !== window || !meta || !window.bridge) return;

  const STORE = 'nuxel.amp.lockscreen.viz';
  const modes = ['spectrum', 'peak', 'mirror', 'oscilloscope', 'off'];
  const labels = { spectrum: 'Spectrum', peak: 'Peak', mirror: 'Mirror', oscilloscope: 'Scope', off: 'Viz off' };
  let pref = { mode: 'spectrum', enabled: true };
  try {
    const saved = JSON.parse(localStorage.getItem(STORE) || 'null');
    if (saved && modes.indexOf(saved.mode) >= 0) pref.mode = saved.mode;
    if (saved && typeof saved.enabled === 'boolean') pref.enabled = saved.enabled;
  } catch (e) { /* first run */ }
  const savePref = () => { try { localStorage.setItem(STORE, JSON.stringify(pref)); } catch (e) {} };

  const card = document.createElement('div');
  card.id = 'amp-lock-media'; card.hidden = true;
  card.setAttribute('role', 'group'); card.setAttribute('aria-label', 'Nuxel Amp playback');

  const header = document.createElement('div'); header.className = 'amp-lock-head';
  const art = document.createElement('div'); art.className = 'amp-lock-art';
  const titles = document.createElement('div'); titles.className = 'amp-lock-titles';
  const label = document.createElement('span'); label.className = 'amp-lock-title'; label.textContent = 'Nuxel Amp';
  const track = document.createElement('span'); track.className = 'amp-lock-track';
  const sub = document.createElement('span'); sub.className = 'amp-lock-sub';
  const badge = document.createElement('span'); badge.className = 'amp-lock-badge'; badge.hidden = true; badge.textContent = 'BOOST';
  const bar = document.createElement('div'); bar.className = 'amp-lock-progress';
  const fill = document.createElement('div'); fill.className = 'amp-lock-progress-fill';
  const times = document.createElement('span'); times.className = 'amp-lock-times';
  const controls = document.createElement('div'); controls.className = 'amp-lock-controls';
  const prev = document.createElement('button'); prev.type = 'button'; prev.textContent = '‹'; prev.setAttribute('aria-label', 'Previous');
  const play = document.createElement('button'); play.type = 'button'; play.textContent = 'Pause'; play.setAttribute('aria-label', 'Play or pause');
  const next = document.createElement('button'); next.type = 'button'; next.textContent = '›'; next.setAttribute('aria-label', 'Next');
  const mode = document.createElement('button'); mode.type = 'button'; mode.className = 'amp-lock-mode'; mode.textContent = labels[pref.mode];
  const toggle = document.createElement('button'); toggle.type = 'button'; toggle.className = 'amp-lock-mode'; toggle.textContent = pref.enabled ? 'Viz on' : 'Viz off';
  const canvas = document.createElement('canvas');
  canvas.hidden = true; canvas.width = 320; canvas.height = 120;
  canvas.setAttribute('aria-hidden', 'true');
  const ctx = canvas.getContext('2d');
  titles.append(label, track, sub);
  header.append(art, titles, badge);
  bar.append(fill);
  controls.append(prev, play, next, mode, toggle);
  card.append(header, bar, times, canvas, controls);
  meta.after(card);

  let playing = false, timer = null, busy = false, epoch = 0, phase = 0, lastStatus = 0;
  let history = [], gen0 = '', lastPos = null, posAt = 0, dur = 0, modeName = 'spectrum';
  const colors = ['#14efff', '#5966ff', '#80ff45'];

  const active = () => !lock.hidden && document.body.classList.contains('lockscreen-active') &&
    !document.body.classList.contains('display-off') && !lock.classList.contains('lockscreen-panel-open') &&
    (!auth || auth.hidden) && !document.hidden;
  const vizWanted = () => pref.enabled && pref.mode !== 'off' && playing;

  const rpc = (verb, params) => {
    if (!window.bridge) return Promise.resolve({ success: false });
    return window.bridge.call('lock-controls', verb, params || {});
  };

  function clearFrame() { canvas.hidden = true; history = []; if (ctx) ctx.clearRect(0, 0, 320, 120); }
  function schedule(delay) { clearTimeout(timer); timer = active() ? setTimeout(refresh, delay) : null; }
  const mmss = (s) => { s = Math.max(0, Math.floor(s || 0)); return Math.floor(s / 60) + ':' + String(s % 60).padStart(2, '0'); };
  function position(p) {
    if (typeof p !== 'number' || !isFinite(p)) return null;
    if (lastPos !== null && Math.abs(p - lastPos) > 1.5) posAt = Date.now();
    lastPos = p; posAt = Date.now(); return p;
  }
  const interpolated = () => (playing && posAt) ? lastPos + (Date.now() - posAt) / 1000 : (lastPos || 0);

  const valid = (a, n) => Array.isArray(a) && a.length === n && a.every(v => Number.isInteger(v) && v >= 0 && v <= 255);

  function render(frame) {
    if (!ctx || !frame || !frame.available || !valid(frame.levels, 24) || !valid(frame.wave, 128)) {
      clearFrame(); return false;
    }
    const preset = String(frame.preset || '');
    if (preset === 'mode:off') { clearFrame(); return false; }
    if (preset.startsWith('mode:')) modeName = preset.slice(5);
    const chosen = (modeName && modes.indexOf(modeName) >= 0) ? modeName : pref.mode;
    if (!pref.enabled || pref.mode === 'off' || chosen === 'off') { clearFrame(); return false; }
    const lv = frame.levels.map(v => v / 255);
    const wave = frame.wave.map(v => v / 127.5 - 1);
    const bass = (lv[0] + lv[1] + lv[2]) / 3;
    phase = (phase + 0.07 + bass * 0.14) % (Math.PI * 2);
    history.push(wave); if (history.length > 18) history.shift();
    const w = 320, h = 120;
    ctx.fillStyle = '#020510'; ctx.fillRect(0, 0, w, h);
    ctx.lineWidth = 1.5;
    if (chosen === 'oscilloscope') {
      const n = 128;
      ctx.strokeStyle = colors[0]; ctx.beginPath();
      for (let i = 0; i < n; i++) {
        const x = i * w / (n - 1), y = h / 2 + wave[i] * h * 0.46;
        i ? ctx.lineTo(x, y) : ctx.moveTo(x, y);
      }
      ctx.stroke();
      ctx.strokeStyle = 'rgba(128,255,69,0.5)'; ctx.beginPath();
      for (let i = 0; i < n; i += 4) {
        const x = i * w / (n - 1), y = h / 2 + wave[i] * h * 0.46;
        i ? ctx.lineTo(x, y) : ctx.moveTo(x, y);
      }
      ctx.stroke();
    } else {
      const n = 24, dx = w / n;
      for (let i = 0; i < n; i++) {
        const v = Math.max(0, Math.min(1, lv[i]));
        if (chosen === 'mirror') {
          const hh = v * h * 0.46;
          ctx.fillStyle = 'rgba(20,239,255,' + (0.35 + 0.6 * v) + ')';
          ctx.fillRect(i * dx + 1, h / 2 - hh, dx - 2, hh * 2);
        } else {
          const hh = v * h * 0.92;
          ctx.fillStyle = 'rgba(20,239,255,' + (0.35 + 0.6 * v) + ')';
          ctx.fillRect(i * dx + 1, h - hh, dx - 2, hh);
          if (chosen === 'peak' && v > 0.02) {
            ctx.fillStyle = 'rgba(255,196,64,0.85)';
            ctx.fillRect(i * dx + 1, Math.max(0, h - hh - 3), dx - 2, 2);
          }
        }
      }
    }
    canvas.hidden = false;
    return true;
  }

  function applyStatus(r) {
    if (!r || r.success !== true || typeof r.playback !== 'string' || r.playback === 'Unavailable') {
      card.hidden = true; clearFrame(); return false;
    }
    card.hidden = false;
    playing = r.playback === 'Playing';
    play.textContent = playing ? 'Pause' : 'Play';
    play.setAttribute('aria-label', playing ? 'Pause' : 'Play');
    const m = r.metadata || {};
    track.textContent = m.title || 'Unknown track';
    sub.textContent = [m.artist, m.album].filter(Boolean).join(' · ');
    prev.disabled = !(r.can_go_previous === true);
    next.disabled = !(r.can_go_next === true);
    const d = r.details || {};
    gen0 = m['mpris:trackid'] || m.trackid || '';
    const p = position(d.position);
    dur = Number(d.duration) || 0;
    times.textContent = mmss(p) + ' / ' + mmss(dur);
    fill.style.width = dur > 0 ? Math.max(0, Math.min(100, (p / dur) * 100)).toFixed(1) + '%' : '0%';
    const v = r.volume || {};
    badge.hidden = !(v.effective_percent > 100);
    if (d.art_url) { art.style.backgroundImage = 'url("' + String(d.art_url).replace(/["\\()]/g, '') + '")'; art.classList.add('has-art'); }
    else { art.style.backgroundImage = ''; art.classList.remove('has-art'); }
    return true;
  }

  function progressTick() {
    if (!active() || card.hidden) return;
    if (playing && dur > 0) {
      const p = Math.min(dur, interpolated());
      fill.style.width = ((p / dur) * 100).toFixed(1) + '%';
      times.textContent = mmss(p) + ' / ' + mmss(dur);
    }
  }

  async function refresh() {
    if (!active()) { card.hidden = true; clearFrame(); return; }
    if (busy) { schedule(200); return; }
    busy = true; const generation = epoch; let delay = 1000;
    try {
      if (Date.now() - lastStatus > 1000 || card.hidden) {
        const r = await rpc('status');
        if (generation !== epoch || !active()) return;
        lastStatus = Date.now();
        if (!applyStatus(r)) return;
        progressTick();
      }
      if (!card.hidden && vizWanted()) {
        const fr = await rpc('frame');
        if (generation !== epoch || !active()) return;
        const f = fr && fr.frame;
        delay = render(f) ? 110 : 800;
      } else clearFrame();
    } catch (_) { card.hidden = true; clearFrame(); }
    finally { busy = false; schedule(delay); }
  }

  function reconcile() {
    epoch++; lastStatus = 0;
    // Released/locked/hidden: tell the player to stop analysis too, so no
    // audio analysis runs while nothing is visible.
    if (!active()) { card.hidden = true; clearFrame(); rpc('release-display').catch(() => {}); }
    schedule(0);
  }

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
    const i = modes.indexOf(pref.mode);
    pref.mode = modes[(i + 1) % modes.length];
    mode.textContent = labels[pref.mode];
    savePref();
    if (pref.mode === 'off') clearFrame();
    lastStatus = 0; schedule(0);
  });
  toggle.addEventListener('click', e => {
    e.stopPropagation(); if (!e.isTrusted) return;
    pref.enabled = !pref.enabled;
    toggle.textContent = pref.enabled ? 'Viz on' : 'Viz off';
    savePref();
    if (!pref.enabled) clearFrame();
    lastStatus = 0; schedule(0);
  });

  const observer = new MutationObserver(reconcile);
  observer.observe(lock, { attributes: true, attributeFilter: ['hidden', 'class'] });
  observer.observe(document.body, { attributes: true, attributeFilter: ['class'] });
  if (auth) observer.observe(auth, { attributes: true, attributeFilter: ['hidden', 'class'] });
  document.addEventListener('visibilitychange', reconcile);
  document.addEventListener('nuxel:lockscreen-shown', reconcile);
  document.addEventListener('nuxel:lockscreen-hidden', reconcile);
  setInterval(progressTick, 1000);
  reconcile();
})();
