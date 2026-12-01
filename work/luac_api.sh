#!/bin/bash
F=/usr/share/wireplumber/scripts/session-services.lua
grep -aoE "ObjectManager[^ ]{0,20}|objectManager:[a-zA-Z]+|Node:[a-zA-Z]+|node:[a-zA-Z]+|configure:[a-zA-Z]+|[a-zA-Z]+\.properties" "$F" | sort | uniq -c | sort -rn | head -40
