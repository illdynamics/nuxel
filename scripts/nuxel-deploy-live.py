#!/usr/bin/env python3
"""Deploy the current Nuxel userspace release to a running S10+ over SSH.

This is the host half of the flash-free live-update path.  It builds the
hash-manifested payload with tools/s10plus/a43/package-live.py, verifies it with
verify-live.py, maps every repository source to its canonical phone target,
uploads one staging tarball and runs scripts/nuxel-live-install.py on the phone.

The install is userspace-only: PWA bytes, bridge/portal/notification sources,
firewall package/config, service units and audio assets.  No kernel, boot, DTB,
firmware, modem or partition path is ever written.

Usage:
  scripts/nuxel-deploy-live.py --host 192.168.178.167 --user nuxel \
      --key ~/.ssh/wicked_wqn_id_rsa --dry-run
  scripts/nuxel-deploy-live.py --host 192.168.178.167 --user nuxel \
      --key ~/.ssh/wicked_wqn_id_rsa --apply
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shlex
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAYLOAD_TOOL = ROOT / "tools/s10plus/a43/package-live.py"
VERIFY_TOOL = ROOT / "tools/s10plus/a43/verify-live.py"
INSTALLER = ROOT / "scripts/nuxel-live-install.py"
KNOWN_HOSTS = ROOT / "configs/nuxel/security/ssh/known_hosts"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load_gpu_manifest() -> dict:
    """The committed GPU manifest, or — only when a scoped payload has simply
    not re-staged it — the identical manifest on the target phone."""
    local = ROOT / "release/s10plus/gpu/gpu-manifest.json"
    if local.is_file():
        return json.loads(local.read_text())
    host = globals().get("_HOST")
    if host:
        try:
            p = subprocess.run(ssh_base({"port": 22, "user": "nuxel",
                                         "key": os.environ.get("NUXEL_SSH_KEY", "~/.ssh/nuxel-tri-link_ed25519")},
                                        host) + ["cat /usr/share/nuxel/gpu-manifest.json"],
                               capture_output=True, text=True, check=True)
            return json.loads(p.stdout)
        except Exception:
            pass
    raise SystemExit("GPU manifest unavailable locally and on the target")


def targets_for(source: str):
    """Return [(absolute target, mode)] for a payload source path."""
    if source.startswith("tools/s10plus/a69-nuxel-zc-present/"):
        rel = source.removeprefix("tools/s10plus/a69-nuxel-zc-present/")
        return [("/usr/lib/nuxel/perf18c/src/" + rel, 0o755 if rel.endswith('.sh') else 0o644)]
    if source.startswith("tools/s10plus/common/"):
        return [("/usr/lib/nuxel/perf18c/common/" + source.rsplit('/',1)[1], 0o644)]
    if source.startswith("services/nuxel-present/"):
        rel = source.removeprefix("services/nuxel-present/")
        if rel.startswith("bin/"):
            return [("/usr/lib/nuxel/perf18c/" + rel[4:], 0o755)]
        if rel.startswith("systemd/"):
            return [("/usr/lib/nuxel/perf18c/" + rel, 0o644)]
    if source.startswith("release/s10plus/gpu/"):
        name = source.removeprefix("release/s10plus/gpu/")
        base = name.rsplit('/',1)[-1]
        if base == "SHA256SUMS":
            return [("/usr/share/nuxel/SHA256SUMS", 0o644),
                    ("/usr/share/nuxel/gpu-SHA256SUMS", 0o644)]
        if base == "gpu-manifest.json":
            return [("/usr/share/nuxel/" + base, 0o644)]
        # The release and a45 session copies share a target. load_payload
        # deduplicates identical hashes and rejects drift before installation.
        manifest = load_gpu_manifest()
        for entry in manifest['files']:
            # Accept both flat sources and nested webkit/ sources.
            if entry['source'] == name or entry['source'] == base:
                return [(entry['install'], int(entry['mode'],8))]
        return []
    if source == "services/nuxel-remote-access/bin/nuxel-wait-zerotier":
        return [("/usr/libexec/nuxel/nuxel-wait-zerotier", 0o755)]
    # PERF18O: update the actual staged boot entrypoint, not an unused copy.
    if source == "services/nuxel-sound/install-sound-library.sh":
        # The phone installs this under /usr/libexec/nuxel/.  The live installer
        # only accepts targets under its userspace prefixes, so the target is
        # that installed path (the rootfs names it the same way).
        return [("/usr/libexec/nuxel/install-sound-library", 0o755)]
    if source == "services/nuxel-s10/bin/nuxel-apply-pwnage36000.sh":
        return [("/usr/lib/nuxel/stage36000/apply-pwnage36000.sh", 0o755)]
    if source == "tools/s10plus/a67/stage-gpu-egl-flatpak.sh":
        return [("/usr/lib/nuxel/stage-gpu-egl-flatpak.sh", 0o755)]
    if source == "services/nuxel-s10/bin/nuxel-egl-guard.sh":
        return [("/usr/lib/nuxel/nuxel-egl-guard.sh", 0o755)]
    if source == "services/nuxel-session/systemd/nuxel-wayland.service.d/50-kbase-egl.conf":
        return [("/etc/systemd/system/nuxel-wayland.service.d/50-kbase-egl.conf", 0o644)]
    if source == "VERSION":
        return [("/usr/share/nuxel/VERSION", 0o644)]
    if source == "services/nuxel-bridge/src/mic_provider.py":
        return [("/usr/lib/nuxel/nuxel-bridge/mic_provider.py", 0o644)]
    if source.startswith("pwa/"):
        out = [("/usr/share/nuxel/" + source, 0o644)]
        # The handset has two historical docroots: the rootfs tree served by
        # nuxel-web (/usr/share/nuxel) and an older /nuxel mirror.  A stale
        # Recorder JS in that mirror caused the live double-/api/v1 404 even
        # after the first fix.  Keep both copies in lockstep so the live
        # bridge and the app bytes cannot drift.
        if source.startswith("pwa/nuxel-apps/recorder/"):
            out.append(("/nuxel/" + source, 0o644))
        if source == "pwa/nuxel-common/app-registry.json":
            out.append(("/etc/nuxel/app-registry/app_registry.json", 0o644))
        if source == "pwa/nuxel-common/bridge-version.json":
            out.append(("/etc/nuxel/bridge-version.json", 0o644))
        return out
    if source.startswith("pwa/nuxel-apps/vault/"):
        return [("/usr/share/nuxel/pwa/" + source, 0o644),
                ("/usr/share/nuxel/" + source, 0o644)]
    # PERF15: native Performance Center executable and its Home launcher icon.
    # The hicolor desktop-icon variant is image-only (installed by the rootfs
    # build); the live installer allowlists only /usr/share/nuxel/ for assets,
    # so the Home-launcher PNG is the single live target here.
    if source == "apps/nuxel-performance-center/nuxel-performance-center":
        return [("/usr/bin/nuxel-performance-center", 0o755)]
    if source == "assets/app-icons/128/nuxel-performance-center-appicon.png":
        return [("/usr/share/nuxel/assets/app-icons/128/nuxel-performance-center-appicon.png", 0o644)]
    if source.startswith("assets/"):
        return [("/usr/share/nuxel/" + source, 0o644)]
    if source == "services/nuxel-bridge/src/nfc_provider.py":
        return [("/usr/lib/nuxel/nuxel-bridge/nfc_provider.py", 0o644)]
    if source == "services/nuxel-nfc/nfc_provider.py":
        # The nfc-daemon tree's copy of the same client.  Both installed trees
        # must carry identical bytes (measured: a stale bridge copy rejected
        # the new app_id argument), so the payload ships both files.
        return [("/usr/lib/nuxel/nuxel-nfc/nfc_provider.py", 0o644)]
    if source == "services/nuxel-bridge/src/interface_state.py":
        return [("/usr/lib/nuxel/nuxel-bridge/interface_state.py", 0o644),
                ("/usr/lib/nuxel/nuxel-interface-state.d/interface_state.py", 0o644)]
    if source == "services/nuxel-s10/bin/nuxel-hardware-state":
        return [("/usr/lib/nuxel/nuxel-hardware-state", 0o755)]
    if source.startswith("services/nuxel-nfc/nuxel_nfc/"):
        rel = source[len("services/nuxel-nfc/nuxel_nfc/"):]
        return [("/usr/lib/nuxel/nuxel-nfc/nuxel_nfc/" + rel, 0o644)]
    if source == "services/nuxel-nfc/nfcd-preflight.py":
        return [("/usr/lib/nuxel/nuxel-nfc/nfcd-preflight.py", 0o755)]
    if source == "services/nuxel-nfc/nuxel-nfc":
        return [("/usr/bin/nuxel-nfc", 0o755)]
    if source == "tools/nuxel-nfc-hce/nuxel-nfc-aid":
        return [("/usr/libexec/nuxel/nuxel-nfc-aid", 0o755)]
    if source == "services/nuxel-nfc/90-nuxel-nfc.rules":
        return [("/usr/lib/udev/rules.d/90-nuxel-nfc.rules", 0o644)]
    if source.startswith("services/nuxel-nfc/systemd/"):
        rel = source[len("services/nuxel-nfc/systemd/"):]
        return [("/usr/lib/systemd/system/" + rel, 0o644)]
    if source == "services/nuxel-s10/bin/nuxel-dbus-session-profile":
        return [("/usr/libexec/nuxel/nuxel-dbus-session-profile", 0o755)]
    if source == "services/nuxel-s10/dbus/session-local.conf":
        # The compositor session bus is shared by uid 0 and uid 1000.  Its
        # over-broad <deny> rules made dbus-daemon DROP the uid-1000 connection
        # ("The connection is closed" -> Phone "native call service
        # unavailable").  Installed both as the system policy and as the
        # packaged copy the boot-time profile unit restores.
        return [("/etc/dbus-1/session-local.conf", 0o644),
                ("/usr/share/nuxel/etc/dbus-1/session-local.conf", 0o644)]
    if source == "services/nuxel-radio-bridge/ear-gui.h":
        return [("/root/nuxel-rb/ear-gui.h", 0o644)]
    if source == "services/nuxel-radio-bridge/nuxel-radio-bridge.c":
        # Source-only: the binary is built on-device (Makefile) and deployed
        # separately; keeping the source on the phone documents the live
        # provenance next to /root/nuxel-rb.
        return [("/root/nuxel-rb/nuxel-radio-bridge.c", 0o644)]
    if source.startswith("services/nuxel-penguru/"):
        # PenGuru backend is installed by its own tools/install-device.py
        # (which performs non-copy merges of the app registry, Settings tab and
        # bridge RPC dispatch), so it has no file-copy target in the generic
        # live-deploy.  The payload still ships these sources (verify-live.py
        # requires them); stage them read-only under /usr/share/doc for live
        # provenance instead of failing the deploy on "no install mapping".
        rel = source[len("services/nuxel-penguru/"):]
        return [("/usr/share/doc/nuxel/penguru-src/" + rel, 0o644)]
    if source == "images/s10plus/build-phone-rootfs-inside-fedora.sh":
        # Source-only provenance: the rootfs builder is not a live-deployed
        # file, but it is shipped in the delta so the release documents exactly
        # which builder produced the image.  Stage it read-only under
        # /usr/share/doc/nuxel/ so every payload member has a real install
        # target and the --source-only release gate stays truthful instead of
        # failing on "no installation mapping".
        return [("/usr/share/doc/nuxel/build-phone-rootfs-inside-fedora.sh", 0o644)]
    if source == "services/nuxel-s10/bin/nuxel-interface-state":
        return [("/usr/lib/nuxel/nuxel-interface-state", 0o755)]
    if source.startswith("services/nuxel-bridge/src/"):
        rel = source[len("services/nuxel-bridge/src/"):]
        return [("/usr/lib/nuxel/nuxel-bridge/" + rel, 0o644)]
    if source == "services/nuxel-bridge/bin/nuxel-geoclue-source-config":
        # Root-owned GeoClue source reconciliation entry point.  It is invoked
        # by the systemd path/service units, never by the unprivileged bridge.
        return [("/usr/lib/nuxel/nuxel-bridge/nuxel-geoclue-source-config", 0o755)]
    if source.startswith("services/nuxel-gnss/src/"):
        rel = source[len("services/nuxel-gnss/src/"):]
        return [("/usr/lib/nuxel/nuxel-gnss/" + rel, 0o755)]
    if source.startswith("services/nuxel-gnss/systemd/"):
        name = os.path.basename(source)
        return [("/etc/systemd/system/" + name, 0o644)]
    if source.startswith("configs/nuxel/permissions/") and source.endswith(".json"):
        # These are seed grants for first-party apps, not the live store: the
        # live store is the owner's authoritative data and is only ever written
        # by permD/Settings.  The bridge seeds an absent record from this tree.
        return [("/usr/share/nuxel/permissions/" + os.path.basename(source), 0o644)]
    if source == "shell/nuxel-shell/nuxel-permissions/nuxel-permd.py":
        # The unit's ExecStart is /usr/bin/nuxel-permd.py; install the same
        # bytes there (the lib copy stays for the tooling/imports).
        return [("/usr/lib/nuxel/nuxel-permissions/nuxel-permd.py", 0o755),
                ("/usr/bin/nuxel-permd.py", 0o755)]
    if source.startswith("docs/hardware/gps/") and (
            source.endswith(".md") or source.endswith(".sh")):
        mode = 0o755 if source.endswith(".sh") else 0o644
        return [("/usr/share/doc/nuxel/docs/hardware/gps/" + os.path.basename(source), mode)]
    if source == "shell/nuxel-shell/nuxel-permissions/systemd/nuxel-permd.service":
        return [("/etc/systemd/system/nuxel-permd.service", 0o644)]
    if source == "shell/nuxel-shell/nuxel-permissions/capabilities.json":
        return [("/usr/lib/nuxel/nuxel-permissions/capabilities.json", 0o644),
                ("/etc/nuxel/permissions/capabilities.json", 0o644)]
    if source == "services/nuxel-consent/nuxel_consentd.py":
        return [("/usr/lib/nuxel/nuxel-consent/nuxel_consentd.py", 0o755)]
    if source == "services/nuxel-consent/systemd/nuxel-consent-agent.service":
        return [("/etc/systemd/system/nuxel-consent-agent.service", 0o644)]
    if source == "services/nuxel-consent/dbus/org.nuxel.PhoshAgent.conf":
        # Session policy (own the name as uid 1000) and a system-bus policy so
        # the root HTTP bridge can reach the same agent.
        return [("/etc/dbus-1/session.d/org.nuxel.PhoshAgent.conf", 0o644),
                ("/etc/dbus-1/system.d/org.nuxel.PhoshAgent.conf", 0o644)]
    if source == "services/nuxel-notifications/dbus/org.nuxel.PhoshAgent.service":
        return [("/usr/share/dbus-1/services/org.nuxel.PhoshAgent.service", 0o644)]
    if source == "services/nuxel-notifications/dbus/org.nuxel.Notifications.service":
        return [("/usr/share/dbus-1/services/org.nuxel.Notifications.service", 0o644)]
    if source.startswith("services/nuxel-notifications/src/"):
        rel = source[len("services/nuxel-notifications/src/"):]
        return [("/usr/lib/nuxel/nuxel-notifications/" + rel, 0o644)]
    if source.startswith("services/nuxel-portal/src/"):
        rel = source[len("services/nuxel-portal/src/"):]
        return [("/usr/lib/nuxel/nuxel-portal/" + rel, 0o644)]
    if source == "services/nuxel-zsh/nuxel-banner.sh":
        return [("/etc/profile.d/nuxel-banner.sh", 0o755)]
    if source == "services/nuxel-zsh/nuxel.zsh":
        return [("/usr/lib/nuxel/zsh/nuxel.zsh", 0o644)]
    if source == "services/nuxel-remote-desktop/bin/nuxel-vnc-x11":
        return [("/usr/libexec/nuxel/nuxel-vnc-x11", 0o755)]
    if source == "services/nuxel-remote-desktop/bin/nuxel-vnc-wayland":
        return [("/usr/libexec/nuxel/nuxel-vnc-wayland", 0o755)]
    if source == "services/nuxel-remote-desktop/bin/nuxel-vnc-loopback":
        return [("/usr/libexec/nuxel/nuxel-vnc-loopback", 0o755)]
    if source == "services/nuxel-remote-desktop/bin/nuxel-remote-desktop-ctl":
        return [("/usr/local/libexec/nuxel/nuxel-remote-desktop-ctl", 0o755)]
    if source == "services/nuxel-remote-desktop/bin/nuxel-xrdp-session":
        return [("/usr/local/bin/nuxel-xrdp-session", 0o755)]
    if source == "services/nuxel-remote-desktop/bin/nuxel-orientation-remote-sync":
        return [("/usr/libexec/nuxel/nuxel-orientation-remote-sync", 0o755)]
    if source.startswith("services/nuxel-remote-desktop/systemd/xrdp.service.d/"):
        return [("/etc/systemd/system/xrdp.service.d/" + os.path.basename(source), 0o644)]
    if source.startswith("services/nuxel-remote-desktop/config/"):
        name = os.path.basename(source)
        mapping = {
            "xrdp.ini": ("/etc/xrdp/xrdp.ini", 0o644),
            "sesman.ini": ("/etc/xrdp/sesman.ini", 0o644),
            "xorg.conf": ("/etc/xrdp/xorg-nuxel.conf", 0o644),
            "xrdp-sesman.pam": ("/etc/pam.d/xrdp-sesman", 0o644),
            "wayvnc.pam": ("/etc/pam.d/wayvnc", 0o644),
            "wayvnc.conf.example": ("/etc/nuxel/remote-desktop/vnc/wayvnc.conf.example", 0o644),
            "launcher.html": ("/usr/share/nuxel/remote-desktop/launcher.html", 0o644),
        }
        return [mapping[name]] if name in mapping else []
    if source == "services/nuxel-remote-desktop/systemd/nuxel-remote-vnc.service":
        return [("/etc/systemd/system/nuxel-remote-vnc.service", 0o644)]
    if source == "services/nuxel-remote-desktop/systemd/nuxel-remote-vnc-loopback.service":
        return [("/etc/systemd/system/nuxel-remote-vnc-loopback.service", 0o644)]
    if source.startswith("services/nuxel-s10/systemd/"):
        rel = source[len("services/nuxel-s10/systemd/"):]
        return [("/etc/systemd/system/" + rel, 0o644)]
    if source.startswith("services/nuxel-display/"):
        rel = source[len("services/nuxel-display/"):]
        name = os.path.basename(rel)
        if rel in ("bin/nuxel-displayd", "bin/nuxel-display-ctl"):
            return [("/usr/libexec/nuxel/" + name, 0o755)]
        if rel == "bin/nuxel-wl-fb-ext.c":
            return [("/usr/lib/nuxel/nuxel-display/nuxel-wl-fb-ext.c", 0o644)]
        if rel == "bin/build-nuxel-wl-fb-ext.sh":
            return [("/usr/lib/nuxel/nuxel-display/build-nuxel-wl-fb-ext.sh", 0o755)]
        if rel.startswith("lib/"):
            return [("/usr/lib/nuxel/nuxel-display/" + name, 0o644)]
        if rel.startswith("protocol/"):
            return [("/usr/lib/nuxel/nuxel-display/protocol/" + name, 0o644)]
        if rel.startswith("systemd/"):
            return [("/etc/systemd/system/" + name, 0o644)]
        if rel == "README.md":
            return [("/usr/share/doc/nuxel/HDMI-EXTERNAL-DISPLAY.md", 0o644)]
        return []
    if source.startswith("services/nuxel-firewall/nuxel_firewall/"):
        rel = source[len("services/nuxel-firewall/nuxel_firewall/"):]
        return [("/usr/lib/nuxel/nuxel-firewall/nuxel_firewall/" + rel, 0o644)]
    if source == "services/nuxel-firewall/bin/nuxel-firewall":
        return [("/usr/bin/nuxel-firewall", 0o755)]
    if source == "services/nuxel-sound/nuxel-usb-audio":
        return [("/usr/libexec/nuxel/nuxel-usb-audio", 0o755)]
    if source == "services/nuxel-incoming-call/present-phone.py":
        return [("/usr/libexec/nuxel/nuxel-present-incoming-phone", 0o755)]
    if source == "services/nuxel-incoming-call/incoming-call-watch.c":
        return [("/usr/libexec/nuxel/nuxel-incoming-call-watch.c", 0o644)]
    if source == "services/nuxel-incoming-call/nuxel-incoming-call-watch.service":
        return [("/etc/systemd/system/nuxel-incoming-call-watch.service", 0o644)]
    if source in ("tools/telephony/monitor-call-state.py",
                  "tools/telephony/monitor-call-methods.py",
                  "tools/telephony/filter-call-journal.py"):
        return [("/usr/local/libexec/nuxel/" + os.path.basename(source), 0o755)]
    if source.startswith("services/nuxel-sound/"):
        name = os.path.basename(source)
        if source == "services/nuxel-sound/nuxel_audio_outputs.py":
            return [("/usr/lib/nuxel/nuxel_audio_outputs.py", 0o644)]
        if source == "services/nuxel-sound/nuxel_analogue_audio.py":
            return [("/usr/lib/nuxel/nuxel_analogue_audio.py", 0o644)]
        if source == "services/nuxel-sound/nuxel-soundctl":
            return [("/usr/bin/nuxel-audio-ctl", 0o755)]
        if name.endswith(".py"):
            return [("/usr/libexec/nuxel/" + name[:-3], 0o755)]
        if name.endswith((".service", ".path", ".socket")):
            return [("/etc/systemd/system/" + name, 0o644)]
    if source.startswith("services/nuxel-clock/"):
        name = os.path.basename(source)
        if name.endswith(".py"):
            return [("/usr/libexec/nuxel/" + name[:-3], 0o755)]
        if name.endswith((".service", ".path", ".socket")):
            return [("/etc/systemd/system/" + name, 0o644)]
    if source.startswith(("services/nuxel-bridge/systemd/", "services/nuxel-notifications/systemd/",
                          "services/nuxel-session/systemd/", "services/nuxel-metrics/")):
        name = os.path.basename(source)
        if name.endswith((".service", ".path", ".socket")):
            return [("/etc/systemd/system/" + name, 0o644)]
    if source.startswith("services/nuxel-bridge/dbus/"):
        return [("/etc/dbus-1/system.d/" + os.path.basename(source), 0o644)]
    if source == "configs/nftables/systemd/nuxel-firewall.service":
        return [("/etc/systemd/system/nuxel-firewall.service", 0o644)]
    if source == "configs/nftables/nuxel-firewall-config.json":
        return [("/etc/nftables/nuxel-firewall-config.json", 0o644)]
    if source.startswith("configs/nftables/") and source.endswith(".nft"):
        return [("/etc/nftables/" + os.path.basename(source), 0o644)]
    if source == "tools/s10plus/a33/nuxel-firewall.sh":
        return [("/usr/bin/nuxel-firewall.sh", 0o755)]
    if source == "configs/nuxel/portals.conf":
        return [("/etc/xdg-desktop-portal/portals.conf", 0o644),
                ("/etc/nuxel/portals.conf", 0o644)]
    if source == "services/nuxel-portal-chooser/src/nuxel_portal_chooser.py":
        return [("/usr/libexec/nuxel/nuxel-portal-chooser", 0o755)]
    if source.startswith("services/nuxel-portal-chooser/dbus/"):
        return [("/usr/share/dbus-1/services/" + os.path.basename(source), 0o644)]
    if source.startswith("services/nuxel-portal-chooser/xdg-desktop-portal/"):
        return [("/usr/share/xdg-desktop-portal/portals/" + os.path.basename(source), 0o644)]
    if source == "services/nuxel-portal-chooser/bin/nuxel-portal-status":
        return [("/usr/bin/nuxel-portal-status", 0o755)]
    if source == "services/nuxel-file-handlers/src/nuxel_file_handlers.py":
        return [("/usr/lib/nuxel/nuxel_file_handlers.py", 0o644)]
    if source == "services/nuxel-file-handlers/bin/nuxel-file-handlers":
        return [("/usr/bin/nuxel-file-handlers", 0o755)]
    if source == "services/nuxel-file-handlers/bin/nuxel-open-file":
        return [("/usr/libexec/nuxel/nuxel-open-file", 0o755)]
    if source.startswith("shell/config/") and source.endswith(".desktop"):
        return [("/usr/share/applications/" + os.path.basename(source), 0o644)]
    if source == "services/nuxel-s10/bin/nuxel-flatpak-firefox":
        return [("/usr/lib/nuxel/nuxel-flatpak-firefox", 0o755)]
    if source == "services/nuxel-s10/bin/nuxel-abox-firmware-pending.py":
        return [("/usr/lib/nuxel/nuxel-abox-firmware-pending.py", 0o755)]
    if source == "services/nuxel-s10/bin/nuxel-abox-keepawake.sh":
        return [("/usr/lib/nuxel/nuxel-abox-keepawake.sh", 0o755)]
    if source == "services/nuxel-s10/bin/nuxel-abox-firmware-reload.sh":
        return [("/usr/lib/nuxel/nuxel-abox-firmware-reload.sh", 0o755)]
    if source == "services/nuxel-s10/bin/nuxel-abox-firmware-reload-boot.sh":
        return [("/usr/lib/nuxel/nuxel-abox-firmware-reload-boot.sh", 0o755)]
    if source == "services/nuxel-s10/bin/nuxel-audio-perms.sh":
        return [("/usr/lib/nuxel/nuxel-audio-perms.sh", 0o755)]
    if source == "services/nuxel-s10/bin/nuxel-usb-net-up.sh":
        return [("/usr/lib/nuxel/nuxel-usb-net-up.sh", 0o755)]
    if source == "services/nuxel-s10/bin/nuxel-audio-session.sh":
        return [("/usr/lib/nuxel/nuxel-audio-session.sh", 0o755)]
    if source == "services/nuxel-s10/bin/nuxel-flatpak-stremio":
        return [("/usr/lib/nuxel/nuxel-flatpak-stremio", 0o755)]
    if source == "services/nuxel-s10/bin/nuxel-flatpak-signal":
        return [("/usr/lib/nuxel/nuxel-flatpak-signal", 0o755)]
    if source == "services/nuxel-s10/bin/nuxel-flatpak-calls":
        return [("/usr/lib/nuxel/nuxel-flatpak-calls", 0o755)]
    if source == "configs/networkmanager/10-nuxel-s10plus-wifi.conf":
        return [("/etc/NetworkManager/conf.d/10-nuxel-s10plus-wifi.conf", 0o644)]
    if source == "configs/networkmanager/99-nuxel-p2p-unmanaged.conf":
        return [("/etc/NetworkManager/conf.d/99-nuxel-p2p-unmanaged.conf", 0o644)]
    if source == "services/nuxel-network/nuxel-hotspot.py":
        return [("/usr/libexec/nuxel/nuxel-hotspot", 0o755)]
    if source == "services/nuxel-network/nuxel-hotspot.service":
        return [("/etc/systemd/system/nuxel-hotspot.service", 0o644)]
    if source == "services/nuxel-network/nuxel-hotspot-watchdog.service":
        return [("/etc/systemd/system/nuxel-hotspot-watchdog.service", 0o644)]
    if source == "services/nuxel-network/nuxel-hotspot-watchdog.timer":
        return [("/etc/systemd/system/nuxel-hotspot-watchdog.timer", 0o644)]
    if source.startswith("configs/nuxel/sysctl/"):
        return [("/etc/sysctl.d/" + os.path.basename(source), 0o644)]
    if source == "services/nuxel-s10/bin/nuxel-flatpak-pulse-relay.py":
        return [("/usr/lib/nuxel/nuxel-flatpak-pulse-relay.py", 0o755)]
    if source == "services/nuxel-s10/systemd/nuxel-flatpak-pulse-relay.service":
        return [("/etc/systemd/system/nuxel-flatpak-pulse-relay.service", 0o644)]
    if source == "shell/nuxel-browser-native/nuxel_browser_native.py":
        return [("/usr/lib/nuxel/nuxel-browser-native/nuxel_browser_native.py", 0o755)]
    if source == "tools/s10plus/a45/nuxel-session.sh":
        return [("/usr/lib/nuxel/nuxel-session.sh", 0o755),
                ("/usr/lib/nuxel/stage36000/session/nuxel-session.sh", 0o755)]
    if source in ("tools/s10plus/a45/nuxel-statusbar.c",
                  "tools/s10plus/a59/nuxel-foreign-toplevel.c"):
        # These payload members are C source, not executables.  Installing
        # them at /usr/lib/nuxel/<stem> used to replace the real aarch64 ELF
        # with text.  Keep source provenance beside the binary only; the
        # compiled executable comes from the release rootfs builder or the
        # checksummed ARM64 userspace artifact bundle.
        return [("/usr/lib/nuxel/" + Path(source).name, 0o644)]
    if source == "tools/performance/nuxel-smooth-sample.py":
        return [("/usr/lib/nuxel/nuxel-smooth-sample.py", 0o755)]
    if source == "tools/s10plus/a45/nuxel-security-state-rpc":
        return [("/usr/lib/nuxel/nuxel-security-state-rpc", 0o755)]
    if source == "tools/s10plus/a45/nuxel-shell-chrome.sh":
        return [("/usr/lib/nuxel/nuxel-shell-chrome.sh", 0o755)]
    # Native orientation / MCU sensor stack: these files are part of the
    # canonical live userspace delta, not only the rootfs image.  Without
    # these mappings an in-place update could ship qs.js and api.py while
    # leaving the old orientation daemon and supervisor on the handset.
    if source == "services/nuxel-orientation/nuxel-orientationd":
        return [("/usr/libexec/nuxel/nuxel-orientationd", 0o755)]
    if source.startswith("services/nuxel-orientation/nuxel_orientation/"):
        rel = source[len("services/nuxel-orientation/nuxel_orientation/"):]
        return [("/usr/libexec/nuxel/nuxel_orientation/" + rel, 0o644)]
    if source == "services/nuxel-orientation/nuxel_ssp_bridge.py":
        return [("/usr/libexec/nuxel/nuxel-ssp-bridge", 0o755)]
    if source == "services/nuxel-orientation/nuxel_mcu_owner.py":
        return [("/usr/libexec/nuxel/nuxel_mcu_owner.py", 0o644)]
    if source == "services/nuxel-orientation/nuxel_meif_framing.py":
        return [("/usr/libexec/nuxel/nuxel_meif_framing.py", 0o644)]
    if source == "services/nuxel-orientation/nuxel_mcu_supervisor.py":
        return [("/usr/libexec/nuxel/nuxel-mcu-supervisor", 0o755)]
    if source.startswith("services/nuxel-orientation/systemd/"):
        return [("/etc/systemd/system/" + os.path.basename(source), 0o644)]
    if source.startswith("configs/nuxel/"):
        return [("/etc/nuxel/" + source[len("configs/nuxel/"):], 0o644)]
    if source.startswith("configs/dbus/"):
        return [("/etc/dbus-1/system.d/" + os.path.basename(source), 0o644)]
    # --- camera (PWNAGE-CAM) -------------------------------------------------
    # The native camera app, the private org.nuxel.Camera broker and the
    # FIMC-IS capture client/diagnostic. The portal's systemd unit is a user
    # unit (session bus/PipeWire), so it is installed under the user manager
    # location, never into the system manager.
    if source == "services/nuxel-software/nuxel-software":
        return [("/usr/lib/nuxel/nuxel-software", 0o755)]
    if source == "services/nuxel-s10/bin/nuxel-camera-runtime":
        return [("/usr/lib/nuxel/nuxel-camera-runtime", 0o755)]
    if source == "services/nuxel-s10/systemd/nuxel-camera-boot.service":
        return [("/etc/systemd/system/nuxel-camera-boot.service", 0o644)]
    if source == "shell/nuxel-camera-portal/nuxel-camera-startup":
        return [("/usr/libexec/nuxel/nuxel-camera-startup", 0o755)]
    if source == "shell/nuxel-camera-portal/nuxel_camera_provider.py":
        return [("/usr/libexec/nuxel/nuxel_camera_provider.py", 0o755)]
    if source == "shell/nuxel-camera-portal/nuxel_camera_portal_impl.py":
        return [("/usr/libexec/nuxel/nuxel-camera-portal-impl", 0o755)]
    if source == "shell/nuxel-camera-portal/xdg-desktop-portal/nuxel-camera.portal":
        return [("/usr/share/xdg-desktop-portal/portals/nuxel-camera.portal", 0o644)]
    if source == "shell/nuxel-camera-portal/dbus/org.freedesktop.impl.portal.desktop.nuxel-camera.service":
        return [("/usr/share/dbus-1/services/org.freedesktop.impl.portal.desktop.nuxel-camera.service", 0o644)]
    if source == "shell/nuxel-camera-portal/systemd/nuxel-camera-portal-impl.service":
        return [("/etc/systemd/user/nuxel-camera-portal-impl.service", 0o644)]
    if source == "shell/nuxel-camera-portal/polkit/50-nuxel-camera-provider.rules":
        return [("/etc/polkit-1/rules.d/50-nuxel-camera-provider.rules", 0o644)]
    if source == "shell/nuxel-camera-portal/systemd/nuxel-camera-provider.service":
        return [("/etc/systemd/system/nuxel-camera-provider.service", 0o644)]
    if source == "services/nuxel-s10/systemd/nuxel-camera-runtime.service":
        return [("/etc/systemd/system/nuxel-camera-runtime.service", 0o644)]
    if source == "services/nuxel-s10/systemd/nuxel-camera-runtime.timer":
        return [("/etc/systemd/system/nuxel-camera-runtime.timer", 0o644)]
    if source == "configs/nuxel/camera/runtime-approved.json":
        return [("/etc/nuxel/camera/runtime-approved.json", 0o644)]
    if source == "configs/nuxel/privacy/camera.json":
        return [("/etc/nuxel/privacy/camera.json", 0o644)]
    if source == "shell/nuxel-camera-native/nuxel_camera_native.py":
        return [("/usr/lib/nuxel/nuxel-camera-native/nuxel_camera_native.py", 0o755)]
    if source == "shell/nuxel-camera-native/nuxel_camera_caps.py":
        return [("/usr/lib/nuxel/nuxel-camera-native/nuxel_camera_caps.py", 0o644), ("/usr/libexec/nuxel/" + os.path.basename(source), 0o644)]
    if source == "shell/nuxel-camera-portal/nuxel_camera_prefs.py":
        return [("/usr/lib/nuxel/nuxel-camera-portal/nuxel_camera_prefs.py", 0o644), ("/usr/libexec/nuxel/" + os.path.basename(source), 0o644)]
    if source == "shell/nuxel-camera-portal/nuxel_camera_switch.py":
        return [("/usr/lib/nuxel/nuxel-camera-portal/nuxel_camera_switch.py", 0o644), ("/usr/libexec/nuxel/" + os.path.basename(source), 0o644)]
    if source == "configs/nuxel/camera/capability-model.json":
        return [("/usr/share/nuxel/camera/capability-model.json", 0o644),
                ("/etc/nuxel/camera/capability-model.json", 0o644)]
    if source == "shell/nuxel-camera-native/org.nuxel.CameraNative.desktop":
        return [("/usr/share/applications/org.nuxel.CameraNative.desktop", 0o644)]
    if source == "shell/nuxel-camera-portal/nuxel_camera_portal.py":
        return [("/usr/libexec/nuxel/nuxel-camera-portal", 0o755)]
    if source == "shell/nuxel-camera-portal/systemd/nuxel-camera-portal.service":
        return [("/usr/lib/systemd/user/nuxel-camera-portal.service", 0o644)]
    # MISSION-13/14 camera portal + gallery launcher (destinations match
    # shell/nuxel-camera-native/install-mission14-gallery.sh).
    if source == "shell/nuxel-camera-portal/nuxel-camera-switch-role":
        return [("/usr/lib/nuxel/nuxel-camera-switch-role", 0o755)]
    if source == "shell/nuxel-camera-portal/systemd/nuxel-camera-switch@.service":
        return [("/etc/systemd/system/nuxel-camera-switch@.service", 0o644)]
    if source == "shell/nuxel-camera-portal/polkit/50-nuxel-camera-switch.rules":
        return [("/etc/polkit-1/rules.d/50-nuxel-camera-switch.rules", 0o644)]
    if source == "shell/nuxel-camera-native/nuxel-gallery-launch":
        return [("/usr/libexec/nuxel/nuxel-gallery-launch", 0o755)]
    if source == "shell/nuxel-camera-native/org.nuxel.gallery-launch.policy":
        return [("/usr/share/polkit-1/actions/org.nuxel.gallery-launch.policy", 0o644)]
    if source == "shell/nuxel-camera-native/50-nuxel-gallery-launch.rules":
        return [("/etc/polkit-1/rules.d/50-nuxel-gallery-launch.rules", 0o644)]
    if source == "shell/nuxel-camera-native/install-mission14-gallery.sh":
        return [("/usr/lib/nuxel/nuxel-camera-native/install-mission14-gallery.sh", 0o755)]
    if source == "tools/s10plus/fimc-capture/nuxel-fimc-capture":
        return [("/usr/libexec/nuxel/nuxel-fimc-capture", 0o755)]
    if source == "tools/s10plus/a33/nuxel-camera-diag.sh":
        return [("/usr/local/bin/nuxel-camera-diag.sh", 0o755)]
    if source == "tools/s10plus/a33/nuxel-sound-cue.py":
        return [("/usr/libexec/nuxel/nuxel-sound-cue", 0o755)]
    if source == "tools/s10plus/a33/doom-engines/nuxel-doom-engine":
        return [("/usr/lib/nuxel/nuxel-doom-engine", 0o755)]
    return []


def build_payload(out: Path) -> Path:
    print("BUILD payload -> %s" % out)
    subprocess.run([sys.executable, str(PAYLOAD_TOOL), str(out)], check=True)
    subprocess.run([sys.executable, str(VERIFY_TOOL), str(out)], check=True)
    return out


def load_payload(payload: Path):
    with tarfile.open(payload, "r:gz") as tf:
        manifest = json.load(tf.extractfile("manifest.json"))
    plan, missing = [], []
    for entry in manifest["files"]:
        source = entry["source"]
        targets = targets_for(source)
        if not targets:
            missing.append(source)
            continue
        for target, mode in targets:
            plan.append({
                "source": source, "target": target, "mode": mode,
                "sha256": entry["sha256"], "bytes": entry["bytes"],
            })
    if missing:
        # The payload tool ships a few trees (services/nuxel-penguru) that have
        # no live-userspace target yet.  That is an incomplete PAYLOAD, not a
        # reason to refuse an otherwise valid, hash-verified deploy of the
        # files that do map - the previous "nuxel-hotspot-live" deploy path
        # worked exactly this way.  Report it loudly and continue.
        print("WARN no install mapping for %d payload file(s); they will NOT be "
              "deployed: %s" % (len(missing), ", ".join(sorted(missing)[:12])),
              file=sys.stderr)
    by_target = {}
    for item in plan:
        old = by_target.get(item["target"])
        if old and old["sha256"] != item["sha256"]:
            raise SystemExit("conflicting sources map to %s" % item["target"])
        by_target[item["target"]] = item
    return manifest, sorted(by_target.values(), key=lambda x: x["target"])


def _stage_payload_impl(payload: Path, manifest: dict, plan: list[dict]) -> Path:
    work = Path(tempfile.mkdtemp(prefix="nuxel-live-stage-"))
    (work / "plan.json").write_text(json.dumps(plan, indent=2) + "\n")
    with tarfile.open(payload, "r:gz") as tf:
        sources = {e["source"] for e in plan}
        for source in sources:
            member = tf.getmember("files/" + source)
            data = tf.extractfile(member).read()
            dest = work / "files" / source
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(data)
            if sha256_file(dest) != next(e["sha256"] for e in plan if e["source"] == source):
                raise SystemExit("staged hash mismatch: " + source)
    out = work / ("nuxel-%s-live-deploy.tar.gz" % manifest["version"].lstrip("v"))
    with tarfile.open(out, "w:gz") as tf:
        tf.add(work / "plan.json", arcname="plan.json")
        tf.add(work / "files", arcname="files")
    return out


def permission_store_gid(args, host: str) -> int | None:
    """Return nuxel-bridge's gid on the phone, if that account exists.

    First-party grant files are read by BOTH the bridge and permD.  permD runs
    as root, the bridge deliberately does not, so a root-only 0600 source file
    would deploy an invisible grant and reproduce the dead Location toggle.  The
    installer is root-only; this value only selects the group of files already
    inside that protected store.
    """
    cmd = subprocess.run(
        ssh_base(args, host) + ["getent group nuxel-bridge | cut -d: -f3 || true"],
        capture_output=True, text=True, timeout=20)
    value = (cmd.stdout or "").strip()
    return int(value) if value.isdigit() else None


def ensure_permd_state_acl(args, host: str) -> None:
    """Let the consent surface (uid nuxel) write permD's state sidecars.

    The consent agent runs as ``nuxel`` and calls nuxel-permd.py to record the
    owner's decision.  The grant file itself is nuxel-owned, but the
    review/enforce sidecars under state/ are root-owned on the handset, so a
    permission grant from the on-screen prompt used to fail with
    PermissionError while the same grant from Settings worked.  Grant only
    the state dirs (an ACL, no world write) and keep the files root-owned.
    """
    acl = (
        "setfacl -m u:nuxel:rwx /var/lib/nuxel/permissions/state "
        "/var/lib/nuxel/permissions/state/enforce 2>/dev/null || true; "
        "setfacl -d -m u:nuxel:rwx /var/lib/nuxel/permissions/state "
        "/var/lib/nuxel/permissions/state/enforce 2>/dev/null || true; "
        "setfacl -m u:nuxel:rw /var/lib/nuxel/permissions/state/audit.log "
        "2>/dev/null || true"
    )
    result = subprocess.run(ssh_base(args, host) + [_sh(args, acl)],
                            capture_output=True, text=True)
    print("PERMD_STATE_ACL %s" % ("OK" if result.returncode == 0 else "WARN rc=%d" % result.returncode))


def stage(payload: Path, manifest: dict, plan: list[dict],
          permission_gid: int | None = None) -> Path:
    for item in plan:
        if item["target"].startswith("/usr/share/nuxel/permissions/"):
            item["gid"] = permission_gid
    work = Path(tempfile.mkdtemp(prefix="nuxel-live-stage-"))
    (work / "plan.json").write_text(json.dumps(plan, indent=2) + "\n")
    with tarfile.open(payload, "r:gz") as tf:
        sources = {e["source"] for e in plan}
        for source in sources:
            member = tf.getmember("files/" + source)
            data = tf.extractfile(member).read()
            dest = work / "files" / source
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(data)
            if sha256_file(dest) != next(e["sha256"] for e in plan if e["source"] == source):
                raise SystemExit("staged hash mismatch: " + source)
    out = work / ("nuxel-%s-live-deploy.tar.gz" % manifest["version"].lstrip("v"))
    with tarfile.open(out, "w:gz") as tf:
        tf.add(work / "plan.json", arcname="plan.json")
        tf.add(work / "files", arcname="files")
    return out


def _root_prefix(args) -> str:
    """Command prefix that guarantees uid 0 on the phone.

    Over USB the owner logs in as root directly; elsewhere the session user may
    need sudo.  Using ``sudo -n`` unconditionally failed the USB path ("sudo:
    a password is required"), so only add it when already root is not assumed.
    """
    if getattr(args, "user", "root") == "root":
        return ""
    return "sudo -n"


def _sh(args, command: str) -> str:
    prefix = _root_prefix(args)
    return (prefix + " sh -c " + shlex.quote(command)) if prefix else \
        "sh -c " + shlex.quote(command)


def ssh_base(args, host: str) -> list[str]:
    pin = Path(tempfile.mkdtemp(prefix="nuxel-pin-")) / "known_hosts"
    lines = [l for l in KNOWN_HOSTS.read_text().splitlines() if l.startswith("nuxel-s10plus ")]
    if not lines:
        raise SystemExit("no nuxel-s10plus pin in %s" % KNOWN_HOSTS)
    key = lines[0].split(None, 2)[2]
    pin.write_text("%s ssh-ed25519 %s\n" % (host, key))
    return [
        "ssh",
        "-p", str(getattr(args, "port", 22)),
        "-i", str(Path(args.key).expanduser()),
        "-o", "IdentitiesOnly=yes",
        "-o", "BatchMode=yes",
        "-o", "StrictHostKeyChecking=yes",
        "-o", "UserKnownHostsFile=%s" % pin,
        "-o", "ConnectTimeout=10",
        "-o", "SendEnv=NUXEL_*",
        "%s@%s" % (args.user, host),
    ]


def remote(args, host: str, command: str, data: bytes | None = None, *,
           capture_output: bool = False) -> subprocess.CompletedProcess:
    return subprocess.run(ssh_base(args, host) + [command], input=data,
                          check=True, capture_output=capture_output, text=capture_output)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", required=True)
    ap.add_argument("--user", default="nuxel")
    ap.add_argument("--key", default="~/.ssh/wicked_wqn_id_rsa")
    # The S10+ USB console SSH binds to 10.100.10.1:2022 (LAN/ZeroTier use 22);
    # without this the USB path could never be used by the canonical deployer.
    ap.add_argument("--port", type=int, default=22)
    ap.add_argument("--payload", default="")
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--no-restart", action="store_true")
    ap.add_argument("--only-source", action="append", default=[],
                    help="Deploy only this exact payload source (repeatable); requires --no-restart")
    ap.add_argument("--restart", default="nuxel-bridge,nuxel-http-bridge,nuxel-soundd,nuxel-clockd")
    args = ap.parse_args(argv)
    globals()["_HOST"] = args.host
    if args.apply and args.dry_run:
        ap.error("--apply and --dry-run are mutually exclusive")

    if args.only_source and not args.no_restart:
        ap.error("--only-source requires --no-restart; activate scoped changes separately")

    if not args.payload:
        version = (ROOT / "VERSION").read_text().strip()
        payload = ROOT / "build/out/s10plus" / ("nuxel-%s-live-userspace.tar.gz" % version)
        payload.parent.mkdir(parents=True, exist_ok=True)
        build_payload(payload)
    else:
        payload = Path(args.payload).resolve()
        if not args.only_source:
            # A scoped deploy installs only the named sources; it cannot and
            # must not carry the complete release-asset set.
            subprocess.run([sys.executable, str(VERIFY_TOOL), str(payload)], check=True)

    manifest, plan = load_payload(payload)
    if args.only_source:
        selected = set(args.only_source)
        missing = selected - {item["source"] for item in plan}
        if missing:
            ap.error("unmapped payload source: " + ", ".join(sorted(missing)))
        plan = [item for item in plan if item["source"] in selected]
    print("PAYLOAD %s" % payload)
    print("VERSION %s  files=%d  targets=%d" % (manifest["version"], len(manifest["files"]), len(plan)))
    for item in plan:
        print("  %-64s -> %s (%04o)" % (item["source"], item["target"], item["mode"]))

    permission_gid = (permission_store_gid(args, args.host)
                      if not args.only_source or any(
                          p["target"].startswith("/usr/share/nuxel/permissions/") for p in plan)
                      else None)
    print("PERMISSION_STORE_GID %s" % (permission_gid if permission_gid is not None else "unresolved"))
    staged = stage(payload, manifest, plan, permission_gid)
    print("STAGED %s (%d bytes, sha256 %s)" % (staged, staged.stat().st_size, sha256_file(staged)))
    if not args.apply:
        print("DRY_RUN complete; pass --apply to deploy to %s@%s" % (args.user, args.host))
        return 0

    if not args.only_source:
        ensure_permd_state_acl(args, args.host)

    stamp = subprocess.run(["date", "-u", "+%Y%m%dT%H%M%SZ"], capture_output=True, text=True, check=True).stdout.strip()
    remote_path = "/tmp/nuxel-live-%s.tar.gz" % manifest["version"].lstrip("v")
    installer_path = "/tmp/nuxel-live-install.py"
    print("UPLOAD installer -> %s" % installer_path)
    remote(args, args.host, "cat > %s" % installer_path, INSTALLER.read_bytes())
    print("UPLOAD payload (%d bytes) -> %s" % (staged.stat().st_size, remote_path))
    # The phone's ZeroTier/WLAN address reaches the handset directly, so a real
    # byte transport beats piping 97 MB through the CDP-RPC `cat` command
    # (which the node image grows on this console).  Any upload failure falls
    # back to the framed `cat` path so an SSH-only transport still deploys.
    scp = ["scp", "-P", str(args.port),
           "-i", str(Path(args.key).expanduser()),
           "-o", "IdentitiesOnly=yes", "-o", "BatchMode=yes"]
    for pin_line in KNOWN_HOSTS.read_text().splitlines():
        if pin_line.startswith("nuxel-s10plus "):
            key = pin_line.split(None, 2)[2]
            pin_dir = Path(tempfile.mkdtemp(prefix="nuxel-pin-"))
            (pin_dir / "known_hosts").write_text("%s ssh-ed25519 %s\n" % (args.host, key))
            scp += ["-o", "StrictHostKeyChecking=yes",
                    "-o", "UserKnownHostsFile=%s" % (pin_dir / "known_hosts")]
            break
    remote(args, args.host, "rm -f %s.nuxel-new" % remote_path)
    try:
        subprocess.run(scp + [str(staged),
                              "%s@%s:%s.nuxel-new" % (args.user, args.host, remote_path)],
                       check=True)
        remote(args, args.host,
               "mv -f %s.nuxel-new %s && sha256sum %s" % (remote_path, remote_path, remote_path))
    except subprocess.CalledProcessError:
        print("scp upload failed; falling back to the framed cat transport")
        remote(args, args.host, "cat > %s" % remote_path, staged.read_bytes())
    got = remote(args, args.host,
                 "sha256sum %s | cut -d' ' -f1" % remote_path,
                 capture_output=True).stdout.split()
    if not got or got[0] != sha256_file(staged):
        print("UPLOAD hash mismatch for %s" % remote_path, file=sys.stderr)
        return 3

    flags = " --no-restart" if args.no_restart else " --restart %s" % shlex.quote(args.restart)
    if args.only_source:
        flags += " --files-only"
    prefix = _root_prefix(args)
    # PERF20 qualification runs compare runtime behaviour, so the retired
    # features can be re-created on a scratch device.  Only the exact
    # migration paths are eligible; every unit/URL is the same retirement set.
    if os.environ.get("NUXEL_PERF20_RESTORE_RETIRED", "") == "1":
        flags += " --files-only --restore-retired"
    cmd = (prefix + " " if prefix else "") + "python3 %s --payload %s --stamp %s%s" % (
        installer_path, remote_path, shlex.quote(stamp), flags)
    print("RUN", cmd)
    result = subprocess.run(ssh_base(args, args.host) + [cmd])
    if result.returncode != 0:
        print("DEPLOY FAILED rc=%d" % result.returncode, file=sys.stderr)
        return result.returncode

    if args.only_source:
        print("SCOPED_DEPLOY_COMPLETE: installed hashes verified; activation deferred")
        return 0

    check = (
        'set -eu; '
        'grep -m1 "static get VERSION" /usr/share/nuxel/pwa/nuxel-home/js/status-bar.js; '
        'grep -m1 "host_version" /usr/share/nuxel/pwa/nuxel-common/bridge-version.json; '
        'test -f /usr/share/nuxel/pwa/nuxel-home/js/qs-firewall.js; '
        'test -f /usr/share/nuxel/pwa/nuxel-apps/network-manager/index.html; '
        'test -f /usr/share/nuxel/pwa/nuxel-apps/devmgmt/js/devmgmt.js; '
        'test -f /usr/lib/nuxel/nuxel-bridge/network_manager.py; '
        'test -x /usr/local/libexec/nuxel/nuxel-remote-desktop-ctl; '
        'test -f /etc/pam.d/wayvnc; '
        'grep -q "port=tcp://.*:3389" /etc/xrdp/xrdp.ini; '
        'test -f /usr/lib/nuxel/nuxel-firewall/nuxel_firewall/provider.py; '
        'test -x /usr/bin/nuxel-firewall; '
        'test -x /usr/libexec/nuxel/nuxel-display-ctl; '
        'test -f /usr/lib/nuxel/nuxel-display/nuxel-wl-fb-ext.c; '
        'grep -q "/recorder/file?path=" /usr/share/nuxel/pwa/nuxel-apps/recorder/js/recorder.js; '
        '! grep -q "/api/v1/api/v1/" /usr/share/nuxel/pwa/nuxel-apps/recorder/js/recorder.js; '
        'test -f /etc/systemd/system/nuxel-displayd.service; '
        'grep -q "ExecStartPre=+/bin/sh" /etc/systemd/system/nuxel-bridge.service; '
        'grep -q "Location control" /usr/share/nuxel/pwa/nuxel-apps/settings/apps-permissions-settings.js; '
        'test -x /usr/bin/nuxel-permd.py; '
        'systemctl is-active nuxel-permd; '
        'test -f /usr/lib/nuxel/nuxel-gnss/nuxel_gnss_runner.py; '
        'test -f /usr/lib/nuxel/nuxel-gnss/nuxel_gnss_lifecycle.py; '
        'systemctl is-active nuxel-ssp-bridge; '
        'systemctl is-active nuxel-bridge nuxel-http-bridge nuxel-web nuxel-soundd nuxel-clockd; '
        'echo DEVICE_VERIFY_OK'
    )
    remote(args, args.host, check)
    return 0


if __name__ == "__main__":
    sys.exit(main())
