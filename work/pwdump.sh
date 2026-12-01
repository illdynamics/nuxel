#!/bin/bash
export XDG_RUNTIME_DIR=/run/nuxel-wayland
pw-dump 2>/dev/null | python3 -c '
import sys,json
d=json.load(sys.stdin)
for o in d:
    p=o.get("info",{}).get("props",{}) if isinstance(o.get("info"),dict) else {}
    name=p.get("node.name") or p.get("device.name") or ""
    if "hw_0_1" in name or "hw_0_13" in name or "alsa_output" in name or "alsa_input" in name:
        print(o.get("type"), "id",o.get("id"), "state=",o.get("info",{}).get("state"), "name=",name, "media.class=",p.get("media.class"))
'
