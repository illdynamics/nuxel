# Nuxel on Lumia · Alpine ARMv7 research port

Welcome! The first milestone is one Nuxel application running as an ordinary user on the existing Lumia Alpine installation. Keep the known-good boot path intact. No Samsung images, partition commands, Odin or TWRP.

## First contribution

Work on `cs/lumia-armv7`. Until direct access is arranged, fork Nuxel, fetch this branch from upstream and open a PR targeting it. Keep Samsung builds and release workflows unchanged.

1. Record the Lumia model and RM variant, SoC, Alpine version, kernel source commit, config, device tree, firmware requirements, boot method and recovery steps. Confirm the kernel and userspace separately. ARMv7 Alpine alone does not establish CPU capability.
2. Finish the normal user setup and Wi-Fi work. Record association, DHCP, DNS and reconnect results. Keep USB or console access available. Redact network names, addresses, identifiers and credentials.
3. Check display, touch, charging and available RAM. Mark each working, partial, blocked or untested with one reproducible check. Record the first blocker even if Wi-Fi is unfinished.

```sh
uname -m
uname -r
apk --print-arch
cat /etc/alpine-release
tr '\000' '\n' < /proc/device-tree/compatible
free -m
ls /sys/class/net /sys/class/power_supply /dev/dri /dev/input
```

Missing paths are useful findings. Include sanitized results in the first PR.

## First UI demonstration

Keep Alpine and reuse its kernel, modules and firmware. Check available ARMv7 packages for a Wayland compositor and GTK. Test display and touch with a simple client first. If DRM is missing, document the framebuffer and kernel driver before choosing a compositor.

Pick one small Nuxel app with few hardware dependencies. Build from source for ARMv7 musl, document packages and commands, and identify any dependencies on glibc, systemd, ARM64 binaries or Samsung services. Use the existing init system. Keep unavailable hardware features disabled. The Fedora ARM64 phone image cannot run natively on an ARMv7 kernel.

Show a repeatable launch, a touch interaction, clean exit and return to the existing session. Include a photo or sanitized logs and rollback instructions. This demonstrates application portability only.

## Follow-up

Use the hardware results for a NUCLEAR research profile. Investigate missing drivers individually after checking existing Linux support. Defer modem, cameras and flashable images until the baseline is reproducible and recovery is verified.
