#!/usr/bin/env python3
"""Rev26 Mission 11 acceptance. Run natively as the authorized camera tester.

Uses only the qualified runtime lease and native capture nodes. Frames remain
in the capture process; output contains timings, counters and control metadata.
Stops on the first failure. Never reloads drivers or retries a failed capture.
"""
import argparse
import errno
import json
import os
import re
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

SENSORS = {
    'rear_main': ('0-0010', 's5k2l4', '17030000'),
    'rear_wide': ('1-002d', 's5k3p9', '17040000'),
    'rear_tele': ('6-002d', 's5k3m3', '17050000'),
    'front_main': ('2-0010', 's5k3j1', '17050000'),
    'front_aux': ('6-0010', 's5k4ha', '17090000'),
}
RUNTIME = '/usr/lib/nuxel/nuxel-camera-runtime'
DEBUG = Path('/sys/kernel/debug')


def video_node(sensor):
    address = SENSORS[sensor][2] + '.camera-csis'
    matches = [p for p in Path('/sys/class/video4linux').glob('video*')
               if (p / 'name').read_text().strip() == 'exynos9820-csis capture'
               and address in str(p.resolve())]
    if len(matches) != 1:
        raise RuntimeError(f'ambiguous capture path for {sensor}')
    return '/dev/' + matches[0].name


def subdev_node(sensor):
    device, model, _ = SENSORS[sensor]
    matches = [p for p in Path('/sys/class/video4linux').glob('v4l-subdev*')
               if (p / 'name').read_text().strip() == f'{model} {device}']
    if len(matches) != 1:
        raise RuntimeError(f'ambiguous sensor path for {sensor}')
    return '/dev/' + matches[0].name


def idle(baseline, boot):
    assert Path('/proc/sys/kernel/random/boot_id').read_text() == boot, 'boot changed'
    for device, _, _ in SENSORS.values():
        node = Path('/sys/bus/i2c/devices') / device
        if (node / 'driver').is_symlink():
            assert (node / 'power/runtime_status').read_text().strip() == 'suspended', device
    for address in {v[2] for v in SENSORS.values()}:
        node = DEBUG / (address + '.camera-csis/regs')
        fields = dict(re.findall(r'(\w+)=(\d+)', node.read_text().splitlines()[0]))
        for key in ('running', 'fatal', 'dma_errors', 'receiver_errors'):
            assert fields[key] == '0', (address, fields)
    used = int((DEBUG / 'cma/cma-reserved/used').read_text())
    assert used == baseline, f'CMA leak {used} != {baseline}'
    rails = (DEBUG / 'regulator/regulator_summary').read_text()
    for line in rails.splitlines():
        fields = line.split()
        if len(fields) > 3 and fields[0].startswith(('VDD', 'VDDA')) and any(
                tag in fields[0] for tag in ('CAM', 'SUB', '_VT', 'OIS')):
            assert fields[1] == '0', f'regulator still held: {line}'


def capture(args, sensor, frames):
    result = subprocess.run([RUNTIME, '--switch', sensor, '--command',
                             args.rawcap, str(frames), '3', video_node(sensor), '0', '0'],
                            capture_output=True, text=True, timeout=30)
    print(result.stdout, end='', flush=True)
    if result.returncode:
        raise RuntimeError(f'{sensor}: {result.stderr} (exit {result.returncode})')
    expected = f'got={frames} measured={frames} timeouts=0 badbuf=0 errbuf=0'
    assert expected in result.stdout and 'gaps_total=0 gaps_steady=0' in result.stdout


def route():
    """Euler tour of all 20 directed switches, including both mux directions."""
    edges = {s: [t for t in SENSORS if t != s] for s in SENSORS}
    stack, tour = ['rear_main'], []
    while stack:
        if edges[stack[-1]]:
            stack.append(edges[stack[-1]].pop())
        else:
            tour.append(stack.pop())
    tour.reverse()
    assert len(set(zip(tour, tour[1:]))) == 20
    return tour


def wait_running(process, sensor):
    path = DEBUG / (SENSORS[sensor][2] + '.camera-csis/regs')
    deadline = time.monotonic() + 8
    while time.monotonic() < deadline and process.poll() is None:
        if path.read_text().startswith('running=1 '):
            return
        time.sleep(0.02)
    raise RuntimeError('capture did not become active')


def control_worker(args):
    sensor = args.control_worker
    process = subprocess.Popen([args.rawcap, '120', '3', video_node(sensor), '0', '0'],
                               stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    try:
        wait_running(process, sensor)
        subprocess.run([args.controls, subdev_node(sensor)], check=True, timeout=5)
        output, _ = process.communicate(timeout=15)
        print(output, end='', flush=True)
        assert process.returncode == 0 and 'gaps_total=0 gaps_steady=0' in output
    finally:
        if process.poll() is None:
            process.terminate()
            process.wait(timeout=5)


def concurrency(args, baseline, boot):
    command = [RUNTIME, '--switch', 'rear_main', '--command',
               args.rawcap, '300', '3', video_node('rear_main'), '0', '0']
    with tempfile.TemporaryFile(mode='w+') as log:
        process = subprocess.Popen(command, stdout=log, stderr=subprocess.STDOUT, text=True)
        try:
            wait_running(process, 'rear_main')
            for selection in (['--switch', 'front_main'], ['--rear-tele']):
                result = subprocess.run([RUNTIME] + selection, capture_output=True, text=True, timeout=5)
                assert result.returncode and 'camera busy' in result.stderr, result
            fence = Path('/sys/module/exynos9820_csis/parameters/handoff')
            try:
                fence.write_text('Y\n')
            except OSError as exc:
                assert exc.errno == errno.EBUSY, exc
            else:
                raise AssertionError('kernel allowed handoff during capture')
            assert fence.read_text().strip() == 'N'
            for sensor in ('rear_wide', 'rear_main'):
                result = subprocess.run([args.rawcap, '8', '3', video_node(sensor), '0', '0'],
                                        capture_output=True, text=True, timeout=5)
                assert result.returncode and 'Device or resource busy' in result.stderr, result
                print(f'CONCURRENT {sensor}: {result.stderr.strip()}', flush=True)
            assert process.wait(timeout=20) == 0
            log.seek(0)
            output = log.read()
            print(output, end='', flush=True)
            assert 'got=300 measured=300 timeouts=0 badbuf=0 errbuf=0' in output
            assert 'gaps_total=0 gaps_steady=0' in output
        finally:
            if process.poll() is None:
                process.terminate()
                process.wait(timeout=5)
    idle(baseline, boot)

    # Kill only this runner's exact-argv-verified parent and capture worker.
    # Parent death must leave the child's inherited flock authoritative.
    with tempfile.TemporaryFile(mode='w+') as log:
        parent = subprocess.Popen(command, stdout=log, stderr=subprocess.STDOUT, text=True)
        worker = None
        try:
            wait_running(parent, 'rear_main')
            # /proc/<pid>/task/<pid>/children is absent on this 4.14
            # kernel. Locate the exact capture argv in the bounded process
            # tree and verify its PPid is the lease parent before signalling.
            children_file = Path(f'/proc/{parent.pid}/task/{parent.pid}/children')
            if children_file.exists():
                children = [int(x) for x in children_file.read_text().split()]
            else:
                children = []
                for proc in Path('/proc').glob('[0-9]*'):
                    try:
                        status = (proc / 'status').read_text().splitlines()
                        ppid = next(int(line.split()[1]) for line in status
                                    if line.startswith('PPid:'))
                        if ppid != parent.pid:
                            continue
                        argv = (proc / 'cmdline').read_bytes().split(b'\0')[:-1]
                        if argv == [v.encode() for v in command[4:]]:
                            children.append(int(proc.name))
                    except (FileNotFoundError, ProcessLookupError, StopIteration):
                        continue
            assert len(children) == 1, children
            worker = children[0]
            argv = Path(f'/proc/{worker}/cmdline').read_bytes().split(b'\0')[:-1]
            assert argv == [v.encode() for v in command[4:]], argv
            parent.terminate()
            parent.wait(timeout=5)
            result = subprocess.run([RUNTIME, '--switch', 'front_main'],
                                    capture_output=True, text=True, timeout=5)
            assert result.returncode and 'camera busy' in result.stderr, result
            print('CRASH parent exited; inherited worker lease still rejects switching', flush=True)
        finally:
            if worker:
                # This exact child cannot have exited/reused its PID while it
                # is still a running 300-frame capture. Recheck before signal.
                cmdline = Path(f'/proc/{worker}/cmdline')
                if cmdline.exists() and cmdline.read_bytes().split(b'\0')[:-1] == [v.encode() for v in command[4:]]:
                    os.kill(worker, signal.SIGTERM)
            if parent.poll() is None:
                parent.terminate()
                parent.wait(timeout=5)
    deadline = time.monotonic() + 5
    while time.monotonic() < deadline:
        status = json.loads(subprocess.check_output([RUNTIME, '--status'], text=True))
        if not status['busy']:
            break
        time.sleep(0.05)
    assert not status['busy'], status
    capture(args, 'rear_wide', 12)
    idle(baseline, boot)
    print('CONCURRENT/CRASH result=PASS', flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--rawcap', required=True)
    p.add_argument('--rounds', type=int, default=3)
    p.add_argument('--frames', type=int, default=12)
    p.add_argument('--controls')
    p.add_argument('--control-worker', choices=SENSORS)
    p.add_argument('--concurrency', action='store_true')
    args = p.parse_args()
    if args.control_worker:
        control_worker(args)
        return
    assert 1 <= args.rounds <= 5 and 8 <= args.frames <= 120
    baseline = int((DEBUG / 'cma/cma-reserved/used').read_text())
    boot = Path('/proc/sys/kernel/random/boot_id').read_text()
    idle(baseline, boot)
    if args.concurrency:
        concurrency(args, baseline, boot)
        return
    if args.controls:
        for sensor in SENSORS:
            print(f'CONTROLS {sensor}', flush=True)
            subprocess.run([RUNTIME, '--switch', sensor, '--command', sys.executable,
                            str(Path(__file__).resolve()), '--control-worker', sensor,
                            '--controls', args.controls, '--rawcap', args.rawcap], check=True, timeout=25)
            idle(baseline, boot)
        print('CONTROLS all five sensors result=PASS', flush=True)
        return
    passed = 0
    for round_number in range(args.rounds):
        for index, sensor in enumerate(route()):
            print(f'ROUND {round_number + 1} STEP {index} SENSOR {sensor}', flush=True)
            capture(args, sensor, args.frames)
            # Receiver PM completion may be queued after vb2 returns.
            time.sleep(0.1)
            idle(baseline, boot)
            passed += 1
    print(json.dumps({'captures': passed, 'directed_switches': args.rounds * 20,
                      'rounds': args.rounds, 'cma_used': baseline, 'result': 'PASS'}))


if __name__ == '__main__':
    main()
