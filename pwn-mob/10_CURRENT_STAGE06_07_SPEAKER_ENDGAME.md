# Stage 06/07 continuation — speaker-first (2026-12-07)

The original pwn-mob tree is recovered verbatim from 447fc74f8eedf85e24d3591799af8ba3b187bf0c. Its reports and gate JSON are HISTORICAL, not current live acceptance. Do not execute obsolete firmware bring-up or vendor fallback instructions on a working modem. Current scope overrides old route priorities: speaker + built-in microphone first, earpiece/jack/USB-C/Bluetooth deferred; no Android userspace dependencies.

Owner reports outbound 1200 audible, an outbound call rang at a consenting relative, and inbound ring reached Nuxel but answering was not demonstrated. Neither two-way speech nor cold-boot persistence is thereby proven.

## Execution

1. Reconcile current main, live binary provenance and native radio ownership; preserve graphics build, BOOT/DTBO, recovery, protected partitions and USB/SSH.
2. Run Stage 06 gates from 06_SIM_LTE_MODEMMANAGER.md; reconcile native Radio1 / NetworkManager implementation rather than mandate a fake ModemManager. Test real SIM, LTE route-bound HTTPS, DNS and counters without losing management. Check reconnect, airplane, daemon restart and reboot; keep IMS/data routing independent.
3. Build and run canonical s5000ap-05 tests including test_volte_call, audio_call, IMS registration/recovery, SMS and data. Add regressions for inbound answer, CANCEL, ACK, BYE, rejected route, pending state and acceptance IDs. Verify on device with exact hashes; do not claim this PR was built or flashed offline.
4. Only autonomous outbound RF destination: literal 1200. One call at a time; bounded attempts, no unattended repeated calls, no emergency/premium/other calls. For owner-present acoustic checks use NUXEL_OWNER_PRESENT=1 tools/telephony/audio-acceptance/acceptance-controller.sh 2 speaker <short-commit>. Owner * / # is local, not transmitted; no recordings. Use real UI and confirmed speaker route. 1200 downlink alone cannot prove uplink.
5. For incoming test a consenting second handset calls Nuxel; no automated callback. Verify lockscreen/Phone Answer -> Radio1 -> SIP 200/ACK -> ACTIVE -> two-way RTP + intelligible speech, built-in mic/mute, speaker, local and remote release; reject, caller cancellation, missed call, repeat/reboot. Owner confirms both sides. If owner unavailable mark pending and keep PR draft.
6. Verify SMS only with explicitly consented peer, no autonomous outbound SMS. No emergency testing. No claims for untested carrier/roaming or deferred audio routes. Preserve truthful UI and no subscriber IDs, numbers, SIP auth, message bodies or audio in committed logs.
7. Save redacted evidence in reports/S5000AP-06-LTE-REAL-LIVE.md and reports/S5000AP-07-TELEPHONY.md plus current regression receipt. Build/deploy all changes through canonical scripts, verify persisted behavior after safe reboot, run regression checks and only merge when all in-scope gates pass. Do not change unrelated version or graphics work without coordinating main.

Offline patch includes acceptance controller parsing/session hardening and call-state/ring/route changes. C and hardware validation remain required.
