"""Offline unit tests. No adb, physical storage or cross compiler needed."""
import json
import os
from pathlib import Path
import runpy
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/exynos9820"))
sys.path.insert(0, str(ROOT / "boot/beyond1ltexx"))
import beyond1
import flash
import release_devices

PROFILE = runpy.run_path(str(ROOT / "tools/s10plus/verify-fedora-phone-rootfs.py"))


def recovery():
    info = {
        "id -u": "0", "getprop ro.twrp.version": "3.7",
        "getprop ro.product.device": "beyond1lte", "getprop ro.product.name": "beyond1ltexx",
        "getprop ro.product.model": "SM-G973F", "getprop ro.hardware": "exynos9820",
        "getprop ro.boot.verifiedbootstate": "orange", "getprop ro.bootloader": "G973FTEST",
        "cat /proc/cmdline": "androidboot.revision=25 androidboot.bootloader=G973FTEST",
        "cat /sys/firmware/devicetree/base/model": "Samsung BEYOND1LTE EUR OPEN 24 board based on EXYNOS9820",
        "cat /sys/class/block/sda/size": "500000",
        "cat /proc/self/mountinfo": "1 0 0:1 / / rw - tmpfs tmpfs rw",
    }
    for part, idx in [("boot", 9), ("userdata", 28)]:
        node = f"/dev/block/sda{idx}"
        block = f"/sys/class/block/sda{idx}"
        info.update({f"readlink -f {flash.UFS}/{part}": node, f"cat {block}/uevent": "PARTNAME=" + part,
                     f"cat {block}/dev": f"8:{idx}", f"ls -A {block}/holders": "",
                     f"test -b {node} && stat -c '%t:%T' {node}": f"8:{idx:x}",
                     f"cat {block}/start": "2048" if part == "boot" else "200000",
                     f"blockdev --getsize64 {node}": "57671680", f"cat {block}/size": "112640"})
    return info


class ExynosTests(unittest.TestCase):
    def test_release_matrix(self):
        default = ["beyond2lte", "beyond1ltexx"]
        self.assertEqual(release_devices.resolve(""), default)
        self.assertEqual(release_devices.resolve("s10plus beyond1lte beyond2lte beyond1ltexx"), default)
        self.assertEqual(release_devices.resolve("g7power"), ["g7power"])
        for bad in ["*", "beyond0lte", "beyond1", "SM-G973U", "s10plus $(false)"]:
            with self.assertRaises(ValueError):
                release_devices.resolve(bad)
        workflow = (ROOT / ".github/workflows/release.yml").read_text()
        self.assertIn("runs-on: ubuntu-24.04-arm", workflow)
        self.assertIn("NUXEL_RUNTIME_ARCHIVE=", workflow)
        self.assertIn("matrix.device == 'beyond2lte' && '26' || ''", workflow)
        self.assertIn("default: 'beyond2lte beyond1ltexx'", workflow)
        publisher = workflow.split("\n  release:\n")[1]
        self.assertIn("needs.build.result == 'success'", publisher)
        self.assertNotIn("always()", publisher)
        self.assertNotIn("matrix.device", publisher)
        self.assertIn("github.ref == 'refs/heads/main'", publisher)
        self.assertIn("bash tools/release/collect-devices.sh", publisher)
        self.assertEqual(publisher.count("gh release create"), 1)
        self.assertIn("fail-fast: false", workflow)
        self.assertIn("gh release upload", publisher)

    def test_dual_release_collection(self):
        import hashlib
        tag = (ROOT / "VERSION").read_text().strip()
        devices = release_devices.resolve("")
        for qualification in ("true", "false"):
            with self.subTest(qualification=qualification), tempfile.TemporaryDirectory() as work:
                base = Path(work)
                env = dict(os.environ, DEVICES=json.dumps(devices), TAG=tag,
                           QUALIFICATION=qualification, SOURCE_SHA="abc")
                def collect():
                    return subprocess.run(["bash", ROOT / "tools/release/collect-devices.sh"],
                                          env=env, cwd=work, capture_output=True)
                for device in devices:
                    name = f"qualification-{device}-abc" if qualification == "true" else f"nuxel-{device}"
                    folder = base / "incoming" / name
                    folder.mkdir(parents=True)
                    archive = folder / f"nuxel-{tag}-{device}.tar.gz"
                    archive.write_bytes(device.encode())
                    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
                    (folder / "SHA256SUMS.txt").write_text(f"{digest}  {archive.name}\n")
                first = next((base / "incoming").glob(f"*/nuxel-{tag}-{devices[0]}.tar.gz"))
                data = first.read_bytes()
                first.unlink()
                self.assertNotEqual(collect().returncode, 0)
                first.write_bytes(b"corrupt")
                self.assertNotEqual(collect().returncode, 0)
                first.write_bytes(data)
                result = collect()
                self.assertEqual(result.returncode, 0, result.stderr)
                subprocess.run(["bash", ROOT / "tools/package-release.sh", "--version", tag,
                                "--from-assets", "--out", str(base / "dist")], cwd=work, check=True)
                sums = (base / "dist/SHA256SUMS.txt").read_text()
                for device in devices:
                    self.assertIn(f"nuxel-{tag}-{device}.tar.gz", sums)

    def test_sms_staging(self):
        names = ("nuxel-radiod", "nuxel-radio-bridge", "nuxel-ofono-bridge", "nuxel-messages")
        with tempfile.TemporaryDirectory() as tmp:
            repo, stage = Path(tmp) / "src", Path(tmp) / "root"
            out = repo / "build/out"
            out.mkdir(parents=True)
            (stage / "usr/bin").mkdir(parents=True)
            # The rootfs builder installs a native copy before the SMS pass.
            (stage / "usr/bin/nuxel-messages").write_text("old")
            for name in names:
                (out / name).write_text(name)
                (out / name).chmod(0o755)
            command = ["bash", ROOT / "tools/s10plus/a43/stage-sms-userspace.sh", stage, repo]
            env = dict(os.environ, NUXEL_RELEASE="1")
            subprocess.run(command, env=env, check=True)
            for name in names:
                link = stage / "usr/bin" / name
                self.assertTrue(link.is_symlink() and os.access(link, os.X_OK))
                self.assertEqual(link.resolve(), (stage / "usr/libexec/nuxel" / name).resolve())
                self.assertIn("/usr/bin/" + name, PROFILE["BINARIES"])
                self.assertEqual(PROFILE["read_staging"](stage, "/usr/bin/" + name), name.encode())
            fallback = repo / "tools/s10plus/s5000ap-05/nuxel-radiod"
            fallback.parent.mkdir(parents=True)
            (out / "nuxel-radiod").rename(fallback)
            result = subprocess.run(command, env=env, capture_output=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(b"build/out/nuxel-radiod", result.stderr)

    def test_selectors(self):
        for key in ["s10plus", "beyond2lte", "beyond1lte", "beyond1ltexx", "g7power", "mustang"]:
            command = 'source tools/nuxel-device-select.sh --device "$1"; echo "$NUXEL_DEVICE_KEY"'
            actual = subprocess.check_output(["bash", "-c", command, "_", key], text=True, cwd=ROOT)
            expected = {"s10plus": "beyond2lte", "beyond1lte": "beyond1ltexx"}.get(key, key)
            self.assertEqual(actual.splitlines()[-1], expected)

    def test_interval_boundaries(self):
        for revision in range(17, 256):
            self.assertEqual(flash.select(revision), min(revision, 26) if revision != 25 else 24)
        for bad in [-1, 0, 16, 256, "26", None, True]:
            with self.assertRaises(ValueError):
                flash.select(bad)

    def test_initramfs_board_identity(self):
        # Execute the shipped identity block only. Substitute a distinct stop
        # code for PID 1's wait loop and a temporary directory for the live DT.
        init = (ROOT / "boot/initramfs/init.sh").read_text()
        start = init.index('if [ -n "$NUXEL_TARGET" ]; then', init.index('stop_exynos_boot()'))
        guard = init[start:init.index('log "slot=', start)]
        script = 'stop_exynos_boot() { exit 41; }\n' + guard + '\n[ "$DEVICE" = "$NUXEL_TARGET" ]'
        with tempfile.TemporaryDirectory() as tmp:
            def identify(cmdline, overlay=24, target="beyond1ltexx"):
                model = f"Samsung BEYOND1LTE EUR OPEN {overlay} board based on EXYNOS9820"
                (Path(tmp) / "model").write_bytes(model.encode() + b"\0")
                env = dict(os.environ, NUXEL_TARGET=target, DEVICE="", NUXEL_DT=tmp, CMDLINE=cmdline)
                return subprocess.run(["sh", "-c", script], cwd=tmp, env=env, timeout=5).returncode

            loader = "androidboot.bootloader=G973FTEST"
            for rev in range(17, 256):
                line = f"root=/dev/ignored {loader} androidboot.revision={rev}"
                self.assertEqual(identify(line, flash.select(rev)), 0, rev)
            valid = f"{loader} androidboot.revision=25"
            self.assertEqual(identify(valid, 26), 41)
            self.assertEqual(identify(valid, target="beyond2lte"), 41)
            for bad in [loader, "androidboot.revision=25", valid + " " + loader,
                        "androidboot.revision= " + valid, valid + " androidboot.revision=26",
                        valid + " androidboot.bootloader=G975FTEST", "androidboot.bootloader= " + valid,
                        valid.replace("G973FTEST", "G973F"), valid.replace("G973FTEST", "G973F-bad"),
                        valid.replace("G973FTEST", "G975FTEST"), valid.replace("25", "025"),
                        valid.replace("25", "16"), valid.replace("25", "256")]:
                self.assertEqual(identify(bad), 41, bad)

    def test_initramfs_rejects_mixed_rootfs(self):
        init = (ROOT / "boot/initramfs/init.sh").read_text()
        start = init.index('    [ "$(grep \'^NUXEL_DEVICE=\'')
        script = 'stop_exynos_boot() { exit 41; }\n' + init[start:init.index("    umount /newroot", start)]
        device, board = "NUXEL_DEVICE=beyond1ltexx\n", "NUXEL_CODENAME=beyond1lte\n"
        with tempfile.TemporaryDirectory() as tmp:
            status = Path(tmp) / "status"
            env = dict(os.environ, status_file=str(status))
            for content in [device + board, device, board, device * 2 + board, device + board * 2,
                            device + board + "NUXEL_DEVICE=beyond2lte\n", device + "NUXEL_CODENAME=beyond2lte\n"]:
                status.write_text(content)
                rc = subprocess.run(["sh", "-c", script], env=env, timeout=5).returncode
                self.assertEqual(rc, 0 if content == device + board else 41, content)

    def test_real_partition_names_required(self):
        lo, loader, parts = flash.inventory(recovery().__getitem__)
        self.assertEqual((lo, loader), (24, "G973FTEST"))
        self.assertEqual(parts["userdata"][0], "/dev/block/sda28")

    def test_partition_geometry(self):
        for key, value in [
            ("cat /sys/class/block/sda28/start", "114687"),  # overlap by one sector
            ("cat /sys/class/block/sda9/start", "0"),
            ("cat /sys/class/block/sda/size", "312639"),
            ("test -b /dev/block/sda28 && stat -c '%t:%T' /dev/block/sda28", "8:9"),
        ]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                flash.inventory({**recovery(), key: value}.__getitem__)
        flash.inventory({**recovery(), "cat /sys/class/block/sda28/start": "114688"}.__getitem__)

    def test_reject_wrong_or_uncertain_handset(self):
        for key, value in [
            ("id -u", "2000"), ("getprop ro.product.model", "SM-G975F"),
            ("getprop ro.product.device", "beyond2lte"), ("getprop ro.product.name", "beyond1lte"),
            ("getprop ro.hardware", "qcom"), ("getprop ro.boot.verifiedbootstate", "green"),
            ("getprop ro.bootloader", "G975FTEST"), ("getprop ro.twrp.version", ""),
            ("cat /proc/cmdline", "androidboot.bootloader=G973FTEST"),
            ("cat /proc/cmdline", "androidboot.revision=025 androidboot.bootloader=G973FTEST"),
            ("cat /proc/cmdline", "androidboot.revision=25 androidboot.bootloader=G973FTEST androidboot.bootloader=G975FTEST"),
            ("cat /sys/firmware/devicetree/base/model", "Samsung BEYOND2LTE EUR OPEN 24 board based on EXYNOS9820"),
            ("cat /sys/class/block/sda28/uevent", "PARTNAME=efs"),
            ("ls -A /sys/class/block/sda28/holders", "dm-0"),
            ("cat /sys/class/block/sda9/size", "1"),
            ("cat /proc/self/mountinfo", "1 0 8:28 / /mnt rw - ext4 data rw"),
            (f"readlink -f {flash.UFS}/boot", "/dev/block/sda9; reboot")]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                flash.inventory({**recovery(), key: value}.__getitem__)

    @staticmethod
    def stock_header():
        header = bytearray(2048 + 65536)
        struct.pack_into("<I", header, 8, 65536)
        struct.pack_into("<I", header, 1644, 1648)
        header[:8] = b"ANDROID!"
        for pos, value in zip([12, 20, 32, 36, 40], (*beyond1.ADDRESSES, 2048, 1)):
            struct.pack_into("<I", header, pos, value)
        return header

    def test_header_mismatch(self):
        header = self.stock_header()
        flash.check_header(header)
        for idx in [0, 8, 16, 24, 12, 20, 32, 36, 40, 1644]:
            bad = header.copy()
            bad[idx] ^= 1
            with self.assertRaises(ValueError):
                flash.check_header(bad)

    def test_inventory_only_reads_boot(self):
        args = ["flash.py", "--serial", "TEST", "--inventory-only"]
        info = (24, "G973FTEST", {"boot": flash.Partition("/dev/block/sda9", len(self.stock_header()), 1048576, "8:9")})
        with mock.patch.object(sys, "argv", args), \
             mock.patch.object(flash, "inventory", return_value=info), \
             mock.patch.object(flash, "check_candidate", side_effect=AssertionError), \
             mock.patch("subprocess.check_output", return_value=self.stock_header()) as read, \
             mock.patch("subprocess.run", side_effect=AssertionError):
            flash.main()
            read.assert_called_once_with(["adb", "-s", "TEST", "exec-out", "cat",
                                          "/dev/block/sda9"], timeout=120)
            args.append("--write")
            with self.assertRaises(ValueError):
                flash.main()

    def test_user_data_readback_failure_preserves_boot(self):
        info = (24, "G973FTEST", {"boot": flash.Partition("/dev/block/sda9", len(self.stock_header()), 1048576, "8:9"),
                                  "userdata": flash.Partition("/dev/block/sda28", 4096, 2097152, "8:28")})
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            backup = folder / "backup"
            args = ["flash.py", tmp, "--serial", "TEST", "--write", "--backup", str(backup)]
            images = {}
            for name in ("boot", "userdata"):
                image = folder / name
                image.write_bytes(name.encode())
                images[name] = (image, beyond1.digest(image))
            with mock.patch.object(sys, "argv", args), \
                 mock.patch.object(sys.stdin, "isatty", return_value=True), \
                 mock.patch("builtins.input", return_value="ERASE USERDATA AND BOOT TEST"), \
                 mock.patch.object(flash, "inventory", return_value=info), \
                 mock.patch.object(flash, "check_candidate", return_value=images), \
                 mock.patch("subprocess.check_output", side_effect=[self.stock_header(), self.stock_header(), b"wrong"]), \
                 mock.patch("subprocess.run") as write:
                with mock.patch("subprocess.check_output", side_effect=[self.stock_header(), b"changed"]):
                    with self.assertRaisesRegex(ValueError, "BOOT changed since backup"):
                        flash.main()
                    write.assert_not_called()
                    backup.unlink()
                with self.assertRaisesRegex(ValueError, "userdata readback failed"):
                    flash.main()
                self.assertEqual(self.stock_header(), backup.read_bytes())
                self.assertEqual(write.call_count, 1)
                self.assertEqual(write.call_args.args[0][-1], "cat > /dev/block/sda28 && sync")

    def test_recovery_write_order_and_layout_change(self):
        # No device access. Exercise the actual inventory and BOOT backup paths.
        for change in (False, True):
            with self.subTest(change=change), tempfile.TemporaryDirectory() as tmp:
                folder = Path(tmp)
                backup = folder / "backup"
                args = ["flash.py", tmp, "--serial", "TEST", "--write", "--backup", str(backup)]
                info = recovery()
                stock = self.stock_header()
                info["blockdev --getsize64 /dev/block/sda9"] = str(len(stock))
                info["cat /sys/class/block/sda9/size"] = str(len(stock) // 512)
                images, events = {}, []
                for name in ("boot", "userdata"):
                    path = folder / name
                    path.write_bytes(name.encode())
                    images[name] = (path, beyond1.digest(path))

                def read(cmd, **kwargs):
                    if cmd[-3:] == ["exec-out", "cat", "/dev/block/sda9"]:
                        return stock
                    if cmd[-1].startswith("head -c "):
                        part = {"/dev/block/sda28": "userdata", "/dev/block/sda9": "boot"}[cmd[-1].split()[3]]
                        events.append("verify " + part)
                        if change:
                            info["cat /sys/class/block/sda9/start"] = "4096"
                        return images[part][1].encode()
                    return info[cmd[-1]].encode()

                def write(cmd, stdin, check):
                    self.assertTrue(check)
                    self.assertEqual(backup.read_bytes(), stock)
                    part = stdin.read().decode()
                    target = info[f"readlink -f {flash.UFS}/{part}"]
                    self.assertEqual(cmd, ["adb", "-s", "TEST", "shell", "-T", f"cat > {target} && sync"])
                    events.append("write " + part)

                with mock.patch.object(sys, "argv", args), \
                     mock.patch.object(sys.stdin, "isatty", return_value=True), \
                     mock.patch("builtins.input", return_value="ERASE USERDATA AND BOOT TEST"), \
                     mock.patch.object(flash, "check_candidate", return_value=images), \
                     mock.patch("subprocess.check_output", side_effect=read), \
                     mock.patch("subprocess.run", side_effect=write):
                    if change:
                        with self.assertRaisesRegex(ValueError, "target or image changed"):
                            flash.main()
                    else:
                        flash.main()
                expected = ["write userdata", "verify userdata"]
                if not change:
                    expected.extend(["write boot", "verify boot"])
                self.assertEqual(events, expected)

    def test_candidate_rejects_relabelled_package(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            (directory / "candidate.json").write_text(json.dumps({
                "product": "beyond1ltexx", "model": "SM-G975F", "device": "beyond2lte"}))
            with self.assertRaises(ValueError):
                flash.check_candidate(directory, 26)

    def test_offline_never_calls_adb(self):
        with mock.patch.object(sys, "argv", ["flash.py", ".", "--offline-revision", "25"]), \
             mock.patch.object(flash, "check_candidate") as check, \
             mock.patch("subprocess.check_output", side_effect=AssertionError):
            flash.main()
            check.assert_called_once_with(Path("."), 24)
            sys.argv.append("--write")
            with self.assertRaises(ValueError):
                flash.main()

    def test_rootfs_profiles(self):
        for key, board, profile in [("beyond1ltexx", "beyond1lte", "beyond1ltexx"),
                                    ("beyond2lte", "beyond2lte", "s10plus")]:
            src = ROOT / "device" / profile
            files = {f"/etc/nuxel/device/{key}/deviceinfo": (src / "deviceinfo").read_bytes(),
                     "/etc/nuxel/phone-runtime-status": f"NUXEL_DEVICE={key}\nNUXEL_CODENAME={board}\n".encode()}
            for dest in [f"/etc/udev/rules.d/90-nuxel-{board}.rules", f"/etc/nuxel/nuxel-{board}.conf"]:
                files[dest] = (src / Path(dest).name).read_bytes()
            PROFILE["validate_target"](files.__getitem__, key)
            other = "beyond2lte" if board == "beyond1lte" else "beyond1lte"
            files[f"/etc/nuxel/nuxel-{other}.conf"] = b"wrong device"
            with self.assertRaises(ValueError):
                PROFILE["validate_target"](files.__getitem__, key)


if __name__ == "__main__":
    unittest.main()
