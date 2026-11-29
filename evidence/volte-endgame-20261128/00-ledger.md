# Evidence ledger — VoLTE final endgame (2026-11-28, ~20:47–21:20 CET)

Target: SM-G975F beyond2lte, Shannon S5000AP, kernel 4.14.253-gf7194c1d15ed-dirty.
Managed via ZeroTier root@10.11.12.99 (LAN SSH refused). One agent at a time.

## Action 01 — actual state on arrival
- boot_id 5822062a-…; CP ONLINE; SIM ready; LTE REGISTERED_HOME (ps=1, domain_sel=3).
- IMS PDN CID 2 attached (rmnet1, fresh IPv6 each PDN), P-CSCF ::116/::17 discovered.
- GetImsStatus: state=retry-wait, reason=pcscf-temporarily-unavailable — 480 pre-challenge.
- Deployed radiod sha256 c178fb69… (the integrated 20:36 build).

## Action 02 — last known-good provenance (journal, device)
- Same boot 20:59/21:01/21:02 and earlier 16:55, 17:43, 18:31, 20:03: genuine
  `401 Unauthorized → USIM AKA → 200 OK`, grant 3600 s, SA lifetime 7200 s.
- 16:55 cold-PDN initial REGISTER was SECURE-REGISTER-SENT (sec-agree) → 401 → 200.
- Rollback builds preserved under /var/lib/nuxel/radio-install.* and rollback-r30-*.

## Action 03 — regression found (code defect, not carrier)
- Successful REGISTER shapes: len 1415/1708, tx_mask fields
  `…,Security-Client,Require,Proxy-Require,Supported,Allow,…`
- Failing (integrated voice) shape: len 1564, tx_mask fields
  `…,Security-Client,Supported,Allow,…`  → no `Require/Proxy-Require: sec-agree`.
- Root cause: `ims_sip_register_build_voice()` called
  `ims_sip_register_build_core(..., require_sec_agree=false, ...)` and
  `ims_sip_tr.c` chose the voice builder over `ims_sip_register_build_secure_ex4`
  whenever `NUXEL_IMS_VOICE=1`. The MMTel REGISTER silently lost sec-agree.
- Isolated single-variable proof (host harness, 4 configs A–D): A/B/SMS-only have
  no Require; C (secure_ex4) has it; D (voice path) was missing it before the fix.
  After fix, D == C + MMTel ICSI + Accept-Contact (len 1242).

## Action 04–07 — fix + wire verification
- Fix commit b69772c6 (shared require_sec_agree param + secure_first pass-through).
- Deployed AArch64 build on device: radiod sha256 20f9349d859c6946499647b39e3ad29b0ba53d0744c39dfb140fca4f08eb601e
  (install.sh, ALSA+PULSE+AMR-NB/WB all enabled; rollback dir /var/lib/nuxel/radio-install.v6Ypg0).
- Genuine registrations with the fixed binary (MMTel voice live):
  20:59:36 secure-register-sent (len 1610, Require+Proxy-Require) → 401
  20:59:38 sip_sec_installed → 20:59:38 auth-sent (len 1895, Security-Verify) → 200 OK
  20:59:40 refresh-sent (len 1953, +P-Preferred-Identity, MMTel) → 200 OK
  repeated cleanly at 21:01, 21:02 and again after reboot at 21:11:57–21:12:00.
- GetImsStatus → registered/native-sip-200-ok, sms_transport=available.
  GetVoiceStatus → registration=registered, volte=available.

## Action 08 — audio (post-reboot, current boot)
- PipeWire + pipewire-pulse RUNNING; nodes alsa_input.hw_0_13 / alsa_output.hw_0_1.
- Full-duplex probe with audio_call.c's EXACT parameters (libpulse-simple,
  s16le mono, pa_buffer_attr, name "nuxel-call"), in the radiod service context:
    svc 8000:  DUPLEX_OK rate=8000  cap_frames=16000 play_frames=11200 mic_peak=512/1077
    svc 16000: DUPLEX_OK rate=16000 cap_frames=16000 play_frames=11200 mic_peak=709
- voice_codecs amr_nb=true amr_wb=true; voice_stack_ready each boot.

## Action 11–12 — safety, regressions, reboot
- Live Dial 112 and Dial 911 → D-Bus NotSupported; 0 emergency/invite/message frames.
- Host suite: build+test OK (gcc, clang ASan/UBSan -fno-sanitize-recover, fuzz),
  IMS concurrency PASS, volte_call {outgoing,multi,answer,established,reject,busy,
  cancel,emergency,duplicate,gate} PASS.
- Guarded normal reboot: boot_id 5822062a-… → 09821e44-104a-477b-8f21-a5ecf16a557c.
  Services active; CP ONLINE; SIM ready; LTE REGISTERED_HOME; IMS registered;
  voice available; 17 SMS rows (integrity ok); 1 contact; no flash, not TWRP.

## Owner test — NOT performed by agent
OUTGOING/INCOMING/BIDIRECTIONAL/PHYSICAL_VOLTE_ACCEPTANCE = OWNER_TEST_PENDING.
