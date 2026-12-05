/* Exercise the actual backend with kernel ioctls replaced by controlled eventfd
 * fences. No display device, GPU import, backlight or runtime files are used. */
#define _GNU_SOURCE
#define WLR_USE_UNSTABLE
#include <assert.h>
#include <stdarg.h>
#include <stdio.h>
#include <sys/eventfd.h>
#include <sys/ioctl.h>
#include <fcntl.h>
#include <unistd.h>
#include <wlr/interfaces/wlr_buffer.h>
static int test_ioctl(int fd, unsigned long request, ...);
static int test_open(const char *path,int flags,...) { (void)path;(void)flags; return eventfd(0,EFD_CLOEXEC); }
static FILE *test_fopen(const char *path,const char *mode) { (void)path;(void)mode;return NULL; }
#define open test_open
#define fopen test_fopen
#define ioctl test_ioctl
#include "../../tools/s10plus/a69-nuxel-zc-present/native/nuxel-decon.c"
#undef open
#undef fopen
#undef ioctl
static int signal_fd=-1,fence_status=1,inject_failure;
static unsigned commits;
static int test_ioctl(int fd,unsigned long request,...) {
    (void)fd;
    va_list ap;va_start(ap,request);void *arg=va_arg(ap,void*);va_end(ap);
    if (request==SYNC_IOC_FILE_INFO) { ((struct sync_file_info*)arg)->status=fence_status;return 0; }
    assert(request==S3CFB_WIN_CONFIG);
    struct decon_win_config_data *wd=arg;commits++;
    if (inject_failure) { errno=EIO;return -1; }
    assert(wd->config[0].dst.w==1440);
    if (wd->config[0].state==DECON_WIN_STATE_BUFFER) assert(wd->config[0].src.f_w==736);
    if (signal_fd>=0) close(signal_fd);
    signal_fd=eventfd(0,EFD_CLOEXEC|EFD_NONBLOCK);
    wd->retire_fence=dup(signal_fd);wd->extra.remained_frames=1;
    if (wd->config[0].state==DECON_WIN_STATE_BUFFER) wd->config[0].rel_fence=dup(signal_fd);
    return 0;
}
static bool get_dmabuf(struct wlr_buffer *buffer,struct wlr_dmabuf_attributes *a) {
    *a=(struct wlr_dmabuf_attributes){.width=buffer->width,.height=buffer->height,
        .n_planes=1,.modifier=DRM_FORMAT_MOD_LINEAR,.format=DRM_FORMAT_XRGB8888,
        .stride={2944},.fd={10}};return true;
}
static void free_buffer(struct wlr_buffer *buffer) { wlr_buffer_finish(buffer);free(buffer); }
static const struct wlr_buffer_impl buffer_impl={.destroy=free_buffer,.get_dmabuf=get_dmabuf};
static struct wlr_buffer *buffer_new(void) {
    struct wlr_buffer *buffer=calloc(1,sizeof *buffer);
    wlr_buffer_init(buffer,&buffer_impl,720,1520);return buffer;
}
static void setup(struct decon_backend *b,struct wl_event_loop *loop) {
    *b=(struct decon_backend){.loop=loop,.fb=-1,.owner=-1,.retire=-1,.release=-1,
        .powered=true,.wake_pending=true,.generation=1,.wake=1};
    wl_list_init(&b->tracked);wlr_backend_init(&b->base,&backend_impl);
    b->base.buffer_caps=WLR_BUFFER_CAP_DMABUF;
    struct wlr_output_state state;wlr_output_state_init(&state);
    wlr_output_state_set_custom_mode(&state,720,1520,60000);
    wlr_output_init(&b->output,&b->base,&output_impl,loop,&state);wlr_output_state_finish(&state);
    b->output.enabled=true;
    b->deadline=wl_event_loop_add_timer(loop,deadline,b);
    b->kick=wl_event_loop_add_timer(loop,kick,b);b->stats=wl_event_loop_add_timer(loop,stats,b);
}
static void finish_fence(struct decon_backend *b) {
    uint64_t one=1;assert(write(signal_fd,&one,sizeof one)==sizeof one);
    check_fences(b->retire,WL_EVENT_READABLE,b);
}
static bool commit_buffer(struct decon_backend *b,struct wlr_buffer *buffer,uint64_t gen) {
    struct wlr_output_state state;wlr_output_state_init(&state);wlr_output_state_set_buffer(&state,buffer);
    wlr_nuxel_decon_authorize(&b->output,buffer,gen);
    bool result=output_commit(&b->output,&state);wlr_output_state_finish(&state);return result;
}
int main(void) {
    struct wl_event_loop *loop=wl_event_loop_create();struct decon_backend b;
    setup(&b,loop);struct wlr_buffer *a=buffer_new(),*c=buffer_new();
    assert(!commit_buffer(&b,a,0));assert(commits==0); // fail closed
    assert(commit_buffer(&b,a,1));assert(a->n_locks==1 && b.front==NULL);
    check_fences(b.retire,0,&b);assert(a->n_locks==1 && b.completed==0);
    finish_fence(&b);assert(b.front==a && a->n_locks==1 && !b.wake_pending);
    for (int i=0;i<1000;i++) {
        struct wlr_buffer *next=b.front==a?c:a,*old=b.front;
        assert(commit_buffer(&b,next,1));assert(old->n_locks==1 && next->n_locks==1);
        finish_fence(&b);assert(old->n_locks==0 && next->n_locks==1);
    }
    assert(b.buffers_seen==2 && b.reuse==999 && b.completed==1001);
    struct wlr_buffer *next=b.front==a?c:a;
    assert(commit_buffer(&b,next,1));wlr_nuxel_decon_set_generation(&b.output,2);
    finish_fence(&b);assert(b.wake_pending && b.black_needed);
    assert(!commit_buffer(&b,a,1));assert(submit(&b,NULL,0));finish_fence(&b);
    assert(!b.front && a->n_locks==0 && c->n_locks==0);
    assert(commit_buffer(&b,a,2));finish_fence(&b);assert(!b.wake_pending);
    assert(commit_buffer(&b,c,2));deadline(&b);
    assert(b.failed && b.timeouts==1 && a->n_locks==1 && c->n_locks==1);
    output_destroy(&b.output);assert(a->n_locks==0 && c->n_locks==0);
    setup(&b,loop);inject_failure=1;
    assert(!commit_buffer(&b,a,1));assert(b.failed && a->n_locks==1);
    output_destroy(&b.output);assert(a->n_locks==0);inject_failure=0;
    setup(&b,loop);assert(commit_buffer(&b,a,1));fence_status=-1;finish_fence(&b);
    assert(b.failed && b.completed==0 && a->n_locks==1);output_destroy(&b.output);
    wlr_buffer_drop(a);wlr_buffer_drop(c);close(signal_fd);wl_event_loop_destroy(loop);
    puts("native backend: reuse, layout, authorization, generation, quarantine and teardown PASS");
}
