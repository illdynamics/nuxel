"""Native GTK4/GStreamer frontend. No Nuxel system dependencies."""
import argparse
import concurrent.futures
import sys
import time
from pathlib import Path
import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Gst", "1.0")
gi.require_version("GstPbutils", "1.0")
from gi.repository import Gtk, Gdk, Gio, GLib, Gst, GstPbutils
from . import __version__
from .core import Store, discover, locate, rewind_seconds, clock
from .mpris import MediaSession

NS = Gst.SECOND
APP_ID = "org.nuxel.BookPlayer"

def probe(paths):
    d = GstPbutils.Discoverer.new(5 * NS)
    result = []
    for p in paths:
        try:
            info = d.discover_uri(Path(p).as_uri())
            duration = info.get_duration()
            if info.get_result() == GstPbutils.DiscovererResult.OK and 0 < duration < Gst.CLOCK_TIME_NONE:
                result.append((p, duration))
        except GLib.Error:
            continue
    return result

class Player(Gtk.Application):
    def __init__(self):
        super().__init__(application_id=APP_ID)
        self.store = None
        self.pool = concurrent.futures.ThreadPoolExecutor(max_workers=1)
        self.book = None
        self.tracks = []
        self.index = 0
        self.pipeline = None
        self.bus = None
        self.pending = None
        self.confirmed = False
        self.playing = False
        self.speed = 1.0
        self.paused_at = None
        self.last_save = 0
        self.timer = 0
        self.deadline = 0
        self.dragging = False
        self.updating = False
        self.closed = False
        self.finished = False
        self.scan_busy = False
        self.filter = "ALL"
        self.whole_book = False
        self.seek_timer = 0
        self.media = None
        self.background = False
        self.hidden = False

    def do_activate(self):
        if getattr(self,"window",None):
            self.hidden=False
            self.window.present()
            return
        Gst.init(None)
        self.store = Store()
        self.window = Gtk.ApplicationWindow(application=self, title="Nuxel Book Player",
                                            default_width=460, default_height=760)
        self.window.set_icon_name(APP_ID)
        self.window.connect("close-request", self.close)
        provider = Gtk.CssProvider()
        provider.load_from_data(b"window { background: #10171b; color: #eefaff; } button { min-height: 34px; } .accent { color: #00dff7; } progressbar progress { background: #00dff7; }")
        Gtk.StyleContext.add_provider_for_display(Gdk.Display.get_default(),provider,Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, margin_top=10,
                        margin_bottom=10,margin_start=10,margin_end=10)
        self.window.set_child(outer)
        header = Gtk.Box(spacing=6)
        outer.append(header)
        for label, fn in [("Library",lambda *_: self.stack.set_visible_child_name("library")),
                          ("Player",lambda *_: self.stack.set_visible_child_name("player")),
                          ("+ Folder",self.choose),("Refresh",self.refresh)]:
            header.append(self.button(label,fn))
        self.status = Gtk.Label(wrap=True,xalign=0)
        outer.append(self.status)
        self.stack = Gtk.Stack(vexpand=True)
        outer.append(self.stack)
        library = Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=6)
        self.search = Gtk.SearchEntry()
        if self.search.find_property("placeholder-text"):
            self.search.set_property("placeholder-text","Search audiobooks")
        self.search.connect("search-changed",lambda *_:self.render())
        library.append(self.search)
        tabs = Gtk.Box(homogeneous=True,spacing=4)
        for name in ("ALL","NEW","STARTED","FINISHED"):
            tabs.append(self.button(name,lambda _, n=name:self.set_filter(n)))
        library.append(tabs)
        scroll = Gtk.ScrolledWindow(vexpand=True)
        self.rows = Gtk.ListBox(selection_mode=Gtk.SelectionMode.NONE)
        scroll.set_child(self.rows)
        library.append(scroll)
        self.stack.add_named(library,"library")
        panel = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        self.title = Gtk.Label(label="Choose an audiobook",wrap=True)
        self.title.add_css_class("title-2")
        self.title.add_css_class("accent")
        panel.append(self.title)
        self.art = Gtk.Picture(can_shrink=True, vexpand=True)
        self.art.set_size_request(-1,150)
        panel.append(self.art)
        self.chapter = Gtk.Label(wrap=True)
        panel.append(self.chapter)
        nav = Gtk.Box(homogeneous=True,spacing=5)
        for label,fn in [("Previous",lambda *_:self.move(-1)),("Chapters",self.chapters),("Next",lambda *_:self.move(1))]:
            nav.append(self.button(label,fn))
        panel.append(nav)
        self.scale = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL,0,1,1)
        self.scale.set_draw_value(False)
        self.scale.connect("value-changed",self.slider)
        panel.append(self.scale)
        scope=Gtk.CheckButton(label="Whole audiobook seek bar")
        scope.connect("toggled",lambda w:setattr(self,"whole_book",w.get_active()))
        panel.append(scope)
        self.times = Gtk.Label(label="0:00:00")
        panel.append(self.times)
        transport = Gtk.Box(homogeneous=True,spacing=4)
        for label,delta in [("−60", -60),("−10",-10),("Play / Pause",0),("+10",10),("+60",60)]:
            transport.append(self.button(label, self.toggle if not delta else lambda _,d=delta:self.relative(d*NS)))
        panel.append(transport)
        options = Gtk.Box(homogeneous=True,spacing=4)
        for label, fn in [("Speed",self.change_speed),("Sleep",self.sleep),("Bookmark",self.add_bookmark),("History",lambda *_:self.entries("history"))]:
            options.append(self.button(label,fn))
        panel.append(options)
        options2 = Gtk.Box(homogeneous=True,spacing=4)
        for label,fn in [("Bookmarks",lambda *_:self.entries("bookmarks")),("Import position",self.manual),("Stop",self.stop)]:
            options2.append(self.button(label,fn))
        panel.append(options2)
        bg=Gtk.CheckButton(label="Keep playing when window closes")
        bg.connect("toggled",lambda w:setattr(self,"background",w.get_active()))
        panel.append(bg)
        self.stack.add_named(panel,"player")
        self.stack.set_visible_child_name("library")
        self.render()
        self.window.present()
        self.action("toggle",self.toggle,["space"])
        self.action("bookmark",self.add_bookmark,["<Ctrl>b"])
        self.action("quit",lambda *_:self.quit_clean(),["<Ctrl>q"])
        self.media=MediaSession(self)
        self.media.start()

    def action(self,name,fn,keys):
        a=Gio.SimpleAction.new(name,None)
        a.connect("activate",fn)
        self.add_action(a)
        self.set_accels_for_action("app."+name,keys)

    def button(self,label,fn):
        b=Gtk.Button(label=label)
        b.connect("clicked",fn)
        return b

    def message(self,msg):
        self.status.set_text(str(msg))
        if self.media:self.media.publish()

    def submit(self,fn,callback):
        future=self.pool.submit(fn)
        def done(f):
            def deliver():
                if not self.closed:
                    try: callback(f.result(),None)
                    except Exception as e: self.message(e)
                return GLib.SOURCE_REMOVE
            GLib.idle_add(deliver)
        future.add_done_callback(done)

    def choose(self,*_):
        chooser=Gtk.FileChooserNative.new("Audiobook root folder",self.window,Gtk.FileChooserAction.SELECT_FOLDER,"Add","Cancel")
        def response(c,r):
            if r==Gtk.ResponseType.ACCEPT:
                path=c.get_file().get_path()
                if path:self.scan([path])
            c.destroy()
        chooser.connect("response",response)
        chooser.show()

    def refresh(self,*_):
        self.scan(self.store.roots())

    def scan(self,roots):
        if self.scan_busy:return
        if not roots:
            self.message("Add an audiobook folder first")
            return
        self.scan_busy=True
        self.message("Scanning library…")
        def run():
            out=[]
            for root in roots:
                try:out.append((root,discover(root),None))
                except (OSError,ValueError) as e:out.append((root,[],str(e)))
            return out
        def finish(results,_):
            self.scan_busy=False
            errors=[]
            for root,groups,error in results:
                if error:errors.append(error)
                else:self.store.apply_scan(root,groups)
            self.render()
            self.message("; ".join(errors) if errors else "Library refreshed")
        self.submit(run,finish)

    def set_filter(self,name):
        self.filter=name
        self.render()

    def render(self):
        while (row:=self.rows.get_first_child()) is not None:self.rows.remove(row)
        term=self.search.get_text().casefold()
        for book in self.store.books():
            started=bool(book["updated"])
            if self.filter=="NEW" and started or self.filter=="STARTED" and (not started or book["finished"]) or self.filter=="FINISHED" and not book["finished"]:continue
            if term not in book["title"].casefold():continue
            row=Gtk.Box(spacing=10,margin_top=4,margin_bottom=4)
            cover=self.cover(book["path"])
            if cover:
                art=Gtk.Picture.new_for_filename(cover)
                art.set_size_request(54,54)
                row.append(art)
            text=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,hexpand=True)
            label=Gtk.Label(label=book["title"],wrap=True,xalign=0)
            text.append(label)
            tracks=self.store.tracks(book["id"])
            total=sum(t["duration"] for t in tracks)
            elapsed=book["position"]
            for t in tracks:
                if t["path"]==book["file"]:break
                if book["file"]:elapsed+=t["duration"]
            detail="Finished" if book["finished"] else f"{len(tracks)} files · {clock(elapsed)} listened"
            text.append(Gtk.Label(label=detail,xalign=0,wrap=True))
            if tracks and all(t["duration"]>0 for t in tracks):
                bar=Gtk.ProgressBar(fraction=min(1,max(0,elapsed/total)))
                text.append(bar)
            row.append(text)
            row.append(self.button("Replay" if book["finished"] else "Open / Resume",lambda _,i=book["id"]:self.open_book(i)))
            self.rows.append(row)

    @staticmethod
    def cover(folder):
        for name in ("cover.jpg","cover.jpeg","cover.png","folder.jpg","front.jpg","artwork.png"):
            path=Path(folder)/name
            try:
                if not path.is_symlink() and path.is_file() and path.stat().st_size<=8*1024*1024:return str(path)
            except OSError:pass
        return None

    def open_book(self,book_id):
        if self.book==book_id and self.pipeline:
            self.stack.set_visible_child_name("player")
            return
        book=self.store.get(book_id)
        tracks=self.store.tracks(book_id)
        if not tracks:
            self.message("No available files")
            return
        index=next((i for i,t in enumerate(tracks) if t["path"]==book["file"]),None)
        if index is None and book["file"]:
            self.message("Saved file is missing; restore it before resuming")
            return
        index=0 if book["finished"] else (index or 0)
        if not Path(tracks[index]["path"]).is_file():
            self.message("Saved audiobook is not mounted or accessible")
            return
        self.save()
        self.teardown()
        self.book=book_id
        self.tracks=tracks
        self.speed=book["speed"]
        self.finished=False
        self.deadline=0
        self.paused_at=None
        self.title.set_text(book["title"])
        cover=self.cover(book["path"])
        self.art.set_filename(cover)
        self.stack.set_visible_child_name("player")
        self.load(index,0 if book["finished"] else book["position"],False)
        paths=[t["path"] for t in tracks if t["duration"]<=0]
        if paths:
            def complete(values,_):
                self.store.durations(book_id,values)
                if self.book==book_id:
                    by_path=dict(values)
                    self.tracks=[dict(t,duration=by_path.get(t["path"],t["duration"])) for t in self.tracks]
            self.submit(lambda:probe(paths),complete)

    def teardown(self):
        if self.bus:
            self.bus.remove_signal_watch()
            self.bus=None
        if self.pipeline:
            self.pipeline.set_state(Gst.State.NULL)
            self.pipeline=None
        self.confirmed=False
        self.pending=None
        self.playing=False
        if self.seek_timer:
            GLib.source_remove(self.seek_timer)
            self.seek_timer=0

    def load(self,index,position,play):
        path=self.tracks[index]["path"]
        if not Path(path).is_file():
            self.message("File unavailable: "+Path(path).name)
            return
        self.teardown()
        self.index=index
        self.finished=False
        p=Gst.ElementFactory.make("playbin")
        if p is None:
            self.message("Missing GStreamer playbin; install base plugins")
            return
        self.pipeline=p
        sink=Gst.ElementFactory.make("fakesink")
        if sink:p.set_property("video-sink",sink)
        p.set_property("uri",Path(path).as_uri())
        tempo=Gst.ElementFactory.make("scaletempo")
        self.can_rate=tempo is not None
        if tempo:p.set_property("audio-filter",tempo)
        else:self.speed=1.0
        self.bus=p.get_bus()
        self.bus.add_signal_watch()
        self.bus.connect("message",self.on_bus,p)
        self.pending=("preroll",max(0,int(position)),bool(play))
        self.pending_since=time.monotonic()
        self.chapter.set_text(f"File {index+1} of {len(self.tracks)} · {Path(path).name}")
        self.message("Loading…")
        if p.set_state(Gst.State.PAUSED)==Gst.StateChangeReturn.FAILURE:
            self.message("Cannot initialize audio")
            self.teardown()
            return
        if not self.timer:self.timer=GLib.timeout_add(500,self.tick)

    def on_bus(self,bus,msg,p):
        if p is not self.pipeline:return
        if msg.type==Gst.MessageType.ERROR:
            err,_=msg.parse_error()
            self.message("Playback error: "+err.message+"; check the file and GStreamer codecs.")
            self.teardown()
        elif msg.type==Gst.MessageType.ASYNC_DONE and self.pending:
            phase,pos,play=self.pending
            if phase=="preroll" and (pos or self.speed!=1):
                self.pending=("seek",pos,play)
                self.pending_since=time.monotonic()
                if not self.rate_seek(pos,self.speed):
                    self.message("Resume seek failed; saved position preserved")
                    self.teardown()
                return
            self.pending=None
            self.confirmed=True
            if play:
                p.set_state(Gst.State.PLAYING)
                self.playing=True
            self.message("Playing" if play else "Paused")
            if phase=="seek" and self.media:self.media.seeked()
            if play or phase=="seek":self.save()
        elif msg.type==Gst.MessageType.EOS:
            if self.index+1<len(self.tracks):
                self.save()
                self.load(self.index+1,0,True)
            else:
                self.finished=True
                duration=self.duration()
                if self.confirmed and duration>0:self.store.save(self.book,self.tracks[self.index]["path"],duration,self.speed,True)
                self.stop()
                self.message("Audiobook finished")
                self.render()

    def position(self):
        if not self.pipeline or not self.confirmed or self.pending:return None
        ok,pos=self.pipeline.query_position(Gst.Format.TIME)
        return pos if ok and pos>=0 else None

    def duration(self):
        if not self.pipeline:return 0
        ok,d=self.pipeline.query_duration(Gst.Format.TIME)
        return d if ok and d>0 else 0

    def rate_seek(self,pos,rate):
        return self.pipeline.seek(rate,Gst.Format.TIME,Gst.SeekFlags.FLUSH|Gst.SeekFlags.ACCURATE,
                                  Gst.SeekType.SET,int(pos),Gst.SeekType.NONE,-1)

    def seek(self,pos):
        if not self.pipeline or self.pending:return
        previous=self.position()
        if previous is not None:self.store.event(self.book,self.tracks[self.index]["path"],previous,"seek")
        d=self.duration()
        if d:pos=min(pos,d-1)
        self.pending=("seek",max(0,int(pos)),self.playing)
        self.pending_since=time.monotonic()
        if not self.timer:self.timer=GLib.timeout_add(500,self.tick)
        if not self.rate_seek(max(0,pos),self.speed):
            self.pending=None
            self.message("Seek failed")

    def relative(self,delta):
        pos=self.position()
        if pos is None:return
        durations=[t["duration"] for t in self.tracks]
        if all(d>0 for d in durations):
            i,target=locate(durations,sum(durations[:self.index])+pos+delta)
            if i==self.index:self.seek(target)
            else:
                self.save()
                self.store.event(self.book,self.tracks[self.index]["path"],pos,"cross-file seek")
                self.load(i,target,self.playing)
        else:
            d=self.duration()
            if pos+delta<0 or (d and pos+delta>=d):
                self.message("Cross-file seek requires all durations; wait for discovery")
            else:self.seek(pos+delta)

    def move(self,delta):
        if not self.pipeline or self.pending:return
        i=self.index+delta
        if 0<=i<len(self.tracks):
            self.save()
            self.load(i,0,self.playing)

    def toggle(self,*_):
        if not self.pipeline or self.pending:return
        if self.playing:
            self.save()
            self.pipeline.set_state(Gst.State.PAUSED)
            self.playing=False
            self.paused_at=time.monotonic()
            self.message("Paused")
        else:
            if self.paused_at is not None:
                seconds=rewind_seconds(time.monotonic()-self.paused_at)
                self.paused_at=None
                if seconds:
                    self.relative(-seconds*NS)
                    if self.pending:
                        phase,pos,_=self.pending
                        self.pending=(phase,pos,True)
                        return
            self.pipeline.set_state(Gst.State.PLAYING)
            self.playing=True
            self.message("Playing")
            if not self.timer:self.timer=GLib.timeout_add(500,self.tick)

    def slider(self,scale):
        if self.updating or self.pending:return
        if self.seek_timer:GLib.source_remove(self.seek_timer)
        target=int(scale.get_value()*NS)
        def apply():
            self.seek_timer=0
            if self.whole_book:
                pos=self.position()
                ds=[t["duration"] for t in self.tracks]
                if pos is not None and ds and all(d>0 for d in ds):
                    self.relative(target-sum(ds[:self.index])-pos)
                else:self.message("Whole-book duration is not available yet")
            else:self.seek(target)
            return GLib.SOURCE_REMOVE
        self.seek_timer=GLib.timeout_add(150,apply)

    def tick(self):
        if not self.pipeline:
            self.timer=0
            return GLib.SOURCE_REMOVE
        if self.pending and time.monotonic()-self.pending_since>20:
            self.teardown()
            self.message("Playback transition timed out; previous checkpoint preserved")
            self.timer=0
            return GLib.SOURCE_REMOVE
        pos=self.position()
        duration=self.duration()
        if pos is not None and duration>0:
            ds=[t["duration"] for t in self.tracks]
            if self.whole_book and ds and all(d>0 for d in ds):
                elapsed,total=sum(ds[:self.index])+pos,sum(ds)
            else:elapsed,total=pos,duration
            if not self.hidden and not self.seek_timer:
                self.updating=True
                self.scale.set_range(0,max(1,total/NS))
                self.scale.set_value(elapsed/NS)
                self.updating=False
                left=int(max(0,total-elapsed)/self.speed)
                sleep_left=f" · Sleep {int(max(0,self.deadline-time.monotonic()))}s" if self.deadline else ""
                self.times.set_text(f"{clock(elapsed)} / {clock(total)} · {clock(left)} left · {self.speed:.2f}×"+sleep_left)
            if self.playing and time.monotonic()-self.last_save>=5:self.save()
        if self.deadline and time.monotonic()>=self.deadline:
            self.deadline=0
            if self.playing:self.toggle()
            self.message("Sleep timer expired")
        if not self.playing and not self.pending and not self.deadline:
            self.timer=0
            return GLib.SOURCE_REMOVE
        return GLib.SOURCE_CONTINUE

    def save(self):
        pos=self.position()
        if pos is not None and self.book is not None and not self.finished:
            self.store.save(self.book,self.tracks[self.index]["path"],pos,self.speed)
            self.last_save=time.monotonic()

    def stop(self,*_):
        self.save()
        self.teardown()
        self.deadline=0
        self.message("Stopped. Resume from Library.")

    def dialog(self,title):
        d=Gtk.Window(title=title,transient_for=self.window,modal=True,default_width=340,default_height=380)
        sc=Gtk.ScrolledWindow()
        box=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=6,margin_top=12,margin_bottom=12,margin_start=12,margin_end=12)
        sc.set_child(box)
        d.set_child(sc)
        d.present()
        return d,box

    def change_speed(self,*_):
        if not self.pipeline or not self.can_rate:
            self.message("Pitch-preserving scaletempo plugin is unavailable")
            return
        d,box=self.dialog("Playback speed")
        def choose(_,rate):
            pos=self.position()
            if pos is not None:
                if self.rate_seek(pos,rate):
                    self.speed=rate
                    self.pending=("seek",pos,self.playing)
                    self.pending_since=time.monotonic()
                    if not self.timer:self.timer=GLib.timeout_add(500,self.tick)
                else:self.message("Speed change failed")
            d.close()
        for rate in (.5,.75,1,1.25,1.5,1.75,2,2.5,3):
            box.append(self.button(f"{rate:.2f}×",lambda w,r=rate:choose(w,r)))

    def sleep(self,*_):
        if not self.pipeline:return
        d,box=self.dialog("Sleep timer")
        def choose(_,minutes):
            self.deadline=time.monotonic()+minutes*60 if minutes else 0
            if not self.timer:self.timer=GLib.timeout_add(500,self.tick)
            self.message(f"Sleep timer: {minutes} min" if minutes else "Sleep timer cancelled")
            d.close()
        for minutes in (0,5,10,15,20,30,45,60,90,120):
            box.append(self.button(f"{minutes} minutes" if minutes else "Cancel timer",lambda w,m=minutes:choose(w,m)))

    def add_bookmark(self,*_):
        pos=self.position()
        if pos is None:return
        d,box=self.dialog("Create bookmark")
        entry=Gtk.Entry(placeholder_text="Bookmark name")
        box.append(entry)
        book,path=self.book,self.tracks[self.index]["path"]
        def add(*_):
            self.store.bookmark(book,path,pos,entry.get_text().strip() or clock(pos))
            d.close()
            self.message("Bookmark saved")
        box.append(self.button("Save",add))

    def entries(self,kind):
        if self.book is None:return
        d,box=self.dialog(kind.title())
        for row in self.store.entries(self.book,kind):
            label=row["name"] if kind=="bookmarks" else row["event"]
            def jump(_,r=row):
                i=next((i for i,t in enumerate(self.tracks) if t["path"]==r["file"]),None)
                if i is not None:
                    self.save()
                    self.load(i,r["position"],self.playing)
                else:self.message("Saved file missing")
                d.close()
            box.append(self.button(f"{label} · {clock(row['position'])}",jump))

    def chapters(self,*_):
        if not self.tracks:return
        d,box=self.dialog("Audio files")
        def jump(_,i):
            self.save()
            self.load(i,0,self.playing)
            d.close()
        for i,t in enumerate(self.tracks):
            box.append(self.button(Path(t["path"]).name,lambda w,i=i:jump(w,i)))

    def manual(self,*_):
        if not self.tracks:return
        d,box=self.dialog("Import saved listening position")
        box.append(Gtk.Label(label="Enter seconds in the current file. SABP sidecars are not decoded or modified.",wrap=True))
        entry=Gtk.Entry(input_purpose=Gtk.InputPurpose.DIGITS)
        box.append(entry)
        def apply(*_):
            try:
                pos=int(entry.get_text())*NS
                if pos<0 or (self.duration() and pos>=self.duration()):raise ValueError()
            except ValueError:
                self.message("Enter a valid in-file position")
                return
            self.seek(pos)
            d.close()
        box.append(self.button("Seek",apply))

    def close(self,*_):
        if self.background and self.playing:
            self.save()
            self.hidden=True
            self.window.set_visible(False)
            return True
        self.quit_clean()
        return True

    def quit_clean(self):
        if self.closed:return
        self.save()
        self.closed=True
        if self.timer:GLib.source_remove(self.timer)
        self.teardown()
        self.pool.shutdown(wait=False,cancel_futures=True)
        if self.media:self.media.stop()
        self.store.close()
        self.quit()

def main():
    if "--version" in sys.argv:
        print("Nuxel Book Player "+__version__)
        return 0
    return Player().run(sys.argv)

if __name__=="__main__":
    raise SystemExit(main())
