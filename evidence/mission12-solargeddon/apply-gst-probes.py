from pathlib import Path
p=Path('/root/cam-m12-final/solargeddon/gst-probe/src/gstpipewiresrc.c')
s=p.read_text()
s=s.replace('''static void
on_process (void *_data)
{
  GstPipeWireSrc *pwsrc = _data;
  pw_thread_loop_signal (pwsrc->stream->core->loop, FALSE);
}
''','''static void
on_process (void *_data)
{
  GstPipeWireSrc *pwsrc = _data;
  fprintf(stderr, "G_PROCESS stream=%p\\n", (void*)pwsrc->stream->pwstream);
  pw_thread_loop_signal (pwsrc->stream->core->loop, FALSE);
}
''',1)
# log dequeue and queue count (spa_buffer_find_meta_data already available?)
s=s.replace('''  b = pw_stream_dequeue_buffer (pwsrc->stream->pwstream);
  if (b == NULL)''','''  b = pw_stream_dequeue_buffer (pwsrc->stream->pwstream);
  if (b) { struct spa_meta_busy *pb=spa_buffer_find_meta_data(b->buffer,SPA_META_Busy,sizeof(*pb)); fprintf(stderr,"G_BUSY deq b=%p count=%u\\n",(void*)b,pb?__atomic_load_n(&pb->count,__ATOMIC_RELAXED):999); } else fprintf(stderr,"G_BUSY deq nil errno=%d\\n",errno);
  if (b == NULL)''',1)
s=s.replace('''  if ((res = pw_stream_queue_buffer (src->stream->pwstream, data->b)) < 0)''','''  { struct spa_meta_busy *pb=spa_buffer_find_meta_data(data->b->buffer,SPA_META_Busy,sizeof(*pb)); fprintf(stderr,"G_BUSY queue b=%p count=%u\\n",(void*)data->b,pb?__atomic_load_n(&pb->count,__ATOMIC_RELAXED):999); }
  if ((res = pw_stream_queue_buffer (src->stream->pwstream, data->b)) < 0)''',1)
p.write_text(s)
