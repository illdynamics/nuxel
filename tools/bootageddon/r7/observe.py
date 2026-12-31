#!/usr/bin/env python3
"""Read-only local S10+ snapshot. Run with python3 -B on a settled Nuxel boot."""
import json
import os
from pathlib import Path
import runpy
import subprocess
import time


def read(path):
    return Path(path).read_text().strip()


def command(*args):
    return subprocess.check_output(args, text=True, timeout=10).strip()


def fields(data, keys):
    return {key: data[key] for key in keys.split() if key in data}


def unit(name, properties):
    result = command('systemctl', 'show', name, *('-p' + p for p in properties.split()))
    return dict(line.split('=', 1) for line in result.splitlines())


def radio():
    # Keep subscriber identities, addresses, calls and carrier names out of evidence.
    dest = ['nl.nuxel.Radio1', '/nl/nuxel/Radio1', 'nl.nuxel.Radio1']
    opts = ['busctl', '--address=unix:path=/run/nuxel-wayland/bus', '--json=short']
    pid = unit('nuxel-radiod', 'MainPID')['MainPID']
    paths = {str(f.resolve()).split('/')[-1] for f in Path('/proc', pid, 'fd').iterdir()}
    data = {'transport': sorted(paths.intersection({'umts_ipc0', 'umts_rfs0'})),
            'sim': json.loads(command('busctl', '--system', '--json=short', 'call',
                                      *dest, 'GetSimState'))['data'][0]}
    for prop in ['CpState', 'RadioState', 'DevicePresent', 'SimPresent', 'SimPinRequired', 'Registered']:
        data[prop] = json.loads(command(*opts, 'get-property', *dest, prop))['data']
    for method, keys in {
        'GetImsStatus': 'state reason cid_attached ip_ready pcscf_ready context_ready registered cp_ims_reported',
        'GetVoiceStatus': 'registration volte calls audio_route_verified ear_guard',
        'GetDataSessionState': 'rat registration ps_attached ip_configured',
    }.items():
        result = json.loads(command(*opts, 'call', *dest, method))['data'][0]
        data[method] = fields(result, keys)
    return data


def main():
    report = {'boot': read('/proc/sys/kernel/random/boot_id')[:8],
              'uptime_s': round(time.clock_gettime(time.CLOCK_BOOTTIME), 3),
              'kernel': os.uname().version,
              'systemd': command('systemd-analyze', 'time').splitlines()[0],
              'failed_units': [line.split()[0] for line in command(
                  'systemctl', '--failed', '--no-legend', '--plain', '--no-pager').splitlines()],
              'efs': command('findmnt', '-rn', '-o', 'SOURCE,FSTYPE,OPTIONS', '/mnt/vendor/efs'),
              'partition_efs': 'PARTNAME=efs' in read('/sys/class/block/sda3/uevent').splitlines(),
              'radio': radio()}
    units = {}
    for name in ('nuxel-efs-readonly', 'nuxel-cpbootd-production', 'nuxel-fp-ree-runtime',
                 'nuxel-radiod', 'nuxel-audio-session', 'nuxel-camera-runtime', 'nuxel-camera-provider',
                 'nuxel-wayland', 'nuxel-nfcd', 'nuxel-perf18s-webkit-build', 'nuxel-bluetooth', 'bluetooth'):
        u = unit(name, 'ActiveState UnitFileState ActiveEnterTimestampMonotonic ExecMainStartTimestampMonotonic Requires After')
        for key in ('Requires', 'After'):
            u[key] = sorted(set(u[key].split()) & {'nuxel-efs-readonly.service', 'nuxel-cpbootd-production.service'})
        units[name] = u
    report['units'] = units
    report['bluetooth_requested'] = json.loads(read('/var/lib/nuxel/interfaces.json'))['interfaces']['bluetooth']['enabled']
    report['wifi'] = {'carrier': read('/sys/class/net/wlan0/carrier'),
                      'operstate': read('/sys/class/net/wlan0/operstate'),
                      'state': command('nmcli', '-g', 'GENERAL.STATE', 'device', 'show', 'wlan0')}
    report['nfc'] = fields(json.loads(read('/run/nuxel/nfc/state.json')),
                           'state enabled kernel_nci init_state enable_attempts enable_failures')
    for line in read('/proc/interrupts').splitlines():
        if line.endswith('s3fwrn5_i2c'):
            report['nfc']['irq_total'] = sum(int(n) for n in line.split()[1:9])
    report['display'] = fields(json.loads(read('/run/nuxel-zc-present.json')),
                               'backend first_submit_ms first_retire_ms boot_acquire_ms boot_lock_ms '
                               'boot_fd_transfer submitted completed fence_timeouts failed_commits fatal')
    runtime = runpy.run_path('/usr/lib/nuxel/nuxel-camera-runtime')
    report['verified_camera_kernel'] = runtime['verify_loaded']()['version']
    print(json.dumps(report, sort_keys=True, indent=2))


if __name__ == '__main__':
    main()
