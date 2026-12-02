"""CS47L93 analogue route adapter, called only by the canonical output policy.

Observed beyond2lte controls and DAPM wiring: RDMA1/SIFS1 -> UAIF0/AIF1
-> HPOUT2L/R. No raw registers, mic bias writes or independent event loop.
"""
import json
from pathlib import Path
import re
import subprocess
import time


def jack_state(root='/'):
    base = Path(root)
    result = dict(provider=None, jack_inserted=None, headphone_available=None,
                  headset_microphone_available=None, accessory_type='unknown')
    for node in (base/'sys/class/extcon').glob('*'):
        try:
            if (node/'name').read_text().strip() != 'madera-extcon':
                continue
            values = dict(line.split('=', 1) for line in (node/'state').read_text().splitlines() if '=' in line)
            def flag(key):
                return {'0': False, '1': True}.get(values.get(key))
            hp, mic, mechanical = flag('HEADPHONE'), flag('MICROPHONE'), flag('MECHANICAL')
            kind = ('headset_with_microphone' if mic is True else
                    'headphones_without_microphone' if mic is False else 'unknown') if hp is True else (
                    'none' if mechanical is False and hp is False else 'unknown')
            result.update(provider=str(node), jack_inserted=mechanical,
                          headphone_available=hp, headset_microphone_available=mic,
                          accessory_type=kind)
            break
        except (OSError, ValueError):
            continue
    return result


# Digital volume 80 means -24dB per the live TLV; no analogue gain changes.
HEADPHONE_ROUTE = [
    ('HPOUT2 Digital Switch', 'off,off'),
    ('ABOX UAIF1 SPK', 'RESERVED'),
    ('ABOX SPKAMP_EN', 'Off'),
    ('ABOX UAIF0 Rate', '48000'), ('ABOX UAIF0 Width', '16'),
    ('ABOX UAIF0 Channel', '2'),
    ('HPOUT2 Digital Volume', '80,80'),
    ('HPOUT2L Input 1', 'AIF1RX1'), ('HPOUT2R Input 1', 'AIF1RX2'),
    ('ABOX UAIF0 SPK', 'SIFS1'),
    ('HPOUT2 Digital Switch', 'on,on'),
]
SPEAKER_ROUTE = [
    ('HPOUT2 Digital Switch', 'off,off'),
    ('HPOUT2L Input 1', 'None'), ('HPOUT2R Input 1', 'None'),
    ('ABOX UAIF0 SPK', 'RESERVED'),
    ('ABOX UAIF1 SPK', 'SIFS1'), ('ABOX SPKAMP_EN', 'On'),
]


class CodecRoute:
    def __init__(self):
        self.applied = None
        self.last_transition = None
        self.error = None

    def apply(self, headphones):
        target = 'headphones' if headphones else 'speaker'
        if self.applied == target or (self.applied is None and not headphones):
            return
        controls = HEADPHONE_ROUTE if headphones else SPEAKER_ROUTE
        # Card identity is stable; never use a probe-order card number.
        prefix = ['amixer', '-c', 'beyondmadera']
        for name, value in controls:
            p = subprocess.run(prefix + ['cget', 'name=' + name], capture_output=True, text=True, timeout=3)
            if p.returncode:
                raise RuntimeError('missing codec control: ' + name)
            if 'type=ENUMERATED' in p.stdout and "'" + value + "'" not in p.stdout:
                raise RuntimeError('missing codec enum: ' + name + '=' + value)
        try:
            for name, value in controls:
                subprocess.run(prefix + ['cset', 'name=' + name, value],
                               capture_output=True, text=True, check=True, timeout=3)
            self.applied = target
            self.last_transition = time.time()
            self.error = None
        except (OSError, subprocess.SubprocessError) as exc:
            self.applied = None
            self.error = str(exc)
            # Fail closed; do not enable loudspeaker as an error fallback.
            subprocess.run(prefix + ['cset', 'name=HPOUT2 Digital Switch', 'off,off'],
                           capture_output=True, timeout=3)
            raise
