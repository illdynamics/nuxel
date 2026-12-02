# Offline build/test record (2026-11-30T02:33:05Z)

Host: Darwin 24.6.0 arm64 | cc: Apple clang version 17.0.0 (clang-1700.6.3.2) | make: GNU Make 3.81
sqlite: 3.43.2

```
$ make
rc=0 (57 test binaries + 22 volte scenarios)
$ tests/run-offline-tests.sh
{"svc":"nuxel-radiod","event":"cm_media_open","ok":true,"codec":"amr-nb","lport":56280,"fd":6,"raddr":"127.0.0.1","rport":53123,"pt":98}
VoLTE signalling edge cases: PASS
RESULT=PASS: 0 failures
RESULT=PASS: 0 failures
RESULT=PASS: 0 failures
RESULT=PASS: 0 failures
```

Coverage gaps (offline only): radiod.c (needs libsystemd+ALSA/Pulse), socket_compat.c (Linux SYS_ socket calls; macOS syscall() deprecated), and the packaged install scripts. These must run on a Fedora/Linux host or container (see docs/BUILD.md).
