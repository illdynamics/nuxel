# Root causes

| Symptom | Actual cause | Fix |
|---|---|---|
| Lockscreen never showed live bars | `lock_visual_enabled` default `false`; QA asked `GetFrame`, the player's lease never armed → `available=false, mode:off` | Frames available while playing (opt-in stored); card renders even with viz off; tests assert `available` and 24/128 payload |
| Lockscreen card missing when viz off | Card creation wrapped inside the visualization branch | Card always renders when an MPRIS session exists |
| "200%" slider did nothing system-wide | Volume was player-local; keys drove `wpctl` only | New single authority `nuxel_media_volume.MediaVolume` (file `media-volume.json`) used by player, bridge, keys, QS |
| >100% got through without consent | No system consent; QS/MPRIS clamped 0..1 | Consent is a hard gate in the authority; effective volume ≤100% until authorized |
| "Clipping protection" was wrong | `audiodynamic mode=0` is a **downward expander**, ratio 20 @ 0.85 | Two coupled native stages: 2 ms `audioecho` delay + `audiodynamic` LIMITER. Python look-ahead limiter core validated offline (ceiling −1 dBFS exact) |
| Amp icon not on the desktop | layout put Amp on desktop page 2, Home opened page 1 | desktop-layout moves a shortcut onto the visible page when it has none; deploy also lifts the layout to page 1 |
| `hooks`/status queries failed | my `props()` returned MEDIA before HOOKS; `artwork_uri` was shadowed by an attribute | branch order fixed; attribute renamed `_artwork_uri` |
| Bridge `lock-controls` did nothing for volume | no volume verbs; frame request did not claim a lease | added `volume-*` verbs, single-renderer lease, `release-display` |
