# PWN GNSS — Outdoor test handoff (after Session XXII)

Date: 2026-12-18
Branch: `cs/pwn-gnss-final` (PR #127)
Device: SM-G975F / beyond2lte / Exynos 9820 / BCM47752KUB1G, ASIC `0x004775B0`

## Status

The native acquisition *infrastructure* (lifecycle state machine, verified
minimum transaction assembly, three-mode outdoor runner, shared-owner
deployment) is **deployed and preflight-verified**.  The receiver-parameter
*payload* serializers (full common/search/tracking bytes) and CNTIN/RF-calibration
values are **not yet recovered**, so a complete acquisition command set cannot
yet be truthfully declared.  **Do NOT run outdoor acquisition until the command
payload set is completed and the owner creates the authorization marker.**

## Branch and commit

- Branch: `cs/pwn-gnss-final` (PR #127, OPEN)
- Starting commit: `b9beda23e27289cacfda419b30435d9ef8d4b019`
- Ending commit: `git log -1` on `cs/pwn-gnss-final`
- Readiness doc: `docs/hardware/gps/PWN-GNSS-SESSION-XXII-OUTDOOR-READINESS.md`

## Installed components (hash-verified equal to local checkout)

```
/usr/libexec/nuxel/nuxel-ssp-bridge             (has GNSS lease + MEIF demux)
/usr/libexec/nuxel/nuxel_mcu_owner.py           (has set_gnss_lease/gnss_lease/…)
/usr/libexec/nuxel/nuxel_meif_framing.py
/usr/lib/nuxel/nuxel-gnss/nuxel_gnss_acquisition.py
/usr/lib/nuxel/nuxel-gnss/nuxel_gnss_transaction.py
/usr/lib/nuxel/nuxel-gnss/nuxel_gnss_runner.py
```

Backups: `/var/lib/nuxel/live-deploy/rollback-pre-gnss-xxii/`

## Test runner

Path on the handset: `/usr/lib/nuxel/nuxel-gnss/nuxel_gnss_runner.py`

Three modes (exactly one of):

```bash
# 1. Read-only preflight (never transmits, never touches rail/ttyBCM)
python3 /usr/lib/nuxel/nuxel-gnss/nuxel_gnss_runner.py --preflight

# 2. Offline transaction dry-run (assembles + rehearses, never transmits)
python3 /usr/lib/nuxel/nuxel-gnss/nuxel_gnss_runner.py --dry-run

# 3. Explicitly-authorized outdoor acquisition (FAIL CLOSED without the gate)
python3 /usr/lib/nuxel/nuxel-gnss/nuxel_gnss_runner.py --outdoor \
    --duration 60 --capture-dir /run/nuxel/gnss-capture
```

Default (no mode) exits 2 with the help text; it never transmits.

## Exact preflight command (read-only)

```bash
ssh -i ~/.ssh/wicked_wqn_id_rsa -o IdentitiesOnly=yes root@10.11.12.99 \
  'python3 /usr/lib/nuxel/nuxel-gnss/nuxel_gnss_runner.py --preflight'
```

## Exact dry-run command (offline, never transmits)

```bash
ssh -i ~/.ssh/wicked_wqn_id_rsa -o IdentitiesOnly=yes root@10.11.12.99 \
  'python3 /usr/lib/nuxel/nuxel-gnss/nuxel_gnss_runner.py --dry-run'
```

## Acquisition authorization procedure (owner act — NOT performed this session)

The gate is `/run/nuxel/ssp-06_01/gnss-owner-authorized`.  It is **absent**.
Creating it is the owner's explicit authorization for a *bounded* outdoor
acquisition window.  The runner never creates it; the owner (or an explicitly
authorized agent) must:

```bash
mkdir -p /run/nuxel/ssp-06_01 && touch /run/nuxel/ssp-06_01/gnss-owner-authorized
```

and remove it afterwards (`rm /run/nuxel/ssp-06_01/gnss-owner-authorized`).

## Expected receiver responses (recovered, not fabricated)

- MEIF ACK  = message id 0x0000 (`MEIF_ACK_MSG`)
- MEIF NACK = message id 0x0001 (`MEIF_NACK_MSG`)
- MEIF ERROR = message id 0x0002 (`MEIF_ERROR_MSG`)
- Normal measurement = 0x000b; data = 0x000c (NOT ACKs).

The lifecycle module (`nuxel_gnss_acquisition.py`) matches ACK/NACK/ERROR and
rejects a measurement as a stale/unexpected response.  A real receiver ACK has
**not** been observed (no acquisition run), so do not emit "RECEIVER
ACKNOWLEDGED" until a genuine 0x0000 is captured.

## Capture paths

`--outdoor --capture-dir DIR` writes `DIR/manifest.json` (started_at, boot_id,
duration, mode, authorized).  Raw MEIF frames are counted by the bridge's
`process_meif_rx` (`meif_rx_%04x` stats keys) and are the raw source for the
downstream measurement decoder.  Preserve the capture dir before reboot
(`/run` is tmpfs).

## Known remaining live-only dependencies

- The full common/search/tracking parameter payloads (behind the
  `GetAllCnstlTrkParams` boundary) are not yet reduced.
- CNTIN and RF-calibration values are not yet recovered.
- Absolute pseudorange reconstruction, ephemeris/navigation-message decode and
  a native first fix require genuine outdoor observations.

## Do not run the outdoor acquisition in the next session until

1. The remaining command payload serializers are recovered and byte-exact
   verified against the vendor gpsd (see `PWN-GNSS-TRANSACTION-SERIALIZER.md`).
2. The owner creates the authorization marker for a bounded window.

## Subsequence acceptance workflow (after a genuine first fix — NOT this session)

GPS Quick Settings toggle, independent GNSS/network location settings, GeoClue,
GNOME Maps, Nuxel Maps, Weather, and reboot persistence tests remain post-fix
acceptance and are not performed here.
