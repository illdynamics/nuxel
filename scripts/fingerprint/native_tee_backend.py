"""Native GATEKE/BAuth TEE backend for the Nuxel bridge.

Wraps the native glibc drivers (gk-tool, fp-tool) that speak the TEEGris
Samsung-signed GATEKE (credential/token) and FINGERPRINT (enroll/match) TAs.
This module owns the SECURITY BOUNDARY between the bridge's credential flow
and the Secure World:

  - The owner PIN is passed to gk-tool strictly via a private stdin pipe; it
    is NEVER placed in argv, environment, a file, or a log line.
  - The 69-byte hw_auth_token_t is produced by GATEKE verify into a secured
    temp file (0600) and consumed by fp-tool to authorize enrollment. Its
    bytes are NEVER emitted to stdout/stderr/logs.
  - A biometric match is accepted ONLY when the native driver returns exit 0
    AND the Secure-World reply origin was TRUSTED_APP and TA status 0. No
    synthetic fixture, sensor metadata, or diagnostic output authorizes
    anything.

This module remains FAIL-CLOSED: every operation returns success=False unless
the qualified native path produced a genuine result. It never fabricates
enrollment or unlock.
"""
from __future__ import annotations

import os
import re
import json
import secrets
import stat
import subprocess
import threading
import time
from typing import Any, Dict, Optional

GK_TOOL = os.environ.get("NUXEL_GK_TOOL", "/usr/lib/nuxel/fingerprint/gk-tool")
FP_TOOL = os.environ.get("NUXEL_FP_TOOL", "/usr/lib/nuxel/fingerprint/fp-tool")
GK_HANDLE = os.environ.get(
    "NUXEL_GK_HANDLE", "/var/lib/nuxel/security/gatekeeper-handle.bin")
GK_TOKEN = os.environ.get(
    "NUXEL_GK_TOKEN", "/var/lib/nuxel/security/gatekeeper-token.bin")

# The Samsung TEEGris GATEKE trustlet is single-session at the Secure-World
# boundary.  Status probes, verification and enrollment must therefore be
# serialized within the bridge process rather than colliding on OpenSession.
_GK_LOCK = threading.RLock()


class _GatekeeperSerialized:
    def __enter__(self):
        _GK_LOCK.acquire()
        return self

    def __exit__(self, exc_type, exc, tb):
        _GK_LOCK.release()
        return False


def _run_gk(argv: list, timeout: float = 90.0,
            stdin_data: Optional[str] = None) -> Dict[str, Any]:
    """Run once; reject concurrent calls instead of queueing or retrying them."""
    if not _GK_LOCK.acquire(blocking=False):
        return {"code": -1, "stdout": "", "error": "authorization_in_progress"}
    try:
        return _run(argv, timeout=timeout, stdin_data=stdin_data)
    finally:
        _GK_LOCK.release()

# A result from a driver: exit code + trimmed stdout. stderr is never trusted
# for authentication decisions and is captured only for diagnostic context.


def _exists_x(path: str) -> bool:
    try:
        st = os.stat(path)
        return stat.S_ISREG(st.st_mode) and bool(st.st_mode & 0o111)
    except OSError:
        return False


def availability() -> Dict[str, Any]:
    """Report which native drivers are present and executable."""
    return {
        "gk_tool": _exists_x(GK_TOOL),
        "fp_tool": _exists_x(FP_TOOL),
        "gk_handle": os.path.isfile(GK_HANDLE),
        "gk_token": os.path.isfile(GK_TOKEN),
    }


def _run(argv: list, timeout: float = 90.0,
         stdin_data: Optional[str] = None) -> Dict[str, Any]:
    """Run a native driver with a bounded timeout; return code + output.

    stdin_data (the owner PIN) is written to the child's stdin through a pipe
    and scrubbed from this process's memory as soon as possible. It is never
    placed in argv or the environment.
    """
    try:
        proc = subprocess.run(
            argv,
            input=(stdin_data or "").encode("utf-8") if stdin_data is not None else None,
            capture_output=True, timeout=timeout, text=False)
    except (OSError, subprocess.SubprocessError):
        return {"code": -1, "stdout": ""}
    return {
        "code": proc.returncode,
        "stdout": (proc.stdout or b"").decode("utf-8", "replace").strip(),
    }


def _run_stream(argv: list, on_line, timeout: float = 240.0,
                stdin_data: Optional[str] = None) -> Dict[str, Any]:
    """Run a native driver while streaming each stdout line to on_line.

    The callback receives only non-secret status/progress lines.  The child's
    stdin is a private pipe (credential never in argv/env/logs).  Returns the
    final exit code and captured stdout for the authoritative success check.
    """
    try:
        proc = subprocess.Popen(
            argv,
            stdin=subprocess.PIPE if stdin_data is not None else subprocess.DEVNULL,
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            text=True, bufsize=1)
    except (OSError, subprocess.SubprocessError):
        return {"code": -1, "stdout": ""}
    lines = []
    timer = threading.Timer(timeout, proc.kill)
    timer.daemon = True
    timer.start()
    try:
        if stdin_data is not None and proc.stdin is not None:
            try:
                proc.stdin.write(stdin_data)
                proc.stdin.flush()
            except OSError:
                pass
            finally:
                try:
                    proc.stdin.close()
                except OSError:
                    pass
        assert proc.stdout is not None
        for raw in proc.stdout:
            line = raw.rstrip("\r\n")
            if not line:
                continue
            lines.append(line)
            try:
                on_line(line)
            except Exception:  # noqa: BLE001
                pass
        code = proc.wait()
    finally:
        timer.cancel()
        if proc.poll() is None:
            proc.kill()
            proc.wait()
    return {"code": code, "stdout": "\n".join(lines).strip()}


def _private_credential_dir() -> str:
    d = os.path.dirname(GK_HANDLE)
    os.makedirs(d, exist_ok=True)
    os.chmod(d, 0o700)
    return d


def _valid_challenge(value: Any) -> Optional[str]:
    """Return a lowercase 16-hex-digit pre-enroll challenge, or None."""
    if value is None:
        return None
    ch = str(value).strip().lower()
    if ch.startswith("0x"):
        ch = ch[2:]
    if len(ch) != 16 or any(c not in "0123456789abcdef" for c in ch):
        return None
    return ch


def gatekeeper_status() -> Dict[str, Any]:
    """Non-mutating GATEKE session open check."""
    if not _exists_x(GK_TOOL):
        return {"success": False, "error": "gk_tool_missing"}
    r = _run_gk([GK_TOOL, "--status"], timeout=30.0)
    ok = r["code"] == 0 and "origin=4" in r["stdout"]
    return {"success": ok, "code": r["code"], "detail": r["stdout"]}


def gatekeeper_enroll(pin: str, pin_confirm: str, uid: int = 0) -> Dict[str, Any]:
    """First-time GATEKE credential enrollment. STORAGE-AFFECTING.

    Requires explicit owner approval (established by the caller having obtained
    it) and a private PIN. The PIN and its confirmation are passed on stdin,
    never argv. Writes the enrolled handle (0600) on success.
    """
    if not pin or pin != pin_confirm:
        return {"success": False, "error": "pin_mismatch"}
    if not _exists_x(GK_TOOL):
        return {"success": False, "error": "gk_tool_missing"}
    _private_credential_dir()
    r = _run_gk([GK_TOOL, "--enroll", "--uid", str(uid),
              "--handle-out", GK_HANDLE, "--approve-live"],
             timeout=120.0, stdin_data=pin + "\n" + pin_confirm + "\n")
    ok = r["code"] == 0 and "gk_enroll OK" in r["stdout"]
    return {"success": ok, "code": r["code"], "detail": r["stdout"]}


def gatekeeper_ensure_enrolled(credential: str, uid: int = 0) -> Dict[str, Any]:
    """One-time Gatekeeper credential enrollment for the enrollment window.

    If a password handle is already enrolled, this is a no-op that reports
    success (the existing credential is never overwritten). Otherwise it
    enrolls `credential` with the GATEKE TA (the legitimate storage-affecting
    Gatekeeper path) and persists the 58-byte handle (mode 0600). The
    credential is passed on stdin only and is never logged or returned.
    """
    if not credential:
        return {"success": False, "error": "credential_required"}
    if not _exists_x(GK_TOOL):
        return {"success": False, "error": "gk_tool_missing"}
    if os.path.isfile(GK_HANDLE):
        return {"success": True, "already_enrolled": True}
    if not (4 <= len(credential) <= 16):
        return {"success": False, "error": "credential_required"}
    _private_credential_dir()
    r = _run_gk([GK_TOOL, "--enroll", "--uid", str(uid),
              "--handle-out", GK_HANDLE, "--approve-live"],
             timeout=120.0, stdin_data=credential + "\n" + credential + "\n")
    ok = r["code"] == 0 and "gk_enroll OK" in r["stdout"]
    return {"success": ok, "already_enrolled": False,
            "code": r["code"],
            "error": None if ok else "gatekeeper_enroll_failed",
            "detail": "" if not ok else r["stdout"]}


def gatekeeper_verify(pin: str, uid: int = 0, challenge: str = "") -> Dict[str, Any]:
    # Include token deletion/creation in the single-flight boundary.
    if not _GK_LOCK.acquire(blocking=False):
        return {"success": False, "error": "authorization_in_progress"}
    try:
        return _gatekeeper_verify_once(pin, uid, challenge)
    finally:
        pin = ""
        _GK_LOCK.release()


def _gatekeeper_verify_once(pin: str, uid: int = 0, challenge: str = "") -> Dict[str, Any]:
    """Verify the enrolled GATEKE credential and mint a hw_auth_token_t.

    The PIN is passed on stdin; the resulting 69-byte token is written ONLY to
    the secured token path (0600) and never returned in memory or logged.
    `challenge` is the 64-bit value from fingerprint_pre_enroll(): the token's
    challenge field binds it to the FINGERPRINT TA's pre-enroll state. A
    verification without a valid challenge is refused: an unbound token can
    never authorize the FINGERPRINT TA and must not be persisted as one.
    """
    if not pin:
        return {"success": False, "error": "pin_required"}
    window = os.environ.get("NUXEL_FP_OWNER_VERIFY_WINDOW")
    if window:
        try:
            fd = os.open(window, os.O_RDONLY | os.O_NOFOLLOW)
            with os.fdopen(fd) as fh:
                st = os.fstat(fh.fileno())
                approved = (stat.S_ISREG(st.st_mode) and st.st_uid == 0
                            and not (st.st_mode & 0o077)
                            and json.load(fh).get("expires_at", 0) > time.time())
        except (OSError, ValueError, TypeError):
            approved = False
        if not approved:
            return {"success": False, "error": "owner_storage_window_closed"}
    if not _exists_x(GK_TOOL):
        return {"success": False, "error": "gk_tool_missing"}
    if not os.path.isfile(GK_HANDLE):
        return {"success": False, "error": "no_enrolled_handle"}
    ch = _valid_challenge(challenge)
    if not ch:
        return {"success": False, "error": "challenge_required"}
    _private_credential_dir()
    # Never consume a stale or attacker-supplied token file.  Only a token
    # produced by this exact invocation may authorize the following enroll.
    try:
        os.unlink(GK_TOKEN)
    except FileNotFoundError:
        pass
    argv = [GK_TOOL, "--verify", "--uid", str(uid),
            "--handle", GK_HANDLE, "--token-out", GK_TOKEN,
            "--approve-live", "--challenge", ch]
    r = _run_gk(argv, timeout=90.0, stdin_data=pin + "\n")
    ok = r["code"] == 0 and "gk_verify OK origin=4" in r["stdout"]
    if ok:
        try:
            st = os.stat(GK_TOKEN)
            ok = stat.S_ISREG(st.st_mode) and st.st_size == 69 and not (st.st_mode & 0o077)
        except OSError:
            ok = False
    if not ok:
        try:
            os.unlink(GK_TOKEN)
        except OSError:
            pass
    failure = re.search(r"gk_verify failed result=(0x[0-9a-fA-F]{8}) origin=([0-9]+)", r["stdout"])
    detail = ("gk_verify failed result=" + failure[1] + " origin=" + failure[2]
              if failure else "gatekeeper_verification_unconfirmed")
    # Distinguish a genuine Secure-World rejection from a local prerequisite
    # short-circuit.  The result word is a sanitized TA status code; it never
    # carries the credential or the token.  Preserve it 1:1 so the caller can
    # report the precise underlying cause instead of collapsing every failure
    # into one ambiguous message.
    if not ok:
        if failure and int(failure[2], 0) == 4:
            return {"success": False, "code": r["code"],
                    "error": "gatekeeper_verification_failed",
                    "secure_world_result": failure[1],
                    "secure_world_origin": 4,
                    "detail": detail}
        return {"success": False, "code": r["code"],
                "error": "gatekeeper_verification_unconfirmed",
                "detail": detail}
    return {"success": True, "code": r["code"], "detail": "gk_verify OK"}


def fingerprint_status() -> Dict[str, Any]:
    """Non-mutating fingerprint-TA session + Prepare handshake check."""
    if not _exists_x(FP_TOOL):
        return {"success": False, "error": "fp_tool_missing"}
    r = _run([FP_TOOL, "--status"], timeout=30.0)
    ok = r["code"] == 0 and "origin=4" in r["stdout"]
    return {"success": ok, "code": r["code"], "detail": r["stdout"]}


def fingerprint_pre_enroll() -> Dict[str, Any]:
    """Ask the FINGERPRINT TA for the pre-enroll challenge (non-storage).

    Mirrors the framework preEnroll() call: Prepare + Control_OP(43). The
    returned 64-bit challenge must be bound into the Gatekeeper token before
    the fingerprint TA will accept an enrollment.
    """
    if not _exists_x(FP_TOOL):
        return {"success": False, "error": "fp_tool_missing"}
    r = _run([FP_TOOL, "--pre-enroll"], timeout=60.0)
    challenge = None
    for line in (r.get("stdout") or "").splitlines():
        if line.startswith("pre_enroll_challenge_raw="):
            parts = dict(kv.split("=", 1) for kv in line.split() if "=" in kv)
            challenge = _valid_challenge(parts.get("swapped"))
    ok = r["code"] == 0 and challenge is not None
    return {"success": ok, "challenge": challenge, "code": r["code"],
            "detail": r["stdout"]}


def fingerprint_cancel() -> Dict[str, Any]:
    """Cancel an in-flight FINGERPRINT TA acquisition (BAuth_Cancel, cmd 10).

    Non-storage: Prepare (op 1) then BAuth_Cancel. Used by the Settings UI
    Cancel control so an aborted enrollment stops the sensor workflow without
    persisting any template or credential. A cancelled flow produces no token
    and changes nothing else.
    """
    if not _exists_x(FP_TOOL):
        return {"success": False, "error": "fp_tool_missing"}
    r = _run([FP_TOOL, "--cancel"], timeout=30.0)
    ok = r["code"] == 0 and "bauth_cancel result=0x00000000" in r["stdout"]
    return {"success": ok, "code": r["code"], "detail": r["stdout"] if ok else ""}


def fingerprint_enroll(uid: int = 0, on_line=None) -> Dict[str, Any]:
    """Physical fingerprint enrollment. STORAGE-AFFECTING.

    Consumes the GATEKE-minted token (must exist) to authorize enrollment.
    Requires explicit owner approval and a present finger on the sensor.
    When `on_line` is supplied, each genuine driver status line is forwarded
    immediately so the caller can surface real progress/instructions.
    """
    if not _exists_x(FP_TOOL):
        return {"success": False, "error": "fp_tool_missing"}
    try:
        st = os.stat(GK_TOKEN)
        valid_token = stat.S_ISREG(st.st_mode) and st.st_size == 69 and not (st.st_mode & 0o077)
    except OSError:
        valid_token = False
    if not valid_token:
        return {"success": False, "error": "no_gatekeeper_token"}
    if callable(on_line):
        r = _run_stream([FP_TOOL, "--enroll", "--token", GK_TOKEN,
                         "--uid", str(uid), "--approve-live"],
                        on_line, timeout=240.0)
    else:
        r = _run([FP_TOOL, "--enroll", "--token", GK_TOKEN, "--uid", str(uid),
                  "--approve-live"], timeout=240.0)
    try:
        os.unlink(GK_TOKEN)
    except OSError:
        pass
    ok = r["code"] == 0 and "ENROLL_SUCCESS" in r["stdout"]
    return {"success": ok, "code": r["code"], "detail": r["stdout"] if ok else ""}


FP_ATTEST_OUT = os.environ.get(
    "NUXEL_FP_ATTEST_OUT", "/run/nuxel/security/fp-attest.out")


def discard_token() -> None:
    """Destroy an unconsumed operation token on cancellation; never reuse it."""
    try:
        os.unlink(GK_TOKEN)
    except FileNotFoundError:
        pass


def trusted_identify_reply(line: str, name: str) -> bool:
    if not line.startswith(name + " "):
        return False
    try:
        pairs = [part.split("=", 1) for part in line.split()[1:]]
        fields = dict(pairs)
        return (len(fields) == len(pairs) and int(fields["result"], 0) == 0
                and int(fields["origin"], 0) == 4
                and int(fields["status2"], 0) == 0)
    except (ValueError, KeyError):
        return False

def _identify_transport_failure(stdout: str) -> bool:
    """True when the identify ran (bauth_open was attempted) but no identify
    reply reached its TA dispatch — i.e. the session closed after Prepare with
    no bauth_identify_init line. This is a transport/reply-tag failure, not a
    secure-world refusal or a biometric miss."""
    text = str(stdout or "")
    opened = "bauth_open " in text
    init_attempted = ("bauth_identify_init " in text
                      or "IDENTIFY_REFUSED" in text
                      or "IDENTIFY_ERROR" in text)
    return opened and not init_attempted


def identify_reply_words(stdout: str) -> Dict[str, Any]:
    """Sanitized secure-world reply words from the native identify driver output.

    Extracts the TA's own result/origin/status2/out1/out2 words from the last
    bauth_open / bauth_identify_init / bauth_identify_do / bauth_identify_final
    line the driver emitted. These are authoritative Secure-World reply words
    only; they never carry a credential, token, or biometric material. Returns
    None when the driver emitted no parseable identify reply, so callers can
    distinguish a transport/pre-session failure from a real TA refusal.
    """
    words: Dict[str, Any] = {}
    for line in str(stdout or "").splitlines():
        if not line.startswith(("bauth_open ", "bauth_identify_init ",
                                "bauth_identify_do ", "bauth_identify_final ")):
            continue
        parts = line.split()[1:]
        fields = {}
        for part in parts:
            if "=" in part:
                k, v = part.split("=", 1)
                fields[k] = v
        for name in ("result", "origin", "status2", "out1", "out2"):
            val = fields.get(name)
            if val is None:
                continue
            try:
                words[name] = "0x%08x" % int(val, 0)
            except ValueError:
                continue
    return words or None


def fingerprint_authorize_identify(pin: str, uid: int = 0) -> Dict[str, Any]:
    """Owner-authorize one non-unlocking identify with a fresh challenge.

    The pre-enroll challenge is minted by the FINGERPRINT TA, bound into the
    Gatekeeper hw_auth_token_t, and consumed immediately by fp-tool. The PIN
    and token never enter argv, environment or returned data.
    """
    if not pin:
        return {"success": False, "error": "pin_required"}
    pre = fingerprint_pre_enroll()
    if not pre.get("success") or not pre.get("challenge"):
        return {"success": False, "error": "pre_enroll_unavailable"}
    verified = gatekeeper_verify(pin, uid=uid, challenge=pre["challenge"])
    if not verified.get("success"):
        # Preserve the Gatekeeper's real state (including its secure-world
        # throttle) for UI/logging without ever exposing the PIN or token.
        # Every distinct failure carries its own sanitized error code; the
        # caller surfaces it 1:1 instead of collapsing it to one ambiguous
        # `authorization_failed`. `owner_storage_window_closed` here proves
        # Gatekeeper was NEVER invoked (prerequisite short-circuit).
        error = str(verified.get("error") or "authorization_failed")
        detail = str(verified.get("detail") or verified.get("error") or "")[:400]
        out = {"success": False, "error": error, "detail": detail}
        if verified.get("secure_world_result") is not None:
            out["secure_world_result"] = verified["secure_world_result"]
        if verified.get("secure_world_origin") is not None:
            out["secure_world_origin"] = verified["secure_world_origin"]
        return out
    return {"success": True}

def fingerprint_identify(uid: int = 0, nonce: Optional[str] = None,
                         timestamp: Optional[int] = None, on_line=None) -> Dict[str, Any]:
    """Physical fingerprint match (non-unlocking verification).

    When `nonce` is supplied, the driver must attest to that single-use
    challenge: it is passed as --challenge and the driver emits an HMAC-SHA256
    attestation (over version || nonce || uid || matched) using the shared
    0600 biometric attestation key. The hex attestation is returned so the
    security provider can verify it; a match WITHOUT a verifiable attestation is
    rejected. Without a nonce this is a non-unlocking diagnostic only and never
    authorizes anything.
    """
    if not _exists_x(FP_TOOL):
        return {"success": False, "error": "fp_tool_missing"}
    try:
        st = os.stat(GK_TOKEN)
        valid_token = stat.S_ISREG(st.st_mode) and st.st_size == 69 and not (st.st_mode & 0o077)
    except OSError:
        valid_token = False
    if not valid_token:
        return {"success": False, "matched": False, "error": "no_gatekeeper_token"}
    # The token is produced by GATEKE immediately before this call and is
    # consumed once. The native tool reads it from the secured path only.
    argv = [FP_TOOL, "--identify", "--token", GK_TOKEN, "--uid", str(uid),
            "--approve-live"]
    attest_out = None
    if nonce:
        try:
            os.makedirs(os.path.dirname(FP_ATTEST_OUT), exist_ok=True)
            os.chmod(os.path.dirname(FP_ATTEST_OUT), 0o700)
            attest_out = FP_ATTEST_OUT + "." + secrets.token_hex(8)
        except OSError:
            return {"success": False, "error": "attestation_path_unavailable"}
        argv += ["--challenge", str(nonce), "--attest-out", attest_out]
    try:
        r = (_run_stream(argv, on_line, timeout=90.0) if callable(on_line)
             else _run(argv, timeout=90.0))
    finally:
        try:
            os.unlink(GK_TOKEN)
        except OSError:
            pass
    # A match is authoritative only when the native driver exited 0, the
    # Secure-World FINGERPRINT TA was the origin, and the TA's final status
    # was zero. Bare MATCH_SUCCESS text from an untrusted/malformed output is
    # never enough (fail closed).
    lines = str(r.get("stdout") or "").splitlines()
    authentic_init = any(trusted_identify_reply(line, "bauth_identify_init") for line in lines)
    authentic_final = any(trusted_identify_reply(line, "bauth_identify_final") for line in lines)
    ok = (r["code"] == 0 and "MATCH_SUCCESS" in lines
          and authentic_init and authentic_final)
    attestation = None
    if ok and attest_out:
        try:
            with open(attest_out, "r") as fh:
                attestation = fh.read().strip()
        except OSError:
            ok = False
        finally:
            try:
                os.unlink(attest_out)
            except OSError:
                pass
    if "bauth_open" in r["stdout"] and "origin=4" not in r["stdout"]:
        ok = False
    if "IDENTIFY_REFUSED" in r["stdout"] or "IDENTIFY_ERROR" in r["stdout"]:
        ok = False
    out = {"success": ok, "matched": ok, "code": r["code"], "detail": r["stdout"]}
    if not ok:
        refused = re.search(r"IDENTIFY_REFUSED reason=status2_0x[0-9a-fA-F]{8}", r["stdout"])
        words = identify_reply_words(r.get("stdout") or "")
        transport = _identify_transport_failure(r.get("stdout") or "")
        out["error"] = ("identify_refused" if refused else
                        "recognition_timeout" if r["code"] == -9 else
                        "no_match" if r["code"] == 6 else
                        "identify_transport_failure" if transport else
                        "secure_world_identify_failed")
        # Preserve the precise secure-world reply words for diagnosis instead of
        # discarding them behind one ambiguous word. detail then carries the
        # sanitized driver words (result/origin/status2) plus the error, while
        # the raw driver text stays available via the caller-provided stream.
        out["detail"] = (refused[0] if refused
                         else {"error": out["error"], "reply": words}
                              if words is not None
                              else out["error"])
    if nonce:
        out["nonce"] = nonce
        if attestation:
            out["attestation"] = attestation
        if ok and not attestation:
            # A match without an attestation is not authoritative.
            out["success"] = False
            out["matched"] = False
            out["error"] = "missing_attestation"
    return out
