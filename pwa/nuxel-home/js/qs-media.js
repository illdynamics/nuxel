/* Persistent Quick Settings media card (APP-AMP-MULTIMEDIA-05).
 *
 * One non-dismissible "Now playing" card inside the existing Quick Settings
 * notification area.  It is NOT an ordinary .qs-notification-card, so the
 * swipe-to-archive/read gesture handler and any global Clear All never touch it.
 * It is driven by MPRIS through the restricted `lock-controls` bridge namespace
 * (status / frame / play / pause / next / previous).  It hides automatically
 * when the player quits or the owner disables "Show persistent Quick Settings
 * player" in Nuxel Amp settings (surfaced through the Media1 property).
 *
 * Efficiency contract: nothing runs while Quick Settings is closed or the
 * display is off.  While open, transport/metadata are refreshed every second
 * and the optional compact visualization only when the card is on screen.
 */
(function () {
  'use strict';
  const root = document.getElementById('qs-media');
  if (!root || !window.bridge) return;

  let timer = null, busy = false, epoch = 0, lastStatus = 0, lastPos = null;
  let playback = 'Unavailable', persistentCardEnabled = true, phase = 0, history = [];
  let canvas = null, ctx = null, visOn = true, gen0 = 0, genAt = 0, posAt = 0, dur = 0;
  let artUrl = '', els = null, consentOpen = false;

  function el(tag, cls, text) {
    const e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text != null) e.textContent = text;
    return e;
  }

  function build() {
    root.innerHTML = '';
    root.hidden = true;
    const card = el('div', 'qs-media-card');
    card.setAttribute('role', 'group');
    card.setAttribute('aria-label', 'Nuxel Amp now playing');
    card.dataset.persistent = '1';

    const art = el('div', 'qs-media-art');
    const body = el('div', 'qs-media-body');
    const head = el('div', 'qs-media-head');
    const id = el('span', 'qs-media-id', 'Nuxel Amp');
    const badge = el('span', 'qs-media-badge', '');
    const title = el('div', 'qs-media-title', '');
    const sub = el('div', 'qs-media-sub', '');
    const bar = el('div', 'qs-media-progress');
    const fill = el('div', 'qs-media-progress-fill');
    const times = el('div', 'qs-media-times', '');
    const controls = el('div', 'qs-media-controls');
    const prev = el('button', 'qs-media-btn', '‹'); prev.type = 'button'; prev.dataset.cmd = 'previous'; prev.setAttribute('aria-label', 'Previous');
    const play = el('button', 'qs-media-btn qs-media-play', 'Pause'); play.type = 'button'; play.dataset.cmd = 'play-pause'; play.setAttribute('aria-label', 'Play or pause');
    const next = el('button', 'qs-media-btn', '›'); next.type = 'button'; next.dataset.cmd = 'next'; next.setAttribute('aria-label', 'Next');
    const vol = el('button', 'qs-media-btn qs-media-vol', 'Vol'); vol.type = 'button'; vol.dataset.cmd = 'volume'; vol.setAttribute('aria-label', 'Media volume');
    const vis = el('button', 'qs-media-btn qs-media-vis', 'VIS'); vis.type = 'button'; vis.dataset.cmd = 'vis'; vis.setAttribute('aria-label', 'Toggle visualization');
    canvas = el('canvas', 'qs-media-visual'); canvas.width = 320; canvas.height = 72; canvas.hidden = true;
    canvas.setAttribute('aria-hidden', 'true');
    ctx = canvas.getContext('2d');

    head.append(id, badge);
    body.append(head, title, sub, bar, times);
    bar.append(fill);
    controls.append(prev, play, next, vol, vis);
    card.append(art, body, controls, canvas);
    root.append(card);

    // Gestures on the card never reach the ordinary dismissal handlers.
    for (const name of ['pointerdown', 'pointerup', 'pointermove', 'pointercancel']) {
      card.addEventListener(name, e => e.stopPropagation());
    }
    // Consume the swipe AND feed the same pointer trail to the hold-up test so
    // an attempted dismiss is visibly refused rather than silently ignored.
    let sx = 0, sy = 0;
    card.addEventListener('pointerdown', e => { sx = e.clientX; sy = e.clientY; }, true);
    card.addEventListener('pointerup', e => {
      if (Math.abs(e.clientX - sx) > 60 || Math.abs(e.clientY - sy) > 90) {
        card.classList.add('qs-media-refused');
        setTimeout(() => card.classList.remove('qs-media-refused'), 450);
      }
    }, true);

    controls.addEventListener('click', async (e) => {
      const b = e.target && e.target.closest ? e.target.closest('button') : null;
      if (!b || !e.isTrusted) return;
      e.preventDefault(); e.stopPropagation();
      const cmd = b.dataset.cmd;
      if (cmd === 'vis') { visOn = !visOn; vis.textContent = visOn ? 'VIS' : 'VIS OFF'; if (!visOn) clearFrame(); return; }
      if (cmd === 'volume') { openVolume(); return; }
      await transport(cmd);
    });
    return { id, badge, title, sub, fill, times, prev, play, next, vol, vis, art };
  }

  const active = () => !root.hidden && !document.hidden &&
    !document.body.classList.contains('display-off');
  const rpc = (verb, params) => window.bridge.call('lock-controls', verb, params || {});
  function clearFrame() { if (canvas) { canvas.hidden = true; history = []; if (ctx) ctx.clearRect(0, 0, 320, 72); } }
  function schedule(d) { clearTimeout(timer); timer = active() ? setTimeout(render, d) : null; }

  const mmss = (s) => {
    s = Math.max(0, Math.floor(s || 0));
    return Math.floor(s / 60) + ':' + String(s % 60).padStart(2, '0');
  };
  function position(p) {
    if (p === undefined || p === null || typeof p !== 'number' || !isFinite(p)) return null;
    if (lastPos !== null && Math.abs(p - lastPos) > 1.5) { posAt = Date.now(); }
    lastPos = p; posAt = Date.now();
    return p;
  }
  const interpolated = () => (playback === 'Playing' && posAt) ? lastPos + (Date.now() - posAt) / 1000 : (lastPos || 0);

  function drawFrame(fr) {
    if (!ctx || !visOn || !fr || !fr.available) { clearFrame(); return 1500; }
    if (!Array.isArray(fr.levels) || fr.levels.length !== 24) { clearFrame(); return 1500; }
    const preset = String(fr.preset || '');
    if (preset === 'mode:off') { clearFrame(); return 1500; }
    const lv = fr.levels.map(v => Math.max(0, Math.min(255, Number(v) || 0)) / 255);
    canvas.hidden = false;
    const w = 320, h = 72;
    ctx.fillStyle = '#02101a'; ctx.fillRect(0, 0, w, h);
    const mirror = preset === 'mode:mirror';
    const peak = preset === 'mode:peak';
    for (let i = 0; i < 24; i++) {
      const v = lv[i];
      const bh = Math.max(0, Math.min(1, v)) * h * (mirror ? 0.44 : 0.9);
      const bw = w / 24 - 2;
      ctx.fillStyle = 'rgba(20,239,255,' + (0.3 + 0.6 * v) + ')';
      if (mirror) ctx.fillRect(i * (w / 24) + 1, h / 2 - bh, bw, bh * 2);
      else ctx.fillRect(i * (w / 24) + 1, h - bh, bw, bh);
      if (peak && v > 0.02) { ctx.fillStyle = 'rgba(255,196,64,0.85)'; ctx.fillRect(i * (w / 24) + 1, Math.max(0, h - bh - 3), bw, 2); }
    }
    return 110;
  }

  function applyStatus(r) {
    if (!r || r.success !== true) return false;
    persistentCardEnabled = r.persistent_card_enabled !== false;
    playback = typeof r.playback === 'string' ? r.playback : 'Unavailable';
    if (!persistentCardEnabled || playback === 'Unavailable') {
      root.hidden = true; clearFrame(); return false;
    }
    root.hidden = false;
    const m = r.metadata || {};
    els.title.textContent = m.title || 'Unknown track';
    els.sub.textContent = [m.artist, m.album].filter(Boolean).join(' · ');
    const d = r.details || {};
    gen0 = m['mpris:trackid'] || m.trackid || (m.title || '') + '|' + (m.artist || '');
    const playing = playback === 'Playing';
    els.play.textContent = playing ? 'Pause' : 'Play';
    els.play.setAttribute('aria-label', playing ? 'Pause' : 'Play');
    els.prev.disabled = r.can_go_previous !== true;
    els.next.disabled = r.can_go_next !== true;
    const p = position(d.position);
    dur = Number(d.duration) || 0;
    const pct = dur > 0 ? Math.max(0, Math.min(100, (p / dur) * 100)) : 0;
    els.fill.style.width = pct.toFixed(1) + '%';
    els.times.textContent = mmss(p) + ' / ' + mmss(dur);
    const v = r.volume || {};
    els.vol.textContent = (v.effective_percent != null ? v.effective_percent : 100) + '%';
    els.badge.textContent = (v.effective_percent > 100) ? 'BOOST' : '';
    els.badge.hidden = !(v.effective_percent > 100);
    artUrl = d.art_url || '';
    els.art.style.backgroundImage = artUrl ? 'url("' + artUrl.replace(/["\\()]/g, '') + '")' : '';
    els.art.classList.toggle('has-art', !!artUrl);
    return true;
  }

  // progress interpolation only while the panel is actually visible
  function progressTick() {
    if (!active() || root.hidden) return;
    if (playback === 'Playing' && dur > 0) {
      const p = Math.min(dur, interpolated());
      els.fill.style.width = ((p / dur) * 100).toFixed(1) + '%';
      els.times.textContent = mmss(p) + ' / ' + mmss(dur);
    }
  }

  async function render() {
    if (!active()) { clearFrame(); return; }
    if (busy) { schedule(250); return; }
    busy = true; const gen = epoch; let delay = 1000;
    try {
      const needStatus = (Date.now() - lastStatus > 1000) || root.hidden;
      if (needStatus) {
        const r = await rpc('status');
        if (gen !== epoch || !active()) return;
        lastStatus = Date.now();
        applyStatus(r);
        progressTick();
        if (root.hidden) return;
      }
      if (!root.hidden && playback === 'Playing' && visOn) {
        const fr = await rpc('frame');
        if (gen !== epoch || !active()) return;
        delay = drawFrame(fr && fr.frame);
      } else clearFrame();
    } catch (_) { root.hidden = true; clearFrame(); }
    finally { busy = false; schedule(delay); }
  }

  async function transport(cmd) {
    if (!active() || root.hidden) return;
    epoch++; const gen = epoch;
    if (els && (cmd === 'play-pause' || cmd === 'play' || cmd === 'pause')) els.play.disabled = true;
    try { await rpc(cmd); }
    finally {
      if (els) els.play.disabled = false;
      if (gen === epoch) { lastStatus = 0; clearFrame(); schedule(0); }
    }
  }

  /* ---- Extended-volume slider (Quick Settings) -------------------------
   * Same authoritative state as the physical keys and Nuxel Amp.  A request
   * above 100% without consent opens the one-time prompt; enabling requires an
   * authenticated Home call, never this card. */
  function openVolume() {
    if (consentOpen) return;
    consentOpen = true;
    const back = el('div', 'qs-media-consent');
    back.dataset.persistent = '1';
    const box = el('div', 'qs-media-consent-box');
    const head = el('div', 'qs-media-consent-head', 'Media volume');
    const val = el('div', 'qs-media-consent-val', '');
    const slider = el('input', 'qs-media-slider'); slider.type = 'range'; slider.min = '0'; slider.max = '100'; slider.step = '5';
    const hint = el('div', 'qs-media-consent-hint', '');
    const close = el('button', 'qs-media-btn', 'Done'); close.type = 'button';
    box.append(head, val, slider, hint, close);
    back.append(box); document.body.append(back);

    let snap = { volume_percent: 100, effective_percent: 100, extended_volume_authorized: false };
    const paint = (s) => {
      if (!s) return;
      snap = s;
      const ceiling = s.extended_volume_authorized ? 200 : 100;
      slider.max = String(ceiling);
      slider.value = String(Math.min(s.effective_percent != null ? s.effective_percent : 100, ceiling));
      slider.classList.toggle('boost', s.effective_percent > 100);
      val.textContent = (s.effective_percent != null ? s.effective_percent : 100) + '%' + (s.effective_percent > 100 ? '  BOOST' : '');
      hint.textContent = s.extended_volume_authorized ? 'Extended range 0–200% (cyan = normal, amber = boosted)'
        : '0–100%. Press volume-up past 100% to request extended volume.';
    };
    rpc('status').then(r => paint(r && r.volume)).catch(() => {});

    slider.addEventListener('input', async () => {
      const want = Number(slider.value);
      if (want > 100 && snap.extended_volume_authorized !== true) {
        slider.value = '100';
        paint(snap);
        hint.textContent = 'Extended volume needs the one-time consent dialog.';
        return;
      }
      const r = await rpc('volume-set', { percent: want });
      paint(r && r.volume_percent != null ? r : r);
    });
    close.addEventListener('click', async () => { consentOpen = false; back.remove(); epoch++; lastStatus = 0; schedule(0); });
    back.addEventListener('pointerdown', e => { if (e.target === back) { consentOpen = false; back.remove(); epoch++; lastStatus = 0; schedule(0); } });
  }

  els = build();
  const obs = new MutationObserver(() => {
    if (root.hidden) { clearFrame(); return; }
    epoch++; lastStatus = 0; schedule(0);
  });
  obs.observe(root, { attributes: true, attributeFilter: ['hidden'] });
  document.addEventListener('visibilitychange', () => { epoch++; lastStatus = 0; schedule(0); });
  setInterval(progressTick, 1000);

  // Attempts by the legacy QS renderer to re-show a card the owner disabled are
  // neutralised for the lifetime of the page: the authoritative status poll
  // re-hides it on the next tick and this observer re-hides immediately.
  new MutationObserver(() => {
    if (!persistentCardEnabled && !root.hidden) root.hidden = true;
  }).observe(root, { attributes: true, attributeFilter: ['hidden'] });

  render();
})();
