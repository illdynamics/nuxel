# PWN-BTAUDIO-FINAL — exact current state
Date: 2026-12-15. Target: Samsung Galaxy S10+ Exynos beyond2lte. Branch: cs/pwn-btaudio-final. Baseline main: 9cdf9990dd198d700c9f36a49fb6956078a20f50 (v0.9.80-beta, sensor PR #128). No other feature branch merged. Offline source inspection only; no live handset commands, compiled kernel, firmware deployment or physical audio test executed in this preparation.

## Evidence ledger
| Layer | Evidence | Current confidence |
|---|---|---|
| Hardware | configs/nuxel/bluetooth/bluetooth.json identifies BCM4375, vendor HCD bcm4375B1_semco.hcd | device design, not present-day measurement |
| Kernel | kernel/s10plus/patches/0004-nuxel-abox-boot-done-and-bt-hciuart.patch enables HCIUART, H4, 3WIRE | source patch, running kernel must be checked |
| Historical HCI | docs/a73/BLUETOOTH-STATUS.md and docs/performance/A75/02D-BLUETOOTH-LOCATION-STATUS.md: older kernel had rfkill, no hci0 | superseded as a blanket blocker |
| Later HCI | docs/beta-finalization/live/evidence/pwnage-38000/07-bluetooth.txt dated 2026-10-29: public controller enumerated, Powered yes, BlueZ active, AVRCP UUIDs, no listed devices | historical physical controller proof, NOT pairing or A2DP proof |
| Transport | services/nuxel-s10/systemd/nuxel-bluetooth.service expects /dev/ttySAC1, /lib/firmware/BCM4375B1.hcd and /usr/lib/nuxel/nuxel-bluetooth-up, Type=simple, on-demand | missing tracked helper by exact tree/name inspection; find actual handset helper and its provenance; fresh image reproducibility unresolved |
| Firmware | historical config uses multiple names; fixture HCD files exist | fixtures are NOT real firmware; verify actual owner-supplied HCD hash and licensing |
| Audio components | same 38000 capture lists libspa-bluez5.so and SBC/AAC/other codec modules | historical package presence; no Audio Source UUID in captured controller listing, no transport proof |
| Rootfs | images/s10plus/build-phone-rootfs-inside-fedora.sh installs BlueZ, bluez-deprecated, pipewire, wireplumber, pipewire-utils and the transport unit; weak deps disabled | verify effective RPM provider for Bluetooth SPA, Pulse, helper, btattach, firmware staging; no blind package assumptions |
| Power | services/nuxel-bridge/src/hw_providers.py bluetooth_set_power and services/nuxel-s10/bin/nuxel-interface-state manage desired state and service start/stop | source path exists; actual Adapter1.Powered transition and stop ordering need validation |
| Policy | configs/nuxel/bluetooth/main.conf.d/60-nuxel.conf says AutoEnable=false, dual mode, no embedded keys | check whether installed BlueZ actually reads drop-ins; desired ON should explicitly power controller after attach |
| UI | pwa/nuxel-apps/settings/index.html and hardware-settings.js expose controller, scan, list, pair, connect, disconnect, trust, remove | source exists; no live wizard validation |
| API | services/nuxel-bridge/src/api.py gates power by bluetooth:manage; scan/info by bluetooth:scan; mutations by bluetooth:connect | preserve permissions; no new RPC or privileges added |
| Network Manager | pwa/nuxel-apps/network-manager/js/network-manager.js exposes Wi-Fi/DNS/VPN/ZeroTier/USB, not Bluetooth audio; network_manager.py handles PAN/NAP separately | Settings is selected as single wizard surface; optional deep-link from Network Manager |
| Audio server | services/nuxel-s10/systemd/nuxel-audio-session.service and bin/nuxel-audio-session.sh run standalone PipeWire, WirePlumber, Pulse compatibility in /run/nuxel-wayland, typically root | seat-monitor eligibility and BlueZ endpoint registration must be measured; do not start a second server |
| Built-in sink | configs/s10plus/pipewire/50-nuxel-s10-alsa.conf static alsa_output.hw_0_1, 48k stereo, priority.session=1000, never suspend | preserve ABOX/RDMA1; default selection can favor built-in; inspect actual stream links |
| Amp | apps/nuxel-amp/nuxelamp/engine.py _make_sink prefers pipewiresink, falls back autoaudiosink/pulsesink | no Bluetooth-specific decoder required; prove native stream relocation, not only Pulse routing |
| Notes | pwa/nuxel-apps/notes/js/notes.js uses #note-title, focus and autosave | test with new disposable note; no reading unrelated notes |
| Existing tests | tests/pwnage37000/test_bluetooth_audio_37000.py, tools/s10plus/a33/tests/hw-subsystems/test-bluetooth-diag.py | historical offline test contracts; not rerun here |
| JBL | owner states JBL Charge 4 ready to pair | no live address, connection, codec, packet counters or audible playback yet |

## Confirmed defects and preparation
Commit 0b87218c5560840df19befcfa06224f6c51e7fc3 fixes unconditional scan success (now requires evidence of discovery, rejects explicit failures), parses NEW device events and validates addresses, reads live info for cached list within a bounded enrichment budget, rejects synthetic successful info and CLI-only connect/pair/disconnect banners, bounds subprocess timeouts, removes automatic rfkill unblock on change, adds Settings Pair & connect wizard and per-device action names, blocks overlapping wizard actions in the UI and keeps scan results rather than immediately overwriting them with a cache refresh. Removal requires owner confirmation in UI. Six regression tests in tests/pwnage37000/test_btaudio_final.py were added, NOT executed during connector-only work. No changes to Amp, telephony mixer, GNSS or sensors. No claim that these patches fix audio routing yet.

## Remaining blockers / uncertainties
1. Exact running kernel and transport helper provenance; source tree lacks named helper and no reproducible install line was identified in the inspected rootfs builder. Check systemd unit, live executable, firmware alias, serial attach process and cold boot. Do not invent patchram baud/reset sequence.
2. HTTP power endpoint currently sets success from actuator result, not actual Adapter1.Powered; actuator starts units but does not itself call bluetoothctl power on. Existing D-Bus QS path needs comparison. Stop sequence soft-blocks before stopping despite comment. Correct shared authoritative power and persist only explicit desired state; test OFF race.
3. BlueZ configuration merge behavior, pairing agent availability, Just Works/PIN/confirmation handling, discovery cleanup, concurrent requests, stale events, multiple adapters, list error handling and browser/bridge request timeouts need live and regression coverage. CLI list enrichment may leave unknown state when deadline exhausted. Wizard uses explicit selection, not auto-pair of arbitrary devices; Trust is separate.
4. WirePlumber BlueZ monitor/seat eligibility, exact package versions, permissions, codec negotiation, A2DP sink creation, default metadata and stream migration remain unknown. The archived controller UUID list is not proof of A2DP endpoint registration.
5. Native playback acceptance, disconnect fallback, reboot pairing and power persistence, Wi-Fi coexistence and suspend/resume all unverified. HFP headset call/mic is a separate profile gate, not required to claim JBL A2DP playback; report its status separately.
6. No TWRP assumed: userspace first; only if running kernel lacks needed transport and cannot load a supported module, consider owner-approved kernel flash after rollback and exact device identity.
7. Do not bump version until acceptance; current main v0.9.80-beta. No merge requested.

## 2026-12-16 update — A2DP glitch/speed root cause fixed (v0.9.90-beta)

Owner report: music on the JBL Charge 4 played but was **sped up and glitched
every 1.5–2 s**. Root cause proven from the live link and the snapshot:

- `stty -F /dev/ttySAC1` reported `115200 baud` (the patchram speed) while the
  H4 line discipline was attached. 115200 8N1 = 11.5 KB/s.
- Snapshot `sinks.txt`/`cards.txt`: JBL `bluez_output…` `a2dp-sink`, codec
  `sbc`, 48 kHz stereo, `MediaTransport1` active. Stereo SBC at 48 kHz needs
  ≈ 43 KB/s (345 kbps) — 3–4× the UART capacity. The controller starved, so
  SBC frame timing arrived late/discontinuous: the sped-up hiccup.
- Exact protocol: upstream `drivers/bluetooth/hci_bcm.c` `bcm_set_baudrate()`:
  opcode `0xFC18`, payload `{ __le16 zero; __le32 baud_rate; }`; the
  command-complete arrives at the OLD speed, the host switches after. This
  kernel has `CONFIG_BT_HCIUART_H4` only (no `CONFIG_BT_HCIUART_BCM`), so the
  switch is done from userspace before `btattach`.
- Firmware provenance: device `/lib/firmware/BCM4375B1.hcd` sha256
  `35fd013f…` == vendor image `bcm4375B1_semco.hcd`.
- Vendor libbt-vendor (`~/x/nuxel/packs/…vendor.raw.img`) confirms Samsung
  sets a post-init UART speed (HW_CFG_SET_UART_BAUD_2 / UartBaudRate).

Implemented: `nuxel-bcm4375-patchram.py` sends 0xFC18 after patchram and sets
the host termios speed (default 3000000); `nuxel-bluetooth-up` exports
`NUXEL_BT_BAUD`, records the effective baud, and execs
`btattach -B /dev/ttySAC1 -P h4 -S "$ATTACH_BAUD"` (fallback 115200 on
refusal). The `exec btattach` main-PID lifecycle is unchanged (stop 0.177 s).

Live verified on handset (2026-12-16): patchram ok 1247/0; `baud_switch
3000000 ok`; `stty` 3000000 crtscts; adapter powers on and a bounded scan
discovers peers at 3 Mbaud; OFF→ON cycle reaches 3 Mbaud again.

Still open: the physical JBL was powered off during this run
(`br-connection-page-timeout`, not in scan), so the audible Notes YES/NO retest
at 3 Mbaud is pending. HFP/HSP call/mic audio remains a separate untested
profile. Version bumped to v0.9.90-beta; no merge performed here.
