# Mission 24 — GTK/PWA Application Parity (§16)

One authoritative stack serves both surfaces:

| Layer | Shared component | GTK surface | PWA surface |
|-------|------------------|-------------|-------------|
| Capability model | `configs/nuxel/camera/capability-model.json` (schema v2, 71 modes) | Python loader `nuxel_camera_caps.py` | `js/capability-model.js` resolver + byte-identical bundled JSON; live model from bridge `camera.capabilities` |
| Profiles | same document, identical resolver semantics | profile DropDown w/ availability labels | #profile-select w/ "— unavailable" labels |
| Preferences | PreferenceStore schema v1 via bridge verbs | direct store (native app) | bridge `camera.get/set-preferences` |
| Mode ids | stable native mode ids everywhere | active-mode label + advanced selects | preview/photo/video selects from `stream_options` |
| Mirroring | model defaults + prefs | 3 CheckButtons, tee-branch flips | 3 checkboxes, CSS flip on both transports |
| Errors | same semantics (ProfileUnavailable, PERMISSION_DENIED, PREFERENCE_REJECTED) | surfaced in-app with selection revert | toast + UI revert to stored truth |

## Parity rules enforced by tests

- No separate JavaScript hardware capability inventory: the bundled JSON is a
  byte-identical copy used only as offline fallback; resolver parity verified via
  node harness (test-mission24a-capability.py, test-mission24a-pwa.py).
- PWA has no gate arming (no privileged console): GATES fixed OFF; gated rows
  stay hidden exactly like default GTK.
- Recording-state restrictions, permission boundaries and application identities
  preserved: APP_ID `nuxel-camera` / meta `org.nuxel.CameraPWA`; bridge gates to
  CAMERA_APP_IDS = ('nuxel-camera', 'org.nuxel.CameraPWA') + camera:capture.
- Rendered GTK/PWA verification (layout, orientation swap, control responsiveness
  during async transitions) remains pending M24B; host tests stub gi and exercise
  real window methods/pipeline topology only.
