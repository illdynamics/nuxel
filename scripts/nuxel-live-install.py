#!/usr/bin/env python3
"""Install a Nuxel live-userspace staging tarball on the running phone.

The tarball is produced by scripts/nuxel-deploy-live.py and contains:

    plan.json                  [{source,target,mode,sha256,bytes}, ...]
    files/<repo-relative>      exact bytes from tools/s10plus/a43/package-live.py

This installer is intentionally userspace-only.  It refuses any target outside
the phone userspace roots, backs up every replaced file, installs atomically and
rolls the whole transaction back if a service health check fails.

Usage (normally invoked by nuxel-deploy-live.py):
  sudo python3 nuxel-live-install.py --payload /tmp/nuxel-live.tar.gz

Safety:
  * no partition, kernel, DTB/DTBO, firmware, modem/EFS or block-device writes;
  * every source is SHA-256 checked against the plan before one byte is written;
  * the previous file bytes are kept under
    /var/lib/nuxel/live-deploy/rollback-<stamp>/<absolute target>;
  * --root DIR installs into a local test root and never calls systemctl.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time
from pathlib import Path

# Exact compatible graphics assets; do not allow arbitrary system libraries.
GPU_TARGETS = {
    "/usr/sbin/phoc",
    "/usr/lib64/libwlroots-0.19.so", "/usr/lib64/libEGL_mesa.so.0.0.0",
    "/usr/lib64/libgallium_dri.so", "/usr/share/glvnd/egl_vendor.d/50_mesa.json",
    # Native WebKitGTK/JSC generation (kbase-dmabuf patched) + process bins.
    "/usr/lib64/libwebkit2gtk-4.1.so.0.24.4",
    "/usr/lib64/libjavascriptcoregtk-4.1.so.0.11.8",
    "/usr/lib64/webkit2gtk-4.1/injected-bundle/libwebkit2gtkinjectedbundle.so",
    "/usr/libexec/webkit2gtk-4.1/WebKitWebProcess",
    "/usr/libexec/webkit2gtk-4.1/WebKitNetworkProcess",
    "/usr/libexec/webkit2gtk-4.1/WebKitGPUProcess",
}
ALLOWED_PREFIXES = (
    "/usr/share/nuxel/",
    "/usr/share/doc/nuxel/",
    "/usr/share/applications/",
    "/usr/share/xdg-desktop-portal/",
    "/usr/share/dbus-1/services/",
    "/etc/xdg-desktop-portal/",
    "/usr/lib/nuxel/",
    "/usr/libexec/nuxel/",
    "/usr/bin/nuxel-",
    "/etc/nuxel/",
    # Forwarding/rp_filter tunables shared by USB tethering and the hotspot.
    # The deploy mapper has always produced /etc/sysctl.d/90-nuxel-tether.conf
    # as a target; without this prefix the whole deploy was refused on the
    # phone even though every other hash had verified.  Declarative sysctl
    # only - no block-device path and nothing loaded from it here.
    "/etc/sysctl.d/",
    # v0.8.5: the firewall rulesets + unit.  /etc/nftables contains only
    # declarative rules (no block device path; the tool refuses those).
    "/etc/nftables/",
    # v0.8.5: kernel tethering sysctls are declarative parameter files (no
    # block device, firmware or modem write); the payload ships
    # configs/nuxel/sysctl/90-nuxel-tether.conf here.
    "/etc/sysctl.d/",
    "/etc/profile.d/",
    "/etc/xrdp/",
    "/etc/pam.d/",
    "/etc/dbus-1/system.d/",
    # Session-bus policy for the in-app consent surface (org.nuxel.PhoshAgent).
    # Session policy files cannot grant device or root privileges; they only
    # control who may own/call one session bus name.
    "/etc/dbus-1/session.d/",
    "/etc/systemd/system/",
    "/usr/lib/systemd/system/",
    # Session user units (the camera portal is a per-user session service).
    "/usr/lib/systemd/user/",
    # S10+ NetworkManager policy: wlan0 is the station NM owns and wlan1 is
    # reserved for hostapd (managed=0).  This is declarative conf.d text with
    # no device path; it is required for single-owner hotspot behaviour.
    "/etc/NetworkManager/conf.d/",
    "/usr/lib/udev/rules.d/",
    "/usr/local/libexec/nuxel/",
    "/usr/local/bin/nuxel-",
)
FORBIDDEN_PARTS = ("/dev/", "/boot/", "/proc/", "/sys/", "/run/", "/var/lib/nuxel/live-deploy/")
FORBIDDEN_SUFFIXES = (".img", ".dtb", ".dtbo", ".gz", ".tar", ".ko")

# v0.8.2: the legacy profile hook printed a second, different ASCII banner on
# top of sshd's canonical /etc/banner.  /etc/profile.d/nuxel-banner.sh is now
# the one local-TTY hook and is silent for SSH; retire the duplicate.
LEGACY_REMOVE = ("/etc/profile.d/99-nuxel-banner.sh",)

# The bridge is the authority for the permission store and location provider.
# A bridge that exited during a previous deploy can remain inside systemd's
# StartLimitIntervalSec window, so clear that rate-limit state before the real
# restart and only then health-test THIS installation.
UNIT_RESTART_CLEAN = ("nuxel-bridge",)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def safe_target(target: str) -> bool:
    if not target.startswith("/") or ".." in target.split("/"):
        return False
    if target not in GPU_TARGETS and not any(target.startswith(prefix) for prefix in ALLOWED_PREFIXES):
        return False
    if any(part in target for part in FORBIDDEN_PARTS):
        return False
    if target.endswith(FORBIDDEN_SUFFIXES):
        return False
    return True


def under_root(root: Path, target: str) -> Path:
    return root / target.lstrip("/")


def rollback(root: Path, backup_root: Path, entries: list[dict], changed: list[str]) -> None:
    for target in reversed(changed):
        dest = under_root(root, target)
        backup = backup_root / target.lstrip("/")
        try:
            if backup.exists() or backup.is_symlink():
                dest.parent.mkdir(parents=True, exist_ok=True)
                # Restore without truncating an inode mapped by a live process.
                with tempfile.TemporaryDirectory(prefix=".nuxel-rollback-", dir=dest.parent) as tmpdir:
                    tmp = Path(tmpdir) / "restored"
                    if backup.is_symlink():
                        tmp.symlink_to(os.readlink(backup))
                    else:
                        shutil.copy2(backup, tmp)
                        os.chown(tmp, backup.stat().st_uid, backup.stat().st_gid)
                    os.replace(tmp, dest)
                print("ROLLBACK restored %s" % target)
            elif dest.exists() or dest.is_symlink():
                dest.unlink()
                print("ROLLBACK removed %s" % target)
        except OSError as exc:
            print("ROLLBACK FAILED %s: %s" % (target, exc), file=sys.stderr)


def systemctl(*args: str, check: bool = False) -> int:
    return subprocess.run(["systemctl", *args], check=check).returncode


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--payload", required=True)
    ap.add_argument("--stamp", default=time.strftime("%Y%m%dT%H%M%SZ", time.gmtime()))
    ap.add_argument("--root", default="/")
    ap.add_argument("--restart", default="nuxel-bridge,nuxel-http-bridge,nuxel-soundd,nuxel-clockd")
    ap.add_argument("--no-restart", action="store_true")
    ap.add_argument("--files-only", action="store_true",
                    help="Install plan and reload units only; no service activation or legacy cleanup")
    ap.add_argument("--health-timeout", type=float, default=25.0)
    args = ap.parse_args(argv)

    root = Path(args.root).resolve()
    local = root == Path("/")
    payload = Path(args.payload)
    if not payload.is_file():
        print("missing payload: %s" % payload, file=sys.stderr)
        return 2

    work = Path(tempfile.mkdtemp(prefix="nuxel-live-install-"))
    changed: list[str] = []
    backup_root = root / "var/lib/nuxel/live-deploy" / ("rollback-" + args.stamp)
    try:
        with tarfile.open(payload, "r:gz") as tf:
            for member in tf.getmembers():
                name = Path(member.name)
                if name.is_absolute() or ".." in name.parts or member.issym() or member.islnk() or member.isdev():
                    raise SystemExit("unsafe payload member: %s" % member.name)
            tf.extractall(work, filter="data")

        plan = json.loads((work / "plan.json").read_text())
        if not isinstance(plan, list) or not plan:
            raise SystemExit("plan.json is empty")

        # Validate the whole plan before touching the device.
        # Keyed by (source, target): several repository sources legitimately map
        # to more than one installed path (the bridge's nfc_provider.py exists in
        # both trees).  Keying by target alone left the second copy unwritten.
        seen: dict[tuple[str, str], str] = {}
        for entry in plan:
            target = entry["target"]
            source = entry["source"]
            if not safe_target(target):
                raise SystemExit("refused target: %s" % target)
            gid = entry.get("gid")
            if gid is not None and (not isinstance(gid, int) or gid < 0):
                raise SystemExit("invalid gid for %s" % target)
            src = work / "files" / source
            if not src.is_file():
                raise SystemExit("payload missing source: %s" % source)
            got = sha256_file(src)
            if got != entry["sha256"]:
                raise SystemExit("payload hash mismatch for %s: %s != %s" % (source, got, entry["sha256"]))
            key = (source, target)
            previous = next((v for (src_name, tgt), v in seen.items()
                             if tgt == target), None)
            if previous is not None and previous != got:
                raise SystemExit("conflicting bytes for target %s" % target)
            seen[key] = got
        print("VALIDATED %d file(s), %d target(s)" % (len(plan), len(seen)))

        backup_root.mkdir(parents=True, exist_ok=False, mode=0o700)
        os.chmod(backup_root, 0o700)

        # Back up and install.
        for entry in plan:
            source, target, mode = entry["source"], entry["target"], int(entry["mode"])
            gid = entry.get("gid")
            src = work / "files" / source
            dest = under_root(root, target)
            if dest.exists() and dest.is_dir():
                raise SystemExit("refusing to replace directory: %s" % target)
            # Two sources may share one target only when their bytes are equal
            # (validated above); install it once.
            if target not in changed:
                # A full payload often includes byte-identical policy and
                # shared libraries. Keep their inodes and avoid triggering
                # an unnecessary D-Bus reload or invalidating live mappings.
                if (dest.is_file() and not dest.is_symlink()
                        and (dest.stat().st_mode & 0o7777) == mode
                        and (gid is None or dest.stat().st_gid == gid)
                        and sha256_file(dest) == entry["sha256"]):
                    continue
                if dest.exists() or dest.is_symlink():
                    backup = backup_root / target.lstrip("/")
                    backup.parent.mkdir(parents=True, exist_ok=True)
                    if dest.is_symlink():
                        backup.symlink_to(os.readlink(dest))
                    else:
                        shutil.copy2(dest, backup)
                        os.chown(backup, dest.stat().st_uid, dest.stat().st_gid)
                dest.parent.mkdir(parents=True, exist_ok=True)
                tmp = dest.with_name(dest.name + ".nuxel-new")
                shutil.copyfile(src, tmp)
                os.chmod(tmp, mode)
                if gid is not None:
                    # Group-readable grant records are consumed by the
                    # unprivileged bridge; the store's group is resolved on the
                    # phone by nuxel-deploy-live.py, never guessed here.
                    os.chown(tmp, -1, gid)
                os.replace(tmp, dest)
                changed.append(target)
            got = sha256_file(dest)
            if got != entry["sha256"]:
                raise SystemExit("installed hash mismatch for %s: %s != %s" % (target, got, entry["sha256"]))
        for target in (() if args.files_only else LEGACY_REMOVE):
            if any(tgt == target for _, tgt in seen):
                continue
            dest = under_root(root, target)
            if not dest.exists() and not dest.is_symlink():
                continue
            backup = backup_root / target.lstrip("/")
            backup.parent.mkdir(parents=True, exist_ok=True)
            if dest.is_symlink():
                os.symlink(os.readlink(dest), backup)
            elif dest.is_file():
                shutil.copy2(dest, backup)
            dest.unlink()
            changed.append(target)
            print("RETIRED legacy file %s" % target)
        print("INSTALLED %d target(s); rollback=%s" % (len(changed), backup_root))

        if not local:
            print("SKIP systemd checks for --root %s" % root)
            print("DEPLOY_COMPLETE stamp=%s targets=%d" % (args.stamp, len(changed)))
            return 0

        systemctl("daemon-reload", check=True)
        if args.files_only:
            (backup_root / "COMMITTED").write_text(args.stamp + "\n")
            print("DEPLOY_COMPLETE stamp=%s targets=%d activation=deferred" % (args.stamp, len(changed)))
            return 0
        # Reload system policy without dropping existing bus connections.
        # Session policy belongs to the actual graphical session bus, not
        # the system bus. Activate it through the session lifecycle instead.
        if any(t.startswith("/etc/dbus-1/system.d/") for t in changed):
            if args.no_restart:
                print("DBUS_POLICY_ACTIVATION_DEFERRED")
            elif systemctl("reload", "dbus") != 0:
                rollback(root, backup_root, plan, changed)
                systemctl("daemon-reload")
                systemctl("reload", "dbus")
                print("DBUS_RELOAD_FAILED; rolled back", file=sys.stderr)
                return 1
        if any(t.startswith("/etc/dbus-1/session.d/") or
               t == "/etc/dbus-1/session-local.conf" for t in changed):
            print("SESSION_POLICY_ACTIVATION_REQUIRES_SESSION_RELOAD")
        if not args.no_restart and args.restart.strip():
            services = [s.strip() for s in args.restart.split(",") if s.strip()]
            for svc in services:
                # A bridge that exited during a previous deploy may still be
                # inside systemd's StartLimitIntervalSec window.  Clearing that
                # rate-limit state is a precondition for testing THIS install.
                if svc in UNIT_RESTART_CLEAN:
                    systemctl("reset-failed", svc)
                # A unit that was stopped by hand (or never enabled on an older
                # image) must still be brought up by a deploy.
                systemctl("reset-failed", svc)
                systemctl("restart", svc)
            deadline = time.time() + args.health_timeout
            failed = [svc for svc in services if systemctl("is-active", "--quiet", svc) != 0]
            while failed and time.time() < deadline:
                failed = [svc for svc in services if systemctl("is-active", "--quiet", svc) != 0]
                if not failed:
                    break
                time.sleep(1)
            if not failed:
                # A bridge that starts then exits (for example because one
                # grant file is unreadable) can look "active" to a single early
                # probe.  Require the same healthy set across a short stability
                # window before committing the deployment.
                stable_until = time.time() + 2.0
                while time.time() < stable_until and not failed:
                    time.sleep(0.5)
                    failed = [svc for svc in services if systemctl("is-active", "--quiet", svc) != 0]
            if failed:
                print("HEALTH_FAILED %s; rolling back" % ",".join(failed), file=sys.stderr)
                rollback(root, backup_root, plan, changed)
                systemctl("daemon-reload")
                if any(t.startswith("/etc/dbus-1/system.d/") for t in changed):
                    systemctl("reload", "dbus")
                for svc in services:
                    systemctl("restart", svc)
                return 1
            print("HEALTH_OK %s" % ",".join(services))

        # NUXEL: the audio socket permissions unit must be enabled so a reboot
        # cannot take the microphone away from session-user apps again.
        # The audio daemon recreates pulse/ (and the per-user link) at every
        # start/restart of THIS deploy, so re-run the permission unit last.
        audio_unit = os.path.join(root, "etc/systemd/system/nuxel-audio-perms.service")
        if os.path.exists(audio_unit):
            if systemctl("enable", "nuxel-audio-perms.service") != 0:
                print("WARN could not enable nuxel-audio-perms.service", file=sys.stderr)
            if systemctl("start", "nuxel-audio-perms.service") != 0:
                print("WARN nuxel-audio-perms.service did not start", file=sys.stderr)
            else:
                print("AUDIO_PERMS_OK")
        # Flatpak apps cannot reach the session Pulse server (their sandbox
        # remaps XDG_RUNTIME_DIR to /run/user/0); the relay is what makes the
        # microphone visible to Ferdium/WhatsApp/Signal.  Keep it enabled and
        # running across reboots and deploys.
        relay_unit = os.path.join(root, "etc/systemd/system/nuxel-flatpak-pulse-relay.service")
        if os.path.exists(relay_unit):
            systemctl("enable", "nuxel-flatpak-pulse-relay.service")
            if systemctl("restart", "nuxel-flatpak-pulse-relay.service") == 0:
                print("FLATPAK_PULSE_RELAY_OK")
            else:
                print("WARN nuxel-flatpak-pulse-relay.service did not start",
                      file=sys.stderr)
        # Deployments must leave the permission daemon running: it is enabled,
        # but an image that booted without it leaves it inactive, and both the
        # verification step below and Settings depend on it being live.
        if os.path.exists(os.path.join(root, "etc/systemd/system/nuxel-permd.service")):
            systemctl("reset-failed", "nuxel-permd")
            if systemctl("start", "nuxel-permd") != 0:
                print("WARN nuxel-permd.service did not start", file=sys.stderr)
            else:
                print("PERMD_OK")

        # The firewall must survive a reboot, not merely import.  v0.8.5 live
        # fix: the unit was installed but left disabled (and its configured
        # /usr/sbin/nft condition is false on this userland, where nft lives in
        # /usr/bin), so the device booted with no ruleset.  Enable it, start it
        # now and verify it is active; a failure is reported, never hidden.
        fw_unit = os.path.join(root, "etc/systemd/system/nuxel-firewall.service")
        if os.path.exists(fw_unit):
            systemctl("enable", "nuxel-firewall.service")
            systemctl("reset-failed", "nuxel-firewall.service")
            if systemctl("start", "nuxel-firewall.service") != 0:
                print("WARN nuxel-firewall.service did not start", file=sys.stderr)
            elif systemctl("is-active", "--quiet", "nuxel-firewall.service") != 0:
                print("WARN nuxel-firewall.service is not active", file=sys.stderr)
            else:
                print("FIREWALL_OK")

        # Hotspot self-heal: the Broadcom driver resets the shared phy during
        # late boot, which kills hostapd/dnsmasq started moments earlier.  The
        # watchdog timer must be enabled so every boot (and any later phy
        # reset) re-arms the AP from its persisted state.
        hs_timer = os.path.join(root, "etc/systemd/system/nuxel-hotspot-watchdog.timer")
        if os.path.exists(hs_timer):
            systemctl("daemon-reload")
            systemctl("enable", "nuxel-hotspot-watchdog.timer")
            systemctl("reset-failed", "nuxel-hotspot-watchdog.service")
            systemctl("reset-failed", "nuxel-hotspot-watchdog.timer")
            systemctl("start", "nuxel-hotspot-watchdog.timer")
            # An active timer sits in "waiting", so is-active must succeed.
            # The hotspot is owner-controlled: never force-enable its boot unit
            # here.  An ON was already persisted by nuxel-hotspot start; a
            # deploy of a disabled hotspot must not turn it on at next boot.
            if systemctl("is-active", "--quiet", "nuxel-hotspot-watchdog.timer") != 0:
                print("WARN nuxel-hotspot-watchdog.timer is not active", file=sys.stderr)
            elif systemctl("is-enabled", "--quiet", "nuxel-hotspot.service") != 0:
                print("WARN nuxel-hotspot.service is not enabled for boot", file=sys.stderr)
            elif not os.path.exists(os.path.join(root, "etc/nuxel/hotspot/enabled")):
                # Owner choice is OFF (no durable ON marker): leave it off.
                print("HOTSPOT_OFF_BY_OWNER")
            elif systemctl("is-active", "--quiet", "nuxel-hotspot.service") != 0:
                systemctl("reset-failed", "nuxel-hotspot.service")
                if systemctl("restart", "nuxel-hotspot.service") != 0:
                    print("WARN nuxel-hotspot.service did not restart",
                          file=sys.stderr)
                else:
                    print("HOTSPOT_REARMED")
            else:
                print("HOTSPOT_WATCHDOG_OK")

        # The firewall provider is imported by the bridge; prove the installed
        # layout resolves before declaring the deploy complete.
        sys.path.insert(0, "/usr/lib/nuxel/nuxel-firewall")
        try:
            import nuxel_firewall.provider  # noqa: F401
            print("FIREWALL_IMPORT_OK")
        except Exception as exc:  # pragma: no cover - on-device check
            print("FIREWALL_IMPORT_FAILED %s; rolling back" % exc, file=sys.stderr)
            rollback(root, backup_root, plan, changed)
            systemctl("daemon-reload")
            return 1

        (backup_root / "COMMITTED").parent.mkdir(parents=True, exist_ok=True)
        (backup_root / "COMMITTED").write_text(args.stamp + "\n")
        print("DEPLOY_COMPLETE stamp=%s targets=%d" % (args.stamp, len(changed)))
        return 0
    except SystemExit:
        if changed:
            rollback(root, backup_root, [], changed)
        raise
    except Exception as exc:
        print("DEPLOY_FAILED %s" % exc, file=sys.stderr)
        if changed:
            rollback(root, backup_root, [], changed)
        return 1
    finally:
        shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
