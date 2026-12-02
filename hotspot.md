3. **Wrong/no credentials** — it was serving `Nuxel-Test` / `testpass1234`.

**What I changed** (`services/nuxel-network/nuxel-hotspot.py` + `.service`)
- `start()` now clears the WLAN rfkill soft block (only Wireless LAN — Bluetooth/NFC left exactly as-is) before launching hostapd.
- Credentials default to **`NuxNet`** / **`Bamischijf666!`**, and I persisted them to `/etc/nuxel/hotspot/hotspot.env` (0600, git-ignored).
- Unit fixed to `start`/`stop` with `RemainAfterExit`, ordered after NetworkManager/wifi, and **enabled** for boot.

**Deployed** via the repo's own installer (`nuxel-live-install.py`, hash-validated, backed up, rollback at `rollback-20261201T183719Z`) with `--no-restart`, then started only `nuxel-hotspot`. Live hashes match my local build.

**Live state**
| Check | Result |
|---|---|
| SSID / security | `NuxNet`, WPA2-PSK/CCMP, ch 6, AP on wlan1 |
| hostapd | Started AP, `wl_ap_channel_ind` confirmed; clients are accepted |
| DHCP | dnsmasq bound to wlan1, 10.42.0.10–200 |
| NAT | `MASQUERADE 10.42.0.0/24 → nuxclat` (iptables fallback, as designed) |
| USB tether | `usb0` 10.100.10.1/24 up, `nuxel-usb-tether`/`nuxel-usb-ssh` active |
| Mobile | `rmnet` default via `nuxclat` intact, cellular-lock active |
| Boot | `nuxel-hotspot.service` enabled |

Two caveats worth knowing:
- **`NuxNet` is probably the only visible network right now.** The 5 client profiles (Studio E Guest, Ziggo, etc.) are saved but not connected, so the AP has nothing upstream to forward to until one of those reconnects.
- **Turning Wi-Fi off in the UI will kill the hotspot.** That's the same NetworkManager switch. The helper re-arms rfkill on start, so just toggle Wi-Fi back on / start the hotspot again.

I haven't committed the change — it's unstaged on `cs/telephony-audio` alongside some pre-existing dialer edits. Want me to commit just the two hotspot files?
tokens used
2,420,754
[codeseeq] stopping owned bridge process (pid=1885)

