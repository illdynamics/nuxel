#!/usr/bin/env python3
"""SMOOTHAGEDDON: canonical userspace packaging and live-payload parity.

The changed userspace files are installed by two independent paths:
  * the Fedora 43 aarch64 rootfs builder (canonical release image), and
  * the hash-manifested live payload (source/deployable changes).

This gate checks that both paths agree, that permissions are safe, and that C
sources are never installed over compiled ELF binaries.
"""
from __future__ import annotations

import importlib.util
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
fails: list[str] = []


def check(name: str, cond: bool, extra: object = "") -> None:
    print(("PASS " if cond else "FAIL ") + name + ("" if cond else "  " + str(extra)))
    if not cond:
        fails.append(name)


def load(name: str, rel: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(mod)
    return mod


deploy = load("nuxel_deploy_live", "scripts/nuxel-deploy-live.py")
install = load("nuxel_live_install", "scripts/nuxel-live-install.py")
package_src = (ROOT / "tools/s10plus/a43/package-live.py").read_text()
verify_src = (ROOT / "tools/s10plus/a43/verify-live.py").read_text()
rootfs_builder = (ROOT / "images/s10plus/build-phone-rootfs-inside-fedora.sh").read_text()
rootfs_verify = (ROOT / "tools/s10plus/verify-fedora-phone-rootfs.py").read_text()

expected = {
    "services/nuxel-bridge/src/pwa_store.py": [("/usr/lib/nuxel/nuxel-bridge/pwa_store.py", 0o644)],
    "services/nuxel-bridge/src/api.py": [("/usr/lib/nuxel/nuxel-bridge/api.py", 0o644)],
    "services/nuxel-bridge/src/bridge.py": [("/usr/lib/nuxel/nuxel-bridge/bridge.py", 0o644)],
    "services/nuxel-bridge/src/media_store.py": [("/usr/lib/nuxel/nuxel-bridge/media_store.py", 0o644)],
    "pwa/nuxel-apps/photos/js/photos.js": [
        ("/usr/share/nuxel/pwa/nuxel-apps/photos/js/photos.js", 0o644)
    ],
    "tools/performance/nuxel-smooth-sample.py": [
        ("/usr/lib/nuxel/nuxel-smooth-sample.py", 0o755)
    ],
    "tools/s10plus/a45/nuxel-statusbar.c": [
        ("/usr/lib/nuxel/nuxel-statusbar.c", 0o644)
    ],
}

for source, mapping in expected.items():
    check(f"{source} exists", (ROOT / source).is_file())
    check(f"{source} maps canonically", deploy.targets_for(source) == mapping,
          deploy.targets_for(source))
    for target, mode in mapping:
        check(f"{source} target {target} is allowed", install.safe_target(target))
        check(f"{source} target {target} mode {oct(mode)}", mode in (0o644, 0o755))

# Source files must never be installed as executables over a compiled binary.
statusbar_targets = deploy.targets_for("tools/s10plus/a45/nuxel-statusbar.c")
check("statusbar C source is not mapped onto the executable path",
      not any(t == "/usr/lib/nuxel/nuxel-statusbar" for t, _ in statusbar_targets))
foreign_targets = deploy.targets_for("tools/s10plus/a59/nuxel-foreign-toplevel.c")
check("foreign-toplevel C source is not mapped onto the executable path",
      not any(t == "/usr/lib/nuxel/nuxel-foreign-toplevel" for t, _ in foreign_targets))

# Live payload manifest + verifier must carry the changed deployable sources.
for source in ("services/nuxel-bridge/src/pwa_store.py",
               "services/nuxel-bridge/src/api.py",
               "pwa/nuxel-apps/photos",
               "tools/performance/nuxel-smooth-sample.py",
               "tools/s10plus/a45/nuxel-statusbar.c"):
    check(f"live payload includes {source}", repr(source) in package_src)
for required in ("services/nuxel-bridge/src/pwa_store.py",
                 "services/nuxel-bridge/src/bridge.py",
                 "services/nuxel-bridge/src/media_store.py",
                 "pwa/nuxel-apps/photos/js/photos.js",
                 "tools/performance/nuxel-smooth-sample.py"):
    check(f"live verifier requires {required}", repr(required) in verify_src)

# Canonical image build and its byte-parity verifier.
check("rootfs builder compiles/installs statusbar ELF at canonical path",
      'install -m 0755 "$B/nuxel-statusbar"          "$STAGE/usr/lib/nuxel/nuxel-statusbar"'
      in rootfs_builder)
check("rootfs builder installs diagnostics toolkit 0755",
      'install -m 0755 /nuxel/tools/performance/nuxel-smooth-sample.py '
      '"$STAGE/usr/lib/nuxel/nuxel-smooth-sample.py"' in rootfs_builder)
check("rootfs builder copies complete pwa tree (photos.js included)",
      'cp -a /nuxel/pwa "$STAGE/usr/share/nuxel/pwa"' in rootfs_builder)
check("rootfs builder copies complete bridge source tree (pwa_store.py included)",
      'cp -a "/nuxel/services/$service/src/." "$STAGE/usr/lib/nuxel/$service/"'
      in rootfs_builder)
for image_path, source in (
    ("/usr/lib/nuxel/nuxel-bridge/pwa_store.py", "services/nuxel-bridge/src/pwa_store.py"),
    ("/usr/lib/nuxel/nuxel-bridge/bridge.py", "services/nuxel-bridge/src/bridge.py"),
    ("/usr/lib/nuxel/nuxel-bridge/media_store.py", "services/nuxel-bridge/src/media_store.py"),
    ("/usr/share/nuxel/pwa/nuxel-apps/photos/js/photos.js", "pwa/nuxel-apps/photos/js/photos.js"),
    ("/usr/lib/nuxel/nuxel-smooth-sample.py", "tools/performance/nuxel-smooth-sample.py"),
):
    check(f"rootfs verifier exact parity {image_path}",
          f"'{image_path}': '{source}'" in rootfs_verify)
check("rootfs verifier requires smoothness toolkit file",
      "'/usr/lib/nuxel/nuxel-smooth-sample.py'," in rootfs_verify)

# Reproducible isolated ARM64 build/package/smoke tooling present and honest.
for rel in ("tools/performance/build-smoothageddon-arm64.sh",
            "tools/performance/build-smoothageddon-arm64-inside.sh",
            "tools/performance/package-smoothageddon-userspace.py",
            "tests/smoothageddon/smoke_statusbar_arm64.sh"):
    tool = ROOT / rel
    check(f"{rel} exists and is executable",
          tool.is_file() and bool(tool.stat().st_mode & 0o111))

outer_build = (ROOT / "tools/performance/build-smoothageddon-arm64.sh").read_text()
inner_build = (ROOT / "tools/performance/build-smoothageddon-arm64-inside.sh").read_text()
packager = (ROOT / "tools/performance/package-smoothageddon-userspace.py").read_text()
smoke = (ROOT / "tests/smoothageddon/smoke_statusbar_arm64.sh").read_text()
check("ARM64 wrapper uses an isolated linux/arm64 container",
      "--platform linux/arm64" in outer_build
      and "target=/nuxel,readonly" in outer_build
      and "target=/out" in outer_build)
check("ARM64 builder compiles production statusbar with target Wayland/Cairo/Pango deps",
      "nuxel-statusbar.c" in inner_build
      and "pkg-config --cflags wayland-client cairo pangocairo pango" in inner_build
      and "pkg-config --libs wayland-client cairo pangocairo pango" in inner_build)
check("ARM64 build validates ELF/RPATH/dependencies and signature marker",
      "grep -q 'ARM aarch64'" in inner_build
      and "RPATH|RUNPATH" in inner_build
      and "not found" in inner_build
      and "sig=2 L%d W%d H%d S%d land%d t=%s" in inner_build)
check("packager requires all seven userspace payload targets with modes",
      packager.count('usr/lib/nuxel/') >= 5
      and '"usr/lib/nuxel/nuxel-statusbar": 0o755' in packager
      and '"usr/lib/nuxel/nuxel-smooth-sample.py": 0o755' in packager
      and '"usr/lib/nuxel/nuxel-bridge/pwa_store.py": 0o644' in packager
      and '"usr/lib/nuxel/nuxel-bridge/api.py": 0o644' in packager
      and '"usr/lib/nuxel/nuxel-bridge/bridge.py": 0o644' in packager
      and '"usr/lib/nuxel/nuxel-bridge/media_store.py": 0o644' in packager
      and '"usr/share/nuxel/pwa/nuxel-apps/photos/js/photos.js": 0o644' in packager
      and 'nuxel-smoothageddon-r3-userspace-arm64.tar.gz' in packager)
check("ARM64 smoke is explicitly headless pixman (not a GPU qualification)",
      "WLR_BACKENDS=headless" in smoke and "WLR_RENDERER=pixman" in smoke
      and "No GPU/kbase behavior is claimed" in smoke)
check("ARM64 smoke proves unchanged-repaint skip and geometry/state changes",
      "unchanged bar skips shm allocation" in smoke
      and "model state change repaints" in smoke
      and "output resize repaints" in smoke
      and "output scale change repaints" in smoke)

print(f"\n{len(fails)} failing check(s)")
sys.exit(1 if fails else 0)
