#!/bin/sh
# Keep the ABox audio DSP blocks runtime-ACTIVE.  The RDMA engine (the path the
# speaker sink and call playback use) was observed runtime-SUSPENDED while the
# ALSA PCM still reported RUNNING: hw_ptr then froze at 0, PipeWire re-prepared
# the stream ~100x/s (printk storm, ksoftirqd at 100 %), no sound came out and
# an in-call PulseAudio write blocked the telephony loop.  Pinning the ABox
# blocks to "on" keeps the DSP out of that wedged power state.
#
# 2026-11-30: this pins the *data-path* blocks only.  The core firmware reload
# (nuxel-abox-firmware-reload.sh) temporarily flips these to "auto" so the DSP
# can cold-resume into MUB0, then restores them.  Enumerate the live nodes each
# run so a missing/extra device name can never silently leave one unpinned.
for p in /sys/bus/platform/devices/18c5*.abox-rdma/power/control \
         /sys/bus/platform/devices/18d2e*.abox-effect/power/control \
         /sys/bus/platform/devices/18c550*.abox-core/power/control; do
    [ -w "$p" ] && printf 'on\n' > "$p" 2>/dev/null || true
done
exit 0
