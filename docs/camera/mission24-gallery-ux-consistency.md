# Mission 24 — Gallery UX Consistency (§17)

Mandatory user-facing naming: **Gallery / Nuxel Gallery / Open Gallery**.
Obsolete references removed from all user-facing surfaces.

## Changes (batch 5 `48f3a996` + branding patch pass)

- PWA camera bottom bar: aria-label "Open Photos" → **"Open Gallery"**; the
  button still launches the trusted Nuxel Gallery via `b.openApp('org.nuxel.Photos')`
  with fallback href `/pwa/nuxel-apps/photos/index.html` (trusted navigation,
  never an arbitrary browser launch).
- GTK Camera: "Open Photos" action → **"Open Gallery"**; trusted
  `pkexec nuxel-gallery-launch` preserved; error strings say "Could not open
  Gallery".
- Desktop entry `org.nuxel.Photos.desktop`: already Name=Gallery — verified.
- App registries (pwa/nuxel-common/app-registry.json, native app_registry.json):
  name "Gallery" — verified. Photos PWA title: "Nuxel Gallery" — verified.
- Docs/comments rebranded: shell/nuxel-camera-native/README.md, docs/a59,
  docs/a52-camera (3 files), tests/a52 comment, m16 gallery-regress.sh header.

## Preserved internal identities (compatibility risk if renamed)

Package id `org.nuxel.Photos`, storage paths (`pwa/nuxel-apps/photos/`), icon
paths, desktop Exec line, bridge media-store verbs. Ordinary photographic
terminology ("photos and videos", capture buttons) remains valid.

## Regression coverage

test-mission24a-gtk.py asserts obsolete strings absent + trusted launch present;
test-mission24a-pwa.py asserts the same for the PWA bundle. Rendered interface
verification pending M24B.
