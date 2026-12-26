#!/usr/bin/env python3
"""Inventory pinned Samsung setA mode symbols without claiming capture qualification."""
import json
import pathlib
import re
ROOT = pathlib.Path(__file__).resolve().parents[1]
SENSORS = {'s5k2l4':'rear_main','s5k3p9':'rear_wide','s5k3m3':'rear_tele','s5k3j1':'front_main'}
verified = {('s5k2l4',2016,1512,30),('s5k3p9',2304,1728,60),
            ('s5k3m3',2016,1512,30),('s5k3j1',1824,1368,30)}
rows=[]
for sensor,role in SENSORS.items():
    short=sensor[3:]
    path=f'pwn/camera-tables-src/fimc-is-cis-{short}-setA.h'
    data=(ROOT/path).read_text()
    pattern=rf'const u32 (sensor_{short}_setfile_A_(\d+)x(\d+)_(\d+)fps(?:_[A-Za-z0-9_]+)?)\[\]'
    for name,w,h,fps in re.findall(pattern,data):
        w,h,fps=map(int,(w,h,fps))
        state='PHYSICALLY_VERIFIED' if (sensor,w,h,fps) in verified else 'SOURCE_SUPPORTED'
        if sensor=='s5k2l4' and (w,h,fps)==(4032,2268,60) and name.endswith('60fps'):
            state='IMPLEMENTED_OFFLINE'
        if (sensor,w,h,fps) in {('s5k3p9',4608,3456,30),
                                ('s5k3m3',4032,3024,30),
                                ('s5k3j1',3648,2736,30)} and name.endswith(f'{fps}fps'):
            state='IMPLEMENTED_OFFLINE'
        rows.append(dict(sensor=sensor,role=role,mode=name,raw_width=w,raw_height=h,
                         nominal_fps=fps,status=state,source=f'{path}:{name}',
                         physical_qualification='pending' if state!='PHYSICALLY_VERIFIED' else 'prior-mission evidence',
                         processed_resolution_fps=None,recording_resolution_fps=None,
                         dependencies=['matching sensor firmware','CSIS contract','mode-specific physical qualification']))
rows.append(dict(sensor='s5k4ha',role='front_aux',mode='3104x2326_24fps',
                 raw_width=3104,raw_height=2326,nominal_fps=24,status='PHYSICALLY_VERIFIED',
                 source='docs/camera/mission10-s5k4ha-acceptance.md',physical_qualification='prior-mission evidence',
                 processed_resolution_fps=None,recording_resolution_fps=None,dependencies=[]))
for w,h,fll in [(2744,2056,2138),(3104,1746,2368),(3104,1746,1898),
                (3104,1472,2368),(2328,2328,2368),(768,576,628)]:
    fps=round(278200000/(4880*fll)) if w != 768 else round(278200000/(3688*fll))
    rows.append(dict(sensor='s5k4ha',role='front_aux',mode=f'{w}x{h}_{fps}fps_setA',
                     raw_width=w,raw_height=h,nominal_fps=fps,
                     status='IMPLEMENTED_OFFLINE' if (w,h,fps)==(768,576,120) else 'SOURCE_SUPPORTED',
                     source='drivers/s10-camera-v4l2/s5k-cis.c:s5k4ha_modes; stock setA PLL',
                     physical_qualification='pending',processed_resolution_fps=None,
                     recording_resolution_fps=None,
                     dependencies=['mode-specific timing','CSIS contract','physical qualification']))
result={'target':'SM-G975F beyond2lte rev26','schema':1,'classification_scope':'source modes; physically verified entries cite prior missions only',
        'modes':rows,'application_status':{'v4l2':'IMPLEMENTED_OFFLINE: gated 2L4 60 candidate',
        'pipewire':'BLOCKED: new mode unqualified','gtk':'BLOCKED: new mode unqualified',
        'web_pwa':'BLOCKED: new mode unqualified','third_party':'BLOCKED: new mode unqualified',
        'recording':'BLOCKED: no qualified 4K60 encoder/processing path'},
        'hardware_controls':{'autofocus':'BLOCKED: source and physical control audit incomplete',
        'ois_eis':'BLOCKED: source and physical control audit incomplete',
        'flash_torch':'BLOCKED: physical owner consent required',
        'hdr':'BLOCKED: capture implementation incomplete'}}
features=('autofocus','pdaf','manual_focus','continuous_autofocus','ois','eis',
          'manual_exposure','manual_gain','manual_white_balance','flash','torch',
          'hdr','burst','zoom','lens_distortion','orientation','factory_calibration')
result['features']=[dict(sensor=sensor,role=role,feature=feature,
                         status='IMPLEMENTED_OFFLINE' if feature in ('manual_exposure','manual_gain') else 'BLOCKED',
                         source_evidence='drivers/s10-camera-v4l2/s5k-cis.c:s5k_set_ctrl' if feature in ('manual_exposure','manual_gain') else None,
                         measured_result=None,
                         physical_qualification='pending',
                         dependency='physical range and readback qualification' if feature in ('manual_exposure','manual_gain') else 'exact stock actuator/control contract and safe native implementation')
                    for sensor,role in {**SENSORS,'s5k4ha':'front_aux'}.items()
                    for feature in features]
result['artifacts_sha256']={
    'candidate_s5k2l4_firmware':'ba475c86bd452bcfee0edacc6a04f654ba39967af144652c85514a7caee8ce8c',
    'candidate_s5k3p9_firmware':'143589d7766865d103a426668a88cd8db83d929ca4a1530565963e01e235c959',
    'candidate_s5k_cis_module':'10bacb099fe88d7826495c0de1ebc309fca882b55676f04bdda83fde351c7308',
    'candidate_exynos9820_csis_module':'c04c7b777707547c979c96324511d886144907b701c150117a1d71c52bd5339d',
}
for row in rows:
    row['actual_measured_result']=None if row['status']!='PHYSICALLY_VERIFIED' else 'see prior-mission acceptance document'
    row['artifact_sha256']=(result['artifacts_sha256'].get('candidate_s5k2l4_firmware') if row['sensor']=='s5k2l4'
                            else result['artifacts_sha256'].get('candidate_s5k3p9_firmware') if row['sensor']=='s5k3p9'
                            else None)
result['applications']=[dict(sensor=sensor,role=role,application=app,status='BLOCKED',
                             measured_result=None,physical_qualification='pending',
                             dependency='mode-specific negotiated preview/still/recording and permission regression')
                        for sensor,role in {**SENSORS,'s5k4ha':'front_aux'}.items()
                        for app in ('v4l2','libcamera','pipewire','xdg_camera_portal',
                                    'nuxel_camera_gtk','nuxel_camera_web','gnome_snapshot','nuxel_photos')]
out=ROOT/'docs/camera/mission22-capability-matrix.json'
out.parent.mkdir(parents=True,exist_ok=True)
out.write_text(json.dumps(result,indent=2)+'\n')
print(out,len(rows),'modes')
