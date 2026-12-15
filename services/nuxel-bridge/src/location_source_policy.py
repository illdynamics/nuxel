#!/usr/bin/env python3
"""Root-side bounded enforcement of GeoClue source switches.

The location policy remains authored by the bridge at
``/var/lib/nuxel/permissions/location-policy.json``.  The bridge itself is
unprivileged and cannot write /etc/geoclue; this helper is the small, explicit
privilege boundary that reconciles GeoClue's [ip]/[wifi] enable flags.

It edits ONLY the two ``enable`` keys in /etc/geoclue/geoclue.conf.  It never
enables GNSS, touches the GNSS rail, changes networking, or opens devices.
"""
from __future__ import annotations

import json
import os
import sys
import tempfile

POLICY = os.environ.get("NUXEL_LOCATION_POLICY", "/var/lib/nuxel/permissions/location-policy.json")
CONF = os.environ.get("NUXEL_GEOCLUE_CONF", "/etc/geoclue/geoclue.conf")


def read_policy(path=POLICY):
    try:
        with open(path, encoding="utf-8") as fh:
            doc = json.load(fh)
        return doc if isinstance(doc, dict) else {}
    except (OSError, ValueError):
        return {}


def network_source_enabled(doc):
    return (doc.get("enabled", False) is True and
            doc.get("network_enabled", doc.get("internet_location", doc.get("enabled"))) is True)


def apply_policy(conf=CONF, policy=POLICY):
    want = "true" if network_source_enabled(read_policy(policy)) else "false"
    try:
        with open(conf, encoding="utf-8") as fh:
            lines = fh.readlines()
    except OSError as exc:
        return {"success": False, "error": str(exc), "conf": conf}
    out, section, changed = [], None, False
    seen = {"ip": 0, "wifi": 0}
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("[") and stripped.endswith("]"):
            section = stripped[1:-1].strip().lower()
        if section in ("ip", "wifi") and "=" in line and not stripped.startswith("#"):
            key, _ = line.split("=", 1)
            if key.strip().lower() == "enable":
                seen[section] += 1
                repl = "%s=%s\n" % (key.strip(), want)
                if line != repl:
                    changed = True
                out.append(repl)
                continue
        out.append(line)
    if any(count != 1 for count in seen.values()):
        return {"success": False, "error": "missing or duplicate network enable keys",
                "conf": conf, "seen": seen}
    if changed:
        tmp = None
        try:
            fd, tmp = tempfile.mkstemp(prefix=".nuxel-geoclue-", dir=os.path.dirname(os.path.abspath(conf)))
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                fh.writelines(out)
                os.fchmod(fh.fileno(), 0o644)
                fh.flush()
                os.fsync(fh.fileno())
            os.replace(tmp, conf)
            tmp = None
        except OSError as exc:
            return {"success": False, "error": str(exc), "conf": conf}
        finally:
            if tmp is not None:
                try:
                    os.unlink(tmp)
                except OSError:
                    pass
    return {"success": True, "network_enable": want == "true",
            "changed": changed, "conf": conf}


def main():
    result = apply_policy()
    print(json.dumps(result, sort_keys=True))
    return 0 if result.get("success") else 1


if __name__ == "__main__":
    sys.exit(main())
