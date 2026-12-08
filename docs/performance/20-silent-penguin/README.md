# PERF20 — Silent Penguin (offline checkpoint)

Base: `40920be06f8052c03925197219f9d3333c5ef9a6` (main v0.9.45-beta). Target v0.9.47-beta after live qualification. The repository records a 6.016 s software-decoded pre-lockscreen MP4 and a separate ~7.7 s boot cue; the former waits for presentation/EOF, not necessarily the boot transaction. The 8 s initramfs animation is a separate ownership-sensitive path, intentionally untouched in this checkpoint. No live measurements or build/test execution have been performed here.

This change removes the current session's cinema launch and marker handling, the launcher poster and polling, dedicated assets and service definitions, rootfs provisioning, and boot cue action. Keep the early `nuxel-boot-locked` security gate, normal audio routes, and existing graphics handoff. The local agent MUST reconcile remaining historical deploy manifests, test expectations, sound settings UI and generated/staged copies using a complete local git grep, implement exact-path upgrade cleanup in the canonical deploy mechanism, run syntax/tests and image gates, capture one pre-change boot and three post-change boots, then version and merge only after qualification. Do not deploy this draft without those checks. No systemd masking or replacement service.

## Offline follow-up (not device-qualified)

The remaining sound-library installer and Settings action list no longer require a boot cue. The live payload packager and verifier, release prepare workflow and release-asset gate now follow the removal rather than requiring deleted files. GPU SHA256SUMS has been synchronized with the session-script hash recorded in its manifest; recompute and verify against actual bytes before deploying. The obsolete controller-specific tests, installer manifest and verifier are retired in favor of absence assertions; historical evidence remains in Git history and documentation.

### Required upgrade transaction on an existing phone

Before any deployment, take the unchanged baseline and archive the complete rollback receipt. Fresh-image source removal does not remove previously installed files. In the canonical deployment transaction, disable/stop only the retired path and service units, remove their exact verified unit fragments, drop-ins and enablement symlinks, then remove the controller, config, and system-owned media copies. Inspect the active session process and terminate only the identified obsolete controller and its own player, never global mpv or audio processes. Known old paths include:

- /etc/systemd/system/nuxel-boot-sound.path and nuxel-boot-sound.service
- /etc/systemd/system/paths.target.wants/nuxel-boot-sound.path
- /etc/systemd/system/nuxel-boot-sound.service.d/ (only known retired fragments)
- /etc/systemd/system/nuxel-preload-cinema.service and any verified enablement link
- /usr/lib/nuxel/nuxel-preload-cinema
- /etc/nuxel/boot/preload-cinema.json
- /usr/share/nuxel/preload/nuxel-preloading-screen.mp4 and its .sha256 sidecar
- /usr/share/nuxel/assets/nuxel-boot-audio.mp3 and older system-owned copies
- Installed Home preload poster/status files and stale cache (both historical install locations, if present)

Reconcile the live unit graph and package metadata before cleanup; do not remove owner media or user-edited files, general mpv, normal audio routes, early initramfs animation, or boot lock. Preserve alarm/timer/notification settings and queue entries, migrating only the retired action. Back up files with metadata and link targets; reload systemd, verify, and roll back atomically on failure. No masks or replacement delay services. The local agent must integrate and test this migration; no deployment or physical timing evidence has been produced by the offline edits.
