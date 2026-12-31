#!/usr/bin/env python3
"""Fail-closed preflight for images/s10plus/build-phone-rootfs-inside-fedora.sh.

The Fedora rootfs builder mounts the repository at /nuxel inside a Fedora 43
ARM64 container and copies/compiles inputs by absolute /nuxel/... paths.  A
missing checkout input only surfaces when the multi-hour rootfs build reaches
that line -- v0.9.90-beta aborted on a gitignored generated header
(tools/s10plus/a45/navdock-art.h) after the whole run.

This gate replays the builder's /nuxel references against a clean checkout
(seconds, no container, no network) and fails if any literal input is absent:

  * /nuxel/<path> tokens are split on shell metacharacters
  * first-segment names that are not top-level repository directories are
    staged-rootfs destinations (usr/..., etc/..., home/...) and skipped
  * build outputs produced by the same script (build/out/..., tmp/...),
    the generated navdock header, and shell-variable/loop-variable tokens
    are not checkout inputs and are skipped
  * globs must have an existing base directory
  * a handful of loop variables ($_app, $_diag, $_priv, $_desk, $_w, $_svc,
    $_of, $_zc_src, $_protocol, $service, $unit) are expanded over their
    in-script literal lists so templated /nuxel paths are checked too

Usage: python3 tools/s10plus/verify-s10plus-rootfs-inputs.py [--root DIR]
"""
from __future__ import annotations

import argparse
import re
import sys
from itertools import product
from pathlib import Path

BUILDER = "images/s10plus/build-phone-rootfs-inside-fedora.sh"

# Inputs the builder itself produces or generates before consuming them.
GENERATED_PREFIXES = ("build/out/", "build/output/", "build/pwnage61000/", "tmp/")
GENERATED_EXACT = {"tools/s10plus/a45/navdock-art.h"}

# First path segment of staged-rootfs destinations, never checkout inputs.
DESTINATION_TOP = {
    "usr", "etc", "var", "home", "opt", "run", "lib", "lib64", "srv",
    "boot", "tmp", ".config", ".mozilla", "Shared",
}

TOKEN = re.compile(r'(?<![A-Za-z0-9_./])/nuxel/([^\s"\'|;&)]+)')


def literal_tokens(text: str):
    toks = set()
    for match in TOKEN.finditer(text):
        tok = match.group(1)
        if "$" in tok or "`" in tok:
            continue
        tok = tok.rstrip('.,;:').replace("}", "")
        if tok:
            toks.add(tok)
    return toks


# Literal item lists for the for-loops that build /nuxel paths (kept in sync
# with images/s10plus/build-phone-rootfs-inside-fedora.sh).
LOOP_LISTS = {
    "_app": ("nuxel-contacts", "nuxel-messages", "nuxel-dialer"),
    "_diag": ("nfc", "led", "modem", "camera", "sensors", "gnss", "power",
              "wifi", "bluetooth"),
    "_priv": ("camera", "microphone"),
    "_desk": ("org.mozilla.firefox", "org.videolan.VLC", "org.signal.Signal",
              "com.stremio.Stremio", "org.gnome.FileRoller", "org.gnome.Loupe",
              "org.gnome.Papers", "org.gnome.SystemMonitor", "nuxel-software"),
    "_w": ("firefox", "vlc", "signal", "stremio"),
    "_svc": ("nuxel-bridge", "nuxel-button-manager", "nuxel-http-bridge",
             "nuxel-touch-arm", "nuxel-web", "nuxel-wl-fb"),
    "_of": ("__init__.py", "policy.py", "sensors.py", "apply.py", "scopes.py"),
    "_zc_src": ("nuxel-zc-present-prod2.c", "decon-uapi.h", "dmabuf-alloc.h",
                "present-state.h", "present-fence.h"),
    "_protocol": ("linux-dmabuf-unstable-v1", "wlr-screencopy-unstable-v1"),
    "service": ("nuxel-bridge", "nuxel-portal", "nuxel-notifications"),
    "unit": ("nuxel-camera-runtime.service", "nuxel-camera-runtime.timer"),
}

LOOP_TOKEN = re.compile(r'(?<![A-Za-z0-9_./])/nuxel/([^\s"\'|;&)]+)')
VAR_IN_TOKEN = re.compile(r'\$\{?([A-Za-z_][A-Za-z0-9_]*)\}?')


def expand_loop_tokens(text: str):
    """Expand /nuxel paths that contain for-loop variables; skip the rest."""
    out = []
    for match in TOKEN.finditer(text):
        tok = match.group(1).rstrip('.,;:').replace("}", "")
        names = set(VAR_IN_TOKEN.findall(tok))
        if not names:
            continue
        if not names <= set(LOOP_LISTS):
            continue  # runtime variable (STAGE/B/OUT/$_ssp_tool...) - not a checkout input
        parts = re.split(r'(\$\{?[A-Za-z_][A-Za-z0-9_]*\}?)', tok)
        choices = []
        for part in parts:
            if part.startswith("$"):
                choices.append(LOOP_LISTS[part.lstrip("${").rstrip("}")])
            else:
                choices.append((part,))
        for combo in product(*choices):
            out.append("".join(combo))
    return set(out)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[2])
    args = parser.parse_args(argv)
    root = args.root.resolve()
    builder = root / BUILDER
    if not builder.is_file():
        print(f"::error::missing builder: {builder}", file=sys.stderr)
        return 1

    top_level = {p.name for p in root.iterdir()}
    text = builder.read_text()
    tokens = set(literal_tokens(text)) | set(expand_loop_tokens(text))
    missing = []
    checked = 0
    for rel in sorted(tokens):
        first = rel.split("/", 1)[0]
        if first not in top_level or first in DESTINATION_TOP:
            continue
        if rel in GENERATED_EXACT or rel.startswith(GENERATED_PREFIXES):
            continue
        checked += 1
        target = root / rel
        if "*" in rel or "?" in rel:
            base = rel
            while "*" in base or "?" in base:
                base = str(Path(base).parent)
            if (root / base).exists():
                continue
            missing.append(f"{rel}  (glob base missing: {base})")
            continue
        if not target.exists():
            missing.append(rel)

    print(f"s10plus rootfs input preflight: {checked} /nuxel checkout inputs checked")
    if missing:
        print(f"::error::s10plus rootfs builder has {len(missing)} missing checkout input(s):",
              file=sys.stderr)
        for item in missing:
            print("  " + item, file=sys.stderr)
        return 1
    print("s10plus rootfs input preflight: PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
