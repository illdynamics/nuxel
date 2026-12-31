# R3 live preflight, 31 December 2026

Excluded from both matrices. This boot was already running when SSH connected.
Physical start and touch were unobserved, and early logs had rotated.
No deployment or power cycle. See [acceptance](../../../../docs/performance/BOOTAGEDDON-PHYSICAL-ACCEPTANCE.md).

* snapshot.json is a selected subset of the full private profile. Clock offsets
  are host minus device in ns, bounded by the SSH round trip. They describe
  the sample window only.
* ordering.txt records direct systemctl properties. chain.txt and wayland.txt
  are the captured critical chains. Device units and mounts can change after
  boot. The later user document mount cannot explain an earlier target.
* partitions.txt contains live sysfs identities, byte sizes and SHA-256 values.
  rollback.txt and candidate.txt are the separate-DT structural verifier reports.
  Neither report proves active bootloader selection or recovery connectivity.
* patches.txt, kernel.txt and abi.txt cover pinned source, final config,
  build outputs, symbol checks and module import CRCs. modules.tar is the
  installed set and modules-new.tar is the compiled set.
* checks.txt contains the focused Python, staged systemd, NFC driver mock,
  native DECON mock and security test summaries in that order. The DECON
  harness used controlled fences as an unprivileged user on the handset.
  Errors were injected deliberately. No production service was replaced.
* private-files.sha256 identifies the copies under the private recovery
  directory. Raw journals, plots, images and rollback archives stay there.
  SHA256SUMS covers this directory's curated files.
