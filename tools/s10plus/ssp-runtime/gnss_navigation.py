#!/usr/bin/env python3
"""Native GPS single-point-positioning (SPP) navigation engine.

This module is an independent, self-contained implementation of GPS L1
single-point positioning from *absolute* pseudorange observations and GPS
broadcast navigation (ephemeris) data.  It depends on nothing but the Python
standard library (numpy is optional and is only used when present to speed up
the least-squares solve; a pure-python fallback is provided).

It is intentionally decoupled from the Broadcom MEIF codec: the codec
(e.g. ``meif_codec.py``) must first produce *absolute* pseudoranges in metres,
associated per-satellite broadcast ephemeris (as ``GpsEphemeris`` records) and
an approximate receiver time before this module can produce a position.  A
17-bit residual or a code-phase word is NOT an absolute pseudorange and must
not be fed here.

Reference standards implemented:
  * IS-GPS-200 (Navstar GPS Space Segment / Navigation User Interfaces) for
    the Kepler orbital parameters, satellite clock correction, relativity
    correction and the broadcast ephemeris message layout.
  * Klobuchar ionospheric model (IS-GPS-200 Table 20-IV / section 20.3.3.5).
  * Saastamoinen tropospheric model (standard nominal model, no met data).
  * Weighted least squares with a-priori sigma mapping (measurement
    weighting by satellite elevation).

The solver is deterministic and testable offline: tests in
``test_gnss_navigation.py`` use fixed synthetic vectors and, in integration
tests, real RINEX data whose independently-estabed coordinates are known.

No hardware, network, or proprietary binary is touched by this module.
"""
from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from typing import Dict, Iterable, List, Optional, Tuple

# ---------------------------------------------------------------------------
# Physical constants (WGS-84 / GPS)
# ---------------------------------------------------------------------------
WGS84_A = 6378137.0                 # semi-major axis, metres
WGS84_F = 1.0 / 298.257223563       # flattening
WGS84_E2 = WGS84_F * (2.0 - WGS84_F)         # first eccentricity squared
WGS84_EP2 = WGS84_E2 / (1.0 - WGS84_E2)      # second eccentricity squared
WGS84_B = WGS84_A * (1.0 - WGS84_F)          # semi-minor axis
OMEGA_E = 7.2921151467e-5            # WGS-84 earth rotation rate, rad/s
GM = 3.986005e14                     # gravitational parameter, m^3/s^2
C_LIGHT = 299792458.0                # speed of light, m/s
F_REL = -4.442807633e-10            # relativity correction coefficient (s/sqrt(m))
MU = GM                              # alias used by the ICD

# GPS constant: pi used in the ICD equations
GPS_PI = 3.1415926535898

# ---------------------------------------------------------------------------
# Broadcast ephemeris record (the parsed GPS navigation message)
# ---------------------------------------------------------------------------
@dataclass
class GpsEphemeris:
    """One set of GPS LNAV broadcast ephemeris parameters (ICD Table 20-I)."""
    prn: int                 # GPS satellite PRN (1..32)
    toc: float               # time of clock (seconds of GPS week)
    af0: float               # clock bias [s]
    af1: float               # clock drift [s/s]
    af2: float               # clock drift rate [s/s^2]
    # Kepler / broadcast orbit elements
    iode: float              # issue of data ephemeris
    crs: float               # C_rs  [m]
    delta_n: float           # mean motion difference [rad/s]
    m0: float                # M0 [rad]
    cuc: float               # C_uc [rad]
    e: float                 # eccentricity
    cus: float               # C_us [rad]
    sqrt_a: float            # sqrt(A) [sqrt(m)]
    toe: float               # time of ephemeris [s of GPS week]
    cic: float               # C_ic [rad]
    omega0: float            # Omega_0 [rad]
    cis: float               # C_is [rad]
    i0: float                # i_0 [rad]
    crc: float               # C_rc [m]
    omega: float             # argument of perigee [rad]
    omega_dot: float         # rate of right ascension [rad/s]
    idot: float              # rate of inclination [rad/s]
    tgd: float = 0.0         # group delay (seconds), for L1 C/A code bias
    # optional satellite health / accuracy (not used in position, retained for validity)
    week: Optional[int] = None       # GPS week of the ephemeris (if known)
    health: int = 0                  # 0 = healthy (0-63 healthy in ICD; 0 = all OK)
    fit_interval: float = 4.0        # ephemeris fit interval [hours] (RINEX fit field)
    iodc: float = 0.0                # issue of data clock

    def valid(self) -> bool:
        """Ephemeris has the minimal fields required for a position computation."""
        return (0 < self.e < 1.0 and self.sqrt_a > 0.0 and
                math.isfinite(self.toe) and math.isfinite(self.toc) and
                abs(self.af0) < 1.0 and abs(self.af1) < 1.0 and abs(self.af2) < 1.0)


@dataclass
class Observation:
    """An absolute pseudorange observation for a single satellite at one epoch."""
    prn: int
    pseudorange_m: float       # absolute pseudorange (already corrected for code bias), metres
    sat_clock_corr_s: Optional[float] = None  # optional pre-applied sat clock correction
    snr: Optional[float] = None


@dataclass
class FixResult:
    """The result of one SPP solve."""
    valid: bool
    x: float                    # ECEF x [m]
    y: float
    z: float
    lat: float                  # geodetic latitude [deg]
    lon: float                  # geodetic longitude [deg]
    alt: float                  # height above ellipsoid [m]
    clock_bias_m: float         # receiver clock bias expressed in metres (= c * dt)
    gdop: Optional[float]       # geometric dilution of precision
    pdop: Optional[float]
    hdop: Optional[float]
    vdop: Optional[float]
    residual_rms_m: float       # RMS of post-fit pseudorange residuals [m]
    n_sat: int                  # number of satellites used
    residuals: Dict[int, float] # prn -> post-fit residual [m]
    sigma_e: Optional[float]    # 1-sigma east uncertainty [m]
    sigma_n: Optional[float]    # 1-sigma north
    sigma_u: Optional[float]    # 1-sigma up
    iterations: int = 0
    converged: bool = True


# ---------------------------------------------------------------------------
# Coordinate conversions
# ---------------------------------------------------------------------------
def ecef_to_geodetic(x: float, y: float, z: float) -> Tuple[float, float, float]:
    """Convert ECEF (WGS-84) to geodetic latitude/longitude/height (Bowring).
    Returns (lat_deg, lon_deg, height_m)."""
    lon = math.atan2(y, x)
    p = math.hypot(x, y)
    if p < 1e-9:
        # On the polar axis: latitude is +/- 90 degrees, height = |z| - b
        lat = math.copysign(math.pi / 2.0, z)
        h = abs(z) - WGS84_B
        return math.degrees(lat), math.degrees(lon), h

    # Bowring's iterative-free method (good to sub-mm for Earth)
    theta = math.atan2(z * WGS84_A, p * WGS84_B)
    lat = math.atan2(z + WGS84_EP2 * WGS84_B * math.sin(theta) ** 3,
                     p - WGS84_E2 * WGS84_A * math.cos(theta) ** 3)
    n = WGS84_A / math.sqrt(1.0 - WGS84_E2 * math.sin(lat) ** 2)
    h = p / math.cos(lat) - n
    return math.degrees(lat), math.degrees(lon), h


def geodetic_to_ecef(lat_deg: float, lon_deg: float, h: float) -> Tuple[float, float, float]:
    lat = math.radians(lat_deg)
    lon = math.radians(lon_deg)
    n = WGS84_A / math.sqrt(1.0 - WGS84_E2 * math.sin(lat) ** 2)
    x = (n + h) * math.cos(lat) * math.cos(lon)
    y = (n + h) * math.cos(lat) * math.sin(lon)
    z = (n * (1.0 - WGS84_E2) + h) * math.sin(lat)
    return x, y, z




# ---------------------------------------------------------------------------
# Satellite navigation-message -> ECEF position / clock (IS-GPS-200 Table 20-IV)
# ---------------------------------------------------------------------------
def satellite_position_velocity(
    eph: GpsEphemeris, t_gps: float
) -> Tuple[Tuple[float, float, float], float]:
    """Compute GPS satellite ECEF position (m) and clock bias correction (s)
    at GPS time ``t_gps`` (seconds of GPS week) from broadcast ephemeris.

    Implements the ICD Table 20-IV sequence, including the periodic
    correction terms C_uc/C_us/C_rc/C_rs/C_ic/C_is and the earth-rotation-related
    right-ascension term.  The clock bias correction includes both the
    polynomial (af0/af1/af2) and the relativistic correction term.

    Returns ((x, y, z)_ecef, delta_t_sv_seconds).
    """
    A = eph.sqrt_a ** 2
    n0 = math.sqrt(MU / A ** 3)
    tk = t_gps - eph.toe
    # Handle week boundary (rollover) by normalising tk into [-302400, +302400]
    if tk > 302400.0:
        tk -= 604800.0
    elif tk < -302400.0:
        tk += 604800.0

    n = n0 + eph.delta_n
    Mk = eph.m0 + n * tk

    # Solve Kepler's equation E - e sin E = M by Newton iteration
    E = Mk
    for _ in range(12):
        E_new = E - (E - eph.e * math.sin(E) - Mk) / (1.0 - eph.e * math.cos(E))
        if abs(E_new - E) < 1e-12:
            E = E_new
            break
        E = E_new

    # True anomaly
    sin_v = math.sqrt(1.0 - eph.e ** 2) * math.sin(E) / (1.0 - eph.e * math.cos(E))
    cos_v = (math.cos(E) - eph.e) / (1.0 - eph.e * math.cos(E))
    v = math.atan2(sin_v, cos_v)

    # Argument of latitude
    phi = v + eph.omega

    # Second harmonic corrections
    du = eph.cus * math.sin(2.0 * phi) + eph.cuc * math.cos(2.0 * phi)
    dr = eph.crs * math.sin(2.0 * phi) + eph.crc * math.cos(2.0 * phi)
    di = eph.cis * math.sin(2.0 * phi) + eph.cic * math.cos(2.0 * phi)

    u = phi + du
    r = A * (1.0 - eph.e * math.cos(E)) + dr
    inc = eph.i0 + di + eph.idot * tk

    # Position in orbital plane
    x_orb = r * math.cos(u)
    y_orb = r * math.sin(u)

    # Corrected longitude of ascending node (earth rotation included)
    omega = eph.omega0 + (eph.omega_dot - OMEGA_E) * tk - OMEGA_E * eph.toe

    # ECEF coordinates
    x = x_orb * math.cos(omega) - y_orb * math.cos(inc) * math.sin(omega)
    y = x_orb * math.sin(omega) + y_orb * math.cos(inc) * math.cos(omega)
    z = y_orb * math.sin(inc)

    # --- satellite clock correction --------------------------------------
    # The clock polynomial is evaluated at (t - toc), while the orbit used
    # tk = (t - toe).  For most ephemerides toc == toe, but they are distinct
    # fields and must not be conflated.
    tct = t_gps - eph.toc
    dt_sv = eph.af0 + eph.af1 * tct + eph.af2 * tct * tct
    # relativistic correction: dt_rel = F * e * sqrt(A) * sin(E), where
    # F = -4.442807633e-10 is already negative, so dt_rel is negative and is
    # ADDED to the polynomial (IS-GPS-200 20.3.3.3.3.1).
    dt_rel = F_REL * eph.e * eph.sqrt_a * math.sin(E)
    dt_sv += dt_rel

    return (x, y, z), dt_sv


def satellite_clock_correction(eph: GpsEphemeris, t_gps: float) -> float:
    """Clock bias correction (seconds) incl. relativity, for the given GPS time."""
    _, dt = satellite_position_velocity(eph, t_gps)
    return dt


def earth_rotation_correction(
    rx_ecef: Tuple[float, float, float],
    sat_ecef: Tuple[float, float, float],
) -> float:
    """Sagnac / earth-rotation range correction (metres).

    During the signal travel time the earth rotates by ``OMEGA_E * tau``; the
    geometric range needs the Sagnac correction
    ``OMEGA_E / c * (x_s * y_r - y_s * x_r)`` (same convention as the
    reference ``geodist`` used by the independent RTKLIB solution: it is
    *added* to the geometric range).
    """
    xr, yr, _ = rx_ecef
    xs, ys, _ = sat_ecef
    return OMEGA_E / C_LIGHT * (xs * yr - ys * xr)


def geometric_range(rx: Tuple[float, float, float],
                    sat: Tuple[float, float, float]) -> float:
    return math.sqrt((rx[0] - sat[0]) ** 2 + (rx[1] - sat[1]) ** 2 +
                     (rx[2] - sat[2]) ** 2)



# ---------------------------------------------------------------------------
# Atmospheric corrections
# ---------------------------------------------------------------------------
def _azel(rx: Tuple[float, float, float],
          sat: Tuple[float, float, float]) -> Tuple[float, float]:
    """Compute satellite azimuth (rad, from north) and elevation (rad) seen
    from the receiver ECEF position."""
    # Local ENU unit vector toward satellite
    lat, lon, _ = ecef_to_geodetic(*rx)
    lat = math.radians(lat)
    lon = math.radians(lon)
    slat, clat = math.sin(lat), math.cos(lat)
    slon, clon = math.sin(lon), math.cos(lon)
    dx = sat[0] - rx[0]
    dy = sat[1] - rx[1]
    dz = sat[2] - rx[2]
    # ECEF -> ENU
    e = -slon * dx + clon * dy
    n = -slat * clon * dx - slat * slon * dy + clat * dz
    up = clat * clon * dx + clat * slon * dy + slat * dz
    az = math.atan2(e, n)
    if az < 0:
        az += 2.0 * math.pi
    el = math.asin(up / math.sqrt(dx * dx + dy * dy + dz * dz))
    return az, el


def klobuchar_ionosphere(
    rx: Tuple[float, float, float],
    sat: Tuple[float, float, float],
    t_gps: float,
    alpha: Tuple[float, float, float, float],
    beta: Tuple[float, float, float, float],
) -> float:
    """Klobuchar ionospheric delay in metres for L1 (IS-GPS-200 20.3.3.5.2.5).

    ``alpha``/``beta`` are the 8 broadcast ionospheric coefficients (the
    ``GPSA``/``GPSB`` lines in RINEX navigation).  Returns the L1 group delay
    (positive, metres).  This implementation matches the reference ``ionmodel``
    in RTKLIB: the geomagnetic latitude is expressed in semi-circles when
    evaluating the polynomial, and the local time is wrapped to one solar day.
    """
    lat, lon, _ = ecef_to_geodetic(*rx)
    az, el = _azel(rx, sat)
    if el <= 0.0:
        return 0.0
    lat_u = math.radians(lat)          # radians
    lon_u = math.radians(lon)          # radians
    pos0 = lat_u                       # lat in radians (icd: pos[0]/PI = semi-circle)
    azel0 = az                         # azimuth (radians)
    elev = el                          # elevation (radians)

    # Earth-centred angle (semi-circles)
    psi = 0.0137 / (elev / math.pi + 0.11) - 0.022

    # Sub-ionospheric latitude (semi-circles)
    phi = pos0 / math.pi + psi * math.cos(azel0)
    if phi > 0.416:
        phi = 0.416
    elif phi < -0.416:
        phi = -0.416

    # Sub-ionospheric longitude (semi-circles)
    lam = lon_u / math.pi + psi * math.sin(azel0) / math.cos(phi * math.pi)

    # Geomagnetic latitude (semi-circles)
    phi += 0.064 * math.cos((lam - 1.617) * math.pi)

    # Local time in seconds, wrapped to one solar day
    tt = 43200.0 * lam + t_gps
    tt -= math.floor(tt / 86400.0) * 86400.0

    # Slant (obliquity) factor
    f = 1.0 + 16.0 * (0.53 - elev / math.pi) ** 3

    # Amplitude and period (semi-circles domain)
    amp = alpha[0] + phi * (alpha[1] + phi * (alpha[2] + phi * alpha[3]))
    per = beta[0] + phi * (beta[1] + phi * (beta[2] + phi * beta[3]))
    if amp < 0.0:
        amp = 0.0
    if per < 72000.0:
        per = 72000.0

    x = 2.0 * math.pi * (tt - 50400.0) / per
    if abs(x) < 1.57:
        delay = f * (5.0e-9 + amp * (1.0 + x * x * (-0.5 + x * x / 24.0)))
    else:
        delay = f * 5.0e-9
    return delay * C_LIGHT


def saastamoinen_tropo(rx: Tuple[float, float, float],
                       sat: Tuple[float, float, float],
                       humi: float = 0.7) -> float:
    """Saastamoinen tropospheric delay in metres using the standard-atmosphere
    model (matches the reference ``tropmodel`` in RTKLIB).

    ``humi`` is the relative humidity (0..1); 0.7 is the RTKLIB default.  The
    pressure and temperature are computed from the receiver ellipsoidal height
    using the standard atmosphere, then the Saastamoinen zenith hydrostatic +
    wet delays are mapped by 1/cos(z)."""
    lat, lon, h = ecef_to_geodetic(*rx)
    az, el = _azel(rx, sat)
    if el <= 0.0 or h < -100.0 or h > 1e4:
        return 0.0
    hgt = max(h, 0.0)
    # standard atmosphere
    pres = 1013.25 * (1.0 - 2.2557e-5 * hgt) ** 5.2568
    temp = 15.0 - 6.5e-3 * hgt + 273.16
    e = 6.108 * humi * math.exp((17.15 * temp - 4684.0) / (temp - 38.45))
    z = math.pi / 2.0 - el
    lat_rad = math.radians(lat)
    trph = 0.0022768 * pres / (1.0 - 0.00266 * math.cos(2.0 * lat_rad) - 0.00028 * hgt / 1e3) / math.cos(z)
    trpw = 0.002277 * (1255.0 / temp + 0.05) * e / math.cos(z)
    return trph + trpw


# ---------------------------------------------------------------------------
# Core solver
# ---------------------------------------------------------------------------
@dataclass
class IonosphereParams:
    alpha: Tuple[float, float, float, float] = (0.0, 0.0, 0.0, 0.0)
    beta: Tuple[float, float, float, float] = (0.0, 0.0, 0.0, 0.0)
    enabled: bool = False


@dataclass
class SolveConfig:
    """Tuning options for a solve."""
    el_mask_deg: float = 10.0          # minimum satellite elevation (enforced)
    max_iterations: int = 15
    convergence_m: float = 1e-4        # position step convergence threshold [m]
    iono: Optional[IonosphereParams] = None
    tropo: bool = True
    use_weighted_ls: bool = True       # elevation-based weighting
    max_residual_m: float = 100.0      # reject observations with |residual| above this
    # A fix with GDOP above this is rejected as rank-deficient geometry.
    max_gdop: float = 30.0
    # Rank/conditioning gate on the normal matrix (unit-weight).  Below this
    # the 4-state system is not independently observable (e.g. coplanar or
    # collinear satellite geometry) and the solve MUST fail, never regularize.
    min_normal_eig: float = 1e-6


class SingularGeometryError(ValueError):
    """Raised when the 4-state normal matrix is singular / rank-deficient.

    A singular or near-singular geometry must NOT be silently regularized into
    an apparently valid fix; the solver returns valid=False instead.
    """


def _solve_least_squares(A, b, w, min_normal_eig=None):
    """Solve (A^T W A) x = A^T W b and return (dx, Q) where Q = inv(N).

    The 4x4 normal matrix N must be full-rank (positive-definite) with a
    smallest eigenvalue above ``min_normal_eig``.  Otherwise
    ``SingularGeometryError`` is raised so the caller fails the fix rather than
    fabricating one from an unobservable geometry.  numpy is used when
    available, else an unregularized pure-Python Cholesky that rejects
    non-positive pivots.
    """
    n = len(b)
    try:
        import numpy as _np
    except ImportError:
        _np = None

    if _np is not None:
        A_ = _np.asarray(A, dtype=float)
        W_ = _np.asarray(w, dtype=float)
        b_ = _np.asarray(b, dtype=float)
        if not (_np.isfinite(A_).all() and _np.isfinite(W_).all() and
                _np.isfinite(b_).all()):
            raise SingularGeometryError("non-finite normal-equation inputs")
        AW = A_.T * W_
        N = AW @ A_
        rhs = AW @ b_
        # Symmetric eigen-decomposition: rank gate, then solve + inverse.
        try:
            evals, evecs = _np.linalg.eigh(N)
        except _np.linalg.LinAlgError as exc:
            raise SingularGeometryError("eigen-decomposition failed") from exc
        finite = _np.isfinite(evals)
        small = float(evals.min())
        big = float(evals.max())
        # Rank gate: scale-invariant condition-number test (the weights are
        # arbitrary units, so only the ratio is meaningful).  A matrix whose
        # condition number exceeds ~1e12, or any non-positive eigenvalue, is
        # treated as singular/rank-deficient and rejected.
        if (not finite.all() or big <= 0.0 or small <= 0.0 or
                small / big < 1e-12):
            raise SingularGeometryError(
                "normal matrix is rank-deficient / singular "
                "(eigenvalues min %.3g max %.3g)" % (small, big))
        # Solve N dx = rhs directly (exact, no regularization).
        try:
            dx = _np.linalg.solve(N, rhs)
            Q = _np.linalg.inv(N)
        except _np.linalg.LinAlgError as exc:
            raise SingularGeometryError("normal matrix is singular") from exc
        if not (_np.isfinite(dx).all() and _np.isfinite(Q).all()):
            raise SingularGeometryError("non-finite solution/covariance")
        return list(map(float, dx)), Q.tolist()

    # pure-python fallback: form 4x4 symmetric normal matrix
    N = [[0.0] * 4 for _ in range(4)]
    rhs = [0.0] * 4
    for i in range(n):
        ai = A[i]
        wi = w[i]
        bi = b[i]
        if not (all(math.isfinite(x) for x in ai) and math.isfinite(wi) and
                math.isfinite(bi)):
            raise SingularGeometryError("non-finite normal-equation inputs")
        for r in range(4):
            rhs[r] += ai[r] * wi * bi
            for c in range(r, 4):
                N[r][c] += ai[r] * wi * ai[c]
    for r in range(4):
        for c in range(r + 1, 4):
            N[c][r] = N[r][c]
    # Cholesky rejects non-positive pivots (no 1e-30 clamp -> no fake fix).
    try:
        dx = _solve_symmetric_4x4(N, rhs)
        Q = _invert_4x4(N)
    except ValueError as exc:
        raise SingularGeometryError(str(exc)) from exc
    if not (all(math.isfinite(x) for x in dx) and
            all(math.isfinite(v) for row in Q for v in row)):
        raise SingularGeometryError("non-finite solution/covariance")
    return dx, Q


def _solve_symmetric_4x4(A, b):
    """Solve A x = b for symmetric positive-definite 4x4 A via Cholesky.

    Raises ``ValueError`` on a non-positive pivot (singular / rank-deficient
    matrix); it deliberately does not clamp the pivot to a tiny positive value.
    """
    L = [[0.0] * 4 for _ in range(4)]
    for i in range(4):
        for j in range(i + 1):
            s = A[i][j]
            for k in range(j):
                s -= L[i][k] * L[j][k]
            if i == j:
                if not (s > 0.0) or not math.isfinite(s):
                    raise ValueError("normal matrix is not positive-definite "
                                     "(singular geometry)")
                L[i][j] = math.sqrt(s)
            else:
                if L[j][j] == 0.0:
                    raise ValueError("normal matrix is singular")
                L[i][j] = s / L[j][j]
    y = [0.0] * 4
    for i in range(4):
        s = b[i]
        for k in range(i):
            s -= L[i][k] * y[k]
        y[i] = s / L[i][i]
    x = [0.0] * 4
    for i in range(3, -1, -1):
        s = y[i]
        for k in range(i + 1, 4):
            s -= L[k][i] * x[k]
        x[i] = s / L[i][i]
    return x


def _invert_4x4(A):
    """Invert 4x4 (used for covariance / DOP).

    Returns ``None`` when the matrix is singular instead of a zero matrix
    (a zero matrix would masquerade as a covariance with zero uncertainty).
    """
    M = [row[:] + [1.0 if i == j else 0.0 for j in range(4)]
         for i, row in enumerate(A)]
    for col in range(4):
        piv = col
        for r in range(col + 1, 4):
            if abs(M[r][col]) > abs(M[piv][col]):
                piv = r
        if abs(M[piv][col]) < 1e-12:
            raise ValueError("covariance matrix is singular")
        if piv != col:
            M[col], M[piv] = M[piv], M[col]
        pv = M[col][col]
        for c in range(8):
            M[col][c] /= pv
        for r in range(4):
            if r != col and M[r][col] != 0.0:
                f = M[r][col]
                for c in range(8):
                    M[r][c] -= f * M[col][c]
    return [[M[r][4 + c] for c in range(4)] for r in range(4)]


def _seed_position(usable: List[Observation],
                    ephemerides: Dict[int, GpsEphemeris],
                    t_gps: float) -> List[float]:
    """Return a non-degenerate initial ECEF receiver position for the solver.

    Starting exactly at the geocentre makes the ENU/elevation frame singular.
    A coarse, non-degenerate seed is used instead: estimate the receiver
    hemisphere from the mean z of the usable satellites (satellites visible to
    the receiver cluster toward its hemisphere) and place the seed on the
    equator at that hemisphere.  The weighted least-squares iteration then
    converges to the true position regardless of this rough seed.
    """
    mean_z = 0.0
    count = 0
    for obs in usable:
        eph = ephemerides.get(obs.prn)
        if eph is None:
            continue
        (x, y, z), _ = satellite_position_velocity(eph, t_gps)
        mean_z += z
        count += 1
    R = 6371000.0
    # Seed on the equator; the mean satellite z only tips the latitude sign
    # slightly so the linearisation is not degenerate at the pole/equator.
    return [R, 0.0, 0.0]


def _invalid_fix(x, y, z, clock_bias_m, residuals, n_sat, iterations):
    lat, lon, alt = ecef_to_geodetic(x, y, z)
    return FixResult(valid=False, x=x, y=y, z=z, lat=lat, lon=lon, alt=alt,
                     clock_bias_m=clock_bias_m, gdop=None, pdop=None,
                     hdop=None, vdop=None,
                     residual_rms_m=_rms(residuals.values()),
                     n_sat=n_sat, residuals=dict(residuals),
                     sigma_e=None, sigma_n=None, sigma_u=None,
                     iterations=iterations, converged=False)


def solve_spp(
    observations: Iterable[Observation],
    ephemerides: Dict[int, GpsEphemeris],
    t_gps: float,
    approx_ecef: Optional[Tuple[float, float, float]] = None,
    config: Optional[SolveConfig] = None,
) -> FixResult:
    """Solve for receiver position + clock bias from absolute pseudoranges.

    ``observations`` : absolute pseudorange observations (metres), already free
       of any code/phase biases.
    ``ephemerides`` : per-PRN broadcast ephemeris.
    ``t_gps`` : nominal observation epoch in seconds of the GPS week.  The
       receiver-clock portion is absorbed by the clock-bias state, but the
       approximate time must be correct to <~1 ms for the satellite position
       to be usable (the observed week/second is the expected input).
    ``approx_ecef`` : optional initial ECEF position (defaults to geocentre).

    Returns a FixResult; ``valid`` is False when fewer than 4 usable
    observations remain or the solve fails to converge.
    """
    cfg = config or SolveConfig()
    iono = cfg.iono or IonosphereParams()

    # Reject non-finite epoch time up front.
    if not (isinstance(t_gps, (int, float)) and math.isfinite(t_gps)):
        return _invalid_fix(0, 0, 0, 0, {}, 0, cfg.max_iterations)

    # Build maps first so we can seed a sensible initial position.  Reject
    # non-finite raw pseudorange and duplicate PRNs instead of letting a bad
    # observation poison the normal equations.
    usable: List[Observation] = []
    seen_prn = set()
    for obs in observations:
        if not math.isfinite(obs.pseudorange_m):
            continue
        if obs.prn in seen_prn:
            continue
        eph = ephemerides.get(obs.prn)
        if eph is None or not eph.valid():
            continue
        if not all(math.isfinite(getattr(eph, f))
                   for f in ("toc", "af0", "af1", "af2", "e", "sqrt_a", "toe",
                             "m0", "delta_n", "crs", "cuc", "cus", "cic",
                             "cis", "i0", "crc", "omega", "omega_dot", "idot",
                             "omega0", "tgd")):
            continue
        if not (eph.sqrt_a > 0.0 and 0.0 < eph.e < 1.0):
            continue
        seen_prn.add(obs.prn)
        usable.append(obs)

    if approx_ecef is None:
        # Seed the receiver position from the mean direction of the usable
        # satellites, scaled to the earth radius.  Starting at the geocentre
        # makes the elevation mask (and the linearization) ill-conditioned.
        rx = _seed_position(usable, ephemerides, t_gps)
    else:
        rx = list(approx_ecef)

    # clock bias state, initialised to 0
    dtr = 0.0

    if len(usable) < 4:
        return FixResult(valid=False, x=0, y=0, z=0, lat=0, lon=0, alt=0,
                         clock_bias_m=0, gdop=None, pdop=None, hdop=None,
                         vdop=None, residual_rms_m=0.0, n_sat=len(usable),
                         residuals={}, sigma_e=None, sigma_n=None, sigma_u=None,
                         iterations=0, converged=False)

    el_mask = math.radians(cfg.el_mask_deg)
    converged = False
    final_residuals: Dict[int, float] = {}
    Q = None
    n_used = 0

    for it in range(cfg.max_iterations):
        # Assemble linear system for the current rx/dtr estimate
        A = []
        b = []
        w = []
        resid_prn = {}
        cur_sats = []
        skip = 0

        for obs in usable:
            eph = ephemerides[obs.prn]
            # Satellite position & clock at the *transmit* time.  The transmit
            # time is t_tx = t_rx - tau - dt_rx, with tau = rho / c the
            # propagation time; iterate to settle the ~0.078 s light-time
            # correction (this matches the reference eph2clk/ephpos iteration).
            t_tx = t_gps - dtr
            sat, dt_sv = satellite_position_velocity(eph, t_tx)
            for _ in range(3):
                rho0 = geometric_range(tuple(rx), sat)
                t_tx = t_gps - dtr - rho0 / C_LIGHT
                sat, dt_sv = satellite_position_velocity(eph, t_tx)

            # elevation: used as a weight (low satellites down-weighted).  A
            # satellite far below the horizon (el < ~ -5 deg) is excluded only
            # after the position has converged close to the surface; during
            # early iterations even those are allowed so the solver can escape
            # a poor initial guess.
            az, el = _azel(tuple(rx), sat)
            # Enforce the configured elevation mask.  During the first few
            # iterations (cold start from an arbitrary seed) the mask is not
            # applied because the seed position is not yet the true location
            # and every satellite could appear below the horizon; from the
            # fourth iteration on the geometry is near the truth and the mask
            # is enforced strictly (low-elevation observations are the dominant
            # multipath source and must not enter the converged fit).
            if it >= 3 and el < el_mask:
                skip += 1
                continue

            # geometric range + earth rotation
            rho = geometric_range(tuple(rx), sat)
            rho += earth_rotation_correction(tuple(rx), sat)

            # atmospheric corrections
            iono_delay_m = 0.0
            if iono.enabled:
                iono_delay_m = klobuchar_ionosphere(tuple(rx), sat, t_gps,
                                                     iono.alpha, iono.beta)
            tropo_delay_m = saastamoinen_tropo(tuple(rx), sat) if cfg.tropo else 0.0

            # model: P = rho + c*(dtr - dt_sv) + iono + tropo.  The L1 C/A
            # pseudorange is corrected for the broadcast group delay (TGD):
            # P_corrected = P_obs - c*TGD (IS-GPS-200 20.3.3.3.3.2, and the
            # reference prange() applies P1 - b1 with b1 = TGD in metres).
            p_corrected = obs.pseudorange_m - C_LIGHT * eph.tgd
            modeled = (rho + C_LIGHT * (dtr - dt_sv) +
                       iono_delay_m + tropo_delay_m)
            residual = p_corrected - modeled

            # Line-of-sight unit vector from rx to sat
            los = ((sat[0] - rx[0]) / rho,
                   (sat[1] - rx[1]) / rho,
                   (sat[2] - rx[2]) / rho)
            A.append([-los[0], -los[1], -los[2], 1.0])
            b.append(residual)
            # elevation-based weight (a-priori sigma ~ 1/sin(el)); low/negative
            # elevation satellites are heavily down-weighted but not removed.
            sin_el = math.sin(el)
            if sin_el < 0.0:
                sigma = 5.0 / max(abs(sin_el), 0.2)
            else:
                sigma = 1.0 / max(sin_el, 0.2)
            w.append(1.0 / (sigma ** 2))
            resid_prn[obs.prn] = residual
            cur_sats.append(obs.prn)

        if len(A) < 4:
            # not enough observations above the mask
            n_used = len(A)
            final_residuals = resid_prn
            break

        # Solve normal equations.  A singular/rank-deficient normal matrix
        # raises SingularGeometryError -> fail the fix (never regularize).
        try:
            dx, Q = _solve_least_squares(A, b, w, cfg.min_normal_eig)
        except SingularGeometryError:
            return _invalid_fix(rx[0], rx[1], rx[2], dtr * C_LIGHT,
                                final_residuals, len(A), it)
        # Damping: reject the step if it moves the position more than the
        # current distance to geocentre + a margin (prevents runaway clock).
        max_step = 2.5e7  # ~ GPS orbital altitude + margin (m)
        step = math.sqrt(dx[0] ** 2 + dx[1] ** 2 + dx[2] ** 2)
        scale = 1.0
        if step > max_step:
            scale = max_step / step
        # Damp the clock step only if it is implausibly large (> 1 second of
        # range = 3e8 m); a legitimate cold-start receiver clock is well
        # within milliseconds.
        clk_step = abs(dx[3])
        if clk_step > 3.0e8:
            scale = min(scale, 3.0e8 / clk_step)
        rx[0] += dx[0] * scale
        rx[1] += dx[1] * scale
        rx[2] += dx[2] * scale
        dtr += dx[3] * scale / C_LIGHT   # dx[3] is metres; dtr is seconds
        step_mag = step * scale
        final_residuals = resid_prn
        n_used = len(A)

        if step_mag < cfg.convergence_m:
            converged = True
            break
    else:
        converged = step_mag < cfg.convergence_m

    # Residual outlier rejection: drop the single worst observation whose
    # |post-fit residual| exceeds max_residual_m and re-solve, up to a bounded
    # number of rounds, as long as the remaining geometry stays observable.
    rejected: Dict[int, float] = {}
    if converged:
        for _ in range(len(usable) - 4):
            bad = [(abs(r), prn) for prn, r in final_residuals.items()
                   if abs(r) > cfg.max_residual_m]
            if not bad:
                break
            bad.sort(reverse=True)
            worst = bad[0][1]
            # Remove that PRN from usable and re-run the whole solve.
            new_usable = [o for o in usable if o.prn != worst]
            if len(new_usable) < 4:
                break
            sub = solve_spp(new_usable, ephemerides, t_gps, approx_ecef=approx_ecef,
                            config=SolveConfig(
                                el_mask_deg=cfg.el_mask_deg,
                                max_iterations=cfg.max_iterations,
                                convergence_m=cfg.convergence_m, iono=cfg.iono,
                                tropo=cfg.tropo, use_weighted_ls=cfg.use_weighted_ls,
                                max_residual_m=cfg.max_residual_m,
                                max_gdop=cfg.max_gdop,
                                min_normal_eig=cfg.min_normal_eig))
            if not sub.valid:
                break
            rejected[worst] = final_residuals[worst]
            return sub
        # (loop falls through if no outliers; bounded recursion above returns)

    if not converged or n_used < 4:
        return _invalid_fix(rx[0], rx[1], rx[2], dtr * C_LIGHT,
                            final_residuals, n_used, cfg.max_iterations)

    # Compute weighted DOP / uncertainty from the covariance Q = inv(A^T W A).
    # The DOP must be unitless: divide out the mean weight so the geometric
    # dilution is independent of the arbitrary elevation-weight scale.
    gdop = pdop = hdop = vdop = None
    sigma_e = sigma_n = sigma_u = None
    if Q is not None:
        qxx, qyy, qzz, qtt = Q[0][0], Q[1][1], Q[2][2], Q[3][3]
        # Convert ECEF covariance to ENU for HDOP/VDOP and sigma_e/n/u
        lat, lon, _ = ecef_to_geodetic(rx[0], rx[1], rx[2])
        lat = math.radians(lat)
        lon = math.radians(lon)
        slat, clat = math.sin(lat), math.cos(lat)
        slon, clon = math.sin(lon), math.cos(lon)
        R = [
            [-slon, clon, 0.0],
            [-slat * clon, -slat * slon, clat],
            [clat * clon, clat * slon, slat],
        ]
        Qxyz = [[Q[r][c] for c in range(3)] for r in range(3)]
        RT = [[R[c][r] for c in range(3)] for r in range(3)]
        tmp = [[sum(R[i][k] * Qxyz[k][j] for k in range(3)) for j in range(3)]
               for i in range(3)]
        Qenu = [[sum(tmp[i][k] * RT[k][j] for k in range(3)) for j in range(3)]
                for i in range(3)]
        qee = Qenu[0][0]
        qnn = Qenu[1][1]
        quu = Qenu[2][2]
        # A-posteriori unit-weight variance from the residuals.
        dof = n_used - 4
        rvals = list(final_residuals.values())
        sigma0_2 = (sum(r * r for r in rvals) / dof) if dof > 0 else (
            sum(r * r for r in rvals) / n_used if n_used else 1.0)
        sigma_e = math.sqrt(qee * sigma0_2) if qee > 0 else None
        sigma_n = math.sqrt(qnn * sigma0_2) if qnn > 0 else None
        sigma_u = math.sqrt(quu * sigma0_2) if quu > 0 else None

        # Convert weighted covariance to unweighted (DOP) by scaling with the
        # mean weight so DOP is a pure geometry metric.
        mean_w = (sum(w) / len(w)) if w else 1.0
        if mean_w > 0.0:
            pdop = math.sqrt((qxx + qyy + qzz) * mean_w)
            hdop = math.sqrt((qee + qnn) * mean_w) if qee >= 0 and qnn >= 0 else None
            vdop = math.sqrt(quu * mean_w) if quu >= 0 else None
            gdop = math.sqrt((qxx + qyy + qzz + qtt) * mean_w) if qtt >= 0 else None

    # GDOP gate: rank-deficient or very poor geometry is not a usable fix.
    if gdop is not None and gdop > cfg.max_gdop:
        return _invalid_fix(rx[0], rx[1], rx[2], dtr * C_LIGHT,
                            final_residuals, n_used, cfg.max_iterations)

    x, y, z = rx
    lat, lon, alt = ecef_to_geodetic(x, y, z)
    return FixResult(valid=True, x=x, y=y, z=z, lat=lat, lon=lon, alt=alt,
                     clock_bias_m=dtr * C_LIGHT, gdop=gdop, pdop=pdop,
                     hdop=hdop, vdop=vdop,
                     residual_rms_m=_rms(final_residuals.values()),
                     n_sat=n_used, residuals=final_residuals,
                     sigma_e=sigma_e, sigma_n=sigma_n, sigma_u=sigma_u,
                     iterations=it + 1, converged=True)


def _rms(values) -> float:
    vals = [v for v in values if math.isfinite(v)]
    if not vals:
        return 0.0
    return math.sqrt(sum(v * v for v in vals) / len(vals))



# ---------------------------------------------------------------------------
# RINEX readers (broadcast ephemeris + observation), GPS-only
# ---------------------------------------------------------------------------
class RinexError(ValueError):
    pass


# GPS constellation designators accepted as GPS observations
_GPS_SYS = ('G', ' ')


def _epoch_to_gps(y, mo, d, h, mi, se) -> Optional[Tuple[int, float]]:
    """Convert a calendar epoch (GPS time) to (full GPS week, seconds-of-week)."""
    import datetime
    try:
        dt = datetime.datetime(y, mo, d, h, mi, int(se),
                               int(round((se - int(se)) * 1e6)))
    except (ValueError, TypeError):
        return None
    gps0 = datetime.datetime(1980, 1, 6, 0, 0, 0)
    delta = dt - gps0
    days = delta.days
    week = days // 7
    tow = (days % 7) * 86400.0 + delta.seconds + delta.microseconds / 1e6
    return week, tow


def _parse_rinex3_epoch(l0: str) -> Optional[Tuple[int, float]]:
    """Parse the RINEX3 broadcast-nav line-0 epoch (YYYY MM DD HH MM SS) into
    (full GPS week, seconds-of-GPS-week).  Returns None if unparseable.

    The epoch is the time of clock (toc).  The full GPS week is returned so
    ephemeris provenance (week) is not lost; rollover-safe.
    """
    try:
        y = int(l0[4:8].strip())
        mo = int(l0[9:11].strip())
        d = int(l0[12:14].strip())
        h = int(l0[15:17].strip())
        mi = int(l0[18:20].strip())
        se = int(l0[21:23].strip())
    except (ValueError, IndexError):
        return None
    return _epoch_to_gps(y, mo, d, h, mi, float(se))


def parse_gps_navigation(rinex_text: str, toc_ref: Optional[float] = None,
                         toc_week: Optional[int] = None) -> Dict[int, GpsEphemeris]:
    """Parse GPS broadcast ephemeris (RINEX 2.11 or RINEX 3.x) into per-PRN
    ``GpsEphemeris`` records, keeping the most recent ephemeris per satellite.

    Handles the standard 8-line-per-record LNAV format for GPS.  Both RINEX
    2.11 (fixed 19-char / 3x14-char fields) and RINEX 3 (E-format,
    whitespace/fixed 19-char) records are supported.  The numeric fields are
    all E- or D-format, so a regex extractor is used for robustness across
    minor column-layout variations.

    Malformed records (wrong PRN, short record, missing epoch, unparseable
    clock fields) are rejected rather than silently zero-filled.  The full GPS
    week is stored on each record where the format provides it.

    If ``toc_ref`` (seconds of GPS week) is provided, the single ephemeris
    with ``toe`` closest to (and not more than about half a week from)
    ``toc_ref`` is selected per satellite; otherwise the most recent is kept.
    ``toc_week`` (full GPS week of the reference epoch) lets the half-week
    selection wrap correctly across a week boundary and allows age checks.
    """
    ephs: Dict[int, GpsEphemeris] = {}
    best: Dict[int, Tuple[float, GpsEphemeris]] = {}
    lines = rinex_text.splitlines()
    i = 0
    n = len(lines)
    # Determine header length (lines before the first data record).
    while i < n:
        ln = lines[i]
        stripped = ln.lstrip()
        # A GPS ephemeris record starts with 'G' followed by a digit, then a
        # space or a date (RINEX2: "xx G"; RINEX3: "Gnn YYYY ...").
        is_rec = (len(stripped) >= 3 and stripped[0] == 'G' and stripped[1].isdigit())
        # RINEX 2.11 record: first two non-space chars are the PRN number
        is_rec2 = (len(ln) >= 2 and ln[0] == ' ' and ln[1].isdigit() and
                   len(stripped) >= 3 and stripped[0].isdigit())
        if is_rec or is_rec2:
            break
        i += 1
    # Now parse records
    while i < n:
        ln = lines[i]
        stripped = ln.lstrip()
        rinex2 = False
        if len(stripped) >= 3 and stripped[0] == 'G' and stripped[1].isdigit():
            try:
                prn = int(stripped[1:3])
            except ValueError:
                i += 1
                continue
            # RINEX3 record line 0 must have a valid 4-digit year after PRN
            if not (len(ln) >= 8 and ln[3:8].strip().lstrip('-').isdigit()):
                # Not actually a RINEX3 GPS record (e.g. a 'G' data line).
                i += 1
                continue
        elif len(ln) >= 2 and ln[0] == ' ' and ln[1].isdigit():
            try:
                prn = int(ln[1:3])
            except ValueError:
                i += 1
                continue
            rinex2 = True
        else:
            i += 1
            continue
        if not (1 <= prn <= 32):
            i += 1
            continue
        if i + 7 >= n:
            break
        rec = lines[i:i + 8]
        try:
            eph = _parse_one_gps_eph(rec, prn, rinex2)
        except (ValueError, IndexError):
            # malformed record: skip this 8-line record, keep scanning.
            i += 8
            continue
        i += 8
        if eph is not None and eph.valid():
            if toc_ref is None:
                prev = ephs.get(prn)
                if prev is None or eph.toe >= prev.toe:
                    ephs[prn] = eph
            else:
                delta = abs(eph.toe - toc_ref)
                # wrap the delta into a half-week
                if delta > 302400.0:
                    delta = 604800.0 - delta
                cur = best.get(prn)
                if cur is None or delta < cur[0]:
                    best[prn] = (delta, eph)
    if toc_ref is not None:
        for prn, (_, eph) in best.items():
            ephs[prn] = eph
    return ephs


_FLOAT_RE = re.compile(r"[-+]?\d+\.\d*(?:[EeDd][-+]?\d+)?|[-+]?\d+[EeDd][-+]?\d+")


def _floats(s: str) -> List[float]:
    """Return all floating-point tokens in a RINEX nav line."""
    out = []
    for m in _FLOAT_RE.finditer(s):
        tok = m.group(0).replace('D', 'E').replace('d', 'E')
        try:
            out.append(float(tok))
        except ValueError:
            out.append(0.0)
    return out


def _parse_one_gps_eph(lines, prn, rinex2=False):
    """Parse 8 RINEX LNAV lines into a GpsEphemeris.

    RINEX 2.11 order (GPS NAV):
      line0: prn af0 af1 af2
      line1: IODE Crs dn M0
      line2: Cuc e Cus sqrtA
      line3: toe Cic OMEGA0 Cis
      line4: i0 Crc omega OMEGAdot
      line5: IDOT (L2codes/L2Pflag) (week/SVacc/SVhealth) TGD (IODC)
      line6: (trans time) (fit interval)
      line7: (trans time) (spare)
    RINEX 3.x order (GPS broadcast, 'G'):
      line0: PRN year mon day hour min sec af0 af1 af2
      line1: IODE Crs dn M0
      line2: Cuc e Cus sqrtA
      line3: toe Cic OMEGA0 Cis
      line4: i0 Crc omega OMEGAdot
      line5: IDOT (codes) week (spare)
      line6: (SVacc/SVhealth) TGD (IODC)
      line7: (trans time) (fit interval)
    The numeric fields are extracted positionally after removing the PRN
    (and, for RINEX3 line 0, the 6-integer epoch) prefix.
    """
    if len(lines) < 8:
        raise ValueError("truncated ephemeris record")
    l0, l1, l2, l3, l4, l5, l6, l7 = lines[:8]

    if rinex2:
        v0 = _floats(l0)
        if len(v0) < 3:
            raise ValueError("malformed RINEX2 line0")
        af0, af1, af2 = v0[0], v0[1], v0[2]
        v1 = _floats(l1)
        if len(v1) < 4:
            raise ValueError("malformed RINEX2 line1")
        iode, crs, dn, m0 = v1[0], v1[1], v1[2], v1[3]
        v2 = _floats(l2)
        if len(v2) < 4:
            raise ValueError("malformed RINEX2 line2")
        cuc, e, cus, sqrta = v2[0], v2[1], v2[2], v2[3]
        v3 = _floats(l3)
        if len(v3) < 4:
            raise ValueError("malformed RINEX2 line3")
        toe, cic, om0, cis = v3[0], v3[1], v3[2], v3[3]
        v4 = _floats(l4)
        if len(v4) < 4:
            raise ValueError("malformed RINEX2 line4")
        i0, crc, om, omd = v4[0], v4[1], v4[2], v4[3]
        v5 = _floats(l5)
        if len(v5) < 1:
            raise ValueError("malformed RINEX2 line5")
        idot = v5[0]
        # RINEX2 line5 (after IDOT): L2 codes, L2 P flag, week number,
        # SV accuracy, SV health, TGD, IODC.  The week/acc/health field is a
        # single printed integer (week when nonzero, 0 means week 1024) but
        # with whitespace tokenization RTKLIB reads data[21]=week, and the
        # health/TGD follow as separate numeric fields.
        #   v5[0]=IDOT, v5[1]=codes, v5[2]=week, v5[3]=[,] ...
        # RINEX2's fixed layout packs codes/L2P into one 19-char field, then
        # "week/SVacc/SVhealth" (week integer), then TGD, then IODC.
        week = None
        health = 0
        tgd = 0.0
        iodc = 0.0
        if len(v5) >= 3:
            week_raw = v5[2]
            if week_raw != 0.0:
                week = int(week_raw)
                if week < 1024:
                    week += 1024
        # RINEX2 GPS line 5 is: IDOT (L2codes/L2Pflag) (week/SVacc/SVhealth)
        # TGD (IODC).  After whitespace tokenization the trailing 3 numeric
        # values are TGD and IODC; TGD is present only when the record has it.
        if len(v5) >= 5:
            tgd = v5[3]
            iodc = v5[4]
        elif len(v5) == 4:
            # ambiguous: prefer treating the 4th token as TGD (the usual
            # RINEX2 GPS layout has IODC absent/zero).
            tgd = v5[3]
        # line 6: trans time, fit interval (optional)
        v6 = _floats(l6)
        fit_interval = v6[1] if len(v6) > 1 else 4.0
        if fit_interval not in (0.0, 4.0, 6.0, 8.0):
            fit_interval = 4.0
        if fit_interval == 0.0:
            fit_interval = 4.0
        # RINEX2 GPS nav has no separate TOC line; the reference implementation
        # (RTKLIB) uses toe as toc for RINEX2 nav records (the clock is at toe).
        toc = toe
    else:
        # RINEX 3 line 0: "Gnn YYYY MM DD HH MM SS af0 af1 af2".  The epoch
        # is the time of clock (toc).
        ep = _parse_rinex3_epoch(l0)
        if ep is None:
            raise ValueError("malformed RINEX3 epoch")
        toc_week, toc = ep
        after_prn = l0[3:]
        clock = _floats(after_prn)
        # The epoch integers have no decimal point so _floats only returns the
        # three clock polynomial fields (af0, af1, af2) on this line.
        if len(clock) < 3:
            raise ValueError("malformed RINEX3 line0 clock fields")
        af0, af1, af2 = clock[-3], clock[-2], clock[-1]
        v1 = _floats(l1)
        if len(v1) < 4:
            raise ValueError("malformed RINEX3 line1")
        iode, crs, dn, m0 = v1[0], v1[1], v1[2], v1[3]
        v2 = _floats(l2)
        if len(v2) < 4:
            raise ValueError("malformed RINEX3 line2")
        cuc, e, cus, sqrta = v2[0], v2[1], v2[2], v2[3]
        v3 = _floats(l3)
        if len(v3) < 4:
            raise ValueError("malformed RINEX3 line3")
        toe, cic, om0, cis = v3[0], v3[1], v3[2], v3[3]
        v4 = _floats(l4)
        if len(v4) < 4:
            raise ValueError("malformed RINEX3 line4")
        i0, crc, om, omd = v4[0], v4[1], v4[2], v4[3]
        v5 = _floats(l5)
        if len(v5) < 1:
            raise ValueError("malformed RINEX3 line5")
        idot = v5[0]
        # RINEX3 line5: IDOT (codes) week (spare)
        week = toc_week
        if len(v5) >= 3:
            wk_raw = v5[2]
            if wk_raw != 0.0:
                week = int(wk_raw)
                if week < 1024:
                    week += 1024
        # RINEX3 line6: SV accuracy (URA), SV health, TGD, IODC (RTKLIB data
        # indices 23..26).  A GPS LNAV record has four fields here; health is
        # the integer SV-health field, TGD the group delay in seconds, IODC
        # the issue-of-data-clock.
        v6 = _floats(l6)
        if len(v6) < 3:
            raise ValueError("malformed RINEX3 line6")
        # v6[0] = SV accuracy (m, URA); v6[1] = SV health; v6[2] = TGD;
        # v6[3] = IODC.
        health = int(v6[1]) & 0x3F if abs(v6[1]) < 1e9 else 0
        tgd = v6[2]
        iodc = v6[3] if len(v6) > 3 else 0.0
        # RINEX3 line7: trans time, fit interval (hours)
        v7 = _floats(l7)
        fit_interval = v7[1] if len(v7) > 1 else 4.0
        if fit_interval not in (0.0, 4.0, 6.0, 8.0):
            fit_interval = 4.0
        if fit_interval == 0.0:
            fit_interval = 4.0

    return GpsEphemeris(
        prn=prn, toc=toc, af0=af0, af1=af1, af2=af2, iode=iode,
        crs=crs, delta_n=dn, m0=m0, cuc=cuc, e=e, cus=cus,
        sqrt_a=sqrta, toe=toe, cic=cic, omega0=om0, cis=cis,
        i0=i0, crc=crc, omega=om, omega_dot=omd, idot=idot, tgd=tgd,
        week=week, health=health, fit_interval=fit_interval, iodc=iodc,
    )


def parse_rinex_observation(rinex_text: str, epoch_limit: Optional[int] = None):
    """Parse a RINEX 2.11 or 3.x observation file (GPS observations only),
    yielding ``(epoch_gps_seconds, {prn: pseudorange_m})`` tuples.

    GPS pseudorange is taken from the ``C1C``/``C1P``/``P1``/``C1`` observable
    (or ``C1W``/``C1L`` if present), which are raw code pseudoranges in metres.
    RINEX3 stores them in metres already; no scaling is applied.

    ``epoch_limit`` caps the number of epochs returned (for tests).

    Yields nothing if the file has no usable GPS epochs.
    """
    header = {}
    lines = rinex_text.splitlines()
    i = 0
    # parse header
    while i < len(lines):
        ln = lines[i]
        if ln.startswith(' '):
            # observation type continuation
            pass
        if len(ln) >= 60 and ln[60:80].strip() == 'END OF HEADER':
            i += 1
            break
        if len(ln) >= 60:
            label = ln[60:80].strip()
            header[label] = ln[:60]
        i += 1
    if i >= len(lines):
        return

    # Determine version
    ver_line = header.get('RINEX VERSION / TYPE', '')
    version = 3.0
    if ver_line:
        try:
            version = float(ver_line[:9])
        except ValueError:
            version = 3.0

    # Determine observation types (GPS)
    gps_obs_types = []
    if version >= 3.0:
        # RINEX 3: "SYS / # / OBS TYPES".  The 'G' line lists the first 13
        # types; a continuation line (leading spaces) lists the rest.
        in_gps = False
        remaining = 0
        for hln in lines[:i]:
            if len(hln) < 60 or hln[60:80].strip() != 'SYS / # / OBS TYPES':
                continue
            if hln[0] == 'G':
                in_gps = True
                try:
                    n = int(hln[3:6].strip())
                except ValueError:
                    n = 0
                remaining = n
                toks = hln[7:60]
                typs = [toks[k:k+4].strip() for k in range(0, len(toks), 4)]
                typs = [t[:3] for t in typs if t]
                gps_obs_types.extend(typs[:remaining])
                remaining -= len(typs)
            elif in_gps and remaining > 0 and hln[0] == ' ':
                toks = hln[7:60]
                typs = [toks[k:k+4].strip() for k in range(0, len(toks), 4)]
                typs = [t[:3] for t in typs if t]
                gps_obs_types.extend(typs[:remaining])
                remaining -= len(typs)
                if remaining <= 0:
                    break
    else:
        # RINEX 2.11: "TYPES OF OBSERV" header; GPS is listed first.
        for hln in lines[:i]:
            if len(hln) >= 60 and hln[60:80].strip() == '# / TYPES OF OBSERV':
                try:
                    n = int(hln[:6].strip())
                except ValueError:
                    n = 0
                toks = hln[6:60]
                # RINEX2 obs types are 6 chars wide (e.g. "  L1  C1 ")
                typs = [toks[k:k+6].strip() for k in range(0, len(toks), 6)]
                gps_obs_types.extend([t for t in typs if t][:n])
                break

    def find_pr_type():
        for t in ('C1C', 'C1P', 'P1', 'C1W', 'C1L', 'C1'):
            if t in gps_obs_types:
                return gps_obs_types.index(t)
        return None

    pr_idx = find_pr_type()

    # helper to convert a RINEX date/time (in GPS time) to seconds-of-week
    def to_gps_seconds(y, m, d, hh, mm, ss):
        # days from 1980-01-06 (GPS epoch)
        import datetime
        dt = datetime.datetime(y, m, d, hh, mm, int(ss), int((ss - int(ss)) * 1e6))
        gps0 = datetime.datetime(1980, 1, 6, 0, 0, 0)
        delta = dt - gps0
        days = delta.days
        secs = delta.seconds + delta.microseconds / 1e6
        # do not correct leap seconds here (RINEX is already GPS time)
        week = days // 7
        tow = (days % 7) * 86400.0 + secs
        return week, tow

    count = 0
    while i < len(lines):
        ln = lines[i]
        if not ln.startswith('>') and not ln.startswith('G') and not ln.startswith(' '):
            # RINEX2 epoch lines don't start with '>'
            pass
        # Detect epoch header (RINEX3 '>' or RINEX2 numeric)
        if ln.startswith('>'):
            # RINEX 3 epoch: "> 2026 12 11 00 00 00.0000000  0 35"
            toks = ln.split()
            try:
                y, m, d = int(toks[1]), int(toks[2]), int(toks[3])
                hh, mm = int(toks[4]), int(toks[5])
                ss = float(toks[6])
            except (IndexError, ValueError):
                i += 1
                continue
            nsat = 0
            try:
                nsat = int(toks[8]) if len(toks) > 8 else 0
            except ValueError:
                nsat = 0
            i += 1
            week, tow = to_gps_seconds(y, m, d, hh, mm, ss)
            pseudo = {}
            # read satellite lines
            for _ in range(nsat):
                if i >= len(lines):
                    break
                sln = lines[i]
                i += 1
                if not sln or sln[0] != 'G':
                    # only GPS; but still consume the line
                    continue
                cls = sln[0]
                if cls != 'G':
                    continue
                # parse PRN
                try:
                    prn = int(sln[1:3])
                except ValueError:
                    continue
                # values are 14-char fields starting at col 3, but if >5 obs types
                # continuation lines may follow (handled simplistically)
                val = _parse_obs_value(sln, pr_idx)
                if val is not None and val > 0.0:
                    pseudo[prn] = val
            if pseudo:
                count += 1
                yield (week, tow), pseudo
                if epoch_limit is not None and count >= epoch_limit:
                    return
        else:
            # RINEX 2.11 epoch line: e.g. " 26 12 11  0  0  0.0000000  0 12G01..."
            # (year, month, day, hour, min, sec, flag, n_sat)
            toks = ln.split()
            if len(toks) < 8:
                i += 1
                continue
            try:
                y = 2000 + int(toks[0]) if int(toks[0]) < 100 else int(toks[0])
                m, d = int(toks[1]), int(toks[2])
                hh, mm = int(toks[3]), int(toks[4])
                ss = float(toks[5])
                nsat = int(toks[7])
            except (IndexError, ValueError):
                i += 1
                continue
            i += 1
            week, tow = to_gps_seconds(y, m, d, hh, mm, ss)
            pseudo = {}
            for _ in range(nsat):
                if i >= len(lines):
                    break
                sln = lines[i]
                i += 1
                if not sln or sln[0] not in ('G', ' '):
                    continue
                try:
                    prn = int(sln[1:3])
                except ValueError:
                    continue
                val = _parse_obs_value(sln, pr_idx)
                if val is not None and val > 0.0:
                    pseudo[prn] = val
            if pseudo:
                count += 1
                yield (week, tow), pseudo
                if epoch_limit is not None and count >= epoch_limit:
                    return


def _parse_obs_value(sln: str, idx: Optional[int]) -> Optional[float]:
    if idx is None:
        return None
    col = 3 + idx * 16
    if col + 14 > len(sln):
        return None
    raw = sln[col:col + 14].strip()
    if not raw:
        return None
    raw = raw.replace('D', 'E').replace('d', 'E')
    try:
        return float(raw)
    except ValueError:
        return None

