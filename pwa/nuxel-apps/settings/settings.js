// Nuxel Settings (A32)
//
// The real configuration surface of Nuxel.  It is a normal Nuxel registry app
// (id "nuxel-settings") opened inside the launcher's .pwa-frame, so it uses the
// launcher's own design language instead of being a second dashboard.
//
// Backend: window.NuxelHost (in-page) or the parent frame's NuxelHost (inside the
// .pwa-frame iframe) -> nuxel-pwa-host -> the Nuxel services.  Nothing here writes
// a file itself and nothing executes a shell command.
(function () {
  'use strict';

  var HOST = null;
  function host() {
    if (HOST) return HOST;
    HOST = (window.NuxelHost && window.NuxelHost.available) ? window.NuxelHost
         : (window.parent && window.parent !== window && window.parent.NuxelHost) ? window.parent.NuxelHost
         : null;
    return HOST;
  }
  // Same-origin iframe: talk to the parent, which owns the real host channel.
  function call(method, params) {
    var h = host();
    if (h && h.available) return h.call(method, params);
    return new Promise(function (resolve) { resolve({ ok: false, offline: true }); });
  }
  var act = function (action) { return call('system.action', { action: action }); };
  var cfgGet = function (n) { return call('config.get', { name: n }); };
  var cfgSet = function (n, t) { return call('config.set', { name: n, text: t }); };

  // ---------- tabs ----------
  // Deep-linkable tab selection: Quick Settings long-press on the Location
  // tile posts {type:'nuxel:open-settings-tab', tab:'location'} to this frame;
  // the launcher's Settings launch can also carry a #tab-<id> fragment.  Both
  // paths select the same tab the user could click, and a missing tab is
  // ignored (never throws into the host frame).
  function selectTab(id) {
    if (!id) return false;
    var t = document.querySelector('.tab[data-tab="' + String(id).replace(/"/g, '') + '"]');
    if (!t) return false;
    t.click();
    return true;
  }
  document.querySelectorAll('.tab').forEach(function (t) {
    t.addEventListener('click', function () {
      var panel = document.getElementById('tab-' + t.getAttribute('data-tab'));
      if (!panel) return;
      // Keep a visible panel throughout the switch.  WebKitGTK can leave the
      // content blank when the old panel is hidden before the new one is shown.
      panel.classList.add('active');
      t.classList.add('active');
      document.querySelectorAll('.panel.active').forEach(function (x) {
        if (x !== panel) x.classList.remove('active');
      });
      document.querySelectorAll('.tab.active').forEach(function (x) {
        if (x !== t) x.classList.remove('active');
      });
      if (t.dataset.tab === 'location') { try { if (window.NuxelLocationTabRefresh) window.NuxelLocationTabRefresh(); } catch (e) {} }
      try { t.scrollIntoView({ inline: 'center', block: 'nearest', behavior: 'smooth' }); }
      catch (e) { try { t.scrollIntoView(false); } catch (e2) {} }
    });
  });
  window.addEventListener('message', function (ev) {
    var d = ev && ev.data;
    if (!d || typeof d !== 'object') return;
    if (d.type === 'nuxel:open-settings-tab' && d.tab) selectTab(d.tab);
  });
  (function () {
    var m = /(?:^|[#&])tab-([a-z0-9_-]+)/i.exec(String(window.location.hash || '') + '&' + String(window.location.search || ''));
    if (m) selectTab(m[1]);
  })();
  // ---------- power tab (battery modes + power menu) ----------
  // The table and the profiles are the SAME documents the hardware menu and
  // nuxel-power-diag.sh read.  A click asks the host for the logical action; the
  // host/manager then applies the reboot gate or the host action, and only the
  // returned verdict is shown (never an invented success).
  var POWER = { menu: null, policy: null, active: 'balanced' };
  function renderPowerModes() {
    var box = document.getElementById('pm-modes');
    if (!box) return;
    box.innerHTML = '';
    var list = (POWER.policy && POWER.policy.list) || {};
    Object.keys(list).forEach(function (id) {
      var m = list[id] || {};
      var b = document.createElement('button');
      b.type = 'button';
      b.dataset.mode = id;
      if (id === POWER.active) b.classList.add('primary');
      b.textContent = (m.label || id);
      b.title = m.summary || '';
      b.addEventListener('click', function () {
        var st = document.getElementById('pm-mode-status');
        if (st) st.textContent = 'applying ' + id + '…';
        call('power.apply-profile', { mode: id }).then(function (r) {
          if (!st) return;
          if (r && r.offline) { st.textContent = 'host unavailable — profile NOT applied'; return; }
          if (r && r.ok === false) { st.textContent = 'refused: ' + (r.error || r.reason || 'unknown'); return; }
          POWER.active = id;
          renderPowerModes();
          st.textContent = 'profile ' + id + ' applied and persisted';
        });
      });
      box.appendChild(b);
    });
  }
  function renderPowerMenu() {
    var box = document.getElementById('pm-entries');
    if (!box || !POWER.menu) return;
    box.innerHTML = '';
    (POWER.menu.entries || []).forEach(function (e) {
      var b = document.createElement('button');
      b.type = 'button';
      b.dataset.entry = e.id;
      b.textContent = e.label || e.id;
      if (!e.trigger_allowed) { b.disabled = true; b.title = e.refusal_reason || 'refused'; }
      b.addEventListener('click', function () {
        var out = document.getElementById('pm-result');
        if (!e.trigger_allowed) { if (out) out.textContent = (e.label || e.id) + ' refused: ' + (e.refusal_reason || 'policy'); return; }
        if (out) out.textContent = (e.label || e.id) + '…';
        // The Settings surface talks to the SAME host action names the hardware
        // menu dispatches; restart/poweroff are executed by the button manager.
        act(e.action).then(function (r) {
          if (!out) return;
          out.textContent = (r && r.offline) ? 'host unavailable — no action taken'
            : (r && r.ok === false) ? ((e.label || e.id) + ' refused: ' + (r.error || r.reason || 'unknown'))
            : ((e.label || e.id) + (r && r.pending ? ' requested' : ' done'));
        });
      });
      box.appendChild(b);
    });
  }
  function loadPower() {
    return Promise.all([
      call('config.get', { name: 'power-menu', path: '/etc/nuxel/power/power-menu.json' }),
      call('config.get', { name: 'power', path: '/etc/nuxel/power/power.json' })
    ]).then(function (r) {
      var menuRes = r[0] || {}, polRes = r[1] || {};
      if (typeof menuRes.text === 'string' && menuRes.text) {
        try { POWER.menu = JSON.parse(menuRes.text); } catch (e) { POWER.menu = null; }
      }
      if (typeof polRes.text === 'string' && polRes.text) {
        try { var p = JSON.parse(polRes.text); if (p && p.profiles && p.profiles.list) POWER.policy = { default: p.profiles.default, list: p.profiles.list }; } catch (e) {}
      }
      if (POWER.policy && POWER.policy.default) POWER.active = POWER.policy.default;
      renderPowerModes();
      renderPowerMenu();
    });
  }
  document.querySelectorAll('.tab').forEach(function (t) {
    if (t.dataset.tab === 'power') t.addEventListener('click', function () { loadPower(); });
  });
  loadPower();

  var closeBtn = document.getElementById('close');
  if (closeBtn) closeBtn.addEventListener('click', function () {
    var f = window.frameElement;
    if (!f) return;
    var closedByLauncher = false;
    try {
      if (window.parent !== window && window.parent.NuxelLauncherClose) {
        window.parent.NuxelLauncherClose();
        closedByLauncher = true;
      }
    } catch (e) { /* cross-origin parent: fall through */ }
    if (!closedByLauncher && f.parentNode) f.parentNode.removeChild(f);
  });

  // ---------- shared config documents ----------
  var DEFAULT_ZONES = {
    schema_version: 1, zones: 10,
    profiles: {
      s10plus: { portrait: [9, 10], landscape_left: [], landscape_right: [] },
      pixel_center: { portrait: [5, 6], landscape_left: [], landscape_right: [] },
      none: { portrait: [], landscape_left: [], landscape_right: [] },
      left_camera: { portrait: [1, 2], landscape_left: [1, 2], landscape_right: [9, 10] },
      right_camera: { portrait: [9, 10], landscape_left: [9, 10], landscape_right: [1, 2] }
    },
    padding_dp: 6, profile: 'auto', orientation: 'portrait',
    custom: { portrait: [], landscape_left: [], landscape_right: [] }
  };
  var DEFAULT_BUTTONS = {
    schema_version: 1,
    bixby_short: 'open-terminal', bixby_long: 'disabled',
    power_short: 'screen-toggle', power_long: 'power-menu',
    volume_up: 'volume-up', volume_down: 'volume-down'
  };

  var zonesDoc = null;
  var WORK = { zones: [], orientation: 'portrait', padding: 6, profile: 'none' };

  function parse(text, dflt) {
    try { var o = JSON.parse(text); return (o && typeof o === 'object') ? o : JSON.parse(JSON.stringify(dflt)); }
    catch (e) { return JSON.parse(JSON.stringify(dflt)); }
  }

  // ---------- ten-zone editor ----------
  function zonesForOrientation(doc, profile, orientation) {
    var alias = { center_camera: 'pixel_center', pixel_center: 'pixel_center' }[profile] || profile;
    if (alias === 'custom') return (doc.custom && doc.custom[orientation]) || [];
    var p = doc.profiles[alias] || doc.profiles.none;
    return (p && p[orientation]) || [];
  }

  function renderZones() {
    var box = document.getElementById('zones');
    box.innerHTML = '';
    for (var i = 1; i <= 10; i++) {
      var b = document.createElement('button');
      b.className = 'zone' + (WORK.zones.indexOf(i) >= 0 ? ' blocked' : '');
      b.dataset.zone = String(i);
      b.textContent = String(i);
      b.addEventListener('click', function (ev) {
        var z = Number(ev.currentTarget.dataset.zone);
        var idx = WORK.zones.indexOf(z);
        if (idx >= 0) WORK.zones.splice(idx, 1); else WORK.zones.push(z);
        WORK.zones.sort(function (a, b) { return a - b; });
        WORK.profile = 'custom';
        document.getElementById('preset').value = 'custom';
        renderZones();
        previewLayout();
      });
      box.appendChild(b);
    }
  }

  function renderPreviewZones() {
    var wrap = document.getElementById('preview-zones');
    wrap.innerHTML = '';
    for (var i = 1; i <= 10; i++) {
      var s = document.createElement('span');
      if (WORK.zones.indexOf(i) >= 0) s.className = 'blocked';
      s.textContent = String(i);
      wrap.appendChild(s);
    }
  }

  // The preview reuses the LAUNCHER's own layout engine when available (same
  // document OR the parent frame), so what the user sees here is what the real
  // status bar does.
  function layoutEngine() {
    if (window.NuxelSafeZones) return window.NuxelSafeZones;
    try { if (window.parent && window.parent.NuxelSafeZones) return window.parent.NuxelSafeZones; } catch (e) {}
    return null;
  }

  function previewLayout() {
    renderPreviewZones();
    var engine = layoutEngine();
    var bar = document.getElementById('preview-bar');
    var w = bar.clientWidth || 320;
    if (!engine) {
      // No launcher engine reachable (Settings opened outside Nuxel Home).  The
      // editor shows the zone strip and says the placement preview is unavailable
      // instead of running a SECOND copy of the placement arithmetic: a duplicate
      // model is how a preview starts disagreeing with the real status bar (the
      // A32 copy still pushed the right cluster off the panel for zones 9,10).
      document.getElementById('preview-report').textContent =
        'blocked zones: [' + WORK.zones.join(', ') + ']  padding: ' + WORK.padding + ' dp\n' +
        'placement preview needs the launcher safe-zone engine (open Settings from Nuxel Home)';
      return;
    }
    engine.padding(WORK.padding);
    engine.previewZones(WORK.zones, WORK.orientation, 'custom');   // drives the REAL bar
    var report = JSON.stringify(engine.applyLayout(), null, 1);
    // The preview strip below mirrors the real bar with the SAME planner
    // (engine.planCluster), bar-relative so the strip's own coordinates are used.
    var ivals = engine.blockedIntervals(w);
    var ALIGN = { 'status-left': 'start', 'status-center': 'center', 'status-right': 'end' };
    ['status-left', 'status-center', 'status-right'].forEach(function (cls) {
      var el = bar.querySelector('.' + cls);
      if (!el) return;
      el.style.transform = '';          // reset BEFORE measuring (no compounding shift)
      el.classList.remove('moved');
      var r = el.getBoundingClientRect(), br = bar.getBoundingClientRect();
      var natural = { left: r.left - br.left, right: r.right - br.left, width: r.width };
      var plan = engine.planCluster(natural, ALIGN[cls], ivals, w);
      if (plan && plan.shift) {
        el.style.transform = 'translateX(' + plan.shift + 'px)';
        el.classList.add('moved');
      }
    });
    document.getElementById('preview-report').textContent =
      'blocked zones: [' + WORK.zones.join(', ') + ']  padding: ' + WORK.padding + ' dp\n' + report;
  }

  function loadZonesDoc() {
    return cfgGet('statusbar-safezones').then(function (res) {
      zonesDoc = (res && res.ok && res.text) ? parse(res.text, DEFAULT_ZONES) : parse(null, DEFAULT_ZONES);
      var engine = layoutEngine();
      var profile = zonesDoc.profile && zonesDoc.profile !== 'auto' ? zonesDoc.profile
                  : (engine && engine.deviceProfile ? engine.deviceProfile() : 'none');
      WORK.profile = profile;
      WORK.orientation = zonesDoc.orientation || 'portrait';
      WORK.padding = typeof zonesDoc.padding_dp === 'number' ? zonesDoc.padding_dp : 6;
      WORK.zones = zonesForOrientation(zonesDoc, profile, WORK.orientation).slice();
      var sel = document.getElementById('preset');
      if (['none', 'right_camera', 'center_camera', 'left_camera', 'custom'].indexOf(profile) >= 0) sel.value = profile;
      else sel.value = (profile === 's10plus' || profile === 'pixel_center') ? 'custom' : 'none';
      document.getElementById('orientation').value = WORK.orientation;
      document.getElementById('padding').value = String(WORK.padding);
      document.getElementById('padding-val').textContent = WORK.padding + ' dp';
      renderZones();
      previewLayout();
      return zonesDoc;
    });
  }

  document.getElementById('preset').addEventListener('change', function (e) {
    WORK.profile = e.target.value;
    WORK.zones = zonesForOrientation(zonesDoc || DEFAULT_ZONES, WORK.profile, WORK.orientation).slice();
    renderZones();
    previewLayout();
  });
  document.getElementById('orientation').addEventListener('change', function (e) {
    WORK.orientation = e.target.value;
    WORK.zones = zonesForOrientation(zonesDoc || DEFAULT_ZONES, WORK.profile, WORK.orientation).slice();
    renderZones();
    previewLayout();
  });
  document.getElementById('padding').addEventListener('input', function (e) {
    WORK.padding = Number(e.target.value);
    document.getElementById('padding-val').textContent = WORK.padding + ' dp';
    previewLayout();
  });
  document.getElementById('apply-zones').addEventListener('click', function () {
    var engine = layoutEngine();
    if (engine) engine.previewZones(WORK.zones, WORK.orientation, 'custom');
    previewLayout();
    document.getElementById('save-zones').textContent = 'Save (unsaved preview)';
  });
  document.getElementById('cancel-zones').addEventListener('click', function () {
    var engine = layoutEngine();
    if (engine) engine.cancelPreview();
    loadZonesDoc();
  });
  document.getElementById('save-zones').addEventListener('click', function () {
    var doc = zonesDoc || JSON.parse(JSON.stringify(DEFAULT_ZONES));
    doc.profile = WORK.profile === 'custom' ? 'custom' : WORK.profile;
    doc.orientation = WORK.orientation;
    doc.padding_dp = WORK.padding;
    doc.custom = doc.custom || { portrait: [], landscape_left: [], landscape_right: [] };
    if (WORK.profile === 'custom') {
      doc.custom[WORK.orientation] = WORK.zones.slice();
    } else {
      var alias = WORK.profile;
      doc.profiles[alias] = doc.profiles[alias] || {};
      doc.profiles[alias][WORK.orientation] = WORK.zones.slice();
    }
    cfgSet('statusbar-safezones', JSON.stringify(doc, null, 2)).then(function (res) {
      var engine = layoutEngine();
      if (engine) {
        engine.cancelPreview();
        engine.load(function () { engine.applyLayout(); });
      }
      document.getElementById('preview-report').textContent =
        (res && res.ok) ? 'saved to /etc/nuxel/display/statusbar-safezones.json (no reboot needed)'
                        : 'NOT saved: launcher host unavailable (offline fallback only)';
    });
  });

  // ---------- buttons & gestures ----------
  var ACTION_CHOICES = [
    ['open-terminal', 'Terminal (default)'],
    ['home', 'Home'], ['search', 'Search'], ['settings', 'Settings'],
    ['screen-toggle', 'Screen on/off'], ['volume-up', 'Volume up'], ['volume-down', 'Volume down'],
    ['volume-mute', 'Mute'], ['disabled', 'Disabled']
  ];
  function appChoices() {
    var out = [];
    try {
      var reg = (window.parent && window.parent.appRegistry) || window.appRegistry;
      if (reg && reg.getAllApps) out = reg.getAllApps().map(function (a) { return ['app:' + a.id, a.name + ' (' + a.id + ')']; });
    } catch (e) {}
    return out;
  }
  function fillSelect(id, value) {
    var sel = document.getElementById(id);
    sel.innerHTML = '';
    ACTION_CHOICES.concat(appChoices()).forEach(function (pair) {
      var o = document.createElement('option');
      o.value = pair[0]; o.textContent = pair[1];
      sel.appendChild(o);
    });
    if (value && !Array.prototype.some.call(sel.options, function (o) { return o.value === value; })) {
      var o2 = document.createElement('option'); o2.value = value; o2.textContent = value + ' (custom)';
      sel.appendChild(o2);
    }
    if (value) sel.value = value;
  }
  var buttonsDoc = null;
  function loadButtons() {
    return cfgGet('buttons').then(function (res) {
      buttonsDoc = (res && res.ok && res.text) ? parse(res.text, DEFAULT_BUTTONS) : JSON.parse(JSON.stringify(DEFAULT_BUTTONS));
      if (buttonsDoc.mappings && typeof buttonsDoc.mappings === 'object') {
        buttonsDoc = Object.assign({}, DEFAULT_BUTTONS, {
          bixby_short: buttonsDoc.mappings.bixby && buttonsDoc.mappings.bixby.short,
          bixby_long: buttonsDoc.mappings.bixby && buttonsDoc.mappings.bixby.long,
          power_short: buttonsDoc.mappings.power && buttonsDoc.mappings.power.short,
          power_long: buttonsDoc.mappings.power && buttonsDoc.mappings.power.long,
          volume_up: buttonsDoc.mappings.volume_up, volume_down: buttonsDoc.mappings.volume_down
        });
      }
      // migrate the legacy nested layout once, so old customisations survive
      if (buttonsDoc.mappings) delete buttonsDoc.mappings;
      fillSelect('bixby-short', buttonsDoc.bixby_short || 'open-terminal');
      fillSelect('bixby-long', buttonsDoc.bixby_long || 'disabled');
      fillSelect('power-short', buttonsDoc.power_short || 'screen-toggle');
      fillSelect('power-long', buttonsDoc.power_long || 'power-menu');
      fillSelect('vol-up', buttonsDoc.volume_up || 'volume-up');
      fillSelect('vol-down', buttonsDoc.volume_down || 'volume-down');
    });
  }
  document.getElementById('save-buttons').addEventListener('click', function () {
    var doc = buttonsDoc || JSON.parse(JSON.stringify(DEFAULT_BUTTONS));
    doc.schema_version = 1;
    doc.bixby_short = document.getElementById('bixby-short').value;
    doc.bixby_long = document.getElementById('bixby-long').value;
    doc.power_short = document.getElementById('power-short').value;
    doc.power_long = document.getElementById('power-long').value;
    doc.volume_up = document.getElementById('vol-up').value;
    doc.volume_down = document.getElementById('vol-down').value;
    delete doc.mappings;
    cfgSet('buttons', JSON.stringify(doc, null, 2)).then(function (res) {
      document.getElementById('buttons-report').textContent =
        (res && res.ok) ? 'saved to /etc/nuxel/input/buttons.json — the button manager reloads it within 1 s'
                        : 'NOT saved: launcher host unavailable';
    });
  });
  document.getElementById('reload-buttons').addEventListener('click', function () { loadButtons(); });

  // ---------- display / sound actions ----------
  document.querySelectorAll('[data-action]').forEach(function (b) {
    b.addEventListener('click', function () { act(b.dataset.action); setTimeout(refreshDev, 400); });
  });

  // ---------- haptics (real Samsung timed_output service) ----------
  var HAPTICS_NAME = 'haptics';
  var HAPTICS_DEFAULTS = {
    schema_version: 1, enabled: true, touch_feedback: true, scroll_feedback: true,
    navigation_feedback: true, long_press_feedback: true, intensity_percent: 30,
    tap_ms: 12, scroll_ms: 6, long_press_ms: 25
  };
  function hapticsDoc() { return cfgGet(HAPTICS_NAME).then(function (res) {
    return Object.assign({}, HAPTICS_DEFAULTS, (res && res.ok && res.text) ? parse(res.text, {}) : {});
  }, function () { return Object.assign({}, HAPTICS_DEFAULTS); }); }
  function hapticValue(id, suffix) { document.getElementById(id + suffix).textContent = document.getElementById(id).value + (suffix.indexOf('ms') >= 0 ? ' ms' : '%'); }
  function renderHaptics(doc) {
    // The haptics card is optional in the current Settings shell.  Render it
    // only when its nodes exist; a missing optional card must not abort the
    // rest of Settings (Location/Maps diagnostics included).
    if (!document.getElementById('haptics-enabled') || !document.getElementById('haptics-state')) return Promise.resolve();
    var map = [['haptics-enabled','enabled'], ['haptics-touch','touch_feedback'], ['haptics-scroll','scroll_feedback'], ['haptics-navigation','navigation_feedback'], ['haptics-long','long_press_feedback']];
    map.forEach(function (p) { var el = document.getElementById(p[0]); if (el) el.checked = !!doc[p[1]]; });
    [['haptics-intensity','intensity_percent'], ['haptics-tap-ms','tap_ms'], ['haptics-scroll-ms','scroll_ms'], ['haptics-long-ms','long_press_ms']].forEach(function (p) { var el = document.getElementById(p[0]); if (el) el.value = doc[p[1]]; });
    hapticValue('haptics-intensity','-val'); hapticValue('haptics-tap-ms','-val'); hapticValue('haptics-scroll-ms','-val'); hapticValue('haptics-long-ms','-val');
    return call('status.read', { name: 'haptics-state' }).then(function (r) {
      var state = (r && r.ok && r.text) ? r.text.trim() : 'service unavailable';
      document.getElementById('haptics-state').textContent = state;
      var amplitude = /amplitude_supported=1/.test(state);
      var intensity = document.getElementById('haptics-intensity');
      var intensityRow = document.getElementById('haptics-intensity-row');
      if (intensity) intensity.disabled = !amplitude;
      if (intensityRow) intensityRow.classList.toggle('disabled', !amplitude);
      var cap = document.getElementById('haptics-capability');
      if (cap) cap.textContent = amplitude ? 'Samsung timed_output vibrator; hardware amplitude control is available.' : 'Vibration duration is available; this kernel did not report adjustable hardware amplitude.';
    });
  }
  function saveHaptics() {
    return hapticsDoc().then(function (doc) {
      doc.enabled = document.getElementById('haptics-enabled').checked;
      doc.touch_feedback = document.getElementById('haptics-touch').checked;
      doc.scroll_feedback = document.getElementById('haptics-scroll').checked;
      doc.navigation_feedback = document.getElementById('haptics-navigation').checked;
      doc.long_press_feedback = document.getElementById('haptics-long').checked;
      doc.intensity_percent = Number(document.getElementById('haptics-intensity').value);
      doc.tap_ms = Number(document.getElementById('haptics-tap-ms').value);
      doc.scroll_ms = Number(document.getElementById('haptics-scroll-ms').value);
      doc.long_press_ms = Number(document.getElementById('haptics-long-ms').value);
      doc.updated_at = Date.now(); doc.set_by = 'user';
      return cfgSet(HAPTICS_NAME, JSON.stringify(doc, null, 2) + '\n').then(function (r) { return renderHaptics(doc).then(function () { return r; }); });
    });
  }
  ['haptics-enabled','haptics-touch','haptics-scroll','haptics-navigation','haptics-long'].forEach(function (id) { var el = document.getElementById(id); if (el) el.addEventListener('change', saveHaptics); });
  [['haptics-intensity','-val'],['haptics-tap-ms','-val'],['haptics-scroll-ms','-val'],['haptics-long-ms','-val']].forEach(function (p) { var el = document.getElementById(p[0]); if (!el) return; el.addEventListener('input', function () { hapticValue(p[0], p[1]); }); el.addEventListener('change', saveHaptics); });
  var hapticsTest = document.getElementById('haptics-test');
  if (hapticsTest) hapticsTest.addEventListener('click', function () { saveHaptics().then(function (r) { if (r && r.ok) return act('haptics-test'); }); });
  var hapticsReset = document.getElementById('haptics-reset');
  if (hapticsReset) hapticsReset.addEventListener('click', function () { cfgSet(HAPTICS_NAME, JSON.stringify(HAPTICS_DEFAULTS, null, 2) + '\n').then(function () { renderHaptics(HAPTICS_DEFAULTS); }); });

  // ---------- status bar icon visibility (PWNAGE-52000) ----------
  (function statusBarIcons() {
    var api = window.NuxelStatusBarIcons;
    var list = document.getElementById('statusbar-icon-list');
    var report = document.getElementById('statusbar-icons-state');
    if (!api || !list) return;
    var doc = null;
    var draft = null;
    function render() {
      list.textContent = '';
      api.DEFS.forEach(function (def) {
        var row = document.createElement('label');
        row.className = 'statusbar-icon-row';
        var cb = document.createElement('input');
        cb.type = 'checkbox';
        cb.checked = draft.icons[def.id] !== false;
        cb.setAttribute('aria-label', def.label);
        cb.addEventListener('change', function () {
          draft.icons[def.id] = cb.checked;
          report.textContent = 'Unsaved changes. Use Save to persist; Live preview applies temporarily to the running Home bar.';
        });
        var name = document.createElement('span');
        name.textContent = def.label;
        var cap = document.createElement('span');
        cap.className = 'cap';
        cap.textContent = def.core ? 'core' : 'contextual';
        row.appendChild(cb); row.appendChild(name); row.appendChild(cap);
        list.appendChild(row);
      });
    }
    function load() {
      api.load().then(function (d) {
        doc = d; draft = api.normalize(d);
        render();
        report.textContent = 'Loaded ' + Object.keys(draft.icons).length + ' icon preferences from ' +
          '/etc/nuxel/display/statusbar-icons.json (missing keys use defaults).';
      });
    }
    function notifyLauncher(applyStorage) {
      try {
        var p = window.parent;
        if (p && p.NuxelStatusBar) {
          p.NuxelStatusBar.iconPrefs = api.normalize(draft);
          p.NuxelStatusBar._applyIconPreferences();
          p.NuxelStatusBar._applySafeZones();
        }
      } catch (e) { /* live preview is best-effort; persistence is authoritative */ }
      try {
        document.dispatchEvent(new CustomEvent('nuxel:statusbar-icons-changed', { detail: api.normalize(draft) }));
      } catch (e) {}
      if (applyStorage) {
        try { localStorage.setItem('nuxel.statusbarIcons', JSON.stringify(draft, null, 2)); } catch (e) {}
      }
    }
    var save = document.getElementById('statusbar-icons-save');
    if (save) save.addEventListener('click', function () {
      api.save(draft).then(function (r) {
        doc = r.doc;
        report.textContent = r.ok
          ? 'Saved to /etc/nuxel/display/statusbar-icons.json. The running status bar rehydrates provider state now; no radio or service was changed.'
          : 'NOT saved durably: ' + (r.error || 'launcher host unavailable') + '. The live preview was applied for this session only.';
        notifyLauncher(true);
      });
    });
    var defaults = document.getElementById('statusbar-icons-defaults');
    if (defaults) defaults.addEventListener('click', function () {
      draft = api.defaults();
      render();
      report.textContent = 'Defaults selected (every icon visible). Press Save to persist.';
    });
    var preview = document.getElementById('statusbar-icons-preview');
    if (preview) preview.addEventListener('click', function () {
      notifyLauncher(false);
      report.textContent = 'Live preview applied to the visible status bar. Provider OFF/unsupported icons still stay hidden.';
    });
    load();
  })();

  // ---------- developer status ----------
  function statusLine(name) {
    return call('status.read', { name: name }).then(function (res) {
      var t = (res && res.ok && res.text) ? res.text.trim() : '(unavailable)';
      return name + ': ' + t;
    });
  }
  function refreshDev() {
    // PWNAGE-52000: Developer diagnostics own ONLY dev-state/dev-input.  The
    // old code wrote the fourth status line into the duplicate `display-state`
    // id (the Screen panel) whenever this 4 s refresh ran, which also made the
    // external-display panel look frozen.  Graphics and connector cards have
    // independent elements and independent refresh paths.
    Promise.all(['wlfb-state', 'launcher-state', 'anim-state', 'display-state', 'touch-arm-state']
      .map(statusLine)).then(function (lines) {
        document.getElementById('dev-state').textContent = lines.join('\n\n');
        // The Screen card owns its own id and shows the real display-bridge
        // state.  It must never be the Developer diagnostics dump.
        var screen = document.getElementById('screen-state');
        if (screen) screen.textContent = lines[0];
      });
    Promise.all([['volume', 'Volume OSD'], ['touch-arm-state', 'Touch arming']].map(function (p) {
      return call('status.read', { name: p[0] }).then(function (r) {
        return p[1] + ': ' + ((r && r.ok && r.text) ? r.text.trim() : '(unavailable)');
      });
    })).then(function (l) { document.getElementById('dev-input').textContent = l.join('\n'); });
    // Volume/mute state now comes from the real ALSA hardware provider
    // (hardware-settings.js owns #volume-state); the native OSD JSON is no
    // longer written over the same element, so the two cannot disagree.
  }
  document.getElementById('refresh-dev').addEventListener('click', refreshDev);

  // ---------- verbose boot (briq-02b) ----------
  // The SAME durable document `nuxelctl verbose-boot on|off` writes and
  // nuxel-verbose-boot.service reads: /etc/nuxel/boot/verbose-boot.json (through
  // the host's config channel, which is an atomic same-directory rename).  The
  // write MERGES into the loaded document, so a key this revision does not know
  // about survives - an upgrade or a newer/older launcher never clobbers the
  // operator's choice.
  var VERBOSE_NAME = 'verbose-boot';
  function verboseDoc() {
    return cfgGet(VERBOSE_NAME).then(function (res) {
      if (res && res.ok && res.text) {
        try { var d = JSON.parse(res.text); if (d && typeof d === 'object') return d; } catch (e) {}
      }
      return {};
    }, function () { return {}; });
  }
  // The three boot-diagnostics controls, their legal values and the one
  // precedence rule.  Kept next to the panel so the UI cannot invent a value the
  // console / the boot-time consumer would reject.
  var ANIMATION_MODES = ['standard', 'short', 'off'];
  var VERBOSITY_MIN = 0, VERBOSITY_MAX = 3;
  function animationMode(doc) {
    var m = String((doc && doc.animation_mode) || 'standard').toLowerCase();
    return ANIMATION_MODES.indexOf(m) >= 0 ? m : 'standard';
  }
  function verbosityLevel(doc) {
    var n = parseInt((doc && doc.verbosity_level), 10);
    if (isNaN(n) || n < VERBOSITY_MIN || n > VERBOSITY_MAX) return 1;
    return n;
  }
  // The precedence rule as the boot-time consumer implements it
  // (tools/s10plus/a33/nuxel-verbose-boot.py): off > short > verbose_boot > standard.
  function effectiveAnimation(doc) {
    var mode = animationMode(doc);
    if (mode === 'off') return { mode: 'off', reason: 'animation_mode_off' };
    if (mode === 'short') return { mode: 'short', reason: 'animation_mode_short' };
    if (doc && doc.verbose_boot) return { mode: 'short', reason: 'verbose_boot_requested' };
    return { mode: 'standard', reason: 'standard' };
  }

  function loadBoot() {
    var state = document.getElementById('verbose-boot-state');
    var toggle = document.getElementById('verbose-boot-toggle');
    var animSel = document.getElementById('animation-mode');
    var verbSel = document.getElementById('verbosity-level');
    var eff = document.getElementById('boot-effective');
    var override = document.getElementById('verbose-boot-override');
    if (!state || !toggle) return Promise.resolve();
    return verboseDoc().then(function (doc) {
      toggle.checked = !!doc.verbose_boot;
      if (animSel) animSel.value = animationMode(doc);
      if (verbSel) verbSel.value = String(verbosityLevel(doc));
      var policy = effectiveAnimation(doc);
      return call('status.read', { name: 'verbose-boot-state' }).then(function (res) {
        var bootState = (res && res.ok && res.text) ? res.text.trim() : '';
        var lines = [
          'verbose_boot: ' + (doc.verbose_boot ? 'ON — applies from the NEXT boot' : 'off (default)'),
          'animation_mode: ' + animationMode(doc) + ' → effective ' + policy.mode + ' (' + policy.reason + ')',
          'verbosity_level: ' + verbosityLevel(doc),
          'stored in: /etc/nuxel/boot/verbose-boot.json',
          'set_by: ' + (doc.set_by || 'default') + '   schema_version: ' + (doc.schema_version || 1)
        ];
        if (doc.migrated_from) lines.push('migrated_from: ' + doc.migrated_from);
        if (bootState) lines.push('this boot: ' + bootState.split('\n').join(' | '));
        else lines.push('this boot: (nuxel-verbose-boot has not reported yet)');
        state.textContent = lines.join('\n');
        if (eff) {
          eff.textContent = 'Next boot will ' + (policy.mode === 'standard'
            ? 'play the full 192-frame / 24 fps animation and then hand over to the launcher'
            : 'hand over without the full animation') + ' — reason ' + policy.reason + '. '
            + (doc.verbose_boot ? 'The boot log WILL be shown on the glass. ' : 'The boot log will NOT be shown. ')
            + 'Verbosity ' + verbosityLevel(doc) + ' (' + verbosityLabel(verbosityLevel(doc)) + ').';
        }
        var supported = /OVERRIDE_CAPABILITY=supported/.test(bootState);
        override.textContent = supported
          ? 'One-time Bixby-hold override: available on the installed early boot stage.'
          : 'One-time Bixby-hold override: BOOT_UPDATE_REQUIRED — the installed early boot stage ' +
            'cannot read the Bixby key state, so the override is refused with a kernel marker ' +
            '(NUXEL_VERBOSE_BOOT_OVERRIDE_REFUSED) rather than faked behind this switch. ' +
            'Userspace fallback: turn Verbose boot on here (or "nuxelctl verbose-boot on"), which ' +
            'needs no BOOT partition write.';
      });
    });
  }
  function verbosityLabel(n) {
    return { 0: 'quiet (markers only)', 1: 'normal', 2: 'verbose (per-stage)', 3: 'debug' }[n] || 'normal';
  }
  // One write for the whole panel: the three controls are stored in ONE document,
  // so a single failed write cannot leave them disagreeing with the file.  The
  // write MERGES into the loaded document, preserving keys this revision does not
  // know about (an upgrade or a downgrade never clobbers the operator's choice).
  function saveBoot() {
    var toggle = document.getElementById('verbose-boot-toggle');
    var animSel = document.getElementById('animation-mode');
    var verbSel = document.getElementById('verbosity-level');
    var btn = document.getElementById('save-boot');
    if (!toggle || !animSel || !verbSel) return Promise.resolve();
    var want = {
      verbose_boot: !!toggle.checked,
      animation_mode: animationMode({ animation_mode: animSel.value }),
      verbosity_level: verbosityLevel({ verbosity_level: verbSel.value })
    };
    if (btn) btn.disabled = true;
    return verboseDoc().then(function (doc) {
      doc.schema_version = doc.schema_version || 1;
      doc.verbose_boot = want.verbose_boot;
      doc.animation_mode = want.animation_mode;
      doc.verbosity_level = want.verbosity_level;
      doc.set_by = 'user';
      doc.updated_at = Date.now();
      return cfgSet(VERBOSE_NAME, JSON.stringify(doc, null, 2) + '\n');
    }).then(function (res) {
      if (btn) btn.disabled = false;
      if (!res || !res.ok) {
        // Never leave the panel lying about what is stored: put the controls back.
        return loadBoot().then(function () {
          document.getElementById('verbose-boot-state').textContent =
            'save failed — nothing was changed (no host channel?)\nwanted: ' + JSON.stringify(want);
        });
      }
      return loadBoot();
    }, function () {
      if (btn) btn.disabled = false;
      return loadBoot().then(function () {
        document.getElementById('verbose-boot-state').textContent =
          'save failed — nothing was changed';
      });
    });
  }
  if (document.getElementById('save-boot')) {
    document.getElementById('save-boot').addEventListener('click', saveBoot);
  }
  if (document.getElementById('verbose-boot-toggle')) {
    document.getElementById('verbose-boot-toggle').addEventListener('change', function () {
      var el = this;
      var want = !!el.checked;
      el.disabled = true;
      verboseDoc().then(function (doc) {
        doc.schema_version = doc.schema_version || 1;
        doc.verbose_boot = want;
        doc.set_by = 'user';
        doc.updated_at = Date.now();
        return cfgSet(VERBOSE_NAME, JSON.stringify(doc, null, 2) + '\n');
      }).then(function (res) {
        el.disabled = false;
        if (!res || !res.ok) {
          el.checked = !want;   // never leave the switch lying about what is stored
          document.getElementById('verbose-boot-state').textContent =
            'save failed — the setting was NOT changed (no host channel?)\nwanted verbose_boot=' + want;
        }
        return loadBoot();
      }, function () {
        el.disabled = false;
        el.checked = !want;
        document.getElementById('verbose-boot-state').textContent =
          'save failed — the setting was NOT changed';
      });
    });
  }
  if (document.getElementById('reload-boot')) {
    document.getElementById('reload-boot').addEventListener('click', function () { loadBoot(); });
  }

  // ---------- screen rotation (A49) ----------
  // One source of truth: nuxel-orientationd, reached through the shared bridge
  // (home document owns it in the VM build). The seven modes below mirror the
  // daemon; the authoritative list is the orientation.modes RPC response.
  var ROTATE_MODES = [
    ['auto', 'Auto (FULL)'], ['auto-portrait', 'Auto (PT)'], ['auto-landscape', 'Auto (LS)'],
    ['portrait', 'Locked (PT)'], ['landscape', 'Locked (LS)'],
    ['reverse-portrait', 'Locked (RPT)'], ['reverse-landscape', 'Locked (RLS)']
  ];
  function orientationBridge() {
    try {
      if (window.bridge && window.bridge.call) return window.bridge;
      if (window.parent && window.parent !== window && window.parent.bridge && window.parent.bridge.call) return window.parent.bridge;
      if (window.NuxelBridge && window.NuxelBridge.call) return window.NuxelBridge;
    } catch (e) { /* cross-origin parent */ }
    return null;
  }
  function orientationCall(verb, params) {
    var b = orientationBridge();
    if (!b) return Promise.resolve({ success: false, offline: true, error: 'bridge unavailable' });
    try { return b.call('orientation', verb, params || {}); }
    catch (e) { return Promise.resolve({ success: false, offline: true, error: String(e && e.message || e) }); }
  }
  var rotationBlock = document.getElementById('orientation-modes');
  var rotationState = document.getElementById('orientation-state');
  var rotationHint = document.getElementById('orientation-hint');
  function renderRotationModes(current) {
    if (!rotationBlock) return;
    rotationBlock.replaceChildren();
    ROTATE_MODES.forEach(function (entry) {
      var id = entry[0], label = entry[1];
      var wrap = document.createElement('label');
      wrap.className = 'radio';
      var input = document.createElement('input');
      input.type = 'radio';
      input.name = 'orientation-mode';
      input.value = id;
      if (id === current) input.checked = true;
      input.addEventListener('change', function () {
        if (!input.checked) return;
        rotationState.textContent = 'Applying ' + label + '…';
        orientationCall('set', { mode: id }).then(function (res) {
          var display = (res && (res.display || res.compositor)) || {};
          var applied = !!(res && (res.applied === true || display.applied === true));
          if (res && res.success === true) {
            rotationState.textContent = 'Selected mode: ' + (res.mode_label || res.mode) +
              ' | effective ' + res.effective_orientation + '°' +
              ' | ' + (applied ? 'physically applied' : 'NOT applied');
            if (!applied) {
              rotationHint.textContent = 'Compositor/backend did not confirm the transform: ' +
                (res.last_error || display.error || 'no transform backend');
            } else {
              var trial = res.trial || {};
              rotationHint.textContent = 'Applied via ' + (display.backend || 'backend') +
                ' on ' + (display.output || '?') + ' (' + (display.transform || '?') + ')' +
                ' | touch: wlroots output transform' +
                (trial.pending_confirmation ? ' | trial: confirm in Notes' : '');
            }
            renderRotationModes(res.mode || id);
          } else {
            rotationState.textContent = 'Rotation unchanged: ' +
              (res && res.error ? res.error : 'backend unavailable');
          }
        });
      });
      wrap.appendChild(input);
      var text = document.createElement('span');
      text.textContent = label;
      wrap.appendChild(text);
      rotationBlock.appendChild(wrap);
    });
  }
  function loadRotation() {
    orientationCall('get').then(function (st) {
      if (!st || st.mode === undefined) {
        rotationState.textContent = st && st.error
          ? ('Orientation service unavailable: ' + st.error)
          : 'Orientation service unavailable (offline)';
        return;
      }
      renderRotationModes(st.mode);
      var sensor = st.sensor || {};
      var display = st.display || st.compositor || {};
      var applied = !!(st.applied === true || display.applied === true);
      rotationState.textContent = 'Selected: ' + (st.mode_label || st.mode) +
        ' | effective ' + st.effective_orientation + '°' +
        ' | ' + (applied ? 'physically applied' : 'NOT applied') +
        (st.auto ? (' | sensor ' + (sensor.available ? 'available' : 'unavailable/auto blocked')) : '');
      var trial = st.trial || {};
      var sx = sensor.sources || [];
      var sensorLine = (sensor.preferred || 'none') + (sensor.available ? ' (available)' : ' (unavailable)');
      if (!sensor.available && sx.length) {
        var blocker = sx.find(function (x) { return x && x.reason; });
        if (blocker && blocker.reason) sensorLine += ' — ' + blocker.reason;
      }
      var hub = sensor.hub || {};
      if (hub.auto_blocked_reason) sensorLine += '\nHub: ' + (hub.raw_data || '0,0,0')
        + ' | MCU powered: ' + (hub.mcu_powered ? 'yes' : 'no')
        + ' | accel enabled: ' + (hub.accelerometer_enabled ? 'yes' : 'no')
        + '\n' + hub.auto_blocked_reason;
      var xrdp = st.xrdp_sessions || [];
      var xrdpLine = xrdp.length ? xrdp.map(function (x) {
        return (x.display || '?') + ':' + (x.status || '?') + (x.xrandr_rotation ? ('/' + x.xrandr_rotation) : '');
      }).join(', ') : 'none';
      rotationHint.textContent = 'State: ' + (st.transition_state || 'idle') +
        ' | sequence ' + (st.sequence == null ? '?' : st.sequence) +
        '\nOutput: ' + (display.output || '?') + ' | backend: ' + (display.backend || 'none') +
        ' | transform: ' + (display.transform || '?') + ' | scale: ' + (display.scale || '?') +
        ' | logical: ' + (display.logical_width || '?') + 'x' + (display.logical_height || '?') +
        ' | verified: ' + (st.display_verified ? 'yes' : 'NO') +
        '\nTouch: ' + ((st.touch && st.touch.owner) || 'unknown') +
        ' | verified: ' + (st.touch && st.touch.verified ? 'owner-confirmed' : 'physical test pending') +
        ' | calibration: ' + ((st.calibration && st.calibration.mount_matrix) || 'unverified') +
        '\nSensor: ' + sensorLine +
        '\nLast good: ' + (st.last_good && st.last_good.effective_orientation != null ? st.last_good.effective_orientation + '°' : '—') +
        ' | rollback: ' + (st.transition_state === 'rolled_back' ? 'performed' : 'armed') +
        '\nVNC: ' + (st.vnc_status || 'not_configured') + ' | XRDP: ' + xrdpLine +
        (trial.pending_confirmation ? ('\nExplicit trial pending until ' + new Date((trial.deadline_epoch || 0) * 1000).toLocaleTimeString() + '; answer yes/works in Notes to keep it.') : '') +
        (st.last_error ? ('\nLast error: ' + st.last_error) : '');
    }, function () {
      rotationState.textContent = 'Orientation service unavailable (offline)';
    });
  }
  loadRotation();

  // ---------- boot ----------
  loadZonesDoc().then(loadButtons).then(loadBoot).then(hapticsDoc).then(renderHaptics).then(function () {
    refreshDev();
    // v0.8.5 PERF: only poll while the Settings document is actually visible;
    // a hidden settings view must not cost a bridge call + DOM rewrite.
    setInterval(function () {
      try { if (!document.hidden && document.visibilityState === 'visible') refreshDev(); } catch (e) {}
    }, 20000);
    window.addEventListener('resize', previewLayout);
  });
})();
