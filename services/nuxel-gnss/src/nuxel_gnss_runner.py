#!/usr/bin/env python3
"""Native (zero-Android) GNSS live qualification runner — three explicit modes.

This is the single coordinated runner for the first genuine native GNSS
satellite acquisition test at the current handset placement.  It has three explicitly separated modes:

  * ``--preflight``  read-only handset inspection (never transmits, never
                     touches the rail or /dev/ttyBCM).
  * ``--dry-run``    offline transaction assembly + lifecycle rehearsal with a
                     null transport (never transmits).
  * ``--acquire``    the explicitly-authorized acquisition (requires the
                     ``/run/nuxel/ssp-06_01/gnss-owner-authorized`` gate, a
                     verified component/firmware parity, and exclusive shared
                     ownership).  Fail closed on any unmet gate.

The DEFAULT mode (no mode flag) is a no-op that prints the safe-usage text and
exits; it never transmits.

Every progress message is emitted only when its underlying event actually
occurs.  Nothing is simulated.  The acquisition authorization gate must be
created by the owner; this runner never creates it.
"""
from __future__ import annotations

import argparse
import fcntl
import json
import math
import os
import signal
import sys
import time

# Paths (S10+ beyond2lte native userspace).
BOOT_ID_PATH = "/proc/sys/kernel/random/boot_id"
MCU_RUNTIME_DIR = "/run/nuxel-mcu"
MCU_STATE = "/run/nuxel-mcu/state.json"
MCU_OWNERS_DIR = "/run/nuxel-mcu/owners"
AUTH_GATE = "/run/nuxel/ssp-06_01/gnss-owner-authorized"
RAIL = "/sys/devices/virtual/sec/gps/GPS_PWR_EN/value"
TTY_BCM = "/dev/ttyBCM"
BBD_SENSOR = "/dev/bbd_sensor"
ACCEL = "/sys/class/sensors/accelerometer_sensor/raw_data"
GYRO = "/sys/class/sensors/gyro_sensor/raw_data"

# Recovered ASIC identity (offline config accessor); for preflight reporting.
EXPECTED_ASIC = "4775b0"


def _read(path, default=None):
    try:
        with open(path) as f:
            return f.read().strip()
    except OSError:
        return default


def _json(path, default=None):
    try:
        with open(path) as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def _boot_id():
    return _read(BOOT_ID_PATH)


def log(msg: str) -> None:
    sys.stdout.write(msg + "\n")
    sys.stdout.flush()


# --------------------------------------------------------------------------- #
# Preflight (read-only)
# --------------------------------------------------------------------------- #
def _fuser(path):
    """Best-effort owner pid for a device node (read-only, subprocess)."""
    import subprocess
    try:
        out = subprocess.run(
            ["fuser", path], capture_output=True, text=True, timeout=3)
        # fuser prints pids to stdout, error counts to stderr.
        return out.stdout.strip() or "none"
    except Exception:
        return "unknown"


def preflight() -> int:
    """Read-only handset inspection; returns 0 when every gate is truthful."""
    log("=== NUXEL GNSS PREFLIGHT (read-only) ===")
    kernel = _read("/proc/sys/kernel/osrelease")
    machine = _read("/sys/devices/soc0/machine") or _read("/sys/firmware/devicetree/base/model")
    boot = _boot_id()
    log("KERNEL %s" % kernel)
    log("MACHINE %s" % machine)
    log("BOOT_ID %s" % boot)

    state = _json(MCU_STATE, {})
    fw = bool(state.get("firmware_loaded"))
    log("MCU FIRMWARE LOADED: %s" % fw)
    if not fw:
        log("MCU READY: NO (firmware not loaded)")

    # Exactly one ttyBCM + bbd_sensor owner.
    tty_owner = _fuser(TTY_BCM)
    log("TTY_BCM OWNER: %s" % tty_owner)
    log("BBD_SENSOR OWNER: %s" % _fuser(BBD_SENSOR))

    # Fresh sensor samples.
    a1 = _read(ACCEL)
    time.sleep(0.2)
    a2 = _read(ACCEL)
    g1 = _read(GYRO)
    time.sleep(0.2)
    g2 = _read(GYRO)
    accel_fresh = a1 is not None and a2 is not None and a1 != a2
    gyro_fresh = g1 is not None and g2 is not None and g1 != g2
    log("ACCEL SAMPLE: %s -> %s (fresh=%s)" % (a1, a2, accel_fresh))
    log("GYRO SAMPLE: %s -> %s (fresh=%s)" % (g1, g2, gyro_fresh))

    # Authorization gate must be ABSENT for a safe preflight (no stale auth).
    authed = os.path.exists(AUTH_GATE)
    log("ACQUISITION AUTHORIZED: %s" % ("YES" if authed else "NO (gate absent)"))
    if authed:
        log("WARNING: stale acquisition authorization present: %s" % AUTH_GATE)

    rail = _read(RAIL, "unknown")
    log("GPS_PWR_EN RAIL: %s" % rail)

    owners = []
    if os.path.isdir(MCU_OWNERS_DIR):
        owners = sorted(os.listdir(MCU_OWNERS_DIR))
    log("MCU OWNERS: %s" % owners)

    # Sensor health summary gate.
    ok = fw and accel_fresh and gyro_fresh
    log("PREFLIGHT RESULT: %s" % ("PASS" if ok else "CHECK"))
    return 0 if ok else 1


# --------------------------------------------------------------------------- #
# Dry-run (offline, never transmits)
# --------------------------------------------------------------------------- #
class NullTransport:
    """A transport that records (and rejects) any send attempt."""

    def __init__(self):
        self.calls = []

    def send(self, wire: bytes):
        # Dry-run must never reach a real transport; this records only for
        # verification and raises to make a bug loudly visible.
        self.calls.append(wire)
        raise RuntimeError("dry-run transport reached (BUG: not fail-closed)")


def dry_run() -> int:
    """Offline transaction assembly + lifecycle rehearsal (never transmits)."""
    log("=== NUXEL GNSS DRY-RUN (offline, never transmits) ===")
    # Resolve sibling modules relative to this file so the runner works from
    # any install location without a package install or PYTHONPATH.
    here = os.path.dirname(os.path.abspath(__file__))
    if here not in sys.path:
        sys.path.insert(0, here)
    try:
        from nuxel_gnss_transaction import records_to_dac, verified_jd_records
        from nuxel_gnss_acquisition import GnssAcquisition, StartSpec
    except ImportError as exc:
        log("DRY-RUN UNAVAILABLE: %s" % exc)
        return 2

    recs = verified_jd_records()
    dac = records_to_dac(recs)
    log("VERIFIED JD RECORDS: %d" % len(recs))
    log("DAC BYTES: %d" % len(dac))
    log("DAC SHA256: %s" % _sha256_hex(dac))

    # Lifecycle rehearsal with a null transport (must never transmit).
    null = NullTransport()
    acq = GnssAcquisition(send=null.send, dry_run=True, authed=False)
    spec = StartSpec([dac], timeout=30.0)
    acq.start(spec)
    log("LIFECYCLE STATE: %s" % acq.state.value)
    log("TRANSITIONS: %d" % len(acq.report().transitions))
    if null.calls:
        log("DRY-RUN RESULT: FAIL (transport reachable)")
        return 1
    acq.cancel()
    log("DRY-RUN RESULT: PASS (transport never called)")
    return 0


def _sha256_hex(data: bytes) -> str:
    import hashlib
    return hashlib.sha256(data).hexdigest()


# --------------------------------------------------------------------------- #
# Shared-owner GNSS application version transaction
# --------------------------------------------------------------------------- #
def version_query(seq: int = 0, timeout: float = 10.0) -> int:
    """Ask the sole /dev/ttyBCM owner for one correlated RPC-30 version reply.

    This is a narrow application-transport qualification operation: it sends
    nothing itself, never opens /dev/ttyBCM, and only requests the bridge's
    byte-exact vendor serializer.  The result is truthfully reported as absent
    / failed / correlated; no firmware-loader response is substituted for a
    GNSS application response.
    """
    here = os.path.dirname(os.path.abspath(__file__))
    if here not in sys.path:
        sys.path.insert(0, here)
    # The shared-owner module is deployed alongside the bridge at
    # /usr/libexec/nuxel on the handset; make it importable from here too so
    # the runner never depends on the caller's PYTHONPATH.
    _owner_dir = "/usr/libexec/nuxel"
    if os.path.isdir(_owner_dir) and _owner_dir not in sys.path:
        sys.path.insert(0, _owner_dir)
    try:
        from nuxel_gnss_transport import (SharedOwnerVersionClient,
                                           version_result)
        from nuxel_mcu_owner import firmware_generation, tl_session_generation
    except ImportError as exc:
        log("VERSION QUERY UNAVAILABLE: %s" % exc)
        return 2
    if not os.path.exists(AUTH_GATE):
        log("VERSION QUERY REFUSED: owner authorization gate absent (%s)"
            % AUTH_GATE)
        return 1
    if not os.path.exists(MCU_STATE) or not _json(MCU_STATE, {}).get(
            "firmware_loaded"):
        log("VERSION QUERY REFUSED: MCU firmware not loaded")
        return 1
    if not (0 <= seq <= 0xFFFF):
        log("VERSION QUERY REFUSED: sequence outside 0..65535")
        return 1
    token = "v-%d-%d" % (seq, int(time.time() * 1000))
    generation = ""
    try:
        generation = tl_session_generation()
    except Exception:
        pass
    client = SharedOwnerVersionClient()
    result = client.request_version(token=token, seq=seq,
                                    firmware_generation=generation,
                                    timeout=timeout)
    vr = version_result(result)
    if vr is None:
        log("VERSION QUERY RESULT: NO CORRELATED GNSS APPLICATION RESPONSE "
            "(error=%s)" % result.get("error", "refused/unclassified"))
        return 1
    log("VERSION QUERY RESULT: CORRELATED GNSS APPLICATION RESPONSE")
    log("  flags=%d interface_version=%d version_byte=%d image_version=0x%08x"
        % (vr.flags, vr.interface_version, vr.version_byte, vr.image_version))
    log("  meif_seq=%d tl_seq=%d reliable_seq=%d firmware_generation=%s"
        % (vr.meif_seq, vr.tl_seq, vr.reliable_seq, vr.firmware_generation))
    log("VERSION QUERY RESULT: PASS")
    return 0


# --------------------------------------------------------------------------- #
# Shared-owner receiver-parameter initialization transactions
# --------------------------------------------------------------------------- #
INIT_TXNS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                              "nuxel_gnss_init_transactions.json")


RF_TXN_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                           "nuxel_gnss_rf_transaction.json")
SAT_TXN_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            "nuxel_gnss_sat_transaction.json")
DR_TXN_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                           "nuxel_gnss_dr_transaction.json")


def _send_wire_transactions(txns, seq, timeout, stop_on_timeout, label):
    """Send a list of {"n"?, "wire_hex"} transactions through the sole owner.

    Returns (ok_count, total_count).  A transport ACK alone is never counted;
    only a correlated application response (result["correlated"]) is success.
    """
    import json as _json  # noqa: F401  (kept for parity with init_send)
    _owner_dir = "/usr/libexec/nuxel"
    if os.path.isdir(_owner_dir) and _owner_dir not in sys.path:
        sys.path.insert(0, _owner_dir)
    from nuxel_gnss_transport import SharedOwnerVersionClient
    from nuxel_mcu_owner import firmware_generation, tl_session_generation
    generation = ""
    try:
        generation = tl_session_generation()
    except Exception:
        pass
    client = SharedOwnerVersionClient()
    ok = 0
    for i, txn in enumerate(txns):
        wire = bytes.fromhex(txn["wire_hex"])
        token = "%s-%d-%d-%d" % (label, seq, i, int(time.time() * 1000))
        result = client.request_init(token=token, seq=(seq + i) & 0xFFFF,
                                     wire=wire, firmware_generation=generation,
                                     timeout=timeout)
        correlated = isinstance(result, dict) and result.get("correlated") is True
        log("%s TXN %d/%d: n=%s wire=%d -> %s"
            % (label.upper(), i + 1, len(txns), txn.get("n"),
               len(wire),
               "CORRELATED RESPONSE (msg_id=%s)" % result.get("meif_msg_id")
               if correlated else "no application response (%s)"
               % result.get("error", "none")))
        if correlated:
            ok += 1
            log("  rpc31_hex=%s" % str(result.get("rpc31_hex", ""))[:400])
        elif stop_on_timeout:
            break
    return ok, len(txns)


def rf_send(seq: int = 0, timeout: float = 10.0, stop_on_timeout: bool = False) -> int:
    """Send the verified multi-carrier RF frequency-plan transaction (GCM 0/0x12).

    Wire bytes were produced by executing the vendor Pike serializer
    (PikeEswRpcGcmEncImp::esw_gcm_rpc_rf_set_frequency_plan_multi_carr 0x4a0d74)
    under Unicorn with the recovered production values; the resulting
    88-byte payload (wire 91B = 3-byte method header + payload) is pinned in
    nuxel_gnss_rf_transaction.json.  Sent through the same shared-owner
    RPC-30 + 0x8002 envelope path as the receiver-parameter transactions.
    """
    import json
    if not os.path.exists(AUTH_GATE):
        log("RF SEND REFUSED: owner authorization gate absent (%s)" % AUTH_GATE)
        return 1
    if not os.path.exists(MCU_STATE) or not _json(MCU_STATE, {}).get(
            "firmware_loaded"):
        log("RF SEND REFUSED: MCU firmware not loaded")
        return 1
    try:
        with open(RF_TXN_PATH) as fh:
            doc = json.load(fh)
        txns = [doc]
    except (OSError, ValueError, KeyError) as exc:
        log("RF SEND UNAVAILABLE: %s" % exc)
        return 2
    ok, total = _send_wire_transactions(txns, seq, timeout, stop_on_timeout,
                                        "rf")
    log("RF SEND SUMMARY: %d/%d transactions got a correlated application response"
        % (ok, total))
    return 0 if ok else 1


def sat_send(seq: int = 0, timeout: float = 10.0, stop_on_timeout: bool = False) -> int:
    """Send the verified Pike multi-carrier satellite init transaction (SAT 6/6)."""
    import json
    if not os.path.exists(AUTH_GATE):
        log("SAT SEND REFUSED: owner authorization gate absent (%s)" % AUTH_GATE)
        return 1
    if not os.path.exists(MCU_STATE) or not _json(MCU_STATE, {}).get(
            "firmware_loaded"):
        log("SAT SEND REFUSED: MCU firmware not loaded")
        return 1
    try:
        with open(SAT_TXN_PATH) as fh:
            txns = [json.load(fh)]
    except (OSError, ValueError, KeyError) as exc:
        log("SAT SEND UNAVAILABLE: %s" % exc)
        return 2
    ok, total = _send_wire_transactions(txns, seq, timeout, stop_on_timeout,
                                        "sat")
    log("SAT SEND SUMMARY: %d/%d transactions got a correlated application response"
        % (ok, total))
    return 0 if ok else 1


def init_send(seq: int = 0, timeout: float = 10.0, stop_on_timeout: bool = False,
              with_rf: bool = False, with_sat: bool = False,
              with_dr: bool = False) -> int:
    """Send the recovered receiver-parameter transactions through the sole owner.

    Each transaction is one vendor ``GlMeSrdTransaction`` (one ``Complete``):
    the offline-verified 271-record walk splits at Add counts
    [12, 41, 70, 99, 126, 227, 271].  The bridge wraps each wire stream in the
    0x8002 envelope and emits it as an RPC-30 reliable request.  A correlated
    RPC-31 application response is recorded as evidence; a transport ACK alone
    is NOT success.
    """
    import json
    here = os.path.dirname(os.path.abspath(__file__))
    if here not in sys.path:
        sys.path.insert(0, here)
    _owner_dir = "/usr/libexec/nuxel"
    if os.path.isdir(_owner_dir) and _owner_dir not in sys.path:
        sys.path.insert(0, _owner_dir)
    try:
        from nuxel_gnss_transport import SharedOwnerVersionClient
        from nuxel_mcu_owner import firmware_generation, tl_session_generation
    except ImportError as exc:
        log("INIT SEND UNAVAILABLE: %s" % exc)
        return 2
    if not os.path.exists(AUTH_GATE):
        log("INIT SEND REFUSED: owner authorization gate absent (%s)" % AUTH_GATE)
        return 1
    if not os.path.exists(MCU_STATE) or not _json(MCU_STATE, {}).get(
            "firmware_loaded"):
        log("INIT SEND REFUSED: MCU firmware not loaded")
        return 1
    try:
        with open(INIT_TXNS_PATH) as fh:
            doc = json.load(fh)
        txns = doc["transactions"]
    except (OSError, ValueError, KeyError) as exc:
        log("INIT SEND UNAVAILABLE: %s" % exc)
        return 2
    generation = ""
    try:
        generation = tl_session_generation()
    except Exception:
        pass
    client = SharedOwnerVersionClient()
    ok = 0
    # Production order from esw_wait4initasic: receiver parameters, RF
    # frequency plan (GCM 0/0x12), ProgramDRRegisters (GCM 0/0x14), SAT 6/6.
    optional = [
        (with_rf, RF_TXN_PATH, "RF"),
        (with_dr, DR_TXN_PATH, "DR"),
        (with_sat, SAT_TXN_PATH, "SAT"),
    ]
    for enabled, path, label in optional:
        if not enabled:
            continue
        try:
            with open(path) as fh:
                txns = list(txns) + [json.load(fh)]
        except (OSError, ValueError, KeyError) as exc:
            log("INIT SEND: could not load %s transaction: %s" % (label, exc))
    for i, txn in enumerate(txns):
        wire = bytes.fromhex(txn["wire_hex"])
        token = "init-%d-%d-%d" % (seq, i, int(time.time() * 1000))
        result = client.request_init(token=token, seq=(seq + i) & 0xFFFF,
                                     wire=wire, firmware_generation=generation,
                                     timeout=timeout)
        correlated = isinstance(result, dict) and result.get("correlated") is True
        log("INIT TXN %d/%d: n=%s wire=%d -> %s"
            % (i + 1, len(txns), txn.get("n"), len(wire),
               "CORRELATED RESPONSE (msg_id=%s)" % result.get("meif_msg_id")
               if correlated else "no application response (%s)"
               % result.get("error", "none")))
        if correlated:
            ok += 1
            log("  rpc31_hex=%s" % str(result.get("rpc31_hex", ""))[:400])
        elif stop_on_timeout:
            break
    log("INIT SEND SUMMARY: %d/%d transactions got a correlated application response"
        % (ok, len(txns)))
    return 0 if ok else 1


def bri_sweep(seq: int = 0, timeout: float = 6.0) -> int:
    """Isolate the BRI endpoint by varying framing on vendor-exact records.

    Static evidence (hash-matched DTK9 gpsd 50244738...): GlMeSrdAsicinit hands
    its 0xe0-stuffed BRI records straight to ``[this+136].vtable[+40]`` Send via
    the 0x48e330 stuffer, with no MEIF envelope.  gps.xml sets PortName="lhd" and
    gpsd/lhd exchange bytes over named pipes (/.pipe.gpsd_to_lhd), so lhd's
    RpcEngine — not gpsd — decides the wire RPC id.  That id is unproven, so this
    sweep changes exactly one variable per transmission:

      A rpc_id=30 + u16 len prefix   (the OP XXXIX baseline)
      B rpc_id=30, no u16 prefix     (record is the whole RPC payload)
      C rpc_id=None                  (no RPC record header; bare TL payload)
      D/E/F rpc_id=5/46/55 + u16     (downloader-family ids)

    Every variant sends the same vendor record, so any difference in the inbound
    TL traffic is attributable to framing alone.  A pure ACK is recorded as such;
    only a non-ACK RPC payload counts as a reply.
    """
    here = os.path.dirname(os.path.abspath(__file__))
    if here not in sys.path:
        sys.path.insert(0, here)
    _owner_dir = "/usr/libexec/nuxel"
    if os.path.isdir(_owner_dir) and _owner_dir not in sys.path:
        sys.path.insert(0, _owner_dir)
    try:
        from nuxel_gnss_transport import SharedOwnerVersionClient
        from nuxel_mcu_owner import firmware_generation, tl_session_generation
    except ImportError as exc:
        log("BRI SWEEP UNAVAILABLE: %s" % exc)
        return 2
    if not os.path.exists(AUTH_GATE):
        log("BRI SWEEP REFUSED: owner authorization gate absent (%s)" % AUTH_GATE)
        return 1
    if not os.path.exists(MCU_STATE) or not _json(MCU_STATE, {}).get(
            "firmware_loaded"):
        log("BRI SWEEP REFUSED: MCU firmware not loaded")
        return 1
    generation = ""
    try:
        generation = tl_session_generation()
    except Exception:
        pass

    # Vendor-exact records recovered from gpsd .rodata / inline immediates.
    # Bri_RequestDebugSfr (0x489a08), asic family 2/3/4 -> rodata 0x155680 + 0xfc:
    debug_sfr_pike = bytes.fromhex("ff00fd0954 0a00c0fc".replace(" ", ""))
    # Bri_RequestDebugSfr, family 1 (single radio) inline immediates:
    debug_sfr_single = bytes.fromhex("ff00fd1f" "95fc")
    # Second BRI request in the same cluster (rodata 0x155776 + 0xfc):
    sibling_pike = bytes.fromhex("ff00fd05" "55aa00ff" "fc")

    variants = [
        ("A", debug_sfr_pike, 30, True),
        ("B", debug_sfr_pike, 30, False),
        ("C", debug_sfr_pike, None, True),
        ("D", debug_sfr_pike, 5, True),
        ("E", debug_sfr_pike, 46, True),
        ("F", sibling_pike, 30, True),
        ("G", debug_sfr_single, 1, True),
    ]
    client = SharedOwnerVersionClient()
    summary = []
    for tag, rec, rpc_id, prefix in variants:
        token = "bri%s-%d-%d" % (tag, seq, int(time.time() * 1000))
        result = client.request_bri(token=token, seq=seq, records=[rec],
                                   rpc_id=rpc_id, u16_prefix=prefix,
                                   firmware_generation=generation,
                                   timeout=timeout)
        row = {
            "tag": tag,
            "record": rec.hex(),
            "rpc_id": rpc_id,
            "u16_prefix": prefix,
            "ok": bool(result.get("ok")),
            "correlated": bool(result.get("correlated")),
            "error": result.get("error"),
            "rx_len": result.get("nvram_rx_len", 0),
            "rx_hex": result.get("nvram_rx_hex", ""),
        }
        summary.append(row)
        log("BRI %s: %s" % (tag, json.dumps(row, sort_keys=True)))
    replies = [r for r in summary if r["correlated"] or r["rx_len"]]
    log("BRI SWEEP SUMMARY: %d variants, %d with firmware-originated bytes"
        % (len(summary), len(replies)))
    for r in replies:
        log("  reply %s rpc_id=%s rx=%s" % (r["tag"], r["rpc_id"], r["rx_hex"]))
    return 0 if replies else 1


def nvram_send(seq: int = 0, timeout: float = 10.0) -> int:
    """Send the BRI-layer NV-RAM word-7 read (Bri_RequestNvRamWord7) via the owner.

    Records are the 0x48e330 0xe0-stuffed BRI requests in the recovered
    bri_wait4version order (word7 record 1, 0x80 selector word, word7 record 2,
    word7 record 3; NvRamQueryPlan.pike_full).  They are NOT MEIF-wrapped; the
    shared owner carries each as a reliable RPC-30 and captures any
    firmware-originated reply.  The RF subtype is only reported from a genuine
    reply, never guessed.
    """
    here = os.path.dirname(os.path.abspath(__file__))
    if here not in sys.path:
        sys.path.insert(0, here)
    _owner_dir = "/usr/libexec/nuxel"
    if os.path.isdir(_owner_dir) and _owner_dir not in sys.path:
        sys.path.insert(0, _owner_dir)
    try:
        from nuxel_gnss_transport import SharedOwnerVersionClient
        from nuxel_mcu_owner import firmware_generation, tl_session_generation
        from nuxel_rf_subtype import NvRamQueryPlan
    except ImportError as exc:
        log("NVRAM SEND UNAVAILABLE: %s" % exc)
        return 2
    if not os.path.exists(AUTH_GATE):
        log("NVRAM SEND REFUSED: owner authorization gate absent (%s)" % AUTH_GATE)
        return 1
    if not os.path.exists(MCU_STATE) or not _json(MCU_STATE, {}).get(
            "firmware_loaded"):
        log("NVRAM SEND REFUSED: MCU firmware not loaded")
        return 1
    generation = ""
    try:
        generation = tl_session_generation()
    except Exception:
        pass
    records = NvRamQueryPlan.pike_full().serialize()
    token = "nvram-%d-%d" % (seq, int(time.time() * 1000))
    client = SharedOwnerVersionClient()
    result = client.request_nvram(token=token, seq=seq, records=records,
                                  firmware_generation=generation,
                                  timeout=timeout)
    log("NVRAM SEND RESULT: %s" % json.dumps(
        {k: result.get(k) for k in ("ok", "correlated", "error", "nvram_frame",
                                    "nvram_rx_len", "nvram_rx_hex",
                                    "nf_subtype_candidate")}, sort_keys=True))
    ok = isinstance(result, dict) and result.get("correlated") is True
    if not ok:
        log("NVRAM SEND: NO CORRELATED FIRMWARE REPLY (error=%s)"
            % result.get("error", "none"))
        return 1
    cand = result.get("nf_subtype_candidate")
    if cand is not None:
        log("NVRAM SEND: firmware reply subtype candidate=0x%02x" % cand)
    return 0


def dr_send(seq: int = 0, timeout: float = 10.0, stop_on_timeout: bool = False) -> int:
    """Send the verified GCM 0/0x14 ProgramDRRegisters transaction.

    Payload is the vendor-exact four-byte ProgramDRRegisters output recovered
    by executing 0x48ca7c + 0x4a10c0 against the real beyond2lte config graph.
    """
    import json
    if not os.path.exists(AUTH_GATE):
        log("DR SEND REFUSED: owner authorization gate absent (%s)" % AUTH_GATE)
        return 1
    if not os.path.exists(MCU_STATE) or not _json(MCU_STATE, {}).get(
            "firmware_loaded"):
        log("DR SEND REFUSED: MCU firmware not loaded")
        return 1
    try:
        with open(DR_TXN_PATH) as fh:
            doc = json.load(fh)
        txns = [doc]
    except (OSError, ValueError, KeyError) as exc:
        log("DR SEND UNAVAILABLE: %s" % exc)
        return 2
    ok, total = _send_wire_transactions(txns, seq, timeout, stop_on_timeout, "dr")
    return 0 if ok == total else 1


# --------------------------------------------------------------------------- #
# Live acquisition (explicitly authorized, fail closed)
# --------------------------------------------------------------------------- #
def acquire(duration: float, capture_dir: str) -> int:
    """Explicitly-authorized acquisition.  Fail closed on any unmet gate."""
    log("=== NUXEL GNSS LIVE ACQUISITION (authorized mode) ===")

    # Gate 1: authorization marker must exist and be owner-created.
    if not os.path.exists(AUTH_GATE):
        log("ACQUISITION AUTHORIZED: NO (gate absent)")
        log("RESULT: FAIL-CLOSED (authorization gate absent)")
        return 1
    log("ACQUISITION AUTHORIZED: YES")

    # Gate 2: firmware loaded + rail on.
    state = _json(MCU_STATE, {})
    if not state.get("firmware_loaded"):
        log("MCU FIRMWARE: NOT LOADED")
        log("RESULT: FAIL-CLOSED (firmware not ready)")
        return 1
    log("MCU FIRMWARE: LOADED")

    # Gate 3: single ttyBCM owner (the shared bridge).
    # (Exclusive ownership is enforced by the supervisor; this runner never
    #  opens /dev/ttyBCM itself — it coordinates through the shared-owner
    #  bridge, which is the single authority.)
    log("SHARED OWNERSHIP: not qualified by this preparation runner")

    # Gate 4: bounded duration.
    if not math.isfinite(duration) or duration <= 0 or duration > 600:
        log("ACQUISITION DURATION: INVALID (%s)" % duration)
        log("RESULT: FAIL-CLOSED (bounded duration 1..600s required)")
        return 1
    log("ACQUISITION DURATION: %.1fs" % duration)

    # Do not advertise readiness or create a misleading capture manifest.
    # The complete verified transaction and shared-owner acquisition loop are
    # still missing. Authorization alone cannot make this mode operational.
    log("RESULT: FAIL-CLOSED (complete production transaction and acquisition loop unavailable)")
    return 2


# Compatibility for existing callers; placement is never an acceptance gate.
outdoor = acquire

# --------------------------------------------------------------------------- #
# RPC endpoint-mapping probe sweep (OP XL)
# --------------------------------------------------------------------------- #

PROBE_EVIDENCE_DIR = "/var/lib/nuxel/evidence/opxl"


def _parse_id_spec(spec):
    """Parse '0-63', '1,5,9' or mixed into a bounded list of RPC ids."""
    ids = []
    for part in str(spec).split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            lo_s, hi_s = part.split("-", 1)
            lo, hi = int(lo_s, 0), int(hi_s, 0)
            if lo > hi:
                lo, hi = hi, lo
            ids.extend(range(lo, min(hi, lo + 255) + 1))
        else:
            ids.append(int(part, 0))
    return [i for i in ids if 0 <= i <= 0x7FFF][:512]


def rpc_probe(ids_spec, payload_hex="", wait=3.0, u16_prefix=False):
    """Map which RPC ids the running firmware application answers.

    Each id is sent as one bare reliable RPC record through the sole shared
    owner.  The bridge collects every non-sensor reply inside a bounded window;
    spontaneous RPC-24 notifications are carried too and flagged offline by
    their repeating id/period, never silently merged into a request reply.
    """
    _owner_dir = "/usr/libexec/nuxel"
    if os.path.isdir(_owner_dir) and _owner_dir not in sys.path:
        sys.path.insert(0, _owner_dir)
    try:
        from nuxel_gnss_transport import SharedOwnerVersionClient
        from nuxel_mcu_owner import firmware_generation, tl_session_generation
    except ImportError as exc:
        log("RPC PROBE UNAVAILABLE: %s" % exc)
        return 2
    if not os.path.exists(AUTH_GATE):
        log("RPC PROBE REFUSED: owner authorization gate absent (%s)"
            % AUTH_GATE)
        return 1
    if not os.path.exists(MCU_STATE) or not _json(MCU_STATE, {}).get(
            "firmware_loaded"):
        log("RPC PROBE REFUSED: MCU firmware not loaded")
        return 1
    ids = _parse_id_spec(ids_spec)
    if not ids:
        log("RPC PROBE REFUSED: empty id spec %r" % (ids_spec,))
        return 2
    try:
        payload = bytes.fromhex(payload_hex) if payload_hex else b""
    except ValueError:
        log("RPC PROBE REFUSED: payload_hex invalid")
        return 2
    generation = ""
    try:
        generation = tl_session_generation()
    except Exception:
        pass
    client = SharedOwnerVersionClient()
    rows = []
    correlated = 0
    for rid in ids:
        token = "probe-%d-%d" % (rid, int(time.time() * 1000))
        result = client.request_probe(token=token, rpc_id=rid,
                                      payload=payload, wait=wait,
                                      u16_prefix=bool(u16_prefix),
                                      firmware_generation=generation)
        row = {"rpc_id": rid}
        replies = result.get("replies") or []
        app_replies = [r for r in replies if r.get("rpc_id") != 0x18]
        rpc24_count = len(replies) - len(app_replies)
        row["replies_observed"] = len(replies)
        row["app_reply_count"] = len(app_replies)
        row["rpc24_count"] = rpc24_count
        summary = ", ".join("rpc-%d(%dB@%dms)" % (r.get("rpc_id"),
                                                 r.get("n", 0),
                                                 r.get("dt_ms", -1))
                            for r in replies) or "(none)"
        if result.get("correlated"):
            correlated += 1
            row["replies"] = replies
            log("PROBE rpc-%d -> CORRELATED (%d app replies, %d rpc-24): %s"
                % (rid, len(app_replies), rpc24_count, summary))
        else:
            # Never report "no reply" when the window actually collected
            # records; distinguish autonomous RPC-24 diagnostics from a true
            # empty window.
            if replies:
                row["error"] = ("uncorrelated: %d app replies, %d rpc-24"
                                % (len(app_replies), rpc24_count))
                log("PROBE rpc-%d -> UNCORRELATED (%s)" % (rid, summary))
            else:
                row["error"] = result.get("error") or "no reply in window"
                log("PROBE rpc-%d -> no reply in window%s"
                    % (rid, (" (%d rpc-24 only)" % rpc24_count)
                       if rpc24_count else ""))
        rows.append(row)
    out_path = os.path.join(PROBE_EVIDENCE_DIR,
                            "rpc-sweep-%d.json" % int(time.time()))
    try:
        os.makedirs(PROBE_EVIDENCE_DIR, exist_ok=True)
        with open(out_path, "w") as fh:
            json.dump({"boot_probe": True, "ids": ids,
                       "payload_hex": payload.hex(), "wait": wait,
                       "correlated_count": correlated,
                       "rows": rows}, fh, indent=1)
        log("RPC PROBE evidence written to %s" % out_path)
    except OSError as exc:
        log("RPC PROBE evidence write failed: %s" % exc)
    log("RPC PROBE SUMMARY: %d/%d ids produced replies" % (correlated, len(ids)))
    return 0 if correlated else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(
        prog="nuxel-gnss-runner",
        description="Native GNSS live qualification runner (read-only / dry-run / "
                    "explicitly-authorized acquisition).")
    ap.add_argument("--preflight", action="store_true",
                    help="read-only handset inspection")
    ap.add_argument("--dry-run", action="store_true",
                    help="offline transaction assembly (never transmits)")
    ap.add_argument("--acquire", "--outdoor", dest="acquire", action="store_true",
                    help="explicitly-authorized acquisition (fail closed)")
    ap.add_argument("--version-query", action="store_true",
                    help="send one gated RPC-30 application version query through the sole owner")
    ap.add_argument("--init-send", action="store_true",
                    help="send the recovered receiver-parameter init transactions through the sole owner")
    ap.add_argument("--with-rf", action="store_true",
                    help="with --init-send: append the verified multi-carrier RF frequency plan transaction")
    ap.add_argument("--rf-send", action="store_true",
                    help="send the verified multi-carrier RF frequency-plan transaction (GCM 0/0x12)")
    ap.add_argument("--with-dr", action="store_true",
                    help="with --init-send: append the verified ProgramDRRegisters transaction (GCM 0/0x14)")
    ap.add_argument("--dr-send", action="store_true",
                    help="send the verified ProgramDRRegisters transaction (GCM 0/0x14)")
    ap.add_argument("--with-sat", action="store_true",
                    help="with --init-send: append the verified Pike SAT init transaction (SAT 6/6)")
    ap.add_argument("--sat-send", action="store_true",
                    help="send the verified Pike satellite-init transaction (SAT 6/6)")
    ap.add_argument("--bri-sweep", action="store_true",
                    help="vary BRI framing (RPC id / u16 prefix / bare payload) "
                         "on vendor-exact records to isolate the endpoint")
    ap.add_argument("--nvram-send", action="store_true",
                    help="send the BRI-layer NV-RAM word-7 read via the sole owner")
    ap.add_argument("--rpc-probe", action="store_true",
                    help="map which RPC ids the running firmware answers "
                         "(bare reliable records through the sole owner)")
    ap.add_argument("--probe-ids", default="0-63",
                    help="comma/range id spec for --rpc-probe (default 0-63)")
    ap.add_argument("--probe-u16", dest="probe_no_u16", action="store_false",
                    default=True,
                    help=("add the vendor u16 length prefix to a probe record; "
                          "UNSAFE with an empty payload: drives the MCU "
                          "rpc_engine.cpp:222 assertion (XLIX)"))
    ap.add_argument("--probe-no-u16", action="store_true",
                    help="emit the bare {RpcId,RpcLen,payload} record without "
                         "the vendor u16 length prefix (matches lhd AddRpc)")
    ap.add_argument("--probe-payload", default="",
                    help="optional hex payload inside each probe record")
    ap.add_argument("--probe-wait", type=float, default=3.0,
                    help="per-probe reply collection window seconds (<=10)")
    ap.add_argument("--seq", type=int, default=0,
                    help="RPC/MEIF sequence for --version-query")
    ap.add_argument("--duration", type=float, default=60.0,
                    help="bounded acquisition duration seconds (acquisition only)")
    ap.add_argument("--capture-dir", default="/run/nuxel/gnss-capture",
                    help="capture directory (acquisition only)")
    args = ap.parse_args(argv)

    selected = [m for m in ("preflight", "dry_run", "acquire", "version_query",
                            "init_send", "rf_send", "dr_send", "sat_send",
                            "bri_sweep", "nvram_send", "rpc_probe")
                if getattr(args, m)]
    if len(selected) != 1:
        ap.print_help()
        log("ERROR: choose exactly one of --preflight, --dry-run, --acquire, "
        "--version-query")
        return 2

    if args.preflight:
        return preflight()
    if args.dry_run:
        return dry_run()
    if args.acquire:
        return acquire(args.duration, args.capture_dir)
    if args.version_query:
        return version_query(args.seq)
    if args.init_send:
        return init_send(args.seq, args.duration, with_rf=args.with_rf,
                         with_dr=args.with_dr, with_sat=args.with_sat)
    if args.rf_send:
        return rf_send(args.seq, args.duration)
    if args.dr_send:
        return dr_send(args.seq, args.duration)
    if args.sat_send:
        return sat_send(args.seq, args.duration)
    if args.bri_sweep:
        return bri_sweep(args.seq, min(args.duration, 8.0))
    if args.nvram_send:
        return nvram_send(args.seq, args.duration)
    if args.rpc_probe:
        return rpc_probe(args.probe_ids, args.probe_payload,
                         min(max(args.probe_wait, 0.5), 10.0),
                         u16_prefix=not args.probe_no_u16)
    return 2


if __name__ == "__main__":
    sys.exit(main())
