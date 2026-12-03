#!/usr/bin/env python3
"""Exercise supervisor with disposable native process stubs, never the device."""
import fcntl
import json
import os
import pathlib
import shutil
import signal
import subprocess
import sys
import tempfile
import time

SOURCE = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else pathlib.Path(__file__).resolve().parents[3] / 'tools/s10plus/a45/nuxel-shell-chrome.sh'


def until(fn, timeout=8):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        value = fn()
        if value:
            return value
        time.sleep(0.05)
    raise AssertionError('condition did not become true before timeout')


def exists(pid):
    return pathlib.Path(f'/proc/{pid}').exists()


def run():
    # pgrep uses process names globally. Never run this fixture on a real Nuxel
    # session or concurrently with other instances of this test.
    for name in ('nuxel-navdock', 'nuxel-statusbar'):
        assert subprocess.run(['pgrep', '-x', name], stdout=subprocess.DEVNULL).returncode == 1, 'real renderer or another fixture present'
    with tempfile.TemporaryDirectory(prefix='nuxel-perf01-') as tmp:
        root = pathlib.Path(tmp)
        bins = root / 'bin'; bins.mkdir()
        runtime = root / 'run'; runtime.mkdir()
        state_dir = runtime / 'nuxel'; state_dir.mkdir()
        events = root / 'events'; events.touch()
        owner = state_dir / 'shell-chrome.owner'
        owner.write_text(str(os.getpid()) + '\n')  # stale owner pointing to live, unrelated PID
        fixture = root / 'stub.c'
        fixture.write_text(r'''
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
int main(int argc, char **argv) {
    const char *name = strrchr(argv[0], '/');
    name = name ? name + 1 : argv[0];
    int fd = open(getenv("PERF01_EVENTS"), O_WRONLY | O_APPEND);
    if (fd < 0) return 2;
    char line[256]; int len = snprintf(line, sizeof line, "%s %ld\n", name, (long)getpid());
    if (len <= 0 || len >= (int)sizeof line || write(fd, line, len) != len) return 3;
    close(fd);
    for (;;) pause();
}
''')
        stub = root / 'stub'
        subprocess.run(['cc', '-O2', '-o', str(stub), str(fixture)], check=True)
        for name in ('nuxel-navdock', 'nuxel-statusbar', 'nuxel-foreign-toplevel'):
            shutil.copy2(stub, bins / name)
        rpc = bins / 'nuxel-security-state-rpc'; rpc.write_text('#!/bin/sh\nexit 0\n'); rpc.chmod(0o755)
        script = root / 'supervisor.sh'
        script.write_text(SOURCE.read_text().replace('/usr/lib/nuxel', str(bins)).replace('/run/', str(runtime) + '/'))
        subprocess.run(['sh', '-n', str(script)], check=True)
        env = dict(os.environ, PERF01_EVENTS=str(events))
        def launch():
            return subprocess.Popen(['sh', str(script)], env=env, start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        def records():
            return [(line.split()[0], int(line.split()[1])) for line in events.read_text().splitlines() if len(line.split()) == 2]
        a = launch(); b = launch()
        try:
            until(lambda: len(records()) >= 3)
            pid = int(owner.read_text().strip())
            assert pid in (a.pid, b.pid)
            winner, loser = (a, b) if a.pid == pid else (b, a)
            assert loser.wait(timeout=4) == 0
            until(lambda: (state_dir / 'shell-chrome.json').exists())
            assert json.loads((state_dir / 'shell-chrome.json').read_text())['supervisor_pid'] == winner.pid
            assert len(records()) == 3, records()
            assert len({name for name, _ in records()}) == 3
            for _, child_pid in records():
                assert not pathlib.Path(f'/proc/{child_pid}/fd/9').exists(), 'worker leaked lock FD into child'
            lock = state_dir / 'shell-chrome.lock'
            with lock.open('r+') as handle:
                try:
                    fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
                except BlockingIOError:
                    pass
                else:
                    raise AssertionError('supervisor failed to hold lifetime lock')
            nav = next(pid for name, pid in records() if name == 'nuxel-navdock')
            os.kill(nav, signal.SIGTERM)
            until(lambda: len(records()) >= 4)
            assert len(records()) == 4
            assert records()[-1][0] == 'nuxel-navdock'
            assert records()[-1][1] != nav and not exists(nav)
            winner.terminate()
            assert winner.wait(timeout=5) == 0
            until(lambda: all(not exists(pid) for _, pid in records()))
            with lock.open('r+') as handle:
                fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
            assert not owner.exists()
            print('PASS simultaneous supervisor acquisition, stale PID, renderer respawn, direct-child TERM/reaping, FD closure and lock release')
        finally:
            # Only the disposable fixture process groups, never real Nuxel processes.
            for process in (a, b):
                try:
                    os.killpg(process.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                process.wait(timeout=3)


if __name__ == '__main__':
    run()
