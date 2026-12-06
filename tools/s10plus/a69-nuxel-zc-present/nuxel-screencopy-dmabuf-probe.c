/* PERF18B probe: does the live compositor emit zwlr_screencopy linux_dmabuf
 * (DMA-BUF) events, or only SHM buffer events? This decides the zero-copy
 * integration path. Connect, capture one frame, print the event types seen. */
#define _GNU_SOURCE
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <wayland-client.h>
#include "wlr-screencopy-unstable-v1-client-protocol.h"

static struct wl_shm *shm;
static struct zwlr_screencopy_manager_v1 *scm;

static int saw_buffer = 0, saw_dmabuf = 0, ready = 0, failed = 0;
static struct wl_output *output;
static const char *out_iface = "none";

static void handle_geometry(void *d, struct wl_output *o, int32_t x, int32_t y,
  int32_t pw, int32_t ph, int32_t sub, const char *m, const char *md, int32_t t) {}
static void handle_mode(void *d, struct wl_output *o, uint32_t f, int32_t w, int32_t h, int32_t r) {}
static void handle_done(void *d, struct wl_output *o) {}
static void handle_scale(void *d, struct wl_output *o, int32_t s) {}
static const struct wl_output_listener out_listener = { handle_geometry, handle_mode, handle_done, handle_scale };

static void reg_global(void *d, struct wl_registry *r, uint32_t name, const char *iface, uint32_t ver) {
  if (!strcmp(iface, wl_shm_interface.name))
    shm = wl_registry_bind(r, name, &wl_shm_interface, 1);
  else if (!strcmp(iface, wl_output_interface.name)) {
    output = wl_registry_bind(r, name, &wl_output_interface, 3);
    fprintf(stderr, "wl_output bound name=%u\n", name);
  } else if (!strcmp(iface, zwlr_screencopy_manager_v1_interface.name)) {
    scm = wl_registry_bind(r, name, &zwlr_screencopy_manager_v1_interface, ver < 3 ? ver : 3);
    fprintf(stderr, "screencopy_manager version=%u\n", ver);
  }
}
static void reg_remove(void *d, struct wl_registry *r, uint32_t n) {}
static const struct wl_registry_listener reg_listener = { reg_global, reg_remove };

static void fb_buffer(void *d, struct zwlr_screencopy_frame_v1 *f, uint32_t fmt, uint32_t w, uint32_t h, uint32_t stride) {
  (void)d; (void)f; (void)fmt; (void)w; (void)h; (void)stride;
  saw_buffer = 1; out_iface = "shm buffer";
}
static void fb_flags(void *d, struct zwlr_screencopy_frame_v1 *f, uint32_t fl) {}
static void fb_ready(void *d, struct zwlr_screencopy_frame_v1 *f, uint32_t hi, uint32_t lo, uint32_t ns) { ready = 1; }
static void fb_failed(void *d, struct zwlr_screencopy_frame_v1 *f) { failed = 1; }
static void fb_damage(void *d, struct zwlr_screencopy_frame_v1 *f, uint32_t x, uint32_t y, uint32_t w, uint32_t h) {}
static void fb_dmabuf(void *d, struct zwlr_screencopy_frame_v1 *f, uint32_t fmt, uint32_t w, uint32_t h) {
  (void)d; (void)f;
  saw_dmabuf = 1; out_iface = "linux_dmabuf";
  fprintf(stderr, "DMABUF event: format=0x%08x %ux%u\n", fmt, w, h);
}
static void fb_buffer_done(void *d, struct zwlr_screencopy_frame_v1 *f) {}
static const struct zwlr_screencopy_frame_v1_listener frame_listener = {
  fb_buffer, fb_flags, fb_ready, fb_failed, fb_damage, fb_dmabuf, fb_buffer_done,
};

int main(void) {
  struct wl_display *dpy = wl_display_connect(NULL);
  if (!dpy) { perror("wl_display_connect"); return 2; }
  struct wl_registry *reg = wl_display_get_registry(dpy);
  wl_registry_add_listener(reg, &reg_listener, NULL);
  wl_display_roundtrip(dpy);
  if (!scm) { fprintf(stderr, "no screencopy manager\n"); return 3; }
  struct wl_output *out = output;
  /* find an output via phoc-visible globals is optional; use first output */
  struct zwlr_screencopy_frame_v1 *frame = zwlr_screencopy_manager_v1_capture_output(scm, 0, out);
  if (!frame) { fprintf(stderr, "capture_output failed\n"); return 4; }
  zwlr_screencopy_frame_v1_add_listener(frame, &frame_listener, NULL);
  /* wait for buffer/buffer_done events */
  for (int i = 0; i < 20 && !saw_buffer && !saw_dmabuf && !failed; i++)
    wl_display_dispatch(dpy);
  printf("{\"saw_shm_buffer\":%d,\"saw_linux_dmabuf\":%d,\"ready\":%d,\"failed\":%d,\"event\":\"%s\"}\n",
         saw_buffer, saw_dmabuf, ready, failed, out_iface);
  zwlr_screencopy_frame_v1_destroy(frame);
  wl_display_disconnect(dpy);
  return 0;
}
