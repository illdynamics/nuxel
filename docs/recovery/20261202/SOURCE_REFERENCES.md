# NUXEL-RESTORE-20261202 — Source References

## Pinned commits
- BASE (jack audio): `63aede16d24663ad4773a725bd276ef7b297de9d`
  - feat(audio): 3.5mm jack audio working + amp lockscreen mission docs
- PR62 head: `3aa3defcc5b9acc26b873a94a8f702623f78a786`
  - feat(v0.9.7-beta): unlock edge pulse + tether/hotspot Quick Settings parity
- Common merge base: `6ea9806af8bb590dc22773f03e6e1f687e3841a3`

## Topology
```
6ea9806a (merge base)
├── PR #64 → 63aede16 (BASE, jack audio)
└── 28 commits → 3aa3defc (PR62, telephony/hotspot/icons)
```
Telephony s5000ap-05 files are add/add: both branches imported the
`volte/physical-integration-20261128` branch (96b975e1) and diverged.

## Restore branch
- `restore/known-good-20261202`
- Merge commit: `5367b866`
- Final HEAD: `6203b75f` (includes rollback script + live speaker-route + watchdog)

## Backup branch
- `backup/pre-restore-20261202` at `f56bd548` (original HEAD before restore)
