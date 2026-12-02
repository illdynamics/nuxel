# Module map — source → symbol → ownership → extraction decision

All paths below are in commit **4062289a** (branch `volte/physical-integration-20261128`),
which is the only place the portable telecom source exists in Git. The untracked dev tree
`work/radio/src/` was shown byte-identical for all 89 C/H files.

Runtime status column = read-only observation on 2026-11-30 (device clock), NOT a test verdict.

| Path (under tools/s10plus/s5000ap-05/) | role | owner | runtime | decision |
|---|---|---|---|---|
| src/radiod.c | nuxel-radiod daemon: SIPC5 RX/TX, D-Bus Radio1, lifecycle, IMS/SMS/voice orchestration | new Nuxel work (GPL-2.0-only) | active (pid 63221) | EXTRACT (may split later; start batch) |
| src/transport.c/.h | device open/flock, exclusive owner, read/write with EWOULDBLOCK | new Nuxel work | transport layer | EXTRACT → userspace/transport |
| src/sipc5_fmt.c/.h, sipc5_proto_table.h | SIPC5 link + FMT parser transcribed from pinned kernel | derived from Linux4 kernel (GPL-2.0-only) | parser only | EXTRACT → userspace/transport (keep attribution) |
| src/rfs_policy.c/.h | fail-closed RFS path validator; deny-all default | new Nuxel work | policy module | EXTRACT → userspace/rfs |
| src/rfs_proto.c/.h, rfs_respond.c/.h, rfs_nv.c/.h, efs_nv.c/.h, nv_items.c/.h | RFS frame codec, bounded responses, NV item registry, EFS read | new Nuxel work (RFS semantics UNKNOWN, no arbitrary FS) | used | EXTRACT → userspace/rfs |
| src/fmt_tx.c/.h, fmt_rx.c/.h, fmt_call.c/.h, fmt_sms.c/.h | FMT command encoders/decoders, call/SMS control | new Nuxel work | used | EXTRACT → userspace/radio |
| src/call_service.c/.h, sms_service.c/.h, sms_pdu.c/.h, sms_store.c/.h | call service glue, SMS PDU, SQLite store | new Nuxel work | used | EXTRACT (sms_store keeps SQLite dep) |
| src/data_session.c/.h, mbim_tx.c/.h, cellular_link.c/.h, mobile_data.c/.h | PDP/bearer state, MBIM TX, netlink link control | new Nuxel work | used | EXTRACT → userspace/radio |
| src/ims_*.c/.h (iil, iil_rx, pdn, service, init, sdm, msisdn, security, sip, sip_tr, sms, dialog) | IMS registration SIP, IIL, IPsec, PDN, MSISDN, dialog FSM | new Nuxel work | IMS registered (REPORTED); SIP 100/200 REPORTED; voice NOT verified | EXTRACT → userspace/ims |
| src/sdp.c/.h, amr_codec.c/.h, rtp_media.c/.h, audio_call.c/.h, call_manager.c/.h | SDP, AMR (opencore/vo-amrwbenc), RTP/RTCP, PipeWire/Pulse + ALSA full-duplex | new Nuxel work (codec SDK deps) | media plane used; RtpRx=0/Playback=0 in accessible evidence | EXTRACT → userspace/media |
| src/ipc41_cmdmap.h, oes_cert.c/.h, qbr_items.c/.h, radio_status.c | protocol vocabulary, OES cert, QBR items, /dev/umts_ipc[01] status probe | new Nuxel work | read-only helpers | EXTRACT |
| src/socket_compat.c | small native helpers | new Nuxel work | build | EXTRACT |
| dbus/nl.nuxel.Radio1.xml, nl.nuxel.Radio1.conf, dbus/nl.nuxel.radiod.* | D-Bus interface contract/policy | new Nuxel work | installed | EXTRACT → include/dbus + packaging |
| nuxel-radiod.service, nuxel-cellular-*.service | systemd units | new Nuxel work | installed with local drop-ins | EXTRACT (defaults; do not overwrite owner drop-ins) |
| install.sh, install-native-data.sh, build.sh, receipt.sh | reversible dev install / build / receipt | new Nuxel work | n/a | EXTRACT → packaging + tests |
| scripts/*.py, scripts/nuxel-cellular, scripts/build-pjsip.sh | link/NM helpers, recovery probes | new Nuxel work | some read-only | EXTRACT selectively (recovery scripts marked tools, documented) |
| tests/test_*.c, tests/fuzz_sipc5.py, tests/fuzz_driver.c, tests/netns/ | host tests | new Nuxel work | n/a (host) | EXTRACT → tests (provenance kept) |
| tests/vendor_*.h | golden vectors from libsec-ril isolated execution | derived from DTK9 libsec-ril.so (SHA256 in header) — rights review needed | fixtures | QUARANTINE pending rights review |
| **Not present in repo:** nuxel-cpbootd-production, nuxel-efs-readonly | installed on device only; referenced by drop-in 05-production-boot.conf | unknown provenance | active | NOT EXTRACTED; document dependency (UNRESOLVED gate) |

## Kernel side (never extracted as-is; inherited from upstream)
- `drivers/misc/modem_v1` and S5000AP controller: upstream Samsung/GPL-2.0 in Linux4 tree @ f7194c1d… — READ-ONLY reference. Not shipped, no patches added.
- `kernel/s10plus/patches/*` (Nuxel's own): none target modem_v1. Not part of this release.

## Boundary decisions
- UI/bridge coupling outside daemon: `shell/nuxel-shell/nuxel-phone-data/nuxel-radio-client.{c,h}`, `services/nuxel-radio-bridge`, `services/nuxel-bridge/src/cellular.py`. These are Nuxel-integration adapters, not portable core; exported only as **proposed adapter documentation** + interface map, never binaries.
- Emergency calling: explicitly `NOT_SUPPORTED` in radiod (fail-closed), documented as such.
