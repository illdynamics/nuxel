# Pre-reboot gate — NOT SATISFIED

| Check | Result | Evidence |
|---|---|---|
| Fresh ZeroTier SSH | PASS | Repeated independent SSH invocations execute |
| Authorized ZeroTier membership | PASS | status OK, PRIVATE, exact virtual interface |
| All ZeroTier traffic allowed | FAIL | Restrictive final input chain narrows traffic |
| nftables filter expressions | PASS | Actual nft -c probes |
| nftables NAT | FAIL | ip/ip6/inet probes ENOENT; kernel flags absent |
| LTE internet | PASS | curl bound rmnet0 IPv6 returns HTTP 200 |
| Wi-Fi internet | PASS | curl bound wlan0 returns HTTP 200 |
| Amp 0.2.7 package/integrity | PASS | rpm query and verification |
| No failed critical services | FAIL | Hotspot and NM wait-online failed |
| Host unit tests | PASS | 54 passed, 0.80 seconds |
| Physical UI/audio/client tests | NOT_RUN | No fresh owner evidence |
| Repaired production deployment | NOT_RUN | No repairs deployed |
| Final reboot | NOT_RUN | Gate failed; no reboot requested |

Host command: python3 -m pytest -q services/nuxel-firewall/tests tests/hardware/jack-audio tests/hardware/usb-c-audio/test_lock_controls.py. Mocked/unit tests cannot override failed live capability checks.
