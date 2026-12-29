# M23A checkpoint — exact next commands

State: **MISSION_23A_OFFLINE_BLOCKED**. The isolated host did not produce
linked kernel camera modules, DTBO or ARM64 nuxel-isp; no handset action is
permitted here (`PHYSICAL_TESTS_RUN=0`, handset access count 0).

On a Linux build host with the pinned Samsung source at
`kernel/s10plus/.build/src` and matching toolchain, first run:

```sh
cd /path/to/nuxel-cam-m23
python3 -m py_compile services/nuxel-bridge/src/api.py services/nuxel-bridge/src/bridge.py \
  shell/nuxel-camera-portal/nuxel_camera_provider.py shell/nuxel-camera-native/nuxel_camera_native.py
node --check pwa/nuxel-apps/camera-gallery/js/camera.js
sh -n shell/nuxel-camera-portal/install-camera-provider.sh
python3 tools/s10plus/tests/test-mission22-mode.py
python3 tools/s10plus/tests/test-mission23a-provider.py
python3 tools/s10plus/tests/test-mission23a-capture.py
python3 tools/s10plus/tests/test-mission23a-wiring.py
python3 tools/s10plus/tests/test-mission23a-optical.py
python3 tools/s10plus/tests/test-mission23a-harness.py
python3 tools/s10plus/tests/test-mission23a-orientation.py
python3 tools/s10plus/tests/test-mission24a-capability.py
python3 tools/s10plus/tests/test-mission24a-switching.py
python3 tools/s10plus/tests/test-mission24a-gtk.py
python3 tools/s10plus/tests/test-mission24a-pwa.py
python3 services/nuxel-bridge/test-camera-bridge.py
```

Then rebuild/pack on Linux only after the pinned source and ABI headers exists,
using the existing kernel module build script and `s5k-cis`/`exynos9820-csis`
sources; record hashes and module verifications. Read the exact physical
prerequisites, scene, guard and rollback checklist in
`docs/camera/mission23b-physical-handover.md` before any separate M23B run.
Do not mark B05 available until read-only EEPROM module identity/compatibility
and explicit matching authorization. Do not start M23B from this checkpoint.
