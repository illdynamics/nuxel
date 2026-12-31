# Receiver candidate deployment and recovery

The 2026-12-31 package is private on the target under
`/var/tmp/ear-r6.CY6UUeuy/v2`. It is bound to the boot and hashes in the
[physical report](physical-qualification.md). The older blanket archive
installation in ear-r4-offline.md is historical. Do not apply it to this phone.

1. Obtain exclusive release from the boot, persistence and other hardware
   owners. Hold the agreed handset lock throughout. Recheck boot ID, disk,
   battery, CP, network, IMS, idle GetCalls and absence of call markers.
   Confirm no recordings, other tests or audio clients need the device.
2. In the private staging directory, verify SHA256SUMS, then run
   `(cd candidate && sha256sum -c ../candidate.sha256)`.
   In recovery, verify backup.sha256. From /, verify recovery/original.sha256
   using its absolute path. Confirm all four paths in recovery/absent are
   still absent. Recompare effective units, active and enabled states, drop-ins,
   routes, volumes, labels and mixer against the saved state. Regenerate and
   rehearse the backup on any drift. Keep it private.
3. The original.tar archive covers 54 paths including unit fragments and
   drop-ins with ACLs, xattrs and SELinux labels. Extraction into recovery/rehearsal,
   tar comparison, file hashes, owners, groups, modes and labels passed.
   Files named units, output, mixer, paths and absent support reversal.
   This rehearsal did not restore running services or replay the mixer.
4. Only after a fresh idle check, quiesce affected clients and service writers.
   Stage each reviewed delta beside its destination with the correct owner,
   mode and label. Verify before renaming. Track each rename and newly created
   directory. Keep services stopped across the set. Preserve unrelated overrides.
   Reload systemd and the changed system-bus policy, restart only affected
   owners, and reopen the dialer from the new executable. Leave the matching
   audio session and camera services running. Check installed hashes, effective
   unit settings, D-Bus ownership, idle multimedia and registration before use.
   For GNOME acceptance, independently restore the approved Calls installation,
   verify its oFono plugin, permission and sender identity, and start the matched
   oFono bridge. Record any package, enablement and launcher changes separately.
5. The three zz-ear-test.conf files enable the scoped guard. The radiod-only
   zz-ear-radiod.conf suppresses traces and the speaker override for this test.
   Confirm the actual process environments and Radio1Bridge ear_guard value
   before any attempt. Never test a refusal on the production network. Verify
   the current operator's 1200 voicemail destination and tariff. If unsupported
   or uncertain, stop. Obtain fresh explicit owner approval for one named GUI
   attempt. Only then run the reviewed permit.py interactively on the device as
   root for that app, followed immediately by the host observer in section 8 of
   pwn-ear-final-implementation-plan.md. The permit expires after 90 seconds
   and is bound to the daemon PID and app. Remove unused ear-allow from the
   private runtime directory on cancellation. Never refresh or retry unattended.
6. Keep hangup accessible. Abort on wrong route, loudness, call ambiguity or
   loss of monitoring. Confirm idle, closed call PCM, normal mixer and restored
   media after every attempt. A separate consenting listener must confirm
   simultaneous intelligible speech. Do not dial a different destination.
7. On regression stop testing, end only the matching test leg, confirm idle
   and stop affected services. Restore the changed original files from the
   verified extraction with metadata preserved and atomic same-directory
   renames. Remove only created paths recorded in absent and empty directories
   created by this installation. Restore any changed enablement, reload the
   changed policy and units, and restart previously active owners in dependency
   order. Compare hashes and metadata, idle route, volume, CP, IMS and failed
   units. Reapply the known-good multimedia policy. Never blindly replay a
   mixer snapshot or restore it across card or control changes.
8. Keep the guard during authorized repeat and post-boot checks. On leaving
   qualification restore the prior system or retire the temporary overrides
   under an idle coordinated window. A retained receiver deployment must also
   retire the saved 98-speaker-default.conf override and confirm the permanent
   earpiece default without a test drop-in. Recheck parity and privacy settings.
   No reboot before acoustic and recovery gates pass.
