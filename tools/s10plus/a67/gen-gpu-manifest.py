#!/usr/bin/env python3
"""Generate release/s10plus/gpu/gpu-manifest.json and SHA256SUMS.

PWNAGE-60000: the image builder must fail closed.  This manifest is the single
canonical list of GPU assets, pinned source commits, ELF build IDs, install
paths, symlinks and the production profile.  Run from the repository root.
"""
import hashlib
import json
import os
import re
import subprocess
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
GPU = ROOT / "release/s10plus/gpu"
PINS = ROOT / "tools/s10plus/a67/gpu-build-pins.env"

FILES = [
    ("libEGL_mesa.so.0.0.0", "/usr/lib64/libEGL_mesa.so.0.0.0", "0644",
     "elf-shared-library", "libEGL_mesa.so.0", True),
    ("libgallium_dri.so", "/usr/lib64/libgallium_dri.so", "0755",
     "elf-shared-library", None, True),
    ("libwlroots-0.19.so", "/usr/lib64/libwlroots-0.19.so", "0644",
     "elf-shared-library", "libwlroots-0.19.so", True),
    ("phoc", "/usr/sbin/phoc", "0755", "elf-executable", None, True),
    ("nuxel-pwa-host", "/usr/lib/nuxel/nuxel-pwa-host", "0755", "elf-executable", None, True),
    # Native WebKitGTK 4.1 + JavaScriptCore generation built with the
    # kbase-dmabuf patch (AcceleratedBackingStore surfaceless import +
    # glFinish DMA-BUF synchronization). Stock Fedora RPMs lack this fix.
    ("webkit/libwebkit2gtk-4.1.so.0.24.4", "/usr/lib64/libwebkit2gtk-4.1.so.0.24.4",
     "0644", "elf-shared-library", "libwebkit2gtk-4.1.so.0", True),
    ("webkit/libjavascriptcoregtk-4.1.so.0.11.8", "/usr/lib64/libjavascriptcoregtk-4.1.so.0.11.8",
     "0644", "elf-shared-library", "libjavascriptcoregtk-4.1.so.0", True),
    ("webkit/libwebkit2gtkinjectedbundle.so", "/usr/lib64/webkit2gtk-4.1/injected-bundle/libwebkit2gtkinjectedbundle.so",
     "0755", "elf-shared-library", None, True),
    ("webkit/WebKitWebProcess", "/usr/libexec/webkit2gtk-4.1/WebKitWebProcess",
     "0755", "elf-executable", None, True),
    ("webkit/WebKitNetworkProcess", "/usr/libexec/webkit2gtk-4.1/WebKitNetworkProcess",
     "0755", "elf-executable", None, True),
    ("webkit/WebKitGPUProcess", "/usr/libexec/webkit2gtk-4.1/WebKitGPUProcess",
     "0755", "elf-executable", None, True),
    ("nuxel-graphics-profile", "/usr/lib/nuxel/nuxel-graphics-profile", "0755",
     "python-helper", None, True),
    ("graphics-profile.json", "/etc/nuxel/graphics/graphics-profile.json", "0644",
     "json-policy", None, True),
    ("egl-kbase.json", "/etc/nuxel/egl-kbase.json", "0644",
     "glvnd-vendor-json", None, True),
    ("50_mesa.json", "/usr/share/glvnd/egl_vendor.d/50_mesa.json", "0644",
     "glvnd-vendor-json", None, True),
    ("nuxel-gpu-status", "/usr/lib/nuxel/nuxel-gpu-status", "0755",
     "diagnostic-helper", None, True),
    ("nuxel-wayland-gpu-wrapper.sh",
     "/usr/lib/nuxel/nuxel-wayland-gpu-wrapper.sh", "0755",
     "session-script", None, True),
    ("nuxel-session.sh", "/usr/lib/nuxel/nuxel-session.sh", "0755",
     "session-script", None, True),
]

SYMLINKS = [
    ("/usr/lib64/libEGL_mesa.so.0", "libEGL_mesa.so.0.0.0"),
    ("/usr/lib64/dri/panfrost_dri.so", "../libgallium_dri.so"),
    ("/usr/lib64/dri/exynos_dri.so", "../libgallium_dri.so"),
    # WebKit/JSC SONAME symlinks (relative targets within /usr/lib64).
    ("/usr/lib64/libwebkit2gtk-4.1.so", "libwebkit2gtk-4.1.so.0"),
    ("/usr/lib64/libwebkit2gtk-4.1.so.0", "libwebkit2gtk-4.1.so.0.24.4"),
    ("/usr/lib64/libjavascriptcoregtk-4.1.so", "libjavascriptcoregtk-4.1.so.0"),
    ("/usr/lib64/libjavascriptcoregtk-4.1.so.0", "libjavascriptcoregtk-4.1.so.0.11.8"),
]


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def build_id(path):
    """Read GNU build-id notes on macOS too, without a host readelf dependency."""
    data = path.read_bytes()
    if data[:6] != b"\x7fELF\x02\x01":
        raise ValueError("expected 64-bit little-endian ELF: %s" % path)
    if len(data) < 64 or struct.unpack_from("<H", data, 18)[0] != 183:
        raise ValueError("expected AArch64 ELF (EM_AARCH64): %s" % path)
    shoff = struct.unpack_from("<Q", data, 40)[0]
    entsize, count = struct.unpack_from("<HH", data, 58)
    for i in range(count):
        section = shoff + i * entsize
        if struct.unpack_from("<I", data, section + 4)[0] != 7:  # SHT_NOTE
            continue
        start, size = struct.unpack_from("<QQ", data, section + 24)
        end = start + size
        while start + 12 <= end:
            namesz, descsz, kind = struct.unpack_from("<III", data, start)
            name = data[start + 12:start + 12 + namesz]
            desc = start + 12 + ((namesz + 3) & ~3)
            if desc + descsz > end:
                raise ValueError("truncated ELF note: %s" % path)
            if kind == 3 and name.rstrip(b"\0") == b"GNU":
                return data[desc:desc + descsz].hex()
            start = desc + ((descsz + 3) & ~3)
    return None


def parse_pins():
    pins = {}
    for line in PINS.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        pins[key.strip()] = value.strip().strip('"')
    return pins


def main():
    pins = parse_pins()
    policy = json.loads((GPU / "graphics-profile.json").read_text())
    files = []
    sums = []
    for source, install, mode, kind, soname, required in FILES:
        path = GPU / source
        if not path.is_file():
            raise SystemExit("missing release GPU asset: %s" % path)
        digest = sha256(path)
        entry = {
            "source": source,
            "install": install,
            "sha256": digest,
            "mode": mode,
            "kind": kind,
            "required": required,
        }
        if soname:
            entry["soname"] = soname
        if kind in ("elf-shared-library", "elf-executable"):
            entry["arch"] = "aarch64"
            entry["build_id"] = build_id(path)
        files.append(entry)
        sums.append("%s  %s" % (digest, source))

    manifest = {
        "schema": "nuxel.gpu-manifest/1",
        "mission": "PERF18D",
        "generated_by": "tools/s10plus/a67/gen-gpu-manifest.py",
        "target": {
            "device": "Samsung Galaxy S10+ SM-G975F",
            "codename": "beyond2lte",
            "soc": "Exynos 9820",
            "gpu": "Mali-G76 MP12",
            "arch": "aarch64",
            "abi": pins.get("TARGET_ABI"),
            "fedora_release": pins.get("FEDORA_RELEASE"),
        },
        "build": {
            "nuxel-pwa-host": {
                "path": "tools/s10plus/a45/nuxel-pwa-host.c",
                "sha256": sha256(ROOT / "tools/s10plus/a45/nuxel-pwa-host.c"),
                "pkg_config": ["gtk+-3.0", "webkit2gtk-4.1"],
                "libs": ["util", "z"],
            },
            "phoc": {
                "version": pins["PHOC_VERSION"],
                "archive": pins["PHOC_URL"],
                "archive_sha256": pins["PHOC_ARCHIVE_SHA256"],
                "builder": "tools/s10plus/a67/build-phoc-native.sh",
                "patches": [
                    {"path": path, "sha256": sha256(ROOT / path)}
                    for path in (
                        "tools/s10plus/a76/phoc-text-input-v1.patch",
                        "tools/s10plus/a77/phoc-input-auto-hide.patch",
                        "tools/s10plus/a69-nuxel-zc-present/phoc-integration/phoc-output.c-native-decon.diff",
                        "tools/s10plus/a69-nuxel-zc-present/phoc-integration/phoc-output.c-producer.diff",
                        "tools/s10plus/a69-nuxel-zc-present/phoc-integration/phoc-server.c-kbase-dmabuf.diff",
                        "tools/s10plus/a69-nuxel-zc-present/phoc-integration/phoc-surface-evidence.diff",
                        "tools/s10plus/a69-nuxel-zc-present/phoc-integration/phoc-render-cpu-readback.diff",
                        "tools/s10plus/a69-nuxel-zc-present/phoc-integration/phoc-boot-lock.diff",
                        "tools/s10plus/a69-nuxel-zc-present/phoc-integration/nuxel-surface-evidence.h",
                    )
                ],
                "configure": ["embed-wlroots=disabled", "xwayland=disabled"],
            },
            "mesa": {
                "repo": pins.get("MESA_REPO"),
                "commit": pins.get("MESA_COMMIT"),
                "version": pins.get("MESA_VERSION"),
                "patch": {
                    "path": pins.get("MESA_PATCH"),
                    "sha256": sha256(ROOT / pins["MESA_PATCH"]),
                },
                "configure": [
                    "platforms=wayland", "gallium-drivers=panfrost",
                    "egl=enabled", "gles2=enabled", "gbm=disabled",
                    "glx=disabled", "unversion-libgallium=true",
                ],
            },
            "wlroots": {
                "repo": pins.get("WLROOTS_REPO"),
                "tag": pins.get("WLROOTS_TAG"),
                "additional_patches": [
                    {"path": path, "sha256": sha256(ROOT / path)}
                    for path in (
                        "tools/s10plus/a67/wlroots-kbase-fd-hoist.patch",
                        "tools/s10plus/a67/wlroots-kbase-egl-fd-hoist.patch",
                        "tools/s10plus/a67/wlroots-kbase-native-producer.patch",
                    )
                ],
                "native_sources": [
                    {"path": path, "sha256": sha256(ROOT / path)}
                    for path in (
                        "tools/s10plus/a69-nuxel-zc-present/native/nuxel-decon.c",
                        "tools/s10plus/a69-nuxel-zc-present/native/nuxel-decon.h",
                        "tools/s10plus/a69-nuxel-zc-present/decon-uapi.h",
                        "tools/s10plus/a69-nuxel-zc-present/present-fence.h",
                        "tools/s10plus/common/nuxel-display-owner.h",
                    )
                ],
                "commit": pins.get("WLROOTS_COMMIT"),
                "patch": {
                    "path": pins.get("WLROOTS_PATCH"),
                    "sha256": sha256(ROOT / pins["WLROOTS_PATCH"]),
                },
                "configure": [
                    "renderers=gles2", "backends=drm,libinput",
                    "allocators=gbm,udmabuf",
                ],
            },
            "glvnd": {"package": pins.get("GLVND_PACKAGE")},
            "toolchain": {
                "note": "Recorded from the live Fedora 43 aarch64 builder; "
                        "byte-identical rebuilds require the same toolchain.",
                "gcc": "15.3.1 20260722 (Red Hat 15.3.1-1)",
                "libc": "glibc 2.42",
                "meson_ninja": "Fedora 43 packages",
            },
        },
        "profile": {
            "path": "/etc/nuxel/graphics/graphics-profile.json",
            "default_profile": policy["default_profile"],
            "fallback": "software-safe",
            "unavailable": [name for name, value in policy["profiles"].items() if not value.get("available")],
        },
        "probe": {
            "source": "tools/s10plus/a67/nuxel-kbase-egl-probe.c",
            "sha256": sha256(ROOT / "tools/s10plus/a67/nuxel-kbase-egl-probe.c"),
            "install": "/usr/lib/nuxel/nuxel-kbase-egl-probe",
            "required": True,
        },
        "files": files,
        "symlinks": [{"path": p, "target": t} for p, t in SYMLINKS],
        "verification": {
            "sha256sums": "SHA256SUMS",
            "image_verifier": "tools/s10plus/a67/nuxel-gpu-image-verify.sh",
        },
    }
    (GPU / "SHA256SUMS").write_text("\n".join(sums) + "\n")
    (GPU / "gpu-manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")
    print("wrote", GPU / "gpu-manifest.json")
    print("wrote", GPU / "SHA256SUMS")


if __name__ == "__main__":
    main()
