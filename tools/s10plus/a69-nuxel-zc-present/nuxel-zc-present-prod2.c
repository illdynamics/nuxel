/* PERF18D canonical external presenter. GPU screencopy -> persistent LINEAR
 * DMA-BUF -> Samsung DPU20. No CPU pixel mapping, copying or scaling.
 *
 * A commit fence releases the PREVIOUS front, not the submitted buffer.
 * A single pending display commit bounds queue depth. Wayland buffers and
 * DMA-BUFs survive frames; only capture request objects are per-frame.
 *
 * Requires the canonical wlroots kbase producer-completion patch. The
 * compositor (phoc) is the single content authority: it renders the lock UI
 * while locked and app content while unlocked, so every captured frame is the
 * correct frame for the current state. Lock-state changes invalidate the
 * generation only (so transitions re-capture immediately).
 */
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <inttypes.h>
#include <poll.h>
#include <signal.h>
#include <stdarg.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/signalfd.h>
#include <sys/stat.h>
#include <time.h>
#include <unistd.h>
#include <wayland-client.h>
#include "linux-dmabuf-unstable-v1-client-protocol.h"
#include "wlr-screencopy-unstable-v1-client-protocol.h"
#include "decon-uapi.h"
#include "dmabuf-alloc.h"
#include "present-fence.h"
#include "present-state.h"
#include "../common/nuxel-display-owner.h"

#define STATE_FILE "/run/nuxel-zc-present.json"
#define CTRL_FIFO "/run/nuxel-wl-fb.cmd"
#define OWNER_LOCK "/run/nuxel-fb-owner.lock"
#define BACKLIGHT "/sys/class/backlight/panel/brightness"
#define BL_POWER "/sys/class/backlight/panel/bl_power"
#define BL_MAX "/sys/class/backlight/panel/max_brightness"
#define LOCK_STATE "/run/nuxel/security/lock-state.json"
#define MAX_POOL 3
#define XR24 0x34325258u
#define AB24 0x34324241u
#define PANEL_W 1440
#define PANEL_H 3040
#define COMMIT_TIMEOUT_MS 250
#define CAPTURE_TIMEOUT_MS 30000

struct slot {
  struct slot_lifecycle life;
  int fd;
  uint64_t identity, modifier, buffer_generation;
  uint32_t width, height, pitch, format;
  size_t size;
  struct wl_buffer *buffer;
  struct zwp_linux_buffer_params_v1 *params;
};
struct capture {
  struct zwlr_screencopy_frame_v1 *frame;
  struct wl_callback *cancel_barrier;
  struct slot *slot;
  uint32_t width, height, format;
  uint64_t lock, wake;
  int64_t deadline;
  bool dimensions, ready, failed, damage, full, cancelling;
};
struct display_commit {
  struct slot *next;
  int retire, release;
  int64_t deadline;
  bool active, black;
};
static struct wl_display *dpy;
static struct wl_output *output;
static struct zwlr_screencopy_manager_v1 *scm;
static struct zwp_linux_dmabuf_v1 *dmabuf;
static struct slot pool[MAX_POOL];
static struct slot *front;
static struct capture cap;
static struct display_commit commit = { .retire = -1, .release = -1 };
static int pool_size = 3, fb = -1, owner = -1, control = -1, signals = -1;
static bool running = true, fatal, globals_done, replace_pool;
static bool display_on = true, wake_pending = true, force_capture = true;
static bool locked = true, secure = true, black_needed = true;  /* secure: compositor is content authority */
static int brightness = 128, fps = 60;
static uint64_t lock_generation, wake_generation = 1, frame_generation, wake_first_frame = 1;
static uint64_t allocations, imports, reuse, generation_changes, completed, captures;
static uint64_t fence_timeouts, failed_imports, failed_commits, cancellations, damages;
static int64_t next_capture, last_report, last_complete, interval_total;
static uint64_t interval_count;
static uint32_t intervals[1001];

static int64_t now_ms(void) {
  struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t);
  return (int64_t)t.tv_sec * 1000 + t.tv_nsec / 1000000;
}
static void log_message(const char *fmt, ...) {
  va_list ap; va_start(ap, fmt); vfprintf(stderr, fmt, ap); va_end(ap); fputc('\n', stderr);
}
static void fail(const char *why) {
  log_message("FAIL reason=%s errno=%d", why, errno);
  fatal = true; running = false;
}
static int read_int(const char *path) {
  FILE *f = fopen(path, "re"); int v = -1;
  if (f) { if (fscanf(f, "%d", &v) != 1) v = -1; fclose(f); } return v;
}
static void write_int(const char *path, int value) {
  int fd = open(path, O_WRONLY | O_CLOEXEC);
  if (fd >= 0) { char b[32]; int n = snprintf(b,sizeof b,"%d\n",value);
    if (write(fd,b,n) != n) log_message("CONTROL_WRITE_FAIL path=%s",path);
    close(fd); }
}
/* Soft-darken: drop the backlight only.  NEVER power the panel down here.
 * On this Samsung command-mode DECON panel, BL_POWER=4 (FB_BLANK_POWERDOWN)
 * runs a full decon_disable / panel power-down sequence which, during early
 * boot (concurrent CP modem init), triggered a boot crash-loop.  The DECON
 * COLOR (black) frame latches a true black screen; explicit screen-off is
 * the ONLY state that may power the panel down. */
static void darken(void) { write_int(BACKLIGHT, 0); }
static void panel_off(void) { write_int(BACKLIGHT, 0); write_int(BL_POWER, 4); }
static void close_fd(int *fd) { if (*fd >= 0) { close(*fd); *fd = -1; } }
static void capture_cancel(void);
static void invalidate(void) {
  force_capture = true; black_needed = true; wake_pending = display_on;
  wake_generation++; wake_first_frame = frame_generation + 1;
  darken(); capture_cancel();
}
/* Security authority: /run/nuxel/security/lock-state.json holds the locked
 * boolean.  The compositor (phoc) is the single content authority: while locked
 * it renders only the lock UI and never unlocked application frames, so every
 * compositor frame presented by this bridge is already the correct frame for the
 * current state.  No separate secure-frame acknowledgment exists in this
 * generation; the previous presenter required one (which was never written),
 * permanently fail-closing and leaving the display blank/white on the lock boot.
 * The presenter therefore always admits the compositor's frame. `locked` is kept
 * only to invalidate generations on lock/unlock transitions (so a freshly
 * unlocked surface re-captures immediately) and for diagnostics. */
static void security_read(void) {
  char b[2048] = {0}; bool next_locked = true;
  FILE *f = fopen(LOCK_STATE,"re");
  if (f) { size_t n=fread(b,1,sizeof b-1,f); b[n]=0; fclose(f); }
  char *p = strstr(b,"\"locked\"");
  if (p && (p=strchr(p,':'))) { p++; while (*p==' ' || *p=='\t') p++; next_locked = strncmp(p,"false",5)!=0; }
  if (locked != next_locked) {
    locked = next_locked; invalidate();
    log_message("SECURITY_STATE locked=%d", locked);
  }
}

static void display_set(bool on) {
  if (display_on == on) return;
  int b=read_int(BACKLIGHT), m=read_int(BL_MAX);
  if (b>255) brightness=b; else if (m>1) brightness=m/2;
  display_on=on;
  if (!on) {
    /* Explicit screen-off: this is the only state allowed to power the panel
     * down.  Invalidate (which latches a black frame + repaint generation) and
     * then power down the panel. */
    invalidate();
    panel_off();
  } else {
    invalidate();
  }
  log_message("DISPLAY_REQUEST on=%d wake=%"PRIu64,on,wake_generation);
}
static void command(const char *line) {
  if (!strcmp(line,"screen-off")) display_set(false);
  else if (!strcmp(line,"screen-on")) display_set(true);
  else if (!strcmp(line,"screen-toggle")) display_set(!display_on);
  else if (!strcmp(line,"repaint")) { force_capture=true; capture_cancel(); }
  else if (!strncmp(line,"fps ",4)) { int f=atoi(line+4); if (f>=40 && f<=60) fps=f; }
  else if (!strncmp(line,"lock ",5)) {
    /* The compositor re-renders the lock UI on the next frame. */
    locked=true; invalidate();
  }
}
static void control_read(void) {
  static char line[256]; static size_t used; static bool overflow;
  char b[1024]; ssize_t n;
  for (int batch=0;batch<16 && (n=read(control,b,sizeof b))>0;batch++) {
    for (ssize_t i=0;i<n;i++) {
      if (b[i]=='\n') { if (!overflow) { line[used]=0; command(line); } used=0; overflow=false; }
      else if (used+1<sizeof line && !overflow) line[used++]=b[i];
      else overflow=true;
    }
  }
}
static void buffer_release(void *data, struct wl_buffer *buffer) {
  (void)buffer; struct slot *s=data; slot_release(&s->life);
}
static const struct wl_buffer_listener buffer_listener = { .release=buffer_release };
static void import_created(void *data, struct zwp_linux_buffer_params_v1 *params, struct wl_buffer *buffer) {
  struct slot *s=data; s->buffer=buffer; imports++;
  wl_buffer_add_listener(buffer,&buffer_listener,s);
  zwp_linux_buffer_params_v1_destroy(params); s->params=NULL;
}
static void import_failed(void *data, struct zwp_linux_buffer_params_v1 *params) {
  struct slot *s=data; s->params=NULL; s->life.state=SLOT_QUARANTINED;
  zwp_linux_buffer_params_v1_destroy(params); failed_imports++; fail("dmabuf import");
}
static const struct zwp_linux_buffer_params_v1_listener import_listener={import_created,import_failed};
static bool pool_create(uint32_t w,uint32_t h,uint32_t format) {
  generation_changes++;
  for (int i=0;i<pool_size;i++) {
    struct slot *s=&pool[i];
    s->fd=nuxel_dmabuf_alloc(w,h,&s->pitch,&s->size);
    if (s->fd<0) { fail("pool allocation"); return false; }
    allocations++; s->identity=allocations; s->buffer_generation=generation_changes;
    s->width=w; s->height=h; s->format=format; s->modifier=0;
    s->params=zwp_linux_dmabuf_v1_create_params(dmabuf);
    zwp_linux_buffer_params_v1_add_listener(s->params,&import_listener,s);
    /* libwayland duplicates fd arguments; the caller retains its descriptor. */
    zwp_linux_buffer_params_v1_add(s->params,s->fd,0,0,s->pitch,0,0);
    zwp_linux_buffer_params_v1_create(s->params,w,h,format,0);
  }
  return true;
}
static void pool_destroy(void) {
  for (int i=0;i<pool_size;i++) {
    if (pool[i].buffer) wl_buffer_destroy(pool[i].buffer);
    if (pool[i].params) zwp_linux_buffer_params_v1_destroy(pool[i].params);
    close_fd(&pool[i].fd); pool[i]=(struct slot){.fd=-1};
  }
}
static void capture_destroy(void) {
  if (cap.frame) zwlr_screencopy_frame_v1_destroy(cap.frame);
  cap=(struct capture){0};
}
static void cancelled(void *data, struct wl_callback *cb, uint32_t serial) {
  (void)data;(void)serial;
  wl_callback_destroy(cb);
  /* Retain the proxy/listener until this ordered barrier: a terminal producer
   * failure queued before cancellation must not disappear as a discarded event.
   * The server has handled the destructor before acknowledging the barrier. */
  if (cap.slot) {
    if (cap.failed) cap.slot->life.state=SLOT_QUARANTINED;
    else slot_cancel_done(&cap.slot->life);
  }
  wl_proxy_destroy((struct wl_proxy *)cap.frame);
  cap=(struct capture){0};
}
static const struct wl_callback_listener cancel_listener={cancelled};
static void capture_cancel(void) {
  if (!cap.frame || cap.cancelling) return;
  cap.cancelling=true; cancellations++;
  if (cap.slot) slot_cancel(&cap.slot->life);
  /* Marshal the destructor, but retain the local proxy through the barrier. */
  wl_proxy_marshal_flags((struct wl_proxy *)cap.frame, ZWLR_SCREENCOPY_FRAME_V1_DESTROY,
    NULL,wl_proxy_get_version((struct wl_proxy *)cap.frame),0);
  cap.cancel_barrier=wl_display_sync(dpy);
  wl_callback_add_listener(cap.cancel_barrier,&cancel_listener,NULL);
  cap.deadline=now_ms()+1000;
}
static void sc_buffer(void *d,struct zwlr_screencopy_frame_v1 *f,uint32_t fmt,uint32_t w,uint32_t h,uint32_t pitch) {
  (void)d;(void)f;(void)fmt;(void)w;(void)h;(void)pitch;
}
static void sc_flags(void *d,struct zwlr_screencopy_frame_v1 *f,uint32_t flags) {
  (void)d;(void)f; if (flags) { cap.failed=true; fail("unsupported capture orientation"); }
}
static void sc_ready(void *d,struct zwlr_screencopy_frame_v1 *f,uint32_t hi,uint32_t lo,uint32_t ns) {
  (void)d;(void)f;(void)hi;(void)lo;(void)ns; cap.ready=true;
  if (!cap.cancelling && cap.slot) slot_produced(&cap.slot->life);
}
static void sc_failed(void *d,struct zwlr_screencopy_frame_v1 *f) {
  (void)d;(void)f; cap.failed=true;
  if (cap.slot) cap.slot->life.state=SLOT_QUARANTINED;
  fail("capture or producer completion failed");
}
static void sc_damage(void *d,struct zwlr_screencopy_frame_v1 *f,uint32_t x,uint32_t y,uint32_t w,uint32_t h) {
  (void)d;(void)f;(void)x;(void)y; if (w && h) cap.damage=true;
}
static void sc_dmabuf(void *d,struct zwlr_screencopy_frame_v1 *f,uint32_t fmt,uint32_t w,uint32_t h) {
  (void)d;(void)f; cap.format=fmt; cap.width=w; cap.height=h;
}
static void sc_done(void *d,struct zwlr_screencopy_frame_v1 *f) { (void)d;(void)f; cap.dimensions=true; }
static const struct zwlr_screencopy_frame_v1_listener sc_listener={
  sc_buffer,sc_flags,sc_ready,sc_failed,sc_damage,sc_dmabuf,sc_done
};
static void global(void *d,struct wl_registry *r,uint32_t id,const char *name,uint32_t version) {
  (void)d;
  if (!strcmp(name,wl_output_interface.name) && !output)
    output=wl_registry_bind(r,id,&wl_output_interface,version<3?version:3);
  if (!strcmp(name,zwlr_screencopy_manager_v1_interface.name) && version>=3)
    scm=wl_registry_bind(r,id,&zwlr_screencopy_manager_v1_interface,3);
  if (!strcmp(name,zwp_linux_dmabuf_v1_interface.name) && version>=3)
    dmabuf=wl_registry_bind(r,id,&zwp_linux_dmabuf_v1_interface,3);
}
static void global_remove(void *d,struct wl_registry *r,uint32_t id) { (void)d;(void)r;(void)id; }
static const struct wl_registry_listener registry_listener={global,global_remove};
static void sync_done(void *d,struct wl_callback *cb,uint32_t serial) {
  (void)d;(void)serial; globals_done=true; wl_callback_destroy(cb);
}
static const struct wl_callback_listener sync_listener={sync_done};

static void config_init(struct decon_win_config_data *wd) {
  memset(wd,0,sizeof *wd); wd->retire_fence=-1; wd->fd_odma=-1;
  for (int i=0;i<=MAX_DECON_WIN;i++) {
    wd->config[i].acq_fence=-1; wd->config[i].rel_fence=-1;
    for (int p=0;p<3;p++) wd->config[i].fd_idma[p]=-1;
  }
  wd->config[0].dst=(struct decon_frame){ .w=PANEL_W,.h=PANEL_H,.f_w=PANEL_W,.f_h=PANEL_H };
}
static bool display_submit(struct slot *s) {
  if (commit.active) return false;
  struct decon_win_config_data wd; config_init(&wd);
  struct decon_win_config *c=&wd.config[0];
  if (s) {
    if (!slot_authorized(&s->life,lock_generation,wake_generation) || !display_on) return false;
    c->state=DECON_WIN_STATE_BUFFER; c->fd_idma[0]=s->fd;
    c->plane_alpha=255; c->blending=DECON_BLENDING_NONE; c->idma_type=IDMA_G0;
    c->format=s->format==XR24?DECON_PIXEL_FORMAT_XRGB_8888:DECON_PIXEL_FORMAT_ABGR_8888;
    c->dpp_parm.comp_src=DPP_COMP_SRC_NONE;
    c->src=(struct decon_frame){ .w=s->width,.h=s->height,.f_w=s->pitch/4,.f_h=s->height };
  } else { c->state=DECON_WIN_STATE_COLOR; c->color=0; }
  int rc=ioctl(fb,S3CFB_WIN_CONFIG,&wd);
  if (rc<0 || wd.retire_fence<0) {
    failed_commits++;
    if (s) s->life.state=SLOT_QUARANTINED;
    /* Only these two descriptors are returned for our single buffer window. */
    close_fd(&wd.retire_fence);
    if (s) close_fd(&c->rel_fence);
    fail("DECON submission failed/skipped/missing fence"); return false;
  }
  if (s && !slot_submit(&s->life,lock_generation,wake_generation)) { fail("ownership transition"); return false; }
  commit=(struct display_commit){ .active=true,.black=!s,.next=s,
    .retire=wd.retire_fence,.release=s?c->rel_fence:-1,.deadline=now_ms()+COMMIT_TIMEOUT_MS };
  return true;
}
static void display_completion(void) {
  if (!commit.active) return;
  int status=nuxel_fence_status(commit.retire);
  int release=commit.release<0?1:nuxel_fence_status(commit.release);
  if (status<0 || release<0 || now_ms()>=commit.deadline) {
    if (!status || !release) fence_timeouts++;
    if (front) front->life.state=SLOT_QUARANTINED;
    if (commit.next) commit.next->life.state=SLOT_QUARANTINED;
    fail("DECON fence timeout/error"); return;
  }
  if (status!=1 || release!=1) return;
  if (!slot_retire(commit.next?&commit.next->life:NULL,front?&front->life:NULL,1)) { fail("retire ownership"); return; }
  front=commit.next;
  close_fd(&commit.retire); close_fd(&commit.release); commit.active=false;
  if (commit.black) { black_needed=false; return; }
  completed++;
  int64_t now=now_ms();
  if (last_complete) { int64_t dt=now-last_complete; intervals[dt>1000?1000:dt]++; interval_total+=dt; interval_count++; }
  last_complete=now;
  if (wake_pending && secure && display_on &&
      slot_wake_confirmed(&front->life,lock_generation,wake_generation,wake_first_frame)) {
    write_int(BL_POWER,0); write_int(BACKLIGHT,brightness); wake_pending=false;
    log_message("WAKE_COMPLETED generation=%"PRIu64" frame=%"PRIu64,wake_generation,front->life.frame);
  }
}
/* One prepared Wayland read per poll. Every exit reads or cancels that read.
 * Controls/signals run before callbacks can admit captured frames. */
static void pump(int timeout) {
  while (wl_display_prepare_read(dpy)!=0) {
    if (wl_display_dispatch_pending(dpy)<0) goto lost;
  }
  int flushed=wl_display_flush(dpy);
  if (flushed<0 && errno!=EAGAIN) { wl_display_cancel_read(dpy); goto lost; }
  struct pollfd fds[5]={
    {.fd=wl_display_get_fd(dpy),.events=POLLIN | (flushed<0?POLLOUT:0)},
    {.fd=control,.events=POLLIN}, {.fd=signals,.events=POLLIN},
    {.fd=commit.retire,.events=POLLIN}, {.fd=commit.release,.events=POLLIN}
  };
  int rc=poll(fds,5,timeout);
  if (rc<0) { wl_display_cancel_read(dpy); if (errno!=EINTR) fail("event poll"); return; }
  if (fds[0].revents&POLLIN) { if (wl_display_read_events(dpy)<0) goto lost; }
  else wl_display_cancel_read(dpy);
  if (fds[0].revents&(POLLERR|POLLHUP|POLLNVAL)) goto lost;
  if (fds[2].revents&POLLIN) { struct signalfd_siginfo sig; if (read(signals,&sig,sizeof sig)>0) running=false; }
  if (fds[1].revents&POLLIN) control_read();
  security_read();
  if (wl_display_dispatch_pending(dpy)<0) goto lost;
  display_completion(); return;
lost:
  fail("Wayland disconnected");
}
static void capture_step(void) {
  if (cap.frame && now_ms()>=cap.deadline) {
    if (cap.cancelling || !cap.slot || cap.full) fail("capture deadline");
    else capture_cancel();
    return;
  }
  if (cap.cancelling) return;
  if (!display_on || black_needed) { capture_cancel(); return; }
  if (!cap.frame) {
    if (now_ms()<next_capture) return;
    cap=(struct capture){.lock=lock_generation,.wake=wake_generation,.full=force_capture,.deadline=now_ms()+1000};
    cap.frame=zwlr_screencopy_manager_v1_capture_output(scm,0,output);
    if (!cap.frame) { fail("capture allocation"); return; }
    zwlr_screencopy_frame_v1_add_listener(cap.frame,&sc_listener,NULL);
    return;
  }
  if (cap.lock!=lock_generation || cap.wake!=wake_generation) { capture_cancel(); return; }
  if (!cap.dimensions) return;
  if (!cap.width || !cap.height || (cap.format!=XR24 && cap.format!=AB24)) { fail("unsupported capture layout"); return; }
  if (pool[0].fd<0) { if (!pool_create(cap.width,cap.height,cap.format)) return; }
  if (pool[0].width!=cap.width || pool[0].height!=cap.height || pool[0].format!=cap.format) {
    /* Drain the existing generation before replacing its allocations. */
    replace_pool=true; invalidate(); return;
  }
  if (!cap.slot) {
    for (int i=0;i<pool_size;i++) {
      struct slot *s=&pool[i];
      if (!s->buffer || s->life.state!=SLOT_FREE) continue;
      if (s->life.frame) reuse++;
      if (!slot_begin(&s->life,++frame_generation,cap.lock,cap.wake)) { fail("capture ownership"); return; }
      cap.slot=s; cap.deadline=now_ms()+(cap.full?1000:CAPTURE_TIMEOUT_MS);
      if (cap.full) zwlr_screencopy_frame_v1_copy(cap.frame,s->buffer);
      else zwlr_screencopy_frame_v1_copy_with_damage(cap.frame,s->buffer);
      return;
    }
    return;
  }
  if (!cap.ready || commit.active) return;
  /* wlroots copies the ENTIRE frame on each damage-triggered request, so no
   * previous contents/buffer age are assumed when rotating persistent slots. */
  if (cap.damage) damages++;
  security_read();
  if (cap.cancelling) return;
  if (display_submit(cap.slot)) {
    captures++; force_capture=false; next_capture=now_ms()+1000/fps;
    capture_destroy();
  }
}
static void report(void) {
  int64_t now=now_ms(); if (now-last_report<1000) return; last_report=now;
  unsigned gpu=0,display=0;
  for (int i=0;i<pool_size;i++) {
    gpu+=pool[i].life.state==SLOT_GPU_WRITING || pool[i].life.state==SLOT_CANCELLED;
    display+=pool[i].life.state==SLOT_DISPLAY_OWNED || pool[i].life.state==SLOT_QUEUED;
  }
  FILE *f=fopen(STATE_FILE ".tmp","we");
  if (!f) return;
  fprintf(f,"{\"pid\":%ld,\"backend\":\"dmabuf-screencopy-decon\",\"monotonic_ms\":%"PRId64
    ",\"allocations\":%"PRIu64",\"imports\":%"PRIu64",\"reuse\":%"PRIu64
    ",\"buffer_generations\":%"PRIu64",\"completed\":%"PRIu64",\"captures\":%"PRIu64
    ",\"gpu_owned\":%u,\"display_owned\":%u,\"fence_timeouts\":%"PRIu64
    ",\"failed_imports\":%"PRIu64",\"failed_commits\":%"PRIu64",\"cancellations\":%"PRIu64
    ",\"damage_frames\":%"PRIu64",\"lock_generation\":%"PRIu64",\"wake_generation\":%"PRIu64
    ",\"display_on\":%s,\"secure_authorized\":%s,\"wake_pending\":%s,\"fatal\":%s}\n",
    (long)getpid(),now,allocations,imports,reuse,generation_changes,completed,captures,gpu,display,
    fence_timeouts,failed_imports,failed_commits,cancellations,damages,lock_generation,wake_generation,
    display_on?"true":"false",secure?"true":"false",wake_pending?"true":"false",fatal?"true":"false");
  fclose(f); rename(STATE_FILE ".tmp",STATE_FILE);
}
int main(void) {
  for (int i=0;i<MAX_POOL;i++) pool[i].fd=-1;
  const char *env=getenv("NUXEL_POOL_SIZE"); if (env && atoi(env)==2) pool_size=2;
  env=getenv("NUXEL_TARGET_FPS"); if (env && atoi(env)>=40 && atoi(env)<=60) fps=atoi(env);
  sigset_t mask; sigemptyset(&mask); sigaddset(&mask,SIGINT); sigaddset(&mask,SIGTERM);
  if (sigprocmask(SIG_BLOCK,&mask,NULL)<0) return 2;
  signals=signalfd(-1,&mask,SFD_CLOEXEC|SFD_NONBLOCK);
  owner=nuxel_display_acquire(OWNER_LOCK);
  if (owner<0) { log_message("DISPLAY_OWNER_BUSY errno=%d",errno); return 9; }
  int b=read_int(BACKLIGHT), m=read_int(BL_MAX);
  if (b>255) brightness=b; else if (m>1) brightness=m/2;
  darken();
  fb=open("/dev/fb0",O_RDWR|O_CLOEXEC);
  if (fb<0 || signals<0) { fail("open display/signals"); goto cleanup; }
  struct stat fs;
  if (lstat(CTRL_FIFO,&fs)==0 && !S_ISFIFO(fs.st_mode)) { fail("invalid control FIFO"); goto cleanup; }
  if (mkfifo(CTRL_FIFO,0600)<0 && errno!=EEXIST) { fail("create FIFO"); goto cleanup; }
  chmod(CTRL_FIFO,0600); control=open(CTRL_FIFO,O_RDWR|O_NONBLOCK|O_CLOEXEC|O_NOFOLLOW);
  dpy=wl_display_connect(NULL); if (!dpy || control<0) { fail("Wayland/FIFO connect"); goto cleanup; }
  struct wl_registry *registry=wl_display_get_registry(dpy);
  wl_registry_add_listener(registry,&registry_listener,NULL);
  struct wl_callback *sync=wl_display_sync(dpy); wl_callback_add_listener(sync,&sync_listener,NULL);
  /* phoc GLES2 exposes linux-dmabuf v3 + screencopy manager v3 only after its
   * renderer initializes, which can lag several seconds behind the Wayland
   * socket becoming ready during boot.  Re-issue round-trips and wait a
   * bounded 15 s so the presenter never races the compositor and gives up
   * with a false "no globals" that then leaves the display with no owner. */
  int64_t deadline=now_ms()+15000;
  while (running && !globals_done && now_ms()<deadline) pump(50);
  while (running && (!scm || !dmabuf || !output) && now_ms()<deadline) {
    /* globals_done came on an earlier round-trip; issue another to catch
     * globals that appeared after the first dispatch round. */
    struct wl_callback *resync=wl_display_sync(dpy);
    wl_callback_add_listener(resync,&sync_listener,NULL);
    globals_done=false;
    while (running && !globals_done && now_ms()<deadline) pump(50);
  }
  if (!scm || !dmabuf || !output) { fail("required Wayland v3 globals"); goto cleanup; }
  while (running) {
    security_read();
    if (black_needed && !commit.active) display_submit(NULL);
    if (replace_pool && !black_needed && !front && !cap.frame && !commit.active) {
      pool_destroy(); replace_pool=false;
    }
    capture_step(); report();
    int timeout=100;
    int64_t now=now_ms();
    if (display_on && secure && !cap.frame && !black_needed) {
      int64_t wait=next_capture-now; if (wait<1) wait=1; if (wait<timeout) timeout=wait;
    }
    if (commit.active && commit.deadline-now<timeout) timeout=commit.deadline>now?commit.deadline-now:0;
    pump(timeout);
  }
cleanup:
  darken();
  /* Closing our descriptors cannot free memory still held by DECON/GPU.
   * Never overwrite or recycle quarantined storage on an error path. */
  close_fd(&commit.retire); close_fd(&commit.release);
  if (dpy) {
    pool_destroy(); wl_display_disconnect(dpy);
  }
  close_fd(&fb); close_fd(&control); close_fd(&signals);
  nuxel_display_release(&owner); last_report=0; report();
  return fatal?5:0;
}
