# EARAGEDDON R4 — BARE METAL EDITION

## OPERATION VM EXTERMINATION

IMPORTANT: This mission is now executing directly on a dedicated physical Fedora Linux machine.

The previous macOS disk-space and virtual-machine limitations are no longer relevant.

The following instructions supersede all conflicting environment instructions in EARAGEDDON R3 and R4.

- Worktree: `/x/nuxel-ear-offline`
- Branch: `cs/pwn-ear-final`
- Main repository: `/x/nuxel`
- PR: #132
- Execution environment: native bare-metal Fedora Linux.

### ABSOLUTELY NO VIRTUAL MACHINES

Do not recover or recreate the previous MacBook VM.

Do not use QEMU, UTM, Colima, OrbStack or another virtualization environment.

Execute Linux regression tests, ASan, UBSan, LeakSanitizer, systemd verification and D-Bus integration directly on this physical Fedora machine.

Detect the actual host architecture.

If the host is x86-64, use native x86-64 execution for hardware-independent tests and a genuine AArch64 cross-compiler with a target-compatible ARM64 sysroot for production handset artifacts.

Reuse the established R2 cross-compilation procedure.

Never confuse a native x86-64 test binary with an ARM64 deployment artifact.

### RESOURCE AUTHORIZATION

This is a dedicated offline engineering machine.

You may use available CPU, RAM and disk resources responsibly without competing with ONYX's MacBook inference workload.

Install all necessary legitimate Fedora development dependencies using the available package manager and permissions.

Check available disk space before substantial builds.

### MISSION CONTINUATION

Read the R3 prompt, interrupted R3 execution log and complete R4 prompt.

Preserve all previous validated achievements.

Skip obsolete VM recovery and VM source synchronization tasks.

Replace them with native Fedora environment verification.

Complete EVERY remaining applicable R3 and R4 offline acceptance gate.

Run fresh tests, repair defects, compile production ARM64 artifacts, verify packaging, certify systemd units, exercise D-Bus integration and complete temporary combined branch integration.

Commit and push validated checkpoints incrementally.

Update PR #132 and independently verify remote delivery.

ONYX still has exclusive ownership of the physical handset. All handset-access prohibitions remain in force.

No handset SSH, deployment, actual calls, flashing, TWRP, reboots, PR merges or production releases.

Do not stop until all actionable standalone offline work is completed.

PRIMARY OBJECTIVE:

EARPIECE_OFFLINE_COMPLETE=YES

EARPIECE_OFFLINE_PERCENTAGE=100

OFFLINE_ACTIONABLE_TASKS=0

NO MORE VM NONSENSE.

BARE METAL. MAXIMUM OVERDRIVE. FULL BAMALAM.

EXECUTE NOW.


---

## R4/R5 FINAL OFFLINE CHECKPOINT — 2026-12-27

**Offline status:** `EARPIECE_OFFLINE_COMPLETE=YES`, `OFFLINE_ACTIONABLE_TASKS=0`, offline implementation **100%**, overall delivery estimate **85%** pending physical acoustic/duplex/reboot qualification.

- Recovered worktree `/x/nuxel-ear-offline`, temporary branch `r4/tmp-combined-ear-main`, merge HEAD `6f20e7c3` (clean merge of `origin/main` `432526f0` into `cs/pwn-ear-final` `fd763179`). No prior commits were reset or recreated.
- Integration corrections committed in `c7306024`:
  - radio bridge prefers radiod's full root-session vtable over its mobile-only system-bus vtable;
  - trusted `nuxel-bridge` relay accepted by Radio1Control policy and credential check; mutating call controls are sensitive;
  - HTTP call RPC mappings restored and `SetCallVolume` validation added; bridge no longer treats radio error dictionaries as success;
  - Radio1 XML now matches all 42 `radiod_vtable` methods;
  - lock-screen call-control launcher-token authority restored;
  - dialer resets mute and invalidates stale route/mute operations across calls;
  - Bluetooth transitions preserve explicit silence;
  - receiver route treats non-`1` duplex-candidate values as disabled and caps speaker-to-earpiece software volume at the safe initial trim.
- **Offline evidence (all fresh in this recovery):**
  - full native C suite + ASan/UBSan (`build.sh`): **PASS**, including 11 VoLTE scenarios, call audio/resampler, fuzzer and leak checks; `test_ipsec_roundtrip` run under `sudo`: **PASS**;
  - audio acceptance with system Python: **17/17 PASS** (3 real three-bus D-Bus tests + 6 controller + 8 new earpiece contracts);
  - D-Bus bridge sanitizer run (`NUXEL_DBUS_SANITIZE=1`): **3/3 PASS**;
  - USB-C/jack/HDMI/Bluetooth compatibility: **108/108 PASS**;
  - AArch64 telephony packaging with matched Fedora 43 sysroot: **PASS** — radiod `8413b877...`, radio-bridge `568d8722...`, ofono-bridge `39681639...`;
  - systemd recursive certification: **PASS** (18 units); host GCC `-Werror` compile of dialer and Messages: **PASS**;
  - receiver mixer/failure/lock test, build architecture guard, ABox diagnostics/topology, shell/Python/YAML syntax, live-payload release gate and SMS latency contracts: **PASS**.
- **Known non-ear main drift:** `tests/pwnage40000/test_audio_persistence_40000.py` still has 3 stale route-layout expectations on `origin/main`; no earpiece suite fails. No hardware result is claimed.

### PHYSICAL-DEVICE FINISHER — NOT EXECUTED OFFLINE

**Kernel rebuild: NO** for initial qualification. **TWRP flashing: NO** for an audio-only userspace deployment; keep recovery available. A coordinated boot/DT change is justified only if physical data proves NSRC1/NSRC0 duplex cannot be achieved with existing DTS.

1. **Build matched AArch64 set on Fedora host** (do not install x86-64 host diagnostics):
```sh
cd /x/nuxel-ear-offline
export SYSROOT=/tmp/nuxel-aarch64-sysroot
NUXEL_SKIP_MESSAGES=1 CC=aarch64-linux-gnu-gcc PKG_CONFIG_SYSROOT_DIR="$SYSROOT" \
PKG_CONFIG_LIBDIR="$SYSROOT/usr/lib64/pkgconfig:$SYSROOT/usr/share/pkgconfig" \
  tools/s10plus/a43/build-sms-userspace.sh /tmp/ear-arm64-out
```
Build the changed dialer in the matching ARM64 Fedora userspace:
```sh
mkdir -p /tmp/ear-arm64-out build/out
podman run --rm --platform linux/arm64 --user root \
  --mount type=bind,source="$PWD",target=/nuxel \
  --entrypoint /bin/bash registry.fedoraproject.org/fedora:43 -c '
    set -euo pipefail
    dnf -y install --setopt=install_weak_deps=False gcc pkgconf-pkg-config \
      gtk4-devel libadwaita-devel json-glib-devel sqlite-devel \
      pulseaudio-libs-devel >/dev/null
    cd /nuxel
    gcc -O2 -Wall -Wextra -Wno-unused-parameter -std=gnu11 \
      $(pkg-config --cflags gtk4 libadwaita-1 json-glib-1.0) \
      -I shell/nuxel-shell/nuxel-phone-data -I shell/nuxel-shell/nuxel-common \
      -o /nuxel/build/out/nuxel-dialer \
      shell/nuxel-shell/nuxel-dialer/main.c \
      shell/nuxel-shell/nuxel-phone-data/nuxel-phone-data.c \
      shell/nuxel-shell/nuxel-phone-data/nuxel-radio-client.c \
      shell/nuxel-shell/nuxel-common/nuxel-topbar.c \
      $(pkg-config --libs gtk4 libadwaita-1 json-glib-1.0) -lsqlite3 -lm
    gcc -O2 -Wall -Wextra -Werror -std=gnu11 \
      $(pkg-config --cflags gio-2.0 libpulse-simple) \
      -o /nuxel/build/out/nuxel-incoming-call-watch \
      services/nuxel-incoming-call/incoming-call-watch.c \
      $(pkg-config --libs gio-2.0 libpulse-simple) -lm
    readelf -h /nuxel/build/out/nuxel-dialer | grep -q "Machine:.*AArch64"
    readelf -h /nuxel/build/out/nuxel-incoming-call-watch | grep -q "Machine:.*AArch64"
  '
cp build/out/nuxel-dialer /tmp/ear-arm64-out/nuxel-dialer
cp build/out/nuxel-incoming-call-watch /tmp/ear-arm64-out/nuxel-incoming-call-watch
```
2. **Stage the exact userspace set** (paths match the Fedora rootfs):
```sh
stage=$(mktemp -d)
install -Dm0755 /tmp/ear-arm64-out/nuxel-radiod "$stage/usr/libexec/nuxel/nuxel-radiod"
install -Dm0755 /tmp/ear-arm64-out/nuxel-radio-bridge "$stage/usr/libexec/nuxel/nuxel-radio-bridge"
install -Dm0755 /tmp/ear-arm64-out/nuxel-ofono-bridge "$stage/usr/libexec/nuxel/nuxel-ofono-bridge"
install -Dm0755 /tmp/ear-arm64-out/nuxel-dialer "$stage/usr/bin/nuxel-dialer"
install -Dm0755 /tmp/ear-arm64-out/nuxel-incoming-call-watch "$stage/usr/libexec/nuxel/nuxel-incoming-call-watch"
install -Dm0755 services/nuxel-callaudio-bridge/nuxel-callaudio-bridge.py "$stage/usr/libexec/nuxel/nuxel-callaudio-bridge.py"
install -Dm0755 services/nuxel-sound/nuxel-soundd.py "$stage/usr/libexec/nuxel/nuxel-soundd"
install -Dm0644 services/nuxel-sound/nuxel_audio_outputs.py "$stage/usr/lib/nuxel/nuxel_audio_outputs.py"
install -Dm0755 services/nuxel-s10/bin/nuxel-audio-route.sh "$stage/usr/lib/nuxel/nuxel-audio-route.sh"
install -Dm0755 services/nuxel-s10/bin/nuxel-audio-session.sh "$stage/usr/lib/nuxel/nuxel-audio-session.sh"
install -Dm0755 services/nuxel-s10/bin/nuxel-dbus-session-profile "$stage/usr/libexec/nuxel/nuxel-dbus-session-profile"
install -Dm0644 services/nuxel-bridge/src/api.py "$stage/usr/lib/nuxel/nuxel-bridge/api.py"
install -Dm0644 services/nuxel-bridge/src/bridge.py "$stage/usr/lib/nuxel/nuxel-bridge/bridge.py"
install -Dm0644 tools/s10plus/s5000ap-05/nl.nuxel.Radio1.conf "$stage/etc/dbus-1/system.d/nl.nuxel.Radio1.conf"
install -Dm0644 services/nuxel-radio-bridge/dbus/nl.nuxel.Radio1-bridge.conf "$stage/etc/dbus-1/system.d/nl.nuxel.Radio1-bridge.conf"
install -Dm0644 services/nuxel-ofono-bridge/dbus/org.ofono.conf "$stage/etc/dbus-1/system.d/org.ofono.conf"
install -Dm0644 services/nuxel-s10/dbus/session-local.conf "$stage/etc/dbus-1/session-local.conf"
install -Dm0644 services/nuxel-s10/dbus/session-local.conf "$stage/usr/share/nuxel/etc/dbus-1/session-local.conf"
install -Dm0644 tools/s10plus/s5000ap-05/nuxel-radiod.service "$stage/etc/systemd/system/nuxel-radiod.service"
install -Dm0644 services/nuxel-radio-bridge/systemd/nuxel-radio-bridge.service "$stage/etc/systemd/system/nuxel-radio-bridge.service"
install -Dm0644 services/nuxel-ofono-bridge/systemd/nuxel-ofono-bridge.service "$stage/etc/systemd/system/nuxel-ofono-bridge.service"
install -Dm0644 services/nuxel-callaudio-bridge/systemd/nuxel-callaudio-bridge.service "$stage/etc/systemd/system/nuxel-callaudio-bridge.service"
install -Dm0644 services/nuxel-s10/systemd/nuxel-dbus-session-profile.service "$stage/etc/systemd/system/nuxel-dbus-session-profile.service"
install -Dm0644 services/nuxel-s10/systemd/nuxel-audio-route.service "$stage/etc/systemd/system/nuxel-audio-route.service"
install -Dm0644 services/nuxel-incoming-call/nuxel-incoming-call-watch.service "$stage/etc/systemd/system/nuxel-incoming-call-watch.service"
tar -C "$stage" --xattrs --selinux -czf /var/tmp/ear-userspace.tar.gz .
sha256sum /var/tmp/ear-userspace.tar.gz
```
3. **Owner-present install** (`10.11.12.99` is the assumed tri-link host; set `NUXEL_SSH_KEY`):
```sh
export H=root@10.11.12.99 K=${NUXEL_SSH_KEY:-$HOME/.ssh/nuxel-tri-link_ed25519}
scp -i "$K" /var/tmp/ear-userspace.tar.gz "$H:/var/tmp/ear-userspace.tar.gz"
ssh -i "$K" "$H" 'bash -s' <<'SH'
set -euo pipefail
test "$(cat /proc/asound/card0/id)" = beyondmadera
busctl --address=unix:path=/run/nuxel-wayland/bus call nl.nuxel.Radio1 \
  /nl/nuxel/Radio1 nl.nuxel.Radio1 GetVoiceStatus | grep -q '"calls" "idle"'
backup=$(mktemp -d /var/tmp/nuxel-ear.XXXXXXXX)
echo "$backup" > /var/tmp/nuxel-ear-last-backup
paths=(
  usr/libexec/nuxel/nuxel-radiod usr/libexec/nuxel/nuxel-radio-bridge
  usr/libexec/nuxel/nuxel-ofono-bridge usr/libexec/nuxel/nuxel-callaudio-bridge.py
  usr/libexec/nuxel/nuxel-soundd usr/bin/nuxel-dialer
  usr/libexec/nuxel/nuxel-incoming-call-watch
  usr/lib/nuxel/nuxel_audio_outputs.py usr/lib/nuxel/nuxel-audio-route.sh
  usr/lib/nuxel/nuxel-audio-session.sh usr/libexec/nuxel/nuxel-dbus-session-profile
  usr/lib/nuxel/nuxel-bridge/api.py usr/lib/nuxel/nuxel-bridge/bridge.py
  etc/dbus-1/system.d/nl.nuxel.Radio1.conf
  etc/dbus-1/system.d/nl.nuxel.Radio1-bridge.conf
  etc/dbus-1/system.d/org.ofono.conf
  etc/dbus-1/session-local.conf usr/share/nuxel/etc/dbus-1/session-local.conf
  etc/systemd/system/nuxel-radiod.service
  etc/systemd/system/nuxel-radio-bridge.service
  etc/systemd/system/nuxel-ofono-bridge.service
  etc/systemd/system/nuxel-callaudio-bridge.service
  etc/systemd/system/nuxel-dbus-session-profile.service
  etc/systemd/system/nuxel-audio-route.service
  etc/systemd/system/nuxel-incoming-call-watch.service
)
tar --xattrs --selinux --ignore-failed-read -C / -cpf "$backup/original.tar" -- "${paths[@]}"
alsactl -f "$backup/mixer" store
tar --xattrs --selinux -C / -xpf /var/tmp/ear-userspace.tar.gz
systemctl daemon-reload
systemctl enable nuxel-dbus-session-profile.service nuxel-radiod.service \
  nuxel-radio-bridge.service nuxel-ofono-bridge.service \
  nuxel-callaudio-bridge.service nuxel-incoming-call-watch.service
systemctl restart nuxel-dbus-session-profile.service
systemctl restart nuxel-audio-session.service nuxel-audio-route.service nuxel-soundd.service
systemctl restart nuxel-radiod.service nuxel-radio-bridge.service nuxel-ofono-bridge.service \
  nuxel-callaudio-bridge.service nuxel-incoming-call-watch.service
systemctl is-active nuxel-radiod nuxel-radio-bridge nuxel-ofono-bridge \
  nuxel-callaudio-bridge nuxel-soundd nuxel-incoming-call-watch
SH
```
4. **Physical acceptance matrix** (owner present, phone away from ear first, disconnect externals):
   - **Earpiece isolation (outgoing):** Nuxel Phone and GNOME Calls separately dial only confirmed voicemail `1200` through the GUI; require active `audio_route_verified=true`, low volume, top receiver audible, bottom speaker silent, right amp muted/disabled, HPOUT off, owner `*` within 30 s via acceptance controller. `#`/timeout is FAIL.
   - **Microphone/full duplex:** consenting peer confirms intelligible uplink while receiver plays; check `audio_tx_diag` RMS/NSRC0. If silent, test only the opt-in `NUXEL_NSRC0_DUPLEX_CANDIDATE=1` NSRC1/SIFM1/WDMA1 path with readback and rollback; do not time-slice NSRC0.
   - **Speakerphone transition:** receiver -> speaker -> receiver; confirm only right amp then only left amp, UI matches readback, and return to earpiece caps software volume at 20%.
   - **Volume/mute:** test 0/20/50/100, mute affects uplink only, unmute does not change route, and speaker->earpiece cannot leave a high speaker level on receiver.
   - **Incoming/outgoing + cleanup:** incoming ringing must not open receiver; answer selects earpiece; reject/waiting must not reroute active call; hangup removes `/run/nuxel-radio/call-audio.state`, restores `ABOX Audio Mode=0`, NSRC0=8 and multimedia route, with no stranded call stream.
   - **Audio regressions:** media speaker, Bluetooth A2DP, USB-C headset and 3.5 mm jack still route and retain their volumes; call ownership defers multimedia repair only during a live call.
   - **Persistence/recovery:** after all acoustic gates pass, one coordinated reboot and repeat earpiece + microphone checks; restart radiod idle; no seamless mid-call reconnect claim.
5. **Rollback:** owner ends the test call; stop `nuxel-callaudio-bridge`, `nuxel-ofono-bridge`, `nuxel-radio-bridge`, `nuxel-radiod`, `nuxel-soundd`, `nuxel-audio-route`; restore `tar --xattrs --selinux -C / -xpf "$(cat /var/tmp/nuxel-ear-last-backup)/original.tar"`; `systemctl daemon-reload`; restart previously active services. Restore the saved mixer only if card identity is unchanged. Never restore it after card renumbering. No TWRP or kernel flash is part of this rollback.
