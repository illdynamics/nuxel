# Recovery baseline

Mission NUXEL-STABILIZATION-01. Captured 2026-12-02, approximately 20:12–20:18 CET.

- Repository: /Users/wicked/x/nuxel; branch feature/usb-c-audio.
- Initial HEAD: f52296857b17ce0519d5ffe7eb5b4a260ee5ab4a.
- Remote: origin, https://github.com/illdynamics/nuxel.git.
- Initial remote branch: 812e53bb75295f393f3158516c2a33fdf9136ac1.
- Pre-existing untracked owner files: amp2.md and restore.md. Preserved, excluded from this checkpoint commit because their staging intent is unconfirmed.
- Repository version: v0.9.7-beta in existing baseline documentation; installed Nuxel aggregate version not independently established.
- Actual board: Samsung BEYOND2LTE EUR OPEN 26 / Exynos9820; aarch64.
- Running kernel: 4.14.253-gf7194c1d15ed-dirty. Normal Linux/systemd and graphical/audio services running; boot not changed by this mission.
- /etc/os-release reports Windows 10 Enterprise (existing spoof). Fedora fc43 RPM versions provide package evidence; do not use the spoof as OS identification.
- Nuxel Amp: nuxel-amp-0.2.7-1.noarch; rpm -V exits 0 without differences.
- Fresh root SSH succeeds over the authorized private ZeroTier interface ztly5zthnf. SSH listeners: ZeroTier address port 22, USB address port 2022. No Wi-Fi SSH listener.
- Wi-Fi wlan0 connected; iw measured -57 dBm. Canonical model wifi_signal=63.
- LTE rmnet0 has global IPv6; rmnet1 is IMS; nuxclat provides IPv4 translation.
- Interface-bound HTTPS to example.com returned 200 on rmnet0 IPv6 and wlan0.
- Hotspot is enabled at boot but failed with NO_UPLINK. wlan1 exists without an active AP.
- Failed units: NetworkManager-wait-online.service and nuxel-hotspot.service.
- Firewall: nftables 1.1.3; nuxel-firewall active; nftables and firewalld units inactive. iptables and ip6tables binaries are legacy 1.8.11.
- Cgroups: unified cgroup2; no mounted v1 net_cls hierarchy observed; net_cls listed in /proc/cgroups at hierarchy 0.
- Authentication persisted primary mode: pattern. No credentials printed or copied into Git. Lock state was unlocked at observation.
- PipeWire 1.4.11, default sink alsa_output.hw_0_1; source alsa_input.hw_0_13. Physical sound unconfirmed.

Package inventory, full services, routes, sockets, rules, audio inventory and unit definitions are in a mode-0600 private host baseline, not Git. See ROLLBACK.md for the protected on-device checkpoint. Diagnostic commands were read-only except creating that checkpoint. No production configuration changed.

## Continuation evidence, 2026-12-02 evening

Continuation started at HEAD 4b6c72f4fd15601b5d5a5e835b157998d76d52ac, branch feature/usb-c-audio. Fresh SSH, Amp 0.2.7 and the same two failed services reconfirmed. Boot ID 78863ad3-d934-42bf-a844-6a1103720c0e. Initial untracked amp2.md and restore.md preserved; assets/nuxel-amp-applogo.png appeared during work and is excluded as unrelated owner work.
