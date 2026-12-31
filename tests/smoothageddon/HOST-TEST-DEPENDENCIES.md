# SMOOTHAGEDDON host test dependencies

All SMOOTHAGEDDON qualification tests are offline and open no handset, camera
device, frame buffer or GPU node.  The camera-provider suite does require the
real PyGObject/GStreamer stack plus two native GStreamer ISP plugins compiled
from repository source.

## Fedora (native build host)

```sh
sudo dnf install -y python3-gobject gstreamer1 gstreamer1-devel \
  gstreamer1-plugins-base gstreamer1-plugins-base-devel \
  gstreamer1-plugins-good gstreamer1-plugins-bad-free pipewire-gstreamer
```

## Debian / Ubuntu (CI)

```sh
sudo apt-get update
sudo apt-get install -y python3-gi gir1.2-gstreamer-1.0 \
  gstreamer1.0-plugins-base gstreamer1.0-plugins-good \
  gstreamer1.0-plugins-bad gstreamer1.0-pipewire \
  libgstreamer1.0-dev libgstreamer-plugins-base1.0-dev
```

## Correct interpreter and plugin build

PyGObject is installed for the system interpreter.  A developer-shell Python
(such as an asdf or virtualenv `python3`) may not see `gi`; run:

```sh
bash tests/smoothageddon/run-camera-provider-host.sh
```

The runner defaults to `/usr/bin/python3`, verifies `gi`/GStreamer and all
required stock plugins, compiles `libgstnuxelbayer.so` and
`libgstnuxelnv12.so` from `shell/nuxel-camera-portal/` into `build/host-gst/`,
loads them through `GST_PLUGIN_PATH`, and fails if any of the 14 tests is
skipped.  Override the interpreter with `NUXEL_HOST_PYTHON=/path/to/python3`.
No physical camera hardware is required or accessed by this suite.
