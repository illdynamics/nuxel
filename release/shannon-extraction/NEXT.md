# NEXT — exact steps for the next agent

1. **Read** `STATUS.md`, `MANIFEST.json`, and `/Users/wicked/x/nuxel-shannon/RELEASE_REVIEW.md`.
2. **Do not push/tag/publish**: no remote is configured; destination is proposed
   only (`https://github.com/illdynamics/nuxel-shannon`).
3. Highest-value technical step — resolve the release-blocking media gate:
   - Determine why VoiceRtpRx=0 / AudioPlaybackFrames=0 in the daily-driver build.
   - This requires a **separately owner-authorized** bounded physical test in the
     daily-driver mission. Do not initiate calls from this release task.
4. Reproducibility gate: map installed `/usr/libexec/nuxel/nuxel-radiod`
   (sha256 `633abe82…`) to a source commit, or document it as an unreproducible
   local build. Current archive is from `4062289a` + declared edits.
5. Run a real Linux/Fedora build of `radiod.c` + `socket_compat.c` (needs
   libsystemd, ALSA, libpulse-simple, sqlite3) and record results.
6. Run `tools/runtime-dependency-audit.sh` on the booted build (root, read-only,
   private output) to upgrade no-Android-userspace from PARTIAL.
7. Review `nuxel-cpbootd-production` rights/portability; it is NOT in the repo.
8. Regenerate archive after any change: `git archive … | gzip -n -9`, update
   `dist/*.sha256`, `MANIFEST.json`, and verify links.
