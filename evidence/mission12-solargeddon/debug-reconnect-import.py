from pathlib import Path
p=Path('/root/cam-m12-final/qual-final/gst-count.py')
s=p.read_text()
# ensure importing pipewire plugin emits file marker; after Gst.init call explicit find and fatal if not patched dir
s=s.replace('''Gst.init(None)
print("REG="+Gst.Registry.get().find_plugin("pipewire").get_filename(), file=sys.stderr)
print("REG="+Gst.Registry.get().find_plugin("pipewire").get_filename(), file=sys.stderr)
''','''Gst.init(None)
print("PROBE_CLIENT_START "+str(os.environ.get("GST_PLUGIN_PATH")), file=sys.stderr, flush=True)
print("REG="+Gst.Registry.get().find_plugin("pipewire").get_filename(), file=sys.stderr, flush=True)
''')
p.write_text(s)
