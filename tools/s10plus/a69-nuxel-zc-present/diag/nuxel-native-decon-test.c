/* Native output diagnostic: real GPU draws into the compositor swapchain,
 * completed DECON presentation and persistent reuse. Requires exclusive owner.
 * Contains no applications or personal surfaces. Does not authorize app frames.
 */
#define _POSIX_C_SOURCE 200809L
#define WLR_USE_UNSTABLE
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <inttypes.h>
#include <time.h>
#include <wayland-server-core.h>
#include <wlr/backend.h>
#include <wlr/backend/nuxel_decon.h>
#include <wlr/render/allocator.h>
#include <wlr/render/wlr_renderer.h>
#include <wlr/render/swapchain.h>
#include <wlr/render/pass.h>
#include <wlr/types/wlr_buffer.h>
#include <wlr/types/wlr_output.h>
#include <wlr/util/log.h>
static struct wlr_renderer *renderer;
static struct wlr_allocator *allocator;
static struct wlr_output *output;
static struct wl_listener new_output, frame, present, output_destroy;
static int width=720,height=1520,failed;
static uint64_t rendered,completed,target=600;
static int64_t start,last;
static int64_t now_ns(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC,&t); return (int64_t)t.tv_sec*1000000000+t.tv_nsec; }
static void rect(struct wlr_render_pass *pass, int x,int y,int w,int h,float r,float g,float b) {
    wlr_render_pass_add_rect(pass,&(struct wlr_render_rect_options){
        .box={x,y,w,h}, .color={r,g,b,1}, .blend_mode=WLR_RENDER_BLEND_MODE_NONE });
}
static void on_frame(struct wl_listener *listener,void *data) {
    (void)listener;(void)data;
    if (failed || rendered>=target) return;
    struct wlr_output_state state; wlr_output_state_init(&state);
    if (!wlr_output_configure_primary_swapchain(output,&state,&output->swapchain)) { failed=1; goto done; }
    struct wlr_buffer *buffer=wlr_swapchain_acquire(output->swapchain);
    if (!buffer) { failed=1; goto done; }
    struct wlr_render_pass *pass=wlr_renderer_begin_buffer_pass(renderer,buffer,NULL);
    if (!pass) { wlr_buffer_unlock(buffer); failed=1; goto done; }
    /* Full-frame base with visible one-pixel alternating rows, column stripes,
     * RGB primaries, greyscale gradient and distinct corner markers. */
    rect(pass,0,0,width,height,0,0,0);
    for (int y=0;y<height/3;y+=2) rect(pass,0,y,width,1,1,1,1);
    for (int x=0;x<width;x+=8) rect(pass,x,height/3,4,height/3,0,1,0);
    for (int x=0;x<width;x+=4) {
        float c=(float)x/width; rect(pass,x,2*height/3,4,height/3,c,c,c);
    }
    rect(pass,0,0,48,48,1,0,0); rect(pass,width-48,0,48,48,0,1,0);
    rect(pass,0,height-48,48,48,0,0,1);rect(pass,width-48,height-48,48,48,1,1,1);
    rect(pass,(rendered*3)%(width-64),height/2,64,64,1,0,0);
    if (!wlr_render_pass_submit(pass)) { failed=1; wlr_buffer_unlock(buffer); goto done; }
    wlr_output_state_set_buffer(&state,buffer);
    bool allowed=wlr_nuxel_decon_authorize(output,buffer,1);
    wlr_buffer_unlock(buffer);
    if (!allowed || !wlr_output_commit_state(output,&state)) { failed=1; goto done; }
    rendered++;
done:
    wlr_output_state_finish(&state);
}
static void on_present(struct wl_listener *listener,void *data) {
    (void)listener;
    struct wlr_output_event_present *event=data;
    if (!event->presented) { failed=1;return; }
    int64_t t=now_ns();
    if (completed) printf("INTERVAL_NS %"PRId64"\n",t-last);
    else start=t;
    last=t;completed++;
}
static void on_destroy(struct wl_listener *listener,void *data) {
    (void)listener;(void)data;
    wl_list_remove(&frame.link);wl_list_remove(&present.link);wl_list_remove(&output_destroy.link);
    output=NULL;
}
static void on_output(struct wl_listener *listener,void *data) {
    (void)listener;output=data;
    if (!wlr_output_init_render(output,allocator,renderer)) {failed=1;return;}
    frame.notify=on_frame;wl_signal_add(&output->events.frame,&frame);
    present.notify=on_present;wl_signal_add(&output->events.present,&present);
    output_destroy.notify=on_destroy;wl_signal_add(&output->events.destroy,&output_destroy);
    wlr_nuxel_decon_set_generation(output,1);
    struct wlr_output_state state;wlr_output_state_init(&state);
    wlr_output_state_set_enabled(&state,true);
    wlr_output_state_set_custom_mode(&state,width,height,60000);
    if (!wlr_output_commit_state(output,&state)) failed=1;
    wlr_output_state_finish(&state);
}
int main(int argc,char **argv) {
    if (argc>1) target=strtoull(argv[1],NULL,10);
    if (argc>2) width=atoi(argv[2]);
    if (argc>3) height=atoi(argv[3]);
    if (!target || target>1000000) return 2;
    wlr_log_init(WLR_DEBUG,NULL);setvbuf(stdout,NULL,_IOLBF,0);
    struct wl_display *display=wl_display_create();
    struct wl_event_loop *loop=wl_display_get_event_loop(display);
    struct wlr_backend *backend=wlr_nuxel_decon_backend_create(loop);
    if (!backend) return 2;
    renderer=wlr_renderer_autocreate(backend);if (!renderer) return 3;
    allocator=wlr_allocator_autocreate(backend,renderer);if (!allocator) return 4;
    new_output.notify=on_output;wl_signal_add(&backend->events.new_output,&new_output);
    if (!wlr_backend_start(backend)) return 5;
    int64_t deadline=now_ns()+((int64_t)target*100+10000)*1000000;
    while (!failed && completed<target && now_ns()<deadline) {
        if (wl_event_loop_dispatch(loop,50)<0) failed=1;
    }
    if (completed<target) failed=1;
    printf("RESULT rendered=%"PRIu64" completed=%"PRIu64" fps=%.3f failed=%d\n",
        rendered,completed,completed>1?(completed-1)*1e9/(last-start):0,failed);
    /* Permit final periodic telemetry before teardown. */
    for (int i=0;i<20;i++) wl_event_loop_dispatch(loop,50);
    wl_list_remove(&new_output.link);
    wlr_backend_destroy(backend);wlr_allocator_destroy(allocator);wlr_renderer_destroy(renderer);
    wl_display_destroy(display);return failed?1:0;
}
