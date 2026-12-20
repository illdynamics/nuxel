/* Lightweight physical camera delivery probe. No buffer retained after callback. */
#include <pipewire/pipewire.h>
#include <spa/param/video/format-utils.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>
#include <unistd.h>
#include <errno.h>
static struct pw_stream *stream;
static unsigned long frames, invalid, duplicates, gaps, nulls, busy;
static uint64_t prev_seq, seq_gaps, seq_duplicates;
static int have_seq;
static int64_t previous=SPA_TIME_INVALID;
static double last, maximum;
static double now(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC,&t); return t.tv_sec+t.tv_nsec/1e9; }
static void process(void *data) {
 struct pw_buffer *b=pw_stream_dequeue_buffer(stream);
 if(!b) { nulls++; if(errno==EBUSY) busy++; return; }
 double t=now(); if(last && t-last>maximum) maximum=t-last; last=t;
 struct spa_meta_header *h=spa_buffer_find_meta_data(b->buffer,SPA_META_Header,sizeof(*h));
 if(!h || h->pts==SPA_TIME_INVALID) invalid++;
 else { if(previous!=SPA_TIME_INVALID) { if(previous==h->pts) duplicates++; if(h->pts-previous>50000000) gaps++; } previous=h->pts; }
 if(h) { if(have_seq) { if(h->seq==prev_seq) seq_duplicates++; else if(h->seq>prev_seq+1) seq_gaps+=h->seq-prev_seq-1; } prev_seq=h->seq; have_seq=1; }
 frames++; pw_stream_queue_buffer(stream,b);
}
static void state(void *d,enum pw_stream_state o,enum pw_stream_state s,const char *e) { fprintf(stderr,"state=%s error=%s\n",pw_stream_state_as_string(s),e?e:""); }
static void param(void *d, uint32_t id, const struct spa_pod *p) {
 if(id!=SPA_PARAM_Format || !p) return;
 uint8_t bytes[256]; struct spa_pod_builder b=SPA_POD_BUILDER_INIT(bytes,sizeof(bytes));
 const struct spa_pod *params[]={spa_pod_builder_add_object(&b,SPA_TYPE_OBJECT_ParamMeta,SPA_PARAM_Meta,SPA_PARAM_META_type,SPA_POD_Id(SPA_META_Header),SPA_PARAM_META_size,SPA_POD_Int(sizeof(struct spa_meta_header)))};
 pw_stream_update_params(stream,params,1);
}
static const struct pw_stream_events events={PW_VERSION_STREAM_EVENTS,.process=process,.state_changed=state,.param_changed=param};
int main(int argc,char **argv) {
 double duration=argc>1?atof(argv[1]):60;
 pw_init(NULL,NULL);
 struct pw_thread_loop *loop=pw_thread_loop_new("native-count",NULL);
 stream=pw_stream_new_simple(pw_thread_loop_get_loop(loop),"native-count",pw_properties_new(PW_KEY_MEDIA_TYPE,"Video",PW_KEY_MEDIA_CATEGORY,"Capture",PW_KEY_MEDIA_ROLE,"Camera",PW_KEY_TARGET_OBJECT,argc>2?argv[2]:"org.nuxel.Camera.main",NULL),&events,NULL);
 uint8_t bytes[1024]; struct spa_pod_builder b=SPA_POD_BUILDER_INIT(bytes,sizeof(bytes));
 struct spa_video_info_raw info={.format=SPA_VIDEO_FORMAT_NV12,.size={1920,1080},.framerate={30,1}};
 const struct spa_pod *params[]={spa_format_video_raw_build(&b,SPA_PARAM_EnumFormat,&info)};
 if(pw_stream_connect(stream,PW_DIRECTION_INPUT,PW_ID_ANY,PW_STREAM_FLAG_AUTOCONNECT|PW_STREAM_FLAG_MAP_BUFFERS,params,1)<0) return 2;
 pw_thread_loop_start(loop); double start=now();
 double report=start;
 while(now()-start<duration) {
  usleep(10000);
  if(now()-report>=30) {
   pw_thread_loop_lock(loop);
   fprintf(stderr,"progress seconds=%.1f buffers=%lu seq_gaps=%llu duplicate_pts=%lu\n",now()-start,frames,(unsigned long long)seq_gaps,duplicates);
   pw_thread_loop_unlock(loop);
   report=now();
  }
 }
 pw_thread_loop_stop(loop);
 printf("{\"sequence_gaps\":%llu,\"sequence_duplicates\":%llu,\"buffers\":%lu,\"duration\":%.3f,\"delivered_fps_wall\":%.3f,\"invalid_pts\":%lu,\"duplicate_pts\":%lu,\"pts_gaps\":%lu,\"null\":%lu,\"busy\":%lu,\"max_gap_ms\":%.3f,\"tail_s\":%.3f}\n",(unsigned long long)seq_gaps,(unsigned long long)seq_duplicates,frames,duration,frames/duration,invalid,duplicates,gaps,nulls,busy,maximum*1000,last?now()-last:duration);
 fprintf(stderr,"sequence_gaps=%llu sequence_duplicates=%llu\n",(unsigned long long)seq_gaps,(unsigned long long)seq_duplicates);
 pw_stream_destroy(stream); pw_thread_loop_destroy(loop); pw_deinit(); return frames?0:1;
}
