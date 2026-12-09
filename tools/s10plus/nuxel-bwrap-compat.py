#!/usr/bin/env python3
"""Compatibility shim for bubblewrap 0.12's --*-fd options on Nuxel 4.14.

bwrap 0.12's --ro-bind-fd/--bind-fd path resolution fails on the Samsung 4.14
kernel ("Can't find source path /proc/self/fd/N": it closes the source fd
before resolving it).  Translate those options to --ro-bind/--bind with the
procfs fd path, which bwrap opens itself and which remains valid here.

The shim only rewrites its own --args payload and execs the real bwrap.

PERF18W fix: an fd that is a socket (e.g. the X11 socket that Flatpak's
`sockets=fallback-x11` exports) resolves through /proc/self/fd/N to a magic
`socket:[ino]` value, not a filesystem path.  Passing `socket:[ino]` to bwrap
as a --ro-bind/--bind source aborts the sandbox with
`Can't mkdir parents for /tmp/.X11-unix: Permission denied`, which prevented
the WebKit WebProcess from spawning inside apps such as Stremio (black screen).
For sockets (and other non-path file types) keep the /proc/self/fd/N path,
which bwrap opens via O_PATH and which remains valid after the rewrite.
"""
import os
import stat
import sys

REAL = os.environ.get("NUXEL_BWRAP_REAL", "/usr/libexec/bwrap.real")
argv = sys.argv[1:]
if argv[:1] != ["--args"] or len(argv) < 3:
    os.execv(REAL, [REAL] + argv)

try:
    src_fd = int(argv[1])
except ValueError:
    os.execv(REAL, [REAL] + argv)

data = b""
while True:
    chunk = os.read(src_fd, 65536)
    if not chunk:
        break
    data += chunk
tokens = data.split(b"\x00")
# args files are NUL-separated; a trailing NUL yields an empty final token
if tokens and tokens[-1] == b"":
    tokens = tokens[:-1]

_MAGIC_PREFIXES = ("socket:[", "anon_inode:[", "pipe:[", "[", "/dev/fd/")

out = []
i = 0
rewrote = 0
while i < len(tokens):
    t = tokens[i]
    if t in (b"--ro-bind-fd", b"--bind-fd") and i + 1 < len(tokens):
        fd = tokens[i + 1].decode("ascii", "replace")
        fd_path = "/proc/self/fd/" + fd
        mode = 0
        try:
            mode = os.stat(fd_path).st_mode
        except OSError:
            mode = 0
        target = fd_path
        # Only dereference ordinary files/directories to their real path.
        # Sockets and other special files must stay on /proc/self/fd/N, which
        # bwrap can mount via O_PATH even though it is not a regular dentry.
        if stat.S_ISREG(mode) or stat.S_ISDIR(mode):
            try:
                resolved = os.readlink(fd_path)
                if not resolved.startswith(_MAGIC_PREFIXES):
                    target = resolved
            except OSError:
                target = fd_path
        out.append(b"--ro-bind" if t == b"--ro-bind-fd" else b"--bind")
        out.append(target.encode())
        i += 2
        rewrote += 1
        continue
    out.append(t)
    i += 1

newfd = os.memfd_create("bwrap-args-compat", 0)
os.write(newfd, b"\x00".join(out) + b"\x00")
os.lseek(newfd, 0, os.SEEK_SET)
os.set_inheritable(newfd, True)
if rewrote:
    sys.stderr.write("nuxel-bwrap-compat: rewrote %d fd-bind options\n" % rewrote)
os.execv(REAL, [REAL, "--args", str(newfd)] + argv[2:])
