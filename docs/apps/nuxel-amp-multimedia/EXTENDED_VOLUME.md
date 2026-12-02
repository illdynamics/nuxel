# Extended volume — 0-200% (controlled media boost)

## Mapping
- 0..100%: normal range, playbin3 `volume` property (linear).
- 100..200%: boost range, `boost` `volume` element (linear 1.0..2.0 = +0..6.02 dB),
  soft-knee `audiodynamic` limiter (F32, ratio 20, threshold 0.85 ≈ -1.4 dBFS).

## Consent
- Default: unauthorized.  100% + volume-up shows the consent dialog.
- Approve -> `nuxel_volume_policy.authorize()` -> persisted in
  `/var/lib/nuxel/audio/volume-consent.json`.
- Revoke -> clamps live boosted volume to <=100% immediately.
- The warning states clipping protection does NOT make high listening levels safe.

## Route safety
- Headphone-specific logical volume is NOT auto-transferred to the loudspeaker.
- Headphone unplug uses the existing safe pause policy; the boosted portion is
  not re-applied to the speaker.
- Call uplink/downlink, ringtones and alarms are NOT amplified by this path.

## Hardware constraint (documented, not bypassed)
- `HPOUT2 Digital Volume` was at 80 (-24 dB).  The codec exposes 0..191
  (+31.5 dB ceiling).  This is a legitimate, driver-documented control, but the
  absolute output level change requires owner listening validation; no raw
  register writes or amplifier safety limits were bypassed.

## Verified (programmatic)
- soundd socket: `volume-consent`, `volume-consent-approve`, `volume-consent-revoke`,
  `set-volume 130` -> `{logical_volume_percent:130, sink_volume_percent:100,
  boost_percent:30}`.  Persistence confirmed across reload.
- nuxel-amp engine built with the boost+limiter chain; MPRIS `Media1.ExtendedVolume*`
  exposed and observed live.
