# OPERATION PWN CAM FINAL — EXECUTE

You are working in the Nuxel repository on feature branch `cs/pwn-cam-final`, PR #126.

Before taking any action, read these two files completely:

- `./pwn-cam-final-current-state.md`
- `./pwn-cam-final-implementation-plan.md`

The first document establishes the current repository state, historical evidence, previous failures, recovered implementations and outstanding blockers.

The second document is your master execution contract. Execute it in full, from the current state to genuinely functional native Linux cameras.

You are authorized to perform the camera-related implementation, compilation, local host operations, SSH deployment, software installation and foreground application testing described in the plan, while respecting the boot-critical safety, recovery, signing and physical approval gates.

Do not merely investigate or produce another implementation proposal. Implement the solutions. Build them. Test them. Diagnose failures, fix their root causes and repeat the tests.

Do not stop at first light, successful driver compilation, sensor enumeration or the discovery of another engineering blocker.

The mission includes:

- All integrated physical cameras and their supported controls.
- Native Exynos9820 camera drivers and safe kernel integration.
- Functional libcamera, ISP, PipeWire and standard camera permissions.
- Fully functional Nuxel GTK Camera and Nuxel Camera PWA.
- An independently installed GTK/Flatpak camera application through Software.
- Actual photographs and video recordings containing intelligible microphone audio.
- Playback, audio/video synchronization, camera switching, persistence and endurance.
- No regressions in previously working Nuxel functionality.
- Zero Android userspace dependencies.

Use real physical evidence. Never fabricate results or use synthetic frames as acceptance evidence.

Maintain a detailed progress and evidence ledger. Resolve every actionable blocker. If a necessary physical action requires the owner, complete all independent safe work and request that specific action before continuing.

When finished, update all affected documentation, commit and push your work to `cs/pwn-cam-final`, and update PR #126 with the complete acceptance results.

Leave the PR unmerged for owner review. Do not arbitrarily version-bump or create a release tag.

The target is CAMERA_FULLY_FUNCTIONAL, backed by reproducible physical evidence.

Operation PWN CAM FINAL starts now. Penguin vision. No shortcuts.


