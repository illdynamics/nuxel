from pathlib import Path
p=Path('/root/cam-m12-final/solargeddon/gst-probe/src/gstpipewiresrc.c')
s=p.read_text()
# force no bufferpool? no, previous no-pool was slower too. Add pool log by changing function from dequeue_buffer wrapper.
# Add logging directly in dequeue_buffer already there; print when queue is empty.
needle='''  if (pwsrc->use_bufferpool != USE_BUFFERPOOL_NO)
    gst_buffer_add_parent_buffer_meta (buf, data->buf);
'''
# Find exact lines around 690
print('')
p.write_text(s)
