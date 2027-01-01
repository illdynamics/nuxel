Absolutely! :D That's one of the advantages of the current Nuxel Amp implementation.

The exact same v0.2.0 RPM is intended to run on both your Samsung Galaxy S10+ running Nuxel and your Fedora laptop with the RTX 3060.

Because it's a noarch RPM, you don't need separate ARM64 and x86-64 packages.
Install on Fedora
Open a terminal in your downloads directory:
sudo dnf install ./nuxel-amp-0.2.0-1.noarch.rpm


DNF should automatically resolve the required dependencies.

Then launch it:
nuxel-amp


It should also appear as Nuxel Amp in your desktop application menu.
No Nuxel OS required
- Native GTK4 interface.
- Same black-and-cyan retro skin.
- GStreamer playback and equalizer.
- PipeWire audio integration through the system audio stack.
- MPRIS desktop media controls.
- Local music library and playlists.
- No mandatory Nuxel-specific services.
- No browser or Android dependencies.
The only caveat is that I haven't been able to verify an actual Fedora installation or GTK4 runtime launch yet.

In fact, I would test it on your Fedora laptop first, before installing it on Nuxel. It'll be much easier to debug any initial application issues without introducing phone-specific complications.

You're essentially building your own independent Linux media player now, not just another Nuxel system app. And once we add Flatpak packaging, Ubuntu and Debian users can join the penguin party too. 🐧⚡
