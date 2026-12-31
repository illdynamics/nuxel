# BATTERYAGEDDON R2 • 31 December 2026

Applied only the tracked access filter to the installed HTTP bridge, preserving unrelated live changes. The enabled nuxel-http-bridge service restarted successfully. Installed api.py SHA-256 is afc86dea332462eef43e41559e29b9e520e695fde82275ebb2bdfe73c4871a4a. The full file differs from main. The private backup retains the original b0f95af9 prefix. Restore the backup to /usr/lib/nuxel/nuxel-bridge/api.py and restart nuxel-http-bridge for rollback.

Three authenticated GETs returned 200 before and after deployment. Journal entries fell from three to zero. A real 401 produced one entry in each window. Wi-Fi connected, radio, Wayland, audio and camera provider active, zero failed units. Four collector tests and one access test passed. Reboot persistence awaits M18B.

The S10+ kernel builders enumerate patches/*.patch including 0037-nuxel-spi-clock-debug.patch. Activation requires a compatible qualified rebuild and flash, deferred by owner. No kernel changes on device. R1 estimates around 32,000 fewer messages/hour with both fixes. External power connected, discharge and endurance unmeasured. R1 observations below are historical.

# BATTERYAGEDDON R1 • 31 December 2026

**Hold for discharge testing and integrated telephony qualification.** Four unchanged 60 s diagnostics on live BEYOND2LTE rev 26, kernel 4.14.253-g73727632c863-dirty. No device writes, restarts, forced screen changes, suspend, flashing or reboot by this mission. BOOTAGEDDON-R7 held the lock during A and part of B. C and D showed no owner. No clearance for interrupting call qualification. The handset stayed externally powered throughout. A and D are comparable brightness observations only. SSH, other mission activity and uncontrolled user activity confound them.

## Observations

| Window | Brightness samples at 24300 / 0 | CPU busy | IRQ/s | Context switches/s | CPU state1 | Policy0 at 1950 MHz | wlan_wake events/s | sda sectors written |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| A | 13 / 0 | 15.21% | 4637 | 5280 | 59.34% | 22.25% | 7.79 | 30368 |
| B | 7 / 6 | 14.81% | 4470 | 5070 | 60.57% | 19.89% | 52.17 | 36840 |
| C | 2 / 11 | 16.11% | 4713 | 5388 | 59.87% | 21.71% | 6.60 | 32440 |
| D | 13 / 0 | 15.26% | 4598 | 5240 | 59.97% | 21.58% | 9.49 | 23520 |

CPU busy excludes idle and iowait. State1 sums per-CPU microseconds across eight cores. It does not measure system suspend. IRQ/s uses the aggregate proc stat interrupt counter. In A, IPI0 contributed 1391/s and MCT ticks on CPUs 0–3 totaled about 1902/s. Scheduler wakeups/s unavailable. Neither context switches nor wake-source events measure that quantity. All suspend success/failure counters stayed zero. USB notify and dwc3-otg stayed active at endpoints with power attached. DECON was active at the end of A, C and D.

All 52 samples reported Full, AC 1, USB and wireless 0, 100% SOC, 4307–4309 mV and 28.0–28.2 °C. Signed battery current ranged from −13 to +12 mA. The charger can power the system independently of battery net flow. No system draw or saving follows from these readings. Actual brightness read 403 or 2. Wi-Fi signal ranged from −55 to −51 dBm. WLAN and NFC rfkill state 1, Bluetooth 0 as found. Separate Radio1 snapshot showed zero calls, SIM ready, IMS registered and signal tuple −46, −96, 97, true. RSRP/RSSI order looks suspect and a later check returned invalid. Do not rely on these as stable radio controls.

Samsung kernel source under drivers/battery_v2 requests mA in sec_battery.c and µA in sec_battery_sysfs.c. max77705_fuelgauge.c decodes signed current. B paired −5 mA with −5000 µA and +7 mA with +7187 µA. Voltage is exported in µV. Confirm negative direction again on sustained unplugged discharge. The 4000000 charge_full field uses configured capacity. The 3958000 charge_counter is derived from capacity and raw SOC. Neither establishes learned usable capacity. No endurance estimate, measured rundown, discharge baseline, after run or percentage reduction yet.

## Five largest sustained CPU consumers in A and D

Percent of one core from surviving PID and start-time pairs. Short-lived processes can be missed. These are leads ranked by activity. Component power and unnecessary work remain unquantified.

| Rank | Consumer | A | D |
|---|---|---:|---:|
| 1 | WebKitWebProcess | 5.70% | 5.94% |
| 2 | MCU supervisor | 5.15% | 5.17% |
| 3 | HTTP bridge | 4.75% | 4.89% |
| 4 | sugov CPU0 | 4.00% | 3.91% |
| 5 | systemd-journald | 3.94% | 3.62% |

The MCU supervisor checks bridge health every 0.5 s by default. Its recovery function needs separate latency testing. No change. GPU utilization sampled zero, clock 0 or 156000 raw. GPU time-in-state increased at 156000 even during A, so snapshots missed activity. Refresh and redraw attribution remains open. Platform runtime status reported camera-isppre-hold, ABOX, RDMA and effect active at each end. No verified leak after closure. Preserve camera persistence and duplex audio. No swap traffic. Major faults were 1, 137, 7 and 1. Storage attribution, AI, timers, NFC IRQ mapping, GNSS, fingerprint, sensors, codec/amps and modem power need isolation. No basis to change governors, rails or radios.

## Changes and rollback

Two adjacent journal windows in logs.jsonl show 488 and 480 successful SPI clock messages among 2399 and 2129 kernel records, with zero clock failures. The success branch used dev_err. Patch 0037 changes only that message to dev_dbg through kernel/s10plus/build-kernel.sh. Verify the patch application log on the integrated kernel. Actual clock setting and error path stay intact.

The bridge logged 60 and 38 HTTP 200 Home edge journal polls among 199 and 153 bridge records. Skip only these access lines at normal verbosity. Debug mode keeps them. HTTP errors, RPC, token redaction, event delivery and polling cadence remain unchanged. No claim that all journald CPU or writes came from these messages.

Use the integrated main plus this change for the normal S10+ package. The live api.py matched branch base SHA256 b0f95af982c324d250408bd2949904e4f70488adc6b1ed81836768b8bfbe0b9b. Main has additional incoming-call controls. Never overwrite those with a branch-only copy. The deploy script maps the file to /usr/lib/nuxel/nuxel-bridge/api.py. Before an authorized change, save hashes and an archive preserving ownership, xattrs and SELinux labels. Stage a verified integrated copy atomically with the telephony owner and activate only during an agreed idle window. Roll back by restoring the verified prior file and labels during that window, restarting only the HTTP bridge and checking calls and Home. Revert the source change in packaging. For a kernel rollback remove patch 0037, reverse it in any reused source tree and rebuild, or use the known-good image in coordinated recovery. No live rollback needed today.

## Replay and next measurements

From the repository root run

```sh
python3 tools/s10plus/battery/analyze.py docs/battery-r1/[abcd].jsonl
python3 -m unittest discover -s tools/s10plus/battery
python3 services/nuxel-bridge/test-battery-access.py
ssh -q nuxel-s10 python3 < tools/s10plus/battery/log_counts.py
```

Raw snapshots contain endpoint counters and 5 s samples. processes.txt records selected PID mappings plus a separate rolling journal tally. radio.txt contains filtered status only. The collector now adds endpoint signal and call counts. Old diagnostic captures remain excluded from discharge analysis.

After explicit release acquire /run/lock/nuxel-handset.lock with atomic mkdir, write BATTERYAGEDDON-R1 to owner and release only your own lock at handover. Confirm idle calls, no pending operation or qualification, AC/USB/wireless disconnected, stable Wi-Fi and cellular reception, unchanged radios and same Home content. Match SOC, temperature, brightness, system image and workload. Allow settling. Capture at least three 10-minute runs per state per build, recording external screen confirmation and discarding interruptions. Example for one stable lit run

```sh
ssh -q nuxel-s10 'python3 - on 600 5' < tools/s10plus/battery/capture.py > before-on-1.jsonl
python3 tools/s10plus/battery/analyze.py before-on-1.jsonl
```

Repeat with off and distinct filenames, then after each isolated change. Validate the mA/µA pair, individual sample signs, temperature and endpoint radio data. Average paired −mA × µV / 1000000 in mW. Compare run means and spread, compute 100 × (before − after) / before only for matched windows. Use percentage points for CPU and idle. SSH adds overhead. Measure natural suspend separately without polling, with independently verified charge integration and suspend timestamps. Use learned usable mAh divided by matched standby mA only for a labeled extrapolation.

## Regression gates

Host audit tests and bridge access, security-g0, system-indicators, camera-bridge and launcher-activation passed. Access test also passed with the diff applied to an isolated main 7e274d2b snapshot. Patch forward/reverse check and byte comparison passed on a private copy of spi-s3c64xx.c. No kernel compilation or live activation verified. test-call-connector.py fails at line 61 on missing ModemManagerConnector.answer_call, reproduced on untouched 6cd1d7dd. Resolve with telephony owner.

Before M18B verify inbound and outbound calling, screen-off alert, duplex earpiece and microphone, SMS/data, Wi-Fi/Bluetooth, USB-C and headphone audio, all five cameras and persistence, GPU zero-copy, notifications, lock/wake/suspend, charging, thermal protection and boot timing. Repeat after authorized reboot. Physical acceptance pending.
