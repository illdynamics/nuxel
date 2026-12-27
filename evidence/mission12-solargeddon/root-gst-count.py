#!/usr/bin/env python3
import os,sys,time,json
import gi
gi.require_version("Gst","1.0")
from gi.repository import Gst,GLib
Gst.init(None)
print("REG="+Gst.Registry.get().find_plugin("pipewire").get_filename(),file=sys.stderr)
node=sys.argv[1]; duration=float(sys.argv[2]); fps=float(sys.argv[3])
desc=("pipewiresrc name=src target-object=%s ! video/x-raw,format=NV12,width=1920,height=1080 ! appsink name=sink max-buffers=4 drop=false sync=false emit-signals=true"%node)
p=Gst.parse_launch(desc); sink=p.get_by_name("sink")
st={"buffers":0,"first_wall":None,"last_wall":None,"first_pts":None,"last_pts":None,"dup_pts":0,"invalid_pts":0,"backward_pts":0,"prev_pts":None,"t_s":time.monotonic()}
def cb(sink):
 s=sink.emit("pull-sample"); 
 if not s:return Gst.FlowReturn.OK
 b=s.get_buffer(); now=time.monotonic(); st["buffers"]+=1
 if st["first_wall"] is None:st["first_wall"]=now
 st["last_wall"]=now; pts=b.pts
 if pts is None or pts==Gst.CLOCK_TIME_NONE: st["invalid_pts"]+=1
 else:
  if st["first_pts"] is None:st["first_pts"]=pts
  if st["prev_pts"] is not None:
   if pts==st["prev_pts"]:st["dup_pts"]+=1
   elif pts<st["prev_pts"]:st["backward_pts"]+=1
  st["prev_pts"]=pts;st["last_pts"]=pts
 return Gst.FlowReturn.OK
sink.connect("new-sample",cb);p.set_state(Gst.State.PLAYING);end=time.monotonic()+duration;ctx=GLib.MainContext.default()
while time.monotonic()<end:
 while ctx.pending():ctx.iteration(False)
 time.sleep(.005)
p.set_state(Gst.State.NULL);st["elapsed"]=st["last_wall"]-st["first_wall"] if st["last_wall"] else 0;st["fps"]=st["buffers"]/st["elapsed"] if st["elapsed"] else 0;print(json.dumps(st))
