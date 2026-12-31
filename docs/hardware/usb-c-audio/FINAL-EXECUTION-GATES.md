# USB-C final execution gates — 2026-12-24
- Reconcile running kernel source, dirty patches, DTB, modules and current main before building. Never flash the historical candidate merely because it exists.
- Coordinate exclusive physical-device ownership with camera/GNSS/fingerprint agents.
- Reproduce direct ALSA playback and capture first; record PCM pointer movement, URB completions, errors and negotiated formats. Enumeration is not playback.
- If necessary build native UAC with Samsung offload disabled; inspect config diff and preserve unrelated capabilities. Verify boot image layout, partition identity, backups, recovery access and hashes before deployment.
- Qualify actual audible playback at low volume, microphone recording, duplex, media applications, Settings, Nuxel Phone calls, hotplug fallback, suspend and reboot. Never infer audible success from software counters.
- Test privacy on unplug, speaker/jack/Bluetooth/HDMI and charging/network regressions. Record exact evidence and keep PR draft until all gates pass.
- No Android userspace dependencies. No release or merge without explicit request.
