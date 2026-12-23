#!/usr/bin/env python3
"""Check an extracted SM-G973F candidate. No phone writes unless explicitly confirmed."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import struct
import subprocess
import sys
from typing import NamedTuple

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/exynos9820"))
from beyond1 import (ADDRESSES, BOARD, ROOTFS, TARGET, WINDOWS, boot_name,
                     check_tree, digest, require)
from ext4lite import Ext4

MODEL = "SM-G973F"
UFS = "/dev/block/platform/13d60000.ufs/by-name"


class Partition(NamedTuple):
    node: str
    size: int
    start: int  # bytes from the start of the UFS disk
    dev: str    # kernel major:minor


def select(revision):
    require(type(revision) is int, "invalid board revision")
    matches = [lo for lo, hi in WINDOWS if lo <= revision <= hi]
    require(len(matches) == 1, "unsupported board revision")
    return matches[0]


def check_header(data):
    require(data[:8] == b"ANDROID!" and len(data) >= 2048, "invalid BOOT header")
    require(struct.unpack_from("<II", data, 36) == (2048, 1), "expected page 2048 and v1")
    require(struct.unpack_from("<I", data, 1644)[0] == 1648, "invalid BOOT v1 header size")
    kernel, ramdisk, second = (struct.unpack_from("<I", data, pos)[0] for pos in (8, 16, 24))
    end = 2048 + sum((n + 2047) // 2048 * 2048 for n in (kernel, ramdisk, second))
    require(kernel >= 65536 and end <= len(data), "missing kernel or truncated BOOT payload")
    require(tuple(struct.unpack_from("<I", data, pos)[0] for pos in (12, 20, 32)) == ADDRESSES,
            "stock and candidate load addresses must match the S10 profile")


def check_candidate(folder, lo):
    manifest = json.loads((folder / "candidate.json").read_text())
    require((manifest["model"], manifest["device"], manifest["product"]) == (MODEL, BOARD, TARGET)
            and manifest["hardware_verified"] is False, "wrong target or status")
    require([(r["first"], r["last"]) for r in manifest["boot"]] == WINDOWS, "wrong revision table")
    entry = next(r for r in manifest["boot"] if r["first"] == lo)
    boot, root = folder / boot_name(lo), folder / ROOTFS
    for path, meta in [(boot, entry), (root, manifest["rootfs"])]:
        require(path.is_file() and not path.is_symlink() and path.name == meta["file"]
                and digest(path) == meta["sha256"], f"candidate mismatch at {path}")
    data = boot.read_bytes()
    check_header(data)
    require(data[48:64].rstrip(b"\0") == BOARD.encode(), "wrong boot name")
    require(data[2104:2108] == b"ARM\x64", "expected raw arm64 kernel")
    require([a for a in data[64:576].split(b"\0")[0].split() if a.startswith(b"nuxel.device=")]
            == [b"nuxel.device=beyond1ltexx"], "wrong command line")
    offset = 2048 + sum((struct.unpack_from("<I", data, pos)[0]+2047)//2048*2048 for pos in (8, 16))
    size = struct.unpack_from(">I", data, offset + 4)[0]
    tree = data[offset:offset+size]
    require(not any(data[offset+size:]) and hashlib.sha256(tree).hexdigest() == entry["merged_sha256"],
            "wrong appended device tree")
    check_tree(tree, lo)
    fs = Ext4(str(root))
    try:
        require(fs.sb[120:136].rstrip(b"\0") == b"nuxel-beyond1lte", "incorrect ext4 label")
        status = fs.get(fs.resolve("/etc/nuxel/phone-runtime-status")).splitlines()
        for key, value in ((b"NUXEL_DEVICE=", TARGET), (b"NUXEL_CODENAME=", BOARD)):
            require([line for line in status if line.startswith(key)] == [key + value.encode()],
                    "wrong or ambiguous userspace target")
    finally:
        fs.f.close()
    print(f"Candidate {manifest['version']} from {manifest['commit']}, overlay {lo}")
    return {"userdata": (root, manifest["rootfs"]["sha256"]), "boot": (boot, entry["sha256"])}


def inventory(shell):
    require(shell("id -u") == "0" and shell("getprop ro.twrp.version"), "rooted TWRP required")
    for prop, expected in (("ro.product.device", BOARD), ("ro.product.name", TARGET),
                           ("ro.product.model", MODEL), ("ro.hardware", "exynos9820"),
                           ("ro.boot.verifiedbootstate", "orange")):
        require(shell("getprop " + prop) == expected, f"missing or incorrect {prop}")
    loader = shell("getprop ro.bootloader")
    require(re.fullmatch(r"G973F[A-Z0-9]+", loader), "unexpected bootloader")
    cmdline = shell("cat /proc/cmdline").split()
    revisions = [x.split("=", 1)[1] for x in cmdline if x.startswith("androidboot.revision=")]
    require(len(revisions) == 1 and re.fullmatch(r"[1-9][0-9]{1,2}", revisions[0]), "no unique board revision")
    require([x for x in cmdline if x.startswith("androidboot.bootloader=")] ==
            ["androidboot.bootloader=" + loader], "bootloader evidence mismatch")
    lo = select(int(revisions[0]))
    model = shell("cat /sys/firmware/devicetree/base/model").rstrip("\x00")
    require(model == f"Samsung BEYOND1LTE EUR OPEN {lo} board based on EXYNOS9820",
            "live device tree does not match the selected overlay")
    mounts = shell("cat /proc/self/mountinfo").splitlines()
    require(mounts and all(len(row.split()) >= 6 for row in mounts), "cannot prove mount state")
    disk_bytes = 512 * int(shell("cat /sys/class/block/sda/size"))
    partitions = {}
    for part in ("userdata", "boot"):
        node = shell(f"readlink -f {UFS}/{part}")
        require(re.fullmatch(r"/dev/block/sda[1-9][0-9]*", node), f"unexpected {part} device")
        sysfs = "/sys/class/block/" + node.split("/")[-1]
        labels = [x.lower() for x in shell(f"cat {sysfs}/uevent").splitlines()
                  if x.startswith("PARTNAME=")]
        require(labels == ["partname=" + part], f"{part} partition label mismatch")
        dev = shell(f"cat {sysfs}/dev")
        require(re.fullmatch(r"\d+:\d+", dev) and not shell(f"ls -A {sysfs}/holders"),
                f"{part} busy or unavailable")
        # Verify the actual node, not only its name. stat reports hexadecimal IDs.
        rdev = shell(f"test -b {node} && stat -c '%t:%T' {node}")
        require(re.fullmatch(r"[0-9a-fA-F]+:[0-9a-fA-F]+", rdev) and
                tuple(int(x, 16) for x in rdev.split(":")) == tuple(map(int, dev.split(":"))),
                f"{part} node does not match sysfs")
        require(all(row.split()[2] != dev and row.split()[4] != "/data" for row in mounts),
                "unmount USERDATA and BOOT in recovery")
        size = int(shell(f"blockdev --getsize64 {node}"))
        require(size == 512 * int(shell(f"cat {sysfs}/size")) and size > 0, "partition size mismatch")
        start = 512 * int(shell(f"cat {sysfs}/start"))
        require(0 < start and start + size <= disk_bytes, f"{part} outside UFS disk")
        partitions[part] = Partition(node, size, start, dev)
    first, last = sorted(partitions.values(), key=lambda p: p.start)
    require(first.node != last.node and first.dev != last.dev and first.start + first.size <= last.start,
            "overlapping targets")
    return lo, loader, partitions


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, nargs="?", help="extracted beyond1ltexx directory")
    choice = parser.add_mutually_exclusive_group(required=True)
    choice.add_argument("--serial", help="explicit adb serial in recovery")
    choice.add_argument("--offline-revision", type=int, help="exercise selection only, no adb")
    parser.add_argument("--inventory-only", action="store_true", help="check the recovery and BOOT without a package")
    parser.add_argument("--write", action="store_true", help="irreversibly replace USERDATA and BOOT")
    parser.add_argument("--backup", type=Path, help="new host file for full original BOOT")
    args = parser.parse_args()
    if args.inventory_only:
        require(args.serial and not args.write and not args.folder, "inventory requires --serial only")
    else:
        require(args.folder, "missing extracted package")
    if args.backup:
        require(ROOT not in args.backup.resolve().parents, "keep BOOT backups outside the repository")
    if args.offline_revision is not None:
        require(not args.write, "offline checks cannot write")
        check_candidate(args.folder, select(args.offline_revision))
        print("Offline package checks only. Physical compatibility unverified.")
        return
    require(re.fullmatch(r"[a-zA-Z0-9_-]+", args.serial), "use a USB serial")
    adb = ["adb", "-s", args.serial]

    def shell(command):
        return subprocess.check_output(adb + ["shell", "-T", command], timeout=120).decode().strip()

    identity = inventory(shell)
    lo, loader, partitions = identity
    images = {} if args.inventory_only else check_candidate(args.folder, lo)
    print(f"{MODEL}, {loader}, EUR OPEN overlay {lo}, partition sizes and offsets in bytes: {partitions}")
    for part, (path, _) in images.items():
        node, size = partitions[part].node, partitions[part].size
        require(path.stat().st_size <= size, f"{part} image too large")
        print(f"{part.upper()} {node} ({size} bytes) <- {path.name}")
    boot, capacity = partitions["boot"].node, partitions["boot"].size
    require(capacity <= 256 * 1024**2, "unexpected BOOT capacity")
    original = subprocess.check_output(adb + ["exec-out", "cat", boot], timeout=120)
    require(len(original) == capacity, "short BOOT read")
    check_header(original)
    if args.backup:
        with os.fdopen(os.open(args.backup, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), "wb") as backup:
            backup.write(original)
            backup.flush()
            os.fsync(backup.fileno())
        require(digest(args.backup) == hashlib.sha256(original).hexdigest(), "backup mismatch")
    if not args.write:
        print("Read-only preflight completed. No proof of first boot.")
        return
    require(args.backup and sys.stdin.isatty(), "writing requires a new BOOT backup and interactive console")
    print(f"EXPERIMENTAL {MODEL}, {loader}. This erases ALL internal user data. Boot may fail.")
    print("Continue only with a separate verified data backup and tested stock recovery path.")
    phrase = f"ERASE USERDATA AND BOOT {args.serial}"
    require(input(f"Type {phrase} to proceed > ") == phrase, "cancelled")
    # Keep recovery available and BOOT intact until USERDATA readback succeeds.
    for part in ("userdata", "boot"):
        path, expected = images[part]
        node = partitions[part].node
        require(digest(path) == expected and inventory(shell) == identity, "target or image changed")
        require(digest(args.backup) == hashlib.sha256(original).hexdigest(),
                "BOOT backup changed since preflight")
        require(subprocess.check_output(adb + ["exec-out", "cat", boot], timeout=120) == original,
                "BOOT changed since backup")
        with path.open("rb") as stream:
            subprocess.run(adb + ["shell", "-T", f"cat > {node} && sync"], stdin=stream, check=True)
        result = subprocess.check_output(adb + ["shell", "-T",
            f"head -c {path.stat().st_size} {node} | sha256sum"], timeout=1800).decode().strip()
        require(result.split()[0] == expected, f"{part} readback failed, remain in recovery")
    print("Both written ranges match. Still in recovery. First boot is unverified.")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, OSError, subprocess.SubprocessError, struct.error,
            IndexError, AssertionError, EOFError) as error:
        sys.exit(f"STOP. Do not reboot after an incomplete write. {error}")
