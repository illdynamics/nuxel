#!/usr/bin/env python3
"""M23 wiring: shared neutral Front auxiliary label and safe front switching."""
import ast, json, os, pathlib, sys, tempfile, types, unittest
ROOT=pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'shell/nuxel-camera-native')); sys.path.insert(0,str(ROOT/'shell/nuxel-camera-portal'))

def load_gtk(path):
    gi=types.ModuleType('gi'); gi.require_version=lambda *a:None
    repo=types.ModuleType('gi.repository')
    class NS:
        def __getattr__(self,k): return type(k,(),{})
    for n in ('Gtk','GLib','Gio','Gdk','Graphene','Adw'): setattr(repo,n,NS())
    sys.modules['gi']=gi; sys.modules['gi.repository']=repo
    tree=ast.parse((ROOT/'shell/nuxel-camera-native/nuxel_camera_native.py').read_text())
    tree.body=[n for n in tree.body if isinstance(n,(ast.Assign,ast.FunctionDef,ast.Import,ast.ImportFrom,ast.Try,ast.ClassDef,ast.Expr))]
    m=types.ModuleType('m23_gtk'); m.__file__=str(ROOT/'shell/nuxel-camera-native/nuxel_camera_native.py')
    os.environ['NUXEL_CAMERA_PREFERENCES']=str(path)
    exec(compile(tree,'nuxel_camera_native.py','exec'),m.__dict__); return m

class Wiring(unittest.TestCase):
    def test_front_1x_and_neutral_auxiliary_not_wide(self):
        m=json.loads((ROOT/'configs/nuxel/camera/capability-model.json').read_text())
        self.assertEqual(m['interfaces']['front_aux']['wide_label_enabled'],False)
        self.assertEqual(m['optical_evidence']['front_aux_fov'],'UNKNOWN')
        self.assertEqual(m['optical_evidence']['wider_than_front_main'],'UNVERIFIED_NO_PAIRED_DEVICE_SAMPLE')
        for r in m['modes']: self.assertFalse(r['id'].endswith('-B05'))
        p=next(x for x in m['blocked_rows'] if x['id']=='4HA-B05')
        self.assertEqual(p['authorization'],'MODULE_COMPATIBILITY_REQUIRED')
    def test_gtk_camera_requires_portal_fd(self):
        from unittest.mock import Mock
        with tempfile.TemporaryDirectory() as t:
            g = load_gtk(pathlib.Path(t)/'p.json')
            g.Gio, g.GLib = Mock(), Mock()
            bus = g.Gio.bus_get_sync.return_value
            reply, fds = Mock(), Mock()
            reply.unpack.return_value = (1,)
            fds.get_length.return_value = 2
            fds.get.return_value = 17
            call = bus.call_with_unix_fd_list_sync
            call.return_value = (reply, fds)
            self.assertEqual(g.camera_remote(), 17)
            self.assertEqual(call.call_args.args[2:4], ('org.freedesktop.portal.Camera', 'OpenPipeWireRemote'))
            fds.get.assert_called_once_with(1)
            for handle in (-1, 2):
                reply.unpack.return_value = (handle,)
                with self.assertRaises(RuntimeError):
                    g.camera_remote()
            call.side_effect = PermissionError
            with self.assertRaises(PermissionError):
                g.camera_remote()

    def test_gtk_labels_cannot_claim_wide(self):
        with tempfile.TemporaryDirectory() as t:
            g=load_gtk(pathlib.Path(t)/'p.json'); roles=dict(g.wired_roles(g.CAMERA_MODEL))
            self.assertEqual(roles['front_main'],'Front 1× · S5K3J1')
            self.assertEqual(roles['front_aux'],'Front auxiliary · S5K4HA')
            self.assertNotIn('Wide',roles['front_aux'])
    def test_front_aux_does_not_publish_unsupported_controls(self):
        m=json.loads((ROOT/'configs/nuxel/camera/capability-model.json').read_text())
        self.assertEqual(m['interfaces']['front_aux']['autofocus_ui'],False)
        self.assertEqual(m['interfaces']['front_aux']['ois_ui'],False)
        self.assertEqual(m['interfaces']['front_aux']['flash_ui'],False)
    def test_mode_change_recording_guard_through_real_gtk_method(self):
        with tempfile.TemporaryDirectory() as t:
            g=load_gtk(pathlib.Path(t)/'p.json')
            class L:
                def __init__(self): self.text=''
                def set_text(self,x): self.text=x
            class DD:
                def get_selected(self): return 1
            obj=types.SimpleNamespace(_recording=True,_role='front_aux',_message=L(),
                                      _prefs_for_role=g.CameraNativeWindow._prefs_for_role,
                                      _populate_mode_dropdowns=lambda:None,_apply_role_preferences=lambda:None)
            g.CameraNativeWindow._mode_option_changed(obj,'preview',DD())
            self.assertIn('Stop recording',obj._message.text)
            g.CameraNativeWindow._profile_changed(obj); self.assertIn('Stop recording',obj._message.text)
    def test_gtk_switch_submits_role_to_bridge_and_pref_isolated(self):
        with tempfile.TemporaryDirectory() as t:
            g=load_gtk(pathlib.Path(t)/'p.json')
            import threading
            calls=[]
            class L:
                def __init__(self): self.text=''
                def set_text(self,x): self.text=x
            class Lens:
                def __init__(self): self.idx=4
                def get_selected(self): return self.idx
                def set_selected(self,x): self.idx=x
            class Pic:
                def set_mirrored(self,x): pass
            class SyncEvent:
                def wait(self): return True
            def async_call(fn, done):
                fn(); done({'success':True,'role':'front_aux','requested_at_ns':1,'runtime_generation':2})
            obj=types.SimpleNamespace(
                _role='front_main',_role_setting=False,_lens=Lens(),_recording=False,_finishing=False,_message=L(),
                _wired_roles=g.wired_roles(g.CAMERA_MODEL),_generation=1,
                _expected_ns=0,_expected_generation=None,
                _stop_stream=lambda:None,_buttons=lambda:None,
                _picture=Pic(),_apply_role_preferences=lambda:None,
                _async=lambda fn,done:done(fn()),
                _request=lambda rec:calls.append(('starts',obj._role,rec)))
            g.bridge_call=lambda method,role: (calls.append((method,role)) or
                {'success':True,'role':role,'requested_at_ns':1,'runtime_generation':2})
            g.CameraNativeWindow._role_changed(obj)
            self.assertEqual(obj._role,'front_aux')
            self.assertEqual(calls[0],('CameraSelectRole','front_aux'))
            self.assertEqual(calls[1],('starts','front_aux',False))
            # Stop during recording refuses both roles (UI sensitivity + guard).
            obj._recording=True
            calls.clear(); before=obj._role; obj._role='front_main'
            g.CameraNativeWindow._role_changed(obj)
            self.assertEqual(calls,[])
            self.assertEqual(obj._role,'front_main')

    def test_pwa_calls_shared_labels_and_blocks_unsafe_changes(self):
        js=(ROOT/'pwa/nuxel-apps/camera-gallery/js/camera.js').read_text()
        self.assertIn('state.model.roleLabel(item.id)',js)
        self.assertIn('Stop recording before changing the physical lens',js)
        self.assertIn('Stop recording before changing the camera configuration',js)
if __name__=='__main__': unittest.main()
