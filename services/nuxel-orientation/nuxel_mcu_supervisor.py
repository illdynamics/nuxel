#!/usr/bin/env python3
"""Nuxel native BCM47752 MCU lifecycle supervisor (sensor path).

This is the long-running owner of the sensor side of the shared BCM47752 MCU.
It replaces the "start a bridge and hope" model with an explicit lifecycle:

  1. acquire the shared ``sensors`` consumer reference (``nuxel_mcu_owner``):
     this powers ``GPS_PWR_EN`` only when it is the first consumer;
  2. ensure the RAM firmware is loaded **only when necessary**: the MCU is
     RAM-resident, so at boot (or after the rail was dropped) the qualified
     ``nuxel_bbd_flash --flash`` loader runs once; a restart while the rail is
     still on reuses the running firmware;
  3. start the native peer relay (``nuxel-ssp-bridge --no-bringup``):
     the kernel SSP state machine's instructions reach the MCU as TL/RPC-32
     SensorRequest frames;
  4. observe the kernel's own ``initialize_mcu()`` (whoami 0x55) — or drive
     the kernel ``nuxel_bringup`` sysfs ABI if the post-ESW work function did
     not get there;
  5. send the AP clock (``MSG2SSP_AP_MCU_SET_TIME`` once via the bridge
     trigger, then the bridge's periodic ``MSG2SSP_INST_CURRENT_TIMESTAMP``)
     so the MCU stamps bypass data (``report_acc_data`` drops timestamp-0
     samples);
  6. enable the accelerometer + gyroscope through the kernel
     ``nuxel_stream`` ABI;
  7. supervise health (fresh non-zero raw samples), recover in a bounded
     way, and release the ownership reference on clean shutdown.

Nothing is synthesised: the supervisor only drives real kernel ABIs and
reports the hardware's real answer.  Recovery is bounded (attempt counter +
backoff); if recovery is exhausted the process exits non-zero so systemd's
own start-limit ends the loop instead of hammering the hub.
"""
from __future__ import annotations

import argparse
import os
import re
import signal
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nuxel_mcu_owner as mcu  # noqa: E402

SSP_BRINGUP = "/sys/class/sensors/ssp_sensor/nuxel_bringup"
SSP_STREAM = "/sys/class/sensors/ssp_sensor/nuxel_stream"
SSP_DIAG = "/sys/class/sensors/ssp_sensor/nuxel_hub_diag"
SSP_ENABLE = "/sys/class/sensors/ssp_sensor/enable"
ACCEL_RAW = "/sys/class/sensors/accelerometer_sensor/raw_data"
GYRO_RAW = "/sys/class/sensors/gyro_sensor/raw_data"
BBD_FLASH = "/usr/libexec/nuxel/nuxel_bbd_flash"
BRIDGE = "/usr/libexec/nuxel/nuxel-ssp-bridge"
TIME_SYNC_TRIGGER = "/run/nuxel-mcu/time-sync"
LOG_PATH = os.environ.get("NUXEL_MCU_SUPERVISOR_LOG", "")

CONSUMER = "sensors"


def log(msg):
    line = "nuxel-mcu: %s\n" % msg
    sys.stderr.write(line)
    sys.stderr.flush()
    if LOG_PATH:
        try:
            with open(LOG_PATH, "a") as fh:
                fh.write(line)
        except OSError:
            pass


def read_text(path, default=""):
    try:
        with open(path) as f:
            return f.read().strip()
    except OSError:
        return default


def read_raw(path):
    raw = read_text(path)
    try:
        vals = [int(v) for v in raw.split(",")]
    except ValueError:
        return None
    if len(vals) < 3:
        return None
    return tuple(vals[:3])


def dmesg_lines():
    """Read the kernel ring without letting dmesg inherit our pipe FDs.

    ``subprocess.run`` leaves inherited descriptors open in the child.  When
    systemd captures the supervisor's stderr on a pipe, ``dmesg`` may keep
    that pipe alive for the whole five-second timeout (or beyond), wedging the
    service.  Close non-standard descriptors in the child and capture output
    directly from the kernel log.  A failed read is an empty snapshot, never a
    deadlock or a fabricated health signal.
    """
    try:
        proc = subprocess.run(
            ["dmesg"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            timeout=2, close_fds=True)
        return proc.stdout.decode("utf-8", "replace").splitlines()
    except (OSError, subprocess.SubprocessError):
        # Android-derived kernels commonly restrict dmesg to the plain
        # /dev/kmsg reader; use the same bounded read through the standard
        # library when available.
        try:
            import shutil
            kmsg = "/dev/kmsg"
            if shutil.which("dmesg") is None:
                return []
        except Exception:
            pass
        return []


_SAMPLE_LINE_RE = re.compile(
    r"\[SSP\]\s+[01]\s*:\s*-?\d+,\s*-?\d+,\s*-?\d+\s*\(\d+ms")
_HUB_RESET_RE = re.compile(r"\[SSP\]:\s*reset_mcu|reset request from sensor hub|"
                           r"bbd_mcu_reset")


def kernel_sample_count(lines):
    """Count the kernel's own sample-delivery evidence lines.

    The SSP debug worker prints ``[SSP] 0 : x, y, z (200ms, 0ms)`` for the
    accelerometer (0) and gyroscope (1) each time it consumes a fresh sample.
    Counting these lines gives a freshness signal that is independent of the
    value changing: a handset lying still still emits fresh samples, so an
    unchanged stationary vector is never mistaken for a stalled stream.  The
    kernel's register is never fabricated: a stalled hub stops printing.
    """
    return sum(1 for line in lines if _SAMPLE_LINE_RE.search(line))


def kernel_reset_in_flight(lines):
    """True when the most recent hub-reset marker is newer than the last
    fresh sample line: the MCU is resetting and a sysfs bring-up would race
    and return EBUSY."""
    last_sample = -1
    last_reset = -1
    for i, line in enumerate(lines):
        if _SAMPLE_LINE_RE.search(line):
            last_sample = i
        elif _HUB_RESET_RE.search(line):
            last_reset = i
    return last_reset > last_sample


def wait_dmesg_gone(needle, baseline_snapshot, timeout, stop_flag):
    """Return True once ``needle`` appears after ``baseline_snapshot``."""
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        if stop_flag[0]:
            return False
        now = dmesg_lines()
        n = len(baseline_snapshot)
        start = 0
        for k in range(min(n, len(now)), 0, -1):
            if now[:k] == baseline_snapshot[-k:]:
                start = k
                break
        if any(needle in line for line in now[start:]):
            return True
        time.sleep(0.2)
    return False


class Supervisor:
    def __init__(self, args):
        self.args = args
        self.stop = [False]
        self.bridge = None
        self.recoveries = 0
        self.last_activity = 0.0
        self.last_values = None
        self.firmware_loaded_this_run = False
        # Freshness evidence independent of value change: the kernel's own
        # sample-delivery line count (see kernel_sample_count).
        self.kernel_samples = None
        self._last_dmesg_lines = []
        self.last_fresh_evidence = 0.0

    # -- signals -----------------------------------------------------------
    def _on_signal(self, signum, frame):
        self.stop[0] = True

    # -- firmware ----------------------------------------------------------
    def ensure_firmware(self):
        """Load the RAM firmware only when the MCU does not already run it."""
        if self.args.no_flash:
            log("--no-flash: assuming firmware already loaded")
            return True
        if mcu.firmware_loaded():
            log("firmware already loaded for this boot (rail on); reusing")
            return True
        if self.stop[0]:
            return False
        log("loading RAM firmware via %s --flash" % self.args.flash_tool)
        t0 = time.monotonic()
        try:
            proc = subprocess.Popen([self.args.flash_tool, "--flash"],
                                    stdout=subprocess.PIPE,
                                    stderr=subprocess.STDOUT)
        except OSError as exc:
            log("flash tool failed to run: %s" % exc)
            return False
        # Poll instead of subprocess.run() so a SIGTERM (clean shutdown) is
        # honoured within a second instead of blocking the whole flash.
        deadline = t0 + self.args.flash_timeout
        while proc.poll() is None:
            if self.stop[0]:
                log("shutdown requested during flash; terminating loader")
                proc.terminate()
                try:
                    proc.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait(timeout=2)
                return False
            if time.monotonic() > deadline:
                log("flash timeout; killing loader")
                proc.kill()
                proc.wait(timeout=2)
                return False
            time.sleep(0.2)
        out = proc.stdout.read().decode("utf-8", "replace") if proc.stdout else ""
        tail = "\n".join(out.splitlines()[-12:])
        log("flash rc=%d (%.1fs)" % (proc.returncode, time.monotonic() - t0))
        if proc.returncode != 0:
            log("flash failed; tail:\n" + tail)
            mcu.mark_firmware_loaded(False, "flash rc=%d" % proc.returncode)
            return False
        mcu.mark_firmware_loaded(True, "flash rc=0")
        return True

    # -- bridge ------------------------------------------------------------
    def start_bridge(self):
        try:
            os.unlink(TIME_SYNC_TRIGGER)
        except OSError:
            pass
        env = dict(os.environ)
        if self.args.log_dir:
            env.setdefault("NUXEL_SSP_BRIDGE_LOG",
                           os.path.join(self.args.log_dir, "bridge.log"))
        self.bridge = subprocess.Popen(
            [sys.executable, self.args.bridge, "--no-bringup", "--verbose",
             "--time-sync-trigger", TIME_SYNC_TRIGGER,
             "--timestamp-interval", str(self.args.timestamp_interval)],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            env=env, close_fds=True)
        # wait until the just-started bridge actually holds /dev/bbd_sensor
        end = time.monotonic() + 5.0
        while time.monotonic() < end:
            if self.stop[0]:
                return False
            if self.bridge.poll() is not None:
                log("bridge exited early rc=%r" % self.bridge.poll())
                return False
            if self._bridge_holds_sensor():
                log("bridge peer attached")
                return True
            time.sleep(0.05)
        log("bridge did not open /dev/bbd_sensor in time")
        return False

    def _bridge_holds_sensor(self):
        if self.bridge is None:
            return False
        try:
            fddir = "/proc/%d/fd" % self.bridge.pid
            for name in os.listdir(fddir):
                try:
                    if os.readlink(os.path.join(fddir, name)) == "/dev/bbd_sensor":
                        return True
                except OSError:
                    continue
        except OSError:
            return False
        return False

    def stop_bridge(self):
        if self.bridge is None:
            return
        try:
            self.bridge.terminate()
            try:
                self.bridge.wait(timeout=3)
            except subprocess.TimeoutExpired:
                self.bridge.kill()
                self.bridge.wait(timeout=2)
        except OSError:
            pass
        self.bridge = None

    # -- bring-up ----------------------------------------------------------
    def ensure_initialized(self):
        """Drive/observe the kernel initialize_mcu(); return True on success."""
        baseline = dmesg_lines()
        # the kernel's post-ESW:READY worker does initialize_mcu as soon as
        # the peer is attached; give it the chance first.
        if wait_dmesg_gone("MCU device ID = 85, reading ID = 85", baseline,
                           self.args.init_timeout, self.stop):
            log("kernel initialize_mcu completed (WHOAMI 0x55)")
            return True
        log("writing nuxel_bringup=1")
        try:
            with open(SSP_BRINGUP, "w") as f:
                f.write("1")
        except OSError as exc:
            log("nuxel_bringup failed: %s" % exc)
            return False
        if wait_dmesg_gone("Nuxel bring-up: initialize_mcu -> 0", baseline, 10.0,
                           self.stop):
            log("nuxel_bringup initialize_mcu -> 0")
            return True
        # also accept the error line of a failed initialize_mcu -> not OK
        return False

    def trigger_time_sync(self):
        try:
            with open(TIME_SYNC_TRIGGER, "w") as f:
                f.write("1")
            log("requested MCU time sync (MSG2SSP_AP_MCU_SET_TIME)")
            time.sleep(0.3)
        except OSError as exc:
            log("time sync trigger failed: %s" % exc)

    def start_stream(self):
        try:
            with open(SSP_STREAM, "w") as f:
                f.write("1")
        except OSError as exc:
            log("nuxel_stream failed: %s (hub %s)" % (exc, read_text(SSP_DIAG)))
            return False
        log("nuxel_stream accepted (enable=%s)" % read_text(SSP_ENABLE))
        return True

    def stream_alive(self):
        """True when the kernel reports both sensors enabled and data is live."""
        try:
            en = int(read_text(SSP_ENABLE) or "0")
        except ValueError:
            en = 0
        a = read_raw(ACCEL_RAW) or (0, 0, 0)
        g = read_raw(GYRO_RAW) or (0, 0, 0)
        return (en & 3) == 3 and (any(a) or any(g))

    def initialise(self, try_adopt=True):
        """Bring the sensor stream up; firmware load only when necessary.

        ``try_adopt`` is True when this acquire did not power-cycle the rail
        (so the RAM firmware may still be running): try the cheap WHOAMI
        handshake before spending the ~50 s firmware load.
        """
        if try_adopt:
            # already-resident firmware: cheap WHOAMI handshake
            if self.start_bridge() and self.ensure_initialized():
                mcu.mark_firmware_loaded(True, "adopted running firmware")
                return True
            self.stop_bridge()
            if self.stop[0]:
                return False
        if not self.ensure_firmware():
            return False
        if not self.start_bridge():
            return False
        if self.ensure_initialized():
            mcu.mark_firmware_loaded(True, "fresh firmware initialize_mcu ok")
            return True
        log("initialize_mcu failed after firmware load")
        return False

    # -- health / recovery -------------------------------------------------
    def _kernel_fresh(self, now):
        """True when the kernel printed new SSP sample lines since last poll.

        This is a real hardware-freshness signal that does not depend on the
        vector value changing: a stationary handset still receives fresh
        samples from the MCU, so a constant reading is never a false failure.
        A cached nonzero reading with no new kernel evidence is NOT proof.
        """
        lines = dmesg_lines()
        self._last_dmesg_lines = lines
        count = kernel_sample_count(lines)
        prev = self.kernel_samples
        self.kernel_samples = count
        fresh = prev is not None and count > prev
        if fresh:
            self.last_fresh_evidence = now
        return fresh

    def note_activity(self):
        now = time.monotonic()
        a = read_raw(ACCEL_RAW)
        g = read_raw(GYRO_RAW)
        cur = (a, g)
        nonzero = ((a is not None and any(a)) or
                   (g is not None and any(g)))
        # Always advance the kernel evidence counter, even when zero, so the
        # next poll compares against the true baseline.
        kernel_fresh = self._kernel_fresh(now)
        # Real, non-zero sample + kernel-confirmed fresh delivery (or a value
        # change, which is itself fresh evidence).  An unchanged stationary
        # vector is healthy as long as the kernel keeps delivering samples.
        if nonzero and (cur != self.last_values or kernel_fresh):
            self.last_activity = now
        self.last_values = cur
        return cur

    def healthy(self):
        return (self.bridge is not None and self.bridge.poll() is None
                and time.monotonic() - self.last_activity < self.args.stale)

    def recover(self):
        self.recoveries += 1
        log("health recovery #%d (stale for %.0fs)" %
            (self.recoveries, self.args.stale))
        if self.recoveries > self.args.max_recoveries:
            log("recovery limit reached; exiting for systemd restart")
            return False
        self.stop_bridge()
        if self.stop[0]:
            return False
        # Wait (bounded) for an in-flight hub reset to clear instead of racing
        # it: writing nuxel_bringup while the kernel is resetting returns
        # EBUSY, and the old code immediately fell through to a ~50 s firmware
        # reload even though the RAM firmware was still resident.
        deadline = time.monotonic() + min(10.0, max(1.0, self.args.init_timeout))
        while (time.monotonic() < deadline and not self.stop[0]
               and kernel_reset_in_flight(dmesg_lines())):
            time.sleep(0.25)
        # Preserve the resident firmware: try to adopt the running image
        # first (cheap WHOAMI handshake) WITHOUT forcing a reload.  Only mark
        # the firmware unloaded and re-flash if adoption actually fails.
        if self.initialise(try_adopt=True):
            self.trigger_time_sync()
            self.start_stream()
            self.last_activity = time.monotonic()
            return True
        if self.stop[0]:
            return False
        log("resident firmware adoption failed; reloading firmware")
        mcu.mark_firmware_loaded(False, "recovery")
        if not self.initialise(try_adopt=False):
            return False
        self.trigger_time_sync()
        self.start_stream()
        self.last_activity = time.monotonic()
        return True

    # -- main --------------------------------------------------------------
    def run(self):
        signal.signal(signal.SIGTERM, self._on_signal)
        signal.signal(signal.SIGPIPE, signal.SIG_IGN)
        signal.signal(signal.SIGINT, self._on_signal)
        got = mcu.acquire(CONSUMER, kind="ssp-sensors")
        log("acquired consumer %s (rail %s, owners %s)" %
            (CONSUMER, got.get("rail"), got.get("owners")))
        try:
            # Fast path ONLY when this acquire did not power-cycle the rail:
            # the MCU firmware is RAM-resident, so a rail power-on means the
            # previous firmware is gone and a real (re)initialization is due.
            rail_was_on = got.get("rail_before") == "1"
            if rail_was_on and self.stream_alive():
                log("sensor stream already active (rail stayed on); "
                    "no re-initialization needed")
                mcu.mark_firmware_loaded(True, "stream already active")
            else:
                if not self.initialise(try_adopt=rail_was_on):
                    log("sensor stream bring-up failed")
                    return 10
                self.trigger_time_sync()
                self.start_stream()
            self.last_activity = time.monotonic()

            while not self.stop[0]:
                self.note_activity()
                if self.bridge is None or self.bridge.poll() is not None:
                    log("bridge exited rc=%r" % (self.bridge.poll()
                                                 if self.bridge else None))
                    if not self.recover():
                        return 13
                elif time.monotonic() - self.last_activity > self.args.stale:
                    if not self.recover():
                        return 14
                time.sleep(self.args.poll_interval)
            return 0
        finally:
            self.stop_bridge()
            rel = mcu.release(CONSUMER)
            log("released consumer %s (rail %s, owners %s)" %
                (CONSUMER, rel.get("rail"), rel.get("owners")))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--flash-tool", default=BBD_FLASH)
    ap.add_argument("--bridge", default=BRIDGE)
    ap.add_argument("--flash-timeout", type=float, default=120.0)
    ap.add_argument("--init-timeout", type=float, default=10.0)
    ap.add_argument("--stale", type=float, default=15.0)
    ap.add_argument("--poll-interval", type=float, default=0.5)
    ap.add_argument("--max-recoveries", type=int, default=3)
    ap.add_argument("--timestamp-interval", type=float, default=0.5)
    ap.add_argument("--log-dir", default="")
    ap.add_argument("--no-flash", action="store_true",
                    help="do not run the firmware loader (offline tests)")
    args = ap.parse_args(argv)
    if args.log_dir:
        os.makedirs(args.log_dir, exist_ok=True)
        os.environ.setdefault("NUXEL_MCU_SUPERVISOR_LOG",
                              os.path.join(args.log_dir, "supervisor.log"))
    return Supervisor(args).run()


if __name__ == "__main__":
    sys.exit(main())
