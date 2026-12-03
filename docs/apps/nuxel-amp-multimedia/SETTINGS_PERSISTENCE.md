# Settings persistence

| Setting | Store |
|---|---|
| show_quick_settings_player | `~/.local/share/nuxel-amp/state.json` (atomic) + bridge fallback marker |
| lock_visual_enabled | same state.json |
| visual_mode / lockscreen viz mode | state.json / `localStorage[nuxel.amp.lockscreen.viz]` |
| extended volume consent | `/var/lib/nuxel/audio/volume-consent.json` (atomic) |
| requested media volume | `/var/lib/nuxel/audio/media-volume.json` (atomic) |

`nuxel-media-volume` and the bridge deny invalid values (NaN/inf/strings) and
clamp to the authorised range. Revoke rewrites consent + clamps volume.
