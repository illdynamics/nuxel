# Lumia integration checks

The Trixie main armhf index inspected for R1 lists glibc 2.41, systemd 257.13, Phosh 0.46.0 and Phoc 0.46.0. Use the individual artifact manifest for installed revisions, including security updates. Nothing here qualifies a Lumia.

| Area | Check before relying on it |
| --- | --- |
| CPU | [Debian ARMHF](https://www.debian.org/releases/trixie/armhf/ch02s01.en.html) needs little-endian ARMv7, Thumb-2 and VFPv3 (D16 sufficient). Verify EABI and kernel VFP support. Test arm-linux-gnueabihf glibc and /lib/ld-linux-armhf.so.3 independently of Alpine musl. |
| Kernel | [systemd 257 requirements](https://github.com/systemd/systemd/blob/v257/README) give 3.15 as the upstream floor and 5.4 as recommended baseline. Neither proves a vendor kernel works. Prefer a maintained kernel with unified cgroup v2. Check /sys/fs/cgroup/cgroup.controllers. Legacy cgroups are refused by default. |
| PID 1 and udev | Enable DEVTMPFS, CGROUPS, INOTIFY_USER, SIGNALFD, TIMERFD, EPOLL, NET, UNIX, SYSFS, PROC_FS, FHANDLE and TMPFS. Disable deprecated sysfs layout. Expect devtmpfs on /dev, devpts on /dev/pts, proc on /proc, sysfs on /sys and tmpfs on /run. Check kernel firmware loading, early storage and root filesystem support, console driver and entropy. |
| Network | Supply interface drivers, INET, packet sockets, cfg80211 and any required firmware and regulatory support. Check discovery with iw phy. NetworkManager owns configuration with wpa_supplicant. |
| Graphics | Check DRM primary node, KMS connectors and modes, GBM/EGL, logind seat access and Mesa driver support. A framebuffer alone warrants investigating fbdev and kernel display drivers. It cannot establish Phoc compatibility. Test software rendering separately and measure RAM. |
| Input and audio | Check evdev nodes, udev properties, libinput touchscreen recognition and orientation. Check ALSA cards before PipeWire and WirePlumber routing. |
