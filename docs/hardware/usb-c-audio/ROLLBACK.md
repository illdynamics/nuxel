# Rollback and deployment boundary

No partition was written. No kernel module installed. No reboot attempted.

Read-only backup of the verified BOOT partition (/dev/sda14, PARTNAME=boot):
- Device: /var/lib/nuxel/rollback/HW-USBC-AUDIO-01/boot-original.img
- Host: work/usbc-artifacts/boot-original.img
- SHA256: da02faee926fd2fa721de841244e192290c94589502937fe554c570ae313d920
- Size: 57671680 bytes. Existing verify-boot-image.py structural result PASS.
- Header, ramdisk and appended DTB validation in evidence/boot-original-validation.json.

This is a verified backup, not a tested recovery rehearsal. A kernel install must
also establish the exact source provenance, validate the candidate against the
original ramdisk/header/DTB, verify recovery access and obtain separate owner
approval. Do not boot into TWRP as an accidental test outcome. No flash command
has been added to the generic userspace deploy tool.

Userspace rollback uses tools/hardware/usb-c-audio/rollback.py on the device with
the exact backup directory. It verifies deployed and backup hashes before atomic
restore, preserves ownership/mode, removes only files introduced by that deployment,
and restarts only bridge, watcher, USB helper and soundd. It refuses to overwrite
later modifications. Roll back in reverse deployment order:

1. /var/lib/nuxel/rollback/usbc-20261202T123935Z
2. /var/lib/nuxel/rollback/usbc-20261202T123503Z
3. /var/lib/nuxel/rollback/usbc-20261202T121503Z

The output-policy module was first deployed separately. Its pre-mission copy is
/var/lib/nuxel/rollback/HW-USBC-AUDIO-01/nuxel_audio_outputs.py; restoring all three
batches does not undo that first change. Compare its baseline hash before restoring.
No user music, Notes, modem files or user data are removed by these tools.

Current routing has a deliberate temporary manual internal-output override at20%.
The prior preference is output-policy-before-temporary-fallback.json in the
HW-USBC-AUDIO-01 backup directory. Once USB transfers are validated, restore
automatic mode through nuxel-audio-ctl automatic; do not silently keep this override
and claim plug-and-play success. USB microphone capture is still unverified.
