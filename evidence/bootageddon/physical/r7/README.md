# R7 handset observations

Both snapshots cover boot f41ec8b8-99dc-4613-b146-4450374fd499. The first
used the initial R7 userspace with the R6 BOOT. The second follows the
verified nine-file rollback and Wayland restart on that same boot.
The systemd string in both files refers to the original boot. The second
snapshot cannot qualify as a new boot. Home counters were collected
between the snapshots. No external power or touch timestamps exist.

The restored manifest records the subsequent live readback after reinstalling
only the event-driven ZeroTier helper. The candidate manifest describes
the corrected deployment payload, including the newly rebuilt Phoc.
The private manifest is relative to the host recovery directory
`~/x/nuxel-recovery/beyond2lte/bootageddon-r7`. Keep that directory private.
See the [acceptance report](../../../../docs/performance/BOOTAGEDDON-PHYSICAL-ACCEPTANCE.md).
