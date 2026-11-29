/* nuxel-topbar.h — the ONE Home-style top bar for native Nuxel apps.
 *
 * Owner report (2026-11-29): Phone, Messages and Contacts each drew their own
 * in-app title row ("Keypad", "Messages", "Contacts"), which did not match the
 * Home screen bar.  The requirement is that these three apps show the SAME top
 * bar as Home: clock on the left, right-hand cluster of cellular signal,
 * Wi-Fi (drawn as real signal arcs), and battery — and nothing else.
 *
 * This widget is presentation only.  It reads the same canonical model Home
 * publishes (/run/nuxel/statusbar-model.json) so the glyphs agree, and it
 * never invents state: unknown signal renders hollow, unknown Wi-Fi hides.
 */
#ifndef NUXEL_TOPBAR_H
#define NUXEL_TOPBAR_H

#include <gtk/gtk.h>

typedef struct {
    GtkWidget *root;
    GtkWidget *time;
    GtkWidget *call;    /* optional live call pill (Phone only) */
    GtkWidget *signal;
    GtkWidget *wifi;
    GtkWidget *battery;
    GtkWidget *battery_pct;
    guint tick_source;
} NuxelTopBar;

/* Build the bar.  `show_call` adds an empty call-state pill next to the clock
 * (the Phone app sets its text while a call is live).  The returned struct is
 * owned by the caller; free with nuxel_topbar_free(). */
NuxelTopBar *nuxel_topbar_new(gboolean show_call);

/* Force one immediate refresh from the canonical model / live providers. */
void nuxel_topbar_refresh(NuxelTopBar *bar);

/* Set (or clear, with NULL/"") the call-state text shown beside the clock. */
void nuxel_topbar_set_call(NuxelTopBar *bar, const char *text, const char *state);

/* Stop the refresh timer and release widgets. */
void nuxel_topbar_free(NuxelTopBar *bar);

/* CSS that gives the bar the exact Home look; register once at start-up. */
const char *nuxel_topbar_css(void);

#endif
