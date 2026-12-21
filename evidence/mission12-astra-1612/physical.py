import importlib.util, os, json
s=importlib.util.spec_from_file_location('qual','/root/pw-fix/qualsensor-rel.py')
q=importlib.util.module_from_spec(s); s.loader.exec_module(q)
q.ENV.update(XDG_RUNTIME_DIR='/root/pw1612/run2',PIPEWIRE_RUNTIME_DIR='/root/pw1612/run2',GST_PLUGIN_PATH='/root/pw1612/inst/lib64/gstreamer-1.0',GST_REGISTRY='/root/pw1612/astra/gst-registry.bin')
for i in range(2):
 r=q.run_preview('front_main',q.SENSORS['front_main'],60,'/run/nuxel-camera/astra1612.marker')
 print(json.dumps({'run':i+1,**r}),flush=True)
