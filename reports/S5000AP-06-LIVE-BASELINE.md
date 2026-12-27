# NUXEL — Stage 06/07 Live Baseline (2026-12-07)

Physical device: SM-G975F beyond2lte (S10+), Exynos 9820, Shannon S5000AP.
Management: ZeroTier root@10.11.12.99 (nuxel-tri-link_ed25519), SSH works.

## Boot / kernel
- kernel: 4.14.253-g73727632c863-dirty #6 SMP PREEMPT (aarch64)
- boot_id: 7633c4dd-9036-48e8-9ff7-01be7b2d9cc3
- uptime at capture: ~9.8 h (load 14.0, 14.0, 14.0 — WebKitGTK build active)
- cpu governor: schedutil; mem 7419 MB total, 4474 MB avail; swap 6143 MB (586 used)
- thermal: BIG 79C, MID 69C, LITTLE 69C (WebKitGTK build was the dominant load)

## WebKitGTK build protection status (PRIORITY 1)
- ACTIVE: `ninja -C /work/perf18s/webkit-source/build-gtk4 -j 2` (bash nice -n 10, PID 1191273/1191275)
- active compilers: clang++ JavaScriptCore (PIDs 1201146, 1201307)
- do NOT reboot/kill/nice-change/interfere. Reboot-dep gates -> PENDING_WEBKIT_BUILD_PROTECTION.

## Deployed binaries (live)
- nuxel-radiod: /usr/libexec/nuxel/nuxel-radiod  sha256 4a33d6407942c69aa5f6fe12df8cdb51910052794cd076c5d9d60278cef0e9a1 (447672 B, Dec 3 14:27)
- nuxel-radio-bridge: /usr/libexec/nuxel/nuxel-radio-bridge sha256 517277cc43c9285554e3fdb2b36255d53968f79b2204f24cf07c48fde8f49e50 (74176 B, Dec 2 20:54)
- nuxel-incoming-call-watch: active (pid 6883)

## Services (relevant)
- nuxel-radiod: active running (pid 6881), started Dec 7 13:44:22
- nuxel-radio-bridge: active running
- nuxel-cp-status: inactive (exited 0) — read-only probe
- nuxel-cpbootd-production: active (exited 0), DISABLED unit (one-shot)
- nuxel-incoming-call-watch: active running (pid 6883)
- nuxel-media-volume: FAILED (pre-existing, unrelated to call audio)
- NetworkManager/ModemManager: ModemManager active (compat presence; native Radio1 is authoritative)

## Live radio state (captured via D-Bus, 2026-12-07 ~23:35 CET)
- GetSimState: "ready"; SimPresent=true
- GetImsStatus: state=registered, reason=native-sip-200-ok, usim_identity_ready=true,
  ip_ready=true, pcscf_ready=true, context_ready=true, registered=true,
  sms_transport=available, cp_ims_report_count=1
- GetVoiceStatus: registration=registered, call_list=empty, pending=false,
  audio_route=earpiece (default route), ims=implemented, volte=available,
  calls=idle, registration_cause=0
- GetDataSessionState: phase=ACTIVE, apn=internet, rat=LTE, home_plmn=20408,
  baseband=G975FXXSEFUJ2, registration=REGISTERED_HOME, ps_attached=true,
  ip_configured=true, mobile_data_enabled=true, connection_state=connected
- GetIpInfo: cid=1, ipv6 present (2a02:a420:...), dns6 2a02:a47f:e000::54/53, mtu 1500; ipv4 empty
- GetSignalInfo: -1 -1 -1 false (signal strength NOT yet reported by CP — known gap)
- GetCalls: a(ussb) 0 (no calls)
- GetCapabilities: lte_data=active, sms=ready, voice=call-control-only, ims=registered, volte=false
  NOTE: GetCapabilities volte=false contradicts GetVoiceStatus volte=available —
  investigated below (call-control-only implies voice media not yet re-armed
  in capabilities snapshot; GetVoiceStatus is the live authoritative voice state).

## Media/audio
- Audio counters all 0 (idle, no call in progress): VoiceRtpTx/Rx, AudioCaptureFrames,
  AudioPlaybackFrames, xruns etc.

## Registration maintenance (journal, redacted)
- Periodic IMS SIP refresh every ~8s, protected, port 5070->6000, P-Access-Network-Info present.
  iil_sip_tr_phase cycles registered. No call/incoming events in recent log (idle).

## Key discrepancies to reconcile
1. GetCapabilities volte=false vs GetVoiceStatus volte=available vs GetImsStatus registered=true.
2. GetSignalInfo returns -1 (signal strength unavailable) — native signal reporting gap.
