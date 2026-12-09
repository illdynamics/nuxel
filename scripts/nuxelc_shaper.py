#!/usr/bin/env python3
"""Run a command, buffering stdout into line-complete writes.

The S10+ USB serial console is single-ended: while a command produces output
(and the shell printing it), a reboot request or any other write from this host
interleaves into the byte stream.  Wrapping stdout so every write carries one
or more complete lines keeps each protocolled frame intact.
"""
import io
import subprocess
import sys
import tempfile

_stdout = sys.stdout
_buf = io.StringIO()

# Child processes (subprocess.run without capture) write straight to fd 1 and
# bypass the Python-level buffer, so point fd 1 at a temporary file and replay
# it line-complete after each child.
_real_fd = _stdout.fileno()
_spool = tempfile.TemporaryFile()
_capture = tempfile.TemporaryFile()
subprocess._ORIG_STDOUT = None


class _Sink(io.TextIOBase):
    def write(self, text):
        _buf.write(text)
        chunk = _buf.getvalue()
        if "\n" not in chunk:
            return len(text)
        cut = chunk.rfind("\n") + 1
        _replay(chunk[:cut])
        _buf.seek(0)
        _buf.truncate(0)
        _buf.write(chunk[cut:])
        return len(text)

    def flush(self):
        if _buf.tell():
            _stdout.write(_buf.getvalue())
            _stdout.flush()
            _buf.seek(0)
            _buf.truncate(0)


def _replay(text):
    _spool.write(text.encode())
    _spool.flush()
    _spool.seek(0)
    import os
    while True:
        line = _spool.readline()
        if not line:
            break
        os.write(_real_fd, line)
    _spool.seek(0)
    _spool.truncate(0)


_orig_run = subprocess.run


def _popen(orig):
    def wrapper(*a, **kw):
        if not kw.get("capture_output") and kw.get("stdout") is None:
            kw["stdout"] = _capture
        res = orig(*a, **kw)
        _capture.flush()
        _capture.seek(0)
        data = _capture.read()
        _capture.seek(0)
        _capture.truncate(0)
        if data:
            _replay(data.decode("utf-8", "replace"))
        return res
    return wrapper


def apply():
    """Activate line-complete stdout buffering for this process."""
    subprocess.run = _popen(_orig_run)
    sys.stdout = _Sink()
    sys.stderr = _stdout


if __name__ == "__main__":
    apply()
    import runpy  # noqa: E402

    script = sys.argv[1]
    sys.argv = sys.argv[1:]
    runpy.run_path(script, run_name="__main__")
    if _buf.tell():
        import os
        os.write(_real_fd, _buf.getvalue().encode())
