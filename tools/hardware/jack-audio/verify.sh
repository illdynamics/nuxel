#!/bin/sh
# Verify the analogue headphone route is safely active with the internal mic.
set -u
hp=$(amixer -c beyondmadera cget name="HPOUT2 Digital Switch" 2>/dev/null | grep ': values')
spk=$(amixer -c beyondmadera cget name="ABOX SPKAMP_EN" 2>/dev/null | grep ': values')
mic=$(PULSE_SERVER=unix:/run/nuxel-wayland/pulse/native pactl get-default-source 2>/dev/null)
echo "HPOUT2 Digital Switch: $hp"
echo "SPKAMP_EN: $spk"
echo "default source: $mic"
case "$hp:$spk" in
  *on,on*:values=0) echo "HEADPHONE ROUTE: OK";;
  *) echo "HEADPHONE ROUTE: NOT EXPECTED"; exit 1;;
esac
case "$mic" in
  alsa_input.hw_0_13) echo "INTERNAL MIC: OK";;
  *) echo "INTERNAL MIC: NOT SELECTED ($mic)"; exit 1;;
esac
