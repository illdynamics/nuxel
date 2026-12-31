# BOOTAGEDDON R4 physical finisher

## R9 stable configuration

The owner froze the working kernel and restored graphics. Earlier deployment and flash steps below are historical. Install the EFS gate and ZeroTier helper through the image builder. Keep main's native graphics binaries. Do not deploy R7 archives or flash BOOT. For rollback use the matching pre-change backup and check every restored file against its manifest before restarting the session.

See [R9 acceptance](BOOTAGEDDON-PHYSICAL-ACCEPTANCE.md#r9-stable-configuration) for evidence and owner deferrals.


See [physical acceptance](BOOTAGEDDON-PHYSICAL-ACCEPTANCE.md) for the last
actual readbacks. The archived [R2 procedure](https://github.com/illdynamics/nuxel/blob/955a1f12a42a3f10299858cfd27496e41547d253/docs/performance/BOOTAGEDDON-PHYSICAL-FINISHER.md)
is historical. Its monolithic image and fallback kernel do not meet the
current camera requirements.

> **R4 offline handover (2026-12-31):** see
> [BOOTAGEDDON-R5-HANDOVER](BOOTAGEDDON-R5-HANDOVER.md) for the ordered R5
> sequence, the EFS standalone userspace payload
> (`evidence/bootageddon/payloads/r4-efs/`), graphical handover analysis and
> the legitimate camera requalification procedure. R4 made no handset change.

## Before the first power cycle

1. Confirm the owner is present. Use the pinned SSH host key for nuxel-s10.
   Recheck SM-G975F, BEYOND2LTE, Exynos9820 rev26, kernel build, boot ID,
   battery (40–80%), thermals, root mount, free space and ext4 errors.
   Check the actual route. ZeroTier connectivity provides no USB evidence.
2. Require a live USB data connection to this handset and verify independent
   recovery access under the established TWRP or Heimdall procedure. Check
   the device identity, cable, recovery hash and partition mapping. Never
   reboot to discover whether recovery works. For physical actions, state
   the action and poll automatically for 120 seconds. Stop if unverified.
3. Read the sysfs PARTNAME and block size for every relevant partition.
   Stream the complete current BOOT to a private host file. Check its
   length, independent source and destination SHA-256, header, ramdisk and
   separate DTB/DTBO with the live merged FDT. Recheck the local recovery
   manifest. The R3 snapshot is valid only while these inputs still match.
   Keep the original BOOT and userspace rollback archives independent of
   candidate staging. Never write other partitions.
4. Preserve camera runtime, approval, firmware, overlay, modules and unit
   links. Check for concurrent owner work. The observed installed runtime
   differs from main. Do not overwrite it with a checkout. Revalidate any
   drift and keep the original fingerprint and CP dependencies available
   for rollback.

## One observation per actual boot

Retain the three R3 warm profiles. Finish five valid cold baseline boots
before changing the live installation. Recheck the 40–80% band before
shutdown and at capture. Record battery temperature, thermal zones and
Wi-Fi state at both ends. Let the handset cool to comparable conditions.
Keep battery, thermal range, USB/power, Wi-Fi and persisted interface states
comparable. Verify recovery and record pre-state before every run. Start an
independent video or external clock before power-on. Cold boots require a
verified shutdown and 60 seconds continuously off. Give the owner 120 seconds
to power on and poll for a new ID. Warm boots start from running Home with
a normal reboot. Record the reboot request separately. Give boot and service
readiness independent timeouts. Neither SSH availability nor a service start
proves readiness.

### Charger-mode exclusion

Do not reuse the R3 USB-connected poweroff loop. The phone can power
itself back on in charger mode even with a registered touchscreen.

1. With the verified recovery cable attached, check both pinned paths.
   USB uses the same pinned host key as the ZeroTier alias.

   ```sh
   ssh -o StrictHostKeyChecking=yes -o BatchMode=yes -p 2022 \
     -o HostName=10.100.10.1 -o HostKeyAlias=10.11.12.99 nuxel-s10 \
     cat /proc/sys/kernel/random/boot_id
   ssh -o StrictHostKeyChecking=yes -o BatchMode=yes nuxel-s10 \
     cat /proc/sys/kernel/random/boot_id
   ```

2. Start continuous independent observation. Ask the owner to unplug
   while the phone remains on. Poll up to 120 s for host USB absence,
   the same boot ID over ZeroTier, UDC not attached and battery discharging.
   Abort if any check fails. Keep USB out. Request normal systemctl poweroff
   over pinned ZeroTier only after confirming owner presence and all gates.
3. Establish shutdown independently. A lost SSH session, dark panel or
   USB detach alone cannot establish power loss. Record the start of
   verified continuous off time. Wait at least 60 s plus measurement
   uncertainty. If shutdown or continuity is uncertain, exclude the run.
4. Prompt for normal power-button startup within 120 s. Start elapsed
   timing at the actual press. Observe first penguin, transitions, lock
   and visible response to a harmless touch while locked. Stop recording
   before credential entry. Keep USB out through the response. Poll for
   return using a separate boot timeout. Allow another 120 s for requested
   cable reconnection after normal startup. Check new ID, boot guard,
   touchscreen and recovery availability. Preserve invalid attempts.
5. Check Home after normal owner unlock. Record independent T14 and T15
   separately. Avoid any repair or manual service start in a qualifying run.

Capture as early as SSH permits. Use a new private directory on the host.

```sh
python3 tools/bootageddon/capture-boot.py "$private_run" \
  --group baseline --kind cold --previous-id "$old_id"
```

The collector checks the model and samples the same boot ID at both ends.
Each device monotonic reading falls within the host send/receive interval.
Keep those bounds. Wall clocks, uptime across suspend and external video
timestamps are distinct. Inspect journal retention and lost or rate-limited
events. Early kernel logs can receive late journal ingestion timestamps.
Use original kernel timestamps where available. A missing event stays null.

| Events | Required evidence |
| --- | --- |
| T0–T2 | External power action, bootloader handoff if observable, kernel clock origin |
| T3–T5 | First initramfs marker, actual root mount, start of systemd. The reported kernel phase may include initramfs |
| T6–T9 | Panel init, first visible penguin, Phoc init, Wayland socket accepting clients |
| T10–T13 | Lock controller startup, identified lock frame submit, confirmed presentation and first visible response to a harmless touch while locked |
| T14–T15 | Interactive Home after authorized unlock, independently observed readiness of required services |

Do not impose a sequence on overlapping events. Measure black and white
intervals directly from the recording with frame-rate uncertainty. Preserve
times and evidence references without recording credentials. Never include
the owner's unlock delay in T0→T13. In this build the PWA host contains the
lockscreen. It may show a window before WebKit commits. The native DECON
backend retires early painters before opening fb0. The proposed backend
records first non-black-command buffer submission and confirmed completion
in /run/nuxel-zc-present.json. These values reset per backend instance.
They cannot identify lock content, panel brightness, or touch response.
Correlate them to the surface and external frames. Do not change painter
exclusion, secure wake authorization or fence checks to remove a transition.

For reviewed cold evidence use a JSON object with boot_id and events keyed
by T0 through T15. Omit unknown events and already recorded fields. Each
event needs numeric seconds and uncertainty_s plus source and clock strings.
Add a top-level `off_interval` with `continuous` true and the same four
event fields. Its seconds value is the start of verified shutdown on the
same independent timeline as T0 and T13, e.g. video:run-01. Include both
endpoint uncertainties when checking the minimum interval. The review
tool checks the new ID, boot guard, registration, battery and interval.
Review the independent evidence, pre-state, thermals and autonomous
startup separately. Capture logs provide T3 and T4 when markers survive.
Keep animation commits distinct from visible T7. Use the
unmodified profile and a separate output.

```sh
python3 tools/bootageddon/nuxel-boot-profile.py --profile "$private_run/profile.json" \
  --observations "$private_run/events.json" --out "$private_run/reviewed.json"
python3 tools/bootageddon/nuxel-boot-profile.py --compare \
  baseline-cold-*/reviewed.json candidate-cold-*/reviewed.json --compare-out cold.md
```

Compare warm profiles separately. Keep every attempt, including slow boots,
invalid observations and repairs with reasons. Only autonomous runs qualify.
Retain raw logs privately. Publish reviewed evidence and checksums under
evidence/bootageddon/physical/&lt;run&gt;.

## Candidate gates

* Recheck current main and the actual production stack, including both SSP
  reset changes in required 0035, camera 0036 and NFC 0037. Use the live
  modular config, verify all imported symbol CRCs and the exact release.
  Reuse verified artifacts only for identical inputs.
* Requalify the new build against the installed camera runtime's strict
  version and manifest checks before deployment. Keep the approved live
  modules and all five firmware hashes. Never forge the old kernel build
  string or relax approval checks. Verify rollback of that pairing.
* Recheck the R4 [ten-file plan](../../evidence/bootageddon/physical/r4-preflight/stage.json)
  against the installed files and final branch. The private proposed-r4.tgz
  supersedes the separate units and session payloads. Keep rollback-r4.tgz
  and the original efs-units.tar together. The changed stage36000 apply
  script must reach the wrapper's active path. Preserve the newer live
  camera runtime. The native DECON instrumentation needs an independently
  verified matching binary before it can provide candidate fence evidence.
* Install scoped userspace changes with scripts/nuxel-live-install.py and
  preserve owner overrides and installed version fields. Follow the
  [EFS migration](../../tools/fingerprint/runtime/README.md). Check the
  real dependency graph after reload. Avoid restarting essential services.
* Only with independent recovery available, flash verified BOOT alone,
  compare complete readback, verify a new normal boot and capture the
  preliminary profile. On failure preserve last_kmsg and identity, restore
  the exact previous BOOT and affected userspace, verify readback and normal
  startup, then diagnose. No repeated blind attempts.
* Respect stored NFC intent. When enabled require one successful reset/init
  pair per independent device-up. Inspect failure, timeout, IRQ and retry
  counts, manual toggles, unavailable-controller boot, discovery, optional
  tag and suspend/resume. Do not infer success from zero log lines or assign
  meanings to proprietary 6f 3f notifications.
* Verify locked boot, secure unlock, Home, registration, calls, Wi-Fi,
  mobile data, ZeroTier, camera preview/capture, five sensors, portal,
  orientation, privacy, WebRTC, DMA-BUF, speaker, earpiece, optional USB-C
  audio, GNSS, fingerprint, idle, suspend, thermals and failed/restarting
  services. Record unavailable checks separately.

Iterate from measured delays. Only then repeat the 5+3 matrix on the stable
candidate. Eligibility requires candidate worst ≤ baseline median for the
same endpoint, cold worst ≤20 s, median goal ≤17 s, healthy services and
secure, responsive handover with no unnecessary black or white frames.
Report 15 s and 12 s median goals separately. Material changes invalidate
affected runs. Keep PR #147 open until acceptance, branch protection and
the prohibition on triggering a production release can all be satisfied.

## Resume R7 after the rejected graphics attempt

1. Obtain exclusive handset ownership and check idle calls, live USB and
   recovery again. Check the [restored manifest](../../evidence/bootageddon/physical/r7/restored.sha256)
   against the live root. Recreate the transaction backup from these bytes.
   The earlier original.tar predates the separate ZeroTier helper update.
2. Keep the original BOOT and the new userspace backup off-device. Use
   the corrected Phoc from the candidate manifest. The earlier proposed.tar
   contains the rejected Phoc. Only the shield/proposed.tar payload matches
   the revised build. Check all source and destination digests.
3. Requalify the camera approval for the exact kernel and installed modules
   before BOOT deployment. Verify TWRP access, partition mapping and readback.
   Stage the matching player and userspace together. On failed presentation,
   restore the verified original BOOT and backed-up files, confirm secure
   display and Radio1 again. Never write EFS.
4. Run tools/bootageddon/r7/observe.py on each settled boot. Verify the
   transferred descriptor, secure lock retire, visible handover and actual
   input separately. Collect three consecutive warm observations and one
   externally timed cold boot per the R7 scope. Exclude service restarts.
