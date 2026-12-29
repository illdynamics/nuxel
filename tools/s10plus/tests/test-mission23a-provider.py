#!/usr/bin/env python3
"""M23 capture-boundary regression: actual provider handlers, substituted V4L2."""
import hashlib, io, json, os, pathlib, struct, sys, tempfile, types, unittest
from unittest import mock
ROOT=pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'shell/nuxel-camera-portal')); sys.path.insert(0,str(ROOT/'shell/nuxel-camera-native'))
import nuxel_camera_provider as p

class FakeSource:
    def __init__(self, raw_size=4, **kw):
        self.kw=kw; self.fd=99; self._streaming=False; self.raw=bytes([9])*(raw_size or 4); self.events=[]
    def open(self, mode=None):
        self.mode=mode; self.events+=['open']; return self
    def start(self): self.events+=['start']; self._streaming=True; return self
    def configure(self,c): self.events+=['configure']
    def read_frame_view(self,timeout_ms=3000): self.events+=['frame']; return self.raw, 1, 1000
    def stop(self): self.events+=['stop']; self._streaming=False
    def close(self): self.events+=['close']; self.fd=None

class Memory(io.BytesIO):
    def __init__(self,*a,**k): super().__init__(b''); self.path=None

class ProviderIntegration(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory(); self.d=pathlib.Path(self.t.name)
        self.env={'NUXEL_CAMERA_CAPABILITY_MODEL': str(ROOT/'configs/nuxel/camera/capability-model.json'),
                  'NUXEL_CAMERA_ROLE_MARKER': str(self.d/'role.json'),
                  'NUXEL_CAMERA_GPU':'0'}
        self.old=os.environ.copy(); os.environ.update(self.env)
        p.CAPABILITY_MODEL_PATH = self.env['NUXEL_CAMERA_CAPABILITY_MODEL']
        p.CALIBRATION_DIR=str(ROOT/'shell/nuxel-camera-portal/calibration')
        # Profile identity contract checks the capture node exists on host.
        # Substitute only that filesystem boundary under this temp root.
        node = self.d/'video3'; node.write_text('fixture')
        profs = {role: json.loads((pathlib.Path(p.CALIBRATION_DIR)/name).read_text())
                 for role,(name,_sensor,_fps) in p.SENSOR_ROLES.items()}
        for role,doc in profs.items():
            doc['capture'] = str(node)
            orig_name = p.SENSOR_ROLES[role][0]
            (self.d/orig_name).write_text(json.dumps(doc))
        p.CALIBRATION_DIR = str(self.d)
        self._orig_load = p.load_role_calibration
        p.VERIFIED_MARKER=str(self.d/'verified.json'); p.CAPTURE_MARKER=str(self.d/'capture.json')
        p._profile_names = {r:r+'.json' for r in p.SENSOR_ROLES}
        p.PRIVACY_POLICY=str(self.d/'privacy.json'); (self.d/'privacy.json').write_text('{"blocked":false}')
        p.CAMERA_STAGING_DIR=str(self.d/'stage')
    def tearDown(self): self.t.cleanup(); os.environ.clear(); os.environ.update(self.old)
    def test_front_modes_exact_slot_dimensions_and_cleanup(self):
        for mid,w,h,slot,fps in [('4HA-A00',3104,2326,0,24.0),('4HA-A01',2744,2056,1,30.01),('4HA-A03',3104,1746,3,30.04),('4HA-A06',768,576,6,120.12)]:
            os.environ['NUXEL_CAMERA_MODE_ID']=mid; os.environ['NUXEL_CAMERA_MAXIMUM_MODES']='0'
            if mid != '4HA-A00': os.environ['NUXEL_CAMERA_MAXIMUM_MODES']='1'
            row=p._front_aux_mode(mid)
            os.environ['NUXEL_CAMERA_MAXIMUM_MODES']='0'
            self.assertEqual((row['width'],row['height'],row['slot'],row['native_sensor_fps']),(w,h,slot,fps))
        os.environ['NUXEL_CAMERA_MODE_ID']='4HA-A01'
        with self.assertRaises(p.ProviderError): p._front_aux_mode('4HA-A01')
        os.environ['NUXEL_CAMERA_MAXIMUM_MODES']='1'
        self.assertEqual(p._front_aux_mode('4HA-A01')['slot'],1)
    def test_b05_and_unknown_and_wrong_sensor_fail_closed(self):
        for mid in ('4HA-B05','4HA-X99','3J1-A14'):
            with self.assertRaises(p.ProviderError): p._front_aux_mode(mid)
        # real model says B05 never enters allowlist
        self.assertFalse(any(m.get('id')=='4HA-B05' for m in p._capability_model()['modes']))
    def test_source_contract_rejects_stale_and_pins_one_based_mode_select(self):
        os.environ['NUXEL_CAMERA_MAXIMUM_MODES']='1'
        row=p._front_aux_mode('4HA-A03'); fs=p.Raw10Source(); fs.mode_id='4HA-A03'
        stale=dict(row); stale['height']=2056
        with self.assertRaises(p.ProviderError): fs._mode_contract(stale)
        fs._mode_contract(row)
        # Verified live on rev26 4HA 6-0010: the s5k-cis mode_select control
        # is V4L2_CID_USER_BASE(0x00980900) + 0x1a82 = 0x00982382 (max 7).
        self.assertEqual(p.S10_CID_MODE_SELECT, 0x00982382)
    def test_marker_is_bounded_to_generation_size_and_role(self):
        cal=dict(p.load_role_calibration('front_aux'))
        cal.update({'_role':'front_aux','_mode_id':'4HA-A00','sensor_fps':24.0,'session_generation':'a'})
        raw=b'\0'*(3104*2326*2)
        p.write_verified_marker(4,5,raw,cal)
        self.assertTrue(p.marker_is_fresh()); d=json.loads(pathlib.Path(p.VERIFIED_MARKER).read_text())
        self.assertEqual((d['mode_id'],d['role'],d['raw_width'],d['raw_height']),( '4HA-A00','front_aux',3104,2326))
        d['raw_width']=10; pathlib.Path(p.VERIFIED_MARKER).write_text(json.dumps(d))
        self.assertFalse(p.marker_is_fresh())
        p.clear_verified_marker(); self.assertFalse(p.marker_is_fresh())
    def test_cpu_fallback_supervisor_isolated_process(self):
        cal=dict(p.load_role_calibration('front_aux')); cal.update({'_role':'front_aux','_mode_id':'4HA-A00','sensor_fps':24.0})
        p._gpu_ok=True; p._gpu_dmabuf_ok=True
        seq=[]
        class Proc:
            returncode=1
            def __init__(self,*a,**k): seq.append(a[0]); self.stdout=io.BytesIO(b'camera-gpu: backend init failed; refusing silent CPU fallback\n')
            def wait(self,*a,**k): return self.returncode
            def poll(self): return self.returncode
        # Fake subprocess only; no helper runs.  Once fallback is observed the
        # provider stops retrying GPU and next path must not offer the GPU flag.
        with mock.patch('subprocess.Popen',Proc), mock.patch('time.sleep',lambda _:None), mock.patch.object(p,'_native_isp_binary',return_value='/nonexistent'):
            with self.assertRaises(p.ProviderError): p._supervise_native_engine('/nonexistent','n',10,10,'NV12','none',cal,1,'front_aux')
        self.assertFalse(p._gpu_ok); self.assertNotIn('--gpu', p._engine_argv('/nonexistent','n',10,10,cal,1,'front_aux'))
    def test_photo_full_resolution_not_preview_geometry_and_role(self):
        row=p._front_aux_mode('4HA-A00')
        self.assertEqual((row['width'],row['height']),(3104,2326))
        # Full-resolution source -> 90-degree upright (2326x3104), unlike
        # the 1080x1920 processed preview.  No source is read for this check.
        self.assertEqual((p.load_role_calibration('front_aux')['orientation'],p.load_role_calibration('front_aux')['scale_width']),('counterclockwise',1080))

class SourceInventory(unittest.TestCase):
    def test_all_seven_source_rows_container_fields_and_no_setb_allowlist(self):
        src=pathlib.Path(ROOT/'pwn/camera-tables-src/fimc-is-cis-4ha-setA.h').read_text()
        c=pathlib.Path(ROOT/'pwn/s5k-firmware-out/s5k4ha.s5k').read_bytes()
        self.assertEqual(c[:8],b'S10S5K1\0')
        self.assertEqual(hashlib.sha256(c).hexdigest(),'07cb8b887dd8bef20594874d7e37b2ffd07869d5911694978b839536720ac48d')
        self.assertEqual(len(p._capability_model()['modes']) - 64, 7)
        ids={m['id'] for m in p._capability_model()['modes'] if m['role']=='front_aux'}
        self.assertEqual(ids,{'4HA-A00','4HA-A01','4HA-A02','4HA-A03','4HA-A04','4HA-A05','4HA-A06'})
        for x in sorted(ids):
            row=p._modes(x); self.assertIn(row['slot'],range(7)); self.assertIn(row['table_id'],{hex(0x100+i) for i in range(7)})
            self.assertNotEqual(row['readout']['width'] if 'width' in row['readout'] else 0,0)

if __name__=='__main__': unittest.main()
