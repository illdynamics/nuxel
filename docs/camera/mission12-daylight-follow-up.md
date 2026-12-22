# Mission 12 daylight optical qualification

Status on 2026-12-22: **PENDING_PHYSICAL_LIGHT**.  The 2026-12-21
`DEFERRED_BY_OWNER` deferral is withdrawn: daylight qualification is now
mandatory for Mission 12 optical acceptance.  It is still blocked on the
physical scene, not on engineering.

## Measured scene state (2026-12-22, boot `acc5a30a…`, kernel #18)

A fresh rear-main RAW10 probe at maximum exposure (25232) and maximum
analogue gain (512) reached a black-subtracted green mean of only ~53–62/1023
(target for a usable normal-light frame is 115, i.e. 12 % of full scale).
Histogram (sampled): p50 95, p95 246, p99 438, with no pixel at full scale.
This is the same unlit indoor scene as 2026-12-21; it cannot support a
defensible colour/brightness/orientation acceptance or `calibrated:true`.

## What remains to be done when light is available

1. For each physical sensor, photograph a neutral reference, a coloured
   object, straight edges, and a scene with visible highlight and shadow
   detail.  Keep the physical RAW, JPEG, capture log, profile hash and
   independent decode.
2. Compare RAW channel distributions and exposure/gain readback with the
   processed image.  Establish black/white levels and bounded RGB gains from
   measured references.  Verify AE and AWB convergence across lighting changes.
3. Inspect native moving preview and saved stills on the handset for natural
   colour, usable brightness/detail, aspect ratio, rotation, and front mirror
   behaviour.  Check all five roles separately.
4. Mark a profile `calibrated:true` only after that sensor passes, with the
   measured parameters recorded; rebuild/install affected artifacts and rerun
   the relevant performance/regression checks for any changed processing.
5. Append the results to the Mission 12 report and capability matrix before
   claiming unconditional `MISSION_12_PASS`.

## What is already qualified independently of daylight

Capture/encoding: 25/25 independently logged RAW/JPEG pairs (five per role)
in the private manifest `/root/cam-m12-final/optical/after/final-jpegs/`
(five distinct RAW and JPEG hashes per role, correct BA10/GRBG mode,
1080x1920 JPEG decode, `TopLeft` orientation, zero validation errors).  Those
are capture/encoding evidence only; all profiles remain `calibrated:false`.

Engineering qualification on the final artifacts (see capability matrix and
reconnect escalation): reconnect, buffer-ownership safety, 60 s matrix,
50/50 start-stop cycles, 20 directed switching transitions, and the 600 s
endurance matrix are all re-run and recorded.  No dark-room colour
coefficients were adopted; no fake calibration was written.
