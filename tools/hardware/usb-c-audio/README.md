# USB-C audio engineering tools

These tools separate userspace deployment from kernel experimentation. None flashes
partitions, reboots, calls numbers, records a microphone or fabricates feedback.

- deploy.py: host-side dry run by default; --apply deploys the manifest. Requires
  --watcher-binary pointing to the target-built AArch64 watcher. SSH defaults to
  the explicitly authorized handset and key. Backs up affected files and hashes.
- rollback.py: handset-side, accepts one exact printed backup directory; verifies
  hashes before reverting. Reverse multiple deployments in reverse order.
- verify.sh / collect-diagnostics.sh: handset-side, read-only service/endpoint checks.
- audio-status.py: installed behind nuxel-audio-status --json.
- notes-feedback.py: prepare <unique-attempt>, then wait <same-attempt> ONLY after
  actual stream progress is verified and the owner is notified. No note scanning.
  An existing attempt file cannot be overwritten. Mocked window tests are in tests/.
- build-kernel-candidate.sh: handset/native AArch64 build only; arguments are a
  prepared source/build tree, a nonexistent isolated output directory, and the
  repository tools/kernel-relax-werror.sh. Disables Samsung offload. It does NOT
  validate source provenance, pack BOOT, install modules or authorize flashing.
- telephony-default-endpoints.patch: two endpoint arguments only, against the
  newer installed source described in TELEPHONY_AUDIO.md. Not applicable blindly
  to the older tracked radio source; not a complete mid-call routing implementation.

Native watcher build: make -C services/nuxel-incoming-call on an AArch64 Fedora
build environment with gio-2.0 and libpulse-simple development packages.

All physical and reboot gates remain recorded separately. A healthy service or
RUNNING PCM is never an audible success result.
