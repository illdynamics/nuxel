#!/usr/bin/env python3
"""Merge Nuxel BlueZ policy keys into /etc/bluetooth/main.conf.

BlueZ 5.87 (Fedora 43) reads a single /etc/bluetooth/main.conf; it does NOT
load drop-in files from main.conf.d/ (the binary only ever opens
"%*s/main.conf").  The repository keeps the policy in
configs/nuxel/bluetooth/main.conf.d/60-nuxel.conf as the reviewable source of
truth; this tool applies those sections/key-values into the real main.conf so
the policy is actually effective on the device.

Usage: nuxel-bluez-mainconf.py MAIN_CONF SNIPPET_CONF [--check]

Idempotent: running it twice changes nothing the second time.  It only adds or
replaces the keys named in the snippet and never removes unrelated settings.
"""
import re
import sys

SECTION_RE = re.compile(r"^\s*\[([^\]]+)\]\s*$")
KEY_RE = re.compile(r"^\s*([A-Za-z0-9_.-]+)\s*=")


def parse_snippet(text):
    out = {}
    section = None
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or line.startswith(";"):
            continue
        m = SECTION_RE.match(line)
        if m:
            section = m.group(1)
            out.setdefault(section, {})
            continue
        m = KEY_RE.match(raw)
        if m and section is not None:
            out[section][m.group(1)] = raw.split("=", 1)[1].strip()
    return out


def merge(main_text, snippet):
    lines = main_text.splitlines()
    section_index = {}   # section name -> (start_of_body, end_of_body)
    current = None
    start = None
    for i, raw in enumerate(lines):
        m = SECTION_RE.match(raw)
        if m:
            if current is not None:
                section_index[current] = (start, i)
            current = m.group(1)
            start = i + 1
    if current is not None:
        section_index[current] = (start, len(lines))

    # Apply in reverse section order so earlier indices stay valid, but to keep
    # it simple we do a single scan while tracking the section for each line.
    out = []
    applied = {sec: set() for sec in snippet}
    seen_sections = set()
    cur = None
    last_key_line = {}  # (section, key) -> index in out
    for raw in lines:
        m = SECTION_RE.match(raw)
        if m:
            cur = m.group(1)
            seen_sections.add(cur)
        out.append(raw)
        km = KEY_RE.match(raw) if cur else None
        if km:
            last_key_line[(cur, km.group(1))] = len(out) - 1

    # Walk output and replace existing keys in place, remembering where each
    # section's body ends to insert missing keys.
    text = "\n".join(out) + ("\n" if main_text.endswith("\n") else "")
    result = []
    cur = None
    pending = {sec: dict(vals) for sec, vals in snippet.items()}
    for raw in text.splitlines():
        m = SECTION_RE.match(raw)
        if m:
            # Close the previous section: insert anything still pending.
            if cur is not None and pending.get(cur):
                for k, v in list(pending[cur].items()):
                    result.append("%s = %s" % (k, v))
                    del pending[cur][k]
            cur = m.group(1)
            result.append(raw)
            continue
        km = KEY_RE.match(raw) if cur else None
        if km and cur in pending and km.group(1) in pending[cur]:
            k = km.group(1)
            result.append("%s = %s" % (k, pending[cur].pop(k)))
            continue
        result.append(raw)
    if cur is not None and pending.get(cur):
        for k, v in list(pending[cur].items()):
            result.append("%s = %s" % (k, v))
            del pending[cur][k]
    # Append entirely missing sections.
    for sec, vals in pending.items():
        if vals:
            result.append("")
            result.append("[%s]" % sec)
            for k, v in vals.items():
                result.append("%s = %s" % (k, v))
    return "\n".join(result) + "\n"


def main(argv):
    args = list(argv[1:])
    check_only = "--check" in args
    args = [a for a in args if a != "--check"]
    if len(args) < 2:
        print(__doc__, file=sys.stderr)
        return 2
    main_path, snippet_path = args[0], args[1]
    snippet = parse_snippet(open(snippet_path, encoding="utf-8").read())
    original = open(main_path, encoding="utf-8").read() if main_path != "-" else ""
    merged = merge(original, snippet)
    if check_only:
        return 0 if merged == original else 1
    with open(main_path, "w", encoding="utf-8") as fh:
        fh.write(merged)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
