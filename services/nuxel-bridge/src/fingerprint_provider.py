#!/usr/bin/env python3
"""QBT2000 capability broker; secure matcher intentionally unavailable.

Device detection and historical Vault metadata are diagnostics only. Until a
verified native TEE adapter implements enrollment, match and secure deletion,
all biometric operations fail closed; PIN fallback remains authoritative.
A probe executable's presence or output is not proof of secure readiness.
"""
from __future__ import annotations

import glob
import hashlib
import hmac
import json
import os
import secrets
import shutil
import stat
import threading
import time
from typing import Any, Dict, Optional

FPS_SYSFS = "/sys/class/fingerprint/fingerprint"
FPS_TYPE_DEV = "/dev/qbt2000_fd"
FPS_IPC_DEV = "/dev/qbt2000_ipc"
DEFAULT_TA = os.environ.get(
    "NUXEL_FP_TA_PROBE", "/usr/lib/nuxel/fingerprint/qbt2000-ta-probe")
DEFAULT_RECORD = os.environ.get(
    "NUXEL_FP_ENROLL_RECORD", "/var/lib/nuxel/security/fingerprint-enrollment.json")
CEREMONY_TIMEOUT_S = 90.0
# The S10+ sensor is a narrow under-display oval; the artwork in
# assets/nuxel-fingerprint.png is aligned to that "scanner" region.
SENSOR_ARTWORK = "/assets/nuxel-fingerprint.png"
FINGERPRINT_NOT_DELETED = 0
FINGERPRINT_NOT_ENROLLED = 1
FINGERPRINT_TA_UNREACHABLE = 2


def _exists_any(patterns) -> list:
    out = []
    for pat in patterns:
        out.extend(glob.glob(pat))
    return sorted(set(out))


def _read(path: str) -> str:
    try:
        with open(path) as fh:
            return fh.read().strip()
    except OSError:
        return ""


class FingerprintProvider:
    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._ceremony: Optional[Dict[str, Any]] = None
        self.record_path = os.environ.get("NUXEL_FP_ENROLL_RECORD", DEFAULT_RECORD)
        self.ta_probe = os.environ.get("NUXEL_FP_TA_PROBE", DEFAULT_TA)

    # -------------------------------------------------------------- hardware
    def _sensor(self) -> Dict[str, Any]:
        devs = _exists_any([FPS_TYPE_DEV, FPS_IPC_DEV, "/dev/fingerprint*"])
        spi = _exists_any(["/sys/bus/spi/drivers/*qbt*", "/sys/bus/spi/devices/*qbt*"])
        driver = bool(spi) or bool(_exists_any(["/sys/module/qbt*", FPS_SYSFS]))
        return {
            "detected": bool(driver or devs),
            "devices": devs,
            "driver": driver,
            "name": _read(FPS_SYSFS + "/name"),
            "vendor": _read(FPS_SYSFS + "/vendor"),
            "type_check": _read(FPS_SYSFS + "/type_check"),
            "position": _read(FPS_SYSFS + "/position"),
            "sensor_type": "ultrasonic-under-display",
            "artwork": SENSOR_ARTWORK,
        }

    # Candidate bytes only: SEC3 magic is not signature verification or TA
    # acceptance. The kernel can deploy startup.tzar independently of Android.
    TEEGris_FP_UUID = "00000000-0000-0000-0000-46494e474502"
    VENDOR_TEE_DIR = "/tee"

    def _trustlet_inventory(self) -> Dict[str, Any]:
        path = os.path.join(self.VENDOR_TEE_DIR, self.TEEGris_FP_UUID)
        size = None
        magic = None
        inventory_state = "unknown"
        try:
            # Inventory must not follow a substituted leaf symlink or block
            # opening a FIFO. Never interpret a non-regular file as a TA.
            fd = os.open(path, os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW | os.O_NONBLOCK)
            try:
                info = os.fstat(fd)
                if not stat.S_ISREG(info.st_mode):
                    inventory_state = "invalid_format"
                else:
                    magic = os.read(fd, 4).decode("ascii", "replace")
                    size = info.st_size
                    inventory_state = "candidate" if magic == "SEC3" and size > 4 else "invalid_format"
            finally:
                os.close(fd)
        except FileNotFoundError:
            inventory_state = "missing" if os.path.isdir(self.VENDOR_TEE_DIR) else "directory_unavailable"
        except OSError:
            inventory_state = "unreadable"
        return {
            "uuid": self.TEEGris_FP_UUID,
            "path": path,
            "present": inventory_state == "candidate",
            "inventory_state": inventory_state,
            "accepted": None,
            "format": magic,
            "size": size,
        }

    def _ta(self) -> Dict[str, Any]:
        # A probe file can be inventoried, but is not a trusted backend.
        # Do not execute arbitrary probes from the bridge's privileged process.
        probe = self.ta_probe
        present = bool(probe and os.path.isfile(probe) and os.access(probe, os.X_OK))
        trustlet = self._trustlet_inventory()
        return {
            "provider": "teegris-qbt2000-ta",
            "present": present,
            "healthy": False,
            "adapter_implemented": False,
            "path": probe,
            "trustlet": trustlet,
            "loader": {
                "kind": "teegris-kernel-startup-and-native-client",
                "startup_deployed": None,
                "note": ("Kernel startup deployment, trusted storage readiness, "
                         "TA acceptance and client authorization are separate gates. "
                         "File inventory does not establish any of them."),
            },
            "note": "native secure enrollment/match/deletion adapter not implemented",
            "libfprint_support": False,
            "fprintd_support": False,
        }

    # --------------------------------------------------------------- record
    def _record(self) -> Optional[Dict[str, Any]]:
        try:
            with open(self.record_path) as fh:
                doc = json.load(fh)
            return doc if isinstance(doc, dict) else None
        except (OSError, ValueError):
            return None

    def _rec_ok(self, rec: Optional[Dict[str, Any]]) -> bool:
        if not rec or not rec.get("present"):
            return False
        want = rec.get("mac")
        if not want:
            return False
        key = self._record_key()
        if key is None:
            return False
        got = hmac.new(key, json.dumps(
            {k: rec.get(k) for k in ("present", "label", "enrolled_at", "schema")},
            sort_keys=True).encode(), hashlib.sha256).hexdigest()
        return hmac.compare_digest(got, str(want))

    def _record_key(self) -> Optional[bytes]:
        # The HMAC key lives in the Vault keyring so the record is bound to the
        # user's keyring and to the Vault password.  Secret-Service calls are
        # bounded: a missing/locked provider returns None, never a hang.
        try:
            from secret_service import SecretService
            import threading
            box: Dict[str, Any] = {}

            def work():
                try:
                    box["svc"] = SecretService()
                except Exception as exc:  # noqa: BLE001
                    box["error"] = str(exc)[:120]

            t = threading.Thread(target=work, daemon=True)
            t.start()
            t.join(3.0)
            svc = box.get("svc")
            if svc is None:
                return None
            if svc.status().get("state") != "unlocked":
                return None
            got = svc.internal_get("fingerprint-record-hmac")
            if not got.get("exists"):
                return None
            return bytes.fromhex(str(got.get("value") or ""))
        except Exception:  # noqa: BLE001
            return None

    def keyring_status(self) -> Dict[str, Any]:
        """Is the Vault set up, unlocked and able to hold the record?"""
        try:
            import keyring_api
            st = keyring_api.get_api().handle("org.nuxel.Home", "status", {})
            return {
                "available": bool(st.get("success")),
                "initialized": bool(st.get("initialized")),
                "unlocked": st.get("state") == "unlocked",
                "state": st.get("state"),
                "detail": st.get("detail"),
            }
        except Exception as exc:  # noqa: BLE001
            return {"available": False, "initialized": False, "unlocked": False,
                    "state": "unavailable", "detail": str(exc)[:160]}

    def vault_guard(self) -> Optional[Dict[str, Any]]:
        ks = self.keyring_status()
        if not ks["available"]:
            return {"error": "vault_unavailable",
                    "detail": "The Nuxel Vault keyring provider is not reachable. "
                              "Fingerprint enrollment needs the Vault to store its "
                              "enrollment record securely.",
                    "guidance": {"open_app": "org.nuxel.Vault"}}
        if not ks["initialized"]:
            return {"error": "vault_password_required",
                    "detail": "Set a Nuxel Vault master password first. Fingerprint "
                              "enrollment is stored in the Vault, so it cannot be "
                              "enabled before the Vault is set up.",
                    "guidance": {"open_app": "org.nuxel.Vault",
                                 "action": "create-master-password"}}
        if not ks["unlocked"]:
            return {"error": "vault_locked",
                    "detail": "Unlock the Nuxel Vault first; the fingerprint record is "
                              "kept inside it.",
                    "guidance": {"open_app": "org.nuxel.Vault", "action": "unlock"}}
        return None

    def _write_record(self, label: str) -> Optional[Dict[str, Any]]:
        key = self._record_key()
        if key is None:
            return None
        rec = {"schema": "nuxel.fingerprint-enrollment/1", "present": True,
               "label": label or "Fingerprint", "enrolled_at": time.time(),
               "sensor": "QBT2000"}
        rec["mac"] = hmac.new(key, json.dumps(
            {k: rec.get(k) for k in ("present", "label", "enrolled_at", "schema")},
            sort_keys=True).encode(), hashlib.sha256).hexdigest()
        os.makedirs(os.path.dirname(self.record_path), exist_ok=True)
        os.chmod(os.path.dirname(self.record_path), 0o700)
        tmp = self.record_path + ".tmp"
        with open(tmp, "w") as fh:
            json.dump(rec, fh, indent=2, sort_keys=True)
        os.chmod(tmp, 0o600)
        os.replace(tmp, self.record_path)
        return rec

    def _delete_record(self) -> None:
        try:
            os.unlink(self.record_path)
        except OSError:
            pass

    # ----------------------------------------------------------------- status
    def status(self) -> Dict[str, Any]:
        with self._lock:
            sensor = self._sensor()
            ta = self._ta()
            # Legacy Vault records are not secure slot inventory. Never read
            # them or contact Secret Service on status/authentication paths.
            # No real adapter is implemented. Diagnostic metadata cannot enable authentication.
            ready = False
            if ready:
                state, blocker = "READY", None
            elif not sensor["detected"]:
                state = "NOT_SUPPORTED_ON_DEVICE"
                blocker = "no qbt2000 fingerprint device/driver node is exposed"
            else:
                state = "BLOCKED_NATIVE_BACKEND"
                blocker = ("Sensor/driver detected; a verified native fingerprint "
                           "backend is unavailable. Trusted storage readiness, "
                           "trustlet acceptance and enrollment authorization "
                           "must be established before scanning. PIN remains available.")
            return {
                "success": True,
                "schema": "nuxel.fingerprint-status/2",
                "supported": bool(ready),
                "ready": bool(ready),
                "state": state,
                "sensor": sensor,
                "provider": ta,
                "provider_id": "teegris-qbt2000-ta" if ready else None,
                # These are implementation gaps, not live readiness attestations.
                # Neither firmware inventory nor historical diagnostic success
                # is an input to any authentication decision.
                "native_integration": {
                    "architecture": "native-linux-normal-world+samsung-secure-world",
                    "context": "diagnostic_only",
                    "storage": "BLOCKED_STORAGE_ABI",
                    "service_authorization": "NOT_ESTABLISHED",
                    "secure_driver_lifecycle": "NOT_IMPLEMENTED",
                    "fingerprint_session": "NOT_ESTABLISHED",
                    "enrollment_authority": "NOT_ESTABLISHED",
                    "authenticated_result_channel": "NOT_IMPLEMENTED",
                    "live_qualification": False,
                },
                "enrolled": False,
                "enrollment_record": None,
                "enrollment_record_verified": None,
                "enrolled_at": None,
                "slots": [],
                "enrollment_supported": False,
                "enrollment_requires": "verified_secure_provider+owner_authorization+pin_fallback",
                "match_supported": False,
                "deletion_supported": False,
                "test_supported": False,
                "unlock_supported": bool(ready),
                "pin_fallback_required": True,
                "vault": {"state": "not_queried", "required_for_authentication": False},
                "vault_state": "not_required",
                "template_policy": "no template/raw image ever leaves the TEE; without "
                                   "the TEE TA no match is reported",
                "blocker": blocker,
                "detail": blocker,
                "sensor_artwork": SENSOR_ARTWORK,
                "source": "fingerprint_provider",
            }

    def _refuse_match(self) -> Dict[str, Any]:
        st = self.status()
        return {"success": False, "authenticated": False,
                "error": "secure_provider_unavailable",
                "state": st["state"], "blocker": st["blocker"],
                "detail": "no match is reported without the TEEGris fingerprint TA",
                "provider_ready": st["ready"]}

    def _refuse_enroll(self) -> Dict[str, Any]:
        st = self.status()
        st["success"] = False
        st["error"] = st["blocker"] or "secure fingerprint provider unavailable"
        return st

    # --------------------------------------------------------------- enroll
    def cer_start(self, label: str = "Fingerprint") -> Dict[str, Any]:
        return self._refuse_enroll()

    def cer_touch(self, edge: str = "", token: str = "") -> Dict[str, Any]:
        return self._refuse_enroll()

    def cer_commit(self, token: str = "") -> Dict[str, Any]:
        return self._refuse_enroll()

    def enroll(self, label: str = "Fingerprint") -> Dict[str, Any]:
        return self._refuse_enroll()

    def delete(self, slot_id: str = "") -> Dict[str, Any]:
        # Preserve historical metadata for migration; never claim secure erase.
        return {"success": False, "deleted": False,
                "error": "secure_provider_unavailable",
                "detail": "secure template deletion cannot be verified"}

    def cancel(self) -> Dict[str, Any]:
        with self._lock:
            self._ceremony = None
            return {"success": True, "cancelled": True}

    def test(self, unlock: bool = False) -> Dict[str, Any]:
        return self._refuse_match()


_PROVIDER: Optional[FingerprintProvider] = None


def get_provider() -> FingerprintProvider:
    global _PROVIDER
    if _PROVIDER is None:
        _PROVIDER = FingerprintProvider()
    return _PROVIDER


def handle(verb: str, params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    params = params or {}
    p = get_provider()
    if verb in ("status", "get"):
        return p.status()
    if verb in ("vault-status",):
        return {"success": True, **p.keyring_status()}
    if verb == "ceremony-start":
        return p.cer_start(str(params.get("label", "Fingerprint")))
    if verb == "ceremony-touch":
        return p.cer_touch(str(params.get("edge", "")), str(params.get("token", "")))
    if verb in ("ceremony-commit", "enroll-record"):
        return p.cer_commit(str(params.get("token", "")))
    if verb == "enroll":
        return p.enroll(str(params.get("label", "Fingerprint")))
    if verb in ("delete", "remove"):
        return p.delete(str(params.get("slot_id", "")))
    if verb == "cancel":
        return p.cancel()
    if verb in ("test", "verify", "authenticate"):
        return p.test(bool(params.get("unlock")))
    return {"success": False, "error": "unknown fingerprint verb", "verb": verb}
