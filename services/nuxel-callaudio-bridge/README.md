# nuxel-callaudio-bridge

Exposes `org.mobian_project.CallAudio` on the **session** bus for GNOME Calls'
in-call Speaker and Mute controls, and relays each verb to the native backend.

## Why

GNOME Calls (Flathub, aarch64) drives Speaker/Mute through callaudiod, which
owns `org.mobian_project.CallAudio`. The stock `callaudiod` crashes on Nuxel
("No suitable card found") because PipeWire exposes only a raw ALSA sink
(`hw:0,1`), not the mobile-audio card profile callaudiod expects.

`nuxel-radiod` is the sole owner of the call audio route and microphone mute,
and already exposes the exact verbs needed:

```
nl.nuxel.Radio1Control.SetAudioRoute("speaker"|"earpiece") -> b
nl.nuxel.Radio1Control.SetMute(true|false)                 -> b
```

This small relay owns `org.mobian_project.CallAudio` on the session bus
(uid 1000, where the Flatpak GNOME Calls talks) and translates each CallAudio
verb into the matching `nl.nuxel.Radio1` verb on the system bus. It never opens
the modem, never touches Pulse/PipeWire card profiles, and never duplicates
routing — radiod stays the single audio owner.

## Interface contract

Implements the `org.mobian_project.CallAudio` interface (provided by the
installed `callaudiod` package at
`/usr/share/dbus-1/interfaces/org.mobian_project.CallAudio.xml`):

| Method | Signature | Native relay |
| ------ | --------- | ------------ |
| `SelectMode(u)` | `u -> b` | tracks voice-call mode truthfully (return true) |
| `EnableSpeaker(b)` | `b -> b` | `SetAudioRoute("speaker"|"earpiece")` |
| `MuteMic(b)` | `b -> b` | `SetMute(bool)` |
| `AudioMode` (read) | `u` | last accepted mode (0 default / 1 voice call) |
| `SpeakerState` (read) | `u` | 1/0 from confirmed route |
| `MicState` (read) | `u` | 1/0 from confirmed mute |

Handset-first candidate policy: SpeakerState initializes off and refreshes from
Radio1Bridge GetVoiceStatus for an active call. An accepted explicit toggle emits
PropertiesChanged; a rejected toggle leaves the previous state intact. During a
provider outage the bridge retains its last known state. Neither this state nor a
successful mixer write is physical acoustic evidence.

## Deployment

- `systemd/nuxel-callaudio-bridge.service` — runs as `User=nuxel` against the
  user session bus (`/run/user/1000/bus`), `WantedBy=multi-user.target`,
  restart=always. Requires `nuxel-radiod.service` and the nuxel-wayland session
  bootstrap ordering.
- Flatpak permission: `org.mobian_project.CallAudio=talk` on the **session** bus
  for `org.gnome.Calls` is shipped by the Flathub package's own manifest (verified
  via `flatpak info --show-permissions org.gnome.Calls`). The `org.ofono` system-bus
  permission and the keyfile `autoload-plugins` are configured by
  `services/nuxel-ofono-bridge/setup-flatpak-calls.sh`.

The stock `/usr/share/dbus-1/services/org.mobian_project.CallAudio.service`
still points at `/usr/bin/callaudiod`; because this bridge owns the name via its
own systemd unit before GNOME Calls activates it, callaudiod is never spawned.
