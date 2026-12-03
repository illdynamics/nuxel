# Extended media volume (0–200%)

## Authority
`/var/lib/nuxel/audio/media-volume.json` (`volume_percent`, requested) +
`volume-consent.json` (`extended_volume_authorized`). Both atomic writes.
Module: `services/nuxel-sound/nuxel_media_volume.py`.

## Mapping
| Logical | playbin volume | software gain (≈) | dB | sink |
|---|---|---|---|---|
| 0–100% | p/100 | 1.000 | −∞..0 | p/100 |
| 101–200% | 1.000 | p/100 | 0..+6.02 dB | 1.000 (≤100% part) |

- `gain_db(p) = 20·log10(p/100)`; 200% = **+6.02 dB**.
- No double amplification: playbin×software = logical/100.
- Consent missing ⇒ `effective_percent = min(requested,100)`.
- Revoke clamps the request and the effective volume to 100%.

## Consumers
- Keys: `nuxel-button-manager` → `/usr/bin/nuxel-media-volume` (`set/step/authorize/revoke`).
- Player: `nuxelamp/media_volume.py` (system dir, or a local mirror in
  `~/.local/share/nuxel-amp` when the system dir is not writable — desktop/VM).
- Bridge: `lock-controls volume-set | volume-step | authorize-boost | revoke-boost`.
- MPRIS: `org.nuxel.Amp.Volume1` (`Request`, `Step`, VolumePercent, EffectivePercent,
  ExtendedVolumeAuthorized, ConsentRequired, MaxMediaVolume).
