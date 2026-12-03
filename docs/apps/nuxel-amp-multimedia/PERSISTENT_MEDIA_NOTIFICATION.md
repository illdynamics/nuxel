# Persistent Quick Settings media card

- Implemented in `pwa/nuxel-home/js/qs-media.js` + `qs-media-lock.js` +
  `css/qs-media.css` inside the canonical `#qs-media` section of the existing
  QS panel (`qs.js`). It is **not** an ordinary `.qs-notification-card`.
- Content: Nuxel Amp identity, artwork (embedded APIC only), title, artist ·
  album, BOOST badge, progress + times, prev/play-pause/next (capability-aware),
  volume, optional compact visualization.
- Swipe: pointer events on the card are stopped; a swipe animation shows the
  refusal. Clear All: the guard re-asserts the media section; ordinary
  notifications keep their dismissal.
- Preference: Nuxel Amp → MENU → "Show persistent Quick Settings player",
  saved atomically in `~/.local/share/nuxel-amp/state.json`; the bridge reads it
  (`_qs_disabled`) and `status.persistent_card_enabled=false` makes the card hide
  and stay hidden after reopen / pause / restart.
- Lifecycle: card hides when the player disappears (`PlaybackStatus=Unavailable`).
