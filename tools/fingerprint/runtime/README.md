# Read-only EFS startup on beyond2lte

Use the single existing modem prerequisite `nuxel-efs-readonly.service` with
`/usr/libexec/nuxel/nuxel-efs-readonly` (0755). The service and helper here
match the files collected from the camera-qualified R9D handset. It validates
the mounted source, read-only flags and disabled journal replay before either
consumer starts. Keep the CP unit's dependency and the fingerprint launcher's
independent source check. Do not unmask udev on this kernel.

## Migration after the recovery and baseline gates

Verify the installed helper and unit against these files. Back up the
fingerprint drop-in, legacy mount unit and its enablement link with metadata.
Use the normal live installer with `--files-only` for the replacement
`/etc/systemd/system/nuxel-fp-ree-runtime.service.d/20-efs-ordering.conf`.
Disable the legacy `mnt-vendor-efs.mount` **without stopping it** and archive
the obsolete unit outside the unit search path. Reload systemd. Verify
`local-fs.target` no longer wants that unit. An existing mounted filesystem
can still appear as a dynamic mount unit. Never unmount or remount EFS here.
If any prerequisite differs, stop deployment and restore the saved files and
link before rebooting.

On an autonomous candidate boot, verify the read-only oneshot succeeded,
the fingerprint and CP services actually started, and the mounted source and
options match. Check fingerprint and modem function independently. Rollback
restores the original drop-in, mount unit and enablement link from the same
snapshot. A service restart cannot qualify this migration.
