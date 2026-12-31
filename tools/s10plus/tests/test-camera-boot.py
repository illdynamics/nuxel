#!/usr/bin/env python3
"""Offline persistence/startup and package-lifecycle regressions.

These tests run entirely against disposable filesystem roots and fake
systemd/pipewire state.  They prove fail-closed validation, bounded startup,
idempotent retries, duplicate-start protection, crash recovery and revocation
handling.  They never open a camera node and never claim physical startup."""
from __future__ import annotations

import fcntl
import hashlib
import importlib.machinery
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[3]
RUNTIME = ROOT / "services/nuxel-s10/bin/nuxel-camera-runtime"
STARTUP = ROOT / "shell/nuxel-camera-portal/nuxel-camera-startup"
PROVIDER = ROOT / "shell/nuxel-camera-portal/nuxel_camera_provider.py"
INSTALLER = ROOT / "shell/nuxel-camera-portal/install-camera-provider.sh"
UNIT = ROOT / "shell/nuxel-camera-portal/systemd/nuxel-camera-provider.service"
BOOT_UNIT = ROOT / "services/nuxel-s10/systemd/nuxel-camera-boot.service"
RUNTIME_UNIT = ROOT / "services/nuxel-s10/systemd/nuxel-camera-runtime.service"


def load(name, path):
    loader = importlib.machinery.SourceFileLoader(name, str(path))
    spec = importlib.util.spec_from_loader(name, loader)
    mod = importlib.util.module_from_spec(spec)
    loader.exec_module(mod)
    return mod


class StartupContract(unittest.TestCase):
    def test_provider_unit_has_bounded_start_and_recovery_gate(self):
        text = UNIT.read_text()
        for needle in (
            "Requires=nuxel-camera-runtime.service",
            "Requires=nuxel-camera-boot.service",
            "ExecStartPre=/usr/libexec/nuxel/nuxel-camera-startup --check-only",
            "Restart=on-failure",
            "StartLimitBurst=4",
            "NUXEL_CAMERA_IDLE_STREAMOFF=5",
            "ProtectSystem=strict",
            "NoNewPrivileges=yes",
        ):
            self.assertIn(needle, text)
        boot = BOOT_UNIT.read_text()
        self.assertIn("RemainAfterExit=yes", boot)
        self.assertIn("ExecStart=/usr/lib/nuxel/nuxel-camera-runtime --recover", boot)
        self.assertIn("WantedBy=nuxel-camera-provider.service", boot)
        rt = RUNTIME_UNIT.read_text()
        self.assertIn("ConditionPathExists=/etc/nuxel/privacy/camera.json", rt)
        self.assertNotIn("After=multi-user.target", rt)

    def test_session_does_not_directly_bypass_runtime_dependency(self):
        session = (ROOT / "tools/s10plus/a45/nuxel-session.sh").read_text()
        self.assertIn("systemctl --no-block start nuxel-camera-boot.service", session)
        self.assertNotIn("systemctl --no-block start nuxel-camera-provider.service", session)

    def test_startup_helper_checks_only_and_rejects_missing_or_blocked_inputs(self):
        mod = load("camera_startup", STARTUP)
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            capture = base / "video0"
            capture.write_text("fixture\n")
            caldir = base / "cal"
            caldir.mkdir()
            (caldir / "s5k2l4-rear-main.json").write_text(json.dumps({
                "role": "rear_main", "sensor": "S5K2L4",
                "capture": str(capture), "width": 2016, "height": 1512}))
            provider, runtime, privacy = base / "provider", base / "runtime", base / "privacy.json"
            provider.write_text("#!/bin/sh\n")
            runtime.write_text("#!/bin/sh\n")
            provider.chmod(0o755)
            runtime.chmod(0o755)
            privacy.write_text(json.dumps({"blocked": False}))
            old = {k: getattr(mod, k) for k in ("ROLE_DIR", "PROVIDER", "RUNTIME", "PRIVACY")}
            mod.ROLE_DIR, mod.PROVIDER, mod.RUNTIME, mod.PRIVACY = (
                str(caldir), str(provider), str(runtime), str(privacy))
            try:
                self.assertTrue(mod.validate("rear_main"))
                privacy.write_text(json.dumps({"blocked": True}))
                with self.assertRaisesRegex(ValueError, "privacy is blocked"):
                    mod.validate("rear_main")
                with self.assertRaises(ValueError):
                    mod.validate("unknown")
                privacy.write_text("not json")
                with self.assertRaisesRegex(ValueError, "privacy policy unavailable"):
                    mod.validate("rear_main")
                (caldir / "s5k2l4-rear-main.json").unlink()
                privacy.write_text(json.dumps({"blocked": False}))
                with self.assertRaisesRegex(ValueError, "calibration unavailable"):
                    mod.validate("rear_main")
            finally:
                for k, v in old.items():
                    setattr(mod, k, v)

    def test_provider_validation_fails_closed_for_missing_or_mismatched_role_manifest(self):
        mod = load("camera_provider_startup", PROVIDER)
        old = {k: getattr(mod, k, None) for k in ("PRIVACY_POLICY", "SENSOR_ROLES")}
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            capture = base / "video0"
            capture.write_text("fixture-node")
            privacy = base / "privacy.json"
            privacy.write_text(json.dumps({"blocked": False}))
            manifest = base / "runtime-approved.json"
            manifest.write_text(json.dumps({"2l4": "hash"}))
            mod.PRIVACY_POLICY = str(privacy)
            old_manifest = os.environ.get("NUXEL_CAMERA_RUNTIME_APPROVAL")
            os.environ["NUXEL_CAMERA_RUNTIME_APPROVAL"] = str(manifest)
            try:
                cal = {"role": "rear_main", "sensor": "S5K2L4", "capture": str(capture)}
                mod._validate_role_startup("rear_main", cal)
                manifest.unlink()
                with self.assertRaisesRegex(mod.ProviderError, "missing or malformed"):
                    mod._validate_role_startup("rear_main", cal)
                manifest.write_text(json.dumps({"config": "hash"}))
                with self.assertRaisesRegex(mod.ProviderError, "does not approve 2l4"):
                    mod._validate_role_startup("rear_main", cal)
                privacy.write_text(json.dumps({"blocked": True}))
                with self.assertRaisesRegex(mod.ProviderError, "privacy"):
                    mod._validate_role_startup("rear_main", cal)
                with self.assertRaises(mod.ProviderError):
                    mod._validate_role_startup("rear_main", {"role": "rear_main", "sensor": "WRONG", "capture": str(capture)})
            finally:
                if old_manifest is None:
                    os.environ.pop("NUXEL_CAMERA_RUNTIME_APPROVAL", None)
                else:
                    os.environ["NUXEL_CAMERA_RUNTIME_APPROVAL"] = old_manifest
                for k, v in old.items():
                    setattr(mod, k, v)

    def test_fifo_launcher_has_bounded_retry_and_real_state_check(self):
        src = (ROOT / "tools/s10plus/a45/nuxel-pwa-host.c").read_text()
        for needle in (
            "LAUNCH_DEFERRED id=%s (webview not ready)",
            "LAUNCH_FAILED id=%s (webview unavailable after bounded retry)",
            "A.getApp?A.getApp('%s'):null",
            "window.__nuxelLastLaunchRefusal",
        ):
            self.assertIn(needle, src)
        self.assertIn("return false;", (ROOT / "pwa/nuxel-home/js/apps.js").read_text())
        self.assertNotIn("window.appRegistry && window.appRegistry.launchApp", src)

    def test_runtime_recover_has_bounded_lock_and_fence(self):
        src = RUNTIME.read_text()
        for needle in ("def reset_to_default():", "handoff_fence(True)",
                       "camera busy: another streaming client owns the stack",
                       "require({'rear_main', 'rear_wide', front}.issubset(actual)",
                       "--recover"):
            self.assertIn(needle, src)

    def test_packaging_installs_tracked_boot_gate(self):
        rootfs = (ROOT / "images/s10plus/build-phone-rootfs-inside-fedora.sh").read_text()
        for needle in ("nuxel-camera-boot.service", "nuxel-camera-startup",
                       "nuxel-camera-provider.service", "nuxel-camera-portal-impl",
                       "nuxel-camera-set-role"):
            self.assertIn(needle, rootfs)
        for name in ("nuxel_camera_provider.py", "nuxel_camera_portal_impl.py"):
            self.assertIn("install -Dm0755 /nuxel/shell/nuxel-camera-portal/" + name, rootfs)
        self.assertIn("ln -sfn /usr/lib/systemd/system/nuxel-camera-provider.service", rootfs)
        pkg = (ROOT / "tools/s10plus/a43/package-live.py").read_text()
        for needle in ("services/nuxel-s10/systemd/nuxel-camera-boot.service",
                       "shell/nuxel-camera-portal/nuxel-camera-startup",
                       "shell/nuxel-camera-portal/nuxel_camera_provider.py"):
            self.assertIn(needle, pkg)


class LifecycleRoots(unittest.TestCase):
    def test_installer_supports_staged_reinstall_backup_and_ownership(self):
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            stage = base / "root"
            old = stage / "usr/libexec/nuxel/nuxel_camera_provider.py"
            old.parent.mkdir(parents=True)
            old.write_text("old provider\n")
            pre_isp, pre_lib = base / "isp", base / "lib.so"
            pre_isp.write_text("#!/bin/sh\n")
            pre_lib.write_text("fixture library\n")
            env = dict(os.environ, NUXEL_CAMERA_PREBUILT_ISP=str(pre_isp),
                       NUXEL_CAMERA_PREBUILT_LIB=str(pre_lib))
            for _ in range(3):
                subprocess.run(["sh", str(INSTALLER), "--root", str(stage)],
                               check=True, env=env, capture_output=True, text=True)
            installed = stage / "usr/libexec/nuxel/nuxel_camera_provider.py"
            self.assertEqual(installed.read_bytes(), PROVIDER.read_bytes())
            self.assertEqual(installed.stat().st_mode & 0o777, 0o755)
            self.assertTrue(list(installed.parent.glob("*.bak-camera-provider-*")))
            self.assertFalse((stage / "etc/systemd/system/nuxel-camera-boot.service").is_symlink())
            media = stage / "home/nuxel/Pictures/Camera/keep.jpg"
            media.parent.mkdir(parents=True)
            media.write_bytes(b"owner-media")
            subprocess.run(["sh", str(INSTALLER), "--root", str(stage)],
                           check=True, env=env, capture_output=True, text=True)
            self.assertEqual(media.read_bytes(), b"owner-media")
            # Normal removal owns only installed artifacts; media remains.
            subprocess.run(["sh", str(INSTALLER), "--root", str(stage), "--uninstall"],
                           check=True, capture_output=True, text=True)
            installed = stage / "usr/libexec/nuxel/nuxel_camera_provider.py"
            self.assertFalse(installed.exists())
            self.assertTrue(list(stage.rglob("*.bak-camera-provider-*")) == [])
            self.assertEqual(media.read_bytes(), b"owner-media")
            # Reinstall after removal restores the exact package bytes.
            subprocess.run(["sh", str(INSTALLER), "--root", str(stage)],
                           check=True, env=env, capture_output=True, text=True)
            self.assertEqual(installed.read_bytes(), PROVIDER.read_bytes())

    def test_staged_installer_rejects_live_host_roots(self):
        for bad in ("/", "/etc", "/usr", "/var", "/run"):
            p = subprocess.run(["sh", str(INSTALLER), "--root", bad],
                               capture_output=True, text=True)
            self.assertNotEqual(p.returncode, 0, bad)

    def test_fail_closed_manifest_and_asset_validation(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            cal = root / "s5k2l4-rear-main.json"
            cap = root / "capture"
            cap.write_text("fixture\n")
            cal.write_text(json.dumps({"role": "rear_main", "sensor": "S5K2L4",
                                       "capture": str(cap), "width": 2016, "height": 1512}))
            approval = root / "runtime-approved.json"
            approval.write_text(json.dumps({"2l4": hashlib.sha256(b"firmware").hexdigest()}))
            mod = load("camera_runtime_boot", RUNTIME)
            mod.APPROVAL = approval
            mod.SWITCH_DIR = str(root / "run")
            mod.SWITCH_MUTEX = str(root / "run/switch.lock")
            mod.SWITCH_OWNER = str(root / "run/owner.json")
            mod.SWITCH_UID = os.getuid()
            mod._lock_dir()
            mod.verify_loaded = lambda: json.loads(approval.read_text())
            mod.open_camera_clients = lambda: []
            mod.handoff_fence = lambda enable: None
            lock = open(mod.SWITCH_MUTEX, "a+")
            fcntl.flock(lock.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            try:
                with self.assertRaisesRegex(ValueError, "camera busy"):
                    mod.reset_to_default()
            finally:
                fcntl.flock(lock.fileno(), fcntl.LOCK_UN)
                lock.close()

    def test_duplicate_start_and_crash_state_are_bounded(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            mod = load("camera_runtime_state", RUNTIME)
            mod.SWITCH_DIR = str(root / "run")
            mod.SWITCH_MUTEX = str(root / "run/switch.lock")
            mod.SWITCH_OWNER = str(root / "run/owner.json")
            mod.SWITCH_UID = os.getuid()
            mod._lock_dir()
            Path(mod.SWITCH_OWNER).write_text(json.dumps(
                {"sensor": "rear_main", "pid": 999999}))
            self.assertEqual(mod.switch_status()["owner"]["sensor"], "rear_main")
            lock = open(mod.SWITCH_MUTEX, "a+")
            fcntl.flock(lock.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            try:
                self.assertTrue(mod.switch_status()["busy"])
                with self.assertRaisesRegex(ValueError, "camera busy"):
                    mod._require_idle()
            finally:
                fcntl.flock(lock.fileno(), fcntl.LOCK_UN)
                lock.close()
            self.assertFalse(mod.switch_status()["busy"])
            mod._require_idle()

    def test_boot_gate_recovers_without_opening_devices(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            mod = load("camera_runtime_recover", RUNTIME)
            mod.SWITCH_DIR = str(root / "run")
            mod.SWITCH_MUTEX = str(root / "run/switch.lock")
            mod.SWITCH_OWNER = str(root / "run/owner.json")
            mod.SWITCH_UID = os.getuid()
            mod.MODULE = root / "module"
            (mod.MODULE / "s5k_cis/parameters").mkdir(parents=True)
            (mod.MODULE / "exynos9820_csis/parameters").mkdir(parents=True)
            (mod.MODULE / "exynos9820_csis/parameters/handoff").write_text("N\n")
            for name in ("rear_tele", "front_main", "front_aux"):
                (mod.MODULE / "s5k_cis/parameters" / name).write_text("Y\n")
            mod.BUS = root
            bound = set()
            def is_bound(bus, dev, driver):
                return dev in bound and driver == "s5k-cis"
            def write_sysfs(path, value):
                dev = str(value).strip()
                if path.name == "bind":
                    bound.add(dev)
                else:
                    bound.discard(dev)
            mod.bound = is_bound
            mod._bound_sensors = lambda: sorted(
                s for s, spec in mod.SWITCHES.items() if spec[0] in bound)
            mod.write_sysfs = write_sysfs
            mod.wait_driver = lambda bus, dev, driver: None
            mod.wait_unbound = lambda dev: None
            mod.open_camera_clients = lambda: []
            mod.verify_loaded = lambda: {"2l4": "h", "3p9": "h", "3j1": "h", "4ha": "h",
                                          "3m3": "h", "release": "fixture"}
            def fence(enable):
                (mod.MODULE / "exynos9820_csis/parameters/handoff").write_text(
                    "Y\n" if enable else "N\n")
            mod.handoff_fence = fence
            bound.update({"6-002d", "2-0010"})  # interrupted switch state
            got = mod.reset_to_default()
            self.assertEqual(got, ["front_main", "rear_main", "rear_wide"])
            def unexpected_write(*args):
                self.fail("repeat recovery disturbed an already-correct binding")
            mod.write_sysfs = unexpected_write
            self.assertEqual(mod.reset_to_default(), got)
            for name in ("front_main", "front_aux"):
                (mod.MODULE / "s5k_cis/parameters" / name).write_text("N\n")
            with self.assertRaisesRegex(ValueError, "no armed front"):
                mod.reset_to_default()
            self.assertEqual(bound, {"0-0010", "1-002d", "2-0010"})
            self.assertEqual(
                (mod.MODULE / "exynos9820_csis/parameters/handoff").read_text(), "N\n")


if __name__ == "__main__":
    unittest.main(verbosity=2)
