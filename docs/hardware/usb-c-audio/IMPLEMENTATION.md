# Implementation state

Userspace deployed with per-file hashes/backups using deploy.py. See evidence/
userspace-deployment*.json for manifests and actual backup paths. Services restarted:
HTTP bridge, incoming-call watcher, USB helper, soundd. No modem/compositor/audio
server restart; no partition writes or reboot.

- Authoritative soundd output policy prefers USB and caps initial USB volume at 20%.
- Existing USB helper discovers playback/capture channels, uses uevents and Pulse
  subscriptions with burst coalescing and a 30-second recovery reconcile.
- Capture streams migrate to the selected source. Amp is paused on detected removal.
- Restricted Home controls expose only play/pause/answer/end; no URI, app launch,
  metadata, dial, unlock or arbitrary MPRIS method. Native launcher token required.
- Native incoming watcher consumes the actual session-bus Radio1 signals, pauses
  Amp, uses the selected ringtone sink and never opens an unrestricted window.
- Existing audio status command gains read-only JSON diagnostics. Missing counters
  are null; PCM RUNNING is explicitly not treated as proof of progress.
- Rootfs script installs the helper, controls, diagnostics and builds the watcher.

Known incomplete work: hardware playback; fully safe unplug timing before server
fallback; call-route codec lifecycle; unlocked incoming-call presentation (the old
watcher's unrestricted native launch was removed); physical UI/lock verification;
fresh-rootfs end-to-end build. The watcher isolates synchronous Pulse writes in a short-lived ring worker, so
call-state handling can stop it even when an endpoint stalls. This build passed
-Wall -Wextra -Werror; physical ringtone acceptance remains NOT_RUN.

The source of the exact running kernel is referenced by the local build as
/Volumes/kernelbuild/src, currently unavailable. /root/kbuild-clean is an earlier
prepared tree and is only suitable for a feasibility build until provenance is
reconciled. No candidate from that tree is approved for flashing.

Temporary live state: Amp paused, internal output selected manually at 20% while
USB hardware transfers remain blocked. Prior automatic preference backed up under
/var/lib/nuxel/rollback/HW-USBC-AUDIO-01/. Resume with nuxel-audio-ctl automatic
only after the kernel path is ready for bounded testing.
