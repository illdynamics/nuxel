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
   `kernel/s10plus/patches/0037-nuxel-s3nrn82-nci-duplicate-init-storm.patch`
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

---

## 9. R2 candidate — exact deployment and rollback (BOOTAGEDDON R2)

Offline-built, gate-verified candidate (not flashed; **HANDSET_FLASHED=NO**):

| field | value |
| --- | --- |
| candidate | `nuxel-beyond2lte-boot-bootageddon-r2.img` (not committed; build output) |
| candidate sha256 | `aea86bb758315caba6014fc66b1acb90af44327894da2834b21f86ebb4ecbe72` |
| candidate size | 57 671 680 B (fits BOOT exactly, slack 0) |
| base (last proven boot) | `~/x/nuxel/.recovery/perf18d/boot-kernel6-c14943d7.img` sha256 `c14943d7b450d9a502b1846fc0f53c13170c940ccf6489426d8fbf4e8ee392b3` |
| kernel sha256 | `55b55b63fb0bbb557a3cf36684db551126053ce8055cee01f8cb63babfe546ef` (R2 prod Image, §13 of the ledger) |
| DTB / ramdisk / cmdline | identical to base (only the kernel payload changed) |
| `verify-boot-image.py` | PASS (rc 0, `--partition-bytes 57671680`) |

### 9.1 Reproduce the candidate (offline)

```bash
# R2 kernel: pristine Linux4/android_kernel_samsung_exynos9820 @ f7194c1d15ed,
# entire kernel/s10plus/patches stack applied (0037 = corrected s3nrn82 patch after main 0034–0036),
# exynos9820-beyond2lte_defconfig + nuxel-drm-kbase.fragment, GCC 15 arm64
# -> Image sha256 55b55b63…; see ledger §13 for the exact commands.

bash boot/s10plus/build-candidate.sh \
  --base ~/x/nuxel/.recovery/perf18d/boot-kernel6-c14943d7.img \
  --kernel <prod-out>/arch/arm64/boot/Image \
  --no-dev-nodes --force \
  --out /tmp/bootageddon-r2/nuxel-beyond2lte-boot-bootageddon-r2.img
python3 tools/s10plus/verify-boot-image.py \
  --partition-bytes 57671680 /tmp/bootageddon-r2/nuxel-beyond2lte-boot-bootageddon-r2.img
# expect sha256 aea86bb7… and PASS
```

### 9.2 Deploy (owner only, TWRP adb + dd; flush verify)

1. Rollback capture first: `dd if=/dev/block/by-name/boot of=/local/tmp/boot-pre-r2.img`
   and record its sha256; confirm `/dev/block/by-name/recovery` and the
   `dtbo` partition (`sda13`) sha256 are unchanged.
2. Verify the pushed candidate sha256 on the device equals `aea86bb7…`.
3. `adb push` the candidate to `/tmp/boot-r2.img`; in TWRP:
   `dd if=/tmp/boot-r2.img of=/dev/block/by-name/boot bs=4096`
   then `dd if=/dev/block/by-name/boot of=/tmp/readback.img bs=4096` and
   compare sha256 == `aea86bb7…`.
4. Never write `dtbo`, `dtb`, `recovery`, `efs`, `modem`, `persist`, `misc`.
5. Reboot; if it lands in TWRP or fails to reach Home, roll back (§9.3).

### 9.3 Rollback (known-good requirements)

* Pre-change BOOT image: the `dd` backup from step 1 **or** the base image
  `boot-kernel6-c14943d7.img` (sha256 `c14943d7…`) already on the host.
* Restore: `dd if=boot-pre-r2.img of=/dev/block/by-name/boot bs=4096`;
  verify readback sha256; reboot into Nuxel.  Do not touch dtbo/recovery.
* Userspace rollback: `git revert` the systemd/NFC commits (new NFC state
  keys are additive; the daemon keeps `/var/lib/nuxel/nfc` schema).

### 9.4 What to measure (per §2–§8; ≥5 comparable cold boots)

Same matrix as §5–§6, plus specifically for R2:
* NFC: exactly **one** CORE_RESET/CORE_INIT pair per dev-up (the measured
  R1 build showed two: 62.801/62.803 s and 62.958/62.960 s);
  `nfc.core_reset_rsp == 1 && nfc.core_init_rsp == 1`;
  `nfc.setup_suppressed` / `setup_failed` counters; no boot-time
  `autostart=0` bring-up line; manual toggle off→on→off→on works;
  passive tag discovery reaches `NO_TAG` or a real tag — record honestly.
* Physical suspend/resume transitions of the controller (set_wake path
  unchanged by 0034 — confirm it still resumes READY).
* Modem/incoming-call readiness, NetworkManager, ZeroTier, audio, Home,
  lockscreen, security, camera — unchanged from baseline.
* Cold boot target: primary ~17 s (historical, not measured in R2),
  stretch 12–15 s; report median + worst, never fabricate.

### 9.5 Potential combined-kernel flash plan (separate decision)

If the owner wants all pending daily-driver kernel work in one BOOT flash:

1. Rebase `cs/daily-driver-boot-optimize` on current `main` (`6929974e` at
   R2): take main's `0034-nuxel-bbd-nonsensor-rx-demux` and (fixed)
   `0035-nuxel-ssp-reset-peer-ownership`, and **renumber our patch to
   `0037-nuxel-s3nrn82-nci-duplicate-init-storm.patch`** (numbering collision,
   ledger §16.1).  Take main's `daemon.py` (equivalent NFC hardening already
   merged, `daac0198`).
2. Rebuild the full ARM64 kernel from the combined stack (disposable-tree
   combined compile was run in R2 — ledger §16.2), re-run
   `verify-kernel-{config,nfc,usbnet,userns}.py`.
3. Repack the candidate from the same proven base with the combined Image,
   `verify-boot-image.py` PASS, record hashes.
4. Flash BOOT **once** (never `dtbo`); keep the same rollback image.
   This plan is not executed offline; no release/flash is authorised here.
