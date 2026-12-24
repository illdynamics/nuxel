20261216T005114Z baseline remote collection
20261216T005114Z baseline captured

## Session 4 — 2026-12-16 02:20–02:45 UTC (glitch/speed fix, host `wicked`)

| UTC | Step | Command / action | Expected | Actual | RC | Evidence |
|---|---|---|---|---|---|---|
| 02:21 | reachability | ssh root@10.11.12.99 | Nuxel shell | first attempt timed out; phone was in TWRP recovery (adb R58M75KDB2X) | 1 | ssh/nc |
| 02:22 | recovery | `adb shell reboot` from TWRP | boot Nuxel | phone rebooted; ZT 10.11.12.99 UP; kernel 4.14.253-gf7194c1d15ed-dirty #5; BT/bluetooth/audio-session active | 0 | ssh |
| 02:23 | state | bluetoothctl devices; connect JBL | JBL paired + connected | JBL paired/trusted persisted across reboot; `connect` -> `br-connection-page-timeout` (speaker off/asleep); scan sees 4 neighbours, no JBL | 0 | ssh |
| 02:24 | diagnosis | snapshot 00:56:40Z: sink a2dp-sink/sbc 48 kHz, clock 48 kHz quantum 1024, allowed-rates [48000]; `stty -F /dev/ttySAC1` -> 115200; SBC stereo 24–43 KB/s vs 11.5 KB/s at 115200 | throughput limit | **115200 baud UART = 3-4x below A2DP SBC stereo** → starved controller = sped-up/hiccup every 1.5–2 s | 0 | snapshot/ |
| 02:25 | provenance | extract vendor `libbt-vendor.so`, `bcm4375B1_semco.hcd` from `~/x/nuxel/packs/…vendor.raw.img` | confirm baud mechanism + firmware | libbt-vendor sets UART speed post-init; device `/lib/firmware/BCM4375B1.hcd` sha256 == vendor `bcm4375B1_semco.hcd` | 0 | local /tmp |
| 02:26 | protocol | upstream kernel `hci_bcm.c` `bcm_set_baudrate()`: opcode 0xFC18, `{le16 zero; le32 baud}`; complete arrives at OLD speed, host switches after | exact format | confirmed (no in-kernel BCM proto in this kernel: only H4) | 0 | kernel source fetch |
| 02:28 | code | patchram: add `set_baud()` 0xFC18 + termios; helper: `NUXEL_BT_BAUD` (default 3000000), effective-baud file, `btattach -S "$ATTACH_BAUD"` | helpers updated | done; tests updated + 3 new tests | 0 | repo |
| 02:29 | tests | pytest test_btaudio_final.py 19 passed; test_bluetooth_audio_37000.py 16 passed; diag suite PASS; node --check ok | pass | pass (11 pre-existing failures in test_pwnage37000.py / test_audio_persistence_40000.py also fail with change stashed) | 0 | local |
| 02:30 | deploy | backup to /var/lib/nuxel/pwn-btaudio-rollback-baud; scp helpers to /usr/lib/nuxel; `systemctl stop bluetooth nuxel-bluetooth; start nuxel-bluetooth` | 3 Mbaud attach | patchram ok 1247 fail 0; `baud_switch 3000000 ok`; Main PID `btattach -B /dev/ttySAC1 -P h4 -S 3000000`; `stty` 3000000 crtscts | 0 | ssh |
| 02:31 | verify link | bluetoothctl power on; scan | controller works at 3 Mbaud | Powered: yes; scan discovers 4 devices (TX/RX OK) | 0 | ssh |
| 02:33 | cycle | stop -> 0.177s; start -> 3000000 again; power on; scan | clean OFF/ON | stop 0.177s, no re-attach; restart reaches 3 Mbaud; Powered yes; scan 4 devices | 0 | ssh |
| 02:34 | JBL | repeated connect/scan | audible retest | JBL remains off (page-timeout; not in scan) — physical retest pending owner | 0 | ssh |
| 02:35 | version | bump 0.9.80-beta -> 0.9.81-beta (VERSION, manifests, meson, metainfo, bridge/portal, ota/vm, js) + CHANGELOG + docs/release/0.9.81-btaudio-uart-speed.md + README | consistent | done | 0 | repo |
