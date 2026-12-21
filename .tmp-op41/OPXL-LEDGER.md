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
