#!/bin/bash
# Mint an app-bound launcher token for $1 (default org.nuxel.Home)
APP=${1:-org.nuxel.Home}
SEC=$(cat /etc/nuxel/keyring-launcher.secret)
curl -s -X POST http://127.0.0.1:8080/api/v1/auth/app-token -H "Content-Type: application/json" -H "X-Nuxel-Launcher-Secret: $SEC" -d "{\"app_id\":\"$APP\"}" | python3 -c "import sys,json; print(json.load(sys.stdin).get(\"token\",\"\"))"
