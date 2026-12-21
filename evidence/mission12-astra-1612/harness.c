/* harness3: real provide-mode producer (DRIVER) + explicit pw_core_create_object link to consumer. */
#include <pipewire/pipewire.h>
#include <spa/param/video/format-utils.h>
#include <spa/param/video/raw.h>
#include <spa/utils/result.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>
#include <errno.h>
#define W 1920
#define H 1080
static volatile int stop=0;
static int p_state=0,c_state=0;
static struct pw_stream *producer=NULL,*consumer=NULL;
static struct pw_thread_loop *loop=NULL;
static struct pw_context *context=NULL;
static struct pw_core *core=NULL;
static uint64_t p_frames=0,p_nobuf=0,p_busy=0,p_queued=0,p_trig=0,c_frames=0,c_null=0,c_busy=0;
static double now(void){struct timespec ts;clock_gettime(CLOCK_MONOTONIC,&ts);return ts.tv_sec+ts.tv_nsec/1e9;}
static void st(void*ud,enum pw_stream_state o,enum pw_stream_state s,const char*e){
    fprintf(stderr,"STATE[%s] %d->%d err=%s\n",(char*)ud,o,s,e?e:"-");
    if(strcmp((char*)ud,"prod")==0)p_state=s;else c_state=s;
}
static void prod_process(void*ud){
    (void)ud; __atomic_add_fetch(&p_trig,1,__ATOMIC_RELAXED);
    struct pw_buffer *b=pw_stream_dequeue_buffer(producer);
    if(!b){__atomic_add_fetch(&p_nobuf,1,__ATOMIC_RELAXED); if(errno==EBUSY)__atomic_add_fetch(&p_busy,1,__ATOMIC_RELAXED); return;}
    struct spa_data *d=&b->buffer->datas[0];
    if(d->data&&d->chunk){d->chunk->offset=0;d->chunk->stride=W;d->chunk->size=W*H*3/2;memset(d->data,0x10,64);
        struct spa_meta_header *h=spa_buffer_find_meta_data(b->buffer,SPA_META_Header,sizeof(*h));
        if(h){h->pts=p_frames*(SPA_NSEC_PER_SEC/30);h->seq=p_frames;}}
    p_frames++; __atomic_add_fetch(&p_queued,1,__ATOMIC_RELAXED);
    pw_stream_queue_buffer(producer,b);
}
static void prod_param(void*ud,uint32_t id,const struct spa_pod*param){
    (void)ud; if(!param||id!=SPA_PARAM_Format)return;
    fprintf(stderr,"producer param_changed Format\n");
    uint8_t buf[1024]; struct spa_pod_builder b=SPA_POD_BUILDER_INIT(buf,sizeof(buf));
    const struct spa_pod *params[2]; uint32_t n=0; size_t ys=(size_t)W*H;
    params[n++]=spa_pod_builder_add_object(&b,SPA_TYPE_OBJECT_ParamBuffers,SPA_PARAM_Buffers,
        SPA_PARAM_BUFFERS_buffers,SPA_POD_CHOICE_RANGE_Int(8,2,32),
        SPA_PARAM_BUFFERS_blocks,SPA_POD_Int(1),
        SPA_PARAM_BUFFERS_size,SPA_POD_Int((int32_t)(ys+ys/2)),
        SPA_PARAM_BUFFERS_stride,SPA_POD_Int(W),
        SPA_PARAM_BUFFERS_dataType,SPA_POD_CHOICE_FLAGS_Int((1<<SPA_DATA_MemFd)|(1<<SPA_DATA_MemPtr)));
    params[n++]=spa_pod_builder_add_object(&b,SPA_TYPE_OBJECT_ParamMeta,SPA_PARAM_Meta,
        SPA_PARAM_META_type,SPA_POD_Id(SPA_META_Header),SPA_PARAM_META_size,SPA_POD_Int(sizeof(struct spa_meta_header)));
    pw_stream_update_params(producer,params,n);
}
static const struct pw_stream_events prod_events={PW_VERSION_STREAM_EVENTS,.process=prod_process,.state_changed=st,.param_changed=prod_param};
static void cons_process(void*ud){
    (void)ud; struct pw_buffer *b=pw_stream_dequeue_buffer(consumer);
    if(!b){__atomic_add_fetch(&c_null,1,__ATOMIC_RELAXED); if(errno==EBUSY)__atomic_add_fetch(&c_busy,1,__ATOMIC_RELAXED); return;}
    c_frames++; pw_stream_queue_buffer(consumer,b);
}
static const struct pw_stream_events cons_events={PW_VERSION_STREAM_EVENTS,.process=cons_process,.state_changed=st};
int main(int argc,char**argv){
    double dur=argc>1?atof(argv[1]):6.0;
    pw_init(NULL,NULL);
    loop=pw_thread_loop_new("h3",NULL);
    const char *rn=getenv("PW_REMOTE"); if(!rn) rn="pipewire-0";
    context=pw_context_new(pw_thread_loop_get_loop(loop),pw_properties_new(PW_KEY_REMOTE_NAME,rn,NULL),0);
    pw_thread_loop_start(loop);
    pw_thread_loop_lock(loop); core=pw_context_connect(context,NULL,0); pw_thread_loop_unlock(loop);
    if(!core){fprintf(stderr,"no core\n");return 1;}
    producer=pw_stream_new(core,"h3-prod",pw_properties_new(PW_KEY_NODE_NAME,"h3.prod",PW_KEY_MEDIA_CLASS,"Video/Source",NULL));
    uint8_t pb2[1024]; struct spa_pod_builder pb=SPA_POD_BUILDER_INIT(pb2,sizeof(pb2));
    struct spa_rectangle sz=SPA_RECTANGLE(W,H); struct spa_fraction fr=SPA_FRACTION(30,1);
    const struct spa_pod *pp[1]={spa_pod_builder_add_object(&pb,SPA_TYPE_OBJECT_Format,SPA_PARAM_EnumFormat,
        SPA_FORMAT_mediaType,SPA_POD_Id(SPA_MEDIA_TYPE_video),SPA_FORMAT_mediaSubtype,SPA_POD_Id(SPA_MEDIA_SUBTYPE_raw),
        SPA_FORMAT_VIDEO_format,SPA_POD_Id(SPA_VIDEO_FORMAT_NV12),SPA_FORMAT_VIDEO_size,SPA_POD_Rectangle(&sz),
        SPA_FORMAT_VIDEO_framerate,SPA_POD_Fraction(&fr))};
    static struct spa_hook ph, ch;
    pw_thread_loop_lock(loop);
    pw_stream_add_listener(producer,&ph,&prod_events,(void*)"prod");
    int r=pw_stream_connect(producer,PW_DIRECTION_OUTPUT,PW_ID_ANY,
        PW_STREAM_FLAG_DRIVER|PW_STREAM_FLAG_MAP_BUFFERS,pp,1);
    pw_thread_loop_unlock(loop);
    fprintf(stderr,"producer connect rc=%d\n",r);
    uint32_t pid=SPA_ID_INVALID;
    for(int i=0;i<300 && (pid=pw_stream_get_node_id(producer))==SPA_ID_INVALID;i++){struct timespec ts={0,10000000};nanosleep(&ts,NULL);}
    fprintf(stderr,"producer node id=%u state=%d\n",pid,p_state);
    pw_thread_loop_lock(loop);
    consumer=pw_stream_new(core,"h3-cons",pw_properties_new(PW_KEY_NODE_NAME,"h3.cons",PW_KEY_MEDIA_CLASS,"Video/Sink",NULL));
    pw_thread_loop_unlock(loop);
    uint8_t cb2[1024]; struct spa_pod_builder cb=SPA_POD_BUILDER_INIT(cb2,sizeof(cb2));
    const struct spa_pod *cp[1]={spa_pod_builder_add_object(&cb,SPA_TYPE_OBJECT_Format,SPA_PARAM_EnumFormat,
        SPA_FORMAT_mediaType,SPA_POD_Id(SPA_MEDIA_TYPE_video),SPA_FORMAT_mediaSubtype,SPA_POD_Id(SPA_MEDIA_SUBTYPE_raw),
        SPA_FORMAT_VIDEO_format,SPA_POD_Id(SPA_VIDEO_FORMAT_NV12),SPA_FORMAT_VIDEO_size,SPA_POD_Rectangle(&sz),
        SPA_FORMAT_VIDEO_framerate,SPA_POD_Fraction(&fr))};
    pw_thread_loop_lock(loop);
    pw_stream_add_listener(consumer,&ch,&cons_events,(void*)"cons");
    r=pw_stream_connect(consumer,PW_DIRECTION_INPUT,PW_ID_ANY,PW_STREAM_FLAG_MAP_BUFFERS|PW_STREAM_FLAG_AUTOCONNECT,cp,1);
    pw_thread_loop_unlock(loop);
    fprintf(stderr,"consumer connect rc=%d\n",r);
    uint32_t cid=SPA_ID_INVALID;
    for(int i=0;i<300 && (cid=pw_stream_get_node_id(consumer))==SPA_ID_INVALID;i++){struct timespec ts={0,10000000};nanosleep(&ts,NULL);}
    fprintf(stderr,"consumer node id=%u state=%d\n",cid,c_state);
    double t0=now(); double last=-1;
    while(!stop && now()-t0<dur){
        pw_thread_loop_lock(loop); pw_stream_trigger_process(producer); pw_thread_loop_unlock(loop);
        struct timespec ts={0,33333333}; nanosleep(&ts,NULL);
        double el=now()-t0;
        if(el-last>=1.0){last=el;fprintf(stderr,"T=%.1f p_frames=%llu p_trig=%llu p_nobuf=%llu(p_busy=%llu) c_frames=%llu c_null=%llu(busy=%llu)\n",
            el,(unsigned long long)p_frames,(unsigned long long)p_trig,(unsigned long long)p_nobuf,(unsigned long long)p_busy,
            (unsigned long long)c_frames,(unsigned long long)c_null,(unsigned long long)c_busy);}
    }
    fprintf(stderr,"FINAL p_frames=%llu p_queued=%llu p_trig=%llu p_nobuf=%llu p_busy=%llu c_frames=%llu c_null=%llu t=%.1f\n",
        (unsigned long long)p_frames,(unsigned long long)p_queued,(unsigned long long)p_trig,(unsigned long long)p_nobuf,
        (unsigned long long)p_busy,(unsigned long long)c_frames,(unsigned long long)c_null,now()-t0);
    return 0;
}
