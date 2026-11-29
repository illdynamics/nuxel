/* nuxel-topbar.c — Home-style top bar for native Nuxel apps. See .h. */
#ifndef _GNU_SOURCE
#define _GNU_SOURCE   /* M_PI for the cairo arc angles */
#endif
#include "nuxel-topbar.h"
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

#ifndef NUXEL_STATUSBAR_MODEL
#define NUXEL_STATUSBAR_MODEL "/run/nuxel/statusbar-model.json"
#endif

/* ---- tiny JSON value reader (flat top-level string/number/bool) ---------- */
static gboolean model_get(const char *key, char *out, size_t cap)
{
    FILE *fp = fopen(NUXEL_STATUSBAR_MODEL, "re");
    if (!fp) return FALSE;
    char buf[4096];
    size_t n = fread(buf, 1, sizeof buf - 1, fp);
    fclose(fp);
    buf[n] = 0;
    char pat[64];
    snprintf(pat, sizeof pat, "\"%s\"", key);
    const char *p = strstr(buf, pat);
    if (!p) return FALSE;
    p = strchr(p, ':');
    if (!p) return FALSE;
    p++;
    while (*p == ' ' || *p == '\t') p++;
    size_t o = 0;
    if (*p == '"') {
        p++;
        while (*p && *p != '"' && o + 1 < cap) out[o++] = *p++;
    } else {
        while (*p && *p != ',' && *p != '}' && *p != '\n' && o + 1 < cap) out[o++] = *p++;
    }
    out[o] = 0;
    return TRUE;
}
static gboolean model_num(const char *key, double *out)
{
    char v[64];
    if (!model_get(key, v, sizeof v)) return FALSE;
    if (!v[0]) return FALSE;
    char *end = NULL;
    double d = strtod(v, &end);
    if (end == v) return FALSE;
    *out = d;
    return TRUE;
}

/* ---- drawing ------------------------------------------------------------ */
/* Wi-Fi as four REAL top arcs around a dot; lit arcs carry strength.  Mirrors
 * status-bar.css .wifi-arcs so Home and native agree. */
static void draw_wifi(GtkDrawingArea *area, cairo_t *cr, int w, int h, gpointer data)
{
    (void)data;
    int level = GPOINTER_TO_INT(g_object_get_data(G_OBJECT(area), "level"));   /* 0 = hidden/disabled, -1 unknown */
    if (level == 0) return;              /* radio off: no glyph */
    const double cx = w / 2.0, cy = h - 2.5;
    const double radii[4] = {3.4, 5.6, 7.8, 10.0};
    int lit = level < 0 ? 1 : (level > 4 ? 4 : level);
    gboolean connected = level > 0;
    for (int i = 3; i >= 0; i--) {
        gboolean on = i < lit;
        if (on && connected)
            cairo_set_source_rgba(cr, 116 / 255.0, 230 / 255.0, 160 / 255.0, 1.0);
        else if (connected)
            cairo_set_source_rgba(cr, 0.96, 0.98, 1.0, 0.30);
        else
            cairo_set_source_rgba(cr, 0.78, 0.85, 0.94, 0.70);
        cairo_set_line_width(cr, on ? 2.0 : 1.5);
        cairo_arc(cr, cx, cy, radii[i], M_PI * 1.22, M_PI * 1.78);
        cairo_stroke(cr);
    }
    cairo_set_source_rgba(cr, connected ? 116 / 255.0 : 0.78,
                          connected ? 230 / 255.0 : 0.85,
                          connected ? 160 / 255.0 : 0.94, 1.0);
    cairo_arc(cr, cx, cy, 1.5, 0, 2 * M_PI);
    cairo_fill(cr);
}

/* Cellular as four ascending bars (same geometry as Home .signal-bars). */
static void draw_signal(GtkDrawingArea *area, cairo_t *cr, int w, int h, gpointer data)
{
    (void)data; (void)w;
    int level = GPOINTER_TO_INT(g_object_get_data(G_OBJECT(area), "level"));   /* 0..4, -1 unknown */
    gboolean registered = GPOINTER_TO_INT(g_object_get_data(G_OBJECT(area), "registered")) != 0;
    const double heights[4] = {4, 7, 10, 13};
    const double base = h - 1.5;
    for (int i = 0; i < 4; i++) {
        double x = 1.0 + i * 4.6;
        gboolean on = level > i;
        if (on && registered) cairo_set_source_rgba(cr, 116 / 255.0, 230 / 255.0, 160 / 255.0, 1.0);
        else if (on)          cairo_set_source_rgba(cr, 0.93, 0.97, 1.0, 0.92);
        else                  cairo_set_source_rgba(cr, 0.93, 0.97, 1.0, 0.30);
        cairo_rectangle(cr, x, base - heights[i], 3.0, heights[i]);
        cairo_fill(cr);
    }
}

static void draw_battery(GtkDrawingArea *area, cairo_t *cr, int w, int h, gpointer data)
{
    (void)data; (void)area;
    double pct = 0;
    char v[32];
    if (model_num("battery", &pct) == FALSE) {
        if (!model_get("battery", v, sizeof v)) pct = -1; else pct = strtod(v, NULL);
    }
    gboolean chg = FALSE;
    if (model_get("charging", v, sizeof v)) chg = !strncmp(v, "true", 4);
    double fill = pct < 0 ? 0 : (pct > 100 ? 100 : pct) / 100.0;
    double x = 1.0, y = 4.0, bw = w - 4.0, bh = h - 8.0;
    cairo_set_line_width(cr, 1.4);
    cairo_set_source_rgba(cr, 0.93, 0.97, 1.0, 0.85);
    cairo_rectangle(cr, x, y, bw, bh);
    cairo_stroke(cr);
    cairo_rectangle(cr, x + bw + 0.8, y + bh / 3.0, 1.8, bh / 3.0);
    cairo_fill(cr);
    cairo_set_source_rgba(cr, chg ? 1.0 : 116 / 255.0, chg ? 0.82 : 230 / 255.0,
                          chg ? 0.4 : 160 / 255.0, 1.0);
    cairo_rectangle(cr, x + 2.0, y + 2.0, (bw - 4.0) * fill, bh - 4.0);
    cairo_fill(cr);
}

/* ---- refresh ------------------------------------------------------------ */
static gboolean on_tick(gpointer data);

static void refresh_visuals(NuxelTopBar *bar)
{
    char v[64];

    /* Clock */
    time_t now = time(NULL);
    struct tm tm;
    localtime_r(&now, &tm);
    char clock[16];
    strftime(clock, sizeof clock, "%H:%M", &tm);
    if (bar->time) gtk_label_set_text(GTK_LABEL(bar->time), clock);

    /* Cellular: only when a SIM is present; bars from measured "signal". */
    char mobile[48] = "unknown";
    model_get("mobile", mobile, sizeof mobile);
    double sig = 0;
    int bars = -1;
    if (model_num("signal", &sig) && sig >= 0) bars = sig > 4 ? 4 : (int)(sig + 0.5);
    gboolean registered = !g_strcmp0(mobile, "registered");
    gboolean show_cell = g_strcmp0(mobile, "no-sim") != 0 &&
                         g_strcmp0(mobile, "unavailable") != 0 &&
                         g_strcmp0(mobile, "unknown-absent") != 0;
    if (bar->signal) {
        g_object_set_data(G_OBJECT(bar->signal), "registered", GINT_TO_POINTER(registered));
        g_object_set_data(G_OBJECT(bar->signal), "level", GINT_TO_POINTER(bars));
        gtk_widget_set_visible(bar->signal, show_cell);
        gtk_widget_queue_draw(bar->signal);
    }

    /* Wi-Fi: radio on + not disabled => visible; connected => arcs. */
    char wifi[48] = "unknown";
    model_get("wifi", wifi, sizeof wifi);
    gboolean wifi_on = TRUE;
    if (model_get("wifi_on", v, sizeof v)) wifi_on = !strncmp(v, "true", 4);
    gboolean wconn = !g_strcmp0(wifi, "connected") || !g_strcmp0(wifi, "internet");
    int wlevel = 0;
    if (wifi_on) {
        if (!wconn) wlevel = -1;   /* on but not connected: muted glyph */
        else {
            double ws = 0;
            if (model_num("wifi_signal", &ws) && ws > 0)
                wlevel = (int)((ws + 24) / 25);
            else wlevel = -1;
            if (wlevel < 1) wlevel = 1;
            if (wlevel > 4) wlevel = 4;
        }
    }
    if (bar->wifi) {
        g_object_set_data(G_OBJECT(bar->wifi), "level", GINT_TO_POINTER(wlevel));
        gtk_widget_set_visible(bar->wifi, wlevel != 0);
        gtk_widget_queue_draw(bar->wifi);
    }

    if (bar->battery) gtk_widget_queue_draw(bar->battery);
    if (bar->battery_pct) {
        if (model_num("battery", &sig) && sig >= 0) {
            char p[8];
            snprintf(p, sizeof p, "%d%%", (int)(sig + 0.5));
            gtk_label_set_text(GTK_LABEL(bar->battery_pct), p);
        }
    }
}

static gboolean on_tick(gpointer data)
{
    refresh_visuals((NuxelTopBar *)data);
    return G_SOURCE_CONTINUE;
}

void nuxel_topbar_refresh(NuxelTopBar *bar) { if (bar) refresh_visuals(bar); }

const char *nuxel_topbar_css(void)
{
    /* Matches Home's .status-bar: 36 px, translucent navy, 13 px semibold
     * clock, 7 px gap, right cluster.  No title, no second row. */
    return
        ".nuxel-topbar { background: rgba(26,26,46,0.96);"
        " border-bottom: 1px solid rgba(255,255,255,0.05); }"
        ".nuxel-topbar { min-height: 36px; padding: 0 16px; }"
        ".nuxel-topbar .tb-time { font-size: 13px; font-weight: 600;"
        " font-variant-numeric: tabular-nums; letter-spacing: 0.5px; color: #eef3fb; }"
        ".nuxel-topbar .tb-pct { font-size: 12px; color: #cfdcf0; min-width: 32px; }"
        ".nuxel-topbar .tb-call { margin-left: 8px; padding: 1px 8px;"
        " border-radius: 999px; font-size: 11px; font-weight: 650;"
        " background: rgba(96,165,250,0.16); color: #bcd8ff;"
        " border: 1px solid rgba(96,165,250,0.30); }"
        ".nuxel-topbar .tb-call.call-active {"
        " background: rgba(116,230,160,0.14); color: #74e6a0;"
        " border-color: rgba(116,230,160,0.32); }"
        ".nuxel-topbar .tb-call.call-ring {"
        " background: rgba(255,209,102,0.14); color: #ffd166;"
        " border-color: rgba(255,209,102,0.32); }";
}

void nuxel_topbar_set_call(NuxelTopBar *bar, const char *text, const char *state)
{
    if (!bar || !bar->call) return;
    gboolean show = text && *text;
    gtk_widget_set_visible(bar->call, show);
    if (!show) {
        gtk_widget_remove_css_class(bar->call, "call-active");
        gtk_widget_remove_css_class(bar->call, "call-ring");
        return;
    }
    gtk_label_set_text(GTK_LABEL(bar->call), text);
    gtk_widget_remove_css_class(bar->call, "call-active");
    gtk_widget_remove_css_class(bar->call, "call-ring");
    if (state && (!g_strcmp0(state, "active") || !g_strcmp0(state, "held")))
        gtk_widget_add_css_class(bar->call, "call-active");
    else if (state && (!g_strcmp0(state, "ringing") || !g_strcmp0(state, "incoming")))
        gtk_widget_add_css_class(bar->call, "call-ring");
}

NuxelTopBar *nuxel_topbar_new(gboolean show_call)
{
    NuxelTopBar *bar = g_new0(NuxelTopBar, 1);
    bar->root = gtk_box_new(GTK_ORIENTATION_HORIZONTAL, 7);
    gtk_widget_add_css_class(bar->root, "nuxel-topbar");
    gtk_widget_set_size_request(bar->root, -1, 36);

    GtkWidget *left = gtk_box_new(GTK_ORIENTATION_HORIZONTAL, 0);
    gtk_widget_set_hexpand(left, TRUE);
    gtk_widget_set_halign(left, GTK_ALIGN_START);
    bar->time = gtk_label_new("--:--");
    gtk_widget_add_css_class(bar->time, "tb-time");
    gtk_box_append(GTK_BOX(left), bar->time);
    if (show_call) {
        bar->call = gtk_label_new("");
        gtk_widget_add_css_class(bar->call, "tb-call");
        gtk_widget_set_visible(bar->call, FALSE);
        gtk_box_append(GTK_BOX(left), bar->call);
    }
    gtk_box_append(GTK_BOX(bar->root), left);

    GtkWidget *right = gtk_box_new(GTK_ORIENTATION_HORIZONTAL, 7);
    gtk_widget_set_halign(right, GTK_ALIGN_END);
    gtk_widget_set_valign(right, GTK_ALIGN_CENTER);

    bar->signal = gtk_drawing_area_new();
    gtk_widget_set_size_request(bar->signal, 20, 16);
    gtk_widget_set_valign(bar->signal, GTK_ALIGN_CENTER);
    gtk_drawing_area_set_draw_func(GTK_DRAWING_AREA(bar->signal), draw_signal, NULL, NULL);
    gtk_box_append(GTK_BOX(right), bar->signal);

    bar->wifi = gtk_drawing_area_new();
    gtk_widget_set_size_request(bar->wifi, 20, 16);
    gtk_widget_set_valign(bar->wifi, GTK_ALIGN_CENTER);
    gtk_drawing_area_set_draw_func(GTK_DRAWING_AREA(bar->wifi), draw_wifi, NULL, NULL);
    gtk_box_append(GTK_BOX(right), bar->wifi);

    bar->battery = gtk_drawing_area_new();
    gtk_widget_set_size_request(bar->battery, 26, 16);
    gtk_widget_set_valign(bar->battery, GTK_ALIGN_CENTER);
    gtk_drawing_area_set_draw_func(GTK_DRAWING_AREA(bar->battery), draw_battery, NULL, NULL);
    gtk_box_append(GTK_BOX(right), bar->battery);

    bar->battery_pct = gtk_label_new("");
    gtk_widget_add_css_class(bar->battery_pct, "tb-pct");
    gtk_box_append(GTK_BOX(right), bar->battery_pct);

    gtk_box_append(GTK_BOX(bar->root), right);

    /* The draw funcs read per-glyph state from widget data; bind it here so
     * the callbacks see it.  The level is stored on the drawing area by
     * refresh_visuals(); the draw callback data points at this bar. */
    g_object_set_data(G_OBJECT(bar->signal), "bar", bar);
    g_object_set_data(G_OBJECT(bar->wifi), "bar", bar);
    g_object_set_data(G_OBJECT(bar->battery), "bar", bar);

    refresh_visuals(bar);
    bar->tick_source = g_timeout_add_seconds(1, on_tick, bar);
    return bar;
}

void nuxel_topbar_free(NuxelTopBar *bar)
{
    if (!bar) return;
    if (bar->tick_source) g_source_remove(bar->tick_source);
    g_free(bar);
}
