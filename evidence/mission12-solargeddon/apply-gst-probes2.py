from pathlib import Path
p=Path('/root/cam-m12-final/solargeddon/gst-probe/src/gstpipewiresrc.c')
s=p.read_text()
# Log every failed deq and whether buffer pool or direct
s=s.replace('''  b = pw_stream_dequeue_buffer (pwsrc->stream->pwstream);
  if (b) {''','''  b = pw_stream_dequeue_buffer (pwsrc->stream->pwstream);
  if (b) {''',1)
# already logged from previous patch
# Log on_process and count with a step counter; add static atomic
s=s.replace('''  fprintf(stderr, "G_PROCESS stream=%p\\n", (void*)pwsrc->stream->pwstream);''','''  static unsigned long gp;
  if (gp++ < 30 || gp % 100 == 0) fprintf(stderr, "G_PROCESS n=%lu stream=%p\\n", gp, (void*)pwsrc->stream->pwstream);''',1)
p.write_text(s)
