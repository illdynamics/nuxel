#!/bin/bash
set -euo pipefail
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
python3 stage-home.py "$tmp"
python3 - "$tmp" <<'PY'
import runpy
import sys
import threading
from pathlib import Path
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer

handler = runpy.run_path('home-preview.py')['Assets']
handler.do_GET.__globals__['ROOT'] = Path(sys.argv[1]) / 'usr/share/nuxel/preview'
with ThreadingHTTPServer(('127.0.0.1', 0), handler) as server:
    threading.Thread(target=server.serve_forever, daemon=True).start()
    for path, code in [('/pwa/nuxel-home/index.html', 200),
                       ('/pwa/nuxel-common/bridge.js?v=1', 200),
                       ('/../../../../../../etc/passwd', 404), ('/', 404)]:
        client = HTTPConnection(*server.server_address, timeout=5)
        client.request('GET', path)
        response = client.getresponse()
        assert response.status == code, path
        assert response.read()
        client.close()
    server.shutdown()
PY
