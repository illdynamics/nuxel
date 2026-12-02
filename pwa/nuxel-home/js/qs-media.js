/* Persistent Quick Settings media card (APP-AMP-MULTIMEDIA-05).
 *
 * One non-dismissible "Now playing" card inside the existing Quick Settings
 * notification area.  It is NOT an ordinary .qs-notification-card, so the
 * swipe-to-archive/read gesture handler and any global Clear All never touch it.
 * It is driven by MPRIS through the restricted `lock-controls` bridge namespace
 * (status / frame / play / pause / next / previous).  It hides automatically
 * when the player quits or the owner disables "Show persistent Quick Settings
 * player" in Nuxel Amp settings (surfaced via the Media1 flag).
 */
(function () {
  'use strict';
  const root = document.getElementById('qs-media');
  if (!root || !window.bridge) return;

  let timer = null, busy = false, epoch = 0, lastStatus = 0;
  let playback = 'Unavailable', persistentCardEnabled = true, phase = 0, history = [];
  let canvas = null, ctx = null, visOn = true;

  function build() {
    root.innerHTML = '';
    const card = document.createElement('div');
    card.className = 'qs-media-card';
    card.setAttribute('role', 'group');
    card.setAttribute('aria-label', 'Now playing');
    const head = document.createElement('div'); head.className = 'qs-media-head';
    const id = document.createElement('span'); id.className = 'qs-media-id'; id.textContent = 'Nuxel Amp';
    const title = document.createElement('span'); title.className = 'qs-media-title';
    const controls = document.createElement('div'); controls.className = 'qs-media-controls';
    const prev = document.createElement('button'); prev.type = 'button'; prev.textContent = '‹'; prev.dataset.cmd = 'previous';
    const play = document.createElement('button'); play.type = 'button'; play.textContent = 'Pause'; play.dataset.cmd = 'play-pause';
    const next = document.createElement('button'); next.type = 'button'; next.textContent = '›'; next.dataset.cmd = 'next';
    const vis = document.createElement('button'); vis.type = 'button'; vis.className = 'qs-media-vis'; vis.textContent = 'Visualizer'; vis.dataset.cmd = 'vis';
    canvas = document.createElement('canvas'); canvas.width = 320; canvas.height = 72; canvas.hidden = true; canvas.setAttribute('aria-hidden', 'true');
    ctx = canvas.getContext('2d');
    controls.append(prev, play, next, vis);
    head.append(id, title);
    card.append(head, canvas, controls);
    root.append(card);

    card.addEventListener('pointerdown', e => e.stopPropagation());
    card.addEventListener('pointerup', e => e.stopPropagation());
    card.addEventListener('pointermove', e => e.stopPropagation());
    card.addEventListener('pointercancel', e => e.stopPropagation());
    controls.addEventListener('click', async (e) => {
      const b = e.target && e.target.closest ? e.target.closest('button') : null;
      if (!b || !e.isTrusted) return;
      e.preventDefault(); e.stopPropagation();
      if (b.dataset.cmd === 'vis') { visOn = !visOn; vis.textContent = visOn ? 'Visualizer' : 'Visualizer off'; if (!visOn) clearFrame(); return; }
      await transport(b.dataset.cmd);
    });
    return { id, title, prev, next, play };
  }

  const els = build();

  const active = () => !root.hidden && !document.hidden;
  const rpc = (verb, params) => window.bridge.call('lock-controls', verb, params || {});
  function clearFrame(){ if (canvas) { canvas.hidden = true; history = []; if (ctx) ctx.clearRect(0,0,320,72); } }
  function schedule(d){ clearTimeout(timer); timer = active() ? setTimeout(render, d) : null; }

  function drawFrame(fr) {
    if (!ctx || !visOn || !fr || !fr.available) { clearFrame(); return 1500; }
    if (!Array.isArray(fr.levels) || fr.levels.length !== 24) { clearFrame(); return 1500; }
    const lv = fr.levels.map(v => Math.max(0, Math.min(255, Number(v) || 0)) / 255);
    canvas.hidden = false;
    const w = 320, h = 72;
    ctx.fillStyle = '#02101a'; ctx.fillRect(0, 0, w, h);
    for (let i = 0; i < 24; i++) {
      const v = lv[i];
      const bh = Math.max(0, Math.min(1, v)) * h * 0.9;
      ctx.fillStyle = 'rgba(20,239,255,' + (0.3 + 0.6 * v) + ')';
      ctx.fillRect(i * (w / 24) + 1, h - bh, w / 24 - 2, bh);
    }
    return 110;
  }

  async function render() {
    if (!active()) { clearFrame(); return; }
    if (busy) { schedule(200); return; }
    busy = true; const gen = epoch; let delay = 1500;
    try {
      const needStatus = (Date.now() - lastStatus > 1500) || root.hidden;
      if (needStatus) {
        const r = await rpc('status');
        if (gen !== epoch || !active()) return;
        lastStatus = Date.now();
        persistentCardEnabled = !(r && r.success === true && r.persistent_card_enabled === false);
        playback = (r && r.playback) || 'Unavailable';
        if (!persistentCardEnabled || playback === 'Unavailable') {
          root.hidden = true; clearFrame(); return;
        }
        root.hidden = false;
        els.title.textContent = (r && r.metadata && r.metadata.title) ? r.metadata.title : '';
        const playing = playback === 'Playing';
        els.play.textContent = playing ? 'Pause' : 'Play';
        els.prev.disabled = !(r && r.can_go_previous === true);
        els.next.disabled = !(r && r.can_go_next === true);
      }
      if (!root.hidden && playback === 'Playing') {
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
    try { await rpc(cmd); }
    finally { if (gen === epoch) { lastStatus = 0; clearFrame(); schedule(0); } }
  }

  const obs = new MutationObserver(() => {
    // Re-poll only when the QS panel becomes visible or the section toggles.
    if (root.hidden) { clearFrame(); return; }
    epoch++; lastStatus = 0; schedule(0);
  });
  obs.observe(root, { attributes: true, attributeFilter: ['hidden'] });
  document.addEventListener('visibilitychange', () => { epoch++; lastStatus = 0; schedule(0); });

  render();
})();
