from pathlib import Path
p=Path('/root/cam-m12-final/solargeddon/gst-probe/src/gstpipewirepool.c')
s=p.read_text()
needle='''    if ((b = pw_stream_dequeue_buffer(s->pwstream))) {
      GST_LOG_OBJECT (pool, "dequeued buffer %p", b);
      break;
    }
'''
rep='''    struct timespec ta,tb; clock_gettime(CLOCK_MONOTONIC,&ta);
    if ((b = pw_stream_dequeue_buffer(s->pwstream))) {
      clock_gettime(CLOCK_MONOTONIC,&tb);
      fprintf(stderr, "G_POOL deq us=%ld buf=%p\\n",(tb.tv_sec-ta.tv_sec)*1000000L+(tb.tv_nsec-ta.tv_nsec)/1000L,(void*)b);
      GST_LOG_OBJECT (pool, "dequeued buffer %p", b);
      break;
    }
    clock_gettime(CLOCK_MONOTONIC,&tb);
    fprintf(stderr, "G_POOL deqnull us=%ld errno=%d\\n",(tb.tv_sec-ta.tv_sec)*1000000L+(tb.tv_nsec-ta.tv_nsec)/1000L,errno);
'''
assert needle in s
s=s.replace(needle,rep,1)
needle='''    GST_WARNING_OBJECT (pool, "failed to dequeue buffer: %s", strerror(errno));
    g_cond_wait (&p->cond, GST_OBJECT_GET_LOCK (pool));
'''
rep='''    GST_WARNING_OBJECT (pool, "failed to dequeue buffer: %s", strerror(errno));
    { struct timespec ta,tb; clock_gettime(CLOCK_MONOTONIC,&ta);
      g_cond_wait (&p->cond, GST_OBJECT_GET_LOCK (pool));
      clock_gettime(CLOCK_MONOTONIC,&tb);
      fprintf(stderr, "G_POOL wait us=%ld\\n",(tb.tv_sec-ta.tv_sec)*1000000L+(tb.tv_nsec-ta.tv_nsec)/1000L);
    }
'''
assert needle in s
s=s.replace(needle,rep,1)
p.write_text(s)
