/* Exercise the actual backend with kernel ioctls replaced by controlled eventfd
 * fences. No display device, GPU import, backlight or runtime files are used.
 *
 * The mock reproduces the REAL Samsung command-mode panel semantics:
 *   - retire_fence >= 0 on success
 *   - rel_fence may be -1 (no release fence; retire-only completion)
 *   - remained_frames is positive for a queued hardware update
 *   - zero is the OFF/bypass/TUI skip path, even with a signalled fence
 */
#define _GNU_SOURCE
#define WLR_USE_UNSTABLE
#include <assert.h>
#include <stdarg.h>
#include <stdio.h>
#include <sys/eventfd.h>
#include <sys/ioctl.h>
#include <fcntl.h>
#include <dirent.h>
#include <unistd.h>
#include <wlr/interfaces/wlr_buffer.h>

static int mock_signal_fd=-1;
static int mock_rel_fd=-1;
static int fence_status=1;
static int inject_failure=0;
static int mock_remained_frames=1;
static int provide_release=1;
static int signal_immediately;
static int mock_panel_on=1;
static int mock_unblank_failures=0;
static unsigned commits;
static unsigned test_stride=2944;
static uint32_t test_format;
static int signal_fd=-1;
static int expected_acquire_fd=-1;
static unsigned acquire_closes;
static int tracked_acquire_fd=-1;
static int producer_test_status=1;
static int test_close(int fd) {
    if(fd==tracked_acquire_fd && fd>=0) {
        acquire_closes++;
        tracked_acquire_fd=-1; /* later opens may reuse this integer */
    }
    return close(fd);
}

static int test_ioctl(int fd, unsigned long request, ...);
static int test_open(const char *path,int flags,...){(void)path;(void)flags;return open("/dev/null",O_WRONLY|O_CLOEXEC);}
static FILE *test_fopen(const char *path,const char *mode){(void)path;(void)mode;return NULL;}
#define open test_open
#define fopen test_fopen
#define ioctl test_ioctl
#define close test_close
#include "../../tools/s10plus/a69-nuxel-zc-present/native/nuxel-decon.c"
#undef open
#undef fopen
#undef ioctl
#undef close

/* Running DPU20 helper.c translates ioctl byte names into register word
 * names. Model that boundary rather than equating UAPI enum with fourcc. */
static unsigned hardware_format(unsigned uapi) {
    switch(uapi) {
    case DECON_PIXEL_FORMAT_XRGB_8888:return DECON_PIXEL_FORMAT_BGRX_8888;
    case DECON_PIXEL_FORMAT_XBGR_8888:return DECON_PIXEL_FORMAT_RGBX_8888;
    case DECON_PIXEL_FORMAT_RGBX_8888:return DECON_PIXEL_FORMAT_XBGR_8888;
    case DECON_PIXEL_FORMAT_BGRX_8888:return DECON_PIXEL_FORMAT_XRGB_8888;
    default:assert(false);return 0;
    }
}
static int test_ioctl(int fd,unsigned long request,...){
    (void)fd;
    if(request==FBIOBLANK){
        va_list ap;va_start(ap,request);int mode=va_arg(ap,int);va_end(ap);
        if(mode==FB_BLANK_UNBLANK && mock_unblank_failures>0){
            mock_unblank_failures--;errno=EIO;return -1;
        }
        mock_panel_on=mode==FB_BLANK_UNBLANK;return 0;
    }
    va_list ap;va_start(ap,request);void *arg=va_arg(ap,void*);va_end(ap);
    if(request==SYNC_IOC_FILE_INFO){
        ((struct sync_file_info*)arg)->status=fd==expected_acquire_fd?producer_test_status:fence_status;
        return 0;
    }
    assert(request==S3CFB_WIN_CONFIG);
    assert(mock_panel_on); /* OFF accepts no real display transaction. */
    struct decon_win_config_data *wd=arg;commits++;
    assert(wd->config[0].acq_fence==expected_acquire_fd);
    if(expected_acquire_fd>=0) assert(fcntl(expected_acquire_fd,F_GETFD)>=0);
    if(inject_failure){errno=inject_failure;return -1;}
    assert(wd->config[0].dst.w==1440);
    if(wd->config[0].state==DECON_WIN_STATE_BUFFER){
        assert(wd->config[0].src.f_w==test_stride/4);
        assert(wd->config[0].src.w==720);
        assert(hardware_format(wd->config[0].format) ==
          ((test_format==DRM_FORMAT_XRGB8888 || test_format==DRM_FORMAT_ARGB8888)
             ? DECON_PIXEL_FORMAT_XRGB_8888 : DECON_PIXEL_FORMAT_XBGR_8888));
        assert(wd->config[0].blending==DECON_BLENDING_NONE);
        assert(wd->config[0].plane_alpha==255);
    }
    for(int i=1;i<=MAX_DECON_WIN;i++) assert(wd->config[i].state==DECON_WIN_STATE_DISABLED);
    if(signal_fd>=0)close(signal_fd);
    if(mock_rel_fd>=0)close(mock_rel_fd);
    signal_fd=eventfd(0,EFD_CLOEXEC|EFD_NONBLOCK);
    mock_signal_fd=signal_fd;
    wd->retire_fence=dup(signal_fd);
    wd->extra.remained_frames=mock_remained_frames;
    if(provide_release&&wd->config[0].state==DECON_WIN_STATE_BUFFER){
        mock_rel_fd=eventfd(0,EFD_CLOEXEC|EFD_NONBLOCK);
        wd->config[0].rel_fence=dup(mock_rel_fd);
    } else {
        mock_rel_fd=-1;
        wd->config[0].rel_fence=-1;
    }
    if(signal_immediately){uint64_t one=1;assert(write(signal_fd,&one,sizeof one)==sizeof one);}
    return 0;
}
static unsigned present_events, commit_events;
static void observed_commit(struct wl_listener *listener,void *data){
    (void)listener;(void)data;commit_events++;
}
static void observed_present(struct wl_listener *listener,void *data){
    (void)listener;
    struct wlr_output_event_present *event=data;
    assert(event->commit_seq==event->output->commit_seq);
    assert(commit_events==present_events+1);
    present_events++;
}
static bool get_dmabuf(struct wlr_buffer *buffer,struct wlr_dmabuf_attributes *a){
    *a=(struct wlr_dmabuf_attributes){.width=buffer->width,.height=buffer->height,
        .n_planes=1,.modifier=DRM_FORMAT_MOD_LINEAR,.format=test_format,
        .stride={test_stride},.fd={10}};return true;
}
static void free_buffer(struct wlr_buffer *buffer){wlr_buffer_finish(buffer);free(buffer);}
static const struct wlr_buffer_impl buffer_impl={.destroy=free_buffer,.get_dmabuf=get_dmabuf};
static struct wlr_buffer *buffer_new(void){
    struct wlr_buffer *buffer=calloc(1,sizeof *buffer);
    wlr_buffer_init(buffer,&buffer_impl,720,1520);return buffer;
}
static void setup(struct decon_backend *b,struct wl_event_loop *loop){
    *b=(struct decon_backend){.loop=loop,.control=-1,.fb=-1,.owner=-1,.retire=-1,.release=-1,.producer=-1,
        .powered=true,.panel_on=true,.controller_on=true,.wake_pending=true,.generation=1,.wake=1};
    wl_list_init(&b->tracked);wlr_backend_init(&b->base,&backend_impl);
    b->base.buffer_caps=WLR_BUFFER_CAP_DMABUF;
    struct wlr_output_state state;wlr_output_state_init(&state);
    wlr_output_state_set_custom_mode(&state,720,1520,60000);
    wlr_output_init(&b->output,&b->base,&output_impl,loop,&state);wlr_output_state_finish(&state);
    b->output.enabled=true;
    b->deadline=wl_event_loop_add_timer(loop,deadline,b);
    b->kick=wl_event_loop_add_timer(loop,kick,b);b->stats=wl_event_loop_add_timer(loop,stats,b);
}
static void finish_fence(struct decon_backend *b){
    uint64_t one=1;assert(signal_fd>=0);assert(write(signal_fd,&one,sizeof one)==sizeof one);
    if(mock_rel_fd>=0)assert(write(mock_rel_fd,&one,sizeof one)==sizeof one);
    check_fences(b->retire,WL_EVENT_READABLE,b);
}
static bool commit_buffer(struct decon_backend *b,struct wlr_buffer *buffer,uint64_t gen){
    struct wlr_output_state state;wlr_output_state_init(&state);wlr_output_state_set_buffer(&state,buffer);
    wlr_nuxel_decon_authorize(&b->output,buffer,gen);
    bool result=output_commit(&b->output,&state);wlr_output_state_finish(&state);return result;
}
/* reset all mock globals between cases */
static void reset(void){
    if(signal_fd>=0){close(signal_fd);signal_fd=-1;}
    if(mock_rel_fd>=0){close(mock_rel_fd);mock_rel_fd=-1;}
    commits=0;fence_status=1;inject_failure=0;mock_remained_frames=1;provide_release=1;signal_immediately=0;
    mock_panel_on=1;mock_unblank_failures=0;test_stride=2944;test_format=DRM_FORMAT_XRGB8888;
    expected_acquire_fd=-1;
    acquire_closes=0;
    tracked_acquire_fd=-1;
    producer_test_status=1;
}
static void requested_state(struct wl_listener *listener,void *data){
    (void)listener;
    struct wlr_output_event_request_state *event=data;
    assert(output_commit(event->output,event->state));
    if(event->state->committed&WLR_OUTPUT_STATE_ENABLED)
        event->output->enabled=event->state->enabled;
}
static unsigned fd_count(void){
    DIR *d=opendir("/proc/self/fd");assert(d);unsigned count=0;
    while(readdir(d))count++;closedir(d);return count;
}
int main(void){
    struct wl_event_loop *loop=wl_event_loop_create();

    /* The only first buffer admitted on boot is a current-generation lock
     * composition. Stand in for a transferred fb with an inert descriptor. */
    for (int stale=0; stale<2; stale++) {
      struct decon_backend b;setup(&b,loop);reset();
      struct wlr_buffer *a=buffer_new();
      b.boot_pending=true;
      wlr_nuxel_decon_set_generation(&b.output,2);
      assert(!b.black_needed && !commits && b.fb<0);
      assert(!commit_buffer(&b,a,2) && !commits && !b.boot_lock_ms);
      assert(!wlr_nuxel_decon_authorize_boot(&b.output,a,1));
      assert(wlr_nuxel_decon_prepare_buffer(&b.output,a));
      wlr_nuxel_decon_buffer_ready(a,-1);
      assert(wlr_nuxel_decon_authorize_boot(&b.output,a,2));
      b.fb=open("/dev/null",O_RDWR|O_CLOEXEC);assert(b.fb>=0);
      struct wlr_output_state state;wlr_output_state_init(&state);
      wlr_output_state_set_buffer(&state,a);
      assert(output_commit(&b.output,&state));
      wlr_output_state_finish(&state);
      assert(b.boot_pending && !b.authorized && !b.boot_lock_ms && commits==1);
      if(stale) wlr_nuxel_decon_set_generation(&b.output,3);
      finish_fence(&b);
      assert(b.boot_pending==stale);
      assert(stale ? !b.boot_lock_ms : b.boot_lock_ms>=b.first_retire_ms && b.first_retire_ms>0);
      assert(!wlr_nuxel_decon_authorize_boot(&b.output,a,2));
      close(b.fb);b.fb=-1;
      output_destroy(&b.output);wlr_buffer_drop(a);
    }

    /* Prepared output work cannot be committed before the producer supplies
     * a fence. WIN_CONFIG borrows the fd; userspace closes it exactly once
     * after the ioctl, including a confirmed nonqueued rejection. */
    for(int skipped=0;skipped<2;skipped++) {
      struct decon_backend b;setup(&b,loop);reset();
      struct wlr_buffer *a=buffer_new();
      assert(wlr_nuxel_decon_prepare_buffer(&b.output,a));
      assert(!commit_buffer(&b,a,1) && commits==0);
      int producer=eventfd(0,EFD_CLOEXEC|EFD_NONBLOCK);
      assert(producer>=0);expected_acquire_fd=producer;
      tracked_acquire_fd=producer;
      wlr_nuxel_decon_buffer_ready(a,producer);
      mock_remained_frames=skipped?0:1;
      assert(commit_buffer(&b,a,1)==!skipped);
      assert((b.first_submit_ms > 0) == !skipped && !b.first_retire_ms);
      assert(acquire_closes==(unsigned)skipped && producer_get(a)->fd==-1);
      if(!skipped) assert(b.producer==producer && fcntl(producer,F_GETFD)>=0);
      assert(!wlr_nuxel_decon_buffer_prepared(a));
      if(!skipped) {
        assert(b.acquire_fences==1 && b.synchronous_producers==0);
        assert(b.pending==a && a->n_locks==1 && !b.completed);
        uint64_t one=1;assert(write(producer,&one,sizeof one)==sizeof one);
        finish_fence(&b);assert(b.front==a && b.completed==1);
        assert(b.first_retire_ms >= b.first_submit_ms);
        assert(acquire_closes==1 && b.producer==-1);
      } else assert(!b.pending && a->n_locks==0 && !b.acquire_fences);
      expected_acquire_fd=-1;
      output_destroy(&b.output);wlr_buffer_drop(a);
    }

    /* Vendor retire fences also signal on a producer error/skip. Never report
     * those as displayed or release the old front based on retire alone. */
    for(int status=-1;status<=0;status++) {
      struct decon_backend b;setup(&b,loop);reset();
      struct wlr_buffer *a=buffer_new(),*c=buffer_new();
      assert(commit_buffer(&b,a,1));finish_fence(&b);
      assert(wlr_nuxel_decon_prepare_buffer(&b.output,c));
      int producer=eventfd(0,EFD_CLOEXEC|EFD_NONBLOCK);
      assert(producer>=0);expected_acquire_fd=tracked_acquire_fd=producer;
      wlr_nuxel_decon_buffer_ready(c,producer);
      assert(commit_buffer(&b,c,1));producer_test_status=status;
      finish_fence(&b);
      assert(b.failed && b.completed==1 && b.front==a && b.pending==c);
      assert(a->n_locks==1 && c->n_locks==1 && acquire_closes==1);
      expected_acquire_fd=-1;
      output_destroy(&b.output);wlr_buffer_drop(a);wlr_buffer_drop(c);
    }

    /* Case 1: retire-only success, no release fence, actual queued update */
    { struct decon_backend b; setup(&b,loop); reset(); provide_release=0;
      struct wlr_buffer *a=buffer_new();
      assert(commit_buffer(&b,a,1)); assert(a->n_locks==1 && b.front==NULL); assert(b.release<0);
      finish_fence(&b); assert(b.front==a && a->n_locks==1 && b.completed==1 && !b.wake_pending);
      output_destroy(&b.output); assert(a->n_locks==0); wlr_buffer_drop(a); }

    /* Skipped OFF update returns a synthetic fence on the old kernel. It must
     * never count as a presentation or release the old front buffer. */
    { struct decon_backend b; setup(&b,loop); reset(); mock_remained_frames=0;
      struct wlr_buffer *a=buffer_new();
      assert(!commit_buffer(&b,a,1)); assert(!b.failed && b.completed==0 && !b.pending && a->n_locks==0);
      output_destroy(&b.output); wlr_buffer_drop(a); }

    /* Thousands of confirmed nonqueued updates cannot consume swapchain
     * locks/fds or displace the displayed front. Recovery uses UNBLANK only;
     * the ioctl mock rejects every legacy pan/mode programming operation. */
    for(int error=0;error<2;error++) {
      struct decon_backend b;setup(&b,loop);reset();
      struct wlr_buffer *a=buffer_new(),*c=buffer_new();
      assert(commit_buffer(&b,a,1));finish_fence(&b);
      unsigned before=fd_count();
      mock_remained_frames=0;inject_failure=error?EHOSTDOWN:0;
      for(int i=0;i<2000;i++) {
        assert(!commit_buffer(&b,c,1));
        assert(!b.pending && !b.active && !b.failed);
        assert(b.retire==-1 && b.release==-1 && !b.completion_idle);
        assert(b.front==a && a->n_locks==1 && c->n_locks==0);
        assert(b.submitted==1 && b.completed==1 && b.skipped<=6);
        assert(fd_count()==before);
      }
      mock_remained_frames=1;inject_failure=0;kick(&b);
      assert(!b.recover_needed);
      assert(commit_buffer(&b,c,1));finish_fence(&b);
      assert(b.front==c && a->n_locks==0 && c->n_locks==1);
      output_destroy(&b.output);wlr_buffer_drop(a);wlr_buffer_drop(c);
    }
    /* Both tight and padded source pitches must preserve the logical crop. */
    { struct decon_backend b;setup(&b,loop);reset();test_stride=2880;
      struct wlr_buffer *a=buffer_new();assert(commit_buffer(&b,a,1));finish_fence(&b);
      output_destroy(&b.output);wlr_buffer_drop(a); }

    { const uint32_t fmts[]={DRM_FORMAT_XRGB8888,DRM_FORMAT_ARGB8888,
                            DRM_FORMAT_XBGR8888,DRM_FORMAT_ABGR8888};
      for(unsigned i=0;i<4;i++) {
        struct decon_backend b;setup(&b,loop);reset();test_format=fmts[i];
        struct wlr_buffer *a=buffer_new();assert(commit_buffer(&b,a,1));finish_fence(&b);
        output_destroy(&b.output);wlr_buffer_drop(a);
      }
    }

    /* Case 2: release fence present, both must signal */
    { struct decon_backend b; setup(&b,loop); reset();
      struct wlr_buffer *a=buffer_new();
      assert(commit_buffer(&b,a,1)); assert(b.release>=0);
      finish_fence(&b); assert(b.front==a && b.completed==1);
      output_destroy(&b.output); wlr_buffer_drop(a); }

    /* Split readiness in either order: no persistent readable watcher,
     * no premature front release, no fabricated completion. */
    for (int release_first=0;release_first<2;release_first++) {
      struct decon_backend b; setup(&b,loop); reset();
      struct wlr_buffer *a=buffer_new(),*c=buffer_new();
      assert(commit_buffer(&b,a,1)); finish_fence(&b);
      assert(commit_buffer(&b,c,1));
      uint64_t one=1;
      int first=release_first?mock_rel_fd:signal_fd;
      int second=release_first?signal_fd:mock_rel_fd;
      assert(write(first,&one,sizeof one)==sizeof one);
      assert(wl_event_loop_dispatch(loop,0)==0);
      assert(b.active && b.completed==1 && b.front==a && b.pending==c);
      assert(a->n_locks==1 && c->n_locks==1);
      assert(b.retire>=0 && b.release>=0);
      assert(release_first ? (!b.release_event && b.retire_event) :
                             (!b.retire_event && b.release_event));
      for(int i=0;i<8;i++) assert(wl_event_loop_dispatch(loop,0)==0);
      assert(b.active && b.completed==1);
      assert(write(second,&one,sizeof one)==sizeof one);
      assert(wl_event_loop_dispatch(loop,0)==0);
      assert(!b.active && b.completed==2 && b.front==c && a->n_locks==0);
      output_destroy(&b.output);wlr_buffer_drop(a);wlr_buffer_drop(c);
    }

    /* A ready fence at the deadline is completion, not a fatal timeout. */
    { struct decon_backend b; setup(&b,loop); reset(); provide_release=0;
      struct wlr_buffer *a=buffer_new();assert(commit_buffer(&b,a,1));
      uint64_t one=1;assert(write(signal_fd,&one,sizeof one)==sizeof one);
      deadline(&b);
      assert(!b.failed && b.timeouts==0 && b.completed==1 && b.front==a);
      output_destroy(&b.output);wlr_buffer_drop(a); }

    /* Case 3: real ioctl failure */
    { struct decon_backend b; setup(&b,loop); reset(); inject_failure=EIO;
      struct wlr_buffer *a=buffer_new();
      assert(!commit_buffer(&b,a,1)); assert(b.failed && a->n_locks==1);
      output_destroy(&b.output); wlr_buffer_drop(a); }

    /* Case 4: unsignalled fence (pending) */
    { struct decon_backend b; setup(&b,loop); reset(); fence_status=0;
      struct wlr_buffer *a=buffer_new();
      assert(commit_buffer(&b,a,1));
      check_fences(b.retire,WL_EVENT_READABLE,&b);
      assert(a->n_locks==1 && b.completed==0);
      /* Now signal and complete to clean up */
      uint64_t one=1; assert(write(signal_fd,&one,sizeof one)==sizeof one);
      if(mock_rel_fd>=0) assert(write(mock_rel_fd,&one,sizeof one)==sizeof one);
      fence_status=1; check_fences(b.retire,WL_EVENT_READABLE,&b);
      assert(b.completed==1);
      output_destroy(&b.output); wlr_buffer_drop(a); }

    /* Case 5: fence error (negative sync status) */
    { struct decon_backend b; setup(&b,loop); reset();
      struct wlr_buffer *a=buffer_new();
      assert(commit_buffer(&b,a,1)); fence_status=-1;
      uint64_t one=1; assert(write(signal_fd,&one,sizeof one)==sizeof one);
      if(mock_rel_fd>=0) assert(write(mock_rel_fd,&one,sizeof one)==sizeof one);
      check_fences(b.retire,WL_EVENT_READABLE,&b);
      assert(b.failed && b.completed==0 && a->n_locks==1);
      output_destroy(&b.output); assert(a->n_locks==0); wlr_buffer_drop(a); }

    /* Case 6: fence timeout via deadline */
    { struct decon_backend b; setup(&b,loop); reset();
      struct wlr_buffer *a=buffer_new();
      assert(commit_buffer(&b,a,1));
      deadline(&b); assert(b.failed && b.timeouts==1 && a->n_locks==1);
      output_destroy(&b.output); assert(a->n_locks==0); wlr_buffer_drop(a); }

    /* Case 7: duplicate/stale completion is idempotent */
    { struct decon_backend b; setup(&b,loop); reset();
      struct wlr_buffer *a=buffer_new();
      assert(commit_buffer(&b,a,1)); finish_fence(&b);
      assert(b.front==a && b.completed==1);
      uint64_t one=1; assert(write(signal_fd,&one,sizeof one)==sizeof one);
      check_fences(b.retire,WL_EVENT_READABLE,&b);
      assert(b.front==a && b.completed==1);
      output_destroy(&b.output); wlr_buffer_drop(a); }

    /* Case 8: black-frame commit */
    { struct decon_backend b; setup(&b,loop); reset(); provide_release=0;
      assert(submit(&b,NULL,0)); finish_fence(&b);
      assert(!b.front && b.black_needed==false && b.completed==0);
      output_destroy(&b.output); }

    /* Case 9: failed replacement preserves previous front buffer */
    { struct decon_backend b; setup(&b,loop); reset();
      struct wlr_buffer *a=buffer_new(),*c=buffer_new();
      assert(commit_buffer(&b,a,1)); finish_fence(&b);
      assert(b.front==a && a->n_locks==1);
      assert(commit_buffer(&b,c,1)); assert(c->n_locks==1 && a->n_locks==1);
      fence_status=-1;
      uint64_t one=1; assert(write(signal_fd,&one,sizeof one)==sizeof one);
      if(mock_rel_fd>=0) assert(write(mock_rel_fd,&one,sizeof one)==sizeof one);
      check_fences(b.retire,WL_EVENT_READABLE,&b);
      assert(b.failed && a->n_locks==1 && c->n_locks==1);
      output_destroy(&b.output); assert(a->n_locks==0 && c->n_locks==0);
      wlr_buffer_drop(a); wlr_buffer_drop(c); }

    /* Case 10: repeated framebuffer ownership transitions (reuse) */
    { struct decon_backend b; setup(&b,loop); reset();
      struct wlr_buffer *a=buffer_new(),*c=buffer_new();
      assert(commit_buffer(&b,a,1)); finish_fence(&b);
      for(int i=0;i<1000;i++){
          struct wlr_buffer *next=b.front==a?c:a,*old=b.front;
          assert(commit_buffer(&b,next,1)); assert(old->n_locks==1 && next->n_locks==1);
          finish_fence(&b); assert(old->n_locks==0 && next->n_locks==1);
      }
      assert(b.buffers_seen==2 && b.reuse==999 && b.completed==1001);
      output_destroy(&b.output); wlr_buffer_drop(a); wlr_buffer_drop(c); }

    /* Case 11: generation invalidation -> black required */
    { struct decon_backend b; setup(&b,loop); reset();
      struct wlr_buffer *a=buffer_new(),*c=buffer_new();
      struct wlr_buffer *next=b.front==a?c:a;
      assert(commit_buffer(&b,a,1)); finish_fence(&b);
      next=b.front==a?c:a;
      assert(commit_buffer(&b,next,1)); wlr_nuxel_decon_set_generation(&b.output,2);
      finish_fence(&b); assert(b.wake_pending && b.black_needed);
      assert(!commit_buffer(&b,a,1));
      assert(submit(&b,NULL,0)); finish_fence(&b);
      assert(!b.front && a->n_locks==0 && c->n_locks==0);
      assert(commit_buffer(&b,a,2)); finish_fence(&b); assert(!b.wake_pending);
      output_destroy(&b.output); wlr_buffer_drop(a); wlr_buffer_drop(c); }

    /* Power-off, generation changes while off and re-enable must never
     * submit into the kernel's OFF skip path or restore an old front. */
    { struct decon_backend b; setup(&b,loop); reset();
      struct wlr_buffer *a=buffer_new();
      assert(commit_buffer(&b,a,1)); finish_fence(&b);
      wlr_nuxel_decon_set_power(&b.output,false);
      assert(!b.powered && b.panel_on && b.controller_on && mock_panel_on);
      kick(&b); assert(b.active && b.black_pending);
      finish_fence(&b); assert(!b.panel_on && !b.controller_on && !mock_panel_on && !b.front);
      wlr_nuxel_decon_set_generation(&b.output,2);
      unsigned old=commits; kick(&b); assert(commits==old);
      b.output.enabled=false;
      struct wlr_output_state state; wlr_output_state_init(&state);
      wlr_output_state_set_enabled(&state,true);
      assert(output_commit(&b.output,&state)); assert(b.panel_on && mock_panel_on);
      wlr_output_state_finish(&state); finish_fence(&b);
      assert(b.wake_pending && !b.black_needed);
      assert(commit_buffer(&b,a,2)); finish_fence(&b); assert(!b.wake_pending);
      output_destroy(&b.output); wlr_buffer_drop(a); }

    /* The existing button FIFO requests compositor output power. Queued
     * toggles coalesce; commands arriving during a fence wait are deferred. */
    { struct decon_backend b;setup(&b,loop);reset();
      struct wl_listener request={.notify=requested_state};
      wl_signal_add(&b.output.events.request_state,&request);
      struct wlr_buffer *a=buffer_new();assert(commit_buffer(&b,a,1));
      control_command(&b,"screen-off");kick(&b);
      assert(b.power_requested && b.powered);
      finish_fence(&b);kick(&b);
      assert(!b.powered && !b.output.enabled && b.active && b.black_pending);
      finish_fence(&b);assert(!b.panel_on && !mock_panel_on && !b.front);
      control_command(&b,"screen-on");kick(&b);
      assert(b.powered && b.output.enabled && b.active && b.black_pending);
      finish_fence(&b);assert(b.wake_pending);
      assert(commit_buffer(&b,a,1));finish_fence(&b);assert(!b.wake_pending);
      control_command(&b,"screen-toggle");control_command(&b,"screen-toggle");kick(&b);
      assert(b.powered && !b.power_requested);
      wl_list_remove(&request.link);output_destroy(&b.output);wlr_buffer_drop(a);
    }

    /* The actual production backend, not a copied wake model: unblank EIO
     * keeps the FIFO request pending and never publishes a false enabled
     * output. A black retirement alone cannot complete secure wake. */
    for(int permanent=0;permanent<2;permanent++){
      struct decon_backend b;setup(&b,loop);reset();
      struct wlr_buffer *a=buffer_new();
      assert(commit_buffer(&b,a,1));finish_fence(&b);
      control_command(&b,"screen-off");kick(&b);
      assert(b.active && b.black_pending && b.panel_on);
      finish_fence(&b);assert(!b.panel_on && !b.controller_on && !mock_panel_on);
      mock_unblank_failures=permanent?WAKEMAX_RETRIES:1;
      control_command(&b,"screen-on");kick(&b);
      assert(!b.powered && !b.output.enabled && !b.panel_on &&
          b.power_requested && b.wake_retries==1 && b.panel_attr_errno==-EIO);
      if(permanent){
          for(int i=1;i<WAKEMAX_RETRIES;i++)kick(&b);
          assert(b.failed && !b.powered && !b.output.enabled && !mock_panel_on);
      }else{
          kick(&b);assert(b.powered && b.output.enabled && b.panel_on &&
              !b.power_requested && b.active && b.black_pending);
          finish_fence(&b);assert(b.wake_pending && !b.front && !b.black_needed);
          kick(&b);assert(b.wake_pending && !b.front);
          assert(commit_buffer(&b,a,1));finish_fence(&b);
          assert(!b.wake_pending && b.front==a);
      }
      output_destroy(&b.output);wlr_buffer_drop(a);
    }

    /* Another security transition during a black commit must not clear the
     * newer generation's requirement for a black replacement. */
    { struct decon_backend b; setup(&b,loop); reset();
      wlr_nuxel_decon_set_generation(&b.output,2);
      kick(&b); wlr_nuxel_decon_set_generation(&b.output,3);
      finish_fence(&b); assert(b.black_needed && b.wake_pending);
      kick(&b); finish_fence(&b); assert(!b.black_needed && b.wake_pending);
      output_destroy(&b.output); }

    /* Real wlroots commit transaction: already-signalled fences cannot emit
     * present before output_apply_commit + the commit signal. Alternate two
     * buffers for 2,000 transactions and verify retirement stays bounded. */
    { struct decon_backend b; setup(&b,loop); reset(); provide_release=0; signal_immediately=1;
      struct wl_listener pc={.notify=observed_commit}, pp={.notify=observed_present};
      wl_signal_add(&b.output.events.commit,&pc);wl_signal_add(&b.output.events.present,&pp);
      struct wlr_buffer *a=buffer_new(),*c=buffer_new();
      for(unsigned i=0;i<2000;i++){
          struct wlr_buffer *next=b.front==a?c:a;
          struct wlr_output_state state;wlr_output_state_init(&state);
          wlr_output_state_set_buffer(&state,next);
          assert(wlr_nuxel_decon_authorize(&b.output,next,1));
          assert(wlr_output_commit_state(&b.output,&state));
          wlr_output_state_finish(&state);
          assert(present_events==i && b.active);
          assert(wl_event_loop_dispatch(loop,0)==0);
          assert(present_events==i+1 && b.front==next && !b.active);
      }
      assert(b.buffers_seen==2 && b.reuse==1998);
      wl_list_remove(&pc.link);wl_list_remove(&pp.link);
      output_destroy(&b.output);wlr_buffer_drop(a);wlr_buffer_drop(c); }

    /* Pacing instrumentation: a steady 60 Hz stream must yield ~60 FPS with
     * ~16-17 ms frame times and no fabricated frames during idle gaps. */
    { struct decon_backend b; setup(&b,loop); reset();
      int64_t base=1000000, p50=0, p95=0, p99=0;
      /* 60 Hz for one second: adjacent inter-frame gaps of ~17 ms. */
      for(int i=0;i<60;i++) pace_record(&b, base + i*17);
      unsigned n1=pace_measure(&b, base+60*17, 1000, &p50,&p95,&p99);
      assert(n1>=57 && n1<=60);      /* actual presentations, not gap pairs */
      assert(p50>=16 && p50<=18);    /* ~17 ms */
      assert(p95>=16 && p95<=18);
      assert(p99>=16 && p99<=18);
      assert(b.max_gap_ms==17);
      /* Idle gap is a real gap, not a dropped frame count. */
      pace_record(&b, base+59*17+10000);
      assert(b.max_gap_ms==10000);
      /* One presentation counts as one frame, but has no interval sample. */
      assert(pace_measure(&b, base+59*17+10001, 5000, &p50,&p95,&p99)==1);
      assert(p50==0 && p95==0 && p99==0);
      /* Fill and wrap the ring; a full five seconds at 60 Hz must not be
       * truncated at 256 samples (~51 FPS). */
      b.present_head=b.present_count=0; b.last_present_ms=b.max_gap_ms=0;
      for(int i=0;i<900;i++) pace_record(&b, base + i*1000/60);
      int64_t end=base+899*1000/60;
      assert(pace_measure(&b,end,5000,&p50,&p95,&p99)==300);
      assert(pace_measure(&b,end,1000,&p50,&p95,&p99)==60);
      assert(p50>=16 && p50<=17 && p95<=17 && p99<=17);
      assert(pace_measure(&b,end+6000,5000,&p50,&p95,&p99)==0);
      output_destroy(&b.output);
    }

    wl_event_loop_destroy(loop);
    puts("native backend: retire-only, absent-release, remained=0, ioctl-fail, unsignalled, "
         "fence-error, timeout, duplicate, black, front-preservation, reuse, generation, commit ordering, pacing PASS");
}
