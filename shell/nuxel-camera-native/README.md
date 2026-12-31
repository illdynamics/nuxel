# nuxel-camera-native

A genuinely Nuxel-owned native GTK4 Camera application (Python + PyGObject +
GTK4/libadwaita), independent of the Camera Gallery PWA and of GNOME Snapshot.

- Own application id `org.nuxel.CameraNative`, own `.desktop` entry.
- Opens the qualified PipeWire source and displays real JPEG frames in GTK.
- Saves captured frames through the Nuxel bridge media store; there are no
  root calls from the app.
- Opens Nuxel Gallery (the org.nuxel.Photos package identity is preserved) for trusted gallery navigation.

The provider releases the sensor after five idle seconds. The app can open
an idle source, then waits for a new frame and bridge verification before
enabling the shutter. Privacy revocation or loss of frames closes the stream.
