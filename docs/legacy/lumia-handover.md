# LEGACYGEDDON R2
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

### Lumia 550 lab startup without a USB keyboard

The login banner is expected. Run 53191462367 shipped Phoc and Phosh disabled at boot. Its version tests never opened a display. The [Saimaa port](https://github.com/axy0n-qli/linux-microsoft-lumia-550) documents BootShim → LK → microSD, Linux 6.1.0-saimaa, simpledrm and RMI4. Verify the running release. Preserve the working boot partition, DTB, modules (including any release suffix), firmware, modules-load files, USB service/helper and NetworkManager profile. Do not copy generic flash commands or replace the boot chain.

On a test copy of a trusted SD card, mount the ext4 Debian root at /mnt/saimaa on Linux. Use the script next to the new tarball or from images/legacy/debian13-armhf. It also works on the previous unified root with an existing user. No ARM emulator required for this switch. Check the user first. Avoid shared passwords, root SSH and privileged lab accounts. **This enables physical autologin** into the named user's session. Use only on a controlled test phone.

```sh
grep '^quentin:' /mnt/saimaa/etc/passwd
sudo bash lumia-ui.sh /mnt/saimaa enable quentin software
sync
sudo umount /mnt/saimaa
```

Boot normally. The Debian Phosh service creates a PAM session, starts Phoc with Mesa software rendering and hands off to Phosh. Without chvt the helper keeps tty1. With kbd it uses the vendor tty7. One attempt per boot, no restart loop. For the normal renderer repeat with auto. If access works locally, a manual test from a non-root active VT in console mode is `LIBGL_ALWAYS_SOFTWARE=1 WLR_RENDERER_ALLOW_SOFTWARE=1 phosh-session`. An SSH shell alone is not the local seat.

After about two minutes shut down cleanly and remount the test root. Inspect the private log locally, redact identifying details before sharing. To undo the lab startup on that same card run the following.

```sh
sudo cat /mnt/saimaa/var/log/nuxel-lumia/last-boot.log
sudo bash lumia-ui.sh /mnt/saimaa disable
sync
sudo umount /mnt/saimaa
```

- No DRM card or connector mode? Check simpledrm, DT framebuffer handoff and clocks. fbcon text alone does not prove KMS. Inspect drm_info before changing renderers.
- Card present but permission errors? Check loginctl seat-status seat0, the active VT, logind and udev. For EGL failures inspect phoc logs and Mesa swrast. Test wayland-info and kgx once visible.
- No touch? Check rmi_i2c, evdev, libinput list-devices, rotation, taps and Squeekboard typing.
- No USB? Check UDC state, matching g_ether module, saimaa-usb.service, usb0, the host network and key-only SSH in that order. The generic archive supplies no gadget setup. A working USB cable alone provides no login.

### Nuxel Home on ARMHF

The new archive adds **Nuxel Home Preview** to Phosh. Launch it manually after testing Phosh. It serves the repository Home and common web resources on ephemeral IPv4 loopback, uses an ephemeral GTK4 WebKit session and provides no privileged bridge. Test rendering, scrolling, gestures and return to Phosh. Do not enter real credentials. This is a frontend test, not a system lock or app runtime. Check free space and RAM before deploying. Recalculate the SD image size from the expanded tree rather than assuming the old 1 GiB layout fits.

For an existing Debian root install python3, python3-gi, gir1.2-gtk-4.0 and gir1.2-webkit-6.0 through Debian apt on the target or in a properly configured ARMHF chroot. Then from this branch's images/legacy/debian13-armhf directory on the Linux host run `sudo bash install-home.sh /mnt/saimaa` on the offline root. The installer needs the full source checkout. The new archive already includes these dependencies and files.

Before replacing Phosh Home, port the native WebKit host and capability bridge, authenticate through the real session, integrate app activation and lifecycle, rebuild selected apps for ARMHF and qualify memory under load. Keep unavailable hardware features disabled. Do not install Fedora ARM64 binaries or Samsung services.

### Collaboration

Use cs/lumia-armv7 for kernel, hardware findings and physical tests. Use cs/legacygeddon-r1 for Debian, graphics and CI. Both branches welcome maintainer and Quentin changes. Exclusions apply to everyone with write access. Repository permissions remain repository-wide. Production integration requires reviewed PRs to main.

Report mode, run URL, SHA, model, kernel revision, sanitized preflight, first failing command, expected and observed behavior, redacted logs and recovery outcome. Never include identifiers or credentials.
