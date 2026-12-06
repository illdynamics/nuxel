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
static unsigned commits;
static int signal_fd=-1;

static int test_ioctl(int fd, unsigned long request, ...);
static int test_open(const char *path,int flags,...){(void)path;(void)flags;return open("/dev/null",O_WRONLY|O_CLOEXEC);}
static FILE *test_fopen(const char *path,const char *mode){(void)path;(void)mode;return NULL;}
#define open test_open
#define fopen test_fopen
#define ioctl test_ioctl
#include "../../tools/s10plus/a69-nuxel-zc-present/native/nuxel-decon.c"
#undef open
#undef fopen
#undef ioctl

static int test_ioctl(int fd,unsigned long request,...){
    (void)fd;
    if(request==FBIOBLANK){
        va_list ap;va_start(ap,request);int mode=va_arg(ap,int);va_end(ap);
        mock_panel_on=mode==FB_BLANK_UNBLANK;return 0;
    }
    va_list ap;va_start(ap,request);void *arg=va_arg(ap,void*);va_end(ap);
    if(request==SYNC_IOC_FILE_INFO){((struct sync_file_info*)arg)->status=fence_status;return 0;}
    assert(request==S3CFB_WIN_CONFIG);
    assert(mock_panel_on); /* OFF accepts no real display transaction. */
    struct decon_win_config_data *wd=arg;commits++;
    if(inject_failure){errno=EIO;return -1;}
    assert(wd->config[0].dst.w==1440);
    if(wd->config[0].state==DECON_WIN_STATE_BUFFER)assert(wd->config[0].src.f_w==736);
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
        .n_planes=1,.modifier=DRM_FORMAT_MOD_LINEAR,.format=DRM_FORMAT_XRGB8888,
        .stride={2944},.fd={10}};return true;
}
static void free_buffer(struct wlr_buffer *buffer){wlr_buffer_finish(buffer);free(buffer);}
static const struct wlr_buffer_impl buffer_impl={.destroy=free_buffer,.get_dmabuf=get_dmabuf};
static struct wlr_buffer *buffer_new(void){
    struct wlr_buffer *buffer=calloc(1,sizeof *buffer);
    wlr_buffer_init(buffer,&buffer_impl,720,1520);return buffer;
}
static void setup(struct decon_backend *b,struct wl_event_loop *loop){
    *b=(struct decon_backend){.loop=loop,.fb=-1,.owner=-1,.retire=-1,.release=-1,
        .powered=true,.panel_on=true,.wake_pending=true,.generation=1,.wake=1};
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
    mock_panel_on=1;
}
int main(void){
    struct wl_event_loop *loop=wl_event_loop_create();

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
      assert(!commit_buffer(&b,a,1)); assert(b.failed && b.completed==0);
      output_destroy(&b.output); wlr_buffer_drop(a); }

    /* Case 2: release fence present, both must signal */
    { struct decon_backend b; setup(&b,loop); reset();
      struct wlr_buffer *a=buffer_new();
      assert(commit_buffer(&b,a,1)); assert(b.release>=0);
      finish_fence(&b); assert(b.front==a && b.completed==1);
      output_destroy(&b.output); wlr_buffer_drop(a); }

    /* Case 3: real ioctl failure */
    { struct decon_backend b; setup(&b,loop); reset(); inject_failure=1;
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
      kick(&b); assert(b.active && b.black_pending);
      finish_fence(&b); assert(!b.panel_on && !mock_panel_on && !b.front);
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

    wl_event_loop_destroy(loop);
    puts("native backend: retire-only, absent-release, remained=0, ioctl-fail, unsignalled, "
         "fence-error, timeout, duplicate, black, front-preservation, reuse, generation, commit ordering PASS");
}
