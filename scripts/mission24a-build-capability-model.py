#!/usr/bin/env python3
"""Mission 24A — shared camera capability model generator (schema v2).

Single authoritative runtime capability model for all five physical sensors,
serving the native provider, GTK Camera, PWA Camera, the trusted bridge and
preference validation. Sources (no device access):

  * docs/camera/mission22-capability-matrix.json   (61 M22A modes + features)
  * docs/camera/mission22-ordered-register-audit.json (71 slots incl. M24A)
  * camageddon-modes.md §39 controlling PRE24C matrix (source authorization)
  * drivers/s10-camera-v4l2/s5k-cis.c              (mode arrays, crop windows)
  * pwn/s5k-firmware-out/*.s5k + s5k-fw-manifest.h (container identities)

Outputs configs/nuxel/camera/capability-model.json and the byte-identical PWA
bundle copy pwa/nuxel-apps/camera-gallery/js/capability-model.json.
"""
import hashlib
import json
import pathlib
import re
import struct

ROOT = pathlib.Path(__file__).resolve().parents[1]
MATRIX = ROOT / 'docs/camera/mission22-capability-matrix.json'
AUDIT = ROOT / 'docs/camera/mission22-ordered-register-audit.json'
FORENSIC = ROOT / 'camageddon-modes.md'
CIS_SRC = ROOT / 'drivers/s10-camera-v4l2/s5k-cis.c'
OUT_JSON = ROOT / 'configs/nuxel/camera/capability-model.json'
PWA_COPY = ROOT / 'pwa/nuxel-apps/camera-gallery/js/capability-model.json'

SENSOR_OF_ID = {'2L4': 's5k2l4', '3P9': 's5k3p9', '3M3': 's5k3m3',
                '3J1': 's5k3j1', '4HA': 's5k4ha'}
ROLE_OF_SENSOR = {'s5k2l4': 'rear_main', 's5k3p9': 'rear_wide',
                  's5k3m3': 'rear_tele', 's5k3j1': 'front_main',
                  's5k4ha': 'front_aux'}
LABEL_OF_SENSOR = {'s5k2l4': 'Rear main (S5K2L4)', 's5k3p9': 'Rear ultrawide (S5K3P9)',
                   's5k3m3': 'Rear telephoto (S5K3M3)', 's5k3j1': 'Front main (S5K3J1)',
                   's5k4ha': 'Nuxel Bonus Cam (S5K4HA)'}
SENSOR_IDS = {'s5k2l4': '0x20c4', 's5k3p9': '0x3109', 's5k3m3': '0x30d3',
              's5k3j1': '0x30a1', 's5k4ha': '0x48ab'}
SENSOR_REVS = {'s5k2l4': '0xa102', 's5k3p9': '0xa101', 's5k3m3': '0xa301',
               's5k3j1': '0xa101', 's5k4ha': '0x0004'}

# M24A §39 special-purpose rows implemented by the rebuilt containers.
M24A_NEW = {'2l4-A12', '2l4-A13', '2l4-A14', '2l4-A15', '2l4-A16', '2l4-A17',
            '3m3-A08', '3j1-A09', '3j1-A10', '3j1-A11'}


def parse_driver_crop():
    """Read exact driver tuples; 4HA names are reg x/y/w/h, not crop."""
    text = re.sub(r'/\*.*?\*/', '', CIS_SRC.read_text(), flags=re.S)
    out = {}
    for key in ('2l4', '3p9', '3m3', '3j1', '4ha'):
        match = re.search(r's5k' + key + r'_modes\[\]\s*=\s*\{(.*?)\n\};', text, re.S)
        entries = []
        for args in re.findall(r'\bMODE(?:_STREAM|_ENUM)?\(([^)]*)\)', match.group(1)):
            vals = [int(a.strip().rstrip('L'), 0) for a in args.split(',')]
            # w,h,llp,fll,pclk,link,x,y,w,h,ptw,pth
            entries.append({'x': vals[6], 'y': vals[7], 'width': vals[8],
                            'height': vals[9]})
        out[key] = entries
    return out


def parse_s39_rows():
    text = FORENSIC.read_text()
    sec = re.search(r'## 39\..*?(?=\n## \d)', text, re.S).group(0)
    rows = {}
    for line in sec.splitlines():
        if not line.startswith('|'):
            continue
        cells = [c.strip() for c in line.strip().strip('|').split('|')]
        if len(cells) != 8 or not re.match(r'^\d[A-Z0-9]+-[AB]\d+$', cells[0]):
            continue
        rows[cells[0]] = {'geometry': cells[1], 'fps': cells[2],
                          'status': cells[3], 'observed': cells[4],
                          'authorization': cells[5], 'physical': cells[6],
                          'source_ref': cells[7]}
    # latest appended authorization for B05 is controlling, not §39.
    if '4HA-B05 | 1632×1224' in text:
        rows['4HA-B05']['authorization'] = 'MODULE_COMPATIBILITY_REQUIRED'
    return rows


def main():
    matrix = json.loads(MATRIX.read_text())
    audit = json.loads(AUDIT.read_text())
    s39 = parse_s39_rows()
    crops = parse_driver_crop()
    forensic_sha = hashlib.sha256(FORENSIC.read_bytes()).hexdigest()

    slots = audit['slots']  # key '2l4-A12' etc.
    by_sensor = {}
    for key, v in slots.items():
        by_sensor.setdefault(v['sensor'], []).append((v['slot'], v))
    matrix_by_id = {m['id']: m for m in matrix['modes']}

    modes = []
    for sensor_short, entries in sorted(by_sensor.items()):
        sensor = 's5k' + sensor_short
        role = ROLE_OF_SENSOR[sensor]
        crop_list = crops[sensor_short]
        for slot, v in entries:
            mid = f"{sensor_short.upper()}-{v['alias']}"
            mx = matrix_by_id.get(mid)
            timing = v['timing'] or {}
            gated = None
            if 'rear_main_60' in v['stream_state']:
                gated = 'rear_main_60'
            elif 'maximum_modes' in v['stream_state']:
                gated = 'maximum_modes'
            ordinary = v['stream_state'] == 'STREAM_ORDINARY'
            enum_only = v['stream_state'] == 'ENUM_ONLY' or \
                (v['stream_state'].startswith('ENUM_ARMED'))
            if mid in M24A_NEW:
                disposition = 'IMPLEMENTED_PENDING_PHYSICAL_QUALIFICATION'
                classification = 'M24A_SPECIAL_PURPOSE_GATED'
                qualification = ('pending M24B physical qualification; armed only '
                                 'under maximum_modes module parameter')
                detail = ('§39 special-purpose gated row implemented byte-exact from '
                          'the pinned setA source in the rebuilt container; enum-only '
                          'until armed.')
            elif mx:
                classification = mx['classification']
                qualification = mx.get('qualification_status') or 'pending'
                detail = mx.get('detail', '')
                if classification == 'PHYSICALLY_VERIFIED_HISTORICAL':
                    disposition = 'EXISTING_QUALIFIED'
                elif ordinary and not v['preserved_stock_conflict']:
                    disposition = 'EXISTING_PENDING_REQUALIFICATION'
                else:
                    disposition = 'IMPLEMENTED_PENDING_PHYSICAL_QUALIFICATION'
            else:
                classification = 'M22A_GATED'
                qualification = 'pending M24B physical qualification'
                detail = 'Gated row armed by module parameter; source-backed.'
                disposition = 'IMPLEMENTED_PENDING_PHYSICAL_QUALIFICATION'
            if v['preserved_stock_conflict']:
                detail += (' Preserved stock 298-op table conflicts with the pinned '
                           'source expansion (294 ops); enumeration-only, streaming '
                           'qualification deferred to M22B.')
            w, h = (int(x) for x in v['geometry_driver'].split('x'))
            fps = timing.get('fps') or (mx or {}).get('measured_timing_fps')
            rect = crop_list[slot]
            modes.append({
                'sensor': sensor, 'role': role, 'id': mid, 'alias': v['alias'],
                'slot': slot, 'table_id': v['table_id'],
                'width': w, 'height': h, 'resolution': f'{w}x{h}',
                'native_sensor_fps': fps,
                'pixel_rate': timing.get('pixel_rate'),
                'link_freq': timing.get('link_freq'),
                'line_length': timing.get('line_length'),
                'frame_length': timing.get('frame_length'),
                'pd_tail': v['pd_tail'],
                'readout': rect if sensor == 's5k4ha' else {
                    'crop_x': rect['x'], 'crop_y': rect['y'],
                    'crop_w': rect['width'], 'crop_h': rect['height'],
                },
                'stream_state': v['stream_state'],
                'gated_by': gated,
                'enumeration_only': enum_only and not ordinary,
                'disposition': disposition,
                'classification': classification,
                'qualification_status': qualification,
                'detail': detail,
                'production_exposed': bool(ordinary),
                'hardware_controls': ({'autofocus': False, 'ois': False, 'flash': False,
                                       'exposure': True, 'gain': True}
                                      if sensor == 's5k4ha' else None),
                'byte_exact_source': v['mode_byte_exact'],
                'capabilities': {
                    'preview': bool(fps and fps >= 24.0),
                    'photo': True,
                    # Software-encoded recording only; MFC/hardware codec deferred.
                    'video': bool(ordinary and fps and fps >= 24.0),
                },
            })

    # §39 rows with no container slot: blocked / not-applicable dispositions.
    blocked = []
    for rid, row in sorted(s39.items()):
        sensor_short = {'2L4': '2l4', '3P9': '3p9', '3M3': '3m3',
                        '3J1': '3j1', '4HA': '4ha'}[row and rid.split('-')[0]]
        key = f'{sensor_short}-{rid.split("-")[1]}'
        if key in slots:
            continue
        if '-B' in rid:
            disp = ('BLOCKED_CONDITIONAL_MODULE_COMPATIBILITY_INVESTIGATION'
                    if rid == '4HA-B05' else 'NOT_APPLICABLE_TO_TARGET_HARDWARE_SETB')
        elif rid == '4HA-B05' and row['authorization'] == 'MODULE_COMPATIBILITY_REQUIRED':
            disp = 'BLOCKED_MODULE_COMPATIBILITY'
        elif sensor_short == '2l4' and rid.split('-')[1] in ('A18', 'A19'):
            disp = 'BLOCKED_INSUFFICIENT_EVIDENCE_DRAM_SECTION'
        else:
            disp = 'IMPLEMENTATION_MISSING_SOURCE_PRESENT'
        blocked.append({'id': rid, 'sensor': 's5k' + sensor_short,
                        'role': ROLE_OF_SENSOR['s5k' + sensor_short],
                        'geometry': row['geometry'], 'fps': row['fps'],
                        'disposition': disp,
                        'authorization': row['authorization'],
                        'physical': row['physical']})

    # Container identities.
    containers = {}
    for sensor_short in ('2l4', '3p9', '3m3', '3j1', '4ha'):
        raw = (ROOT / f'pwn/s5k-firmware-out/s5k{sensor_short}.s5k').read_bytes()
        ver, model, rev, tables, bursts = struct.unpack_from('<HHHHH', raw, 8)
        containers['s5k' + sensor_short] = {
            'file': f's5k{sensor_short}.s5k',
            'sha256': hashlib.sha256(raw).hexdigest(),
            'size': len(raw), 'version': ver, 'model_id': SENSOR_IDS['s5k' + sensor_short],
            'revision': SENSOR_REVS['s5k' + sensor_short],
            'tables': tables, 'bursts': bursts,
        }

    sensors = {}
    for sensor in ('s5k2l4', 's5k3p9', 's5k3m3', 's5k3j1', 's5k4ha'):
        smodes = [m for m in modes if m['sensor'] == sensor]
        native = max(smodes, key=lambda m: m['width'] * m['height'])
        sensors[sensor] = {
            'role': ROLE_OF_SENSOR[sensor], 'label': LABEL_OF_SENSOR[sensor],
            'container': containers[sensor],
            'native_resolution': native['resolution'],
            'native_sensor_fps': native['native_sensor_fps'],
            'mode_count': len(smodes),
        }

    # Seven profiles — deterministic pins onto real source-backed modes with
    # fallback chains; the loader snaps to the first available candidate.
    def pin(role, preview, photo, video, fallback=None):
        return {'preview': preview, 'photo': photo, 'video': video,
                'fallback_preview': (fallback or {}).get('preview'),
                'fallback_photo': (fallback or {}).get('photo'),
                'fallback_video': (fallback or {}).get('video')}

    profiles = {
        'balanced': {
            'label': 'Balanced',
            'description': 'Everyday default: responsive preview, full-resolution '
                           'stills, 1080p-class software recording.',
            'roles': {
                'rear_main': pin('rear_main', '2L4-A06', '2L4-A08', '2L4-A02'),
                # Owner-pinned everyday rear-ultrawide configuration (§08):
                # 2304x1728 @ 60 FPS, physically verified historical.
                'rear_wide': pin('rear_wide', '3P9-A10', '3P9-A05', '3P9-A11'),
                'rear_tele': pin('rear_tele', '3M3-A07', '3M3-A01', '3M3-A07'),
                'front_main': pin('front_main', '3J1-A14', '3J1-A00', '3J1-A19'),
                'front_aux': pin('front_aux', '4HA-A00', '4HA-A00', '4HA-A00'),
            },
        },
        'performance': {
            'label': 'Performance',
            'description': 'Highest-FPS ordinary streaming per sensor; rear-main 60 fps '
                           'requires the rear_main_60 module gate.',
            'roles': {
                'rear_main': pin('rear_main', '2L4-A01', '2L4-A08', '2L4-A01'),
                'rear_wide': pin('rear_wide', '3P9-A10', '3P9-A05', '3P9-A11'),
                'rear_tele': pin('rear_tele', '3M3-A07', '3M3-A01', '3M3-A07'),
                'front_main': pin('front_main', '3J1-A19', '3J1-A00', '3J1-A19'),
                'front_aux': pin('front_aux', '4HA-A00', '4HA-A00', '4HA-A00'),
            },
        },
        'maximum_quality': {
            'label': 'Maximum Quality',
            'description': 'Largest source-backed stills; high-resolution preview. '
                           'Gated full-readout rows join when maximum_modes is armed.',
            'roles': {
                'rear_main': pin('rear_main', '2L4-A02', '2L4-A08', '2L4-A02'),
                'rear_wide': pin('rear_wide', '3P9-A01', '3P9-A05', '3P9-A01'),
                'rear_tele': pin('rear_tele', '3M3-A01', '3M3-A01', '3M3-A01'),
                'front_main': pin('front_main', '3J1-A02', '3J1-A00', '3J1-A02'),
                'front_aux': pin('front_aux', '4HA-A00', '4HA-A00', '4HA-A00'),
            },
        },
        'high_resolution_video': {
            'label': 'High-resolution Video',
            'description': 'Largest-geometry recording modes. Software encoding only; '
                           'MFC hardware codec deferred outside Camageddon.',
            'roles': {
                'rear_main': pin('rear_main', '2L4-A01', '2L4-A08', '2L4-A01'),
                'rear_wide': pin('rear_wide', '3P9-A01', '3P9-A05', '3P9-A01'),
                'rear_tele': pin('rear_tele', '3M3-A01', '3M3-A02', '3M3-A01'),
                'front_main': pin('front_main', '3J1-A20', '3J1-A00', '3J1-A20'),
                'front_aux': pin('front_aux', '4HA-A00', '4HA-A00', '4HA-A00'),
            },
        },
        'slow_motion': {
            'label': 'Slow Motion',
            'description': 'Native readout >= 120 fps. Most rows are gated behind '
                           'maximum_modes pending M24B physical qualification.',
            'roles': {
                # rear_wide A13 1152x864@112 is ordinary production; the rest arm.
                'rear_main': pin('rear_main', '2L4-A12', '2L4-A13', '2L4-A12',
                                {'preview': '2L4-A06', 'photo': '2L4-A08',
                                 'video': '2L4-A02'}),
                'rear_wide': pin('rear_wide', '3P9-A13', '3P9-A12', '3P9-A13'),
                'rear_tele': pin('rear_tele', '3M3-A08', '3M3-A05', '3M3-A08',
                                {'preview': '3M3-A07', 'photo': '3M3-A01',
                                 'video': '3M3-A07'}),
                'front_main': pin('front_main', '3J1-A09', '3J1-A00', '3J1-A10',
                                {'preview': '3J1-A14', 'photo': '3J1-A00',
                                 'video': '3J1-A19'}),
                'front_aux': pin('front_aux', '4HA-A06', '4HA-A00', '4HA-A06',
                                {'preview': '4HA-A00', 'photo': '4HA-A00',
                                 'video': '4HA-A00'}),
            },
        },
        'low_power': {
            'label': 'Low Power',
            'description': 'Smallest-area ordinary streaming to cut sensor/MIPI load.',
            'roles': {
                'rear_main': pin('rear_main', '2L4-A07', '2L4-A06', '2L4-A06'),
                'rear_wide': pin('rear_wide', '3P9-A13', '3P9-A12', '3P9-A13'),
                'rear_tele': pin('rear_tele', '3M3-A06', '3M3-A09', '3M3-A09'),
                'front_main': pin('front_main', '3J1-A18', '3J1-A17', '3J1-A17'),
                # 4HA has no sub-3104 ordinary row; A00 is the only baseline.
                'front_aux': pin('front_aux', '4HA-A00', '4HA-A00', '4HA-A00'),
            },
        },
        'pro_custom': {
            'label': 'Pro / Custom',
            'description': 'Direct native mode selection including gated rows when '
                           'armed; manual exposure/gain/focus controls exposed.',
            'roles': {},  # loader exposes every modelled mode for this role.
        },
    }

    features = {}
    hardware_controls = matrix.get('hardware_controls', {})
    for f in matrix['features']:
        features.setdefault(f['sensor'], []).append(
            {'feature': f['feature'], 'status': f['status'], 'detail': f['detail'],
             'physical_qualification': f.get('physical_qualification')})

    model = {
        'schema': 2,
        'schema_revision': 'm23a',
        'interfaces': {
            'front_main': {'role': 'front_main', 'label': 'Front 1\u00d7', 'sensor': 's5k3j1',
                           'autofocus_ui': 'supported', 'ois_ui': False, 'flash_ui': False},
            'front_aux': {'role': 'front_aux', 'label': 'Front auxiliary',
                          'wide_label': 'Front Wide', 'wide_label_enabled': False,
                          'auxiliary_label': 'Front auxiliary',
                          'autofocus_ui': False, 'ois_ui': False, 'flash_ui': False},
        },
        'optical_evidence': {
            'front_main_fov': 'UNKNOWN', 'front_aux_fov': 'UNKNOWN',
            'wider_than_front_main': 'UNVERIFIED_NO_PAIRED_DEVICE_SAMPLE',
            'wide_label_enabled': False,
            'rule': ('Front Wide label requires qualified paired S5K3J1/S5K4HA '
                     'optical samples at identical handset position/aspect/uncropped '
                     'coverage; resolution and synthetic data are insufficient.'),
        },
        'target': matrix['target'],
        'generated_from': [
            'docs/camera/mission22-capability-matrix.json (61 M22A modes)',
            'docs/camera/mission22-ordered-register-audit.json (71 slots incl. M24A)',
            'camageddon-modes.md §39 controlling PRE24C matrix',
            'drivers/s10-camera-v4l2/s5k-cis.c mode arrays + crop windows',
            'pwn/s5k-firmware-out/*.s5k container identities',
        ],
        'source_authorization': {
            'document': 'camageddon-modes.md',
            'sha256': forensic_sha,
            'controlling_section': '§39 PRE24C matrix (123 rows)',
            'note': ('Source authorization is not physical qualification; every row '
                     'is physically UNQUALIFIED until M24B/M23 qualify it.'),
        },
        'sensors': sensors,
        'modes': modes,
        'blocked_rows': blocked,
        'profiles': profiles,
        'mirroring': {
            'supported': {'preview': True, 'photo': True, 'video': True},
            'gpu_path': 'nuxel-isp (--mirror) DMA-BUF -> GPU with CPU fallback',
            'cpu_fallback': True,
            'defaults': {
                'rear_main': {'preview': False, 'photo': False, 'video': False},
                'rear_wide': {'preview': False, 'photo': False, 'video': False},
                'rear_tele': {'preview': False, 'photo': False, 'video': False},
                'front_main': {'preview': True, 'photo': False, 'video': False},
                'front_aux': {'preview': True, 'photo': False, 'video': False},
            },
            'note': ('Mounting correction is canonical and separate from user mirroring; '
                     'user mirroring applies in final upright image coordinates. Personal '
                     'Nuxel Camera preferences never alter third-party camera output.'),
        },
        'pipeline': {
            'dma_buf': {'supported': True, 'contract': 'DMA-BUF -> GPU -> CPU fallback',
                        'note': 'Not universal zero-copy; software codecs and unsupported '
                                'application interfaces copy. Physical throughput pending M24B.'},
            'software_encoder': {'formats': ['webm/vp8', 'webm/h264'],
                                 'mfc_hardware_codec': 'DEFERRED_OUTSIDE_CAMAGEDDON'},
            'thermal': {'safeguards_active': True,
                        'note': ('MemFd guard caps 60fps->30fps per M22B; thermal '
                                 'endurance measurements pending M24B.')},
            'raw': {'bayer_capture': True, 'dng_writer': 'strip-only, no EXIF orientation tag'},
        },
        'features': features,
        'hardware_controls': hardware_controls,
    }

    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(model, indent=1) + '\n'
    OUT_JSON.write_text(text)
    PWA_COPY.parent.mkdir(parents=True, exist_ok=True)
    PWA_COPY.write_text(text)  # byte-identical bundle copy for the PWA
    print(f'modes={len(modes)} blocked={len(blocked)} '
          f'forensic_sha256={forensic_sha}')
    print(f'wrote {OUT_JSON.relative_to(ROOT)} and {PWA_COPY.relative_to(ROOT)}')


if __name__ == '__main__':
    main()
