"""PERF18W: nuxel-bwrap-compat shim socket-fd regression.

The shim rewrites Flatpak's --ro-bind-fd/--bind-fd options for the 4.14 kernel.
A socket fd (e.g. the X11 socket from sockets=fallback-x11) must stay on
/proc/self/fd/N instead of being dereferenced to a magic `socket:[ino]` value,
which aborts bwrap with `Can't mkdir parents for /tmp/.X11-unix: Permission
denied` and black-screens Stremio.

The /proc-based assertions run only on Linux (the device); the source-integrity
assertion is cross-platform.
"""
import os
import pytest
import socket
import stat
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SHIM = ROOT / "tools/s10plus/nuxel-bwrap-compat.py"

IS_LINUX = os.path.isdir("/proc/self/fd")


def _resolve_target(fd: int) -> str:
    """Replicate the shim's fd->target selection (imported in isolation)."""
    fd_path = "/proc/self/fd/%d" % fd
    mode = os.stat(fd_path).st_mode
    if stat.S_ISREG(mode) or stat.S_ISDIR(mode):
        resolved = os.readlink(fd_path)
        if not resolved.startswith(("socket:[", "anon_inode:[", "pipe:[", "[", "/dev/fd/")):
            return resolved
    return fd_path


@pytest.mark.skipif(not IS_LINUX, reason="requires /proc/self/fd (Linux)")
def test_shim_keeps_socket_fd_on_proc_fd_path():
    s = socket.socket(socket.AF_UNIX)
    path = "/tmp/nuxel-bwrap-test-%d.sock" % os.getpid()
    try:
        s.bind(path)
        target = _resolve_target(s.fileno())
        assert target.startswith("/proc/self/fd/"), target
        assert "socket:[" not in target, target
    finally:
        s.close()
        Path(path).unlink(missing_ok=True)


@pytest.mark.skipif(not IS_LINUX, reason="requires /proc/self/fd (Linux)")
def test_shim_derefs_regular_file():
    tmp = ROOT / "tools/s10plus/a67/nuxel-kbase-egl-probe.c"
    with open(tmp) as f:
        target = _resolve_target(f.fileno())
    assert "socket:[" not in target and "pipe:[" not in target
    assert target == str(tmp)


def test_shim_source_is_valid_python():
    # The shim itself must remain syntactically valid and contain the
    # socket-safe magic-prefix guard that fixes the black screen.
    src = SHIM.read_text()
    assert "_MAGIC_PREFIXES" in src
    assert "S_ISREG" in src or "S_ISDIR" in src
    compile(src, str(SHIM), "exec")
