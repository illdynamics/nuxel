/* Persistent-media guard (APP-AMP-MULTIMEDIA-05).
 *
 * The media card is NOT a notification, but Quick Settings implements "Clear
 * All" and swipe-archive by collecting `.qs-notification-card` elements and by
 * handling pointer swipes on the notification list.  This module makes the
 * owner's persistent card explicitly exempt from BOTH, without touching the
 * dismissal behaviour of ordinary notifications:
 *
 *   - Clear All: after any click on a Clear All control, the media section is
 *     restored (the card element itself is never removed by clear-all since it
 *     is not a notification; the guard is belt-and-braces for future refactors).
 *   - Swipe: a pointer drag that starts inside `#qs-media` never reaches the
 *     list's dismissal handler (also enforced with stopPropagation in
 *     qs-media.js) and never removes the card.
 *
 * Nothing is reposted and there is no polling here; this is pure event policy.
 */
(function () {
  'use strict';
  if (window.__nuxelQsMediaLock) return;
  window.__nuxelQsMediaLock = true;

  function mediaRoot() { return document.getElementById('qs-media'); }
  function isMediaNode(n) {
    const root = mediaRoot();
    return !!(root && n && (n === root || (n.closest && n.closest('#qs-media, .qs-media-card'))));
  }

  // 1) Swipe dismissal: capture phase on the document, before the QS list sees it.
  let startInMedia = false;
  document.addEventListener('pointerdown', (e) => {
    startInMedia = isMediaNode(e.target);
  }, true);
  document.addEventListener('pointermove', (e) => {
    if (startInMedia) e.stopPropagation();
  }, true);
  document.addEventListener('pointerup', (e) => {
    if (startInMedia) { e.stopPropagation(); startInMedia = false; }
  }, true);

  // 2) Clear All: re-assert the persistent section after the click has been
  //    handled.  Ordinary notifications are cleared by their own code paths.
  document.addEventListener('click', (e) => {
    const b = e.target && e.target.closest ? e.target.closest('button, [role="button"], a') : null;
    if (!b) return;
    const label = String((b.id || '') + ' ' + (b.className || '') + ' ' + (b.getAttribute('aria-label') || '') + ' ' + (b.textContent || '')).toLowerCase();
    if (!/clear[\s_-]*all|dismiss[\s_-]*all|clear-all/.test(label)) return;
    const root = mediaRoot();
    if (!root) return;
    // If the section itself was hidden/emptied, ask the card to re-render.
    setTimeout(() => {
      if (root.querySelector('.qs-media-card')) return;
      document.dispatchEvent(new CustomEvent('nuxel:qs-media-reassert'));
    }, 0);
  }, true);

  // 3) Static-source assertion hooks for the offline tests.
  window.NuxelQsMediaLock = { isPersistent: (n) => isMediaNode(n) };
})();
