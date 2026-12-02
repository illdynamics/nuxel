"""Best-effort local metadata discovery. Runs on the folder worker, not GTK."""
def discover(tracks,library,stop=lambda:False):
    try:
        import gi
        gi.require_version("GstPbutils","1.0")
        from gi.repository import Gst,GstPbutils
        reader=GstPbutils.Discoverer.new(3*Gst.SECOND)
    except (ImportError,ValueError,RuntimeError):return
    for u in tracks:
        if stop():break
        try:
            from .model import local_path,label
            info=local_path(u).stat();stamp=(info.st_mtime_ns,info.st_size)
            if library.scan_stamp(u)==stamp:continue
            result=reader.discover_uri(u)
            if result.get_result()!=GstPbutils.DiscovererResult.OK:continue
            tags=result.get_tags()
            def tag(key,default):
                if tags and tags.get_tag_size(key):return str(tags.get_value_index(key,0))
                return default
            duration=result.get_duration()
            if duration==Gst.CLOCK_TIME_NONE:duration=0
            library.metadata(u,tag("title",label(u)),tag("artist",""),tag("album",""),int(duration/Gst.SECOND))
            library.set_scan_stamp(u,stamp)
        except Exception:continue
