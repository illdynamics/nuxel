# DevMgmt hardware inspector (1.1.0 candidate)

Based on PERF18O 41cc6c0646ba8c54df991960dd5c55be66b74538. Existing app identity and permissions preserved. No new daemon or hardware write path. CPU/GPU RPC is a fixed inventory restricted to DevMgmt. Values are not populated from sample snapshots; missing permissions and unknown fields remain unknown. Graphics dashboard uses the layered provider, not the legacy bridge verdict that assumes a CPU framebuffer copy. Direct scanout and zero CPU copy require verified presenter telemetry, current layer timestamp, authorized powered display and no fallback. WebKit transport is separate. Idle FPS may be zero.

## Remaining live integration gates

- Compile and run Node parser tests, Python compile and endpoint tests. Check actual device-specific GPU frequency/utilization/temperature and kbase memory accounting ABI and add fixed, bounded collectors if available. Do not equate total RAM with VRAM; decode and encode separately and only claim active hardware when measured. Complete missing CPU/LPDDR metadata only from authoritative sources. Preserve all old DevMgmt functionality.
- Validate graphics layer timestamp, live owner, fallback, locked/off display and stale telemetry. Existing bridge status compatibility projection remains unchanged; do not use it as an active path assertion. Check live Wayland/GBM/VGEM device identity and refresh cadence without probing hardware.
- Re-stage NuxTore with its existing tools, verify catalog signatures and hashes, test upgrade/install/reinstall and launcher on phone. package-sources.json is bumped to 1.1.0; generated bundle/catalog must be regenerated from the complete checkout before merge. Published beta key is a fixture, not a production trust anchor.
- Deploy scoped app + HTTP bridge only using repository deployment scripts; preserve modem, audio, lockscreen and compositor. No kernel changes or TWRP required for this app. Test on a live phone before marking ready.
