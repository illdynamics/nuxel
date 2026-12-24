# Run Ledger — Operation PWN BTAUDIO FINAL

Date: 2026-12-15 UTC target `root@10.11.12.99` (ZeroTier), branch `cs/pwn-btaudio-final`.

| UTC | Step | Command / action | Expected | Actual | RC | Evidence |
|---|---|---|---|---|---|---|
| 22:20 | baseline | Read preparation docs and commits | Complete context | Complete | 0 | local |
| 22:21 | offline tests | pytest focused + diag fixtures + node --check + diff --check | all pass | 1 failed in old audio unit assertion; diag fixtures 5 fail due expected stale fixture policy; node/diff pass | 1 | local run |
| 23:07 | live snapshot | `nuxel-btaudio-snapshot.sh` read-only | baseline state | Bluetooth off/rfkill soft-blocked; no hci0; missing helper; audio session active | 0 | live-baseline/ |
| 23:08 | transport live | `rfkill unblock bluetooth; systemctl start nuxel-bluetooth.service` | hci0 attaches | Patchram ok 1247 fail 0; btattach; hci0 appeared after ~20s | 0 | journal captured on handset |
| 23:09 | BlueZ live | start bluetooth.service; power on | adapter powered | hci0 powered yes; A2DP/Audio Source/Audio Sink UUIDs; endpoints registered | 0 | commands above |
| 23:10 | WirePlumber diagnosis | debug run; compare with no local config | identify reason A2DP endpoints absent | logind seat state offline with `monitor.bluez.seat-monitoring`; default profile loads monitor but leaves it offline; `-p main-systemwide` loads BlueZ monitor and endpoints register | 0 | /tmp/wpfg*.log on handset |
| 23:18 | PipeWire fix deployed | session uses WirePlumber `main-systemwide`; A2DP endpoints registered | JBL A2DP device appears on connect | after scan + pair JBL discovered as `JBL-MAC`; paired/trusted/connected; JBL device/sink created with codec sbc profile a2dp-sink; transport State active, UUID Audio Source, config A2DP | 0 | live command outputs |
| 23:20 | routing diagnosis | soundd `outputs` revealed owner persisted manual preference Phone speaker | select JBL via soundd (`select-output pipewire:bluez_output...`) | soundd changed default sink to JBL, Amp stream linked to JBL playback_FL/FR only | 0 | live status |
| 23:22 | Amp live | launched nuxel-amp with existing playlist MP3; opened Notes via launcher command FIFO; created new disposable note via AT-SPI press `+`; blank Title focused | Amp playing to JBL; Notes blank Title focused | confirmed Nuxel Amp stream active on JBL sink; MediaTransport1 active SBC; README owner question asked in log/UI | 0 | `OWNER_TITLE='' focused True showing True`; note new created |
| 23:23 | owner trial #1 | 30s Notes Title observation | case-insensitive YES/NO | `NO_RESPONSE` (Title remained blank after 30s) | timeout | technical routing showed JBL before silence; no YES inferred |
| 23:25 | routing stability fix | discovered soundd manual output was phone speaker and reset after ~2s; selected JBL through authoritative soundd socket | JBL remains default | soundd current_id = pipewire:bluez_output.JBL-MAC-underscore.1; `wpctl` status star on JBL; `pw-link` Amp only to JBL | 0 | live status |
| 23:26 | owner trial #2 | 30s Notes Title observation | YES/NO | `NO_RESPONSE`; noted current Title blank focused | timeout | no completion claim |
| 22:27 | source work | integrate reproducible helper, transport fixes, WirePlumber profile, routing persistence into repo | pending | pending | — | pending |

Notes: MAC retained only in local private evidence; do not publish. Owner response has not yet been a YES; mission not complete. Root cause of missing A2DP was WirePlumber systemwide/logind seat mismatch (fixed by main-systemwide profile) plus soundd owner `select-output`, not a mock sink.


## Session 2 (continued) — 2026-12-15 22:45–23:00 UTC

| UTC | Step | Command / action | Expected | Actual | RC | Evidence |
|---|---|---|---|---|---|---|
| 22:48 | live check | ssh root@10.11.12.99 read state | persisted ON restores BT | boot ffcc3a53 up 7m; nuxel-bluetooth+bluetooth+audio-session active; hci0 attached; adapter Powered yes; A2DP endpoints registered (main-systemwide); adapter ADAPTER-MAC | 0 | live-224900/ |
| 22:49 | snapshot | `nuxel-btaudio-snapshot.sh` read-only on handset | baseline | saved to evidence/pwn-btaudio-final-20261215/live-224900 | 0 | live-224900/ |
| 22:49 | pairing persistence | `bluetoothctl devices`, `/var/lib/bluetooth` | JBL still paired from 23:18 run | NO paired device; JBL `info` dir gone; only `/var/lib/bluetooth/<adapter>/cache/JBL-MAC` (Name=JBL Charge 4) remains. Adapter dir mtime changed 23:42:08 (patchram/attach time) | 0 | ssh output |
| 22:50 | JBL discovery | bluetoothctl 25s + 35s scan + 10min background scan to /tmp/bt-scan-bg.log | JBL Charge 4 advertises | NOT seen in any scan; only Slaapkamer/…/Panasonic nearby; JBL powered off/asleep or bonded to another device | 0 | ssh output, /tmp/bt-scan-bg.log |
| 22:50 | BlueZ config | `/etc/bluetooth/` listing | 60-nuxel.conf installed | **NO main.conf.d on device**; BlueZ 5.87 binary has no drop-in support (`strings` shows only `%*s/main.conf`); `AutoEnable` defaults true in main.conf; rootfs builder never installs configs/nuxel/bluetooth/main.conf.d/60-nuxel.conf | 0 | ssh output |
| 22:52 | offline tests | test-bluetooth-diag.py | pass | 5 fails: fixtures missing sys/class/bluetooth/hci0 (adapter stage absent). Added hci0 to ready/blocked/nofw fixtures → all PASS. Existing fault predates branch | 0 | local |
| 22:53 | device code | `/usr/lib/nuxel/nuxel_audio_outputs.py` sha c2b2b75… (Dec 7) | BT preference deployed? | **NOT deployed**: device module lacks `automatic-bluetooth`; repo worktree (not committed yet) has it | 0 | ssh output |
| 22:53 | scan update | /tmp/bt-scan-bg.log | JBL found | still not found; scan continues to 23:00 | 0 | /tmp/bt-scan-bg.log |

Notes: JBL Charge 4 has not advertised since the reboot at 23:41. Blocked on physical speaker state (power/pairing mode) — recorded, not guessed. All independent work continues.


## Session 3 — 2026-12-16 00:30–00:40 UTC (live handset, root@10.11.12.99)

Boot ID at start: up 58 min, kernel 4.14.253-gf7194c1d15ed-dirty #5, version v0.9.73-beta, hostname WIN-CLIENT.
Baseline: Bluetooth soft-blocked, nuxel-bluetooth/bluetooth inactive, audio-session active with
`wireplumber -p main-systemwide` (seat fix present), JBL NOT paired (no /var/lib/bluetooth/<adapter>/<JBL>),
JBL address JBL-MAC only in `cache/Name=JBL Charge 4` from the 23:20 discovery.

| UTC | Step | Command / action | Expected | Actual | RC | Evidence |
|---|---|---|---|---|---|---|
| 00:31 | rollback | cp original helper/patchram/audio-session/audio-outputs/hw_providers/main.conf/hardware-settings.js to /var/lib/nuxel/pwn-btaudio-rollback/ | rollback set | 7 files saved | 0 | ls |
| 00:31 | deploy helper | scp repo nuxel-bluetooth-up + nuxel-bcm4375-patchram.py to /usr/lib/nuxel | tracked helper deployed | sha256 198a0cbe… / 11879bee… | 0 | ssh |
| 00:31 | deploy bridge | scp repo hw_providers.py (readback power) to /usr/lib/nuxel/nuxel-bridge; restart nuxel-bridge | new power lifecycle | active; _bluetooth_adapter_state present | 0 | ssh |
| 00:31 | BT ON | `/usr/lib/nuxel/nuxel-interface-state set bluetooth on` | hci0 + Powered yes readback | rfkill unblock; hci attached; bluetoothctl power on rc=0; readback powered=true, hci_present=true | 0 | 20.9 s, patchram 1247 ok 0 fail |
| 00:32 | endpoints | journalctl -b -u bluetooth \| grep Endpoint registered | A2DP endpoints register | 52 registrations, incl. A2DPSource/sbc, A2DPSink/aac, ldac, opus | 0 | journal |
| 00:32 | scan 1 | bluetoothctl --timeout 22 scan on | discover peers | found NEIGHBOUR-5, NEIGHBOUR-2 Slaapkamer 1, NEIGHBOUR-3 Slaapkamer2, NEIGHBOUR-4, NEIGHBOUR-1 Panasonic; NO JBL | 0 | scan log |
| 00:33 | scan 2 | 180 s background scan | discover JBL | still NO JBL Charge 4; only the same 4-5 neighbours | 0 | /tmp/bt-scan-180.log |
| 00:33 | wireplumber crash | killed wireplumber (manual restart test) | supervisor restarts | crashed (glibc heap corruption in wp_impl_node_finalize) and supervisor subshell DIED under `set -e` — no wireplumber afterwards. Rediscovered real bug. | — | journal; fixed below |
| 00:33 | fix supervisor | repo nuxel-audio-session.sh: `wireplumber … ‖ rc=$?` so `set -e` does not kill the loop; deployed; `systemctl restart nuxel-audio-session` | wireplumber back + endpoints | wireplumber -p main-systemwide pid 110617 running; endpoints re-registered | 0 | journal |
| 00:35 | Settings wizard | deployed repo hardware-settings.js to /usr/share/nuxel/pwa/nuxel-apps/settings/ (backup kept) | pair-connect wizard live | sha256 8f73db11… matches repo | 0 | ssh |
| 00:35 | BlueZ config | applied 60-nuxel.conf policy into /etc/bluetooth/main.conf (backup main.conf.orig) | effective policy | Name=… Class=0x5A020C ControllerMode=dual Experimental=true JustWorksRepairing=confirm Policy.AutoEnable=false | 0 | grep main.conf |
| 00:36 | BlueZ restart | systemctl restart bluetooth; adapter came back Powered: no (AutoEnable obeyed) | default off | Powered: no | 0 | bluetoothctl |
| 00:36 | power on + endpoints | bluetoothctl power on; journal endpoints | Powered yes, endpoints | Powered yes; 52 endpoint registrations; wireplumber stayed alive | 0 | journal |
| 00:36 | soundd policy | deployed repo nuxel_audio_outputs.py (automatic-bluetooth + BT volume cap) to /usr/lib/nuxel/; restart nuxel-soundd | BT preferred automatically, speaker fallback | outputs: mode=manual, preferred_id=pipewire:bluez_output.JBL-MAC-underscore.1 "JBL Charge 4", fallback=alsa:beyond-madera:rdma1 | 0 | soundd output |
| 00:37 | scan 3 | 15 s scan + 25 s scan | discover JBL | no JBL advertisement; only neighbours | 0 | scan log |
| 00:37 | direct probe | bluetoothctl connect JBL-MAC (previously discovered JBL address) | speaker reachable | "not available" — speaker not advertising / off | 0 | cli |
| 00:38 | tests | pytest tests/pwnage37000/test_btaudio_final.py (13) + test_bluetooth_audio_37000.py (16) + diag fixtures | pass | 13/13, 16/16, diag PASS | 0 | local |
| 00:39 | fix | nuxel-bluez-mainconf.py accepted only `PATH PATH --check`; builder invokes `--check` FIRST → FileNotFoundError. Fixed to accept --check in any position + 2 regression tests | builder check works | 15/15 tests | 0 | local |

Open blocker: JBL Charge 4 is not advertising (not seen in 5 separate scans totalling ~7 min; direct connect to its
previously discovered address returns "not available"; absence of a bond means the speaker must be in pairing mode).
Owner action needed: power the JBL Charge 4 and press its Bluetooth/pairing button.

## Session 3b — 00:39–00:46 UTC

| UTC | Step | Actual | RC |
|---|---|---|---|
| 00:39 | backend enrich | hw_providers BluetoothManagerProvider parses Bluetooth Class, icon, RSSI (from info + CHG lines) | 0 |
| 00:39 | wizard UI | hardware-settings.js: device type from icon/class, RSSI dBm, flags, Untrust (trust trusted=false), Disconnect/Connect context, Forget, Media audio output card (soundd audio status + select-output) | 0 |
| 00:39 | index.html | added Media audio output card in the Bluetooth tab (device index also keeps its live location-policy block) | 0 |
| 00:40 | JS test | tests/pwnage37000/test_bluetooth_wizard_js.js (node VM harness) PASS | 0 |
| 00:40 | pytest | test_btaudio_final.py 17 + test_bluetooth_audio_37000.py 16 = 33 passed; diag PASS | 0 |
| 00:41 | deploy | hw_providers.py + hardware-settings.js + patched index.html to handset; bridge active | 0 |
| 00:42 | commit | 213d26e7 on cs/pwn-btaudio-final | 0 |
| 00:44 | scan 4 | 120 s scan: found NEIGHBOUR-6 (LE random, unknown vendor UUID FCF1, NOT JBL), neighbours; NO JBL Charge 4 | 0 |
| — | blocker | JBL Charge 4 not advertising: 6 scans (~9 min total) since 00:32; direct connect to previously discovered address -> "not available"; no bond present -> speaker must be powered/pairing. NEEDS_OWNER_ACTION. | — |

## Session 3c — 00:41–00:47 UTC (power lifecycle hardening)

| UTC | Step | Actual | RC |
|---|---|---|---|
| 00:41 | OFF cycle test | `nuxel-interface-state set bluetooth off`: readback hci_present=false, rfkill soft-blocked=true, adapter powered=None — BUT `systemctl stop nuxel-bluetooth` timed out at 10s and logged error | 0 (success but error recorded) |
| 00:42 | root cause | helper runs `btattach … | while … done &` — btattach is an orphan grandchild; systemd SIGTERM only reaches main shell; cgroup stays busy 15s (DefaultTimeoutStopSec); systemd aborts (result exit-code) and Restart=on-failure re-attaches right after OFF | — |
| 00:43 | fix | helper: after patchram `exec btattach -B /dev/ttySAC1 -P h4 -S 115200` (btattach exits 0 on SIGTERM, detaches hci0). regression test added | 0 |
| 00:43 | stop timing | after deploy: `systemctl stop nuxel-bluetooth` = 77 ms, inactive, no btattach, hci0 gone | 0 |
| 00:44 | OFF/ON cycle | OFF: success, readback adapter absent + rfkill blocked, error=None; persisted bluetooth=false; both units inactive. ON: success, hci attached, Powered yes, error=None | 0 |
| 00:44 | endpoints after cycle | 117 cumulative "Endpoint registered" in bluetooth journal (52+52+13) | 0 |
| 00:45 | scan 5 | 15s scan: only Panasonic + Slaapkamer 1; NO JBL. | 0 |
| 00:46 | commit/push | 0ce61b3d pushed to origin/cs/pwn-btaudio-final | 0 |
