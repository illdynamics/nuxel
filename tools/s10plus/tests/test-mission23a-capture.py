#!/usr/bin/env python3
"""M23: production provider path with only the V4L2 fd boundary substituted."""
import json, os, pathlib, sys, tempfile, types, unittest
from unittest import mock
ROOT=pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'shell/nuxel-camera-portal')); sys.path.insert(0,str(ROOT/'shell/nuxel-camera-native'))
import nuxel_camera_provider as p

class SubBoundary:
    def __init__(self): self.fmt=[]; self.ctl=[]
    def ioctl(self,fd,req,arg):
        if req==p.VIDIOC_SUBDEV_S_FMT:
            w,h,c=__import__('struct').unpack_from('<III',arg,8); self.fmt.append((fd,w,h,c))
        elif req==0xC008561C:
            cid,val=__import__('struct').unpack_from('<Ii',arg,0); self.ctl.append((cid,val))
            arg[4:8]=arg[4:8]
        elif req==0xC008561B:
            cid=__import__('struct').unpack_from('<I',arg,0)[0]; v=next(v for i,v in reversed(self.ctl) if i==cid); arg[4:8]=__import__('struct').pack('<i',v)
        return 0

class CaptureWiring(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory(); self.d=pathlib.Path(self.t.name)
        p.PRIVACY_POLICY=str(self.d/'privacy'); pathlib.Path(p.PRIVACY_POLICY).write_text('{"blocked":false}')
        p.CAPTURE_MARKER=str(self.d/'capture'); p.VERIFIED_MARKER=str(self.d/'verified')
        p.CAPABILITY_MODEL_PATH=str(ROOT/'configs/nuxel/camera/capability-model.json')
        self.old=os.environ.copy(); os.environ.clear(); os.environ.update(self.old)
        os.environ['NUXEL_CAMERA_CAPABILITY_MODEL']=p.CAPABILITY_MODEL_PATH
        os.environ['NUXEL_CAMERA_MAXIMUM_MODES']='1'; os.environ['NUXEL_CAMERA_MODE_ID']='4HA-A06'
        # Isolated node names; never /dev nodes. Only identity fd passed through mock.
        self.d/'sensor'; self.d/'csis'; self.d/'video'
        for n in ('sensor','csis','video'): (self.d/n).write_text('fixture')
        self.sub=SubBoundary(); self.fd_values={}
    def tearDown(self): self.t.cleanup(); os.environ.clear(); os.environ.update(self.old)
    def test_raw10_production_source_pins_A06_exact_geometry_and_cleans_up(self):
        mode=p._front_aux_mode('4HA-A06')
        source=p.Raw10Source(str(self.d/'video'),buffers=2,sensor_dev=str(self.d/'sensor'),csis_dev=str(self.d/'csis'))
        source.mode_id='4HA-A06'; source.role='front_aux'
        # Substitute every ioctl and OS fd boundary; the provider's production
        # Raw10Source.open path still performs format, slot, size and queue flow.
        seq=[]
        def ioctl(fd,req,arg):
            seq.append((req,len(arg)))
            if req==0xC0145608: arg[0:4]=(2).to_bytes(4,'little')
            elif req==p.VIDIOC_QUERYBUF:
                struct=__import__('struct'); struct.pack_into('<QI',arg,64,0,mode['width']*mode['height']*2+256)
            return self.sub.ioctl(fd,req,arg)
        with mock.patch('os.open',return_value=99), mock.patch('os.close',return_value=None), mock.patch('os.fstat',return_value=types.SimpleNamespace(st_mode=0o020000)), mock.patch('fcntl.ioctl',ioctl), mock.patch('mmap.mmap',return_value=mock.Mock(close=lambda:None)), mock.patch('select.poll'):
            source.open(mode=mode)
        self.assertEqual((source._geometry,source._mode_id),( (768,576),'4HA-A06'))
        # 4HA-A06 is slot 6, MODE_SELECT is 1-based 7.
        self.assertIn((p.S10_CID_MODE_SELECT,7),self.sub.ctl)
        self.assertTrue(any((99,768,576,p.MEDIA_BUS_FMT_SGRBG10_1X10)==x for x in self.sub.fmt))
        source.stop(); source.close(); self.assertFalse(pathlib.Path(p.CAPTURE_MARKER).exists())

if __name__=='__main__': unittest.main()
