# Camera tooling

Recovered camera source and qualification utilities spanning the S10+ five-sensor stack, CSI/ISP, RAW/expbuf/DMA-BUF paths, preview/recording, orientation, privacy gates, and M18–M24 engineering helpers.

## Tools

- M21 helpers: `bench.sh`, `cpumeasure.sh`, `dump.sh`, `fivesensor.sh`, `lifecycle.sh`, `reconnect.sh`, `expbuf-egl.c`, `expbuf-probe.c`, `hashspeed.c`, `memcpyspeed.c`, `nuxel-tone-curve.h`.
- M23B capture/evidence utilities: `ref2.py`, `ref3.py`, `ref4.py`, `refdemosaic.py`.
- M24 shared capability/switch modules: recovered handset originals are exact duplicates of canonical main files at `shell/nuxel-camera-native/nuxel_camera_caps.py` and `shell/nuxel-camera-portal/nuxel_camera_prefs.py` / `nuxel_camera_switch.py`; duplicates are recorded, not copied twice. Physical qualification remains pending.
- `install-camera-provider.sh` is a device-mutating deployment helper and must not be run during rescue.

## Dependencies and safety

Python 3, libc/DRM/EGL/V4L2 headers and a live beyond2lte device are required where applicable. No captured image or hardware execution was performed here; treat all hardware helpers as reviewed source requiring explicit target selection, permissions review, dry-run/preflight, and authorization before use.
