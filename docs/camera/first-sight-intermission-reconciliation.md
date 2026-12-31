# First Sight intermission reconciliation — 2026-12-18

Status: BLOCKED pending exclusive live-device access clarification. No First Sight
acceptance marker is justified. Mission 07 remains paused.

Repository baseline: `8aaeaa4c`, branch `cs/pwn-cam-final`. Existing modified
Software client, ledger, untracked mission instructions and owner notes preserved.
No device files, modules, bindings, permissions or partitions changed in this audit.
No capture, reboot or flash performed. Queries below are fresh observations at
21:19–21:20 CET and supersede conflicting discovery statements in the earlier ledger.

## Camera baseline mismatch

SSH `nuxel-s10` reports kernel `4.14.253-g73727632c863-dirty #16`, boot ID
`f33e7f18-8c34-4953-a52c-cbfb8e909cff`. Runtime service is inactive, stopped at
19:53:11 CET. `rear_only=Y`, but both `0-0010` and `1-002d` are bound to s5k-cis;
both report suspended. A Nuxel Camera process runs as root. Do not treat this as
qualified desktop-user camera operation.

| Artifact | Approval manifest / retained backup SHA256 | Installed SHA256 |
| --- | --- | --- |
| s5k-cis.ko | 0940d56ded5a47bbb9c35148452c465960f5bf98705bdf41afff71914ea213c5 | 7b2393f52bc4e16933f77bf56f8c08215211fa00623cdf555c8c53987a90cec0 |
| exynos9820-csis.ko | c1a50173a9861fca23f5f1124a49420aa5bc00a522e46419d4222b0ffc9c3cca | af2b5ee6a80e4c78c20b556f1d56dd9e9d88ccda0ca1020cbd33c2370bf28d9b |

Both installed modules have 19:53:32 CET mtimes. Backups under
`/root/cam-m07-pre-live/` match the manifest. On-disk hashes do not establish
loaded module identity; srcversion was unavailable. Preserve candidate directories,
then reconcile loaded state and restore the qualified baseline once exclusive access
is established. Do not regenerate approval metadata to bless the mismatched modules.

Installed packages: PipeWire 1.4.11, WirePlumber 0.5.14, GStreamer 1.26.11;
libcamera absent. phoc, PipeWire and WirePlumber processes run as root. Generic
GStreamer V4L2 plugin remains `.nuxel-disabled`; do not globally re-enable it.
No live processed provider, orientation, color, FPS, latency or CPU qualification
was performed. Historical RAW FPS is not processed preview FPS.

## Exact local HTTP failure

Request (no credentials):

```text
POST http://127.0.0.1:8080/api/v1/flatpak/install
Content-Type: application/json

{"app_id":"org.gnome.Snapshot"}
```

Response:

```text
HTTP/1.0 401 Unauthorized
Server: BaseHTTP/0.6 Python/3.14.7
Date: Fri, 18 Dec 2026 20:20:01 GMT
Content-Type: application/json
Content-Length: 25

{"error": "unauthorized"}
```

Matching journal: `POST auth denied path=/api/v1/flatpak/install auth_present=False
mode=production`. GET `/api/v1/flatpak/status` also returns 401. Authentication
rejects this request before any installation. This reproduced failure originates
in the local bridge, not an HTTP response from Flathub.

Deployed `/usr/lib/nuxel/nuxel-software` `_post()` sets only Content-Type and
sends no Authorization. Deployed `/usr/lib/nuxel/nuxel-bridge/api.py` lacks
`_start_software`, `LoadCredential`, and the repository's native-software issuer.
Repository `services/nuxel-bridge/src/api.py` already supplies scoped transient-unit
credentials via `_start_software`; Flatpak mutations require native-software or
nuxel-launcher issuance. The pre-existing uncommitted client bootstrap proposal
cannot satisfy that repository contract. Preserve it for review, but do not deploy
it as the fix. Next: deploy a matched, tested client/bridge/provisioning set with
rollback; qualify normal Home launch and visible Software installation.

Both system and nuxel-user Flathub remotes use `https://dl.flathub.org/repo/`;
both retain `gpg-verify=true` and `gpg-verify-summary=true`. No trust controls were
changed. TLS/proxy/upstream download and AppStream qualification remain outstanding.

`flatpak info org.gnome.Snapshot` fails as root/system and as nuxel/user:
application not installed. Native RPM `snapshot-49.0-1.fc43.aarch64` is installed.
The earlier claim of an installed Snapshot 51 Flatpak is not supported by this run.

## Validation and remaining acceptance

`python3 services/nuxel-bridge/test-security-g0.py`: ALL PASS, including scoped
Software credential delivery, denied identity forgery, install/job handling and
expired credentials. These are offline tests with mocked package transactions,
not GUI or real Snapshot installation evidence.

Missions 12–16: no new physical acceptance requirements satisfied in this audit.
Nuxel Camera preview/photo/video, Snapshot preview/photo/video, gallery integration,
permission denial/revocation, switching, suspension after processed capture,
fault regression and reboot persistence remain unverified. No completion percentage
for the full camera program can be supported from this audit. First Sight's three
requested outcomes: 0/3 newly verified. Subjective BAM-O-METER: 2/10 (diagnosis only).

Next step: establish exclusive device access, preserve installed candidates outside
Mission 07 directories, restore manifest-matched rear-main modules through the
existing guarded runtime procedure, then qualify RAW before building userspace.
Do not resume Mission 07 or flash any partition.
