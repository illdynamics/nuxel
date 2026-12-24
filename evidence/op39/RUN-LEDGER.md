# Operation XXXIX — run ledger (boot 25f346df, kernel #17, 2026-12-20 CET)

## Reconcile
- local HEAD 6d15b577 == origin/cs/pwn-gnss-final; dirty tree only owner mission notes (*.md untracked).
- Handset boot_id 25f346df-7bc4-4b4a-b511-b4f7c117e7c7 (fresh boot 16:50:13 CET, uptime 2429s on arrival).
- nuxel-ssp-bridge active (firmware loaded fresh, serial 2, owners ['sensors'], rail 1), 0 failed units.

## Step 1 — interrupted OFF reboot test (PASS by evidence)
- Policy on arrival: {enabled:false, gnss_enabled:true, network_enabled:false, assistance_enabled:false}
  (the intentional OP38 test OFF; original was gnss_only per OP38 evidence).
- Effective: LocationGetStatus state=disabled, fix_valid=false, lat/lon=null, active_clients=0;
  geoclue.conf [ip]/[wifi] enable=false; GeoClue inactive; GetLocation+LocationAcquire -> LOCATION_DISABLED.
- Boot journal: source-config ran 16:51:00 (network_enable=false), geoclue started 16:51:01
  "No sources enabled", 16:51:06/16:51:21 restart, 16:52:21 "Service not used ... shutting down".
  No successful acquisition; no org.nuxel.Maps/LocationGet calls. OFF survived boot.
- Restored via supported API (LocationSetSourcePolicy as nuxel-settings) to gnss_only;
  geoclue.conf ip/wifi still false; source_mode=gnss_only; fix_valid=false.
- Evidence: evidence/op39/01-off-state.txt (+ this ledger).

## Next
- Hardware track: local simulator comparison, lifecycle/dispatcher, NV-RAM word7 trace, early-capture init.

## Step 2 — earliest missing event analysis (static, DTK9 gpsd 502447..933fd + lhd)

Vendor lifecycle (GlMeSrdAsicinit QHsm; ctor 0x487490): initial(0x48818c) ->
bri_startup_asic(0x488368) -> bri_wait4flowcontrol(0x4886ac) -> bri_wait4version
(0x488ac4) -> loading(0x488f88) -> bri_wait4bri(0x489450) -> bri_wait4asic_ready
(0x4896f4) -> bri_doubleClkRate(0x48a30c) -> esw_wait4version(0x489c18) ->
bri_wait4patchload(0x48a0e4) -> bri_wait4RetentionCheck(0x48a6e4) ->
bri_wait4patchblockload(0x48aad8) -> bri_normalClkRate(0x48b2a4) ->
esw_loading(0x48baec) -> esw_wait4initasic(0x48bb84) -> completion 0x48c210.

Key new findings this run (address-accurate):
- BRI layer transport: every BRI step (flow control, HW version, patch load,
  retention check, clock doubler) sends its record through the SAME 0x48e330
  serializer (0xe0-stuffing, no 0xe0-00 SOP/EOP, no 0x8002 MEIF envelope) to
  [this+136].vtable[+40] (section 13 of TRANSACTION-SERIALIZER.md); records are
  e.g. bri_startup_asic 0x94/0x59 bytes (0x48842c..0x4884b8), GetOutOfLegacy
  9-byte record (0x489a54..0x489ab4).
- The ESW/DAC path is different: PacketManager -> EncodeData(0x8002, 0x48637c)
  -> WrapPacketAndSend(a5 93..a5 68) -> forwarder -> cb_obj.vtable[+24].
  Both end at the same lhd RPC transport.
- BRI_RequestNvRamWord7 (0x4878d8) uses ONLY 0x48e330 (BRI serializer). The RX
  of its answer is 0x487b00 (byte-stuffer state machine, [this+736..766]),
  called from the input demux 0x487c90 for every received BRI byte; it feeds
  0x48e4b0 (word-7 parser: 0xfe/0xfd frame + 0x80/0x86 subtype bytes at
  +749/+796..804) and 0x48ebbc (family-1 path). The "BRI NvRam response: 0x%08lx"
  log (0x48f09c) is in the BRI packet dispatcher 0x48f0f4 (not MEIF).
- MEIF SetInputPacket 0x486584 msg-id map (this run re-validated): 0x00 ACK
  (0x486858), 0x01 NACK (0x486880), 0x02 ERROR (0x486d88), 0x04 STATE_REPORT
  (0x486944), 0x0d DEBUG (0x486908), 0x8001 compactmeas (0x486ca4),
  0x8002 PASS_THRU_MODE (0x486994 -> cb.vtable[+16](payload,len,flag)),
  0x8004 DAC (0x4869e4, input side only logs), 0x8100/0x8101/0x8102/0x81a2.
  EncodeData 0x4863f8 ALWAYS emits msg_id 0x8002 for host->chip encoded data.
- Therefore: an application reply would be an RPC-31 TL record carrying an
  MEIF frame (0x8002 or 0x8001/0x8004) or a BRI-class frame; the bridge's RX
  demux (0x758) counts RPC-30/31 -> gnss_rx_rpcs. Live: 0 in all runs; all
  received TL packets have payload_size 0 (pure ACK flags=5).
- Missing native transitions: (a) the whole BRI layer (GetOutOfLegacy, flow
  control, HW version, patch/retention, clock) is NOT executed natively;
  (b) the NV-RAM word7 read is NOT wired at the shared owner;
  (c) esw_wait4initasic detail events 1/4/6 (bits 0x2/0x10/0x40 = mask 0x52)
  + detail 10 bit 0x400 are firmware-originated events; the completion gate
  (0x48c210) cannot be satisfied without them, and detail 1 (nvram_received)
  depends on the NV-RAM read above.

First required event without live evidence: BRI-layer start (Bri_GetOutOfLegacy
/ flow-control response from firmware). Never seen live; the bridge only ever
sent ESW/MEIF class records (RPC-30) and only got transport ACKs.

## Step 3 — NV-RAM word-7 read (Bri_RequestNvRamWord7) wired + live experiment
- Hypothesis H1: "the BRI-layer NV-RAM word-7 read was never sent; the ESW app
  only answers after it". Changed variable: new `kind=nvram` in the shared owner
  emits the 0x48e330 stuffed BRI records (word7 13B, 0x80 word 16B, word7 9B,
  word7 9B — NvRamQueryPlan.pike_full) RAW (no MEIF envelope) as reliable
  RPC-30. Deployed bridge+runner+transport (backup /var/backups/nuxel/op39-*Z).
- Live (boot 25f346df, kernel #17; bridge restarted 17:42:20Z, firmware reload
  fresh serial 2 at 17:43:12Z): --nvram-send --seq 320 -> 4 records, reliable
  ACKs rel 1..4 (tl 70..73), gnss_rx_packets 0->4, gnss_rx_rpcs=0,
  tty_rx_bytes=40 (4 x 10B ACK), no payload-bearing reply.
- Expected: non-ACK TL/RPC-31 payload carrying the BRI word-7 reply.
  Actual: transport ACK only again (payload=0), identical shape to all ESW
  attempts => the reply channel is NOT the RPC-30 raw-stuffed path.
- Next action (changed diagnostic): stop sending; instrument the kernel
  rx demux counters (nuxel diag peer_rx_packets / peer_rx_bytes / dropped) and
  check whether any MCU-returned non-ACK RPC is reaching ttyBCM at all, i.e.
  whether the firmware ever transmits non-ACK data.

## Step 4 — live privacy gates (system-managed location)
- network_only (enabled, gnss/assistance off): LocationAcquire org.nuxel.Maps ->
  GeoClue network_wifi fix accuracy 25000m fresh (geoclue.conf ip/wifi true).
- master OFF (LocationSetEnabled false): state=disabled, fix_valid=false,
  active_clients=0, lat/lon null, GetLocation -> LOCATION_DISABLED,
  geoclue.conf ip/wifi -> false, geoclue.service inactive; second authorized
  client (nuxel-settings) acquire also LOCATION_DISABLED. No cached coordinate.
- restored owner original gnss_only via LocationSetSourcePolicy; policy file
  {enabled:true,gnss_enabled:true,network_enabled:false,assistance_enabled:false};
  geoclue.conf ip/wifi false; state=no_fix; active_clients=0.
- UI note: nuxel-wl-snapshot wlr-screencopy wedged phoc (EGL eglDupNativeFenceFD
  errors); systemctl restart nuxel-wayland recovered (new phoc, pwa-host back,
  diag-ready), bridge/sensors/GNSS untouched. Snapshot works after restart.

## Step 5 — RevokeCapability delegate collateral fix + live permission flow
- Bug A (bridge RevokeCapability): deleted every grant key whose
  resolve_capability(key) == canonical, so revoking location:read removed the
  sibling location:manage delegate too. Fixed (scoped): delegate revoke removes
  only that delegate (+ resource record when the delegate owned it); canonical
  revoke clears the whole family. Test: services/nuxel-bridge/test-revoke-delegate.py.
- Bug B (permD revoke): revoke(delegate) popped the canonical resource record
  instead of the delegate record. Fixed (delegate-aware). Tests in
  shell/nuxel-shell/nuxel-permissions/tests/test-permissions.py (+1, 28 pass).
- Live: deployed bridge.py (repo HEAD, has camera provider hooks; backup
  /var/backups/nuxel/op39-*Z-bridge.py) and nuxel-permd.py (backup op39-*Z).
  permD: deny location:read -> decision deny (location:manage + location kept);
  revoke location:read -> only read removed (manage + location kept);
  grant location:read -> all 3 records restored. Bridge: CheckPermission false
  + GetLocation CAPABILITY_DENIED while denied; true + NO_FIX after re-grant.
  Final Maps grant keys: ['location', 'location:manage', 'location:read'].
- Note: bridge D-Bus RevokeCapability cannot write root-owned grant files (0640,
  bridge is uid nuxel-bridge); the API permissions facade calls permD (root)
  and is the working writer. Not changed here (out of scope).

## Final state (boot 25f346df, uptime ~4114s)
- policy restored owner original: {"assistance_enabled":false,"enabled":true,
  "gnss_enabled":true,"network_enabled":false}; geoclue.conf ip/wifi false;
  state no_fix; active_clients 0.
- services: nuxel-ssp-bridge active (firmware loaded serial 2, fresh),
  nuxel-bridge active, nuxel-wayland active, geoclue inactive; 0 failed units.
- grant store org.nuxel.Maps keys: ['location','location:manage','location:read'].
- deployed hashes (sha256):
916280cc69fd0be2bc46625f8d6340123e6dd3847e0ab0b1fac38e83f7aeed20  /usr/libexec/nuxel/nuxel-ssp-bridge
a64389b231bd6b7d832d5dd669da592e0521ebd8b765bcce4b835e7bb5077977  /usr/lib/nuxel/nuxel-gnss/nuxel_gnss_runner.py
97fc730251a45cdde9d74b465a3146688edcebbb54a335cc97824cb0a43c9abf  /usr/lib/nuxel/nuxel-gnss/nuxel_gnss_transport.py
efc2ec98c9c47018cb0b3529014e76f93c86ef8764197fb04987deb4c90b5863  /usr/lib/nuxel/nuxel-bridge/bridge.py
d2186324b17f313fa3db8e3e8662363d0a0be964c1e4ad080443d66b930d54fb  /usr/lib/nuxel/nuxel-permissions/nuxel-permd.py
- commits: 58637f41 (gnss nvram BRI), 5fdd7c6c (permissions delegate revoke),
  fd5957a4 (docs ledger); pushed; PR #127 commented.
- unresolved: BAM >0 (no RPC-31 app reply; BRI-layer startup still missing),
  QS long-press deep link live UI proof, GNOME Maps/Weather live, GrapheneOS
  settings audit, suspend/reboot ON persistence, assisted operation.
