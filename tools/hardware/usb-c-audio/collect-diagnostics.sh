#!/bin/sh
# Run on the handset. No Notes, caller identities, or audio samples are read.
set -eu
uname -a
cat /proc/asound/cards /proc/asound/pcm
nuxel-audio-status --json
