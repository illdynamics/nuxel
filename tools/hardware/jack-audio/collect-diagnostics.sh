#!/bin/sh
# Read-only jack-audio diagnostics; never opens a PCM or writes mixer state.
set -u
echo "=== extcon madera ==="
for p in /sys/class/extcon/*; do
  if [ "$(cat "$p/name" 2>/dev/null)" = "madera-extcon" ]; then
    echo "$p"; cat "$p/state"; fi
done
echo "=== dapm ==="
for w in HEADPHONE SPEAKER RECEIVER HEADSETMIC DMIC1 DMIC2; do
  echo "--- $w ---"; cat "/sys/kernel/debug/asoc/beyond-madera/dapm/$w" 2>/dev/null
done
echo "=== default sink/source ==="
PULSE_SERVER=unix:/run/nuxel-wayland/pulse/native pactl get-default-sink 2>/dev/null
PULSE_SERVER=unix:/run/nuxel-wayland/pulse/native pactl get-default-source 2>/dev/null
echo "=== sinks/sources ==="
PULSE_SERVER=unix:/run/nuxel-wayland/pulse/native pactl list short sinks 2>/dev/null
PULSE_SERVER=unix:/run/nuxel-wayland/pulse/native pactl list short sources 2>/dev/null
echo "=== codec route controls ==="
amixer -c beyondmadera cget name="HPOUT2 Digital Switch" 2>/dev/null | grep ': values'
amixer -c beyondmadera cget name="ABOX SPKAMP_EN" 2>/dev/null | grep ': values'
amixer -c beyondmadera cget name="ABOX UAIF0 SPK" 2>/dev/null | grep ': values'
amixer -c beyondmadera cget name="ABOX UAIF1 SPK" 2>/dev/null | grep ': values'
