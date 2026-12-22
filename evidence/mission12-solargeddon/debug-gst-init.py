from pathlib import Path
p=Path('/root/cam-m12-final/solargeddon/gst-probe/src/gstpipewire.c')
s=p.read_text()
if 'PROBE_LOADED' not in s:
 s=s.replace('  pw_init (NULL, NULL);','  fprintf(stderr,"PROBE_LOADED\\n"); pw_init (NULL, NULL);')
p.write_text(s)
