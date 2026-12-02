#!/usr/bin/env python3
"""Read-only USB/PipeWire state, with null for counters not exposed by hardware."""
import argparse
import json
import os
from pathlib import Path
import subprocess

def read(path):
    try: return Path(path).read_text().strip()
    except OSError: return None

def document(path):
    try: return json.loads(read(path) or 'null')
    except ValueError: return None

def query(*args):
    env=dict(os.environ, PULSE_SERVER='unix:/run/nuxel-wayland/pulse/native')
    try:
        p=subprocess.run(['pactl',*args],capture_output=True,text=True,timeout=3,env=env)
        return p.stdout.strip() if p.returncode==0 else None
    except (OSError,subprocess.SubprocessError): return None

def rows(kind):
    try: return json.loads(query('-f','json','list',kind) or '[]')
    except ValueError: return []

def status():
    cards=[]
    for marker in Path('/proc/asound').glob('card*/usbid'):
        card=marker.parent
        pcms=[]
        for path in card.glob('pcm*/sub*/status'):
            data={}
            for line in (read(path) or '').splitlines():
                if ':' in line:
                    key,value=line.split(':',1); data[key.strip()]=value.strip()
            pcms.append({'path':str(path),'status':data,'hw_params':read(path.parent/'hw_params')})
        driver=Path('/sys/class/sound')/card.name/'device/driver'
        cards.append({'card':card.name,'id':read(card/'id'),'usb_id':read(marker),
                      'driver':str(driver.resolve()) if driver.exists() else None,'pcms':pcms})
    sinks={str(s['index']):s['name'] for s in rows('sinks')}
    sources={str(s['index']):s['name'] for s in rows('sources')}
    streams=[]
    for kind,table,key in [('sink-inputs',sinks,'sink'),('source-outputs',sources,'source')]:
        for stream in rows(kind):
            props=stream.get('properties') or {}
            streams.append({'direction':'playback' if key=='sink' else 'capture',
                'index':stream.get('index'),'application':props.get('application.name'),
                'stream':props.get('media.name'),'endpoint':table.get(str(stream.get(key))),
                'corked':stream.get('corked')})
    policy=document('/run/nuxel/audio-outputs.json')
    return {'usb_c_connected':bool(cards),'accessory_type':'usb_audio_class' if cards else None,
            'cards':cards,'default_output':query('get-default-sink'),'default_input':query('get-default-source'),
            'streams':streams,'policy':policy,'discovery':document('/run/nuxel/usb-audio.json'),
            'call_codec_route':read('/run/nuxel-call-audio.state'),
            'underrun_count':None,'overrun_count':None,
            'counter_note':'PCM hw_ptr/appl_ptr are positions, not lifetime frame or xrun totals; RUNNING does not prove progress.'}
if __name__=='__main__':
    parser=argparse.ArgumentParser(); parser.add_argument('--json',action='store_true'); args=parser.parse_args()
    doc=status()
    if args.json: print(json.dumps(doc,indent=2))
    else:
        print('USB-C:', 'present' if doc['usb_c_connected'] else 'not detected')
        print('Output:',doc['default_output']); print('Input:',doc['default_input'])
        for row in doc['streams']: print(row['direction'],row['application'],row['endpoint'])
        print(doc['counter_note'])
