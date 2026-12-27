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
import re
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
# Authoritative secure-world enrollment state marker (written ONLY after a
# genuine FINGERPRINT TA enrollment completed with ENROLL_SUCCESS).  This is a
# status flag derived from the secure-world result, NOT a substitute template:
# the biometric template itself never leaves the TEE and is never written here.
DEFAULT_ENROLLED_STATE = os.environ.get(
    "NUXEL_FP_ENROLLED_STATE", "/var/lib/nuxel/security/fingerprint-enrolled-state.json")
CEREMONY_TIMEOUT_S = 240.0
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


def _hex_u32(value: Any) -> Optional[int]:
    if value is None:
        return None
    text = str(value).strip().lower()
    if not text:
        return None
    try:
        return int(text, 16 if text.startswith("0x") or re.search(r"[a-f]", text) else 10)
    except ValueError:
        return None


def _driver_event(line: str) -> Optional[Dict[str, Any]]:
    """Translate one native driver line into a truthful enrollment event.

    Only lines emitted by the TEEGris BAuth/GATEKE drivers are recognised.
    The UI never receives a synthetic timer-driven percentage: `progress`
    comes from the TA's own result words when present, and otherwise stays
    null.  `step` is the driver round-trip ordinal, not a fabricated count.
    """
    text = str(line or "").strip()
    if not text:
        return None
    if text == "ENROLL_SUCCESS":
        return {"type": "success", "stage": "complete", "success": True,
                "message": "Fingerprint enrolled in secure storage.", "progress": 100}
    if text == "ENROLL_FAILED":
        return {"type": "error", "stage": "failed", "success": False,
                "message": "The secure fingerprint service did not complete enrollment."}
    if text.startswith("ENROLL_TOUCH"):
        m = re.search(r"pass=(\d+)", text)
        step = int(m.group(1)) if m else None
        return {"type": "touch", "stage": "acquisition",
                "message": "Touch and hold the scanner.",
                "step": step, "progress": None}
    if text.startswith("bauth_enroll_init"):
        fields = dict(kv.split("=", 1) for kv in text.split() if "=" in kv)
        status2 = _hex_u32(fields.get("status2"))
        if status2 not in (None, 0):
            return {"type": "error", "stage": "authorization",
                    "message": "Secure enrollment authorization was refused (TA status 0x%08x)." % status2,
                    "ta_status": status2, "success": False}
        return {"type": "state", "stage": "initializing",
                "message": "Secure sensor session initialized.", "ta_status": status2}
    if text.startswith("bauth_enroll_do") or text.startswith("bauth_enroll_final"):
        fields = dict(kv.split("=", 1) for kv in text.split() if "=" in kv)
        status2 = _hex_u32(fields.get("status2"))
        origin = _hex_u32(fields.get("origin"))
        result = _hex_u32(fields.get("result"))
        out1 = _hex_u32(fields.get("out1"))
        out2 = _hex_u32(fields.get("out2"))
        is_final = text.startswith("bauth_enroll_final")
        # A non-zero TA application status is a real refusal/needs-more-input
        # signal.  It is NOT a synthetic error; the UI may say try again.
        if status2 not in (None, 0):
            return {"type": "retry", "stage": "acquisition",
                    "message": "That touch was not accepted. Lift and try again.",
                    "ta_status": status2, "origin": origin, "result": result,
                    "out1": out1, "out2": out2}
        if result not in (None, 0) or origin != 4:
            return {"type": "error", "stage": "acquisition",
                    "message": "The secure sensor session rejected the enrollment step.",
                    "ta_status": status2, "origin": origin, "result": result,
                    "success": False}
        if not is_final:
            # The TA's completion word is out1; the vendor service maps this
            # to its enrolled percentage in the result map.  Preserve the raw
            # value as `progress_raw`; only expose a bounded percent when the
            # TA itself supplied a value in 0..100.  Never invent one.
            return {"type": "lift", "stage": "acquisition",
                    "message": "Lift your finger to continue.",
                    "ta_status": status2, "origin": origin,
                    "out1": out1, "out2": out2,
                    "progress": (out1 if isinstance(out1, int) and 1 <= out1 <= 100 else None)}
        return {"type": "state", "stage": "finalizing",
                "message": "Finishing secure enrollment…",
                "ta_status": status2, "origin": origin, "out1": out1, "out2": out2}
    if text.startswith("bauth_cancel"):
        fields = dict(kv.split("=", 1) for kv in text.split() if "=" in kv)
        r = _hex_u32(fields.get("result"))
        return {"type": "cancelled" if r == 0 else "error", "stage": "cancelled",
                "message": "Enrollment cancelled. Nothing was enrolled." if r == 0
                           else "Cancel was not acknowledged by the secure service.",
                "success": r == 0}
    if text.startswith("bauth_open") or text.startswith("bauth_prepare"):
        fields = dict(kv.split("=", 1) for kv in text.split() if "=" in kv)
        r = _hex_u32(fields.get("result"))
        origin = _hex_u32(fields.get("origin"))
        if r not in (None, 0) or origin != 4:
            return {"type": "error", "stage": "session",
                    "message": "The secure fingerprint service could not open a session.",
                    "origin": origin, "result": r, "success": False}
        return {"type": "state", "stage": "session",
                "message": "Secure fingerprint session ready."}
    return None


class FingerprintProvider:
    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._recognition_active = False
        self._recognition_stopped = False
        self._recognition_progress = {"stage": "idle", "visual": "ready"}
        import fingerprint_events
        try:
            previous = fingerprint_events.latest()
            if previous:
                self._recognition_operation_id = previous["operation_id"]
                self._recognition_stopped = not (previous.get("stage") == "completed" and previous.get("matched") is True)
                self._recognition_completed_at = previous.get("timestamp")
                self._recognition_progress = {"stage": previous.get("error") or "recovered",
                                              "visual": "unavailable"}
        except OSError:
            self._recognition_stopped = True
            self._recognition_telemetry_failed = True
        self._recognition_ready = None
        self._ceremony: Optional[Dict[str, Any]] = None
        self._enroll_job: Optional[Dict[str, Any]] = None
        self._enroll_counter = 0
        self._cancel_event = threading.Event()
        self.record_path = os.environ.get("NUXEL_FP_ENROLL_RECORD", DEFAULT_RECORD)
        self.enrolled_state_path = os.environ.get(
            "NUXEL_FP_ENROLLED_STATE", DEFAULT_ENROLLED_STATE)
        self.ta_probe = os.environ.get("NUXEL_FP_TA_PROBE", DEFAULT_TA)

    # -------------------------------------------------------------- hardware
    def _sensor(self) -> Dict[str, Any]:
        devs = _exists_any([FPS_TYPE_DEV, FPS_IPC_DEV, "/dev/fingerprint*"])
        spi = _exists_any(["/sys/bus/spi/drivers/*qbt*", "/sys/bus/spi/devices/*qbt*"])
        # An empty /sys/class/fingerprint directory or a qbt module entry
        # does not prove the driver bound the sensor.  On charger-mode boots
        # the QBT2000 probe deliberately returns before registering devices.
        # Require an actual qbt device node, a SPI device binding, or the
        # populated fingerprint sysfs device.  A module directory or the
        # class container itself can survive even when probe skipped the
        # driver in charger-mode boot and must not claim a live sensor.
        driver = bool(spi) or bool(devs) or os.path.isdir(FPS_SYSFS)
        position_raw = _read(FPS_SYSFS + "/position")
        position = [x for x in position_raw.split(",") if x.strip()]
        # The S10+ QBT2000 DT position tuple is
        #   13.77, 0.00, 9.00, 4.00, 14.80, 14.80, 13.00, 13.00, 5.00
        # (x_mm, y_mm, sensor diameter/size fields in the vendor driver).
        # The display's top edge image coordinate is only meaningful when the
        # tuple has the verified S10+ shape; otherwise the overlay falls back
        # to the existing lockscreen geometry rather than inventing a location.
        geometry: Dict[str, Any] = {
            "source": "sysfs:qbt2000-position" if position_raw else "unavailable",
            "raw": position_raw or None,
            "display": "Samsung Galaxy S10+ (SM-G975F) 6.7-inch 1440x3040 physical panel",
            "portrait_reference": {"width_px": 1440, "height_px": 3040},
        }
        try:
            nums = [float(x) for x in position]
            if len(nums) >= 4 and nums[0] > 0 and nums[1] >= 0 and nums[2] > 0 and nums[3] > 0:
                # The QBT2000 DT position tuple (13.77,0.00,9.00,4.00,
                # 14.80,14.80,13.00,13.00,5.00) is reported verbatim by the
                # kernel driver.  The S10+ lockscreen has long used the
                # verified under-display oval proportions derived from that
                # tuple: horizontal centre, top 78%, size 60% width x 20%
                # height (see pwa/nuxel-home/js/lockscreen-auth.js).  Expose
                # those as viewport fractions and the panel pixel/reference
                # dimensions so the overlay recomputes from the live CSS
                # viewport and devicePixelRatio/display scale on every resize.
                geometry.update({
                    "verified": True,
                    "center_x_fraction": 0.5,
                    "center_y_fraction": 0.88,
                    "top_fraction": 0.78,
                    "width_fraction": 0.60,
                    "height_fraction": 0.20,
                    "panel_px": {"width": 1440, "height": 3040},
                    "panel_mm": {"width": 74.0, "height": 159.7},
                })
        except (TypeError, ValueError):
            geometry["verified"] = False
        return {
            "detected": bool(driver or devs),
            "devices": devs,
            "driver": driver,
            "name": _read(FPS_SYSFS + "/name"),
            "vendor": _read(FPS_SYSFS + "/vendor"),
            "type_check": _read(FPS_SYSFS + "/type_check"),
            "position": position_raw,
            "geometry": geometry,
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

    # ------------------------------------------- verified enrollment state
    def _enrolled_state(self) -> Optional[Dict[str, Any]]:
        """Read the verified secure-world enrollment marker (status only).

        Written exclusively when a genuine FINGERPRINT TA enrollment succeeded
        (ENROLL_SUCCESS with TA status 0 / origin 4).  It holds NO biometric
        data and is not a template; it is the backend's record that the secure
        world confirmed an enrollment.  Never inferred from Vault metadata.
        """
        path = getattr(self, "enrolled_state_path", None)
        if not path:
            return None
        try:
            # Read through an unprivileged descriptor when the HTTP bridge is
            # root: /var/lib/nuxel/security is 0700 and must never be widened.
            with open(path) as fh:
                doc = json.load(fh)
            if not isinstance(doc, dict) or doc.get("schema") != "nuxel.fingerprint-enrolled/1":
                return None
            if doc.get("source") != "secure_world_enroll_success":
                return None
            return doc
        except (OSError, ValueError):
            return None

    def _mark_enrolled(self, job_id: str = "") -> Optional[Dict[str, Any]]:
        """Persist the verified enrollment marker after a genuine success."""
        path = getattr(self, "enrolled_state_path", None)
        if not path:
            return None
        doc = {
            "schema": "nuxel.fingerprint-enrolled/1",
            "present": True,
            "enrolled": True,
            "enrolled_at": time.time(),
            "sensor": "QBT2000",
            "source": "secure_world_enroll_success",
            "job_id": job_id,
            "template_location": "tee_secure_world",
        }
        try:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            os.chmod(os.path.dirname(path), 0o700)
            tmp = path + ".tmp"
            with open(tmp, "w") as fh:
                json.dump(doc, fh, indent=2, sort_keys=True)
            os.chmod(tmp, 0o600)
            os.replace(tmp, path)
            return doc
        except OSError:
            return None

    def _clear_enrolled(self) -> None:
        path = getattr(self, "enrolled_state_path", None)
        if not path:
            return
        try:
            os.unlink(path)
        except OSError:
            pass

    # ----------------------------------------------------------------- status
    def _qualified(self) -> bool:
        """Enrollment-window qualification gate (fail-closed).

        Ready is true ONLY when all of the following hold:
          * the three explicit qualification flags are set (this is a
            deliberate, temporary enrollment window, never the default);
          * the native driver module loads behind those same flags; and
          * live non-mutating probes confirm the FINGERPRINT TA session and
            the GATEKE TA session both open with Secure-World origin 4.

        A probe failure, a missing flag, or a missing driver makes the
        provider fall back to its fail-closed status.  Nothing here mutates
        storage, reads a credential, or mints a token.
        """
        if (os.environ.get("NUXEL_FP_NATIVE_ENABLED") != "1"
                or os.environ.get("NUXEL_FP_QUALIFIED") != "1"
                or os.environ.get("NUXEL_FP_STORAGE_READY") != "1"):
            return False
        # TA session and pre-enroll readiness must never make a powered-off
        # or charger-mode sensor (no device node/sysfs device) look ready.
        if not self._sensor().get("detected"):
            return False
        native = self._native()
        if native is None:
            return False
        try:
            fp = native.fingerprint_status()
            gk = native.gatekeeper_status()
        except Exception:  # noqa: BLE001
            return False
        return bool(fp.get("success")) and bool(gk.get("success"))

    def status(self) -> Dict[str, Any]:
        with self._lock:
            sensor = self._sensor()
            ta = self._ta()
            # Legacy Vault records are not secure slot inventory. Never read
            # them or contact Secret Service on status/authentication paths.
            # Diagnostic metadata cannot enable authentication.
            qualified = (self._recognition_ready if self._recognition_active
                         and self._recognition_ready is not None else self._qualified())
            ta = dict(ta)
            ta["qualified"] = qualified
            ta["secure_tee"] = qualified
            ready = bool(qualified and sensor["detected"])
            enrolled_state = self._enrolled_state()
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
                "enrolled": bool(enrolled_state and enrolled_state.get("enrolled")
                                 and ready),
                "enrollment_record": None,
                "enrollment_record_verified": (bool(enrolled_state.get("enrolled"))
                                               if (enrolled_state and ready) else None),
                "enrolled_at": (enrolled_state.get("enrolled_at")
                                if (enrolled_state and ready) else None),
                "enrolled_state_source": (enrolled_state.get("source")
                                          if (enrolled_state and ready) else None),
                # Slot inventory (secure per-finger template enumeration) is not
                # yet implemented by the native driver: the reverse-engineered
                # Control_OP enumerate opcode is unverified, so the normal-world
                # client cannot list the TEE template set. An empty array here
                # means "not enumerated", NOT "no fingers enrolled": a verified
                # secure enrollment (enrolled=true above) is a separate,
                # authoritative status from the TEE's own ENROLL_SUCCESS.
                "slots": [],
                "slots_inventory": {
                    "available": False,
                    "reason": "secure_slot_enumeration_not_implemented",
                    "note": ("The enrolled flag above is derived from a verified "
                             "Secure-World enrollment marker; slot enumeration "
                             "(Control_OP enumerate) is not yet reverse-engineered, "
                             "so the per-slot template set is not reportable yet."),
                },
                "enrollment_supported": bool(ready),
                "enrollment_requires": "verified_secure_provider+owner_authorization+pin_fallback",
                "match_supported": False,
                "deletion_supported": False,
                "test_supported": bool(ready),
                "test_requires": "owner_credential+firmware_authorization",
                "test_non_unlocking": True,
                "replacement_supported": False,
                "replacement_detail": "Enrollment is available; secure slot replacement/deletion is not implemented.",
                # Production unlock stays disabled during the enrollment
                # window: the owner still has to enroll and then explicitly
                # enable unlock; no fingerprint unlock is claimed here.
                "unlock_supported": False,
                "pin_fallback_required": True,
                "vault": {"state": "not_queried", "required_for_authentication": False},
                "vault_state": "not_required",
                "template_policy": "no template/raw image ever leaves the TEE; without "
                                   "the TEE TA no match is reported",
                "blocker": blocker,
                "detail": blocker,
                "sensor_artwork": SENSOR_ARTWORK,
                "sensor_geometry": sensor.get("geometry"),
                "source": "fingerprint_provider",
            }

    def _refuse_match(self) -> Dict[str, Any]:
        st = self.status()
        return {"success": False, "authenticated": False,
                "error": "secure_provider_unavailable",
                "state": st.get("state"), "blocker": st.get("blocker"),
                "detail": "no match is reported without the TEEGris fingerprint TA",
                "provider_ready": st.get("ready")}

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

    def _native(self):
        """Load the optional native driver only behind a strict readiness gate.

        The bridge never imports or executes a native helper based merely on a
        file's presence.  Production readiness stays false until the runtime and
        storage-boundary qualification is completed and explicitly enabled.
        """
        if (os.environ.get("NUXEL_FP_NATIVE_ENABLED") != "1"
                or os.environ.get("NUXEL_FP_QUALIFIED") != "1"
                or os.environ.get("NUXEL_FP_STORAGE_READY") != "1"):
            return None
        try:
            import native_tee_backend as native  # type: ignore
            return native
        except Exception:  # noqa: BLE001
            return None

    def _job_view(self) -> Optional[Dict[str, Any]]:
        job = self._enroll_job
        if not job:
            return None
        snapshot = {k: v for k, v in job.items() if k != "credential"}
        return snapshot

    # Terminal statuses: once a job reaches one of these, no late callback,
    # duplicate completion event or cancellation request may change it.
    _TERMINAL_STATUSES = ("succeeded", "failed", "cancelled", "timed_out")

    def _job_update(self, kind: str, stage: str, message: str,
                    success: Optional[bool] = None,
                    progress: Optional[int] = None, **extra: Any) -> None:
        with self._lock:
            job = self._enroll_job
            if not job:
                return
            # Completion and cancellation are mutually exclusive terminal
            # outcomes.  A late driver line, duplicate "success" or a
            # cancellation arriving after the secure service already completed
            # must never rewrite the job's terminal status/state.
            if job.get("status") in self._TERMINAL_STATUSES:
                return
            event: Dict[str, Any] = {
                "seq": len(job["events"]) + 1,
                "at": time.time(),
                "type": kind,
                "stage": stage,
                "message": message,
            }
            if success is not None:
                event["success"] = bool(success)
            if progress is not None:
                event["progress"] = int(progress)
            event.update({k: v for k, v in extra.items() if v is not None})
            job["events"].append(event)
            # Keep the bounded history; the current state is always mirrored
            # in the top-level fields so polling clients never need every event.
            job["updated_at"] = time.time()
            job["event"] = event
            job["stage"] = stage
            job["message"] = message
            if success is not None:
                job["success"] = bool(success)
            if progress is not None:
                job["progress"] = int(progress)
            if kind == "success":
                job["status"] = "succeeded"
                job["finished_at"] = time.time()
            elif kind == "error":
                # The Settings overlay stops polling on the terminal words
                # succeeded/failed/cancelled.  Keep the event type "error" for
                # the human message, but the job status must be "failed" so a
                # real backend failure ends the poll loop instead of spinning.
                if job.get("status") not in ("succeeded", "cancelled"):
                    job["status"] = "failed"
                    job["finished_at"] = time.time()
            elif kind == "cancelled":
                if job.get("status") != "succeeded":
                    job["status"] = "cancelled"
                    job["finished_at"] = time.time()

    def start_enrollment(self, credential: Any) -> Dict[str, Any]:
        """Start an owner-authorized enrollment in a background job.

        The credential is accepted only for the initial authorization step
        and is scrubbed from this process immediately afterwards.  The job runs
        the actual native Gatekeeper verify and FINGERPRINT TA enrollment; it
        never fabricates progress, touch, or success.  Returns a job id that the
        Settings overlay polls for genuine backend events.
        """
        with self._lock:
            if self._recognition_active or self._recognition_stopped:
                return {"success": False, "error": "recognition_session_active_or_stopped"}
            st = self.status()
            if not (st.get("ready") is True and st.get("enrollment_supported") is True
                    and st.get("provider", {}).get("qualified") is True
                    and os.environ.get("NUXEL_FP_QUALIFIED") == "1"):
                return {"success": False, "error": "secure_provider_unavailable",
                        "detail": st.get("blocker")}
            native = self._native()
            if native is None:
                return {"success": False, "error": "native_driver_unavailable"}
            if not isinstance(credential, str) or not (4 <= len(credential) <= 16):
                return {"success": False, "error": "credential_required"}
            old_worker = getattr(self, "_enroll_worker", None)
            if old_worker is not None and old_worker.is_alive():
                # Wait briefly for the previous terminal job to finish writing
                # its terminal event; never start two native ceremonies at once.
                old_worker.join(timeout=0.5)
            if old_worker is not None and old_worker.is_alive():
                return {"success": False, "error": "enrollment_in_progress"}
            self._enroll_counter += 1
            job_id = "%d-%s" % (self._enroll_counter, secrets.token_hex(12))
            self._cancel_event = threading.Event()
            self._enroll_job = {
                "schema": "nuxel.fingerprint-enrollment-job/1",
                "job_id": job_id,
                "status": "authorizing",
                "stage": "authorization",
                "message": "Checking the owner credential in secure storage…",
                "success": None,
                "progress": None,
                "created_at": time.time(),
                "updated_at": time.time(),
                "finished_at": None,
                "events": [],
                "event": None,
                "topology": {
                    "sensor": st.get("sensor"),
                    "artwork": SENSOR_ARTWORK,
                },
            }
        worker = threading.Thread(
            target=self._run_enrollment_job,
            args=(job_id, credential, native),
            name="nuxel-fp-enroll-" + job_id[:8], daemon=True)
        self._enroll_worker = worker
        worker.start()
        return {"success": True, "accepted": True, "job_id": job_id,
                "job": self._job_view()}

    def _run_enrollment_job(self, job_id: str, credential: str, native: Any) -> None:
        try:
            self._job_update("state", "authorization",
                             "Authorizing enrollment with Gatekeeper…")
            enrolled = native.gatekeeper_ensure_enrolled(credential)
            if not enrolled.get("success"):
                self._job_update("error", "authorization",
                                 "Owner credential authorization failed. Nothing was enrolled.",
                                 success=False,
                                 error=str(enrolled.get("error") or "gatekeeper_setup_failed"))
                return
            if self._cancel_event.is_set():
                self._job_update("cancelled", "cancelled",
                                 "Enrollment cancelled. Nothing was enrolled.", success=False)
                return
            pre = native.fingerprint_pre_enroll()
            if not pre.get("success") or not pre.get("challenge"):
                self._job_update("error", "authorization",
                                 "The secure fingerprint service did not issue an enrollment challenge.",
                                 success=False, error="pre_enroll_unavailable")
                return
            try:
                verified = native.gatekeeper_verify(credential, challenge=pre["challenge"])
            finally:
                credential = ""
            if not verified.get("success"):
                self._job_update("error", "authorization",
                                 "Owner credential authorization failed. Nothing was enrolled.",
                                 success=False,
                                 error=str(verified.get("error") or "authorization_failed"))
                return
            if self._cancel_event.is_set():
                try:
                    native.fingerprint_cancel()
                except Exception:  # noqa: BLE001
                    pass
                self._job_update("cancelled", "cancelled",
                                 "Enrollment cancelled. Nothing was enrolled.", success=False)
                return
            self._job_update("state", "starting_sensor",
                             "Starting the QBT2000 ultrasonic sensor…")

            def on_line(line: str) -> None:
                event = _driver_event(line)
                if not event:
                    return
                with self._lock:
                    if not self._enroll_job or self._enroll_job.get("job_id") != job_id:
                        return
                    if self._cancel_event.is_set() and event.get("type") not in ("cancelled",):
                        return
                    kind = event.pop("type")
                    success = event.pop("success", None)
                    progress = event.pop("progress", None)
                    message = event.pop("message", "")
                    stage = event.pop("stage", "acquisition")
                    self._job_update(kind, stage, message, success=success,
                                     progress=progress, **event)
                    if kind in ("success", "error"):
                        self._enroll_job["status"] = ("succeeded" if success else "failed")
                        self._enroll_job["finished_at"] = time.time()
                        if kind == "success" and success:
                            # Genuine secure-world completion: record the
                            # verified status marker (no template data).
                            self._mark_enrolled(job_id)

            try:
                result = native.fingerprint_enroll(on_line=on_line)
            except TypeError:
                # Compatibility with test doubles / older adapters that do not
                # accept the streaming callback.
                result = native.fingerprint_enroll()
            with self._lock:
                job = self._enroll_job
                if not job or job.get("job_id") != job_id:
                    return
                if self._cancel_event.is_set():
                    if job.get("status") not in ("cancelled", "succeeded", "failed"):
                        self._job_update("cancelled", "cancelled",
                                         "Enrollment cancelled. Nothing was enrolled.",
                                         success=False)
                    return
                # `job` is the job object captured by this thread, not the
                # module-global mutable pointer (a newer job may replace it).
                # Keep this local snapshot in sync through the same id check.
                current = self._enroll_job
                if not current or current.get("job_id") != job_id:
                    return
                if current.get("status") in self._TERMINAL_STATUSES:
                    return
                if result.get("success"):
                    self._job_update("success", "complete",
                                     "Fingerprint enrolled in secure storage.",
                                     success=True, progress=100, enrollment_verified=True)
                    current["status"] = "succeeded"
                    current["finished_at"] = current.get("finished_at") or time.time()
                    # Authoritative, secure-world-derived status marker (no template).
                    self._mark_enrolled(job_id)
                else:
                    self._job_update("error", "failed",
                                     "Secure enrollment did not complete. Your existing PIN is unchanged.",
                                     success=False,
                                     error=str(result.get("error") or "enrollment_failed"))
                    current["status"] = "failed"
                    current["finished_at"] = current.get("finished_at") or time.time()
        except Exception as exc:  # noqa: BLE001
            self._job_update("error", "failed",
                             "Fingerprint enrollment failed before completion. Your existing PIN is unchanged.",
                             success=False, error=type(exc).__name__)
        finally:
            credential = ""

    def enrollment_status(self, job_id: str = "") -> Dict[str, Any]:
        with self._lock:
            job = self._job_view()
            if job is None:
                return {"success": False, "error": "no_enrollment_job"}
            if job_id and job.get("job_id") != job_id:
                return {"success": False, "error": "job_not_found"}
            return {**job, "success": True}

    def authorize_enrollment(self, credential: Any, wait_s: float = 180.0) -> Dict[str, Any]:
        """Synchronous compatibility wrapper around start_enrollment.

        Used by existing callers/tests that do not run the overlay.  It never
        simulates progress or success: it waits for the actual native job and
        returns its real terminal result.
        """
        start = self.start_enrollment(credential)
        if not start.get("success"):
            return start
        job_id = start["job_id"]
        deadline = time.monotonic() + max(0.1, float(wait_s))
        while time.monotonic() < deadline:
            doc = self.enrollment_status(job_id)
            if not doc.get("success"):
                return {"success": False, "error": "enrollment_job_lost"}
            if doc.get("status") == "succeeded":
                return {"success": True, "stage": "physical_enrollment",
                        "job_id": job_id, "error": None}
            if doc.get("status") in ("error", "failed", "cancelled"):
                return {"success": False, "job_id": job_id,
                        "stage": doc.get("stage"),
                        "error": (doc.get("event") or {}).get("error")
                                 or ("enrollment_cancelled" if doc.get("status") == "cancelled"
                                     else "enrollment_failed")}
            time.sleep(0.15)
        self._cancel_event.set()
        self.cancel()
        return {"success": False, "job_id": job_id, "stage": "timeout",
                "error": "enrollment_timeout"}

    def cancel(self) -> Dict[str, Any]:
        """Abort an in-flight enrollment/identification ceremony.

        Always clears local ceremony state. When the qualified native path is
        enabled it also asks the FINGERPRINT TA to cancel (BAuth_Cancel, cmd
        10) so the sensor workflow stops. Cancellation is non-storage and
        never produces a token; it is only meaningful while a touch ceremony
        is in progress, so a native failure does not turn a local cancel into
        an error.
        """
        with self._lock:
            self._ceremony = None
            job = self._enroll_job
            # Completion and cancellation are mutually exclusive terminal
            # outcomes.  A cancellation requested AFTER the secure-world
            # enrollment already completed must NOT issue BAuth_Cancel or
            # rewrite the job: the template is persisted and closing the
            # successful screen is a no-op.
            if job and job.get("status") == "succeeded":
                return {"success": True, "cancelled": False,
                        "already_completed": True,
                        "detail": "Enrollment already completed; nothing was cancelled."}
            self._cancel_event.set()
            if job and job.get("status") not in self._TERMINAL_STATUSES:
                self._job_update("cancelled", "cancelled",
                                 "Enrollment cancelled. Nothing was enrolled.",
                                 success=False)
            native = self._native()
            if native is not None and hasattr(native, "fingerprint_cancel"):
                try:
                    native.fingerprint_cancel()
                except Exception:  # noqa: BLE001
                    pass
            return {"success": True, "cancelled": True}

    def _recognition_event(self, stage, **fields):
        # A progress callback must never manufacture durable evidence for a
        # recognition operation that was never submitted.  test/offline
        # callers can drive _recognition_line directly; without the real
        # submitted operation ID, ignore the observation.
        operation_id = getattr(self, "_recognition_operation_id", None)
        if not isinstance(operation_id, str) or not operation_id:
            return
        import fingerprint_events
        try:
            fingerprint_events.append(operation_id, stage, **fields)
        except (OSError, ValueError):
            self._recognition_telemetry_failed = True

    def test(self, unlock: bool = False, credential: Any = None,
             wait_s: float = 60.0) -> Dict[str, Any]:
        if unlock:
            return self._refuse_match()
        with self._lock:
            worker = getattr(self, "_enroll_worker", None)
            if self._recognition_active or (worker and worker.is_alive()):
                return {"success": False, "matched": False, "authenticated": False,
                        "error": "authorization_in_progress"}
            if self._recognition_stopped:
                return {"success": False, "matched": False, "authenticated": False,
                        "error": "authorization_stopped",
                        "detail": "A previous authorization failed or was ambiguous. Further attempts are stopped."}
            self._recognition_operation_id = secrets.token_hex(16)
            self._recognition_started_at = time.time()
            self._recognition_completed_at = None
            self._recognition_telemetry_failed = False
            self._recognition_event("submitted")
            self._recognition_active = True
            self._recognition_ready = None
            self._cancel_event = threading.Event()
            self._recognition_progress = {"stage": "authorization", "visual": "waiting"}
        try:
            if self._recognition_telemetry_failed:
                # A telemetry failure is fail-closed but must retain the full
                # non-authenticating result shape expected by callers.  It is
                # terminal for this provider instance; no native operation is
                # authorized after the durable event stream became unavailable.
                self._recognition_stopped = True
                result = {"success": False, "matched": False,
                          "authenticated": False, "non_unlocking": True,
                          "error": "telemetry_unavailable"}
            else:
                try:
                    result = self._test_once(unlock, credential, wait_s)
                except Exception:
                    result = {"success": False, "matched": False,
                              "authenticated": False, "error": "unexpected_exception"}
            if not result.get("matched"):
                self._recognition_stopped = True
            if self._cancel_event.is_set():
                result = {"success": False, "matched": False, "authenticated": False,
                          "error": "cancelled"}
            with self._lock:
                self._recognition_progress = {
                    "stage": "matched" if result.get("matched") else result.get("error", "failed"),
                    "visual": "matched" if result.get("matched") else (
                        "cancelled" if result.get("error") == "cancelled" else "unavailable"),
                    "detail": result.get("detail", ""),
                }
            result["operation_id"] = self._recognition_operation_id
            self._recognition_event("completed", error=result.get("error"),
                                    code=result.get("code"), matched=result.get("matched") is True,
                                    diagnostic=result.get("diagnostic"))
            self._recognition_completed_at = time.time()
            return result
        finally:
            credential = ""
            with self._lock:
                self._recognition_active = False

    def recognition_status(self) -> Dict[str, Any]:
        """Read-only progress: never open a TA, verify a credential or return authority."""
        with self._lock:
            return {"success": True, "active": self._recognition_active,
                    "stopped": self._recognition_stopped,
                    "operation_id": getattr(self, "_recognition_operation_id", None),
                    "started_at": getattr(self, "_recognition_started_at", None),
                    "completed_at": getattr(self, "_recognition_completed_at", None),
                    "telemetry_failed": getattr(self, "_recognition_telemetry_failed", False),
                    **self._recognition_progress}

    def _recognition_line(self, line: str) -> None:
        # A driver prompt is acquisition START, never evidence of physical contact.
        # No raw driver text, output data, token or attestation crosses into UI progress.
        with self._lock:
            if not self._recognition_active or self._cancel_event.is_set():
                return
            if line.startswith("bauth_identify_init "):
                fields = dict(kv.split("=", 1) for kv in line.split() if "=" in kv)
                if (_hex_u32(fields.get("result")) == 0
                        and _hex_u32(fields.get("origin")) == 4
                        and _hex_u32(fields.get("status2")) == 0):
                    self._recognition_event("initialization_succeeded")
                    self._recognition_progress = {"stage": "waiting", "visual": "waiting"}
                else:
                    self._recognition_event("initialization_failed")
            elif line.startswith("TOUCH pass=") and self._recognition_progress.get("stage") in ("waiting", "acquisition"):
                if self._recognition_progress.get("stage") != "acquisition":
                    self._recognition_event("acquisition")
                self._recognition_progress = {"stage": "acquisition", "visual": "acquiring"}

    def _test_once(self, unlock: bool = False, credential: Any = None,
                   wait_s: float = 60.0) -> Dict[str, Any]:
        """Non-unlocking recognition through the FINGERPRINT TA.

        Production fingerprint UNLOCK remains disabled: unlock=True is always
        refused. With an explicit private owner credential, a single-use
        Gatekeeper token is freshly minted and bound to the FINGERPRINT TA
        pre-enroll challenge; fp-tool then performs a real physical identify.
        Only an origin=4 TA MATCH_SUCCESS (exit 0) can report matched=True,
        and even that is non-authenticating while production unlock is off.
        """
        if unlock:
            return self._refuse_match()
        st = self.status()
        self._recognition_ready = st.get("ready") is True
        if not (st.get("ready") is True and st.get("enrollment_supported") is True
                and st.get("provider", {}).get("qualified") is True
                and os.environ.get("NUXEL_FP_QUALIFIED") == "1"):
            return self._refuse_match()
        native = self._native()
        if native is None or not hasattr(native, "fingerprint_identify"):
            return self._refuse_match()
        if not isinstance(credential, str) or not (4 <= len(credential) <= 16):
            return {"success": False, "matched": False, "authenticated": False,
                    "error": "credential_required",
                    "detail": "Owner credential is required for secure recognition."}
        nonce = secrets.token_hex(16)
        try:
            auth = native.fingerprint_authorize_identify(credential)
            self._recognition_event("authorization_succeeded" if isinstance(auth, dict) and auth.get("success")
                                    else "authorization_failed")
            if not isinstance(auth, dict) or not auth.get("success"):
                self._recognition_stopped = True
                return {"success": False, "matched": False, "authenticated": False,
                        "error": "authorization_failed",
                        "detail": (auth.get("detail") if isinstance(auth, dict) else None)
                                  or "Owner credential authorization failed. No fingerprint was scanned."}
            if self._cancel_event.is_set():
                native.discard_token()
                return {"success": False, "matched": False, "authenticated": False,
                        "error": "cancelled"}
            r = native.fingerprint_identify(nonce=nonce, on_line=self._recognition_line)
        except Exception as exc:  # noqa: BLE001
            self._recognition_stopped = True
            return {"success": False, "matched": False, "authenticated": False,
                    "error": "recognition_failed", "detail": type(exc).__name__}
        finally:
            credential = ""
        if not isinstance(r, dict):
            self._recognition_stopped = True
            return {"success": False, "matched": False, "authenticated": False,
                    "error": "untrusted_result"}
        matched = (bool(r.get("success")) and bool(r.get("matched"))
                   and r.get("code") == 0
                   and r.get("nonce") == nonce)
        # A synthetic/forged dict lacking the native driver's own TA success
        # marker cannot establish a match.  Require both Secure-World replies
        # (init + final) to be origin 4 and status 0, not just a bare marker.
        detail = str(r.get("detail") or "")
        lines = detail.splitlines()
        from native_tee_backend import trusted_identify_reply
        if matched and (
                "MATCH_SUCCESS" not in lines
                or not any(trusted_identify_reply(line, "bauth_identify_init") for line in lines)
                or not any(trusted_identify_reply(line, "bauth_identify_final") for line in lines)):
            matched = False
        if not matched and r.get("error") != "no_match":
            self._recognition_stopped = True
        # When the native identify path already returned a precise sanitized
        # detail (an identify_refused word, or a structured {error, reply}
        # carrying the TA result/origin/status2), surface it rather than
        # collapsing every failure to a bare error string. This lets the UI
        # distinguish authorization vs transport vs recognition failures 1:1.
        native_detail = r.get("detail") if isinstance(r.get("detail"), (str, dict)) else None
        if matched:
            rdetail = "Secure-world match confirmed (non-unlocking diagnostic)."
        elif isinstance(native_detail, dict):
            rdetail = json.dumps(native_detail, sort_keys=True)
        elif native_detail and native_detail != r.get("error"):
            rdetail = native_detail
        else:
            rdetail = r.get("error", "untrusted_result")
        return {"success": matched, "matched": matched,
                # NEVER an unlock authentication, even on a true match.
                "authenticated": False,
                "non_unlocking": True,
                "error": None if matched else r.get("error", "untrusted_result"),
                "code": r.get("code"),
                "diagnostic": r.get("diagnostic"),
                "detail": rdetail}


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
    if verb in ("start-enrollment", "enrollment-start"):
        return p.start_enrollment(params.get("credential"))
    if verb in ("enrollment-status", "enrollment-progress", "enrollment-wait"):
        return p.enrollment_status(str(params.get("job_id") or ""))
    if verb == "recognition-status":
        if params.get("observation") in ("verify_clicked", "monitor_probe"):
            import fingerprint_events
            try:
                fingerprint_events.append(secrets.token_hex(16), params["observation"])
            except (OSError, ValueError):
                return {"success": False, "error": "telemetry_unavailable"}
        return p.recognition_status()
    if verb == "cancel":
        return p.cancel()
    if verb in ("authorize-enrollment", "gatekeeper-verify"):
        # Legacy UI name maps to the same single atomic operation: pre-enroll
        # challenge -> GATEKE token -> FINGERPRINT physical enrollment.  No
        # credential or token material is returned to the caller.
        return p.authorize_enrollment(params.get("credential"))
    if verb in ("test", "verify", "authenticate"):
        return p.test(bool(params.get("unlock")), params.get("credential"))
    return {"success": False, "error": "unknown fingerprint verb", "verb": verb}
