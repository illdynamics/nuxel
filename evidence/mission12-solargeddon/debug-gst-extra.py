from pathlib import Path
p=Path('/root/cam-m12-final/solargeddon/gst-probe/src/gstpipewiresrc.c')
s=p.read_text()
# add an obvious log in the installed dequeue_buffer path and process
s=s.replace('''static GstBuffer *dequeue_buffer(GstPipeWireSrc *pwsrc)
{
''','''static GstBuffer *dequeue_buffer(GstPipeWireSrc *pwsrc)
{
  fprintf(stderr, "G_DEQUEUE_ENTER\\n");
''',1)
p.write_text(s)
