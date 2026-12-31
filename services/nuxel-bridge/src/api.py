#!/usr/bin/env python3
"""
Nuxel Bridge - REST API Compatibility Layer

Provides a simple HTTP interface for PWAs that cannot directly use D-Bus.
This wraps the D-Bus calls in a local HTTP server accessible only from localhost.

SECURITY: This API MUST only listen on 127.0.0.1 and MUST validate all requests
against an API key or session token. It is a convenience layer for development
and testing; production PWAs should use D-Bus directly via xdg-desktop-portal.
"""

import base64
import binascii
import json
import mimetypes
import re
import uuid
import tempfile
import hmac
import hashlib
import time
import os
import sys
import logging
from http.server import HTTPServer, ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs

import dbus
import dbus.mainloop.glib
import subprocess
import shlex
import socket
import shutil
import signal
import stat
import threading
import ipaddress
import urllib.parse

logger = logging.getLogger('nuxel-http-bridge')
_DOWNLOAD_JOBS = {}
_DOWNLOAD_LOCK = threading.Lock()

# `flatpak list` is a real subprocess.  Home used to hit the registry every 5 s,
# so the launcher paid that cost continuously even when nothing changed.  Cache
# the installed-app result briefly; installs/removals are still visible within
# this TTL and the PWA watcher's 30 s cadence.
_FLATPAK_LIST_CACHE = {'at': 0.0, 'installed': None}
_FLATPAK_LIST_TTL_S = float(os.environ.get('NUXEL_FLATPAK_LIST_TTL_S', '20'))

# PWNAGE-94000: launch-path measurements showed repeated registry/Flatpak
# metadata probes on every tap.  Cache only the immutable-ish launch inputs
# (allowlist argv, Flatpak classification, registry status) for a short TTL.
# Installed-state truth is still re-checked by the provider; no sandbox flag is
# cached or weakened.
_LAUNCH_PLAN_CACHE = {}
_LAUNCH_PLAN_TTL_S = float(os.environ.get('NUXEL_LAUNCH_PLAN_TTL_S', '30'))
_LAUNCH_PLAN_LOCK = threading.Lock()



_DEVMGMT_GFX_LOCK = threading.Lock()
_DEVMGMT_GFX_CACHE = (0.0, None)


def devmgmt_graphics_snapshot():
    """Only the existing passive layered collector; never legacy/deep probes."""
    global _DEVMGMT_GFX_CACHE
    with _DEVMGMT_GFX_LOCK:
        stamp, cached = _DEVMGMT_GFX_CACHE
        if cached is not None and time.monotonic() - stamp < 5:
            return cached
        tool = "/usr/lib/nuxel/nuxel-gpu-status"
        try:
            proc = subprocess.run([tool, "--json", "--no-probe"],
                                  capture_output=True, text=True, timeout=3)
            layers = json.loads(proc.stdout) if proc.returncode == 0 else None
            if not isinstance(layers, dict) or layers.get("schema") != "nuxel.gpu-status/2":
                return {"success": False, "error": "layer_provider_unavailable"}
            doc = {"success": True, "schema": "nuxel.graphics-status/2",
                   "source": "nuxel-bridge:devmgmt-passive-layers",
                   "layers": layers}
            _DEVMGMT_GFX_CACHE = (time.monotonic(), doc)
            return doc
        except (OSError, ValueError, subprocess.TimeoutExpired):
            return {"success": False, "error": "layer_provider_unavailable"}


def devmgmt_hardware_snapshot(section):
    """Fixed, bounded, read-only hardware inventory. No caller-supplied paths.

    Every path below is a fixed kernel/vendor-exported attribute verified on the
    live handset (kbase r26p0 custom sysfs, ION debugfs, cpufreq policies).  The
    collector never opens a device node, never mounts debugfs, never writes a
    sysfs attribute and never returns pointer/PID context records.
    """
    import glob
    if section not in ("cpu", "gpu"):
        return {"success": False, "error": "invalid_section"}
    fields = {}

    def read(path, limit=65536):
        try:
            # Only fixed kernel-exported attributes below; never open /dev nodes.
            with open(path, "rb") as handle:
                raw = handle.read(limit + 1)
            if len(raw) > limit:
                fields[path] = {"state": "truncated", "text": None}
            else:
                value = raw.decode("utf-8", errors="replace").replace("\x00", " ").strip()
                fields[path] = {"state": "live" if value else "empty", "text": value or None}
        except PermissionError:
            fields[path] = {"state": "denied", "text": None}
        except FileNotFoundError:
            fields[path] = {"state": "unavailable", "text": None}
        except OSError:
            fields[path] = {"state": "error", "text": None}

    def attrs(directory, names, limit=4096):
        for name in names:
            read(os.path.join(directory, name), limit)

    if section == "cpu":
        for path in ("/proc/cpuinfo", "/proc/stat", "/proc/meminfo",
                     "/proc/swaps", "/proc/loadavg", "/proc/uptime",
                     "/sys/devices/system/cpu/online",
                     "/sys/devices/system/cpu/present", "/sys/devices/system/cpu/possible",
                     "/sys/firmware/devicetree/base/model",
                     "/sys/firmware/devicetree/base/compatible",
                     "/sys/devices/soc0/soc_id", "/sys/devices/soc0/family",
                     "/sys/devices/soc0/revision", "/sys/devices/soc0/machine",
                     "/sys/devices/system/cpu/cpufreq/boost"):
            read(path)
        cores = [p for p in glob.glob("/sys/devices/system/cpu/cpu[0-9]*")
                 if re.fullmatch(r"cpu[0-9]+", os.path.basename(p))]
        for core in sorted(cores, key=lambda p: int(os.path.basename(p)[3:]))[:32]:
            attrs(core, ("online", "cpu_capacity", "cpuidle/current_driver"))
            attrs(core + "/topology", ("core_id", "physical_package_id",
                                       "cluster_id", "thread_siblings_list"))
            attrs(core + "/cpufreq", ("scaling_cur_freq", "cpuinfo_cur_freq",
                                     "scaling_min_freq", "scaling_max_freq",
                                     "cpuinfo_min_freq", "cpuinfo_max_freq",
                                     "scaling_governor", "scaling_driver"))
            for idle in sorted(glob.glob(core + "/cpuidle/state[0-9]*"))[:6]:
                attrs(idle, ("name", "usage", "time"))
            caches = [p for p in glob.glob(core + "/cache/index[0-9]*")
                      if re.fullmatch(r"index[0-9]+", os.path.basename(p))]
            for cache in sorted(caches)[:8]:
                attrs(cache, ("level", "type", "size", "coherency_line_size",
                              "ways_of_associativity", "shared_cpu_list"))
        # This 4.14 Exynos kernel exposes per-cluster policies, not per-CPU
        # cpufreq dirs.  The policy is the source of truth for clocks.
        for policy in sorted(glob.glob("/sys/devices/system/cpu/cpufreq/policy[0-9]*"))[:8]:
            attrs(policy, ("affected_cpus", "related_cpus", "cpuinfo_min_freq",
                           "cpuinfo_max_freq", "scaling_min_freq", "scaling_max_freq",
                           "scaling_cur_freq", "scaling_available_frequencies",
                           "scaling_available_governors", "scaling_driver",
                           "scaling_governor", "stats/time_in_state"), 8192)
        for zone in sorted(glob.glob("/sys/class/thermal/thermal_zone[0-9]*"))[:32]:
            attrs(zone, ("type", "temp", "trip_point_0_type", "trip_point_0_temp"))
        for zram in sorted(glob.glob("/sys/block/zram[0-9]*"))[:8]:
            attrs(zram, ("disksize", "mm_stat", "comp_algorithm"))
    else:
        mali = "/sys/class/misc/mali0/device"
        for path in ("/sys/module/mali/version", "/sys/module/mali_kbase/version",
                     mali + "/gpuinfo", mali + "/version", mali + "/clock",
                     mali + "/dvfs", mali + "/dvfs_governor", mali + "/dvfs_table",
                     mali + "/dvfs_max_lock", mali + "/dvfs_min_lock",
                     mali + "/utilization", mali + "/power_state", mali + "/vol",
                     mali + "/core_mask", mali + "/time_in_state",
                     mali + "/mem_pool_size", mali + "/mem_pool_max_size",
                     mali + "/lp_mem_pool_size", mali + "/lp_mem_pool_max_size",
                     mali + "/gpu_status"):
            read(path, 8192)
        # kbase r26p0 debugfs gpu_memory reports pages (mali_N  <pages> per the
        # driver's seq_file); it is optional and never mounted by us.
        for path in ("/sys/kernel/debug/mali0/gpu_memory",
                     "/sys/kernel/debug/mali/gpu_memory"):
            try:
                with open(path, "rb") as handle:
                    first = handle.readline(256).decode("utf-8", errors="replace").strip()
                m = re.fullmatch(r"mali[0-9]*\s+([0-9]+)", first)
                fields[path] = {"state": "live" if m else "unavailable",
                                "text": first if m else None}
            except PermissionError:
                fields[path] = {"state": "denied", "text": None}
            except FileNotFoundError:
                fields[path] = {"state": "unavailable", "text": None}
            except OSError:
                fields[path] = {"state": "error", "text": None}
        # ION heaps: aggregate lines only (no per-PID allocation lists beyond
        # the kernel's own totals).  Bounded to the first 8 KiB per heap.
        for heap in sorted(glob.glob("/sys/kernel/debug/ion/heaps/*"))[:16]:
            try:
                with open(heap, "rb") as handle:
                    raw = handle.read(8192).decode("utf-8", errors="replace")
                total = peak = None
                for line in raw.splitlines():
                    mm = re.match(r"\s*(TOTAL|PEAK)\s*:\s*([0-9]+)\s*kb", line)
                    if mm:
                        if mm.group(1) == "TOTAL":
                            total = int(mm.group(2))
                        else:
                            peak = int(mm.group(2))
                fields[heap] = {"state": "live", "text": raw.strip()[:8192],
                                "total_kb": total, "peak_kb": peak}
            except (PermissionError, FileNotFoundError, OSError):
                fields[heap] = {"state": "unavailable", "text": None}
        # DMA-BUF accounting: sizes + exporter names + attached device names.
        try:
            with open("/sys/kernel/debug/dma_buf/bufinfo", "rb") as handle:
                raw = handle.read(262144).decode("utf-8", errors="replace")
            bufs = []
            attach = None
            for line in raw.splitlines():
                m = re.match(r"^([0-9a-fA-F]+)\s+([0-9a-fA-F]+)\s+([0-9a-fA-F]+)\s+([0-9a-fA-F]+)\s+(\S+)$", line)
                if m:
                    attach = None
                    bufs.append({"size": int(m.group(1), 16),
                                 "exporter": m.group(5), "attached": []})
                elif bufs and line.strip().startswith("Total") and "attached" in line:
                    pass
                elif bufs and line.strip() and not line.startswith("Dma-buf"):
                    dev = line.strip()
                    if re.fullmatch(r"[0-9a-fA-F:.\-]+[A-Za-z0-9_.\-]*", dev):
                        bufs[-1]["attached"].append(dev)
            total = sum(b["size"] for b in bufs)
            by_exp = {}
            for b in bufs:
                by_exp.setdefault(b["exporter"], [0, 0])
                by_exp[b["exporter"]][0] += 1
                by_exp[b["exporter"]][1] += b["size"]
            mali_imported = sum(b["size"] for b in bufs
                                if any(d.endswith(".mali") for d in b["attached"]))
            fields["/sys/kernel/debug/dma_buf/bufinfo"] = {
                "state": "live", "text": None,
                "objects": len(bufs), "total_bytes": total,
                "imported_by_mali_bytes": mali_imported,
                "by_exporter": {k: {"objects": v[0], "bytes": v[1]} for k, v in by_exp.items()},
            }
        except (PermissionError, FileNotFoundError, OSError):
            fields["/sys/kernel/debug/dma_buf/bufinfo"] = {"state": "unavailable", "text": None}
        for card in sorted(glob.glob("/sys/class/drm/card[0-9]*"))[:16]:
            if not re.fullmatch(r"card[0-9]+", os.path.basename(card)):
                continue
            attrs(card + "/device", ("vendor", "device", "uevent",
                                     "mem_info_vram_total", "mem_info_vram_used",
                                     "mem_info_gtt_total", "mem_info_gtt_used",
                                     "gpu_busy_percent"))
        # MFC / V4L2 inventory: names only.  /dev/video* is NEVER opened (the
        # firmware/driver path has been guarded against blocking init before).
        v4l = []
        for name in sorted(os.listdir("/sys/class/video4linux"))[:64]:
            base = "/sys/class/video4linux/" + name
            try:
                with open(base + "/name", "r", encoding="utf-8") as handle:
                    v4l.append({"node": name, "name": handle.read(256).strip()})
            except (OSError, ValueError):
                continue
        fields["/sys/class/video4linux"] = {"state": "live" if v4l else "empty",
                                            "entries": v4l}
        mfc = {"available": False, "driver": None, "firmware": False}
        if os.path.isdir("/proc/mfc"):
            mfc["available"] = True
        for blob in ("/lib/firmware/mfc_fw.bin", "/lib/firmware/exynos/mfc_fw.bin"):
            if os.path.exists(blob):
                mfc["firmware"] = True
                mfc["firmware_path"] = blob
        try:
            with open("/proc/devices", "r", encoding="utf-8") as handle:
                mfc["driver"] = "mfc" if "mfc" in handle.read() else None
        except OSError:
            pass
        fields["/proc/mfc"] = {"state": "live" if mfc["available"] else "unavailable",
                               "detail": mfc}
        # The native presenter telemetry (own metrics only) and the provider
        # output are folded in for the graphics dashboard.
        read("/run/nuxel-zc-present.json", 8192)
    return {"success": True, "schema": "nuxel.devmgmt-hardware/2",
            "source": "nuxel-bridge:fixed-kernel-reads", "section": section,
            "timestamp": time.time(), "fields": fields}


def _norm_app_key(value):
    return re.sub(r'[^a-z0-9]', '', str(value or '').lower())


def surface_id_matches(want, candidates):
    """Match a launcher id against published Wayland app_id/title strings.

    Flatpak reverse-DNS ids (com.github.x.Teams) usually differ from the
    client's app_id (teams-for-linux).  The same suffix normalization used by
    nuxel-focus-app.sh is applied here so launch evidence does not report a
    false timeout after the surface is already on the glass.
    """
    w = _norm_app_key(want)
    if not w:
        return None
    last = _norm_app_key(str(want).rsplit('.', 1)[-1])
    for cand in candidates:
        c = _norm_app_key(cand)
        if not c:
            continue
        if c == w or (last and c == last):
            return cand
        if len(c) >= 5 and (w.endswith(c) or c.endswith(w)):
            return cand
    return None

# Lockhead indicators are computed in-process (sysfs + /proc), next to this file.
# The import is deliberately after logger setup and failure is contained: an
# unavailable sensor module yields a 503 and a dimmed UI, never invented state.
try:
    import system_indicators
except Exception as _e:  # pragma: no cover - api.py must not fail import without it
    system_indicators = None
    logger.warning('system_indicators unavailable: %s', _e)

# Tri-Link is a read-only capability/status view for the three console apps.
# It never starts sshd, touches configfs, opens serial or changes routes.
try:
    import tri_link_status
except Exception as _e:  # pragma: no cover - optional module
    tri_link_status = None

# PWNAGE-47000: GUI remote access (XRDP/VNC/scrcpy) is a SEPARATE provider from
# the read-only SSH/serial Tri-Link status.  It owns the fixed start/stop helper
# and never accepts a command, path, address or executable from JavaScript.
try:
    import remote_desktop
except Exception as _e:  # pragma: no cover - optional module
    remote_desktop = None
    logger.warning('remote_desktop unavailable: %s', _e)
try:
    import network_manager
except Exception as _e:  # pragma: no cover - optional module
    network_manager = None
    logger.warning('network_manager unavailable: %s', _e)

# Single privileged torch owner.  PWAs and the button manager request a state;
# only this in-process provider writes the LED brightness node.
try:
    import flashlight_provider
except Exception as _e:  # pragma: no cover - optional module
    flashlight_provider = None
    logger.warning('flashlight_provider unavailable: %s', _e)

# BlueZ OBEX Object Push is the ONE Files "Send" transport.  It is D-Bus based
# and never implemented as a private raw protocol.
try:
    import bluetooth_obex
except Exception as _e:  # pragma: no cover - optional module
    bluetooth_obex = None
    logger.warning('bluetooth_obex unavailable: %s', _e)

# PWNAGE-45000 providers.  Each is a real capability probe/owner; none reports
# an ON state without hardware evidence.
for _modname in ('dnd_provider', 'nfc_provider', 'fingerprint_provider',
                 'security_provider', 'led_notification_provider', 'app_manager',
                 'software_provider', 'privacy_provider', 'flatpak_provider',
                 'doom_assets', 'firewall_provider', 'edge_lighting_provider',
                 'display_lockd'):
    try:
        globals()[_modname] = __import__(_modname)
    except Exception as _e:  # pragma: no cover - optional module
        globals()[_modname] = None
        logger.warning('%s unavailable: %s', _modname, _e)

# USB connection-mode state machine (Charging / File Transfer). It only
# activates a real endpoint through the dedicated helper and reports the result.
try:
    import usb_mode
except Exception as _e:  # pragma: no cover - optional module
    usb_mode = None
    logger.warning('usb_mode unavailable: %s', _e)

# USB networking + tethering (ECM/RNDIS/NCM gadget + optional NAT).  Reports
# only what the dedicated helper actually confirmed; never fakes success.
try:
    import usb_tethering
except Exception as _e:  # pragma: no cover - optional module
    usb_tethering = None
    logger.warning('usb_tethering unavailable: %s', _e)

# USB Internet tethering provider: owns ONLY the scoped nftables forwarding/NAT
# path.  Kept separate from usb_tethering (gadget composition) so USB SSH and
# Internet sharing can never be conflated or silently enabled together.
try:
    import usb_tether
except Exception as _e:  # pragma: no cover - optional module
    usb_tether = None
    logger.warning('usb_tether unavailable: %s', _e)

# One normalization rule for Wayland app ids.  Flatpak/reverse-DNS launcher ids
# often differ from the compositor's xdg_toplevel app_id (e.g.
# com.sindresorhus.Caprine -> Caprine, org.ferdium.Ferdium -> ferdium).  Every
# launch/focus/close path uses this module so newly installed apps do not need a
# per-app mapping.
try:
    import app_surface
except Exception as _e:  # pragma: no cover - optional module
    app_surface = None
    logger.warning('app_surface unavailable: %s', _e)

# Privileged hardware providers (audio mixer, Type-C/display inventory, and the
# Bluetooth rfkill/systemctl actuator).  These run in this ROOT process because
# the D-Bus bridge is sandboxed away from /dev/snd and /sys/class/rfkill writes.
try:
    import hw_providers
except Exception as _e:  # pragma: no cover - optional module
    hw_providers = None
    logger.warning('hw_providers unavailable: %s', _e)

# PWA application persistence (calendar/notes/contacts/files) + haptics FIFO.
# Imported lazily by _handle_rpc so a missing store never blocks the REST API.
try:
    import pwa_store
except Exception as _e:  # pragma: no cover - optional module
    pwa_store = None
    logger.warning('pwa_store unavailable: %s', _e)
try:
    import nuxel_file_handlers as file_handlers
except Exception as _e:  # pragma: no cover - installed/dev fallback
    _api_dir = os.path.dirname(os.path.abspath(__file__))
    _candidates = [
        os.path.dirname(_api_dir),  # /usr/lib/nuxel/api.py -> /usr/lib/nuxel
        os.path.join(os.path.dirname(os.path.dirname(_api_dir)),
                     'nuxel-file-handlers', 'src'),  # dev checkout
    ]
    file_handlers = None
    for _base in _candidates:
        if os.path.isfile(os.path.join(_base, 'nuxel_file_handlers.py')):
            sys.path.insert(0, _base)
            try:
                import nuxel_file_handlers as file_handlers
                break
            except Exception as _e2:
                logger.warning('nuxel_file_handlers import failed from %s: %s', _base, _e2)
    if file_handlers is None:
        logger.warning('nuxel_file_handlers unavailable: %s', _e)

try:
    import mail_client
except Exception as _e:  # pragma: no cover - optional module
    mail_client = None
    logger.warning('mail_client unavailable: %s', _e)

try:
    import mic_provider
except Exception as _e:  # pragma: no cover - optional module
    mic_provider = None
    logger.warning('mic_provider unavailable: %s', _e)

# Nuxel Vault / Authenticator keyring.  The provider is a narrow Secret Service
# client; the module is optional so a missing python3-dbus / GNOME Keyring never
# blocks the rest of the bridge.  Keyring calls fail closed in that case.
try:
    import keyring_api as _keyring_api
except Exception as _e:  # pragma: no cover - optional module
    _keyring_api = None
    logger.warning('keyring provider unavailable: %s', _e)


# ── Environment-driven configuration ────────────────────────────

HTTP_BIND = os.environ.get('NUXEL_HTTP_BIND', '127.0.0.1')
HTTP_PORT = int(os.environ.get('NUXEL_HTTP_PORT', '8080'))
# Production is the default.  The development loopback bypass exists only for
# a local VM/pytest workflow and must be requested by BOTH environment
# switches; one stray NUXEL_HTTP_MODE=dev can never turn loopback into an
# unauthenticated privilege boundary on a real Nuxel image (PenGuru G0).
HTTP_MODE = os.environ.get('NUXEL_HTTP_MODE', 'production')
DEV_LOOPBACK_BYPASS = (
    os.environ.get('NUXEL_HTTP_DEV_LOOPBACK_BYPASS', '0').strip().lower()
    in ('1', 'true', 'yes', 'on'))

# PWA<->host PROTOCOL contract (briq-04c). Pinned in
# pwa/nuxel-common/bridge-version.json; every app manifest declares the same
# value as nuxel.bridge_version. Published on /ping and /health, and enforced on
# every request that carries the X-Nuxel-Bridge-Version header: a mismatch is
# answered 409 version_mismatch — LOUD, never a silent rejection or a silent
# downgrade. NUXEL_BRIDGE_VERSION is the host IMPLEMENTATION version and is
# allowed to move independently.
BRIDGE_PROTOCOL_VERSION = os.environ.get('NUXEL_BRIDGE_PROTOCOL_VERSION', '1')
BRIDGE_HOST_VERSION = os.environ.get('NUXEL_BRIDGE_VERSION', '0.9.92-beta')


def _call_volume_rpc_level(params):
    """Validate an HTTP call-volume level before the D-Bus uint boundary."""
    params = params if isinstance(params, dict) else {}
    raw = params.get("level", params.get("volume", 20))
    if isinstance(raw, bool):
        return 101
    try:
        value = int(raw)
    except (TypeError, ValueError):
        return 101
    return value if 0 <= value <= 100 else 101

# Canonical launcher registry, shared with the PWA (pwa/nuxel-common/app-registry.json)
# and the native shell. The rootfs installs it at /etc/nuxel/app-registry/.
APP_REGISTRY_PATH = os.environ.get('NUXEL_APP_REGISTRY', '/etc/nuxel/app-registry/app_registry.json')

# PWNAGE-93000: GTK/RPM applications must show their ORIGINAL icon, never the
# Nuxel decorative pack.  Resolve the real desktop-entry Icon= through the icon
# theme directories.  Flatpak exports are handled by flatpak_provider.icon();
# this resolver covers Fedora RPM / GTK apps and is also a safe fallback.
_DESKTOP_ICON_CACHE = {}
_DESKTOP_ICON_DIRS = (
    '/usr/share/icons/hicolor',
    '/usr/share/icons/Adwaita',
    '/usr/share/icons/gnome',
    '/usr/local/share/icons/hicolor',
    '/var/lib/flatpak/exports/share/icons/hicolor',
)
_DESKTOP_ICON_SIZES = ('512x512', '256x256', '128x128', '96x96', '64x64',
                       '48x48', '32x32', 'scalable')
_DESKTOP_APP_DIRS = (
    '/usr/share/applications',
    '/usr/local/share/applications',
    '/var/lib/flatpak/exports/share/applications',
    '/home/nuxel/.local/share/flatpak/exports/share/applications',
    '/home/nuxel/.local/share/applications',
)


def _desktop_entry_for(app_id):
    """Return the newest matching .desktop path for an app id, or None."""
    if not isinstance(app_id, str) or not re.match(r'^[A-Za-z0-9][A-Za-z0-9._-]{1,127}$', app_id):
        return None
    candidates = []
    for base in _DESKTOP_APP_DIRS:
        candidates.append(os.path.join(base, app_id + '.desktop'))
    # Flatpak per-app export tree.
    for root in ('/var/lib/flatpak/app', '/home/nuxel/.local/share/flatpak/app'):
        candidates.append(os.path.join(root, app_id, 'current/active/files/share/applications',
                                      app_id + '.desktop'))
    for path in candidates:
        if os.path.isfile(path):
            return path
    # Last resort: scan for X-Flatpak=<app_id>.
    for base in _DESKTOP_APP_DIRS:
        try:
            for name in os.listdir(base):
                if not name.endswith('.desktop'):
                    continue
                path = os.path.join(base, name)
                try:
                    with open(path, 'r', errors='replace') as fh:
                        text = fh.read(16384)
                except OSError:
                    continue
                if ('X-Flatpak=' + app_id) in text or ('\nStartupWMClass=' + app_id) in text:
                    return path
        except OSError:
            continue
    return None


def _desktop_entry_icon_name(app_id):
    path = _desktop_entry_for(app_id)
    if not path:
        return None
    try:
        with open(path, 'r', errors='replace') as fh:
            for line in fh:
                if line.startswith('Icon='):
                    value = line.split('=', 1)[1].strip()
                    return value or None
                if line.startswith('[') and not line.startswith('[Desktop Entry]'):
                    break
    except OSError:
        return None
    return None


def _resolve_icon_file(icon_name):
    """Resolve an icon name/path to a real raster/vector file."""
    if not icon_name:
        return None
    name = str(icon_name).strip().strip('"').strip("'")
    if not name:
        return None
    if os.path.isabs(name) and os.path.isfile(name):
        return name
    bases = [name]
    if '.' in os.path.basename(name):
        bases.append(os.path.splitext(name)[0])
    exts = ('png', 'svg', 'xpm', 'webp')
    for base in bases:
        for theme in _DESKTOP_ICON_DIRS:
            for size in _DESKTOP_ICON_SIZES:
                for ext in exts:
                    path = os.path.join(theme, size, 'apps', base + '.' + ext)
                    if os.path.isfile(path):
                        return path
        for ext in exts:
            path = os.path.join('/usr/share/pixmaps', base + '.' + ext)
            if os.path.isfile(path):
                return path
            path = os.path.join('/usr/local/share/pixmaps', base + '.' + ext)
            if os.path.isfile(path):
                return path
    return None


def resolve_desktop_icon(app_id):
    """Resolve an app's original desktop icon.

    Returns (bytes, mime, error).  The cache key includes mtime_ns so a package
    update invalidates the entry instead of serving a permanently stale icon.
    """
    icon_name = _desktop_entry_icon_name(app_id)
    path = _resolve_icon_file(icon_name)
    if not path:
        return None, None, ('desktop-entry-not-found' if not icon_name
                            else 'icon-not-found:' + str(icon_name))
    try:
        st = os.stat(path)
    except OSError as exc:
        return None, None, str(exc)
    key = (app_id, path, st.st_mtime_ns, st.st_size)
    cached = _DESKTOP_ICON_CACHE.get(key)
    if cached is not None:
        return cached
    try:
        with open(path, 'rb') as fh:
            data = fh.read(4 * 1024 * 1024)
    except OSError as exc:
        return None, None, str(exc)
    mime = mimetypes.guess_type(path)[0] or 'application/octet-stream'
    if path.endswith('.svg'):
        mime = 'image/svg+xml'
    # Bound the cache; icon files are small and change rarely.
    if len(_DESKTOP_ICON_CACHE) > 256:
        _DESKTOP_ICON_CACHE.clear()
    _DESKTOP_ICON_CACHE[key] = (data, mime, None)
    return data, mime, None

# D-Bus bridge call timeout (seconds). Must comfortably exceed the portal's
# consent timeout (NUXEL_PORTAL_TIMEOUT_SECONDS=30) plus slack so an in-flight
# user-consent round-trip (bridge -> portal -> PhoshAgent -> dialog) resolves
# with a REAL verdict instead of tripping the 25s dbus default and being
# masked by the mock fallback (audit briq-12).
BRIDGE_DBUS_TIMEOUT_SECONDS = float(os.environ.get('NUXEL_BRIDGE_DBUS_TIMEOUT_SECONDS', '90'))

# CORS origins allowlist (source of truth). Honored in both dev and production
# modes via the comma-separated NUXEL_API_ALLOW_ORIGIN env var. Defaults to the
# local PWA origins. Only explicitly allowed origins are ever reflected back.
_ALLOWED_ORIGINS_ENV = os.environ.get('NUXEL_API_ALLOW_ORIGIN', '')
ALLOWED_ORIGINS = set(_.strip() for _ in _ALLOWED_ORIGINS_ENV.split(',') if _.strip()) if _ALLOWED_ORIGINS_ENV.strip() else {
    'http://127.0.0.1:8000',
    'http://localhost:8000',
}

# Single-source path config (briq-20): load /etc/nuxel/paths.conf, overridable
# via NUXEL_PATHS_CONF. Environment variables take precedence over the file.
NUXEL_PATHS_CONF = os.environ.get("NUXEL_PATHS_CONF", "/etc/nuxel/paths.conf")
NUXEL_DATA_DIR = os.environ.get("NUXEL_DATA_DIR")
if not NUXEL_DATA_DIR and os.path.exists(NUXEL_PATHS_CONF):
    try:
        with open(NUXEL_PATHS_CONF) as _f:
            for _line in _f:
                _line = _line.strip()
                if not _line or _line.startswith("#") or "=" not in _line:
                    continue
                _k, _v = _line.split("=", 1)
                if _k.strip() == "NUXEL_DATA_DIR":
                    NUXEL_DATA_DIR = _v.strip().strip('"').strip("'")
                    break
    except OSError:
        NUXEL_DATA_DIR = None
if not NUXEL_DATA_DIR:
    NUXEL_DATA_DIR = '/var/lib/nuxel'

# Token directory
# ── Launcher -> app activation (briq-04c rev 2) ────────────────────────────
# The launcher resolves an app id to an activation DESCRIPTOR here, for the same
# reason the registry is served here: one authority, one answer.
#
# WHAT THIS NEVER DOES: it never executes anything. There is no path parameter,
# no command parameter and no subprocess/os.system/exec* call on this path - the
# client sends a registry ID and receives back the REGISTRY's own entry (a `url`
# for a PWA, `native_binary` for a native app). A client-supplied `binary`,
# `command`, `url` or `path` is ignored by construction (the descriptor is built
# from the registry, not from the request), so a compromised PWA cannot turn
# "activate an app" into "run an arbitrary program". The actual launch (WebKit
# navigation, or exec of a registry-listed binary) happens in the native PWA
# host, which is a separate, non-Web process.
ACTIVATION_HISTORY_MAX = 20
ACTIVATION_HISTORY = []          # bounded, in-process: {id, at, action, source}
ACTIVATION_REJECTED = {"count": 0, "last": None}
# An app id is an identifier, never a path: no separator, no "..", no leading dot.
APP_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,63}$")
# Per-app default orientation (a launch preference, not a permission).
APP_ORIENTATION_DEFAULTS = "/etc/nuxel/orientation/app-defaults.json"
# The fresh-install default policy is full Auto (v0.9.80-beta).  ``APP_ORIENTATION_MODES``
# are the fixed per-app override poses; ``ALL_ORIENTATION_MODES`` adds every
# auto variant so the global policy can be described honestly.
APP_ORIENTATION_DEFAULT_MODE = "auto"
APP_ORIENTATION_MODES = ("portrait", "reverse-portrait", "landscape", "reverse-landscape")
ALL_ORIENTATION_MODES = APP_ORIENTATION_MODES + ("auto", "auto-portrait", "auto-landscape")

# The launcher, Settings and the focus watcher all read the same document.
# These helpers are module-level so a background watcher can use them without
# constructing a request handler.
ORIENTATION_FOCUS_WATCH = None
# Per-scope consecutive "toplevel absent" counters (reaper grace).
_SCOPE_REAPER = {}


def load_app_orientation_defaults():
    """Load the per-app orientation document, or a safe empty document."""
    try:
        with open(APP_ORIENTATION_DEFAULTS, "r") as fh:
            doc = json.load(fh)
        if isinstance(doc, dict) and isinstance(doc.get("apps"), dict):
            return doc
    except (OSError, ValueError):
        pass
    return {"schema_version": 1, "default": APP_ORIENTATION_DEFAULT_MODE, "apps": {}}


def global_default_orientation_mode():
    """The global orientation policy for apps without an override.

    Accepts the auto variants too: a fresh install defaults to full Auto, and
    an app without a forced pose must inherit that policy instead of being
    pinned to portrait.
    """
    doc = load_app_orientation_defaults()
    mode = doc.get("default", APP_ORIENTATION_DEFAULT_MODE)
    return mode if mode in ALL_ORIENTATION_MODES else APP_ORIENTATION_DEFAULT_MODE


def explicit_orientation_for_app(app_id):
    doc = load_app_orientation_defaults()
    mode = (doc.get("apps") or {}).get(app_id)
    return mode if mode in APP_ORIENTATION_MODES else None


def forced_orientation_for_app(app_id):
    """Return the mode when the owner marked this app's mode as FORCED.

    Force means: the app starts in that orientation and the compositor
    transform is re-asserted whenever the app is foreground, so a sensor
    auto-rotation or a stray set-mode cannot change it while the app is in
    front.  Without force the mode is only the initial launch pose and the
    owner (or Auto mode) may rotate afterwards.
    """
    doc = load_app_orientation_defaults()
    forced = doc.get("force") or {}
    mode = forced.get(app_id) if isinstance(forced, dict) else None
    return mode if mode in APP_ORIENTATION_MODES else None


def forced_orientation_entry(app_id):
    """Return (mode, forced) for the Settings UI without inventing values."""
    mode = explicit_orientation_for_app(app_id)
    forced = forced_orientation_for_app(app_id)
    return {"app_id": app_id, "orientation": mode,
            "force": forced is not None,
            "forced_orientation": forced}


def _surface_matches_app(app_id, surface_id):
    if not app_id or not surface_id:
        return False
    if app_id == surface_id:
        return True
    if app_surface is not None:
        try:
            if app_surface.surface_matches(app_id, surface_id):
                return True
        except Exception:
            pass
    # Conservative local fallback for the reverse-DNS -> product-id case.
    a = re.sub(r"[^a-z0-9]", "", str(app_id).lower())
    b = re.sub(r"[^a-z0-9]", "", str(surface_id).lower())
    if not b or len(b) < 5:
        return False
    # Caprine -> com.sindresorhus.Caprine (suffix) and
    # org.nuxel.Browser -> org.nuxel.BrowserNative (extra suffix).
    return a.endswith(b) or a.startswith(b) or b.startswith(a)


def orientation_mode_for_surface(surface_id):
    """Resolve a compositor app_id to its configured default orientation.

    Apps without an explicit entry inherit the document's global default.  The
    PWA host is Home rather than an app, so it also uses the global default.
    """
    if not surface_id or surface_id in ("nuxel-pwa-host", "Nuxel"):
        return global_default_orientation_mode()
    doc = load_app_orientation_defaults()
    for app_id, mode in (doc.get("apps") or {}).items():
        if mode in APP_ORIENTATION_MODES and _surface_matches_app(app_id, surface_id):
            return mode
    return global_default_orientation_mode()


def current_orientation_mode():
    try:
        with open("/run/nuxel-orientation/status.json", "r") as fh:
            doc = json.load(fh)
        mode = doc.get("mode")
        if mode in ALL_ORIENTATION_MODES:
            return mode
    except (OSError, ValueError):
        pass
    return None


def set_orientation_mode(mode):
    """Ask the single orientation owner to apply ``mode``."""
    if mode not in ALL_ORIENTATION_MODES:
        return False
    try:
        proc = subprocess.run(
            ["/usr/libexec/nuxel/nuxel-orientationd", "set", mode, "--apply"],
            capture_output=True, timeout=15, text=True)
        return proc.returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def _toplevel_listing_text():
    env = dict(os.environ)
    env.update({"XDG_RUNTIME_DIR": "/run/nuxel-wayland",
                "WAYLAND_DISPLAY": "wayland-0"})
    try:
        proc = subprocess.run(
            ["/usr/lib/nuxel/nuxel-foreign-toplevel", "list"],
            env=env, capture_output=True, timeout=5, text=True)
        return proc.stdout or ""
    except (OSError, subprocess.TimeoutExpired, RuntimeError):
        # RuntimeError is CPython's "can't start new thread": on this image a
        # thread-storming helper must degrade to "no listing", never escape.
        return ""


def _active_toplevel_app_id(listing):
    for line in (listing or "").splitlines():
        if not line.startswith("WIN ") or " act=1 " not in line:
            continue
        m = re.search(r"app_id=(\S+)", line)
        if m:
            return m.group(1)
    return None


ORIENTATIOND_BIN = "/usr/libexec/nuxel/nuxel-orientationd"


def _orientationd(args, timeout=15, as_user=None):
    """Run a nuxel-orientationd command; return parsed JSON or None."""
    argv = [ORIENTATIOND_BIN] + list(args)
    if as_user:
        # The app-scope CLI must run as root: it persists /var/lib/nuxel/
        # orientation/scopes.json.  The http-bridge already runs as root; the
        # unprivileged nuxel-bridge (D-Bus) asks the http side over loopback.
        argv = ["/usr/bin/runuser", "-u", as_user, "--"] + argv
    try:
        proc = subprocess.run(argv, capture_output=True, timeout=timeout, text=True)
    except (OSError, subprocess.TimeoutExpired):
        return None
    try:
        return json.loads(proc.stdout or "")
    except ValueError:
        return None


def app_scope_pose(app_id):
    """Resolve the app's FORCED pose, falling back to its launch pose.

    The launch pose is the app's explicit orientation default; the global
    default is Home, never an app scope (Home is not an application claim).
    Only a fixed pose can be a scope.
    """
    if not isinstance(app_id, str) or not app_id:
        return None
    pose = forced_orientation_for_app(app_id) or explicit_orientation_for_app(app_id)
    if pose in APP_ORIENTATION_MODES:
        return pose
    return None


def begin_app_orientation(app_id, surface_id=None):
    """Capture the owner policy and take the app's application-scoped pose.

    This is the ONLY path that applies an application orientation override.
    The orientation daemon records the pre-application policy (mode, lock,
    automatic rotation, effective orientation) and restores it byte-for-byte
    when the scope is released.  It never writes the global mode setting.
    """
    pose = app_scope_pose(app_id)
    if not app_id or not pose:
        return {"success": False, "error": "no_scope_pose", "app_id": app_id}
    set_args = ["app-scope", "set", app_id, pose]
    if surface_id:
        set_args.extend(["--surface", surface_id])
    doc = _orientationd(set_args)
    if doc is None:
        return {"success": False, "error": "orientationd_unavailable",
                "app_id": app_id}
    return doc


def release_app_orientation(app_id, surface_id=None):
    """Release the app's scope; restores the captured previous policy."""
    if not isinstance(app_id, str) or not app_id:
        return {"success": False, "error": "invalid_app_id"}
    rel_args = ["app-scope", "release", app_id]
    if surface_id:
        rel_args.extend(["--surface", surface_id])
    doc = _orientationd(rel_args)
    if doc is None:
        return {"success": False, "error": "orientationd_unavailable",
                "app_id": app_id}
    return doc


def cleanup_app_scopes():
    """Session/bridge/session-manager restart: restore owner policy once."""
    doc = _orientationd(["app-scope", "cleanup"])
    if doc is None:
        return {"success": False, "error": "orientationd_unavailable"}
    return doc


def current_app_scope():
    doc = _orientationd(["app-scope", "status"], timeout=8)
    if doc is None:
        return {"snapshot": None, "stack": []}
    return doc


def _toplevel_app_id_lines(listing):
    """(activated, all) app_id lists parsed from one trusted listing."""
    activated = []
    present = []
    for line in (listing or "").splitlines():
        if not line.startswith("WIN "):
            continue
        m = re.search(r"app_id=(\S+)", line)
        if not m:
            continue
        app = m.group(1)
        if app not in present:
            present.append(app)
        if " act=1 " in line and app not in activated:
            activated.append(app)
    return activated, present


# Toplevels that are OUR OWN shell surfaces, never an application identity.
SHELL_SURFACES = {"nuxel-pwa-host", "Nuxel", "nuxel-osd", "nuxel-navdock",
                  "nuxel-statusbar", "nuxel-lockscreen", "nuxel-preload"}


def _resolve_scope_identity(app_id, present):
    """Bind a launcher app id to its live compositor app_id, or None.

    Home and the shell's own surfaces are never an app's window: silently
    treating Home as the app would keep a scope alive forever after a crash.
    """
    if not present:
        return None
    listing = "\n".join("WIN app_id=%s" % p for p in present)
    resolved = app_surface.resolve_from_listing(listing, app_id)
    if resolved and resolved not in SHELL_SURFACES:
        return resolved
    for actual in present:
        if actual in SHELL_SURFACES:
            continue
        if _surface_matches_app(app_id, actual):
            return actual
    return None


def _orientation_scope_watch_worker():
    """Lifecycle reaper for application orientation scopes.

    Launching an app applies its scope synchronously through
    :func:`begin_app_orientation` (the launcher and the Flatpak/Native providers
    all funnel through it).  This watcher is NOT an orientation authority, it is
    only the deterministic cleanup + foreground-reassert path for launches that
    bypass every bridge entry point (desktop entry, file hand-off, crash):

      * an app whose toplevel is still mapped keeps its scope; if it is the only
        toplevel that belongs to that scope and Home is no longer the active
        window, the app pose is re-asserted (one transform, no duplicates);
      * an app whose toplevel disappeared has its scope released, restoring the
        captured owner policy EXACTLY (never a hard-coded portrait);
      * if the tracked listing cannot be read, nothing is touched (fail closed).
    """
    while True:
        try:
            listing = _toplevel_listing_text()
            if listing:
                activated, present = _toplevel_app_id_lines(listing)
                scope = current_app_scope()
                stack = scope.get("stack") or []
                if stack and os.environ.get("NUXEL_SCOPE_TRACE"):
                    logger.info("scope trace stack=%d present=%s frames=%s",
                                len(stack), present, [f.get("app_id") for f in stack])
                if stack:
                    tracked = [frame.get("app_id") for frame in stack]
                    changed = False
                    # A closed client can keep its toplevel mapped for a few
                    # hundred ms; a crash can take a full poll.  A single
                    # missing poll is therefore not proof of exit: require the
                    # toplevel to stay absent for TWO consecutive polls before
                    # the claim is released (and the owner policy restored).
                    seen_missing = _SCOPE_REAPER.setdefault("missing", {})
                    reaped_this_cycle = False
                    for app in tracked:
                        if app is None:
                            continue
                        if _resolve_scope_identity(app, present) is None:
                            seen_missing[app] = seen_missing.get(app, 0) + 1
                            if seen_missing[app] < 2:
                                continue
                            seen_missing.pop(app, None)
                            ok = release_app_orientation(app)
                            logger.info(
                                "orientation scope RELEASE (toplevel gone) app=%s "
                                "result=%s ok=%s", app, ok.get("action"), ok.get("success"))
                            changed = True
                            reaped_this_cycle = True
                            break
                        seen_missing.pop(app, None)
                    # Reassert only when nothing was reaped and the newest claim's
                    # toplevel is genuinely present+active.  Reasserting in the
                    # same cycle as a release would fight the restored pose.
                    if not reaped_this_cycle:
                        top = stack[-1].get("app_id") if stack else None
                        top_present = _resolve_scope_identity(top, present) if top else None
                        # Re-assert only when the app's own toplevel is the
                        # ACTIVATED one; a merely-mapped (backgrounded) app is
                        # kept but not forced, and a teardown-in-progress
                        # toplevel is never re-raised against a restore.
                        top_active = bool(top_present and top_present in activated)
                        if top_active:
                            wanted = app_scope_pose(top) or orientation_mode_for_surface(top_present)
                            # Only a fixed app pose is a scope claim to re-assert.
                            # Global Auto (v0.9.80-beta default) is the owner's
                            # policy, never a app-scope re-assertion.
                            if wanted in APP_ORIENTATION_MODES and current_orientation_mode() != wanted:
                                ok = set_orientation_mode(wanted)
                                logger.info(
                                    "orientation scope REASSERT app=%s pose=%s applied=%s",
                                    top, wanted, ok)
                                changed = True
                    if changed:
                        continue
        except Exception as exc:  # never let the watcher kill the bridge
            logger.warning("orientation scope watch error: %s", exc)
        time.sleep(0.75)


def start_orientation_focus_watch():
    """Start the single application-scope reaper thread (idempotent)."""
    global ORIENTATION_FOCUS_WATCH
    if ORIENTATION_FOCUS_WATCH is not None:
        return
    ORIENTATION_FOCUS_WATCH = threading.Thread(
        target=_orientation_scope_watch_worker,
        name="nuxel-orientation-scope-watch", daemon=True)
    ORIENTATION_FOCUS_WATCH.start()

# Flatpak apps that also have a legacy static launcher entry.  The dynamic
# provider is authoritative: when one is uninstalled its static entry is
# removed, so the launcher never keeps a stale ghost icon.
KNOWN_FLATPAK_IDS = {
    "org.mozilla.firefox", "org.videolan.VLC",
    "org.signal.Signal", "com.stremio.Stremio",
}
FLATPAK_CATEGORY = {
    "org.gnome.Snapshot": "media",
    "org.mozilla.firefox": "tools",
    "org.videolan.VLC": "media",
    "org.signal.Signal": "communication",
    "com.stremio.Stremio": "media",
}

TOKEN_DIR = os.path.join(NUXEL_DATA_DIR, 'http-bridge')
TOKEN_FILE = os.path.join(TOKEN_DIR, 'token')
# PWNAGE-63000: the native PWA host injects a top-frame-only relay that holds
# this per-device secret in a closure.  The Bridge reads the same root-only file.
KEYRING_LAUNCHER_SECRET_FILE = os.environ.get(
    'NUXEL_KEYRING_SECRET_FILE', '/etc/nuxel/keyring-launcher.secret')
KEYRING_LAUNCHER_APPS = {'org.nuxel.Vault', 'org.nuxel.Authenticator', 'org.nuxel.Home'}

# Per-session token registry: token -> {app_id, created, expires}
SESSION_TOKENS = {}
SESSION_TTL_SECONDS = 3600  # 1 hour

MAX_REQUEST_SIZE = 128 * 1024 * 1024  # 128 MB (file writes/recordings are loopback-only)


def _get_token():
    """Get or create the API token based on mode."""
    if HTTP_MODE == 'dev':
        # Dev mode: no shared token is auto-created. Per-session tokens are
        # issued on demand via POST /api/v1/auth/token and validated against
        # the SESSION_TOKENS registry. An existing static token file is still
        # honoured if present (e.g. provisioned for the native launcher).
        if os.path.exists(TOKEN_FILE):
            with open(TOKEN_FILE) as f:
                return f.read().strip()
        return None
    else:
        # Production mode: require existing token file
        if not os.path.exists(TOKEN_FILE):
            logger.critical(
                "Production mode requires existing token file at %s. Exiting.",
                TOKEN_FILE,
            )
            return None
        with open(TOKEN_FILE) as f:
            return f.read().strip()


def _keyring_launcher_secret():
    """Read the per-device launcher secret; None if absent/invalid."""
    try:
        with open(KEYRING_LAUNCHER_SECRET_FILE, 'r') as fh:
            value = fh.read(256).strip()
    except OSError:
        return None
    if len(value) != 64:
        return None
    if any(c not in '0123456789abcdefABCDEF' for c in value):
        return None
    return value


_REGISTRY_APP_ID_CACHE = {"path": None, "ids": set()}


# RPC namespaces that can expose credentials or grant/approve authority.
# These require a launcher-minted token, never a self-bootstrapped claim.
AUTHORITY_RPC_NAMESPACES = {'lock-controls', 'keyring', 'permissions', 'penguru', 'auth'}
AUTHORITY_RPC_VERBS = {'requestcapability', 'revokeall', 'grant', 'decideapproval',
                       'rollbackaction', 'setenabled', 'setmode'}


SOFTWARE_ID = 'org.gnome.Software'
SOFTWARE_ROUTES = frozenset('/api/v1/' + suffix for suffix in (
    'flatpak/install', 'flatpak/uninstall', 'flatpak/job', 'apps/exec'))
FLATPAK_MUTATIONS = ('install', 'update', 'uninstall')
FLATPAK_MANAGERS = ('org.nuxel.Nuxtore', 'org.nuxel.NuxTore', 'org.nuxel.Home',
                   'nuxel-settings', SOFTWARE_ID)


def _start_software(cmd, runtime='/run/nuxel'):
    """Only for the fixed, native Software binary. PID 1 copies the credential
    before exec. The launcher secret and bearer never enter argv or environment.
    """
    if not any(arg.startswith('--uid=') and arg[6:] not in ('', '0', 'root') for arg in cmd):
        raise OSError('Software requires a session user')
    token = str(uuid.uuid4())
    now = time.time()
    for old, session in list(SESSION_TOKENS.items()):
        if session.get('expires', 0) < now:
            SESSION_TOKENS.pop(old, None)
    with tempfile.NamedTemporaryFile(mode='w', dir=runtime) as credential:
        credential.write(token)
        credential.flush()
        SESSION_TOKENS[token] = dict(app_id=SOFTWARE_ID, created=now,
                                     expires=now + SESSION_TTL_SECONDS,
                                     issuer='native-software')
        # --no-block would race unlink of the one-shot credential source.
        args = [cmd[0], '--service-type=exec',
                '--property=LoadCredential=nuxel-software.token:' + credential.name]
        args.extend(arg for arg in cmd[1:] if arg != '--no-block')
        try:
            proc = subprocess.run(args, capture_output=True, timeout=15)
        except (OSError, subprocess.TimeoutExpired):
            SESSION_TOKENS.pop(token, None)
            raise
        if proc.returncode:
            SESSION_TOKENS.pop(token, None)
        return proc


def _flatpak_result(verb, params):
    result = flatpak_provider.handle(verb, params)
    # A queued job may outlive multiple Home refreshes. Invalidate again
    # after verification, including the cached argv of a removed app.
    if isinstance(result, dict) and result.get('success') and (
            verb in FLATPAK_MUTATIONS or
            (verb == 'job' and result.get('state') in ('completed', 'removed', 'done'))):
        _FLATPAK_LIST_CACHE.update(installed=None, at=0.0)
        with _LAUNCH_PLAN_LOCK:
            _LAUNCH_PLAN_CACHE.clear()
    return result


def _is_authority_rpc(body):
    if not isinstance(body, dict):
        return True
    ns = str(body.get('namespace') or '').lower()
    verb = str(body.get('verb') or '').lower()
    if ns == 'flatpak' and verb in FLATPAK_MUTATIONS:
        return True
    return ns in AUTHORITY_RPC_NAMESPACES or verb in AUTHORITY_RPC_VERBS


NATIVE_LAUNCH_APP_IDS = ('org.nuxel.Home',)


def launch_authorized(requester, caller_token, http_mode=None, dev_bypass=False):
    """Only the shell (Honor Home) may hand the host a native binary.

    PWA-bound launcher tokens, self-bootstrapped tokens and shared host tokens
    are each insufficient for native execution.  A PWA may still navigate to
    another PWA through the same identity-bound route.
    """
    if requester not in NATIVE_LAUNCH_APP_IDS:
        return False
    if http_mode == 'dev' and dev_bypass:
        return True
    return (caller_token or {}).get('issuer') == 'nuxel-launcher'


def bridge_launcher_token(app_id, secret_path=None, base=None, timeout=10.0):
    """Exchange this device's launcher secret for an app-bound Bridge token.

    Root-owned native helpers (the PWA host, the security-state publisher) use
    the same endpoint the browser relay uses.  The secret never leaves the
    process; the returned token is scoped to ``app_id`` and still cannot reach
    another app's identity.
    """
    secret_path = secret_path or KEYRING_LAUNCHER_SECRET_FILE
    base = base or "http://127.0.0.1:%d" % HTTP_PORT
    try:
        with open(secret_path) as fh:
            secret = fh.read(256).strip()
    except OSError:
        return None
    if len(secret) != 64:
        return None
    import urllib.request
    body = json.dumps({"app_id": app_id}).encode()
    req = urllib.request.Request(
        base + "/api/v1/auth/app-token", data=body, method="POST",
        headers={"Content-Type": "application/json",
                 "X-Nuxel-Launcher-Secret": secret})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            doc = json.loads(resp.read(65536) or b"{}")
    except Exception:  # noqa: BLE001 - helper reports failure, never invents a token
        return None
    token = doc.get("token")
    return token if isinstance(token, str) and token else None


def _registry_app_ids():
    """Canonical app ids from the shared registry (for token bootstrap checks)."""
    path = globals().get("APP_REGISTRY_PATH")
    cached = globals()["_REGISTRY_APP_ID_CACHE"]
    if cached.get("path") == path:
        return cached.get("ids") or set()
    try:
        with open(path) as fh:
            doc = json.load(fh)
        apps = doc.get("apps") if isinstance(doc, dict) else None
        ids = {a.get("id") for a in apps or [] if isinstance(a, dict) and a.get("id")}
        if not ids:
            ids = set()
    except (OSError, ValueError):
        ids = set()
    cached["path"] = path
    cached["ids"] = ids
    return ids


def _get_cors_origin(origin_header):
    """Return the matching allowed origin if permitted, else None.

    Honors the NUXEL_API_ALLOW_ORIGIN allowlist (comma-separated) as the source
    of truth in both dev and production modes. Never reflects '*' — only an
    explicitly allowed origin is echoed in Access-Control-Allow-Origin. Returns
    None (no CORS header) for any origin not on the allowlist.
    """
    if origin_header and origin_header in ALLOWED_ORIGINS:
        return origin_header
    return None


_CONSENT_PENDING_SCRIPT = (
    "import dbus,json;"
    "b=dbus.SessionBus();"
    "i=dbus.Interface(b.get_object('org.nuxel.PhoshAgent','/org/nuxel/PhoshAgent'),"
    "'org.nuxel.PhoshAgent');"
    "print(str(i.ListPending()))"
)
_CONSENT_RESPOND_SCRIPT = (
    "import dbus,json,sys;"
    "b=dbus.SessionBus();"
    "i=dbus.Interface(b.get_object('org.nuxel.PhoshAgent','/org/nuxel/PhoshAgent'),"
    "'org.nuxel.PhoshAgent');"
    "print(str(i.Respond(sys.argv[1], sys.argv[2])))"
)


def _nfc_store_grants(app_id, verb):
    """True only when the shared store contains an explicit NFC grant."""
    try:
        import nfc_policy  # type: ignore
    except ImportError:
        from importlib import util as _util
        path = "/usr/lib/nuxel/nuxel-nfc/nuxel_nfc/policy.py"
        spec = _util.spec_from_file_location("nuxel_nfc.policy", path)
        if spec is None or spec.loader is None:
            return False
        mod = _util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        nfc_policy = mod
    try:
        verdict = nfc_policy.authorize(app_id, verb)
    except Exception:  # noqa: BLE001 - fail closed
        return False
    return bool(isinstance(verdict, dict) and verdict.get("allowed"))


CAMERA_RECORDINGS = {}


class _ThreadingHTTPServer(ThreadingHTTPServer):
    # Bounded keep-alive; daemon threads so a stuck request cannot block exit.
    daemon_threads = True
    allow_reuse_address = True


class BridgeAPIHandler(BaseHTTPRequestHandler):
    """HTTP handler for the bridge API."""

    # Shared session token
    server_token = None

    def log_request(self, code='-', size='-'):
        # Home polls this read-only journal every second. Retain the full
        # access stream in debug mode and always log HTTP failures.
        if (code == 200 and self.command == 'GET'
                and self.path.partition('?')[0] == '/api/v1/edge-lighting/events'
                and not logger.isEnabledFor(logging.DEBUG)):
            return
        super().log_request(code, size)

    def log_message(self, format, *args):
        """Override to use standard logging."""
        # Media GET requests include expiring app credentials.
        message = re.sub(r'([?&]t=)[^&\s"]+', r'\1[redacted]', format % args)
        logger.info("%s - %s", self.client_address[0], message)

    def _get_json_body(self):
        """Read and parse JSON body with size limit enforcement.

        Returns:
            Parsed JSON dict, or None if error (413/400 already sent).
        """
        content_length = int(self.headers.get('Content-Length', 0))

        # Size cap
        if content_length > MAX_REQUEST_SIZE:
            self._send_json(
                {"error": "Request entity too large", "code": 413},
                status=413,
            )
            return None

        if content_length == 0:
            return {}

        body = self.rfile.read(content_length)

        try:
            return json.loads(body.decode('utf-8'))
        except json.JSONDecodeError as e:
            self._send_json(
                {"error": "Invalid JSON", "code": 400},
                status=400,
            )
            return None

    def _stream_file_range(self, target_path, mime, *, error_for):
        """Stream a regular file with bounded HTTP Range support.

        The file is opened once with O_NOFOLLOW and all response lengths come
        from fstat(fd).  A concurrent delete/replace or symlink swap therefore
        cannot redirect the bytes after the path check, and the read loop is
        capped at 256 KiB per chunk with the exact Content-Length.
        """
        if not target_path:
            self._send_json(error_for('capture not found'), status=404)
            return
        fd = None
        headers_sent = False
        try:
            fd = os.open(os.fspath(target_path),
                         os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
            st = os.fstat(fd)
            if not stat.S_ISREG(st.st_mode):
                raise OSError('not a regular file')
            size = st.st_size
            start, end = 0, size - 1
            status = 200
            rng = self.headers.get('Range') if hasattr(self, 'headers') else None
            if rng and rng.startswith('bytes='):
                spec = rng[6:].split(',', 1)[0].strip()
                a, _, b = spec.partition('-')
                try:
                    if not a and not b:
                        raise ValueError
                    if a:
                        start = int(a)
                        end = int(b) if b else size - 1
                    elif b:
                        start = max(0, size - int(b))
                    if start < 0 or end < start or start >= size:
                        raise ValueError
                    end = min(end, size - 1)
                    status = 206
                except ValueError:
                    try:
                        os.close(fd)
                    finally:
                        fd = None
                    self.send_response(416)
                    self.send_header('Content-Range', 'bytes */%d' % size)
                    self.send_header('Accept-Ranges', 'bytes')
                    self.end_headers()
                    return
            length = end - start + 1 if size else 0
            self.send_response(status)
            self.send_header('Content-Type', mime)
            self.send_header('Content-Length', str(length))
            self.send_header('Accept-Ranges', 'bytes')
            self.send_header('Cache-Control', 'no-store')
            self.send_header('X-Content-Type-Options', 'nosniff')
            origin = self.headers.get('Origin', '') if hasattr(self, 'headers') else ''
            cors_origin = _get_cors_origin(origin if origin else None)
            if cors_origin:
                self.send_header('Access-Control-Allow-Origin', cors_origin)
            if status == 206:
                self.send_header('Content-Range', 'bytes %d-%d/%d' % (start, end, size))
            self.end_headers()
            headers_sent = True
            with os.fdopen(fd, 'rb') as fh:
                fd = None
                if length:
                    fh.seek(start)
                    remaining = length
                    while remaining > 0:
                        chunk = fh.read(min(262144, remaining))
                        if not chunk:
                            break
                        self.wfile.write(chunk)
                        remaining -= len(chunk)
        except OSError as exc:
            if fd is not None:
                try:
                    os.close(fd)
                except OSError:
                    pass
            logger.warning('media stream read failed for %r: %s', target_path, exc)
            if not headers_sent:
                self._send_json(error_for(exc), status=404)

    def _send_storage_file(self, path, mime_hint=None):
        """Stream a real file from the user's home with HTTP Range support."""
        try:
            store = self._app_store()
            target = store.storage_media_file(path)
            if store.files_root.resolve() not in target.resolve().parents:
                self._send_json({'success': False, 'error': 'media path invalid'}, 400)
                return
            guessed = mimetypes.guess_type(target.name)[0] or 'application/octet-stream'
            mime = guessed
            # WebKitGTK on the handset rejects the RFC 2361 audio/vnd.wave
            # alias for <audio> in some builds. Recorder can request the
            # widely accepted audio/wav alias, but only for an actual WAV.
            hint = (mime_hint or '').strip().lower()
            if hint in self._ALLOWED_MIME_HINTS and guessed in (
                    'audio/vnd.wave', 'audio/x-wav', 'audio/wav', 'audio/wave'):
                mime = self._ALLOWED_MIME_HINTS[hint]
        except Exception as exc:
            logger.warning('storage file read failed for %r: %s', path, exc)
            self._send_json({'success': False, 'error': str(exc)}, 404)
            return
        self._stream_file_range(
            target, mime,
            error_for=lambda exc: {'success': False, 'error': str(exc)})

    _ALLOWED_MIME_HINTS = {
        'audio/wav': 'audio/wav', 'audio/wave': 'audio/wav',
        'audio/x-wav': 'audio/wav', 'audio/vnd.wave': 'audio/wav',
    }
    _RECORDER_MEDIA_EXTENSIONS = {".wav", ".wave"}

    def _authorize_recorder_media(self, path):
        """Serve a Recorder-owned WAV to the bound Recorder PWA only.

        The normal storage endpoint is intentionally Gallery-scoped.  Recorder
        records and plays its own VoiceRecordings files, so this narrow route
        requires (1) a live app-bound token for org.nuxel.Recorder and (2) a
        media path under the session user's VoiceRecordings folder.  The same
        traversal-safe store resolves the path; no static token or loopback
        bypass can reach this route.
        """
        session = self._session_token()
        if not session or session.get('app_id') != 'org.nuxel.Recorder':
            self._send_json({'success': False, 'error': 'recorder_identity_required'}, 403)
            return False
        if self._bind_identity('org.nuxel.Recorder') is not None:
            self._send_json({'success': False, 'error': 'recorder_identity_invalid'}, 403)
            return False
        # The Recorder is a first-party app whose own voice files are the
        # only thing this route may serve.  Check the declared storage role
        # before touching the filesystem.
        entry, _ = self._lookup_registry_app('org.nuxel.Recorder')
        declared = entry.get('capabilities', []) if isinstance(entry, dict) else []
        if 'storage:persistent' not in declared:
            self._send_json({'success': False, 'error': 'recorder_permission_denied'}, 403)
            return False
        try:
            root = self._app_store().files_root.resolve()
            target = (root / str(path or '').lstrip('/')).resolve(strict=True)
            if root not in target.parents:
                self._send_json({'success': False, 'error': 'recorder_media_forbidden'}, 403)
                return False
            if not target.is_relative_to(root / 'VoiceRecordings'):
                self._send_json({'success': False, 'error': 'recorder_media_forbidden'}, 403)
                return False
            if target.suffix.lower() not in self._RECORDER_MEDIA_EXTENSIONS:
                self._send_json({'success': False, 'error': 'recorder_media_type_required'}, 403)
                return False
        except Exception:
            self._send_json({'success': False, 'error': 'media path invalid'}, 400)
            return False
        return True

    def _stream_media_file(self, target_path, mime):
        """Send a Camera-store media file with HTTP Range support."""
        self._stream_file_range(
            target_path, mime,
            error_for=lambda exc: {'success': False, 'error': 'capture not found'})

    def _query_session_token(self):
        """Live per-session token supplied as ?t= (for <img>/<video> loads).

        A media element cannot send an Authorization header, and WebKitGTK
        stalls a <video> fed from a blob: URL (readyState 0, no error), so the
        Gallery's video viewer streams the authenticated bytes directly from
        the same-origin bridge proxy with the app-bound page token in ?t= —
        the same one-purpose credential the Camera Web viewfinder uses.  The
        token is still a real per-session app-bound token with its own
        expiry; nothing static or anonymous is accepted.
        """
        try:
            qs = parse_qs(urlparse(self.path).query)
        except Exception:
            return None
        qt = (qs.get('t') or [''])[0]
        if not qt:
            return None
        session = SESSION_TOKENS.get(qt)
        if session is None:
            return None
        if session.get('expires', 0) < time.time():
            SESSION_TOKENS.pop(qt, None)
            return None
        return session

    def _authorize_gallery_media(self, require_launcher=False):
        """Media bytes require bound Gallery identity and a declared storage role."""
        from_query = False
        session = self._session_token()
        if session is None:
            session = self._query_session_token()
            from_query = session is not None
        if not session or session.get('app_id') != 'org.nuxel.Photos':
            self._send_json({'success': False, 'error': 'gallery_identity_required'}, 403)
            return False
        if require_launcher and session.get('issuer') != 'nuxel-launcher':
            self._send_json({'success': False, 'error': 'gallery_launcher_required'}, 403)
            return False
        if from_query:
            # A <video>/<img> load cannot send a header: prove the app identity
            # against the same resolved app-bound session document.
            if _keyring_api is None or _keyring_api.bind_request_identity(session, 'org.nuxel.Photos') is not None:
                self._send_json({'success': False, 'error': 'gallery_identity_invalid'}, 403)
                return False
        elif self._bind_identity('org.nuxel.Photos') is not None:
            self._send_json({'success': False, 'error': 'gallery_identity_invalid'}, 403)
            return False
        entry, _ = self._lookup_registry_app('org.nuxel.Photos')
        declared = entry.get('capabilities', []) if isinstance(entry, dict) else []
        if 'storage:persistent' not in declared:
            self._send_json({'success': False, 'error': 'gallery_permission_denied'}, 403)
            return False
        return True

    def _gallery_camera_store(self):
        import media_store
        return media_store.MediaStore(os.environ.get('NUXEL_MEDIA_DIR', '/var/lib/nuxel/media'))

    def _send_gallery_camera_list(self):
        try:
            rows = self._gallery_camera_store().list()
            self._send_json({'success': True, 'captures': rows, 'count': len(rows)})
        except Exception as exc:
            logger.warning('gallery camera list failed: %s', exc)
            self._send_json({'success': False, 'error': 'camera media unavailable'}, 503)

    def _send_gallery_camera_thumbnail(self, capture_id):
        """Bound 320px JPEG thumbnail of a finalized Camera-store photo or video."""
        if not capture_id or '/' in capture_id or '\\' in capture_id or '..' in capture_id:
            self._send_json({'success': False, 'error': 'invalid capture id'}, 400)
            return
        try:
            rec = self._gallery_camera_store().lookup(capture_id)
        except Exception:
            rec = None
        if rec is None:
            self._send_json({'success': False, 'error': 'capture not found'}, 404)
            return
        kind = rec.get('kind')
        if kind not in ('video', 'photo'):
            self._send_json({'success': False, 'error': 'video or photo required'}, 400)
            return
        try:
            # The thumbnail helper only accepts files inside the session
            # Files root; camera media lives under /var/lib/nuxel/media.  Use
            # an ffmpeg extraction against the exact already-resolved path,
            # bounded and result-cached, rather than widening the Files-root
            # path contract.  Photos skip the "-ss 1" seek (a still has no
            # timeline); both produce a bounded 320px JPEG so a Gallery grid
            # never decodes a full-resolution capture per cell.
            store = self._app_store()
            key = pwa_store.thumbnail_cache_key(rec['path'], tag='camera-' + kind)
            cache_dir = store.thumbnail_root / ('camera-video' if kind == 'video' else 'camera-photo')
            os.makedirs(cache_dir, mode=0o700, exist_ok=True)
            try: os.chmod(cache_dir, 0o700)
            except OSError: pass
            out = cache_dir / (key + '.jpg')
            if not pwa_store.valid_jpeg(out):
                out.unlink(missing_ok=True)
                with pwa_store.thumbnail_generation_lock(key):
                    if not pwa_store.valid_jpeg(out):
                        tmp = pwa_store.thumbnail_tmp_path(out)
                        try:
                            cmd = ['ffmpeg', '-hide_banner', '-loglevel', 'error', '-nostdin']
                            if kind == 'video':
                                cmd += ['-ss', '1']
                            cmd += ['-i', rec['path'], '-frames:v', '1',
                                    '-vf', 'scale=320:-2', '-y', str(tmp)]
                            r = subprocess.run(cmd, capture_output=True, timeout=20, shell=False)
                            if r.returncode != 0 or not pwa_store.valid_jpeg(tmp):
                                raise RuntimeError('ffmpeg thumbnail failed')
                            os.chmod(tmp, 0o600)
                            os.replace(tmp, out)
                        finally:
                            tmp.unlink(missing_ok=True)
                        store.prune_thumbnail_cache(keep=out)
            if not pwa_store.valid_jpeg(out):
                raise RuntimeError('thumbnail unavailable')
            try: os.chmod(out, 0o600)
            except OSError: pass
            data = out.read_bytes()
            mime = 'image/jpeg'
        except Exception as exc:
            self._send_json({'success': False, 'error': 'thumbnail unavailable',
                             'detail': str(exc)[:160]}, 404)
            return
        self._send_bytes(data, mime, cache='private, max-age=86400')

    def _send_gallery_camera_media(self, capture_id):
        # MediaStore resolves only an exact id returned by its bounded scan;
        # the caller never supplies a filesystem path.
        if not capture_id or '/' in capture_id or '\\' in capture_id or '..' in capture_id:
            self._send_json({'success': False, 'error': 'invalid capture id'}, 400)
            return
        try:
            rec = self._gallery_camera_store().lookup(capture_id)
        except Exception as exc:
            logger.warning('gallery camera read failed: %s', exc)
            rec = None
        if rec is None:
            self._send_json({'success': False, 'error': 'capture not found'}, 404)
            return
        mime = rec.get('mime') or mimetypes.guess_type(rec['name'])[0] or 'application/octet-stream'
        # Stream the finalized file straight from disk with HTTP Range support
        # (never buffers a whole video in memory).  WebKitGTK's GStreamer video
        # player issues Range requests while playing/seeking; answering them
        # with a plain 200 broke playback partway through.
        self._stream_media_file(rec.get('path'), mime)

    # One Camera Web viewfinder at a time.  WebKitGTK does not abort an
    # in-flight multipart <img> load when the page replaces src, so a
    # re-subscribing viewfinder must retire the previous helper here or the
    # old PipeWire consumer + JPEG encoder would keep running forever.
    _CAM_LIVE_LOCK = threading.Lock()
    _CAM_LIVE_HELPERS = []  # (process, authenticated app id)

    def _retire_camera_live_helpers(self, app_id=None):
        with self._CAM_LIVE_LOCK:
            old = [(proc, owner) for proc, owner in self._CAM_LIVE_HELPERS
                   if app_id is None or owner == app_id]
            self._CAM_LIVE_HELPERS[:] = [(proc, owner) for proc, owner in self._CAM_LIVE_HELPERS
                                        if app_id is not None and owner != app_id]
        for proc, _owner in old:
            try:
                if proc.poll() is None:
                    proc.terminate()
            except (OSError, ValueError):
                pass
        return len(old)

    def _retire_home_camera_preview(self):
        # Home is the authority for backgrounding an iframe. WebKitGTK can
        # retain its multipart <img> request after the page removes src, so
        # the parent retires only Camera Web's helper on that transition.
        body = self._get_json_body()
        if body is None:
            return
        session = self._session_token()
        if not session or session.get('app_id') != 'org.nuxel.Home' \
                or session.get('issuer') != 'nuxel-launcher' \
                or body.get('app_id') != 'org.nuxel.Home':
            self._send_json({'success': False, 'error': 'launcher_token_required'}, 403)
            return
        retired = self._retire_camera_live_helpers('org.nuxel.CameraPWA')
        self._send_json({'success': True, 'retired': retired})

    def _camera_preview_allowed(self, app_id):
        grant = self._call_bridge('CheckPermission', app_id, 'camera:capture')
        if not isinstance(grant, dict) or grant.get('granted') is not True:
            return False
        status = self._call_bridge('CameraStatus', app_id)
        return (isinstance(status, dict) and status.get('success') is True
                and status.get('camera_present') is True
                and status.get('privacy_blocked') is False)

    def _send_camera_live_stream(self):
        """Mission 14 live preview: MJPEG multipart/x-mixed-replace streamed
        from the provider's real processed PipeWire source.

        Authentication stays app-bound: only a per-session token issued to a
        registered app may open the stream (the PWA client sends its own
        bearer; there is no anonymous or query-string path).  The privacy gate
        and hardware presence are re-checked at connect time, so a revoked
        camera or an idle provider fails closed instead of streaming stale or
        synthetic frames.  One bounded helper process consumes the PipeWire
        node per request and dies with the client.
        """
        session = self._session_token()
        if not session:
            # The Camera Web preview renders this stream in a plain <img>, which
            # cannot send an Authorization header.  Accept the very same per-
            # session app-bound bearer document via a one-purpose query param —
            # still authenticated and app-bound, never anonymous, never static.
            qs = parse_qs(urlparse(self.path).query)
            qt = (qs.get('t') or [''])[0]
            if qt:
                session = SESSION_TOKENS.get(qt)
                if session is not None and session.get('expires', 0) < time.time():
                    SESSION_TOKENS.pop(qt, None)
                    session = None
        if not session:
            self._send_json({'success': False, 'error': 'app_token_required',
                             'detail': 'an app-bound session token is required'}, 403)
            return
        app_id = session.get('app_id') or ''
        # Per-app permission: a revoked/denied camera grant must stop the
        # MJPEG viewfinder too (the global privacy switch alone is not the
        # app-level consent).  The D-Bus bridge is authoritative for the
        # capability; fail closed when the check is unavailable.
        cam_grant = self._call_bridge('CheckPermission', app_id, 'camera:capture')
        if not (isinstance(cam_grant, dict) and cam_grant.get('granted') is True):
            self._send_json({'success': False, 'error': 'CAMERA_PERMISSION_DENIED'}, 403)
            return
        status = self._call_bridge('CameraStatus', app_id)
        if not isinstance(status, dict) or not status.get('success'):
            self._send_json({'success': False, 'error': 'camera_status_unavailable',
                             'detail': str(status)[:200]}, 503)
            return
        if not status.get('camera_present'):
            self._send_json({'success': False, 'error': 'NO_CAMERA'}, 503)
            return
        if status.get('privacy_blocked') is not False:
            self._send_json({'success': False, 'error': 'CAMERA_PRIVACY_BLOCKED'}, 403)
            return
        node = status.get('verified_node') or 'org.nuxel.Camera.main'
        helper = os.environ.get(
            'NUXEL_CAMERA_PREVIEW_HELPER',
            '/usr/libexec/nuxel/nuxel-camera-preview-stream.py')
        if not os.path.exists(helper):
            self._send_json({'success': False, 'error': 'preview_helper_missing'}, 503)
            return
        env = dict(os.environ)
        env.setdefault('PIPEWIRE_RUNTIME_DIR', '/run/nuxel-wayland')
        # Retire any prior viewfinder helper: WebKit keeps the previous img
        # load alive after src is replaced, so only the newest consumer is real.
        self._retire_camera_live_helpers()
        try:
            proc = subprocess.Popen(
                [sys.executable, helper, '--node', node, '--max-seconds', '900'],
                stdout=subprocess.PIPE, bufsize=0, env=env,
                stderr=subprocess.DEVNULL)
        except OSError as exc:
            self._send_json({'success': False, 'error': 'preview_spawn_failed',
                             'detail': str(exc)[:200]}, 500)
            return
        with self._CAM_LIVE_LOCK:
            self._CAM_LIVE_HELPERS.append((proc, app_id))
        self.send_response(200)
        self.send_header('Content-Type',
                         'multipart/x-mixed-replace; boundary=nxframe')
        self.send_header('Cache-Control', 'no-store')
        self.send_header('Pragma', 'no-cache')
        origin = self.headers.get('Origin', '')
        cors_origin = _get_cors_origin(origin if origin else None)
        if cors_origin:
            self.send_header('Access-Control-Allow-Origin', cors_origin)
        self.end_headers()
        try:
            # A viewfinder can outlive the original grant. Bound the wait
            # even when the producer stalls so revocation retires it too.
            import select
            deadline = time.monotonic() + 900
            recheck = time.monotonic() + 0.5
            while time.monotonic() < deadline:
                ready, _, _ = select.select([proc.stdout], [], [], 0.25)
                if time.monotonic() >= recheck:
                    if not self._camera_preview_allowed(app_id):
                        break
                    recheck = time.monotonic() + 0.5
                if ready:
                    chunk = proc.stdout.read(65536)
                    if not chunk:
                        break
                    self.wfile.write(chunk)
            try:
                self.wfile.flush()
            except (BrokenPipeError, ConnectionResetError):
                pass
        except (BrokenPipeError, ConnectionResetError, OSError):
            pass
        finally:
            with self._CAM_LIVE_LOCK:
                try:
                    self._CAM_LIVE_HELPERS.remove((proc, app_id))
                except ValueError:
                    pass
            try:
                proc.stdout.close()
            except OSError:
                pass
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    proc.kill()

    # ---- Mission 15: durable, permission-bound video recording -----------
    # The webview cannot use WebKit MediaRecorder for the physical PipeWire
    # camera: its camera path is the authenticated MJPEG preview, while the
    # actual camera/audio capture runs in the same root GStreamer helper as
    # preview.  The state is process-local, keyed by the authenticated app and
    # recording_id, and a .part file is never returned by Gallery.
    _CAM_REC_LOCK = threading.Lock()
    _CAM_REC_ACTIVE = set()

    def _camera_rec_identity(self, *, media=False):
        session = self._session_token()
        if media and not self.headers.get("Authorization"):
            session = self._query_session_token()
        if not session:
            return None, None, "app_token_required"
        app_id = session.get("app_id") or ""
        if app_id not in ("org.nuxel.CameraPWA", "org.nuxel.CameraNative"):
            return None, None, "camera_app_identity_required"
        return app_id, session, None

    def _camera_rec_dir(self):
        root = os.environ.get("NUXEL_MEDIA_DIR", "/var/lib/nuxel/media")
        return os.path.join(root, "videos", "Nuxel Camera")

    def _get_camera_rec_spec(self, role):
        """Reuse preference store + shared allowlist to bind a recording."""
        repo = os.environ.get("NUXEL_CAMERA_REPO") or os.path.abspath(
            os.path.join(os.path.dirname(__file__), "..", "..", ".."))
        for sub in ("shell/nuxel-camera-portal", "shell/nuxel-camera-native"):
            cand = os.path.join(repo, sub)
            if os.path.isdir(cand) and cand not in sys.path:
                sys.path.insert(0, cand)
        from nuxel_camera_caps import load_model
        cap_row = None
        for cap in ("/usr/share/nuxel/camera/capability-model.json",
                    "/etc/nuxel/camera/capability-model.json"):
            try:
                with open(cap) as fh:
                    cap_row = json.load(fh)
                break
            except (OSError, ValueError):
                pass
        model_path = os.environ.get("NUXEL_CAMERA_CAPABILITY_MODEL") or (
            "/usr/share/nuxel/camera/capability-model.json" if cap_row else
            "/etc/nuxel/camera/capability-model.json")
        model = load_model(model_path)
        # The HTTP recorder only has a live role/status proof, not the GTK
        # option selector state.  The role's pinned production default is the
        # only current M23-safe recording configuration; an explicitly qualified
        # mode requires a future matching status.mode_id bridge contract.
        defs = {
            "rear_main": "2L4-A05", "rear_wide": "3P9-A10", "rear_tele": "3M3-A05",
            "front_main": "3J1-A14", "front_aux": "4HA-A00",
        }
        mode_id = defs.get(role)
        row = model.mode(mode_id)
        if (row.get("role") != role or not row.get("production_exposed") or
                (row.get("capabilities") or {}).get("video") is not True):
            raise ValueError("recording mode is not production-selectable for %s" % role)
        return {"role": role, "mode_id": mode_id, "native_fps": row.get("native_sensor_fps"),
                "processed_fps": row.get("native_sensor_fps")}

    def _camera_record_flip(self, app_id, role):
        prefs = self._call_bridge("CameraGetPreferences", app_id)
        if not isinstance(prefs, dict) or prefs.get("success") is not True:
            raise ValueError("camera preferences unavailable")
        cameras = prefs.get("cameras")
        row = cameras.get(role) if isinstance(cameras, dict) else None
        wanted = row.get("mirror_video") if isinstance(row, dict) else None
        if not isinstance(wanted, bool):
            raise ValueError("missing video mirror setting")
        return wanted

    def _camera_rec_source(self, app_id):
        # Per-app camera consent: a revoked/denied camera grant must refuse a
        # new recording too, not just the global privacy switch.
        cam_grant = self._call_bridge("CheckPermission", app_id, "camera:capture")
        if not (isinstance(cam_grant, dict) and cam_grant.get("granted") is True):
            return None, cam_grant, "CAMERA_PERMISSION_DENIED"
        status = self._call_bridge("CameraStatus", app_id)
        if not isinstance(status, dict) or not status.get("success"):
            return None, status, "camera_status_unavailable"
        if status.get("camera_present") is not True:
            return None, status, "NO_CAMERA"
        if status.get("privacy_blocked") is not False:
            return None, status, "CAMERA_PRIVACY_BLOCKED"
        mic = self._call_bridge("CameraRecordingSource", app_id)
        if not isinstance(mic, dict) or mic.get("success") is not True or not mic.get("device"):
            return None, status, "MICROPHONE_BLOCKED"
        device = str(mic.get("device"))
        if not device or device.endswith(".monitor"):
            return None, status, "MICROPHONE_BLOCKED"
        return device, status, None

    def _camera_record_start(self):
        app_id, _session, err = self._camera_rec_identity()
        if err:
            self._send_json({"success": False, "error": err}, 403)
            return
        body = self._get_json_body()
        if body is None:
            return
        if body.get("app_id") not in (None, app_id):
            self._send_json({"success": False, "error": "identity_mismatch"}, 403)
            return
        device, status, err = self._camera_rec_source(app_id)
        if err:
            code = 403 if err in ("CAMERA_PRIVACY_BLOCKED", "MICROPHONE_BLOCKED",
                                 "CAMERA_PERMISSION_DENIED") else 503
            self._send_json({"success": False, "error": err}, code)
            return
        # Recording owns the configured lens/config.  Refuse a stale start if
        # the caller names a conflicting role or preview mode, and never let
        # another consumer alter the mode while recording is active.
        try:
            spec = self._get_camera_rec_spec(status.get("role"))
            flip_record = self._camera_record_flip(app_id, spec["role"])
        except (OSError, ValueError, TypeError) as exc:
            self._send_json({"success": False, "error": "camera_configuration_invalid",
                             "detail": str(exc)[:160]}, 409)
            return
        if body.get("role") and body.get("role") != status.get("role"):
            self._send_json({"success": False, "error": "camera_role_mismatch"}, 409)
            return
        if status.get("mode_id") and status.get("mode_id") != spec.get("mode_id"):
            self._send_json({"success": False, "error": "camera_mode_mismatch"}, 409)
            return
        if body.get("mode_id") and body.get("mode_id") != spec.get("mode_id"):
            self._send_json({"success": False, "error": "camera_mode_mismatch"}, 409)
            return
        with self._CAM_REC_LOCK:
            if any(m.get("state") == "recording"
                   for m in CAMERA_RECORDINGS.values()):
                self._send_json({"success": False, "error": "camera_recording_busy"}, 409)
                return
        # A Camera app may have one physical capture at a time; the earlier
        # global check also rejects a second app from recording into the
        # shared PipeWire source while mode/role ownership is changing.
        # Add this app to the active set while holding the same lock.
        with self._CAM_REC_LOCK:
            if app_id in self._CAM_REC_ACTIVE:
                self._send_json({"success": False, "error": "recording_already_active"}, 409)
                return
            self._CAM_REC_ACTIVE.add(app_id)
        import uuid
        rec_id = uuid.uuid4().hex
        os.makedirs(self._camera_rec_dir(), mode=0o750, exist_ok=True)
        final_base = os.path.join(self._camera_rec_dir(), "nuxel-" + time.strftime("%Y%m%dT%H%M%SZ", time.gmtime()) + "-" + rec_id[:10] + ".webm")
        part = final_base + ".part"
        # Mission 15: the HTTP bridge runs with ProtectSystem=strict and
        # ReadWritePaths=/run/nuxel (not the bare /run), so the bounded
        # FIFO/MJPEG control files must live under that writable tree.
        control_dir = "/run/nuxel/camera-record"
        os.makedirs(control_dir, mode=0o700, exist_ok=True)
        stream_path = os.path.join(control_dir, rec_id + ".mjpeg")
        try:
            open(stream_path, "wb").close()
            os.chmod(stream_path, 0o600)
        except OSError:
            pass
        fifo = os.path.join(control_dir, rec_id + ".fifo")
        try:
            os.mkfifo(fifo, 0o600)
        except FileExistsError:
            pass
        helper = os.environ.get("NUXEL_CAMERA_PREVIEW_HELPER", "/usr/libexec/nuxel/nuxel-camera-preview-stream.py")
        node = status.get("verified_node") or "org.nuxel.Camera.main"
        env = dict(os.environ)
        env["PIPEWIRE_RUNTIME_DIR"] = "/run/nuxel-wayland"
        env["XDG_RUNTIME_DIR"] = "/run/nuxel-wayland"
        env["DBUS_SESSION_BUS_ADDRESS"] = "unix:path=/run/nuxel-wayland/bus"
        try:
            proc = subprocess.Popen(
                [sys.executable, helper, "--node", node, "--record-path", part,
                 "--mic-device", device, "--max-seconds", "300",
                 "--control-fifo", fifo, "--stream-path", stream_path]
                + (["--flip-record"] if flip_record else []),
                stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, env=env,
                start_new_session=True, text=False)
        except OSError as exc:
            with self._CAM_REC_LOCK:
                self._CAM_REC_ACTIVE.discard(app_id)
            self._send_json({"success": False, "error": "recorder_spawn_failed", "detail": str(exc)[:200]}, 500)
            return
        meta = {"id": rec_id, "app_id": app_id, "part": part, "final": final_base,
                "fifo": fifo, "stream": stream_path, "proc": proc, "device": device,
                "role": status.get("role"), "mode_id": spec.get("mode_id"),
                "native_fps": spec.get("native_fps"), "processed_fps": spec.get("processed_fps"),
                # This is the recorder's source-grid guess until ffprobe
                # observes the delivered stream during finalization.
                "width": 1920,
                "height": 1080,
                "started": time.monotonic(), "state": "recording", "error": None}
        with self._CAM_REC_LOCK:
            CAMERA_RECORDINGS[rec_id] = meta
        # WebKit can retain the previous multipart request after src
        # removal. The recorder now provides this app's preview directly.
        self._retire_camera_live_helpers(app_id)
        # The webview can stall, disappear or stop polling while the helper
        # still owns live camera and microphone streams.
        threading.Thread(target=self._watch_camera_recording, args=(meta,),
                         name="camera-consent", daemon=True).start()
        self._send_json({"success": True, "recording_id": rec_id, "role": meta["role"],
                         "width": meta["width"], "height": meta["height"],
                         "device": device, "state": "recording"})

    def _recording_allowed(self, meta):
        try:
            device, status, error = self._camera_rec_source(meta["app_id"])
            return (not error and device == meta["device"]
                    and status.get("role") == meta["role"])
        except Exception:
            logger.exception("Cannot confirm camera recording consent")
            return False

    def _watch_camera_recording(self, meta):
        proc = meta["proc"]
        while meta["state"] == "recording":
            try:
                result = proc.wait(timeout=1)
                # The helper and the UI both time out at five minutes. Give
                # the UI time to claim a clean EOS before retiring the part.
                if result == 0 and time.monotonic() - meta["started"] >= 299:
                    for _ in range(15):
                        if meta["state"] != "recording":
                            return
                        if not self._recording_allowed(meta):
                            break
                        time.sleep(1)
            except subprocess.TimeoutExpired:
                if self._recording_allowed(meta):
                    continue
            # Claim cleanup only if a normal stop hasn't taken ownership.
            with self._CAM_REC_LOCK:
                if meta["state"] != "recording":
                    return
                meta.update(state="discarded", error="recording_interrupted")
            try:
                if proc.poll() is None:
                    proc.terminate()
                    try:
                        proc.wait(timeout=2)
                    except subprocess.TimeoutExpired:
                        proc.kill()
                        proc.wait(timeout=2)
            finally:
                for key in ("part", "fifo", "stream"):
                    try:
                        os.unlink(meta[key])
                    except FileNotFoundError:
                        pass
                    except OSError:
                        logger.exception("Cannot retire recording %s", key)
                with self._CAM_REC_LOCK:
                    self._CAM_REC_ACTIVE.discard(meta["app_id"])
            return

    def _camera_record_common(self):
        app_id, _session, err = self._camera_rec_identity()
        if err:
            self._send_json({"success": False, "error": err}, 403)
            return None, None
        body = self._get_json_body()
        if body is None:
            return None, None
        rec_id = str(body.get("recording_id") or "")
        if not re.match(r"^[a-f0-9]{32}$", rec_id):
            self._send_json({"success": False, "error": "invalid_recording_id"}, 400)
            return None, None
        meta = CAMERA_RECORDINGS.get(rec_id)
        if not meta or meta.get("app_id") != app_id:
            self._send_json({"success": False, "error": "recording_not_found"}, 404)
            return None, None
        return body, meta

    def _camera_record_stop(self):
        body, meta = self._camera_record_common()
        if meta is None:
            return
        discard = bool(body.get("discard"))
        with self._CAM_REC_LOCK:
            state = meta["state"]
            if state == "recording":
                meta["state"] = "finalizing"
        if state != "recording":
            self._send_json({"success": state in ("finalizing", "completed"),
                             "recording_id": meta["id"], "state": state,
                             "capture": meta.get("capture"), "error": meta.get("error")})
            return
        try:
            fd = os.open(meta["fifo"], os.O_WRONLY | os.O_NONBLOCK)
            try:
                os.write(fd, b"S")
            finally:
                os.close(fd)
        except OSError:
            # If the FIFO has no reader yet, terminate the helper and let its
            # finally block finalize the container on EOS before publishing.
            try:
                meta["proc"].terminate()
            except Exception:
                pass
        # Wait for the GStreamer helper to flush EOS and the MP4 muxer to write
        # the moov atom.  The .part path is never visible to Gallery.
        try:
            meta["proc"].wait(timeout=12)
        except subprocess.TimeoutExpired:
            meta["proc"].kill()
            try:
                meta["proc"].wait(timeout=2)
            except Exception:
                pass
            meta["state"] = "failed"
            meta["error"] = "recorder_finalize_timeout"
        # Always permit shutdown. Reauthorize publication after the
        # recorder has actually released the devices.
        if not discard and not self._recording_allowed(meta):
            discard = True
            meta["error"] = "recording_permission_lost"
        if discard:
            meta["state"] = "discarded"
            try:
                if os.path.exists(meta["part"]):
                    os.unlink(meta["part"])
            except OSError:
                pass
        elif meta.get("state") != "failed" and os.path.isfile(meta["part"]) and os.path.getsize(meta["part"]) > 0:
            final = meta["final"]
            os.replace(meta["part"], final)
            meta["state"] = "completed"
            duration = round(max(0.0, time.monotonic() - meta["started"]), 3)
            width, height = meta["width"], meta["height"]
            # The delivered geometry is whatever the provider's calibrated
            # pipeline actually encoded (rear roles are rotated to portrait on
            # this handset too).  Read it from the finalized MP4, bounded.
            try:
                probe = subprocess.run(
                    ["ffprobe", "-v", "error", "-select_streams", "v:0",
                     "-show_entries", "stream=width,height,codec_name:format=duration",
                     "-of", "csv=p=0", final],
                    capture_output=True, text=True, timeout=10)
                lines = [ln.strip() for ln in (probe.stdout or "").splitlines() if ln.strip()]
                for ln in lines:
                    parts = ln.split(",")
                    if len(parts) >= 2 and parts[0].isdigit() and parts[1].isdigit():
                        width, height = int(parts[0]), int(parts[1])
                    elif len(parts) == 1:
                        try:
                            duration = round(float(parts[0]), 3)
                        except ValueError:
                            pass
            except (OSError, subprocess.SubprocessError, ValueError):
                pass
            orientation = "portrait" if height >= width else "landscape"
            meta["width"], meta["height"] = width, height
            meta["capture"] = {"id": os.path.basename(final), "name": os.path.basename(final),
                               "path": final, "size": os.path.getsize(final),
                               "mime": "video/webm", "width": width, "height": height,
                               "camera": meta["role"], "orientation": orientation,
                               "duration": duration}
            self._call_bridge("CameraCaptureMeta", meta["app_id"], meta["capture"]["id"],
                              str(width), str(height), orientation,
                              str(meta["role"]), str(duration))
        else:
            meta["state"] = "failed"
            meta.setdefault("error", "recording_empty_or_unfinalized")
        for control_path in (meta.get("fifo"), meta.get("stream")):
            try:
                if control_path:
                    os.unlink(control_path)
            except OSError:
                pass
        with self._CAM_REC_LOCK:
            self._CAM_REC_ACTIVE.discard(meta["app_id"])
        self._send_json({"success": meta["state"] == "completed", "recording_id": meta["id"],
                         "state": meta["state"], "discarded": discard,
                         "capture": meta.get("capture"), "error": meta.get("error")})

    def _camera_record_status(self):
        _body, meta = self._camera_record_common()
        if meta is None:
            return
        self._send_json({"success": True, "recording_id": meta["id"], "state": meta["state"],
                         "duration": round(max(0.0, time.monotonic() - meta["started"]), 3),
                         "capture": meta.get("capture"), "error": meta.get("error")})

    def _camera_record_stream(self, rec_id):
        """Authenticated MJPEG preview from this app's active recorder."""
        app_id, _session, err = self._camera_rec_identity(media=True)
        if err:
            self._send_json({"success": False, "error": err}, 403)
            return
        meta = CAMERA_RECORDINGS.get(rec_id or "")
        if not meta or meta.get("app_id") != app_id or meta.get("state") != "recording":
            self._send_json({"success": False, "error": "recording_not_active"}, 404)
            return
        if not self._recording_allowed(meta):
            self._send_json({"success": False, "error": "recording_permission_lost"}, 403)
            return
        stream_path = meta.get("stream")
        if not stream_path:
            self._send_json({"success": False, "error": "recording_preview_unavailable"}, 409)
            return
        try:
            self.send_response(200)
            self.send_header('Content-Type', 'multipart/x-mixed-replace; boundary=nxframe')
            self.send_header('Cache-Control', 'no-store')
            self.send_header('Pragma', 'no-cache')
            self.end_headers()
            deadline = time.monotonic() + 345
            pos = 0
            while time.monotonic() < deadline and meta.get("state") == "recording":
                chunk = b''
                try:
                    size = os.path.getsize(stream_path)
                    if size < pos:
                        # the helper bounds the preview file by rewriting it
                        pos = 0
                    if size > pos:
                        with open(stream_path, 'rb') as fh:
                            fh.seek(pos)
                            chunk = fh.read(1 << 16)
                        pos += len(chunk)
                except OSError:
                    chunk = b''
                if chunk:
                    self.wfile.write(chunk)
                    self.wfile.flush()
                else:
                    time.sleep(0.03)
        except (BrokenPipeError, ConnectionResetError, OSError):
            pass


    def _send_storage_thumbnail(self, path):
        """Serve a bounded, cached JPEG still for Gallery cells.

        Video cells get a decoded poster frame; still cells get a downscaled
        JPEG so the grid never decodes a full-resolution photo per cell.  If no
        still decoder is installed, the verified original image is served as
        the last-resort tile (the grid still shows the photo).  Path
        validation, traversal/symlink rejection and decode timeouts live in
        PwaStore, the single decoder entry point.
        """
        if not path:
            self._send_json({'success': False, 'error': 'path required'}, 400)
            return
        try:
            store = self._app_store()
            if path.lower().endswith(tuple(store.IMAGE_EXTS)):
                # Still image: bounded downscale, never the full-res source
                # unless no decoder is installed (allow_source fallback).
                thumb, mime = store.still_thumbnail_file(path, allow_source=True)
            else:
                thumb, mime = store.thumbnail_file(path)
            data = thumb.read_bytes()
        except StoreError as exc:
            self._send_json({'success': False, 'error': str(exc),
                             'error_code': 'THUMBNAIL_UNAVAILABLE'}, 404)
            return
        except Exception as exc:  # noqa: BLE001
            logger.warning('thumbnail failed for %r: %s', path, exc)
            self._send_json({'success': False, 'error': 'thumbnail unavailable'}, 500)
            return
        self.send_response(200)
        self.send_header('Content-Type', mime)
        self.send_header('Content-Length', str(len(data)))
        self.send_header('Cache-Control', 'private, max-age=86400')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.end_headers()
        try:
            self.wfile.write(data)
        except OSError:
            pass

    def _send_json(self, data, status=200):
        response = json.dumps(data).encode('utf-8')
        self.send_response(status)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(response)))

        # CORS — reflect only explicitly allowed origins (never '*').
        origin = self.headers.get('Origin', '')
        cors_origin = _get_cors_origin(origin if origin else None)
        if cors_origin:
            self.send_header('Access-Control-Allow-Origin', cors_origin)

        self.end_headers()
        self.wfile.write(response)

    def _send_bytes(self, data, content_type='application/octet-stream', status=200,
                    cache='no-store'):
        """Send a bounded binary response (Flatpak icons only in this revision)."""
        self.send_response(status)
        self.send_header('Content-Type', content_type)
        self.send_header('Content-Length', str(len(data)))
        self.send_header('Cache-Control', cache)
        origin = self.headers.get('Origin', '')
        cors_origin = _get_cors_origin(origin if origin else None)
        if cors_origin:
            self.send_header('Access-Control-Allow-Origin', cors_origin)
        self.end_headers()
        try:
            self.wfile.write(data)
        except OSError:
            pass

    def _verify_auth(self):
        """Verify authentication token.

        Accepts either a per-session token issued by POST /api/v1/auth/token
        (validated against the SESSION_TOKENS registry) or the static server
        token provisioned via NUXEL exit env / CLI.

        Dev mode (/api/v1/* verification): the service binds to 127.0.0.1
        (NUXEL_HTTP_BIND) with NUXEL_HTTP_MODE=dev, so requests originating
        from the local loopback are allowed without a token. This is what lets
        `curl http://127.0.0.1:8080/api/v1/health` return 200/JSON in the VM
        verification. Any other inbound path still requires authentication.
        """
        # Loopback is NOT proof of identity.  The old development path returned
        # True for any request from 127.0.0.1, which made the root-owned bridge
        # reachable by any local process.  It is now an explicit, double-gated
        # VM-only switch and is off on every shipped image.
        import ipaddress
        if HTTP_MODE == 'dev' and DEV_LOOPBACK_BYPASS:
            try:
                peer = self.client_address[0]
                if peer in ('127.0.0.1', '::1') or ipaddress.ip_address(peer).is_loopback:
                    return True
            except (ValueError, IndexError, KeyError):
                pass

        auth = self.headers.get('Authorization', '')
        if not auth.startswith('Bearer '):
            # Mission 14: the Camera Web preview renders the MJPEG stream in a
            # plain <img>, which cannot carry an Authorization header. Accept
            # the very same per-session app-bound bearer via a one-purpose ?t=
            # query param on the live route only — still authenticated and
            # app-bound, never anonymous, never static. Expired tokens are
            # dropped from the registry here so re-minting stays self-healing.
            if urlparse(self.path).path in ('/api/v1/camera/live',
                                            '/api/v1/camera/record/stream',
                                            # Gallery media bytes for <video>/<img> (WebKitGTK
                                            # stalls blob: videos; the viewer streams the
                                            # app-bound ?t= page token; _authorize_gallery_media
                                            # still proves the Photos identity + storage role)
                                            '/api/v1/gallery/camera-media',
                                            '/api/v1/gallery/camera-thumbnail',
                                            '/api/v1/storage/file',
                                            '/api/v1/storage/thumbnail'):
                qt = (parse_qs(urlparse(self.path).query).get('t') or [''])[0]
                if qt:
                    session = SESSION_TOKENS.get(qt)
                    if session is not None:
                        if session.get('expires', 0) < time.time():
                            SESSION_TOKENS.pop(qt, None)
                            return False
                        return True
            return False

        token = auth[7:]
        if not token:
            return False

        # Per-session token registry
        session = SESSION_TOKENS.get(token)
        if session is not None:
            if session.get('issuer') == 'native-software' and (
                    self.command != 'POST' or
                    urlparse(self.path).path.rstrip('/') not in SOFTWARE_ROUTES):
                return False
            if session.get("expires", 0) < time.time():
                # Expired — drop it
                SESSION_TOKENS.pop(token, None)
                return False
            return True

        # Static / provisioned server token
        if self.server_token and token == self.server_token:
            return True

        return False


    def _session_token(self):
        """Return the live per-session token document, or None."""
        auth = self.headers.get('Authorization', '')
        if not auth.startswith('Bearer '):
            return None
        token = auth[7:]
        if not token:
            return None
        session = SESSION_TOKENS.get(token)
        if session is None:
            return None
        if session.get('expires', 0) < time.time():
            SESSION_TOKENS.pop(token, None)
            return None
        return session

    def _bind_identity(self, app_id):
        """Prove the request body app_id matches the bearer token identity.

        This is enforced for EVERY authenticated route, not only keyring.
        Returns a denial document, or None when the identity is proven.
        """
        if _keyring_api is None:
            return {'success': False, 'error': 'identity_unavailable',
                    'detail': 'identity module unavailable'}
        session = self._session_token()
        if session is None and HTTP_MODE == 'dev' and DEV_LOOPBACK_BYPASS:
            # VM-only harness identity.  This is NOT an authority token: the
            # authority-route gate below still requires issuer=nuxel-launcher.
            try:
                peer = self.client_address[0]
                if peer in ('127.0.0.1', '::1'):
                    session = {'app_id': app_id, 'issuer': 'dev-loopback-vm'}
            except (ValueError, IndexError, KeyError):
                session = None
        if session is None:
            # A provisioned static token authenticates the local host tooling,
            # not an app identity.  It may only use routes that do not act on
            # behalf of an app; acting routes require an app-bound token.
            return {'success': False, 'error': 'app_token_required',
                    'detail': 'an app-bound session token is required'}
        return _keyring_api.bind_request_identity(session, app_id)

    def _keyring_identity(self, app_id):
        """Prove the caller is the registered local app, not a JSON app_id."""
        if _keyring_api is None:
            return ({'success': False, 'error': 'provider_unavailable',
                     'state': 'unavailable', 'offline': True,
                     'detail': 'the native keyring module is not installed'}, None)
        session = self._session_token()
        entry = None
        if app_id in _keyring_api.KEYRING_APP_CAPABILITY:
            entry, _info = self._lookup_registry_app(app_id)
        denial = _keyring_api.check_identity(app_id, self.headers, session, entry,
                                             ALLOWED_ORIGINS)
        if denial is not None:
            logger.info("keyring identity denied app=%s code=%s issuer=%s token_app=%s issued_ref=%s current_ref=%s origin=%s",
                        app_id, denial.get('error'),
                        (session or {}).get('issuer', 'self'),
                        (session or {}).get('app_id'),
                        urlparse((session or {}).get('referer') or '').path,
                        urlparse(self.headers.get('Referer', '') or '').path,
                        self.headers.get('Origin', ''))
        return (denial, session)

    def _load_app_registry(self):
        """Serve the canonical app registry (briq-04c): the SAME file the PWA and
        the native shell consume, so the grid cannot drift from the bridge.

        Honest failure: an absent/unreadable registry is reported as
        available=false with the resolved path and the reason. It is never
        replaced with an invented app list.
        """
        info = {"available": False, "source": APP_REGISTRY_PATH, "bridge_version": BRIDGE_PROTOCOL_VERSION}
        try:
            with open(APP_REGISTRY_PATH, "r") as fh:
                doc = json.load(fh)
        except FileNotFoundError:
            info["error"] = "registry file not found"
            return info
        except (OSError, ValueError) as exc:
            info["error"] = "registry unreadable: %s" % exc
            return info
        apps = doc.get("apps")
        if not isinstance(apps, list) or not apps:
            info["error"] = "registry has no apps[] entries"
            return info
        info.update({
            "available": True,
            "schema": doc.get("schema"),
            "registry_version": doc.get("registry_version"),
            "host_version": BRIDGE_HOST_VERSION,
            "url_base": doc.get("url_base"),
            "apps": apps,
        })
        self._augment_registry_with_flatpak(info)
        declared = doc.get("bridge_version")
        if declared and declared != BRIDGE_PROTOCOL_VERSION:
            info["version_mismatch"] = {"registry": declared, "host": BRIDGE_PROTOCOL_VERSION}
        return info

    def _augment_registry_with_flatpak(self, info):
        """Merge installed Flatpak apps into the canonical launcher registry.

        The static registry remains the offline baseline for native/PWA apps.
        Flatpak entries are dynamic: a successful ``flatpak list`` replaces the
        legacy static entry for the same id and removes a legacy entry whose
        Flatpak is no longer installed.  A provider failure leaves the baseline
        untouched and reports the reason instead of inventing apps.
        """
        if flatpak_provider is None:
            info["flatpak"] = {"available": False, "error": "provider unavailable"}
            self._merge_flatpak_entries(info, {})
            return
        try:
            now = time.monotonic()
            cached = _FLATPAK_LIST_CACHE.get('installed')
            ttl = min(5.0, _FLATPAK_LIST_TTL_S) if cached and (
                cached.get("complete") is False or cached.get("errors") or
                not cached.get("success")) else _FLATPAK_LIST_TTL_S
            if cached is None or (now - float(_FLATPAK_LIST_CACHE.get('at') or 0.0)) >= ttl:
                installed = flatpak_provider.get_provider().list_installed()
                _FLATPAK_LIST_CACHE['installed'] = installed
                _FLATPAK_LIST_CACHE['at'] = now
            else:
                installed = cached
        except Exception as exc:  # noqa: BLE001
            info["flatpak"] = {"available": False, "error": str(exc)}
            self._merge_flatpak_entries(info, {})
            return
        if not installed.get("success"):
            info["flatpak"] = {"available": False,
                               "error": installed.get("error") or "flatpak list failed"}
            self._merge_flatpak_entries(info, {})
            return
        dynamic = {}
        for app in installed.get("apps") or []:
            aid = app.get("id")
            if not isinstance(aid, str) or not APP_ID_RE.match(aid):
                continue
            scope = app.get("scope") or "system"
            category = FLATPAK_CATEGORY.get(aid, "tools")
            dynamic[aid] = {
                "id": aid,
                "name": app.get("name") or aid,
                "icon": "📦",
                "iconAsset": "http://127.0.0.1:8080/api/v1/flatpak/icon/" + aid,
                "color": "#4a90e2",
                "category": category,
                "type": "native",
                "url": aid + "://",
                "native_binary": "/usr/bin/flatpak",
                "flatpak_id": aid,
                "flatpak_scope": scope,
                "flatpak_version": app.get("version") or "",
                "flatpak_branch": app.get("branch") or "",
                "flatpak_arch": app.get("arch") or "aarch64",
                "flatpak_runtime": app.get("runtime") or "",
                "flatpak_ref": app.get("ref") or "",
                "desktop_entry": app.get("desktop_file") or "",
                "description": app.get("description") or ("Flatpak application (%s)" % (app.get("runtime") or "Flatpak")),
                "capabilities": [],
                "bridge_version": BRIDGE_PROTOCOL_VERSION,
                "docked": False,
                "status": "installed",
                "runtime_state": "Flatpak %s · %s · %s" % (
                    app.get("version") or "installed",
                    app.get("runtime") or "unknown runtime",
                    app.get("arch") or "aarch64"),
                "install_source": "flatpak:" + scope,
            }
        self._merge_flatpak_entries(info, dynamic)
        # Return usable rows, but tell Home that absence in an incomplete
        # inventory is not evidence of an uninstall.
        complete = installed.get("complete") is not False and not installed.get("errors")
        info["flatpak"] = {
            "available": complete,
            "complete": complete,
            "installed": len(dynamic),
            "source": "flatpak_provider",
            "scopes": sorted({a.get("flatpak_scope") for a in dynamic.values()}),
        }

    def _merge_flatpak_entries(self, info, dynamic):
        """Merge provider-backed entries without hiding the static registry.

        A KNOWN_FLATPAK_IDS entry is replaced only when the provider actually
        reported that app installed.  An uninstalled or unavailable provider
        leaves the static baseline intact so an offline launch is still
        resolved (or explicitly refused by the registry's own status), never
        turned into a phantom "unknown_app".
        """
        static = info.get("apps") or []
        kept = []
        for app in static:
            aid = app.get("id")
            # RETIRED presenter: keep shared Radio1/bridge dependencies, but
            # never publish a launcher entry for GNOME Calls. Nuxel Phone is
            # the sole incoming-call presenter.
            if aid == 'org.gnome.Calls' or aid in dynamic:
                continue
            kept.append(app)
        for aid, entry in dynamic.items():
            if aid == 'org.gnome.Calls':
                continue
            prev = next((a for a in static if a.get("id") == aid), {})
            merged = dict(prev)
            merged.update(entry)
            merged["docked"] = bool(prev.get("docked", False))
            kept.append(merged)
        info["apps"] = kept

    def _lookup_registry_app(self, app_id):
        """Return (app_entry_or_None, registry_info). Never invents an app."""
        info = self._load_app_registry()
        if not info.get("available"):
            return None, info
        for app in info.get("apps") or []:
            if app.get("id") == app_id:
                return app, info
        return None, info

    def _activate_app(self, target_id, requester, source, caller_token=None):
        """Resolve an app id to an activation descriptor (JSON body, HTTP code).

        Mediation rules:
          * the registry is the ONLY source of the descriptor;
          * an unknown id is 404 unknown_app - nothing is guessed, nothing runs;
          * an id that is not a plain identifier (a path, a shell metacharacter,
            a "..") is 400 invalid_app_id BEFORE any lookup;
          * a native entry without a binary (a documented placeholder, e.g.
            nuxel-camera until the camera surface lands) is reported as
            `launchable: false` with the registry's own implementation note;
          * an unavailable registry is 503 - never a fabricated app list.
        """
        if not isinstance(target_id, str) or not APP_ID_RE.match(target_id or ""):
            ACTIVATION_REJECTED["count"] += 1
            ACTIVATION_REJECTED["last"] = target_id if isinstance(target_id, str) else repr(target_id)
            logger.warning("activation refused: %r is not an app identifier", target_id)
            return ({"success": False, "error": "invalid_app_id",
                     "detail": "an app id is an identifier (letters, digits, . _ : -), "
                               "never a path or a command",
                     "got": target_id if isinstance(target_id, str) else None}, 400)
        if target_id == "org.gnome.Calls":
            ACTIVATION_REJECTED["count"] += 1
            ACTIVATION_REJECTED["last"] = target_id
            return ({"success": False, "error": "legacy_presenter_retired",
                     "app_id": target_id,
                     "detail": "GNOME Calls is retired; use Nuxel Phone"}, 409)
        app, info = self._lookup_registry_app(target_id)
        if app is None:
            if not info.get("available"):
                return ({"success": False, "error": "registry_unavailable",
                         "detail": info.get("error") or "the canonical registry could not be read",
                         "source": info.get("source")}, 503)
            ACTIVATION_REJECTED["count"] += 1
            ACTIVATION_REJECTED["last"] = target_id
            return ({"success": False, "error": "unknown_app", "app_id": target_id,
                     "registry_version": info.get("registry_version")}, 404)
        # Launch authority (PenGuru G0).  Resolving a registry descriptor is
        # read-only, but handing one to the PWA host starts a native process.
        # Only the shell/launcher may start native or Flatpak entries.  A PWA
        # may navigate to another PWA (the HTTP layer already bound its app
        # identity), but it cannot start a native binary through this route.
        kind = app.get("type")
        if kind in ("native", "flatpak") and not launch_authorized(
                requester, caller_token, HTTP_MODE, DEV_LOOPBACK_BYPASS):
            logger.warning('activation refused: app=%s target=%s', requester, target_id)
            ACTIVATION_REJECTED["count"] += 1
            ACTIVATION_REJECTED["last"] = target_id
            return ({"success": False, "error": "launch_not_authorized",
                     "detail": "native launch requires the Home launcher"}, 403)
        descriptor = {
            "success": True,
            "id": app.get("id"),
            "name": app.get("name"),
            "type": kind,
            "category": app.get("category"),
            "capabilities": app.get("capabilities") or [],
            "bridge_version": app.get("bridge_version"),
            "registry_version": info.get("registry_version"),
            "source": "registry",
            "executed": False,   # the bridge resolves; the PWA host launches
            "app_id": app.get("id"),
        }
        if kind == "pwa":
            if app.get("resolution") == "pending":
                # The app tree is DECLARED but not landed in this revision (the
                # registry records the owners, the reason and the expected files).
                # Navigating to a 404 is not a launch, so the descriptor says so
                # instead of handing the launcher a dead URL. This is a STATIC
                # registry fact: the bridge never probes the filesystem.
                pending = app.get("pending") or {}
                descriptor.update({
                    "launchable": False,
                    "action": "pending_app_tree",
                    "url": app.get("url"),
                    "detail": pending.get("reason")
                              or "this app's tree is declared but not landed yet",
                    "owner_groups": pending.get("owner_groups") or [],
                    "expected": pending.get("expected") or [],
                })
            else:
                descriptor.update({
                    "launchable": True,
                    "action": "navigate",
                    "url": app.get("url"),             # registry value, not the request's
                    "manifest": app.get("manifest"),
                    "origin": info.get("url_base"),
                })
        elif kind == "native":
            binary = app.get("native_binary")
            if binary:
                descriptor.update({"launchable": True, "action": "exec",
                                   "native_binary": binary,
                                   "desktop_entry": app.get("desktop_entry")})
            else:
                descriptor.update({
                    "launchable": False,
                    "action": "documented_placeholder",
                    "detail": app.get("implementation_note")
                              or "native entry without a binary in this revision",
                    "status": app.get("status", "placeholder"),
                })
        else:
            descriptor.update({"launchable": False, "action": "unknown_type",
                               "detail": "registry entry has type %r" % kind})
        ACTIVATION_HISTORY.append({"id": app.get("id"), "at": time.time(),
                                   "action": descriptor["action"],
                                   "requester": requester, "source": source})
        del ACTIVATION_HISTORY[:-ACTIVATION_HISTORY_MAX]
        return descriptor, 200

    def _verify_version(self):
        """Enforce the pinned bridge_version when the client declares one.

        Returns None when the request may proceed, or the 409 payload to send.
        A client that sends no header is a legacy client and is allowed through
        (the version is published on /ping and /health for it to check), but a
        client that declares a DIFFERENT version is refused explicitly.
        """
        got = self.headers.get('X-Nuxel-Bridge-Version')
        if got is None or got == '':
            return None
        if got == BRIDGE_PROTOCOL_VERSION:
            return None
        return {
            "error": "version_mismatch",
            "expected": BRIDGE_PROTOCOL_VERSION,
            "got": got,
            "host_version": BRIDGE_HOST_VERSION,
            "detail": "the app was built against a different bridge protocol version; "
                      "the host refuses to serve it rather than answering with skewed data",
        }


    # ---- Native app execution + Home action (A59) -------------------------
    # Both are CLOSED-verb operations: the caller supplies only a registry app
    # id (or the fixed word "home"); the actual program run is resolved HERE
    # from the canonical registry / a fixed allowlist. A client-supplied path,
    # binary or command is ignored by construction, so a compromised PWA cannot
    # turn "launch an app" into "run an arbitrary program".

    # Graphics/session environment for a native top-level app on this phone.
    NATIVE_LAUNCH_ENV = {
        "XDG_RUNTIME_DIR": "/run/nuxel-wayland",
        "WAYLAND_DISPLAY": "wayland-0",
        # Graphics keys are added per app by _graphics_env_for().  They are not
        # a blanket environment: GSK_RENDERER is meaningless to GTK3/WebKit and
        # LIBGL_ALWAYS_SOFTWARE must never be inherited by a proven accelerated
        # process.
        "GDK_BACKEND": "wayland",
        "PATH": "/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin",
        "HOME": "/root",
    }

    GRAPHICS_PROFILE_TOOL = "/usr/lib/nuxel/nuxel-graphics-profile"
    GRAPHICS_ENV_KEYS = {
        "GDK_BACKEND", "GSK_RENDERER", "LIBGL_ALWAYS_SOFTWARE",
        "WEBKIT_DISABLE_COMPOSITING_MODE", "WEBKIT_FORCE_COMPOSITING_MODE",
        "MESA_KBASE_NODE", "MESA_LOADER_DRIVER_OVERRIDE", "NUXEL_KBASE_WSI",
        "NUXEL_GRAPHICS_FALLBACK_REASON", "GDK_GL", "LIBGL_DRIVERS_PATH",
        "__EGL_VENDOR_LIBRARY_FILENAMES",
    }

    def _graphics_env_for(self, target_id):
        """Resolve the validated per-app graphics profile.

        The helper is a fixed path and only emits keys from its own closed
        schema.  A missing/failed helper falls back to explicit software, never
        to "hope GL works" and never to an empty environment.
        """
        cache = getattr(self, "_graphics_env_cache", None)
        if cache is None:
            cache = {}
            self._graphics_env_cache = cache
        cached = cache.get(target_id)
        if cached and (time.time() - cached[0]) < 60:
            return dict(cached[1])
        env = {}
        try:
            proc = subprocess.run(
                [self.GRAPHICS_PROFILE_TOOL, "env", "native:%s" % target_id],
                capture_output=True, text=True, timeout=4,
                env={"PATH": "/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"})
            if proc.returncode == 0:
                for line in proc.stdout.splitlines():
                    if not line.startswith("export "):
                        continue
                    key, _, raw = line[7:].partition("=")
                    if key not in self.GRAPHICS_ENV_KEYS:
                        continue
                    try:
                        value = shlex.split(raw)
                    except ValueError:
                        continue
                    if len(value) == 1:
                        env[key] = value[0]
        except (OSError, subprocess.TimeoutExpired) as exc:
            logger.warning("graphics profile helper failed for %s: %s", target_id, exc)
        if "LIBGL_ALWAYS_SOFTWARE" not in env and "GSK_RENDERER" not in env:
            env.setdefault("LIBGL_ALWAYS_SOFTWARE", "1")
            env["NUXEL_GRAPHICS_FALLBACK_REASON"] = "profile helper unavailable"
        cache[target_id] = (time.time(), dict(env))
        return env

    # Registry ids that may be launched natively, with their fixed launch argv.
    # The dict is the ONLY launch authority; nothing else is exec'd on this path.
    NATIVE_LAUNCH = {
        # TELEPHONAGEDDON R5: unlock/token-gated Home action lets the owner's
        # native launcher present the already-installed Phone without a
        # second call presenter.  No URI, number or shell input is accepted.
        "org.nuxel.Home": ["/usr/bin/nuxel-dialer"],
        # Keeps the Book Player alive across PipeWire sink wedges/crashes; the
        # supervisor exec()s /usr/bin/nuxel-bookplayer with the same identity.
        "nuxel-bookplayer-supervise": ["/usr/libexec/nuxel/nuxel-bookplayer-supervise"],
        "org.nuxel.BrowserNative": [
            "/usr/lib/nuxel/nuxel-browser-native/nuxel_browser_native.py",
        ],
        "org.nuxel.CameraNative": [
            "/usr/lib/nuxel/nuxel-camera-native/nuxel_camera_native.py",
        ],
        # Core communication apps (PWNAGE-30000).  These were previously only
        # resolved through the registry fallback, so a missing/not-yet-installed
        # binary surfaced as a generic launch failure in the launcher.
        "nuxel-contacts": ["/usr/bin/nuxel-contacts"],
        "nuxel-dialer": ["/usr/bin/nuxel-dialer"],
        "nuxel-messages": ["/usr/bin/nuxel-messages"],
        # PWNAGE-43000: Flatpak (aarch64) and native Fedora applications.
        # PWNAGE-96000: the sandbox-safe wrapper is the single launch authority
        # for Firefox.  It owns the measured Flatpak-render gate and RPM fallback.
        "org.mozilla.firefox": ["/usr/lib/nuxel/nuxel-flatpak-firefox"],
        # VLC 3.0.24's aarch64 Fedora build cannot create a Wayland video
        # output or load its Qt interface on this image.  The wrapper tries
        # VLC briefly and then hands the file to mpv, which is verified.
        "org.videolan.VLC": ["/usr/lib/nuxel/nuxel-vlc-fallback"],
        "org.nuxel.MediaPlayer": ["/usr/bin/mpv", "--no-config",
                                  "--force-window=yes", "--idle=yes"],
        "org.signal.Signal": ["/usr/lib/nuxel/nuxel-flatpak-signal"],
        "com.stremio.Stremio": ["/usr/lib/nuxel/nuxel-flatpak-stremio"],
        "org.gnome.FileRoller": ["/usr/bin/file-roller"],
        "org.gnome.Loupe": ["/usr/bin/loupe"],
        "org.gnome.Papers": ["/usr/bin/papers"],
        "org.gnome.SystemMonitor": ["/usr/bin/gnome-system-monitor"],
        "org.nuxel.PerformanceCenter": ["/usr/bin/nuxel-performance-center"],
        # PWNAGE-45000 native Software center (GTK3 + PackageKit/polkit).
        "org.gnome.Software": ["/usr/lib/nuxel/nuxel-software"],
        # v0.7.7-beta: the only native Doom path is Chocolate Doom.  Nuxel
        # Doom itself runs Chocolate Doom in WebAssembly inside the PWA; the
        # native Chocolate Doom card runs the distro engine fullscreen.  The
        # UZDoom and Crispy comparison paths were removed by owner request.
        "org.nuxel.Doom.Chocolate": ["/usr/lib/nuxel/nuxel-doom-engine", "chocolate"],
    }

    # Wayland app_id reported by nuxel-foreign-toplevel (may differ from the
    # registry id).
    NATIVE_SURFACE_ID = {
        "org.gnome.Software": "nuxel-software",
        "nuxel-camera": "org.nuxel.CameraNative",
        "org.mozilla.firefox": "org.mozilla.firefox",
        "org.videolan.VLC": "mpv",
        "org.nuxel.MediaPlayer": "mpv",
        # The launcher's registry ids for the phone apps differ from the GTK
        # application ids they publish to the compositor.  /apps/exec resolved
        # the launcher id, refused it as not_native_or_unknown, and the phone
        # apps could not be opened from Home.  Exec AND close/activate now use
        # the surface id.
        "nuxel-messages": "org.nuxel.Messages",
        "nuxel-dialer": "org.nuxel.Dialer",
        "nuxel-contacts": "org.nuxel.Contacts",
    }

    # Apps that must write user-owned data (contacts, call log, message store)
    # are launched as the real session user.  Browser tools need root-owned
    # /run state/FIFOs and keep the session's existing root launch context.
    NATIVE_AS_SESSION_USER = {
        "nuxel-contacts", "nuxel-messages", "nuxel-dialer", "org.nuxel.Home",
        # PWNAGE-43000: Firefox/VLC/native GNOME tools refuse a root session.
        # Run them as the real nuxel user (uid 1000) with the session's Wayland
        # runtime; the a45 session script grants that user the socket.
        "org.mozilla.firefox", "org.videolan.VLC",
        "org.nuxel.MediaPlayer",
        "org.signal.Signal", "com.stremio.Stremio",
        "org.gnome.FileRoller", "org.gnome.Loupe",
        "org.gnome.Papers", "org.gnome.SystemMonitor",
        "org.nuxel.PerformanceCenter",
        "org.gnome.Software", "org.nuxel.CameraNative", "nuxel-camera",
        "org.nuxel.Doom.Chocolate",
        # Native media players: user data (library DB, settings, playlists),
        # the per-user session bus (MPRIS) and PipeWire live under nuxel.
        "org.nuxel.BookPlayer", "org.nuxel.Amp",
        # The Book Player supervisor exec()s the real `nuxel-bookplayer`, so it
        # keeps the launcher identity and the per-user session above.
        "nuxel-bookplayer-supervise",
    }

    def _ensure_xwayland(self):
        """Start one rootless Xwayland for Qt/X11-native applications.

        VLC's Qt6 interface plugin does not initialise on this image's Wayland
        QPA and exits into its console interface.  Xwayland is already shipped
        and phoc accepts it as a normal client; start it on demand so the
        normal Home session does not pay for an X server when no X app is open.
        """
        import time as _t
        sock = "/tmp/.X11-unix/X0"
        if os.path.exists(sock):
            return True
        try:
            probe = subprocess.run(["/usr/bin/pgrep", "-f", "Xwayland :0"],
                                   capture_output=True, timeout=3)
            if probe.returncode == 0:
                return True
        except (OSError, subprocess.TimeoutExpired):
            pass
        env = dict(os.environ)
        env.update({"XDG_RUNTIME_DIR": "/run/user/1000",
                    "WAYLAND_DISPLAY": "wayland-0",
                    "HOME": "/home/nuxel"})
        cmd = ["/usr/bin/runuser", "-u", "nuxel", "--",
               "/usr/bin/env", "XDG_RUNTIME_DIR=/run/user/1000",
               "WAYLAND_DISPLAY=wayland-0", "HOME=/home/nuxel",
               "/usr/bin/Xwayland", ":0", "-rootless", "-noreset", "-nolisten", "tcp"]
        try:
            subprocess.Popen(cmd, env=env, stdin=subprocess.DEVNULL,
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                             start_new_session=True)
        except OSError as exc:
            logger.warning("Xwayland start failed: %s", exc)
            return False
        for _ in range(30):
            if os.path.exists(sock):
                return True
            _t.sleep(0.1)
        logger.warning("Xwayland socket %s did not appear", sock)
        return False

    def _session_home(self):
        try:
            store = self._app_store()
            return str(store.files_root)
        except Exception:
            return "/home/nuxel"

    def _load_app_orientation_defaults(self):
        return load_app_orientation_defaults()

    def _save_app_orientation_defaults(self, doc):
        tmp = APP_ORIENTATION_DEFAULTS + ".tmp"
        with open(tmp, "w") as fh:
            json.dump(doc, fh, sort_keys=True, indent=2)
        os.replace(tmp, APP_ORIENTATION_DEFAULTS)

    def _app_orientation_default(self, app_id):
        return explicit_orientation_for_app(app_id)

    def _set_orientation(self, mode):
        return set_orientation_mode(mode)

    def _apply_orientation_if_needed(self, mode):
        """Apply an orientation only when the live mode actually differs.

        PWNAGE-94000 measured one orientationd subprocess on every app launch
        even when the phone was already in the requested pose.  The status file
        is the single orientation owner's own truth; reading it is cheap and
        never fights a real user rotation.
        """
        if not mode:
            return False
        if current_orientation_mode() == mode:
            return True
        return self._set_orientation(mode)

    def _apply_app_default_orientation(self, app_id):
        """Take the app's application-scoped orientation, if it has one.

        ``app_id`` may be a launcher id (com.example.App) or a compositor
        surface id (Caprine).  Both forms occur on resume paths.  The scope
        daemon captures the owner's pre-application policy and restores it on
        release; an app without an explicit pose does NOT mutate the device
        orientation (it simply follows the owner policy).
        """
        if not isinstance(app_id, str) or not app_id:
            return False
        doc = begin_app_orientation(app_id, self._resolve_surface_id(app_id))
        ok = bool(doc.get("success"))
        if not ok and doc.get("error") == "no_scope_pose":
            # No explicit pose: inherit the owner's current orientation; do
            # NOT call set_orientation (that would silently lock the device in
            # the global default and lose the owner's automatic rotation).
            return False
        return ok

    def _restore_home_orientation(self):
        """Return Home to its configured default ONLY when no app scope owns
        the device.  An app that is merely backgrounded keeps its scope and is
        re-asserted when it returns to the foreground; releasing its scope here
        would lose the previous-state restoration.

        v0.9.80-beta: the fresh-install policy is Auto, so the app-defaults
        ``default`` no longer names a fixed pose to force on Home.  The
        authoritative owner policy lives in nuxel-orientationd and is restored
        exactly by the scope release/capture mechanism; forcing the document
        default here would overwrite an owner's Locked selection on every
        return to Home.  Only an explicitly fixed per-Home default is applied.
        """
        scope = current_app_scope()
        if scope.get("stack"):
            return False
        mode = global_default_orientation_mode()
        if mode not in APP_ORIENTATION_MODES:
            return False  # auto/global policy: the owner daemon already owns it
        return self._apply_orientation_if_needed(mode)

    def _reconcile_app_scopes_after_home(self):
        """Release scopes whose app toplevel no longer exists AND Home is now
        the active toplevel.  Backgrounded-but-mapped apps keep their scope."""
        try:
            activated, present = _toplevel_app_id_lines(self._toplevel_listing())
        except Exception:  # noqa: BLE001
            return
        home_active = any(a in ("nuxel-pwa-host", "Nuxel") for a in activated)
        if not home_active:
            return
        stack = (current_app_scope().get("stack") or [])
        for frame in reversed(stack):
            app = frame.get("app_id")
            if not app:
                continue
            # The user is explicitly on Home: backgrounding a PWA/native app
            # does not retain an orientation claim.  Release the newest scope
            # now; further frames are handled by the watcher/release path.
            if _resolve_scope_identity(app, present) is None or home_active:
                release_app_orientation(app)
                logger.info("orientation scope RELEASE (home) app=%s", app)
                break

    def _toplevel_listing(self):
        """Return the trusted compositor toplevel listing (read-only)."""
        return _toplevel_listing_text()

    def _resolve_surface_id(self, app_id):
        """Resolve a launcher id to the compositor's actual Wayland app_id."""
        if not isinstance(app_id, str) or not app_id:
            return None
        listing = self._toplevel_listing()
        if app_surface is not None:
            try:
                return app_surface.resolve_from_listing(listing, app_id)
            except Exception as exc:  # noqa: BLE001 - resolver must not block launch
                logger.warning("surface resolver failed for %s: %s", app_id, exc)
        match = re.search(r"app_id=" + re.escape(app_id) + r"(?:\s|$)", listing)
        return app_id if match else None

    def _app_unit_prefixes(self, app_id):
        """Transient-unit name prefixes for this app's launcher id + aliases.

        _exec_native_app() names the unit from the launcher id
        (nuxel-app-messages-<ms>), while the surface id is org.nuxel.Messages;
        close/force-stop/activation must look for both.
        """
        aliases = [app_id]
        for rid, sid in self.NATIVE_SURFACE_ID.items():
            if sid == app_id or rid == app_id:
                aliases += [rid, sid]
        return sorted({"nuxel-app-%s-" % a.rsplit(".", 1)[-1].lower() for a in aliases})

    def _active_app_units(self, app_id):
        """Return this app's active/activating transient nuxel-app-* units."""
        if not isinstance(app_id, str) or not APP_ID_RE.match(app_id):
            return []
        # A85: the transient unit is named from the launcher suffix exactly as
        # _exec_native_app() builds it ("nuxel-app-" + rsplit.last.lower()).
        # Match every alias this app is launched by (launcher id and the
        # surface id), so a tap on a running phone app resumes it instead of
        # spawning a duplicate.
        prefixes = self._app_unit_prefixes(app_id)
        try:
            out = subprocess.run(
                ["/usr/bin/systemctl", "list-units", "--all", "--plain",
                 "--no-legend", "nuxel-app-*"],
                capture_output=True, timeout=5, text=True).stdout or ""
        except (OSError, subprocess.TimeoutExpired):
            return []
        units = []
        now_ms = int(time.time() * 1000)
        for line in out.splitlines():
            parts = line.split()
            if len(parts) < 3 or not any(parts[0].startswith(p) for p in prefixes):
                continue
            if parts[2] not in ("active", "activating"):
                continue
            # Unit names end in the launch epoch in milliseconds.  Only treat
            # an *active* unit as "still starting" for a bounded interval.  An
            # older windowless process (e.g. a chat app closed to its tray)
            # must be allowed to receive a fresh `flatpak run` activation.
            stamp = re.search(r"-(\d{10,})(?:\.service)?$", parts[0])
            if stamp:
                age_ms = now_ms - int(stamp.group(1))
                if age_ms > 45000:
                    continue
            units.append(parts[0])
        return units

    def _focus_existing_surface(self, surface_id):
        """One-pass focus probe for an already-running app.  Returns its id or ''."""
        env = dict(os.environ)
        env.update({"XDG_RUNTIME_DIR": "/run/nuxel-wayland",
                    "WAYLAND_DISPLAY": "wayland-0"})
        try:
            proc = subprocess.run(
                ["/usr/lib/nuxel/nuxel-focus-app.sh", surface_id, "--probe"],
                env=env, capture_output=True, timeout=6)
        except (OSError, subprocess.TimeoutExpired):
            return ""
        if proc.returncode != 0:
            return ""
        out = (proc.stdout or b"").decode("utf-8", "replace")
        m = re.search(r"FOCUSED app_id=(\S+)", out)
        return m.group(1) if m else surface_id

    def _exec_native_app(self, target_id, extra_args=None):
        """Launch a native app from the fixed allowlist (never a client path).

        ``extra_args`` is reserved for the closed media-open path; the only
        accepted shape is one already-validated file path for VLC.
        """
        # The session lock is authoritative in the root bridge, not in a JS
        # overlay: no native surface may start while the device is locked.
        try:
            if security_provider is not None:
                _lock = security_provider.handle("status", {})
                if _lock.get("locked", True):
                    return ({"success": False, "error": "session_locked",
                             "app_id": target_id,
                             "detail": "unlock the device before launching apps"}, 423)
        except Exception as exc:  # noqa: BLE001
            logger.warning("security lock check failed: %s", exc)
        # GNOME Calls is permanently retired as a competing call presenter.
        # Shared telephony services (radiod, radio bridge, ofono backend) stay
        # installed; only this old presentation/launch path is refused.
        if target_id == "org.gnome.Calls":
            return ({"success": False, "error": "legacy_presenter_retired",
                     "app_id": target_id,
                     "detail": "GNOME Calls is retired; use Nuxel Phone"}, 409)
        if not isinstance(target_id, str) or not APP_ID_RE.match(target_id):
            return ({"success": False, "error": "invalid_app_id",
                     "detail": "an app id is an identifier, never a path or a command"}, 400)
        t_start = time.monotonic()
        surface_id = self.NATIVE_SURFACE_ID.get(target_id, target_id)
        # Idempotent launch: tapping an app that is already visible (or still
        # starting) must focus/open exactly one instance.  Before this guard a
        # second tap spawned another nuxel-software/Electron process and could
        # exhaust RAM; on this 7.2 GB device that made otherwise healthy apps
        # look unresponsive.  The probe is a single compositor inventory pass.
        focused_surface = self._focus_existing_surface(surface_id)
        t_focus_probe = time.monotonic()
        if focused_surface:
            # "exists" is not "visible": a Home-minimized window stays mapped
            # inactive (phoc has no minimize).  The focus helper already
            # activates the window; that activation re-raises it after a Home
            # minimize, so this is complete on its own.
            logger.info("app already visible id=%s surface=%s", target_id, focused_surface)
            self._apply_app_default_orientation(target_id)
            return ({"success": True, "launched": False, "already_running": True,
                     "focused": True, "app_id": target_id,
                     "surface_id": focused_surface, "action": "focus-existing",
                     "outcome": "already_visible"}, 200)
        active_units = self._active_app_units(target_id)
        if active_units:
            # The existing launch is still mapping its first window.  Give it a
            # short, bounded chance to present instead of spawning a duplicate.
            for _ in range(12):
                time.sleep(0.25)
                focused_surface = self._focus_existing_surface(surface_id)
                if focused_surface:
                    logger.info("app still starting, focused id=%s units=%s",
                                target_id, active_units)
                    self._apply_app_default_orientation(target_id)
                    return ({"success": True, "launched": True,
                             "already_running": True, "focused": True,
                             "app_id": target_id, "surface_id": focused_surface,
                             "action": "focus-existing", "unit": active_units[0],
                             "outcome": "already_starting"}, 200)
            logger.info("app already starting (no surface yet) id=%s units=%s",
                        target_id, active_units)
            self._apply_app_default_orientation(target_id)
            return ({"success": True, "launched": True, "already_running": True,
                     "focused": False, "surface_seen": False,
                     "app_id": target_id, "surface_id": surface_id,
                     "action": "already-starting", "unit": active_units[0],
                     "outcome": "already_starting_no_surface"}, 200)
        # Flatpak is authoritative for an installed app id.  The argv is
        # always ["flatpak", "run", <validated id>] and is never built from a
        # client command/path.  Static native_launch entries remain fallbacks
        # for an uninstalled RPM/wrapper.
        flatpak_argv = None
        plan = None
        # Resolve the owner's effective identity once for this launch.  Flatpak
        # cannot inherit the host LD_PRELOAD, so the same profile is exposed as
        # a read-only filesystem plus env/Chromium args.  Spoofed launches skip
        # the argv cache because the owner may change the profile at any time.
        spoof_env = {}
        spoof_ua = ""
        spoof_cfg = {}
        try:
            _spoof_doc = self._spoof_load_doc()
            _spoof_eff, _spoof_scope = self._spoof_effective(_spoof_doc, target_id)
            spoof_cfg = _spoof_eff if isinstance(_spoof_eff, dict) else {}
            spoof_ua = str(spoof_cfg.get("ua") or "").strip()
            if spoof_cfg:
                spoof_env = self._spoof_launch_env(target_id) or {}
                if not spoof_ua:
                    spoof_ua = self.SPOOF_WINDOWS_UA
        except Exception as exc:  # noqa: BLE001 - spoofing must never block launch
            logger.warning("spoof profile resolution failed for %s: %s", target_id, exc)
            spoof_env, spoof_ua, spoof_cfg = {}, "", {}
        now_mono = time.monotonic()
        if not spoof_cfg:
            with _LAUNCH_PLAN_LOCK:
                cached = _LAUNCH_PLAN_CACHE.get(target_id)
                if cached and (now_mono - cached[0]) < _LAUNCH_PLAN_TTL_S:
                    plan = dict(cached[1])
        if plan is not None:
            flatpak_argv = plan.get('flatpak_argv')
        if flatpak_argv is None and flatpak_provider is not None:
            try:
                _provider = flatpak_provider.get_provider()
                _extra_env = None
                _extra_args = None
                _extra_fs = None
                if spoof_cfg:
                    _extra_env = dict(spoof_env)
                    _extra_env["ZYPAK_LD_PRELOAD"] = spoof_env.get(
                        "LD_PRELOAD", "/run/nuxel/spoof/libnuxel-spoof.so")
                    _extra_env["NUXEL_SPOOF_UA"] = spoof_ua
                    _extra_env["NUXEL_SPOOF_PLATFORM"] = "Win32"
                    _extra_fs = ["--filesystem=/run/nuxel/spoof:ro"]
                    if _provider.is_electron(target_id):
                        # Teams has native Windows Chromium emulation; write
                        # its config before the process starts.  Also repair
                        # the shipped renderer module so UA-CH and the AAD
                        # pagination state are correct inside the app.
                        self._ensure_teams_app_patch(target_id)
                        self._write_teams_spoof_config(target_id, spoof_ua)
                        _extra_args = ["--user-agent=" + spoof_ua]
                    elif _provider.is_qtwebengine(target_id):
                        _qt = ("--no-sandbox --disable-gpu --disable-gpu-compositing "
                               "--disable-dev-shm-usage "
                               "--disable-features=Vulkan,SkiaGraphite,Dawn")
                        if spoof_ua:
                            _qt += ' --user-agent="%s"' % spoof_ua.replace('"', '')
                        _extra_env["QTWEBENGINE_CHROMIUM_FLAGS"] = _qt
                flatpak_argv = _provider.launch_argv(
                    target_id, extra_env=_extra_env,
                    extra_args=_extra_args, extra_fs=_extra_fs)
            except Exception as exc:  # noqa: BLE001
                logger.warning("flatpak launch probe failed for %s: %s", target_id, exc)
        # PWNAGE-96000: never bypass the Firefox wrapper.  It selects Flatpak
        # only when the render-health gate says Flatpak paints on this device.
        if target_id in ("org.mozilla.firefox", SOFTWARE_ID):
            flatpak_argv = None
        is_flatpak = bool(flatpak_argv)
        # Resolve the registry entry ONCE.  The previous path loaded the
        # registry twice (before and after argv resolution), paying the Flatpak
        # inventory cost twice on a cold tap.
        # Resolve the registry entry with the launcher's id first; the surface
        # id (e.g. org.nuxel.Messages) is for the compositor, while the keyed
        # native_binary/status entries are stored under the launcher id.
        _lookup = self._lookup_registry_app(target_id)
        if plan is None:
            _reg_app, _info = _lookup if isinstance(_lookup, tuple) and len(_lookup) == 2 else (_lookup, {})
        else:
            _reg_app, _info = plan.get('reg_app'), {}
        if plan is None and not _reg_app:
            # _load_app_registry() returns an INFO DICT ({"apps": [...]}), not
            # a list; iterating it unpacked dict keys and crashed the handler.
            for _app in (self._load_app_registry().get("apps") or []):
                if self.NATIVE_SURFACE_ID.get(_app.get("id")) == target_id:
                    _reg_app = _app
                    break
        t_probe = time.monotonic()
        argv = list(flatpak_argv) if flatpak_argv else None
        if not argv:
            argv = self.NATIVE_LAUNCH.get(target_id)
        if not argv:
            # Launcher id -> surface id fallback for the registry-backed apps.
            for _rid, _sid in self.NATIVE_SURFACE_ID.items():
                if _sid == target_id and self.NATIVE_LAUNCH.get(_rid):
                    argv = self.NATIVE_LAUNCH.get(_rid)
                    break
        if argv and extra_args:
            if target_id == "nuxel-bookplayer-supervise":
                # Forwarded CLI (--open/--play/...) is part of the app's own
                # documented contract and is handed to the GApplication.
                pass
            elif target_id not in ("org.videolan.VLC", "org.nuxel.MediaPlayer", "io.mpv.Mpv") or len(extra_args) != 1:
                return ({"success": False, "error": "extra_args_denied",
                         "app_id": target_id}, 400)
            if is_flatpak:
                # Flatpak needs --file-forwarding BEFORE the app id so the host
                # path is exported into the sandbox and replaced with its
                # sandbox path.  VLC's exported desktop entry uses the same
                # file-forwarding contract.
                base = list(argv)
                argv = base[:-1] + ["--file-forwarding", base[-1],
                                    "@@", str(extra_args[0]), "@@"]
            else:
                argv = list(argv) + [str(extra_args[0])]
        if not argv:
            app = _reg_app
            if app and app.get("type") == "native" and app.get("native_binary"):
                # Registry-backed native entry: exec the registered binary only.
                binary = app["native_binary"]
                if isinstance(binary, str) and binary.startswith("/"):
                    argv = [binary]
            if not argv:
                return ({"success": False, "error": "not_native_or_unknown",
                         "app_id": target_id}, 404)
        # A registry entry can be known-unsupported (e.g. Signal aarch64 has no
        # official RPM and Flatpak is blocked by CONFIG_USER_NS=n).  Refuse
        # before spawning anything and state the real reason.
        if _reg_app and _reg_app.get("status") in ("unsupported", "blocked"):
            return ({"success": False, "error": "unsupported_on_device",
                     "app_id": target_id,
                     "detail": _reg_app.get("runtime_state") or _reg_app.get("description")
                               or "not supported on this device"}, 409)
        # A clear, honest failure for an unbuilt/absent native binary is more
        # useful than a systemd-run rc!=0 (which masked the real cause).
        if not os.path.exists(argv[0]):
            return ({"success": False, "error": "native_binary_missing",
                     "app_id": target_id, "binary": argv[0],
                     "detail": "the registered native program is not installed: %s" % argv[0]}, 404)
        # The http-bridge runs with PrivateTmp/ProtectHome/ProtectSystem,
        # so a GUI app forked directly from it inherits a read-only /root and
        # a private /tmp and dies. Launch via a systemd transient unit, which
        # runs in the system manager's normal (unsandboxed) context.
        import time as _t
        home = self._session_home()
        unit = "nuxel-app-" + target_id.rsplit(".", 1)[-1].lower() + "-%d" % int(_t.time() * 1000)
        as_user = target_id in self.NATIVE_AS_SESSION_USER or is_flatpak
        # Session-user apps use the standard per-user runtime so dconf and
        # other $XDG_RUNTIME_DIR consumers work; the session script creates it
        # and symlinks the Phoc socket from /run/nuxel-wayland.  Root-owned
        # native tools (browser) keep the compositor runtime directly.
        runtime = "/run/user/1000" if as_user else "/run/nuxel-wayland"
        # Flatpak apps get the per-user portal bus.  Legacy native apps keep the
        # root session bus they have always used, avoiding a regression in the
        # custom PhoshAgent/AT-SPI path.
        # PWNAGE-94000: EVERY app that runs as the real session user must use
        # that user's session bus.  The old code used the root compositor bus
        # for native session-user apps; libadwaita's Settings portal then read
        # root's dconf (`default` / Adwaita) instead of nuxel's `prefer-dark`,
        # which is why System Monitor stayed light.  Root-owned native tools
        # keep the compositor bus they have always used.
        dbus_address = ("unix:path=/run/user/1000/bus" if (is_flatpak or as_user)
                        else "unix:path=/run/nuxel-wayland/bus")
        use_x11 = (target_id == "org.videolan.VLC" and not is_flatpak)
        if use_x11 and not self._ensure_xwayland():
            logger.warning("VLC launch continuing without a verified Xwayland socket")
        cmd = ["/usr/bin/systemd-run", "--no-block", "--unit=%s" % unit, "--collect",
               "--property=TimeoutStopSec=1s",
               "--setenv=XDG_RUNTIME_DIR=%s" % runtime,
               "--setenv=WAYLAND_DISPLAY=wayland-0",
               "--setenv=XDG_SESSION_TYPE=wayland",
               "--setenv=XDG_CURRENT_DESKTOP=Nuxel",
               "--setenv=MOZ_ENABLE_WAYLAND=1",
               "--setenv=GDK_BACKEND=wayland",
               "--setenv=QT_QPA_PLATFORM=wayland",
               "--setenv=GTK_APPLICATION_PREFER_DARK_THEME=1",
               "--setenv=GTK_THEME=Adwaita:dark",
               "--setenv=GSETTINGS_BACKEND=dconf",
               "--setenv=XDG_CURRENT_DESKTOP=Nuxel",
               "--setenv=DBUS_SESSION_BUS_ADDRESS=%s" % dbus_address,
               # Flatpak apps are sandboxed with a private /run/user/0, so the
               # compositor's Pulse socket is unreachable there.  They get the
               # relay slot instead (nuxel-flatpak-pulse-relay mounts it into
               # the sandbox); native apps keep the real socket directly.
               ("--setenv=PULSE_SERVER=unix:/run/user/0/pulse/native"
                if is_flatpak else
                "--setenv=PULSE_SERVER=unix:/run/nuxel-wayland/pulse/native"),
               # MISSION-13: PipeWire clients resolve the core socket through
               # PIPEWIRE_RUNTIME_DIR.  Flatpak sandboxes only mount the user's
               # /run/user/1000 tree (and the session script links pipewire-0
               # there), so flatpak apps must use that path; native apps keep
               # the real compositor runtime directory directly.
               ("--setenv=PIPEWIRE_RUNTIME_DIR=/run/user/1000" if is_flatpak
                else "--setenv=PIPEWIRE_RUNTIME_DIR=/run/nuxel-wayland"),
               "--setenv=PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin",
               "--setenv=HOME=%s" % home,
               "--setenv=XDG_DATA_HOME=%s/.local/share" % home]
        # MISSION-16: Flatpak derives the sandbox's XDG user-directory
        # environment (XDG_PICTURES_DIR / XDG_VIDEOS_DIR ...) from the launcher
        # environment.  Without them an xdg-pictures-enabled app such as
        # org.gnome.Snapshot computes an EMPTY save directory (GStreamer
        # "No file name specified for writing") and cannot save photos or
        # videos even though the sandbox bind-mount is present.  Export the
        # session user's standard home-relative XDG dirs for the launch so
        # Flatpak and native apps see the same directories the user owns.
        for _xdg_name, _xdg_rel in (
                ("XDG_DESKTOP_DIR", "Desktop"),
                ("XDG_DOWNLOAD_DIR", "Downloads"),
                ("XDG_DOCUMENTS_DIR", "Documents"),
                ("XDG_MUSIC_DIR", "Music"),
                ("XDG_PICTURES_DIR", "Pictures"),
                ("XDG_VIDEOS_DIR", "Videos")):
            _xdg_path = os.path.join(home, _xdg_rel)
            if os.path.isdir(_xdg_path):
                cmd.append("--setenv=%s=%s" % (_xdg_name, _xdg_path))
        # The host's custom Mali/kbase EGL stack is NOT assumed to exist inside
        # a Flatpak runtime.  Let the runtime choose its own Mesa/llvmpipe path
        # and report GPU acceleration separately from sandbox success.
        if not is_flatpak:
            gfx_env = self._graphics_env_for(target_id)
            for key, value in sorted(gfx_env.items()):
                cmd.append("--setenv=%s=%s" % (key, value))
            # PWNAGE-91000: per-app or global identity spoof.  The runtime
            # profile is scoped to this app, so concurrent apps with different
            # spoofs cannot race on one shared os-release file.
            for key, value in sorted(spoof_env.items()):
                cmd.append("--setenv=%s=%s" % (key, value))
        if use_x11:
            cmd += ["--setenv=DISPLAY=:0", "--setenv=QT_QPA_PLATFORM=xcb",
                    "--setenv=QT_X11_NO_MITSHM=1"]
        # Electron/Chromium and QtWebEngine launch flags live in
        # flatpak_provider.launch_argv(), the single launch authority.  Keeping
        # them there means both the Home launcher (/apps/exec) and
        # /flatpak/launch receive identical Wayland/software/sandbox flags, so
        # apps installed from Software work without a per-app patch.
        if as_user:
            user = self._app_store().session_user
            if user:
                cmd += ["--uid=%s" % user, "--gid=%s" % user,
                        "--property=SupplementaryGroups=audio"]
        cmd += argv
        # Apply the launch rotation BEFORE the compositor sees the new client.
        # Rotating a GTK/Electron window while it is still creating its first
        # surface races the resize and can crash it (observed as a GTK
        # scale-factor SEGV in Caprine).  A pre-launch transform means the app
        # is born in the configured orientation.
        self._apply_app_default_orientation(target_id)
        t_exec_request = time.monotonic()
        try:
            if target_id == SOFTWARE_ID and argv == ["/usr/lib/nuxel/nuxel-software"]:
                proc = _start_software(cmd)
            else:
                proc = subprocess.run(cmd, capture_output=True, timeout=15)
        except (OSError, subprocess.TimeoutExpired) as exc:
            logger.error("native launch failed for %s: %s", target_id, exc)
            return ({"success": False, "error": "launch_failed",
                     "app_id": target_id, "detail": str(exc)}, 500)
        if proc.returncode != 0:
            err = (proc.stderr or b"").decode("utf-8", "replace").strip()
            logger.error("native launch refused id=%s rc=%s err=%s", target_id, proc.returncode, err)
            return ({"success": False, "error": "launch_failed",
                     "app_id": target_id, "detail": err or ("rc=%s" % proc.returncode)}, 500)
        t_accepted = time.monotonic()
        timing_ms = {
            "request_to_focus_probe": round((t_focus_probe - t_start) * 1000.0, 3),
            "focus_probe_to_provider_lookup": round((t_probe - t_focus_probe) * 1000.0, 3),
            "provider_lookup_to_exec": round((t_exec_request - t_probe) * 1000.0, 3),
            "systemd_run_accept": round((t_accepted - t_exec_request) * 1000.0, 3),
            "request_to_launch_accepted": round((t_accepted - t_start) * 1000.0, 3),
        }
        if plan is None and not spoof_cfg:
            with _LAUNCH_PLAN_LOCK:
                _LAUNCH_PLAN_CACHE[target_id] = (
                    time.monotonic(),
                    {"flatpak_argv": flatpak_argv, "reg_app": _reg_app,
                     "is_flatpak": is_flatpak},
                )
        # The Home surface is a fullscreen toplevel.  A newly launched native
        # app maps behind it unless we (a) leave Home fullscreen/minimize it and
        # (b) maximize the app.  Do that asynchronously once the toplevel exists;
        # the layer-shell top bar and nav dock then remain visible over it.
        try:
            subprocess.Popen(
                ["/usr/lib/nuxel/nuxel-focus-app.sh", surface_id],
                env=dict(os.environ, XDG_RUNTIME_DIR="/run/nuxel-wayland",
                         WAYLAND_DISPLAY="wayland-0"),
                stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL, start_new_session=True)
        except OSError as exc:
            logger.warning("native focus helper failed for %s: %s", target_id, exc)

        # PWNAGE-54000: do NOT block the launcher for up to 10 seconds waiting
        # for a toplevel.  systemd-run has already accepted the job; the focus
        # helper and the verification thread below observe the real surface and
        # log it.  The UI gets an immediate, honest "requested" result and the
        # app appears as soon as GTK/WebKit maps it.  A launch failure is still
        # visible in the journal and in /run/nuxel-app-launch.json.
        import threading
        def _verify_launch():
            process_alive = False
            surface_seen = False
            outcome = "starting"
            matched_surface = None
            verify_start = time.monotonic()
            surface_ms = None
            for _ in range(120):
                try:
                    st = subprocess.run(
                        ["/usr/bin/systemctl", "show", unit, "--property=ActiveState",
                         "--property=Result", "--property=MainPID", "--no-pager"],
                        capture_output=True, timeout=2, text=True)
                    fields = dict(line.split("=", 1) for line in st.stdout.splitlines() if "=" in line)
                    process_alive = fields.get("ActiveState") in ("active", "activating")
                    if fields.get("Result") not in (None, "success"):
                        outcome = "exited:" + fields.get("Result", "unknown")
                        break
                except (OSError, subprocess.TimeoutExpired, ValueError):
                    pass
                try:
                    tl = subprocess.run(
                        ["/usr/lib/nuxel/nuxel-foreign-toplevel", "list"],
                        env=dict(os.environ, XDG_RUNTIME_DIR="/run/nuxel-wayland",
                                 WAYLAND_DISPLAY="wayland-0"),
                        capture_output=True, timeout=2, text=True)
                    ids = re.findall(r"app_id=([^\s]+)", tl.stdout or "")
                    titles = re.findall(r"title=([^\n]+?)\s+app_id=", tl.stdout or "")
                    matched_surface = surface_id_matches(surface_id, ids + titles)
                    surface_seen = bool(matched_surface)
                except (OSError, subprocess.TimeoutExpired):
                    pass
                if surface_seen:
                    outcome = "visible"
                    surface_ms = round((time.monotonic() - t_start) * 1000.0, 3)
                    break
                time.sleep(0.25)
            if not surface_seen and outcome == "starting":
                outcome = "no_surface_timeout"
            logger.info("native app evidence id=%s unit=%s process_alive=%s surface_seen=%s "
                        "surface=%s outcome=%s t3_surface_ms=%s",
                        target_id, unit, process_alive, surface_seen,
                        matched_surface or "-", outcome, surface_ms)
            try:
                doc = {"schema_version": 2, "app_id": target_id, "unit": unit,
                       "argv": argv, "is_flatpak": is_flatpak,
                       "process_alive": process_alive, "surface_seen": surface_seen,
                       "matched_surface": matched_surface, "outcome": outcome,
                       "timing_ms": dict(timing_ms, t3_surface=surface_ms,
                                         verify_window=round((time.monotonic() - verify_start) * 1000.0, 3)),
                       "launch_epoch": time.time() - (time.monotonic() - t_start),
                       "updated_epoch": time.time()}
                path = "/run/nuxel-app-launch.json"
                with open(path + ".tmp", "w") as fh:
                    json.dump(doc, fh, sort_keys=True)
                os.replace(path + ".tmp", path)
            except OSError:
                pass
        threading.Thread(target=_verify_launch, name="nuxel-app-verify", daemon=True).start()
        return ({"success": True, "launched": True, "app_id": target_id,
                 "unit": unit, "action": "exec", "argv": argv,
                 "process_alive": True, "surface_seen": False,
                 "outcome": "launch_requested", "timing_ms": timing_ms}, 200)

    def _keyboard_visible(self):
        try:
            with open("/run/nuxel-keyboard.visible", "r") as fh:
                return fh.read().strip() == "1"
        except OSError:
            return False

    def _hide_keyboard_native(self):
        """Dismiss the compositor OSK without backgrounding the app."""
        env = dict(os.environ)
        env.update({"XDG_RUNTIME_DIR": "/run/nuxel-wayland",
                    "WAYLAND_DISPLAY": "wayland-0"})
        try:
            proc = subprocess.run(["/usr/lib/nuxel/nuxel-foreign-toplevel", "hide-keyboard"],
                                  env=env, capture_output=True, text=True, timeout=6)
            return proc.returncode == 0
        except (OSError, subprocess.TimeoutExpired):
            return False

    _home_lock = threading.Lock()

    def _toplevel_snapshot(self, env):
        """Return a parsed compositor toplevel snapshot (read-only)."""
        try:
            proc = subprocess.run(
                ["/usr/lib/nuxel/nuxel-foreign-toplevel", "list"],
                env=env, capture_output=True, timeout=8)
        except (OSError, subprocess.TimeoutExpired) as exc:
            return None, str(exc)
        if proc.returncode != 0:
            return None, "toplevel_list_rc=%s" % proc.returncode
        windows = []
        for line in (proc.stdout or b"").decode("utf-8", "replace").splitlines():
            if not line.startswith("WIN "):
                continue
            item = {}
            for part in line[4:].split(" "):
                if "=" in part:
                    k, v = part.split("=", 1)
                    item[k] = v
            item["home"] = (item.get("app_id") == "nuxel-pwa-host" or
                            item.get("title") == "Nuxel")
            item["activated"] = item.get("act") == "1"
            item["minimized"] = item.get("min") == "1"
            item["fullscreen"] = item.get("fs") == "1"
            item["maximized"] = item.get("max") == "1"
            windows.append(item)
        return windows, None

    def _phone_app_roots(self):
        """Arrange foreground phone apps for Home: the three phone apps return
        to their list/root page (their own well-defined Home position) instead
        of staying on a thread/detail page behind the launcher."""
        env = dict(os.environ)
        env.update({"XDG_RUNTIME_DIR": "/run/nuxel-wayland",
                    "WAYLAND_DISPLAY": "wayland-0"})
        try:
            proc = subprocess.run(["/usr/lib/nuxel/nuxel-foreign-toplevel", "list"],
                                  env=env, capture_output=True, timeout=5, text=True)
        except (OSError, subprocess.TimeoutExpired, RuntimeError):
            return
        active = [ln for ln in (proc.stdout or "").splitlines()
                  if ln.startswith("WIN ") and " act=1 " in ln]
        for line in active:
            m = re.search(r"app_id=(\S+)", line)
            if not m or m.group(1) not in self.PHONE_NATIVE_ROOT_APPS:
                continue
            try:
                fd = os.open("/run/nuxel-phone-home.cmd", os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)
                try:
                    os.write(fd, ("back\n" if m.group(1) == "org.nuxel.Messages" else "root\n").encode())
                finally:
                    os.close(fd)
            except OSError:
                pass

    def _home_action(self):
        """Return to Home and prove that no invisible app surface remains.

        The compositor's ``home`` action is idempotent.  phoc does not implement
        request_minimize, so nuxel-foreign-toplevel first clears fullscreen and
        maximized state; this method then verifies the real toplevel inventory
        and retries once if a non-Home window is still active/fullscreen.  It
        never kills the application.
        """
        if self._keyboard_visible():
            self._hide_keyboard_native()
        self._phone_app_roots()
        env = dict(os.environ)
        env.update({"XDG_RUNTIME_DIR": "/run/nuxel-wayland",
                    "WAYLAND_DISPLAY": "wayland-0"})
        argv = ["/usr/lib/nuxel/nuxel-foreign-toplevel", "home"]
        started = time.time()
        attempts = []
        converged = False
        last_out = ""
        with self._home_lock:
            for attempt in range(3):
                try:
                    proc = subprocess.run(argv, env=env, capture_output=True, timeout=10)
                except (OSError, subprocess.TimeoutExpired) as exc:
                    logger.error("home action failed: %s", exc)
                    return ({"success": False, "error": "home_action_failed",
                             "detail": str(exc)}, 500)
                out = (proc.stdout or b"").decode("utf-8", "replace")
                last_out = out.strip()
                # The helper itself is event-driven: it waits on compositor
                # state events until Home is active and no non-Home toplevel is
                # active/fullscreen (bounded).  Do not add a fixed sleep here.
                windows, err = self._toplevel_snapshot(env)
                left_active = []
                left_fullscreen = []
                left_unminimized = []
                home_active = False
                if windows is not None:
                    for w in windows:
                        if w.get("home"):
                            home_active = bool(w.get("activated")) and not bool(w.get("minimized"))
                            continue
                        if w.get("activated"):
                            left_active.append(w.get("app_id") or w.get("title") or "?")
                        if w.get("fullscreen"):
                            left_fullscreen.append(w.get("app_id") or w.get("title") or "?")
                        if not w.get("minimized"):
                            left_unminimized.append(w.get("app_id") or w.get("title") or "?")
                helper_settled = "settled=1" in last_out
                attempts.append({
                    "attempt": attempt + 1, "rc": proc.returncode,
                    "stdout": last_out, "list_error": err,
                    "home_active": home_active,
                    "helper_settled": helper_settled,
                    "left_active": left_active,
                    "left_fullscreen": left_fullscreen,
                    "left_unminimized": left_unminimized,
                })
                converged = (windows is not None and home_active and
                             not left_active and not left_fullscreen)
                logger.info("home action attempt=%d rc=%s converged=%s left_active=%s "
                            "left_fullscreen=%s out=%s", attempt + 1, proc.returncode,
                            converged, left_active, left_fullscreen, last_out)
                if converged or proc.returncode != 0:
                    break
        self._reconcile_app_scopes_after_home()
        self._restore_home_orientation()
        receipt = {
            "schema_version": 1,
            "action": "home",
            "started_epoch": started,
            "finished_epoch": time.time(),
            "converged": converged,
            "input_clear": converged,
            "attempts": attempts,
            "foreground_state_file": "/run/nuxel/foreground.state",
        }
        try:
            path = "/run/nuxel/home-transition.json"
            with open(path + ".tmp", "w") as fh:
                json.dump(receipt, fh, sort_keys=True)
            os.replace(path + ".tmp", path)
        except OSError as exc:
            logger.warning("could not write home transition receipt: %s", exc)
        # `success` is the transport result; `converged` is the real lifecycle
        # truth.  The launcher must not claim Home is interactive when a foreign
        # fullscreen surface is still above it.
        return ({"success": True, "action": "home",
                 "rc": attempts[-1]["rc"] if attempts else None,
                 "converged": converged, "input_clear": converged,
                 "attempts": len(attempts),
                 "output": last_out}, 200)

    def _close_foreground_action(self):
        """Close the activated non-Home toplevel (long Back). Never closes Home
        or the launcher host, and the fixed argv is resolved here (no client
        path). Uses the compositor's foreign-toplevel `close`, not a kill."""
        if self._keyboard_visible():
            # Back's first precedence rule is keyboard dismissal, even for a
            # native/GTK app (e.g. Software's search field).
            self._hide_keyboard_native()
            return ({"success": True, "action": "hide-keyboard",
                     "handled": True, "at_root": False, "method": "osk-dismiss"}, 200)
        env = dict(os.environ)
        env.update({"XDG_RUNTIME_DIR": "/run/nuxel-wayland",
                    "WAYLAND_DISPLAY": "wayland-0"})
        argv = ["/usr/lib/nuxel/nuxel-foreign-toplevel", "close-foreground"]
        try:
            proc = subprocess.run(argv, env=env, capture_output=True, timeout=10)
        except (OSError, subprocess.TimeoutExpired) as exc:
            logger.error("close-foreground action failed: %s", exc)
            return ({"success": False, "error": "close_foreground_failed",
                     "detail": str(exc)}, 500)
        out = (proc.stdout or b"").decode("utf-8", "replace")
        closed_ids = re.findall(r"CLOSE_ACTION app_id=(\S+)", out)
        killed_units = []
        for app_id in closed_ids:
            killed_units.extend(self._force_stop_app_units(app_id))
        logger.info("close-foreground action rc=%s closed=%s killed_units=%s out=%s",
                    proc.returncode, closed_ids, killed_units, out.strip())
        return ({"success": proc.returncode == 0, "action": "close-foreground",
                 "closed_apps": closed_ids, "killed_units": killed_units,
                 "rc": proc.returncode, "output": out.strip()}, 200)

    def _close_app_action(self, app_id, force=False):
        """Close one exact native toplevel by app id.

        Graceful: compositor request_close only.  Force: the same close, then a
        bounded stop/SIGKILL of that app's own transient systemd units.  Home,
        Phoc, the bridge and every system service are excluded by identity.
        """
        if not isinstance(app_id, str) or not APP_ID_RE.match(app_id):
            return ({"success": False, "error": "invalid_app_id"}, 400)
        env = dict(os.environ)
        env.update({"XDG_RUNTIME_DIR": "/run/nuxel-wayland",
                    "WAYLAND_DISPLAY": "wayland-0"})
        # Registry ids and compositor ids differ for many Flatpaks (Caprine,
        # Ferdium, ...).  Close the real surface but force-stop the unit using
        # the caller's original id.
        surface_id = (self._resolve_surface_id(app_id)
                      or self.NATIVE_SURFACE_ID.get(app_id, app_id))
        argv = ["/usr/lib/nuxel/nuxel-foreign-toplevel", "close", surface_id]
        try:
            proc = subprocess.run(argv, env=env, capture_output=True, timeout=8)
        except (OSError, subprocess.TimeoutExpired) as exc:
            logger.error("close app %s failed: %s", app_id, exc)
            return ({"success": False, "error": "close_failed", "detail": str(exc)}, 500)
        out = (proc.stdout or b"").decode("utf-8", "replace")
        closed = re.findall(r"CLOSE_ACTION app_id=(\S+)", out)
        killed = self._force_stop_app_units(app_id) if force else []
        logger.info("close app=%s surface=%s force=%s rc=%s closed=%s killed=%s out=%s",
                    app_id, surface_id, force, proc.returncode, closed, killed, out.strip())
        return ({"success": proc.returncode == 0, "action": "force-close" if force else "close",
                 "app_id": app_id, "surface_id": surface_id,
                 "closed_apps": closed, "killed_units": killed,
                 "rc": proc.returncode, "output": out.strip()}, 200)

    def _force_stop_app_units(self, app_id):
        """Bounded force-stop for a native app's own transient unit.

        The foreign-toplevel close request is polite; a hung app can ignore it.
        Long Back is explicitly a force-kill, so stop/final-kill only the
        transient `nuxel-app-<suffix>-<ms>` units for this exact app id.  The
        launcher, Phoc, the bridge and every system service are excluded.
        """
        if not isinstance(app_id, str) or not APP_ID_RE.match(app_id):
            return []
        prefixes = self._app_unit_prefixes(app_id)
        try:
            units = subprocess.run(
                ["/usr/bin/systemctl", "list-units", "--all", "--no-legend",
                 "--plain", "nuxel-app-*"],
                capture_output=True, timeout=4, text=True).stdout
        except (OSError, subprocess.TimeoutExpired):
            return []
        stopped = []
        for line in units.splitlines():
            parts = line.split()
            if not parts or not any(parts[0].startswith(p) for p in prefixes):
                continue
            unit = parts[0]
            try:
                subprocess.run(["/usr/bin/systemctl", "stop", "--no-block", unit],
                               capture_output=True, timeout=4)
                subprocess.run(["/usr/bin/systemctl", "kill", "--kill-whom=all",
                                "--signal=SIGKILL", unit],
                               capture_output=True, timeout=4)
                stopped.append(unit)
            except (OSError, subprocess.TimeoutExpired):
                continue
        return stopped

    def _send_native_back_key(self, app_id, key=None):
        env = dict(os.environ)
        env.update({"XDG_RUNTIME_DIR": "/run/nuxel-wayland",
                    "WAYLAND_DISPLAY": "wayland-0"})
        key = key or ("escape" if app_id == "vlc" else "alt-left")
        if key == "escape":
            argv = ["/usr/bin/wtype", "-k", "Escape"]
        else:
            argv = ["/usr/bin/wtype", "-M", "alt", "-k", "Left", "-m", "alt"]
        try:
            proc = subprocess.run(argv, env=env, capture_output=True, timeout=5)
        except (OSError, subprocess.TimeoutExpired) as exc:
            logger.warning("native back key failed for %s: %s", app_id, exc)
            return False
        if proc.returncode != 0:
            logger.warning("native back key rc=%s app=%s err=%s",
                           proc.returncode, app_id,
                           (proc.stderr or b"").decode("utf-8", "replace")[:300])
        return proc.returncode == 0

    # PWNAGE-90000 Back adapter registry.
    #
    # A key injection proves delivery, not history depth: the result therefore
    # says handled+verified:false and NEVER claims at_root.  Only an app-owned
    # state document (the native browser FIFO) can confirm at_root.  Unknown
    # apps return status=unsupported and stay foreground; absence of an adapter
    # is not evidence that the app has no internal Back step.
    NATIVE_BACK_SHORTCUTS = {
        "org.mozilla.firefox": ("alt-left", "explicit-shortcut"),
        "org.nuxel.BrowserNative": ("alt-left", "explicit-shortcut"),
        "com.stremio.Stremio": ("alt-left", "explicit-shortcut"),
        "org.gnome.FileRoller": ("alt-left", "explicit-shortcut"),
        "org.gnome.Loupe": ("alt-left", "explicit-shortcut"),
        "org.gnome.Papers": ("alt-left", "explicit-shortcut"),
        "org.videolan.VLC": ("escape", "explicit-shortcut"),
        "vlc": ("escape", "explicit-shortcut"),
        # The three Nuxel phone apps publish their own navigation stack (the
        # inbox list + thread) over org.nuxel.Back; a compositor-level Back key
        # is never needed for them.
    }

    # The native phone apps implement the org.nuxel.Back contract on their
    # own only if they register it.  Until then their verified in-app state is
    # simple and authoritative: they always land on their root list on launch,
    # so Back is `at_root` and the launcher returns Home (minimize, not kill).
    PHONE_NATIVE_ROOT_APPS = {
        "org.nuxel.Messages", "org.nuxel.Contacts", "org.nuxel.Dialer",
    }

    @staticmethod
    def _back_result(status, foreground, handled=False, at_root=False,
                     method="none", detail=None, request_id=None, session=None,
                     verified=False):
        doc = {
            "success": status not in ("failed",),
            "foreground": foreground,
            "status": status,
            "handled": bool(handled),
            "at_root": bool(at_root),
            "method": method,
            "verified": bool(verified),
        }
        if detail:
            doc["detail"] = str(detail)[:200]
        if request_id is not None:
            doc["request_id"] = request_id
        if session is not None:
            doc["session"] = session
        return doc

    def _native_back_action(self, request_id=None, session=None):
        """Short Back for the foreground native/Flatpak app.

        Typed result contract:
          handled     a real in-app navigation action was delivered
          at_root     app-owned state confirms there is no further Back step
          unsupported no verified adapter/state API; keep the app foreground
          failed      the adapter ran but delivery failed
          pending     a request is already in flight
        Keyboard dismissal keeps global precedence.
        """
        t0 = time.monotonic()
        if self._keyboard_visible():
            self._hide_keyboard_native()
            return (self._back_result("handled", None, handled=True,
                                      method="osk-dismiss", request_id=request_id,
                                      session=session), 200)
        env = dict(os.environ)
        env.update({"XDG_RUNTIME_DIR": "/run/nuxel-wayland",
                    "WAYLAND_DISPLAY": "wayland-0"})
        try:
            proc = subprocess.run(["/usr/lib/nuxel/nuxel-foreign-toplevel", "list"],
                                  env=env, capture_output=True, timeout=10)
        except (OSError, subprocess.TimeoutExpired) as exc:
            logger.error("native back list failed: %s", exc)
            return (self._back_result("failed", None, detail="back_list_failed",
                                      request_id=request_id, session=session), 500)
        out = (proc.stdout or b"").decode("utf-8", "replace")
        foreground = None
        for line in out.splitlines():
            if line.startswith("WIN ") and " act=1 " in line and "app_id=nuxel-pwa-host" not in line:
                foreground = line
        if not foreground:
            return (self._back_result("at_root", None, at_root=True,
                                      method="home", detail="no foreground native app",
                                      request_id=request_id, session=session,
                                      verified=True), 200)
        app_id = ""
        m = re.search(r"app_id=(\S+)", foreground)
        if m:
            app_id = m.group(1)
        logger.info("native back request app=%s request_id=%s session=%s elapsed_ms=%.1f",
                    app_id, request_id, session,
                    (time.monotonic() - t0) * 1000.0)

        if app_id in self.PHONE_NATIVE_ROOT_APPS:
            # Back from a phone app returns Home without killing the app; the
            # process stays resident so reopening it is instant.
            return (self._back_result("at_root", app_id, at_root=True,
                                      method="phone-app-root", verified=True,
                                      request_id=request_id, session=session), 200)

        shortcut = self.NATIVE_BACK_SHORTCUTS.get(app_id)
        if shortcut:
            key, method = shortcut
            ok = self._send_native_back_key(app_id, key=key)
            if not ok:
                return (self._back_result("failed", app_id, method=method,
                                          detail="key delivery failed",
                                          request_id=request_id, session=session), 200)
            return (self._back_result("handled", app_id, handled=True,
                                      method=method, verified=False,
                                      detail="key delivered; app state not exposed",
                                      request_id=request_id, session=session), 200)

        # The in-tree native browser publishes its real navigation state.
        if "browser" in app_id.lower() or app_id == "org.nuxel.BrowserNative":
            state = {}
            try:
                with open("/run/nuxel-browser.state", "r") as f:
                    state = json.loads(f.read())
            except (OSError, ValueError):
                return (self._back_result("unsupported", app_id,
                                          method="app-protocol",
                                          detail="browser state unavailable",
                                          request_id=request_id, session=session), 200)
            # PWNAGE-96000: an open browser menu is a Back target.  The
            # browser's own FIFO handler closes the popover before touching
            # history, so Back never traps the user in an overlay.
            if not bool(state.get("can_go_back", False)) and not bool(state.get("menu_open", False)):
                return (self._back_result("at_root", app_id, at_root=True,
                                          method="app-protocol", verified=True,
                                          request_id=request_id, session=session), 200)
            ctrl = "/run/nuxel-browser.cmd"
            try:
                fd = os.open(ctrl, os.O_WRONLY | os.O_NONBLOCK)
                try:
                    os.write(fd, b"back\n")
                finally:
                    os.close(fd)
            except OSError as exc:
                logger.error("native back fifo write failed: %s", exc)
                return (self._back_result("failed", app_id, method="app-protocol",
                                          detail="back fifo write failed",
                                          request_id=request_id, session=session), 500)
            logger.info("native back handled foreground=%s method=app-protocol", app_id)
            return (self._back_result("handled", app_id, handled=True,
                                      method="app-protocol", verified=True,
                                      request_id=request_id, session=session), 200)

        # No adapter and no state API: be truthful.  The launcher keeps the app
        # foreground and shows a subtle notice instead of unexpectedly hiding it.
        return (self._back_result("unsupported", app_id,
                                  method="none",
                                  detail="no verified in-app Back adapter",
                                  request_id=request_id, session=session), 200)

    def _list_toplevels(self):
        """Return the compositor's real toplevel inventory (read-only).

        Recents needs native windows too; the PWA session map alone only knows
        iframes.  This endpoint never acts on a window and never invents one.
        """
        env = dict(os.environ)
        env.update({"XDG_RUNTIME_DIR": "/run/nuxel-wayland",
                    "WAYLAND_DISPLAY": "wayland-0"})
        try:
            proc = subprocess.run(["/usr/lib/nuxel/nuxel-foreign-toplevel", "list"],
                                  env=env, capture_output=True, timeout=10)
        except (OSError, subprocess.TimeoutExpired) as exc:
            return ({"success": False, "error": "toplevel_list_failed",
                     "detail": str(exc)}, 500)
        out = (proc.stdout or b"").decode("utf-8", "replace")
        windows = []
        for line in out.splitlines():
            if not line.startswith("WIN "):
                continue
            item = {}
            for part in line[4:].split(" "):
                if "=" in part:
                    k, v = part.split("=", 1)
                    item[k] = v
            item["maximized"] = item.get("max") == "1"
            item["minimized"] = item.get("min") == "1"
            item["activated"] = item.get("act") == "1"
            item["fullscreen"] = item.get("fs") == "1"
            item["home"] = (item.get("app_id") == "nuxel-pwa-host" or
                            item.get("title") == "Nuxel")
            windows.append(item)
        return ({"success": proc.returncode == 0, "windows": windows,
                 "count": len(windows), "source": "zwlr-foreign-toplevel"}, 200)

    def _close_toplevel(self, app_id):
        """Close one named native toplevel for the Recents close button/swipe."""
        if not app_id or not re.match(r"^[A-Za-z0-9._:-]+$", app_id):
            return ({"success": False, "error": "invalid_app_id"}, 400)
        env = dict(os.environ)
        env.update({"XDG_RUNTIME_DIR": "/run/nuxel-wayland",
                    "WAYLAND_DISPLAY": "wayland-0"})
        surface_id = (self._resolve_surface_id(app_id)
                      or self.NATIVE_SURFACE_ID.get(app_id, app_id))
        try:
            proc = subprocess.run(["/usr/lib/nuxel/nuxel-foreign-toplevel", "close", surface_id],
                                  env=env, capture_output=True, timeout=10)
        except (OSError, subprocess.TimeoutExpired) as exc:
            return ({"success": False, "error": "close_failed", "detail": str(exc)}, 500)
        out = (proc.stdout or b"").decode("utf-8", "replace")
        # Closing the app ends its orientation claim now; restoring the captured
        # previous policy here (not only on the next watcher tick) keeps the
        # exit transition flicker-free and deterministic.
        try:
            release_app_orientation(app_id)
        except Exception as exc:  # noqa: BLE001
            logger.warning("orientation scope release on close failed: %s", exc)
        killed = self._force_stop_app_units(app_id)
        return ({"success": proc.returncode == 0, "action": "close", "app_id": app_id,
                 "surface_id": surface_id, "killed_units": killed,
                 "output": out.strip()}, 200)

    def _activate_toplevel(self, app_id):
        """Activate a specific native toplevel by app_id (recents switch)."""
        if not app_id or not re.match(r"^[A-Za-z0-9._-]+$", app_id):
            return ({"success": False, "error": "invalid_app_id"}, 400)
        env = dict(os.environ)
        env.update({"XDG_RUNTIME_DIR": "/run/nuxel-wayland",
                    "WAYLAND_DISPLAY": "wayland-0"})
        surface_id = (self._resolve_surface_id(app_id)
                      or self.NATIVE_SURFACE_ID.get(app_id, app_id))
        try:
            proc = subprocess.run(["/usr/lib/nuxel/nuxel-foreign-toplevel", "activate", surface_id],
                                  env=env, capture_output=True, timeout=10)
        except (OSError, subprocess.TimeoutExpired) as exc:
            logger.error("activate action failed: %s", exc)
            return ({"success": False, "error": "activate_failed",
                     "detail": str(exc)}, 500)
        out = (proc.stdout or b"").decode("utf-8", "replace")
        # Activating a backgrounded app is a foreground transition too.  The
        # launcher's resume path passes the compositor surface id (Caprine),
        # not the registry id, so resolve through the shared matcher.
        self._apply_app_default_orientation(app_id or surface_id)
        return ({"success": True, "action": "activate", "app_id": app_id,
                 "surface_id": surface_id, "rc": proc.returncode,
                 "output": out.strip()}, 200)

    def _classify_backends(self):
        """Probe live D-Bus backend providers to classify each data source.

        Honest-reporting helper (briq-8): for the VM verification we must be
        explicit about which backend layer produced a value. This probes the
        well-known D-Bus names of ModemManager, NetworkManager and GeoClue and
        reports LIVE when the service is present and reachable, else MOCK.
        """
        names = {
            "ModemManager":       "org.freedesktop.ModemManager1",
            "NetworkManager":     "org.freedesktop.NetworkManager",
            "GeoClue2":           "org.freedesktop.GeoClue2",
        }
        providers = {"ModemManager": None, "NetworkManager": None, "GeoClue2": None}
        try:
            bus = dbus.SystemBus()
            owner_obj = bus.get_object('org.freedesktop.DBus', '/org/freedesktop/DBus')
            dbus_iface = dbus.Interface(owner_obj, 'org.freedesktop.DBus')
            for layer, name in names.items():
                try:
                    owner = dbus_iface.GetNameOwner(name)
                    providers[layer] = "live" if (owner and str(owner).strip()) else "mock"
                except Exception:
                    providers[layer] = "mock"
        except Exception:
            # D-Bus unreachable -> nothing can be live
            providers = {"ModemManager": "mock", "NetworkManager": "mock", "GeoClue2": "mock"}
        return providers

    def _call_bridge(self, method, *args):
        """Call a nuxel-bridge D-Bus method.

        Falls back to mock data when D-Bus bridge is not available (VM dev mode).
        ALWAYS returns a dict with 'success' key — never lets traceback propagate.
        """
        try:
            bus = dbus.SystemBus()
            bridge = bus.get_object('org.nuxel.Bridge', '/org/nuxel/Bridge')
            iface = dbus.Interface(bridge, 'org.nuxel.Bridge')
            dbus_method = getattr(iface, method)
            result = dbus_method(*args, timeout=BRIDGE_DBUS_TIMEOUT_SECONDS)
            return json.loads(result)
        except dbus.exceptions.DBusException as e:
            # Honesty (audit briq-12): NEVER disguise a dead or slow bridge as a
            # mock success. A mock/fallback body can hide a broken bridge, so
            # surface the D-Bus failure explicitly with data_source=dbus-error.
            logger.warning("D-Bus call %s failed: %s — returning explicit dbus-error (no mock)", method, e)
            return {
                "success": False,
                "error": "Bridge D-Bus call %s failed: %s" % (method, e),
                "data_source": "dbus-error",
                "vm_mode": True,
                "backend_audit": self._classify_backends(),
            }
        except Exception as e:
            logger.error("Unexpected error in D-Bus call %s: %s", method, e)
            return {"success": False, "error": str(e), "vm_mode": True}

    RADIO_BUS_ADDR = "unix:path=/run/nuxel-wayland/bus"
    RADIO_NAME = "nl.nuxel.Radio1"
    RADIO_PATH = "/nl/nuxel/Radio1"

    @staticmethod
    def _dict_str(doc, key):
        try:
            return str(doc.get(key)) if key in doc else ""
        except Exception:
            return ""

    def _wifi_signal_from_nm(self):
        """Serving-AP Strength (0..100), frequency and SSID from NetworkManager.

        The status bar needs a real strength to draw green signal arcs.  Reads
        only the active AP of an activated Wi-Fi device; returns {} when the
        link is down or the property is unavailable (never a fabricated 100).
        """
        try:
            bus = dbus.SystemBus()
            nm = bus.get_object('org.freedesktop.NetworkManager',
                                '/org/freedesktop/NetworkManager')
            mgr = dbus.Interface(nm, 'org.freedesktop.NetworkManager')
            for dev_path in mgr.GetDevices():
                dev = bus.get_object('org.freedesktop.NetworkManager', dev_path)
                dp = dbus.Interface(dev, 'org.freedesktop.DBus.Properties')
                if int(dp.Get('org.freedesktop.NetworkManager.Device', 'DeviceType')) != 2:
                    continue
                ap_path = str(dp.Get('org.freedesktop.NetworkManager.Device.Wireless',
                                     'ActiveAccessPoint') or '')
                if not ap_path or ap_path == '/':
                    continue
                ap = bus.get_object('org.freedesktop.NetworkManager', ap_path)
                ap_props = dbus.Interface(ap, 'org.freedesktop.DBus.Properties')
                get = lambda k: ap_props.Get('org.freedesktop.NetworkManager.AccessPoint', k)
                try:
                    strength = int(get('Strength'))
                except Exception:
                    strength = None
                try:
                    freq = int(get('Frequency'))
                except Exception:
                    freq = None
                try:
                    ssid = bytes(get('Ssid')).decode('utf-8', 'replace')
                except Exception:
                    ssid = ''
                try:
                    bssid = str(get('HwAddress') or '')
                except Exception:
                    bssid = ''
                return {'wifi_strength': strength, 'wifi_frequency': freq,
                        'wifi_ssid': ssid, 'wifi_bssid': bssid}
        except Exception:
            pass
        return {}

    def _cellular_from_radiod(self):
        """Real LTE/IMS facts from radiod (root session bus).

        `connected` is true when a bearer is genuinely usable: CS registered OR
        IMS registered (LTE routinely DENIES CS and carries voice/SMS over IMS).
        `quality`/`valid` come from the live serving-cell RSRP measurement; the
        status bar keeps the last green count across the unmeasured gaps.
        """
        out = {'connected': False, 'ims_registered': False,
               'cs_registered': False, 'cs_state': 'unknown',
               'reject_cause': None, 'rsrp': None, 'rssi': None,
               'quality': None, 'valid': False, 'volte': False}
        try:
            bus = dbus.bus.BusConnection(self.RADIO_BUS_ADDR)
            try:
                obj = bus.get_object(self.RADIO_NAME, self.RADIO_PATH)
                iface = dbus.Interface(obj, self.RADIO_NAME)
                try:
                    voice = iface.GetVoiceStatus()
                    out['cs_state'] = self._dict_str(voice, 'registration')
                    cause = self._dict_str(voice, 'registration_cause')
                    if cause and cause != 'unknown':
                        try:
                            out['reject_cause'] = int(cause)
                        except ValueError:
                            pass
                    out['volte'] = self._dict_str(voice, 'volte') == 'available'
                except Exception:
                    pass
                out['cs_registered'] = out['cs_state'] == 'registered'
                try:
                    ims = iface.GetImsStatus()
                    out['ims_registered'] = (self._dict_str(ims, 'registered') == 'true'
                                             or self._dict_str(ims, 'state') == 'registered')
                except Exception:
                    pass
                try:
                    rsrp, rssi, quality, valid = iface.GetSignalInfo()
                    out['rsrp'] = int(rsrp)
                    out['rssi'] = int(rssi)
                    out['quality'] = int(quality)
                    out['valid'] = bool(valid)
                except Exception:
                    pass
                out['connected'] = bool(out['cs_registered'] or out['ims_registered'])
                return out
            finally:
                bus.close()
        except Exception as exc:
            out['error'] = str(exc)
            return out

    def _radio_mobile_data_state(self):
        """Authoritative mobile-data (LTE internet) state from radiod.

        radiod owns the EPS bearer and the rmnet0 data link: its
        GetDataSessionState `mobile_data_enabled` is the real "is LTE internet
        up" fact.  This is preferred over the bridge-side file/interface
        heuristic, which has no knowledge of whether the CP bearer is actually
        attached (a stale preference or a boot race could otherwise paint the
        Quick Settings tile OFF while LTE is demonstrably carrying traffic).
        Returns None when radiod is unreachable so callers fall back.
        """
        try:
            bus = dbus.bus.BusConnection(self.RADIO_BUS_ADDR)
            try:
                obj = bus.get_object(self.RADIO_NAME, self.RADIO_PATH)
                iface = dbus.Interface(obj, self.RADIO_NAME)
                doc = iface.GetDataSessionState()
                if not isinstance(doc, dict):
                    return None
                enabled = self._dict_str(doc, 'mobile_data_enabled') == 'true'
                connection = self._dict_str(doc, 'connection_state') or 'unknown'
                return {'enabled': enabled, 'connection_state': connection,
                        'source': 'radiod:GetDataSessionState', 'raw': dict(doc)}
            finally:
                bus.close()
        except Exception as exc:
            logger.warning('radiod GetDataSessionState failed: %s', exc)
            return None

    def _radio_mobile_data_set(self, enabled):
        """Start/stop the real LTE data session via radiod.

        `ip link set rmnet0 down` is not a disconnect: radiod's 30 s link
        watchdog re-applies the bearer and re-raises rmnet0, so the owner's
        tap never stuck.  StopDataSession releases the CP PDP context (and
        persists the preference); StartDataSession attaches the default EPS
        bearer again.  Returns None on failure so callers fall back.
        """
        try:
            bus = dbus.bus.BusConnection(self.RADIO_BUS_ADDR)
            try:
                obj = bus.get_object(self.RADIO_NAME, self.RADIO_PATH)
                iface = dbus.Interface(obj, self.RADIO_NAME)
                if enabled:
                    ok = bool(iface.StartDataSession('internet', 1))
                else:
                    ok = bool(iface.StopDataSession())
                return {'success': ok, 'source': 'radiod',
                        'verb': 'StartDataSession' if enabled else 'StopDataSession',
                        'enabled_requested': enabled}
            finally:
                bus.close()
        except Exception as exc:
            logger.warning('radiod mobile data %s failed: %s',
                           'start' if enabled else 'stop', exc)
            return None

    def _get_system_phone_status(self, app_id):
        """Read real system state for phone status endpoint."""
        import subprocess, os as _os, time as _time
        now = _time.strftime("%H:%M")

        net_source = "mock"   # briq-8 honesty: network layer data source
        net_info = {"connected": False, "type": "ethernet", "interface": "", "wifi_enabled": False, "ethernet": False, "signal": 4, "signal_quality": 100, "operator": "Nuxel VM"}
        # Network layer: prefer live NetworkManager, fall back to reading
        # host routing table / sysfs (also live, but system-level), else mock.
        try:
            nmsrc = ""
            try:
                bus = dbus.SystemBus()
                nm = bus.get_object('org.freedesktop.NetworkManager', '/org/freedesktop/NetworkManager')
                nm_props = dbus.Interface(nm, 'org.freedesktop.DBus.Properties')
                _cfg = nm_props.GetAll('org.freedesktop.NetworkManager')
                nm_active = int(_cfg.get('State', 0)) == 100 if 'State' in _cfg else False
                nm_wifi = dbus.Boolean(_cfg.get('WirelessEnabled', False))
                if nm_active:
                    net_source = "live:NetworkManager"
                    net_info["connected"] = True
                    net_info["wifi_enabled"] = bool(nm_wifi)
                    net_info["operator"] = "NetworkManager VM"
            except Exception:
                net_source = ""
        except Exception:
            pass
        try:
            result = subprocess.run(["ip", "route", "show", "default"], capture_output=True, text=True, timeout=2)
            if result.returncode == 0 and result.stdout.strip():
                parts = result.stdout.strip().split()
                if "dev" in parts:
                    dev = parts[parts.index("dev") + 1]
                    net_info["interface"] = dev
                    net_info["connected"] = True
                    net_source = "live:system(ip route)"
                    if dev.startswith("wl"):
                        net_info["type"] = "wifi"
                        net_info["wifi_enabled"] = True
                    elif dev.startswith("en") or dev.startswith("eth"):
                        net_info["type"] = "ethernet"
                        net_info["ethernet"] = True
        except Exception:
            try:
                for dev in _os.listdir("/sys/class/net"):
                    if dev == "lo":
                        continue
                    operstate = "/sys/class/net/" + dev + "/operstate"
                    if _os.path.exists(operstate):
                        with open(operstate) as f:
                            if f.read().strip() == "up":
                                net_info["interface"] = dev
                                net_info["connected"] = True
                                net_source = "live:system(sysfs)"
                                if dev.startswith("wl"):
                                    net_info["type"] = "wifi"
                                    net_info["wifi_enabled"] = True
                                else:
                                    net_info["type"] = "ethernet"
                                    net_info["ethernet"] = True
                                break
            except Exception:
                pass

        # Battery detection (live from sysfs).  The S10+ exposes its battery as
        # /sys/class/power_supply/battery (lowercase), NOT as BAT0/BAT1.  The
        # old check only matched a "BAT" prefix and therefore fell through to a
        # fabricated 100% mock on this handset.  Select the node whose `type`
        # file reads "Battery", which works for both naming schemes, and report
        # the real current full capacity so the UI can represent it honestly.
        bat_source = "mock"
        # An unreadable battery is UNKNOWN.  The old 100%-charging default was a
        # fabricated value and is exactly what made a transient sysfs 0 look like
        # a 100% -> 0% jump on the lockscreen.
        bat_info = {"level": None, "charging": False, "available": False,
                    "status": "unknown"}
        try:
            bat_dir = None
            for d in sorted(_os.listdir("/sys/class/power_supply")):
                tfile = "/sys/class/power_supply/" + d + "/type"
                if not _os.path.exists(tfile):
                    continue
                try:
                    with open(tfile) as f:
                        if f.read().strip().lower() == "battery":
                            bat_dir = d
                            break
                except Exception:
                    continue
            if bat_dir is None:
                # Fall back to the BAT* convention (standard ACPI laptops).
                bat_dirs = [d for d in _os.listdir("/sys/class/power_supply") if d.startswith("BAT")]
                if bat_dirs:
                    bat_dir = sorted(bat_dirs)[0]
            if bat_dir:
                base = "/sys/class/power_supply/" + bat_dir + "/"
                bat_source = "live:sysfs:" + bat_dir
                cap_file = base + "capacity"
                status_file = base + "status"
                full_file = base + "charge_full"
                design_file = base + "charge_full_design"
                status_text = "unknown"
                if _os.path.exists(status_file):
                    try:
                        with open(status_file) as f:
                            status_text = f.read().strip() or "unknown"
                    except Exception:
                        status_text = "unknown"
                bat_info["status"] = status_text
                # Only the kernel's exact Charging state earns the charging
                # glyph; Full is externally powered but no longer charging.
                bat_info["charging"] = status_text.lower() == "charging"
                if _os.path.exists(cap_file):
                    try:
                        with open(cap_file) as f:
                            level = int(float(f.read().strip()))
                        if 0 <= level <= 100:
                            # A "Full" pack cannot truthfully be 0%.  The S10+
                            # fuel gauge can expose a single 0 sample while the
                            # charger/PMIC re-initialises; keep the reading
                            # unknown rather than publish that flicker.
                            if not (level == 0 and status_text.lower() == "full"):
                                bat_info["level"] = level
                    except Exception:
                        pass
                # Actual capacity representation (microampere-hours as reported
                # by the fuel gauge).  charge_full is the currently usable full
                # capacity; charge_full_design is the factory design capacity.
                for key, path in (("capacity_uah", full_file), ("design_capacity_uah", design_file)):
                    if _os.path.exists(path):
                        try:
                            with open(path) as f:
                                bat_info[key] = int(f.read().strip())
                        except Exception:
                            pass
                bat_info["available"] = True
        except Exception:
            pass

        # Modem — live from org.freedesktop.ModemManager1 when present, else
        # in-memory mock (typical in a VM without a real modem).
        modem_source = "mock"
        modem_info = {"connected": False, "signal_quality": 0, "operator": "Nuxel VM"}
        try:
            bus = dbus.SystemBus()
            mm = bus.get_object('org.freedesktop.ModemManager1', '/org/freedesktop/ModemManager1')
            props = dbus.Interface(mm, 'org.freedesktop.DBus.Properties')
            modems = props.Get('org.freedesktop.ModemManager1', 'Modems')
            if modems:
                modem_source = "live:ModemManager"
                modem_info["connected"] = True
                modem_info["signal_quality"] = 100
                modem_info["operator"] = "Nuxel"
        except Exception:
            pass

        # Real serving-AP strength/SSID for the Wi-Fi icon arcs (NM D-Bus).
        if net_info.get("wifi_enabled"):
            net_info.update(self._wifi_signal_from_nm())
        # Real LTE/IMS registration + serving-cell quality for the cellular icon
        # (ModemManager is absent on this handset; radiod owns the modem).
        cellular = self._cellular_from_radiod()
        if cellular.get("connected") and modem_info.get("connected") is not True:
            # The status bar reads modem.connected first; radiod's registered
            # IMS bearer is the authoritative "network available" fact here.
            modem_info["connected"] = True
            modem_info["registration"] = "ims" if cellular.get("ims_registered") else "cs"
            modem_info["operator"] = modem_info.get("operator", "")

        return {
            "success": True,
            "app_id": app_id,
            "network": net_info,
            "modem": modem_info,
            "cellular": cellular,
            "battery": bat_info,
            "time": now,
            "vm_mode": modem_source == "mock",  # honest: system-side data is real
            "data_source": {
                "network": net_source or "mock",
                "battery": bat_source,
                "modem":   modem_source,
            },
            "backend_audit": self._classify_backends(),
        }

    def _mock_response(self, method, *args):
        """Return mock data when bridge is not available (VM dev mode).

        CRITICAL HONESTY (briq-8): every mock response is explicitly labelled
        ``"data_source": "mock"`` and the per-layer ``backend_audit`` shows which
        upstream providers (ModemManager / NetworkManager / GeoClue2) were live
        vs unavailable at request time. Consumers can therefore distinguish real
        vs placeholder results for the verification report.
        """
        app_id = args[0] if args else "unknown"
        cap = args[1] if len(args) > 1 else "unknown"
        audit = self._classify_backends()
        mock_base = {
            "vm_mode": True, "data_source": "mock",
            "backend_audit": audit,
        }
        mocks = {
            "Ping": {"success": True, "service": "nuxel-bridge", "version": BRIDGE_HOST_VERSION,
                     "bridge_version": BRIDGE_PROTOCOL_VERSION, "echo": args[0] if args else "pong", **mock_base},
            "GetCapabilities": {"capabilities": [{"id": k, "description": "Dev mock", "risk": "low", "data_source": "mock"} for k in ["phone:status", "location:read", "camera:capture", "sms:send", "notifications:send"]], **mock_base},
            "GetPhoneStatus": self._get_system_phone_status(app_id),
            "GetLocation": {"success": False, "error": "Location not available in VM (GeoClue2 absent)", "data_source": "mock", "backend_layer": "GeoClue2", "backend_audit": audit, "vm_mode": True},
            "LocationAcquire": {"success": False, "error": "Location not available in VM (GeoClue2 absent)", "data_source": "mock", "backend_layer": "GeoClue2", "backend_audit": audit, "vm_mode": True},
            "SmsGetMessages": {"success": True, "messages": [], **mock_base},
            "SmsSend": {"success": True, "mock": True, "message_id": "mock-sms-1", "number": args[1] if len(args) > 1 else "", "portal_auto_grant": True, **mock_base},
            "GetAppCapabilities": {"app_id": app_id, "capabilities": {}, **mock_base},
            "CheckPermission": {"app_id": app_id, "capability": cap, "granted": True, "portal_auto_grant": True, **mock_base},
            "RequestCapability": {"success": True, "state": "granted", "capability": cap, "portal_auto_grant": True, **mock_base},
            "SendNotification": {"success": True, "notification_id": 1, **mock_base},
            "RevokeCapability": {"success": True, **mock_base},
            # PWA bridge RPC mocks (fallback when D-Bus bridge is unavailable)
            "CaldavList": {"success": True, "events": [], **mock_base},
            "CaldavPut": {"success": True, "saved": 0, **mock_base},
            "StorageListDir": {"success": True, "entries": [], **mock_base},
            "StorageWrite": {"success": True, **mock_base},
            "StorageRead": {"success": True, "data": None, **mock_base},
            "CameraListCaptures": {"success": True, "captures": [], **mock_base},
            "CameraCapture": {"success": False, "error": "NO_CAMERA", "error_code": "NO_CAMERA", "detail": "mock bridge has no camera; a capture is never fabricated", **mock_base},
            "MailImapList": {"success": True, "messages": [], **mock_base},
            "MailSmtpSend": {"success": True, **mock_base},
        }
        return mocks.get(method, {"success": False, "error": "No mock for " + method, "data_source": "mock", "vm_mode": True})

    def do_OPTIONS(self):
        """Handle CORS preflight."""
        origin = self.headers.get('Origin', '')
        cors_origin = _get_cors_origin(origin if origin else None)

        self.send_response(204)
        if cors_origin:
            self.send_header('Access-Control-Allow-Origin', cors_origin)
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type, Authorization, X-Nuxel-Bridge-Version, X-Nuxel-Launcher-Secret')
        self.end_headers()

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path.rstrip('/')

        # Package artwork is a public image asset. <img> cannot attach the
        # per-app bearer header. Only a validated desktop ID is accepted here;
        # all other API routes retain their authentication boundary.
        icon = re.fullmatch(r'/api/v1/(apps|flatpak)/icon/([A-Za-z0-9][A-Za-z0-9._-]{1,127})', path)
        if icon:
            if icon.group(1) == 'flatpak' and flatpak_provider is not None:
                data, mime, err = flatpak_provider.get_provider().icon(icon.group(2))
            else:
                data, mime, err = resolve_desktop_icon(icon.group(2))
            if data is not None and mime:
                self._send_bytes(data, mime, cache='private, max-age=300')
            else:
                self._send_json({'success': False, 'error': 'icon_not_found'}, 404)
            return

        if not self._verify_auth():
            self._send_json({'error': 'unauthorized'}, 401)
            return

        mismatch = self._verify_version()
        if mismatch is not None:
            logger.error("bridge_version mismatch: expected %s, app declared %s",
                         BRIDGE_PROTOCOL_VERSION, mismatch.get("got"))
            self._send_json(mismatch, 409)
            return

        if path == '/api/v1/health':
            self._send_json({
                "success": True,
                "service": "nuxel-http-bridge",
                "version": BRIDGE_HOST_VERSION,
                "bridge_version": BRIDGE_PROTOCOL_VERSION,
                "registry": {"source": APP_REGISTRY_PATH, "available": os.path.exists(APP_REGISTRY_PATH)},
                "timestamp": time.time(),
            })

        elif path == '/api/v1/ping':
            result = self._call_bridge('Ping', 'health')
            # The host's protocol version is published here (bridge-version.json
            # "enforcement.http_bridge"); the PWA client refuses a mismatch.
            if isinstance(result, dict):
                result.setdefault("bridge_version", BRIDGE_PROTOCOL_VERSION)
                result.setdefault("version", BRIDGE_HOST_VERSION)
            self._send_json(result)

        elif path == '/api/v1/storage/file':
            if self._authorize_gallery_media():
                self._send_storage_file(parse_qs(parsed.query).get('path', [''])[0])

        elif path == '/api/v1/recorder/file':
            media_path = parse_qs(parsed.query).get('path', [''])[0]
            if self._authorize_recorder_media(media_path):
                self._send_storage_file(
                    media_path,
                    mime_hint=parse_qs(parsed.query).get('mime', [''])[0])

        elif path == '/api/v1/storage/thumbnail':
            if self._authorize_gallery_media():
                self._send_storage_thumbnail(parse_qs(parsed.query).get('path', [''])[0])
        elif path == '/api/v1/gallery/camera-list':
            if self._authorize_gallery_media(require_launcher=True):
                self._send_gallery_camera_list()
        elif path == '/api/v1/gallery/camera-media':
            if self._authorize_gallery_media(require_launcher=True):
                self._send_gallery_camera_media(parse_qs(parsed.query).get('id', [''])[0])
        elif path == '/api/v1/gallery/camera-thumbnail':
            if self._authorize_gallery_media(require_launcher=True):
                self._send_gallery_camera_thumbnail(parse_qs(parsed.query).get('id', [''])[0])
        elif path == '/api/v1/camera/live':
            # Mission 14: live processed-frame preview for the Camera Web PWA.
            self._send_camera_live_stream()
        elif path == '/api/v1/camera/record/start':
            self._camera_record_start()
        elif path == '/api/v1/camera/record/stop':
            self._camera_record_stop()
        elif path == '/api/v1/camera/record/status':
            self._camera_record_status()
        elif path == '/api/v1/camera/record/stream':
            self._camera_record_stream(parse_qs(parsed.query).get('recording_id', [''])[0])
        elif path == '/api/v1/storage/waveform':
            if self._authorize_gallery_media():
                try:
                    result = self._app_store().storage_waveform(
                        parse_qs(parsed.query).get('path', [''])[0],
                        int(parse_qs(parsed.query).get('buckets', ['240'])[0] or 240))
                except Exception as exc:  # noqa: BLE001
                    result = {'success': False, 'error': str(exc)}
                self._send_json(result)

        elif path == '/api/v1/doom/wads':
            # Read-only WAD catalogue for the in-app Chocolate Doom engine.
            # Only allowlisted game-data roots are ever scanned; the response
            # omits absolute paths and addresses files by SHA-256.
            if doom_assets is None:
                self._send_json({'success': False, 'error': 'doom_assets_unavailable'}, 503)
            else:
                self._send_json(doom_assets.public_catalogue())

        elif path == '/api/v1/doom/wad':
            # Stream one already-catalogued WAD into the WebAssembly FS.  The
            # query parameter is a digest, never a path.
            if doom_assets is None:
                self._send_json({'success': False, 'error': 'doom_assets_unavailable'}, 503)
            else:
                wid = parse_qs(parsed.query).get('id', [''])[0]
                data = doom_assets.read_bytes(wid)
                if data is None:
                    self._send_json({'success': False, 'error': 'wad_not_found',
                                     'id': wid}, 404)
                else:
                    self._send_bytes(data, 'application/octet-stream',
                                     cache='private, max-age=3600')

        elif path == '/api/v1/apps/registry':
            self._send_json(self._load_app_registry())

        elif path == '/api/v1/flatpak/status':
            if flatpak_provider is None:
                self._send_json({'success': False, 'error': 'flatpak provider unavailable'}, 503)
            else:
                self._send_json(flatpak_provider.get_provider().status())

        elif path == '/api/v1/flatpak/apps':
            if flatpak_provider is None:
                self._send_json({'success': False, 'error': 'flatpak provider unavailable'}, 503)
            else:
                self._send_json(flatpak_provider.get_provider().list_installed())

        elif path == '/api/v1/flatpak/remote-ls':
            if flatpak_provider is None:
                self._send_json({'success': False, 'error': 'flatpak provider unavailable'}, 503)
            else:
                qs = parse_qs(parsed.query)
                self._send_json(flatpak_provider.get_provider().remote_ls(
                    remote=qs.get('remote', ['flathub'])[0],
                    arch=qs.get('arch', ['aarch64'])[0],
                    query=qs.get('q', [''])[0],
                    limit=int(qs.get('limit', ['600'])[0] or 600)))

        elif path.startswith('/api/v1/flatpak/icon/'):
            if flatpak_provider is None:
                self._send_json({'success': False, 'error': 'flatpak provider unavailable'}, 503)
            else:
                aid = path.rsplit('/', 1)[-1]
                data, mime, err = flatpak_provider.get_provider().icon(aid)
                if data is not None and mime:
                    self._send_bytes(data, mime)
                else:
                    self._send_json({'success': False, 'error': err or 'icon_not_found',
                                     'app_id': aid}, 404)

        elif path.startswith('/api/v1/apps/icon/'):
            aid = path.rsplit('/', 1)[-1]
            data, mime, err = resolve_desktop_icon(aid)
            if data is not None and mime:
                self._send_bytes(data, mime)
            else:
                self._send_json({'success': False, 'error': err or 'icon_not_found',
                                 'app_id': aid}, 404)

        elif path == '/api/v1/capabilities':
            result = self._call_bridge('GetCapabilities')
            self._send_json(result)

        elif path == '/api/v1/phone/status':
            app_id = parse_qs(parsed.query).get('app_id', ['unknown'])[0]
            result = self._call_bridge('GetPhoneStatus', app_id)
            if isinstance(result, dict) and 'cellular' not in result:
                # Older D-Bus bridge build: compose the real cellular/IMS and
                # Wi-Fi signal fields here rather than ship an icon with no
                # bars.  (Updated bridge.py already provides them directly.)
                try:
                    cell = self._cellular_from_radiod()
                    result['cellular'] = cell
                    net = result.get('network')
                    if isinstance(net, dict) and net.get('wifi_enabled'):
                        net.update(self._wifi_signal_from_nm())
                except Exception as exc:  # noqa: BLE001
                    logger.warning('phone status enrichment failed: %s', exc)
            self._send_json(result)

        elif path in ('/api/v1/system/usb-mode', '/api/v1/usb-mode/status'):
            if usb_mode is not None:
                try:
                    self._send_json(usb_mode.current_state())
                except Exception as exc:  # noqa: BLE001
                    logger.error('usb-mode state read failed: %s', exc)
                    self._send_json({'success': False, 'error': str(exc)}, 500)
            else:
                self._send_json({'success': False, 'error': 'usb_mode unavailable'}, 503)

        elif path in ('/api/v1/system/usb-net', '/api/v1/usb-net/status'):
            if usb_tethering is not None:
                try:
                    self._send_json(usb_tethering.current_state())
                except Exception as exc:  # noqa: BLE001
                    logger.error('usb-net state read failed: %s', exc)
                    self._send_json({'success': False, 'error': str(exc)}, 500)
            else:
                self._send_json({'success': False, 'error': 'usb_tethering unavailable'}, 503)

        elif path in ('/api/v1/system/usb-tether', '/api/v1/usb-tether/status'):
            if usb_tether is not None:
                try:
                    self._send_json(usb_tether.status())
                except Exception as exc:  # noqa: BLE001
                    logger.error('usb-tether status failed: %s', exc)
                    self._send_json({'success': False, 'error': str(exc)}, 500)
            else:
                self._send_json({'success': False, 'error': 'usb_tether unavailable'}, 503)

        elif path in ('/api/v1/system/usb', '/api/v1/usb/status'):
            # One coherent, read-only summary for Settings/Quick Settings:
            # local USB link, Internet sharing and Wi-Fi AP are distinct.
            doc = {'success': True, 'version': 1}
            try:
                doc['usb'] = usb_tethering.current_state() if usb_tethering else {
                    'success': False, 'error': 'usb_tethering unavailable',
                    'active': False, 'state': 'unknown'}
            except Exception as exc:  # noqa: BLE001
                doc['usb'] = {'success': False, 'error': str(exc), 'active': False,
                              'state': 'error'}
            try:
                doc['usb_tether'] = usb_tether.status() if usb_tether else {
                    'success': False, 'enabled': False, 'state': 'unknown'}
            except Exception as exc:  # noqa: BLE001
                doc['usb_tether'] = {'success': False, 'error': str(exc),
                                     'enabled': False, 'state': 'error'}
            try:
                doc['wifi_hotspot'] = network_manager.hotspot_status() if network_manager else {
                    'success': False, 'supported': False, 'state': 'unknown'}
            except Exception as exc:  # noqa: BLE001
                doc['wifi_hotspot'] = {'success': False, 'supported': False,
                                       'state': 'error', 'reason': str(exc)}
            self._send_json(doc)

        elif path == '/api/v1/system/tri-link':
            if tri_link_status is not None:
                try:
                    self._send_json(tri_link_status.get_status())
                except Exception as exc:  # noqa: BLE001
                    logger.error('tri-link status read failed: %s', exc)
                    self._send_json({'success': False, 'error': str(exc)}, 500)
            else:
                self._send_json({'success': False, 'error': 'tri_link_status unavailable'}, 503)

        elif path == '/api/v1/system/remote-desktop':
            if remote_desktop is not None:
                try:
                    self._send_json(remote_desktop.get_status())
                except Exception as exc:  # noqa: BLE001
                    logger.error('remote-desktop status read failed: %s', exc)
                    self._send_json({'success': False, 'error': str(exc)}, 500)
            else:
                self._send_json({'success': False, 'error': 'remote_desktop unavailable'}, 503)

        elif path == '/api/v1/system/dnd':
            self._send_json(dnd_provider.handle('status', {}) if dnd_provider else {'success': False, 'error': 'dnd provider unavailable'})
        elif path == '/api/v1/system/nfc':
            self._send_json(nfc_provider.handle('status', {}) if nfc_provider else {'success': False, 'error': 'nfc provider unavailable'})
        elif path == '/api/v1/system/fingerprint':
            self._send_json(fingerprint_provider.handle('status', {}) if fingerprint_provider else {'success': False, 'error': 'fingerprint provider unavailable'})
        elif path == '/api/v1/system/security':
            self._send_json(security_provider.handle('status', {}) if security_provider else {'success': False, 'error': 'security provider unavailable'})
        elif path == '/api/v1/firewall/status':
            self._send_json(firewall_provider.handle('status', {}) if firewall_provider else {'success': False, 'error': 'firewall provider unavailable'})
        elif path == '/api/v1/system/led-notification':
            self._send_json(led_notification_provider.handle('status', {}) if led_notification_provider else {'success': False, 'error': 'led provider unavailable'})
        elif path == '/api/v1/edge-lighting':
            # Read-only Edge Lighting status + honest capability model.
            self._send_json(edge_lighting_provider.handle('status', {}) if edge_lighting_provider else {'success': False, 'error': 'edge lighting provider unavailable'})
        elif path == '/api/v1/edge-lighting/events':
            # Bounded journal poll for the Home edge renderer.  Read-only.
            if edge_lighting_provider is None:
                self._send_json({'success': False, 'events': [], 'error': 'edge lighting provider unavailable'})
            else:
                try:
                    since = int((parse_qs(urlparse(self.path).query).get('since') or ['0'])[0])
                except (TypeError, ValueError):
                    since = 0
                try:
                    self._send_json(edge_lighting_provider.handle('events', {'since': since}))
                except Exception as exc:  # noqa: BLE001
                    self._send_json({'success': False, 'events': [], 'error': str(exc)}, 500)
        elif path == '/api/v1/system/software':
            self._send_json(software_provider.handle('status', {}) if software_provider else {'success': False, 'error': 'software provider unavailable'})
        elif path == '/api/v1/system/flashlight':
            # Read-only state (toggle/off go through the authenticated RPC).
            if flashlight_provider is not None:
                try:
                    self._send_json(flashlight_provider.handle('status', {}))
                except Exception as exc:  # noqa: BLE001
                    self._send_json({'success': False, 'state': 'ERROR', 'error': str(exc)}, 500)
            else:
                self._send_json({'success': False, 'state': 'UNKNOWN',
                                 'error': 'flashlight provider unavailable'}, 503)

        elif path == '/api/v1/windows/list':
            # Recents polls this endpoint with GET.  It previously existed only
            # under POST, which made every native tab open the "Not found" state.
            result, code = self._list_toplevels()
            self._send_json(result, code)
        elif path == '/api/v1/system/indicators':
            # Lockhead status indicators.  These read real kernel state
            # directly (power_supply, configfs/UDC, android_usb, and the
            # console process's tty fd) so a charging-only cable can never
            # light the PC indicator and root access can never light the
            # live-console indicator.
            if system_indicators is not None:
                try:
                    doc = system_indicators.get_indicators()
                    if remote_desktop is not None:
                        doc = dict(doc)
                        doc['remote_desktop'] = remote_desktop.privacy_summary()
                    self._send_json(doc)
                except Exception as exc:  # noqa: BLE001
                    logger.error('system indicators read failed: %s', exc)
                    self._send_json({'success': False, 'error': str(exc)}, 500)
            else:
                self._send_json({'success': False, 'error': 'system_indicators unavailable'}, 503)

        elif path == '/api/v1/location':
            app_id = parse_qs(parsed.query).get('app_id', ['unknown'])[0]
            result = self._call_bridge('GetLocation', app_id)
            self._send_json(result)

        elif path == '/api/v1/sms':
            app_id = parse_qs(parsed.query).get('app_id', ['unknown'])[0]
            result = self._call_bridge('SmsGetMessages', app_id)
            self._send_json(result)

        elif path == '/api/v1/capabilities/check':
            app_id = parse_qs(parsed.query).get('app_id', ['unknown'])[0]
            capability = parse_qs(parsed.query).get('capability', [''])[0]
            result = self._call_bridge('CheckPermission', app_id, capability)
            self._send_json(result)

        elif path == '/api/v1/apps/recent':
            self._send_json({
                "success": True,
                "count": len(ACTIVATION_HISTORY),
                "max": ACTIVATION_HISTORY_MAX,
                "rejected": dict(ACTIVATION_REJECTED),
                "activations": list(ACTIVATION_HISTORY),
            })

        elif path == '/api/v1/apps/capabilities':
            app_id = parse_qs(parsed.query).get('app_id', ['unknown'])[0]
            result = self._call_bridge('GetAppCapabilities', app_id)
            self._send_json(result)

        else:
            self._send_json({'error': 'Not found'}, 404)


    # Map (namespace, verb) bridge RPC calls to nuxel-bridge D-Bus methods.
    RPC_METHODS = {
        ("ping", "ping"): "Ping",
        ("phone", "status"): "GetPhoneStatus",
        ("network", "wifi-enabled"): "NetworkWifiSetEnabled",
        ("network", "wifi-scan"): "NetworkWifiScan",
        ("network", "wifi-connect"): "NetworkWifiConnect",
        ("network", "wifi-disconnect"): "NetworkWifiDisconnect",
        ("network", "wifi-saved"): "NetworkWifiSaved",
        ("network", "wifi-forget"): "NetworkWifiForget",
        ("notifications", "list"): "GetNotifications",
        ("notifications", "mark-read"): "MarkNotificationRead",
        ("notifications", "mark-unread"): "MarkNotificationUnread",
        ("notifications", "archive"): "ArchiveNotification",
        ("notifications", "unarchive"): "UnarchiveNotification",
        ("notifications", "counts"): "GetNotificationCounts",
        ("notifications", "history"): "GetNotificationHistory",
        ("permissions", "list"): "GetAppCapabilities",
        ("sms", "list"): "SmsGetMessages",
        ("call", "end"): "CallEnd",
        ("call", "status"): "CallGetStatus",
        ("call", "calls"): "CallGetCalls",
        ("call", "answer"): "CallAnswer",
        ("call", "mute"): "CallSetMute",
        ("call", "set-mute"): "CallSetMute",
        ("call", "audio-route"): "CallSetAudioRoute",
        ("call", "set-audio-route"): "CallSetAudioRoute",
        ("call", "volume"): "CallSetVolume",
        ("call", "set-volume"): "CallSetVolume",
        ("location", "status"): "GetLocation",
        ("location", "request"): "GetLocation",
        ("location", "get-status"): "LocationGetStatus",
        ("location", "set-enabled"): "LocationSetEnabled",
        ("location", "set-source-policy"): "LocationSetSourcePolicy",
        ("location", "acquire"): "LocationAcquire",
        ("location", "stop"): "LocationStop",
        ("bluetooth", "status"): "BluetoothGetStatus",
        ("bluetooth", "set-powered"): "BluetoothSetPowered",
        ("permissions", "request"): "RequestCapability",
        ("permissions", "revoke"): "RevokeCapability",
        ("sms", "send"): "SmsSend",
        ("notifications", "send"): "SendNotification",
        ("call", "initiate"): "CallInitiate",
        ("camera", "list-captures"): "CameraListCaptures",
        ("camera", "capture"): "CameraCapture",
        ("camera", "status"): "CameraStatus",
        ("camera", "roles"): "CameraRoles",
        ("camera", "capabilities"): "CameraCapabilities",
        ("camera", "get-preferences"): "CameraGetPreferences",
        ("camera", "set-preferences"): "CameraSetPreferences",
        ("camera", "select-role"): "CameraSelectRole",
        ("camera", "open"): "CameraOpen",
        ("camera", "delete"): "CameraDelete",
        ("caldav", "list"): "CaldavList",
        ("caldav", "put"): "CaldavPut",
        ("storage", "list-dir"): "StorageListDir",
        ("storage", "write"): "StorageWrite",
        ("storage", "read"): "StorageRead",
        ("mail", "imap-list"): "MailImapList",
        ("mail", "smtp-send"): "MailSmtpSend",
        ("orientation", "get"): "OrientationGet",
        ("orientation", "modes"): "OrientationModes",
        ("orientation", "set"): "OrientationSet",
        ("orientation", "toggle"): "OrientationToggle",
        ("orientation", "lock-current"): "OrientationLockCurrent",
    }

    # Map an RPC method to the D-Bus positional args it needs. The bridge's
    # D-Bus methods take explicit positional args (in_signatures 's'/'ss'/'sss'),
    # NOT (app_id, params); passing the raw params dict broke every /rpc call
    # (e.g. Ping: "Fewer items found in D-Bus signature than in Python
    # arguments" - 2 Python args for a 1-arg 's' method).
    RPC_ARG_BUILDERS = {
        "Ping": lambda app_id, params: [params.get("message") if isinstance(params, dict) and params.get("message") is not None else app_id],
        "GetPhoneStatus": lambda app_id, params: [app_id],
        "NetworkWifiSetEnabled": lambda app_id, params: [app_id, bool(params.get("enabled", False))],
        "NetworkWifiScan": lambda app_id, params: [app_id],
        "NetworkWifiConnect": lambda app_id, params: [app_id, params.get("ssid", ""), params.get("password", ""), params.get("security", "wpa2"), params.get("ap_path", ""), params.get("bssid", ""), params.get("device", ""), params.get("ssid_hex", "")],
        "NetworkWifiDisconnect": lambda app_id, params: [app_id],
        "NetworkWifiSaved": lambda app_id, params: [app_id],
        "NetworkWifiForget": lambda app_id, params: [app_id, params.get("connection", "")],
        "GetNotifications": lambda app_id, params: [],
        "GetAppCapabilities": lambda app_id, params: [app_id],
        "SmsGetMessages": lambda app_id, params: [app_id],
        "CallEnd": lambda app_id, params: [app_id, params.get("call_id", "")],
        "GetLocation": lambda app_id, params: [app_id],
        "LocationGetStatus": lambda app_id, params: [app_id],
        "LocationSetEnabled": lambda app_id, params: [app_id, bool((params or {}).get("enabled", False))],
        "LocationSetSourcePolicy": lambda app_id, params: [app_id, json.dumps({k: params[k] for k in ("enabled", "gnss_enabled", "network_enabled", "assistance_enabled") if k in params} if isinstance(params, dict) else {})],
        "LocationAcquire": lambda app_id, params: [app_id],
        "LocationStop": lambda app_id, params: [app_id],
        "BluetoothGetStatus": lambda app_id, params: [app_id],
        "BluetoothSetPowered": lambda app_id, params: [app_id, bool((params or {}).get("enabled", False))],
        "RequestCapability": lambda app_id, params: [app_id, params.get("capability", "")],
        "RevokeCapability": lambda app_id, params: [app_id, params.get("capability", "")],
        "CallInitiate": lambda app_id, params: [app_id, params.get("number", "")],
        # The dialer reads its voice state through the D-Bus bridge (Radio1):
        # CallGetCalls / CallGetStatus are the native channel now in use.  A
        # missing entry made the HTTP RPC answer "Unknown RPC: call.status",
        # which is exactly the "native service unavailable" the dialer shows.
        "CallGetStatus": lambda app_id, params: [app_id],
        "CallGetCalls": lambda app_id, params: [app_id],
        "CallSetMute": lambda app_id, params: [app_id, bool((params or {}).get("muted", (params or {}).get("mute", False))) if isinstance(params, dict) else False],
        "CallSetAudioRoute": lambda app_id, params: [app_id, str(params.get("route", "earpiece")) if isinstance(params, dict) else "earpiece"],
        "CallSetVolume": lambda app_id, params: [app_id, _call_volume_rpc_level(params)],
        "SmsSend": lambda app_id, params: [app_id, params.get("number", ""), params.get("text", "")],
        "SendNotification": lambda app_id, params: [app_id, params.get("title", ""), params.get("body", "")],
        "CameraStatus": lambda app_id, params: [app_id],
        "CameraRoles": lambda app_id, params: [app_id],
        "CameraCapabilities": lambda app_id, params: [app_id],
        "CameraGetPreferences": lambda app_id, params: [app_id],
        "CameraSetPreferences": lambda app_id, params: [
            app_id,
            (params.get("role") or "") if isinstance(params, dict) else "",
            json.dumps((params.get("patch") or {})) if isinstance(params, dict) else "{}"],
        "CameraSelectRole": lambda app_id, params: [app_id, (params.get("role") or "") if isinstance(params, dict) else ""],
        "CameraListCaptures": lambda app_id, params: [app_id, (params.get("kind") or "") if isinstance(params, dict) else ""],
        "CameraCapture": lambda app_id, params: [app_id, (params.get("kind") or "photo") if isinstance(params, dict) else "photo", (params.get("mime") or "") if isinstance(params, dict) else "", (params.get("data_b64") or "") if isinstance(params, dict) else ""],
        "CameraOpen": lambda app_id, params: [app_id, (params.get("id") or "") if isinstance(params, dict) else ""],
        "CameraDelete": lambda app_id, params: [app_id, (params.get("id") or "") if isinstance(params, dict) else ""],
        "OrientationGet": lambda app_id, params: [app_id],
        "OrientationModes": lambda app_id, params: [app_id],
        "OrientationSet": lambda app_id, params: [app_id, params.get("mode", "")],
        "OrientationToggle": lambda app_id, params: [app_id],
        "OrientationLockCurrent": lambda app_id, params: [app_id],
    }

    def _graphics_diagnostics(self):
        """Read-only, layered graphics truth.  No single green GPU badge.

        Every field is derived from a real file/process/package; absent data is
        reported as null/unavailable, never as zero or success.
        """
        import glob as _glob
        import hashlib
        import subprocess as _sp

        def read(path, limit=65536):
            try:
                with open(path, "rb") as fh:
                    return fh.read(limit).decode("utf-8", "replace").strip()
            except OSError:
                return None

        def sha(path):
            try:
                h = hashlib.sha256()
                with open(path, "rb") as fh:
                    for chunk in iter(lambda: fh.read(1048576), b""):
                        h.update(chunk)
                return h.hexdigest()
            except OSError:
                return None

        def run(argv, timeout=4):
            try:
                r = _sp.run(argv, capture_output=True, text=True, timeout=timeout)
                return (r.stdout or "").strip() or (r.stderr or "").strip()
            except (OSError, _sp.TimeoutExpired):
                return None

        # ---- files/devices
        dev_mali = os.path.exists("/dev/mali0")
        dev_udmabuf = os.path.exists("/dev/udmabuf")
        dev_dri = os.path.isdir("/dev/dri")
        fb_virtual = read("/sys/class/graphics/fb0/virtual_size")
        fb_stride = read("/sys/class/graphics/fb0/stride")
        fb_owner = read("/var/lib/nuxel/fb-owner")
        fallback_marker = os.path.exists("/run/nuxel-gpu-fallback")

        # ---- compositor: an actual context, not just an open fd
        phoc = {}
        pid = run(["/usr/bin/pgrep", "-n", "-x", "phoc"])
        if pid and pid.isdigit():
            pidn = int(pid)
            fds = []
            try:
                for f in os.listdir("/proc/%d/fd" % pidn):
                    try:
                        fds.append(os.readlink("/proc/%d/fd/%s" % (pidn, f)))
                    except OSError:
                        continue
            except OSError:
                pass
            phoc = {
                "pid": pidn,
                "mali_fds": sum(1 for x in fds if "mali0" in x),
                "udmabuf_fds": sum(1 for x in fds if "udmabuf" in x),
                "cmdline": read("/proc/%d/cmdline" % pidn, 4096),
                "renderer": "mali-kbase" if any("mali0" in x for x in fds) else "unknown",
            }
            env = read("/proc/%d/environ" % pidn, 65536) or ""
            phoc["wlr_renderer"] = None
            phoc["mesa_kbase_node"] = None
            for item in env.split("\0"):
                if item.startswith("WLR_RENDERER="):
                    phoc["wlr_renderer"] = item.split("=", 1)[1]
                elif item.startswith("MESA_KBASE_NODE="):
                    phoc["mesa_kbase_node"] = item.split("=", 1)[1]
        # kbase context table (debugfs; only readable by root, bounded read)
        kbase_ctx = None
        try:
            text = read("/sys/kernel/debug/mali/gpu_memory", 262144)
            if text:
                kbase_ctx = "phoc" in text
        except OSError:
            kbase_ctx = None

        # ---- EGL libraries
        egl_link = os.path.realpath("/usr/lib64/libEGL_mesa.so.0")
        egl = {
            "library": egl_link,
            "sha256": sha(egl_link),
            "gallium_sha256": sha("/usr/lib64/libgallium_dri.so"),
            "server_glvnd": os.path.exists("/usr/share/glvnd/egl_vendor.d/50_mesa.json"),
        }
        probe_file = "/run/nuxel-graphics-probes.json"
        probes = None
        try:
            with open(probe_file, "r", encoding="utf-8") as fh:
                probes = json.load(fh)
        except (OSError, ValueError):
            probes = None

        # ---- WebKit / GTK runtime (installed package truth)
        pkgs = {}
        for name in ("webkit2gtk4.1", "gtk3", "gtk4", "mesa-libEGL", "mesa-libGLES"):
            out = run(["/usr/bin/rpm", "-q", name])
            pkgs[name] = out if out and not out.startswith("package ") else None
        webkit_processes = run(["/usr/bin/pgrep", "-af", "WebKitWebProcess"]) or ""
        webkit_env = None
        webkit_fds = []
        webkit_gpu_maps = False
        for line in webkit_processes.splitlines():
            try:
                wpid = int(line.split()[0])
            except (ValueError, IndexError):
                continue
            env = read("/proc/%d/environ" % wpid, 65536) or ""
            webkit_env = {}
            for item in env.split("\0"):
                if "=" in item:
                    k, v = item.split("=", 1)
                    if k in ("WEBKIT_DISABLE_COMPOSITING_MODE", "WEBKIT_FORCE_COMPOSITING_MODE",
                             "LIBGL_ALWAYS_SOFTWARE", "MESA_KBASE_NODE", "NUXEL_KBASE_WSI",
                             "NUXEL_GRAPHICS_PROFILE_ACTIVE", "NUXEL_GRAPHICS_PROFILE_REQUESTED",
                             "NUXEL_GRAPHICS_FALLBACK_REASON"):
                        webkit_env[k] = v
            maps = read("/proc/%d/maps" % wpid, 8 << 20) or ""
            webkit_gpu_maps = "libgallium" in maps
            try:
                for fd in os.listdir("/proc/%d/fd" % wpid):
                    try:
                        target = os.readlink("/proc/%d/fd/%s" % (wpid, fd))
                    except OSError:
                        continue
                    if "udmabuf" in target or "dmabuf" in target or "/dev/dri" in target:
                        webkit_fds.append({"fd": fd, "target": target})
            except OSError:
                pass
            break
        webkit_disable = (webkit_env or {}).get("WEBKIT_DISABLE_COMPOSITING_MODE")
        webkit_force = (webkit_env or {}).get("WEBKIT_FORCE_COMPOSITING_MODE")
        if webkit_disable == "1":
            webkit_status = "SOFTWARE_FALLBACK"
        elif webkit_force == "1" and webkit_gpu_maps:
            webkit_status = "GPU_RENDERED_SHM_PRESENTED"
        elif webkit_force == "1":
            webkit_status = "GPU_REQUESTED_NO_MAPPING"
        else:
            webkit_status = "UNKNOWN"

        # ---- bridge/panel counters from its current status line
        bridge_text = read("/run/nuxel-wl-fb.state", 8192)
        if not bridge_text:
            bridge_text = run(["/usr/bin/journalctl", "-u", "nuxel-wl-fb", "-b", "--no-pager", "-n", "1"], 5)
        frames_ok = bool(bridge_text and "FRAMES_OK" in bridge_text)
        pan_failed = None
        if bridge_text:
            import re as _re
            m = _re.search(r"decon_pan_failed=(\d+)", bridge_text)
            if m:
                pan_failed = int(m.group(1))

        return {
            "success": True,
            "source": "nuxel-bridge:graphics-diagnostics",
            "timestamp": time.time(),
            "gpu": {
                "hardware": "Mali-G76 MP12" if dev_mali else None,
                "kernel_driver": "mali_kbase" if dev_mali else None,
                "device_present": dev_mali,
                "device_opened_by_compositor": bool(phoc.get("mali_fds")),
                "context_owner": "phoc" if kbase_ctx else (None if kbase_ctx is None else "not-found"),
                "dri_render_node": dev_dri,
                "dri_expected_absent": not dev_dri,
            },
            "compositor": {
                "pid": phoc.get("pid"),
                "renderer": phoc.get("renderer"),
                "wlr_renderer": phoc.get("wlr_renderer"),
                "mali_fds": phoc.get("mali_fds", 0),
                "udmabuf_fds": phoc.get("udmabuf_fds", 0),
                "fallback_marker": fallback_marker,
            },
            "egl": egl,
            "webkitgtk": {
                "packages": pkgs,
                "process_running": bool(webkit_processes),
                "compositing_env": webkit_env,
                "dma_buf_backing_store": None,
                "gpu_library_mapped": webkit_gpu_maps,
                "transport": "shm" if not webkit_fds else "dmabuf-candidate",
                "transport_fds": webkit_fds,
                "status": webkit_status,
            },
            "gtk3": {"package": pkgs.get("gtk3"), "gl_test": None,
                      "note": "GTK3 WebKit host is independent of GSK_RENDERER"},
            "gtk4": {"package": pkgs.get("gtk4"), "gsk_renderer": None,
                      "note": "GTK4 GSK is not a WebKit or GTK3 signal"},
            "buffer_sharing": {
                "udmabuf_device": dev_udmabuf,
                "udmabuf_proven": None,
                "linux_dmabuf_global": None,
            },
            "display": {
                "fb_virtual_size": fb_virtual,
                "fb_stride": fb_stride,
                "single_owner_record": fb_owner,
                "frames_ok": frames_ok,
                "decon_pan_failed": pan_failed,
            },
            "probes": probes,
            "blocked_reason": (
                "WebKit DMA-BUF transport is blocked: WebKit 2.54.1 gates its "
                "Hardware backing store on drmMainDevice(), and this kernel has no "
                "DRM/GBM node (CONFIG_DRM_VGEM unset, /dev/dri absent). WebKit is "
                "GPU-rendered but presents through shared memory."
                if not fallback_marker and webkit_disable == "1"
                else None
            ),
        }

    def _graphics_status_from_layers(self, layers):
        """Map the PWNAGE-60000 layered status onto the Settings API surface.

        The Settings card is intentionally conservative: GPU rendering and SHM
        presentation are reported together, while zero-copy scanout remains
        false until the CPU framebuffer bridge is genuinely removed.
        """
        kg = layers.get("kernel_gpu") or {}
        ph = layers.get("phoc") or {}
        eg = layers.get("egl") or {}
        wk = layers.get("webkit") or {}
        dm = layers.get("linux_dmabuf") or {}
        fb = layers.get("final_output") or {}
        caps = layers.get("capabilities") or {}
        prof = layers.get("profile_summary") or {}
        probe = eg.get("probe") or {}
        fb_parsed = fb.get("parsed") or {}
        webkit_gpu = bool(wk.get("gpu_rendering"))
        webkit_shm = (wk.get("transport") == "shm")
        fallback = bool((prof.get("fallback_active")))
        phoc_accel = bool(ph.get("accelerated")) and not fb.get("fallback_marker")
        if fallback or fb.get("fallback_marker"):
            verdict = "SOFTWARE"
        elif phoc_accel and webkit_gpu:
            verdict = "ACCELERATED_SHM"
        elif phoc_accel:
            verdict = "PARTIAL"
        else:
            verdict = "UNKNOWN"
        webkit_status = ("GPU_RENDERED_SHM_PRESENTED" if webkit_gpu and webkit_shm
                         else ("GPU_RENDERED_DMABUF_CANDIDATE" if webkit_gpu
                               else "SOFTWARE_FALLBACK"))
        dmabuf_status = ("LINEAR-ONLY v%s (import proven; WebKit export blocked)"
                         % dm.get("protocol") if dm.get("protocol") else
                         "protocol not observed")
        gtk4 = layers.get("gtk4") or {}
        gtk3 = layers.get("gtk3") or {}
        return {
            "success": True,
            "schema": "nuxel.graphics-status/2",
            "source": "nuxel-bridge:graphics-status:layers",
            "timestamp": time.time(),
            "verdict": verdict,
            "acceleration_label": ("GPU-RENDERED / SHM-PRESENTED"
                                   if verdict == "ACCELERATED_SHM" else
                                   ("PARTIAL" if verdict == "PARTIAL" else verdict)),
            "gpu": {
                "hardware": "Mali-G76 MP12" if kg.get("present") else None,
                "kernel_driver": kg.get("driver"),
                "device_present": kg.get("present"),
                "device_node": "/dev/mali0" if kg.get("present") else None,
                "context_owner": "phoc" if phoc_accel else None,
                "context_opened_by_compositor": bool(phoc_accel),
                "dri_render_node": kg.get("dri_present"),
            },
            "phoc": {
                "pid": ph.get("pid"),
                "renderer": probe.get("renderer"),
                "wlr_renderer": "gles2" if phoc_accel else "pixman",
                "mali_fds": ph.get("mali_fds"),
                "udmabuf_fds": ph.get("udmabuf_fds"),
                "fd_scan": ph.get("fd_scan"),
                "fallback_marker": fb.get("fallback_marker"),
                "accelerated": phoc_accel,
                "llvmpipe_threads": len(ph.get("llvmpipe_threads") or []),
            },
            "egl": {
                "library": eg.get("vendor_library"),
                "sha256": eg.get("egl_mesa_sha256"),
                "vendor": "Mesa Project" if probe.get("renderer") else None,
                "version": probe.get("egl_version"),
                "init": "ok" if probe.get("ok") else ("failed" if probe else None),
                "gles_renderer": probe.get("renderer"),
                "gles_version": probe.get("gl_version"),
                "stock_backup_selected": eg.get("stock_backup_selected"),
            },
            "gtk_gl": {
                "status": gtk3.get("status") or "NOT_MEASURED",
                "gtk3": gtk3.get("status"),
                "gtk4": "%s (%s)" % (gtk4.get("status"), gtk4.get("requested_renderer")),
                "gsk_renderer": gtk4.get("requested_renderer"),
                "detail": gtk3.get("note") or gtk3.get("reason") or gtk4.get("reason") or
                          "GTK3/GTK4 are separate runtime layers; --deep runs the live probes",
            },
            "webkitgtk": {
                "status": webkit_status,
                "process_running": bool(wk.get("running")),
                "transport": wk.get("transport"),
                "transport_fds": wk.get("transport_fds") or [],
                "gpu_library_mapped": bool(wk.get("gallium_library")),
                "mali_fds": wk.get("mali_fds", 0),
                "profile_requested": prof.get("requested"),
                "profile_active": prof.get("active"),
                "fallback_active": fallback,
            },
            "dmabuf": {
                "udmabuf_device": bool(kg.get("udmabuf")),
                "linux_dmabuf_global": bool(dm.get("protocol")),
                "protocol": dm.get("protocol"),
                "linear_only": dm.get("linear_only"),
                "status": dmabuf_status,
            },
            "display_bridge": {
                "frames_ok": bool(fb.get("frames_ok")),
                "decon_pan_failed": fb.get("decon_pan_failed"),
                "fb_virtual_size": (fb.get("geometry") or {}).get("virtual_size"),
                "path": "cpu-framebuffer-bridge",
                "one_writer": bool(fb.get("one_writer")),
                "blit_avg_ms": fb_parsed.get("blit_avg_ms"),
                "damage_avg_ms": fb_parsed.get("damage_avg_ms"),
                "present_skipped": fb_parsed.get("present_skipped"),
            },
            "fbdev_drm": {
                "fb0": bool(fb.get("frames_ok")),
                "drm_render_node": bool(kg.get("dri_present")),
            },
            "zero_copy_scanout": False,
            "honest_summary": (
                "Phoc renders through Mali kbase. WebKit is GPU-rendered and presents "
                "through shared memory; it is not DMA-BUF/zero-copy. The final panel "
                "path is still CPU copy/scale into /dev/fb0 through one writer."
            ),
            "blocked_reason": (
                "WebKit 2.54.1 Hardware transport requires drmMainDevice(); this "
                "kernel has no /dev/dri and CONFIG_DRM_VGEM is unset."
                if dmabuf_status.startswith("protocol") or not dm.get("protocol") else None
            ),
            "layers": layers,
            "capabilities": caps,
            "profile": prof,
        }

    def _graphics_status(self):
        """Fast, structured status for the Displays > Graphics Acceleration card.

        This is deliberately separate from display.status (external Type-C/DRM
        connector discovery) and from the expensive graphics-probe path.  A
        missing subcomponent is reported as null/UNKNOWN; it never suppresses
        the other layers, and it never claims whole-GUI acceleration.
        """
        # PWNAGE-60000: one truth source for the layered view.  The CLI reads
        # /proc, /sys and cached probe results only (no deep probe), is bounded
        # to 3 s, and is cached for 5 s so a Settings refresh cannot block the
        # bridge or hammer the device.
        layers = None
        try:
            tool = "/usr/lib/nuxel/nuxel-gpu-status"
            now = time.time()
            cached = getattr(self, "_gpu_layers_cache", None)
            if cached and (now - cached[0]) < 5:
                layers = cached[1]
            elif os.path.exists(tool):
                proc = subprocess.run([tool, "--json", "--no-probe"],
                                      capture_output=True, text=True, timeout=3)
                if proc.returncode == 0 and proc.stdout.strip():
                    layers = json.loads(proc.stdout)
                    self._gpu_layers_cache = (now, layers)
        except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
            logger.debug("layered GPU status unavailable: %s", exc)

        if isinstance(layers, dict) and layers.get("schema") == "nuxel.gpu-status/2":
            return self._graphics_status_from_layers(layers)

        doc = self._graphics_diagnostics()
        if not isinstance(doc, dict) or doc.get("success") is False:
            return doc
        g = doc.get("gpu") or {}
        c = doc.get("compositor") or {}
        e = doc.get("egl") or {}
        w = doc.get("webkitgtk") or {}
        d = doc.get("display") or {}
        b = doc.get("buffer_sharing") or {}
        probes = doc.get("probes") or {}

        def probe_text(kind):
            item = probes.get(kind) if isinstance(probes, dict) else None
            if not isinstance(item, dict):
                return None
            return (item.get("stdout") or "") + "\n" + (item.get("stderr") or "")

        def first_match(text, patterns):
            if not text:
                return None
            import re as _re
            for pat in patterns:
                m = _re.search(pat, text, _re.I | _re.M)
                if m:
                    return (m.group(1) or "").strip() or None
            return None

        wayland_text = probe_text("wayland")
        surfaceless_text = probe_text("surfaceless")
        combined = "\n".join(x for x in (wayland_text, surfaceless_text) if x)
        gles_renderer = first_match(combined, [r"GL_RENDERER\s*[:=]\s*([^\n]+)",
                                               r"renderer\s*[:=]\s*([^\n]+)"])
        gles_version = first_match(combined, [r"GL_VERSION\s*[:=]\s*([^\n]+)",
                                              r"GLES(?:2|3)?\s*[:=]\s*([^\n]+)"])
        egl_vendor = first_match(combined, [r"EGL_VENDOR\s*[:=]\s*([^\n]+)",
                                            r"vendor\s*[:=]\s*([^\n]+)"])
        egl_version = first_match(combined, [r"EGL_VERSION\s*[:=]\s*([^\n]+)"])
        egl_init = None
        if wayland_text is not None:
            egl_init = "ok" if first_match(wayland_text, [r"EGL_INIT\s*[:=]\s*ok"]) or                 first_match(wayland_text, [r"initialized\s*[:=]\s*(?:yes|true|ok)"]) else "failed"
        elif surfaceless_text is not None:
            egl_init = "ok" if first_match(surfaceless_text, [r"EGL_INIT\s*[:=]\s*ok"]) or                 first_match(surfaceless_text, [r"initialized\s*[:=]\s*(?:yes|true|ok)"]) else "failed"

        phoc_accel = bool(c.get("mali_fds")) and not c.get("fallback_marker")
        webkit_status = w.get("status") or "UNKNOWN"
        webkit_accel = webkit_status in ("ACCELERATED", "GPU_RENDERED_SHM_PRESENTED")
        webkit_software = webkit_status == "SOFTWARE_FALLBACK"
        if c.get("fallback_marker"):
            verdict = "SOFTWARE"
        elif phoc_accel and webkit_accel:
            # GPU rendering + SHM presentation is still a PARTIAL desktop
            # acceleration result; it is never "fully accelerated" while the
            # final panel path CPU-copies into /dev/fb0.
            verdict = "ACCELERATED_SHM"
        elif phoc_accel and webkit_software:
            verdict = "PARTIAL"
        elif phoc_accel:
            verdict = "PARTIAL"
        else:
            verdict = "UNKNOWN"

        # GTK GL is a separate runtime from Phoc/kbase.  The pwa-host logs an
        # explicit line when GTK falls back; use it when present, and otherwise
        # keep NOT_MEASURED rather than inferring success.
        gtk_status = "NOT_MEASURED"
        gtk_detail = "GTK GL is independent of the Phoc kbase context; no bounded GTK probe was run"
        try:
            gtk_log = subprocess.run(
                ["/usr/bin/journalctl", "-b", "-u", "nuxel-wayland", "--no-pager", "-n", "200"],
                capture_output=True, text=True, timeout=3)
            text = ((gtk_log.stdout or "") + (gtk_log.stderr or ""))
            if "GTK failed to initialize GL" in text or "No GL implementation is available" in text:
                gtk_status = "UNAVAILABLE"
                gtk_detail = ("GTK3 host failed to initialize GL: No GL implementation is available; "
                              "the pwa-host warning is present in this boot's journal")
        except (OSError, subprocess.TimeoutExpired):
            pass

        return {
            "success": True,
            "schema": "nuxel.graphics-status/1",
            "source": "nuxel-bridge:graphics-status",
            "timestamp": time.time(),
            "verdict": verdict,
            "acceleration_label": ("GPU-RENDERED / SHM-PRESENTED"
                                   if verdict == "ACCELERATED_SHM" else
                                   ("PARTIAL" if verdict == "PARTIAL" else verdict)),
            "layers": layers,
            "capabilities": (layers or {}).get("capabilities"),
            "profile": (layers or {}).get("profile_summary"),
            "gpu": {
                "hardware": g.get("hardware"),
                "kernel_driver": g.get("kernel_driver"),
                "device_present": g.get("device_present"),
                "device_node": "/dev/mali0" if g.get("device_present") else None,
                "context_owner": g.get("context_owner"),
                "context_opened_by_compositor": g.get("device_opened_by_compositor"),
                "dri_render_node": g.get("dri_render_node"),
            },
            "phoc": {
                "pid": c.get("pid"),
                "renderer": c.get("renderer"),
                "wlr_renderer": c.get("wlr_renderer"),
                "mali_fds": c.get("mali_fds", 0),
                "udmabuf_fds": c.get("udmabuf_fds", 0),
                "fallback_marker": c.get("fallback_marker"),
                "accelerated": phoc_accel,
            },
            "egl": {
                "library": e.get("library"),
                "sha256": e.get("sha256"),
                "vendor": egl_vendor,
                "version": egl_version,
                "init": egl_init,
                "gles_renderer": gles_renderer,
                "gles_version": gles_version,
                "probe_wayland": wayland_text is not None,
                "probe_surfaceless": surfaceless_text is not None,
            },
            "gtk_gl": {
                "status": gtk_status,
                "gtk3": (doc.get("gtk3") or {}).get("package"),
                "gtk4": (doc.get("gtk4") or {}).get("package"),
                "gsk_renderer": (doc.get("gtk4") or {}).get("gsk_renderer"),
                "detail": gtk_detail,
            },
            "webkitgtk": {
                "process_running": w.get("process_running"),
                "status": webkit_status,
                "accelerated": webkit_accel,
                "compositing_env": w.get("compositing_env"),
                "detail": doc.get("blocked_reason"),
            },
            "dmabuf": {
                "udmabuf_device": b.get("udmabuf_device"),
                "udmabuf_proven": b.get("udmabuf_proven"),
                "linux_dmabuf_global": b.get("linux_dmabuf_global"),
                "status": "device_present_import_not_proven" if b.get("udmabuf_device") else "absent",
            },
            "display_bridge": {
                "process": "nuxel-wl-fb",
                "fb_virtual_size": d.get("fb_virtual_size"),
                "fb_stride": d.get("fb_stride"),
                "frames_ok": d.get("frames_ok"),
                "decon_pan_failed": d.get("decon_pan_failed"),
                "path": "screencopy -> nuxel-wl-fb -> fbdev/DECON",
                "cpu_copy": True,
            },
            "fbdev_drm": {
                "fb0": os.path.exists("/dev/fb0"),
                "drm_render_node": os.path.isdir("/dev/dri"),
                "active_path": "fbdev/DECON",
            },
            "probes": probes,
            "blocked_reason": doc.get("blocked_reason"),
            "honest_summary": (
                "Phoc compositor is kbase-accelerated; WebKitGTK remains software "
                "(no linux-dmabuf path) and nuxel-wl-fb performs a CPU copy into "
                "fbdev/DECON. The GUI is PARTIAL, not fully accelerated."
                if verdict == "PARTIAL" and webkit_software else
                ("No live accelerated GUI path is proved." if verdict != "ACCELERATED"
                 else "Every measured GUI layer is accelerated.")
            ),
        }

    # ---- yt-dlp media downloader ----------------------------------------
    DOWNLOAD_DIR = "/home/nuxel/Downloads"
    DOWNLOAD_JOBS_FILE = "/var/lib/nuxel/downloads/jobs.json"
    YTDLP = "/usr/bin/yt-dlp"

    def _downloader_load_jobs(self):
        """Restore persisted job records and fail interrupted runs honestly."""
        if getattr(self, "_download_jobs_loaded", False):
            return
        self._download_jobs_loaded = True
        try:
            with open(self.DOWNLOAD_JOBS_FILE, "r", encoding="utf-8") as fh:
                doc = json.load(fh)
            rows = doc.get("jobs") if isinstance(doc, dict) else None
            if isinstance(rows, list):
                with _DOWNLOAD_LOCK:
                    for job in rows:
                        if not isinstance(job, dict) or not job.get("id"):
                            continue
                        if job.get("status") in ("starting", "running", "cancelling", "queued",
                                                 "validating", "extracting metadata",
                                                 "downloading", "post-processing", "verifying output"):
                            job["status"] = "failed"
                            job["error"] = "interrupted by a bridge restart; no completion was claimed"
                        _DOWNLOAD_JOBS[job["id"]] = job
        except (OSError, ValueError):
            pass
        self._downloader_cleanup_cookie_files()

    def _downloader_cleanup_cookie_files(self):
        """Remove private cookie files left by a crash/restart."""
        try:
            import glob as _glob
            for path in _glob.glob("/run/nuxel/downloader-cookies-*.txt"):
                try:
                    st = os.stat(path)
                    if st.st_uid == 0 and (st.st_mode & 0o077) == 0:
                        os.unlink(path)
                except OSError:
                    pass
        except Exception:
            pass

    def _downloader_verify_file(self, path, fmt):
        if not path or not os.path.isfile(path):
            return False, "final file does not exist"
        try:
            size = os.path.getsize(path)
        except OSError as exc:
            return False, "final file stat failed: %s" % exc
        if size <= 0:
            return False, "final file is empty"
        if path.lower().endswith(".part"):
            return False, "only a partial .part file remains"
        probe = shutil.which("ffprobe") or "/usr/bin/ffprobe"
        if not os.path.exists(probe):
            return False, "ffprobe is unavailable; output type could not be verified"
        try:
            proc = subprocess.run([probe, "-v", "error", "-show_entries",
                                   "format=format_name:stream=codec_type,codec_name",
                                   "-of", "json", path], capture_output=True,
                                  text=True, timeout=25, stdin=subprocess.DEVNULL)
        except (OSError, subprocess.SubprocessError) as exc:
            return False, "ffprobe failed: %s" % exc
        if proc.returncode != 0:
            return False, "ffprobe rejected the output: " + (proc.stderr or "")[-300:]
        try:
            doc = json.loads(proc.stdout or "{}")
        except ValueError:
            return False, "ffprobe returned invalid JSON"
        names = str((doc.get("format") or {}).get("format_name") or "").lower()
        types = {str(st.get("codec_type") or "") for st in (doc.get("streams") or []) if isinstance(st, dict)}
        if fmt == "mp3" and ("mp3" not in names or "audio" not in types):
            return False, "requested MP3 but verified container/streams are %s/%s" % (names, sorted(types))
        if fmt == "mp4" and not (("mp4" in names or "mov" in names) and "video" in types):
            return False, "requested MP4 but verified container/streams are %s/%s" % (names, sorted(types))
        return True, {"size": size, "format_name": names, "streams": sorted(types)}

    def _downloader_validate_url(self, url):
        try:
            parts = urllib.parse.urlsplit(str(url or "").strip())
        except ValueError as exc:
            return False, "invalid URL: %s" % exc
        if parts.scheme not in ("http", "https"):
            return False, "only http(s) URLs are accepted"
        if not parts.hostname:
            return False, "URL has no hostname"
        if parts.username or parts.password:
            return False, "credentials in URLs are refused"
        host = parts.hostname.lower().rstrip(".")
        if host in ("localhost", "localhost.localdomain") or host.endswith(".local"):
            return False, "local hosts are refused"
        try:
            infos = socket.getaddrinfo(host, None, socket.AF_INET, socket.SOCK_STREAM)
        except OSError as exc:
            return False, "hostname did not resolve: %s" % exc
        for info in infos:
            try:
                ip = ipaddress.ip_address(info[4][0])
            except ValueError:
                continue
            if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved:
                return False, "private/local IP targets are refused"
        return True, parts.geturl()

    def _nuxel_cookie_db(self):
        """Return a real WebKit cookie database path, or None.

        WebKitGTK stores cookies in a SQLite database when the website data
        manager uses a persistent directory.  The browser has existed under a
        few names on this image; inspect bounded known locations rather than
        guessing or fabricating a cookie source.
        """
        import glob as _glob
        candidates = [
            "/home/nuxel/.local/share/nuxel-browser/cookies.db",
            "/home/nuxel/.local/share/nuxel_browser_native.py/cookies.db",
            "/home/nuxel/.local/share/nuxel-browser/WebKitWebsiteData/cookies.db",
            "/home/nuxel/.local/share/nuxel_browser/WebKitWebsiteData/cookies.db",
            "/home/nuxel/.cache/nuxel-browser/cookies.db",
        ]
        candidates += _glob.glob("/home/nuxel/.local/share/*nuxel*/**/cookies.db", recursive=True)
        candidates += _glob.glob("/home/nuxel/.local/share/*browser*/**/cookies.db", recursive=True)
        seen = set()
        for path in candidates:
            if path in seen:
                continue
            seen.add(path)
            try:
                if os.path.isfile(path) and os.path.getsize(path) > 0:
                    return path
            except OSError:
                continue
        return None

    def _nuxel_export_cookies(self):
        """Create a private Netscape cookie file from the WebKit SQLite store.

        The caller must remove the returned path immediately after yt-dlp
        finishes.  Values are never logged, returned to the PWA or written
        anywhere except the 0600 file consumed by yt-dlp.
        """
        import sqlite3
        db = self._nuxel_cookie_db()
        if not db:
            return None, ("Nuxel cookie export is unavailable: no persistent WebKitGTK "
                          "cookie database exists on this device yet. Browse with the Nuxel "
                          "browser first, or use Chrome/Firefox/No cookies.")
        path = "/run/nuxel/downloader-cookies-%s.txt" % uuid.uuid4().hex[:12]
        try:
            os.makedirs("/run/nuxel", exist_ok=True)
            fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                fh.write("# Netscape HTTP Cookie File\n")
                uri = "file:%s?mode=ro" % db.replace("?", "%3f")
                con = sqlite3.connect(uri, uri=True, timeout=3)
                try:
                    tables = {r[0] for r in con.execute(
                        "SELECT name FROM sqlite_master WHERE type='table'")}
                    if "cookies" not in tables:
                        raise RuntimeError("WebKit cookie database has no cookies table")
                    cols = {r[1] for r in con.execute("PRAGMA table_info(cookies)")}
                    # WebKitGTK's schema uses these names; older builds use
                    # moz_cookies-compatible columns.  Only export fields that
                    # actually exist, never a guessed value.
                    name = "name" if "name" in cols else "cname"
                    value = "value" if "value" in cols else "cvalue"
                    host = "host" if "host" in cols else ("domain" if "domain" in cols else "host")
                    path_col = "path" if "path" in cols else "path"
                    expires = "expires" if "expires" in cols else "expiry"
                    secure = "is_secure" if "is_secure" in cols else ("secure" if "secure" in cols else None)
                    http_only = "is_http_only" if "is_http_only" in cols else None
                    select = [name, value, host, path_col, expires]
                    if secure:
                        select.append(secure)
                    if http_only:
                        select.append(http_only)
                    for row in con.execute("SELECT %s FROM cookies" % ",".join(select)):
                        cname, cvalue, chost, cpath, cexpires = row[:5]
                        sec = bool(row[5]) if secure else False
                        httponly = bool(row[6]) if http_only else False
                        if not cname or not chost:
                            continue
                        domain = str(chost)
                        prefix = "#HttpOnly_" if httponly else ""
                        domain_field = prefix + domain
                        include_sub = "TRUE" if domain.startswith(".") else "FALSE"
                        fh.write("%s\t%s\t%s\t%s\t%s\t%s\t%s\n" % (
                            domain_field, include_sub, cpath or "/",
                            "TRUE" if sec else "FALSE", int(cexpires or 0),
                            cname, cvalue))
                finally:
                    con.close()
            os.chmod(path, 0o600)
            try:
                import pwd
                pw = pwd.getpwnam("nuxel")
                os.chown(path, pw.pw_uid, pw.pw_gid)
            except (KeyError, OSError):
                pass
            return path, None
        except Exception as exc:  # noqa: BLE001
            try:
                if os.path.exists(path):
                    os.unlink(path)
            except OSError:
                pass
            return None, "Nuxel cookie export failed: %s" % exc

    def _downloader_cookie_args(self, source):
        source = str(source or "none").lower()
        if source in ("", "none", "no", "nocookies"):
            return [], "none", None, None
        if source in ("chrome", "firefox"):
            return ["--cookies-from-browser", source], source, None, None
        if source == "nuxel":
            path, err = self._nuxel_export_cookies()
            if err:
                return [], "nuxel", err, None
            return ["--cookies", path], "nuxel", None, path
        return [], source, "unsupported cookie source", None

    def _downloader_cookie_availability(self):
        db = self._nuxel_cookie_db()
        rows = [{"id": "nuxel", "label": "Nuxel", "available": bool(db),
                 "detail": ("WebKit cookie database found; exported privately per download" if db
                            else "no persistent WebKit cookie database found yet")}]
        for source, paths in (("chrome", ["/home/nuxel/.config/google-chrome",
                                          "/home/nuxel/.config/chromium"]),
                              ("firefox", ["/home/nuxel/.mozilla/firefox"])):
            present = any(os.path.isdir(p) for p in paths)
            rows.append({"id": source, "label": source.title(), "available": present,
                         "detail": ("browser profile present" if present else
                                    "browser profile not found on this device")})
        rows.append({"id": "none", "label": "No cookies", "available": True,
                     "detail": "public content only"})
        return rows

    def _ytdlp_run(self, argv, timeout):
        base = ["/usr/sbin/runuser", "-u", "nuxel", "--", "env",
                "HOME=/home/nuxel", "XDG_RUNTIME_DIR=/run/nuxel-wayland",
                "PATH=/usr/local/bin:/usr/bin:/bin"]
        return subprocess.run(base + argv, capture_output=True, text=True,
                              timeout=timeout, stdin=subprocess.DEVNULL)

    def _downloader_metadata(self, url, cookie_source):
        ok, url_or_err = self._downloader_validate_url(url)
        if not ok:
            return {"success": False, "error": "invalid_url", "detail": url_or_err}
        cookies, cookie_label, cookie_err, cookie_file = self._downloader_cookie_args(cookie_source)
        if cookie_err:
            return {"success": False, "error": "cookies_unavailable", "detail": cookie_err,
                    "cookie_source": cookie_source}
        try:
            return self._downloader_metadata_run(url_or_err, cookies, cookie_label)
        finally:
            if cookie_file:
                try:
                    os.unlink(cookie_file)
                except OSError:
                    pass

    def _downloader_metadata_run(self, url_or_err, cookies, cookie_label):
        if not os.path.exists(self.YTDLP):
            return {"success": False, "error": "yt_dlp_missing",
                    "detail": "yt-dlp is not installed on the device"}
        try:
            proc = self._ytdlp_run([self.YTDLP, "--dump-single-json", "--no-playlist",
                                    "--skip-download", "--no-warnings"] + cookies + [url_or_err],
                                   timeout=35)
        except (OSError, subprocess.SubprocessError) as exc:
            return {"success": False, "error": "metadata_failed", "detail": str(exc)}
        if proc.returncode != 0:
            return {"success": False, "error": "metadata_failed",
                    "detail": (proc.stderr or "yt-dlp metadata failed").strip()[-800:],
                    "cookie_source": cookie_label}
        try:
            doc = json.loads(proc.stdout or "{}")
        except ValueError as exc:
            return {"success": False, "error": "metadata_json", "detail": str(exc)}
        formats = []
        for f in (doc.get("formats") or []):
            if not isinstance(f, dict):
                continue
            formats.append({
                "format_id": f.get("format_id"), "ext": f.get("ext"),
                "resolution": f.get("resolution") or f.get("format_note"),
                "height": f.get("height"), "width": f.get("width"),
                "vcodec": f.get("vcodec"), "acodec": f.get("acodec"),
                "filesize": f.get("filesize") or f.get("filesize_approx"),
                "format_note": f.get("format_note"),
            })
        return {"success": True, "title": doc.get("title"),
                "thumbnail": doc.get("thumbnail"), "duration": doc.get("duration"),
                "webpage_url": doc.get("webpage_url") or url_or_err,
                "extractor": doc.get("extractor_key") or doc.get("extractor"),
                "uploader": doc.get("uploader"), "cookie_source": cookie_label,
                "formats": formats[:80], "format_count": len(formats),
                "audio_available": any((f.get("acodec") not in (None, "none")) for f in formats),
                "video_available": any((f.get("vcodec") not in (None, "none")) for f in formats)}

    def _downloader_jobs(self):
        return _DOWNLOAD_JOBS

    def _downloader_save_jobs(self):
        try:
            os.makedirs(os.path.dirname(self.DOWNLOAD_JOBS_FILE), exist_ok=True)
            with _DOWNLOAD_LOCK:
                doc = {"schema_version": 1, "jobs": list(_DOWNLOAD_JOBS.values())}
            tmp = self.DOWNLOAD_JOBS_FILE + ".tmp"
            with open(tmp, "w", encoding="utf-8") as fh:
                json.dump(doc, fh, indent=2, sort_keys=True)
            os.replace(tmp, self.DOWNLOAD_JOBS_FILE)
        except OSError:
            pass

    def _downloader_start(self, url, fmt, cookie_source):
        self._downloader_load_jobs()
        self._downloader_cleanup_cookie_files()
        ok, url_or_err = self._downloader_validate_url(url)
        if not ok:
            return {"success": False, "error": "invalid_url", "detail": url_or_err}
        fmt = str(fmt or "mp3").lower()
        if fmt not in ("mp3", "mp4"):
            return {"success": False, "error": "format must be mp3 or mp4"}
        # Validate every no-side-effect precondition BEFORE creating a private
        # Netscape cookie file.  Early returns after that point used to leak
        # the 0600 file when the queue was busy or ffmpeg was missing.
        if not os.path.exists(self.YTDLP):
            return {"success": False, "error": "yt_dlp_missing",
                    "detail": "yt-dlp is not installed; install the Fedora yt-dlp package"}
        if fmt == "mp3" and not (shutil.which("ffmpeg") or os.path.exists("/usr/bin/ffmpeg")):
            return {"success": False, "error": "ffmpeg_missing",
                    "detail": "MP3 extraction requires FFmpeg/FFprobe"}
        active = [j for j in _DOWNLOAD_JOBS.values() if j.get("status") in
                  ("queued", "validating", "extracting metadata", "downloading",
                   "post-processing", "verifying output", "starting", "running", "cancelling")]
        if len(active) >= 1:
            return {"success": False, "error": "queue_busy",
                    "detail": "one download is already active on this device"}
        try:
            free = shutil.disk_usage(self.DOWNLOAD_DIR).free if os.path.isdir(self.DOWNLOAD_DIR) else shutil.disk_usage("/home/nuxel").free
            if free < 256 * 1024 * 1024:
                return {"success": False, "error": "insufficient_storage",
                        "detail": "less than 256 MiB is free under ~/Downloads"}
        except OSError as exc:
            return {"success": False, "error": "storage_check_failed", "detail": str(exc)}
        cookies, cookie_label, cookie_err, cookie_file = self._downloader_cookie_args(cookie_source)
        if cookie_err:
            return {"success": False, "error": "cookies_unavailable", "detail": cookie_err}
        job_id = "dl-" + uuid.uuid4().hex[:12]
        os.makedirs(self.DOWNLOAD_DIR, exist_ok=True)
        try:
            import pwd
            pw = pwd.getpwnam("nuxel")
            os.chown(self.DOWNLOAD_DIR, pw.pw_uid, pw.pw_gid)
        except (KeyError, OSError):
            pass
        job = {"id": job_id, "url": url_or_err, "format": fmt,
               "cookie_source": cookie_label, "status": "queued",
               "progress": 0.0, "bytes": 0, "total_bytes": None, "speed": None,
               "eta": None, "file": None, "error": None, "started": time.time(),
               "updated": time.time(), "cancel_requested": False,
               "cookie_file": cookie_file}
        with _DOWNLOAD_LOCK:
            _DOWNLOAD_JOBS[job_id] = job
        self._downloader_save_jobs()
        thread = threading.Thread(target=self._downloader_worker,
                                  args=(job_id, url_or_err, fmt, cookies, cookie_file), daemon=True,
                                  name="nuxel-ytdlp-%s" % job_id)
        thread.start()
        return {"success": True, "job": job, "download_dir": self.DOWNLOAD_DIR,
                "cookie_source": cookie_label}

    def _downloader_worker(self, job_id, url, fmt, cookies, cookie_file=None):
        job = _DOWNLOAD_JOBS.get(job_id)
        if not job:
            return
        outtmpl = "%(title).180B [%(id)s].%(ext)s"
        progress_tpl = ("download:PROGRESS|%(progress.status)s|%(progress.downloaded_bytes)s|"
                        "%(progress.total_bytes_estimate)s|%(progress.speed)s|%(progress.eta)s")
        base = ["/usr/sbin/runuser", "-u", "nuxel", "--", "env",
                "HOME=/home/nuxel", "XDG_RUNTIME_DIR=/run/nuxel-wayland",
                "PATH=/usr/local/bin:/usr/bin:/bin"]
        cmd = [self.YTDLP, "--no-playlist", "--newline", "--no-colors",
               "--progress-template", progress_tpl,
               "--print", "after_move:FILEPATH|%(filepath)s",
               "-t", fmt, "-P", self.DOWNLOAD_DIR, "-o", outtmpl] + cookies + [url]

        def update(status, **fields):
            job.update(fields)
            job["status"] = status
            job["updated"] = time.time()
            self._downloader_save_jobs()

        update("downloading")
        try:
            proc = subprocess.Popen(base + cmd, stdout=subprocess.PIPE,
                                    stderr=subprocess.STDOUT, text=True,
                                    stdin=subprocess.DEVNULL, start_new_session=True)
        except OSError as exc:
            job["error"] = "could not start yt-dlp: %s" % exc
            job["status"] = "failed"
            if cookie_file:
                try:
                    os.unlink(cookie_file)
                except OSError:
                    pass
            job.pop("cookie_file", None)
            self._downloader_save_jobs()
            return
        job.update(status="downloading", pid=proc.pid, updated=time.time())
        self._downloader_save_jobs()
        tail = []
        final_path = None
        try:
            for raw_line in proc.stdout or []:
                line = raw_line.rstrip("\n")
                if not line:
                    continue
                if line.startswith("PROGRESS|"):
                    parts = line.split("|", 5)
                    if len(parts) >= 5:
                        status = parts[1]
                        try:
                            got = int(float(parts[2] or 0))
                        except (TypeError, ValueError):
                            got = 0
                        try:
                            total = int(float(parts[3])) if parts[3] and parts[3] != "NA" else None
                        except (TypeError, ValueError):
                            total = None
                        try:
                            speed = float(parts[4]) if parts[4] and parts[4] not in ("NA", "None") else None
                        except (TypeError, ValueError):
                            speed = None
                        try:
                            eta = int(float(parts[5])) if len(parts) > 5 and parts[5] and parts[5] not in ("NA", "None") else None
                        except (TypeError, ValueError):
                            eta = None
                        job["bytes"] = max(0, got)
                        job["total_bytes"] = total or job.get("total_bytes")
                        job["speed"] = speed
                        job["eta"] = eta
                        if job.get("total_bytes"):
                            job["progress"] = max(0.0, min(99.8, 100.0 * job["bytes"] / job["total_bytes"]))
                        if status == "finished":
                            update("post-processing", progress=99.8)
                        else:
                            job["updated"] = time.time()
                        continue
                if line.startswith("FILEPATH|"):
                    final_path = line.split("|", 1)[1].strip() or None
                    continue
                tail.append(line[-700:])
                tail = tail[-25:]
                if "Merging formats" in line or "Extracting audio" in line or "Post-process" in line:
                    update("post-processing")
                if job.get("cancel_requested"):
                    try:
                        os.killpg(proc.pid, signal.SIGTERM)
                    except OSError:
                        pass
            rc = proc.wait(timeout=10)
        except (OSError, subprocess.SubprocessError) as exc:
            tail.append(str(exc))
            try:
                os.killpg(proc.pid, signal.SIGTERM)
            except OSError:
                pass
            rc = 1
        job.pop("pid", None)
        if job.get("cancel_requested"):
            update("cancelled", error="cancelled by the operator")
        elif rc == 0:
            update("verifying output")
            if not final_path:
                candidates = []
                try:
                    for name in os.listdir(self.DOWNLOAD_DIR):
                        path = os.path.join(self.DOWNLOAD_DIR, name)
                        if not os.path.isfile(path) or name.startswith(".") or name.endswith(".part"):
                            continue
                        st = os.stat(path)
                        if st.st_mtime >= job.get("started", 0) - 3:
                            candidates.append((st.st_mtime, path))
                except OSError:
                    pass
                if candidates:
                    final_path = max(candidates)[1]
            ok_file, verified = self._downloader_verify_file(final_path, fmt)
            if ok_file:
                job["file"] = final_path
                job["verification"] = verified
                job["progress"] = 100.0
                update("completed", error=None)
                try:
                    _atomic_enqueue = getattr(self, "_media_changed", None)
                    if _atomic_enqueue:
                        _atomic_enqueue()
                except Exception:
                    pass
            else:
                update("failed", error=str(verified), file=final_path)
        else:
            update("failed", error="\n".join(tail[-8:])[-1600:] or ("yt-dlp rc=%s" % rc))
        if cookie_file:
            try:
                os.unlink(cookie_file)
            except OSError:
                pass
            job.pop("cookie_file", None)
        self._downloader_save_jobs()

    def _downloader_rpc(self, app_id, verb, params):
        params = params if isinstance(params, dict) else {}
        self._downloader_load_jobs()
        if verb == "cookies":
            return {"success": True, "sources": self._downloader_cookie_availability()}
        if verb in ("metadata", "probe"):
            return self._downloader_metadata(params.get("url"),
                                             params.get("cookie_source", "none"))
        if verb == "start":
            return self._downloader_start(params.get("url"), params.get("format", "mp3"),
                                          params.get("cookie_source", "none"))
        if verb == "status":
            job_id = params.get("job_id")
            if job_id:
                job = _DOWNLOAD_JOBS.get(job_id)
                return {"success": bool(job), "job": job}
            return {"success": True, "jobs": sorted(_DOWNLOAD_JOBS.values(),
                                                     key=lambda j: j.get("started", 0),
                                                     reverse=True),
                    "download_dir": self.DOWNLOAD_DIR,
                    "capabilities": {"yt_dlp": self.YTDLP,
                                     "ffmpeg": bool(shutil.which("ffmpeg")),
                                     "ffprobe": bool(shutil.which("ffprobe")),
                                     "arch": os.uname().machine,
                                     "active_limit": 1}}
        if verb == "cancel":
            job = _DOWNLOAD_JOBS.get(params.get("job_id"))
            if not job:
                return {"success": False, "error": "unknown job"}
            job["cancel_requested"] = True
            job["status"] = "cancelling"
            pid = job.get("pid")
            if pid:
                try:
                    os.killpg(int(pid), signal.SIGTERM)
                except OSError:
                    pass
            self._downloader_save_jobs()
            return {"success": True, "cancelling": True, "job": job}
        if verb == "where":
            return {"success": True, "download_dir": self.DOWNLOAD_DIR}
        return {"success": False, "error": "unknown downloader verb: %s" % verb}

    # ---- system appearance (GTK/libadwaita/portal) -----------------------
    APPEARANCE_FILE = "/var/lib/nuxel/appearance/appearance.json"
    USER_RUNTIME = "/run/user/1000"
    USER_BUS = "unix:path=/run/user/1000/bus"

    def _user_env(self):
        return {
            "XDG_RUNTIME_DIR": self.USER_RUNTIME,
            "DBUS_SESSION_BUS_ADDRESS": self.USER_BUS,
            "HOME": "/home/nuxel",
            "PATH": "/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin",
        }

    def _user_run(self, argv, timeout=8):
        # The bridge unit sets NoNewPrivileges=yes, which leaves CAP_SETUID out
        # of its effective set on this kernel.  A transient system-manager unit
        # with --uid/--gid performs the credential drop outside the bridge's
        # sandbox and is the same mechanism already used for native apps.
        return subprocess.run(
            ["/usr/bin/systemd-run", "--wait", "--pipe", "--collect", "--quiet",
             "--uid=1000", "--gid=1000",
             "--setenv=XDG_RUNTIME_DIR=" + self.USER_RUNTIME,
             "--setenv=DBUS_SESSION_BUS_ADDRESS=" + self.USER_BUS,
             "--setenv=HOME=/home/nuxel"] + argv,
            capture_output=True, text=True, timeout=timeout,
            stdin=subprocess.DEVNULL, env=dict(os.environ, PATH=
            "/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"))

    def _gsettings(self, key, value=None, timeout=5):
        argv = ["/usr/bin/gsettings"]
        if value is None:
            argv += ["get", "org.gnome.desktop.interface", key]
        else:
            argv += ["set", "org.gnome.desktop.interface", key, value]
        try:
            proc = self._user_run(argv, timeout=timeout)
            return (proc.returncode == 0, (proc.stdout or proc.stderr or "").strip())
        except (OSError, subprocess.TimeoutExpired) as exc:
            return (False, str(exc))

    def _appearance_read(self):
        doc = {}
        try:
            with open(self.APPEARANCE_FILE, "r", encoding="utf-8") as fh:
                doc = json.load(fh)
        except (OSError, ValueError):
            doc = {}
        scheme_ok, scheme = self._gsettings("color-scheme")
        theme_ok, theme = self._gsettings("gtk-theme")
        portal = None
        try:
            proc = self._user_run([
                "/usr/bin/gdbus", "call", "--session",
                "--dest", "org.freedesktop.portal.Desktop",
                "--object-path", "/org/freedesktop/portal/desktop",
                "--method", "org.freedesktop.portal.Settings.Read",
                "org.freedesktop.appearance", "color-scheme"], timeout=3)
            portal = {"available": proc.returncode == 0,
                      "reply": ((proc.stdout or proc.stderr or "").strip())[:300]}
        except (OSError, subprocess.TimeoutExpired) as exc:
            portal = {"available": False, "reply": str(exc)}
        return {
            "success": True,
            "mode": doc.get("mode") or "system",
            "gtk_theme": doc.get("gtk_theme") or ("Adwaita-dark" if "dark" in str(theme).lower() else "Adwaita"),
            "persisted": bool(doc),
            "readback": {"color_scheme": scheme if scheme_ok else None,
                         "gtk_theme": theme if theme_ok else None},
            "portal": portal,
            "flatpak_theme_extensions": self._flatpak_theme_extensions(),
        }

    def _flatpak_theme_extensions(self):
        try:
            proc = subprocess.run(["/usr/bin/flatpak", "list", "--columns=application,arch,branch"],
                                  capture_output=True, text=True, timeout=8)
            rows = [line for line in (proc.stdout or "").splitlines()
                    if "theme" in line.lower() or "adwaita" in line.lower()]
            return rows
        except (OSError, subprocess.TimeoutExpired):
            return []

    def _appearance_rpc(self, verb, params):
        params = params if isinstance(params, dict) else {}
        if verb in ("get", "status"):
            return self._appearance_read()
        if verb != "set":
            return {"success": False, "error": "unknown appearance verb: %s" % verb}
        mode = str(params.get("mode") or "system").lower()
        if mode not in ("system", "light", "dark"):
            return {"success": False, "error": "mode must be system, light or dark"}
        requested_theme = str(params.get("gtk_theme") or "").strip()
        if requested_theme not in ("", "Adwaita", "Adwaita-dark"):
            return {"success": False, "error": "gtk_theme must be Adwaita or Adwaita-dark"}
        if mode == "dark":
            theme = requested_theme or "Adwaita-dark"
            scheme = "prefer-dark"
        elif mode == "light":
            theme = requested_theme or "Adwaita"
            scheme = "prefer-light"
        else:
            theme = requested_theme or "Adwaita"
            scheme = "default"
        actions = []
        for key, value in (("color-scheme", scheme), ("gtk-theme", theme)):
            ok, detail = self._gsettings(key, value)
            actions.append({"key": key, "value": value, "ok": ok, "detail": detail})
        # gtk-application-prefer-dark-theme is intentionally NOT used as the
        # primary switch (libadwaita uses color-scheme).  Set it only if the
        # schema exposes it; failure is non-fatal and reported.
        ok, detail = self._gsettings("gtk-application-prefer-dark-theme",
                                     "true" if mode == "dark" else "false")
        actions.append({"key": "gtk-application-prefer-dark-theme",
                        "ok": ok, "detail": detail})
        # Explicit per-user GTK settings files are a compatibility fallback for
        # GTK3/GTK4 apps that do not consult the portal.  No GTK_THEME process
        # environment variable is injected globally.
        try:
            import configparser
            for version in ("gtk-3.0", "gtk-4.0"):
                path = "/home/nuxel/.config/%s/settings.ini" % version
                os.makedirs(os.path.dirname(path), exist_ok=True)
                cp = configparser.ConfigParser()
                try:
                    cp.read(path)
                except Exception:
                    cp = configparser.ConfigParser()
                if not cp.has_section("Settings"):
                    cp.add_section("Settings")
                cp.set("Settings", "gtk-theme-name", theme)
                cp.set("Settings", "gtk-application-prefer-dark-theme",
                       "true" if mode == "dark" else "false")
                tmp = path + ".tmp"
                with open(tmp, "w", encoding="utf-8") as fh:
                    cp.write(fh)
                os.chmod(tmp, 0o644)
                os.replace(tmp, path)
                try:
                    import pwd
                    pw = pwd.getpwnam("nuxel")
                    os.chown(path, pw.pw_uid, pw.pw_gid)
                except (KeyError, OSError):
                    pass
        except OSError as exc:
            actions.append({"key": "gtk-settings-ini", "ok": False, "detail": str(exc)})
        doc = {"schema_version": 1, "mode": mode, "gtk_theme": theme,
               "color_scheme": scheme, "updated": time.time()}
        try:
            os.makedirs(os.path.dirname(self.APPEARANCE_FILE), exist_ok=True)
            tmp = self.APPEARANCE_FILE + ".tmp"
            with open(tmp, "w", encoding="utf-8") as fh:
                json.dump(doc, fh, indent=2, sort_keys=True)
            os.replace(tmp, self.APPEARANCE_FILE)
        except OSError as exc:
            return {"success": False, "error": "could not persist appearance",
                    "detail": str(exc), "actions": actions}
        result = self._appearance_read()
        result.update({"success": True, "actions": actions, "set": doc})
        return result

    # ---- central sound manager / clock scheduler -------------------------
    SOUND_SOCKET = os.environ.get("NUXEL_SOUNDD_SOCKET", "/run/nuxel/soundd.sock")
    CLOCK_SCHEDULE = "/var/lib/nuxel/clock/schedule.json"
    CLOCK_STATE = "/run/nuxel/clockd.state"
    CLOCK_STOP = "/run/nuxel/clock.stop"
    CLOCK_SOCKET = os.environ.get("NUXEL_CLOCK_SOCKET", "/run/nuxel/clockd.sock")

    def _sound_request(self, payload, timeout=8.0):
        """Talk to the local soundd socket; never start a player/decoder here."""
        try:
            sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
            sock.settimeout(float(timeout))
            sock.connect(self.SOUND_SOCKET)
            sock.sendall((json.dumps(payload) + "\n").encode("utf-8"))
            buf = b""
            while b"\n" not in buf:
                chunk = sock.recv(65536)
                if not chunk:
                    break
                buf += chunk
            sock.close()
            doc = json.loads(buf.split(b"\n", 1)[0].decode("utf-8"))
            return doc if isinstance(doc, dict) else {"success": False, "error": "bad soundd reply"}
        except (OSError, ValueError) as exc:
            return {"success": False, "error": "sound-manager-unavailable", "detail": str(exc)}

    def _sound_rpc(self, app_id, verb, params):
        params = params if isinstance(params, dict) else {}
        if verb in ("state", "status", "list"):
            return self._sound_request({"cmd": "state"})
        if verb in ("refresh", "rescan"):
            return self._sound_request({"cmd": "rescan"})
        if verb == "assign":
            return self._sound_request({
                "cmd": "assign", "action": params.get("action"),
                "path": params.get("path"), "gain": params.get("gain")})
        if verb == "preview":
            return self._sound_request({
                "cmd": "preview", "action": params.get("action", "other"),
                "path": params.get("path")})
        if verb == "play":
            # The volume path must return immediately; decoding is preloaded by
            # soundd.  An optional action selects the persisted assignment.
            return self._sound_request({
                "cmd": "play", "action": params.get("action", "other"),
                "path": params.get("path"), "loop": bool(params.get("loop")),
                "token": params.get("token")})
        if verb == "stop":
            return self._sound_request({
                "cmd": "stop", "token": params.get("token"),
                "action": params.get("action")})
        if verb == "import":
            if app_id not in ("nuxel-settings", "org.nuxel.Home", "org.nuxel.Nuxtore"):
                return {"success": False, "error": "capability_denied",
                        "detail": "sound import is limited to Settings/Home/NuxTore"}
            data = params.get("data_b64") or ""
            if not isinstance(data, str) or len(data) > (24 * 1024 * 1024 * 4 // 3 + 16):
                return {"success": False, "error": "file too large"}
            return self._sound_request({
                "cmd": "import", "name": params.get("name") or "sound.mp3",
                "data_b64": data}, timeout=20.0)
        # PWNAGE-102000: output policy lives in nuxel-soundd, the single owner
        # of PipeWire route changes.  These verbs never create a fake sink.
        if verb in ("outputs", "audio-status", "audio-outputs"):
            return self._sound_request({"cmd": "outputs"})
        if verb in ("diagnostics", "audio-diagnostics"):
            return self._sound_request({"cmd": "diagnostics"})
        if verb in ("routing", "set-routing"):
            return self._sound_request({
                "cmd": "set-routing", "mode": params.get("mode"),
                "preferred_id": params.get("preferred_id")})
        if verb in ("select-output", "set-output"):
            return self._sound_request({
                "cmd": "select-output",
                "id": params.get("id") or params.get("stable_id")})
        if verb in ("set-volume", "set-output-volume"):
            return self._sound_request({
                "cmd": "set-volume", "percent": params.get("percent", params.get("volume"))})
        if verb in ("set-muted", "set-output-muted"):
            return self._sound_request({"cmd": "set-muted", "muted": params.get("muted", False)})
        if verb == "test-output":
            return self._sound_request({"cmd": "test-output", "path": params.get("path")},
                                       timeout=12.0)
        return {"success": False, "error": "unknown sound verb: %s" % verb}

    def _clock_request(self, payload, timeout=5.0):
        """Proxy one request to the root-owned nuxel-clockd socket.

        The bridge never mutates the schedule file directly: nuxel-clockd is
        the sole owner of alarm/timer state and of firing occurrences.  A dead
        daemon is reported as unavailable; callers never get a fabricated
        success response.
        """
        import socket as _socket
        path = os.environ.get("NUXEL_CLOCK_SOCKET", self.CLOCK_SOCKET)
        try:
            with _socket.socket(_socket.AF_UNIX, _socket.SOCK_STREAM) as sock:
                sock.settimeout(timeout)
                sock.connect(path)
                sock.sendall((json.dumps(payload, sort_keys=True) + "\n").encode("utf-8"))
                chunks = []
                total = 0
                while total < 1048576:
                    chunk = sock.recv(65536)
                    if not chunk:
                        break
                    chunks.append(chunk)
                    total += len(chunk)
                    if b"\n" in chunk:
                        break
                raw = b"".join(chunks).decode("utf-8", "replace").strip()
                doc = json.loads(raw or "{}")
                if not isinstance(doc, dict):
                    return {"success": False, "error": "clock daemon returned invalid JSON",
                            "error_code": "BAD_CLOCK_REPLY"}
                return doc
        except (OSError, ValueError) as exc:
            return {"success": False, "error": "clock scheduler unavailable",
                    "error_code": "CLOCK_UNAVAILABLE", "detail": str(exc)}

    def _clock_rpc(self, app_id, verb, params):
        params = params if isinstance(params, dict) else {}
        aliases = {
            "sync": "sync", "set": "sync", "status": "status",
            "list-alarms": "list-alarms", "create-alarm": "create-alarm",
            "add-alarm": "create-alarm", "update-alarm": "update-alarm",
            "delete-alarm": "delete-alarm", "enable-alarm": "enable-alarm",
            "start-timer": "start-timer", "pause-timer": "pause-timer",
            "resume-timer": "resume-timer", "reset-timer": "reset-timer",
            "stop-timer": "stop-timer", "set-timer": "set-timer",
            "dismiss-occurrence": "dismiss-occurrence",
            "snooze-occurrence": "snooze-occurrence", "get-settings": "get-settings",
            "set-settings": "set-settings", "set-sound": "set-sound",
            "preview": "preview-sound", "preview-sound": "preview-sound",
            "stop-preview": "stop-preview", "capabilities": "capabilities",
            "calendar-reminders": "calendar-reminders",
            "set-calendar-reminders": "set-calendar-reminders", "stop": "stop",
        }
        cmd = aliases.get(verb)
        if cmd is None:
            return {"success": False, "error": "unknown clock verb: %s" % verb,
                    "error_code": "UNKNOWN_VERB"}
        doc = self._clock_request({"cmd": cmd, "params": params})
        # Compatibility: an older deployed clockd understood only sync/status/
        # stop.  It is still the authority for those verbs.  New operations are
        # reported unavailable rather than emulated in the bridge.
        return doc

    def _app_orientation_defaults_rpc(self, params):
        doc = self._load_app_orientation_defaults()
        return {"success": True,
                "default": doc.get("default", APP_ORIENTATION_DEFAULT_MODE),
                "apps": dict(doc.get("apps", {}) or {}),
                "force": dict(doc.get("force", {}) or {}),
                "modes": list(APP_ORIENTATION_MODES)}

    def _app_apply_orientation_rpc(self, params):
        """Apply an app's configured launch rotation now (PWA open/resume)."""
        app_id = str(params.get("app_id", ""))
        if not APP_ID_RE.match(app_id):
            return {"success": False, "error": "invalid_app_id", "app_id": app_id}
        doc = begin_app_orientation(app_id)
        if doc.get("error") == "no_scope_pose":
            # No explicit pose: the app inherits the owner policy untouched.
            return {"success": True, "applied": False, "app_id": app_id,
                    "mode": current_orientation_mode(),
                    "scope": "inherited",
                    "forced": forced_orientation_for_app(app_id) is not None}
        return {"success": bool(doc.get("success")),
                "applied": bool(doc.get("success")) and
                doc.get("action") == "apply",
                "app_id": app_id,
                "mode": (doc.get("pose") or current_orientation_mode()),
                "scope": "app",
                "forced": forced_orientation_for_app(app_id) is not None}

    def _app_set_orientation_default_rpc(self, params):
        app_id = str(params.get("app_id", ""))
        mode = str(params.get("orientation", params.get("mode", "")))
        force = params.get("force", None)
        if not APP_ID_RE.match(app_id):
            return {"success": False, "error": "invalid_app_id"}
        doc = self._load_app_orientation_defaults()
        apps = dict(doc.get("apps", {}) or {})
        forced = dict(doc.get("force", {}) or {})
        if mode in APP_ORIENTATION_MODES:
            apps[app_id] = mode
        elif mode in ("", "default", "inherit"):
            apps.pop(app_id, None)
        else:
            return {"success": False, "error": "invalid_orientation", "mode": mode}
        if force is not None:
            if force and apps.get(app_id) in APP_ORIENTATION_MODES:
                # Force only means something for an explicit mode; an inherited
                # entry has nothing to pin, so it is never silently invented.
                forced[app_id] = apps[app_id]
            else:
                forced.pop(app_id, None)
        elif app_id in forced and forced[app_id] != apps.get(app_id):
            # Changing the mode keeps a previously forced app forced at the new
            # mode, but removing the mode removes the force too.
            if apps.get(app_id) in APP_ORIENTATION_MODES:
                forced[app_id] = apps[app_id]
            else:
                forced.pop(app_id, None)
        doc["apps"] = apps
        doc["force"] = forced
        self._save_app_orientation_defaults(doc)
        # A force toggle must take effect immediately for the foreground app,
        # not only on the next focus change.
        applied = False
        if app_id in forced:
            # Take the new forced pose as an application scope now; releasing
            # it later restores whatever policy was in force before.
            doc_scope = begin_app_orientation(app_id, self._resolve_surface_id(app_id))
            applied = bool(doc_scope.get("success"))
        elif app_id not in apps:
            # The app no longer has any pose: drop a live scope for it so the
            # device returns to the captured owner policy.
            release_app_orientation(app_id, self._resolve_surface_id(app_id))
        return {"success": True, "app_id": app_id, "orientation": apps.get(app_id),
                "force": app_id in forced,
                "forced_orientation": forced.get(app_id),
                "applied": applied,
                "default": doc.get("default", APP_ORIENTATION_DEFAULT_MODE)}

    def _permd(self, args):
        exe = "/usr/lib/nuxel/nuxel-permissions/nuxel-permd.py"
        if not os.path.exists(exe):
            return {"success": False, "error": "permd_unavailable",
                    "offline": True, "denied": True}
        try:
            proc = subprocess.run(["python3", exe] + args,
                                  capture_output=True, timeout=25, text=True)
        except (OSError, subprocess.TimeoutExpired) as exc:
            return {"success": False, "error": "permd_failed", "offline": True,
                    "denied": True, "detail": str(exc)}
        out = (proc.stdout or "").strip()
        err = (proc.stderr or "").strip()
        doc = None
        if out:
            try:
                doc = json.loads(out)
            except ValueError:
                doc = None
        if isinstance(doc, (dict, list)):
            if isinstance(doc, dict):
                doc["_rc"] = proc.returncode
            return {"success": proc.returncode == 0, "rc": proc.returncode,
                    "data": doc, "denied": proc.returncode != 0}
        return {"success": proc.returncode == 0, "rc": proc.returncode,
                "stdout": out[-400:], "stderr": err[-400:],
                "denied": proc.returncode != 0}

    SELF_REQUEST_FORBIDDEN = frozenset((
        "location:manage", "bluetooth:manage", "network:manage",
        "system:inspect", "shell:local-pty", "sms_send_raw",
    ))

    @staticmethod
    def _forget_location_fix_if_needed(capability, app_id=None):
        """Invalidate the cached position only when read/policy was revoked."""
        if capability not in ('location', 'location:read', 'location:manage'):
            return
        # This optional post-revoke hook deliberately keeps the bridge protocol
        # at version 1: an older peer that lacks it still enforces the denial
        # from the persisted grant store; only its in-memory last fix is kept.
        try:
            bus = dbus.SystemBus()
            bridge = bus.get_object('org.nuxel.Bridge', '/org/nuxel/Bridge', introspect=False)
            iface = dbus.Interface(bridge, 'org.nuxel.Bridge')
            if app_id and capability in ('location', 'location:read'):
                # The per-app lease must end as soon as its read grant is
                # denied or revoked, even if the app never calls stop again.
                iface.LocationStop(app_id, timeout=BRIDGE_DBUS_TIMEOUT_SECONDS)
            iface.ForgetLocationFix(timeout=BRIDGE_DBUS_TIMEOUT_SECONDS)
        except Exception as exc:  # noqa: BLE001
            logger.warning("could not clear cached location after revoke: %s", exc)

    def _permissions_rpc(self, app_id, verb, params):
        """Central permission policy (permD) facade. Fail closed: any
        unavailable/malformed/unknown result is denied. Only the owner-facing
        permission surfaces (Settings / Home / Permission Manager) may mutate
        policy; an ordinary app may only read its own grants/checks and never
        claim another app's identity."""
        params = params if isinstance(params, dict) else {}
        target = str(params.get("app_id", app_id))
        cap = str(params.get("capability", ""))
        if not APP_ID_RE.match(target):
            return {"success": False, "error": "invalid_app_id", "denied": True}

        owner_apps = {"nuxel-settings", "org.nuxel.Home", "org.nuxel.Permissions"}
        is_owner = app_id in owner_apps
        is_self = target == app_id

        def _denied(code, detail):
            return {"success": False, "error": code, "denied": True, "detail": detail}

        def _envelope(res, fallback=None):
            if not isinstance(res, dict):
                return {"success": bool(fallback), "denied": not bool(fallback), "raw": res}
            ok = res.get("success", fallback)
            if ok is None:
                ok = res.get("rc", 1) == 0
            out = dict(res)
            out.pop("_rc", None)
            out.pop("data", None)
            out.pop("stdout", None)
            out.pop("stderr", None)
            out["success"] = bool(ok)
            out["denied"] = not bool(ok)
            return out

        if verb in ("list", "get-app", "show"):
            if not (is_owner or is_self):
                return _denied("capability_denied", "permission policy is owner-only")
            res = self._permd(["show", target, "--json"])
            doc = res.get("data") if isinstance(res, dict) else None
            if not isinstance(doc, dict):
                return _envelope(res, fallback=False)
            grants = doc.get("grants", {})
            if not isinstance(grants, dict):
                grants = {}
            enforcement = dict(doc.get("enforcement", {}) or {})
            matrix_res = self._permd(["enforcement-matrix", "--json"])
            matrix = matrix_res.get("data") if isinstance(matrix_res, dict) else None
            if isinstance(matrix, dict):
                for row in (matrix.get("capabilities") or []):
                    if isinstance(row, dict) and row.get("id"):
                        enforcement.setdefault(row["id"], row)
            return {
                "success": True,
                "app_id": doc.get("app_id", target),
                "capabilities": sorted(grants),
                "grants": grants,
                "declared": doc.get("declared", []),
                "unsupported": doc.get("unsupported", []),
                "enforcement": enforcement,
                "decisions": doc.get("decisions", {}),
                "kernel": doc.get("kernel", {}),
            }
        if verb == "apps":
            if not is_owner:
                return _denied("capability_denied", "permission inventory is owner-only")
            res = self._permd(["list", "--json"])
            data = res.get("data") if isinstance(res, dict) else None
            return {"success": True, "apps": data if isinstance(data, list) else []}
        if verb == "check":
            if not cap:
                return _denied("capability_required", "capability is required")
            if not (is_owner or is_self):
                return _denied("capability_denied", "cannot check another app's grants")
            return self._permd(["check", target, cap])

        if verb in ("grant", "request"):
            if not cap:
                return _denied("capability_required", "capability is required")
            # An app may only ever ask for access to its own user data.  The
            # device-wide controls (location:manage, bluetooth:manage, …) mutate
            # policy for every app and stay owner-only.  Without this boundary a
            # third-party app could request a control token and hand itself the
            # ability to switch the privacy policy off.
            if is_self and not is_owner and cap in self.SELF_REQUEST_FORBIDDEN:
                return _denied("capability_denied",
                               "device-wide control is granted only by the owner permission manager")
            if verb == "request" and is_self and not is_owner:
                # The consent surface is owner-only, but an app must be able to
                # use a grant the owner has already issued.  Check the live
                # permission store; never grant on behalf of the caller.
                existing = self._permd(["check", target, cap])
                if existing.get("success"):
                    return {"success": True, "state": "granted", "app_id": target,
                            "capability": cap}
            if not is_owner:
                # This handset has no interactive PhoshAgent consent surface.
                # Fail closed rather than silently auto-approving an app request.
                return _denied("consent_unavailable",
                               "no interactive consent surface; the owner grants permissions in Settings")
            res = self._permd(["grant", target, cap, "--duration", "always"])
            out = _envelope(res)
            out["app_id"] = target
            out["capability"] = cap
            # A consent decision always means "reload the shared store now", so
            # the very next Location/mic/NFC RPC sees it without a restart.
            self._invalidate_capability_cache()
            return out
        if verb == "deny":
            if not cap:
                return _denied("capability_required", "capability is required")
            if not is_owner:
                return _denied("capability_denied", "only the owner may deny permissions")
            res = self._permd(["deny", target, cap])
            out = _envelope(res)
            if out.get("success"):
                self._forget_location_fix_if_needed(cap, target)
            out["app_id"] = target
            out["capability"] = cap
            self._invalidate_capability_cache()
            return out
        if verb == "revoke":
            if not cap:
                return _denied("capability_required", "capability is required")
            if not is_owner:
                return _denied("capability_denied", "only the owner may revoke permissions")
            res = self._permd(["revoke", target, cap])
            out = _envelope(res)
            if out.get("success"):
                self._forget_location_fix_if_needed(cap, target)
            out["app_id"] = target
            out["capability"] = cap
            self._invalidate_capability_cache()
            return out
        if verb == "revoke-all":
            if not is_owner:
                return _denied("capability_denied", "only the owner may revoke permissions")
            out = _envelope(self._permd(["revoke-all", target]))
            if out.get("success"):
                self._forget_location_fix_if_needed('location', target)
            self._invalidate_capability_cache()
            return out
        # ---- in-app consent surface (nuxel-consentd) ---------------------
        # The Home notification shade forwards the four consent buttons here.
        # Only the Home/Settings/Permission Manager surfaces may resolve a
        # prompt; an ordinary app must never answer its own consent card.
        if verb in ("respond", "pending", "consent-status"):
            if not is_owner:
                return _denied("capability_denied",
                               "only the owner surfaces may answer a consent prompt")
            res = self._consent_rpc(verb, params)
            res["app_id"] = target
            return res
        return {"success": False, "error": "unknown permissions verb: " + verb,
                "denied": True}

    def _invalidate_capability_cache(self):
        """Make the next authorization check re-read the shared grant store.

        Settings and the consent prompt write permD's files; the running bridge
        must not answer with its boot-time snapshot (the historical
        "granted but still denied" bug).
        """
        # BridgeAPIHandler re-reads the shared store before every authorization
        # check; this hook exists so a consent reply can also force the next
        # read to happen immediately when a live service object is wired in.
        service = getattr(self, 'bridge_service', None) or getattr(self, 'service', None)
        reload_fn = getattr(service, 'reload_grants', None) if service is not None else None
        if callable(reload_fn):
            try:
                reload_fn()
                return True
            except Exception as exc:  # noqa: BLE001 - never break a policy write
                logger.warning('grant reload after policy write failed: %s', exc)
        return False

    def _nfc_granted_for(self, app_id, verb):
        """Read the shared permD store for an ``nfc`` grant (fail closed)."""
        return _nfc_store_grants(app_id, verb)

    def _fingerprint_enroll_granted(self, app_id):
        """Require the narrow persisted fingerprint_enroll grant.

        The allowlist above proves the *surface* is Settings.  This second
        check proves the owner has not revoked the capability in the canonical
        Nuxel permission store.  Both must hold before any credential-bearing
        enrollment RPC reaches the native provider.
        """
        if app_id not in ("nuxel-settings", "org.nuxel.Settings"):
            return False
        # Read-only query through the same persisted nuxel-permd store the
        # Settings permission panel mutates.  ``check`` exits 0 only for an
        # allowed decision; any missing store/unknown capability/malformed
        # response stays denied.
        res = self._permd(["check", app_id, "fingerprint_enroll"])
        return bool(isinstance(res, dict) and res.get("success") is True
                    and res.get("denied") is False)

    def _consent_rpc(self, verb, params):
        """List/answer a pending consent prompt on the shared system bus.

        The agent (nuxel-consent-agent) owns org.nuxel.PhoshAgent on BOTH the
        per-user session bus (where nuxel-portal asks) and the system bus.  The
        HTTP bridge runs as root and this image's session bus drops root's
        Hello, so this path uses the system bus.
        """
        if verb == "consent-status":
            return {"success": True, "owner": True, "surface": "org.nuxel.PhoshAgent"}
        try:
            bus = dbus.SystemBus()
            obj = bus.get_object('org.nuxel.PhoshAgent', '/org/nuxel/PhoshAgent')
            iface = dbus.Interface(obj, 'org.nuxel.PhoshAgent')
            if verb == "pending":
                return json.loads(str(iface.ListPending()))
            if verb != "respond":
                return {"success": False, "error": "unknown_consent_verb"}
            request_id = str(params.get("request_id") or "")
            action = str(params.get("action") or "").lower()
            if action not in ("allow-once", "allow-always", "deny", "cancel"):
                return {"success": False, "error": "invalid_action"}
            if not request_id:
                return {"success": False, "error": "request_id_required"}
            return json.loads(str(iface.Respond(request_id, action)))
        except dbus.exceptions.DBusException as exc:
            return {"success": False, "error": "consent_unavailable",
                    "detail": str(exc)[:300]}
        except (ValueError, TypeError) as exc:
            return {"success": False, "error": "consent_bad_reply",
                    "detail": str(exc)[:300]}

    @staticmethod
    def _consent_env():
        env = {k: v for k, v in os.environ.items()
               if k not in ("PYTHONPATH", "DBUS_SYSTEM_BUS_ADDRESS")}
        env.update({"HOME": "/home/nuxel",
                    "XDG_RUNTIME_DIR": "/run/user/1000",
                    "DBUS_SESSION_BUS_ADDRESS": "unix:path=/run/user/1000/bus"})
        return env

    @staticmethod
    def _phone_session_bus_address():
        addr = os.environ.get("NUXEL_PHONE_SESSION_BUS")
        if addr:
            return addr
        # The interactive consent surface and the nuxel-portal broker share the
        # real per-user session bus.  /run/nuxel-wayland/bus is the
        # compositor's root-only bus and refuses uid 1000 clients.
        return "unix:path=/run/user/1000/bus"

    # ---- Settings -> Services (PWNAGE-88000) -------------------------------
    SERVICE_POLICY_PATH = "/etc/nuxel/services/service-policy.json"

    def _services_policy(self):
        doc = {"allowlist": [], "essential": []}
        try:
            with open(self.SERVICE_POLICY_PATH, "r", encoding="utf-8") as fh:
                loaded = json.load(fh)
            if isinstance(loaded, dict):
                doc = loaded
        except (OSError, ValueError):
            pass
        return doc

    def _systemctl(self, args, timeout=12):
        try:
            proc = subprocess.run(["/usr/bin/systemctl"] + args,
                                  capture_output=True, text=True, timeout=timeout)
            return proc.returncode, (proc.stdout or "").strip(), (proc.stderr or "").strip()
        except (OSError, subprocess.TimeoutExpired) as exc:
            return 1, "", str(exc)

    def _unit_active(self, unit):
        rc, out, _ = self._systemctl(["is-active", unit], timeout=6)
        return rc == 0, out

    def _unit_enabled(self, unit):
        rc, out, _ = self._systemctl(["is-enabled", unit], timeout=6)
        return rc == 0, out

    def _services_rpc(self, app_id, verb, params):
        params = params if isinstance(params, dict) else {}
        if app_id not in ("org.nuxel.Settings", "nuxel-settings", "org.nuxel.Home"):
            return {"success": False, "error": "capability_denied",
                    "detail": "service control is owner-only"}
        policy = self._services_policy()
        allowlist = set(policy.get("allowlist") or [])
        essential = set(policy.get("essential") or [])
        unlocked = getattr(self, "_services_unlocked", False)
        if verb in ("list", "status"):
            rows = []
            for unit in sorted(allowlist):
                active, active_state = self._unit_active(unit)
                enabled, enabled_state = self._unit_enabled(unit)
                rows.append({"unit": unit, "active": active, "active_state": active_state,
                             "enabled": enabled, "enabled_state": enabled_state,
                             "essential": unit in essential})
            return {"success": True, "services": rows,
                    "essential": sorted(essential), "unlocked": unlocked}
        if verb == "unlock":
            self._services_unlocked = True
            self._services_unlocked_at = time.time()
            return {"success": True, "unlocked": True}
        if verb == "lock":
            self._services_unlocked = False
            return {"success": True, "unlocked": False}
        if not unlocked:
            return {"success": False, "error": "locked",
                    "detail": "unlock the Services section before mutating units"}
        if verb in ("daemon-reload", "daemon-reexec"):
            if params.get("confirm") is not True:
                return {"success": False, "error": "confirmation_required",
                        "detail": verb + " requires explicit confirmation"}
            rc, out, err = self._systemctl([verb], timeout=30)
            return {"success": rc == 0, "verb": verb, "detail": out or err}
        if verb in ("start", "stop", "restart", "reload", "enable", "disable"):
            unit = str(params.get("unit") or "")
            if unit not in allowlist:
                return {"success": False, "error": "not_allowed",
                        "detail": "unit is not in the service allowlist"}
            if unit in essential and verb in ("stop", "disable"):
                return {"success": False, "error": "essential_service_protected",
                        "detail": unit + " is system-essential and cannot be stopped or disabled"}
            if unit in essential and verb in ("restart", "reload") and params.get("confirm") is not True:
                return {"success": False, "error": "confirmation_required",
                        "detail": "restart/reload of an essential service requires confirmation"}
            rc, out, err = self._systemctl([verb, unit], timeout=30)
            active, active_state = self._unit_active(unit)
            enabled, enabled_state = self._unit_enabled(unit)
            return {"success": rc == 0, "unit": unit, "verb": verb,
                    "detail": out or err, "active": active, "active_state": active_state,
                    "enabled": enabled, "enabled_state": enabled_state}
        return {"success": False, "error": "unknown service verb: " + verb}

    # ---- PenguInterface spoofing (PWNAGE-88000 / PWNAGE-91000) -----------
    # Owner config is persistent so per-app fields survive a reboot.  Runtime
    # injection artifacts are written under /run only when an app is launched.
    SPOOF_STATE_DIR = os.environ.get("NUXEL_SPOOF_STATE_DIR", "/var/lib/nuxel/spoof")
    SPOOF_RUNTIME_DIR = os.environ.get("NUXEL_SPOOF_RUNTIME_DIR", "/run/nuxel/spoof")
    SPOOF_STATE = os.path.join(SPOOF_STATE_DIR, "profile.json")
    SPOOF_LEGACY_PROFILE = "/run/nuxel/spoof/profile.json"
    SPOOF_OS_RELEASE = "/run/nuxel/spoof/os-release"
    SPOOF_LIB = "/usr/lib/nuxel/spoof/libnuxel-spoof.so"
    SPOOF_PRELOAD = "/usr/lib/nuxel/spoof/electron-spoof-preload.js"
    # Patched teams-for-linux renderer module.  It fixes upstream's
    # structuredClone(NavigatorUAData) crash (which left UA-CH reporting Linux)
    # and advances the AAD converged-login pagination past the desktop-SSO
    # "Switch Edge profile" spinner.  Shipped next to api.py by the live deploy.
    SPOOF_TEAMS_EMULATE = os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "teams_emulatePlatform.js")
    TEAMS_ASAR = ("/var/lib/flatpak/app/com.github.IsmaelMartinez."
                  "teams_for_linux/current/active/files/teams-for-linux/"
                  "resources/app.asar")
    SPOOF_WINDOWS_UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                        "AppleWebKit/537.36 (KHTML, like Gecko) "
                        "Chrome/152.0.0.0 Safari/537.36")
    SPOOF_DEFAULT_UNAME = {
        "sysname": "windows_nt",
        "nodename": "WIN-CLIENT",
        "release": "10.0",
        "version": "#1 SMP PREEMPT",
        "machine": "amd64",
    }
    _TEAMS_ASAR_PATCH_CACHE = {}
    _TEAMS_ASAR_PATCH_LOCK = threading.Lock()

    @classmethod
    def _spoof_clean_uname(cls, raw):
        raw = raw if isinstance(raw, dict) else {}
        out = {}
        for key, default in cls.SPOOF_DEFAULT_UNAME.items():
            value = raw.get(key)
            text = str(value).strip() if value not in (None, "") else default
            out[key] = text[:200]
        return out

    @classmethod
    def _spoof_norm_config(cls, raw, enabled=None):
        """Return one normalized spoof config, or None for an empty document."""
        if not isinstance(raw, dict):
            return None
        ua = str(raw.get("ua") or "").strip()[:4096]
        os_release = raw.get("os_release")
        if os_release is None:
            os_release = raw.get("os_release_text")
        os_release = str(os_release).strip("\n") if os_release else ""
        if len(os_release) > 16384:
            os_release = os_release[:16384]
        if enabled is None:
            enabled = bool(raw.get("enabled", True))
        cfg = {
            "enabled": bool(enabled),
            "ua": ua or None,
            "os_release": os_release or None,
            "uname": cls._spoof_clean_uname(raw.get("uname")),
        }
        try:
            if raw.get("updated") is not None:
                cfg["updated"] = int(raw.get("updated"))
        except (TypeError, ValueError):
            pass
        return cfg

    @classmethod
    def _spoof_norm_doc(cls, raw):
        """Normalize v1 (targets list) and v2 (global + apps map) documents."""
        doc = {"schema_version": 2, "global": None, "apps": {}}
        if not isinstance(raw, dict):
            return doc
        global_cfg = cls._spoof_norm_config(raw.get("global"))
        if global_cfg:
            doc["global"] = global_cfg
        apps = raw.get("apps")
        if isinstance(apps, dict):
            for aid, cfg in apps.items():
                if not isinstance(aid, str) or not APP_ID_RE.match(aid):
                    continue
                clean = cls._spoof_norm_config(cfg)
                if clean:
                    doc["apps"][aid] = clean
        if doc["global"] is not None or doc["apps"]:
            return doc
        # An explicit v2 document can legitimately be empty after a reset.
        # Do not reinterpret it as a legacy top-level config.
        if raw.get("schema_version") == 2 or "global" in raw or "apps" in raw:
            return doc
        # Legacy v1: top-level enabled/ua/os_release/uname + targets[].
        legacy = cls._spoof_norm_config(raw)
        if legacy and legacy.get("enabled"):
            targets = raw.get("targets") if isinstance(raw.get("targets"), list) else []
            ids = []
            for target in targets:
                if isinstance(target, str) and APP_ID_RE.match(target[:120]):
                    ids.append(target[:120])
            if ids:
                for target in ids:
                    doc["apps"][target] = dict(legacy)
            else:
                doc["global"] = legacy
        return doc

    def _spoof_load_doc(self):
        for path in (self.SPOOF_STATE, self.SPOOF_LEGACY_PROFILE):
            try:
                with open(path, "r", encoding="utf-8") as fh:
                    return self._spoof_norm_doc(json.load(fh))
            except (OSError, ValueError):
                continue
        return {"schema_version": 2, "global": None, "apps": {}}

    def _spoof_save_doc(self, doc):
        """Write the persistent store and the legacy /run mirror atomically."""
        doc = self._spoof_norm_doc(doc)
        wrote = False
        last_error = None
        for directory in (self.SPOOF_STATE_DIR, self.SPOOF_RUNTIME_DIR):
            if not directory:
                continue
            try:
                os.makedirs(directory, mode=0o755, exist_ok=True)
                tmp = os.path.join(directory, "profile.json.tmp")
                with open(tmp, "w", encoding="utf-8") as fh:
                    json.dump(doc, fh, indent=2, sort_keys=True)
                    fh.write("\n")
                os.chmod(tmp, 0o644)
                os.replace(tmp, os.path.join(directory, "profile.json"))
                wrote = True
            except OSError as exc:
                last_error = exc
                logger.warning("spoof store write failed for %s: %s", directory, exc)
        if not wrote:
            raise OSError(str(last_error) if last_error else "no writable spoof store")
        return doc

    @staticmethod
    def _spoof_scope_key(scope, app_id=None):
        if scope == "global" or not app_id:
            return "global"
        return re.sub(r"[^A-Za-z0-9_.-]", "_", str(app_id))[:100] or "app"

    @staticmethod
    def _spoof_effective(doc, app_id=None):
        """Per-app config wins; otherwise the global config applies."""
        if isinstance(app_id, str) and app_id:
            cfg = (doc.get("apps") or {}).get(app_id)
            if isinstance(cfg, dict) and cfg.get("enabled"):
                return (cfg, "app")
        cfg = doc.get("global")
        if isinstance(cfg, dict) and cfg.get("enabled"):
            return (cfg, "global")
        return (None, None)

    def _spoof_remove_runtime(self, scope, app_id=None):
        key = self._spoof_scope_key(scope, app_id)
        for name in ("profile." + key + ".json", "os-release." + key):
            path = os.path.join(self.SPOOF_RUNTIME_DIR, name)
            try:
                os.unlink(path)
            except OSError:
                pass

    def _real_identity(self):
        identity = {"os_release": {}, "uname": ""}
        try:
            with open("/etc/os-release", "r", encoding="utf-8") as fh:
                for line in fh.read().splitlines()[:8]:
                    if "=" in line:
                        key, _, value = line.partition("=")
                        identity["os_release"][key] = value.strip().strip('"')
        except OSError as exc:
            identity["os_release"] = {"error": str(exc)}
        try:
            proc = subprocess.run(["/usr/bin/uname", "-a"], capture_output=True,
                                  text=True, timeout=5)
            identity["uname"] = (proc.stdout or proc.stderr or "").strip()
        except (OSError, subprocess.TimeoutExpired) as exc:
            identity["uname"] = str(exc)
        return identity

    def _spoof_state(self, app_id=None):
        doc = self._spoof_load_doc()
        effective, effective_scope = self._spoof_effective(doc, app_id)
        global_cfg = doc.get("global") if isinstance(doc.get("global"), dict) else None
        targets = sorted([aid for aid, cfg in (doc.get("apps") or {}).items()
                          if isinstance(cfg, dict) and cfg.get("enabled")])
        state = {
            "schema_version": 2,
            "enabled": bool((global_cfg and global_cfg.get("enabled")) or targets),
            "global": global_cfg,
            "apps": doc.get("apps") or {},
            "targets": targets,
            # Legacy single-config fields for older clients.
            "ua": (global_cfg or {}).get("ua"),
            "os_release": (global_cfg or {}).get("os_release"),
            "uname": (global_cfg or {}).get("uname"),
            "lib": os.path.exists(self.SPOOF_LIB),
            "state_path": self.SPOOF_STATE,
            "real": self._real_identity(),
        }
        if isinstance(app_id, str) and app_id:
            state["app_id"] = app_id
            state["effective"] = effective
            state["effective_scope"] = effective_scope
        return state

    def _spoof_app_list(self):
        """Return the canonical launchable app list for the selector."""
        info = self._load_app_registry()
        out = []
        for app in info.get("apps") or []:
            if not isinstance(app, dict):
                continue
            aid = app.get("id")
            if not isinstance(aid, str) or not APP_ID_RE.match(aid):
                continue
            out.append({
                "id": aid,
                "name": app.get("name") or aid,
                "type": app.get("type") or "unknown",
                "status": app.get("status") or "",
                "flatpak": bool(app.get("flatpak_id")),
            })
        out.sort(key=lambda item: (item["name"].lower(), item["id"]))
        return {"success": True, "available": bool(info.get("available")),
                "source": info.get("source"), "error": info.get("error"),
                "apps": out}

    def _spoof_launch_env(self, app_id):
        """Prepare a per-launch profile and return LD_PRELOAD environment.

        This is the only place spoof state is materialized at runtime, so a
        status/UI read never writes files.  The profile is scoped so two apps
        with different configs can run concurrently.
        """
        doc = self._spoof_load_doc()
        cfg, scope = self._spoof_effective(doc, app_id)
        if not cfg:
            return {}
        key = self._spoof_scope_key(scope, app_id)
        try:
            os.makedirs(self.SPOOF_RUNTIME_DIR, mode=0o755, exist_ok=True)
            os_release_text = cfg.get("os_release")
            if not os_release_text:
                try:
                    with open("/etc/os-release", "r", encoding="utf-8") as fh:
                        os_release_text = fh.read()
                except OSError:
                    os_release_text = ""
            os_path = os.path.join(self.SPOOF_RUNTIME_DIR, "os-release." + key)
            with open(os_path, "w", encoding="utf-8") as fh:
                fh.write(str(os_release_text).rstrip() + "\n")
            os.chmod(os_path, 0o644)
            runtime_doc = dict(cfg.get("uname") or self.SPOOF_DEFAULT_UNAME)
            runtime_doc["os_release"] = os_path
            profile_path = os.path.join(self.SPOOF_RUNTIME_DIR, "profile." + key + ".json")
            tmp = profile_path + ".tmp"
            with open(tmp, "w", encoding="utf-8") as fh:
                json.dump(runtime_doc, fh, indent=2, sort_keys=True)
                fh.write("\n")
            os.chmod(tmp, 0o644)
            os.replace(tmp, profile_path)
        except OSError as exc:
            logger.warning("spoof runtime prepare failed for %s: %s", app_id, exc)
            return {}
        # Flatpak cannot expose /usr (reserved).  Materialize the injector and
        # profile under the per-boot runtime dir, which the launcher exposes as
        # a read-only filesystem inside the sandbox.
        runtime_lib = os.path.join(self.SPOOF_RUNTIME_DIR, "libnuxel-spoof.so")
        runtime_preload = os.path.join(self.SPOOF_RUNTIME_DIR, "electron-spoof-preload.js")
        try:
            shutil.copy2(self.SPOOF_LIB, runtime_lib)
            shutil.copy2(self.SPOOF_PRELOAD, runtime_preload)
            os.chmod(runtime_lib, 0o644)
            os.chmod(runtime_preload, 0o644)
        except OSError as exc:
            logger.warning("spoof runtime asset copy failed: %s", exc)
        logger.info("spoof injected app=%s scope=%s profile=%s", app_id, scope, profile_path)
        return {"LD_PRELOAD": runtime_lib, "NUXEL_SPOOF_PROFILE": profile_path}

    def _ensure_teams_app_patch(self, app_id):
        """Idempotently install the renderer fixes into the Teams ASAR.

        The Flatpak deployment is root-owned and is not part of the Nuxel
        release payload, so this runs from the bridge (which is root) and is
        re-applied whenever a Flatpak update replaces app.asar.  The archive
        is only rewritten when the embedded module differs.
        """
        if app_id != "com.github.IsmaelMartinez.teams_for_linux":
            return False
        asar = self.TEAMS_ASAR
        source = self.SPOOF_TEAMS_EMULATE
        if not (os.path.isfile(asar) and os.path.isfile(source)):
            return False
        try:
            with open(source, "rb") as fh:
                patched = fh.read()
            import asar_patch
            current = asar_patch.read_file(asar, "app/browser/tools/emulatePlatform.js")
            if current == patched:
                return True
            with self._TEAMS_ASAR_PATCH_LOCK:
                current = asar_patch.read_file(asar, "app/browser/tools/emulatePlatform.js")
                if current != patched:
                    asar_patch.patch(asar, {"app/browser/tools/emulatePlatform.js": patched})
                    logger.info("teams renderer patched: %s", asar)
                self._TEAMS_ASAR_PATCH_CACHE["key"] = (os.path.getsize(asar), os.stat(asar).st_mtime_ns)
            return True
        except Exception as exc:  # noqa: BLE001 - spoofing must never block launch
            logger.warning("teams renderer patch failed: %s", exc)
            return False

    def _write_teams_spoof_config(self, app_id, ua):
        """Enable Teams' own Windows Chromium emulation for a spoofed launch.

        Teams has first-class options for exactly this case:
        platform.chromeUserAgent + platform.emulateWindowsChromium.  Setting
        them in the app config is more reliable than a renderer preload because
        Electron ignores NODE_OPTIONS in packaged apps.
        """
        if app_id != "com.github.IsmaelMartinez.teams_for_linux" or not ua:
            return
        cfg_dir = "/home/nuxel/.var/app/%s/config/teams-for-linux" % app_id
        cfg_path = os.path.join(cfg_dir, "config.json")
        try:
            os.makedirs(cfg_dir, mode=0o755, exist_ok=True)
            doc = {}
            try:
                with open(cfg_path, "r", encoding="utf-8") as fh:
                    loaded = json.load(fh)
                if isinstance(loaded, dict):
                    doc = loaded
            except (OSError, ValueError):
                pass
            platform = doc.get("platform")
            if not isinstance(platform, dict):
                platform = {}
            platform["chromeUserAgent"] = ua
            platform["emulateWindowsChromium"] = True
            doc["platform"] = platform
            # Keep the deprecated flat aliases in sync for older builds.
            doc["chromeUserAgent"] = ua
            doc["emulateWinChromiumPlatform"] = True
            tmp = cfg_path + ".nuxel-spoof.tmp"
            with open(tmp, "w", encoding="utf-8") as fh:
                json.dump(doc, fh, indent=2, sort_keys=True)
                fh.write("\n")
            os.chmod(tmp, 0o644)
            try:
                os.chown(tmp, 1000, 1000)
            except OSError:
                pass
            os.replace(tmp, cfg_path)
            logger.info("teams spoof config written: %s (Windows Chromium emulation)", cfg_path)
        except OSError as exc:
            logger.warning("teams spoof config write failed: %s", exc)

    def _spoof_rpc(self, app_id, verb, params):
        params = params if isinstance(params, dict) else {}
        if app_id not in ("org.nuxel.PenguInterface", "org.nuxel.Settings", "nuxel-settings", "org.nuxel.Home"):
            return {"success": False, "error": "capability_denied", "detail": "spoofing is owner-only"}
        if verb in ("status", "get"):
            target = params.get("app_id") or params.get("target") or None
            return {"success": True, "spoof": self._spoof_state(target)}
        if verb in ("apps", "targets", "list-apps", "list-targets"):
            return self._spoof_app_list()
        if verb == "reset":
            scope = str(params.get("scope") or "").lower()
            target = params.get("app_id") or params.get("target")
            doc = self._spoof_load_doc()
            if scope == "all" or params.get("all") is True:
                doc = {"schema_version": 2, "global": None, "apps": {}}
                self._spoof_save_doc(doc)
                for name in list(os.listdir(self.SPOOF_RUNTIME_DIR)) if os.path.isdir(self.SPOOF_RUNTIME_DIR) else []:
                    if name.startswith(("profile.", "os-release.")):
                        try:
                            os.unlink(os.path.join(self.SPOOF_RUNTIME_DIR, name))
                        except OSError:
                            pass
                return {"success": True, "reset": "all", "spoof": self._spoof_state()}
            if scope in ("", "app", "per-app", "per_app") and isinstance(target, str) and target:
                existed = (doc.get("apps") or {}).pop(target, None) is not None
                self._spoof_save_doc(doc)
                self._spoof_remove_runtime("app", target)
                return {"success": True, "reset": "app", "app_id": target,
                        "existed": existed, "spoof": self._spoof_state(target)}
            if scope == "global":
                existed = doc.get("global") is not None
                doc["global"] = None
                self._spoof_save_doc(doc)
                self._spoof_remove_runtime("global")
                return {"success": True, "reset": "global", "existed": existed,
                        "spoof": self._spoof_state()}
            if scope == "" and not target:
                # Legacy callers (pre-PWNAGE-91000 UI) sent no scope: reset all.
                doc = {"schema_version": 2, "global": None, "apps": {}}
                self._spoof_save_doc(doc)
                return {"success": True, "reset": "all", "legacy": True,
                        "spoof": self._spoof_state()}
            return {"success": False, "error": "reset_scope_required",
                    "detail": "pass scope=app with app_id, scope=global, or scope=all"}
        if verb in ("set", "apply"):
            ua = str(params.get("ua") or "").strip()[:4096]
            os_release_text = params.get("os_release_text")
            if os_release_text is None:
                os_release_text = params.get("os_release")
            os_release_text = str(os_release_text).strip("\n")[:16384] if os_release_text else ""
            uname_fields = params.get("uname")
            config = {
                "enabled": bool(params.get("enabled", True)),
                "ua": ua or None,
                "os_release": os_release_text or None,
                "uname": self._spoof_clean_uname(uname_fields),
                "updated": int(time.time()),
            }
            doc = self._spoof_load_doc()
            scope = str(params.get("scope") or "").lower()
            targets = params.get("targets")
            changed = []
            if scope == "global" or params.get("global") is True:
                doc["global"] = config
                changed = ["global"]
                applied_scope = "global"
            elif scope in ("app", "per-app", "per_app") or isinstance(targets, list):
                if isinstance(targets, list):
                    ids = [str(t)[:120] for t in targets if isinstance(t, str)]
                else:
                    ids = [str(params.get("app_id") or params.get("target") or "")[:120]]
                ids = [aid for aid in ids if APP_ID_RE.match(aid)]
                if not ids:
                    return {"success": False, "error": "app_id_required",
                            "detail": "select an app id or use global scope"}
                for aid in ids:
                    doc["apps"][aid] = dict(config)
                changed = ids
                applied_scope = "app"
            else:
                target = params.get("app_id") or params.get("target")
                if isinstance(target, str) and APP_ID_RE.match(target):
                    doc["apps"][target] = dict(config)
                    changed = [target]
                    applied_scope = "app"
                else:
                    doc["global"] = config
                    changed = ["global"]
                    applied_scope = "global"
            try:
                self._spoof_save_doc(doc)
            except OSError as exc:
                return {"success": False, "error": "write_failed", "detail": str(exc)}
            return {"success": True, "scope": applied_scope, "changed": changed,
                    "spoof": self._spoof_state(changed[0] if applied_scope == "app" else None)}
        return {"success": False, "error": "unknown spoof verb: " + verb}

    def _notification_hub_call(self, method, params):
        """Call the authoritative system-bus notification hub.

        The hub owns persistence and read/archive state.  The bridge only
        validates the request and forwards it; a provider failure is reported
        truthfully and never replaced with a fabricated notification list.
        """
        mapping = {
            "GetNotifications": ("GetNotifications", ()),
            "GetNotificationHistory": ("GetAllNotifications", ()),
            "GetNotificationCounts": ("GetNotificationCounts", ()),
            "MarkNotificationRead": ("MarkRead", ("id",)),
            "MarkNotificationUnread": ("MarkUnread", ("id",)),
            "ArchiveNotification": ("Archive", ("id",)),
            "UnarchiveNotification": ("Unarchive", ("id",)),
        }
        target, arg_names = mapping[method]
        args = []
        if arg_names:
            raw = (params or {}).get(arg_names[0]) if isinstance(params, dict) else None
            try:
                nid = int(raw)
            except (TypeError, ValueError):
                return {"success": False, "error": "invalid notification id",
                        "error_code": "INVALID_ID"}
            if nid <= 0:
                return {"success": False, "error": "invalid notification id",
                        "error_code": "INVALID_ID"}
            args.append(dbus.UInt32(nid))
        try:
            bus = dbus.SystemBus()
            obj = bus.get_object('org.nuxel.Notifications', '/org/nuxel/Notifications')
            iface = dbus.Interface(obj, 'org.nuxel.Notifications')
            result = getattr(iface, target)(*args)
            doc = json.loads(result)
            if method in ("GetNotifications", "GetNotificationHistory") and isinstance(doc, dict):
                doc.setdefault("notifications", [])
            return doc
        except Exception as exc:  # noqa: BLE001
            logger.warning("notifications.%s failed: %s", method, exc)
            if method in ("GetNotifications", "GetNotificationHistory"):
                return {"success": False, "notifications": [],
                        "counts": {"active": 0, "unread": 0, "read": 0,
                                   "archived": 0, "total": 0},
                        "error": str(exc)}
            return {"success": False, "error": str(exc)}

    # ---- PWNAGE-97000: File Handlers / picker settings --------------------
    FILE_HANDLERS_OWNERS = {"nuxel-settings", "org.nuxel.Settings", "org.nuxel.Home"}

    def _file_handlers_authorized(self, app_id, verb):
        if file_handlers is None:
            return {"success": False, "error": "file_handlers_unavailable",
                    "error_code": "PROVIDER_UNAVAILABLE"}
        if verb in ("get", "status", "inventory", "ensure-defaults",
                    "test-picker", "set", "reset", "mime-default", "mime-remove"):
            if app_id not in self.FILE_HANDLERS_OWNERS:
                return {"success": False, "error": "capability_denied",
                        "error_code": "PERMISSION_DENIED",
                        "detail": "File Handlers settings are owner-managed"}
        return None

    @staticmethod
    def _pending_open_path():
        home = file_handlers.session_home() if file_handlers is not None else "/home/nuxel"
        return os.path.join(home, ".local", "state", "nuxel", "file-handlers-pending.json")

    def _write_pending_open(self, app_id, paths, storage_paths=None):
        target = self._pending_open_path()
        os.makedirs(os.path.dirname(target), mode=0o700, exist_ok=True)
        doc = {"schema_version": 1, "app_id": app_id, "paths": list(paths),
               "storage_paths": list(storage_paths or []),
               "created_at": time.time()}
        tmp = target + ".%d.tmp" % os.getpid()
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(doc, fh, indent=2, sort_keys=True)
            fh.write("\n")
            fh.flush()
            os.fsync(fh.fileno())
        os.chmod(tmp, 0o600)
        os.replace(tmp, target)
        if file_handlers is not None:
            file_handlers._chown_session(target)
            file_handlers._chown_session(os.path.dirname(target))
        return target

    def _consume_pending_open(self, app_id):
        target = self._pending_open_path()
        try:
            with open(target, "r", encoding="utf-8") as fh:
                doc = json.load(fh)
        except FileNotFoundError:
            return {"success": True, "pending": False, "paths": []}
        except (OSError, ValueError) as exc:
            return {"success": False, "error": "pending_open_unreadable",
                    "detail": str(exc), "paths": []}
        expected = doc.get("app_id") if isinstance(doc, dict) else None
        if expected != app_id:
            return {"success": True, "pending": False, "paths": [],
                    "belongs_to_other_app": True}
        raw_paths = doc.get("paths") if isinstance(doc, dict) else []
        verified = []
        for raw in raw_paths if isinstance(raw_paths, list) else []:
            try:
                p = file_handlers.canonical_selection(raw, must_exist=True)
                if app_id == "org.nuxel.Photos" and not os.path.isfile(p):
                    continue
                verified.append(p)
            except Exception:
                continue
        raw_storage = doc.get("storage_paths") if isinstance(doc, dict) else []
        storage_verified = []
        for raw in raw_storage if isinstance(raw_storage, list) else []:
            value = str(raw or "")
            if value.startswith("/") and ".." not in value.split("/"):
                storage_verified.append(value)
        try:
            os.unlink(target)
        except OSError:
            pass
        return {"success": True, "pending": bool(verified), "paths": verified,
                "storage_paths": storage_verified, "app_id": app_id}

    def _open_file_handler(self, app_id, paths):
        """Queue a MIME-open request for Gallery/Files and activate the app."""
        if file_handlers is None:
            return {"success": False, "error": "file_handlers_unavailable",
                    "error_code": "PROVIDER_UNAVAILABLE"}
        if app_id not in ("org.nuxel.Photos", "org.nuxel.Files"):
            return {"success": False, "error": "unsupported_file_handler",
                    "error_code": "UNSUPPORTED_APP"}
        if not isinstance(paths, list) or not paths or len(paths) > 64:
            return {"success": False, "error": "invalid_paths",
                    "error_code": "INVALID_PATHS"}
        verified = []
        for raw in paths:
            try:
                p = file_handlers.canonical_selection(raw, must_exist=True)
                if app_id == "org.nuxel.Photos":
                    mime = mimetypes.guess_type(p)[0] or ""
                    if mime not in file_handlers.GALLERY_MIMES and \
                       os.path.splitext(p)[1].lower() not in file_handlers.MEDIA_EXTS:
                        raise file_handlers.FileHandlerError(
                            "Gallery does not declare this file type",
                            "UNSUPPORTED_MIME")
                    if not os.path.isfile(p):
                        raise file_handlers.FileHandlerError(
                            "Gallery opens regular files only", "NOT_A_FILE")
                verified.append(p)
            except file_handlers.FileHandlerError as exc:
                return {"success": False, "error": str(exc), "error_code": exc.code}
        storage_paths = []
        if app_id == "org.nuxel.Photos":
            try:
                app_store = self._app_store()
                files_root = os.path.realpath(str(app_store.files_root))
            except Exception:
                files_root = os.path.realpath(file_handlers.session_home())
            media_root = os.path.realpath(os.environ.get("NUXEL_MEDIA_DIR", "/var/lib/nuxel/media"))
            for path in verified:
                real = os.path.realpath(path)
                if real == files_root or real.startswith(files_root + os.sep):
                    storage_paths.append("/" + os.path.relpath(real, files_root).replace(os.sep, "/"))
                    continue
                if real == media_root or real.startswith(media_root + os.sep):
                    # Camera-store media lives outside the PWA Files root.  It
                    # is a real file, so materialize a stable read-only managed
                    # copy in Gallery rather than returning a fake URI.
                    dest_dir = os.path.join(files_root, "Gallery", "Opened")
                    os.makedirs(dest_dir, mode=0o755, exist_ok=True)
                    base = os.path.basename(real)
                    dest = os.path.join(dest_dir, base)
                    stem, ext = os.path.splitext(base)
                    index = 1
                    while os.path.exists(dest):
                        dest = os.path.join(dest_dir, "%s (%d)%s" % (stem, index, ext))
                        index += 1
                    shutil.copy2(real, dest)
                    os.chmod(dest, 0o644)
                    file_handlers._chown_session(dest)
                    file_handlers._chown_session(dest_dir)
                    storage_paths.append("/" + os.path.relpath(dest, files_root).replace(os.sep, "/"))
                    verified[verified.index(path)] = dest
        pending = self._write_pending_open(app_id, verified, storage_paths)
        launched = False
        try:
            fd = os.open("/run/nuxel-pwa-host.cmd", os.O_WRONLY | os.O_NONBLOCK)
            try:
                os.write(fd, ("launch %s\n" % app_id).encode("ascii"))
                launched = True
            finally:
                os.close(fd)
        except OSError as exc:
            logger.warning("file-handler activation FIFO unavailable: %s", exc)
        return {"success": True, "queued": True, "launched": launched,
                "app_id": app_id, "count": len(verified),
                "pending_path": pending}

    def _file_handlers_rpc(self, app_id, verb, params):
        denied = self._file_handlers_authorized(app_id, verb)
        if denied is not None:
            return denied
        params = params if isinstance(params, dict) else {}
        try:
            if verb == "get":
                return file_handlers.settings_view(file_handlers.load_settings())
            if verb == "status":
                return {"success": True, "portal": file_handlers.portal_status()}
            if verb == "inventory":
                return {"success": True,
                        "apps": file_handlers.app_inventory(),
                        "settings": file_handlers.settings_view(
                            file_handlers.load_settings())}
            if verb == "set":
                document = params.get("settings", params.get("document", params))
                return file_handlers.apply_settings(document)
            if verb == "reset":
                view = file_handlers.reset_settings()
                file_handlers.ensure_default_handlers()
                view["mime_catalog"] = file_handlers._mime_catalog()
                return view
            if verb == "ensure-defaults":
                return {"success": True,
                        "defaults": file_handlers.ensure_default_handlers(),
                        "mime_catalog": file_handlers._mime_catalog()}
            if verb == "mime-default":
                result = file_handlers.set_mime_default(
                    str(params.get("mime", "")), str(params.get("desktop_id", "")))
                return {"success": True, "result": result,
                        "mime_catalog": file_handlers._mime_catalog()}
            if verb == "mime-remove":
                result = file_handlers.remove_mime_default(str(params.get("mime", "")))
                return {"success": True, "result": result,
                        "mime_catalog": file_handlers._mime_catalog()}
            if verb == "consume-open":
                if app_id not in ("org.nuxel.Photos", "org.nuxel.Files"):
                    return {"success": False, "error": "capability_denied",
                            "error_code": "PERMISSION_DENIED"}
                return self._consume_pending_open(app_id)
            if verb == "test-picker":
                sample = file_handlers.harness_test_document()
                options = {
                    "multiple": False,
                    "filters": [["All files", [[0, "*"]]]],
                    "current_folder": os.path.dirname(sample),
                }
                proc = self._user_run(
                    ["/usr/bin/nuxel-file-handlers", "test-picker",
                     "--options", json.dumps(options), "--timeout", "160"],
                    timeout=180)
                result = file_handlers.parse_test_picker_output(
                    proc.stdout or "", proc.stderr or "", proc.returncode)
                result["sample_file"] = sample
                try:
                    with open("/run/nuxel/file-handler-test.json", "w",
                              encoding="utf-8") as fh:
                        json.dump({"at": time.time(), "result": result}, fh,
                                  indent=2, sort_keys=True)
                except OSError:
                    pass
                return result
            return {"success": False, "error": "unknown_file_handlers_verb",
                    "verb": verb, "error_code": "UNKNOWN_VERB"}
        except file_handlers.FileHandlerError as exc:
            return {"success": False, "error": str(exc), "error_code": exc.code}
        except (OSError, ValueError) as exc:
            return {"success": False, "error": "file_handlers_failed",
                    "detail": str(exc), "error_code": "FILE_HANDLERS_FAILED"}

    # ---- Network Manager wrapper: private DNS, VPN, ZeroTier -------------
    NETWORK_MANAGER_OWNERS = {"org.nuxel.NetworkManager", "nuxel-settings",
                              "org.nuxel.Settings", "org.nuxel.Home"}
    NETWORK_MANAGER_VERBS = {"dns", "dns-status", "dns-set", "dns-reset",
                             "vpn-status", "vpn-import", "vpn-up", "vpn-down",
                             "vpn-delete", "zerotier-status", "zerotier-join",
                             "zerotier-leave", "zerotier-enabled",
                             "hotspot-status", "hotspot-start", "hotspot-stop", "address-status",
                             "bluetooth-tether-status", "bluetooth-tether-start", "bluetooth-tether-stop",
                             "mobile-data", "mobile-data-status", "mobile-data-set"}

    def _network_manager_rpc(self, app_id, verb, params):
        if network_manager is None:
            return {'success': False, 'error': 'network_manager_unavailable',
                    'error_code': 'PROVIDER_UNAVAILABLE'}
        if app_id not in self.NETWORK_MANAGER_OWNERS:
            check = self._call_bridge('CheckPermission', app_id, 'network:manage')
            if not (isinstance(check, dict) and check.get('granted')):
                return {'success': False, 'error': 'capability_denied',
                        'error_code': 'PERMISSION_DENIED',
                        'detail': 'network:manage is required'}

        # Mobile data (ordinary LTE internet) is owned by nuxel-radiod: its
        # GetDataSessionState/StartDataSession/StopDataSession methods are the
        # only truthful connect/disconnect surface.  The bridge-side
        # file/interface heuristic stays as the offline/VM fallback, but on the
        # handset the radiod answer wins so the Quick Settings tile reflects the
        # real LTE bearer (off when disconnected, on when carrying traffic).
        if verb in ('mobile-data', 'mobile-data-status'):
            state = self._radio_mobile_data_state()
            if state is not None:
                st = network_manager.mobile_data_status() if network_manager else {}
                st = dict(st) if isinstance(st, dict) else {}
                st['success'] = True
                st['supported'] = True
                st['enabled'] = bool(state.get('enabled'))
                st['connection_state'] = state.get('connection_state')
                st['source'] = state.get('source')
                return st
        if verb == 'mobile-data-set':
            want = params.get('enabled') if isinstance(params, dict) else None
            if isinstance(want, bool):
                res = self._radio_mobile_data_set(want)
                if res is not None and res.get('success'):
                    state = self._radio_mobile_data_state()
                    st = network_manager.mobile_data_status() if network_manager else {}
                    st = dict(st) if isinstance(st, dict) else {}
                    st['success'] = True
                    st['supported'] = True
                    st['enabled'] = bool(state.get('enabled')) if state else want
                    st['changed'] = True
                    st['connection_state'] = state.get('connection_state') if state else None
                    st['source'] = res.get('source')
                    return st
                if res is not None and not res.get('success'):
                    return {'success': False, 'error': 'radio mobile-data did not confirm',
                            'error_code': 'RADIO_MOBILE_DATA_FAILED', 'verb': verb}
        try:
            return network_manager.handle(verb, params)
        except network_manager.NetworkManagerError as exc:
            return {'success': False, 'error': str(exc), 'error_code': exc.code,
                    'verb': verb}
        except Exception as exc:  # noqa: BLE001
            logger.warning('network-manager RPC %s failed: %s', verb, exc)
            return {'success': False, 'error': 'network_manager_failed',
                    'detail': str(exc), 'error_code': 'NETWORK_MANAGER_FAILED',
                    'verb': verb}

    def _handle_rpc(self, app_id, body):
        """Dispatch a generic bridge RPC (namespace/verb/params)."""
        namespace = body.get('namespace', '')
        verb = body.get('verb', '')
        params = body.get('params', {}) or {}
        if namespace == 'lock-controls':
            import lock_controls
            return lock_controls.handle(app_id, verb, params)
        if namespace == 'penguru':
            import penguru_api
            return penguru_api.handle(app_id, self._session_token(), verb, params)
        if namespace == 'permissions':
            return self._permissions_rpc(app_id, verb, params)
        # USB networking + tethering: owner-facing surface only, backed by the
        # dedicated helper; never fakes success.
        if namespace == 'usb-net':
            if app_id not in ('org.nuxel.Settings', 'nuxel-settings', 'org.nuxel.Home', 'org.nuxel.NetworkManager'):
                return {'success': False, 'error': 'capability_denied',
                        'detail': 'USB networking is owner-managed'}
            if usb_tethering is None:
                return {'success': False, 'error': 'usb_tethering unavailable',
                        'error_code': 'PROVIDER_UNAVAILABLE'}
            try:
                if verb in ('status', 'preflight'):
                    if verb == 'preflight':
                        return usb_tethering.preflight(str((params or {}).get('mode')
                                                        or 'usb_network'))
                    return usb_tethering.current_state()
                if verb == 'set-mode':
                    mode = str((params or {}).get('mode', 'off'))
                    function = str((params or {}).get('function', 'ncm'))
                    return usb_tethering.set_mode(mode, function)
                if verb == 'off':
                    return usb_tethering.disable_all(source=app_id)
                if verb == 'enable-for-host':
                    # Explicit owner action: USB network + Internet share in
                    # one step.  Still two distinct states in status, and
                    # Internet stays unverified until the host reports proof.
                    return usb_tethering.enable_for_host(
                        (params or {}).get('upstream') or None)
            except Exception as exc:  # noqa: BLE001
                return {'success': False, 'error': str(exc),
                        'error_code': 'PROVIDER_ERROR'}
            return {'success': False, 'error': 'unknown usb-net verb: %s' % verb,
                    'error_code': 'UNKNOWN_VERB'}
        if namespace == 'usb-tether':
            if app_id not in ('org.nuxel.Settings', 'nuxel-settings', 'org.nuxel.Home',
                              'org.nuxel.NetworkManager'):
                return {'success': False, 'error': 'capability_denied',
                        'detail': 'USB tethering is owner-managed'}
            if usb_tether is None:
                return {'success': False, 'error': 'usb_tether unavailable',
                        'error_code': 'PROVIDER_UNAVAILABLE'}
            try:
                if verb == 'status':
                    return usb_tether.status()
                if verb == 'upstreams':
                    return {'success': True, 'upstreams': usb_tether.upstream_candidates(),
                            'vpn_armed': usb_tether._vpn_armed()}
                if verb == 'start':
                    return usb_tether.start(params.get('upstream') or None, source=app_id)
                if verb == 'stop':
                    return usb_tether.stop(source=app_id)
                if verb == 'verify':
                    return usb_tether.verify()
                if verb == 'host-report':
                    # Typed end-to-end evidence from the attached computer.
                    return usb_tether.host_report(params if isinstance(params, dict) else {})
            except Exception as exc:  # noqa: BLE001
                return {'success': False, 'error': str(exc),
                        'error_code': getattr(exc, 'code', 'PROVIDER_ERROR')}
            return {'success': False, 'error': 'unknown usb-tether verb: %s' % verb,
                    'error_code': 'UNKNOWN_VERB'}
        if namespace == 'file-handlers':
            return self._file_handlers_rpc(app_id, verb, params)
        # On the dual-vif phone the global radio switch also kills hostapd.
        if (namespace == 'network' and verb == 'wifi-enabled'
                and os.path.exists('/sys/class/net/wlan0')
                and os.path.exists('/usr/libexec/nuxel/nuxel-hotspot')):
            return self._network_manager_rpc(app_id, verb, params)
        if namespace == 'network' and verb in self.NETWORK_MANAGER_VERBS:
            return self._network_manager_rpc(app_id, verb, params)
        if namespace == 'downloader':
            return self._downloader_rpc(app_id, verb, params)
        if namespace == 'appearance':
            return self._appearance_rpc(verb, params)
        if namespace == 'sound':
            return self._sound_rpc(app_id, verb, params)
        if namespace == 'clock':
            return self._clock_rpc(app_id, verb, params)
        if namespace == 'services':
            return self._services_rpc(app_id, verb, params)
        if namespace == 'spoof':
            return self._spoof_rpc(app_id, verb, params)
        if namespace == 'apps' and verb == 'orientation-defaults':
            return self._app_orientation_defaults_rpc(params)
        if namespace == 'apps' and verb == 'apply-orientation':
            return self._app_apply_orientation_rpc(params)
        if namespace == 'apps' and verb == 'release-orientation':
            app_id = str(params.get("app_id", ""))
            if not APP_ID_RE.match(app_id):
                return {"success": False, "error": "invalid_app_id"}
            return release_app_orientation(app_id)
        if namespace == 'apps' and verb == 'orientation-scope':
            return {"success": True, **current_app_scope()}
        if namespace == 'apps' and verb == 'set-orientation-default':
            if app_id not in ('org.nuxel.Settings', 'nuxel-settings', 'org.nuxel.Home'):
                return {'success': False, 'error': 'capability_denied',
                        'detail': 'orientation defaults are owner-managed'}
            return self._app_set_orientation_default_rpc(params)
        if namespace == 'microphone':
            if mic_provider is None:
                return {"success": False, "error": "microphone provider unavailable",
                        "error_code": "PROVIDER_UNAVAILABLE"}
            # These controls change the session capture route.  Only the
            # owner-facing Settings surface may write them; Recorder/Chat apps
            # request capture through the privacy/portal path instead.
            if verb in ("volume", "mute", "suppression") and app_id not in (
                    "org.nuxel.Settings", "org.nuxel.Recorder"):
                return {"success": False, "error": "microphone control not permitted for this app",
                        "error_code": "PERMISSION_DENIED"}
            return mic_provider.rpc(app_id, verb, params)
        # Nuxel Vault / Authenticator: the only secret-bearing namespace.  It
        # has its own identity check and never falls back to mock success.
        if namespace == 'keyring':
            denial, _session = self._keyring_identity(app_id)
            if denial is not None:
                return denial
            if _keyring_api is None:
                return {'success': False, 'error': 'provider_unavailable',
                        'state': 'unavailable', 'offline': True,
                        'detail': 'the native keyring module is not installed'}
            return _keyring_api.get_api().handle(app_id, verb, params)
        # PWNAGE-50000: driver-status diagnostics for Settings.  These are
        # read-only allowlisted tools; the bridge never accepts a path or a
        # command from the caller.  JSON status is passed through verbatim so
        # the UI can show the real first failing stage.
        if namespace == 'devmgmt':
            if app_id != 'org.nuxel.DevMgmt':
                return {'success': False, 'error': 'capability_denied'}
            check = self._call_bridge('CheckPermission', app_id, 'system:inspect')
            if not isinstance(check, dict) or not check.get('granted'):
                return {'success': False, 'error': 'capability_denied'}
            if verb == 'graphics' and params == {}:
                return devmgmt_graphics_snapshot()
            if verb == 'hardware' and isinstance(params, dict) and set(params) == {'section'}:
                return devmgmt_hardware_snapshot(params['section'])
            return {'success': False, 'error': 'invalid_parameters'}
        if namespace == 'graphics' and verb in ('status', 'get'):
            return self._graphics_status()
        if namespace == 'graphics' and verb == 'test':
            # Bounded, explicit test only.  Default to the Wayland probe in the
            # same Phoc session; never run this on a passive refresh.  It is a
            # resource-using action, so only the owner surfaces may request it.
            if app_id not in ('nuxel-settings', 'org.nuxel.Home', 'org.nuxel.Nuxtore', 'org.nuxel.NuxTore'):
                return {'success': False, 'error': 'capability_denied',
                        'detail': 'graphics.test is limited to the local owner surfaces'}
            kind = str((params or {}).get('kind', 'wayland'))
            bins = {
                'surfaceless': '/usr/local/bin/nuxel-kbase-egl-probe',
                'wayland': '/usr/local/bin/nuxel-wayland-egl-probe',
            }
            exe = bins.get(kind)
            if not exe:
                return {'success': False, 'error': 'unknown_test_kind', 'kind': kind}
            if not os.path.exists(exe):
                return {'success': False, 'error': 'probe_not_installed', 'kind': kind, 'path': exe}
            env = dict(os.environ)
            env.update({
                'XDG_RUNTIME_DIR': '/run/nuxel-wayland',
                'WAYLAND_DISPLAY': 'wayland-0',
                'MESA_KBASE_NODE': '/dev/mali0',
                'MESA_LOADER_DRIVER_OVERRIDE': 'panfrost',
                'LIBGL_DRIVERS_PATH': '/usr/lib64/dri',
            })
            started = time.time()
            try:
                proc = subprocess.run([exe, '1'], capture_output=True, text=True,
                                      timeout=20, env=env)
                doc = {
                    'kind': kind,
                    'exit_code': proc.returncode,
                    'stdout': (proc.stdout or '')[-12000:],
                    'stderr': (proc.stderr or '')[-12000:],
                    'timestamp': time.time(),
                    'elapsed_s': round(time.time() - started, 2),
                    'success': proc.returncode == 0,
                }
            except (OSError, subprocess.TimeoutExpired) as exc:
                doc = {'kind': kind, 'success': False, 'error': 'probe_timeout_or_failed',
                       'detail': str(exc), 'elapsed_s': round(time.time() - started, 2),
                       'timestamp': time.time()}
            return doc
        if namespace == 'system' and verb == 'diagnostics':
            kind = str((params or {}).get('kind', 'sensors'))
            if kind == 'graphics':
                return self._graphics_diagnostics()
            tools = {
                'modem': '/usr/local/bin/nuxel-modem-diag.sh',
                'camera': '/usr/local/bin/nuxel-camera-diag.sh',
                'sensors': '/usr/local/bin/nuxel-sensors-diag.sh',
                'nfc': '/usr/local/bin/nuxel-nfc-diag.sh',
                'gnss': '/usr/local/bin/nuxel-gnss-diag.sh',
            }
            tool = tools.get(kind)
            if not tool:
                return {'success': False, 'error': 'unknown_diagnostic', 'kind': kind}
            try:
                proc = subprocess.run([tool, 'status', '--json'], capture_output=True,
                                      text=True, timeout=25)
                if proc.returncode != 0:
                    return {'success': False, 'error': 'diagnostic_failed',
                            'kind': kind, 'rc': proc.returncode,
                            'detail': (proc.stderr or proc.stdout or '')[-1200:]}
                doc = json.loads(proc.stdout or '{}')
                if isinstance(doc, dict):
                    doc.setdefault('success', True)
                    doc['kind'] = kind
                return doc
            except (OSError, subprocess.TimeoutExpired, ValueError) as exc:
                return {'success': False, 'error': 'diagnostic_unavailable',
                        'kind': kind, 'detail': str(exc)}
        if namespace == 'system' and verb == 'graphics-probe':
            kind = str((params or {}).get('kind', 'surfaceless'))
            bins = {
                'surfaceless': '/usr/local/bin/nuxel-kbase-egl-probe',
                'wayland': '/usr/local/bin/nuxel-wayland-egl-probe',
            }
            exe = bins.get(kind)
            if not exe:
                return {'success': False, 'error': 'unknown_probe', 'kind': kind}
            if not os.path.exists(exe):
                return {'success': False, 'error': 'probe_not_installed', 'kind': kind, 'path': exe}
            env = dict(os.environ)
            env.update({
                'XDG_RUNTIME_DIR': '/run/nuxel-wayland',
                'WAYLAND_DISPLAY': 'wayland-0',
                'MESA_KBASE_NODE': '/dev/mali0',
                'MESA_LOADER_DRIVER_OVERRIDE': 'panfrost',
                'LIBGL_DRIVERS_PATH': '/usr/lib64/dri',
            })
            try:
                proc = subprocess.run([exe, '1'], capture_output=True, text=True,
                                      timeout=20, env=env)
                doc = {
                    'kind': kind,
                    'exit_code': proc.returncode,
                    'stdout': (proc.stdout or '')[-12000:],
                    'stderr': (proc.stderr or '')[-12000:],
                    'timestamp': time.time(),
                    'success': proc.returncode == 0,
                }
            except (OSError, subprocess.TimeoutExpired) as exc:
                doc = {'kind': kind, 'success': False, 'error': 'probe_timeout_or_failed',
                       'detail': str(exc), 'timestamp': time.time()}
            try:
                path = '/run/nuxel-graphics-probes.json'
                merged = {}
                try:
                    with open(path, 'r', encoding='utf-8') as fh:
                        merged = json.load(fh) or {}
                except (OSError, ValueError):
                    merged = {}
                merged[kind] = doc
                tmp = path + '.tmp'
                with open(tmp, 'w', encoding='utf-8') as fh:
                    json.dump(merged, fh, indent=2)
                os.replace(tmp, path)
            except OSError:
                pass
            return doc
        if namespace == 'system' and verb == 'sensor-read':
            # Bounded raw sensor read.  Values are only what the kernel exposes.
            cls = str((params or {}).get('class', 'accelerometer'))
            if cls not in ('accelerometer', 'gyroscope', 'magnetometer', 'proximity',
                           'ambient_light', 'barometer', 'heart_rate', 'grip', 'hall'):
                return {'success': False, 'error': 'invalid_sensor_class'}
            try:
                proc = subprocess.run(['/usr/local/bin/nuxel-sensors-diag.sh', 'read', cls],
                                      capture_output=True, text=True, timeout=15)
                return {'success': proc.returncode == 0, 'class': cls,
                        'output': (proc.stdout or '') + (proc.stderr or ''),
                        'raw_only': True}
            except (OSError, subprocess.TimeoutExpired) as exc:
                return {'success': False, 'error': 'sensor_read_unavailable',
                        'class': cls, 'detail': str(exc)}
        # PWA persistence is served in-process from the root-owned store.  The
        # sandboxed D-Bus bridge has no storage/caldav/contacts implementation,
        # and routing these verbs to it made every calendar/notes/files save
        # fail with a dbus-error.  Handle them here with the same honest error
        # shape instead.
        if namespace in ('storage', 'caldav', 'contacts', 'haptics', 'mail', 'notes'):
            return self._handle_app_store_rpc(namespace, verb, params)
        # Lockhead indicators are computed in-process from kernel state; they
        # are deliberately NOT routed to D-Bus (the D-Bus bridge has no such
        # method and a dbus-error fallback would make the UI dim real states).
        if namespace == 'system' and verb == 'indicators':
            if system_indicators is not None:
                try:
                    doc = system_indicators.get_indicators()
                    if remote_desktop is not None:
                        doc = dict(doc)
                        doc['remote_desktop'] = remote_desktop.privacy_summary()
                    return doc
                except Exception as exc:  # noqa: BLE001
                    return {'success': False, 'error': str(exc)}
            return {'success': False, 'error': 'system_indicators unavailable'}
        if namespace == 'edge-lighting':
            # Settings/preview/status.  The privileged 'event' verb is accepted
            # ONLY from the in-process system-bus watch, never from a PWA: a
            # renderer must not be able to fabricate a "real notification".
            if edge_lighting_provider is None:
                return {'success': False, 'error': 'edge lighting provider unavailable'}
            if verb == 'event':
                return {'success': False, 'error': 'capability_denied',
                        'detail': 'notification events are ingested from org.nuxel.Notifications only'}
            try:
                return edge_lighting_provider.handle(verb, params)
            except Exception as exc:  # noqa: BLE001
                logger.warning('edge-lighting RPC %s failed: %s', verb, exc)
                return {'success': False, 'error': str(exc)}
        if namespace == 'flashlight':
            if flashlight_provider is None:
                return {'success': False, 'state': 'UNKNOWN',
                        'error': 'flashlight provider unavailable'}
            try:
                return flashlight_provider.handle(verb, params)
            except Exception as exc:  # noqa: BLE001
                logger.warning('flashlight RPC %s failed: %s', verb, exc)
                return {'success': False, 'state': 'ERROR', 'error': str(exc)}
        if namespace == 'system' and verb == 'tri-link':
            try:
                import console_control
                return console_control.control(params.get('action', 'status'), params.get('transport', 'wifi'), app_id)
            except Exception as exc:
                return {'success': False, 'error': str(exc)}
        if namespace == 'system' and verb == 'remote-desktop':
            if remote_desktop is None:
                return {'success': False, 'error': 'remote_desktop unavailable',
                        'error_code': 'PROVIDER_UNAVAILABLE'}
            action = params.get('action') if isinstance(params, dict) else None
            if not action:
                return {'success': False, 'error': 'action is required',
                        'error_code': 'INVALID_ACTION'}
            try:
                return remote_desktop.handle(action, params, app_id)
            except Exception as exc:  # noqa: BLE001
                logger.error('remote-desktop RPC %s failed: %s', action, exc)
                return {'success': False, 'error': str(exc),
                        'error_code': 'PROVIDER_ERROR'}
        if namespace == 'doom':
            if doom_assets is None:
                return {'success': False, 'error': 'doom_assets_unavailable'}
            if verb in ('wads', 'catalogue', 'list'):
                return doom_assets.public_catalogue()
            if verb == 'map-toggle':
                # The automap key is sent by the compositor as a REAL key event
                # (wtype uses zwp_virtual_keyboard_manager_v1).  default.cfg
                # binds key_map_toggle to KEY_M (77); do not use browser Tab,
                # which WebKit reserves for focus traversal.  The argv is fixed;
                # no client-supplied text or key is accepted.
                if app_id != 'org.nuxel.Doom':
                    return {'success': False, 'error': 'capability_denied',
                            'detail': 'only Nuxel Doom may request the automap key'}
                env = dict(os.environ)
                env.update({'XDG_RUNTIME_DIR': '/run/nuxel-wayland',
                            'WAYLAND_DISPLAY': 'wayland-0'})
                try:
                    proc = subprocess.run(['/usr/bin/wtype', '-k', 'm'],
                                          capture_output=True, timeout=5, env=env,
                                          stdin=subprocess.DEVNULL)
                except (OSError, subprocess.SubprocessError) as exc:
                    return {'success': False, 'error': 'map_key_failed', 'detail': str(exc)}
                return {'success': proc.returncode == 0, 'method': 'wtype-m',
                        'rc': proc.returncode,
                        'detail': (proc.stderr or b'').decode('utf-8', 'replace')[-300:]}
            if verb == 'import':
                # Only the Doom app and the two local owner surfaces may add a
                # WAD.  The user must explicitly confirm the file's licence.
                if app_id not in ('org.nuxel.Doom', 'org.nuxel.Nuxtore',
                                  'org.nuxel.NuxTore', 'org.nuxel.Home'):
                    return {'success': False, 'error': 'capability_denied',
                            'detail': 'only Nuxel Doom, NuxTore or Home may import a WAD'}
                name = params.get('name', '') if isinstance(params, dict) else ''
                ack = bool(params.get('license_ack')) if isinstance(params, dict) else False
                b64 = params.get('data_base64', '') if isinstance(params, dict) else ''
                if not isinstance(b64, str) or not b64:
                    return {'success': False, 'error': 'missing_file_data'}
                try:
                    data = base64.b64decode(b64, validate=True)
                except (binascii.Error, ValueError):
                    return {'success': False, 'error': 'invalid_base64'}
                return doom_assets.import_bytes(data, str(name), ack)
            return {'success': False, 'error': 'unknown_doom_verb', 'verb': verb}

        if namespace == 'apps' and verb in ('registry', 'get-registry'):
            return self._load_app_registry()
        if namespace == 'flatpak':
            if flatpak_provider is None:
                return {'success': False, 'error': 'flatpak provider unavailable',
                        'error_code': 'PROVIDER_UNAVAILABLE'}
            if verb in FLATPAK_MUTATIONS and app_id not in FLATPAK_MANAGERS:
                return {'success': False, 'error': 'capability_denied',
                        'detail': 'only Software, NuxTore or Home may change Flatpak installations'}
            try:
                return _flatpak_result(verb, params if isinstance(params, dict) else {})
            except Exception as exc:  # noqa: BLE001
                logger.warning('flatpak RPC %s failed: %s', verb, exc)
                return {'success': False, 'error': str(exc),
                        'error_code': 'PROVIDER_ERROR'}

        # Privileged hardware control.  These verbs are handled in this root
        # process (never forwarded to the sandboxed D-Bus bridge) because they
        # read /dev/snd or write /sys/class/rfkill.
        if namespace in ('dnd', 'nfc', 'fingerprint', 'biometrics',
                         'security', 'led-notification', 'apps', 'software', 'privacy', 'firewall'):
            mod = {'dnd': dnd_provider, 'nfc': nfc_provider,
                   'fingerprint': fingerprint_provider, 'biometrics': fingerprint_provider,
                   'security': security_provider,
                   'led-notification': led_notification_provider,
                   'apps': app_manager, 'software': software_provider,
                   'privacy': privacy_provider, 'firewall': firewall_provider}.get(namespace)
            if mod is None:
                return {'success': False, 'error': namespace + ' provider unavailable',
                        'error_code': 'PROVIDER_UNAVAILABLE'}
            # Mutating lifecycle/lock verbs are restricted to the two local
            # owner surfaces.  Read-only status stays available to all local apps.
            # "org.nuxel.Settings" is the app-registry id; "nuxel-settings" is
            # the catalog/launcher alias.  Both are the owner Settings surface
            # and must be able to turn the NFC radio on/off.
            _owner_ok = app_id in ("org.nuxel.Nuxtore", "org.nuxel.NuxTore",
                                   "org.nuxel.Home", "nuxel-settings",
                                   "org.nuxel.Settings")
            # PWNAGE-103000: Edge FX is allowed to uninstall/reinstall ITSELF
            # through the canonical registry.  It writes only its own identity
            # and can never touch another app's entry.
            _self_registry = (namespace == "apps" and app_id == "nuxel-edge-fx" and
                              verb in ("register", "unregister", "install", "remove") and
                              str(params.get("app_id") or "") in ("nuxel-edge-fx", "org.nuxel.EdgeFX"))
            if _self_registry:
                if verb in ("unregister", "remove") and str(params.get("app_id")) not in ("nuxel-edge-fx", "org.nuxel.EdgeFX"):
                    return {"success": False, "error": "capability_denied"}
                _owner_ok = True
            # Biometric RPC has its own narrow allowlist, independent of app-store privileges.
            if namespace == "security" and verb == "unlock-biometric":
                return {"success": False, "error": "internal_biometric_operation"}
            if namespace in ("fingerprint", "biometrics"):
                if verb not in ("status", "get"):
                    allowed = (app_id == "org.nuxel.Home" and verb in ("authenticate", "cancel")) or (
                        app_id in ("org.nuxel.Settings", "nuxel-settings") and verb in (
                            "vault-status", "enroll", "delete", "remove", "test", "verify", "cancel",
                            "authorize-enrollment", "start-enrollment", "enrollment-start",
                            "enrollment-status", "enrollment-progress", "recognition-status", "test", "verify"))
                    if verb in ("authorize-enrollment", "start-enrollment", "enrollment-start",
                                "enrollment-status", "enrollment-progress", "recognition-status", "test", "verify"):
                        if not allowed or not self._fingerprint_enroll_granted(app_id):
                            logger.warning("fingerprint enrollment denied app=%s reason=capability_or_identity", app_id)
                            return {"success": False, "error": "capability_denied",
                                    "detail": "authenticated Settings with fingerprint_enroll is required"}
                    elif not allowed:
                        return {"success": False, "error": "capability_denied"}
            if namespace == "security" and verb in ("set-biometric-unlock", "biometric-set") and app_id not in ("org.nuxel.Settings", "nuxel-settings"):
                return {"success": False, "error": "capability_denied"}
            if not _owner_ok and ((namespace == "apps" and verb in ("register", "unregister", "install", "remove")) or
                                  (namespace == "security" and verb in (
                                      "set-mode", "set-credential", "set-pin", "set-pattern", "lock",
                                      "apply-preset", "preset",
                                      "set-attempt-policy", "set-biometric-unlock", "biometric-set",
                                      "unlock-biometric")) or
                                  (namespace in ("fingerprint", "biometrics") and verb in (
                                      "enroll", "delete", "remove", "test", "verify", "cancel",
                                      "authorize-enrollment", "start-enrollment", "enrollment-start",
                                      "enrollment-status", "enrollment-progress", "recognition-status", "test", "verify")) or
                                  (namespace == "nfc" and verb in ("set-enabled", "toggle"))):
                return {"success": False, "error": "capability_denied",
                        "detail": "this app may not mutate the app registry, device lock or NFC reader"}
            # NFC tag access is a per-app GRANT, not an owner-only capability:
            # nuxel-nfcd re-checks the same record before it touches the
            # controller, so the answer here and there is one policy.
            if namespace == "nfc" and verb in ("test-tag", "scan", "read-tag", "read", "clear", "write", "write-tag", "cancel"):
                if not self._nfc_granted_for(app_id, verb):
                    return {"success": False, "error": "capability_denied",
                            "error_code": "NFC_NOT_GRANTED",
                            "capability": "nfc", "app_id": app_id,
                            "detail": "grant NFC to this app in Settings → Permissions"}
            try:
                if namespace in ('fingerprint', 'biometrics') and params.get('unlock') is True:
                    # Production fingerprint unlock is still disabled; never
                    # translate a provider result into an authenticated unlock.
                    result = {"success": False, "authenticated": False,
                              "error": "secure_provider_unavailable",
                              "blocker": "fingerprint unlock remains disabled pending security acceptance"}
                elif namespace == 'firewall':
                    result = mod.handle(verb, params, caller_app_id=app_id)
                elif namespace == 'nfc':
                    # Pass the authenticated caller so the daemon authorizes
                    # tag access against that app's grant.
                    result = mod.handle(verb, params, app_id=app_id)
                else:
                    result = mod.handle(verb, params)
            except Exception as exc:  # noqa: BLE001
                logger.warning('%s RPC %s failed: %s', namespace, verb, exc)
                return {'success': False, 'error': str(exc), 'error_code': 'PROVIDER_ERROR'}
            # Screen lock is the session lifecycle trigger for the keyring.  The
            # lock must never be blocked by a keyring failure: log the status
            # only, and leave the authoritative device lock result intact.
            if namespace == 'security' and verb == 'lock' and \
                    isinstance(result, dict) and result.get('success'):
                try:
                    if _keyring_api is not None and app_id in ('org.nuxel.Home',):
                        kres = _keyring_api.get_api().handle(app_id, 'lock', {})
                        result = dict(result)
                        result['keyring_locked'] = bool(kres.get('success'))
                except Exception:  # noqa: BLE001
                    logger.info('keyring lock on screen lock failed')
            return result
        if namespace == 'audio':
            if hw_providers is None:
                return {'success': False, 'error': 'audio provider unavailable'}
            if getattr(self, '_audio_provider', None) is None:
                self._audio_provider = hw_providers.AudioProvider()
            # PWNAGE-102000: output routing is owned by nuxel-soundd.  Keep the
            # legacy inventory fields for older clients, but overlay the
            # authoritative routing decision, volume and mute.
            if verb in ('status', 'sinks', 'outputs'):
                policy = self._sound_request({'cmd': 'outputs'})
                if policy.get('success'):
                    st = self._audio_provider.get_status()
                    cur = policy.get('current') or {}
                    st.update({
                        'backend': policy.get('backend'),
                        'sound_server': policy.get('sound_server'),
                        'outputs': policy.get('endpoints') or [],
                        'selected_output': cur or None,
                        'volume_percent': policy.get('volume_percent'),
                        'volume_supported': policy.get('volume_supported'),
                        'mute_supported': policy.get('mute_supported'),
                        'muted': policy.get('muted'),
                        'hdmi_audio': policy.get('hdmi') or {},
                        'output_policy': policy,
                        'timestamp': time.time(),
                        'detail': 'output policy: %s' % ((policy.get('last_decision') or {}).get('reason') or 'ready'),
                    })
                    if verb == 'sinks':
                        return {'success': True,
                                'backend': st.get('backend'),
                                'sound_server': st.get('sound_server'),
                                'outputs': st.get('outputs', []),
                                'selected_output': st.get('selected_output'),
                                'capture_sources': st.get('capture_sources', []),
                                'output_policy': policy}
                    return st
                if verb in ('sinks', 'outputs'):
                    return policy
            if verb in ('set-volume', 'setVolume'):
                pct = params.get('volume', params.get('percent')) if isinstance(params, dict) else None
                routed = self._sound_request({'cmd': 'set-volume', 'percent': pct})
                if routed.get('success') or routed.get('error') != 'sound-manager-unavailable':
                    return routed
                return self._audio_provider.set_volume(pct)
            if verb == 'set-muted':
                muted = bool(params.get('muted', False)) if isinstance(params, dict) else False
                routed = self._sound_request({'cmd': 'set-muted', 'muted': muted})
                if routed.get('success') or routed.get('error') != 'sound-manager-unavailable':
                    return routed
                return self._audio_provider.set_muted(muted)
            if verb == 'capture-route':
                return self._audio_provider.capture_route()
            if verb in ('set-output', 'select-output'):
                target = params.get('output') if isinstance(params, dict) else None
                if target is None and isinstance(params, dict):
                    target = params.get('target')
                if target is None and isinstance(params, dict):
                    target = params.get('id') or params.get('stable_id')
                if verb == 'select-output' and isinstance(params, dict):
                    target = params.get('id') or params.get('stable_id') or target
                if isinstance(target, str):
                    low = target.strip().lower()
                    if low in ('speaker', 'phone', 'internal'):
                        target = 'alsa:beyond-madera:rdma1'
                    elif low in ('hdmi', 'displayport', 'dp', 'external'):
                        target = 'alsa:beyond-madera:dp-audio'
                if verb == 'select-output':
                    return self._sound_request({'cmd': 'select-output', 'id': target})
                return self._sound_request({'cmd': 'select-output', 'id': target})
            if verb == 'set-routing':
                return self._sound_request({
                    'cmd': 'set-routing', 'mode': params.get('mode') if isinstance(params, dict) else None,
                    'preferred_id': params.get('preferred_id') if isinstance(params, dict) else None})
            if verb in ('test-audio', 'play-sound'):
                # PWNAGE-81000: the central sound manager keeps one initialized
                # PipeWire stream and pre-decoded PCM.  The old path ran a route
                # check + CS35L41 warmup + pw-play for every slider movement
                # (2-3 s).  Route these verbs to soundd and return immediately;
                # the owner-facing test still reports audibility as unverified.
                p = params if isinstance(params, dict) else {}
                action = str(p.get('action') or ('volume' if verb == 'play-sound' else 'other'))
                if action not in ('volume', 'alarm', 'timer', 'message', 'notification', 'other'):
                    action = 'other'
                req = {'cmd': 'play', 'action': action, 'loop': bool(p.get('loop')),
                       'token': p.get('token')}
                if p.get('asset'):
                    req['path'] = p.get('asset')
                snd = self._sound_request(req)
                if snd.get('success'):
                    snd['played'] = True
                    snd['audible'] = 'unverified'
                    snd['detail'] = 'queued on the pre-initialized sound stream'
                    return snd
                # Honest fallback only when the manager is absent; the direct
                # path is slow, so it is never used when soundd is healthy.
                return self._audio_provider.test_audio(
                    asset=p.get('asset', '/usr/share/nuxel/assets/nuxel-sounds/nuxel-pow.mp3'),
                    gain_percent=p.get('gain_percent', 100))
        if namespace == 'display' and verb == 'status':
            if hw_providers is None:
                return {'success': False, 'error': 'display provider unavailable'}
            return hw_providers.DisplayProvider().get_status()
        if namespace == 'display' and verb in ('set-mode', 'set-rotation', 'notify-test', 'outputs'):
            # Mode changes are a device-management operation.  Only the
            # first-party display surfaces (Home notification actions and
            # Settings) may ask the authoritative display daemon to start or
            # stop a real external output.
            if app_id not in ('org.nuxel.Home', 'org.nuxel.Settings', 'nuxel-settings'):
                return {'success': False, 'error': 'capability_denied',
                        'error_code': 'CAPABILITY_DENIED',
                        'detail': 'only Nuxel Home/Settings may change display mode'}
            tool = '/usr/libexec/nuxel/nuxel-display-ctl'
            if not os.path.exists(tool):
                return {'success': False, 'error': 'DISPLAYD_UNAVAILABLE',
                        'detail': 'nuxel-display-ctl is not installed'}
            p = params if isinstance(params, dict) else {}
            if verb == 'set-mode':
                mode = str(p.get('mode') or '').strip().lower()
                if mode not in ('mirror', 'mirror-portrait', 'mirror-landscape',
                                'landscape', 'fullscreen', 'full', 'desktop', 'off'):
                    return {'success': False, 'error': 'INVALID_MODE',
                            'detail': 'mode must be mirror-portrait, mirror-landscape, '
                                      'fullscreen, desktop or off'}
                argv = [tool, 'set-mode', mode]
            elif verb == 'set-rotation':
                try:
                    degrees = int(p.get('rotation', p.get('degrees')))
                except (TypeError, ValueError):
                    return {'success': False, 'error': 'INVALID_ROTATION',
                            'detail': 'rotation must be 0, 90, 180 or 270'}
                argv = [tool, 'set-rotation', str(degrees)]
            elif verb == 'notify-test':
                argv = [tool, 'notify-test']
                name = p.get('display_name')
                if isinstance(name, str) and name.strip():
                    argv += ['--display-name', name.strip()[:120]]
            else:
                argv = [tool, 'outputs']
            try:
                proc = subprocess.run(argv, capture_output=True, text=True, timeout=20.0)
            except (OSError, subprocess.SubprocessError) as exc:
                return {'success': False, 'error': 'DISPLAYD_UNAVAILABLE',
                        'detail': str(exc)}
            try:
                doc = json.loads(proc.stdout or '{}')
            except ValueError:
                doc = {'success': False, 'error': 'DISPLAYD_PROTOCOL_ERROR',
                       'detail': (proc.stdout or proc.stderr or '')[:500]}
            if not isinstance(doc, dict):
                doc = {'success': False, 'error': 'DISPLAYD_PROTOCOL_ERROR'}
            doc.setdefault('returncode', proc.returncode)
            return doc
        if namespace == 'display' and verb in ('state', 'panel-state'):
            if hw_providers is None:
                return {'success': False, 'error': 'display provider unavailable'}
            return hw_providers.DisplayProvider().panel_state()
        if namespace == 'location' and verb in ('gnss-probe', 'gnss-power'):
            if hw_providers is None:
                return {'success': False, 'error': 'gnss provider unavailable'}
            # Direct rail control is a hardware-management operation.  A
            # read-only location grant must never be able to toggle GPIO145.
            capability = ('location:manage' if verb == 'gnss-power'
                          else 'location:read')
            perm = self._call_bridge('CheckPermission', app_id, capability)
            if not (perm and perm.get('granted')):
                return {'success': False,
                        'error': 'Capability not granted: ' + capability,
                        'error_code': 'CAPABILITY_DENIED'}
            gnss = hw_providers.GnssProvider()
            if verb == 'gnss-power':
                enabled = bool(params.get('enabled', True))
                result = gnss.power_rail(enabled=enabled,
                                         timeout=params.get('timeout', 5.0))
                if isinstance(result, dict) and result.get('success') is True:
                    try:
                        import interface_state
                        interface_state.set_desired(
                            'gps', enabled, source='api.location.gnss-power')
                        result['persisted'] = True
                    except Exception as exc:  # noqa: BLE001
                        result['persisted'] = False
                        result['persist_error'] = str(exc)
                return result
            # There is no NMEA stream on this hardware.  Probe the real
            # BBD/LHD path and report the first missing dependency; only an
            # explicit location:manage caller may apply rail power here.
            return gnss.probe(seconds=params.get('duration', 3),
                              timeout=params.get('timeout', 8.0),
                              power=bool(params.get('power', False)))
        if namespace == 'bluetooth' and verb == 'power':
            if hw_providers is None:
                return {'success': False, 'error': 'bluetooth power provider unavailable'}
            # Same capability gate as the D-Bus BluetoothSetPowered method: the
            # privileged actuator must not be weaker than the sandboxed path.
            perm = self._call_bridge('CheckPermission', app_id, 'bluetooth:manage')
            if not (perm and perm.get('granted')):
                return {'success': False, 'error': 'Capability not granted: bluetooth:manage',
                        'error_code': 'CAPABILITY_DENIED'}
            enabled = bool((params or {}).get('enabled', False))
            act = hw_providers.bluetooth_set_power(enabled)
            # Re-read the AUTHORITATIVE controller state from the D-Bus bridge,
            # so Quick Settings and Settings can never disagree about the result.
            try:
                st = self._call_bridge('BluetoothGetStatus', app_id)
            except Exception as exc:  # noqa: BLE001
                st = {'success': False, 'error': str(exc)}
            st = dict(st) if isinstance(st, dict) else {}
            st.update(act)
            st['success'] = bool(act.get('success'))
            return st
        if namespace == 'bluetooth' and verb in ('send-targets', 'send-files'):
            if bluetooth_obex is None:
                return {'success': False, 'error': 'Bluetooth OBEX provider unavailable',
                        'error_code': 'OBEX_UNAVAILABLE'}
            if verb == 'send-targets':
                return bluetooth_obex.list_targets()
            perm = self._call_bridge('CheckPermission', app_id, 'bluetooth:connect')
            if isinstance(perm, dict) and perm.get('granted') is False:
                return {'success': False, 'error': 'Capability not granted: bluetooth:connect',
                        'error_code': 'CAPABILITY_DENIED'}
            try:
                root = self._app_store().files_root
            except Exception as exc:  # noqa: BLE001
                return {'success': False, 'error': 'Files store unavailable: %s' % exc}
            return bluetooth_obex.send_files(root, params.get('paths') or [],
                                             params.get('address', ''),
                                             timeout=params.get('timeout_s', 180))
        if namespace == 'bluetooth' and verb in (
                'list-devices', 'scan', 'pair', 'connect', 'disconnect',
                'trust', 'remove', 'info'):
            if hw_providers is None:
                return {'success': False, 'error': 'bluetooth provider unavailable'}
            cap = 'bluetooth:connect' if verb in (
                'pair', 'connect', 'disconnect', 'trust', 'remove') else 'bluetooth:scan'
            perm = self._call_bridge('CheckPermission', app_id, cap)
            if not (perm and perm.get('granted')):
                return {'success': False, 'error': 'Capability not granted: ' + cap,
                        'error_code': 'CAPABILITY_DENIED'}
            if getattr(self, '_bluetooth_provider', None) is None:
                self._bluetooth_provider = hw_providers.BluetoothManagerProvider()
            bp = self._bluetooth_provider
            if verb == 'list-devices':
                return bp.list_devices(paired_only=bool(params.get('paired_only', False)))
            if verb == 'scan':
                return bp.scan(params.get('duration', 8))
            if verb == 'pair':
                return bp.pair(params.get('mac', ''), timeout=params.get('timeout', 30.0))
            if verb == 'connect':
                return bp.connect(params.get('mac', ''), timeout=params.get('timeout', 30.0))
            if verb == 'disconnect':
                return bp.disconnect(params.get('mac', ''), timeout=params.get('timeout', 20.0))
            if verb == 'trust':
                return bp.trust(params.get('mac', ''), trusted=params.get('trusted', True),
                                timeout=params.get('timeout', 20.0))
            if verb == 'remove':
                return bp.remove(params.get('mac', ''), timeout=params.get('timeout', 20.0))
            if verb == 'info':
                return bp._info(params.get('mac', ''))
        method = self.RPC_METHODS.get((namespace, verb))
        if method is None:
            logger.warning("Unknown RPC %s.%s", namespace, verb)
            return {"success": False, "error": "Unknown RPC: %s.%s" % (namespace, verb), "code": 400}
        # The notification hub is a separate system-bus service.  It is the
        # single authoritative store; never create a second one in the bridge.
        if method in ("GetNotifications", "MarkNotificationRead",
                      "MarkNotificationUnread", "ArchiveNotification",
                      "UnarchiveNotification", "GetNotificationCounts",
                      "GetNotificationHistory"):
            return self._notification_hub_call(method, params)
        build = self.RPC_ARG_BUILDERS.get(method)
        if build is not None:
            try:
                args = build(app_id, params) if isinstance(params, dict) else [app_id]
            except Exception:
                args = [app_id]
        else:
            # Methods without an explicit builder keep the legacy shape.
            args = [app_id, params]
        result = self._call_bridge(method, *args)
        # `permissions.list` is consumed by bridge.js as a list of capability
        # ids, while GetAppCapabilities returns {capability: bool}.  Normalise
        # the shape here rather than making every PWA do it.
        if method == "GetAppCapabilities" and isinstance(result, dict):
            caps = result.get("capabilities")
            if isinstance(caps, dict):
                result = dict(result)
                result["capabilities"] = [k for k, v in caps.items() if v]
        return result


    def _app_store(self):
        if pwa_store is None:
            raise RuntimeError('pwa_store unavailable')
        if getattr(self, '_pwa_store', None) is None:
            self._pwa_store = pwa_store.PwaStore()
        return self._pwa_store

    def _mail_client(self):
        if mail_client is None:
            raise RuntimeError('mail_client unavailable')
        if getattr(self, '_mail_client_obj', None) is None:
            self._mail_client_obj = mail_client.MailClient()
        return self._mail_client_obj

    def _handle_mail_rpc(self, verb, params):
        """Mail transport runs in the bridge; credentials are per-call only."""
        if not isinstance(params, dict):
            params = {}
        try:
            client = self._mail_client()
            if verb == 'accounts-list':
                return client.accounts_list()
            if verb == 'account-save':
                return client.account_save(params.get('account') or {})
            if verb == 'account-delete':
                return client.account_delete(params.get('id', ''))
            if verb == 'discover':
                return client.discover(params.get('email', ''))
            if verb == 'test-connection':
                return client.test_connection(params.get('account', ''), params.get('password', ''))
            if verb == 'test-config':
                return client.test_config(params.get('config') or {}, params.get('password', ''))
            if verb == 'imap-list':
                return client.imap_list(params.get('account', ''), params.get('password', ''),
                                        params.get('folder', 'INBOX'))
            if verb == 'pop3-list':
                return client.pop3_list(params.get('account', ''), params.get('password', ''),
                                        params.get('folder', 'INBOX'))
            if verb == 'smtp-send':
                return client.smtp_send(params.get('account', ''), params.get('password', ''),
                                        params.get('to', []), params.get('subject', ''),
                                        params.get('body', ''))
            return {'success': False, 'error': 'Unknown RPC: mail.%s' % verb,
                    'error_code': 'UNKNOWN_VERB', 'code': 400}
        except mail_client.MailError as exc:
            return {'success': False, 'error': str(exc), 'error_code': 'MAIL_ERROR'}
        except Exception as exc:  # noqa: BLE001
            logger.warning('mail RPC %s failed: %s', verb, exc)
            return {'success': False, 'error': 'mail transport unavailable: %s' % exc,
                    'error_code': 'MAIL_UNAVAILABLE'}

    def _handle_app_store_rpc(self, namespace, verb, params):
        """In-process dispatch for durable PWA data + haptics requests."""
        if not isinstance(params, dict):
            params = {}
        try:
            store = self._app_store()
            if namespace == 'storage':
                if verb == 'read':
                    return store.storage_read(params.get('key', ''))
                if verb == 'write':
                    return store.storage_write(params.get('key', ''), params.get('data'))
                if verb == 'list-dir':
                    return store.storage_list_dir(params.get('path', '/'))
                if verb == 'home':
                    return store.home_info()
                if verb == 'media-list':
                    return store.storage_media_list()
                if verb == 'thumbnail':
                    return store.storage_thumbnail(params.get('path', ''))
                if verb == 'mkdir':
                    return store.storage_mkdir(params.get('path', ''))
                if verb == 'rename':
                    return store.storage_rename(params.get('src', ''), params.get('dst', ''))
                if verb == 'delete':
                    return store.storage_delete(params.get('path', ''))
                if verb == 'copy':
                    return store.storage_copy(params.get('src', ''), params.get('dst', ''))
                if verb == 'move':
                    return store.storage_move(params.get('src', ''), params.get('dst', ''))
                if verb == 'archive-create':
                    return store.storage_archive_create(params.get('sources') or [], params.get('dest', ''))
                if verb == 'archive-extract':
                    return store.storage_archive_extract(params.get('archive', ''), params.get('dest', ''))
                if verb == 'write-file':
                    return store.storage_write_file(params.get('path', ''), params.get('data_b64', ''),
                                                    bool(params.get('overwrite', False)))
                if verb == 'read-file':
                    return store.storage_read_file(params.get('path', ''))
                if verb == 'waveform':
                    return store.storage_waveform(params.get('path', ''),
                                                  params.get('buckets', 240))
            elif namespace == 'caldav':
                if verb == 'list':
                    return store.caldav_list()
                if verb == 'put':
                    return store.caldav_put(params.get('events') or [])
            elif namespace == 'notes':
                if verb in ('list', 'all', 'search'):
                    return store.notes_list()
                if verb in ('save', 'write', 'create', 'update'):
                    return store.notes_save(params.get('note') or params)
                if verb in ('delete', 'remove'):
                    return store.notes_delete(params.get('id', ''))
                if verb == 'rename':
                    return store.notes_rename(params.get('id', ''), params.get('title', ''))
            elif namespace == 'contacts':
                if verb == 'list':
                    return store.contacts_list()
                if verb == 'upsert':
                    return store.contacts_upsert(params.get('contact') or {})
                if verb == 'delete':
                    return store.contacts_delete(params.get('id', ''))
            elif namespace == 'haptics':
                if verb == 'pulse':
                    return store.haptics_pulse(params.get('kind', 'tap'))
            elif namespace == 'mail':
                return self._handle_mail_rpc(verb, params)
            return {'success': False, 'error': 'Unknown RPC: %s.%s' % (namespace, verb),
                    'error_code': 'UNKNOWN_VERB', 'code': 400}
        except pwa_store.StoreError as exc:
            return {'success': False, 'error': str(exc), 'error_code': 'STORE_ERROR'}
        except Exception as exc:  # noqa: BLE001 - report, never let a store crash the API
            logger.warning('app store RPC %s.%s failed: %s', namespace, verb, exc)
            return {'success': False, 'error': 'app store unavailable: %s' % exc,
                    'error_code': 'STORE_UNAVAILABLE'}

    def do_POST(self):
        parsed = urlparse(self.path)
        path = parsed.path.rstrip('/')

        mismatch = self._verify_version()
        if mismatch is not None:
            logger.error("bridge_version mismatch: expected %s, app declared %s",
                         BRIDGE_PROTOCOL_VERSION, mismatch.get("got"))
            self._send_json(mismatch, 409)
            return

        # Launcher-minted token endpoint.  Only the root-owned native PWA host
        # knows this per-device secret; it injects a top-frame-only relay into
        # the Home page.  This is the strong path for iframe apps (WebKit does
        # not send Referer for their fetch calls).
        if path == '/api/v1/auth/app-token':
            body = self._get_json_body()
            if body is None:
                return
            expected = _keyring_launcher_secret()
            got = self.headers.get('X-Nuxel-Launcher-Secret', '')
            if not expected or not hmac.compare_digest(got, expected):
                logger.warning('launcher token refused: secret missing or invalid')
                self._send_json({'success': False, 'error': 'launcher_unauthorized'}, 403)
                return
            app_id = body.get('app_id', '')
            # The launcher may mint a per-page token for any registered app
            # (the Home relay is used for all iframe apps).  Launcher-only ids
            # remain constrained by _keyring_api's identity rules; an
            # unregistered id is still refused.
            # Home is the shell identity and owns the launcher relay; it is
            # not a registry PWA, but it is the only identity allowed to mint
            # the token that authorizes app activation.
            if not (app_id in ('org.nuxel.Home', 'org.nuxel.Vault', 'org.nuxel.Authenticator')
                    or app_id in _registry_app_ids()):
                self._send_json({'success': False, 'error': 'invalid_app_id'}, 400)
                return
            token = str(uuid.uuid4())
            SESSION_TOKENS[token] = {
                'app_id': app_id,
                'created': time.time(),
                'expires': time.time() + SESSION_TTL_SECONDS,
                'issuer': 'nuxel-launcher',
                'origin': self.headers.get('Origin', ''),
                'referer': '',
            }
            logger.info('Issued launcher-bound token for app %s', app_id)
            self._send_json({
                'success': True,
                'token': token,
                'expires_at': SESSION_TOKENS[token]['expires'],
                'ttl': SESSION_TTL_SECONDS,
            })
            return

        # Bootstrap token endpoint: deliberately NOT auth-gated. A PWA without a
        # token calls this once to obtain a per-session token.
        if path == '/api/v1/auth/token':
            body = self._get_json_body()
            if body is None:
                return
            app_id = body.get('app_id', '')
            if not _keyring_api.bootstrap_app_allowed(
                    app_id, _registry_app_ids()):
                logger.warning('bootstrap token refused for app %r', app_id)
                self._send_json({'success': False, 'error': 'invalid_app_id'}, 403)
                return
            token = str(uuid.uuid4())
            SESSION_TOKENS[token] = {
                "app_id": app_id,
                "created": time.time(),
                "expires": time.time() + SESSION_TTL_SECONDS,
                "issuer": "self-bootstrap",
                # Route provenance for the keyring identity check.  This is a
                # URL path, never a secret.  It prevents a token issued for one
                # app route from being replayed for another app_id.
                "origin": self.headers.get('Origin', ''),
                "referer": self.headers.get('Referer', ''),
            }
            logger.info("Issued per-session token for app %s", app_id)
            self._send_json({
                "success": True,
                "token": token,
                "expires_at": SESSION_TOKENS[token]["expires"],
                "ttl": SESSION_TTL_SECONDS,
            })
            return

        if not self._verify_auth():
            logger.warning('POST auth denied path=%s auth_present=%s mode=%s',
                           path, bool(self.headers.get('Authorization')),
                           HTTP_MODE)
            self._send_json({'error': 'unauthorized'}, 401)
            return

        mismatch = self._verify_version()
        if mismatch is not None:
            logger.error("bridge_version mismatch: expected %s, app declared %s",
                         BRIDGE_PROTOCOL_VERSION, mismatch.get("got"))
            self._send_json(mismatch, 409)
            return

        # Mission 15: the Camera Web recording control API.  The app identity
        # comes from the bearer session record (never from a JSON body field),
        # so these POST routes dispatch before the generic body/app_id identity
        # binding.  _camera_rec_identity refuses any non-camera app session.
        if path == '/api/v1/camera/live/retire-home':
            self._retire_home_camera_preview()
            return
        if path in ('/api/v1/camera/record/start', '/api/v1/camera/record/stop',
                    '/api/v1/camera/record/status'):
            if path.endswith('/start'):
                self._camera_record_start()
            elif path.endswith('/stop'):
                self._camera_record_stop()
            else:
                self._camera_record_status()
            return

        body = self._get_json_body()
        if body is None:
            return  # Error already sent by _get_json_body

        app_id = body.get('app_id', '')
        denial = self._bind_identity(app_id)
        if denial is not None:
            logger.warning('identity denied route=%s code=%s', path, denial.get('error'))
            self._send_json(denial, 403)
            return
        # Identity binding proves token.app_id == body.app_id.  For routes that
        # expose secrets or grant authority, a self-bootstrapped token (which
        # merely claims an id) is not enough: the token must have been minted
        # by the native launcher for this exact app.  A root-owned loopback
        # client can no longer self-mint Vault access (PenGuru G0).
        if path == '/api/v1/rpc' and _is_authority_rpc(body):
            session = self._session_token() or {}
            if session.get('issuer') != 'nuxel-launcher':
                logger.warning('authority route refused without launcher-bound token app=%s',
                               app_id)
                self._send_json({'success': False, 'error': 'launcher_token_required',
                                 'error_code': 'PERMISSION_DENIED'}, 403)
                return

        if path == '/api/v1/usb-mode/set-mode':
            if usb_mode is None:
                self._send_json({'success': False, 'error': 'usb_mode unavailable'}, 503)
            else:
                # USB composition changes /sys/kernel/config and therefore are
                # a scoped capability, exactly like usb-net/set-mode.  This
                # route previously performed the change without any check.
                check = self._call_bridge('CheckPermission', app_id, 'usb:access')
                if not (isinstance(check, dict) and check.get('granted')):
                    self._send_json({'success': False, 'error': 'capability_denied',
                                     'error_code': 'PERMISSION_DENIED'}, 403)
                else:
                    # The body was already consumed by _get_json_body() above.
                    # Reuse the parsed document; never a second blocking read.
                    payload = body if isinstance(body, dict) else {}
                    mode = str(payload.get('mode', ''))
                    result = usb_mode.set_mode(mode)
                    self._send_json(result, 200 if result.get('success') else 409)

        elif path == '/api/v1/usb-net/set-mode':
            if usb_tethering is None:
                self._send_json({'success': False, 'error': 'usb_tethering unavailable'}, 503)
            else:
                # Same capability check the /api/v1/rpc path already enforces:
                # a set-mode call mutates configfs and must not be reachable
                # from an unprivileged app.
                check = self._call_bridge('CheckPermission', app_id, 'network:manage')
                if not (isinstance(check, dict) and check.get('granted')):
                    self._send_json({'success': False, 'error': 'capability_denied',
                                     'error_code': 'PERMISSION_DENIED'}, 403)
                else:
                    payload = body if isinstance(body, dict) else {}
                    mode = str(payload.get('mode', 'off'))
                    function = str(payload.get('function', 'ncm'))
                    result = usb_tethering.set_mode(mode, function)
                    self._send_json(result, 200 if result.get('success') else 409)

        elif path == '/api/v1/usb-tether/set':
            if usb_tether is None:
                self._send_json({'success': False, 'error': 'usb_tether unavailable'}, 503)
            else:
                check = self._call_bridge('CheckPermission', app_id, 'network:manage')
                if not (isinstance(check, dict) and check.get('granted')):
                    self._send_json({'success': False, 'error': 'capability_denied',
                                     'error_code': 'PERMISSION_DENIED'}, 403)
                else:
                    payload = body if isinstance(body, dict) else {}
                    action = str(payload.get('action', 'status'))
                    try:
                        if action == 'start':
                            result = usb_tether.start(payload.get('upstream') or None)
                        elif action == 'stop':
                            result = usb_tether.stop()
                        elif action == 'verify':
                            result = usb_tether.verify()
                        else:
                            result = usb_tether.status()
                    except Exception as exc:  # noqa: BLE001
                        result = {'success': False, 'error': str(exc),
                                  'error_code': getattr(exc, 'code', 'PROVIDER_ERROR')}
                    self._send_json(result, 200 if result.get('success') else 409)

        elif path == '/api/v1/rpc':
            # Enrollment is a credential-bearing owner operation.  Require the
            # exact launcher-minted Settings identity here, before dispatch,
            # independent of any other broad app allowlist.
            if (str(body.get('namespace') or '') in ('fingerprint', 'biometrics')
                    and str(body.get('verb') or '') in (
                        'authorize-enrollment', 'start-enrollment', 'enrollment-start',
                        'enrollment-status', 'enrollment-progress', 'recognition-status', 'test', 'verify')):
                session = self._session_token() or {}
                if (app_id not in ('nuxel-settings', 'org.nuxel.Settings')
                        or session.get('issuer') != 'nuxel-launcher'
                        or session.get('app_id') != app_id
                        or not self._fingerprint_enroll_granted(app_id)):
                    logger.warning('fingerprint enrollment refused at route app=%s issuer=%s',
                                   app_id, session.get('issuer'))
                    self._send_json({'result': {
                        'success': False, 'error': 'capability_denied',
                        'detail': 'authenticated Settings with fingerprint_enroll is required'}})
                    return
            result = self._handle_rpc(app_id, body)
            self._send_json({'result': result})
            return

        elif path == '/api/v1/system/reboot':
            # Owner-requested reboot/deploy step.  Typed, permission-checked,
            # double-confirmed (the literal string "reboot"), and never part of
            # any USB transition.  Uses logind; refuses when unavailable.
            check = self._call_bridge('CheckPermission', app_id, 'system:power')
            if not (isinstance(check, dict) and check.get('granted')):
                self._send_json({'success': False, 'error': 'capability_denied',
                                 'error_code': 'PERMISSION_DENIED'}, 403)
            elif str(body.get('confirm') or '') != 'reboot':
                self._send_json({'success': False, 'error': 'confirmation_required',
                                 'error_code': 'CONFIRMATION_REQUIRED',
                                 'detail': "send {\"confirm\": \"reboot\"}"}, 400)
            elif not os.path.exists('/run/systemd/system'):
                self._send_json({'success': False, 'error': 'logind unavailable',
                                 'error_code': 'UNAVAILABLE'}, 503)
            else:
                import subprocess as _sp
                try:
                    proc = _sp.run(['systemctl', 'reboot'], capture_output=True,
                                   text=True, timeout=20, stdin=_sp.DEVNULL)
                except (_sp.SubprocessError, OSError) as exc:
                    proc = None
                    err = str(exc)
                else:
                    err = (proc.stderr or proc.stdout or '').strip()[:400]
                self._send_json({'success': proc is not None and proc.returncode == 0,
                                 'action': 'reboot', 'detail': err})

        elif path == '/api/v1/capabilities/request':
            capability = body.get('capability', '')
            result = self._call_bridge('RequestCapability', app_id, capability)
            self._send_json(result)

        elif path == '/api/v1/call/initiate':
            number = body.get('number', '')
            result = self._call_bridge('CallInitiate', app_id, number)
            self._send_json(result)

        elif path == '/api/v1/call/end':
            call_id = body.get('call_id', '')
            result = self._call_bridge('CallEnd', app_id, call_id)
            self._send_json(result)

        elif path == '/api/v1/sms/send':
            number = body.get('number', '')
            text = body.get('text', '')
            result = self._call_bridge('SmsSend', app_id, number, text)
            self._send_json(result)

        elif path == '/api/v1/notifications/send':
            title = body.get('title', '')
            message = body.get('body', '')
            result = self._call_bridge('SendNotification', app_id, title, message)
            self._send_json(result)

        elif path.startswith('/api/v1/flatpak/'):
            verb = path.rsplit('/', 1)[-1]
            if flatpak_provider is None:
                self._send_json({'success': False, 'error': 'flatpak provider unavailable'}, 503)
                return
            if verb not in ('install', 'update', 'uninstall', 'job', 'launch', 'refresh'):
                self._send_json({'success': False, 'error': 'unknown flatpak verb',
                                 'verb': verb}, 404)
                return
            # app_id has already been bound to the session. A package
            # target is never a caller, and a caller field grants no authority.
            if verb in FLATPAK_MUTATIONS:
                issuer = (self._session_token() or {}).get('issuer')
                if (app_id not in FLATPAK_MANAGERS or
                        issuer not in ('native-software', 'nuxel-launcher')):
                    self._send_json({'success': False, 'error': 'capability_denied'}, 403)
                    return
            payload = dict(body)
            payload.pop('caller', None)
            payload['app_id'] = payload.pop('target', None)
            self._send_json(_flatpak_result(verb, payload))

        elif path == '/api/v1/file-handlers/open':
            target = str(body.get('app_id') or '')
            paths = body.get('paths') if isinstance(body.get('paths'), list) else []
            result = self._open_file_handler(target, paths)
            self._send_json(result, 200 if result.get('success') else 400)

        elif path == '/api/v1/apps/activate':
            # The target is its OWN field: `app_id` in this API is the CALLER (used
            # for capability checks), and conflating the two would let a caller
            # "activate itself" with someone else's identity.
            target = body.get('target') or body.get('activate') or body.get('target_app_id')
            # The requester is the authenticated caller, never a body field.
            requester = app_id
            result, code = self._activate_app(target, requester,
                                              body.get('source') or 'launcher',
                                              caller_token=self._session_token())
            self._send_json(result, code)

        elif path == '/api/v1/apps/open-media':
            target = body.get('app_id') or ''
            media_path = body.get('path') or ''
            if target not in ('org.videolan.VLC', 'org.nuxel.MediaPlayer', 'io.mpv.Mpv'):
                self._send_json({'success': False, 'error': 'app_not_media_capable'}, 400)
                return
            try:
                media = self._app_store().storage_media_file(media_path)
            except Exception as exc:  # StoreError and path violations
                self._send_json({'success': False, 'error': 'invalid_media_path',
                                 'detail': str(exc)}, 400)
                return
            result, code = self._exec_native_app(target, [str(media)])
            self._send_json(result, code)

        elif path == '/api/v1/apps/exec':
            # Launch a native app from the fixed allowlist / canonical registry.
            target = body.get('target') or body.get('app_target')
            if (self._session_token() or {}).get('issuer') == 'native-software':
                if (flatpak_provider is None or not isinstance(target, str) or
                        not flatpak_provider.get_provider().is_installed(target)):
                    self._send_json({'success': False, 'error': 'not_installed'}, 403)
                    return
            result, code = self._exec_native_app(target)
            self._send_json(result, code)

        elif path in ('/api/v1/apps/register', '/api/v1/apps/unregister',
                      '/api/v1/apps/inventory'):
            if app_manager is None:
                self._send_json({'success': False, 'error': 'app manager unavailable'}, 503)
                return
            verb = path.rsplit('/', 1)[-1]
            self._send_json(app_manager.handle(verb, body))

        elif path == '/api/v1/apps/home':
            # Authoritative Penguin Home: minimize native windows, never kill.
            result, code = self._home_action()
            self._send_json(result, code)

        elif path == '/api/v1/apps/close-foreground':
            # Long Back / explicit graceful close of the activated non-Home toplevel.
            result, code = self._close_foreground_action()
            self._send_json(result, code)

        elif path == '/api/v1/apps/close':
            result, code = self._close_app_action(str(body.get('app_id', '')), force=False)
            self._send_json(result, code)

        elif path == '/api/v1/apps/force-close':
            result, code = self._close_app_action(str(body.get('app_id', '')), force=True)
            self._send_json(result, code)

        elif path == '/api/v1/apps/back':
            # Short Back: in-app navigation first; only at root may Home follow.
            result, code = self._native_back_action(
                request_id=body.get('request_id'), session=body.get('session'))
            self._send_json(result, code)

        elif path == '/api/v1/windows/list':
            result, code = self._list_toplevels()
            self._send_json(result, code)

        elif path == '/api/v1/windows/activate':
            # Recents/Tabs switch: activate a backgrounded native toplevel.
            result, code = self._activate_toplevel(body.get('app_id'))
            self._send_json(result, code)

        elif path == '/api/v1/windows/close':
            # Recents/Tabs close button and left-swipe.
            result, code = self._close_toplevel(body.get('app_id'))
            self._send_json(result, code)

        elif path == '/api/v1/capabilities/revoke':
            capability = body.get('capability', '')
            result = self._call_bridge('RevokeCapability', app_id, capability)
            self._send_json(result)

        else:
            self._send_json({'error': 'Not found'}, 404)


# ---- Edge Lighting: canonical notification ingest (PWNAGE-103000) ----------
# ONE system-bus receiver listens for the notification hub's NotificationAdded
# signal and feeds the single Edge Lighting controller.  It is presentation
# metadata only: the controller strips summary/body before anything reaches the
# overlay, does not mark/read/archive anything, and never writes an LED.
_EDGE_WATCH_LOCK = threading.Lock()
_EDGE_WATCH_STARTED = False


def start_edge_lighting_watch():
    """Subscribe to org.nuxel.Notifications.NotificationAdded (system bus).

    The HTTP server runs a blocking ``HTTPServer.serve_forever()`` with no GLib
    loop, so this watch owns its OWN GLib main loop on its own thread.  Sharing
    the API process's (absent) default context made signal callbacks silently
    never run while the match rule itself was fine.
    """
    global _EDGE_WATCH_STARTED
    with _EDGE_WATCH_LOCK:
        if _EDGE_WATCH_STARTED or edge_lighting_provider is None:
            return False
        _EDGE_WATCH_STARTED = True

    def _on_added(payload, *args, **kwargs):
        try:
            doc = json.loads(payload) if isinstance(payload, str) else dict(payload)
        except (TypeError, ValueError) as exc:
            logger.warning('edge-lighting: malformed notification payload: %s', exc)
            return
        logger.info('edge-lighting: NotificationAdded id=%s app=%s',
                    doc.get('id'), doc.get('app_id'))
        try:
            threading.Thread(target=edge_lighting_provider.handle, args=('event', doc),
                             name='nuxel-edge-event', daemon=True).start()
        except Exception as exc:  # pragma: no cover - defensive
            logger.warning('edge-lighting: event dispatch failed: %s', exc)

    # Radio1 publishes SMS and call signals on the Wayland session bus.
    # It starts independently of the HTTP bridge and may restart on its own.
    radio = None

    def _connect_radio():
        nonlocal radio
        if radio is not None and radio.get_is_connected():
            return True
        try:
            conn = dbus.bus.BusConnection('unix:path=/run/nuxel-wayland/bus')
            conn.set_exit_on_disconnect(False)
            for signal, category, app in (('IncomingCall', 'call.incoming', 'nuxel-dialer'),
                                          ('SmsReceived', 'sms', 'nuxel-messages')):
                def on_radio(record_id, category=category, app=app):
                    _on_added({'id': int(record_id), 'category': category, 'app_id': app})
                conn.add_signal_receiver(on_radio, signal_name=signal,
                                         dbus_interface='nl.nuxel.Radio1',
                                         bus_name='nl.nuxel.Radio1', path='/nl/nuxel/Radio1')
            radio = conn
            logger.info('edge-lighting: watching Radio1 incoming calls and SMS')
        except dbus.DBusException as exc:
            logger.debug('edge-lighting: waiting for Radio1 bus: %s', exc)
        return True

    def _watch():
        from gi.repository import GLib
        dbus.mainloop.glib.DBusGMainLoop(set_as_default=True)
        _connect_radio()
        GLib.timeout_add_seconds(5, _connect_radio)
        delay = 2.0
        while True:
            try:
                loop = GLib.MainLoop()
                dbus.mainloop.glib.DBusGMainLoop(set_as_default=True)
                bus = dbus.SystemBus()
                bus.add_signal_receiver(
                    _on_added,
                    signal_name='NotificationAdded',
                    dbus_interface='org.nuxel.Notifications',
                    bus_name='org.nuxel.Notifications',
                    path='/org/nuxel/Notifications',
                    # The callback may run on this dedicated loop's thread; the
                    # provider itself is lock-protected.
                    )
                logger.info('edge-lighting: watching org.nuxel.Notifications.NotificationAdded')
                try:
                    status = edge_lighting_provider.handle('status', {})
                    logger.info('edge-lighting: effect=%s enabled=%s settings=%s screen_modes=%s',
                                status.get('config', {}).get('effect'),
                                status.get('config', {}).get('enabled'),
                                status.get('settings_path'),
                                [m['id'] for m in status.get('capability', {}).get('screen_modes', [])
                                 if m.get('available')])
                except Exception as exc:  # noqa: BLE001
                    logger.warning('edge-lighting: initial status failed: %s', exc)
                loop.run()      # never returns unless the loop is quit
                return
            except Exception as exc:  # noqa: BLE001
                logger.warning('edge-lighting: system bus watch unavailable (%s); retry in %.0fs',
                               exc, delay)
            time.sleep(delay)
            delay = min(60.0, delay * 2)

    threading.Thread(target=_watch, name='nuxel-edge-watch', daemon=True).start()
    return True


def start_api_server(host=None, port=None, token=None):
    """Start the REST API server for bridge access.

    Args:
        host: Bind address (default: from NUXEL_HTTP_BIND env or 127.0.0.1)
        port: Port number (default: from NUXEL_HTTP_PORT env or 8080)
        token: Optional API token for authentication

    Returns:
        The started HTTPServer instance, or None if token setup fails.
    """
    if host is None:
        host = HTTP_BIND
    if port is None:
        port = HTTP_PORT

    if token is None:
        token = _get_token()
        if token is None and HTTP_MODE != 'dev':
            return None  # Production mode without token file
        # In dev mode a missing token is OK: per-session tokens are issued via
        # POST /api/v1/auth/token instead of a shared auto-created dev token.

    BridgeAPIHandler.server_token = token

    # Concurrent server: the phone UI fans out many small provider reads in
    # parallel.  A single-threaded HTTPServer serialised them, so one slow
    # provider (remote-desktop subprocesses, a cold indicator read) blocked
    # every other Quick Settings call and the top bar.  Per-request threads
    # remove that head-of-line stall.  Each handler keeps its own instance
    # state; shared registries are process-wide read-mostly structures.
    server = _ThreadingHTTPServer((host, port), BridgeAPIHandler)
    # Keep every foreground native app on its configured launch rotation, even
    # when it was started outside /apps/exec (desktop entry, Flatpak export).
    start_orientation_focus_watch()
    start_edge_lighting_watch()
    if display_lockd is not None:
        try:
            display_lockd.start_display_off_lock_watch()
        except Exception as _e:  # pragma: no cover - display-state lock is best-effort
            logger.warning("display-off lock watchdog unavailable: %s", _e)
    logger.info("Nuxel Bridge API running on http://%s:%s", host, port)
    # Never print the shared token: it is an authentication secret.
    logger.info("API token: %s", "configured" if BridgeAPIHandler.server_token else "not configured")
    logger.info("Mode: %s", HTTP_MODE)
    logger.info("Use: Authorization: Bearer <token>")

    return server


if __name__ == '__main__':
    import sys

    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s [%(levelname)s] %(name)s: %(message)s',
        handlers=[logging.StreamHandler(sys.stderr)],
    )

    port = int(sys.argv[1]) if len(sys.argv) > 1 else HTTP_PORT
    token = sys.argv[2] if len(sys.argv) > 2 else None

    server = start_api_server(host=HTTP_BIND, port=port, token=token)
    if server is None:
        sys.exit(1)

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down API server...")
        server.shutdown()

