# PWN NFC FINAL — resume at 2026-12-15T21:28Z — live diagnosis

## Session continuation
Previous session ended after flash of safe NFC kernel (boot hash
9cc4bf50...) and while diagnosing. This session resumed with live SSH
(10.11.12.99) on the safe kernel.

## Live state at resume
- Running kernel: 4.14.253-gf7194c1d15ed-dirty #3 SMP PREEMPT (safe NFC kernel, boot hash 9cc4bf50...)
- /sys/class/nfc/nfc0 -> .../108e0000.hsi2c/i2c-7/7-0027 (DRIVER=s3fwrn5_i2c, OF sec-nfc@27)
- rfkill0 nfc0: state=1 (UNBLOCKED), soft=0, hard=0
- Deployed userspace was OLD (Dec 7): no netlink ACK handling, BrokenPipe on send,
  no AF_NFC in unit, no nuxel-nfc-aid helper.

## Measured NCI behaviour (safe kernel, NFC default OFF)
Direct two-socket netlink test (DEV_UP with 15 s wait), after enabling:

  NLMSG_ERROR errno -110 after 5.27 s
  dmesg: [ 1479.910950] nci: __nci_request: wait_for_completion_interruptible_timeout failed 0

i.e. DEV_UP reached nci_open_device() (s3fwrn5_nci_open: mode NCI, VEN low/FIRM low),
nci core sent CORE_RESET and got no reply (5 s NCI_RESET_TIMEOUT).
/proc/interrupts s3fwrn5_i2c: 1 total (boot only) -> no IRQ from the controller.
GPIO sampled during DEV_UP: gpio-188 (VEN) = lo (rail on), gpio-189 (FIRM) = lo, gpio-10 (irq) = lo.
VDD_NFC_1P8 regulator enabled.

## Root-cause hypothesis (evidence-backed, from vendor/mainsource)
1. Mainline s3fwrn5_nci_open() does: set_mode(NCI) then s3fwrn5_set_wake(info, true)
   (drives FW_WAKE high, sleeps 150 ms) before CORE_RESET.
2. Samsung vendor `sec_nfc`: pdata->wake = pdata->firm; ioctl SEC_NFC_WAKEUP drives the
   FIRM/wake pin HIGH using the same GPIO (vendor libnfc-nci `device_wakeup()` is called
   before EVERY `device_write`, and `device_set_mode(1=FIRMWARE)` sets the wake-needed flag).
3. The NUXEL s3fwrn5_i2c_set_wake() does `if (phy->board_pins) return;` — it never drives
   the wake line, so the S3NRN82 stays asleep and never answers CORE_RESET.

FIX: drive gpio_fw_wake (FIRM/wake) in s3fwrn5_i2c_set_wake for board_pins too (as
mainline + vendor do). FIRM strap is only sampled at power-up inside set_mode();
after boot the same line is the wake signal.

## Userspace deployed this session (safe, userspace only, backups at /var/backups/nuxel/p65000-20261215T212808Z)
- nuxel_nfc/*.py (all md5 match repo)
- nuxel-nfc wrapper, nfcd-preflight.py, nfc_provider.py
- nuxel-nfcd.service (RestrictAddressFamilies=AF_UNIX AF_NETLINK AF_NFC)
- /usr/libexec/nuxel/nuxel-nfc-aid (static aarch64, md5 41c19fb6b9cb5fda0aa330bf280fac1f)
- selftest PASS; nuxel-nfcd active.
