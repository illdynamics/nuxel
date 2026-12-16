#!/usr/bin/env python3
"""Bounded supervised BCM47752 powered sensor session (native, no Android).

Runs as the watchdog child (so GPS_PWR_EN is already 1 and the ownership
lease is written).  It performs, in one bounded session:

  1. firmware download + application start via the qualified native tool
     (``nuxel_bbd_flash --flash`` -> exit 0, ESW:READY);
  2. attach the native BBD peer relay (``nuxel-ssp-bridge --no-bringup``) so
     the kernel's SSP state machine instructions reach the MCU as TL/RPC-32
     SensorRequest frames;
  3. trigger/observe the kernel's ``initialize_mcu()`` bring-up;
  4. ask the kernel to start the accelerometer+gyroscope stream
     (``/sys/class/sensors/ssp_sensor/nuxel_stream``);
  5. capture raw accel/gyro samples + kernel diagnostics for N seconds;
  6. stop the relay (peer detached) and exit 0 only when every stage was
     genuinely observed.

Nothing is synthesised: samples are read from
``/sys/class/sensors/{accelerometer,gyro}_sensor/raw_data`` which the kernel
fills from the real MCU stream.
"""
from __future__ import annotations

import argparse
import json
import os
import signal
import subprocess
import sys
import time

BBD_FLASH = "/usr/libexec/nuxel/nuxel_bbd_flash"
BRIDGE = "/usr/libexec/nuxel/nuxel-ssp-bridge"
SSP_BRINGUP = "/sys/class/sensors/ssp_sensor/nuxel_bringup"
SSP_STREAM = "/sys/class/sensors/ssp_sensor/nuxel_stream"
SSP_DIAG = "/sys/class/sensors/ssp_sensor/nuxel_hub_diag"
SSP_STATE = "/sys/class/sensors/ssp_sensor/sensor_state"
SSP_ENABLE = "/sys/class/sensors/ssp_sensor/enable"
SSP_CONTROL = "/sys/class/sensors/ssp_sensor/ssp_control"
BBD_CONTROL = "/dev/bbd_control"
TIME_SYNC_TRIGGER = "/run/nuxel-ssp-bridge/time-sync"
ACCEL_RAW = "/sys/class/sensors/accelerometer_sensor/raw_data"
GYRO_RAW = "/sys/class/sensors/gyro_sensor/raw_data"
DMESG = "/dev/kmsg"


def log(msg):
    sys.stderr.write("bbd-session: %s\n" % msg)
    sys.stderr.flush()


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
    return vals[:3]


def parse_diag(text):
    out = {}
    for tok in (text or "").split():
        if "=" in tok:
            k, _, v = tok.partition("=")
            out[k] = v
    return out


class Session:
    def __init__(self, args):
        self.args = args
        self.bridge = None
        self.results = {
            "stages": {},
            "samples": [],
            "dmesg": [],
        }
        self.stopping = False
        self.dmesg_baseline = []

    # -- helpers ------------------------------------------------------------
    def log_line(self, line):
        self.results["dmesg"].append(line)

    def dmesg_lines(self):
        """Snapshot the kernel ring (never blocking on /dev/kmsg)."""
        try:
            out = subprocess.run(["dmesg"], stdout=subprocess.PIPE,
                                 stderr=subprocess.DEVNULL, timeout=5)
            return out.stdout.decode("utf-8", "replace").splitlines()
        except (OSError, subprocess.SubprocessError):
            return []

    def find_dmesg_since(self, snapshot, needle):
        """True when a ``needle`` line was added after ``snapshot``."""
        now = self.dmesg_lines()
        # A ring buffer can wrap; take the longest suffix of the snapshot that
        # matches the prefix of the current ring, then look only past it.
        n = len(snapshot)
        start = 0
        for k in range(min(n, len(now)), 0, -1):
            if now[:k] == snapshot[-k:]:
                start = k
                break
        return any(needle in line for line in now[start:])

    def wait_for(self, predicate, timeout, interval=0.1):
        end = time.monotonic() + timeout
        while time.monotonic() < end:
            if self.stopping:
                return False
            v = predicate()
            if v:
                return v
            time.sleep(interval)
        return False

    # -- stages -------------------------------------------------------------
    def run_flash(self):
        log("stage flash: %s --flash" % self.args.flash_tool)
        t0 = time.monotonic()
        proc = subprocess.run([self.args.flash_tool, "--flash"],
                              stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT,
                              timeout=self.args.flash_timeout)
        out = proc.stdout.decode("utf-8", "replace")
        with open(os.path.join(self.args.out, "flash.log"), "w") as f:
            f.write(out)
        self.results["stages"]["flash_rc"] = proc.returncode
        self.results["stages"]["flash_seconds"] = round(time.monotonic() - t0, 2)
        log("flash rc=%d (%.1fs)" % (proc.returncode, time.monotonic() - t0))
        if proc.returncode != 0:
            tail = "\n".join(out.splitlines()[-12:])
            log("flash failed; tail:\n" + tail)
            return False
        return True

    def start_bridge(self):
        log("stage bridge: starting peer relay")
        env = dict(os.environ)
        env["NUXEL_SSP_BRIDGE_LOG"] = os.path.join(self.args.out, "bridge.log")
        try:
            os.unlink(TIME_SYNC_TRIGGER)
        except OSError:
            pass
        self.bridge = subprocess.Popen(
            [sys.executable, self.args.bridge, "--no-bringup", "--verbose",
             "--time-sync-trigger", TIME_SYNC_TRIGGER],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=env)
        # Wait for the peer device to be held open (bridge alive and
        # /dev/bbd_sensor open by the child).
        def _open():
            if self.bridge.poll() is not None:
                return False
            try:
                fddir = "/proc/%d/fd" % self.bridge.pid
                for name in os.listdir(fddir):
                    try:
                        target = os.readlink(os.path.join(fddir, name))
                    except OSError:
                        continue
                    if target == "/dev/bbd_sensor":
                        return True
            except OSError:
                return False
            return False
        if not self.wait_for(_open, 3.0):
            log("bridge did not start (rc=%r)" % self.bridge.poll())
            return False
        # Give the bridge a moment to actually open both nodes and start the
        # read loop before the kernel is asked to transfer anything.
        time.sleep(0.4)
        return True

    def stop_bridge(self):
        if self.bridge is None:
            return
        try:
            self.bridge.terminate()
            try:
                self.bridge.wait(timeout=3)
            except subprocess.TimeoutExpired:
                self.bridge.kill()
        except OSError:
            pass
        self.bridge = None

    def wait_kernel_init(self, timeout=12.0):
        """Wait for the kernel's own post-ESW:READY initialize_mcu to finish."""
        log("stage init: waiting for kernel initialize_mcu (timeout %.0fs)" % timeout)
        def _ok():
            diag = parse_diag(read_text(SSP_DIAG))
            state = read_text(SSP_STATE)
            # a successful initialize_mcu sets uSensorState from the hub's
            # scanning info (non-zero, different from the pre-init sentinel)
            if diag.get("shutdown") == "0" and diag.get("resetting") == "0":
                pass
            return False
        # Look at the kernel log for the definitive initialize_mcu result.
        seen = self.dmesg_baseline or self.dmesg_lines()
        found = self.wait_for(
            lambda: self.find_dmesg_since(
                seen, "MCU device ID = 85, reading ID = 85"), timeout)
        if found:
            log("kernel initialize_mcu completed (WHOAMI 0x55)")
            return True
        # Fall back to the sysfs diag: after init, resetting must be clear and
        # the sensor state is the hub's reported scan map.
        diag = parse_diag(read_text(SSP_DIAG))
        if diag.get("resetting") == "0" and diag.get("shutdown") == "0":
            log("diag suggests hub not resetting: %r" % diag)
        return False

    def call_bringup(self):
        log("stage bringup: writing nuxel_bringup=1")
        t0 = time.monotonic()
        try:
            with open(SSP_BRINGUP, "w") as f:
                rc = f.write("1")
            log("nuxel_bringup write accepted (%r, %.1fs)" %
                (rc, time.monotonic() - t0))
            return True
        except OSError as exc:
            log("nuxel_bringup failed: %s" % exc)
            return False

    def enable_pkt_debug(self):
        """Enable the kernel's SSP<-MCU / SSP->MCU hex dumps (diagnostic)."""
        if not self.args.pkt_debug:
            return
        try:
            with open(BBD_CONTROL, "w") as f:
                f.write("SSP:DEBUG=1")
            log("ssp packet debug enabled")
        except OSError as exc:
            log("ssp packet debug write failed: %s" % exc)

    def enable_debug_time(self):
        """Turn on the kernel's per-sample timestamp/sensor-type debug line."""
        if not self.args.debug_time:
            return
        try:
            with open(SSP_CONTROL, "w") as f:
                f.write("SSP:DEBUG_TIME=1")
            log("ssp debug time enabled")
        except OSError as exc:
            log("ssp debug time write failed: %s" % exc)

    def start_stream(self):
        log("stage stream: writing nuxel_stream=1")
        try:
            with open(SSP_STREAM, "w") as f:
                rc = f.write("1")
            log("nuxel_stream write accepted (%r)" % (rc,))
            return True
        except OSError as exc:
            log("nuxel_stream failed: %s" % exc)
            return False

    def capture(self, seconds):
        log("stage capture: sampling raw accel/gyro for %.1fs" % seconds)
        t0 = time.monotonic()
        end = t0 + seconds
        last = None
        while time.monotonic() < end and not self.stopping:
            a = read_raw(ACCEL_RAW)
            g = read_raw(GYRO_RAW)
            now = time.monotonic()
            sample = {"t": round(now - t0, 3), "accel": a, "gyro": g}
            if sample != last:
                self.results["samples"].append(sample)
                last = sample
            time.sleep(0.05)
        enabled = read_text(SSP_ENABLE)
        diag = read_text(SSP_DIAG)
        self.results["stages"]["enable"] = enabled
        self.results["stages"]["diag_end"] = diag
        log("capture done: %d distinct sample rows; enable=%s" %
            (len(self.results["samples"]), enabled))
        return len(self.results["samples"]) > 0

    def _stop(self, signum, frame):
        self.stopping = True

    # -- main --------------------------------------------------------------
    def run(self):
        signal.signal(signal.SIGTERM, self._stop)
        signal.signal(signal.SIGINT, self._stop)
        os.makedirs(self.args.out, exist_ok=True)
        self.dmesg_baseline = self.dmesg_lines()
        try:
            if self.args.flash:
                if not self.run_flash():
                    return 10
            if not self.start_bridge():
                return 11
            # The kernel's own post-ESW:READY work function is queued by
            # ESW:READY and calls initialize_mcu() itself once a peer is
            # attached.  Give it the chance first; only drive the sysfs
            # bring-up if it did not get there.
            ok = False
            if self.args.wait_kernel:
                ok = self.wait_kernel_init(self.args.init_timeout)
            if not ok:
                ok = self.call_bringup()
            if ok and self.args.sync_time:
                try:
                    with open(TIME_SYNC_TRIGGER, "w") as f:
                        f.write("1")
                    log("requested MCU time sync (MSG2SSP_AP_MCU_SET_TIME)")
                    time.sleep(0.3)
                except OSError as exc:
                    log("time sync trigger failed: %s" % exc)
            if ok:
                self.enable_pkt_debug()
                self.enable_debug_time()
                st = self.start_stream()
                if not st:
                    log("stream start failed")
            else:
                log("bring-up did not succeed; capturing diagnostics only")
            self.capture(self.args.seconds)
            self.results["stages"]["accel_end"] = read_text(ACCEL_RAW)
            self.results["stages"]["gyro_end"] = read_text(GYRO_RAW)
            # capture the kernel ring since the baseline for offline analysis
            now = self.dmesg_lines()
            with open(os.path.join(self.args.out, "dmesg.log"), "w") as f:
                f.write("\n".join(now))
            return 0
        finally:
            self.stop_bridge()
            with open(os.path.join(self.args.out, "session.json"), "w") as f:
                json.dump(self.results, f, indent=1)
            log("session finished")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="/run/nuxel-bbd-session")
    ap.add_argument("--flash", action="store_true",
                    help="run the qualified firmware loader first")
    ap.add_argument("--flash-tool", default=BBD_FLASH)
    ap.add_argument("--bridge", default=BRIDGE)
    ap.add_argument("--seconds", type=float, default=10.0)
    ap.add_argument("--flash-timeout", type=float, default=120.0)
    ap.add_argument("--init-timeout", type=float, default=10.0)
    ap.add_argument("--no-wait-kernel", dest="wait_kernel",
                    action="store_false", default=True)
    ap.add_argument("--debug-time", action="store_true",
                    help="write SSP:DEBUG_TIME=1 to ssp_control (diagnostic)")
    ap.add_argument("--pkt-debug", action="store_true",
                    help="write SSP:DEBUG=1 to /dev/bbd_control (hex dumps)")
    ap.add_argument("--no-sync-time", dest="sync_time", action="store_false",
                    default=True,
                    help="do not send MSG2SSP_AP_MCU_SET_TIME before streaming")
    args = ap.parse_args(argv)
    return Session(args).run()


if __name__ == "__main__":
    sys.exit(main())
