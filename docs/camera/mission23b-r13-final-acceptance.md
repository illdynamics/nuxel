# M23B R13 · 31 December 2026

**MISSION_23B_NON_POWER_GATES_COMPLETE=NO**. This matrix supersedes the
R9 and R10 summaries. Times are handset CET on boot
`88f0728b-1744-4c4e-bef5-2b2ae0afbc0d` unless a prior run is named.
The [ledger](evidence/m23b-r13/checkpoint-ledger.json) tracks outstanding work.
Retain the Front auxiliary label, prior endurance results and M12 exclusions.

## Acceptance

| Gate | State | Decisive evidence |
|---|---|---|
| G1 privacy | PASS | [R9 isolation and global disable](mission23b-r9-final-acceptance.md#privacy) through 50edb1f3. [R12 native denial and live withdrawal](evidence/m23b-r12/README.md#native-permission-and-lifecycle-evidence) on the installed clients, browser consent below and R13 policy checks. |
| G2 native | PASS | [d892a4f2 physical saves](evidence/m23b-r12/README.md#g2-and-g3-physical-results) and lifecycle. UID 1000 Snapshot ea4d2863 and COSMIC c6484af8 deployment 77670cff reverified. Both roles upright, reflected previews and unreflected saves. Denied startup, grant, reopen, live revoke and GUI exits. COSMIC survived rescan and actual provider removal and return. The failed stock build remains rollback only. |
| G3 Camera Web | PASS | [R12 final contract](evidence/m23b-r12/README.md#final-front-mirror-contract--supersedes-the-pre-mirrored-input-above) after f120071e, f8cf5ba5, 894d376b and d892a4f2. Both physical roles and the owner reference, independent video and JPEG parity, mirrored viewfinders, 1080×1920 VP8 and stereo Opus. [R9](mission23b-r9-final-acceptance.md#production-camera-web) covers unchanged deny, live revoke, retry, Gallery and audio paths. |
| G4 Firefox | PASS | [R12 consent and recovery](evidence/m23b-r12/README.md#quarter-turn-correction-and-firefox) plus [fb153e5d](evidence/m23b-r12/README.md#g4-final-clean-exit--d892a4f2). Default prompts, denial and ended track, two CIS identities, advancing playback, presented counts and decoded hashes, GUI status 0 and STREAMOFF. RPM ff893bef verified again. R11 cycle counts remain reported with journal corroboration only. |
| G5 Chrome | BLOCKED | UID 1000 normal profile, Chrome 157.0.8103.50. Owner keyring setup pending. |
| G6 integrated regression | BLOCKED | Physical sweep and transport below. Exit checks passed. Only Chrome integration remains unqualified. |

## R13 verification

Local and live origin both started at fb153e5d with no tracked edits.
a3ecd4c9 preserves the previously untracked [22-entry manifest](evidence/m23b-r12/runtime.sha256).
At 10:46:11 all 22 distinct paths passed strict SHA256 verification.
The approved runtime check passed. The ISP source and tone header in
/root/m23b-r12 matched Git (53d60891 and 795591bf), and the build output
matched the installed de9993d1. Both calibrations, runtime, switch helper,
provider, bridge, preview helper, permission service, two WirePlumber
scripts and three web assets matched source directly.

Replayed [R9 transplants](evidence/m23b-r9/README.md#installed-files)
from the retained handset originals, including merge-cli.py. Applied the
[R12 API and GTK changes](mission23b-r12-build-runtime-manifest.md#reproduce-the-two-deployed-merges)
to the verified cd383ecc and 70fd06ea outputs. Final API 13d149a9, GTK
34046bd3 and CLI 0e82529f matched exactly. Acceptance covers those merges.
Firefox 157.0.1-1.fc43.nuxel.r8.1 passed rpm -V. The R9 observer and page
and R12 server matched Git. No builds or deployment changes.

At 10:46:57 all three grant and three state files matched /root/m23b-r8.
UID 1000 XDG host and COSMIC yes, Snapshot no. No readable or writable
video, media or subdevice nodes among 24 checked as nuxel. Portal present.
Global policy matched /root/m23b-r9/original-camera.json (8be2e3e5).
R12 changed mirror and frame processing downstream of authorization.
The R9 two-way isolation and global cutoff results still apply.

## Integrated smoke

Combine the [R12 rear sweep](evidence/m23b-r12/README.md#rapid-switch-and-integrated-physical-sweep)
with the final front rows above. Same corrected ISP, unchanged rear settings.
Each pair is a physical probe correlated with a linked, upright 1080×1920
preview and advancing RAW sequence and SHA256 prefix.

| Sensor and model | Generation / source / peer | RAW pair |
|---|---|---|
| S5K2L4 20c4 | 90034 / 8400 / 8406 | 20/440dbcaf → 137/ffd0541c |
| S5K3P9 3109 | 81404 / 7411 / 7421 | 63/ea3bca81 → 296/f5c1e8b1 |
| S5K3M3 30d3 | 81842 / 7468 / 7474 | 19/c7502e97 → 134/4da47d58 |
| S5K4HA 48ab | 109411 / 10737 / 10877 | 0/850566d6 → 191/4d9ad91d |
| S5K3J1 30a1 | 112024 / 11036 / 11049 | 29/6bccb49d → 151/13aad1ef |

R12 GTK shutter and picker closed at 10:12:10, STREAMOFF at :15.
The boot pin conflicts at 6-0010 and 6-002d remain failed initial probes.
Both responded after guarded switching. The static S5K4H7 label is stale.

At 10:48:53 a single 12-buffer PipeWire transport check on front_main
121436 / 12055 reached EOS in 0.673 s. Source and sink negotiated
video/x-raw(memory:DMABuf), progressive NV12 1080×1920 at 24/1.
Mali-G76 Panfrost shader ISP logged DmaBuf, dtype 0x8, 12 fresh RAW
exports and retained node. Fresh marker 0/1620491b replaced 250/4987eb4c.
STREAMOFF 10:48:59, no peers and four suspended receivers at 10:49:00.
This checks the direct transport after the ISP update. The earlier
[auxiliary GPU counters](mission23-front-wide-acceptance.md#b03--s5k4ha-identity-capture-exposure)
remain scoped to that run. Firefox used MemFd. No universal zero-copy claim.

## G5 browser rows and exit

R12 launched /opt/google/chrome/chrome as UID 1000, PID 58334, with
`--ozone-platform=wayland --disable-gpu http://127.0.0.1:18743/`.
Normal profile, First Run present. The owner was asked in chat and on
the handset, with the on-screen keyboard available. The handset request
timed out at 10:49:17. At 10:51:18 gcr-prompter still held focus, the
default collection alias remained / and Chrome had an untitled window.
The last harness event was Firefox Stop at 10:15:48. No credential was
collected, no prompt was bypassed, and no browser permission was seeded.

| Chrome 157.0.8103.50 · 65eab002 | Result | Evidence or dependency |
|---|---|---|
| Production profile startup | BLOCKED | Owner must complete Default Keyring setup. |
| Secure context, enumeration and native permission prompt | NOT RUN | No attributable Chrome page event. |
| Allow, getUserMedia, live frames and upright S5K3J1 | NOT RUN | Requires loaded page and browser consent. |
| Live revoke, ended track, denial and retry | NOT RUN | Requires active track. |
| Restore, S5K4HA, advancing time, count and pixel hashes | NOT RUN | Requires permission recovery and guarded switch. |
| Repeated Start and Stop, GUI close and idle after capture | NOT RUN | Pre-capture cleanup cannot qualify this row. |

Stopped the loopback server and closed Chrome via its window. At 10:51:19
main status 0. At :27 the transient unit had zero tasks and populated 0.
At :34 it timed out in stop-sigterm. It was collected automatically.
No remaining browser, crashpad, prompter, test unit, server, listener on
18743, diagnostic camera worker or Flatpak test client. Removed both
disposable Firefox profiles and R12 volatile test files. The production
profile had no camera exception for the harness before or after.
Unrelated defunct children under session and orientation services were
left alone. No new camera or Panfrost kernel warning during R13.

**Safe handover at 10:52:19.** Restored R11 original timeout file
14dcb8e6 byte-for-byte, restarted the button manager and verified it active.
300000 ms, never false, 5000 ms lock delay, no logind idle inhibitor.
Both security provider and shell locked, display-off timeout confirmed.
Torch 0. Six original permission/state comparisons and XDG decisions
unchanged. Portal present, approved runtime verified, 22/22 hashes again.
Provider 121433 active with zero restarts, supervised runtime 121436 and
ISP 121453. Active and configured front_main, source 12055, zero peers,
four suspended receivers, stale marker age 205712 ms following STREAMOFF.
Zero failed units. No reboot, flash, build or endurance rerun.
