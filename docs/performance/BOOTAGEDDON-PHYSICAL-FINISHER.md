# OPERATION BOOTAGEDDON — physical finisher (handset qualification)

Standalone prompt for the later **physical mission**. Execute only with the
owner present and handset access authorised. This file is the plan; nothing
here was run offline.

Repository: `illdynamics/nuxel` — branch `cs/daily-driver-boot-optimize`
Target: Samsung Galaxy S10+ SM-G975F, beyond2lte, Exynos 9820, board rev 26
Host tools: `tools/bootageddon/nuxel-boot-profile.py` (JSON + Markdown)

---

## 0. Rules

* Never fabricate a timing. Every number comes from a device read.
* Record raw JSON (`nuxel-boot-profile.py --out`) for every boot.
* Do not overwrite the owner's data, EFS, modem or other partitions.
* Minimise kernel flashes: one BOOT flash carries 0034 together with any
  other pending daily-driver kernel changes.
* ≥ 5 comparable boots per configuration (baseline and candidate), cold and
  warm, same battery band (40–80 %), same thermal state, same Wi-Fi state.
* Target: recover the historical ≈ 17 s baseline first. 12–15 s is a stretch
  target, not a promise.
* If a boot lands in TWRP, stop: capture `/proc/last_kmsg`, the BOOT hash and
  the previous verified image, restore known-good BOOT, then investigate.

---

## 1. Rollback preparation (before any change)

1. On TWRP (adb) or the running shell: `dd if=/dev/block/by-name/boot
   of=/local/tmp/boot-pre-bootageddon.img bs=4096` and record its SHA-256.
2. Record `/dev/block/by-name/recovery` SHA-256 (golden TWRP) and the DTB /
   DTBO partition hashes (`sda12`, `sda13`) unchanged.
3. Pull `nuxel-boot-profile.py` outputs and store with the boot image hashes.
4. Keep the last known-good kernel boot image path/hash in the mission log.

---

## 2. Baseline measurement (current main image, before flash)

For each boot `i = 1..5` (and 3 warm reboots — see §5):

```
ssh nuxel@<ip> 'sudo -n python3 /tmp/nuxel-boot-profile.py \
   --group baseline --out /var/lib/nuxel/bootprofiles/baseline-$i.json \
   --report /var/lib/nuxel/bootprofiles/baseline-$i.md'
```

Then pull `baseline-*.json` and confirm:

* `identity.kernel` is the pre-change kernel,
* `timings.kernel_s`, `userspace_s`, `systemd_total_s`, `home_ready_s`,
  `daily_ready_s` present,
* `nfc.core_reset_rsp` / `core_init_rsp` (expected: 2/2 per dev-up on the
  current build — the duplicate pair),
* `nfc.proprietary_ntf_63f`, `nfc.nci_runtime_ready`, failed units.

Deploy the profiler script (userspace-only copy to `/tmp` or
`/usr/local/bin/nuxel-boot-profile`) is a plain file copy — no service
change, no reboot needed.

---

## 3. Safe deployment of the candidate

1. Rebase/verify `cs/daily-driver-boot-optimize` on current `main`; make sure
   `kernel/s10plus/patches/0034-nuxel-s3nrn82-nci-duplicate-init-storm.patch`
   is present and required (sidecar `.required`).
2. Build the candidate kernel ARM64 (Linux 4.14.253 pinned tree, same config
   fragment as the running image) — record Image + Image.gz SHA-256.
3. Pack the boot image (`boot/s10plus/pack-boot-v1.sh`, known-good
   header/ramdisk/DTB) and record its SHA-256 and size.
4. Userspace: install the updated `nuxel_nfc` daemon + `nuxel-nfcd.service`
   + the three unit fixes (`nuxel-bootmode-oneshot`, `nuxel-bridge`,
   `nuxel-notifications`) via the normal rootfs builder / `scripts/nuxel-live-install.py`.
5. Flash BOOT once (TWRP adb dd, verify readback matches; recovery untouched).
6. Reboot; confirm normal Nuxel boot (not TWRP).

---

## 4. NFC functionality verification (candidate)

1. `nuxel-nfcd` state: `nuxel-nfc status` → `READY` after enable.
2. `dmesg | grep -c 'NUXEL nci rx: 40 00 03 00'` (CORE_RESET_RSP) and
   `40 01 14` (CORE_INIT_RSP): expect **one pair per dev-up**, not two.
3. `nfc.core_reset_rsp == 1 && nfc.core_init_rsp == 1` in the profile JSON.
4. `nfc.proprietary_ntf_63f` counted, not interpreted.
5. Disable → enable: still one pair; `nfc.enable_failures == 0`.
6. Controller absence: stop `nuxel-nfcd`, `enable` → bounded error; no storm.
7. Passive tag read / NDEF (if a benign tag is available) — record
   `NO_TAG` vs real tag honestly.
8. Suspend/resume: `systemctl suspend` (if supported) → resume → NFC still
   `READY`; record the state transition.

---

## 5. Repeated boots and comparability

Per configuration (baseline, candidate):

* **Cold boots** ×5: power off, wait 60 s, boot, wait for Home.
* **Warm boots** ×3: `systemctl reboot` from the running/Home state.

For each: run `nuxel-boot-profile.py --group <config> --quick` after the boot
reaches `daily_ready`, pull JSON. Compare with:

```
python3 tools/bootageddon/nuxel-boot-profile.py \
    --compare baseline-*.json candidate-*.json --compare-out compare.md
```

Report median + worst for `kernel_s`, `userspace_s`, `home_ready_s`,
`daily_ready_s`, `core_reset_rsp`, failed units. A candidate is accepted only
if `candidate worst <= baseline median` for the target endpoint, plus no failed
units and NFC ready.

---

## 6. Daily-driver readiness checks

| Surface | Check |
| --- | --- |
| Home readiness | `readiness.home.ready` true; `home_ready_s` recorded |
| Lockscreen | `readiness.lockscreen.ready` true; unlock works |
| Incoming call | place a call; `nuxel-callaudio-bridge` + incoming-call-watch active; ringer/call audio |
| Outgoing call | dial out; `mmcli` registered, call connects |
| Wi-Fi | `NetworkManager` connected or `wlan*` up; `readiness.network.up` |
| Mobile data | data connected; `nuxel-ofono-bridge`/`nuxel-radio-bridge` state |
| Camera | open Camera; preview + capture; compare with baseline (no regression) |
| Audio | speaker/headphones/earpiece; `nuxel-audio-route` applied |
| Suspend/resume | screen-off idle, wake, NFC/Wi-Fi/camera still work |
| Battery / thermal | `/sys/class/power_supply/battery/*`, thermal zones; no soak drain |
| Failed services | `systemctl --failed` empty (except known transient) |
| IRQ noise | `nfc.irq_read_errors == 0`, IRQ rows for nfc/hsi2c bounded |

---

## 7. Report contract

For each config, record: boot image SHA-256, kernel uname, boot id, all
`nuxel-boot-profile` JSON paths, median/worst table, NFC counters, failed
units, and PASS/FAIL/BLOCKED per row above. Keep the raw JSON in the repo
under `evidence/bootageddon/physical/<run>/`.

If anything fails: restore the pre-change BOOT image, verify boot, record the
failure honestly, and stop.

---

## 8. Exit criteria

* `NFC_STORM` is gone on the device: one CORE_RESET/CORE_INIT pair per
  dev-up, no retry loop, no boot-time NFC ordering.
* Baseline → candidate timing table with ≥5 comparable boots, median + worst.
* All daily-driver surfaces healthy; no failed units.
* Rollback verified (pre-change image restorable).
* PR description updated with the measured result (not the offline expectation).
