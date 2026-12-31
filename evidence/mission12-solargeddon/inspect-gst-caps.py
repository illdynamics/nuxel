from pathlib import Path
p=Path('/root/cam-m12-final/solargeddon/gst-probe/src/gstpipewiresrc.c')
s=p.read_text()
# log on_process and poll events; only add one log in on_process and one in create
needle='''static void
on_process (void *_data)
{
  GstPipeWireSrc *pwsrc = _data;
  pw_thread_loop_signal (pwsrc->stream->core->loop, FALSE);
}
'''
rep='''static void
on_process (void *_data)
{
  GstPipeWireSrc *pwsrc = _data;
  fprintf(stderr, "G_PROCESS stream=%p\\n", (void*)pwsrc->stream->pwstream);
  pw_thread_loop_signal (pwsrc->stream->core->loop, FALSE);
}
'''
assert needle in s
s=s.replace(needle,rep,1)
needle='''static gboolean
gst_pipewire_src_create (GstBaseSrc * basesrc, guint64 offset, guint size,
    GstBuffer ** outbuf)
'''
if needle in s:
    pass
p.write_text(s)
