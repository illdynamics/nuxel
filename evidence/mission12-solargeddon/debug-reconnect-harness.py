#!/usr/bin/env python3
import importlib.util, json, os, subprocess, time
from pathlib import Path
here=Path('/root/cam-m12-final/qual-final')
spec=importlib.util.spec_from_file_location('qualification', here/'qualsensor-rel.py')
q=importlib.util.module_from_spec(spec); spec.loader.exec_module(q)
node=os.environ.get('NUXEL_RECONNECT_NODE','org.nuxel.Camera.debug')
role='rear_main'; s=q.SENSORS[role]; cal=q.profile_for(role,s); marker='/run/nuxel-camera/reconnect-debug.marker'
argv=[q.RUNTIME,'--switch',role,'--command',q.ISP,'1920','1080',str(cal['black_level']),str(cal['white_level']),str(cal['red_gain']),str(cal['green_gain']),str(cal['blue_gain']),node,'0',marker,str(s['w']),str(s['h']),s['dev'],'--ae','--subdev',q.subdev_node(role)]
isp=subprocess.Popen(argv,env=q.ENV,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
print('ISP PID', isp.pid, flush=True)
try:
    deadline=time.monotonic()+8
    while time.monotonic()<deadline:
        if isp.poll() is not None: raise RuntimeError('publisher exited: '+str(isp.returncode))
        try:
            r=subprocess.run(['pw-dump'],env=q.ENV,capture_output=True,text=True,timeout=3)
            print('dump rc',r.returncode,'found',node in r.stdout,'err',r.stderr[-80:],flush=True)
            if node in r.stdout: break
        except Exception as e: print('dump exc',e,flush=True)
        time.sleep(0.5)
    else: raise RuntimeError('node missing')
    print('node ready',flush=True)
    cons=['python3',str(here/'gst-count.py'),'30',node,'30']
    c=subprocess.Popen(cons,env=dict(q.ENV,GST_PLUGIN_PATH='/root/cam-m12-final/solargeddon/gst-probe'),stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
    print('consumer pid',c.pid,flush=True)
    time.sleep(3)
    print('terminating consumer',flush=True); c.terminate()
    try: out,err=c.communicate(timeout=5)
    except Exception as e: print('communicate',e,flush=True); c.kill(); out,err=c.communicate()
    print('killed rc',c.returncode,'out',out[:300],'err',err[:300],flush=True)
    print('final',flush=True)
    f=subprocess.run(['python3',str(here/'gst-count.py'),'10',node,'30'],env=dict(q.ENV,GST_PLUGIN_PATH='/root/cam-m12-final/solargeddon/gst-probe'),capture_output=True,text=True,timeout=25)
    print('final rc',f.returncode,'out',f.stdout[-1000:],'err',f.stderr[-500:],flush=True)
finally:
    q._kill_worker(marker)
    try: out,err=isp.communicate(timeout=5)
    except Exception: isp.terminate();
    try:
        if isp.poll() is None: out,err=isp.communicate(timeout=5)
    except Exception: isp.kill()
    print('isp rc',isp.returncode,'err',err[-1000:] if 'err' in locals() else '',flush=True)
