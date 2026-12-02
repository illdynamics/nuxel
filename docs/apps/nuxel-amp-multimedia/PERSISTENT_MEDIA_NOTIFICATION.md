# Persistent Quick Settings media card

- New `#qs-media` section in `pwa/nuxel-home/index.html`, driven by
  `pwa/nuxel-home/js/qs-media.js`.
- It is a dedicated element, NOT a `.qs-notification-card`, so:
  - swipe left/right (archive/read) handler ignores it,
  - any global Clear All ignores it,
  - closing/reopening QS re-renders from MPRIS state (no reposting loop).
- Shows Nuxel Amp identity, track title, play/pause, next/prev, compact spectrum.
- Controlled by Amp preference `show_quick_settings_player` -> MPRIS
  `org.nuxel.Amp.Media1.ShowQuickSettingsPlayer` -> `lock-controls/status`
  `persistent_card_enabled`.
- Disabling the preference hides the card immediately and persistently; it is not
  recreated on QS reopen, playback resume, app restart, or reboot.
- Debug logs: no polling loop while QS is closed; render only when the QS
  expanded panel shows the section.
