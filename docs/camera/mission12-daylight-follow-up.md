# Mission 12 daylight optical qualification

Status: `DEFERRED_BY_OWNER` on 2026-12-21. The owner is keeping the current
room poorly lit. No permanent colour coefficients or `calibrated:true` claims
may be derived from its photographs.

When the owner later chooses an ordinary daylight scene, complete only these
optical checks on the already deployed five-eye stack:

1. For each physical sensor, photograph a neutral reference, a coloured object,
   straight edges, and a scene with visible highlight and shadow detail. Keep
   the physical RAW, JPEG, capture log, profile hash and independent decode.
2. Compare RAW channel distributions and exposure/gain readback with the
   processed image. Establish black/white levels and bounded RGB gains from
   measured references. Verify AE and AWB convergence across lighting changes.
3. Inspect native moving preview and saved stills on the handset for natural
   colour, usable brightness/detail, aspect ratio, rotation, and front mirror
   behaviour. Check all five roles separately.
4. Update only supported sensor profiles; mark `calibrated:true` only after
   that sensor passes. Rebuild and install affected artifacts, then rerun the
   relevant performance and regression checks for any changed processing.
5. Add the results to the Mission 12 report and capability matrix before
   claiming unconditional `MISSION_12_PASS`.

The dark-room capture collection proves capture and encoding functionality
only; it does not satisfy this optical gate.

Engineering qualification is still open independently of daylight: the
final-artifact GStreamer endurance/reconnect regression and failed strict
start/stop cycles must be fixed before claiming
`MISSION_12_ENGINEERING_PASS`. Daylight follow-up should reuse completed
capture provenance and processing tests without repeating the full mission.
