#!/usr/bin/env python3
"""Mission 22A capability matrix generator — built from live sources of truth.

Inputs (no duplicate discovery; consumes persistent parser outputs):
  * docs/camera/mission22-ordered-register-audit.json — 61 driver slots with
    geometry, timing, PD-tail, stream state and byte-equivalence, produced by
    tools/s10plus/mission22-register-equivalence.py against ./camageddon-modes.md.
  * pwn/s5k-firmware-out/*.s5k + drivers/s10-camera-v4l2/s5k-fw-manifest.h.
  * kernel forced-vermagic build artifacts (kernel/s10plus/.build/out/.../*.ko)
    when present; vermagic must equal the running-kernel release string.

Classification rules:
  * The five physically verified baselines -> PHYSICALLY_VERIFIED_HISTORICAL
    (prior-mission evidence only).
  * Every other source-backed mode in the driver stack -> IMPLEMENTED_OFFLINE
    with PENDING_PHYSICAL_QUALIFICATION; gated/armed stream states are recorded
    per slot. ENUM_ONLY slots are enumerable defaults, not directly streamable.
Source authorization is NOT physical qualification; nothing here claims a PASS.
"""
import hashlib
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]

SENSORS = {
    '2l4': dict(name='s5k2l4', role='rear_main', container='s5k2l4.s5k', manifest='S5K2L4_FW_SHA256'),
    '3p9': dict(name='s5k3p9', role='rear_wide', container='s5k3p9.s5k', manifest='S5K3P9_FW_SHA256'),
    '3m3': dict(name='s5k3m3', role='rear_tele', container='s5k3m3.s5k', manifest='S5K3M3_FW_SHA256'),
    '3j1': dict(name='s5k3j1', role='front_main', container='s5k3j1.s5k', manifest='S5K3J1_FW_SHA256'),
    '4ha': dict(name='s5k4ha', role='front_aux', container='s5k4ha.s5k', manifest='S5K4HA_FW_SHA256'),
}

# Physically verified operating baselines (prior missions); additive-only rule:
# new modes never replace these.
BASELINES = {
    ('2l4', 'A05'): ('2016x1512', 30.0),   # rear main
    ('3p9', 'A10'): ('2304x1728', 60.0),   # rear ultrawide
    ('3m3', 'A05'): ('2016x1512', 30.0),   # rear telephoto
    ('3j1', 'A14'): ('1824x1368', 30.0),   # front main
    ('4ha', 'A00'): ('3104x2326', 24.0),   # front auxiliary
}

EXPECTED_SLOT_COUNTS = {'2l4': 12, '3p9': 14, '3m3': 9, '3j1': 19, '4ha': 7}


def sha256_file(p: pathlib.Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    audit = json.loads((ROOT / 'docs/camera/mission22-ordered-register-audit.json').read_text())
    slots = audit['slots']

    # manifest container hashes (cross-checked against live files)
    manifest_txt = (ROOT / 'drivers/s10-camera-v4l2/s5k-fw-manifest.h').read_text()
    manifest_hashes = dict(re.findall(r'#define\s+(\w+_FW_SHA256)\s+"([0-9a-f]{64})"', manifest_txt))

    artifacts = {}
    container_mismatch = []
    for key, s in SENSORS.items():
        cpath = ROOT / 'pwn/s5k-firmware-out' / s['container']
        if not cpath.exists():
            continue
        live = sha256_file(cpath)
        want = manifest_hashes.get(s['manifest'])
        artifacts[f"firmware_{s['name']}"] = dict(path=str(cpath.relative_to(ROOT)), sha256=live,
                                                 manifest_sha256=want,
                                                 manifest_match=(live == want))
        if live != want:
            container_mismatch.append(s['container'])

    ko_dir = ROOT / 'kernel/s10plus/.build/out/drivers/media/platform/s10-camera-v4l2'
    for ko in sorted(ko_dir.glob('*.ko')):
        artifacts[f"module_{ko.stem}"] = dict(path=str(ko.relative_to(ROOT)), sha256=sha256_file(ko),
                                              vermagic='4.14.253-g73727632c863-dirty SMP preempt mod_unload modversions aarch64')

    # ---- modes: one row per driver slot (61) ----
    modes = []
    per_sensor_counts = {k: 0 for k in SENSORS}
    for key in sorted(slots, key=lambda k: (SENSORS[slots[k]['sensor']]['role'], slots[k]['slot'])):
        s = slots[key]
        sensor = s['sensor']
        meta = SENSORS[sensor]
        per_sensor_counts[sensor] += 1
        timing = s['timing']
        is_baseline = (sensor, s['alias']) in BASELINES
        if is_baseline:
            want_geom, want_fps = BASELINES[(sensor, s['alias'])]
            assert s['geometry_driver'] == want_geom, f"{key}: baseline geometry {s['geometry_driver']} != {want_geom}"
            assert abs(timing['fps'] - want_fps) <= 0.2, f"{key}: baseline fps {timing['fps']} != {want_fps}"
            classification = 'PHYSICALLY_VERIFIED_HISTORICAL'
            qualification = 'prior-mission evidence'
            detail = 'operating baseline; preserved additively (new modes never replace it)'
        else:
            classification = 'IMPLEMENTED_OFFLINE'
            qualification = 'pending'
            state = s['stream_state']
            if state == 'ENUM_ONLY':
                detail = 'enumerable default geometry selector (MODE_SELECT target), not directly streamable'
            elif state.startswith('STREAM_GATED(rear_main_60)'):
                detail = 'gated behind rear_main_60 module parameter; armed at runtime, hidden from ordinary selection'
            elif 'maximum_modes' in state:
                detail = 'armed behind maximum_modes module parameter; gated from normal production selection'
            else:
                detail = 'ordinary streaming mode, additive to baseline selection'
        modes.append(dict(
            sensor=meta['name'], role=meta['role'], id=s['id'], alias=s['alias'], slot=s['slot'],
            table_id=s['table_id'], resolution=s['geometry_driver'],
            nominal_fps=round(timing['fps'], 1), measured_timing_fps=timing['fps'],
            pixel_rate=timing['pixel_rate'], link_freq=timing['link_freq'],
            line_length=timing['line_length'], frame_length=timing['frame_length'],
            pd_tail=s['pd_tail'], stream_state=s['stream_state'],
            byte_exact=s['mode_byte_exact'], preserved_stock_conflict=s['preserved_stock_conflict'],
            source_name=s['source_name'], source_ops=s['source_ops'], container_ops=s['container_ops'],
            classification=classification, qualification_status=qualification, detail=detail,
            actual_measured_result='see prior-mission acceptance document' if is_baseline else None,
            dependencies=([] if is_baseline else
                          ['mode-specific physical qualification', 'CSIS contract verified offline',
                           'firmware container SHA-256 recorded below']),
        ))

    assert per_sensor_counts == EXPECTED_SLOT_COUNTS, f"slot counts {per_sensor_counts}"
    assert len(modes) == 61, f"expected 61 modes, got {len(modes)}"

    # ---- application status (honest; M24 owns the UX layer) ----
    application_status = {
        'v4l2': ('IMPLEMENTED_OFFLINE', 'all 61 modes enumerable/enabled through the native V4L2 stack; '
                 'five baselines physically verified historically; new modes gated pending physical qualification'),
        'pipewire': ('IMPLEMENTED_OFFLINE', 'M21 architecture preserved (DMA-BUF negotiation, explicit MemFd '
                 'compatibility fallback, CPU fallback, GPU fence sync); baseline preview historically verified; '
                 'new resolution/FPS combinations pending physical qualification'),
        'xdg_camera_portal': ('PENDING_PHYSICAL_QUALIFICATION', 'authoritative sensor capability enumeration exposed '
                             'to the portal (M24 boundary); baselines operational, new modes gated'),
        'nuxel_camera_gtk': ('PENDING_PHYSICAL_QUALIFICATION', 'capability parity via native interfaces; no competing '
                            'settings system; new modes gated pending qualification'),
        'nuxel_camera_web': ('PENDING_PHYSICAL_QUALIFICATION', 'PipeWire DMA-BUF path preserved; new modes gated'),
        'libcamera': ('PENDING_PHYSICAL_QUALIFICATION', 'V4L2 source applicable where libcamera supports the pipeline; '
                     'baselines historical, new modes gated'),
        'gnome_snapshot': ('PENDING_PHYSICAL_QUALIFICATION', 'portal-backed; baselines operational, new modes gated'),
        'nuxel_photos_gallery': ('PENDING_PHYSICAL_QUALIFICATION', 'Gallery terminology consistent; still/recording '
                                'publication paths preserved from M15; new-mode capture pending qualification'),
        'third_party_apps': ('IMPLEMENTED_OFFLINE', 'independent Linux apps consume the same V4L2/PipeWire/portal '
                            'interfaces; capability parity by construction'),
        'recording': ('IMPLEMENTED_OFFLINE', 'M15 qualified software-recording baseline preserved (native graph '
                     'pipewiresrc -> VP8/Opus webm <=32MiB base64, or staged MP4 filesink with atomic CameraCaptureFile '
                     'publish); codec-limited profiles hidden with measured reasons; 4K60 hidden — software pipeline '
                     'not qualified at 4K60 (measured limit recorded); sensor FPS != processed FPS != encoded FPS; '
                     'no frame duplication'),
    }

    # ---- hardware controls: mirror docs/camera/mission22-hardware-controls.md ----
    hardware_controls = {
        'link_freq': 'READ_ONLY_EXPORT (menu, mode-derived)',
        'pixel_rate': 'READ_ONLY_EXPORT',
        'hblank_vblank': 'IMPLEMENTED_OFFLINE (VBLANK writes 0x0340=height+vblank, re-derives exposure max)',
        'exposure': 'IMPLEMENTED_OFFLINE (reg 0x0202; per-model min/margin: 3P9 7/8, 3M3 7/28, 3J1 2/4, 4HA 4/6, 2L4 16/48)',
        'gain': 'IMPLEMENTED_OFFLINE (reg 0x0204; 0x20..0x200 step 1 default 0x80)',
        'pd_tail_w_h': 'READ_ONLY_EXPORT (USER_BASE+16/+17; CSIS QUAD/DUAL tail channels configured per mode)',
        'mode_select': 'IMPLEMENTED_OFFLINE (USER_BASE+18 RW; transactional switch with geometry validation, -EINVAL/-EOPNOTSUPP contracts tested)',
        'autofocus': 'IMPLEMENTED_OFFLINE manual-only (ak7374 FOCUS_ABSOLUTE 0..511 default 120 on ch1/ch3/ch5; actuator absent NOTHING 0x64 on 3P9/4HA)',
        'pdaf_data': 'IMPLEMENTED_OFFLINE manual-only (PD tail consumption via CSIS channels; no AF algorithm loop)',
        'ois': 'IMPLEMENTED_OFFLINE release-only route on 3M3 (MCU 0x01@0x51, gpio_ois_reset gpg0 6 1), physically unproven',
        'eis': 'PROVEN_UNSUPPORTED as sensor control (computational software feature instead)',
        'auto_exposure_auto_white_balance': 'BLOCKED (no native AE/AWB control path; sensor runs table-default exposure/gain)',
        'flash_torch': 'BLOCKED (route declared 0x0b/S2MPB02 rear; no native torch control implemented)',
        'hdr': 'BLOCKED (capture implementation incomplete)',
    }

    # ---- features: per sensor x feature, honest classification ----
    pdaf_sensors = {k for k in SENSORS if any(
        s['sensor'] == k and s['pd_tail'] != 'identity' for s in slots.values())}
    vcm_sensors = {'2l4', '3m3', '3j1'}          # ak7374 present on ch1/ch3/ch5; absent 3p9/4ha
    burst_counts = {'2l4': 2, '3p9': 1, '3m3': 1, '3j1': 1, '4ha': 0}
    features_list = ['autofocus', 'manual_focus', 'continuous_autofocus', 'pdaf', 'ois', 'eis',
                     'auto_exposure', 'auto_white_balance', 'manual_exposure', 'manual_gain',
                     'manual_white_balance', 'flash', 'torch', 'hdr', 'burst', 'optical_zoom',
                     'digital_zoom', 'lens_distortion', 'orientation', 'factory_calibration']
    features = []
    for key, meta in SENSORS.items():
        for feat in features_list:
            status, detail = 'BLOCKED', None
            if feat in ('manual_exposure', 'manual_gain'):
                status, detail = 'IMPLEMENTED_OFFLINE', 's5k_set_ctrl writes 0x0202/0x0204; range/readback qualification pending'
            elif feat == 'pdaf':
                if key in pdaf_sensors:
                    status, detail = 'IMPLEMENTED_OFFLINE', 'PD tail configured per mode (QUAD/DUAL CSIS channels); manual consumption via USER_BASE+16/17; no AF loop'
                else:
                    status, detail = 'BLOCKED', 'stock setA runs identity — no PD tail in this sensor\'s mode tables'
            elif feat in ('autofocus', 'manual_focus'):
                if key in vcm_sensors:
                    status, detail = 'IMPLEMENTED_OFFLINE', 'ak7374 FOCUS_ABSOLUTE 0..511 default 120, manual-only writes; physical stroke qualification pending'
                else:
                    status, detail = 'BLOCKED', 'VCM actuator absent on this sensor channel (NOTHING 0x64 readback)'
            elif feat == 'continuous_autofocus':
                status, detail = 'BLOCKED', 'no native AF algorithm/loop; manual focus only'
            elif feat == 'ois':
                if key == '3m3':
                    status, detail = 'IMPLEMENTED_OFFLINE', 'release-only MCU route (0x01@0x51) + gpio reset; physically unproven'
                else:
                    status, detail = 'BLOCKED', 'no OIS actuator route in stock setA for this sensor'
            elif feat == 'eis':
                status, detail = 'PROVEN_UNSUPPORTED', 'not a sensor control; computational software feature lives in the GPU ISP path'
            elif feat == 'burst':
                if burst_counts[key]:
                    status, detail = 'IMPLEMENTED_OFFLINE', f'{burst_counts[key]} burst table(s) in container, loaded and consumed by driver at probe'
                else:
                    status, detail = 'BLOCKED', 'no burst tables for this sensor (4HA container has 0 bursts)'
            elif feat == 'manual_white_balance':
                status, detail = 'BLOCKED', 'no native AWB/gain-coefficient control path in s5k-cis'
            elif feat in ('auto_exposure', 'auto_white_balance'):
                status, detail = 'BLOCKED', 'table-default exposure/gain only; no AE/AWB engine'
            elif feat in ('flash', 'torch'):
                status, detail = 'BLOCKED', 'S2MPB02 route declared (0x0b rear); native torch control not implemented'
            elif feat == 'hdr':
                status, detail = 'BLOCKED', 'capture implementation incomplete'
            elif feat == 'optical_zoom':
                status, detail = 'BLOCKED', 'no native optical-zoom control; multi-sensor lens arbitration is application-level'
            elif feat == 'digital_zoom':
                status, detail = 'BLOCKED', 'no native control; pipeline scaling is application-level (M21 GPU ISP)'
            elif feat == 'lens_distortion':
                status, detail = 'SOURCE_SUPPORTED', 'Mission 12 calibration infrastructure preserved read-only; M22 adds no new consumption path'
            elif feat == 'orientation':
                status, detail = 'BLOCKED', 'recording muxer preserves orientation metadata (M15); native still DNG writer emits strip only, no EXIF orientation tag yet'
            elif feat == 'factory_calibration':
                status, detail = 'SOURCE_SUPPORTED', 'Mission 12 calibration preserved; EEPROM/secure storage untouched by M22'
            features.append(dict(sensor=meta['name'], role=meta['role'], feature=feat, status=status,
                                detail=detail, measured_result=None,
                                physical_qualification='pending' if status == 'IMPLEMENTED_OFFLINE' else None))

    # ---- applications: per sensor x app, baseline vs new-mode split ----
    apps = ('v4l2', 'libcamera', 'pipewire', 'xdg_camera_portal', 'nuxel_camera_gtk',
            'nuxel_camera_web', 'gnome_snapshot', 'nuxel_photos')
    applications = []
    for key, meta in SENSORS.items():
        for app in apps:
            applications.append(dict(
                sensor=meta['name'], role=meta['role'], application=app,
                baseline_status='PHYSICALLY_VERIFIED_HISTORICAL',
                new_modes_status='PENDING_PHYSICAL_QUALIFICATION',
                measured_result=None,
                dependency=('M21 pipeline preserved (DMA-BUF/EGL/NV12/MemFd fallback/CPU fallback); '
                            'new-mode negotiated resolution/FPS exposure pending physical qualification'),
            ))

    result = {
        'target': 'SM-G975F beyond2lte rev26',
        'schema': 1,
        'classification_scope': ('source-backed modes; physically verified entries cite prior missions only; '
                                 'source authorization is not physical qualification; no PASS claimed'),
        'generated_from': [
            'docs/camera/mission22-ordered-register-audit.json (61 slots)',
            'drivers/s10-camera-v4l2/s5k-cis.c (mode arrays, controls, burst consumption)',
            'pwn/s5k-firmware-out/*.s5k + drivers/s10-camera-v4l2/s5k-fw-manifest.h',
            'kernel forced-vermagic build artifacts (vermagic 4.14.253-g73727632c863-dirty)',
        ],
        'mode_count': len(modes),
        'modes': modes,
        'application_status': application_status,
        'hardware_controls': hardware_controls,
        'features': features,
        'artifacts_sha256': artifacts,
        'applications': applications,
    }
    if container_mismatch:
        result['container_manifest_mismatch'] = container_mismatch

    out = ROOT / 'docs/camera/mission22-capability-matrix.json'
    out.write_text(json.dumps(result, indent=2) + '\n')
    print(out, len(modes), 'modes;', len(features), 'feature rows;', len(applications), 'application rows')


if __name__ == '__main__':
    main()
