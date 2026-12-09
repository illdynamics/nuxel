/* Nuxel presentation-feedback probe (benchmark tooling, not production code).
 *
 * Creates a real toplevel through the running production compositor, attaches
 * every commit to a wp_presentation_feedback, and records the compositor's
 * actual presentation timestamp for each frame.  This is the only valid source
 * for p50/p95/p99 frame latency and 1%/0.1% low frame rates: it is per-frame
 * compositor output, not an aggregate counter sampled once per second.
 *
 * Usage: presentation-probe [--seconds N] [--size WxH] [--target-rate N]
 *                           [--load cpu|gpu|none] [--label TEXT] [--csv PATH]
 *
 * Exit: 0 = ok, 2 = setup failure, 3 = no presented frames.
 * Output: one JSON object on stdout (plus optional per-frame CSV).
 */
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <math.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <time.h>
#include <unistd.h>

#include <wayland-client.h>
#include "presentation-time-client-protocol.h"
#include "xdg-shell-client-protocol.h"

#define MAX_SAMPLES 4000000

static volatile sig_atomic_t g_stop;
static void on_signal(int sig) { (void)sig; g_stop = 1; }

struct frame {
  uint64_t t_msec;   /* compositor presentation wall time (wp_presentation) */
  uint32_t seq_hi, seq_lo;
  uint32_t refresh_ns;
  uint32_t flags;
};

struct state {
  struct wl_display *dpy;
  struct wl_registry *reg;
  struct wl_compositor *comp;
  struct wl_shm *shm;
  struct xdg_wm_base *wm;
  struct wl_output *output;
  struct wp_presentation *pres;
  struct wl_surface *surf;
  struct xdg_surface *xsurf;
  struct xdg_toplevel *top;
  uint32_t clock_id;
  int clock_seen;
  int configured;
  int width, height;
  struct frame *frames;
  size_t n, cap;
  size_t pending;          /* feedback callbacks outstanding */
  uint32_t target_rate;
  int load;                /* 0 none, 1 cpu, 2 gpu */
  int done;
};

static struct state S;

static void fb_done(void *data, struct wp_presentation_feedback *fb,
                    uint32_t tv_sec_hi, uint32_t tv_sec_lo, uint32_t tv_nsec,
                    uint32_t refresh_ns, uint32_t seq_hi, uint32_t seq_lo,
                    uint32_t flags);
static void fb_discarded(void *data, struct wp_presentation_feedback *fb) {
  (void)data; (void)fb;
  if (S.pending) S.pending--;
  wp_presentation_feedback_destroy(fb);
}

static void fb_sync_output(void *data, struct wp_presentation_feedback *fb,
                           struct wl_output *output) {
  (void)data; (void)fb; (void)output;
}
/* Event layout varies by wayland-scanner version: newer scanners emit the
 * version-gated sync_output event. Assign by member name so the tool builds
 * against either layout. */
#ifdef WP_PRESENTATION_FEEDBACK_SYNC_OUTPUT_SINCE_VERSION
static const struct wp_presentation_feedback_listener fb_listener = {
    .presented = fb_done, .discarded = fb_discarded, .sync_output = fb_sync_output };
#else
static const struct wp_presentation_feedback_listener fb_listener = {
    .presented = fb_done, .discarded = fb_discarded };
#endif

static void fb_done(void *data, struct wp_presentation_feedback *fb,
                    uint32_t tv_sec_hi, uint32_t tv_sec_lo, uint32_t tv_nsec,
                    uint32_t refresh_ns, uint32_t seq_hi, uint32_t seq_lo,
                    uint32_t flags) {
  (void)data;
  if (S.pending) S.pending--;
  uint64_t sec = ((uint64_t)tv_sec_hi << 32) | tv_sec_lo;
  uint64_t msec = sec * 1000ull + tv_nsec / 1000000ull;
  if (S.n < S.cap) {
    struct frame *f = &S.frames[S.n++];
    f->t_msec = msec; f->seq_hi = seq_hi; f->seq_lo = seq_lo;
    f->refresh_ns = refresh_ns; f->flags = flags;
  }
  wp_presentation_feedback_destroy(fb);
}

static void shm_format(void *d, struct wl_shm *shm, uint32_t fmt) {(void)d;(void)shm;(void)fmt;}
static const struct wl_shm_listener shm_listener = { shm_format };

static void wm_ping(void *d, struct xdg_wm_base *wm, uint32_t serial) {
  (void)d; xdg_wm_base_pong(wm, serial);
}
static const struct xdg_wm_base_listener wm_listener = { wm_ping };

static void xsurf_configure(void *d, struct xdg_surface *s, uint32_t serial) {
  (void)d; xdg_surface_ack_configure(s, serial); S.configured = 1;
}
static const struct xdg_surface_listener xsurf_listener = { xsurf_configure };

static void top_configure(void *d, struct xdg_toplevel *t, int32_t w, int32_t h,
                          struct wl_array *states) {
  (void)d; (void)t; (void)states;
  if (w > 0 && h > 0) { S.width = w; S.height = h; }
}
static void top_close(void *d, struct xdg_toplevel *t) {(void)d;(void)t;}
static void top_bounds(void *d, struct xdg_toplevel *t, int32_t w, int32_t h) {
  (void)d;(void)t;(void)w;(void)h;
}
static void top_caps(void *d, struct xdg_toplevel *t, struct wl_array *c) {
  (void)d;(void)t;(void)c;
}
static const struct xdg_toplevel_listener top_listener = {
  top_configure, top_close, top_bounds, top_caps
};

static void reg_global(void *d, struct wl_registry *r, uint32_t name,
                       const char *iface, uint32_t ver) {
  (void)d;
  if (!strcmp(iface, wl_compositor_interface.name))
    S.comp = wl_registry_bind(r, name, &wl_compositor_interface, ver < 4 ? ver : 4);
  else if (!strcmp(iface, wl_shm_interface.name))
    S.shm = wl_registry_bind(r, name, &wl_shm_interface, 1);
  else if (!strcmp(iface, xdg_wm_base_interface.name)) {
    S.wm = wl_registry_bind(r, name, &xdg_wm_base_interface, ver < 6 ? ver : 6);
    xdg_wm_base_add_listener(S.wm, &wm_listener, NULL);
  } else if (!strcmp(iface, wl_output_interface.name) && !S.output)
    S.output = wl_registry_bind(r, name, &wl_output_interface, ver < 3 ? ver : 3);
  else if (!strcmp(iface, wp_presentation_interface.name))
    S.pres = wl_registry_bind(r, name, &wp_presentation_interface, ver < 2 ? ver : 2);
}
static void reg_remove(void *d, struct wl_registry *r, uint32_t name) {
  (void)d; (void)r; (void)name;
}
static const struct wl_registry_listener reg_listener = { reg_global, reg_remove };

static void pres_clock(void *d, struct wp_presentation *p, uint32_t id) {
  (void)d; (void)p; S.clock_id = id; S.clock_seen = 1;
}
static const struct wp_presentation_listener pres_listener = { pres_clock };

static double now_ms(void) {
  struct timespec ts; clock_gettime(CLOCK_MONOTONIC, &ts);
  return ts.tv_sec * 1000.0 + ts.tv_nsec / 1e6;
}

/* Software load inside a page-ish buffer: never touches the GPU. */
static void cpu_burn(int ms) {
  double end = now_ms() + ms;
  volatile float x = 1.0f;
  while (now_ms() < end) for (int i = 0; i < 200000; i++) x = x * 1.000001f + 0.5f;
  (void)x;
}

static int cmp_double(const void *a, const void *b) {
  double x = *(const double *)a, y = *(const double *)b;
  return (x > y) - (x < y);
}

int main(int argc, char **argv) {
  int seconds = 10, w = 320, h = 320, rate = 60;
  const char *label = "unlabelled", *csv = NULL;
  for (int i = 1; i < argc; i++) {
    if (!strcmp(argv[i], "--seconds") && i + 1 < argc) seconds = atoi(argv[++i]);
    else if (!strcmp(argv[i], "--size") && i + 1 < argc) sscanf(argv[++i], "%dx%d", &w, &h);
    else if (!strcmp(argv[i], "--target-rate") && i + 1 < argc) rate = atoi(argv[++i]);
    else if (!strcmp(argv[i], "--label") && i + 1 < argc) label = argv[++i];
    else if (!strcmp(argv[i], "--csv") && i + 1 < argc) csv = argv[++i];
    else if (!strcmp(argv[i], "--load") && i + 1 < argc) {
      const char *l = argv[++i];
      S.load = !strcmp(l, "cpu") ? 1 : !strcmp(l, "gpu") ? 2 : 0;
    }
  }
  if (w < 16 || h < 16 || seconds < 1 || seconds > 86400) {
    fprintf(stderr, "bad arguments\n"); return 2;
  }
  signal(SIGINT, on_signal); signal(SIGTERM, on_signal);

  S.cap = MAX_SAMPLES;
  S.frames = calloc(S.cap, sizeof(struct frame));
  if (!S.frames) { fprintf(stderr, "oom\n"); return 2; }

  S.dpy = wl_display_connect(NULL);
  if (!S.dpy) { fprintf(stderr, "no wayland display\n"); return 2; }
  S.reg = wl_display_get_registry(S.dpy);
  wl_registry_add_listener(S.reg, &reg_listener, NULL);
  wl_display_roundtrip(S.dpy);
  wl_display_roundtrip(S.dpy);
  if (!S.comp || !S.shm || !S.wm || !S.pres) {
    fprintf(stderr, "missing globals comp=%p shm=%p wm=%p presentation=%p\n",
            (void *)S.comp, (void *)S.shm, (void *)S.wm, (void *)S.pres);
    return 2;
  }
  wp_presentation_add_listener(S.pres, &pres_listener, NULL);
  wl_shm_add_listener(S.shm, &shm_listener, NULL);

  int stride = w * 4, size = stride * h;
  int fd = memfd_create("pres-probe", MFD_CLOEXEC);
  if (fd < 0) { perror("memfd_create"); return 2; }
  if (ftruncate(fd, size) < 0) { perror("ftruncate"); return 2; }
  uint32_t *px = mmap(NULL, size, PROT_READ | PROT_WRITE, MAP_SHARED, fd, 0);
  if (px == MAP_FAILED) { perror("mmap"); return 2; }
  struct wl_shm_pool *pool = wl_shm_create_pool(S.shm, fd, size);
  struct wl_buffer *buf = wl_shm_pool_create_buffer(pool, 0, w, h, stride,
                                                    WL_SHM_FORMAT_XRGB8888);

  S.surf = wl_compositor_create_surface(S.comp);
  S.xsurf = xdg_wm_base_get_xdg_surface(S.wm, S.surf);
  xdg_surface_add_listener(S.xsurf, &xsurf_listener, NULL);
  S.top = xdg_surface_get_toplevel(S.xsurf);
  xdg_toplevel_add_listener(S.top, &top_listener, NULL);
  xdg_toplevel_set_title(S.top, label);
  xdg_toplevel_set_app_id(S.top, "org.nuxel.PresentationProbe");
  wl_surface_commit(S.surf);
  while (!S.configured) if (wl_display_dispatch(S.dpy) < 0) return 2;
  wl_display_dispatch_pending(S.dpy);
  if (wl_display_flush(S.dpy) < 0) return 2;
  if (!S.clock_seen) {
    fprintf(stderr, "warning: no wp_presentation.clock_id event; using timestamps as-is\n");
  }

  double target_ms = 1000.0 / (rate > 0 ? rate : 60);
  double start = now_ms(), end = start + seconds * 1000.0;
  uint64_t commits = 0, timeouts = 0;
  while (!g_stop && now_ms() < end) {
    double t = now_ms();
    /* Give the compositor a visibly changing frame every commit. */
    uint32_t shade = (uint32_t)((commits * 7) % 255);
    uint32_t color = 0xff000000u | (shade << 16) | ((commits * 3) & 0xff);
    for (int y = 0; y < h; y++)
      for (int x = 0; x < w; x++)
        px[y * w + x] = ((x * 255 / w) < (int)(commits % w)) ? color : 0xff101820u;
    struct wp_presentation_feedback *fb = wp_presentation_feedback(S.pres, S.surf);
    wp_presentation_feedback_add_listener(fb, &fb_listener, NULL);
    S.pending++;
    wl_surface_attach(S.surf, buf, 0, 0);
    wl_surface_damage_buffer(S.surf, 0, 0, w, h);
    wl_surface_commit(S.surf);
    commits++;
    if (S.load == 1) cpu_burn(2);
    /* Pace commits to the requested rate; presentation timing is measured by
     * the compositor feedback, not by this sleep. */
    double next = t + target_ms;
    while (now_ms() < next) {
      struct timespec ts = {0, 1000000};
      nanosleep(&ts, NULL);
      if (wl_display_dispatch_pending(S.dpy) < 0) break;
      wl_display_flush(S.dpy);
      if (S.pending > 8) break;
    }
    if (wl_display_dispatch_pending(S.dpy) < 0) break;
    if (wl_display_flush(S.dpy) < 0) break;
  }
  /* Drain in-flight feedback for up to 2 s. */
  double drain_end = now_ms() + 2000;
  while (S.pending && now_ms() < drain_end) {
    if (wl_display_dispatch(S.dpy) < 0) break;
  }
  timeouts = S.pending;
  double elapsed = (now_ms() - start) / 1000.0;

  /* Sort presentation timestamps and derive per-frame intervals. */
  size_t n = S.n;
  double *iv = calloc(n, sizeof(double));
  size_t nv = 0;
  uint64_t dropped_flags = 0;
  for (size_t i = 1; i < n; i++) {
    double d = (double)S.frames[i].t_msec - (double)S.frames[i - 1].t_msec;
    if (d <= 0) continue;
    iv[nv++] = d;
  }
  for (size_t i = 0; i < n; i++) if (S.frames[i].flags) dropped_flags++;
  double *sorted = calloc(nv ? nv : 1, sizeof(double));
  memcpy(sorted, iv, nv * sizeof(double));
  qsort(sorted, nv, sizeof(double), cmp_double);
  double p50 = nv ? sorted[nv / 2] : NAN;
  double p90 = nv ? sorted[(size_t)(nv * 0.90)] : NAN;
  double p95 = nv ? sorted[(size_t)(nv * 0.95)] : NAN;
  double p99 = nv ? sorted[(size_t)(nv * 0.99)] : NAN;
  double pmax = nv ? sorted[nv - 1] : NAN;
  /* 1% / 0.1% low: harmonic-mean-style mean of the slowest N intervals. */
  double low1 = NAN, low01 = NAN;
  if (nv) {
    size_t k1 = nv / 100 ? nv / 100 : 1, k01 = nv / 1000 ? nv / 1000 : 1;
    double s1 = 0, s01 = 0;
    for (size_t i = 0; i < k1; i++) s1 += sorted[nv - 1 - i];
    for (size_t i = 0; i < k01; i++) s01 += sorted[nv - 1 - i];
    low1 = 1000.0 / (s1 / k1);
    low01 = 1000.0 / (s01 / k01);
  }
  double budget = target_ms;
  uint64_t late33 = 0, late50 = 0, late100 = 0, missed_budget = 0;
  for (size_t i = 0; i < nv; i++) {
    if (iv[i] > budget * 1.10) missed_budget++;
    if (iv[i] > 33.334) late33++;
    if (iv[i] > 50.0) late50++;
    if (iv[i] > 100.0) late100++;
  }
  /* True presented FPS = number of distinct presentation intervals / span. */
  double span = n >= 2 ? (double)(S.frames[n - 1].t_msec - S.frames[0].t_msec) / 1000.0 : 0;
  double fps = span > 0 ? (n - 1) / span : 0;

  if (csv) {
    FILE *f = fopen(csv, "w");
    if (f) {
      fprintf(f, "idx,t_msec,width,height,refresh_ns,flags\n");
      for (size_t i = 0; i < n; i++)
        fprintf(f, "%zu,%llu,%d,%d,%u,%u\n", i,
                (unsigned long long)S.frames[i].t_msec, S.width, S.height,
                S.frames[i].refresh_ns, S.frames[i].flags);
      fclose(f);
    }
  }
  printf("{\"schema\":\"nuxel.presentation-probe/1\",\"label\":\"%s\","
         "\"requested\":\"%dx%d\",\"configured\":\"%dx%d\",\"target_rate\":%d,"
         "\"duration_s\":%.3f,\"commits\":%llu,\"presented\":%zu,"
         "\"presented_fps\":%.2f,\"p50_ms\":%.3f,\"p90_ms\":%.3f,"
         "\"p95_ms\":%.3f,\"p99_ms\":%.3f,\"max_ms\":%.3f,"
         "\"low1_fps\":%.2f,\"low01_fps\":%.2f,"
         "\"missed_budget\":%llu,\"over_33ms\":%llu,\"over_50ms\":%llu,"
         "\"over_100ms\":%llu,\"dropped_flag_frames\":%llu,"
         "\"undelivered_feedback\":%llu,\"load\":%d,"
         "\"clock_id\":%u,\"refresh_ns\":%u}\n",
         label, w, h, S.width, S.height, rate, elapsed,
         (unsigned long long)commits, n, fps, p50, p90, p95, p99, pmax,
         low1, low01, (unsigned long long)missed_budget,
         (unsigned long long)late33, (unsigned long long)late50,
         (unsigned long long)late100, (unsigned long long)dropped_flags,
         (unsigned long long)timeouts, S.load, S.clock_id,
         n ? S.frames[n - 1].refresh_ns : 0);
  return n ? 0 : 3;
}
