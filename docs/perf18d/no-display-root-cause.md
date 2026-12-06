# PERF18D — No-Display Root Cause & Correction

## Symptom
Device booted into Nuxel with native DECON + Mali-G76 active (Level 4), but the
physical AMOLED panel showed **no visible output**. Compositor screenshots were
correct (13,988 distinct colors) and DECON telemetry reported 100+ completed
transactions, yet the panel was black.

## Root cause
**Samsung brightness scale mismatch.** The panel brightness node
`/sys/class/backlight/panel/brightness` uses a **0..48600** scale, not 0..255.
The native DECON backend (`backend/nuxel-decon.c`) adopted a stale value of
`128` (written on a 0..255 scale by a prior owner) which it then wrote back to
the panel, driving it to ~2 nits (essentially black).

Live evidence captured (kernel #3, boot `666b4347...`):
| node | value |
|---|---|
| brightness | 128 |
| actual_brightness | 3 |
| max_brightness | 48600 |
| bl_power | 0 (panel powered ON) |

Brightness relationship measured: `actual ≈ brightness * 0.0165` nits.
The known-good state (`/var/lib/nuxel/display`) recorded `brightness=12800`,
`actual_brightness=183` nits — a healthy visible brightness.

## Code defect
In `wlr_nuxel_decon_backend_create()`, the init sequence read the *current*
brightness node and trusted any positive value:

```c
f=fopen(BRIGHTNESS,"re");
if (f) { int n; if (fscanf(f,"%d",&n)==1 && n>0) b->brightness=n; fclose(f); }
```

`128 > 0`, so the stale 0..255-scale value was adopted and later restored.

## Correction (commit `8f35a9c5`)
Default to `max_brightness / 2` (24300 on this panel), and only adopt the
current brightness when it is a plausible Samsung-panel value (`> 255`):

```c
FILE *f=fopen(MAX_BRIGHTNESS,"re");
if (f) { int n; if (fscanf(f,"%d",&n)==1 && n>1) b->brightness=n/2; fclose(f); }
f=fopen(BRIGHTNESS,"re");
if (f) { int n; if (fscanf(f,"%d",&n)==1 && n>255) b->brightness=n; fclose(f); }
```

Same threshold applied to the legacy `nuxel-zc-present-prod2.c` external
presenter fallback.

## Verified after fix
- brightness=12800, actual_brightness=183, bl_power=0 → clearly visible
- backend=native-decon, completed=295+, fence_timeouts=0, failed_commits=0, fatal=false
- WLR_RENDERER=gles2, WLR_BACKENDS=nuxel-decon,libinput, MESA_KBASE_NODE=/dev/mali0
- Compositor screenshot: 13,988 colors, correct Home content, no white/black
- phoc stable: 0 restarts over 8+ minutes
- Rebuilt from on-device source reproduces deployed hash 5940cc44 (reproducible)
