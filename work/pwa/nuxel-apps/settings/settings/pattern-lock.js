// Nuxel Settings - "Set up pattern lock" (owner request, 2026-11-15)
//
// Before this module the Security tab only offered a text field labelled
// "New PIN / pattern": a pattern is drawn, not typed, so there was no way to
// find or use pattern unlock.  This adds a button and a three-step flow:
//
//   [ Set up pattern lock ]  ->  draw it  ->  draw it again  ->  saved
//   (a 4+ digit fallback PIN is requested when the phone has none yet)
//
// The second drawing is compared here AND sent to the root bridge, which
// compares it again (security apply-preset requires secret_confirm) before it
// stores the scrypt verifier.  A mismatch never reaches the bridge.
//
// Dot numbering is the backend's own:  0 1 2 / 3 4 5 / 6 7 8
// stored as "0-4-8-5-2" (security_provider.normalize_pattern).
(function () {
  'use strict';

  var DOTS = 9, COLS = 3, MIN_DOTS = 4;

  var el = {};          // DOM nodes, filled by init()
  var stage = 'closed'; // closed | first | second | pin | done
  var path = [];        // dot indices of the drawing in progress
  var first = null;     // the confirmed first drawing, "a-b-c"
  var busy = false;     // a bridge round-trip is in flight

  // ---------------------------------------------------------------- bridge --
  // host-bridge.js exposes window.NuxelHost.call(method, params); inside the
  // launcher's .pwa-frame it forwards to the parent.  Same channel Settings
  // uses for its other calls.
  function host() {
    if (window.NuxelHost && window.NuxelHost.available) return window.NuxelHost;
    try {
      if (window.parent && window.parent !== window && window.parent.NuxelHost) {
        return window.parent.NuxelHost;
      }
    } catch (e) { /* cross-origin frame */ }
    return null;
  }
  // Settings talks to the bridge as call(namespace, verb, params); that is
  // also what the terminal/settings pages use.  host-bridge.js adapts it.
  function call(namespace, verb, params) {
    var h = host();
    if (!h || !h.available) return Promise.resolve({ success: false, offline: true });
    try { return Promise.resolve(h.call(namespace, verb, params || {})); }
    catch (e) { return Promise.resolve({ success: false, error: String(e) }); }
  }

  function say(msg, bad) {
    if (!el.result) return;
    el.result.textContent = msg || '';
    el.result.style.color = bad ? '#ff8a8a' : '';
  }

  // ------------------------------------------------------------ rendering ---
  var SVG = 'http://www.w3.org/2000/svg';
  function center(i) {
    // Three dots per row inside a 100x100 viewBox.
    return { x: 20 + (i % COLS) * 30, y: 20 + Math.floor(i / COLS) * 30, r: 22 };
  }

  function redraw() {
    if (!el.stage) return;
    var svg = document.createElementNS(SVG, 'svg');
    svg.setAttribute('viewBox', '0 0 100 100');
    svg.setAttribute('width', '100%');
    svg.setAttribute('height', '100%');
    svg.setAttribute('aria-label', 'Pattern drawing area');

    if (path.length) {
      var line = document.createElementNS(SVG, 'polyline');
      var pts = path.map(function (i) {
        var c = center(i);
        return c.x + ',' + c.y;
      }).join(' ');
      line.setAttribute('points', pts);
      line.setAttribute('fill', 'none');
      line.setAttribute('stroke', '#3b82f6');
      line.setAttribute('stroke-width', '5');
      line.setAttribute('stroke-linecap', 'round');
      line.setAttribute('stroke-linejoin', 'round');
      svg.appendChild(line);
    }
    for (var i = 0; i < DOTS; i++) {
      var c = center(i);
      var on = path.indexOf(i) >= 0;
      var dot = document.createElementNS(SVG, 'circle');
      dot.setAttribute('cx', c.x);
      dot.setAttribute('cy', c.y);
      dot.setAttribute('r', on ? c.r * 0.75 : c.r * 0.6);
      dot.setAttribute('fill', on ? '#3b82f6' : 'rgba(59,130,246,.16)');
      dot.setAttribute('stroke', on ? '#a5c8ff' : 'rgba(59,130,246,.55)');
      dot.setAttribute('stroke-width', '2');
      svg.appendChild(dot);
    }

    // Pointer input: add each dot once, in gesture order.
    var drawing = false;
    function pos(evt) {
      var src = (evt.touches && evt.touches[0]) || evt;
      var box = svg.getBoundingClientRect();
      if (!box.width || !box.height) return null;
      return {
        x: (src.clientX - box.left) * 100 / box.width,
        y: (src.clientY - box.top) * 100 / box.height
      };
    }
    function add(p) {
      if (!p) return;
      for (var i = 0; i < DOTS; i++) {
        var c = center(i);
        var dx = p.x - c.x, dy = p.y - c.y;
        if (dx * dx + dy * dy <= c.r * c.r && path.indexOf(i) < 0) {
          path.push(i);
          redraw();
          return;
        }
      }
    }
    function down(evt) { evt.preventDefault(); drawing = true; add(pos(evt)); }
    function move(evt) { if (!drawing) return; evt.preventDefault(); add(pos(evt)); }
    function up(evt) { if (!drawing) return; drawing = false; evt.preventDefault(); }
    svg.addEventListener('pointerdown', down);
    svg.addEventListener('pointermove', move);
    svg.addEventListener('pointerup', up);
    svg.addEventListener('pointercancel', up);
    svg.addEventListener('touchstart', down, { passive: false });
    svg.addEventListener('touchmove', move, { passive: false });
    svg.addEventListener('touchend', up, { passive: false });

    el.stage.textContent = '';
    el.stage.appendChild(svg);
    updateNext();
  }

  function show(node, on) { if (node) node.style.display = on ? '' : 'none'; }

  function setStage(s) {
    stage = s;
    busy = false;
    path = [];
    if (s !== 'closed' && !el.panel) return;   // headless / early call
    if (s === 'closed') { if (el.panel) el.panel.hidden = true; return; }
    el.panel.hidden = false;
    show(el.back, false); show(el.reset, false); show(el.next, false);
    show(el.cancel, false); show(el.fbWrap, false);
    if (el.result) el.result.textContent = '';
    if (el.fb) el.fb.value = '';

    if (s === 'first') {
      el.title.textContent = 'Draw a pattern';
      el.hint.textContent = 'Connect at least ' + MIN_DOTS + ' dots. This will be your unlock pattern.';
      show(el.cancel, true); show(el.reset, true); show(el.next, true);
      el.cancel.textContent = 'Cancel';
    } else if (s === 'second') {
      el.title.textContent = 'Draw the pattern again';
      el.hint.textContent = 'Draw exactly the same pattern to confirm it.';
      show(el.cancel, true); show(el.reset, true); show(el.next, true);
      el.cancel.textContent = 'Cancel';
    } else if (s === 'pin') {
      el.title.textContent = 'Pattern fallback PIN';
      el.hint.textContent = 'Pattern unlock also needs a 4+ digit PIN, used if you forget the pattern. Enter it below.';
      show(el.fbWrap, true); show(el.back, true); show(el.next, true); show(el.cancel, true);
      el.cancel.textContent = 'Cancel';
    } else if (s === 'done') {
      el.title.textContent = 'Pattern lock set';
      el.hint.textContent = 'Saved by the lock provider. Turn the screen off and on to test it; ' +
        'the PIN you entered is the fallback.';
      show(el.cancel, true);
      el.cancel.textContent = 'Done';
    }
    redraw();
  }

  function updateNext() {
    if (!el.next) return;
    if (stage === 'first' || stage === 'second') el.next.disabled = path.length < MIN_DOTS;
    else if (stage === 'pin') el.next.disabled = !/^\d{4,}$/.test((el.fb && el.fb.value) || '');
    else el.next.disabled = false;
  }

  function text() { return path.join('-'); }

  // ------------------------------------------------------------- the flow ---
  function advance() {
    if (busy) return;
    if (stage === 'first') {
      if (path.length < MIN_DOTS) { say('Connect at least ' + MIN_DOTS + ' dots, then press Next.', true); return; }
      first = text();
      setStage('second');
      return;
    }
    if (stage === 'second') {
      if (text() !== first) {
        var wrong = path.slice();
        setStage('first');
        path = wrong; redraw();
        say('The patterns do not match. Draw it again.', true);
        return;
      }
      if (path.length < MIN_DOTS) { say('Connect at least ' + MIN_DOTS + ' dots.', true); return; }
      busy = true;
      say('Checking the lock provider…', false);
      call('security', 'status', {}).then(function (st) {
        busy = false;
        if (stage !== 'second') return;
        if (st && st.success !== false && st.fallback_pin_set) save(first, '');
        else setStage('pin');
      });
      return;
    }
    if (stage === 'pin') {
      var pin = (el.fb && el.fb.value) || '';
      if (!/^\d{4,}$/.test(pin)) { say('Enter at least 4 digits.', true); return; }
      save(first, pin);
    }
  }

  function save(pattern, pin) {
    if (busy) return;
    busy = true;
    say('Saving pattern…', false);
    var params = { preset: 'pattern', secret: pattern, secret_confirm: pattern };
    if (pin) params.fallback_pin = pin;
    call('security', 'apply-preset', params).then(function (r) {
      busy = false;
      if (r && r.success === false) {
        var why = r.error || 'unknown';
        if (why === 'current_credential_required' || why === 'invalid_credential') {
          say('The phone already has a lock. Enter the current PIN/pattern in the Screen lock ' +
              'card above first, then set the pattern again.', true);
        } else if (why === 'pin_fallback_required') {
          setStage('pin');
          say('Pattern unlock needs a 4+ digit fallback PIN. Enter it below.', true);
        } else {
          say('Not saved: ' + why, true);
        }
        return;
      }
      setStage('done');
    });
  }

  function close(reset) {
    first = null;
    path = [];
    stage = 'closed';
    busy = false;
    if (el.panel) el.panel.hidden = true;
    if (el.openBtn) { el.openBtn.style.display = ''; el.openBtn.textContent = 'Set up pattern lock'; }
    if (reset) { /* nothing else to reset */ }
  }

  function init() {
    el.openBtn = document.getElementById('sec-pattern-open');
    el.panel = document.getElementById('sec-pattern-panel');
    if (!el.openBtn || !el.panel) return;   // page does not carry the buttons
    el.stage = document.getElementById('sec-pattern-stage');
    el.title = document.getElementById('sec-pattern-title');
    el.hint = document.getElementById('sec-pattern-hint');
    el.back = document.getElementById('sec-pattern-back');
    el.reset = document.getElementById('sec-pattern-reset');
    el.next = document.getElementById('sec-pattern-next');
    el.cancel = document.getElementById('sec-pattern-cancel');
    el.fbWrap = document.getElementById('sec-pattern-fallback');
    el.fb = document.getElementById('sec-pattern-pin');
    el.result = document.getElementById('sec-pattern-result');

    el.panel.hidden = true;   // no pattern field until the owner asks for it

    el.openBtn.addEventListener('click', function () {
      el.openBtn.style.display = 'none';
      setStage('first');
    });
    el.back.addEventListener('click', function () {
      if (stage === 'pin') setStage('second');
      else if (stage === 'second') setStage('first');
    });
    el.reset.addEventListener('click', function () { setStage('first'); });
    el.next.addEventListener('click', advance);
    el.cancel.addEventListener('click', function () {
      if (stage === 'done') close(true); else setStage('first');
    });
    el.fb.addEventListener('input', updateNext);
  }

  // Headless hook for the offline DOM test (no pointer events available).
  window.__nuxelPatternLock = {
    init: init,
    push: function (dots) { path = dots.slice(); redraw(); },
    advance: advance,
    text: text,
    stage: function () { return stage; },
    first: function () { return first; }
  };

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();
