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
    t0 = time.time()
    ctrl = kernel_nci.KernelNci()
    target = None
    evidence = {"success": False, "aid": "F04E5558454C0001", "select_hex": SELECT.hex(), "steps": []}
    try:
        ctrl.open()
        ctrl.start_poll(timeout_s=2.0)
        deadline = t0 + max(1.0, args.timeout)
        targets = []
        while time.time() < deadline:
            targets = ctrl.targets(timeout_s=min(1.0, max(0.1, deadline - time.time())))
            if targets:
                break
            time.sleep(0.2)
        evidence["targets"] = targets
        if not targets:
            evidence["error"] = "NO_TAG"
            print(json.dumps(evidence, sort_keys=True))
            return 2
        target = targets[0]
        proto = kernel_nci.protocol_from_mask(target.get("protocols"))
        ctrl.set_target(target["target_index"], proto, target.get("uid"))
        evidence["target_index"] = target["target_index"]
        evidence["protocol"] = proto
        sel = ctrl.transceive(SELECT, timeout_s=args.apdu_timeout)
        evidence["steps"].append({"select_response_hex": sel.hex()})
        if sel[-2:] != SW_OK:
            evidence["error"] = "SELECT_REJECTED"
            print(json.dumps(evidence, sort_keys=True))
            return 3
        apdu, expected = challenge()
        response = ctrl.transceive(apdu, timeout_s=args.apdu_timeout)
        ok, verdict = verify(response, expected)
        evidence["challenge_expected"] = expected.hex()
        evidence["challenge_response"] = response.hex()
        evidence["challenge_verdict"] = verdict
        evidence["nuxel_display"] = DISPLAY_TEXT if ok else None
        evidence["success"] = bool(ok)
        if not ok:
            evidence["error"] = verdict
        print(json.dumps(evidence, sort_keys=True))
        return 0 if ok else 4
    except Exception as exc:  # diagnostic result; never fabricate a response
        evidence["error"] = "%s: %s" % (getattr(exc, "code", type(exc).__name__), exc)
        print(json.dumps(evidence, sort_keys=True))
        return 5
    finally:
        try:
            ctrl.close()
        except Exception:
            pass


if __name__ == "__main__":
    raise SystemExit(main())
