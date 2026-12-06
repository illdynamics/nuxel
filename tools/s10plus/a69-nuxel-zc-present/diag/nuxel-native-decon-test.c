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
#include <string.h>
#include <time.h>
#include <drm_fourcc.h>
#include <GLES3/gl3.h>
#include <wlr/render/gles2.h>
#include <wlr/render/egl.h>
#include <wayland-server-core.h>
#include <wlr/backend.h>
#include <wlr/backend/nuxel_decon.h>
#include <wlr/render/allocator.h>
#include <wlr/render/wlr_renderer.h>
#include <wlr/render/swapchain.h>
#include <wlr/render/pass.h>
#include <wlr/render/wlr_texture.h>
#include <wlr/types/wlr_buffer.h>
#include <wlr/types/wlr_output.h>
#include <wlr/util/log.h>
static struct wlr_renderer *renderer;
static struct wlr_allocator *allocator;
static struct wlr_output *output;
static struct wl_listener new_output, frame, present, output_destroy;
static int width=720,height=1520,failed;
static uint64_t rendered,completed,target=600;
static bool alternating, measurement_done;
static int duration_s;
static uint64_t verify_every;
static double min_fps, max_gap_ms;
static int64_t start,last,max_gap_ns;
static int64_t now_ns(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC,&t); return (int64_t)t.tv_sec*1000000000+t.tv_nsec; }
static void rect(struct wlr_render_pass *pass, int x,int y,int w,int h,float r,float g,float b) {
    wlr_render_pass_add_rect(pass,&(struct wlr_render_rect_options){
        .box={x,y,w,h}, .color={r,g,b,1}, .blend_mode=WLR_RENDER_BLEND_MODE_NONE });
}
static void counter(struct wlr_render_pass *pass, uint64_t value) {
    static const unsigned char digits[10][5] = {
        {7,5,5,5,7},{2,6,2,2,7},{7,1,7,4,7},{7,1,7,1,7},{5,5,7,1,1},
        {7,4,7,1,7},{7,4,7,5,7},{7,1,1,1,1},{7,5,7,5,7},{7,5,7,1,7}};
    char text[24]; snprintf(text,sizeof text,"%08"PRIu64,value);
    rect(pass,64,height/2+96,400,64,0,0,0);
    for (size_t n=0;n<strlen(text);n++)
        for (int y=0;y<5;y++) for (int x=0;x<3;x++)
            if (digits[text[n]-'0'][y] & (4>>x))
                rect(pass,72+n*40+x*8,height/2+104+y*8,8,8,1,1,0);
}
/* Diagnostic only: this copy never participates in presentation. Verify the
 * actual GPU buffer which will be handed to DECON, including all four corners.
 * Save PPM pixels for visual comparison, not merely a screenshot pathname. */
/* Separate diagnostic for imported CPU mapping coherency: GPU-copy into a
 * private Mesa allocation before reading. This never feeds scanout. */
static bool read_via_gpu(struct wlr_buffer *buffer, uint8_t *pixels) {
    struct wlr_egl *egl=wlr_gles2_renderer_get_egl(renderer);
    EGLDisplay d=wlr_egl_get_display(egl), old_d=eglGetCurrentDisplay();
    EGLContext old_c=eglGetCurrentContext();
    EGLSurface old_r=eglGetCurrentSurface(EGL_READ),old_w=eglGetCurrentSurface(EGL_DRAW);
    GLuint source=wlr_gles2_renderer_get_buffer_fbo(renderer,buffer),texture=0,fbo=0;
    if(!source || !eglMakeCurrent(d,EGL_NO_SURFACE,EGL_NO_SURFACE,wlr_egl_get_context(egl))) return false;
    while(glGetError()!=GL_NO_ERROR) {}
    GLboolean scissor=glIsEnabled(GL_SCISSOR_TEST); glDisable(GL_SCISSOR_TEST);
    glGenTextures(1,&texture);glBindTexture(GL_TEXTURE_2D,texture);
    glTexImage2D(GL_TEXTURE_2D,0,GL_RGBA,width,height,0,GL_RGBA,GL_UNSIGNED_BYTE,NULL);
    glGenFramebuffers(1,&fbo);glBindFramebuffer(GL_DRAW_FRAMEBUFFER,fbo);
    glFramebufferTexture2D(GL_DRAW_FRAMEBUFFER,GL_COLOR_ATTACHMENT0,GL_TEXTURE_2D,texture,0);
    bool ok=glCheckFramebufferStatus(GL_DRAW_FRAMEBUFFER)==GL_FRAMEBUFFER_COMPLETE;
    glBindFramebuffer(GL_READ_FRAMEBUFFER,source);
    glBlitFramebuffer(0,0,width,height,0,0,width,height,GL_COLOR_BUFFER_BIT,GL_NEAREST);
    glBindFramebuffer(GL_FRAMEBUFFER,fbo);glFinish();
    glReadPixels(0,0,width,height,GL_RGBA,GL_UNSIGNED_BYTE,pixels);
    ok=ok && glGetError()==GL_NO_ERROR;
    glBindFramebuffer(GL_FRAMEBUFFER,0);glDeleteFramebuffers(1,&fbo);glDeleteTextures(1,&texture);
    if(scissor)glEnable(GL_SCISSOR_TEST);
    eglMakeCurrent(old_d==EGL_NO_DISPLAY?d:old_d,old_w,old_r,old_c);
    return ok;
}
static bool verify_pixels(struct wlr_buffer *buffer) {
    uint8_t *pixels=calloc((size_t)width*height,4);
    if (!pixels) return false;
    bool ok;
    if (getenv("NUXEL_TEST_GPU_READBACK")) {
        /* Do not first exercise the known-bad direct CPU mapping. */
        ok=read_via_gpu(buffer,pixels);
    } else {
        struct wlr_texture *texture=wlr_texture_from_buffer(renderer,buffer);
        if (!texture) { free(pixels); return false; }
        ok=wlr_texture_read_pixels(texture,&(struct wlr_texture_read_pixels_options){
            .data=pixels,.format=DRM_FORMAT_ABGR8888,.stride=width*4});
        wlr_texture_destroy(texture);
    }
    const int xy[8][2]={{16,16},{width-16,16},{16,height-16},{width-16,height-16},
        {width/10,height/6},{3*width/10,height/6},{5*width/10,height/6},{7*width/10,height/6}};
    const uint8_t rgb[8][3]={{255,0,0},{0,255,0},{0,0,255},{255,255,255},
        {255,0,0},{0,255,0},{0,0,255},{255,255,255}};
    for(int i=0;i<(alternating?4:8);i++) {
        uint8_t *p=pixels+4*((size_t)xy[i][1]*width+xy[i][0]);
        if (memcmp(p,rgb[i],3)) {
            fprintf(stderr,"PIXEL_FAIL frame=%"PRIu64" x=%d y=%d rgb=%u,%u,%u expected=%u,%u,%u\n",
                rendered,xy[i][0],xy[i][1],p[0],p[1],p[2],rgb[i][0],rgb[i][1],rgb[i][2]); ok=false;
        }
    }
    /* Check every pixel in a uniform region: isolated probe points can miss
     * cache-line corruption even when all corners happen to be correct. */
    size_t mismatches=0;
    for (int y=48;y<height/3;y++) for (int x=0;x<width;x++) {
        uint8_t expected[3]={0};
        if (alternating) expected[rendered%3]=255;
        else if (x/(width/5)<3) expected[x/(width/5)]=255;
        else if (x/(width/5)==3) memset(expected,255,3);
        uint8_t *p=pixels+4*((size_t)y*width+x);
        if(memcmp(p,expected,3)) mismatches++;
    }
    if(mismatches) {
        fprintf(stderr,"REGION_FAIL frame=%"PRIu64" mismatched_pixels=%zu\n",rendered,mismatches);
        ok=false;
    }
    if (alternating) {
        uint8_t expected[3]={0};expected[rendered%3]=255;
        uint8_t *p=pixels+4*((size_t)(height/4)*width+width/2);
        if(memcmp(p,expected,3)) {
            fprintf(stderr,"BACKGROUND_FAIL frame=%"PRIu64" rgb=%u,%u,%u\n",rendered,p[0],p[1],p[2]);
            ok=false;
        }
    }
    char name[96];snprintf(name,sizeof name,"/tmp/nuxel-native-pattern-%"PRIu64".ppm",rendered);
    FILE *f=fopen(name,"wb");
    if (f) { fprintf(f,"P6\n%d %d\n255\n",width,height);
        for(size_t i=0;i<(size_t)width*height;i++) fwrite(pixels+4*i,1,3,f); fclose(f); }
    struct wlr_dmabuf_attributes a;
    if (!wlr_buffer_get_dmabuf(buffer,&a)) ok=false;
    else printf("PIXELS frame=%"PRIu64" verified=%d format=%08x stride=%u offset=%u modifier=%"PRIu64"\n",
        rendered,ok,a.format,a.stride[0],a.offset[0],a.modifier);
    free(pixels); return ok;
}
static void on_frame(struct wl_listener *listener,void *data) {
    (void)listener;(void)data;
    if (failed || measurement_done || rendered>=target) return;
    struct wlr_output_state state; wlr_output_state_init(&state);
    if (!wlr_output_configure_primary_swapchain(output,&state,&output->swapchain)) { failed=1; goto done; }
    struct wlr_buffer *buffer=wlr_swapchain_acquire(output->swapchain);
    if (!buffer) { failed=1; goto done; }
    struct wlr_render_pass *pass=wlr_renderer_begin_buffer_pass(renderer,buffer,NULL);
    if (!pass) { wlr_buffer_unlock(buffer); failed=1; goto done; }
    /* Full-frame RGB/white/black bars, color gradients, checkerboard,
     * asymmetric corner markers, moving block and decimal frame counter. */
    rect(pass,0,0,width,height,0,0,0);
    rect(pass,0,0,width/5,height/3,1,0,0);
    rect(pass,width/5,0,width/5,height/3,0,1,0);
    rect(pass,2*width/5,0,width/5,height/3,0,0,1);
    rect(pass,3*width/5,0,width/5,height/3,1,1,1);
    for (int x=0;x<width;x+=4) {
        float c=(float)x/width; rect(pass,x,height/3,4,height/3,c,1-c,c);
    }
    for(int y=2*height/3;y<height;y+=32) for(int x=0;x<width;x+=32)
        if (((x/32+y/32)&1)==0) rect(pass,x,y,32,32,1,1,1);
    rect(pass,0,0,48,48,1,0,0); rect(pass,width-48,0,48,48,0,1,0);
    rect(pass,0,height-48,48,48,0,0,1);rect(pass,width-48,height-48,48,48,1,1,1);
    if (alternating) {
        rect(pass,0,0,width,height,rendered%3==0,rendered%3==1,rendered%3==2);
        rect(pass,0,0,48,48,1,0,0);rect(pass,width-48,0,48,48,0,1,0);
        rect(pass,0,height-48,48,48,0,0,1);rect(pass,width-48,height-48,48,48,1,1,1);
    }
    float block=alternating?(rendered%3==0):1;
    rect(pass,(rendered*3)%(width-64),height/2,64,64,block,alternating?block:0,alternating?block:0);
    counter(pass,rendered);
    if (!wlr_render_pass_submit(pass)) { failed=1; wlr_buffer_unlock(buffer); goto done; }
    if ((rendered<3 || rendered+1==target || (verify_every && rendered%verify_every==0)) && !verify_pixels(buffer)) {
        failed=1; wlr_buffer_unlock(buffer); goto done;
    }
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
    if (event->commit_seq != output->commit_seq) {
        fprintf(stderr,"PRESENT_ORDER_ERROR event=%u applied=%u\n",event->commit_seq,output->commit_seq);
        failed=1;return;
    }
    int64_t t=now_ns();
    if (completed) {
        int64_t gap=t-last;
        if (gap>max_gap_ns) max_gap_ns=gap;
        printf("INTERVAL_NS %"PRId64"\n",gap);
    } else start=t;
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
    alternating = getenv("NUXEL_TEST_ALTERNATING") != NULL;
    const char *every=getenv("NUXEL_TEST_VERIFY_EVERY");
    const char *min=getenv("NUXEL_TEST_MIN_FPS");
    const char *gap=getenv("NUXEL_TEST_MAX_GAP_MS");
    char *end;
    if (every) { verify_every=strtoull(every,&end,10); if (!*every || *end || !verify_every || verify_every>1000000) return 2; }
    if (min) { min_fps=strtod(min,&end); if (!*min || *end || !(min_fps>0 && min_fps<=1000)) return 2; }
    if (gap) { max_gap_ms=strtod(gap,&end); if (!*gap || *end || !(max_gap_ms>0 && max_gap_ms<=3600000)) return 2; }
    const char *duration=getenv("NUXEL_TEST_SECONDS");
    if (duration) { duration_s=atoi(duration); if(duration_s<1 || duration_s>3600)return 2; target=1000000; }
    wlr_log_init(getenv("NUXEL_TEST_DEBUG")?WLR_DEBUG:WLR_INFO,NULL);setvbuf(stdout,NULL,_IOLBF,0);
    struct wl_display *display=wl_display_create();
    struct wl_event_loop *loop=wl_display_get_event_loop(display);
    struct wlr_backend *backend=wlr_nuxel_decon_backend_create(loop);
    if (!backend) return 2;
    renderer=wlr_renderer_autocreate(backend);if (!renderer) return 3;
    allocator=wlr_allocator_autocreate(backend,renderer);if (!allocator) return 4;
    new_output.notify=on_output;wl_signal_add(&backend->events.new_output,&new_output);
    if (!wlr_backend_start(backend)) return 5;
    int64_t window_start=now_ns();
    int64_t deadline=window_start+(duration_s?(int64_t)duration_s*1000000000:
        ((int64_t)target*100+10000)*1000000);
    while (!failed && completed<target && now_ns()<deadline) {
        if (wl_event_loop_dispatch(loop,50)<0) failed=1;
    }
    measurement_done=true;
    int64_t window_end=now_ns();
    double fps=completed>1 && last>start?(completed-1)*1e9/(last-start):0;
    double window_fps=window_end>window_start?completed*1e9/(window_end-window_start):0;
    /* Include trailing silence: an early burst followed by a stall must
     * not pass an endurance rate/gap gate. */
    int64_t trailing=completed?window_end-last:window_end-window_start;
    if (duration_s && trailing>max_gap_ns) max_gap_ns=trailing;
    if ((!duration_s && completed<target) || (duration_s && completed<2)) failed=1;
    if (min_fps && window_fps<min_fps) failed=1;
    if (max_gap_ms && max_gap_ns/1e6>max_gap_ms) failed=1;
    printf("RESULT rendered=%"PRIu64" completed=%"PRIu64" fps=%.3f window_fps=%.3f max_gap_ms=%.3f failed=%d\n",
        rendered,completed,fps,window_fps,max_gap_ns/1e6,failed);
    /* Permit final periodic telemetry without scheduling more frames. */
    for (int i=0;i<20;i++) wl_event_loop_dispatch(loop,50);
    wl_list_remove(&new_output.link);
    wlr_backend_destroy(backend);wlr_allocator_destroy(allocator);wlr_renderer_destroy(renderer);
    wl_display_destroy(display);return failed?1:0;
}
