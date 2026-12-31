from pathlib import Path
p=Path('/root/cam-m12-final/qual-final/gst-count.py')
s=p.read_text()
s=s.replace('Gst.init(None)', 'Gst.init(None)\nprint("REG="+Gst.Registry.get().find_plugin("pipewire").get_filename(), file=sys.stderr)')
p.write_text(s)
