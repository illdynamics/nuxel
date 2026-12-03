# Route safety

- Extended gain is applied in the player only; the PipeWire sink stays at the
  ≤100% part, so a switch to the internal speaker never inherits a +6 dB
  software boost.
- `nuxel-amp` polls `madera-extcon HEADPHONE` once per second. If boosted media
  was playing and the jack disappears: pause + clamp the request/effective
  volume to 100% and notify. (`route_guard`)
- Mic, call uplink/downlink, ringtone/alarm streams are untouched: gain is a
  media-player DSP stage, never a server-wide or codec-register change.
- Bluetooth / USB-C / speaker paths and the existing telephony improvements are
  unchanged.
- Headphones were NOT detected plugged at test time (`HEADPHONE=0`), so the
  unplug/reconnect physical sequence is **NOT_RUN**.
