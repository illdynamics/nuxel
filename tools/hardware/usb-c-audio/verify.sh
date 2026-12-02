#!/bin/sh
# Userspace health only; never treats an active service as audible playback.
set -eu
systemctl is-active nuxel-soundd nuxel-usb-audio nuxel-incoming-call-watch nuxel-http-bridge
python3 -m py_compile /usr/lib/nuxel/nuxel-bridge/lock_controls.py /usr/lib/nuxel/nuxel_audio_outputs.py
nuxel-audio-status --json
