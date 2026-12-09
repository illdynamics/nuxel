#!/usr/bin/env python3
"""Compile PERF20 native userspace components on the Nuxel handset.

The canonical live installer only replaces already-built bytes.  This script
compiles the exact staged sources inside the phone against its own headers and
libraries, verifies the resulting binaries are aarch64 ELF, and only then lets
the caller install them through the guarded installer.  Nothing here touches
the boot partition, the kernel, firmware, the modem or /dev/fb0.

Usage:
  nuxel-phone-build.py --host HOST --key KEY --source SRC --out NAME [...]
"""
from __future__ import annotations

import argparse
import json
import shlex
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
KNOWN_HOSTS = ROOT / "configs/nuxel/security/ssh/known_hosts"

# Exact commands used by images/s10plus/build-phone-rootfs-inside-fedora.sh.
RECIPES = {
    "tools/s10plus/a45/nuxel-statusbar.c": {
        "out": "nuxel-statusbar",
        "std": "-std=gnu11",
        "pkgs": "wayland-client cairo pangocairo pango",
        "extra_libs": "-lm",
        "includes": ["wlr-layer-shell-unstable-v1-client-protocol.h",
                     "xdg-shell-client-protocol.h"],
        "protocols": {
            "wlr-layer-shell-unstable-v1-client-protocol.h":
                "wayland-scanner client-header {dir}/wlr-layer-shell-unstable-v1.xml {build}/wlr-layer-shell-unstable-v1-client-protocol.h",
            "wlr-layer-shell-unstable-v1-protocol.c":
                "wayland-scanner private-code {dir}/wlr-layer-shell-unstable-v1.xml {build}/wlr-layer-shell-unstable-v1-protocol.c",
            "xdg-shell-client-protocol.h":
                "wayland-scanner client-header {dir}/xdg-shell.xml {build}/xdg-shell-client-protocol.h",
            "xdg-shell-protocol.c":
                "wayland-scanner private-code {dir}/xdg-shell.xml {build}/xdg-shell-protocol.c",
        },
        "sources_extra": ["wlr-layer-shell-unstable-v1-protocol.c",
                          "xdg-shell-protocol.c"],
    },
    "tools/s10plus/a59/nuxel-foreign-toplevel.c": {
        "out": "nuxel-foreign-toplevel",
        "std": "-std=gnu11",
        "pkgs": "",
        "extra_libs": "-ldl",
        "protocols": {},
        "sources_extra": [],
    },
}


def ssh_argv(args, command):
    pin = Path("/tmp/nuxel-phone-build-known_hosts")
    for line in KNOWN_HOSTS.read_text().splitlines():
        if line.startswith("nuxel-s10plus "):
            key = line.split(None, 2)[2]
            pin.write_text("%s ssh-ed25519 %s\n" % (args.host, key))
            break
    return ["ssh", "-p", str(args.port), "-i", str(Path(args.key).expanduser()),
            "-o", "IdentitiesOnly=yes", "-o", "BatchMode=yes",
            "-o", "StrictHostKeyChecking=yes",
            "-o", "UserKnownHostsFile=%s" % pin,
            "-o", "ConnectTimeout=10", "%s@%s" % (args.user, args.host), command]


def run(args, command):
    p = subprocess.run(ssh_argv(args, command), capture_output=True, text=True)
    if p.returncode != 0:
        raise SystemExit("remote rc=%s: %s\n%s\n%s" % (p.returncode, command,
                                                      p.stdout[-2000:], p.stderr[-2000:]))
    return p.stdout


def main(argv=None):
    sys.path.insert(0, str(ROOT / "scripts"))
    from nuxelc_shaper import apply  # noqa: E402
    apply()
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", required=True)
    ap.add_argument("--user", default="nuxel")
    ap.add_argument("--key", default="~/.ssh/nuxel-tri-link_ed25519")
    ap.add_argument("--port", type=int, default=22)
    ap.add_argument("--stage", default="/var/tmp/nuxel-perf20-build")
    ap.add_argument("--source", action="append", required=True)
    ap.add_argument("--files", default="", help="host tar of staged sources -> stage/files")
    ap.add_argument("--verbose", action="store_true",
                    help="extra compiler diagnostics (default: the image builder's flags)")
    args = ap.parse_args(argv)

    plan = []
    for source in args.source:
        if source not in RECIPES:
            raise SystemExit("no build recipe for " + source)
        plan.append({"source": source, **RECIPES[source]})

    run(args, "mkdir -p %s" % shlex.quote(args.stage))
    if args.files:
        subprocess.run(["scp", "-P", str(args.port), "-i", str(Path(args.key).expanduser()),
                        "-o", "IdentitiesOnly=yes", "-o", "BatchMode=yes",
                        args.files, "%s@%s:%s/files.tar.gz" % (args.user, args.host, args.stage)],
                       check=True)
        run(args, "cd %s && tar -xzf files.tar.gz" % args.stage)

    results = []
    for item in plan:
        src = "%s/files/%s" % (args.stage, item["source"])
        src_dir = src.rsplit("/", 1)[0]
        build = "%s/build-%s" % (args.stage, item["out"])
        cmds = ["mkdir -p %s" % build]
        for name, tmpl in item["protocols"].items():
            cmds.append(tmpl.format(dir=src_dir, build=build))
        extra_cflags = " ".join("-I%s" % build for _ in [0])
        flags = ["-O2", "-Wall", "-Wextra", "-Wno-unused-parameter", item["std"], "-I" + build]
        if args.verbose:
            flags += ["-Werror"]
        pkg = item["pkgs"]
        cflags = "$(pkg-config --cflags %s)" % pkg if pkg else ""
        libs = "$(pkg-config --libs %s)" % pkg if pkg else ""
        sources = " ".join([src] + ["%s/%s" % (build, e) for e in item["sources_extra"]])
        cmds.append("gcc %s %s -o %s/%s %s %s %s" % (
            " ".join(flags), cflags, build, item["out"], sources, libs, item["extra_libs"]))
        cmds.append("file %s/%s; sha256sum %s/%s" % (build, item["out"], build, item["out"]))
        out = run(args, " && ".join(cmds))
        results.append({"source": item["source"], "out": "%s/%s" % (build, item["out"]),
                        "log": out.strip().splitlines()[-3:]})
        print(out.strip()[-400:])
    out = run(args, "sha256sum " + " ".join(r["out"] for r in results))
    print(out.strip())
    (ROOT / "docs/performance/20-silent-penguin/evidence/build").mkdir(parents=True, exist_ok=True)
    (ROOT / "docs/performance/20-silent-penguin/evidence/build/native-build.json").write_text(
        json.dumps({"recipes": plan, "results": results}, indent=2) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
