#!/usr/bin/env python3
"""Build a complete set of SM-G973F candidates without guessing the board revision."""
import argparse
import hashlib
import json
import shutil
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
SHARED = ROOT / "tools/s10plus"
sys.path.insert(0, str(SHARED))
import dt_graph
import newc

TARGET = "beyond1ltexx"
BOARD = "beyond1lte"
ROOTFS = f"nuxel-{TARGET}-rootfs-fedora-phone.img"
# Expected intervals from Linux4 f7194c1. Fail on missing or changed inputs.
WINDOWS = [(i, i) for i in range(17, 24)] + [(24, 25), (26, 255)]
# Offline size ceiling only. The live BOOT size must also be checked.
BUDGET = 55 * 1024**2
ADDRESSES = (0x10008000, 0x11000000, 0x10000100)


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024**2), b""):
            h.update(chunk)
    return h.hexdigest()


def boot_name(lo):
    return f"nuxel-{TARGET}-eur-open-{lo}-boot.img"


def check_tree(data, lo):
    tree = dt_graph.parse_fdt(data)
    model = tree.get("/").props["model"].strings
    require(model == [f"Samsung BEYOND1LTE EUR OPEN {lo} board based on EXYNOS9820"],
            f"unexpected active board {model}")
    props = [node.props for node in tree.nodes.values()]
    panels = [s for p in props if "panel-name" in p for s in p["panel-name"].strings]
    require(panels and all(s.startswith("s6e3ha9_beyond1_") for s in panels), "wrong panel")
    require(any("sec,project_name" in p and p["sec,project_name"].strings == ["BEYOND1", "G973"]
                and p["sec,firmware_name"].strings == ["tsp_sec/y771_beyond1_phole.bin"]
                for p in props), "wrong touch controller profile")


def merge(dts, dest):
    base = dts / "exynos/exynos9820.dtb"
    overlays = sorted((dts / "samsung").glob("exynos9820-beyond1lte_eur_open_*.dtbo"))
    require(len(overlays) == len(WINDOWS), "incomplete or unexpected S10 overlay set")
    dest.mkdir(parents=True, exist_ok=True)
    for overlay, (lo, hi) in zip(overlays, WINDOWS):
        props = dt_graph.parse_fdt(overlay.read_bytes()).get("/").props
        require(props["dtbo-hw_rev"].cells == [lo] and props["dtbo-hw_rev_end"].cells == [hi]
                and f"samsung,BEYOND1LTE EUR OPEN {lo}" in props["compatible"].strings
                and overlay.stem.endswith(f"_{lo}"), f"unexpected overlay {overlay}")
        merged = dest / f"{overlay.stem}.dtb"
        subprocess.run(["fdtoverlay", "-i", base, "-o", merged, overlay], check=True)
        check_tree(merged.read_bytes(), lo)
        yield lo, hi, merged


def check_inputs(out, config):
    symbols = config.read_text().splitlines()
    require("CONFIG_CAMERA_BSS_V01=y" in symbols and "CONFIG_CAMERA_BSS_V02=y" not in symbols
            and "CONFIG_CAMERA_CIS_4HA_OBJ=y" not in symbols, "wrong kernel configuration")
    cpio = (out / "initramfs-A25.cpio").read_bytes()
    members = {name: cpio[start:start + size] for _, name, _, size, start, _
               in newc.iter_records(cpio)}
    require(members.get("nuxel-target") == b"beyond1ltexx\n" and
            members.get("init") == (ROOT / "boot/initramfs/init.sh").read_bytes() and
            not any(n.startswith("dev/sda") for n in members), "wrong embedded target")


def build(out, kout, pack):
    check_inputs(out, kout / ".config")
    kernel = out / "Image-A25"
    ramdisk = out / "initramfs-A25.ramdisk.lzma"
    entries = []
    for lo, hi, merged in merge(kout / "arch/arm64/boot/dts", kout / "nuxel-merged"):
        boot = out / boot_name(lo)
        if pack:
            subprocess.run([sys.executable, ROOT / "boot/s10plus/pack-boot-v1.sh",
                            "--board", BOARD, "--v1-spec", "--strict", "--kernel", kernel,
                            "--ramdisk", ramdisk, "--dtb", merged, "--output", boot,
                            "--kernel-addr", hex(ADDRESSES[0]), "--ramdisk-addr", hex(ADDRESSES[1]),
                            "--tags-addr", hex(ADDRESSES[2]), "--cmdline",
                            f"buildvariant=userdebug nuxel.device={TARGET} root=PARTLABEL=userdata rootfstype=ext4 rootwait rw"],
                           check=True)
        subprocess.run([sys.executable, SHARED / "verify-a25-boot.py", "--device", TARGET, "--boot-image", boot,
                        "--kernel", kernel, "--initramfs", out / "initramfs-A25.cpio",
                        "--partition-bytes", str(BUDGET), "--quiet"], check=True)
        data = boot.read_bytes()
        offset = 2048 + sum((p.stat().st_size + 2047) // 2048 * 2048 for p in (kernel, ramdisk))
        tree = merged.read_bytes()
        require(data[48:64].rstrip(b"\0") == BOARD.encode()
                and data[2048:2048+kernel.stat().st_size] == kernel.read_bytes()
                and data[offset:offset+len(tree)] == tree and not any(data[offset+len(tree):]),
                f"wrong boot payload for overlay {lo}")
        entries.append(dict(first=lo, last=hi, file=boot.name, sha256=digest(boot),
                            merged_sha256=digest(merged)))
    if not pack:
        rootfs = out / ROOTFS
        subprocess.run([sys.executable, SHARED / "verify-fedora-phone-rootfs.py",
                        "--device", TARGET, "--ext4", rootfs], check=True)
        manifest = dict(device=BOARD, product=TARGET, model="SM-G973F", hardware_verified=False,
                        version=(ROOT / "VERSION").read_text().strip(),
                        commit=subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
                        boot=entries, rootfs=dict(file=ROOTFS, sha256=digest(rootfs)))
        shutil.copyfile(ROOT / "docs/beyond1ltexx.md", out / "README.md")
        (out / "candidate.json").write_text(json.dumps(manifest, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["pack", "verify"])
    args = parser.parse_args()
    build(ROOT / "build/out" / TARGET, ROOT / "kernel" / TARGET / ".build/out", args.mode == "pack")
