#!/usr/bin/env python3
"""
Nuxel Bridge — D-Bus service mediating between PWAs and native phone functions.

Updated with nuxel-portal integration:
  - CheckPermission(app_id, capability) D-Bus method
  - Emits signals when permissions change
  - Integrates with nuxel-portal dialog system for user consent
  - Extended capability model with network, storage, background, display

Architecture:
    PWA (isolated WebKitGTK) → Unix socket → nuxel-bridge → portal check → system service

Capability Model (extended):
    network:outbound    - Outbound network access
    network:inbound     - Inbound connections (servers)
    storage:persistent  - Persistent storage access
    background:execution - Run in background after suspend
    display:screenshot  - Screen capture
    display:screencast  - Screen recording
    usb:access          - USB device access
    bluetooth:scan      - Bluetooth scanning
    bluetooth:connect   - Bluetooth connections
"""

import sys
import json
import logging
import math
import re
import uuid
import os
import stat
try:
    import dbus
    import dbus.service
    import dbus.mainloop.glib
    import dbus.exceptions
    from gi.repository import GLib
    HAVE_DBUS = True
except ImportError:
    dbus = None
    HAVE_DBUS = False
import threading
import time
import subprocess
try:
    import media_store
except ModuleNotFoundError:  # direct spec loading in tests
    import importlib.util as _ilu
    _ms = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'media_store.py')
    _spec = _ilu.spec_from_file_location('media_store', _ms)
    media_store = _ilu.module_from_spec(_spec)
    _spec.loader.exec_module(media_store)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(name)s: %(message)s',
    handlers=[logging.StreamHandler(sys.stderr)]
)
logger = logging.getLogger('nuxel-bridge')

BUS_NAME = 'org.nuxel.Bridge'
INTERFACE_NAME = 'org.nuxel.Bridge'


def read_battery_status():
    """Read the real S10+ fuel gauge by kernel `type=Battery`, never BAT* name.

    Returns level=None when the node is absent/malformed/out of range so the UI
    can show an em dash instead of fabricating 0% or 100%.  Also reports the
    actual full capacity in microampere-hours so the launcher can represent real
    hardware capacity (A48) and not a mock.
    """
    base_root = '/sys/class/power_supply'
    try:
        names = os.listdir(base_root)
    except OSError as exc:
        return {'level': None, 'charging': False, 'available': False,
                'source': 'unavailable:' + type(exc).__name__}
    candidates = []
    for name in names:
        base = os.path.join(base_root, name)
        try:
            with open(os.path.join(base, 'type')) as f:
                if f.read().strip() != 'Battery':
                    continue
        except OSError:
            continue
        candidates.append((0 if name == 'battery' else 1, name, base))
    candidates.sort()
    for _, name, base in candidates:
        try:
            with open(os.path.join(base, 'capacity')) as f:
                level = int(float(f.read().strip()))
        except (OSError, ValueError):
            continue
        if not 0 <= level <= 100:
            continue
        charging = False
        status_val = 'unknown'
        try:
            with open(os.path.join(base, 'status')) as f:
                status_val = f.read().strip()
        except OSError:
            pass
        # 'Full' is a valid readable state, NOT a charging indicator: the S10+
        # reports "Full" once the charger holds the battery at 100%.  Showing the
        # charging glyph then is the exact "battery looks wrong after boot" bug.
        charging = (status_val == 'Charging')
        status_word = {'Charging': 'charging', 'Full': 'full',
                       'Discharging': 'discharging', 'Not charging': 'not-charging'}.get(
                           status_val, 'unknown')
        result = {'level': level, 'charging': bool(charging), 'available': True,
                  'status': status_word, 'source': 'sysfs:' + name}
        for key, fname in (('capacity_uah', 'charge_full'),
                           ('design_capacity_uah', 'charge_full_design')):
            try:
                with open(os.path.join(base, fname)) as f:
                    value = int(float(f.read().strip()))
                if value > 0:
                    result[key] = value
            except (OSError, ValueError):
                pass
        return result
    return {'level': None, 'charging': False, 'available': False,
            'source': 'unavailable'}

# PWA<->host protocol pin (briq-04c). Same env names as the systemd units and the
# HTTP layer, so `systemctl show -p Environment` shows exactly what is enforced.
BRIDGE_PROTOCOL_VERSION = os.environ.get('NUXEL_BRIDGE_PROTOCOL_VERSION', '1')
BRIDGE_HOST_VERSION = os.environ.get('NUXEL_BRIDGE_VERSION', '0.9.92-beta')
OBJECT_PATH = '/org/nuxel/Bridge'
PORTAL_BUS_NAME = 'org.nuxel.Portal'
PORTAL_OBJECT_PATH = '/org/nuxel/Portal'
# The qualified native rear-main provider writes a fresh attestation marker of a
# genuine decoded frame; the bridge only reports capture_verified while that
# marker is fresh (never on a stale marker after teardown).
VERIFIED_TTL_NS = 20 * 1_000_000_000   # 20 s, comfortably exceeds provider teardown
CAMERA_ROLES = {
    'rear_main': ('Rear main', 'S5K2L4'),
    'rear_wide': ('Rear ultrawide', 'S5K3P9'),
    'rear_tele': ('Rear telephoto', 'S5K3M3'),
    'front_main': ('Front main', 'S5K3J1'),
    'front_aux': ('Front auxiliary', 'S5K4HA'),
}
CAMERA_APP_IDS = ('nuxel-camera', 'org.nuxel.CameraPWA')


def _camera_role_entries(model=None):
    """Apply the shared wide-label gate without importing a second model."""
    out = [{'id': key, 'name': label, 'sensor': sensor}
           for key, (label, sensor) in CAMERA_ROLES.items()]
    wide = False
    if isinstance(model, dict):
        opt = model.get('optical_evidence') or {}
        conf = (model.get('interfaces') or {}).get('front_aux') or {}
        wide = bool(conf.get('wide_label_enabled') is True and
                    opt.get('wide_label_enabled') is True and
                    opt.get('wider_than_front_main') in
                    ('VERIFIED_PHYSICAL_PAIR', 'VERIFIED_SAME_POSITION_HORIZONTAL'))
    for row in out:
        if row['id'] == 'front_main':
            row['name'] = 'Front 1×'
        elif row['id'] == 'front_aux':
            row['name'] = 'Front Wide' if wide else 'Front auxiliary'
    return out

# D-Bus reply timeout (seconds) for bridge -> nuxel-portal calls. Must exceed
# NUXEL_PORTAL_TIMEOUT_SECONDS so a pending consent dialog resolves via the
# portal's own timeout (auto-deny) instead of a 25s dbus default NoReply that
# gets masked as a mock/auto-grant by the HTTP layer (audit briq-12).
PORTAL_DBUS_TIMEOUT_SECONDS = 120
# Single-source path config (briq-20): load /etc/nuxel/paths.conf, overridable
# via NUXEL_PATHS_CONF. Environment variables take precedence over the file.
NUXEL_PATHS_CONF = os.environ.get("NUXEL_PATHS_CONF", "/etc/nuxel/paths.conf")
_permissions_override = os.environ.get("NUXEL_PERMISSIONS_DIR")
if _permissions_override:
    PERMISSIONS_DIR = _permissions_override
elif os.path.exists(NUXEL_PATHS_CONF):
    try:
        with open(NUXEL_PATHS_CONF) as _f:
            _paths = {}
            for _line in _f:
                _line = _line.strip()
                if not _line or _line.startswith("#") or "=" not in _line:
                    continue
                _k, _v = _line.split("=", 1)
                _paths[_k.strip()] = _v.strip().strip('"').strip("'")
        PERMISSIONS_DIR = _paths.get("NUXEL_PERMISSIONS_DIR", "/var/lib/nuxel/permissions")
    except OSError as _e:
        logger.warning("Could not read %s: %s", NUXEL_PATHS_CONF, _e)
        PERMISSIONS_DIR = '/var/lib/nuxel/permissions'
else:
    PERMISSIONS_DIR = '/var/lib/nuxel/permissions' 

# File-backed camera/photo/video store (A52). Files, never browser localStorage.
MEDIA_DIR = os.environ.get('NUXEL_MEDIA_DIR', '/var/lib/nuxel/media')


# ============================================================
# Canonical Capability Registry (PenGuru G0)
# ============================================================
#
# The canonical registry is nuxel-permd's capabilities.json.  The bridge does
# not own a second capability vocabulary: legacy bridge-only aliases are kept
# as explicit *validated aliases* of canonical ids, and an id that appears in
# neither list is unknown and denied.

_CANONICAL_CAPABILITIES_PATH = os.environ.get(
    'NUXEL_PERMISSIONS_CAPABILITIES',
    '/etc/nuxel/permissions/capabilities.json')
_CANONICAL_CAPABILITIES_FALLBACKS = (
    os.path.join(os.path.dirname(os.path.abspath(__file__)), 'capabilities.json'),
    os.path.abspath(os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        '..', '..', '..', 'shell', 'nuxel-shell', 'nuxel-permissions',
        'capabilities.json')),
)

# Historical bridge ids -> canonical ids.  These are not a parallel registry:
# they only preserve the existing bridge API vocabulary and are resolved
# through the canonical entry above.
CAPABILITY_ALIASES = {
    # Bridge wire vocabulary -> canonical Nuxel capability id.  Each target must
    # exist in capabilities.json; aliases never introduce a new authority id.
    # Colon form is kept because the existing PWA wire protocol uses it; the
    # permission store and registry speak the underscore ids.
    'system:inspect': 'system_inspect',
    'system:status': 'system_inspect',
    'phone:status': 'phone_status',
    'notifications:send': 'notifications',
    'notifications:receive': 'notifications',
    'network:outbound': 'network',
    'network:inbound': 'network',
    'network:manage': 'network',
    'location:read': 'location',
    'location:manage': 'location',
    'bluetooth:scan': 'bluetooth',
    'bluetooth:connect': 'bluetooth',
    'bluetooth:manage': 'bluetooth',
    'camera:capture': 'camera',
    'camera:preview': 'camera',
    'audio:playback': 'audio',
    'sms:send': 'sms_send_raw',
    'sms:receive': 'sms',
    'call:initiate': 'call',
    'call:end': 'call',
    'call:status': 'call',
    'contacts:read': 'contacts',
    'contacts:write': 'contacts',
    'storage:persistent': 'storage',
    'background:execution': 'background',
    'display:screenshot': 'screen_capture',
    'display:screencast': 'screen_capture',
    'system:power': 'system_power',
    'fingerprint:enroll': 'fingerprint_enroll',
    'biometric:enroll': 'fingerprint_enroll',
}


def resolve_capability(capability):
    """Return the canonical id backing a bridge-vocabulary capability.

    Unknown ids are returned unchanged so callers can fail closed with an
    explicit "unknown capability" rather than silently granting something.
    """
    if not isinstance(capability, str):
        return capability
    if capability in CANONICAL_CAPABILITIES:
        return capability
    return CAPABILITY_ALIASES.get(capability, capability)


def _load_canonical_capabilities():
    """Load the canonical capability ids/titles, failing closed on absence."""
    doc = None
    for path in (_CANONICAL_CAPABILITIES_PATH,) + _CANONICAL_CAPABILITIES_FALLBACKS:
        try:
            with open(path) as fh:
                doc = json.load(fh)
            break
        except (OSError, ValueError):
            continue
    if not isinstance(doc, dict) or not isinstance(doc.get('capabilities'), list):
        logger.critical('Canonical capability registry unavailable; unknown ids denied')
        return {}, {}
    caps, risk = {}, {}
    for entry in doc['capabilities']:
        if not isinstance(entry, dict):
            continue
        cid = entry.get('id')
        if not isinstance(cid, str) or not cid:
            continue
        caps[cid] = entry.get('title') or entry.get('description') or cid
        risk[cid] = entry.get('risk') or 'medium'
        for alias in entry.get('aliases') or []:
            if isinstance(alias, str) and alias:
                caps.setdefault(alias, caps[cid])
                risk.setdefault(alias, risk[cid])
    return caps, risk


CANONICAL_CAPABILITIES, CANONICAL_CAPABILITY_RISK = _load_canonical_capabilities()

CAPABILITIES = dict(CANONICAL_CAPABILITIES)
for _alias, _target in CAPABILITY_ALIASES.items():
    if _target in CANONICAL_CAPABILITIES:
        CAPABILITIES.setdefault(_alias, CANONICAL_CAPABILITIES[_target])

CAPABILITY_RISK = {}
for _cap in CAPABILITIES:
    CAPABILITY_RISK[_cap] = CANONICAL_CAPABILITY_RISK.get(
        CAPABILITY_ALIASES.get(_cap, _cap), 'medium')


def _capability_known(capability):
    """True only for canonical ids (or a declared alias of one)."""
    if not isinstance(capability, str):
        return False
    if capability in CANONICAL_CAPABILITIES:
        return True
    target = CAPABILITY_ALIASES.get(capability)
    return bool(target) and target in CANONICAL_CAPABILITIES

# Portal types mapped from capabilities
CAPABILITY_PORTAL_MAP = {
    'sms:send': 'sms', 'sms:receive': 'sms',
    'call:initiate': 'call', 'call:end': 'call', 'call:status': 'call',
    'contacts:read': 'contacts', 'contacts:write': 'contacts',
    'location:read': 'location',
    'camera:capture': 'camera', 'camera:preview': 'camera',
    'display:screenshot': 'screenshot', 'display:screencast': 'screencast',
    'network:outbound': 'network', 'network:inbound': 'network', 'network:manage': 'network',
    'background:execution': 'background',
    'usb:access': 'usb',
    'bluetooth:scan': 'bluetooth', 'bluetooth:connect': 'bluetooth',
    'bluetooth:manage': 'bluetooth', 'location:manage': 'location',
}


# ============================================================
# System Service Connectors
# ============================================================

# PWNAGE-52000: camera capture privacy gate (policy document).
try:
    import privacy_provider
except Exception:  # pragma: no cover - optional module
    privacy_provider = None

class ModemManagerConnector:
    def __init__(self):
        self.bus = None
        self.modem_path = None
        self.connected = False
        self.signal_callbacks = []
        
        self.mock_sms_received = []  # in-memory mock SMS store (VM mode)
        
    def connect(self):
        try:
            self.bus = dbus.SystemBus()
            mm_obj = self.bus.get_object('org.freedesktop.ModemManager1',
                                          '/org/freedesktop/ModemManager1')
            mm_props = dbus.Interface(mm_obj, 'org.freedesktop.DBus.Properties')
            modems = mm_props.Get('org.freedesktop.ModemManager1', 'Modems')
            if modems:
                self.modem_path = modems[0]
                self.modem_proxy = self.bus.get_object('org.freedesktop.ModemManager1',
                                                        self.modem_path)
                self.modem = dbus.Interface(self.modem_proxy,
                                             'org.freedesktop.ModemManager1.Modem')
                self.connected = True
                logger.info(f"ModemManager connected: {self.modem_path}")
            else:
                logger.warning("No modems found")
        except Exception as e:
            logger.error(f"ModemManager connect failed: {e}")
    
    def get_status(self):
        if not self.connected:
            return {'connected': False, 'error': 'ModemManager not connected'}
        try:
            props = dbus.Interface(self.modem_proxy, 'org.freedesktop.DBus.Properties')
            state = props.Get('org.freedesktop.ModemManager1.Modem', 'State')
            signal = props.Get('org.freedesktop.ModemManager1.Modem', 'SignalQuality')
            operator = props.Get('org.freedesktop.ModemManager1.Modem', 'OperatorName')
            return {
                'connected': True, 'state': int(state),
                'signal_quality': int(signal[0]),
                'operator': str(operator or ''),
                'registration': int(props.Get('org.freedesktop.ModemManager1.Modem', 'State')),
            }
        except Exception as e:
            return {'connected': False, 'error': str(e)}
    
    def initiate_call(self, number):
        if not self.connected:
            return {'success': False, 'error': 'Modem not connected'}
        try:
            self.modem.CreateCall({'number': dbus.String(number)},
                                   dbus_interface='org.freedesktop.ModemManager1.Modem')
            return {'success': True, 'number': number}
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def end_call(self, call_path=None):
        if not self.connected:
            return {'success': False, 'error': 'Modem not connected'}
        try:
            if call_path:
                self._hangup_call(call_path)
            else:
                props = dbus.Interface(self.modem_proxy, 'org.freedesktop.DBus.Properties')
                calls = props.Get('org.freedesktop.ModemManager1.Modem', 'Calls')
                for cp in calls:
                    self._hangup_call(cp)
            return {'success': True}
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def _hangup_call(self, call_path):
        call_obj = self.bus.get_object('org.freedesktop.ModemManager1', call_path)
        call_iface = dbus.Interface(call_obj, 'org.freedesktop.ModemManager1.Call')
        call_iface.Hangup()
    
    def send_sms(self, number, text):
        if not self.connected:
            # VM mock mode: no ModemManager present. Record the SMS so the
            # smoke test can confirm the Send call reached the mock, and report
            # success so the PWA -> API -> bridge -> portal -> mock chain works.
            self.mock_sms_received.append({'number': number, 'text': text})
            logger.info("Mock ModemManager received SMS Send to %s: %s", number, text)
            return {'success': True, 'mock': True, 'message_id': 'mock-sms-1'}
        try:
            sms_path = self.modem.CreateSms({
                'number': dbus.String(number),
                'text': dbus.String(text)
            }, dbus_interface='org.freedesktop.ModemManager1.Modem')
            sms_obj = self.bus.get_object('org.freedesktop.ModemManager1', sms_path)
            sms_iface = dbus.Interface(sms_obj, 'org.freedesktop.ModemManager1.Sms')
            sms_iface.Send()
            return {'success': True, 'message_id': str(sms_path)}
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def get_sms_messages(self):
        if not self.connected:
            return {'success': False, 'error': 'Modem not connected'}
        try:
            props = dbus.Interface(self.modem_proxy, 'org.freedesktop.DBus.Properties')
            messages = props.Get('org.freedesktop.ModemManager1.Modem', 'Messages')
            result = []
            for msg_path in messages:
                msg_obj = self.bus.get_object('org.freedesktop.ModemManager1', msg_path)
                msg_props = dbus.Interface(msg_obj, 'org.freedesktop.DBus.Properties')
                p = msg_props.GetAll('org.freedesktop.ModemManager1.Sms')
                result.append({
                    'path': str(msg_path), 'number': str(p.get('Number', '')),
                    'text': str(p.get('Text', '')),
                    'timestamp': str(p.get('Timestamp', '')),
                    'state': int(p.get('State', 0))
                })
            return {'success': True, 'messages': result}
        except Exception as e:
            return {'success': False, 'error': str(e)}


class NetworkManagerConnector:
    """NetworkManager connector with correct, stale-safe Wi-Fi AP activation.

    A51 fix: the previous revision hard-coded ``/new`` as the
    ``AddAndActivateConnection`` specific_object even though the scan already
    returned real AP D-Bus object paths.  ``/new`` is not an access point, so
    NetworkManager answered ``Device.SpecificObjectNotFound`` on every connect.
    This revision selects a *verified* AP object path from the current scan
    list on the *same* Wi-Fi device, re-uses existing saved profiles, and never
    fabricates an AP identity.
    """

    NM_BUS = 'org.freedesktop.NetworkManager'
    # A scan is advisory: NetworkManager may take substantially longer while a
    # vendor radio/firmware is recovering.  Never hold the shared bridge's
    # D-Bus handler at the default (effectively UI-visible) timeout; cached APs
    # are still useful and an unavailable radio must return an honest result.
    SCAN_REQUEST_TIMEOUT_SECONDS = 5
    NM_IFACE = 'org.freedesktop.NetworkManager'
    DEV_IFACE = 'org.freedesktop.NetworkManager.Device'
    WIRELESS_IFACE = 'org.freedesktop.NetworkManager.Device.Wireless'
    AP_IFACE = 'org.freedesktop.NetworkManager.AccessPoint'
    PROPS = 'org.freedesktop.DBus.Properties'
    SETTINGS_PATH = '/org/freedesktop/NetworkManager/Settings'
    SETTINGS_IFACE = 'org.freedesktop.NetworkManager.Settings'
    CONN_IFACE = 'org.freedesktop.NetworkManager.Settings.Connection'

    # NM_802_11_AP_FLAGS / security AKM bits (from libnm).
    AP_FLAG_PRIVACY = 0x1
    AP_SEC_KEY_MGMT_PSK = 0x8
    AP_SEC_KEY_MGMT_SAE = 0x400

    RETRY_SECONDS = float(os.environ.get('NUXEL_NM_RETRY', '5.0'))

    def __init__(self):
        self.bus = None
        self.nm_proxy = None
        self.connected = False
        self.last_error = None
        self.last_attempt = 0.0

    # ------------------------------------------------------------------ infra

    def _refresh_proxy(self):
        """Re-acquire the NM well-known name after a daemon restart."""
        if self.bus is None:
            self.bus = dbus.SystemBus()
        self.nm_proxy = self.bus.get_object(self.NM_BUS,
                                            '/org/freedesktop/NetworkManager')
        self.connected = True

    def connect(self, force=False):
        now = time.time()
        if self.connected:
            return True
        if not force and self.last_error and (now - self.last_attempt) < self.RETRY_SECONDS:
            return False
        self.last_attempt = now
        try:
            self._refresh_proxy()
            self.last_error = None
            logger.info("NetworkManager connected")
            return True
        except Exception as e:
            self.connected = False
            self.last_error = str(e)
            logger.error("NetworkManager connect failed: %s", e)
            return False

    @staticmethod
    def _security(rsn, wpa, flags):
        """Map RSN/WPA/flags to the UI's security vocabulary.

        The UI contract only knows wpa3/wpa2/wep/open.  SAE (WPA3) wins over
        legacy PSK; a WEP-only AP is reported as ``wep`` and refused on connect
        (never downgraded to a fake password).  Enterprise/EAP is not guessed.
        """
        if rsn & NetworkManagerConnector.AP_SEC_KEY_MGMT_SAE:
            return 'wpa3'
        if rsn or wpa:
            return 'wpa2'
        if flags & NetworkManagerConnector.AP_FLAG_PRIVACY:
            return 'wep'
        return 'open'

    @staticmethod
    def _display_ssid(raw):
        """Lossy-but-safe display form; never used as an identity key."""
        return bytes(raw).decode('utf-8', 'replace') if raw else ''

    @staticmethod
    def _ssid_bytes(ssid, ssid_hex):
        """Authoritative SSID bytes.  ``ssid_hex`` (from the scan) wins because
        it survives SSIDs that are not valid UTF-8; otherwise encode the
        display string.  Returns b'' on garbage."""
        if ssid_hex:
            try:
                raw = bytes.fromhex(str(ssid_hex))
                if 1 <= len(raw) <= 32:
                    return raw
            except (ValueError, TypeError):
                pass
        try:
            return ssid.encode('utf-8') if isinstance(ssid, str) else b''
        except Exception:
            return b''

    @staticmethod
    def _norm_mac(value):
        import re as _re
        return _re.sub(r'[^0-9a-fA-F]', '', value or '').lower()

    @staticmethod
    def _redact(text, secret):
        if secret and isinstance(text, str) and isinstance(secret, str):
            return text.replace(secret, '[REDACTED]')
        return text

    @staticmethod
    def _friendly_error(exc):
        name = ''
        msg = str(exc)
        try:
            name = exc.get_dbus_name()
        except Exception:
            pass
        if name:
            if 'SpecificObjectNotFound' in name:
                return 'The selected access point is no longer in the scan list; rescan and retry.'
            if 'NoSecrets' in name or 'Agent' in name or 'Secrets' in name:
                return 'Authentication failed or the stored secret is unavailable.'
            if 'PermissionDenied' in name or 'NotAuthorized' in name:
                return 'Permission denied for this NetworkManager operation.'
            if 'InvalidConnection' in name or 'InvalidProperty' in name:
                return 'The Wi-Fi profile was rejected by NetworkManager.'
        if '802-1x' in msg or '8021x' in msg or 'EAP' in msg:
            return 'Enterprise/EAP networks are not supported by the Settings connector.'
        if 'invalid' in msg.lower() and 'password' in msg.lower():
            return 'Authentication failed: the passphrase was rejected.'
        return msg

    # -------------------------------------------------------------- devices

    def _device(self, path):
        obj = self.bus.get_object(self.NM_BUS, path)
        return obj, dbus.Interface(obj, self.PROPS)

    def _device_type(self, path):
        _, props = self._device(path)
        try:
            return int(props.Get(self.DEV_IFACE, 'DeviceType'))
        except Exception:
            return None

    def _wifi_active_link(self, device_path):
        """Real serving-AP facts for an activated Wi-Fi device.

        Strength is NM's AccessPoint.Strength (0..100).  It is read from the
        device's ActiveAccessPoint so the status bar can render honest bars
        instead of a placeholder.  Unknown stays None, never a guessed 100.
        """
        out = {"strength": None, "frequency": None, "bssid": "", "ssid": ""}
        try:
            _, device_props = self._device(device_path)
            ap_path = str(device_props.Get(self.WIRELESS_IFACE, 'ActiveAccessPoint') or '')
            if not ap_path or ap_path == '/':
                return out
            ap = self.bus.get_object(self.NM_BUS, ap_path)
            ap_props = dbus.Interface(ap, self.PROPS)
            try:
                strength = int(ap_props.Get(self.AP_IFACE, 'Strength'))
                if 0 <= strength <= 100:
                    out["strength"] = strength
            except Exception:
                pass
            try:
                out["frequency"] = int(ap_props.Get(self.AP_IFACE, 'Frequency'))
            except Exception:
                pass
            try:
                out["bssid"] = str(ap_props.Get(self.AP_IFACE, 'HwAddress') or '')
            except Exception:
                pass
            try:
                out["ssid"] = self._display_ssid(bytes(ap_props.Get(self.AP_IFACE, 'Ssid')))
            except Exception:
                pass
        except Exception:
            pass
        return out

    def _wifi_devices(self):
        """All type-2 (Wi-Fi) device object paths owned by NM, in NM order."""
        self._refresh_proxy()
        mgr = dbus.Interface(self.nm_proxy, self.NM_IFACE)
        out = []
        for path in mgr.GetDevices():
            if self._device_type(path) == 2:
                _, props = self._device(path)
                if str(props.Get(self.DEV_IFACE, 'Interface')) != 'wlan1':
                    out.append(path)
        return out

    def _wifi_device(self):
        """Select an actual NM Wi-Fi device, never a guessed wlan0."""
        devices = self._wifi_devices()
        if not devices:
            raise RuntimeError('No NetworkManager Wi-Fi device: inspect kernel driver, firmware, rfkill and NM ownership')
        path = devices[0]
        obj, props = self._device(path)
        return path, obj, props

    def _select_device(self, device_hint):
        """Verify a caller-supplied Wi-Fi device path, else pick the first."""
        devices = self._wifi_devices()
        if not devices:
            raise RuntimeError('No NetworkManager Wi-Fi device available')
        if device_hint and device_hint in devices:
            return device_hint
        return devices[0]

    # ---------------------------------------------------------- access points

    def _access_points(self, device_path):
        """Read every AP currently listed on ``device_path`` as typed values.

        SSID is read as raw bytes; HwAddress/Frequency/Flags/WpaFlags/RsnFlags
        are read as scalars.  Each record carries its D-Bus object path so an
        activation can point at the real AP, never a placeholder.
        """
        obj, _ = self._device(device_path)
        wireless = dbus.Interface(obj, self.WIRELESS_IFACE)
        try:
            paths = wireless.GetAccessPoints()
        except dbus.DBusException as exc:
            logger.info('GetAccessPoints failed (%s): %s', exc.get_dbus_name(), exc)
            paths = []
        aps = []
        for ap_path in paths:
            try:
                ap = self.bus.get_object(self.NM_BUS, ap_path)
                props = dbus.Interface(ap, self.PROPS)
                get = lambda k: props.Get(self.AP_IFACE, k)
                raw_ssid = bytes(get('Ssid'))
                bssid = str(get('HwAddress'))
                frequency = int(get('Frequency'))
                strength = int(get('Strength'))
                rsn = int(get('RsnFlags'))
                wpa = int(get('WpaFlags'))
                flags = int(get('Flags'))
            except Exception as exc:
                logger.info('Skipping unreadable AP %s: %s', ap_path, exc)
                continue
            aps.append({
                'path': str(ap_path),
                'ssid_bytes': raw_ssid,
                'bssid': bssid,
                'frequency': frequency,
                'strength': strength,
                'rsn': rsn,
                'wpa': wpa,
                'flags': flags,
            })
        return aps

    def _resolve_ap(self, device_path, ssid_bytes, ap_path=None, bssid=None):
        """Find the target AP on ``device_path`` without trusting the frontend.

        Priority: (1) a caller-supplied AP object path, but only while it is
        still listed on the same device and its SSID still matches; (2) a
        BSSID + SSID match; (3) a unique SSID match; (4) the strongest of
        duplicate SSIDs.  Returns ``(ap_record_or_None, all_records)``.
        """
        aps = self._access_points(device_path)
        want_bssid = self._norm_mac(bssid)
        if ap_path:
            for ap in aps:
                if ap['path'] == ap_path and ap['ssid_bytes'] == ssid_bytes:
                    return ap, aps
        if want_bssid:
            for ap in aps:
                if self._norm_mac(ap['bssid']) == want_bssid and ap['ssid_bytes'] == ssid_bytes:
                    return ap, aps
        matches = [ap for ap in aps if ap['ssid_bytes'] == ssid_bytes]
        if len(matches) == 1:
            return matches[0], aps
        if len(matches) > 1:
            matches.sort(key=lambda a: a['strength'], reverse=True)
            return matches[0], aps
        return None, aps

    def _bounded_rescan(self, device_path, ssid_bytes, ap_path=None, bssid=None,
                        attempts=2, wait_s=2.5):
        """Refresh the scan and re-resolve, at most ``attempts`` times."""
        obj, _ = self._device(device_path)
        wireless = dbus.Interface(obj, self.WIRELESS_IFACE)
        for _ in range(attempts):
            try:
                wireless.RequestScan(dbus.Dictionary({}, signature='sv'))
            except dbus.DBusException as exc:
                logger.info('RequestScan deferred: %s', exc.get_dbus_name())
            time.sleep(wait_s)
            ap, _ = self._resolve_ap(device_path, ssid_bytes, ap_path, bssid)
            if ap is not None:
                return ap
        return None

    # ------------------------------------------------------------- profiles

    def _find_saved_connection(self, ssid_bytes):
        """Return the object path of an existing saved Wi-Fi profile whose SSID
        bytes match, so a re-connect reuses it instead of creating ``Nuxel <SSID> 2``."""
        try:
            settings = dbus.Interface(
                self.bus.get_object(self.NM_BUS, self.SETTINGS_PATH),
                self.SETTINGS_IFACE)
            for conn_path in settings.ListConnections():
                try:
                    conn = self.bus.get_object(self.NM_BUS, conn_path)
                    conn_iface = dbus.Interface(conn, self.CONN_IFACE)
                    cfg = conn_iface.GetSettings()
                except dbus.DBusException:
                    continue
                wifi = cfg.get('802-11-wireless') or {}
                saved = wifi.get('ssid')
                try:
                    if bytes(saved) == ssid_bytes:
                        return str(conn_path)
                except Exception:
                    continue
        except dbus.DBusException as exc:
            logger.info('ListConnections failed (%s): %s', exc.get_dbus_name(), exc)
        return None

    def _update_saved_profile(self, conn_path, ssid_bytes, password, security):
        """Refresh a reused profile's secret + autoconnect before activation.

        A previous failed attempt may have left a saved profile with
        ``autoconnect=false`` and a stale/wrong PSK.  Reusing it verbatim would
        then fail authentication or fail to auto-reconnect after reboot, so the
        freshly-entered passphrase and the autoconnect preference are written
        back to the existing settings-connection instead of creating a duplicate.
        The PSK travels only inside the D-Bus settings payload, never argv/logs.
        """
        conn = self.bus.get_object(self.NM_BUS, conn_path)
        conn_iface = dbus.Interface(conn, self.CONN_IFACE)
        cfg = conn_iface.GetSettings()
        conn_s = cfg.get('connection')
        if conn_s is None:
            conn_s = dbus.Dictionary({}, signature='sv')
            cfg['connection'] = conn_s
        conn_s['id'] = dbus.String('Nuxel ' + self._display_ssid(ssid_bytes))
        conn_s['autoconnect'] = dbus.Boolean(True)
        wifi_s = cfg.get('802-11-wireless')
        if wifi_s is None:
            wifi_s = dbus.Dictionary({}, signature='sv')
            cfg['802-11-wireless'] = wifi_s
        wifi_s['ssid'] = dbus.ByteArray(ssid_bytes)
        wifi_s['mode'] = dbus.String('infrastructure')
        if security != 'open':
            wifi_s['security'] = dbus.String('802-11-wireless-security')
            sec = cfg.get('802-11-wireless-security')
            if sec is None:
                sec = dbus.Dictionary({}, signature='sv')
                cfg['802-11-wireless-security'] = sec
            sec['key-mgmt'] = dbus.String('sae' if security == 'wpa3' else 'wpa-psk')
            sec['psk'] = dbus.String(password)
        else:
            cfg.pop('802-11-wireless-security', None)
        conn_iface.Update(dbus.Dictionary(cfg, signature='sa{sv}'))

    def _build_profile(self, ssid_bytes, password, security):
        """Typed ``a{sa{sv}}`` connection profile with autoconnect enabled."""
        wifi_cfg = dbus.Dictionary({
            'ssid': dbus.ByteArray(ssid_bytes),
            'mode': dbus.String('infrastructure'),
        }, signature='sv')
        profile = {
            'connection': dbus.Dictionary({
                'id': dbus.String('Nuxel ' + self._display_ssid(ssid_bytes)),
                'type': dbus.String('802-11-wireless'),
                'autoconnect': dbus.Boolean(True),
                'autoconnect-priority': dbus.Int32(0),
            }, signature='sv'),
            '802-11-wireless': wifi_cfg,
            'ipv4': dbus.Dictionary({'method': dbus.String('auto')}, signature='sv'),
            'ipv6': dbus.Dictionary({'method': dbus.String('auto')}, signature='sv'),
        }
        if security != 'open':
            wifi_cfg['security'] = dbus.String('802-11-wireless-security')
            profile['802-11-wireless-security'] = dbus.Dictionary({
                'key-mgmt': dbus.String('sae' if security == 'wpa3' else 'wpa-psk'),
                'psk': dbus.String(password),
            }, signature='sv')
        return profile

    # ------------------------------------------------------------- public API

    def _interface_link_facts(self, interface):
        """Live link facts from the kernel for one interface.

        The Settings Wi-Fi panel and DevMgmt both show these; returning the
        kernel's own address list avoids a second, guessed copy of the IP.
        """
        facts = {"mac": "", "ipv4": [], "ipv6": [], "state": ""}
        try:
            with open("/sys/class/net/%s/address" % interface, encoding="utf-8") as fh:
                facts["mac"] = fh.read().strip()
        except OSError:
            pass
        try:
            with open("/sys/class/net/%s/operstate" % interface, encoding="utf-8") as fh:
                facts["state"] = fh.read().strip()
        except OSError:
            pass
        try:
            proc = subprocess.run(["ip", "-o", "addr", "show", "dev", interface],
                                  capture_output=True, text=True, timeout=3)
            if proc.returncode == 0:
                for line in proc.stdout.splitlines():
                    m = re.search(r"\binet6?\s+([0-9A-Fa-f:.]+)/(\d+)", line)
                    if not m:
                        continue
                    value = "%s/%s" % (m.group(1), m.group(2))
                    if " inet6 " in (" " + line + " "):
                        facts["ipv6"].append(value)
                    else:
                        facts["ipv4"].append(value)
        except (OSError, subprocess.SubprocessError):
            pass
        return facts

    def _active_connection_id(self, device_path):
        try:
            _, device_props = self._device(device_path)
            conn_path = device_props.Get(self.DEV_IFACE, 'ActiveConnection')
            if not conn_path or str(conn_path) == '/':
                return ''
            conn = self.bus.get_object(self.NM_BUS, conn_path)
            props = dbus.Interface(conn, self.PROPS)
            return str(props.Get('org.freedesktop.NetworkManager.Connection.Active', 'Id') or '')
        except Exception:
            return ''

    def get_status(self):
        if not self.connected and not self.connect():
            return {'available': False, 'connected': False,
                    'wifi_available': False, 'wifi_connected': False,
                    'wifi_state': 'unavailable', 'wifi_stage': 'unavailable',
                    'error': self.last_error or 'NetworkManager unavailable'}
        try:
            self._refresh_proxy()
            props = dbus.Interface(self.nm_proxy, self.PROPS)
            connectivity = props.Get(self.NM_IFACE, 'Connectivity')
            wifi_enabled = props.Get(self.NM_IFACE, 'WirelessEnabled')
            wifi_devices = []
            for device_path in self._wifi_devices():
                _, device_props = self._device(device_path)
                interface = str(device_props.Get(self.DEV_IFACE, 'Interface'))
                state = int(device_props.Get(self.DEV_IFACE, 'State'))
                if interface == 'wlan0':
                    wifi_enabled = wifi_enabled and device_props.Get(self.DEV_IFACE, 'Managed')
                link = self._interface_link_facts(interface)
                wifi_devices.append({
                    'interface': interface, 'state': state, 'path': device_path,
                    'mac': link['mac'], 'operstate': link['state'],
                    'ipv4': link['ipv4'], 'ipv6': link['ipv6'],
                    'ipv4_address': link['ipv4'][0] if link['ipv4'] else '',
                    'active_connection': self._active_connection_id(device_path),
                })
            active = [row for row in wifi_devices if row['state'] == 100]
            highest_state = max((row['state'] for row in wifi_devices), default=None)
            # Serving-AP signal for the status icon (real Strength, 0..100).
            active_link = self._wifi_active_link(active[0]['path']) if active else {
                'strength': None, 'frequency': None, 'bssid': '', 'ssid': ''}
            # Device state -> honest lifecycle stage (NM DeviceState values).
            # 30 disconnected, 40 prepare, 50 config, 60 need-auth,
            # 70 ip-config, 80 ip-check, 90 secondaries, 100 activated.
            if not wifi_enabled:
                wifi_state = 'disabled'
                wifi_stage = 'disabled'
            elif not wifi_devices:
                wifi_state = 'unavailable'
                wifi_stage = 'unavailable'
            elif active:
                wifi_state = 'internet' if int(connectivity) == 4 else 'connected'
                wifi_stage = 'online' if int(connectivity) == 4 else 'connected'
            elif highest_state == 10:
                wifi_state = 'unmanaged'
                wifi_stage = 'unmanaged'
            elif highest_state in (40, 50, 60):
                wifi_state = 'connecting'
                wifi_stage = 'associating'
            elif highest_state in (70, 80, 90):
                wifi_state = 'connecting'
                wifi_stage = 'ip'
            else:
                wifi_state = 'enabled_disconnected'
                wifi_stage = 'enabled_disconnected'
            return {
                'available': True,
                'connected': bool(active),
                'state': highest_state if highest_state is not None else 30,
                'connectivity': int(connectivity),
                'wifi_enabled': bool(wifi_enabled),
                'wifi_available': bool(wifi_devices),
                'wifi_connected': bool(active),
                'wifi_state': wifi_state,
                'wifi_stage': wifi_stage,
                # Serving link quality (0..100) so the bar can show bars/arcs.
                # None = unknown (not connected / AP strength unreadable).
                'wifi_strength': active_link.get('strength'),
                'wifi_frequency': active_link.get('frequency'),
                'wifi_bssid': active_link.get('bssid', ''),
                'wifi_ssid': active_link.get('ssid', ''),
                'wifi_devices': wifi_devices,
                'active_connection': next((d.get('active_connection') for d in wifi_devices
                                           if d.get('active_connection')), ''),
                'ipv4_addresses': [a for d in wifi_devices for a in d.get('ipv4', [])],
                'ipv6_addresses': [a for d in wifi_devices for a in d.get('ipv6', [])],
            }
        except Exception as e:
            return {'available': False, 'connected': False,
                    'wifi_available': False, 'wifi_connected': False,
                    'wifi_state': 'unavailable', 'wifi_stage': 'unavailable',
                    'error': str(e)}

    def set_wifi_enabled(self, enabled):
        """Set NM's real WirelessEnabled property and confirm its readback."""
        if not self.connected and not self.connect():
            return {'success': False, 'error': self.last_error or 'NetworkManager unavailable'}
        try:
            self._refresh_proxy()
            props = dbus.Interface(self.nm_proxy, self.PROPS)
            if os.path.exists('/sys/class/net/wlan0') and os.path.exists('/usr/libexec/nuxel/nuxel-hotspot'):
                path = dbus.Interface(self.nm_proxy, self.NM_IFACE).GetDeviceByIpIface('wlan0')
                _, station = self._device(path)
                station.Set(self.DEV_IFACE, 'Managed', dbus.Boolean(bool(enabled)))
            if enabled or not os.path.exists('/usr/libexec/nuxel/nuxel-hotspot'):
                props.Set(self.NM_IFACE, 'WirelessEnabled', dbus.Boolean(bool(enabled)))
            status = self.get_status()
            if not status.get('available'):
                return {'success': False, 'error': status.get('error', 'NetworkManager unavailable')}
            if bool(status.get('wifi_enabled')) != bool(enabled):
                return {'success': False, 'error': 'NetworkManager did not apply WirelessEnabled',
                        'wifi_enabled': bool(status.get('wifi_enabled'))}
            return {'success': True, 'wifi_enabled': bool(enabled),
                    'wifi_state': status.get('wifi_state')}
        except Exception as e:
            return {'success': False, 'error': str(e)}

    def scan_wifi(self):
        """Return real AP observations with verified identity metadata."""
        try:
            path, device, props = self._wifi_device()
            wireless = dbus.Interface(device, self.WIRELESS_IFACE)
            try:
                wireless.RequestScan(dbus.Dictionary({}, signature='sv'),
                                     timeout=self.SCAN_REQUEST_TIMEOUT_SECONDS)
            except dbus.DBusException as exc:
                logger.info('Wi-Fi scan request deferred after bounded wait: %s',
                            exc.get_dbus_name())
            results = []
            for ap in self._access_points(path):
                raw = ap['ssid_bytes']
                results.append({
                    'ssid': self._display_ssid(raw),
                    'ssid_hex': raw.hex(),
                    'strength': ap['strength'],
                    'security': self._security(ap['rsn'], ap['wpa'], ap['flags']),
                    'ap_path': ap['path'],
                    'bssid': ap['bssid'],
                    'frequency': ap['frequency'],
                    'device': path,
                })
            results.sort(key=lambda a: a['strength'], reverse=True)
            return {'success': True, 'networks': results, 'device': str(path)}
        except Exception as exc:
            return {'success': False, 'networks': [], 'error': str(exc)}

    def connect_wifi(self, ssid, password, security, ap_path=None, bssid=None,
                     device=None, ssid_hex=None):
        """Connect through NetworkManager D-Bus using a *verified* AP path.

        ``ap_path``/``bssid``/``device``/``ssid_hex`` are caller hints and are
        never trusted blindly: the target AP must still be listed on the same
        Wi-Fi device and its SSID bytes must match.  A stale AP triggers a
        bounded re-scan; if it is genuinely gone the caller gets a human
        readable ``stale_scan`` error.  PSKs never reach argv or logs.
        """
        try:
            if not isinstance(ssid, str) or '\x00' in ssid:
                return {'success': False, 'error': 'SSID must not contain NUL'}
            ssid_bytes = self._ssid_bytes(ssid, ssid_hex)
            if not 1 <= len(ssid_bytes) <= 32:
                return {'success': False, 'error': 'SSID must contain 1-32 bytes'}
            if security not in ('wpa2', 'wpa3', 'open'):
                return {'success': False, 'error': 'Unsupported security type; WEP and enterprise/EAP are not supported'}
            if security != 'open' and (not isinstance(password, str) or not 8 <= len(password) <= 63):
                return {'success': False, 'error': 'Passphrase must contain 8-63 characters'}

            device_path = self._select_device(device)
            ap, _ = self._resolve_ap(device_path, ssid_bytes, ap_path, bssid)
            if ap is None:
                ap = self._bounded_rescan(device_path, ssid_bytes, ap_path, bssid)
            if ap is None:
                return {'success': False, 'error': 'stale_scan',
                        'detail': 'The selected access point is no longer in the scan list; rescan and retry.'}

            nm_iface = dbus.Interface(self.nm_proxy, self.NM_IFACE)

            existing = self._find_saved_connection(ssid_bytes)
            if existing:
                # Reuse the saved profile (no duplicate), but refresh its secret
                # and autoconnect first so a corrected password persists and the
                # network auto-reconnects after reboot.  ActivateConnection's
                # specific_object may be the AP path or, when unresolvable, '/'.
                self._update_saved_profile(existing, ssid_bytes, password, security)
                try:
                    nm_iface.ActivateConnection(dbus.ObjectPath(existing),
                                                dbus.ObjectPath(device_path),
                                                dbus.ObjectPath(ap['path']))
                except dbus.DBusException:
                    nm_iface.ActivateConnection(dbus.ObjectPath(existing),
                                                dbus.ObjectPath(device_path),
                                                dbus.ObjectPath('/'))
                return {'success': True, 'state': 'connecting', 'stage': 'associating',
                        'ssid': ssid, 'reused': True, 'connection': existing,
                        'ap_path': ap['path'], 'device': device_path}

            profile = self._build_profile(ssid_bytes, password, security)
            settings_path, active_path = nm_iface.AddAndActivateConnection(
                dbus.Dictionary(profile, signature='sa{sv}'),
                dbus.ObjectPath(device_path),
                dbus.ObjectPath(ap['path']))
            # Activation is asynchronous; the caller polls get_status for the
            # honest lifecycle (associating -> ip -> online).
            return {'success': True, 'state': 'connecting', 'stage': 'associating',
                    'ssid': ssid, 'connection': str(settings_path),
                    'active': str(active_path), 'ap_path': ap['path'],
                    'device': device_path}
        except dbus.DBusException as exc:
            logger.warning('Wi-Fi activation failed (%s)', exc.get_dbus_name())
            return {'success': False, 'error': self._friendly_error(exc),
                    'error_code': exc.get_dbus_name(),
                    'stage': 'failed'}
        except Exception as exc:
            logger.warning('Wi-Fi activation failed (%s)', type(exc).__name__)
            return {'success': False, 'error': self._redact(str(exc), password),
                    'stage': 'failed'}

    def disconnect_wifi(self):
        try:
            path, device, props = self._wifi_device()
            dbus.Interface(device, self.DEV_IFACE).Disconnect()
            return {'success': True, 'state': 'disconnected'}
        except Exception as exc:
            return {'success': False, 'error': str(exc)}

    def forget_wifi(self, ssid=None, ssid_hex=None, connection_path=None):
        """Delete a saved profile (explicit Forget), never the active radio."""
        try:
            target = None
            if connection_path:
                target = connection_path
            else:
                ssid_bytes = self._ssid_bytes(ssid, ssid_hex)
                if ssid_bytes:
                    target = self._find_saved_connection(ssid_bytes)
            if not target:
                return {'success': False, 'error': 'No matching saved network'}
            conn = self.bus.get_object(self.NM_BUS, target)
            dbus.Interface(conn, self.CONN_IFACE).Delete()
            return {'success': True, 'connection': target}
        except dbus.DBusException as exc:
            return {'success': False, 'error': self._friendly_error(exc),
                    'error_code': exc.get_dbus_name()}
        except Exception as exc:
            return {'success': False, 'error': str(exc)}

    def saved_wifi(self):
        """List saved Wi-Fi profiles (SSID, autoconnect, active state)."""
        try:
            self._refresh_proxy()
            mgr = dbus.Interface(self.nm_proxy, self.NM_IFACE)
            # Resolve which settings-connection path is currently active on a
            # Wi-Fi device, so the "connected" marker is real NM state.
            active_conn_paths = set()
            for dev_path in mgr.GetDevices():
                if self._device_type(dev_path) != 2:
                    continue
                _, dp = self._device(dev_path)
                try:
                    ac = str(dp.Get(self.DEV_IFACE, 'ActiveConnection'))
                except Exception:
                    ac = '/'
                if not ac or ac == '/':
                    continue
                try:
                    acobj = self.bus.get_object(self.NM_BUS, ac)
                    acprops = dbus.Interface(acobj, self.PROPS)
                    active_conn_paths.add(str(acprops.Get(
                        'org.freedesktop.NetworkManager.Connection.Active', 'Connection')))
                except Exception:
                    continue
            settings = dbus.Interface(
                self.bus.get_object(self.NM_BUS, self.SETTINGS_PATH),
                self.SETTINGS_IFACE)
            out = []
            for conn_path in settings.ListConnections():
                try:
                    conn = self.bus.get_object(self.NM_BUS, conn_path)
                    conn_iface = dbus.Interface(conn, self.CONN_IFACE)
                    cfg = conn_iface.GetSettings()
                    conn_type = str((cfg.get('connection') or {}).get('type', ''))
                    if conn_type != '802-11-wireless':
                        continue
                    wifi = cfg.get('802-11-wireless') or {}
                    raw = bytes(wifi.get('ssid', b''))
                    conn_id = str((cfg.get('connection') or {}).get('id', ''))
                    autoconnect = bool((cfg.get('connection') or {}).get('autoconnect', False))
                    security = 'open'
                    sec = cfg.get('802-11-wireless-security') or {}
                    if sec.get('key-mgmt') == 'sae':
                        security = 'wpa3'
                    elif sec.get('key-mgmt'):
                        security = 'wpa2'
                    out.append({'ssid': self._display_ssid(raw), 'ssid_hex': raw.hex(),
                                'id': conn_id, 'connection': str(conn_path),
                                'autoconnect': autoconnect, 'security': security,
                                'connected': str(conn_path) in active_conn_paths})
                except dbus.DBusException:
                    continue
            return {'success': True, 'networks': out}
        except dbus.DBusException as exc:
            return {'success': False, 'error': self._friendly_error(exc),
                    'error_code': exc.get_dbus_name()}
        except Exception as exc:
            return {'success': False, 'error': str(exc)}

class GeoClueConnector:
    """Bounded GeoClue2 client with the required per-UID agent.

    Version-specific API note (GeoClue 2.8.2): ``DesktopId`` and
    ``RequestedAccuracyLevel`` are read/write properties (Properties.Set) and
    the fix is exposed through the read-only ``Location`` property.  There is
    no ``GetLocation`` method.  Calls here stay bounded so a wedged provider
    cannot stall Quick Settings.
    """

    BUS = 'org.freedesktop.GeoClue2'
    MANAGER_PATH = '/org/freedesktop/GeoClue2/Manager'
    DESKTOP_ID = 'org.nuxel.Bridge'
    DBUS_TIMEOUT = float(os.environ.get('NUXEL_GEOCLUE_TIMEOUT', '3.0'))
    CONNECT_TIMEOUT = float(os.environ.get('NUXEL_GEOCLUE_CONNECT_TIMEOUT', '12.0'))
    RETRY_SECONDS = float(os.environ.get('NUXEL_GEOCLUE_RETRY', '20.0'))
    REQUESTED_ACCURACY = int(os.environ.get('NUXEL_GEOCLUE_ACCURACY', '6'))
    SERVICE_FILE = '/usr/share/dbus-1/system-services/org.freedesktop.GeoClue2.service'

    def __init__(self):
        self.bus = None
        self.client = None
        self.client_path = None
        self.client_iface = None
        self.client_props = None
        self.agent = None
        self.connected = False
        self.present = False
        self.last_error = None
        self.last_attempt = 0.0
        self.acquiring = False
        self.acquire_started_at = None
        self.source = None
        self.source_detail = None

    @classmethod
    def service_installed(cls):
        return os.path.exists(cls.SERVICE_FILE)

    def _policy_doc(self):
        try:
            with open(os.environ.get("NUXEL_LOCATION_POLICY",
                                     "/var/lib/nuxel/permissions/location-policy.json")) as fh:
                doc = json.load(fh)
            if isinstance(doc, dict):
                return doc
        except (OSError, ValueError):
            pass
        return {}

    def _apply_source_config(self):
        """Ask the root reconciliation boundary to enforce source switches.

        The installed GeoClue config is root-owned and the bridge is
        unprivileged, so this method never writes /etc itself.  It invokes
        the bounded root helper (and, for live policy changes, systemd's
        path unit triggers the same helper as root).  Success is only
        reported when the effective on-disk GeoClue config matches the
        persisted policy -- read back, not assumed.
        """
        doc = self._policy_doc()
        path = os.environ.get("NUXEL_GEOCLUE_CONF", "/etc/geoclue/geoclue.conf")
        helper = os.environ.get("NUXEL_GEOCLUE_SOURCE_HELPER",
                                "/usr/lib/nuxel/nuxel-bridge/nuxel-geoclue-source-config")
        want_network = (doc.get("enabled") is True and
                        doc.get("network_enabled", doc.get("internet_location", doc.get("enabled"))) is True)
        if not os.path.exists(path):
            return False, "geoclue.conf absent"
        # Read-only check; systemd path unit is the only runtime writer.
        # Never try to modify /etc or restart GeoClue from the bridge.
        try:
            r = subprocess.run([helper, "--check"], capture_output=True, text=True, timeout=2)
            detail = (r.stdout or r.stderr or "").strip()[:300]
            helper_ok = (r.returncode == 0)
        except (OSError, subprocess.SubprocessError) as exc:
            detail = str(exc)[:300]
            helper_ok = False
        # Both independent on-disk readback and the check-only helper must
        # agree. This is CONFIGURATION confirmation, not evidence that a
        # running daemon has reloaded or that direct clients were revoked.
        effective = self._geoclue_network_effective(path)
        enforced = (helper_ok and effective is not None and effective == want_network)
        return enforced, ("network=%s effective=%s helper_ok=%s %s" %
                          ("on" if want_network else "off", effective,
                           helper_ok, detail)).strip()[:400]

    @staticmethod
    def _geoclue_network_effective(path):
        """Read [ip]/[wifi] enable from geoclue.conf without modifying it."""
        try:
            with open(path, encoding="utf-8") as fh:
                lines = fh.readlines()
        except (OSError, UnicodeError):
            return None
        seen, section = {}, None
        for line in lines:
            stripped = line.strip()
            if stripped.startswith("[") and stripped.endswith("]"):
                section = stripped[1:-1].strip().lower()
            elif section in ("ip", "wifi") and "=" in line and not stripped.startswith("#"):
                key, value = line.split("=", 1)
                if key.strip().lower() == "enable":
                    normalized = value.strip().lower()
                    if section in seen or normalized not in ("true", "false"):
                        return None
                    seen[section] = normalized == "true"
        if set(seen) != {"ip", "wifi"} or seen["ip"] != seen["wifi"]:
            return None
        return seen["ip"]

    def _call(self, iface, method, *args, timeout=None):
        return getattr(iface, method)(*args, timeout=timeout or self.DBUS_TIMEOUT)

    def connect(self, force=False):
        now = time.time()
        if self.connected:
            return True
        if not force and self.last_error and (now - self.last_attempt) < self.RETRY_SECONDS:
            return False
        self.last_attempt = now
        try:
            self.bus = dbus.SystemBus()
            geo_obj = self.bus.get_object(self.BUS, self.MANAGER_PATH, follow_name_owner_changes=True)
            manager = dbus.Interface(geo_obj, 'org.freedesktop.GeoClue2.Manager')
            # The agent is a separate process running as this same UID
            # (nuxel-geoclue-agent.service).  It must NOT live in this
            # single-threaded bridge loop: GeoClue calls back into the agent
            # while GetClient is still blocked.
            client_path = self._call(manager, 'GetClient',
                                     timeout=max(self.DBUS_TIMEOUT, self.CONNECT_TIMEOUT))
            self.client = self.bus.get_object(self.BUS, client_path, follow_name_owner_changes=True)
            self.client_path = str(client_path)
            self.client_iface = dbus.Interface(self.client, 'org.freedesktop.GeoClue2.Client')
            self.client_props = dbus.Interface(self.client, dbus.PROPERTIES_IFACE)
            # These are properties in GeoClue >= 2.5, not methods.
            self._call(self.client_props, 'Set', 'org.freedesktop.GeoClue2.Client',
                       'DesktopId', dbus.String(self.DESKTOP_ID))
            self._call(self.client_props, 'Set', 'org.freedesktop.GeoClue2.Client',
                       'RequestedAccuracyLevel', dbus.UInt32(self.REQUESTED_ACCURACY))
            self.connected = True
            self.present = True
            self.last_error = None
            logger.info('GeoClue connected client=%s accuracy=%s',
                        client_path, self.REQUESTED_ACCURACY)
            return True
        except Exception as exc:
            self.connected = False
            self.client_iface = None
            self.client_props = None
            self.last_error = str(exc)
            logger.warning('GeoClue connect failed: %s', exc)
            return False

    def start_acquisition(self):
        """Ask GeoClue to start locating.  Returns (ok, error), never a fix."""
        policy_doc = self._policy_doc()
        if policy_doc.get("enabled") and policy_doc.get("gnss_enabled") is False \
                and policy_doc.get("network_enabled") is False:
            return False, "NO_ENABLED_LOCATION_SOURCE"
        if not self.connected and not self.connect(force=True):
            return False, self.last_error or 'GeoClue not connected'
        try:
            self._call(self.client_iface, 'Start')
            self.acquiring = True
            self.acquire_started_at = time.time()
            return True, None
        except Exception as exc:
            # GeoClue may have exited/restarted since GetClient (its idle
            # auto-stop and D-Bus activation are normal).  Drop the stale
            # client and retry exactly once on a fresh connection.
            logger.info('GeoClue Start failed (%s); reconnecting once', exc)
            self._reset_client()
            if not self.connect(force=True):
                return False, self.last_error or str(exc)
            try:
                self._call(self.client_iface, 'Start')
                self.acquiring = True
                self.acquire_started_at = time.time()
                return True, None
            except Exception as exc2:
                self._reset_client()
                self.last_error = str(exc2)
                return False, str(exc2)

    def _reset_client(self):
        self.client = None
        self.client_path = None
        self.client_iface = None
        self.client_props = None
        self.connected = False
        self.acquiring = False
        self.acquire_started_at = None

    def stop_acquisition(self):
        try:
            if self.client_iface is not None:
                self._call(self.client_iface, 'Stop')
        except Exception as exc:
            logger.info('GeoClue Stop: %s', exc)
        finally:
            self.acquiring = False
            self.acquire_started_at = None

    def disconnect(self):
        """Release the GeoClue client object so an idle provider can stop."""
        try:
            if self.client_path and self.bus is not None:
                manager = dbus.Interface(
                    self.bus.get_object(self.BUS, self.MANAGER_PATH, follow_name_owner_changes=True),
                    'org.freedesktop.GeoClue2.Manager')
                self._call(manager, 'DeleteClient', self.client_path)
        except Exception as exc:
            logger.info('GeoClue DeleteClient: %s', exc)
        finally:
            self.client = None
            self.client_path = None
            self.client_iface = None
            self.client_props = None
            self.connected = False
            self.acquiring = False
            self.acquire_started_at = None

    @staticmethod
    def _classify_source(description):
        """Map GeoClue's free-text Description to an honest source enum.

        GeoClue 2.8 has no machine-readable source property.  We only claim
        GNSS when the backend actually says GPS/GNSS; anything that looks like
        Wi-Fi or GeoIP is labelled network, and an unrecognised backend stays
        ``geoclue_unknown`` instead of being promoted to satellite GPS.
        """
        text = str(description or '').strip().lower()
        # A mixed/ambiguous description must not promote a network fix to GNSS.
        if any(k in text for k in ('wifi', 'wi-fi', 'wlan', 'access point')):
            return 'network_wifi', 'network'
        if any(k in text for k in ('geoip', 'geo-ip', 'ip address', 'ichnaea')) or text == 'ip':
            return 'network_ip', 'network'
        if any(k in text for k in ('network', 'cellular', 'cell tower', 'mobile tower')):
            return 'network_unknown', 'network'
        # GeoClue free text is not trusted proof of receiver origin. The
        # production configuration currently enables only network sources.
        # A future native provider must supply explicit, validated provenance.
        if any(k in text for k in ('gps', 'gnss', 'satellite')):
            return 'geoclue_unknown', 'unknown'
        if text:
            return 'geoclue_unknown', 'unknown'
        return 'geoclue_unknown', 'unknown'

    def get_location(self):
        """Read the provider's current location, bounded by DBUS_TIMEOUT.

        ``timestamp`` is GeoClue's own Location.Timestamp when available.  The
        caller must not substitute the poll time for a missing provider time.
        """
        if not self.connected and not self.connect():
            return {'success': False, 'error': self.last_error or 'GeoClue not connected',
                    'error_code': 'PROVIDER_UNAVAILABLE'}
        try:
            location_path = self._call(self.client_props, 'Get',
                                       'org.freedesktop.GeoClue2.Client', 'Location')
            if not location_path or str(location_path) == '/':
                return {'success': False, 'error': 'No location available',
                        'error_code': 'NO_FIX'}
            loc_obj = self.bus.get_object(self.BUS, location_path, follow_name_owner_changes=True)
            loc_props = dbus.Interface(loc_obj, dbus.PROPERTIES_IFACE)
            props = self._call(loc_props, 'GetAll', 'org.freedesktop.GeoClue2.Location')
            lat = props.get('Latitude')
            lon = props.get('Longitude')
            if lat is None or lon is None:
                return {'success': False, 'error': 'Provider returned no coordinates',
                        'error_code': 'NO_FIX'}
            timestamp = props.get('Timestamp')
            # GeoClue Timestamp is (seconds, microseconds); older versions used
            # a plain double.  Preserve the provider value in either form.
            try:
                if isinstance(timestamp, (tuple, list)) and len(timestamp) >= 2:
                    timestamp = float(timestamp[0]) + float(timestamp[1]) / 1e6
                else:
                    timestamp = float(timestamp) if timestamp is not None else None
            except (TypeError, ValueError):
                timestamp = None
            accuracy = props.get('Accuracy')
            try:
                accuracy = float(accuracy) if accuracy is not None else None
            except (TypeError, ValueError):
                accuracy = None
            if accuracy is not None and (not math.isfinite(accuracy) or accuracy < 0):
                accuracy = None
            description = str(props.get('Description') or '')
            source, kind = self._classify_source(description)
            self.source = source
            self.source_detail = description or None
            self.last_error = None
            return {
                'success': True,
                'latitude': float(lat),
                'longitude': float(lon),
                'accuracy': accuracy,
                'altitude': float(props.get('Altitude')) if props.get('Altitude') is not None else None,
                'timestamp': timestamp,
                'observed_at': time.time(),
                'source': source,
                'source_detail': description or None,
                'kind': kind,
                'gnss': source == 'gnss',
            }
        except Exception as exc:
            self.last_error = str(exc)
            self._reset_client()
            return {'success': False, 'error': str(exc), 'error_code': 'PROVIDER_ERROR'}


class BluetoothConnector:
    """Authoritative Bluetooth status/toggle over rfkill + BlueZ + kernel.

    The bridge runs as the nuxel-bridge user, so SET operations that need root
    (rfkill unblock, BlueZ Adapter1.Powered writes) are attempted and the
    ACTUAL result is read back; nothing is faked.  On the S10+ there is no hci0
    (CONFIG_BT_BCM43XX=y but the controller never registers), so the tile must
    report that concrete blocker, never a generic 'unavailable in this build'.
    """

    BLUEZ_BUS = 'org.bluez'
    ADAPTER_IFACE = 'org.bluez.Adapter1'

    def __init__(self):
        self.bus = None

    def _connect(self):
        if self.bus is not None:
            return self.bus
        try:
            self.bus = dbus.SystemBus()
        except Exception:
            self.bus = None
        return self.bus

    # ---- kernel/rfkill evidence (read-only, world-readable) ---------------
    def _rfkill(self):
        out = {'present': False, 'soft_blocked': None, 'hard_blocked': None,
               'names': []}
        try:
            names = sorted(os.listdir('/sys/class/rfkill'))
        except OSError:
            return out
        for name in names:
            base = '/sys/class/rfkill/' + name
            try:
                with open(base + '/type') as f:
                    typ = f.read().strip().lower()
            except OSError:
                continue
            if typ != 'bluetooth':
                continue
            out['present'] = True
            try:
                with open(base + '/name') as f:
                    out['names'].append(f.read().strip())
            except OSError:
                pass
            for key, attr in (('soft_blocked', 'soft'), ('hard_blocked', 'hard')):
                try:
                    with open(base + '/' + attr) as f:
                        out[key] = int(f.read().strip()) == 1
                except (OSError, ValueError):
                    pass
        return out

    def _hci_devices(self):
        try:
            names = [n for n in os.listdir('/sys/class/bluetooth')
                     if n.startswith('hci')]
        except OSError:
            return []
        return sorted(names)

    def _kernel_config(self):
        """Return the running kernel config text, or '' when it is unavailable."""
        try:
            import gzip
            with gzip.open('/proc/config.gz', 'rb') as f:
                return f.read().decode('utf-8', 'replace')
        except Exception:
            return ''

    def _kernel_bt_driver(self):
        """Best-effort: which BT driver does the running kernel carry?"""
        cfg = self._kernel_config()
        if not cfg:
            return 'unknown'
        for k in ('CONFIG_BT_HCIUART', 'CONFIG_BT_HCIBTUSB',
                  'CONFIG_BT_HCIBTSDIO', 'CONFIG_BT_BCM43XX'):
            if k + '=y' in cfg:
                return k.split('_', 2)[-1].lower()
        return 'none'

    def _kernel_hci_transport(self):
        """True/False when the config is readable, None when it is not.

        ``CONFIG_BT_BCM43XX`` is only the Samsung power/rfkill driver; it does
        not create an HCI transport.  Without ``CONFIG_BT_HCIUART`` (or a USB
        transport) the controller can be powered but can never register hci0.
        The verified S10+ image builds HCIUART/H4 and starts ``btattach``, so
        ``hci0`` registers; a false value here still names the exact blocker.
        """
        cfg = self._kernel_config()
        if not cfg:
            return None
        return any(k + '=y' in cfg for k in
                   ('CONFIG_BT_HCIUART', 'CONFIG_BT_HCIBTUSB',
                    'CONFIG_BT_HCIBTSDIO'))

    def _firmware_status(self):
        """Check the BCM43xx HCD firmware candidates (read-only).

        The S10+ uses ``CONFIG_BT_BCM43XX=y`` (platform driver bcm43xx_bluetooth)
        and its HCD blob is the Samsung vendor file.  A missing blob is the
        concrete reason the controller powers on but never registers hci0.
        """
        candidates = ('bcm4375B1_semco.hcd', 'BCM4375B1.hcd', 'bcm4375b1.hcd',
                      'BCM4375.hcd', 'bcm4375.hcd')
        dirs = ('/lib/firmware/brcm', '/lib/firmware', '/usr/lib/firmware/brcm',
                '/usr/lib/firmware', '/vendor/firmware')
        found = []
        checked = []
        for d in dirs:
            for c in candidates:
                path = os.path.join(d, c)
                checked.append(path)
                if os.path.isfile(path):
                    found.append(path)
        return {'present': bool(found), 'found': found, 'checked': checked,
                'hcd_candidates': candidates}

    # ---- BlueZ D-Bus evidence --------------------------------------------
    def _bluez_adapters(self):
        bus = self._connect()
        if bus is None:
            return []
        try:
            mgr = dbus.Interface(
                bus.get_object(self.BLUEZ_BUS, '/'),
                'org.freedesktop.DBus.ObjectManager')
            managed = mgr.GetManagedObjects()
        except Exception:
            return []
        adapters = []
        for obj_path, ifaces in managed.items():
            if self.ADAPTER_IFACE not in ifaces:
                continue
            props = ifaces[self.ADAPTER_IFACE]
            adapters.append({
                'path': str(obj_path),
                'address': str(props.get('Address', '')),
                'name': str(props.get('Name', '')),
                'powered': bool(props.get('Powered', False)),
                'discovering': bool(props.get('Discovering', False)),
            })
        return adapters

    def get_status(self):
        rfkill = self._rfkill()
        hci = self._hci_devices()
        # Reading the persisted owner choice also keeps a default-OFF status
        # poll from D-Bus-activating BlueZ (which made bluetooth.service look
        # enabled after every boot even though the radio was off).  When the
        # HCI transport is detached and the desired state is OFF there is no
        # adapter to ask about.
        desired = None
        try:
            import interface_state
            desired = interface_state.get('bluetooth')
        except Exception:
            desired = None
        adapters = self._bluez_adapters() if (hci or desired is not False) else []
        driver = self._kernel_bt_driver()
        hci_transport = self._kernel_hci_transport()

        adapter_present = bool(hci) or bool(adapters)
        powered = None
        discovering = None
        if adapters:
            powered = any(a['powered'] for a in adapters)
            discovering = any(a['discovering'] for a in adapters)

        if rfkill['hard_blocked']:
            state = 'hardware_blocked'
        elif not adapter_present:
            state = 'off' if desired is False else 'service_unavailable'
        elif powered is True:
            state = 'on'
        elif powered is False:
            state = 'off'
        else:
            state = 'unsupported'

        firmware = self._firmware_status()

        detail = []
        if not adapter_present and desired is False:
            detail.append('Bluetooth OFF (persisted owner choice); HCI transport not attached')
        elif not adapter_present:
            detail.append('no hci0 registered (no BlueZ adapter)')
        if driver in ('none', 'unknown'):
            detail.append('kernel BT controller driver: ' + driver)
        elif adapter_present is False:
            detail.append('kernel BT controller driver: ' + driver)
        if hci_transport is False:
            detail.append('kernel HCI transport missing: CONFIG_BT_HCIUART is not set '
                          '(bcm43xx_bluetooth is power/rfkill only)')
        if rfkill['present'] and rfkill['soft_blocked']:
            detail.append('rfkill soft-blocked')
        if not adapter_present and not firmware['present']:
            detail.append('BCM43xx HCD firmware missing (%s)' %
                          ', '.join(firmware['hcd_candidates'][:2]) +
                          ('…' if len(firmware['hcd_candidates']) > 2 else ''))

        # A distinct, machine-readable blocker string for the UI.  Kernel
        # transport is checked before firmware: a blob cannot create hci0 when
        # no HCI UART/USB transport driver is built in.
        blocker = None
        if rfkill['hard_blocked']:
            blocker = 'RFKILL_HARD_BLOCKED'
        elif not adapter_present and desired is False:
            blocker = None
        elif not adapter_present and hci_transport is False:
            blocker = 'BLOCKED_KERNEL'
        elif not adapter_present and not firmware['present']:
            blocker = 'BLOCKED_FIRMWARE'
        elif not adapter_present:
            blocker = 'BLOCKED_TRANSPORT'
        elif not powered:
            blocker = 'ADAPTER_OFF'
        else:
            blocker = None

        return {
            'success': True,
            'state': state,
            'desired_powered': desired,
            'adapter_present': adapter_present,
            'powered': powered,
            'discovering': discovering,
            'rfkill_present': rfkill['present'],
            'rfkill_soft_blocked': rfkill['soft_blocked'],
            'rfkill_hard_blocked': rfkill['hard_blocked'],
            'rfkill_names': rfkill['names'],
            'hci_devices': hci,
            'kernel_bt_driver': driver,
            'kernel_hci_transport': hci_transport,
            'adapters': adapters,
            'adapter_address': adapters[0]['address'] if adapters else None,
            'adapter_name': adapters[0]['name'] if adapters else None,
            'firmware_present': firmware['present'],
            'firmware_found': firmware['found'],
            'blocker': blocker,
            'detail': '; '.join(detail) if detail else None,
            'timestamp': time.time(),
        }

    def set_powered(self, enabled):
        enabled = bool(enabled)
        st = self.get_status()

        # Best-effort rfkill unblock/reblock even when no adapter is present.
        # The bridge unit runs as nuxel-bridge with /sys read-only, so this
        # usually cannot write; the root HTTP bridge owns the real rfkill write.
        # It is still attempted here so a direct D-Bus caller is not lied to.
        if enabled:
            try:
                with open('/sys/class/rfkill/rfkill0/soft', 'w') as f:
                    f.write('0')
            except (OSError, PermissionError):
                pass
        else:
            try:
                with open('/sys/class/rfkill/rfkill0/soft', 'w') as f:
                    f.write('1')
            except (OSError, PermissionError):
                pass

        if not st['adapter_present']:
            st = self.get_status()
            st['success'] = False
            st['requested'] = enabled
            st['error'] = 'NO_ADAPTER'
            st['error_detail'] = (st.get('detail') or
                                  'no hci0 registered (no BlueZ adapter)')
            st['blocker'] = st.get('blocker') or 'BLOCKED_TRANSPORT'
            st['powered'] = None
            return st
        # Attempt BlueZ Adapter1.Powered write on every available adapter and
        # READ BACK the actual value (the D-Bus policy only authorises root to
        # write Properties, so a non-root denial is reported, not masked).
        bus = self._connect()
        applied = False
        err = None
        for adapter in st.get('adapters', []):
            try:
                obj = bus.get_object(self.BLUEZ_BUS, adapter['path'])
                props = dbus.Interface(obj, 'org.freedesktop.DBus.Properties')
                props.Set(self.ADAPTER_IFACE, 'Powered', dbus.Boolean(enabled))
                applied = True
            except Exception as exc:
                err = str(exc)
        # Unblock rfkill soft-block when enabling (best effort; needs root).
        if enabled and st.get('rfkill_soft_blocked'):
            try:
                with open('/sys/class/rfkill/rfkill0/soft', 'w') as f:
                    f.write('0')
            except (OSError, PermissionError):
                pass
        readback = self.get_status()
        readback['requested'] = enabled
        readback['success'] = (readback['powered'] == enabled)
        if not readback['success']:
            readback['error'] = err or ('adapter did not confirm Powered=%s' % enabled)
        # Direct D-Bus callers use this path.  The root HTTP bridge also writes
        # the same document; a non-root bridge may fail here, and that is
        # reported instead of turning a successful radio change into a lie.
        if readback['success']:
            try:
                import interface_state
                interface_state.set_desired('bluetooth', enabled,
                                            source='bridge.BluetoothConnector')
                readback['persisted'] = True
            except Exception as exc:  # noqa: BLE001
                readback['persisted'] = False
                readback['persist_error'] = str(exc)
        return readback


class LocationConnector:
    """Canonical location policy and provider state with honest fix reporting.

    The state machine is deliberately explicit:

        unavailable  no provider/hardware path can answer (or the provider is
                     installed but not responsive)
        disabled     the persistent global privacy/provider switch is off
        searching    acquisition was requested from a ready provider and no
                     fix has arrived yet
        no_fix       provider is ready but has no valid current or recent fix
        stale        a real previous fix exists but is older than the documented
                     freshness window
        fixed        a real provider fix within the freshness window
        error        the provider failed and reported a meaningful error

    A coordinate is only exposed when it came from the provider.  Geocoding,
    manual map coordinates and saved pins never enter this object.
    """

    POLICY_PATH = os.environ.get('NUXEL_LOCATION_POLICY',
                                 '/var/lib/nuxel/permissions/location-policy.json')
    FRESH_SECONDS = float(os.environ.get('NUXEL_LOCATION_FRESH_SECONDS', '60'))
    STALE_SECONDS = float(os.environ.get('NUXEL_LOCATION_STALE_SECONDS', '600'))
    SEARCH_WINDOW_SECONDS = float(os.environ.get('NUXEL_LOCATION_SEARCH_WINDOW', '600'))
    CLIENT_LEASE_SECONDS = float(os.environ.get('NUXEL_LOCATION_LEASE_SECONDS', '600'))

    def __init__(self):
        self.geoclue = None  # set by NuxelBridgeService after connect()
        self._last_fix = None
        self._last_error = None
        self._acquisition_started_at = None
        # app_id -> {'count': int, 'expires': float}.  A location request is a
        # lease, not a permanent subscription; the provider stops when the last
        # lease expires or releases.
        self._leases = {}

    @staticmethod
    def _policy_defaults():
        """Return a privacy-safe policy document.

        ``enabled`` is the existing master switch.  The three source controls
        are independent and default to OFF for GNSS/assistance; internet
        location preserves the historical network-location default only when
        explicitly enabled in an existing document.
        """
        return {
            'enabled': False,
            'gnss_enabled': False,
            'network_enabled': False,
            'assistance_enabled': False,
        }

    def _read_policy_doc(self):
        try:
            with open(self.POLICY_PATH) as f:
                raw = json.load(f)
        except (OSError, ValueError):
            raw = {}
        doc = self._policy_defaults()
        if isinstance(raw, dict):
            doc['enabled'] = raw.get('enabled', False) is True
            # Older documents had only the master switch and implicitly used
            # GeoClue's network sources.  Preserve that user's network setting
            # on migration while keeping GNSS explicitly opt-in and fail-closed.
            doc['network_enabled'] = raw.get(
                'network_enabled', raw.get('internet_location', doc['enabled'])) is True
            doc['gnss_enabled'] = raw.get('gnss_enabled', False) is True
            doc['assistance_enabled'] = raw.get('assistance_enabled', False) is True
            doc['updated'] = raw.get('updated', 0)
        elif raw is True:
            doc['enabled'] = True
            doc['network_enabled'] = True
        return doc

    def _read_policy(self):
        return bool(self._read_policy_doc().get('enabled', False))

    def _raw_policy_has_source_keys(self):
        """True when the persisted document declares any independent source.

        Documents written before the independent source controls only contain
        ``enabled`` (the historical master switch).  A legacy master-on means
        "internet location" (GeoClue IP/Wi-Fi), so only that legacy shape may
        gain ``network_enabled`` when the master switch is turned on.  Once a
        document carries explicit source keys, changing the master never
        rewrites a source preference.
        """
        try:
            with open(self.POLICY_PATH) as f:
                raw = json.load(f)
        except (OSError, ValueError):
            return False
        if not isinstance(raw, dict):
            return False
        return any(k in raw for k in (
            'gnss_enabled', 'network_enabled', 'internet_location',
            'assistance_enabled'))

    def _write_policy(self, enabled):
        legacy_master = not self._raw_policy_has_source_keys()
        doc = self._read_policy_doc()
        doc['enabled'] = bool(enabled)
        if enabled and legacy_master:
            # Historical master-only toggle: the master switch implied the
            # internet (GeoClue) source.  Keep that user's network location
            # working and leave GNSS/assistance explicitly opt-in.
            doc['network_enabled'] = True
        return self._write_policy_doc(doc)

    def _write_policy_doc(self, doc):
        os.makedirs(os.path.dirname(self.POLICY_PATH), exist_ok=True)
        out = self._policy_defaults()
        if isinstance(doc, dict):
            for key in out:
                if key in doc:
                    out[key] = bool(doc[key])
            if 'updated' in doc:
                out['updated'] = doc['updated']
        out['updated'] = time.time()
        tmp = self.POLICY_PATH + '.tmp'
        with open(tmp, 'w') as f:
            json.dump(out, f, sort_keys=True)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, self.POLICY_PATH)
        return out

    def _source_mode(self, doc=None):
        doc = self._read_policy_doc() if doc is None else doc
        if not doc.get('enabled'):
            return 'disabled'
        gnss = bool(doc.get('gnss_enabled'))
        network = bool(doc.get('network_enabled'))
        if gnss and network:
            return 'gnss_network'
        if gnss:
            return 'gnss_only'
        if network:
            return 'network_only'
        return 'no_source'

    def _source_allowed(self, source, kind, doc=None):
        """Enforce independent source switches before a provider result is used."""
        doc = self._read_policy_doc() if doc is None else doc
        src = str(source or '').lower()
        knd = str(kind or '').lower()
        is_network = (knd == 'network' or src.startswith('network') or
                      any(token in src for token in ('wifi', 'wi-fi', 'geoip', 'ichnaea', 'cell')))
        if is_network:
            return bool(doc.get('enabled')) and bool(doc.get('network_enabled'))
        is_gnss = (knd == 'satellite' or src == 'gnss' or
                   any(token in src for token in ('gps', 'gnss', 'satellite')))
        if is_gnss:
            return bool(doc.get('enabled')) and bool(doc.get('gnss_enabled'))
        # Legacy/unknown provider labels only exist when both switches are off
        # in old documents; they are accepted as approximate network location
        # under the migration default, never as satellite provenance.
        return bool(doc.get('enabled')) and bool(doc.get('network_enabled'))

    def _provider_ready(self):
        if self.geoclue is None:
            return False
        return bool(getattr(self.geoclue, 'connected', False))

    def _provider_installed(self):
        if self.geoclue is not None and hasattr(self.geoclue, 'service_installed'):
            try:
                if self.geoclue.service_installed():
                    return True
            except Exception:
                pass
        return os.path.exists('/usr/share/dbus-1/system-services/org.freedesktop.GeoClue2.service')

    def _ensure_provider(self):
        """One bounded connection attempt; never waits on a wedged provider."""
        if self._provider_ready() or self.geoclue is None:
            return self._provider_ready()
        try:
            ok = bool(self.geoclue.connect())
            if not ok:
                err = getattr(self.geoclue, 'last_error', None)
                self._last_error = (str(err)[:300] if err else
                                    self._last_error or 'provider did not connect')
            return ok
        except Exception as exc:
            self._last_error = str(exc)[:300]
            return False

    def _gnss_hardware(self):
        """Read-only GNSS path inventory; never a fix claim.

        The S10+ GNSS receiver is a BCM4773 reached through the Broadcom
        BBD/LHD RPC stack.  /dev/ttyBCM is the BBD packet transport, NOT an
        NMEA serial port, and /dev/bbd_patch is where the sensor-hub patch
        firmware is loaded by the vendor lhd daemon.  A bound SPI driver or a
        readable tty is therefore hardware evidence only, never a fix.

        PWNAGE-64000: the single canonical classifier in ``gnss_inventory`` owns
        the node/firmware/vendor lists so the bridge, provider and diagnostic
        cannot drift into different filename heuristics.
        """
        import gnss_inventory as _gi
        return _gi.bridge_inventory(root='/')

    def _remember_fix(self, loc):
        """Remember a provider result without inventing freshness.

        PWNAGE-42000: a missing provider timestamp must stay missing.  The old
        code substituted ``observed_at`` and then exposed it as if GeoClue had
        supplied a timestamp, which made an un-timed result look fresh.  Such a
        result is retained only as a stale/undated last-known position; it is
        never promoted to a current fix.
        """
        ts = loc.get('timestamp')
        if ts is None:
            ts = None
            ts_source = 'missing'
        else:
            try:
                ts = float(ts)
                ts_source = 'provider'
            except (TypeError, ValueError):
                ts = None
                ts_source = 'invalid'
        self._last_fix = {
            'latitude': loc['latitude'],
            'longitude': loc['longitude'],
            'accuracy': loc.get('accuracy'),
            'timestamp': ts,
            'timestamp_source': ts_source,
            'source': loc.get('source') or 'geoclue_unknown',
            'source_detail': loc.get('source_detail'),
            'kind': loc.get('kind') or 'unknown',
            'gnss': bool(loc.get('gnss')),
        }
        self._last_error = None
        return self._last_fix

    def _fix_view(self, now):
        fix = self._last_fix
        if not fix:
            return None
        ts = fix.get('timestamp')
        if ts is None:
            # No provider time => no freshness evidence.  Keep the coordinate
            # only as stale last-known data and never label it current.
            return dict(fix, age_seconds=None, freshness='stale',
                        freshness_evidence=False)
        age = max(0.0, now - ts)
        if age <= self.FRESH_SECONDS:
            freshness = 'fresh'
        elif age <= self.STALE_SECONDS:
            freshness = 'stale'
        else:
            return None
        return dict(fix, age_seconds=age, freshness=freshness,
                    freshness_evidence=True)

    def _current_fix(self):
        """Return the provider's real fix, if any.  No coordinate is invented."""
        if not self._ensure_provider():
            return None
        try:
            loc = self.geoclue.get_location()
        except Exception as exc:
            self._last_error = str(exc)
            return None
        if not loc or not loc.get('success'):
            code = (loc or {}).get('error_code')
            if code == 'PROVIDER_ERROR':
                self._last_error = (loc or {}).get('error') or 'provider error'
            elif code == 'NO_FIX':
                # The provider answered; "no fix" is not a provider failure.
                self._last_error = None
            return None
        try:
            lat = float(loc['latitude'])
            lon = float(loc['longitude'])
            if not (math.isfinite(lat) and math.isfinite(lon)) or not (-90 <= lat <= 90) or not (-180 <= lon <= 180):
                raise ValueError('coordinates out of range')
            loc = dict(loc, latitude=lat, longitude=lon)
            policy_doc = self._read_policy_doc()
            if not self._source_allowed(loc.get('source'), loc.get('kind'), policy_doc):
                self._last_error = None
                return None
            return self._remember_fix(loc)
        except (KeyError, TypeError, ValueError) as exc:
            self._last_error = 'invalid provider fix: %s' % exc
            return None

    def start_acquisition(self):
        if not self._ensure_provider():
            return False, self._last_error or 'location provider unavailable'
        try:
            ok, err = self.geoclue.start_acquisition()
        except Exception as exc:
            ok, err = False, str(exc)
        if ok:
            self._acquisition_started_at = time.time()
            self._last_error = None
        else:
            self._last_error = err or 'provider did not start acquisition'
        return ok, self._last_error

    def _prune_leases(self, now=None):
        now = time.time() if now is None else now
        expired = [k for k, v in self._leases.items() if v.get('expires', 0) <= now]
        for key in expired:
            self._leases.pop(key, None)
        return bool(self._leases)

    # After the policy is (re-)enabled a NEW provider answer is required.  Any
    # fix older than this is treated as leftover state, not a current position.
    FRESH_RESTART_SECONDS = float(os.environ.get('NUXEL_LOCATION_RESTART_FRESH_SECONDS', '15'))

    def _fix_is_current(self):
        """Is the remembered provider fix recent enough to share a lease?

        Uses the cached fix (never a second provider read): a decision helper
        must not consume a provider answer.
        """
        fix = self._current_fix_cached() if self._provider_ready() else None
        if not fix or fix.get('age_seconds') is None:
            return False
        return fix['age_seconds'] <= self.FRESH_RESTART_SECONDS

    def _current_fix_cached(self):
        fix = self._last_fix
        if not isinstance(fix, dict) or fix.get('timestamp') is None:
            return None
        age = max(0.0, time.time() - float(fix['timestamp']))
        return dict(fix, age_seconds=age)

    def _restart_provider(self):
        """Drop the provider client and start a fresh acquisition."""
        if self.geoclue is not None:
            try:
                if getattr(self.geoclue, 'connected', False):
                    self.geoclue.stop_acquisition()
            except Exception as exc:
                logger.info('GeoClue stop before restart: %s', exc)
            try:
                self.geoclue._reset_client()
            except Exception:
                pass
        self._acquisition_started_at = None
        self._last_error = None
        return self.start_acquisition()

    def begin_acquisition(self, app_id, max_seconds=None):
        """Reference-counted acquisition for one authorized client.

        A lease is only reused while the provider is actually running AND the
        last answer is current.  Leases outlived provider restarts and policy
        toggles, which made a newly opened app receive a stale fix instead of a
        new acquisition.
        """
        now = time.time()
        self._prune_leases(now)
        ttl = max(5.0, float(max_seconds or self.CLIENT_LEASE_SECONDS))
        if self._leases:
            if self._fix_is_current():
                self._leases[app_id] = {'count': 1, 'expires': now + ttl}
                return True, None
        # A stale/absent fix means the provider needs a NEW acquisition, but
        # only once per episode: a client that polls while GeoClue is still
        # working must not tear down and remount the client on every call.
        started = self._acquisition_started_at
        if started is not None and (now - started) <= self.SEARCH_WINDOW_SECONDS:
            self._leases[app_id] = {'count': 1, 'expires': now + ttl}
            return True, None
        restart = self._provider_ready() or self._leases or self._last_fix is not None
        self._leases.pop(app_id, None)
        ok, err = self._restart_provider() if restart else self.start_acquisition()
        if ok:
            self._leases[app_id] = {'count': 1, 'expires': now + ttl}
        return ok, err

    def end_acquisition(self, app_id):
        """Drop one client lease; stop GeoClue only when nobody needs it."""
        entry = self._leases.get(app_id)
        if entry is not None:
            entry['count'] -= 1
            if entry['count'] <= 0:
                self._leases.pop(app_id, None)
        self._prune_leases()
        if not self._leases:
            if self.geoclue is not None and getattr(self.geoclue, 'connected', False):
                try:
                    self.geoclue.stop_acquisition()
                    self.geoclue.disconnect()
                except Exception as exc:
                    logger.info('GeoClue stop on lease release: %s', exc)
            self._acquisition_started_at = None
            return {'success': True, 'active_clients': 0, 'acquiring': False}
        return {'success': True, 'active_clients': sum(
            max(0, int(v.get('count', 0))) for v in self._leases.values()), 'acquiring': True}

    def _state(self, enabled, provider_ready, provider_installed, fix, now):
        if not enabled:
            return 'disabled'
        if not provider_ready:
            if not provider_installed or self._last_error:
                return 'unavailable'
            return 'no_fix'
        if self._last_error and not fix:
            return 'error'
        if fix:
            return 'fixed' if fix['freshness'] == 'fresh' else 'stale'
        started = self._acquisition_started_at
        if started is not None and (now - started) <= self.SEARCH_WINDOW_SECONDS:
            return 'searching'
        return 'no_fix'

    def get_status(self, include_coordinates=True):
        now = time.time()
        enabled = self._read_policy()
        provider_ready = self._provider_ready()
        provider_installed = self._provider_installed()
        # Status polling must not keep an idle GeoClue client alive.  Only an
        # explicit acquisition reconnects; an installed but idle provider is
        # reported as not ready, not as broken.
        if enabled and provider_ready:
            self._current_fix()
        fix = self._fix_view(now)
        state = self._state(enabled, provider_ready, provider_installed, fix, now)
        policy_doc = self._read_policy_doc()
        gnss = self._gnss_hardware()
        detail = None
        if state == 'unavailable':
            if provider_installed:
                if self._last_error:
                    detail = 'GeoClue2 is installed but unavailable: ' + self._last_error
                else:
                    detail = 'GeoClue2 is installed but did not answer within %.1fs' % getattr(
                        self.geoclue, 'DBUS_TIMEOUT', 2.0)
            else:
                detail = 'GeoClue2 is not installed'
        elif state == 'error':
            detail = self._last_error or 'location provider error'
        elif not provider_ready and provider_installed:
            detail = ('GeoClue2 is installed but idle; an authorized acquisition '
                      'will start it (provider_ready=false)')
        elif state == 'searching':
            detail = 'acquisition requested; waiting for the provider to produce a fix'
        elif state in ('no_fix', 'stale'):
            detail = gnss.get('blocker')
        # Only a fixed/stale state may expose a coordinate.  In particular a
        # provider that has just disappeared must not leave a "current" fix on
        # screen merely because its last timestamp is still recent.  A caller
        # without location:read gets provider STATE plus freshness, never the
        # coordinate or its precision.
        expose = fix if state in ('fixed', 'stale') else None
        coordinates = expose if include_coordinates else None
        return {
            'success': True,
            'state': state,
            'enabled': enabled,
            'permission_enabled': enabled,
            'gnss_enabled': bool(policy_doc.get('gnss_enabled')),
            'network_enabled': bool(policy_doc.get('network_enabled')),
            'assistance_enabled': bool(policy_doc.get('assistance_enabled')),
            'source_mode': self._source_mode(policy_doc),
            'provider': 'geoclue2',
            'provider_available': bool(provider_installed),
            'provider_ready': bool(provider_ready),
            'provider_detail': detail,
            'detail': detail,
            'location_fix_available': state == 'fixed',
            'fix_valid': state == 'fixed',
            'stale': state == 'stale',
            'fix_source': expose['source'] if expose else None,
            'fix_source_detail': expose.get('source_detail') if expose else None,
            'fix_kind': expose.get('kind', 'unknown') if expose else None,
            'gnss_fix': bool(expose and expose.get('gnss')),
            'network_fix': bool(expose and expose.get('kind') == 'network'),
            'fix_timestamp': expose['timestamp'] if expose else None,
            'fix_timestamp_source': expose.get('timestamp_source') if expose else None,
            'fix_freshness': expose.get('freshness') if expose else None,
            'freshness_evidence': bool(expose and expose.get('freshness_evidence')) if expose else False,
            'last_fix_timestamp': expose['timestamp'] if expose else None,
            'last_fix_age_s': expose['age_seconds'] if expose else None,
            'accuracy': coordinates.get('accuracy') if coordinates else None,
            'latitude': coordinates.get('latitude') if coordinates else None,
            'longitude': coordinates.get('longitude') if coordinates else None,
            'freshness_seconds': self.FRESH_SECONDS,
            'stale_after_seconds': self.STALE_SECONDS,
            'acquiring': state == 'searching',
            'acquisition_started_at': self._acquisition_started_at,
            'active_clients': len(self._leases),
            'last_error': self._last_error,
            'gnss': gnss,
            'timestamp': now,
        }

    def clear_cached_fix(self):
        self._last_fix = None
        self._last_error = None
        self._acquisition_started_at = None
        return {'success': True, 'cleared': True}

    def set_enabled(self, enabled):
        enabled = bool(enabled)
        self._write_policy(enabled)
        if enabled:
            # Turning the policy ON is a fresh acquisition.  A provider left
            # "connected" from an earlier session can hold a stale Location
            # object; reconnect so the next read is a NEW provider answer
            # instead of the pre-toggle coordinate.
            if self.geoclue is not None:
                try:
                    self.geoclue._reset_client()
                except Exception:
                    pass
            self._acquisition_started_at = None
            self.start_acquisition()
        else:
            if self.geoclue is not None and getattr(self.geoclue, 'connected', False):
                try:
                    self.geoclue.stop_acquisition()
                except Exception:
                    pass
                try:
                    self.geoclue.disconnect()
                except Exception as exc:
                    logger.info('GeoClue disconnect on policy OFF: %s', exc)
            self._acquisition_started_at = None
            self._leases.clear()
            # Turning location OFF invalidates the last known position: it must
            # not continue to be displayed as a current/stale fix after the
            # privacy policy has been revoked.
            self._last_fix = None
            self._last_error = None
        # The policy toggle itself is not a position read; never echo a
        # coordinate from this administrative response.
        st = self.get_status(include_coordinates=False)
        st['requested'] = enabled
        st['success'] = (st['enabled'] == enabled)
        return st

    def set_source_policy(self, *, enabled=None, gnss_enabled=None, network_enabled=None,
                          assistance_enabled=None):
        """Persist independent source controls and invalidate on any change."""
        doc = self._read_policy_doc()
        before = (doc.get('enabled'), doc.get('gnss_enabled'), doc.get('network_enabled'),
                  doc.get('assistance_enabled'))
        if enabled is not None:
            doc['enabled'] = enabled
        if gnss_enabled is not None:
            doc['gnss_enabled'] = bool(gnss_enabled)
        if network_enabled is not None:
            doc['network_enabled'] = bool(network_enabled)
        if assistance_enabled is not None:
            doc['assistance_enabled'] = bool(assistance_enabled)
        after = (doc.get('enabled'), doc.get('gnss_enabled'), doc.get('network_enabled'),
                 doc.get('assistance_enabled'))
        if before != after or not doc.get('enabled'):
            # A source switch is a privacy boundary: revoke existing leases and
            # force a fresh provider answer instead of reusing a cached fix.
            if self.geoclue is not None and getattr(self.geoclue, 'connected', False):
                try:
                    self.geoclue.stop_acquisition()
                except Exception:
                    pass
                try:
                    self.geoclue.disconnect()
                except Exception:
                    pass
            self._leases.clear()
            self._last_fix = None
            self._last_error = None
            self._acquisition_started_at = None
        self._write_policy_doc(doc)
        geo_cfg = None
        if self.geoclue is not None and hasattr(self.geoclue, '_apply_source_config'):
            ok, detail = self.geoclue._apply_source_config()
            # The root path unit reconciles /etc/geoclue right after the
            # policy file is replaced; a write via the unprivileged bridge may
            # therefore not have taken effect on the first read.  Wait a
            # short, bounded window for the effective config to converge.
            # Never invent success: if it does not converge we report False.
            deadline = time.monotonic() + 1.5
            while not ok and time.monotonic() < deadline:
                time.sleep(0.1)
                ok, detail = self.geoclue._apply_source_config()
            geo_cfg = {'applied': bool(ok), 'detail': detail}
        st = self.get_status(include_coordinates=False)
        st['provider_source_config'] = geo_cfg
        st['source_policy_enforced'] = bool(geo_cfg and geo_cfg.get('applied'))
        st['requested'] = {
            'gnss_enabled': bool(doc.get('gnss_enabled')),
            'network_enabled': bool(doc.get('network_enabled')),
            'assistance_enabled': bool(doc.get('assistance_enabled')),
        }
        st['success'] = True
        return st


class OrientationConnector:
    """Proxy to the ONE orientation policy implementation (nuxel-orientationd).

    The bridge must not re-implement the seven-mode table or the hysteresis
    policy; it delegates to the daemon (subprocess) exactly as nuxelctl
    delegates to the diag scripts, so there is a single source of truth. A
    missing daemon / failed call is reported honestly (``success: False``),
    never replaced with a mock mode.
    """

    BIN = os.environ.get("NUXEL_ORIENTATIOND", "/usr/libexec/nuxel/nuxel-orientationd")

    def _run(self, *args):
        try:
            proc = subprocess.run(
                [self.BIN, *args, "--json"], capture_output=True,
                text=True, timeout=15)
        except (OSError, subprocess.SubprocessError) as exc:
            return {"success": False, "error": "orientation daemon unavailable: %s" % exc}
        if not proc.stdout.strip():
            return {"success": False, "error": "orientation daemon returned no output",
                    "stderr": proc.stderr.strip()}
        try:
            return json.loads(proc.stdout)
        except ValueError:
            return {"success": False, "error": "orientation daemon returned non-JSON",
                    "stderr": proc.stderr.strip()[:200]}

    def get_status(self):
        return self._run("status")

    def modes(self):
        return self._run("modes")

    def set_mode(self, mode):
        if not isinstance(mode, str) or not mode.strip():
            return {"success": False, "error": "invalid mode value"}
        # A mode selection is a request to APPLY a safe trial, not merely a
        # persisted enum.  The daemon owns the transaction, 60-90 second
        # watchdog and rollback; this proxy must not hide a failed transform.
        return self._run("set", mode.strip(), "--apply")

    def toggle_auto(self):
        """Quick Settings binary toggle: AUTO <-> LOCKED on the effective pose."""
        return self._run("toggle-auto")

    def lock_current(self):
        """Lock the current effective orientation through the single owner."""
        return self._run("lock-current")

# ============================================================
# Nuxel Portal Interface
# ============================================================

class PortalClient:
    """Client for the nuxel-portal D-Bus service."""
    
    def __init__(self):
        self.bus = None
        self.portal_obj = None
        self.connected = False
    
    def connect(self):
        try:
            self.bus = dbus.SystemBus()
            self.portal_obj = self.bus.get_object(PORTAL_BUS_NAME, PORTAL_OBJECT_PATH)
            self.portal_iface = dbus.Interface(self.portal_obj, PORTAL_BUS_NAME)
            self.connected = True
            logger.info("Connected to nuxel-portal")
        except Exception as e:
            logger.warning(f"nuxel-portal not available: {e}")
            self.connected = False
    
    def check_permission(self, app_id, capability):
        """Check if a permission is granted (non-interactive)."""
        if not self.connected:
            self.connect()
        if not self.connected:
            return {'granted': False, 'duration': None}
        try:
            portal_type = CAPABILITY_PORTAL_MAP.get(capability, capability)
            result_json = self.portal_iface.CheckPermission(app_id, portal_type,
                                                              timeout=PORTAL_DBUS_TIMEOUT_SECONDS)
            return json.loads(result_json)
        except Exception as e:
            logger.error(f"Portal CheckPermission failed: {e}")
            return {'granted': False, 'duration': None}
    
    def request_permission(self, app_id, capability):
        """Request a permission through the portal (shows dialog)."""
        if not self.connected:
            self.connect()
        if not self.connected:
            # Fail closed: no broker means no grant.
            logger.warning(f"Portal not available, denying {capability} for {app_id}")
            return {'granted': False, 'duration': None, 'reason': 'portal_unavailable'}
        
        portal_type = CAPABILITY_PORTAL_MAP.get(capability, capability)
        
        try:
            if portal_type == 'call':
                result_json = self.portal_iface.RequestCall(app_id, '',
                                                              timeout=PORTAL_DBUS_TIMEOUT_SECONDS)
            elif portal_type == 'sms':
                result_json = self.portal_iface.RequestSmsSend(app_id, '',
                                                                  timeout=PORTAL_DBUS_TIMEOUT_SECONDS)
            elif portal_type == 'contacts':
                result_json = self.portal_iface.RequestContactsAccess(app_id,
                                                                          timeout=PORTAL_DBUS_TIMEOUT_SECONDS)
            elif portal_type == 'location':
                result_json = self.portal_iface.RequestLocation(app_id,
                                                                   timeout=PORTAL_DBUS_TIMEOUT_SECONDS)
            elif portal_type == 'camera':
                result_json = self.portal_iface.RequestCamera(app_id,
                                                                  timeout=PORTAL_DBUS_TIMEOUT_SECONDS)
            elif portal_type == 'microphone':
                # On-screen consent (Allow once / always / Deny / Cancel).
                result_json = self.portal_iface.RequestMicrophone(app_id,
                                                                  timeout=PORTAL_DBUS_TIMEOUT_SECONDS)
            elif portal_type == 'nfc':
                result_json = self.portal_iface.RequestNfcAccess(app_id,
                                                               timeout=PORTAL_DBUS_TIMEOUT_SECONDS)
            elif portal_type in ('screenshot', 'screencast'):
                result_json = self.portal_iface.RequestDisplayAccess(app_id, portal_type,
                                                                         timeout=PORTAL_DBUS_TIMEOUT_SECONDS)
            elif portal_type == 'calendar':
                result_json = self.portal_iface.RequestCalendarAccess(app_id,
                                                                          timeout=PORTAL_DBUS_TIMEOUT_SECONDS)
            elif portal_type == 'bluetooth':
                result_json = self.portal_iface.RequestBluetoothAccess(app_id,
                                                                           timeout=PORTAL_DBUS_TIMEOUT_SECONDS)
            elif portal_type == 'usb':
                result_json = self.portal_iface.RequestUsbAccess(app_id,
                                                                     timeout=PORTAL_DBUS_TIMEOUT_SECONDS)
            elif portal_type == 'clipboard_read':
                result_json = self.portal_iface.RequestClipboardAccess(app_id, 'read',
                                                                           timeout=PORTAL_DBUS_TIMEOUT_SECONDS)
            elif portal_type == 'clipboard_write':
                result_json = self.portal_iface.RequestClipboardAccess(app_id, 'write',
                                                                           timeout=PORTAL_DBUS_TIMEOUT_SECONDS)
            elif portal_type == 'background':
                result_json = self.portal_iface.RequestBackgroundExecution(app_id,
                                                                               timeout=PORTAL_DBUS_TIMEOUT_SECONDS)
            else:
                logger.warning(f'No specific portal handler for {portal_type}, denying')
                result_json = json.dumps({'granted': False, 'duration': None,
                                          'reason': 'no_portal_handler'})
            return json.loads(result_json)
        except Exception as e:
            logger.error(f"Portal request failed: {e}")
            return {'granted': False, 'duration': None}


# ============================================================
# D-Bus Service Implementation
# ============================================================

# Seeding packaged first-party grant records into an absent live store is a
# deployment concern.  A unit test that points PERMISSIONS_DIR at a temporary
# directory without opting in must not have files written into it.
SEED_FIRST_PARTY_GRANTS = os.environ.get(
    'NUXEL_SEED_FIRST_PARTY_GRANTS', '1').strip().lower() not in ('0', 'false', 'no')
SEED_GRANTS_DIR = os.environ.get('NUXEL_SEED_GRANTS_DIR',
                                 '/usr/share/nuxel/permissions')


class NuxelBridgeService(dbus.service.Object):
    """Main D-Bus service for Nuxel Bridge with portal integration."""
    
    def __init__(self, bus, object_path):
        dbus.service.Object.__init__(self, bus, object_path)
        
        self.session_id = str(uuid.uuid4())
        self.capability_grants = self._load_all_grants()
        self.capability_denies = {}
        self.reload_grants()
        self.clients = {}
        self.portals = PortalClient()
        
        # Backend connectors
        self.modem = ModemManagerConnector()
        self.network = NetworkManagerConnector()
        self.geoclue = GeoClueConnector()
        self.orientation = OrientationConnector()
        self.bluetooth = BluetoothConnector()
        self.location = LocationConnector()
        self.location.geoclue = self.geoclue
        self.media = media_store.MediaStore(MEDIA_DIR)
        
        # Initialize connectors in background
        self._init_connectors()
        
        logger.info(f"Nuxel Bridge started | session={self.session_id}")
        logger.info(f"bridge_version={BRIDGE_PROTOCOL_VERSION} host_version={BRIDGE_HOST_VERSION}")

    # ---------- D-Bus properties: the pinned protocol version ----------
    # Published as org.nuxel.Bridge.BridgeVersion / .HostVersion
    # (bridge-version.json "dbus_property") so a native consumer can check the
    # contract without parsing Ping()'s JSON.
    @dbus.service.method(dbus.PROPERTIES_IFACE, in_signature='ss', out_signature='v')
    def Get(self, interface_name, property_name):
        if interface_name != INTERFACE_NAME:
            raise dbus.exceptions.DBusException(
                'org.freedesktop.DBus.Error.UnknownInterface',
                'Unknown interface: %s' % interface_name)
        value = {'BridgeVersion': BRIDGE_PROTOCOL_VERSION,
                 'HostVersion': BRIDGE_HOST_VERSION}.get(property_name)
        if value is None:
            raise dbus.exceptions.DBusException(
                'org.freedesktop.DBus.Error.UnknownProperty',
                'Unknown property: %s' % property_name)
        return value

    @dbus.service.method(dbus.PROPERTIES_IFACE, in_signature='s', out_signature='a{sv}')
    def GetAll(self, interface_name):
        if interface_name != INTERFACE_NAME:
            raise dbus.exceptions.DBusException(
                'org.freedesktop.DBus.Error.UnknownInterface',
                'Unknown interface: %s' % interface_name)
        return {
            'BridgeVersion': dbus.types.String(BRIDGE_PROTOCOL_VERSION, variant_level=1),
            'HostVersion': dbus.types.String(BRIDGE_HOST_VERSION, variant_level=1),
        }
    
    def _init_connectors(self):
        def _connect():
            self.portals.connect()
            self.modem.connect()
            self.network.connect()
            # GeoClue is connected on demand by an authorized acquisition.
            # Connecting at boot kept an idle client alive and made the
            # provider appear to be in use even when Location was OFF.
        thread = threading.Thread(target=_connect, daemon=True)
        thread.start()
    
    def _load_all_grants(self):
        """Load valid capability grants without treating policy state as grants.

        ``PERMISSIONS_DIR`` is intentionally shared with the location privacy
        policy.  Grant files contain ``capability -> {duration, ...}``, whereas
        the policy is ``{enabled: bool, updated: number}``.  A previous loader
        assumed every value had ``.get``; one location toggle could therefore
        crash the bridge before it exported its D-Bus object and take Wi-Fi,
        Bluetooth, and Location down together.

        Accept the historical boolean grant representation for compatibility,
        but ignore false/unknown entries and the policy document itself.  Bad
        persisted state must be observable in the journal, never prevent the
        provider from starting.
        """
        grants = {}
        permissions_dir = PERMISSIONS_DIR
        policy_name = os.path.basename(os.environ.get(
            'NUXEL_LOCATION_POLICY',
            '/var/lib/nuxel/permissions/location-policy.json'))
        if SEED_FIRST_PARTY_GRANTS and hasattr(self, '_seed_first_party_grants'):
            self._seed_first_party_grants(permissions_dir, policy_name)
        if os.path.isdir(permissions_dir):
            for fname in os.listdir(permissions_dir):
                if not fname.endswith('.json') or fname == policy_name:
                    continue
                app_id = fname[:-5].replace('_', '/')
                try:
                    with open(os.path.join(permissions_dir, fname)) as f:
                        data = json.load(f)
                except (json.JSONDecodeError, OSError) as exc:
                    # A single unreadable stale file must never take Location,
                    # Wi-Fi and Bluetooth down together.  Keep loading the
                    # other grants and surface the specific file in the journal.
                    logger.warning('Ignoring unreadable capability grant file %s: %s', fname, exc)
                    continue
                if not isinstance(data, dict):
                    logger.warning('Ignoring non-object capability grant file %s', fname)
                    continue

                app_grants = {}
                for cap, info in data.items():
                    if isinstance(info, dict):
                        # An explicit deny is not a grant, but must remain
                        # visible to authorization so a broader resource allow
                        # cannot silently override the app's revoke.
                        if info.get('decision') == 'deny':
                            continue
                        duration = info.get('duration', 'always')
                        if info.get('consumed') is True or duration == 'once':
                            # A consumed/one-shot grant is evidence, not authority.
                            continue
                        if duration not in NuxelBridgeService.REUSABLE_GRANT_DURATIONS + NuxelBridgeService.SESSION_GRANT_DURATIONS:
                            logger.warning('Ignoring grant %s in %s with unsupported duration %r',
                                           cap, fname, duration)
                            continue
                        canonical_cap = resolve_capability(str(cap))
                        if canonical_cap not in CANONICAL_CAPABILITIES:
                            logger.warning('Ignoring capability %s in %s: not in canonical registry',
                                           cap, fname)
                            continue
                        wire_cap = str(cap)
                        if duration in NuxelBridgeService.SESSION_GRANT_DURATIONS:
                            # Keep the session binding metadata: dropping it
                            # would widen a session grant to this daemon session.
                            app_grants[wire_cap] = {
                                'granted_at': info.get('granted_at'),
                                'duration': duration,
                                'session_id': info.get('session_id'),
                                'session_monotonic': info.get('session_monotonic'),
                                'expires_monotonic': info.get('expires_monotonic'),
                            }
                        else:
                            app_grants[wire_cap] = duration
                    elif info is True:
                        # Older grant stores used capability -> true.  Retain a
                        # positive user grant rather than making a bridge repair
                        # revoke it, while migrating new writes to the object form.
                        if resolve_capability(str(cap)) in CANONICAL_CAPABILITIES:
                            app_grants[str(cap)] = 'always'
                        else:
                            logger.warning('Ignoring legacy grant %s in %s: not canonical',
                                           cap, fname)
                    elif info is not False:
                        logger.warning('Ignoring malformed capability grant %s in %s', cap, fname)
                if app_grants:
                    grants[app_id] = app_grants
        return grants
    
    def _save_grant(self, app_id, capability, duration='always'):
        """Persist a capability grant.

        A ``once`` grant must never reach this method from the request path
        (it is consumed instead); this guard keeps that invariant explicit so
        a future caller cannot silently reintroduce the reuse defect.
        """
        if duration == 'once':
            logger.warning('Refusing to persist a reusable once grant for %s/%s',
                           app_id, capability)
            return
        permissions_dir = PERMISSIONS_DIR
        safe_id = app_id.replace('/', '_').replace('..', '_')
        path = os.path.join(permissions_dir, f"{safe_id}.json")
        
        grants = {}
        if os.path.exists(path):
            try:
                with open(path) as f:
                    grants = json.load(f)
            except json.JSONDecodeError:
                pass
        
        stored = resolve_capability(capability)
        grants[stored] = {
            'granted_at': time.time(),
            'duration': duration,
            'wire_capability': capability,
        }
        if duration in NuxelBridgeService.SESSION_GRANT_DURATIONS:
            grants[stored]['session_id'] = getattr(self, 'session_id', None)
            grants[stored]['session_monotonic'] = NuxelBridgeService._now_monotonic(self)
        
        os.makedirs(permissions_dir, exist_ok=True)
        tmp = path + '.tmp'
        with open(tmp, 'w') as f:
            json.dump(grants, f, indent=2)
            f.flush()
            os.fsync(f.fileno())

        # Grant files are read by this service, permD and the portal under the
        # documented shared-store ownership.  A root-owned 0600 file left behind
        # by an older writer is unreadable after the next restart even though
        # permD still reports the grant, so always publish a readable record.
        try:
            os.chmod(tmp, 0o640)
            if os.geteuid() == 0:
                import grp
                try:
                    gid = grp.getgrnam('nuxel-bridge').gr_gid
                except KeyError:
                    gid = -1
                os.chown(tmp, -1, gid)
        except OSError as exc:
            logger.warning('Could not set shared grant permissions for %s: %s', path, exc)
        os.replace(tmp, path)
        # The atomic replace makes the file owned by this service (the bridge
        # runs as nuxel-bridge and cannot chown).  The permission owner is the
        # unprivileged session user: portal.py runs as nuxel and writes the
        # store (grants/revokes); nuxel-nfcd enforces the nfc grant.  Without
        # an ACL for them the next portal read/revoke fails with EACCES
        # ("Failed to read permissions for ...: Permission denied"), so the
        # portal and the bridge disagree about the decision.  The bridge owns
        # the file, so it can grant both identities access via setfacl.
        for user in ('nuxel', 'nuxel-bridge'):
            try:
                subprocess.run(['setfacl', '-m', 'u:%s:rw-' % user, path],
                               stdout=subprocess.DEVNULL,
                               stderr=subprocess.DEVNULL, timeout=5)
            except (OSError, subprocess.SubprocessError):
                pass

        # Update in-memory cache.  Session grants are tagged with the daemon
        # session that granted them and a monotonic start; they are never
        # treated as permanent.
        if app_id not in self.capability_grants:
            self.capability_grants[app_id] = {}
        if duration in NuxelBridgeService.SESSION_GRANT_DURATIONS:
            self.capability_grants[app_id][capability] = {
                'duration': duration,
                'session_id': getattr(self, 'session_id', None),
            }
        else:
            self.capability_grants[app_id][capability] = duration
        if duration in NuxelBridgeService.SESSION_GRANT_DURATIONS:
            if not hasattr(self, 'capability_grant_info'):
                self.capability_grant_info = {}
            self.capability_grant_info[(app_id, capability)] = {
                'session_id': getattr(self, 'session_id', None),
                'session_monotonic': NuxelBridgeService._now_monotonic(self),
            }

    # Packaged, read-only first-party seed grants.  A grant the owner granted
    # or revoked lives in PERMISSIONS_DIR and always wins; the seed only fills
    # in an app that has no record yet (fresh install, wiped store).  This is
    # what makes a first-party Location toggle work on a new handset without
    # anyone hand-writing the store.
    def _seed_first_party_grants(self, permissions_dir, policy_name):
        seed_dir = SEED_GRANTS_DIR
        if not os.path.isdir(seed_dir) or not os.path.isdir(permissions_dir):
            return
        try:
            names = sorted(os.listdir(seed_dir))
        except OSError:
            return
        for fname in names:
            if not fname.endswith('.json') or fname == policy_name:
                continue
            dest = os.path.join(permissions_dir, fname)
            if os.path.exists(dest):
                continue
            try:
                with open(os.path.join(seed_dir, fname)) as f:
                    data = json.load(f)
                if not isinstance(data, dict):
                    continue
                tmp = dest + '.seed.tmp'
                with open(tmp, 'w') as f:
                    json.dump(data, f, indent=2)
                    f.flush()
                    os.fsync(f.fileno())
                os.chmod(tmp, 0o640)
                try:
                    import grp
                    os.chown(tmp, -1, grp.getgrnam('nuxel-bridge').gr_gid)
                except (KeyError, OSError):
                    pass
                os.replace(tmp, dest)
                logger.info('Seeded first-party grant record %s', fname)
            except (OSError, ValueError) as exc:
                logger.warning('Could not seed grant record %s: %s', fname, exc)

    def _load_deny_aware_grants(self):
        """Load grants plus exact-token denies from the shared permD store."""
        grants = self._load_all_grants()
        deny_dir = PERMISSIONS_DIR
        policy_name = os.path.basename(os.environ.get(
            'NUXEL_LOCATION_POLICY',
            '/var/lib/nuxel/permissions/location-policy.json'))
        if not os.path.isdir(deny_dir):
            return grants
        for fname in os.listdir(deny_dir):
            if not fname.endswith('.json') or fname == policy_name:
                continue
            app_id = fname[:-5].replace('_', '/')
            try:
                with open(os.path.join(deny_dir, fname)) as f:
                    data = json.load(f)
            except (json.JSONDecodeError, OSError):
                continue
            if not isinstance(data, dict):
                continue
            app_grants = grants.setdefault(app_id, {})
            for cap, info in data.items():
                if isinstance(info, dict) and info.get('decision') == 'deny':
                    # Sentinel deny visible to _location_delegate_grants and
                    # to _check_capability, without treating it as a grant.
                    app_grants[str(cap)] = 'deny'
        return grants

    def reload_grants(self):
        """Refresh grants from the shared store before an authorization check.

        permD and Settings write the authoritative grant files; the bridge must
        not keep the boot-time snapshot forever.  Without this, a grant created
        by Settings after the bridge started was visible to permD but still
        answered ``Capability not granted`` by Location/Bluetooth RPC until a
        service restart.  Keep the previous snapshot if the store is temporarily
        unreadable: an I/O error must not turn every existing grant into a deny.
        """
        try:
            grants = self._load_deny_aware_grants()
        except OSError as exc:
            logger.warning('Grant store refresh failed; keeping last snapshot: %s', exc)
            return self.capability_grants
        self.capability_grants = grants
        self.capability_denies = {
            app_id: {cap for cap, value in caps.items() if value == 'deny'}
            for app_id, caps in grants.items()
        }
        return self.capability_grants
    
    # ── Grant lifetime semantics (PenGuru G0) ───────────────────────
    # Only an explicit ``always`` grant is reusable.  A ``once`` grant is
    # consumed exactly once and persisted as consumed; a ``session``/'owner'
    # grant is bound to this daemon session and dies with it.  Anything
    # unrecognised is treated as unreusable (fail closed), never as always.
    REUSABLE_GRANT_DURATIONS = (None, 'always')
    SESSION_GRANT_DURATIONS = ('session', 'owner')

    @staticmethod
    def _now_monotonic(service):
        return time.monotonic()

    def _session_grant_live(self, app_id, capability, info):
        """A session grant is live only in the exact session that created it."""
        if not isinstance(info, dict):
            return True  # legacy store already filtered by the loader
        owner = info.get('session_id')
        current = getattr(self, 'session_id', None)
        if owner and current and owner != current:
            return False
        started = info.get('session_monotonic')
        now = NuxelBridgeService._now_monotonic(self)
        if isinstance(started, (int, float)) and now < started:
            return False  # clock/session reset: old grant cannot be trusted
        expires_at = info.get('expires_monotonic')
        if isinstance(expires_at, (int, float)) and now >= expires_at:
            return False
        ended = getattr(self, '_session_ended_at', {})
        if isinstance(ended, dict) and ended.get(owner) is not None:
            stopped_at = ended.get(owner)
            if isinstance(stopped_at, (int, float)) and now >= stopped_at:
                return False
        return True

    def _grant_live(self, app_id, capability):
        """Return True only for an always/explicitly live persistent grant.

        This reads only the in-memory snapshot because ``_check_capability``
        has just refreshed it; it never consults the portal itself.
        """
        caps = self.capability_grants.get(app_id, {})
        deny = self.capability_denies.get(app_id, set())
        canonical = resolve_capability(capability)
        if capability in deny or canonical in deny:
            return False
        if capability not in caps and canonical not in caps:
            return False
        key = capability if capability in caps else canonical
        info = caps.get(key)
        if info == 'deny':
            return False
        if isinstance(info, dict):
            duration = info.get('duration')
            if duration in NuxelBridgeService.SESSION_GRANT_DURATIONS:
                return NuxelBridgeService._session_grant_live(
                    self, app_id, capability, info)
            # The loader stores reusable grants as strings. Unknown metadata
            # must never turn into permission just because it is truthy.
            return False
        if info in NuxelBridgeService.REUSABLE_GRANT_DURATIONS:
            return True
        if info in NuxelBridgeService.SESSION_GRANT_DURATIONS:
            return NuxelBridgeService._session_grant_live(
                self, app_id, capability, getattr(self, 'capability_grant_info', {}).get(
                    (app_id, key), info))
        return False

    def _consume_once_grant(self, app_id, capability):
        """Persist a once grant as consumed so it can never be replayed."""
        safe_id = app_id.replace('/', '_').replace('..', '_')
        target = os.path.join(PERMISSIONS_DIR, safe_id + '.json')
        os.makedirs(PERMISSIONS_DIR, exist_ok=True)
        try:
            with open(target) as fh:
                doc = json.load(fh)
            if not isinstance(doc, dict):
                doc = {}
        except (OSError, ValueError):
            doc = {}
        doc[resolve_capability(capability)] = {
            'decision': 'allow',
            'duration': 'once',
            'consumed': True,
            'consumed_at': int(time.time()),
        }
        tmp = target + '.tmp'
        with open(tmp, 'w') as fh:
            json.dump(doc, fh, indent=2)
            fh.flush()
            os.fsync(fh.fileno())
        os.chmod(tmp, 0o640)
        os.replace(tmp, target)

    def _check_capability(self, app_id, capability):
        """Check if an app has a granted capability, consulting portal if needed.

        There is deliberately no hardcoded always-allow set: intrinsic
        non-sensitive capabilities are represented in the canonical registry,
        and every grant-required capability must be granted by the broker.

        Cache semantics (PenGuru G0):
          * ``always`` may be served from the refreshed store snapshot;
          * ``once`` is consumed at the portal and never cached as reusable;
          * ``session`` is bound to this daemon's session id and is not
            upgraded to a persistent grant;
          * unknown/malformed durations are denied.
        """
        # The shared store is authoritative.  The permission authority (the
        # portal, Settings, permD) writes/revokes the files; the bridge reloads
        # them before every check.  A stale in-memory copy must NOT be merged
        # back over the reloaded store: a portal-side revoke (RevokePermission)
        # removes the record from disk and the old merge resurrected it, so a
        # live-revoked microphone/camera stayed "granted".  In-memory grants
        # are only kept for apps with no permission file at all (embedded
        # tests / a store-less caller).
        in_memory = {app: dict(caps) for app, caps in
                     getattr(self, 'capability_grants', {}).items()}
        self.reload_grants()
        for app, caps in in_memory.items():
            safe_id = str(app).replace('/', '_').replace('..', '_')
            if os.path.exists(os.path.join(PERMISSIONS_DIR, safe_id + '.json')):
                continue  # the on-disk store for this app is authoritative
            merged = self.capability_grants.setdefault(app, {})
            for cap, value in caps.items():
                if cap not in merged and value != 'deny':
                    merged[cap] = value
        grants = self.capability_grants.get(app_id, {})
        canonical = resolve_capability(capability)
        # The registry also lists wire aliases as keys. resolve_capability
        # can therefore return the delegate itself even after a camera deny.
        if capability in ('camera:preview', 'camera:capture') and grants.get('camera') == 'deny':
            return False
        if grants.get(capability) == 'deny' or grants.get(canonical) == 'deny':
            return False
        if self._grant_live(app_id, capability):
            return True

        # Check with the permission authority
        portal_result = self.portals.check_permission(app_id, capability)
        if not portal_result.get('granted'):
            return False
        duration = portal_result.get('duration', 'session')
        if duration == 'once':
            # Persisted as consumed for the audit trail; never cached.
            self._consume_once_grant(app_id, capability)
            return True
        if duration in NuxelBridgeService.REUSABLE_GRANT_DURATIONS or 'always' == duration:
            self._save_grant(app_id, capability, 'always')
            return True
        if duration in NuxelBridgeService.SESSION_GRANT_DURATIONS:
            self._save_grant(app_id, capability, 'session')
            return True
        logger.warning('Grant for %s/%s has unsupported duration %r; denying',
                       app_id, capability, duration)
        return False
    
    def _request_capability_via_portal(self, app_id, capability):
        """Request a capability through the portal (shows consent dialog)."""
        result = self.portals.request_permission(app_id, capability)
        if result.get('granted'):
            duration = result.get('duration', 'session')
            self._save_grant(app_id, capability, duration)
            # Emit signal
            self.PermissionChanged(json.dumps({
                'app_id': app_id,
                'capability': capability,
                'state': 'granted',
                'duration': duration,
            }))
            return True
        return False
    
    # ---------- D-Bus: Ping ----------
    
    @dbus.service.method(INTERFACE_NAME, in_signature='s', out_signature='s')
    def Ping(self, message):
        # bridge_version is the PWA<->host PROTOCOL contract pinned in
        # pwa/nuxel-common/bridge-version.json (briq-04c); `version` is the host
        # implementation version. Every PWA client refuses a protocol mismatch
        # rather than falling back to mock data.
        return json.dumps({
            'status': 'ok', 'service': 'nuxel-bridge',
            'version': BRIDGE_HOST_VERSION,
            'bridge_version': BRIDGE_PROTOCOL_VERSION,
            'session': self.session_id,
            'echo': message
        })
    
    # ---------- D-Bus: Capabilities ----------
    
    @dbus.service.method(INTERFACE_NAME, in_signature='', out_signature='s')
    def GetCapabilities(self):
        return json.dumps({
            'capabilities': [
                {'id': k, 'description': v, 'risk': CAPABILITY_RISK.get(k, 'medium')}
                for k, v in CAPABILITIES.items()
            ]
        })
    
    @dbus.service.method(INTERFACE_NAME, in_signature='ss', out_signature='s')
    def RequestCapability(self, app_id, capability):
        """Request a capability grant for an app (through portal)."""
        if not _capability_known(capability):
            return json.dumps({'success': False, 'error': f'Unknown capability: {capability}'})
        
        if self._check_capability(app_id, capability):
            return json.dumps({'success': True, 'state': 'granted', 'capability': capability})
        
        # Request through portal
        granted = self._request_capability_via_portal(app_id, capability)
        if granted:
            if capability in ('camera:capture', 'camera:preview'):
                self._camera_provider_control(True)
            return json.dumps({'success': True, 'state': 'granted', 'capability': capability})
        else:
            return json.dumps({'success': False, 'state': 'denied', 'capability': capability})
    
    @dbus.service.method(INTERFACE_NAME, in_signature='s', out_signature='s')
    def GetAppCapabilities(self, app_id):
        grants = self.capability_grants.get(app_id, {})
        return json.dumps({'app_id': app_id, 'capabilities': dict(grants)})
    
    @dbus.service.method(INTERFACE_NAME, in_signature='ss', out_signature='s')
    def CheckPermission(self, app_id, capability):
        """Check if an app has a specific capability (non-interactive)."""
        granted = self._check_capability(app_id, capability)
        return json.dumps({'app_id': app_id, 'capability': capability, 'granted': granted})

    @staticmethod
    def _camera_provider_control(start: bool) -> bool:
        """Best-effort start/stop of the qualified native camera provider unit.

        The provider is the single root producer of the genuine rear-main node;
        starting it here (on the first camera capability grant) keeps the sensor
        runtime-suspended until an authorized app actually opens the camera.  A
        scoped polkit rule grants only nuxel-bridge/nuxel this exact unit, so
        this never escalates into arbitrary service management.  Any failure is
        non-fatal to the permission flow (the app polls CameraStatus and will
        still report the honest unverified state).
        """
        import subprocess
        try:
            cmd = ["/usr/bin/systemctl", "--no-block",
                   "start" if start else "stop",
                   "nuxel-camera-provider.service"]
            subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                           timeout=10, check=False)
            return True
        except (OSError, subprocess.TimeoutExpired):
            return False

    def _camera_grants(self, app_id):
        """True when an app holds camera:capture or camera:preview."""
        try:
            return (self._check_capability(app_id, 'camera:capture') or
                    self._check_capability(app_id, 'camera:preview'))
        except Exception:
            return False
    
    @dbus.service.method(INTERFACE_NAME, in_signature='ss', out_signature='s')
    @dbus.service.method(INTERFACE_NAME, in_signature='ss', out_signature='s')
    def RevokeCapability(self, app_id, capability):
        """Revoke a capability for an app.

        Revoking the canonical id also clears stored alias spellings that map
        to it, so a revoke of ``system:inspect`` cannot leave a live
        ``system_inspect`` record (or vice versa) behind.
        """
        canonical = resolve_capability(capability)
        is_delegate = isinstance(capability, str) and capability != canonical
        # A delegate token (e.g. ``location:read``) is an independent per-app
        # switch that permD and the bridge gate evaluate on its own record.
        # Revoking one delegate must NOT collateral-delete its sibling
        # delegates (``location:manage``) or an unrelated canonical resource.
        # Only the canonical revoke (capability == canonical) clears the whole
        # capability family (resource + all its delegates).
        if app_id in self.capability_grants:
            grants_mem = self.capability_grants[app_id]
            grants_mem.pop(capability, None)
            if is_delegate:
                resource = grants_mem.get(canonical)
                if isinstance(resource, dict) and resource.get('delegate') == capability:
                    grants_mem.pop(canonical, None)
            else:
                grants_mem.pop(canonical, None)
                for key in list(grants_mem):
                    if isinstance(key, str) and resolve_capability(key) == canonical:
                        grants_mem.pop(key, None)
        # Remove from disk
        safe_id = app_id.replace('/', '_').replace('..', '_')
        path = os.path.join(PERMISSIONS_DIR, f"{safe_id}.json")
        if os.path.exists(path):
            try:
                with open(path) as f:
                    grants = json.load(f)
                changed = False
                if capability in grants:
                    del grants[capability]
                    changed = True
                resource = grants.get(canonical)
                if is_delegate:
                    # Drop the resource record only when this delegate owned
                    # it; a sibling delegate's record stays untouched.
                    if isinstance(resource, dict) and resource.get('delegate') == capability:
                        del grants[canonical]
                        changed = True
                else:
                    if canonical in grants:
                        del grants[canonical]
                        changed = True
                    for key in list(grants):
                        if key == capability:
                            continue
                        if isinstance(key, str) and resolve_capability(key) == canonical:
                            del grants[key]
                            changed = True
                if changed:
                    tmp = path + '.tmp'
                    with open(tmp, 'w') as f:
                        json.dump(grants, f, indent=2)
                        f.flush()
                        os.fsync(f.fileno())
                    try:
                        os.chmod(tmp, 0o640)
                    except OSError:
                        pass
                    os.replace(tmp, path)
            except (json.JSONDecodeError, OSError):
                pass
        self.PermissionChanged(json.dumps({
            'app_id': app_id, 'capability': capability, 'state': 'revoked'
        }))
        if capability in ('location', 'location:read'):
            self.location.end_acquisition(app_id)
            self.location.clear_cached_fix()
        return json.dumps({'success': True})
    
    # ---------- D-Bus: Telephony ----------
    
    @dbus.service.method(INTERFACE_NAME, in_signature='ss', out_signature='s')
    def CallInitiate(self, app_id, number):
        if not self._check_capability(app_id, 'call:initiate'):
            return json.dumps({'success': False, 'error': 'Capability not granted: call:initiate',
                               'error_code': 'CAPABILITY_DENIED'})
        return json.dumps(self.modem.initiate_call(number))
    
    @dbus.service.method(INTERFACE_NAME, in_signature='ss', out_signature='s')
    def CallEnd(self, app_id, call_id):
        if not self._check_capability(app_id, 'call:end'):
            return json.dumps({'success': False, 'error': 'Capability not granted: call:end',
                               'error_code': 'CAPABILITY_DENIED'})
        return json.dumps(self.modem.end_call(call_id if call_id else None))
    
    # ---------- D-Bus: native VoLTE call manager (Radio1) ----------
    #
    # The native VoLTE call manager lives in nuxel-radiod (Radio1).  The
    # per-user radio bridge (nl.nuxel.Radio1Bridge / nl.nuxel.Radio1Control on
    # the system bus) forwards these as root and re-checks the caller's real
    # EUID.  These methods are the channel the Dialer actually uses for its
    # call list, call state, mute and earpiece/speaker route.
    @staticmethod
    def _radio_ok(reply):
        """True only for a real D-Bus success reply, not an error dictionary."""
        return isinstance(reply, int) and bool(reply)

    def _radio_call(self, method, *args):
        try:
            bus = dbus.SystemBus()
            obj = bus.get_object('nl.nuxel.Radio1Control', '/nl/nuxel/Radio1Control')
            iface = dbus.Interface(obj, 'nl.nuxel.Radio1')
            return getattr(iface, method)(*args, timeout=15)
        except dbus.exceptions.DBusException as e:
            logger.warning('Radio1 control %s failed: %s', method, e)
            return {'success': False, 'error': 'radio1_unavailable: %s' % e,
                    'error_code': 'UNAVAILABLE'}

    @dbus.service.method(INTERFACE_NAME, in_signature='s', out_signature='s')
    def CallGetStatus(self, app_id):
        if not self._check_capability(app_id, 'call:status'):
            return json.dumps({'success': False, 'error': 'Capability not granted: call:status',
                               'error_code': 'CAPABILITY_DENIED'})
        try:
            status = self._radio_call('GetVoiceStatus')
        except Exception as e:
            return json.dumps({'success': False, 'error': str(e)})
        if not isinstance(status, dict) or status.get('error'):
            return json.dumps({'success': False,
                               'error': str((status or {}).get('error') or 'radio unavailable')})
        return json.dumps({'success': True, 'status': {str(k): str(v) for k, v in status.items()}})

    @dbus.service.method(INTERFACE_NAME, in_signature='s', out_signature='s')
    def CallGetCalls(self, app_id):
        if not self._check_capability(app_id, 'call:status'):
            return json.dumps({'success': False, 'error': 'Capability not granted: call:status',
                               'error_code': 'CAPABILITY_DENIED'})
        try:
            calls = self._radio_call('GetCalls')
        except Exception as e:
            return json.dumps({'success': False, 'error': str(e)})
        # A dict here is the bridge's ERROR reply (radio unavailable), not a
        # list of rows: iterating it raised "too many values to unpack" and the
        # dialer showed "Call list unavailable" even with a healthy radio.
        if isinstance(calls, dict):
            return json.dumps({'success': False,
                               'error': str(calls.get('error') or 'radio unavailable')})
        out = []
        for row in calls or []:
            cid, state, who, incoming = row
            out.append({'id': int(cid), 'state': str(state), 'peer': str(who),
                        'direction': 'incoming' if incoming else 'outgoing'})
        return json.dumps({'success': True, 'calls': out})

    @dbus.service.method(INTERFACE_NAME, in_signature='s', out_signature='s')
    def CallAnswer(self, app_id):
        if not self._check_capability(app_id, 'call:initiate'):
            return json.dumps({'success': False, 'error': 'Capability not granted: call:initiate',
                               'error_code': 'CAPABILITY_DENIED'})
        ok = self._radio_ok(self._radio_call('AnswerCall'))
        return json.dumps({'success': ok, 'answer': ok})

    @dbus.service.method(INTERFACE_NAME, in_signature='sb', out_signature='s')
    def CallSetMute(self, app_id, muted):
        if not self._check_capability(app_id, 'call:status'):
            return json.dumps({'success': False, 'error': 'Capability not granted: call:status',
                               'error_code': 'CAPABILITY_DENIED'})
        ok = self._radio_ok(self._radio_call('SetMute', bool(muted)))
        if not ok:
            return json.dumps({'success': False, 'error': 'call mute rejected'})
        return json.dumps({'success': True, 'muted': bool(muted)})

    @dbus.service.method(INTERFACE_NAME, in_signature='ss', out_signature='s')
    def CallSetAudioRoute(self, app_id, route):
        if not self._check_capability(app_id, 'call:status'):
            return json.dumps({'success': False, 'error': 'Capability not granted: call:status',
                               'error_code': 'CAPABILITY_DENIED'})
        route = str(route or 'earpiece')
        if route not in ('earpiece', 'speaker'):
            return json.dumps({'success': False, 'error': 'invalid route'})
        if not self._radio_ok(self._radio_call('SetAudioRoute', route)):
            return json.dumps({'success': False, 'error': 'route rejected', 'route': route})
        # The boolean is a request acknowledgement, not proof of the live
        # route. Only publish success after the authoritative readback agrees.
        status = self._radio_call('GetVoiceStatus')
        confirmed = (isinstance(status, dict) and
                     str(status.get('audio_route_verified', '')).lower() == 'true' and
                     str(status.get('audio_route', '')) == route)
        return json.dumps({'success': confirmed,
                           'route': route if confirmed else '',
                           'verified': confirmed,
                           'error': '' if confirmed else 'route not confirmed'})

    @dbus.service.method(INTERFACE_NAME, in_signature='su', out_signature='s')
    def CallSetVolume(self, app_id, level):
        if not self._check_capability(app_id, 'call:status'):
            return json.dumps({'success': False, 'error': 'Capability not granted: call:status',
                               'error_code': 'CAPABILITY_DENIED'})
        try:
            level = int(level)
        except (TypeError, ValueError):
            return json.dumps({'success': False, 'error': 'invalid call volume'})
        if level < 0 or level > 100:
            return json.dumps({'success': False, 'error': 'call volume out of range'})
        if not self._radio_ok(self._radio_call('SetCallVolume', level)):
            return json.dumps({'success': False, 'error': 'call volume rejected', 'level': level})
        # Match the route method: an acknowledgement alone is not a state.
        status = self._radio_call('GetVoiceStatus')
        confirmed = (isinstance(status, dict) and status.get('calls') == 'active'
                     and status.get('audio_route_verified') == 'true'
                     and status.get('audio_volume') == str(level))
        if not confirmed:
            return json.dumps({'success': False, 'error': 'verified call audio unavailable'})
        return json.dumps({'success': True, 'level': level})

    # ---------- D-Bus: SMS ----------
    
    @dbus.service.method(INTERFACE_NAME, in_signature='sss', out_signature='s')
    def SmsSend(self, app_id, number, text):
        if not self._check_capability(app_id, 'sms:send'):
            return json.dumps({'success': False, 'error': 'Capability not granted: sms:send',
                               'error_code': 'CAPABILITY_DENIED'})
        return json.dumps(self.modem.send_sms(number, text))
    
    @dbus.service.method(INTERFACE_NAME, in_signature='s', out_signature='s')
    def SmsGetMessages(self, app_id):
        if not self._check_capability(app_id, 'sms:receive'):
            return json.dumps({'success': False, 'error': 'Capability not granted: sms:receive',
                               'error_code': 'CAPABILITY_DENIED'})
        return json.dumps(self.modem.get_sms_messages())
    
    # ---------- D-Bus: Phone Status ----------
    
    # Radio1 lives on the root compositor session bus (radiod's
    # NUXEL_DBUS_ADDRESS).  The HTTP bridge is the only process that may read
    # it on behalf of the launcher, so the status bar's cellular icon gets real
    # signal/registration facts here instead of the (absent) ModemManager.
    RADIO_BUS = "unix:path=/run/nuxel-wayland/bus"
    RADIO_NAME = "nl.nuxel.Radio1"
    RADIO_PATH = "/nl/nuxel/Radio1"

    @staticmethod
    def _radio_value(doc, key):
        """Extract one string value from a D-Bus a{ss} reply (dbus types)."""
        try:
            return str(doc.get(key)) if key in doc else ""
        except Exception:
            return ""

    def _cellular_status(self):
        """Real LTE/IMS facts from radiod (never fabricated).

        Returns dict(connected, ims_registered, cs_registered, reject_cause,
        rsrp, rssi, quality, valid, operator/plmn, volte).  `connected` means
        a voice/data bearer is genuinely usable: CS registered OR IMS
        registered (LTE networks routinely deny CS and carry voice/SMS over
        IMS, which is exactly this handset's state).
        """
        out = {'connected': False, 'ims_registered': False,
               'cs_registered': False, 'cs_state': 'unknown',
               'reject_cause': None, 'rsrp': None, 'rssi': None,
               'quality': None, 'valid': False, 'volte': False}
        try:
            bus = dbus.bus.BusConnection(self.RADIO_BUS)
            try:
                obj = bus.get_object(self.RADIO_NAME, self.RADIO_PATH)
                iface = dbus.Interface(obj, self.RADIO_NAME)
                # Voice status: CS registration state + VoLTE availability.
                try:
                    voice = iface.GetVoiceStatus()
                    out['cs_state'] = self._radio_value(voice, 'registration')
                    cause = self._radio_value(voice, 'registration_cause')
                    if cause and cause != 'unknown':
                        out['reject_cause'] = int(cause)
                    out['volte'] = self._radio_value(voice, 'volte') == 'available'
                except Exception:
                    pass
                out['cs_registered'] = out['cs_state'] == 'registered'
                # IMS status: authoritative native (SIP 200 OK) registration.
                try:
                    ims = iface.GetImsStatus()
                    out['ims_registered'] = (self._radio_value(ims, 'registered') == 'true'
                                             or self._radio_value(ims, 'state') == 'registered')
                except Exception:
                    pass
                # Serving-cell RSRP (valid only while the measurement is fresh).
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

    @dbus.service.method(INTERFACE_NAME, in_signature='s', out_signature='s')
    def GetPhoneStatus(self, app_id):
        cellular = self._cellular_status()
        result = {'modem': self.modem.get_status(),
                   'network': self.network.get_status(),
                   'battery': read_battery_status(),
                   'cellular': cellular,
                   'timestamp': time.time()}
        return json.dumps(result)

    @dbus.service.method(INTERFACE_NAME, in_signature='sb', out_signature='s')
    def NetworkWifiSetEnabled(self, app_id, enabled):
        if not self._check_capability(app_id, 'network:manage'):
            return json.dumps({'success': False,
                               'error': 'Capability not granted: network:manage',
                               'error_code': 'CAPABILITY_DENIED'})
        return json.dumps(self.network.set_wifi_enabled(bool(enabled)))
    
    @dbus.service.method(INTERFACE_NAME, in_signature='s', out_signature='s')
    def NetworkWifiScan(self, app_id):
        if not self._check_capability(app_id, 'network:manage'):
            return json.dumps({'success': False, 'error': 'Network permission denied'})
        return json.dumps(self.network.scan_wifi())

    @dbus.service.method(INTERFACE_NAME, in_signature='ssssssss', out_signature='s')
    def NetworkWifiConnect(self, app_id, ssid, password, security, ap_path, bssid, device, ssid_hex):
        if not self._check_capability(app_id, 'network:manage'):
            return json.dumps({'success': False, 'error': 'Network permission denied'})
        return json.dumps(self.network.connect_wifi(
            str(ssid), str(password), str(security),
            ap_path=(str(ap_path) if ap_path else None),
            bssid=(str(bssid) if bssid else None),
            device=(str(device) if device else None),
            ssid_hex=(str(ssid_hex) if ssid_hex else None)))

    @dbus.service.method(INTERFACE_NAME, in_signature='s', out_signature='s')
    def NetworkWifiDisconnect(self, app_id):
        if not self._check_capability(app_id, 'network:manage'):
            return json.dumps({'success': False, 'error': 'Network permission denied'})
        return json.dumps(self.network.disconnect_wifi())

    @dbus.service.method(INTERFACE_NAME, in_signature='s', out_signature='s')
    def NetworkWifiSaved(self, app_id):
        if not self._check_capability(app_id, 'network:manage'):
            return json.dumps({'success': False, 'error': 'Network permission denied'})
        return json.dumps(self.network.saved_wifi())

    @dbus.service.method(INTERFACE_NAME, in_signature='ss', out_signature='s')
    def NetworkWifiForget(self, app_id, connection_path):
        if not self._check_capability(app_id, 'network:manage'):
            return json.dumps({'success': False, 'error': 'Network permission denied'})
        return json.dumps(self.network.forget_wifi(connection_path=(str(connection_path) if connection_path else None)))

    # ---------- D-Bus: Bluetooth (A73) ----------

    @dbus.service.method(INTERFACE_NAME, in_signature='s', out_signature='s')
    def BluetoothGetStatus(self, app_id):
        return json.dumps(self.bluetooth.get_status())

    @dbus.service.method(INTERFACE_NAME, in_signature='sb', out_signature='s')
    def BluetoothSetPowered(self, app_id, enabled):
        if not self._check_capability(app_id, 'bluetooth:manage'):
            return json.dumps({'success': False,
                               'error': 'Capability not granted: bluetooth:manage',
                               'error_code': 'CAPABILITY_DENIED'})
        return json.dumps(self.bluetooth.set_powered(bool(enabled)))

    # ---------- D-Bus: Location (A73) ----------

    @dbus.service.method(INTERFACE_NAME, in_signature='s', out_signature='s')
    def LocationGetStatus(self, app_id):
        # Status is a diagnostic surface.  State, age and the GNSS blocker are
        # useful to any local caller; coordinates/accuracy require location:read.
        return json.dumps(self.location.get_status(
            include_coordinates=self._location_read_allowed(app_id)))

    @dbus.service.method(INTERFACE_NAME, in_signature='sb', out_signature='s')
    def LocationSetEnabled(self, app_id, enabled):
        if not self._check_capability(app_id, 'location:manage'):
            return json.dumps({'success': False,
                               'error': 'Capability not granted: location:manage',
                               'error_code': 'CAPABILITY_DENIED'})
        return json.dumps(self.location.set_enabled(bool(enabled)))

    @dbus.service.method(INTERFACE_NAME, in_signature='ss', out_signature='s')
    def LocationSetSourcePolicy(self, app_id, policy_json):
        if not self._check_capability(app_id, 'location:manage'):
            return json.dumps({'success': False,
                               'error': 'Capability not granted: location:manage',
                               'error_code': 'CAPABILITY_DENIED'})
        try:
            p = json.loads(policy_json or '{}')
            if not isinstance(p, dict):
                raise ValueError('policy must be a JSON object')
            if any(k not in ('enabled', 'gnss_enabled', 'network_enabled', 'assistance_enabled')
                   or type(v) is not bool for k, v in p.items()):
                raise ValueError('source policy values must be JSON booleans with recognized keys')
        except (TypeError, ValueError) as exc:
            return json.dumps({'success': False, 'error': 'invalid policy: %s' % exc})
        return json.dumps(self.location.set_source_policy(
            enabled=p.get('enabled'),
            gnss_enabled=p.get('gnss_enabled') if 'gnss_enabled' in p else None,
            network_enabled=p.get('network_enabled') if 'network_enabled' in p else None,
            assistance_enabled=p.get('assistance_enabled') if 'assistance_enabled' in p else None,
        ))

    @staticmethod
    def _location_delegate_grants(grants, capability):
        """Resolve location:read/control from the shared permD resource.

        permD stores ONE ``location`` record and records the delegate token in
        ``delegate``.  The permission UI uses per-delegate deny records under
        the exact token, so an explicit deny of one switch suppresses only that
        switch; a grant of the other remains effective.
        """
        token = grants.get(capability)
        if isinstance(token, str):
            return token != 'deny'
        if isinstance(token, dict):
            return token.get('duration') not in (None, 'deny')
        resource = grants.get('location')
        if not isinstance(resource, dict) or resource.get('decision') == 'deny':
            return False
        delegate = resource.get('delegate')
        if delegate:
            return delegate == capability
        # Historical resource records predate the delegate field.  A legacy
        # location grant predates control, so it only authorizes a read.
        return capability == 'location:read'

    def _location_granted(self, app_id, capability):
        """Location read and control are separate delegate capabilities."""
        self.reload_grants()
        return self._location_delegate_grants(
            self.capability_grants.get(app_id, {}), capability)

    def _location_read_allowed(self, app_id):
        # During an in-flight acquisition the provider coordinate is already
        # scoped to this app; a later permission revocation must not turn that
        # same coordinate into an anonymous provider fix for the caller.
        self.reload_grants()
        return self._location_delegate_grants(
            self.capability_grants.get(app_id, {}), 'location:read')

    @dbus.service.method(INTERFACE_NAME, in_signature='s', out_signature='s')
    def LocationAcquire(self, app_id):
        """Request acquisition without ever manufacturing a fix."""
        if not self._location_granted(app_id, 'location:read'):
            return json.dumps({'success': False,
                               'error': 'Capability not granted: location:read',
                               'error_code': 'CAPABILITY_DENIED'})
        if not self.location.get_status().get('enabled'):
            return json.dumps({'success': False,
                               'error': 'Location is disabled (global policy)',
                               'error_code': 'LOCATION_DISABLED',
                               'enabled': False, 'state': 'disabled'})
        ok, err = self.location.begin_acquisition(app_id)
        # Coordinates are a per-app read.  The shared resource grant records
        # which delegate produced it; a read is granted unless that record is
        # an explicit read deny.  This keeps the two UI toggles independent
        # while still returning the provider fix Maps acquired under its own
        # location:read grant.
        st = self.location.get_status(include_coordinates=self._location_read_allowed(app_id))
        st['acquire_requested'] = bool(ok)
        if not ok:
            st['last_error'] = err or st.get('last_error')
        return json.dumps(st)

    def forget_location_fix(self):
        """Drop the cached provider fix after a read/policy revocation.

        Turning access off must not leave a stale coordinate readable from the
        permission manager's own diagnostic surface, and re-granting access must
        require a fresh provider answer rather than resurrect a pre-revoke fix.
        """
        return self.location.clear_cached_fix()

    @dbus.service.method(INTERFACE_NAME, in_signature='', out_signature='s')
    def ForgetLocationFix(self):
        """Authority-only invalidation after a location read/policy revoke."""
        return json.dumps(self.forget_location_fix())

    @dbus.service.method(INTERFACE_NAME, in_signature='s', out_signature='s')
    def LocationStop(self, app_id):
        """Release this client's acquisition lease (e.g. after clearWatch)."""
        # A caller may lose location:read while an acquisition is in flight.
        # Releasing its own lease conveys no position and must still work after
        # revocation so the last client can stop the provider immediately.
        result = self.location.end_acquisition(app_id)
        result['state'] = self.location.get_status(include_coordinates=False).get('state')
        return json.dumps(result)

    # ---------- D-Bus: Location ----------
    
    @dbus.service.method(INTERFACE_NAME, in_signature='s', out_signature='s')
    def GetLocation(self, app_id):
        st = self.location.get_status()
        if not st.get('enabled'):
            return json.dumps({'success': False,
                               'error': 'Location is disabled (global policy)',
                               'error_code': 'LOCATION_DISABLED',
                               'state': st.get('state')})
        if not self._check_capability(app_id, 'location:read'):
            return json.dumps({'success': False, 'error': 'Capability not granted: location:read',
                               'error_code': 'CAPABILITY_DENIED'})
        if st.get('state') != 'fixed':
            return json.dumps({'success': False,
                               'error': st.get('detail') or ('Location state: %s' % st.get('state')),
                               'error_code': 'STALE_FIX' if st.get('state') == 'stale' else 'NO_FIX',
                               'state': st.get('state'),
                               'provider_ready': st.get('provider_ready'),
                               'last_fix_timestamp': st.get('last_fix_timestamp'),
                               'last_fix_age_s': st.get('last_fix_age_s')})
        return json.dumps({
            'success': True,
            'latitude': st.get('latitude'),
            'longitude': st.get('longitude'),
            'accuracy': st.get('accuracy'),
            'timestamp': st.get('last_fix_timestamp'),
            'timestamp_source': st.get('fix_timestamp_source'),
            'source': st.get('fix_source'),
            'source_detail': st.get('fix_source_detail'),
            'kind': st.get('fix_kind'),
            'gnss': bool(st.get('gnss_fix')),
            'network': bool(st.get('network_fix')),
            'state': st.get('state'),
        })
    
    # ---------- D-Bus: Notifications ----------
    
    @dbus.service.method(INTERFACE_NAME, in_signature='sss', out_signature='s')
    def SendNotification(self, app_id, title, body):
        # The Nuxel notification hub is a SYSTEM-bus service
        # (org.nuxel.Notifications).  The old code called the freedesktop
        # session daemon, which does not exist on this headless image, so every
        # notification send failed.  Prefer the hub; keep a session fallback for
        # desktop/VM installations.
        try:
            bus = dbus.SystemBus()
            notif_obj = bus.get_object('org.nuxel.Notifications', '/org/nuxel/Notifications')
            notif_iface = dbus.Interface(notif_obj, 'org.nuxel.Notifications')
            return notif_iface.Notify(app_id, title, body)
        except Exception as e:
            try:
                bus = dbus.SessionBus()
                notif_obj = bus.get_object('org.freedesktop.Notifications',
                                            '/org/freedesktop/Notifications')
                notif_iface = dbus.Interface(notif_obj, 'org.freedesktop.Notifications')
                notif_id = notif_iface.Notify(app_id, 0, '', title, body, [],
                                               {'category': 'im'}, -1)
                return json.dumps({'success': True, 'notification_id': int(notif_id)})
            except Exception as e2:
                return json.dumps({'success': False, 'error': '%s; fallback: %s' % (e, e2)})
    

    # ---------- D-Bus: Orientation ----------

    @dbus.service.method(INTERFACE_NAME, in_signature='s', out_signature='s')
    def OrientationGet(self, app_id):
        """Current orientation state: mode, effective, allowed, sensor, compositor."""
        return json.dumps(self.orientation.get_status())

    @dbus.service.method(INTERFACE_NAME, in_signature='s', out_signature='s')
    def OrientationModes(self, app_id):
        """The seven named modes with allowed sets and auto flags."""
        return json.dumps(self.orientation.modes())

    @dbus.service.method(INTERFACE_NAME, in_signature='ss', out_signature='s')
    def OrientationSet(self, app_id, mode):
        """Validate and persist a mode; reject malformed values."""
        return json.dumps(self.orientation.set_mode(mode))

    @dbus.service.method(INTERFACE_NAME, in_signature='s', out_signature='s')
    def OrientationToggle(self, app_id):
        """Binary Quick Settings toggle: AUTO <-> LOCKED (lock the effective pose)."""
        return json.dumps(self.orientation.toggle_auto())

    @dbus.service.method(INTERFACE_NAME, in_signature='s', out_signature='s')
    def OrientationLockCurrent(self, app_id):
        """Lock the exact current effective orientation through the owner."""
        return json.dumps(self.orientation.lock_current())


    # ---------- D-Bus: Camera / media (A52 file-backed store) ----------

    def _camera_status_payload(self):
        """Honest camera hardware status.

        Rule: ``capture_verified`` is True ONLY when the qualified native
        rear-main provider (``nuxel_camera_provider.py``) has genuinely DQBUF'd a
        full-size RAW10 frame from the physical S5K2L4, pushed it through the
        software-ISP demosaic, and written a fresh verification marker under
        ``/run/nuxel-camera/provider-verified.json``.  The marker carries a
        SHA-256 of that real frame, so a fabricated or stale status can never
        masquerade as a verified preview.  A privacy block always forces
        ``capture_verified=False`` regardless of the marker.

        The bridge runs with DevicePolicy=closed and cannot open /dev directly;
        the marker is the root provider's honest, bounded attestation of a real
        decoded frame (the provider itself fails closed on any bad frame size or
        error flag).  Node enumeration remains a separate "present" signal and
        is never conflated with a verified frame.
        """
        nodes = []
        source = "snapshot"
        try:
            with open("/var/lib/nuxel/camera-topology.json") as f:
                doc = json.load(f)
            listed = doc.get("video_nodes") or doc.get("nodes") or []
            nodes = [str(n) for n in listed if str(n)]
        except (OSError, ValueError, TypeError):
            source = "dev-enumeration"
            try:
                nodes = sorted(n for n in os.listdir("/dev") if n.startswith("video"))
            except OSError:
                nodes = []

        # Fresh provider attestation of a genuine decoded frame.
        verified = None
        marker_sha = None
        marker_ns = None
        try:
            with open("/run/nuxel-camera/provider-verified.json") as f:
                marker = json.load(f)
            if marker.get("verified") is True:
                age_ns = time.monotonic_ns() - int(marker.get("monotonic_ns") or 0)
                if 0 <= age_ns <= VERIFIED_TTL_NS and len(marker.get("sha256") or "") == 64 \
                        and int(marker.get("framesize") or 0) > 0:
                    verified = marker.get("node")
                    marker_sha = marker.get("sha256")
                    marker_ns = int(marker.get("monotonic_ns"))
        except (OSError, ValueError, TypeError):
            verified = None
        capture_verified = verified is not None

        # A missing or unreadable privacy policy must not advertise access,
        # and a privacy block always overrides a live marker.
        private = True
        try:
            if privacy_provider is not None:
                private = privacy_provider.camera_capture_blocked()
        except Exception:
            logger.exception("Camera privacy policy unavailable")
        if private:
            capture_verified = False
            marker_sha = None
            marker_ns = None

        # The runtime writes its physical sensor lease atomically.  This is
        # role metadata; a fresh RAW marker remains the separate frame proof.
        role = None
        runtime_generation = None
        try:
            with open('/run/nuxel-camera/owner.json') as fh:
                owner = json.load(fh)
            if owner.get('sensor') in CAMERA_ROLES:
                role = owner['sensor']
                runtime_generation = int(owner['pid'])
        except (OSError, ValueError, TypeError, KeyError):
            pass

        if capture_verified:
            detail = ("Verified native rear-main preview: node=%s frame sha256=%s"
                      % (verified, marker_sha))
        elif nodes:
            detail = ("V4L2 nodes enumerated (%d). Waiting for a verified native "
                      "camera stream." % len(nodes))
        else:
            detail = "No video node visible to the bridge"
        return {
            "success": True,
            "camera_present": len(nodes) > 0,
            "privacy_blocked": private,
            "capture_verified": capture_verified,
            "error": None if nodes else "NO_CAMERA",
            "source": source,
            "video_node_count": len(nodes),
            "detail": detail,
            "verified_node": verified,
            "verified_frame_sha256": marker_sha,
            "verified_frame_monotonic_ns": marker_ns,
            "role": role,
            "runtime_generation": runtime_generation,
        }

    @dbus.service.method(INTERFACE_NAME, in_signature='s', out_signature='s')
    def CameraStatus(self, app_id):
        status = self._camera_status_payload()
        if app_id == 'org.nuxel.CameraPWA':
            # A fresh provider marker can belong to a different authorized app.
            status['preview_allowed'] = self._check_capability(app_id, 'camera:capture')
        return json.dumps(status)

    @dbus.service.method(INTERFACE_NAME, in_signature='s', out_signature='s')
    def CameraRoles(self, app_id):
        if app_id not in CAMERA_APP_IDS or not self._check_capability(app_id, 'camera:capture'):
            return json.dumps({'success': False, 'error_code': 'PERMISSION_DENIED'})
        status = self._camera_status_payload()
        model = None
        try:
            env_path = os.environ.get('NUXEL_CAMERA_CAPABILITY_MODEL')
            for path in ([env_path] if env_path else []) + [
                    '/usr/share/nuxel/camera/capability-model.json',
                    '/etc/nuxel/camera/capability-model.json']:
                with open(path) as fh:
                    model = json.load(fh)
                break
        except (OSError, ValueError):
            model = None
        # Display names are advisory; the underlying role picker contains only
        # these verified identities.  No invented zoom ratio or FOV numeric.
        return json.dumps({'success': True, 'roles': _camera_role_entries(model),
            'role': status['role'], 'runtime_generation': status['runtime_generation']})

    # Mission 24A: the shared capability model is one authoritative document;
    # the bridge serves it verbatim (no separate JS/hardware inventory). The
    # PWA bundle copy and the GTK loader resolve against the same schema v2.
    @dbus.service.method(INTERFACE_NAME, in_signature='s', out_signature='s')
    def CameraCapabilities(self, app_id):
        if app_id not in CAMERA_APP_IDS or not self._check_capability(app_id, 'camera:capture'):
            return json.dumps({'success': False, 'error_code': 'PERMISSION_DENIED'})
        env_path = os.environ.get('NUXEL_CAMERA_CAPABILITY_MODEL')
        candidates = ([env_path] if env_path else []) + [
            '/usr/share/nuxel/camera/capability-model.json',
            '/etc/nuxel/camera/capability-model.json']
        model = None
        last_exc = None
        for path in candidates:
            try:
                with open(path) as fh:
                    model = json.load(fh)
                break
            except (OSError, ValueError) as exc:
                last_exc = exc
        if model is None:
            return json.dumps({'success': False, 'error_code': 'CAPABILITY_MODEL_UNAVAILABLE',
                               'error': str(last_exc)[:200]})
        if model.get('schema') != 2 or not isinstance(model.get('modes'), list):
            return json.dumps({'success': False, 'error_code': 'CAPABILITY_MODEL_INVALID'})
        return json.dumps({'success': True, 'schema': model['schema'],
                           'source_authorization': model.get('source_authorization'),
                           'model': model})

    # Mission 24A §14: one shared versioned preference contract serves GTK,
    # the PWA and the provider. The bridge persists through the same
    # PreferenceStore; defaults derive from the shared capability model (front
    # preview mirror ON), so no surface can drift into a private inventory.
    def _camera_prefs_store(self):
        repo = os.environ.get('NUXEL_CAMERA_REPO') or os.path.abspath(
            os.path.join(os.path.dirname(__file__), '..', '..', '..'))
        candidates = [os.path.join(repo, 'shell/nuxel-camera-portal'),
                      os.path.join(repo, 'shell/nuxel-camera-native'),
                      # device layout (package-live payload landing)
                      '/usr/lib/nuxel/nuxel-camera-portal',
                      '/usr/lib/nuxel/nuxel-camera-native']
        for cand in candidates:
            if os.path.isdir(cand) and cand not in sys.path:
                sys.path.insert(0, cand)
        # Installed images package both helpers beside the GTK application.
        installed = '/usr/lib/nuxel/nuxel-camera-native'
        if os.path.isdir(installed) and installed not in sys.path:
            sys.path.append(installed)
        from nuxel_camera_prefs import PreferenceStore
        model = None
        try:
            from nuxel_camera_caps import load_model
            model = load_model(os.environ.get('NUXEL_CAMERA_CAPABILITY_MODEL') or None)
        except Exception:
            model = None  # defaults degrade to all-OFF mirrors; never fabricated
        return PreferenceStore(model=model)

    @dbus.service.method(INTERFACE_NAME, in_signature='s', out_signature='s')
    def CameraGetPreferences(self, app_id):
        if app_id not in CAMERA_APP_IDS or not self._check_capability(app_id, 'camera:capture'):
            return json.dumps({'success': False, 'error_code': 'PERMISSION_DENIED'})
        try:
            store = self._camera_prefs_store()
            data = store.load()
        except Exception as exc:
            return json.dumps({'success': False, 'error_code': 'PREFERENCES_UNAVAILABLE',
                               'error': str(exc)[:200]})
        return json.dumps({'success': True, 'schema': data['schema'],
                           'cameras': data['cameras']})

    @dbus.service.method(INTERFACE_NAME, in_signature='sss', out_signature='s')
    def CameraSetPreferences(self, app_id, role, patch_json):
        if app_id not in CAMERA_APP_IDS or not self._check_capability(app_id, 'camera:capture'):
            return json.dumps({'success': False, 'error_code': 'PERMISSION_DENIED'})
        if role not in CAMERA_ROLES:
            return json.dumps({'success': False, 'error_code': 'INVALID_ROLE'})
        try:
            patch = json.loads(patch_json) if patch_json else {}
            if not isinstance(patch, dict):
                raise ValueError('patch must be an object')
            store = self._camera_prefs_store()
            entry = store.set_role(role, patch)
        except Exception as exc:
            return json.dumps({'success': False, 'error_code': 'PREFERENCE_REJECTED',
                               'error': str(exc)[:200]})
        return json.dumps({'success': True, 'role': role, 'entry': entry})

    @dbus.service.method(INTERFACE_NAME, in_signature='ss', out_signature='s')
    def CameraSelectRole(self, app_id, role):
        if app_id not in CAMERA_APP_IDS or not self._check_capability(app_id, 'camera:capture'):
            return json.dumps({'success': False, 'error_code': 'PERMISSION_DENIED'})
        if role not in CAMERA_ROLES:
            return json.dumps({'success': False, 'error_code': 'INVALID_ROLE'})
        if self._camera_status_payload()['privacy_blocked'] is not False:
            return json.dumps({'success': False, 'error_code': 'CAMERA_PRIVACY_BLOCKED'})
        requested_at_ns = time.monotonic_ns()
        unit = 'nuxel-camera-switch@%s.service' % role
        try:
            # Mission 14: WebKitGTK does not abort an in-flight multipart <img>
            # load when the PWA clears its src, so a "released" preview can still
            # hold a PipeWire consumer link and make the guarded switch refuse.
            # The ephemeral root-owned MJPEG viewfinder pumps are released by the
            # root-side nuxel-camera-switch-role unit on every attempt (this
            # mediator runs unprivileged and cannot signal them); it also waits
            # out link teardown there.  Modern systemctl start fails silently with
            # empty stderr, so the refusal reason only exists in the journal;
            # retry the bounded start on any failure.  A consumer that never
            # releases is still refused after retries.
            time.sleep(0.8)
            result = None
            for _attempt in range(6):
                result = subprocess.run(['/usr/bin/systemctl', 'start', unit],
                                        capture_output=True, text=True, timeout=32)
                if not result.returncode:
                    break
                time.sleep(1.5)
            if result.returncode:
                return json.dumps({'success': False, 'error_code': 'SWITCH_FAILED',
                                   'error': (result.stderr or result.stdout).strip()[:300]
                                             or ('switch unit rc=%d' % result.returncode)})
            with open('/run/nuxel-camera/role-switch.json') as fh:
                switch = json.load(fh)
            status = self._camera_status_payload()
            if switch.get('role') != role or status['role'] != role:
                raise RuntimeError('provider did not claim requested physical role')
            return json.dumps({'success': True, 'role': role,
                               'runtime_generation': status['runtime_generation'],
                               'node_serial': switch.get('node_serial'),
                               'requested_at_ns': requested_at_ns})
        except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
            return json.dumps({'success': False, 'error_code': 'SWITCH_FAILED',
                               'error': str(exc)[:300]})

    def _camera_recording_source(self, app_id):
        if not privacy_provider or not self._check_capability(app_id, 'microphone'):
            return None
        try:
            if not privacy_provider.camera_capture_blocked():
                return privacy_provider.get_provider().recording_source()
        except Exception:
            logger.exception("Camera recording input unavailable")
        return None

    @dbus.service.method(INTERFACE_NAME, in_signature='s', out_signature='s')
    def CameraRecordingSource(self, app_id):
        device = self._camera_recording_source(app_id)
        return json.dumps({'success': bool(device), 'device': device})

    @dbus.service.method(INTERFACE_NAME, in_signature='ss', out_signature='s')
    def CameraListCaptures(self, app_id, kind):
        if not self._check_capability(app_id, 'camera:preview'):
            return json.dumps({'success': False, 'error': 'Capability not granted: camera:preview',
                               'error_code': 'PERMISSION_DENIED'})
        kind = (kind or '').strip() or None
        try:
            records = self.media.list(kind)
        except Exception as exc:
            return json.dumps({'success': False, 'error': 'media list failed: %s' % exc})
        # Do NOT return base64 pixel data: metadata + canonical path only.
        rows = [{
            'id': r['id'], 'kind': r['kind'], 'name': r['name'], 'path': r['path'],
            'size': r.get('size'), 'taken': r.get('taken'), 'mtime': r.get('mtime'),
            'width': r.get('width'), 'height': r.get('height'),
            'orientation': r.get('orientation'), 'camera': r.get('camera'),
            'duration': r.get('duration'), 'mime': r.get('mime'),
        } for r in records]
        return json.dumps({'success': True, 'captures': rows, 'count': len(rows)})

    @dbus.service.method(INTERFACE_NAME, in_signature='ssss', out_signature='s')
    def CameraCapture(self, app_id, kind, mime, data_b64):
        if not self._check_capability(app_id, 'camera:capture'):
            return json.dumps({'success': False, 'error': 'Capability not granted: camera:capture',
                               'error_code': 'PERMISSION_DENIED'})
        # PWNAGE-52000: the camera privacy gate is enforced before a new
        # capture can be stored.  Existing captures remain readable.
        try:
            blocked = privacy_provider is None or privacy_provider.camera_capture_blocked()
        except Exception:
            logger.exception("Camera privacy policy unavailable")
            blocked = True
        if blocked:
            return json.dumps({'success': False,
                               'error': 'Camera privacy gate is blocking capture',
                               'error_code': 'CAMERA_PRIVACY_BLOCKED'})
        if kind == 'video' and not self._camera_recording_source(app_id):
            return json.dumps({'success': False, 'error': 'Microphone unavailable or blocked',
                               'error_code': 'MICROPHONE_BLOCKED'})
        mime = str(mime or '').split(';', 1)[0].strip().lower()
        if (kind not in ('photo', 'video') or
                (kind == 'video' and mime not in ('video/mp4', 'video/webm')) or
                (kind == 'photo' and mime not in ('image/jpeg', 'image/png', 'image/webp'))):
            return json.dumps({'success': False, 'error': 'Unsupported capture type'})
        try:
            import base64
            data = base64.b64decode(data_b64, validate=True)
        except Exception as exc:
            return json.dumps({'success': False, 'error': 'invalid payload encoding: %s' % exc})
        cap = media_store.MAX_PHOTO_BYTES if kind == 'photo' else media_store.MAX_VIDEO_BYTES
        if len(data) > cap:
            return json.dumps({'success': False, 'error': 'payload exceeds size cap (%d > %d)'
                               % (len(data), cap), 'error_code': 'PAYLOAD_TOO_LARGE'})
        try:
            rec = self.media.save(kind, data, mime=mime or None)
        except media_store.MediaStoreError as exc:
            return json.dumps({'success': False, 'error': str(exc), 'error_code': 'SAVE_FAILED'})
        return json.dumps({'success': True, 'capture': {
            'id': rec['id'], 'kind': rec['kind'], 'name': rec['name'], 'path': rec['path'],
            'size': rec['size'], 'taken': rec['taken'], 'mime': rec['mime'],
        }})

    @dbus.service.method(INTERFACE_NAME, in_signature='ssss', out_signature='s')
    def CameraCaptureFile(self, app_id, kind, mime, staged_name):
        """Publish a finalized large capture (video) staged on disk.

        Mission 15: the native GTK camera finalizes its MP4 in the shared
        same-filesystem staging directory (root:nuxel 1770).  Sending the
        whole clip in a D-Bus message exceeded the system bus
        max_message_size (10 MB) beyond ~28 s of recording and killed the
        client connection at save time.  This method carries only the staged
        file NAME; the bridge validates the caller's app-bound capability,
        the live camera/microphone privacy gates, the bare-name contract and
        the file (regular, no symlink, bounded size) and then atomically
        moves it into the canonical media store.
        """
        if not self._check_capability(app_id, 'camera:capture'):
            return json.dumps({'success': False, 'error': 'Capability not granted: camera:capture',
                               'error_code': 'PERMISSION_DENIED'})
        try:
            blocked = privacy_provider is None or privacy_provider.camera_capture_blocked()
        except Exception:
            logger.exception("Camera privacy policy unavailable")
            blocked = True
        if blocked:
            return json.dumps({'success': False,
                               'error': 'Camera privacy gate is blocking capture',
                               'error_code': 'CAMERA_PRIVACY_BLOCKED'})
        if kind != 'video':
            return json.dumps({'success': False, 'error': 'Unsupported capture type'})
        if not self._camera_recording_source(app_id):
            return json.dumps({'success': False, 'error': 'Microphone unavailable or blocked',
                               'error_code': 'MICROPHONE_BLOCKED'})
        mime = str(mime or '').split(';', 1)[0].strip().lower()
        if mime not in ('video/mp4', 'video/webm'):
            return json.dumps({'success': False, 'error': 'Unsupported capture type'})
        try:
            path = self.media.staging_path(str(staged_name or ''))
        except media_store.MediaStoreError as exc:
            return json.dumps({'success': False, 'error': str(exc),
                               'error_code': 'INVALID_STAGED_NAME'})
        # The staged file must be authored by the unprivileged session user
        # (the camera app's launch uid) and must not be a symlink: refuse a
        # file planted by another local identity.
        try:
            st = os.lstat(path)
        except OSError:
            return json.dumps({'success': False, 'error': 'staged capture not found',
                               'error_code': 'NOT_FOUND'})
        if not stat.S_ISREG(st.st_mode):
            return json.dumps({'success': False, 'error': 'staged capture is not a regular file',
                               'error_code': 'INVALID_STAGED_FILE'})
        if st.st_uid not in self._camera_staging_uids():
            return json.dumps({'success': False, 'error': 'staged capture owner not permitted',
                               'error_code': 'PERMISSION_DENIED'})
        try:
            rec = self.media.save_staged(kind, str(staged_name or ''), mime=mime)
        except media_store.MediaStoreError as exc:
            return json.dumps({'success': False, 'error': str(exc), 'error_code': 'SAVE_FAILED'})
        except Exception as exc:
            logger.exception("CameraCaptureFile failed")
            return json.dumps({'success': False, 'error': 'publish failed: %s' % str(exc)[:160]})
        return json.dumps({'success': True, 'capture': {
            'id': rec['id'], 'kind': rec['kind'], 'name': rec['name'], 'path': rec['path'],
            'size': rec['size'], 'taken': rec['taken'], 'mime': rec['mime'],
        }})

    @staticmethod
    def _camera_staging_uids():
        """uids allowed to author a staged capture: the session user (nuxel)."""
        uids = set()
        for name in ('nuxel',):
            try:
                import pwd
                uids.add(pwd.getpwnam(name).pw_uid)
            except (KeyError, ImportError):
                pass
        return uids

    @dbus.service.method(INTERFACE_NAME, in_signature='sssssss', out_signature='s')
    def CameraCaptureMeta(self, app_id, capture_id, width, height, orientation, camera, duration=''):
        if not self._check_capability(app_id, 'camera:preview'):
            return json.dumps({'success': False, 'error': 'Capability not granted: camera:preview',
                               'error_code': 'PERMISSION_DENIED'})
        try:
            rec = self.media.update_meta(capture_id, width=width, height=height,
                                         orientation=orientation, camera=camera,
                                         duration=duration)
        except Exception as exc:
            return json.dumps({'success': False, 'error': 'metadata update failed: %s' % exc})
        return json.dumps({'success': bool(rec), 'capture': rec})

    @dbus.service.method(INTERFACE_NAME, in_signature='ss', out_signature='s')
    def CameraOpen(self, app_id, capture_id):
        if not self._check_capability(app_id, 'camera:preview'):
            return json.dumps({'success': False, 'error': 'Capability not granted: camera:preview',
                               'error_code': 'PERMISSION_DENIED'})
        rec = self.media.lookup(capture_id)
        if rec is None:
            return json.dumps({'success': False, 'error': 'capture not found',
                               'error_code': 'NOT_FOUND'})
        if rec.get('size', 0) > media_store.MAX_PHOTO_BYTES * 2:
            return json.dumps({'success': False, 'error': 'capture too large to inline',
                               'error_code': 'PAYLOAD_TOO_LARGE'})
        got = self.media.get(capture_id, max_bytes=media_store.MAX_PHOTO_BYTES * 2)
        if got is None:
            # The file may have grown/replaced between lookup and open, or
            # disappeared; re-stat to distinguish the cap from a missing file.
            after = self.media.lookup(capture_id)
            if after is not None and after.get('size', 0) > media_store.MAX_PHOTO_BYTES * 2:
                return json.dumps({'success': False, 'error': 'capture too large to inline',
                                   'error_code': 'PAYLOAD_TOO_LARGE'})
            return json.dumps({'success': False, 'error': 'capture not found',
                               'error_code': 'NOT_FOUND'})
        rec, data = got
        if len(data) > media_store.MAX_PHOTO_BYTES * 2:
            return json.dumps({'success': False, 'error': 'capture too large to inline',
                               'error_code': 'PAYLOAD_TOO_LARGE'})
        import base64
        return json.dumps({'success': True, 'capture': {
            'id': rec['id'], 'kind': rec['kind'], 'name': rec['name'], 'mime': rec['mime'],
            'width': rec.get('width'), 'height': rec.get('height'),
            'data_b64': base64.b64encode(data).decode('ascii'),
        }})

    @dbus.service.method(INTERFACE_NAME, in_signature='ss', out_signature='s')
    def CameraDelete(self, app_id, capture_id):
        if not self._check_capability(app_id, 'camera:capture'):
            return json.dumps({'success': False, 'error': 'Capability not granted: camera:capture',
                               'error_code': 'PERMISSION_DENIED'})
        ok = self.media.delete(capture_id)
        return json.dumps({'success': ok, 'deleted': ok,
                           'error': None if ok else 'capture not found or not deletable'})

    # ---------- D-Bus: Signals ----------

    
    @dbus.service.signal(INTERFACE_NAME, signature='s')
    def PermissionChanged(self, data):
        pass
    
    @dbus.service.signal(INTERFACE_NAME, signature='s')
    def SmsReceived(self, data):
        pass
    
    @dbus.service.signal(INTERFACE_NAME, signature='s')
    def IncomingCall(self, data):
        pass
    
    @dbus.service.signal(INTERFACE_NAME, signature='s')
    def PhoneStatusChanged(self, data):
        pass


def main():
    logger.info("Starting Nuxel Bridge v0.9.1-beta...")
    
    dbus.mainloop.glib.DBusGMainLoop(set_as_default=True)
    bus = dbus.SystemBus()
    
    try:
        bus_name = dbus.service.BusName(BUS_NAME, bus)
        logger.info(f"Claimed D-Bus name: {BUS_NAME}")
    except dbus.exceptions.NameExistsException:
        logger.error(f"Bus name {BUS_NAME} already taken. Service already running?")
        sys.exit(1)
    
    service = NuxelBridgeService(bus, OBJECT_PATH)
    try:
        # Mission 15: the root camera provider provisions the staging dir
        # (root:nuxel 0770).  As a fallback (bridge started before any camera
        # open) create it here; the bridge owns it then, and CameraCaptureFile
        # still enforces that a staged file is a regular file authored by the
        # session user.
        try:
            os.makedirs(service.media.staging_dir, mode=0o777, exist_ok=True)
        except OSError:
            pass
        # Mission 15: bounded startup sweep of orphaned staged recordings left
        # by a crashed/terminated camera app (regular files older than 1 h in
        # the shared staging dir only; the canonical media store is untouched).
        swept = service.media.sweep_staging()
        if swept:
            logger.info("camera staging sweep removed %d stale file(s)", swept)
    except Exception:
        logger.exception("camera staging sweep failed")
    logger.info("Nuxel Bridge running with portal integration...")
    
    loop = GLib.MainLoop()
    try:
        loop.run()
    except KeyboardInterrupt:
        logger.info("Shutting down...")
        loop.quit()


if __name__ == '__main__':
    main()
