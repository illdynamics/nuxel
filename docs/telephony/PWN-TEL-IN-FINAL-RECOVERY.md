# PWN TEL IN FINAL — recovered audit trail (sanitized)

The historical live telephony evidence transcripts are intentionally not
committed to the feature branch. They contain handset call metadata, raw SIP
frames and subscriber-identifying material that must not be published.

Offline conclusions from those traces are retained in the owning engineering
ledgers.  Evidence classes used by this branch:

- **Source-confirmed**: deterministic host tests exercise the exact production
  parsing, transaction and call-manager code.
- **Loopback-confirmed**: real UDP loopback harness with a synthetic peer; not
  a carrier or handset observation.
- **ARM64-built**: cross-compiled AArch64 ELF verified by file/readelf; not
  deployed or run on the handset.
- **Handset/owner**: pending.  No caller, number, token, credential, raw SIP
  body or private journal is published here.

See `pwn-tel-in-final-current-state.md`,
`pwn-tel-in-final-implementation-plan.md` and
`TELEPHONAGEDDON-R2-RESURRECTAGEDDON.md` for current gates.

## R5/R6 run ledger and M18B deployment, 2026-12-31

R5 merged main ddeb94cf (EAR #132, 8df90764) at d02e4033. Native Phone,
audio cleanup, lock controls and the build helper followed at 38fab5cb,
77fe07b4 and c3a16ef7. R5 reported native compilation, IMS codec, SDP,
dialog wire, 23/23 synthetic VoLTE scenarios and audio PASS. The retained
loopback result, launcher, service graph, security, layout and 66/66 lock
checks passed. R6 verified the 878 R5 package entries against source.

R6 at 60abaeb0 removed a redundant radiod build and included the retired
Calls launcher in the live payload. Presenter tests passed 16/16. The
regenerated payload passed all 879 size, hash and checkout comparisons.
Release preflight caught a Home cache mismatch. Aligned manifest and worker,
refreshed the host bridge URL and passed the asset gate and 879 comparisons
again. Final archive SHA256 was
`48a8e44b4a159f0fb480b66d2136644179c9cb42117cbd6a1ee1a61dd5b5895c`.
Archive timestamps can vary. Compare member hashes on regeneration.
Native inputs compared equal to the R5 build tree. All six staged ELFs
were AArch64 with no missing libraries or unresolved relocations.
[Candidate hashes](tel-r6.sha256) cover the native set separately.

**Live deployment and reboot deferred.** BOOTAGEDDON-R7 held the handset
lock. Read-only rev26 baseline showed SSH, SIM ready, data connected, IMS
registered, VoLTE available, empty calls and earpiece selected. Route
verification was false at idle. Daemon, radio bridge and watcher were
active and enabled with on-failure recovery. Bridge and watcher start after
radiod. Installed hashes differ. Legacy callaudio was enabled, EAR test
guard active and trace and speaker overrides present on disk. No claim
of new runtime health, acoustic isolation or persistence follows from this
baseline. No calls or messages were placed.

### Controlled installation and reversal

1. Obtain exclusive release, then acquire /run/lock/nuxel-handset.lock
   with mkdir and identify the owner. Never break an existing lock.
   Reconcile newer shared PWA host, shell, bridge and EAR changes first.
   Build from the integrated checkout with NUXEL_SKIP_MESSAGES=1 and
   tools/s10plus/a43/build-sms-userspace.sh out. Use the dialer, watcher
   and PWA host compile commands in images/s10plus/build-phone-rootfs-inside-fedora.sh.
   Run sha256sum -c docs/telephony/tel-r6.sha256 from the candidate root,
   readelf -h and ldd -r. Review and requalify any changed build before use.
2. Generate the payload with python3 tools/s10plus/a43/package-live.py.
   Validate manifest sizes and hashes. Stage only TEL changes via the
   targets_for mapping in scripts/nuxel-deploy-live.py (home, bridge API
   and lock controls, presenter, watcher unit, disabled launcher and desktop,
   diagnostic tools). Keep unrelated package files out of the transaction.
   Install dialer in /usr/bin, PWA host in /usr/lib/nuxel and radiod,
   radio bridge and watcher in /usr/libexec/nuxel. Keep oFono inactive.
3. Confirm empty GetCalls, idle voice, no pending operation or audio lease
   in use by a call, and no competing session. Back up every target, drop-in,
   unit and enablement link to private storage with tar --acls --xattrs
   --selinux. Record absent paths, active states and hashes. Verify a
   scratch extraction. Recheck idle immediately before stopping consumers
   then producers. Stage sibling files with matching labels and permissions,
   verify and rename under quiescence. Skip identical files.
4. Disable legacy callaudio and oFono presentation. Retire the temporary
   SIP trace, SDP dump and speaker default files. Coordinate removal of EAR
   test guards with the EAR owner. Preserve production data and audio setup.
   Reload systemd, enable and start radiod then radio bridge and watcher.
   Restart affected shell and API owners within the coordinated window.
   Verify installed and running hashes, service order and recovery, effective
   trace settings, native Phone, empty calls, registration, data, SSH and
   earpiece default. Use timeout 10s python3 tools/telephony/monitor-call-state.py
   for a bounded snapshot. Repeat after one exclusively owned reboot.
5. On failure, verify idle, stop the same owners, restore saved files and
   labels, remove only newly created paths recorded absent, restore prior
   enablement, reload systemd and restore previous active states in dependency
   order. Verify original hashes and repeat idle checks. Release only your
   own lock after recovery or successful verification.
