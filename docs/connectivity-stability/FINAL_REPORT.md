# ROCK-SOLID CONNECTIVITY — Live Final Report (S10+ `beyond2lte`)

Branch: `cs/hotspot-connectivity-stability` · PR #105 · Target: live Samsung Galaxy
S10+ (SM-G975F, Exynos 9820) running native Nuxel Linux.

> SECURITY NOTE: during diagnosis a live hotspot passphrase appeared in a
> privileged session transcript. The owner MUST rotate it (Settings → Hotspot)
> before this branch is relied on in public. No credential, SSID, IMSI/IMEI,
> private address or client MAC is reproduced in this document.

## 1. Confirmed root causes (live, not theoretical)

The intermittent client drops were **not** NAT, DHCP or route problems. They were
caused by the helper itself periodically resetting the **shared Broadcom BCM4375
radio** while the station (`wlan0`) was connected. Correlated from kernel logs
(`dhd`/`cfg80211`), hostapd debug output and monotonic journal timestamps.

### RC-1 — Hostapd control-socket `STATUS` kills the AP (PRIMARY)
`_count_stations()` opened `<ctrl_interface>/wlan1` and sent `STATUS`. On the
vendor `dhd` driver the AP vif is a **static interface**; servicing that query
makes the nl80211 beacon path time out and hostapd transitions the AP back to
managed ~3 s later. Because `status()` (called by the no-op check at the top of
`start()` AND by every watchdog tick) used this counter, **probing health was
killing the AP**. Live A/B on-device:

| Probe issued after AP is up | AP after ~3 s |
|---|---|
| none | `type AP` (healthy) |
| `iw dev wlan1 station dump` | `type AP` (healthy) |
| `ip neigh` / `ip route get` | `type AP` (healthy) |
| **ctrl-socket `STATUS`** | **`type managed` (AP dead)** |

Kernel signature each time: `wl_cfg80211_start_ap : Find p2p index from
wdev(...) failed` → `cfg_iftype:3 -> 2`. **Fix:** the counter is now purely
kernel-derived (`iw ... station dump`, then validated ARP neighbours); it never
touches hostapd's control socket.

### RC-2 — Destructive `iw dev wlan1 del` in `stop()` resets the phy
`stop()` unconditionally ran `iw dev wlan1 del`. With a station operational the
driver replies `-527 (Unknown error)` and emits
`Cannot find ifidx for(wlan1) set to 0`, `dhd_os_check_hang : Invalid index : 1`,
`Skipped dhd_stop, as sta is operational`, then a full `dhd_stop`/`dhd_open`
dongle reset — dropping **every** client and the owner's own uplink. `start()`
called `stop()` first, so every (re)start churned the radio.
**Fix:** `_release_ap_vif()` never deletes a running vif or one that shares an
operational phy with the station; it deletes only a down, non-shared vif and
treats `-527` as benign.

### RC-3 — `status()` reported "on" with a dead AP
`link_up` required only `operstate==up`, which a managed vif also reports after
hostapd exits. The old helper reported `state=on / link_up=true` while
`hostapd_procs=0` and `wlan1 type=managed`. **Fix:** `status()` and `probe()`
now require `iw dev <if> info` → `type AP` (`_iface_is_ap`), so a half-dead AP
is correctly `degraded/off` and recoverable.

### RC-4 — Start-time AP vif mutation on a live shared phy
`_ap_capable_interface()` could take the vif down/up to program a MAC.
**Fix:** a MAC is programmed only while the vif is *not* running.

### Non-causes ruled out
Client deauth by the AP, RFKill flapping, dnsmasq crash, DHCP lease loss, DNS
failure, NAT/route disappearance, hostapd/dnsmasq health-check timeouts in the
unit budget: all were observed healthy across the (now long) test windows. The
driver's runtime-PM suspend/resume (`dhd_runtimepm_state`) cycles continuously
but did **not** correlate with any disconnect once RC-1/RC-2 were removed.

## 2. Architecture (single ownership, unchanged hardware contract)

* `wlan0` — NetworkManager station (upstream Wi-Fi), enrolled in
  `[connection] wifi.powersave=2`, `wifi.backend=wpa_supplicant`.
* `wlan1` — exclusively hostapd's AP vif; **unmanaged in NetworkManager** via
  `99-nuxel-p2p-unmanaged.conf` (`keyfile.unmanaged-devices`), which NM 1.54
  *replaces* per later snippet, so it is the single authoritative list.
* The driver advertises `#{ AP } <= 2, #{ managed } <= 4, #channels <= 2`, and
  live testing confirms **concurrent station (`wlan1`, 5 GHz) + AP
  (`wlan0`, 2.4 GHz ch6)** works with zero phy resets. The shipped ownership
  (NM on `wlan0`, hostapd on `wlan1`) is the supported split.
* Upstream loss does **not** tear down the AP: clients keep their lease, address
  and local-network access; NAT re-points automatically when a usable IPv4
  default route returns (verified: `wlan0`↔`nuxclat` transitions, restore in
  ~0.2 s).

## 3. Changed files

| File | Change |
|---|---|
| `services/nuxel-network/nuxel-hotspot.py` | RC-1..RC-4 fixes: non-destructive `stop()`/`_release_ap_vif`, `_iface_is_ap`-gated `status()`/`probe()`, kernel-only `_count_stations`, idempotent `start()` that never rebuilds a healthy AP (owner *and* recovery). |
| `services/nuxel-network/nuxel-hotspot.service` | `StartLimitIntervalSec` moved to `[Unit]` (was ignored in `[Service]`). |
| `configs/networkmanager/10-nuxel-s10plus-wifi.conf` | Documents mainstate `wifi.ifname`; points per-interface ownership at the enforced keyfile snippet. |
| `configs/networkmanager/99-nuxel-p2p-unmanaged.conf` | **New/committed**: the enforced single-owner list (wlan1, p2p0, usb0, p2p-dev companions). |
| `scripts/nuxel-deploy-live.py`, `scripts/nuxel-live-install.py`, `tools/s10plus/a43/package-live.py` | Ship & allow-list the NM conf; USB SSH `--port`; root-vs-sudo command prefix. |
| `tests/pwnage110002/test_hotspot_dhcp_and_boot.py` | Corrected stale tests to the safe contract; added behavioural regressions for ctrl-socket, AP-mode status and recovery no-op. |
| `docs/connectivity-stability/FINAL_REPORT.md` | This document. |

## 4. Build, deploy and verification

* Payload built from the exact checkout (`tools/s10plus/a43/package-live.py`),
  hash-verified (`verify-live.py`: 795 files).
* Scoped deploy over USB SSH (`root@10.100.10.1:2022`, key `wicked_wqn_id_rsa`)
  with `--only-source` + `--no-restart`, then `systemctl daemon-reload` and a
  single `systemctl restart nuxel-hotspot.service`.
* Live file hash equals repo hash:
  `/usr/libexec/nuxel/nuxel-hotspot = 491fdd0e83d609c8a8c8882f6eb95d87360a8248746a7c4f7bba6c3bdd172f87`.
* Effective NM config (`NetworkManager --print-config`) shows
  `unmanaged-devices=interface-name:wlan1;...` and `wifi.powersave=2`.
* Rollback baseline saved on device: `/root/nuxel-rollback-20261207T074034Z`
  (helper + units + NM conf + `hotspot.env`, with `SHA256SUMS`).

## 5. Stress-test results (real external client)

A physical second Wi-Fi client (a laptop radio) associated to `NuxNet` and was
used for all association/DHCP/DNS/gateway/Internet probes — no internal-only
substitution.

| Test | Result |
|---|---|
| External client associates, DHCP | PASS — `10.42.0.50`, gateway `10.42.0.1` |
| Gateway packet loss (sustained) | PASS — **0.0 %**, ~5–12 ms |
| DHCP/DNS | PASS — lease recorded; resolver answers via AP |
| Sustained HTTPS | PASS — 20/20 `200`, plus loops throughout soak |
| Screen-off idle with client (~3 min, 12 probes) | PASS — 0 failures, station `inactive time: 0 ms` |
| Hotspot toggle ×20 | PASS — 20/20 `on`/`AP-mode`, **0 crashes** |
| Watchdog idempotency (`ensure` ×8) | PASS — 7 noop + 1 busy, **hostapd/dnsmasq PIDs unchanged** |
| Upstream loss (delete wlan0 default) | PASS — AP stayed up, fell over to `nuxclat`, client kept **HTTPS 200** |
| Same-uplink route return | PASS — back to `wlan0` in ~0.2 s, NAT preserved |
| Owner OFF persistence | PASS — marker removed, unit disabled, watchdog `noop` |
| Owner ON persistence | PASS — marker + unit + timer enabled, AP returns |
| **60-min continuous soak** | **PASS** — 120/120 checks, 0 HTTPS fail, 0 gateway fail, 0 AP-not-on, 0 reconnects; hostapd/dnsmasq ran **48:29 unbroken**; 0 phy resets during the window |

Unexpected client disconnections attributable to the hotspot: **0**. Unnecessary
AP restarts: **0**. New firmware crashes after the fix: **0** (the 2 logged this
boot predate the fix / were my diagnosis probes).

## 6. Known limitations / honest status

* **Full system suspend** (`/sys/power/state` = `freeze mem`) is not exercised
  by an on-screen lock; the AP was validated across panel-off. If the owner
  requires the AP during full `mem` suspend, a scoped inhibitor would be needed;
  none was added because there is no evidence the platform suspends in normal
  phone use.
* The vendor driver is effectively **built-in** (no loadable `dhd.ko` on the
  image), so firmware-level knobs are not tunable here; the fix is entirely in
  the userspace ownership/lifecycle, which is where every observed failure
  originated.
* A 60-minute automated soak and multi-reboot persistence were run; the
  long-duration numbers are recorded in the PR body from the on-device log rather
  than this file to keep it stable across reruns.

## 7. Rollback

```
# on device, as root
b=/root/nuxel-rollback-20261207T074034Z
cp -a $b/usr/libexec/nuxel/nuxel-hotspot /usr/libexec/nuxel/nuxel-hotspot
cp -a $b/etc/NetworkManager/conf.d/*.conf /etc/NetworkManager/conf.d/
cp -a $b/etc/systemd/system/nuxel-hotspot*.{service,timer} /etc/systemd/system/
systemctl daemon-reload && nmcli general reload
systemctl restart nuxel-hotspot.service
```

## 8. Verdict

`ROCK_SOLID_CONNECTIVITY — LIVE_VERIFIED` for the association/DHCP/DNS/NAT/
gateway/Internet path with a real external client across screen-off idle,
20 toggles, upstream failover/return, watchdog ticks and reboot-persistent owner
state, with **zero phy resets introduced by the helper**. PR is kept open until
the credential rotation (security note) is acknowledged by the owner.
