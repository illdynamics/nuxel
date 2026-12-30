# M23B R8 · 2026-12-30 · incomplete

Entry e4c26e5c matched origin. Boot c39a3506-d40b-4632-832e-36a56d028812,
4.14.253-g73727632c863-dirty #2. All nine [R7 hashes](mission23b-r7-checkpoint.md)
matched. Times CET. No power, optical tuning or kernel work.

## Permission and native evidence

* The legacy /usr/bin/nuxel-permd.py granted Snapshot locally but left
  devices/camera=no. At 10:53:50 Snapshot reported Permission denied while
  COSMIC had the only video link. The service copy granted yes. At 10:54
  both camera:input_1 and org.gnome.Snapshot:input_1 linked to the provider.
  S5K3J1 seq 1573/4bf03046 → 1934/0ae678f1. Denying Snapshot left only
  COSMIC linked at 2304/715c4610 → 2549/e2be5385. Snapshot displayed an
  error. Both windows closed and the sensor stopped.
* Deployed only the c97addc1 permd diff on the CLI's 58637f41 base
  (shell/nuxel-shell/nuxel-permissions/nuxel-permd.py). SHA256
  1327b958d5c9aaebc0a904338a837ff5f3201b097e0ebe683461e1652cdfc32e.
  Original in /root/m23b-r8/bin.orig. Corrected CLI grant changed XDG
  to yes. Snapshot recovered on S5K4HA seq 0/4e9c5d56 → 187/eb494171.
  CLI deny removed its link, XDG no, STREAMOFF, stale 283/e5c9e92e.
  Restored original JSON and state. COSMIC yes unchanged. Both Flatpaks
  ran with --nodevice=all --device=dri. No readable video node as nuxel.
* GUI captures in /home/nuxel/Pictures/Camera on this boot. SHA256 below.

| App and role | File | SHA256 |
|---|---|---|
| COSMIC 1.12 main | MP_20261230_105343_223.jpg | bf2451be7f2883cf494b656c8d7fda9fc3b2293fc56e8102f5200ed5180dfea9 |
| Snapshot 51 main | Photo from 2026-12-30 10-54-35.718066.jpeg | e0439d6896b4bc65f16ed38b8255f66c7dbc943e275700012dee23e7b0ede47b |
| Snapshot 51 aux | Photo from 2026-12-30 10-55-39.446465.jpeg | 3cf30ea93e8e1822c15bbe3971c297a99dea06a2b0d3f1bff0b2bc32c1dfe1a5 |

R6 COSMIC both-role photos remain under evidence/m23b-r6 at ff4925ba.
TopLeft tags alone cannot certify mirror direction. Host permissions 30/30,
Lua access and relink passed, provider 10 passed with four GI skips.
