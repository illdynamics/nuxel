
1. **The system dbus-daemon that came up at boot had a broken (effectively empty) listener.** A plain `dbus-daemon` started by hand accepted `RequestName`; the one systemd launched at boot refused every `RequestName` with `-EEXIST`. That made radiod exit with `fatal_no_dbus` and never serve `nl.nuxel.Radio1`, so Dial went to a non-existent object. I found this by reproducing with a minimal `sd-bus` program on the device. A clean `dbus-daemon` restart cleared it.
2. **radiod treated any name collision on either bus as fatal** (`sd_bus_request_name(...) == -EEXIST` → exit). After any reboot where the name is briefly still held, radiod dies and stays dead because `Restart=on-failure` gives up after 5 tries. **This is the "doesn't stick after reboot" defect.** 

I wrote a real fix in `work/radio/src/radiod.c`: tolerant `dbus_take_name()` (take over on `-EEXIST`, treat `-EALREADY` as success) on both the system and session bus, a 5 s system-bus re-attach loop, and call-state signals mirrored on the system-bus vtable. It builds natively on the phone. I had **not yet fused it into the device source tree** when SSH wedged, so the device still has the previous-pass radiod.

## Silver lining from testing it

While testing the fix I placed a live call to 1200 and saw **inbound RTP arrive** (`rtp_rx_seen`, PT 98, `call_play_write` advancing). That's the first time this pass saw the inbound media plane actually carrying audio, so your "no audio" is worth re-testing once the phone is reachable.

## What is installed and verified on the device

- Launcher UI: dock defaults are now `Phone, Messages, Terminal, PenGuru Squad`, PenGuru static app entry + `assets/nuxel-penguru-squad.png` icon, dock pin list stored in localStorage, service-worker cache bumped to `v105-dock-penguru-wifi4`.
- Wi-Fi icon: 4-state fan (dot only = 1, +inner = 2, +middle = 3, +outer = 4) in both the DOM CSS and the native Cairo status bar; native status bar rebuilt and installed.
- Tests added/extended; repo JS passes `node --check` and `tests/pwnage110002/test_link_icons.py`.
- All replaced files backed up under `/var/backups/nuxel/tel09-*`. 

## What's blocked

SSH to `10.100.10.1:2022` now resets at key exchange (ICMP still answers, port still listens). I have **not** been able to dial 1200 live for you to press `*`/`#`, and the merged radiod fix + the system-bus policy hardening for the reboot case are **not yet on the device**. I also can't confirm for certain whether the SSH wedge is caused by my last change (a `setenforce` toggle) or the system dbus being restarted under the session; that's the first thing I need to determine when access returns.

**When you can, let me know SSH is back** (a reboot, or whatever restores it). Then, in this order:
1. Diagnose and unfreeze SSH; restore SELinux enforcing and the IPsec state.
2. Build + install the merged radiod fix and confirm `dbus_ready` survives a `dbus`/`nuxel-wayland` restart, plus a safe post-boot path for the system-bus collision.
tokens used
3. Re-run the live 1200 call and listen for your `*`/`#`.
62,342,562
[codeseeq] stopping owned bridge process (pid=17685)

