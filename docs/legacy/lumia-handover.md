# LEGACYGEDDON R1.2
## Welcoming the Axy0n Lumia Chapter

Welcome to the Nuxel Development Department of Doom, @axy0n-qli. 🐧
Quentin, your Alpine bring-up gives us a running hardware lab and a recovery path. Keep both intact. Debian 13 armhf gives us glibc, systemd and packaged Phosh on ARMv7 without carrying over the Fedora ARM64 hardware stack. This is one experimental ARMHF userspace archive. Quentin supplies a compatible kernel, device tree, firmware and boot mechanism.

### One rootfs, console first

Open [Actions](https://github.com/illdynamics/nuxel/actions/workflows/legacy-armhf-rootfs.yml), choose a successful cs/legacygeddon-r1 run and sign in to download **nuxel-debian13-armhf-rootfs** under Artifacts. Compare SHA-256 with the run summary. On a trusted Linux host with ARMHF execution (native or qemu-arm binfmt with the F flag), use a fresh empty directory on a Linux filesystem for each test.

```sh
unzip nuxel-debian13-armhf-rootfs.zip -d unified
cd unified
sha256sum -c SHA256SUMS
root=$(mktemp -d)
sudo tar --numeric-owner --same-owner --same-permissions --acls --xattrs --xattrs-include='*' -xJpf nuxel-debian13-armhf-rootfs.tar.xz -C "$root"
sudo chroot "$root" dpkg --print-architecture
sudo chroot "$root" getconf GNU_LIBC_VERSION
sudo bash provision.sh "$root" quentin --sudo
```

Choose a strong unique console password at the prompt. For key-only SSH use the following **instead of** the last line. Omit --sudo for an unprivileged user.

```sh
sudo bash provision.sh "$root" quentin --sudo --key "$HOME/.ssh/id_ed25519.pub" --ssh
```

Use a clean extraction if provisioning fails. Never place private keys inside the tree. Root is locked. SSH defaults off. Explicit activation generates host keys locally before sshd starts. Verify fingerprints from console with `ssh-keygen -lf /etc/ssh/ssh_host_ed25519_key.pub`. No first-boot download is needed.

### Hardware handoff

From Alpine run `sh lumia-preflight.sh` and review output before sharing. Keep Alpine and its boot entry untouched. Stage Debian on separate storage reachable by your own boot mechanism. Supply your bootloader, matching device tree, kernel and any early userspace needed to mount the root. Place matching modules under /usr/lib/modules/<kernel-release>/ and locally licensed firmware under /usr/lib/firmware/ in the new tree. Run depmod for that release. Set your own root= and console= arguments and launch /sbin/init on a writable root. Keep an independent recovery route.

Check console login, `systemctl --failed`, `journalctl -b -p warning`, `nmcli general status` and `rfkill`. For PID 1 failures capture early console output with systemd.log_target=console systemd.log_level=debug and check loader, mounts and cgroup v2 first. For Wi-Fi check driver and firmware messages before association, DHCP, DNS and reconnect. Redact network details.

### Graphical mode

From a normal local VT login check XDG_RUNTIME_DIR, loginctl session-status and drm_info. Run `/usr/bin/phosh-session`. Try `LIBGL_ALWAYS_SOFTWARE=1 phosh-session` for Mesa software rendering. Test wayland-info and kgx in session. Software rendering still needs a working display backend. Check input with `sudo libinput list-devices` and `sudo libinput debug-events`. Confirm touch coordinates and keyboard entry. Stop recording before entering secrets.

For optional graphical startup after successful testing, keep normal authenticated VT login and add a single guarded launch to ~/.profile on tty1 only. Use `if [ "$(tty)" = /dev/tty1 ] && [ ! -e "$HOME/.console-only" ]; then phosh-session; fi`. A failed session returns to shell. Touch ~/.console-only to skip it or use another VT. Keep multi-user.target as recovery default and use systemd.unit=multi-user.target if needed.

### Collaboration

Use cs/lumia-armv7 for kernel, hardware findings and physical tests. Use cs/legacygeddon-r1 for Debian, graphics and CI. Both branches welcome maintainer and Quentin changes. Exclusions apply to everyone with write access. Repository permissions remain repository-wide. Production integration requires reviewed PRs to main.

Report mode, run URL, SHA, model, kernel revision, sanitized preflight, first failing command, expected and observed behavior, redacted logs and recovery outcome. Never include identifiers or credentials.
