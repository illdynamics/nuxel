# Operation XL durable ledger (2026-12-21 ~01:20 CET)

## Identity / state
- boot_id 25f346df-7bc4-4b4a-b511-b4f7c117e7c7 (booted Dec 20 16:50 CET), kernel 4.14.253 Exynos9820, WIN-CLIENT.
- Git HEAD b5dfb933 (cs/pwn-gnss-final); OP XL changes committed below.
- Device policy: owner gnss_only {"enabled":true,"gnss_enabled":true,"network_enabled":false,"assistance_enabled":false}. NO test override pending; restore target = this if anything changes it.
- Auth gate /run/nuxel/ssp-06_01/gnss-owner-authorized present. Bridge sole ttyBCM/bbd_sensor owner (verified via /proc fd scan).

## Deployed hashes (local==device verified)
- bridge /usr/libexec/nuxel/nuxel-ssp-bridge: a4072652fcf132eac5c72c8837ebf01a199e4e036f82b90d25879cf1c696d521
- transport /usr/lib/nuxel/nuxel-gnss/nuxel_gnss_transport.py: ce2cec59576d74127e3f8a7036a84f4602cb9a7420383736a661f5c0e2a7da68
- runner /usr/lib/nuxel/nuxel-gnss/nuxel_gnss_runner.py: 55814fca773570acffc3174cd50c6b06eefd395911e81e697867c079c295b53c
- Backup pre-deploy: /var/backups/nuxel/opxl-20261220T230912Z/ (prior bridge d7e23b16..., transport 97462a53..., runner 58571226...)

## Live firmware response map (proven tonight)
- RPC-0 GetVersion len-0 record ("0000") -> RPC-3 12B `b07547001f43060000000000` (+1ms after reliable ACK; reproduced on 2 separate worker instances). asic LE32 = 0x004775B0. BAM-1 candidate: genuine correlated GNSS application reply.
- RPC-1 len-0 -> RPC-4 4B zero word (sweep2, reproducible shape).
- RPC-58 GetVersionExt len-0 -> RPC-59 155B "Broadcom 4775.B0 BCM4775_B0_LIB ver. 283260" (earlier session; NOT reproduced after worker rotation — intermittent).
- RPC-30 empty -> repeated IDENTICAL RPC-24 notifications 42B `4a00...48ae8f000f0e38dd15` + "pvt_api_internal.cpp\0", ~0.7s cadence, counter bytes frozen => pvt engine stuck announcing one transaction, no data follows.
- RPC-24 notification variants: 36B rpc_engine.cpp (post-reload bursts), 45B/27B unknown tags, 47B patch_transport_mgr.cpp. All flags=640 (F_EXT|F_IGN_SEQ), autonomous, seq_id=0. They correlate with every probe window = noise.
- Sweep1 (u16-prefix empty payloads, ids 0-63): only id0->rpc-3 direct; rest RPC-24 noise.
- Sweep2 (len-0 records, ids 0-63): only id1->rpc-4 direct. ids 2-63 silent except RPC-24 bursts.
- MEIF 0x8002 init/version transactions: reliable ACK only, zero app reply (OP XXXIV + tonight).
- Bare stuffed BRI records (word7 fe00fd436c0000c007000000fc etc.) as RPC-30 payload or bare TL: ACK only.

## Reliable-session findings
- Fresh instance: rel=1 clean ACK chain works; rpc-3 answered +1ms.
- Mid-sweep desync observed: NACK base=1 then base=255 with ack_seq jumping (tl 30/49); bridge retry-once recovers. Suspect MCU reliable window stalls when notification bursts flood (lhd handler logs ReliableAvailableSize).
- Worker SIGKILL rc=-9 every ~13-25 min (external; supervisor only observes; no OOM, cgroup mem controller absent, MemoryMax=infinity, no cron, r9_monitor read-only/not running). Recovery: adoption attempt -> flash rc=2 ttyBCM EBUSY -> exit 13 -> systemd restart (~70s incl 50.7s flash). rel seq persists across restart (gen unchanged), resumes at last+1.
- Death watcher /usr/local/bin/opxl-deathwatch.sh + snapshot loop /usr/local/bin/opxl-snapshot.sh run unattended; evidence in /var/lib/nuxel/evidence/opxl/ (deaths.log, death-snapshot-*.txt, stats-*.json every 5s, rx bins).

## RE artifacts
- lhd disasm /tmp/lhd-dis.txt: RpcEngine dispatch handlers keyed by id (0x3dc40 handles 31, 0x3dd40 handles 33); senders tail-call 0x3ec44 with w1=30 (0x3dc30) and w1=32 (0x3dd30). String 0x905a "OnRpcTxNavigationDataTransactionNotification : size(%u) filled(%u) remain(%u) ReliableAvailableSize(%u)" used at 0x3632c; recv path 0x36198 -> 0x3ed54/0x3dad0; chunk send loop 0x36068 (cmp #0x3e8=1000B) -> vtable+0x38 per chunk.
- Interpretation: MCU pushes navigation data as an MCU-initiated reliable transaction announced by RPC-24 notifications; lhd tracks size/filled/remain. Our empty RPC-30 triggers the announcement loop but no data => missing AP-side trigger/content or stalled reliable window.

## Evidence paths
- Local: .tmp-op41/evidence/opxl-response-map.txt, opxl-sweep-0-63.txt (+rpc-sweep JSON), 680 stats snapshots, snap-list.txt; .tmp-op41/ kernel sources (bbd.c, bcm_gps_spi.c, ssp_bbd.c, nuxel_bbd_flash/download/host.c).
- Device: /var/lib/nuxel/evidence/opxl/ (sweep logs, rpc-sweep*.json, stats snapshots, deaths.log), /root/opxl_sweep2.py, /root/opxl_desync.py.

## Next executable commands
1. After worker death+restart (~01:27): read /var/lib/nuxel/evidence/opxl/deaths.log + newest death-snapshot; identify killer timing correlation.
2. Data-channel hunt on fresh instance: RPC-30 with u16-prefixed MEIF 0x8002 envelope single record (kind=init wire from nuxel_gnss_init_transactions.json txn[0]); then ids 64-127 len-0 sweep; then word7 record as RPC-31 payload; watch for any non-24 reply or size/filled/remain data chunks.
3. UI pass (independent): ydotool QS tap + long-press Location, /run/nuxel-home.state evidence.

## Op XL continuation (2026-12-21 ~04:20–05:00 CET)

### Identity / state recheck
- boot_id 25f346df-7bc4-4b4a-b511-b4f7c117e7c7 unchanged (up 11:41 at 04:31). HEAD ccabb23b == origin. Worker pid 1009671 stable since 02:36 (no rc=-9 deaths this window). Camera operator idle (no matrix-meta/camera-runtime).
- Policy restore target unchanged: gnss_only master ON {"enabled":true,"gnss_enabled":true,"network_enabled":false,"assistance_enabled":false}.

### UI track — dead QS master switch FIXED + all physical gates proven
1. **Root cause of dead tap**: device /usr/lib/nuxel/nuxel-bridge/api.py (b23702ee, v0.9.80-beta era) lacked ("location","set-source-policy") mapping; repo api.py (v0.9.90-beta) has it. Surgical patch deployed: map entry after set-enabled + LocationSetSourcePolicy builder lambda mirroring repo line 3786. New device hash 68cb70b0b5d044a228ec28f317b654d8bb4e65f6f638e408aaccd0f7919203c6; backup /var/backups/nuxel/opxl-20261221T033246Z/api.py.pre-opxl-patch. nuxel-http-bridge restarted (pid 1242854, :8080). Divergence note: device api.py keeps flatpak/Software routes of the older build; repo restructured them — wholesale deploy avoided.
2. **Endpoint proof**: bootstrap token as nuxel-settings (org.nuxel.Home is LAUNCHER_ONLY; registry ids in /etc/nuxel/app-registry/app_registry.json). POST /api/v1/rpc body {app_id, namespace:"location", verb:"set-source-policy", params:{enabled:false}} -> success, policy doc flipped enabled=false (updated 1797824454). org.nuxel.Maps location.request while OFF -> LOCATION_DISABLED denial, no cached coords. ON restore via endpoint preserved gnss_only exactly.
3. **Physical tap master OFF** (uinput event12, dev 3698,420 = css 325,78): single tap -> policy enabled=false (updated 1797824644), tile dataset.enabled=false + state=disabled synced from backend. No Unknown-RPC toast.
4. **Label defect found+fixed**: _syncLocation writes "Location<br>off" but panel-wide MutationObserver -> _normalizeLabels stomped it back to plain "Location" on every mutation (tracked code, device and repo identical). Fix in pwa/nuxel-home/js/qs.js: skip id 'location' in _normalizeLabels (label owned by state sync). Deployed device qs.js hash 610c0eeba224a4c98c900507fb72dc4781164d931b77380aa975293ca6a16dc4 (backup /var/backups/nuxel/opxl-<ts>/qs.js.pre-opxl-label-fix). Post-reload probe: labelHtml "Location<br>off" persists.
5. **Lockscreen**: PWA reload re-locked device; mode=pattern (/var/lib/nuxel/security/lock.json, scrypt n=2^14 r=8 p=1). Provider unlock accepts owner fallback PIN 3838 (A84 pin-fallback path) — SecurityProvider().unlock("3838", verify_as="pin") -> {success:true, via:"pin-fallback"}; PWA released via action unlock. lockHidden=true restored.
6. **Long-press 900ms -> Settings Location tab**: app:launch id=nuxel-settings LAUNCHING->ACTIVE (~350ms), iframe http://127.0.0.1:8000/pwa/nuxel-apps/settings/index.html opened, tabs probe shows "location:tab active", policy byte-identical (no toggle), tile click swallowed by capture-phase handler.
7. **Physical tap master ON**: policy enabled=true gnss_only preserved (updated 1797825698), tile enabled=true state=no_fix labelHtml "Location<br>on". Single EVT click x=325 y=77.
8. Touchd: single FIFO write per gesture (burst of 3 fired 3 taps -> toggle race). pwa-host still needs burst writes (two-reader race).

### MCU/BRI state after master ON
- ssp stats: tx_seq=73, bytes_in=466 frozen, gnss_rx_packets=0, gnss_rx_rpcs=0. /run/nuxel-mcu/state.json firmware_loaded=true serial=2 boot_id matches. Master ON does not auto-acquire; no D-Bus bridge journal activity beyond policy write. Hardware GNSS reply still absent — E6 raw-BRI + RPC-24 credit are next.

### Next executable commands
1. E6: send e0-stuffed pike_full trio (fe00fd436c0000c007000000fc + 9B fc variants) as RAW TL reliable frame body WITHOUT RPC-30 varint wrapper; capture bounded pre-filter RX; compare vs rpc_engine-loop. Family bytes [this+0x2e0]/[this+0x2e1] candidates fe/fd from stuffed bytes.
2. Bridge transport: implement AP-side credit/ack/window-advance on RPC-24 receipt (lhd does this; our _handle_rpc drops all non-30/31). Retest word7-on-id-30 fresh generation -> expect NV-RAM reply (RPC-31?).
3. Startup ordering trace via gpsd artifacts: flow control -> HW version -> patch/retention -> ASIC ready -> clocks -> app activation -> subscriptions; esw mask 0x52+0x400.
