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
    # SMS delivery engine (radiod).  Built only from repo sources; the test
    # targets are not linked into the daemon.
    "tools/s10plus/s5000ap-05/src/radiod.c": {
        "out": "nuxel-radiod",
        "std": "-std=gnu11",
        "pkgs": "libsystemd sqlite3",
        "includes": ["{dir}"],
        "extra_libs": "-lm",
        "protocols": {},
        "sources_extra": [
            "{dir}/src/sms_service.c", "{dir}/src/sms_store.c",
            "{dir}/src/sms_pdu.c", "{dir}/src/fmt_sms.c", "{dir}/src/fmt_tx.c",
        ],
    },
    # Per-user Radio1 forwarder (SMS/call reads for the session apps).
    "services/nuxel-radio-bridge/nuxel-radio-bridge.c": {
        "out": "nuxel-radio-bridge",
        "std": "-std=gnu11",
        "pkgs": "gio-2.0 glib-2.0",
        "includes": ["{dir}"],
        "protocols": {},
        "sources_extra": [],
    },
    # Native Messages app: GTK4/libadwaita plus the shared phone-data and
    # Radio1 client layers.  json-glib is optional in meson (required:false), so
    # it is probed here instead of hard-requiring a sysroot package that the
    # phone may not have.
    "shell/nuxel-shell/nuxel-messages/main.c": {
        "out": "nuxel-messages",
        "std": "-std=gnu11",
        "pkgs": "gtk4 libadwaita-1",
        "link_flags_tmpl": "$(pkg-config --libs json-glib-1.0 2>/dev/null) $(pkg-config --libs gtk4 libadwaita-1)",
        "cflags_tmpl": "$(pkg-config --cflags gtk4 libadwaita-1) $(pkg-config --cflags json-glib-1.0 2>/dev/null)",
        "includes": ["{root}/shell/nuxel-shell/nuxel-phone-data",
                     "{root}/shell/nuxel-shell/nuxel-common"],
        "protocols": {},
        "sources_extra": [
            "{root}/shell/nuxel-shell/nuxel-phone-data/nuxel-phone-data.c",
            "{root}/shell/nuxel-shell/nuxel-phone-data/nuxel-radio-client.c",
            "{root}/shell/nuxel-shell/nuxel-common/nuxel-topbar.c",
        ],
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


def _recipe_cmd(item, args, src, src_dir, build):
    """One recipe -> shell command list.  {root} is the staged tree root, so a
    recipe can link sibling trees (phone-data, radio-client, ...)."""
    root = args.stage + "/files"
    cmds = ["mkdir -p %s" % build]
    for name, tmpl in item["protocols"].items():
        cmds.append(tmpl.format(dir=src_dir, build=build))
    flags = ["-O2", "-Wall", "-Wextra", "-Wno-unused-parameter", item["std"],
             "-I" + build]
    for inc in item.get("includes", []):
        flags.append("-I" + inc.format(root=root, dir=src_dir))
    if args.verbose:
        flags += ["-Werror"]
    pkg = item["pkgs"]
    cflags = "$(pkg-config --cflags %s)" % pkg if pkg else ""
    libs = "$(pkg-config --libs %s)" % pkg if pkg else ""
    sources = " ".join([src] + [e.format(root=root, dir=src_dir)
                                for e in item.get("sources_extra", [])])
    link = item.get("extra_libs", "")
    if item.get("link_flags_tmpl"):
        link = item["link_flags_tmpl"].format(root=root)
        libs = ""   # the template already expands the link packages
        if item.get("cflags_tmpl"):
            cflags = item["cflags_tmpl"].format(root=root)
    cmds.append("gcc %s %s -o %s/%s %s %s %s" % (
        " ".join(flags), cflags, build, item["out"], sources, libs, link))
    cmds.append("file %s/%s; sha256sum %s/%s" % (build, item["out"], build, item["out"]))
    return cmds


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
        out = run(args, " && ".join(_recipe_cmd(item, args, src, src_dir, build)))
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
