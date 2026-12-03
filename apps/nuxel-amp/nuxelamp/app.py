import json, os, sys, threading
from pathlib import Path
import gi
gi.require_version("Gtk","4.0")
gi.require_version("Gst","1.0")
from gi.repository import Gtk, Gdk, Gio, GLib, Gst, Pango
from .model import Queue, Library, EXTENSIONS, local_path, uri, label, playlist_read, playlist_write, scan, atomic_write
from .engine import Engine, FREQS
from .mpris import Mpris
from .interruption import Interruption
from .callwatch import CallWatch
from .widgets import Clock
from .visuals import VisualState, MODES, draw as draw_visual
from .session import SessionLock
from .studio import StudioState, PRESETS as STUDIO_PRESETS
from .studio_ui import StudioView
from .lockvisual import LockVisual, encode
from .metadata import discover
from .platforms import LINUX, assets_directory, data_directory
from .media_volume import MediaVolumeState
from .artwork import extract as extract_artwork
ASSETS=assets_directory()
HOME=data_directory(GLib.get_user_data_dir())
QUEUE_LIMIT=20000
PRESETS={"Flat":[0]*10,"Bass boost":[7,5,3,1,0,0,0,0,0,0],"Rock":[5,3,-2,-3,0,2,4,5,4,2],"Vocal":[-3,-2,0,3,5,4,1,-1,-2,-3],"Electronic":[5,4,1,-2,0,2,3,4,5,4]}
def timefmt(s): return f"{int(s)//60:02}:{int(s)%60:02}"
def box(vertical=False,spacing=4): return Gtk.Box(orientation=Gtk.Orientation.VERTICAL if vertical else Gtk.Orientation.HORIZONTAL,spacing=spacing)
def text(s="",css=None):
    w=Gtk.Label(label=s)
    if css: w.add_css_class(css)
    return w
def button(s,fn,tip=None):
    b=Gtk.Button(label=s); b.connect("clicked",lambda *_:fn())
    if tip:
        b.set_tooltip_text(tip)
        try: b.update_property([Gtk.AccessibleProperty.LABEL],[tip])
        except (TypeError,AttributeError): pass
    return b
def scale(lo,hi,step,value,vertical=False):
    w=Gtk.Scale.new_with_range(Gtk.Orientation.VERTICAL if vertical else Gtk.Orientation.HORIZONTAL,lo,hi,step)
    w.set_draw_value(False); w.set_value(value)
    if vertical: w.set_inverted(True)
    else: w.set_hexpand(True)
    return w
class Amp(Gtk.Application):
    def __init__(self):
        self._record_run=""; self._record_inst="init"
        super().__init__(application_id="org.nuxel.Amp",flags=Gio.ApplicationFlags.HANDLES_OPEN | (Gio.ApplicationFlags.FLAGS_NONE if LINUX else Gio.ApplicationFlags.NON_UNIQUE))
        self.q=Queue(); self.win=None; self.engine=None; self.mpris=None; self.timer=0; self.visual_timer=0
        self.status="Stopped"; self.title="No track loaded"; self.artist=""; self.album=""; self.duration=0; self.generation=0
        self.volume=.8; self.sync=False; self.scan_busy=False
        self.visual_state=VisualState(); self.visual_mode=MODES[0]; self.session_lock=None
        self.session_locked=False; self.visual_active=False; self.playback_hold=False; self.suspend_cookie=0; self.suspend_attempted=False
        self.keep_awake=True; self.vis_expanded=False; self.loaded=False
        self.studio_state=StudioState(); self.studio=None; self.studio_preset=STUDIO_PRESETS[0]; self.studio_autohide=True; self.lock_visual_enabled=False; self.lock_visual=LockVisual(); self.lock_timer=0; self.pcm_active=False
        self.scan_stop=threading.Event()
        self.native_media=None; self.native_attempted=False; self.callwatch=None; self.interruption=Interruption(); self.wants_play=False; self.mobile=None
        self.show_quick_settings_player=True; self.extended_volume_enabled=False; self.extended_volume=0.0; self.max_media_volume=200
        self.media_volume=MediaVolumeState(data_dir=HOME if LINUX else None)
        self._artwork_uri=None; self._volume_sync=0; self._system_volume=None; self._consent_prompted=False; self._revoking=False
        self._lock_thumb=None; self._lock_thumb_armed=False
        self.headphones_guard_armed=True; self._hp_seen=None
    def do_startup(self):
        Gtk.Application.do_startup(self)
        HOME.mkdir(parents=True,exist_ok=True); self.lib=Library(HOME/"library.sqlite")
        try: self.cfg=json.loads((HOME/"state.json").read_text(encoding="utf-8"))
        except (OSError,ValueError): self.cfg={}
        if not isinstance(self.cfg,dict): self.cfg={}
        self.interruption.auto_resume=bool(self.cfg.get("resume_after_call",False))
        self.visual_mode=self.cfg.get("visual_mode",MODES[0])
        if self.visual_mode not in MODES:self.visual_mode=MODES[0]
        self.keep_awake=bool(self.cfg.get("keep_awake_playing",True))
        self.studio_preset=self.cfg.get("studio_preset",STUDIO_PRESETS[0])
        if self.studio_preset not in STUDIO_PRESETS:self.studio_preset=STUDIO_PRESETS[0]
        self.studio_autohide=bool(self.cfg.get("studio_autohide",True));self.lock_visual_enabled=bool(self.cfg.get("lock_visual_enabled",False))
        self.show_quick_settings_player=bool(self.cfg.get("show_quick_settings_player",True))
        self.extended_volume_enabled=bool(self.cfg.get("extended_volume_enabled",False))
        try:self.max_media_volume=int(self.cfg.get("max_media_volume",200))
        except (ValueError,TypeError):self.max_media_volume=200
        self.max_media_volume=max(100,min(200,self.max_media_volume))
        try:self.extended_volume=max(0.0,min(1.0,float(self.cfg.get("extended_volume",0.0))))
        except (ValueError,TypeError):self.extended_volume=0.0
        for u in (self.cfg.get("queue",[]) if isinstance(self.cfg.get("queue",[]),list) else [])[:QUEUE_LIMIT]:
            try:
                if local_path(u).is_file(): self.q.items.append(uri(u))
            except (ValueError,OSError,TypeError): pass
        self.q.shuffle=bool(self.cfg.get("shuffle",False))
        self.q.repeat=self.cfg.get("repeat","None")
        if self.q.repeat not in ("None","Track","Playlist"): self.q.repeat="None"
        # APP-AMP-MULTIMEDIA-05: the authoritative media volume is the shared
        # Nuxel state (0-200%), not a player-local value.  Normalise the legacy
        # per-app config once so old installs keep their level.
        try:self._legacy_volume=float(self.cfg.get("volume",.8))
        except (ValueError,TypeError):self._legacy_volume=.8
        self._legacy_volume=max(0.0,min(2.0,self._legacy_volume))
        seeded=self.media_volume.requested()
        if not self.media_volume.path.exists() and not (self.media_volume.local_path and self.media_volume.local_path.exists()):
            seeded=int(round(self._legacy_volume*100))
            self.media_volume.set_requested(seeded)
        snap=self.media_volume.snapshot()
        self.extended_volume_enabled=bool(snap["extended_volume_authorized"])
        self.max_media_volume=int(snap["max_media_volume"])
        self.volume=snap["effective_percent"]/100.0
        self._sync_consent_cfg(snap)
        provider=Gtk.CssProvider(); provider.load_from_path(str(ASSETS/"classic.css"))
        Gtk.StyleContext.add_provider_for_display(Gdk.Display.get_default(),provider,Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        for name,fn,keys in [("toggle",self.toggle,["space"]),("open",lambda:self.chooser("files"),["<Control>o"]),("quit",self.quit,["<Control>q"]),("eq",self.toggle_eq,["<Control>e"]),("visual",self.toggle_visual,["<Control>v"]),("studio",self.toggle_studio,["<Control>F11"]),("fullscreen",self.toggle_fullscreen,["F11"]),("exit-studio",self.escape_view,["Escape"]),("next",self.next,["<Control>Right"]),("previous",self.previous,["<Control>Left"])]:
            action=Gio.SimpleAction.new(name,None); action.connect("activate",lambda a,p,f=fn:f()); self.add_action(action); self.set_accels_for_action("app."+name,keys)
    def do_activate(self):
        if not self.win:
            self.build()
            try:
                self.engine=Engine(self.event); self.engine.logical_volume(self.media_volume.effective()); self.update_eq(); self.engine.balance(self.balance.get_value())
                if LINUX:
                    self.mpris=Mpris(self)
                    self.session_lock=SessionLock(self.on_session_lock)
                if LINUX and isinstance(self.cfg.get("call_source"),dict):
                    try:self.callwatch=CallWatch(self.cfg["call_source"],self.call_state)
                    except Exception as e:self.notice("Call integration unavailable: "+str(e))
            except Exception as e: self.notice("Audio backend unavailable: "+str(e))
        self.win.present(); self.visibility()
        if not LINUX and self.engine and not self.native_attempted:
            self.native_attempted=True
            GLib.idle_add(self.start_native_media)
    def start_native_media(self):
        try:
            from .native_media import NativeMedia
            self.native_media=NativeMedia(self);self.update_background()
        except Exception as e:self.notice("Native media controls unavailable: "+str(e))
        return False
    def do_open(self,files,n_files,hint):
        self.activate(); self.add_paths([f.get_uri() for f in files],True)
    def do_shutdown(self):
        self.scan_stop.set()
        if self.studio:self.studio.cancel()
        if self.lock_timer:GLib.source_remove(self.lock_timer);self.lock_timer=0
        if self.session_lock:self.session_lock.close()
        self.release_suspend()
        if self.playback_hold:self.release(); self.playback_hold=False
        if self.timer: GLib.source_remove(self.timer)
        if self.visual_timer: GLib.source_remove(self.visual_timer); self.visual_timer=0
        if self.callwatch: self.callwatch.close()
        if self.native_media:self.native_media.close();self.native_media=None
        if self.mpris: self.mpris.close()
        if self.engine: self.engine.close()
        if self.win: self.save()
        Gtk.Application.do_shutdown(self)
    def panel(self,name):
        p=box(True,5); p.add_css_class("panel")
        h=box(); h.add_css_class("chrome")
        logo=Gtk.Picture.new_for_filename(str(ASSETS/"mascot.png")); logo.set_size_request(39,30); logo.set_can_shrink(True)
        h.append(text("///","slashes")); h.append(logo); title=text(name,"heading");
        if name=="Nuxel Amp":title.set_markup('Nuxel <span foreground="#00e9fa">Amp</span>')
        title.set_hexpand(True); title.set_xalign(0); h.append(title)
        p.append(h); return p,h
    def build(self):
        self.win=Gtk.ApplicationWindow(application=self,title="Nuxel Amp"); self.win.set_default_size(550,820)
        # Nuxel already provides navigation; no GTK/compositor title bar.
        self.win.set_decorated(not LINUX)  # Desktop chrome; Nuxel remains immersive.
        self.win.set_size_request(320,400); self.win.add_css_class("amp")
        if not LINUX:
            keys=Gtk.EventControllerKey.new(); keys.connect("key-pressed", self.desktop_key); self.win.add_controller(keys)
        self.win.connect("close-request",self.close_window); self.win.connect("notify::visible",lambda *_:self.visibility())
        self.win.connect("notify::is-active",lambda *_:self.visibility())
        self.win.connect("map",self.on_window_map); self.win.connect("unmap",lambda *_:self.visibility())
        root=box(True,6); root.set_margin_top(5); root.set_margin_start(5); root.set_margin_end(5); root.set_margin_bottom(28)
        self.root=root
        # Keep the player body without a redundant title/close strip.
        p=box(True,5); p.add_css_class("panel"); root.append(p)
        display=box(True,4); display.add_css_class("display"); p.append(display)
        top=box(); self.clock=Clock(); top.append(self.clock)
        self.spectrum=Gtk.DrawingArea(); self.spectrum.set_content_width(90); self.spectrum.set_content_height(43); self.spectrum.set_hexpand(True); self.spectrum.set_draw_func(self.draw); self.spectrum.connect("resize",lambda *_:GLib.idle_add(self.adapt)); top.append(self.spectrum); display.append(top)
        tap=Gtk.GestureClick.new(); tap.connect("released",lambda *_:self.cycle_visual()); self.spectrum.add_controller(tap)
        self.spectrum.set_tooltip_text("Tap to cycle visualizer modes")
        self.song=text(self.title,"song"); self.song.set_ellipsize(Pango.EllipsizeMode.END); self.song.set_xalign(0); display.append(self.song)
        self.info=text("LOCAL AUDIO  •  READY","muted"); self.info.set_xalign(0); display.append(self.info)
        self.seekbar=scale(0,1,.1,0); self.seekbar.set_tooltip_text("Seek"); self.seekbar.connect("change-value",self.user_seek); p.append(self.seekbar)
        volume=box(); volume.append(text("VOL","muted")); self.vol=scale(0,200,1,self.media_volume.requested()); self._vol_label=text("%d%%"%self.media_volume.requested(),"muted"); self._apply_volume_range(); self.vol.connect("value-changed",self.change_volume); volume.append(self.vol); volume.append(self._vol_label)
        volume.append(text("BAL","muted")); self.balance=scale(-1,1,.05,float(self.cfg.get("balance",0))); self.balance.connect("value-changed",lambda s:self.engine and self.engine.balance(s.get_value())); volume.append(self.balance); p.append(volume)
        controls=Gtk.Grid(column_homogeneous=True,column_spacing=3,row_spacing=3)
        for i,(s,f,t) in enumerate([("⏮",self.previous,"Previous"),("▶",self.play,"Play"),("Ⅱ",self.pause,"Pause"),("■",self.stop,"Stop"),("⏭",self.next,"Next"),("⏏",lambda:self.chooser("files"),"Open files")]):
            b=button(s,f,t); b.add_css_class("transport"); controls.attach(b,i,0,1,1)
        p.append(controls); opts=box(); self.shuffle=Gtk.ToggleButton(label="SHUFFLE"); self.shuffle.set_active(self.q.shuffle); self.shuffle.connect("toggled",self.change_shuffle); opts.append(self.shuffle)
        self.rep=button("REPEAT",self.cycle_repeat); opts.append(self.rep); self.set_repeat(self.q.repeat)
        opts.append(button("EQ",self.toggle_eq,"Toggle equalizer"))
        opts.append(button("MENU",self.options,"Options")); p.append(opts)
        opts.append(button("VIS",self.toggle_visual,"Large visualizer (Ctrl+V)"))
        self.tabs=box(); self.tabs.append(button("PLAYLIST",lambda:self.switch_pane("playlist"))); self.tabs.append(button("EQUALIZER",lambda:self.switch_pane("eq"))); self.tabs.append(button("LIBRARY",self.library)); root.append(self.tabs)
        views=box(); launch=button("Visualizer",self.toggle_studio,"Audio-reactive studio (Ctrl+F11)");launch.set_hexpand(True);views.append(launch)
        self.fullscreen_button=button("Fullscreen",self.toggle_fullscreen,"Toggle fullscreen (F11)");views.append(self.fullscreen_button);root.append(views)
        self.win.connect("notify::fullscreened",lambda *_:self.fullscreen_button.set_label("Exit fullscreen" if self.win.is_fullscreen() else "Fullscreen"))
        lower=Gtk.ScrolledWindow(vexpand=True); lower.set_policy(Gtk.PolicyType.NEVER,Gtk.PolicyType.AUTOMATIC)
        self.panels=box(True,6); lower.set_child(self.panels); root.append(lower)
        self.vispanel,h=self.panel("Visualizations"); self.panels.append(self.vispanel)
        h.append(button("×",self.toggle_visual,"Close visualizations"))
        self.vis_modes=Gtk.DropDown.new_from_strings(list(MODES)); self.vis_modes.set_selected(MODES.index(self.visual_mode)); self.vis_modes.connect("notify::selected",self.visual_selected); self.vispanel.append(self.vis_modes)
        self.bigvisual=Gtk.DrawingArea(); self.bigvisual.set_content_height(180); self.bigvisual.set_hexpand(True); self.bigvisual.set_draw_func(self.draw); self.vispanel.append(self.bigvisual)
        self.vispanel.set_visible(False)
        self.eqpanel,h=self.panel("Equalizer"); self.panels.append(self.eqpanel)
        h.append(button("×",self.toggle_eq,"Hide equalizer"))
        opts=box(); self.eq_on=Gtk.ToggleButton(label="ON"); self.eq_on.set_active(bool(self.cfg.get("eq_on",True))); self.eq_on.connect("toggled",lambda *_:self.update_eq()); opts.append(self.eq_on)
        preset=Gtk.DropDown.new_from_strings(list(PRESETS)); preset.set_hexpand(True); preset.connect("notify::selected",lambda w,*_:self.preset(list(PRESETS)[w.get_selected()])); opts.append(preset); self.eqpanel.append(opts)
        self.eqcurve=Gtk.DrawingArea(); self.eqcurve.set_content_height(30); self.eqcurve.set_draw_func(self.draw_eq); self.eqpanel.append(self.eqcurve)
        grid=Gtk.Grid(column_homogeneous=True,column_spacing=0); grid.set_hexpand(True)
        gains=self.cfg.get("gains",[0]*10)
        if not isinstance(gains,list) or len(gains)!=10: gains=[0]*10
        self.eqsliders=[]
        for i,(name,val) in enumerate(zip(["PRE","60","170","310","600","1K","3K","6K","12K","14K","16K"],[self.cfg.get("preamp",0)]+gains)):
            s=scale(-12,12,1,float(val),True); s.set_size_request(20,88); s.set_hexpand(True); s.set_tooltip_text(name+" dB"); s.connect("value-changed",lambda *_:self.update_eq()); self.eqsliders.append(s); grid.attach(s,i,0,1,1)
            lab=text(name,"tiny"); grid.attach(lab,i,1,1,1)
        self.eqpanel.append(grid)
        p,h=self.panel("Playlist"); self.playlistpanel=p; self.panels.append(p)
        self.rows=Gtk.StringList.new([]); self.selection=Gtk.SingleSelection.new(self.rows)
        self.selection.set_autoselect(False); self.selection.set_can_unselect(True)
        factory=Gtk.SignalListItemFactory()
        def setup(f,item):
            l=text(""); l.set_xalign(0); l.set_ellipsize(Pango.EllipsizeMode.END); l.set_margin_start(4); l.set_margin_end(4); item.set_child(l)
        factory.connect("setup",setup)
        factory.connect("bind",lambda f,item:item.get_child().set_text(item.get_item().get_string()))
        self.list=Gtk.ListView.new(self.selection,factory); self.list.add_css_class("playlist"); self.list.connect("activate",lambda w,i:self.load(i))
        ls=Gtk.ScrolledWindow(); ls.set_min_content_height(145); ls.set_max_content_height(320); ls.set_propagate_natural_height(True); ls.set_child(self.list); p.append(ls)
        tools=box(); tools.append(button("ADD",lambda:self.chooser("files"),"Add audio files")); tools.append(button("REM",self.remove,"Remove selected track")); tools.append(button("CLEAR",self.clear,"Clear queue")); tools.append(button("SAVE",lambda:self.chooser("save"),"Export M3U8")); p.append(tools)
        tools=box(); tools.append(button("FOLDER",lambda:self.chooser("folder"),"Scan music folder")); tools.append(button("M3U",lambda:self.chooser("playlist"),"Import playlist")); tools.append(button("LIBRARY",self.library,"Search library")); p.append(tools)
        self.count=text("0 tracks","muted"); p.append(self.count)
        p.append(text("Drop local music files here to play","muted"))
        self.file_drop=Gtk.DropTarget.new(Gdk.FileList.__gtype__,Gdk.DragAction.COPY)
        self.file_drop.connect("drop",self.drop_files);p.add_controller(self.file_drop)
        self.feedback=text("Ready • local playback","muted"); self.feedback.set_wrap(True); root.append(self.feedback)
        self.refresh()
        self.switch_pane("playlist"); self.studio=StudioView(self); GLib.idle_add(self.adapt)
    def adapt(self):
        if not self.win:return False
        width=self.root.get_width()
        if width<=0:return False
        mobile=width<500
        if mobile==self.mobile:return False
        self.mobile=mobile
        self.list.set_single_click_activate(mobile)
        self.tabs.set_visible(mobile)
        if mobile:self.win.add_css_class("touch")
        else:self.win.remove_css_class("touch")
        if not self.vis_expanded:self.switch_pane(getattr(self,"pane","playlist"))
        return False
    def switch_pane(self,name):
        self.pane=name
        if self.vis_expanded:self.vis_expanded=False; self.vispanel.set_visible(False)
        if self.mobile is False:
            self.eqpanel.set_visible(True);self.playlistpanel.set_visible(True)
        else:
            self.eqpanel.set_visible(name=="eq");self.playlistpanel.set_visible(name=="playlist")
    def visual_selected(self,w,*_):
        i=w.get_selected()
        if i<len(MODES):self.set_visual(MODES[i])
    def set_visual(self,mode):
        if mode not in MODES:return
        self.visual_mode=mode; self.visual_state.reset()
        if self.vis_modes.get_selected()!=MODES.index(mode):self.vis_modes.set_selected(MODES.index(mode))
        self.spectrum.queue_draw(); self.bigvisual.queue_draw(); self.visibility(); self.save()
    def cycle_visual(self):self.set_visual(MODES[(MODES.index(self.visual_mode)+1)%len(MODES)])
    def toggle_visual(self):
        if self.vis_expanded:self.switch_pane(self.pane)
        else:
            self.vis_expanded=True; self.vispanel.set_visible(True)
            self.eqpanel.set_visible(False); self.playlistpanel.set_visible(False)
        self.visibility()
    def drop_files(self,target,files,x=0,y=0):
        if not isinstance(files,Gdk.FileList):return False
        paths=[]
        for f in files.get_files():
            path=f.get_path()
            if path and Path(path).suffix.lower() in EXTENSIONS | {".m3u",".m3u8"}:
                paths.append(path)
        before=len(self.q.items)
        if paths:self.add_paths(paths,True)
        return len(self.q.items)>before
    def toggle_fullscreen(self):
        if not self.win:return
        if self.win.is_fullscreen():self.win.unfullscreen()
        else:self.win.fullscreen()
    def escape_view(self):
        if self.studio and self.studio.opened:self.exit_studio()
        elif self.win and self.win.is_fullscreen():self.win.unfullscreen()
    def toggle_studio(self):
        if self.studio:self.studio.close() if self.studio.opened else self.studio.show()
    def exit_studio(self):
        if self.studio:self.studio.close()
    def lock_frame(self):
        """One bounded visualization frame for the lockscreen/QS renderer.

        Preset names carry the requested compact mode (``mode:<m>``) so the
        shell can honour Spectrum / Oscilloscope / Peak / Mirror / Off without
        a second analysis pipeline.  Analysis runs ONLY while a renderer holds
        a fresh one-second lease (request() renews it), i.e. while the
        lockscreen/QS is visible and Amp is actually playing.
        """
        if not self.lock_visual.request(self.lock_visual_enabled,self.status=="Playing" and self.wants_play):
            return (False,"mode:off",[],[])
        if not self.lock_timer:self.lock_timer=GLib.timeout_add(250,self.lock_tick)
        if not self._lock_thumb_armed:
            self._lock_thumb_armed=True
            GLib.timeout_add_seconds(1,self._lock_thumb_tick)
        self.visibility()
        # Request a fresh inline-spectrum measurement now (the message posts on
        # the next interval) so a quiet/absent frontend still gets live data.
        try:
            if self.engine:self.engine.request_spectrum()
        except Exception:pass
        levels,wave=encode(self.visual_state.levels,self.studio_state.wave)
        return (True,"mode:"+self._lock_mode_name(),levels,wave)

    def _lock_mode_name(self):
        return {"Classic bars":"spectrum","Peak hold":"peak","Mirror":"mirror",
                "Waterfall":"waterfall","Radial":"radial","Off":"off"}.get(self.visual_mode,"spectrum")

    def _lock_thumb_tick(self):
        self._lock_thumb_armed=False
        try:
            self._lock_thumb=extract_artwork(self.q.current, HOME/"artwork") if self.q.current else None
        except Exception:
            self._lock_thumb=None
        return False

    def artwork_uri(self):
        return self._lock_thumb or getattr(self,"_artwork_uri",None)

    def playback_info(self):
        """Bounded, secret-free playback truth for diagnostics."""
        """Safe scalar playback details for the lock/QS cards (no file paths
        beyond the already-public MPRIS metadata)."""
        pos,dur=0.0,0.0
        try:
            if self.engine:pos,dur=self.engine.timing()
        except Exception:pass
        return {"position":round(pos,3),"duration":round(float(self.duration or dur),3),
                "playing":self.status=="Playing" and self.wants_play,
                "can_next":bool(self.q.items and (self.q.index+1<len(self.q.items) or self.q.repeat=="Playlist" or self.q.shuffle)),
                "can_previous":bool(self.q.items and (self.q.index>0 or pos>3)),
                "embedded_art":bool(self.artwork_uri()),
                "volume_percent":int(self.media_volume.requested()),
                "effective_percent":int(self.media_volume.effective()),
                "wants_play":bool(self.wants_play),"loaded":bool(self.loaded),
                "interruption":bool(self.interruption.active),
                "last_error":getattr(self,"_last_error",""),
                "pcm_active":bool(getattr(self,"pcm_active",False)),
                "analysis_runs":int(getattr(self,"_analysis_runs",0)),
                "levels_peak":round(max(self.visual_state.levels or [0]),3),
                "wave_peak":round(max((abs(x) for x in self.studio_state.wave),default=0),3),
                "raw_peak":round(getattr(self.engine,"_latest_peak",0.0) if self.engine else 0.0,4)}
    def lock_tick(self):
        if self.lock_visual.active(self.lock_visual_enabled,self.status=="Playing" and self.wants_play):return True
        self.lock_timer=0;self.visibility();return False
    def toggle_eq(self):
        if self.vis_expanded:self.switch_pane("eq");return
        if self.mobile:self.switch_pane("playlist" if self.pane=="eq" else "eq")
        else:self.eqpanel.set_visible(not self.eqpanel.get_visible())
    def options(self):
        w=Gtk.Window(title="Nuxel Amp • Options",transient_for=self.win,modal=True);w.set_default_size(320,480)
        b=box(True,8);b.set_margin_top(12);b.set_margin_bottom(12);b.set_margin_start(12);b.set_margin_end(12);scroll=Gtk.ScrolledWindow();scroll.set_policy(Gtk.PolicyType.NEVER,Gtk.PolicyType.AUTOMATIC);scroll.set_child(b);w.set_child(scroll)
        check=Gtk.CheckButton(label="Resume music after phone call")
        check.set_active(self.interruption.auto_resume)
        def changed(c):
            self.interruption.auto_resume=c.get_active();self.cfg["resume_after_call"]=c.get_active();self.save()
        check.connect("toggled",changed);
        if LINUX:b.append(check)
        awake=Gtk.CheckButton(label="Prevent suspend while playing (screen may lock/off)"); awake.set_active(self.keep_awake)
        def awake_changed(c):
            self.keep_awake=c.get_active();self.update_background();self.save()
        awake.connect("toggled",awake_changed);
        b.append(awake)
        b.append(button("Visualizations (Ctrl+V)",lambda:(w.close(),self.toggle_visual())))
        b.append(button("Visualizer Studio (Ctrl+F11)",lambda:(w.close(),self.toggle_studio())))
        b.append(button("Toggle fullscreen (F11)",lambda:(w.close(),self.toggle_fullscreen())))
        for label_,attr in [("Auto-hide fullscreen controls", "studio_autohide"),("Lock-screen visualizer (Nuxel OS patch)","lock_visual_enabled")]:
            if attr=="lock_visual_enabled" and not LINUX:continue
            opt=Gtk.CheckButton(label=label_);opt.set_active(getattr(self,attr))
            def setting(c,key=attr):
                setattr(self,key,c.get_active())
                if key=="lock_visual_enabled" and not c.get_active():self.lock_visual.clear()
                self.visibility();self.save()
            opt.connect("toggled",setting);b.append(opt)
        if LINUX:
            b.append(text("Media integration","muted"))
            qscard=Gtk.CheckButton(label="Show persistent Quick Settings player")
            qscard.set_active(self.show_quick_settings_player)
            def qscard_changed(c):
                self.show_quick_settings_player=c.get_active();self.save();self.changed()
            qscard.connect("toggled",qscard_changed)
            b.append(qscard)
            lockmedia=Gtk.CheckButton(label="Show lockscreen media controls")
            lockmedia.set_active(self.lock_visual_enabled)
            def lockmedia_changed(c):
                self.lock_visual_enabled=c.get_active();self.save();self.visibility();self.changed()
            lockmedia.connect("toggled",lockmedia_changed)
            b.append(lockmedia)
            b.append(text("Audio","muted"))
            # Extended volume is a SYSTEM permission minted through the shared
            # consent policy.  This dialog never toggles a private range: the
            # Enable action opens the identical one-time consent prompt.
            snap=self.media_volume.snapshot()
            state=text(("Extended volume: Enabled" if snap["extended_volume_authorized"]
                        else "Extended volume: Not enabled")+f"   (current {snap['effective_percent']}%, max {snap['max_media_volume']}%)")
            state.set_wrap(True); b.append(state)
            def do_enable():
                self.offer_consent(on_failure=lambda ok:self.notice("Extended volume "+("enabled" if ok else "unchanged")))
            def do_revoke():
                self.revoke_consent()
            b.append(button("Enable extended volume (up to 200%)",do_enable))
            b.append(button("Revoke extended-volume permission",do_revoke))
            b.append(text("Visualizations","muted"))
            lviz=Gtk.CheckButton(label="Show lockscreen visualizations"); lviz.set_active(self.lock_visual_enabled)
            def lviz_changed(c):
                self.lock_visual_enabled=c.get_active()
                if not c.get_active():self.lock_visual.clear()
                self.save();self.visibility();self.changed()
            lviz.connect("toggled",lviz_changed); b.append(lviz)
            b.append(text("Lockscreen album artwork is shown only when the "
                          "embedded cover decodes; otherwise the track text is shown.","tiny"))
            b.append(button("Hide player (keep music playing)",lambda:(w.close(),self.close_window(self.win))))
            status=text("Call provider: "+("configured (device test required)" if self.callwatch else "not configured"));status.set_wrap(True);b.append(status)
        else:
            status=text("Desktop preview: system-wide media keys / Now Playing integration not yet available. Minimize to keep playing.");status.set_wrap(True);b.append(status)
        plugins=["playbin3","equalizer-nbands","spectrum","audiopanorama","mpegaudioparse","flacdec","vorbisdec","opusdec","wavparse"]
        diagnostic=text("\n".join(n+": "+("available" if Gst.ElementFactory.find(n) else "missing") for n in plugins));diagnostic.set_xalign(0);b.append(diagnostic)
        b.append(button("Close",w.close));b.append(button("Quit Nuxel Amp",self.quit));w.present()
    def selected(self):
        i=self.selection.get_selected()
        return int(i) if i<len(self.q.items) else None
    def call_state(self,active):
        action=self.interruption.transition(active,self.wants_play or self.status=="Playing")
        if action=="pause":
            self.wants_play=False
            if self.engine:self.engine.pause()
            self.visibility(); self.changed(); self.notice("Music paused for phone call")
        elif action=="resume" and self.engine and self.q.current:
            self.wants_play=True;self.engine.play();self.update_background();self.notice("Music resumed after call")
        elif active is None:self.notice("Call state unavailable; automatic resumption cancelled")
        self.changed()
    def desktop_key(self, controller, keyval, keycode, state):
        for name, callback in (("AudioPlay",self.toggle),("AudioPause",self.pause),("AudioStop",self.stop),("AudioNext",self.next),("AudioPrev",self.previous)):
            code=getattr(Gdk,"KEY_"+name,None)
            if code is not None and keyval==code:
                callback();return True
        return False
    def close_window(self,w):
        if not LINUX:
            self.quit();return True  # Never leave an inaccessible hidden process on desktop.
        if self.loaded: self.exit_studio(); self.win.hide()
        else: self.quit()
        return True
    def on_session_lock(self,locked):
        self.session_locked=locked;self.visibility()
    def release_suspend(self):
        if self.suspend_cookie:
            self.uninhibit(self.suspend_cookie);self.suspend_cookie=0
        self.suspend_attempted=False
    def update_background(self):
        keep=self.loaded
        if keep and not self.playback_hold:self.hold();self.playback_hold=True
        elif not keep and self.playback_hold:self.release();self.playback_hold=False
        playing=self.loaded and self.wants_play
        if LINUX and playing and self.keep_awake:
            if not self.suspend_attempted:
                self.suspend_attempted=True
                try:self.suspend_cookie=self.inhibit(self.win,Gtk.ApplicationInhibitFlags.SUSPEND,"Nuxel Amp audio playback")
                except Exception:self.suspend_cookie=0
                if not self.suspend_cookie:self.notice("Suspend inhibitor unavailable; screen-off playback depends on OS policy")
        else:self.release_suspend()
        if self.native_media:self.native_media.inhibit(playing and self.keep_awake)
    def on_window_map(self,*_):
        surface=self.win.get_surface()
        if surface and isinstance(surface,Gdk.Toplevel) and surface is not getattr(self,'_visual_surface',None):
            self._visual_surface=surface
            surface.connect('notify::state',lambda *_:self.visibility())
        self.visibility()
    def visibility(self):
        if not self.win or not self.engine: return
        on=self.win.get_visible() and self.win.get_mapped() and (self.win.is_active() or not LINUX) and not self.session_locked and self.status=="Playing" and self.wants_play
        surface=self.win.get_surface()
        if surface and isinstance(surface,Gdk.Toplevel) and surface.get_state() & Gdk.ToplevelState.MINIMIZED:on=False
        fullscreen=bool(self.studio and self.studio.opened)
        lease=LINUX and self.lock_visual.active(self.lock_visual_enabled,self.status=="Playing" and self.wants_play)
        visual=bool((on and (fullscreen or self.visual_mode!="Off")) or lease)
        pcm=visual
        if (visual,pcm)!=(self.visual_active,self.pcm_active):
            self.visual_active=visual; self.pcm_active=pcm; self.engine.visual(visual,pcm)
            if not visual:self.visual_state.reset();self.spectrum.queue_draw();self.bigvisual.queue_draw()
            if not pcm:self.studio_state.reset()
            if self.studio:self.studio.canvas.queue_draw()
        if not self._volume_sync:
            self._volume_sync=GLib.timeout_add_seconds(1,self.poll_system_volume)
        if visual and not self.visual_timer:self.visual_timer=GLib.timeout_add(50,self.visual_tick)
        if not visual and self.visual_timer:GLib.source_remove(self.visual_timer);self.visual_timer=0
        if on and not self.timer: self.timer=GLib.timeout_add(250,self.tick)
        if not on and self.timer: GLib.source_remove(self.timer); self.timer=0
        self.update_background()
    def visual_tick(self):
        if not self.visual_active or not self.engine:
            self.visual_timer=0;return False
        frame=self.engine.analysis_frame()
        if frame is None:return True
        levels,wave=frame
        self._analysis_runs=getattr(self,"_analysis_runs",0)+1
        if self.visual_state.update(levels):
            self.studio_state.update(self.visual_state.levels,wave)
            if self.win.get_mapped() and not self.session_locked:
                if self.studio and self.studio.opened:self.studio.canvas.queue_draw()
                else:
                    self.spectrum.queue_draw()
                    if self.vis_expanded:self.bigvisual.queue_draw()
        return True
    def draw(self,w,cr,width,height):
        draw_visual(cr,width,height,self.visual_state,self.visual_mode)
    def draw_eq(self,w,cr,width,height):
        cr.set_source_rgb(.02,.05,.06); cr.paint()
        if not hasattr(self,"eqsliders") or len(self.eqsliders)<11:return
        cr.set_source_rgb(.08,.2,.24); cr.set_line_width(1)
        for y in range(5,height,7): cr.move_to(0,y); cr.line_to(width,y)
        cr.stroke(); cr.set_source_rgb(0,.9,.98); cr.set_line_width(2)
        for i,s in enumerate(self.eqsliders[1:]):
            x=3+i*(width-6)/9; y=height/2-s.get_value()/12*(height/2-3)
            (cr.move_to if i==0 else cr.line_to)(x,y)
        cr.stroke()
    def update_eq(self):
        if not hasattr(self,"eqsliders") or len(self.eqsliders)<11:return
        if self.engine:self.engine.eq_update(self.eq_on.get_active(),[s.get_value() for s in self.eqsliders[1:]],self.eqsliders[0].get_value())
        self.eqcurve.queue_draw()
    def preset(self,name):
        for s,v in zip(self.eqsliders[1:],PRESETS[name]):s.set_value(v)
    def notice(self,s):
        if hasattr(self,"feedback"):self.feedback.set_text(s)
    def changed(self):
        if self.mpris:self.mpris.changed()
        if self.native_media:self.native_media.changed()
        if self.studio:self.studio.update()
    def save(self):
        data={**self.cfg,"queue":self.q.items,"visual_mode":self.visual_mode,"studio_preset":self.studio_preset,"studio_autohide":self.studio_autohide,"lock_visual_enabled":self.lock_visual_enabled,"show_quick_settings_player":self.show_quick_settings_player,"extended_volume_enabled":self.extended_volume_enabled,"extended_volume":self.extended_volume,"max_media_volume":self.max_media_volume,"media_volume_percent":int(self.media_volume.requested()),"keep_awake_playing":self.keep_awake,"volume":self.volume,"shuffle":self.q.shuffle,"repeat":self.q.repeat,"balance":self.balance.get_value(),"eq_on":self.eq_on.get_active(),"preamp":self.eqsliders[0].get_value(),"gains":[s.get_value() for s in self.eqsliders[1:]]}
        try: atomic_write(HOME/"state.json",json.dumps(data,ensure_ascii=False))
        except OSError as e:self.notice(str(e))
    def refresh(self):
        details=self.lib.details(self.q.items); total=0; known=0; rows=[]
        for i,u in enumerate(self.q.items):
            title,artist,duration=details.get(u,(label(u),"",0)); total+=duration; known+=bool(duration)
            name=" – ".join(x for x in ((self.artist,self.title) if i==self.q.index else (artist,title)) if x)
            rows.append(f"{'▶' if i==self.q.index else ' '}{i+1:02}  {name}"+("    "+timefmt(duration) if duration else ""))
        self.rows.splice(0,self.rows.get_n_items(),rows)
        self.count.set_text(f"{len(self.q.items)} tracks  •  {timefmt(total)}"+(" + unknown" if known<len(self.q.items) else ""))
        if self.q.index>=0:self.selection.set_selected(self.q.index)
    def add_paths(self,paths,play=False):
        tracks=[]
        for u in paths:
            try:
                p=local_path(u)
                if p.suffix.lower() in (".m3u",".m3u8"):tracks.extend(playlist_read(p))
                elif p.is_file():tracks.append(uri(u))
            except (OSError,ValueError) as e:self.notice(str(e))
        if not tracks:self.notice("No readable local files selected");return
        start=len(self.q.items);self.lib.add(tracks);self.q.items.extend(tracks[:max(0,QUEUE_LIMIT-start)]);self.refresh();self.save();self.changed()
        if len(tracks)>QUEUE_LIMIT-start:self.notice("Queue limit reached; additional tracks saved in Library")
        if play and start<len(self.q.items):self.load(start)
    def load(self,i):
        if not self.engine:return
        if self.interruption.active:self.notice("Playback unavailable during call");return
        self.interruption.manual();self.wants_play=True
        u=self.q.choose(i)
        if not u:self.wants_play=False;return
        self.loaded=True;self.generation+=1;self.visual_state.reset();self.studio_state.reset();self.title=label(u);self.artist=self.album="";self.duration=0
        self.song.set_text(self.title);self.info.set_text("LOCAL AUDIO • LOADING");self.refresh();self.engine.load(u);self.visibility();self.changed()
    def play(self):
        if self.engine and self.headphones_plugged():self.headphones_guard_armed=True
        if not self.engine:return
        if self.interruption.active:self.notice("Playback unavailable during call");return
        if self.loaded:
            if not self.wants_play:self.wants_play=True;self.engine.play();self.update_background()
        elif self.status=="Stopped":
            i=self.selected();self.load(i if i is not None else max(0,self.q.index))
    def pause(self):
        self.interruption.manual();self.wants_play=False;self.lock_visual.clear()
        if self.engine and self.loaded:self.engine.pause()
        self.visibility()
    def toggle(self):
        if self.interruption.active:self.interruption.manual();self.notice("Automatic resumption cancelled");return
        self.pause() if self.wants_play else self.play()
    def stop(self):
        self.interruption.manual();self.wants_play=False;self.loaded=False;self.lock_visual.clear()
        if self.engine:self.engine.stop()
        self.status="Stopped";self.clock.set_text("00:00");self.visual_state.reset();self.studio_state.reset();self.spectrum.queue_draw();self.bigvisual.queue_draw();self.visibility();self.changed()
    def next(self,eos=False):
        if self.interruption.active:return
        if self.q.next(eos):self.load(self.q.index)
        elif eos:self.stop()
    def previous(self):
        if self.interruption.active:return
        if self.engine and self.engine.timing()[0]>3:self.seek(0)
        elif self.q.previous():self.load(self.q.index)
    def seek(self,s):
        if self.engine and self.duration and self.status!="Stopped":
            s=max(0,min(self.duration,s))
            if self.engine.seek(s) and self.mpris:self.mpris.seeked(s)
    def user_seek(self,w,kind,v):
        if not self.sync:self.seek(v)
        return False
    def tick(self):
        if not self.engine:return False
        p,d=self.engine.timing(); old=self.duration;self.duration=d or old
        self.sync=True;self.seekbar.set_range(0,max(1,d));self.seekbar.set_value(p)
        if self.studio:self.studio.update(p,d)
        self.sync=False
        self.clock.set_text(timefmt(p))
        if d and not old:
            if self.q.current:self.lib.metadata(self.q.current,self.title,self.artist,self.album,int(d))
            self.refresh();self.changed()
        return True
    def event(self,kind,value):
        self._record_run="%s:%s"%(kind,value)
        if kind=="error":self._last_error=str(value);self.stop();self.notice("Playback error: "+value)
        elif kind=="eos":
            if not self.interruption.active:self.next(True)
        elif kind=="state":
            if not self.loaded:return
            if value==Gst.State.PLAYING:
                if not self.wants_play or self.interruption.active:
                    self.engine.pause();return
                self.status="Playing"
            elif value==Gst.State.PAUSED:
                if self.wants_play and not self.interruption.active:return # preroll is not a user pause
                self.status="Paused"
            elif value==Gst.State.NULL:self.status="Stopped"
            else:return
            if self.status=="Playing":
                _,d=self.engine.timing()
                if d and not self.duration:
                    self.duration=d
                    if self.q.current:self.lib.metadata(self.q.current,self.title,self.artist,self.album,int(d))
                    self.refresh()
            self.visibility();self.changed()
        elif kind=="tags":
            self.title=str(value.get("title",self.title));self.artist=str(value.get("artist",self.artist));self.album=str(value.get("album",self.album))
            self.song.set_text(" – ".join(x for x in (self.artist,self.title) if x))
            self.info.set_text(str(value.get("audio-codec","AUDIO"))+("  •  "+str(int(value["bitrate"])//1000)+" kbps" if value.get("bitrate") else ""))
            if self.q.current:self.lib.metadata(self.q.current,self.title,self.artist,self.album,int(self.duration))
            self.refresh();self.changed()
    # ---- authoritative media volume (0-200%), APP-AMP-MULTIMEDIA-05 ----
    def _apply_volume_range(self):
        if not hasattr(self,"vol"):return
        ceiling=200 if self.media_volume.authorized() else 100
        self.vol.set_range(0,ceiling)
        self.vol.set_value(min(self.media_volume.requested(),ceiling))

    def _sync_consent_cfg(self,snap):
        self.extended_volume_enabled=bool(snap.get("extended_volume_authorized",False))
        self.max_media_volume=int(snap.get("max_media_volume",100))
        self.extended_volume=max(0.0,self.media_volume.effective()/100.0-1.0)

    def _apply_volume_snapshot(self,snap):
        """Reconcile UI + audio from one shared snapshot (any surface)."""
        if not snap:return
        self._sync_consent_cfg(snap)
        self.volume=self.media_volume.effective()/100.0
        if self.engine:self.engine.logical_volume(self.media_volume.effective())
        if hasattr(self,"vol"):
            ceiling=200 if snap.get("extended_volume_authorized") else 100
            if self.vol.get_adjustment().get_upper()!=ceiling:self.vol.set_range(0,ceiling)
            target=min(int(snap.get("volume_percent",0)),ceiling)
            if abs(self.vol.get_value()-target)>0.5:
                self.vol.handler_block_by_func(self.change_volume); self.vol.set_value(target); self.vol.handler_unblock_by_func(self.change_volume)
            if hasattr(self,"_vol_label"):
                eff=int(snap.get("effective_percent",0))
                self._vol_label.set_text(("%d%%"%eff)+("  BOOST" if eff>100 else ""))

    def media_volume_snapshot(self):
        return self.media_volume.snapshot()

    def set_system_volume(self,percent):
        """Absolute volume request from any external surface (MPRIS/bridge)."""
        snap=self.media_volume.set_requested(percent)
        out=self.media_volume.snapshot()
        self._apply_volume_snapshot(out)
        if out.get("consent_required") and not self._consent_prompted:
            self.offer_consent()
        if self.mpris:self.mpris.changed()
        self.changed(); return out

    def media_volume_request(self,percent):
        return self.set_system_volume(percent)

    def media_volume_step(self,direction):
        return self.set_system_volume(self.clamp_step(direction))

    def clamp_step(self,direction,step=5):
        cur=self.media_volume.requested()
        nxt=cur+(step if direction>=0 else -step)
        return max(0,min(200,nxt))

    def headphones_plugged(self):
        """Current 3.5 mm analogue state (madera-extcon), None when unknown."""
        try:
            for node in Path("/sys/class/extcon").glob("*"):
                if (node/"name").read_text().strip()!="madera-extcon":continue
                hp=None
                for line in (node/"state").read_text().splitlines():
                    if line.startswith("HEADPHONE="):hp=line.split("=",1)[1].strip()=="1"
                return hp
        except OSError:pass
        return None

    def route_guard(self):
        """Route-aware safety: if boosted media was playing through the 3.5 mm
        jack and the headphones are removed, pause and restore a safe level
        before the output can move to the loudspeaker."""
        if not self.headphones_guard_armed:return True
        hp=self.headphones_plugged()
        if hp is False:
            self.headphones_guard_armed=False
            boosted=self.media_volume.effective()>100
            was_playing=self.wants_play or self.status=="Playing"
            if was_playing:
                self.pause()
                self.notice("Headphones disconnected; playback paused and volume made safe")
            if boosted:
                self.media_volume.set_requested(100)
                self._apply_volume_snapshot(self.media_volume.snapshot())
                self.changed()
            return False
        if hp is True:self.headphones_guard_armed=True
        return True

    def poll_system_volume(self):
        """Pull changes made by the volume keys / other surfaces (event-ish
        small poll; never on an animation frame)."""
        try:
            if not self.route_guard():return True
            snap=self.media_volume.snapshot()
        except Exception:return True
        if snap.get("volume_percent")!=self._system_volume or snap.get("extended_volume_authorized")!=self.extended_volume_enabled:
            self._system_volume=snap.get("volume_percent")
            self._apply_volume_snapshot(snap)
            if self.mpris:self.mpris.changed()
            self.changed()
        return True

    def change_volume(self,w):
        requested=int(round(w.get_value()))
        snap=self.media_volume.set_requested(requested)
        out=self.media_volume.snapshot()
        if out.get("consent_required") and not self._consent_prompted:
            self.offer_consent()
        self._apply_volume_snapshot(out)
        self._system_volume=out.get("volume_percent")
        self.changed()

    def offer_consent(self,on_failure=None):
        """One-time extended-volume consent.  Never expands the range without
        an explicit Enable tap; Cancel leaves everything at <=100%."""
        if self.media_volume.authorized():
            if on_failure:on_failure(True)
            return
        if self._consent_prompted:return
        self._consent_prompted=True
        d=Gtk.Window(title="Enable extended volume?",transient_for=self.win,modal=True); d.set_default_size(330,260)
        b=box(True,10); b.set_margin_top(14); b.set_margin_bottom(14); b.set_margin_start(16); b.set_margin_end(16); d.set_child(b)
        b.append(text("Enable extended volume?","heading"))
        body=text("Extended volume allows media playback above 100%, up to 200%.\n\n"
                  "Higher volume may cause hearing damage or distortion and may not "
                  "increase loudness if the headphone amplifier has reached its physical "
                  "limits.\n\nNuxel uses clipping protection to reduce digital distortion.","")
        body.set_wrap(True); body.set_xalign(0); b.append(body)
        row=box(True,6)
        def finish(enable):
            self._consent_prompted=False
            if enable:
                ok=self.media_volume.authorize()
                snap=self.media_volume.snapshot()
                if ok:
                    # + one normal step, never an instant jump to 200%.
                    self.media_volume.set_requested(self.clamp_step(1))
                    snap=self.media_volume.snapshot()
                self._apply_volume_snapshot(snap); self._system_volume=snap.get("volume_percent")
                self.save(); self.changed()
                if on_failure:on_failure(bool(ok))
            else:
                snap=self.media_volume.snapshot()
                self._system_volume=snap.get("volume_percent")
                self._apply_volume_snapshot(snap); self.changed()
                if on_failure:on_failure(False)
            d.destroy()
        row.append(button("Cancel",lambda:finish(False)))
        row.append(button("Enable volume boost",lambda:finish(True)))
        b.append(row); b.append(button("Not now",lambda:finish(False)))
        d.connect("close-request",lambda *_: (finish(False),False)[1])
        d.present()

    def revoke_consent(self):
        self.media_volume.revoke()
        snap=self.media_volume.snapshot()
        self._apply_volume_snapshot(snap); self._system_volume=snap.get("volume_percent")
        self.save(); self.changed(); self.notice("Extended volume revoked; clamped to 100%")
    def change_shuffle(self,w):self.q.shuffle=w.get_active();self.changed()
    def set_repeat(self,v):self.q.repeat=v;self.rep.set_label({"None":"REPEAT","Track":"REP 1","Playlist":"REP ALL"}[v]);self.changed()
    def cycle_repeat(self):
        vals=["None","Track","Playlist"];self.set_repeat(vals[(vals.index(self.q.repeat)+1)%3])
    def remove(self):
        i=self.selected()
        if i is not None:
            self.interruption.manual()
            if i==self.q.index:self.stop()
            self.q.remove(i)
            if self.q.current is None:self.title="No track loaded";self.artist=self.album="";self.duration=0;self.song.set_text(self.title)
            self.refresh();self.save();self.changed()
    def clear(self):
        self.stop();self.q.items.clear();self.q.index=-1;self.q.history.clear();self.title="No track loaded";self.artist=self.album="";self.duration=0;self.song.set_text(self.title);self.refresh();self.save();self.changed()
    def chooser(self,kind):
        action={"files":Gtk.FileChooserAction.OPEN,"playlist":Gtk.FileChooserAction.OPEN,"folder":Gtk.FileChooserAction.SELECT_FOLDER,"save":Gtk.FileChooserAction.SAVE}[kind]
        d=Gtk.FileChooserNative.new("Nuxel Amp",self.win,action,"Select","Cancel")
        if kind=="files":d.set_select_multiple(True)
        if kind=="save":d.set_current_name("playlist.m3u8")
        def result(w,res):
            try:
                if res==Gtk.ResponseType.ACCEPT:
                    if kind=="folder":self.scan_folder(w.get_file().get_path())
                    elif kind=="save":playlist_write(w.get_file().get_path(),self.q.items);self.notice("Playlist exported")
                    else:
                        fs=w.get_files();self.add_paths([fs.get_item(i).get_uri() for i in range(fs.get_n_items())])
            except Exception as e:self.notice(str(e))
            finally:w.destroy()
        d.connect("response",result);d.show()
    def scan_folder(self,folder):
        if not folder or self.scan_busy:return
        self.scan_busy=True;self.notice("Scanning folder…")
        def worker():
            try:
                tracks=list(scan(folder));self.lib.add(tracks);GLib.idle_add(self.scan_done,tracks,None)
                discover(tracks,self.lib,self.scan_stop.is_set)
                GLib.idle_add(self.metadata_done)
            except Exception as e:GLib.idle_add(self.scan_done,[],str(e))
        threading.Thread(target=worker,daemon=True).start()
    def metadata_done(self):
        self.scan_busy=False
        if not self.scan_stop.is_set():self.refresh();self.notice("Library metadata scan complete (available codecs only)")
        return False
    def scan_done(self,tracks,error):
        if error:self.scan_busy=False
        if error:self.notice(error)
        else:
            known=set(self.q.items);pending=[u for u in tracks if u not in known];self.q.items.extend(pending[:max(0,QUEUE_LIMIT-len(self.q.items))]);self.refresh();self.save();self.changed();self.notice(f"Scanned {len(tracks)} audio files • queue limit {QUEUE_LIMIT}; all indexed in Library")
        return False
    def library(self):
        w=Gtk.Window(title="Nuxel Amp • Library",transient_for=self.win,modal=True);w.set_default_size(330,430)
        b=box(True);w.set_child(b);entry=Gtk.SearchEntry();b.append(entry);listbox=Gtk.ListBox();scroll=Gtk.ScrolledWindow(vexpand=True);scroll.set_child(listbox);b.append(scroll)
        rows=[]
        def update(*_):
            while listbox.get_first_child():listbox.remove(listbox.get_first_child())
            rows[:]=self.lib.search(entry.get_text(),500)
            for u,t,a,al,d in rows:
                l=text(" – ".join(x for x in (a,t) if x));l.set_xalign(0);l.set_ellipsize(Pango.EllipsizeMode.END);listbox.append(l)
        entry.connect("search-changed",update);listbox.connect("row-activated",lambda _,r:(self.add_paths([rows[r.get_index()][0]],True),w.close()))
        update();w.present()
def main():
    if LINUX:return Amp().run(sys.argv)
    from .instance import DesktopLock
    try:lock=DesktopLock(HOME)
    except OSError:
        print("Nuxel Amp is already running or its data directory is unavailable.",file=sys.stderr)
        return 2
    try:return Amp().run(sys.argv)
    finally:lock.close()
if __name__=="__main__":sys.exit(main())
