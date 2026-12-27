#!/usr/bin/env python3
"""Run one benign Pixel HCE challenge/response exchange through native Nuxel.

This is an external hardware-test harness (not the Nuxel daemon).  It uses the
native Linux Nuxel NFC code for discovery/activation/ISO-DEP and emits JSON
diagnostic evidence.  It MUST NOT be reported as success unless the SELECT and
HMAC response are actual bytes returned by AF_NFC.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
import time

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "services", "nuxel-nfc"))
sys.path.insert(0, os.path.dirname(__file__))

from nuxel_nfc import kernel_nci  # noqa: E402
from pixel_exchange import DISPLAY_TEXT, SELECT, SW_OK, challenge, verify  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--timeout", type=float, default=10.0)
    ap.add_argument("--apdu-timeout", type=float, default=3.0)
    args = ap.parse_args()
    if not math.isfinite(args.timeout) or not 1 <= args.timeout <= 120:
        ap.error('--timeout must be in [1, 120] seconds')
    if not math.isfinite(args.apdu_timeout) or not 0.05 <= args.apdu_timeout <= 30:
        ap.error('--apdu-timeout must be in [0.05, 30] seconds')
    t0 = time.monotonic()
    ctrl = kernel_nci.KernelNci()
    evidence = {"success": False, "aid": "F04E5558454C0001", "select_hex": SELECT.hex(), "steps": []}
    try:
        code = exchange(ctrl, args, evidence, t0)
    except Exception as exc:
        evidence["stage"] = getattr(exc, "stage", evidence.get("stage"))
        evidence["error"] = "%s: %s" % (getattr(exc, "code", type(exc).__name__), exc)
        code = 5
    finally:
        try:
            ctrl.close()
            evidence["cleanup_ok"] = True
        except Exception as exc:
            evidence["cleanup_ok"] = False
            evidence["cleanup_error"] = "%s: %s" % (type(exc).__name__, exc)
    if not evidence["cleanup_ok"]:
        code = code or 6
        evidence["success"] = False
        evidence["nuxel_display"] = None
    evidence["elapsed_s"] = round(time.monotonic() - t0, 3)
    print(json.dumps(evidence, sort_keys=True))
    return code


def exchange(ctrl, args, evidence, t0):
    evidence["stage"] = "GET_DEVICE"
    ctrl.open()
    evidence["stage"] = "DEV_UP_OR_START_POLL"
    ctrl.start_poll(timeout_s=2.0)
    deadline = time.monotonic() + args.timeout
    print("RF POLL ARMED — tap Pixel now", file=sys.stderr, flush=True)
    evidence["stage"] = "GET_TARGET"
    targets = []
    while time.monotonic() < deadline:
        targets = ctrl.targets(timeout_s=min(1.0, max(0.0, deadline - time.monotonic())))
        if targets:
            break
        time.sleep(min(0.2, max(0.0, deadline - time.monotonic())))
    evidence["targets"] = targets
    if not targets:
        evidence["error"] = "NO_TAG"
        return 2
    evidence["stage"] = "SELECT_ISO_DEP_TARGET"
    target = next((t for t in targets if t.get("protocols", 0) &
                   (kernel_nci.NFC_PROTO_ISO14443_MASK |
                    kernel_nci.NFC_PROTO_ISO14443_B_MASK)), None)
    if target is None:
        evidence["error"] = "NO_ISO_DEP_TARGET"
        return 3
    proto = (kernel_nci.NFC_PROTO_ISO14443 if target["protocols"] &
             kernel_nci.NFC_PROTO_ISO14443_MASK else kernel_nci.NFC_PROTO_ISO14443_B)
    ctrl.set_target(target["target_index"], proto, target.get("uid"))
    evidence["target_index"] = target["target_index"]
    evidence["protocol"] = proto
    evidence["stage"] = "AF_NFC_APDU_BATCH"
    apdu, expected = challenge()
    evidence["challenge_apdu_hex"] = apdu.hex()
    replies = ctrl.transceive_apdus((SELECT, apdu), timeout_s=args.apdu_timeout)
    if not replies or len(replies[0]) < 2:
        raise kernel_nci.KernelNciError("missing SELECT response", "NFC_SHORT_READ")
    sel = replies[0]
    evidence["steps"].append({"select_response_hex": sel.hex()})
    if sel[-2:] != SW_OK:
        evidence["error"] = "SELECT_REJECTED"
        return 3
    if len(replies) != 2:
        raise kernel_nci.KernelNciError("missing challenge response", "NFC_SHORT_READ")
    response = replies[1]
    evidence["stage"] = "VERIFY_CHALLENGE"
    evidence["elapsed_s"] = round(time.monotonic() - t0, 3)
    ok, verdict = verify(response, expected)
    evidence["challenge_response"] = response.hex()
    evidence["challenge_verdict"] = verdict
    evidence["nuxel_display"] = DISPLAY_TEXT if ok else None
    evidence["success"] = bool(ok)
    if not ok:
        evidence["error"] = verdict
    return 0 if ok else 4


if __name__ == "__main__":
    raise SystemExit(main())
