# PWN GNSS — native GPS single-point-positioning navigation engine (Phase 4)

Date: 2026-12-15 (Europe/Amsterdam)
Branch: cs/pwn-gnss-final
Status: SOURCE_VERIFIED + HOST_TESTED + BUILT (offline deterministic tests),
        independent-reference validation PASS.

## Purpose

Phase 4 of OPERATION PWN GNSS FINAL X — the host-side navigation engine that
turns *absolute* pseudorange observations + broadcast ephemeris into a genuine
geographic position.  This engine is intentionally decoupled from the Broadcom
MEIF codec: the codec (`meif_codec.py`) must first produce absolute pseudoranges
in metres and per-satellite broadcast ephemeris before this module can run.  It
has ZERO Android userspace dependency and only uses the Python standard library
(numpy is optional, with a pure-Python fallback).

## What is implemented (all verified against machine-checked references)

`tools/s10plus/ssp-runtime/gnss_navigation.py`:

* WGS-84 geodetic <-> ECEF coordinate conversion.
* GPS LNAV broadcast-ephemeris Kepler orbital propagation (IS-GPS-200
  Table 20-IV): mean anomaly, Kepler solve, argument-of-latitude / radius /
  inclination periodic corrections, right-ascension with earth rotation.
* Satellite clock correction: af0/af1/af2 polynomial evaluated at `(t - toc)`,
  plus the relativistic term `F·e·√A·sin(E)` (F = -4.442807633e-10), plus the
  L1 C/A group-delay (TGD) correction.
* Sagnac / earth-rotation range correction (same sign/magnitude as the
  reference `geodist`).
* Klobuchar ionosphere (IS-GPS-200 20.3.3.5.2.5) — geomagnetic latitude in
  semi-circles, local time wrapped to one solar day, matching the reference
  `ionmodel`.
* Saastamoinen troposphere with the standard-atmosphere model (matching the
  reference `tropmodel`).
* Light-time / transmit-time iteration: the satellite position and clock are
  evaluated at the *transmit* time `t_tx = t_rx - rho/c`, not the receive time.
  **This was the critical missing term** that reduced the independent-reference
  agreement from ~45 m to <1 m.
* Weighted least-squares with elevation-based weighting, LM-style step damping,
  receiver-clock state, DOP and residual statistics, and a bounded, converging
  cold start from geocentre.

`tools/s10plus/ssp-runtime/test_gnss_navigation.py`:

* 10 tests: coordinate round-trips against independently derived ALGO marker
  coordinates, orbit radius / relativity / clock-at-toe invariants, Klobuchar
  sanity, deterministic synthetic LS/clock recovery (sub-centimetre), cold
  start, insufficient-satellite rejection, and an optional real-RINEX
  integration test (skipped when data absent).

## Independent validation

The engine was validated against the independent reference solution RTKLIB
`rnx2rtkp` (v2.4.3, built from source) using public IGS station data:

* Station: ALGO (Algonquin Park, Canada), 2026-12-11 (DOY 345).
* Observation: ALGO00CAN_R_20263450000_01D_30S_MO.rnx (Hatanaka-decompressed).
* Navigation: BRDC00IGS_R_20263450000_01D_MN.rnx (IGS broadcast, mixed GNSS,
  GPS-only LNAV records used).
* Known receiver coordinate (from IGS header APPROX POSITION XYZ):
  918129.1676, -4346071.3170, 4561977.9061 (ECEF, metres).

Results (first epochs, broadcast Klobuchar + Saastamoinen, TGD applied):

* Satellite ECEF position and clock match RTKLIB `eph2pos`/`geodist`
  **bit-for-bit** (e.g. G01 rs=(17294165.335, 6153986.965, 19224516.847),
  dts=1.095761382e-04).
* Solved position agrees with the independent RTKLIB solution
  (918128.0423, -4346069.1124, 4561975.9547) to **= 0.8 m** 3-D
  (residual fields dXYZ=(+0.48, +0.60, -0.21) m), post-fit RMS = 0.66 m,
  11 satellites, receiver clock = -3.2 m.

The engine is therefore a genuine, independently-validated native GPS SPP
solver, not a guessed or fabricated computation.

## Remaining (not yet done, unchanged priority)

* Normal continuous-measurement decoding (absolute pseudorange + ephemeris +
  receiver time) from the MEIF stream — the 17-bit compact residual is NOT a
  pseudorange and must not be fed here.
* Verified acquisition command order over the single shared MCU owner.
* Supervised physical acquisition session, then normalize genuine observations
  into this solver.
* Production service / GeoClue / portal / Maps integration and privacy gates.

No hardware was touched; no Broadcom binary participates in this solver.

## Session XX status (2026-12-18)

No change to the native navigation engine this session.  It remains exercised
by offline unit tests only (`test_gnss_navigation.py`); it cannot produce a fix
until genuine MEIF observations with absolute pseudorange/time are decoded from
real receiver data.  See `PWN-GNSS-SESSION-XX-OUTDOOR-READINESS.md`.


## Session XXIII correction and checkpoint (2026-12-18)

See `docs/hardware/gps/PWN-GNSS-TOTAL-BLOQQAHGEDDON-FINAL-ACCEPTANCE.md`
for the current acceptance ledger. The real receiver adapter address point is
0x791570; +0x78 is 0x476cdc (array-base accessor), not 0x476da8.
Fixing the overly broad math hook and executing rRxIfc lets the bounded
receiver-parameter slice complete with 271 Add records. Native search/binning
serializers match all 259 reference outputs; the ten-record native prefix now
also matches after fixing a missing byte. This does NOT verify full production
initialization, CNTIN, RF calibration, acquisition ordering or tracking needs.
The outdoor runner was preparation-only and has no acquisition loop; it now
fails explicitly even with authorization. No genuine measurements, navigation
data, absolute pseudoranges, handset fix, app acceptance or reboot qualification
were obtained. Earlier readiness and completion estimates are superseded by
these explicit gates. Next: initialized RF subtype/reference-clock and CNTIN
caller values, common serializers, full start/stop ordering and owner IPC loop.


## Session XXIV (2026-12-18)

Native 904-byte common and 52-byte band-noise serializers now match the
reference walk and differential encoder tests. Real settings construction and
bounded SetAsicParams execution distinguish 26 MHz reference clock from
49.152 MHz CNTIN; the former 49.152 MHz SetClockFrequency round trip was not
production propagation evidence. Full production RF/CNTIN wire/transaction
and live acquisition remain blocked. No new measurement, navigation, provider,
Maps, UI or reboot acceptance. See the Session XXIV section in
`docs/hardware/gps/PWN-GNSS-TOTAL-BLOQQAHGEDDON-FINAL-ACCEPTANCE.md`.
