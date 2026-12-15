#!/usr/bin/env python3
"""Root-side bounded enforcement of GeoClue source switches.

The location policy remains authored by the bridge at
``/var/lib/nuxel/permissions/location-policy.json``.  The bridge itself is
unprivileged and cannot write /etc/geoclue; this helper is the small, explicit
privilege boundary that reconciles GeoClue's [ip]/[wifi] enable flags.

It edits ONLY the two ``enable`` keys in /etc/geoclue/geoclue.conf.  It never
enables GNSS, touches the GNSS rail, changes networking, or opens devices.
After an actual change it queues a try-restart of a running GeoClue.
Config readback is not proof of runtime reload or native-client revocation.

Usage:
    nuxel-geoclue-source-config            apply policy, print JSON result
    nuxel-geoclue-source-config --check    read-only: is the installed config
                                           effective and matching policy?

Both exit 0 only when the effective on-disk config matches the policy.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile

POLICY = os.environ.get("NUXEL_LOCATION_POLICY",
                        "/var/lib/nuxel/permissions/location-policy.json")
CONF = os.environ.get("NUXEL_GEOCLUE_CONF", "/etc/geoclue/geoclue.conf")
SERVICE = os.environ.get("NUXEL_GEOCLUE_SERVICE", "geoclue.service")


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


def _rewrite(lines, want):
    """Return (new_lines, changed, seen) with only [ip]/[wifi] enable= rewritten.

    ``seen`` counts the enable= keys found in each of the two sections so the
    caller can refuse a config with a missing or duplicated key instead of
    guessing which one is authoritative.
    """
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
    return out, changed, seen


def _effective_network_enable(conf=CONF):
    """Read back the effective [ip]/[wifi] enable values (None = not present).

    Both sections must exist and agree; a partially applied config is treated
    as not effective (None) so it can never be reported as enforced.
    """
    try:
        with open(conf, encoding="utf-8") as fh:
            lines = fh.readlines()
    except (OSError, UnicodeError):
        return None
    seen, section = {}, None
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("[") and stripped.endswith("]"):
            section = stripped[1:-1].strip().lower()
        elif section in ("ip", "wifi") and "=" in line and not stripped.startswith("#"):
            k, v = line.split("=", 1)
            if k.strip().lower() == "enable":
                value = v.strip().lower()
                if section in seen or value not in ("true", "false"):
                    return None
                seen[section] = value == "true"
    if set(seen) != {"ip", "wifi"} or seen["ip"] != seen["wifi"]:
        return None
    return seen["ip"]


def _restart_geoclue(service=SERVICE):
    """Queue a restart of a running GeoClue without waiting on our own unit.

    GeoClue Requires/After this oneshot, so a synchronous restart can deadlock.
    A successful submission is not proof that the daemon has reloaded.
    """
    unit = os.environ.get("NUXEL_GEOCLUE_SYSTEMCTL")
    if unit is None:
        if not shutil.which("systemctl"):
            return {"restart_queued": False, "detail": "systemctl unavailable"}
        cmd = ["systemctl", "--no-block", "try-restart", service]
    else:
        # Test hook: replace the systemctl invocation with a recording script.
        cmd = [unit, "--no-block", "try-restart", service]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=15)
        return {"restart_queued": r.returncode == 0,
                "detail": (r.stdout or r.stderr or "").strip()[:200]}
    except (OSError, subprocess.SubprocessError) as exc:
        return {"restart_queued": False, "detail": str(exc)[:200]}


def apply_policy(conf=CONF, policy=POLICY, restart=True):
    want_bool = network_source_enabled(read_policy(policy))
    want = "true" if want_bool else "false"
    try:
        with open(conf, encoding="utf-8") as fh:
            lines = fh.readlines()
    except (OSError, UnicodeError) as exc:
        return {"success": False, "error": str(exc), "conf": conf}
    out, changed, seen = _rewrite(lines, want)
    if any(count != 1 for count in seen.values()):
        return {"success": False, "error": "missing or duplicate network enable keys",
                "conf": conf, "seen": seen}
    if changed:
        tmp = None
        try:
            fd, tmp = tempfile.mkstemp(prefix=".nuxel-geoclue-",
                                       dir=os.path.dirname(os.path.abspath(conf)))
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                fh.writelines(out)
                os.fchmod(fh.fileno(), 0o644)
                fh.flush()
                os.fsync(fh.fileno())
            os.replace(tmp, conf)
            tmp = None
        except OSError as exc:
            return {"success": False, "error": str(exc), "conf": conf,
                    "network_enable": want_bool, "changed": False}
        finally:
            if tmp is not None:
                try:
                    os.unlink(tmp)
                except OSError:
                    pass
    effective = _effective_network_enable(conf)
    matched = effective is not None and effective == want_bool
    result = {"success": matched, "network_enable": want_bool,
              "effective_network_enable": effective, "changed": changed,
              "conf": conf}
    if changed and restart:
        result["geoclue"] = _restart_geoclue()
    return result


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if "--check" in argv:
        want = network_source_enabled(read_policy())
        effective = _effective_network_enable()
        ok = effective is not None and effective == want
        print(json.dumps({"success": ok, "network_enable": want,
                          "effective_network_enable": effective,
                          "check_only": True}, sort_keys=True))
        return 0 if ok else 1
    result = apply_policy()
    print(json.dumps(result, sort_keys=True))
    return 0 if result.get("success") else 1


if __name__ == "__main__":
    sys.exit(main())
