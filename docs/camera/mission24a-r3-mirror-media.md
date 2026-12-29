# Mission 24A R3 — Actual Mirror Transformation Evidence (§05)

Offline certification of the 40-case mirror matrix (5 camera roles × 8
preview/photo/video mirror combinations) using real decoded pixels from the
**production** pipeline builders in `shell/nuxel-camera-native/nuxel_camera_native.py`
(`build_preview_pipeline`, `build_record_pipeline`, `_mirror_flip`).

## Method

Harness: `tools/s10plus/tests/mission24a-r3-mirror-media.py`
Matrix result: `docs/camera/mission24a-r3-mirror-matrix.json`
Regression gate: `tools/s10plus/tests/test-mission24a-mirror-media.py`

- Deterministic asymmetric fixture (640×480): 4 unique corner colours
  (TL red, TR green, BL blue, BR yellow) plus a magenta finger rectangle in the
  top-left quadrant, so any horizontal mirror — or accidental double mirror — is
  detectable from pixel position alone.
- Video fixture: 8 raw I420 frames with a cyan block moving right (temporal
  progression) plus the same asymmetric corner markers.
- **Still path** exercises the production `build_preview_pipeline` transform
  chain (`videoconvert → tee → [conditional videoflip] → jpegenc`) with only the
  hardware source (`pipewiresrc`) swapped for a local `filesrc + rawvideoparse`
  block. Both tee branches are decoded independently: `frames` (preview mirror)
  and `still` (photo mirror). JPEG decoded with PIL; every marker checked to the
  expected (possibly mirrored) pixel centre.
- **Video path** exercises the production `build_record_pipeline` encoded branch
  (`[conditional videoflip] → vp8enc → webmmux`), with `pipewiresrc`/`pulsesrc`
  swapped for the deterministic fixture source/`audiotestsrc`. Result is a real
  VP8/Opus WebM; frames decoded with ffmpeg and every marker checked; ffprobe
  confirms codec `vp8` and declared==average cadence `8/1`.

Lossy tolerances: JPEG/VP8 are lossy, so markers are verified by nearest colour
class at their expected centres (not exact RGB). Geometry must match exactly.

## Result — 40/40

| Role | Cases pass |
|------|-----------|
| rear_main | 8/8 |
| rear_wide | 8/8 |
| rear_tele | 8/8 |
| front_main | 8/8 |
| front_aux | 8/8 |
| **Total** | **40/40** |

- STILL_MIRROR_CASES_PASS = 40/40 (preview branch + photo branch, per case)
- VIDEO_MIRROR_CASES_PASS = 40/40 (encoded VP8/WebM, ≥4 decoded frames each)
- Temporal progression verified in each video case (moving block position
  changes frame-to-frame)
- Declared and actual encoded cadence both `8/1` (ffprobe)
- No double transformation: each branch's marker positions match exactly the
  expected single-user-mirror state, and the photo branch remains independent
  of the preview toggle (and vice versa).

## Not claimed

Physical sensor-to-pipeline qualification (PipeWire/DMA-BUF, GPU path, MFC
hardware decode) remains M24B. This evidence covers the production GStreamer
transform + encode/decode logic with an offline synthetic source at the
hardware boundary.
