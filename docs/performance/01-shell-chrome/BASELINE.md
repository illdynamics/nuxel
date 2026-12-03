# PERF-01 baseline (v0.9.10-beta work)

- Branch base: `8cd918805803eb496fcface218b6ad9a3d3edf39` (v0.9.8-beta; newer than
  the v0.9.5-beta mission baseline). `origin/main` was later advanced by a clean
  rollback of v0.9.9-beta so it is tree-identical to that base.
- Device: Samsung Galaxy S10+ beyond2lte, kernel 4.14.253 aarch64, Fedora 43
  (spoofed `/etc/os-release` claims "Windows 10"; verified via /etc/fedora-release,
  systemd 258, lscpu Cortex-A55/Exynos 9820).
- The live handset was running the pre-PERF-01 set (old PID-file supervisor,
  no renderer lock, polling nav fallback) at baseline; nothing from the feature
  branch had been deployed.
