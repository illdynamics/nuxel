# PERF08 Live Device Baseline (pre-deployment)

Captured at device uptime 4 min (device recently rebooted).

## Identity
- Hostname: WIN-CLIENT (spoofed Windows identity)
- Kernel: Linux 4.14.253-gf7194c1d15ed-dirty #1 SMP PREEMPT aarch64
- Hw: Samsung SM-G975F (Exynos 9820), Android bootloader G975FXXSEFUL1, SELinux enforcing
- Installed Nuxel version: v0.9.17-beta
- Installed cache version: v0912-appicons02 (PR #82 phone-icon fix already live)

## Live docroot
- /usr/share/nuxel (nuxel-web-server.py on :8000, loopback)
- launcher served at /pwa/nuxel-home/index.html

## Installed hashes (pre-deploy)
- js/launcher.js: b769dba39699a5163124ca69259d495d4693cb8e0f4f32bbf042535c51e9dcc3
- js/scroll-indicators.js: a5d51cd76677f6ddb34b7d8782a5f5bbc17401dd615d5f372bdc3f600319b2c5
- sw.js: 70ce9cdef183f07924f3f22852303a807aafc161232c4690723d9bc5df1addf0

## systemd
- Failed units: 0
- Running services (key): ModemManager, NetworkManager, nuxel-wayland (phoc+Home), nuxel-wl-fb, nuxel-web, nuxel-radiod, nuxel-bridge, nuxel-button-manager, nuxel-touch-arm, nuxel-http-bridge, systemd-resolved/timesyncd

## Network
- wlan0 UP, connected "Nuxel Ziggo5501109", 192.168.178.167, default route via 192.168.178.1
- rmnet0/rmnet1 UP (cellular data), nuxclat (IPv4 cellular translator), ztly5zthnf (ZeroTier 10.11.12.99), usb0 (10.100.10.1), wlan1 (10.42.0.1 hotspot)
- ModemManager: no modems exposed (native nuxel-radiod is authority)

## Radio
- nuxel-radiod active (S5000AP SIPC5/RFS), drop-ins: production-boot, data-path, sms-storage, native-data, ims-pdn, sdp-dump, call-mic, voice-nb, call-upmix, play-default

## Memory
- Mem total 7419MB, used 1581MB, free 5046MB, available 5837MB, swap 0

## Radio (native nuxel-radiod, authoritative)
- SIM state: "ready" (USIM present, 1 USIM app)
- Data session: ACTIVE, RAT LTE, REGISTERED_HOME, PLMN 20408 (Vodafone NL), APN internet
- IPv6: 2a02:a420:26ec:3064:... (rmnet0), CLAT active (nuxclat, IPv4 192.0.0.2)
- CS registration: DENIED (IMS PDN present; VoIP scheduling)
- Baseband: G975FXXSEFUJ2

## Lock state (non-credential)
- /run/nuxel/lock-enforcement.state: {"locked":false,"home_raised":false,"active_app":""}
- /run/nuxel/foreground.state: locked=0 native=0 app_id=

## Frame timing (baseline, idle)
- /run/nuxel-wl-fb.state: FRAMES_OK total=1127 fps_1s=3 failures=0, blit_avg=0ms pan_avg=9ms capture_avg=6ms compare_avg=3ms, out=720x1520 src=720x1520 scale=2 panel=1440x3040
- frame_p50/p95/p99 = -1 (no frames presented in this idle sampling window)

## CPU (baseline snapshot)
- Governor: schedutil (all cores), curr freq 1.95GHz
- Temps: 48/45/44/39/38/33/29 C
- Top CPU: WebKitWebProcess 11%, nuxel-pwa-host 4.2%, WebKitNetworkProcess 3.4%, phoc 2.8%, nuxel-radiod 2.6%, nuxel-wl-fb 1.6%

## Pre-reboot verification (candidate PERF08 deployed)
- Cache namespace active: nuxel-static-v0917-perf08-touch01 (new SW installed)
- Lock state: locked=true (my test lock), consistent across lock-enforcement.state + security/lock-state.json
- No failed systemd units
- Radio: LTE REGISTERED_HOME PLMN 20408, SIM ready, data ACTIVE, LTE curl HTTP 200 (0.18s), WiFi HTTP 200 (0.17s)
- nuxel-amp 0.3.0-1.fc43.noarch installed + functional (matches local RPM sha256 0610e210...)
- Screen-lock-delay 5s default: config /etc/nuxel/display/screen-timeout.json lock_after_off_ms=5000
- Phone icon: apps.js nuxel-dialer -> /assets/app-icons/nuxel-phone-appicon.png (already deployed)
- Bootmode: CHARGER_LPM (wired charger connected), touch-arm ARMED_OK sec_touchscreen event2, touch points captured
- Drawer-cycle CPU (ticks/100s over 5 cycles): baseline WebKit 585, candidate 628 (~7% within noise; touch-scroll hotpath not exercised by FIFO toggle)

## Final released state (post-reboot + post-merge)
- PR #81 MERGED into main (merge commit 8e011959)
- Version: v0.9.18-beta (repo + device manifest pwa_version)
- Cache epoch: v0917-perf08-touch01 (repo + device)
- Device: BOOTMODE=NORMAL, touch registered, 0 failed units, lock=true (normal boot), SIM ready
- nuxel-amp 0.3.0-1.fc43.noarch installed
- Deployed launcher.js hash 9b0df679... matches main
- Offline: PERF08 hotpath/drawer/lock/auth/edge/drag/desktop tests all PASS
- Pre-existing (NOT PERF08): boot-surface-contract 3 failures (apps.js registry_version 21 vs 18, penguru 192/512 icons missing) — reproduce on baseline 2f1facf3
