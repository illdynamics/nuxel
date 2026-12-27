# PERF18W — Release Qualification (v0.9.42-beta)

Status: **NOT complete** — release acceptance gates remain open.

## Version lockstep
- VERSION = v0.9.42-beta on both the repo and the deployed device (confirmed).
- v0.9.42-beta was not yet published at last inspection; if it has since been
  published, the tag/release assets are immutable and the next owner-approved
  version must be used instead.

## Fixed this session
- GPU manifest provenance (13.A): 7-patch Phoc inventory now recorded with the
  phoc-render-cpu-readback.diff sha256 42fc9061....
- bwrap shim socket-fd fix (Stremio launch black screen).
- Stale EGL symlink documentation corrected (13.D).

## Not yet done (blocks ready/merge)
- WebKitGTK 6.0 kbase patch port + native ARM build + Flatpak extension.
- Cold boots (2, owner-approved), 100 lock/wake/unlock, 1h endurance.
- Stremio 1080p Parks & Recreation playback (owner credentials/content).
- Full native GTK3/GTK4 per-app qualification.
- Clean LFS hydration + complete image/live payload verification.
- CI reproduction and actual v0.9.42-beta publication.

PR #108 stays DRAFT until these gates pass. See FINAL-QUALIFICATION.md and
STREMIO-1080P-QUALIFICATION.md.
