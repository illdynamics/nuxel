"""Count only allowlisted log patterns. No message bodies leave the phone."""

import json
import re
import subprocess
import time

end = int(time.time()) - 1
for start in (end - 120, end - 60):
    data = subprocess.check_output(
        [
            "journalctl",
            "-q",
            "--since",
            "@" + str(start),
            "--until",
            "@" + str(start + 60),
            "-o",
            "json",
            "--output-fields=MESSAGE,_TRANSPORT,_SYSTEMD_UNIT",
        ]
    )
    counts = dict(
        start=start,
        seconds=60,
        kernel=0,
        spi_success=0,
        spi_failure=0,
        bridge=0,
        edge_get_200=0,
        rpc_post_200=0,
    )
    for line in data.splitlines():
        entry = json.loads(line)
        msg = str(entry.get("MESSAGE", ""))
        if entry.get("_TRANSPORT") == "kernel":
            counts["kernel"] += 1
            counts["spi_success"] += int("Set SPI clock rate:" in msg)
            counts["spi_failure"] += int("SPI clk set failed" in msg)
        if entry.get("_SYSTEMD_UNIT") == "nuxel-http-bridge.service":
            counts["bridge"] += 1
            counts["edge_get_200"] += bool(
                re.search(
                    r'GET /api/v1/edge-lighting/events(?:\?\S*)? HTTP/1.[01]" 200 ', msg
                )
            )
            counts["rpc_post_200"] += int('POST /api/v1/rpc HTTP/1.1" 200 ' in msg)
    print(json.dumps(counts))
