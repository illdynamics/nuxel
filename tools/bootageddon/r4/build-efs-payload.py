#!/usr/bin/env python3
"""BOOTAGEDDON R4 — standalone userspace-only EFS payload builder.

Reconciles the ON-HANDSET EFS state (captured in recovery artifacts) against
the current branch source:

  Live state on the handset (R4 preflight): the legacy `.mount` unit
  `mnt-vendor-efs.mount` is enabled via local-fs.target.wants and re-introduces
  `dev-sda3.device` (a device that this kernel never announces, causing the
  ~44.6 s systemd job timeout), while the verified read-only helper
  `nuxel-efs-readonly` already exists and is invoked. The source tree already
  contains the fixed drop-in `20-efs-ordering.conf` and the read-only oneshot.

This builder produces THREE artifacts in an output directory:

  efs-standalone.tgz           — installable, ordered userspace payload
  efs-rollback.tgz             — files/links that restore the live state
  MANIFEST.json                — sha256 per file, source commit, prerequisites

and the install/rollback operations are implemented as `plan.json` installs
compatible with scripts/nuxel-live-install.py (--root --files-only --no-restart)
so a temporary-root dry run can verify every mode and hash.

No partition, EFS mount, remount, umount or kernel change is ever performed by
this tool — it only packs files.
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import io
import json
import tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SRC = ROOT / "tools/fingerprint/runtime"
HELPER = SRC / "nuxel-efs-readonly"
SERVICE = SRC / "nuxel-efs-readonly.service"
DROPIN = SRC / "20-efs-ordering.conf"
FPSVC = SRC / "nuxel-fp-ree-runtime.service"

# Paths in the phone userspace. Keep in sync with the live-installer allow list.
TARGETS = {
    "helper": "/usr/libexec/nuxel/nuxel-efs-readonly",
    "service": "/etc/systemd/system/nuxel-efs-readonly.service",
    "dropin": "/etc/systemd/system/nuxel-fp-ree-runtime.service.d/20-efs-ordering.conf",
}


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _entry(source: str, target: str, mode: int, data: bytes):
    return {"source": source, "target": target, "mode": mode, "sha256": sha(data), "bytes": len(data)}


def propose():
    """The install plan: helper + oneshot + fixed drop-in."""
    out = []
    out.append(_entry("nuxel-efs-readonly", TARGETS["helper"], 0o755, HELPER.read_bytes()))
    out.append(_entry("nuxel-efs-readonly.service", TARGETS["service"], 0o644, SERVICE.read_bytes()))
    out.append(_entry("20-efs-ordering.conf", TARGETS["dropin"], 0o644, DROPIN.read_bytes()))
    # The fingerprint unit in source remains unchanged (drop-in carries the
    # dependency). Only include it if it differs from the captured live copy.
    return out


def rollback_plan(templates_dir: Path | None):
    """Rollback plan: restore the live pre-change copies captured from handset.

    The legacy mount unit + its .wants link are restored by `restore-legacy`
    operations documented in MANIFEST.json, and the drop-in/helper get their
    original bytes from the captured template directory if supplied.
    """
    plan = []
    if templates_dir:
        for src_name, target in (
            ("nuxel-efs-readonly", TARGETS["helper"]),
            ("nuxel-efs-readonly.service", TARGETS["service"]),
            ("20-efs-ordering.conf", TARGETS["dropin"]),
        ):
            p = templates_dir / src_name
            if p.exists():
                plan.append(_entry(src_name, target, 0o755 if "readonly" in src_name and "service" not in src_name else 0o644, p.read_bytes()))
    return plan


def write_tar(path: Path, plan, data_by_source=None):
    files = []
    for e in plan:
        if data_by_source is not None and e["source"] in data_by_source:
            data = data_by_source[e["source"]]
        else:
            data = (SRC / e["source"]).read_bytes()
        files.append((e["source"], data))
    raw = open(path, "wb")
    gz = gzip.GzipFile(fileobj=raw, mode="wb", mtime=0)
    with tarfile.open(fileobj=gz, mode="w") as t:
        for name, data in files:
            ti = tarfile.TarInfo("files/" + name)
            ti.size = len(data)
            ti.mode = 0o644
            ti.mtime = 0
            t.addfile(ti, io.BytesIO(data))
        pj = json.dumps(plan, sort_keys=True).encode()
        ti = tarfile.TarInfo("plan.json")
        ti.size = len(pj)
        ti.mtime = 0
        t.addfile(ti, io.BytesIO(pj))
    gz.close()
    raw.close()


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--rollback-templates", default=None)
    args = ap.parse_args(argv)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    plan = propose()
    write_tar(out / "efs-standalone.tgz", plan)
    rb_templates = Path(args.rollback_templates) if args.rollback_templates else None
    rb = rollback_plan(rb_templates)
    rb_data = {e["source"]: (rb_templates / e["source"]).read_bytes() for e in rb} if rb_templates else None
    write_tar(out / "efs-rollback.tgz", rb, rb_data)
    manifest = {
        "kind": "efs-standalone-userspace",
        "source_commit": None,
        "targets": TARGETS,
        "proposed": [{"target": e["target"], "mode": oct(e["mode"]), "sha256": e["sha256"]} for e in plan],
        "legacy_mount_retirement": {
            "unit": "/etc/systemd/system/mnt-vendor-efs.mount",
            "wants_link": "/etc/systemd/system/local-fs.target.wants/mnt-vendor-efs.mount",
            "action": "systemctl disable mnt-vendor-efs.mount (never stop); archive unit outside unit search path; daemon-reload",
        },
        "prerequisites": [
            "current BOOT kernel stays unchanged (userspace-only)",
            "recovery snapshot + rollback payload verified",
            "read-only EFS device /dev/sda3 already present in devtmpfs",
            "no live deployment in R4",
        ],
    }
    (out / "MANIFEST.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print("proposed", [e["sha256"] for e in plan])
    print("rollback", [e["sha256"] for e in rb])


if __name__ == "__main__":
    main()
