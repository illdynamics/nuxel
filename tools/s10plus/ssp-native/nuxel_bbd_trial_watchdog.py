#!/usr/bin/env python3
"""Bounded local trial supervisor. NOT an independent recovery authority.

The caller must separately qualify systemd/cgroup containment and independent
on-device cleanup for supervisor SIGKILL, kernel failure, or SSH loss. All
GNSS/SSP owners must be excluded before use. No firmware operation is started
unless the operator has explicitly authorized the specific command.

An ownership lease file (NUXEL_TRIAL_LEASE) is written atomically before the
rail is energized and removed after the rail is restored. The independent
systemd ExecStopPost guardian (nuxel_bbd_trial_guard.sh) only restores the rail
when a valid lease is present, so a preflight refusal (initial rail nonzero) or
a crash before claim never causes another owner's rail to be altered.
"""
import fcntl
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import time

DEFAULT_RAIL = "/sys/devices/virtual/sec/gps/GPS_PWR_EN/value"
CLEANUP_FAILED = 74
CANCELLED = 70
GRACE = 0.5
POLL = 0.025


def log(message):
    print("watchdog: " + message, file=sys.stderr, flush=True)


def read_rail(path):
    return path.read_text().strip()


def write_rail(path, value):
    path.write_text(value)
    if read_rail(path) != value:
        raise OSError("rail readback mismatch for requested state " + value)


def read_boot_id():
    try:
        return Path("/proc/sys/kernel/random/boot_id").read_text().strip()
    except OSError:
        return None


def write_lease(lease_path, rail, nonce, pid):
    """Atomically write ownership lease. Only the supervisor that actually
    claims the rail writes this. Content: boot_id, rail path, nonce, pid."""
    boot_id = read_boot_id() or "unknown-boot"
    content = "\n".join([
        "boot_id=" + boot_id,
        "rail=" + str(rail),
        "nonce=" + nonce,
        "pid=" + str(pid),
        "",
    ])
    d = lease_path.parent
    if not d.exists():
        d.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".lease-", dir=str(d))
    try:
        os.write(fd, content.encode())
    finally:
        os.close(fd)
    os.chmod(tmp, 0o600)
    os.replace(tmp, lease_path)


def remove_lease(lease_path):
    try:
        lease_path.unlink()
    except FileNotFoundError:
        pass


def parse_lease(lease_path):
    """Return a dict of lease fields, or {} if the lease is missing/empty."""
    try:
        data = lease_path.read_text()
    except OSError:
        return {}
    fields = {}
    for line in data.splitlines():
        if "=" in line:
            key, _, value = line.partition("=")
            fields[key.strip()] = value.strip()
    return fields


def lease_is_pending(lease_path, rail):
    """A pending recovery lease means a prior trial in THIS boot claimed THIS
    rail and has not yet completed cleanup.  A new trial must not overwrite or
    preempt it.  A lease with no nonce (an empty/foreign file) is NOT a valid
    pending-lease; only a well-formed lease from our supervisor counts."""
    fields = parse_lease(lease_path)
    if not fields:
        return False
    live_boot = read_boot_id() or "unknown-boot"
    if fields.get("boot_id") != live_boot:
        return False
    if fields.get("rail") != str(rail):
        return False
    if not fields.get("nonce"):
        return False
    return True


def kill_group(child, sig):
    try:
        os.killpg(child.pid, sig)
    except ProcessLookupError:
        pass


def stop_group(child):
    # The leader has its own session/process group. A signalled or exited leader
    # does not prove that its descendants are gone.
    kill_group(child, signal.SIGKILL)
    try:
        child.wait(timeout=2)
        return True
    except subprocess.TimeoutExpired:
        log("child did not terminate after SIGKILL; independent recovery required")
        return False


def main(argv):
    if not argv:
        log("usage: watchdog <trial-command> [args...]")
        return 64
    try:
        deadline_seconds = int(os.environ.get("DEADLINE_SECS", "30"))
        if not 1 <= deadline_seconds <= 1800:
            raise ValueError()
    except ValueError:
        log("DEADLINE_SECS must be an integer from 1 through 1800")
        return 64

    rail = Path(os.environ.get("RAIL", DEFAULT_RAIL))
    lock_path = Path(os.environ.get(
        "NUXEL_TRIAL_LOCK",
        "/run/lock/nuxel-bbd-trial.lock" if str(rail) == DEFAULT_RAIL
        else str(rail) + ".lock"))
    lease_path = Path(os.environ.get(
        "NUXEL_TRIAL_LEASE",
        "/run/lock/nuxel-bbd-trial.lease" if str(rail) == DEFAULT_RAIL
        else str(rail) + ".lease"))
    nonce = "%d-%d" % (time.time_ns(), os.getpid())
    try:
        lock_fd = os.open(lock_path, os.O_CREAT | os.O_RDWR | getattr(os, "O_NOFOLLOW", 0), 0o600)
        try:
            fcntl.flock(lock_fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            os.close(lock_fd)
            raise
    except OSError as exc:
        log("exclusive trial lock unavailable: " + str(exc))
        return 2

    received = []
    def on_signal(signum, _frame):
        if not received:
            received.append(signum)

    old_handlers = {}
    child = None
    owns_rail = False
    lease_written = False
    cleanup_ok = False
    result = 2
    try:
        for sig in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP):
            old_handlers[sig] = signal.signal(sig, on_signal)
        # A pending lease proves a prior trial in this boot still owns
        # recovery for THIS rail.  Never overwrite or preempt it: refuse and
        # leave the rail untouched.  This is checked even when the rail reads
        # 0, because cleanup may have already been marked failed and the rail
        # left uncertain (a subsequent trial must not silently take over).
        if lease_is_pending(lease_path, rail):
            log("refusing: pending recovery lease found; prior cleanup incomplete")
            return 2
        if read_rail(rail) != "0":
            # Never run cleanup against a rail that another owner may hold.
            log("refusing nonzero or unknown initial rail; left untouched")
            return 2
        if received:
            return 128 + received[0]
        deadline = time.monotonic() + deadline_seconds
        # A failed write/readback can still have changed the rail: own cleanup
        # before the write, but only after the zero initial state was verified.
        # Write the lease BEFORE claiming so the independent guardian can
        # restore even if this process is SIGKILLed immediately after energizing.
        write_lease(lease_path, rail, nonce, os.getpid())
        lease_written = True
        owns_rail = True
        write_rail(rail, "1")
        log("rail energized")
        if received:
            result = 128 + received[0]
        elif time.monotonic() >= deadline:
            result = 124
        else:
            child = subprocess.Popen(argv, start_new_session=True)
            while True:
                if received:
                    sig = received[0]
                    kill_group(child, sig)
                    try:
                        child.wait(timeout=GRACE)
                    except subprocess.TimeoutExpired:
                        pass
                    result = 128 + sig
                    break
                if time.monotonic() >= deadline:
                    result = 124
                    break
                rc = child.poll()
                if rc is not None:
                    result = rc if rc >= 0 else 128 - rc
                    break
                time.sleep(POLL)
    except (OSError, ValueError) as exc:
        log("trial aborted: " + str(exc))
        result = 2
    finally:
        group_ok = True
        if child is not None:
            try:
                if not stop_group(child):
                    group_ok = False
                    log("group termination failed; independent recovery required")
            except OSError as exc:
                group_ok = False
                log("group termination failed: " + str(exc))
        if not group_ok:
            result = CLEANUP_FAILED
        rail_ok = True
        if owns_rail:
            try:
                write_rail(rail, "0")
                log("rail restored and read back as 0")
            except OSError as exc:
                rail_ok = False
                log("RAIL RESTORE FAILED; operator recovery required: " + str(exc))
        if not rail_ok:
            result = CLEANUP_FAILED
        # Only remove the recovery lease after ALL required cleanup has
        # succeeded.  On any failure, keep the lease so the independent
        # guardian / operator can still recover, and so a subsequent trial
        # refuses to take over.
        cleanup_ok = group_ok and rail_ok
        if lease_written:
            if cleanup_ok:
                remove_lease(lease_path)
            else:
                log("recovery lease retained (cleanup incomplete)")
        for sig, old in old_handlers.items():
            signal.signal(sig, old)
        os.close(lock_fd)
    return result


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
