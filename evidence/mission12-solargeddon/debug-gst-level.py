from pathlib import Path
p=Path('/root/cam-m12-final/solargeddon/gst-probe/src/gstpipewiresrc.c')
s=p.read_text()
# trace every dequeue result to stderr only after 5 sec? we need all results, but 10 sec ~ 300 lines
s=s.replace('''      if (buf != NULL) {
        if (pwsrc->resend_last || pwsrc->keepalive_time > 0)''','''      if (buf != NULL) {
        fprintf(stderr, "G_OK\\n");
        if (pwsrc->resend_last || pwsrc->keepalive_time > 0)''',1)
s=s.replace('''  if (d->chunk->size == 0) {''','''  fprintf(stderr, "G_DBUF b=%p size=%u\\n", (void*)b, d->chunk->size);
    if (d->chunk->size == 0) {''',1)
p.write_text(s)
