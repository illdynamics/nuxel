#define _GNU_SOURCE
#include <stdio.h>
#include <dlfcn.h>
#include <stdarg.h>
#include <pthread.h>
#include <spa/buffer/meta.h>
#include <spa/buffer/buffer.h>
#include <pipewire/pipewire.h>
#include <spa/buffer/alloc.h>
/* weak wrapper around pw_stream_dequeue_buffer reporting target busy counts */
typedef struct pw_buffer *(*fn_t)(struct pw_stream *);
typedef int (*qfn_t)(struct pw_stream *, struct pw_buffer *);
static fn_t real_deq; static qfn_t real_que; static __thread int nesting;
#define LOG(...) do { if (!nesting) { nesting++; fprintf(stderr, __VA_ARGS__); fflush(stderr); nesting--; } } while(0)
struct pw_buffer *pw_stream_dequeue_buffer(struct pw_stream *s) {
  if (!real_deq) real_deq=dlsym(RTLD_NEXT,"pw_stream_dequeue_buffer");
  struct pw_buffer *b=real_deq(s);
  if (b) {
    struct spa_meta_busy *m=spa_buffer_find_meta_data(b->buffer, SPA_META_Busy, sizeof(*m));
    LOG("GDEQ stream=%p buf=%p busy=%p count=%u errno=%d\n",(void*)s,(void*)b,(void*)m,m?__atomic_load_n(&m->count,__ATOMIC_RELAXED):0,errno);
  } else LOG("GDEQ NULL stream=%p errno=%d\n",(void*)s,errno);
  return b;
}
int pw_stream_queue_buffer(struct pw_stream *s, struct pw_buffer *b) {
  if (!real_que) real_que=dlsym(RTLD_NEXT,"pw_stream_queue_buffer");
  struct spa_meta_busy *m=spa_buffer_find_meta_data(b->buffer, SPA_META_Busy, sizeof(*m));
  int r=real_que(s,b);
  LOG("GQUE stream=%p buf=%p busy=%p count=%u rc=%d\n",(void*)s,(void*)b,(void*)m,m?__atomic_load_n(&m->count,__ATOMIC_RELAXED):0,r);
  return r;
}
