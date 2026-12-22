from pathlib import Path
p=Path('/root/cam-m12-final/solargeddon/gst-probe/src/gstpipewiresrc.c')
s=p.read_text()
# add time measurements in create around wait and dequeue
s=s.replace('''      buf = dequeue_buffer (pwsrc);
      GST_LOG_OBJECT (pwsrc, "popped buffer %p", buf);
      if (buf != NULL) {''','''      { struct timespec a,b; clock_gettime(CLOCK_MONOTONIC,&a);
      buf = dequeue_buffer (pwsrc);
      clock_gettime(CLOCK_MONOTONIC,&b);
      fprintf(stderr, "G_CREATE deq elapsed_us=%ld buf=%p\\n",(b.tv_sec-a.tv_sec)*1000000L+(b.tv_nsec-a.tv_nsec)/1000L,(void*)buf); }
      GST_LOG_OBJECT (pwsrc, "popped buffer %p", buf);
      if (buf != NULL) {''',1)
s=s.replace('''    } else {
      pw_thread_loop_wait (pwsrc->stream->core->loop);
    }
''','''    } else {
      struct timespec a,b; clock_gettime(CLOCK_MONOTONIC,&a);
      pw_thread_loop_wait (pwsrc->stream->core->loop);
      clock_gettime(CLOCK_MONOTONIC,&b);
      fprintf(stderr, "G_CREATE wait_us=%ld\\n",(b.tv_sec-a.tv_sec)*1000000L+(b.tv_nsec-a.tv_nsec)/1000L);
    }
''',1)
p.write_text(s)
