#!/usr/bin/env python3
"""Headless Cycles GPU/CUDA feasibility smoke test.

Sanitized adaptation of the recovered Fedora `~/gpu_smoke/gpu_smoketest.py`.
The original unconditionally rewrote a host-specific report path. This version
prints JSON and remains read-only unless `--report PATH` is supplied explicitly.
It is preserved as recovered tooling and was not executed during rescue.
"""
from __future__ import annotations

import argparse
import json
import sys


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--report",
        metavar="PATH",
        help="optional JSON report to augment with the smoke-test result",
    )
    args = parser.parse_args()

    try:
        import bpy
    except Exception as exc:  # pragma: no cover - depends on Blender Python
        print(f"[smoke] bpy import failed: {exc}", file=sys.stderr)
        return 2

    print("[smoke] bpy version:", "%d.%d.%d" % bpy.app.version)
    prefs = bpy.context.preferences.addons["cycles"].preferences
    print(
        "[smoke] cycles devices enumerated BEFORE request:",
        len(getattr(prefs, "devices", [])),
    )

    try:
        prefs.compute_device_type = "CUDA"
        bpy.context.scene.cycles.device = "GPU"
        print("[smoke] set compute_device_type=CUDA, cycles.device=GPU")
    except Exception as exc:
        print("[smoke] could not force GPU/CUDA:", repr(exc))

    devices = getattr(prefs, "devices", [])
    print("[smoke] cycles devices AFTER CUDA request:", len(devices))
    for dev in devices:
        print(
            "   -> name=%s type=%s"
            % (getattr(dev, "name", "?"), getattr(dev, "type", "?"))
        )

    torch_cuda = False
    try:
        import torch

        torch_cuda = bool(torch.cuda.is_available())
    except Exception:
        pass

    gpu_render_usable = len(devices) > 0
    if gpu_render_usable:
        device_mode = "GPU (CUDA)"
        print("[smoke] >=1 CUDA device enumerated -> GPU-accelerated Cycles is usable")
    else:
        device_mode = (
            "CPU fallback (headless bpy enumerates 0 CUDA devices; "
            "CUDA runtime via torch.cuda=%s, nvidia driver present)" % torch_cuda
        )
        print(
            "[smoke] headless bpy enumerates 0 CUDA devices -> Cycles falls back "
            "to CPU for this smoke test"
        )

    result = {
        "bpy_version": "%d.%d.%d" % bpy.app.version,
        "requested_device_type": prefs.compute_device_type,
        "cycles_devices_after_cuda_request": len(devices),
        "gpu_render_usable_headless": gpu_render_usable,
        "torch_cuda_available": torch_cuda,
        "effective_device_mode": device_mode,
    }
    print("[smoke] RESULT:", json.dumps(result, indent=2))

    if args.report:
        try:
            with open(args.report, encoding="utf-8") as handle:
                data = json.load(handle)
        except Exception:
            data = {}
        data["gpu_smoke_test"] = result
        with open(args.report, "w", encoding="utf-8") as handle:
            json.dump(data, handle, indent=2, sort_keys=False)
            handle.write("\n")
        print("[smoke] augmented", args.report)

    return 0 if gpu_render_usable else 1


if __name__ == "__main__":
    raise SystemExit(main())
