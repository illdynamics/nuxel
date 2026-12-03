# Volume consent

## State machine (hardware keys, `nuxel-button-manager.c :: media_volume_step`)
```
<100%: +5%
100% + Up, not authorised, LOCKED   → stays 100%, OSD "Extended volume needs unlock" (no consent written)
100% + Up, not authorised, UNLOCKED → stays 100%, consent OSD posted (osd-consent.json)
Cancel                              → stays 100%, no consent
Enable volume boost                 → consent persisted atomically, ONE +5% step (never 200%)
authorised: 100→105→…→200, Down works; locked-device adjustment allowed
```
- Lock state comes from the restricted bridge (`lock-controls status .lock`);
  if the bridge is unreachable the key manager treats the device as locked.
- Cancel/Enable on the OSD write fixed verbs `volume-consent-cancel` /
  `volume-consent-approve` into `/run/nuxel-buttons.cmd`.

## Persistence
`/var/lib/nuxel/audio/volume-consent.json` (atomic `os.replace`). Survives player
restart, session restart and reboot. Revoke (player Options, or `revoke-boost`)
clamps active volume to 100%.

## Verified on device (2026-12-03)
- Locked + 100% + `volume-up` → 100% held, OSD text "Extended volume needs
  unlock", consent file unchanged (`extended_volume_authorized:false`). PASS.
- Locked key steps 100→95→100 via the canonical authority. PASS.
- Approval on an unlocked handset is covered by unit tests and the OSD
  hit-test code; it requires physical taps (owner test pending).
