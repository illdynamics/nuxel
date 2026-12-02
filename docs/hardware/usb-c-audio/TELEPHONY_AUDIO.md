# Telephony

Actual installed implementation: native IMS/VoLTE, Radio1 on session bus
unix:path=/run/nuxel-wayland/bus. Methods and signals were introspected locally.
System-bus Radio1 is not the full call-control API. GetCalls returns a(ussb).

The installed audio_call.c is SHA256
6590fd8ffadaaf8c810c6a05068f1e90c228156561d9f8c8228ed369263b58a4.
Installed radiod is SHA256
e3f1cb4047a0f070aa24ffbe6ef9ffc023db17668654fdf9127f9f34c267cfff.
Newer source lives in owner work/fix-20261201 and /root/fix-20261201/src.
It uses asynchronous Pulse streams with bounded queues and existing jitter/drift
work. Internal PCM source/sink are explicit; selecting the media default alone
cannot fix this path.

telephony-default-endpoints.patch changes only the two Pulse connection device
arguments to NULL in an isolated candidate. It does not remove any processing.
Not deployed: source ownership/build integration and mid-call codec route changes
must be completed before replacing the known-working radio.

Calls placed: zero. No DTMF feedback. No microphone recordings. 1200 testing is
gated behind independent MP3 and WAV physical confirmation; neither passed.
Remote-party intelligibility requires separate authorized end-to-end evidence.
