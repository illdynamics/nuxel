/* nuxel-osd — native overlay for volume and the power menu.
 *
 * The Home PWA's OSD is a DOM element inside nuxel-pwa-host.  A native
 * fullscreen client (Firefox/VLC/...) covers that WebView, so the DOM OSD can
 * be alive and audible yet invisible.  This tiny layer-shell client reads the
 * SAME publisher file (/usr/share/nuxel/runtime/osd.json) and draws above any
 * client.  It owns no state and never invents an action: hardware keys still
 * drive nuxel-button-manager, which writes the file.
 *
 * Toasts pass input through. The power menu owns input until dismissed.
 */
#define _GNU_SOURCE
#include <cairo/cairo.h>
#include <pango/pangocairo.h>
#include <errno.h>
#include <fcntl.h>
#include <math.h>
#include <poll.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <time.h>
#include <unistd.h>
#include <wayland-client.h>
#include "wlr-layer-shell-unstable-v1-client-protocol.h"

/* The OSD never creates an xdg popup; the generated layer-shell table only
 * references this symbol for its unused `set_popup` request.  A weak, inert
 * definition keeps the link self-contained on images with no xdg-shell library
 * (the live handset), and a real one still wins if the image provides it. */
#ifdef NUXEL_OSD_XDG_POPUP_STUB
__attribute__((weak))
const struct wl_interface xdg_popup_interface = {
  "xdg_popup", 0, 0, NULL, 0, NULL
};
#endif

#define OSD_FILE "/usr/share/nuxel/runtime/osd.json"
#define MAX_ENTRIES 24

static struct wl_display *display;
static struct wl_registry *registry;
static struct wl_compositor *compositor;
static struct wl_shm *shm;
static struct zwlr_layer_shell_v1 *layer_shell;
static struct wl_output *output;
static struct wl_surface *surface;
static struct zwlr_layer_surface_v1 *layer_surface;
static int32_t width = 360, height = 760, scale = 2;
static int configured = 0;
static char last_draw[32768];

/* PWNAGE-80000: the native OSD used to be pass-through-only, so the power menu
 * it painted above every app could not be tapped.  These fields describe the
 * exact card geometry from the last frame; the input region and the touch
 * mapping use the same numbers, so a visible row and a tappable row cannot
 * disagree. */
static int prompt_present = 0;     /* the two-row volume-boost confirmation  */
static int prompt_index = 0;      /* 0 = Cancel, 1 = Enable                  */
static double prompt_x = 0, prompt_y = 0, prompt_w = 0, prompt_h = 0;
static double prompt_row_h = 52.0;
static int menu_present = 0;
static int menu_rows = 0;
static int menu_index = 0;
static int menu_cols = 1;
static int menu_rows_per_col = 0;
static double menu_x = 0, menu_y = 0, menu_cw = 0, menu_ch = 0;
static double menu_row_h = 46.0, menu_col_w = 0;
static struct wl_seat *seat = NULL;
static struct wl_touch *touch = NULL;
static struct wl_pointer *pointer = NULL;
static int touch_active = 0, touch_id, touch_row;
static double touch_x = 0, touch_y = 0;
#define BUTTON_FIFO "/run/nuxel-buttons.cmd"
#define HAPTIC_FIFO "/run/nuxel-haptics/haptics.cmd"

static void button_line(const char *line) {
  int fd = open(BUTTON_FIFO, O_WRONLY | O_NONBLOCK);
  if (fd < 0) return;
  dprintf(fd, "%s\n", line);
  close(fd);
}
static void haptic_line(const char *line) {
  int fd = open(HAPTIC_FIFO, O_WRONLY | O_NONBLOCK);
  if (fd < 0) return;
  dprintf(fd, "%s\n", line);
  close(fd);
}
static void osd_input_region(int interactive) {
  if (!surface || !compositor) return;
  struct wl_region *r = wl_compositor_create_region(compositor);
  if (!r) return;
  if (interactive) {
    /* Full-screen modal: a tap outside the card closes the menu, while every
     * app touch underneath is blocked until the menu is dismissed. */
    wl_region_add(r, 0, 0, width, height);
  }
  wl_surface_set_input_region(surface, r);
  wl_region_destroy(r);
  wl_surface_commit(surface);
}

static int read_file(const char *path, char *out, size_t n) {
  FILE *f = fopen(path, "r");
  if (!f) { if (n) out[0] = 0; return 0; }
  size_t got = fread(out, 1, n - 1, f);
  fclose(f);
  out[got] = 0;
  return (int)got;
}

static int jstr(const char *b, const char *key, char *out, size_t n) {
  char pat[80]; snprintf(pat, sizeof pat, "\"%s\"", key);
  const char *p = strstr(b, pat);
  if (!p) return 0;
  p = strchr(p + strlen(pat), ':');
  if (!p) return 0;
  p++;
  while (*p == ' ' || *p == '\t' || *p == '\n' || *p == '\r') p++;
  if (*p != '"') return 0;
  p++;
  size_t i = 0;
  while (*p && *p != '"' && i + 1 < n) {
    if (*p == '\\' && p[1]) p++;
    out[i++] = *p++;
  }
  out[i] = 0;
  return 1;
}

static int jnum(const char *b, const char *key, double *out) {
  char pat[80]; snprintf(pat, sizeof pat, "\"%s\"", key);
  const char *p = strstr(b, pat);
  if (!p) return 0;
  p = strchr(p + strlen(pat), ':');
  if (!p) return 0;
  char *end = NULL;
  double v = strtod(p + 1, &end);
  if (end == p + 1) return 0;
  *out = v;
  return 1;
}

static int labels(const char *b, char out[MAX_ENTRIES][96]) {
  const char *p = strstr(b, "\"entries\"");
  int n = 0;
  if (!p) return 0;
  p = strchr(p, '[');
  if (!p) return 0;
  while ((p = strstr(p, "\"label\"")) && n < MAX_ENTRIES) {
    const char *q = strchr(p, ':');
    if (!q) break;
    q++;
    while (*q == ' ' || *q == '\t' || *q == '\n' || *q == '\r') q++;
    if (*q != '"') { p = q; continue; }
    q++;
    int i = 0;
    while (*q && *q != '"' && i < 95) {
      if (*q == '\\' && q[1]) q++;
      out[n][i++] = *q++;
    }
    out[n][i] = 0;
    n++;
    p = q;
  }
  return n;
}

static void draw_text(cairo_t *cr, const char *text, double x, double y,
                      double w, const char *font, double r, double g, double b,
                      int align) {
  PangoLayout *l = pango_cairo_create_layout(cr);
  PangoFontDescription *d = pango_font_description_from_string(font);
  pango_layout_set_font_description(l, d);
  pango_layout_set_width(l, (int)(w * PANGO_SCALE));
  pango_layout_set_wrap(l, PANGO_WRAP_WORD_CHAR);
  if (align == 1) pango_layout_set_alignment(l, PANGO_ALIGN_CENTER);
  pango_layout_set_text(l, text ? text : "", -1);
  int tw = 0, th = 0; pango_layout_get_pixel_size(l, &tw, &th);
  cairo_set_source_rgba(cr, r, g, b, 1.0);
  cairo_move_to(cr, x, y);
  pango_cairo_show_layout(cr, l);
  pango_font_description_free(d);
  g_object_unref(l);
}

static void rounded(cairo_t *cr, double x, double y, double w, double h, double r) {
  cairo_new_sub_path(cr);
  cairo_arc(cr, x+w-r, y+r, r, -M_PI_2, 0);
  cairo_arc(cr, x+w-r, y+h-r, r, 0, M_PI_2);
  cairo_arc(cr, x+r, y+h-r, r, M_PI_2, M_PI);
  cairo_arc(cr, x+r, y+r, r, M_PI, 3*M_PI_2);
  cairo_close_path(cr);
}

static void menu_icon(cairo_t *cr, const char *label, double x, double y) {
  cairo_save(cr);
  cairo_translate(cr, x, y);
  cairo_set_line_width(cr, 2);
  cairo_set_line_cap(cr, CAIRO_LINE_CAP_ROUND);
  cairo_set_line_join(cr, CAIRO_LINE_JOIN_ROUND);
  if (!strcmp(label, "Cancel")) {
    cairo_move_to(cr,-6,-6); cairo_line_to(cr,6,6);
    cairo_move_to(cr,-6,6); cairo_line_to(cr,6,-6);
  } else if (!strcmp(label, "Lock Screen")) {
    cairo_arc(cr,0,-3,5,M_PI,2*M_PI);
    rounded(cr,-7,-2,14,11,3);
  } else if (!strcmp(label, "Power Off")) {
    cairo_arc(cr,0,1,8,-.95,M_PI+.95);
    cairo_move_to(cr,0,-9); cairo_line_to(cr,0,0);
  } else if (!strcmp(label, "Advanced")) {
    for (int i = -6; i <= 6; i += 6) {
      cairo_arc(cr,i,0,1.7,0,2*M_PI);
      cairo_fill(cr);
    }
  } else if (!strcmp(label, "Reload Launcher")) {
    for (int i = 0; i < 4; i++) rounded(cr,(i%2)*10-8,(i/2)*10-8,6,6,1.5);
  } else if (!strcmp(label, "Reboot")) {
    cairo_arc(cr,0,0,8,.2,5.5);
    cairo_line_to(cr,6,-10); cairo_move_to(cr,6,-5); cairo_line_to(cr,1,-5);
  }
  cairo_stroke(cr);
  cairo_restore(cr);
}

static void draw_osd(const char *json) {
  if (!configured || !surface || !shm) return;
  /* Fresh frame: a card is present only if THIS frame draws it. */
  touch_active = 0;
  prompt_present = 0;
  menu_present = 0;
  int bw = width * scale, bh = height * scale;
  size_t stride = (size_t)bw * 4, size = stride * (size_t)bh;
  int fd = memfd_create("nuxel-osd", MFD_CLOEXEC);
  if (fd < 0) return;
  if (ftruncate(fd, (off_t)size) < 0) { close(fd); return; }
  unsigned char *px = mmap(NULL, size, PROT_READ | PROT_WRITE, MAP_SHARED, fd, 0);
  if (px == MAP_FAILED) { close(fd); return; }
  cairo_surface_t *cs = cairo_image_surface_create_for_data(px, CAIRO_FORMAT_ARGB32, bw, bh, (int)stride);
  cairo_t *cr = cairo_create(cs);
  cairo_scale(cr, scale, scale);
  cairo_set_operator(cr, CAIRO_OPERATOR_SOURCE);
  cairo_set_source_rgba(cr, 0, 0, 0, 0);
  cairo_paint(cr);
  cairo_set_operator(cr, CAIRO_OPERATOR_OVER);

  char kind[64] = "", text[512] = "";
  double ts = 0, value = 0, maxv = 0, idx = 0;
  jstr(json, "kind", kind, sizeof kind);
  jstr(json, "text", text, sizeof text);
  jnum(json, "ts", &ts); jnum(json, "value", &value);
  jnum(json, "max", &maxv); jnum(json, "index", &idx);

  int power = !strcmp(kind, "power-menu");
  int boost_prompt = !strcmp(kind, "boost-prompt");
  char labs[MAX_ENTRIES][96];
  int n = power ? labels(json, labs) : 0;
  double age = time(NULL) - ts;

  if (boost_prompt) {
    /* APP-AMP-MULTIMEDIA-07: one-time confirmation to allow >100% volume.
     * Two rows, no scrolling, geometry shared with the tap hit-test below. */
    cairo_set_source_rgba(cr, 0.008, 0.024, 0.055, 0.62);
    cairo_paint(cr);
    double cardw = fmin(width - 36.0, 360.0);
    double cardh = fmin(height - 40.0, 236.0);
    double x = (width - cardw) / 2.0, y = (height - cardh) / 2.0;
    prompt_present = 1;
    prompt_x = x; prompt_y = y; prompt_w = cardw; prompt_h = cardh;
    prompt_index = idx > 0 ? 1 : 0;
    prompt_row_h = 52.0;
    cairo_set_source_rgba(cr, 0.047, 0.086, 0.149, 0.98);
    cairo_rectangle(cr, x, y, cardw, cardh);
    cairo_fill(cr);
    cairo_set_source_rgba(cr, 0.98, 0.75, 0.25, 0.75);
    cairo_set_line_width(cr, 1.0);
    cairo_rectangle(cr, x + .5, y + .5, cardw - 1, cardh - 1);
    cairo_stroke(cr);
    draw_text(cr, "EXTENDED VOLUME", x + 16, y + 14, cardw - 32, "Nuxel Sans Bold 11",
              1.0, 0.82, 0.36, 0);
    draw_text(cr, text, x + 16, y + 38, cardw - 32, "Nuxel Sans 13", .92, .96, 1.0, 1);
    double ry = y + cardh - 30.0 - 2 * prompt_row_h;
    static const char *rows[2] = { "Cancel  (Volume Down)",
                                   "Enable boost  (Volume Up)" };
    for (int i = 0; i < 2; i++) {
      double yy = ry + i * prompt_row_h;
      if (i == prompt_index) {
        cairo_set_source_rgba(cr, 0.114, 0.306, 0.847, 1.0);
        cairo_rectangle(cr, x + 10, yy, cardw - 20, prompt_row_h - 6);
        cairo_fill(cr);
      }
      draw_text(cr, rows[i], x + 22, yy + (prompt_row_h - 18) / 2, cardw - 44,
                "Nuxel Sans 14", .92, .96, 1.0, 0);
    }
    draw_text(cr, "Power to confirm  ·  tap a row", x + 16, y + cardh - 24,
              cardw - 32, "Nuxel Sans 10", .58, .66, .78, 1);
  } else if (power && n > 0) {
    cairo_set_source_rgba(cr, 0.008, 0.024, 0.055, 0.68);
    cairo_paint(cr);
    double advanced = 0;
    jnum(json, "advanced", &advanced);
    int cols = height < 90 + n * 48 && width >= 440 ? 2 : 1;
    int rows_per_col = (n + cols - 1) / cols;
    double cardw = fmin(width - 28, cols == 2 ? 600 : 354);
    double cardh = fmin(height - 24, 84 + rows_per_col * (advanced ? 52 : 60));
    menu_row_h = (cardh - 84) / rows_per_col;
    menu_cols = cols;
    menu_rows_per_col = rows_per_col;
    menu_col_w = cardw / cols;
    double x = (width - cardw) / 2.0, y = (height - cardh) / 2.0;
    menu_present = 1; menu_rows = n; menu_index = (int)idx;
    menu_x = x; menu_y = y; menu_cw = cardw; menu_ch = cardh;
    rounded(cr, x, y, cardw, cardh, 26);
    cairo_set_source_rgb(cr, .055, .085, .14);
    cairo_fill_preserve(cr);
    cairo_set_source_rgba(cr, .52, .76, 1, .32);
    cairo_set_line_width(cr, 1);
    cairo_stroke(cr);
    draw_text(cr, advanced ? "Advanced" : "Power", x + 24, y + 11, cardw - 48,
              "Nuxel Sans Bold 16", .83, .91, 1, 0);
    for (int i = 0; i < n; i++) {
      double cx = x + (i / rows_per_col) * menu_col_w;
      double ry = y + 46 + (i % rows_per_col) * menu_row_h;
      int selected = i == menu_index;
      int danger = !strcmp(labs[i], "Power Off");
      rounded(cr, cx + 12, ry, menu_col_w - 24, menu_row_h - 5, 14);
      if (selected) cairo_set_source_rgb(cr, .25, .88, .97);
      else cairo_set_source_rgb(cr, .10, .145, .22);
      cairo_fill(cr);
      double ty = ry + (menu_row_h - 26) / 2;
      double inset = advanced ? 26 : 58;
      if (!advanced) {
        if (selected) cairo_set_source_rgb(cr, .03, .10, .16);
        else if (danger) cairo_set_source_rgb(cr, 1, .56, .59);
        else cairo_set_source_rgb(cr, .25, .88, .97);
        menu_icon(cr, labs[i], cx + 35, ry + (menu_row_h - 5) / 2);
      }
      draw_text(cr, labs[i], cx + inset, ty, menu_col_w - inset - 22,
                menu_col_w < 254 ? "Nuxel Sans Medium 10" : "Nuxel Sans Medium 13",
                selected ? .03 : danger ? 1 : .91, selected ? .10 : danger ? .56 : .95,
                selected ? .16 : danger ? .59 : 1, 0);
      if (!strcmp(labs[i], "Advanced"))
        draw_text(cr, "›", cx + menu_col_w - 40, ty - 3, 20, "Sans Bold 15",
                  .18, .51, .79, 0);
    }
    draw_text(cr, "Volume to move  ·  Power to select", x + 8,
              y + cardh - 28, cardw - 16, "Nuxel Sans 10", .64, .75, .87, 1);
  } else if (!strcmp(kind, "power-menu") && age < 7.0) {
    /* Refusal / informational line from the power-menu publisher. */
    double cardw = fmin(width - 36.0, 320.0), cardh = 64;
    double x = (width - cardw) / 2.0, y = 58;
    cairo_set_source_rgba(cr, 0.047, 0.086, 0.149, 0.96);
    cairo_rectangle(cr, x, y, cardw, cardh);
    cairo_fill(cr);
    draw_text(cr, text, x + 14, y + 12, cardw - 28, "Nuxel Sans 13", .92, .96, 1.0, 1);
  } else if ((!strcmp(kind, "volume") || !strcmp(kind, "sound") || !strcmp(kind, "flashlight") ||
              !strcmp(kind, "power") || !strcmp(kind, "toast") || !strcmp(kind, "brightness")) &&
             age < 3.2 && *text) {
    double cardw = fmin(width - 40.0, 240.0), cardh = maxv > 0 ? 92 : 70;
    double x = (width - cardw) / 2.0, y = 54;
    cairo_set_source_rgba(cr, 0.039, 0.086, 0.157, 0.96);
    cairo_rectangle(cr, x, y, cardw, cardh);
    cairo_fill(cr);
    draw_text(cr, kind, x + 14, y + 10, cardw - 28, "Nuxel Sans Bold 10", .62, .82, 1.0, 1);
    draw_text(cr, text, x + 14, y + 28, cardw - 28, "Nuxel Sans Bold 20", .92, .96, 1.0, 1);
    if (maxv > 0) {
      double pct = value / maxv; if (pct < 0) pct = 0; if (pct > 1) pct = 1;
      cairo_set_source_rgba(cr, 1, 1, 1, .16);
      cairo_rectangle(cr, x + 16, y + cardh - 22, cardw - 32, 5);
      cairo_fill(cr);
      cairo_set_source_rgba(cr, 0.23, 0.51, 0.96, 1);
      cairo_rectangle(cr, x + 16, y + cardh - 22, (cardw - 32) * pct, 5);
      cairo_fill(cr);
    }
  }

  if (!(power && n > 0)) { menu_present = 0; menu_rows = 0; }
  if (!boost_prompt) prompt_present = 0;
  cairo_destroy(cr);
  cairo_surface_flush(cs);
  struct wl_shm_pool *pool = wl_shm_create_pool(shm, fd, size);
  struct wl_buffer *buf = wl_shm_pool_create_buffer(pool, 0, bw, bh, (int)stride, WL_SHM_FORMAT_ARGB8888);
  wl_shm_pool_destroy(pool);
  wl_surface_set_buffer_scale(surface, scale);
  wl_surface_attach(surface, buf, 0, 0);
  wl_surface_damage(surface, 0, 0, bw, bh);
  wl_surface_commit(surface);
  cairo_surface_destroy(cs);
  munmap(px, size);
  wl_buffer_destroy(buf);
  close(fd);
}

static const struct zwlr_layer_surface_v1_listener layer_listener;
static void layer_configure(void *d, struct zwlr_layer_surface_v1 *ls,
                            uint32_t serial, uint32_t w, uint32_t h) {
  (void)d;
  if ((int32_t)w > 0) width = (int32_t)w;
  if ((int32_t)h > 0) height = (int32_t)h;
  zwlr_layer_surface_v1_ack_configure(ls, serial);
  configured = 1;
  last_draw[0] = 0;
}
static void layer_closed(void *d, struct zwlr_layer_surface_v1 *ls) {
  (void)d; (void)ls; layer_surface = NULL; configured = 0;
}
static const struct zwlr_layer_surface_v1_listener layer_listener = {
  .configure = layer_configure, .closed = layer_closed,
};


/* ---- touch (PWNAGE-80000) ------------------------------------------------ */
static int menu_row_at(double x, double y) {
  if (!menu_present) return -1;
  if (x < menu_x || x > menu_x + menu_cw || y < menu_y || y > menu_y + menu_ch)
    return -2;                       /* outside the card: dismiss */
  int c = menu_cols == 2 ? (int)((x - menu_x) / menu_col_w) : 0;
  if (c < 0) c = 0;
  if (c >= menu_cols) c = menu_cols - 1;
  double top = menu_y + 46.0;
  if (y < top) return -1;            /* title area: no action */
  int r = (int)((y - top) / menu_row_h);
  if (r < 0 || r >= menu_rows_per_col) return -1;
  double dx = x - menu_x - c * menu_col_w;
  if (dx < 12 || dx > menu_col_w - 12 || y - top - r * menu_row_h > menu_row_h - 5)
    return -1;
  int i = c * menu_rows_per_col + r;
  return i < menu_rows ? i : -1;
}
static void prompt_activate(double x, double y) {
  if (!prompt_present) return;
  int outside = (x < prompt_x || x > prompt_x + prompt_w ||
                 y < prompt_y || y > prompt_y + prompt_h);
  if (outside) { button_line("boost-cancel"); prompt_present = 0; osd_input_region(0);
                 fprintf(stderr, "OSD_BOOST_DISMISS outside\n"); return; }
  double top = prompt_y + prompt_h - 30.0 - 2 * prompt_row_h;
  int row = (int)((y - top) / prompt_row_h);
  if (y < top || row < 0 || row > 1) return;
  haptic_line("navigation");
  /* One tap = one decision: the manager asks nuxel-media-volume directly
   * (boost-approve / boost-cancel).  A menu-select line would re-use the power
   * menu index space, which this two-row card does not belong to. */
  button_line(row == 1 ? "boost-approve" : "boost-cancel");
  prompt_present = 0;
  osd_input_region(0);
  fprintf(stderr, "OSD_BOOST_TAP row=%d x=%.1f y=%.1f\n", row, x, y);
}

static void menu_activate(double x, double y) {
  if (prompt_present) { prompt_activate(x, y); return; }
  int row = menu_row_at(x, y);
  if (row >= 0) {
    char line[64];
    snprintf(line, sizeof line, "menu-select %d", row);
    button_line(line);
    haptic_line("navigation");
    menu_present = 0; /* Keep modal input until the manager publishes the next frame. */
    fprintf(stderr, "OSD_MENU_TAP row=%d x=%.1f y=%.1f\n", row, x, y);
  } else if (row == -2) {
    button_line("menu-close");
    haptic_line("navigation");
    menu_present = 0; /* Keep modal input until the manager publishes the next frame. */
    fprintf(stderr, "OSD_MENU_DISMISS outside x=%.1f y=%.1f\n", x, y);
  }
}

/* Pointer input is deliberately supported as well as touch: the layer-shell
 * menu must be usable by a mouse/trackpad on the desktop and by the test
 * harness.  The visible row and the hit-tested row are the same rectangle. */
static void pointer_enter_cb(void *d, struct wl_pointer *p, uint32_t serial,
                             struct wl_surface *surf, wl_fixed_t x, wl_fixed_t y) {
  (void)d; (void)p; (void)serial; (void)surf;
  touch_x = wl_fixed_to_double(x); touch_y = wl_fixed_to_double(y);
}
static void pointer_leave_cb(void *d, struct wl_pointer *p, uint32_t serial,
                             struct wl_surface *surf) {
  (void)d; (void)p; (void)serial; (void)surf;
}
static void pointer_motion_cb(void *d, struct wl_pointer *p, uint32_t time,
                              wl_fixed_t x, wl_fixed_t y) {
  (void)d; (void)p; (void)time;
  touch_x = wl_fixed_to_double(x); touch_y = wl_fixed_to_double(y);
}
static void pointer_button_cb(void *d, struct wl_pointer *p, uint32_t serial,
                              uint32_t time, uint32_t button, uint32_t state) {
  (void)d; (void)p; (void)serial; (void)time;
  if (button != 0x110 || state != WL_POINTER_BUTTON_STATE_RELEASED || !menu_present) return;
  menu_activate(touch_x, touch_y);
}
static void pointer_axis_cb(void *d, struct wl_pointer *p, uint32_t time,
                            uint32_t axis, wl_fixed_t value) {
  (void)d; (void)p; (void)time; (void)axis; (void)value;
}
static void pointer_frame_cb(void *d, struct wl_pointer *p) { (void)d; (void)p; }
static void pointer_axis_source_cb(void *d, struct wl_pointer *p, uint32_t source) {
  (void)d; (void)p; (void)source;
}
static void pointer_axis_stop_cb(void *d, struct wl_pointer *p, uint32_t time, uint32_t axis) {
  (void)d; (void)p; (void)time; (void)axis;
}
static void pointer_axis_discrete_cb(void *d, struct wl_pointer *p, uint32_t axis, int32_t discrete) {
  (void)d; (void)p; (void)axis; (void)discrete;
}
static const struct wl_pointer_listener pointer_listener = {
  .enter = pointer_enter_cb, .leave = pointer_leave_cb, .motion = pointer_motion_cb,
  .button = pointer_button_cb, .axis = pointer_axis_cb, .frame = pointer_frame_cb,
  .axis_source = pointer_axis_source_cb, .axis_stop = pointer_axis_stop_cb,
  .axis_discrete = pointer_axis_discrete_cb,
};

static void touch_down_cb(void *d, struct wl_touch *t, uint32_t serial,
                          uint32_t time, struct wl_surface *surf, int32_t id,
                          wl_fixed_t x, wl_fixed_t y) {
  (void)d; (void)t; (void)serial; (void)time; (void)surf; (void)id;
  if (!menu_present || touch_active) return;
  touch_id = id;
  touch_row = menu_row_at(wl_fixed_to_double(x), wl_fixed_to_double(y));
  touch_active = 1;
  touch_x = wl_fixed_to_double(x);
  touch_y = wl_fixed_to_double(y);
}
static void touch_up_cb(void *d, struct wl_touch *t, uint32_t serial,
                        uint32_t time, int32_t id) {
  (void)d; (void)t; (void)serial; (void)time; (void)id;
  if (!touch_active || id != touch_id) return;
  touch_active = 0;
  if (touch_row != menu_row_at(touch_x, touch_y)) return;
  menu_activate(touch_x, touch_y);
}
static void touch_motion_cb(void *d, struct wl_touch *t, uint32_t time, int32_t id,
                            wl_fixed_t x, wl_fixed_t y) {
  (void)d; (void)t; (void)time;
  if (!touch_active || id != touch_id) return;
  touch_x = wl_fixed_to_double(x); touch_y = wl_fixed_to_double(y);
}
static void touch_frame_cb(void *d, struct wl_touch *t) { (void)d; (void)t; }
static void touch_cancel_cb(void *d, struct wl_touch *t) { (void)d; (void)t; touch_active = 0; }
static const struct wl_touch_listener touch_listener = {
  .down = touch_down_cb, .up = touch_up_cb, .motion = touch_motion_cb,
  .frame = touch_frame_cb, .cancel = touch_cancel_cb,
};
static void seat_caps_cb(void *d, struct wl_seat *s, uint32_t caps) {
  (void)d; (void)s;
  if ((caps & WL_SEAT_CAPABILITY_TOUCH) && !touch) {
    touch = wl_seat_get_touch(seat);
    wl_touch_add_listener(touch, &touch_listener, NULL);
  } else if (!(caps & WL_SEAT_CAPABILITY_TOUCH) && touch) {
    wl_touch_destroy(touch); touch = NULL;
  }
  if ((caps & WL_SEAT_CAPABILITY_POINTER) && !pointer) {
    pointer = wl_seat_get_pointer(seat);
    wl_pointer_add_listener(pointer, &pointer_listener, NULL);
  } else if (!(caps & WL_SEAT_CAPABILITY_POINTER) && pointer) {
    wl_pointer_destroy(pointer); pointer = NULL;
  }
}
static void seat_name_cb(void *d, struct wl_seat *s, const char *name) {
  (void)d; (void)s; (void)name;
}
static const struct wl_seat_listener seat_listener = {
  .capabilities = seat_caps_cb, .name = seat_name_cb,
};

static void output_mode(void *d, struct wl_output *o, uint32_t flags, int32_t w, int32_t h, int32_t refresh) {
  (void)d; (void)o; if (flags & WL_OUTPUT_MODE_CURRENT) { if (w > 0) width = w; if (h > 0) height = h; }
  (void)refresh;
}
static void output_scale(void *d, struct wl_output *o, int32_t s) { (void)d; (void)o; if (s > 0) scale = s; }
static void output_geometry(void *d, struct wl_output *o, int32_t x, int32_t y, int32_t pw, int32_t ph,
                            int32_t sub, const char *make, const char *model, int32_t transform) {
  (void)d;(void)o;(void)x;(void)y;(void)pw;(void)ph;(void)sub;(void)make;(void)model;(void)transform;
}
static void output_done(void *d, struct wl_output *o) { (void)d;(void)o; }
static const struct wl_output_listener output_listener = {
  .geometry = output_geometry, .mode = output_mode, .done = output_done, .scale = output_scale,
};

static void reg_global(void *d, struct wl_registry *r, uint32_t name, const char *iface, uint32_t ver) {
  (void)d;
  if (!strcmp(iface, wl_compositor_interface.name))
    compositor = wl_registry_bind(r, name, &wl_compositor_interface, 4);
  else if (!strcmp(iface, wl_shm_interface.name))
    shm = wl_registry_bind(r, name, &wl_shm_interface, 1);
  else if (!strcmp(iface, zwlr_layer_shell_v1_interface.name))
    layer_shell = wl_registry_bind(r, name, &zwlr_layer_shell_v1_interface, ver < 3 ? ver : 3);
  else if (!strcmp(iface, wl_output_interface.name) && !output)
    output = wl_registry_bind(r, name, &wl_output_interface, 3);
  else if (!strcmp(iface, wl_seat_interface.name) && !seat)
    seat = wl_registry_bind(r, name, &wl_seat_interface, 5);
}
static void reg_remove(void *d, struct wl_registry *r, uint32_t name) { (void)d;(void)r;(void)name; }
static const struct wl_registry_listener reg_listener = { reg_global, reg_remove };

int main(void) {
  display = wl_display_connect(NULL);
  if (!display) return 1;
  registry = wl_display_get_registry(display);
  wl_registry_add_listener(registry, &reg_listener, NULL);
  wl_display_roundtrip(display);
  if (!compositor || !shm || !layer_shell || !output) return 2;
  wl_output_add_listener(output, &output_listener, NULL);
  if (seat) wl_seat_add_listener(seat, &seat_listener, NULL);
  wl_display_roundtrip(display);

  surface = wl_compositor_create_surface(compositor);
  layer_surface = zwlr_layer_shell_v1_get_layer_surface(
      layer_shell, surface, output, ZWLR_LAYER_SHELL_V1_LAYER_OVERLAY, "nuxel-osd");
  zwlr_layer_surface_v1_set_anchor(layer_surface,
      ZWLR_LAYER_SURFACE_V1_ANCHOR_TOP | ZWLR_LAYER_SURFACE_V1_ANCHOR_BOTTOM |
      ZWLR_LAYER_SURFACE_V1_ANCHOR_LEFT | ZWLR_LAYER_SURFACE_V1_ANCHOR_RIGHT);
  zwlr_layer_surface_v1_set_size(layer_surface, 0, 0);
  zwlr_layer_surface_v1_set_exclusive_zone(layer_surface, 0);
  zwlr_layer_surface_v1_set_keyboard_interactivity(layer_surface,
      ZWLR_LAYER_SURFACE_V1_KEYBOARD_INTERACTIVITY_NONE);
  osd_input_region(0);
  zwlr_layer_surface_v1_add_listener(layer_surface, &layer_listener, NULL);
  wl_surface_commit(surface);
  wl_display_roundtrip(display);

  char json[32768];
  int last_visible = 0;
  int last_interactive = -1;
  char boot[37] = "";
  read_file("/proc/sys/kernel/random/boot_id", boot, sizeof boot);
  for (;;) {
    while (wl_display_prepare_read(display) != 0) {
      if (wl_display_dispatch_pending(display) < 0) return 0;
    }
    wl_display_flush(display);
    struct pollfd pf = { .fd = wl_display_get_fd(display), .events = POLLIN };
    int pr = poll(&pf, 1, 80);
    if (pr > 0 && (pf.revents & POLLIN)) {
      if (wl_display_read_events(display) < 0) return 0;
      if (wl_display_dispatch_pending(display) < 0) return 0;
    } else {
      wl_display_cancel_read(display);
      if (pr < 0 && errno == EINTR) continue;
      if (pr != 0) return 0;
    }

    /* Process publications even during a continuous stream of input events. */
    read_file(OSD_FILE, json, sizeof json);
    char kind[64] = "";
    double ts = 0;
    jstr(json, "kind", kind, sizeof kind);
    jnum(json, "ts", &ts);
    double age = time(NULL) - ts;
    int visible = 0;
    if (!strcmp(kind, "power-menu") && strstr(json, "\"entries\"")) {
      char owner[37] = "";
      double pid = 0;
      jstr(json, "boot", owner, sizeof owner);
      jnum(json, "pid", &pid);
      visible = *boot && !strcmp(owner, boot) && pid > 1 && pid <= INT32_MAX &&
                kill((pid_t)pid, 0) == 0;
    } else if (!strcmp(kind, "boost-prompt")) visible = 1;
    else if (strstr(json, "\"text\""))
      visible = age >= 0 && age < (!strcmp(kind, "power-menu") ? 7 : 3.2);
    if (!visible) json[0] = 0;
    if (configured && (visible != last_visible || strcmp(json, last_draw))) {
      strcpy(last_draw, json);
      last_visible = visible;
      draw_osd(json);
      int interactive = menu_present || prompt_present;
      if (interactive != last_interactive) {
        osd_input_region(interactive);
        last_interactive = interactive;
        fprintf(stderr, "OSD_INPUT interactive=%d rows=%d\n", interactive, menu_rows);
      }
    }
  }
}
