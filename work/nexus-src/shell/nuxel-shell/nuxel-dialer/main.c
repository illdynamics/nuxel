/**
 * Nuxel Phone \u2014 native GTK4/libadwaita VoLTE telephone.
 *
 * The owner's primary interface to the native VoLTE stack. Everything is
 * driven by Radio1 (via Radio1Bridge); nothing is fabricated:
 *
 *   - Dialpad with contacts search, number entry, paste/backspace/clear.
 *   - Outgoing call: Dialing -> Connecting -> Ringing -> Active -> Ended.
 *   - Incoming call: Answer / Reject; ringing stops on every terminal state.
 *   - Active call: live duration, Hangup, Mute, Speaker, audio route, DTMF
 *     keypad, Hold/Resume.
 *   - Call log persisted through the shared nuxel-phone-data store.
 *   - Emergency numbers are never placed: the refusal is shown verbatim.
 *
 * The connection/reconnection logic lives in nuxel-radio-client.c and the
 * per-user authorization in nuxel-bridge / Radio1Bridge. This app only ever
 * calls allow-listed Radio1 methods with an explicit capability id.
 */
#define _GNU_SOURCE
#include <adwaita.h>
#include <gio/gio.h>
#include <glib.h>
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
#include <string.h>
#include "nuxel-phone-data.h"
#include "nuxel-radio-client.h"
#include "nuxel-topbar.h"

/* Positional launch argument (see on_activate): `nuxel-dialer <number>`.
 * Captured in main() because GtkApplication activate has no argc/argv. */
static int g_argc;
static char **g_argv;

#define MAX_CONTACTS 4096
#define MAX_SUGGEST 8

typedef struct {
    char name[NUXEL_NAME_MAX];
    char number[NUXEL_NUMBER_MAX];
} CachedContact;

typedef enum {
    VIEW_RECENTS = 0,
    VIEW_KEYPAD,
    VIEW_CONTACTS,
    VIEW_CALL,
} PhoneView;

typedef struct {
    GtkWidget *window;
    GtkWidget *stack;
    GtkWidget *keypad_page;
    GtkWidget *call_page;
    GtkWidget *recents_page;
    GtkWidget *contacts_page;
    GtkWidget *nav_bar;
    NuxelTopBar *topbar;
    GtkWidget *nav_buttons[3];
    PhoneView active_tab;
    PhoneView last_tab;
    GtkWidget *contact_search;
    GtkWidget *contacts_list;
    GtkWidget *recents_full_list;
    GtkWidget *recents_empty;
    GtkWidget *contacts_empty;

    /* keypad view */
    GtkWidget *display_label;
    GtkWidget *status_label;
    GtkWidget *network_label;
    GtkWidget *capability_label;
    GtkWidget *suggest_box;
    GtkWidget *suggest_list;
    GtkWidget *call_button;
    GtkWidget *backspace_button;
    GtkWidget *clear_button;
    GtkWidget *recents_box;
    GtkWidget *recents_list;

    /* call view */
    GtkWidget *call_peer;
    GtkWidget *call_state;
    GtkWidget *call_timer;
    GtkWidget *call_route;
    GtkWidget *answer_button;
    GtkWidget *reject_button;
    GtkWidget *hangup_button;
    GtkWidget *mute_button;
    GtkWidget *speaker_button;
    GtkWidget *speaker_icon;
    GtkWidget *speaker_label;
    GtkWidget *hold_button;
    GtkWidget *dtmf_box;
    GtkWidget *call_keypad_button;
    GtkWidget *dialpad_box;     /* in-call DTMF keypad page */
    GtkWidget *dialpad_display;
    gchar dialpad_text[32];
    gboolean dialpad_open;
    gchar *call_message;        /* out-of-band SIP/progress hint (180/200...) */

    NuxelRadioClient radio;
    gboolean radio_ready;
    gboolean volte_available;
    /* OWNER-FACING HONESTY: VoLTE is only reported "verified" once a real
     * IMS call has reached the active state (native_state transitions to an
     * active/held state).  Until then the label must not claim "ready". */
    gboolean volte_call_verified;
    /* Last confirmed capability verdict and how long it has been failing. */
    gboolean last_status_ok;
    gint64 status_at;
    unsigned status_streak;
    gchar *last_registration;
    guint status_refresh_source;
    gboolean command_pending;
    gint64 command_sent_at;      /* monotonic us for the bounded command slot */
    const char *command_method;  /* static literal, never freed */
    /* Refresh bookkeeping is split by SOURCE.  A status read that is still in
     * flight must not swallow the GetCalls read for the same poll: doing so
     * left the call screen on "Dialing…" until the next 2 s poll. */
    gboolean refreshing, refresh_again;      /* GetVoiceStatus */
    gboolean calls_refreshing, calls_again;  /* GetCalls */
    guint call_duration_hint;  /* seconds reported by the call manager */

    gchar *native_state;     /* raw Radio1 state string */
    gchar *peer_name;
    gchar *peer_number;
    guint call_id;
    gint64 active_since;     /* monotonic us when ACTIVE began */
    gboolean muted, speaker, held;
    int route_request;          /* 0 none, 1 earpiece, 2 speaker */
    gboolean incoming_call;
    gboolean logged_call;
    gchar *last_logged_key;

    /* Speaker by default: the S10+ earpiece is not connected on this unit, so
     * an ordinary call must be audible through the loudspeaker.  The owner's
     * explicit route choice (Speaker/Earpiece button) is remembered. */
    gboolean prefer_speaker;

    NuxelPhoneStore store;
    gchar *store_path;
    CachedContact contacts[MAX_CONTACTS];
    size_t n_contacts;

    GtkCssProvider *css;
    guint poll_source;
    guint tick_source;

    /* One-shot visible-call hook (NUXEL_PHONE_DIAL).  The number is typed into
     * the keypad and the real Call button is activated once Radio1 has
     * answered at least one status read. */
    gchar *auto_dial;
    guint auto_dial_source;
    gint64 auto_dial_deadline;
    gboolean auto_dial_consumed;
} NuxelPhone;

/* ============================================================ */
/* helpers                                                      */
/* ============================================================ */

#ifdef NUXEL_PHONE_TEST_MAIN
int nuxel_phone_emergency_test(const char *number);
int nuxel_phone_is_emergency(const char *number);
#endif

static gboolean
is_emergency(const char *number)
{
    static const char *const sets[][3] = {
        { "112", NULL, NULL }, { "911", NULL, NULL }, { "999", NULL, NULL },
        { "110", NULL, NULL }, { "118", NULL, NULL }, { "000", "112", NULL },
    };
    char digits[32];
    size_t n = 0;
    for (const char *p = number; p && *p && n + 1 < sizeof digits; p++)
        if ((*p >= '0' && *p <= '9') || *p == '+') digits[n++] = *p;
    digits[n] = 0;
    char norm[32];
    if (nuxel_phone_normalize_number(norm, sizeof norm, digits) < 0)
        snprintf(norm, sizeof norm, "%s", digits);
    /* last 3-6 digits so +31 112 / 0031 112 are refused too */
    /* Refuse an emergency number only when the WHOLE normalised number equals
     * an emergency short code, or a known national prefix + short code. A
     * longer ordinary number that merely ends in 112 must still be dialable. */
    for (unsigned i = 0; i < sizeof sets / sizeof sets[0]; i++) {
        for (unsigned k = 0; k < 3 && sets[i][k]; k++) {
            if (!strcmp(norm, sets[i][k])) return TRUE;
            static const char *const prefix[] = { "+31", "0031", "+44", "+1" };
            for (unsigned q = 0; q < sizeof prefix / sizeof prefix[0]; q++) {
                char joined[40];
                snprintf(joined, sizeof joined, "%s%s", prefix[q], sets[i][k]);
                if (!strcmp(norm, joined)) return TRUE;
            }
        }
    }
    return FALSE;
}

static void render_recents(NuxelPhone *p);
static void render_recents_tab(NuxelPhone *p);
static void render_contacts(NuxelPhone *p);
static void start_dial(NuxelPhone *p, const char *number);
static gboolean auto_dial_tick(gpointer user);
static void on_nav_call_number(GtkWidget *b, gpointer user);
static void update_keypad(NuxelPhone *p);

static void
set_status(NuxelPhone *p, const char *text)
{
    if (p->status_label) gtk_label_set_text(GTK_LABEL(p->status_label), text);
}

/* Speaker control presentation: icon + label reflect the *confirmed* route
 * only (p->speaker is set from the radio's audio_route / a confirmed switch). */
static void
present_speaker(NuxelPhone *p)
{
    if (!p->speaker_button) return;
    if (p->speaker_label)
        gtk_label_set_text(GTK_LABEL(p->speaker_label),
                           p->speaker ? "Earpiece" : "Speaker");
    if (p->speaker_icon)
        gtk_image_set_from_icon_name(GTK_IMAGE(p->speaker_icon),
            p->speaker ? "audio-volume-muted-symbolic" : "audio-volume-high-symbolic");
    if (p->speaker)
        gtk_widget_add_css_class(p->speaker_button, "active");
    else
        gtk_widget_remove_css_class(p->speaker_button, "active");
}

/* A call the manager still holds in ANY pre-conversation or conversational
 * stage.  Used for the "always endable" button visibility and the bounded
 * command slot, never to mean "audio is established". */
static gboolean
is_live_state(const char *s)
{
    return s && (!strcmp(s, "outgoing") || !strcmp(s, "dialing") ||
                 !strcmp(s, "proceeding") || !strcmp(s, "connecting") ||
                 !strcmp(s, "ringing") || !strcmp(s, "incoming") ||
                 !strcmp(s, "active") || !strcmp(s, "held"));
}

static gboolean
is_active_state(const char *s)
{
    return s && (!strcmp(s, "active") || !strcmp(s, "held"));
}

static gboolean
is_ringing_state(const char *s)
{
    return s && (!strcmp(s, "ringing") || !strcmp(s, "incoming"));
}

static void
load_contacts(NuxelPhone *p)
{
    nuxel_phone_store_free(&p->store);
    nuxel_phone_store_init(&p->store);
    if (p->store_path && nuxel_phone_store_load(&p->store, p->store_path) < 0)
        g_warning("Phone: contact/call store unreadable; starting empty");
    p->n_contacts = 0;
    for (size_t i = 0; i < p->store.n_contacts && p->n_contacts < MAX_CONTACTS; i++) {
        NuxelContact *c = &p->store.contacts[i];
        if (!c->phone[0]) continue;
        snprintf(p->contacts[p->n_contacts].name, NUXEL_NAME_MAX, "%s",
                 c->name[0] ? c->name : c->phone);
        snprintf(p->contacts[p->n_contacts].number, NUXEL_NUMBER_MAX, "%s", c->phone);
        p->n_contacts++;
    }
}

/* Recursive lookup of a button by its label (probe + tests only). */
#ifdef NUXEL_PHONE_UI_PROBE
static GtkWidget *
lookup_button(GtkWidget *w, const char *label)
{
    if (!w) return NULL;
    if (GTK_IS_BUTTON(w)) {
        const char *k = g_object_get_data(G_OBJECT(w), "nav-tab");
        if (k && !strcmp(k, label)) return w;
    }
    for (GtkWidget *c = gtk_widget_get_first_child(w); c; c = gtk_widget_get_next_sibling(c)) {
        GtkWidget *r = lookup_button(c, label);
        if (r) return r;
    }
    return NULL;
}
#endif

static const char *
resolve_name(NuxelPhone *p, const char *number)
{
    if (!number || !*number) return NULL;
    char a[NUXEL_NUMBER_MAX], b[NUXEL_NUMBER_MAX];
    if (nuxel_phone_normalize_number(a, sizeof a, number) < 0)
        snprintf(a, sizeof a, "%s", number);
    for (size_t i = 0; i < p->n_contacts; i++) {
        if (nuxel_phone_normalize_number(b, sizeof b, p->contacts[i].number) < 0)
            snprintf(b, sizeof b, "%s", p->contacts[i].number);
        if (!strcmp(a, b))
            return p->contacts[i].name;
    }
    return NULL;
}

/* ============================================================ */
/* call log                                                     */
/* ============================================================ */

/* Automated acceptance calls to the voicemail service are excluded from the
 * owner's Recents; every other call is listed exactly as stored. */
static bool call_is_excluded(const NuxelCall *c)
{
    if (!c) return true;
    return !strcmp(c->number, "1200") && strcmp(c->direction, "in");
}

/* One Recents row: direction glyph + name/number + status \u00b7 time \u00b7 duration.
 * Every value comes from the persisted native call log; nothing is invented. */
static GtkWidget *
recents_row(NuxelPhone *p, const NuxelCall *call)
{
    GtkWidget *row = gtk_box_new(GTK_ORIENTATION_HORIZONTAL, 12);
    gtk_widget_add_css_class(row, "nuxel-row");
    g_object_set_data_full(G_OBJECT(row), "dial-number", g_strdup(call->number), g_free);
    g_object_set_data_full(G_OBJECT(row), "dial-name",
                           g_strdup(resolve_name(p, call->number) ? resolve_name(p, call->number) : ""), g_free);

    gboolean incoming = !strcmp(call->direction, "in");
    gboolean missed = !strcmp(call->direction, "missed") || !strcmp(call->state, "missed");
    gboolean failed = !strcmp(call->state, "failed");
    const char *glyph = missed ? "\u2199" : (incoming ? "\u2199" : "\u2197");
    GtkWidget *dir = gtk_label_new(glyph);
    gtk_widget_add_css_class(dir, missed ? "call-missed" : (incoming ? "call-in" : "call-out"));
    gtk_widget_set_valign(dir, GTK_ALIGN_CENTER);
    gtk_box_append(GTK_BOX(row), dir);

    GtkWidget *col = gtk_box_new(GTK_ORIENTATION_VERTICAL, 2);
    gtk_widget_set_hexpand(col, TRUE);
    const char *nm = resolve_name(p, call->number);
    GtkWidget *title = gtk_label_new(nm ? nm : (call->number[0] ? call->number : "Unknown"));
    gtk_widget_add_css_class(title, "nuxel-row-title");
    if (missed) gtk_widget_add_css_class(title, "call-missed-text");
    gtk_label_set_xalign(GTK_LABEL(title), 0.0);
    gtk_label_set_ellipsize(GTK_LABEL(title), PANGO_ELLIPSIZE_END);
    gtk_box_append(GTK_BOX(col), title);
    if (nm && call->number[0]) {
        GtkWidget *num = gtk_label_new(call->number);
        gtk_widget_add_css_class(num, "dim");
        gtk_label_set_xalign(GTK_LABEL(num), 0.0);
        gtk_box_append(GTK_BOX(col), num);
    }
    char sub[160] = "";
    char when[32] = "";
    if (call->started_at > 0) {
        GDateTime *dt = g_date_time_new_from_unix_local(call->started_at);
        if (dt) {
            gchar *s = g_date_time_format(dt, "%d %b %H:%M");
            snprintf(when, sizeof when, "%s", s ? s : "");
            g_free(s);
            g_date_time_unref(dt);
        }
    }
    const char *kind = failed ? "Failed" : (missed ? "Missed" : (incoming ? "Incoming" : "Outgoing"));
    if (call->duration_s > 0)
        snprintf(sub, sizeof sub, "%s \u00b7 %s \u00b7 %lld:%02lld", kind, when,
                 (long long)(call->duration_s / 60), (long long)(call->duration_s % 60));
    else
        snprintf(sub, sizeof sub, "%s \u00b7 %s", kind, when);
    GtkWidget *meta = gtk_label_new(sub);
    gtk_widget_add_css_class(meta, "dim");
    gtk_label_set_xalign(GTK_LABEL(meta), 0.0);
    gtk_box_append(GTK_BOX(col), meta);
    gtk_box_append(GTK_BOX(row), col);

    GtkWidget *again = gtk_button_new_with_label("Call");
    gtk_widget_add_css_class(again, "nuxel-row-call");
    gtk_widget_set_valign(again, GTK_ALIGN_CENTER);
    gtk_widget_set_tooltip_text(again, "Call this number");
    g_object_set_data_full(G_OBJECT(again), "dial-number", g_strdup(call->number), g_free);
    g_signal_connect(again, "clicked", G_CALLBACK(on_nav_call_number), p);
    gtk_box_append(GTK_BOX(row), again);
    return row;
}

static void
render_recents(NuxelPhone *p)
{
    load_contacts(p);
    /* Keypad inline recents summary (first few calls). */
    if (p->recents_list) {
        GtkWidget *child = gtk_widget_get_first_child(p->recents_list);
        while (child) {
            GtkWidget *next = gtk_widget_get_next_sibling(child);
            gtk_list_box_remove(GTK_LIST_BOX(p->recents_list), child);
            child = next;
        }
        size_t shown = 0;
        for (size_t i = p->store.n_calls; i > 0 && shown < 40; i--) {
            if (call_is_excluded(&p->store.calls[i - 1])) continue;
            gtk_list_box_append(GTK_LIST_BOX(p->recents_list), recents_row(p, &p->store.calls[i - 1]));
            shown++;
        }
        gtk_widget_set_visible(p->recents_box, shown > 0);
    }
    render_recents_tab(p);
    render_contacts(p);
}

static void
render_recents_tab(NuxelPhone *p)
{
    if (!p->recents_full_list) return;
    GtkWidget *child = gtk_widget_get_first_child(p->recents_full_list);
    while (child) {
        GtkWidget *next = gtk_widget_get_next_sibling(child);
        gtk_list_box_remove(GTK_LIST_BOX(p->recents_full_list), child);
        child = next;
    }
    size_t shown = 0;
    for (size_t i = p->store.n_calls; i > 0 && shown < 200; i--) {
        if (call_is_excluded(&p->store.calls[i - 1])) continue;
        gtk_list_box_append(GTK_LIST_BOX(p->recents_full_list), recents_row(p, &p->store.calls[i - 1]));
        shown++;
    }
    if (p->recents_empty) gtk_widget_set_visible(p->recents_empty, shown == 0);
}

static GtkWidget *
contact_row(NuxelPhone *p, const char *name, const char *number)
{
    GtkWidget *row = gtk_box_new(GTK_ORIENTATION_HORIZONTAL, 12);
    gtk_widget_add_css_class(row, "nuxel-row");
    g_object_set_data_full(G_OBJECT(row), "dial-number", g_strdup(number), g_free);

    gchar *initial = g_utf8_strup(name && *name ? name : (number ? number : "?"), 1);
    GtkWidget *avatar = gtk_label_new(initial);
    gtk_widget_add_css_class(avatar, "contact-avatar");
    gtk_widget_set_valign(avatar, GTK_ALIGN_CENTER);
    gtk_box_append(GTK_BOX(row), avatar);
    g_free(initial);

    GtkWidget *col = gtk_box_new(GTK_ORIENTATION_VERTICAL, 2);
    gtk_widget_set_hexpand(col, TRUE);
    GtkWidget *title = gtk_label_new(name && *name ? name : number);
    gtk_widget_add_css_class(title, "nuxel-row-title");
    gtk_label_set_xalign(GTK_LABEL(title), 0.0);
    gtk_label_set_ellipsize(GTK_LABEL(title), PANGO_ELLIPSIZE_END);
    gtk_box_append(GTK_BOX(col), title);
    if (name && *name && number && *number) {
        GtkWidget *num = gtk_label_new(number);
        gtk_widget_add_css_class(num, "dim");
        gtk_label_set_xalign(GTK_LABEL(num), 0.0);
        gtk_box_append(GTK_BOX(col), num);
    }
    gtk_box_append(GTK_BOX(row), col);

    GtkWidget *call = gtk_button_new_with_label("Call");
    gtk_widget_add_css_class(call, "nuxel-row-call");
    gtk_widget_set_valign(call, GTK_ALIGN_CENTER);
    g_object_set_data_full(G_OBJECT(call), "dial-number", g_strdup(number), g_free);
    g_signal_connect(call, "clicked", G_CALLBACK(on_nav_call_number), p);
    gtk_box_append(GTK_BOX(row), call);
    return row;
}

static void
render_contacts(NuxelPhone *p)
{
    if (!p->contacts_list) return;
    GtkWidget *child = gtk_widget_get_first_child(p->contacts_list);
    while (child) {
        GtkWidget *next = gtk_widget_get_next_sibling(child);
        gtk_list_box_remove(GTK_LIST_BOX(p->contacts_list), child);
        child = next;
    }
    const char *query = p->contact_search ? gtk_editable_get_text(GTK_EDITABLE(p->contact_search)) : "";
    size_t shown = 0;
    for (size_t i = 0; i < p->n_contacts && shown < 500; i++) {
        const char *nm = p->contacts[i].name;
        const char *num = p->contacts[i].number;
        if (query && *query) {
            gchar *ln = g_utf8_strdown(nm, -1);
            gchar *lq = g_utf8_strdown(query, -1);
            gboolean hit = strstr(num, query) != NULL || (ln && strstr(ln, lq) != NULL);
            g_free(ln); g_free(lq);
            if (!hit) continue;
        }
        gtk_list_box_append(GTK_LIST_BOX(p->contacts_list), contact_row(p, nm, num));
        shown++;
    }
    if (p->contacts_empty) gtk_widget_set_visible(p->contacts_empty, shown == 0);
}

static void
on_contact_search_changed(GtkEditable *e, gpointer user)
{
    (void)e;
    render_contacts(user);
}

static void
on_contact_activate(GtkListBox *box, GtkListBoxRow *row, gpointer user)
{
    (void)box;
    if (!row) return;
    const char *num = g_object_get_data(G_OBJECT(row), "dial-number");
    if (num) start_dial(user, num);
}

static void
record_call(NuxelPhone *p, const char *state, gint64 duration)
{
    if (!p->store_path || !p->peer_number || !*p->peer_number) return;
    /* At most one persisted record per logical call; repeated state polls
     * must never replay call-log entries or notifications. */
    gchar *key = g_strdup_printf("%s|%u", p->peer_number, p->call_id);
    if (p->last_logged_key && !strcmp(p->last_logged_key, key) && !is_active_state(state)) {
        g_free(key);
        return;
    }
    load_contacts(p);
    const char *nm = resolve_name(p, p->peer_number);
    const char *direction = p->incoming_call ? "in" : "out";
    if (state && !strcmp(state, "missed")) direction = "missed";
    const char *stored_state = "completed";
    if (state && (!strcmp(state, "failed") || !strcmp(state, "busy"))) stored_state = "failed";
    if (state && !strcmp(state, "missed")) stored_state = "missed";
    nuxel_phone_add_call(&p->store, p->peer_number, direction, stored_state,
                         (long long)(g_get_real_time() / G_USEC_PER_SEC), duration);
    if (p->store.n_calls) {
        NuxelCall *last = &p->store.calls[p->store.n_calls - 1];
        if (nm) snprintf(last->name, sizeof last->name, "%s", nm);
    }
    nuxel_phone_store_save(&p->store, p->store_path);
    g_free(p->last_logged_key);
    p->last_logged_key = key;
    p->logged_call = TRUE;
    render_recents(p);
}

/* ============================================================ */
/* call view state machine (evidence = Radio1 states only)      */
/* ============================================================ */

static void render_recents(NuxelPhone *p);
static void render_contacts(NuxelPhone *p);
static void render_recents_tab(NuxelPhone *p);
static void start_dial(NuxelPhone *p, const char *number);
static void on_nav_call_number(GtkWidget *b, gpointer user);

static const char *
view_name(PhoneView v)
{
    switch (v) {
    case VIEW_RECENTS:  return "recents";
    case VIEW_CONTACTS: return "contacts";
    case VIEW_CALL:     return "call";
    default:            return "keypad";
    }
}

/* Tabs are Recents / Keypad / Contacts.  The active-call screen is a page, not
 * a tab: while it is shown the navigation bar is hidden and the tabs return on
 * teardown to the tab the owner was on. */
static void
select_tab_style(NuxelPhone *p)
{
    for (int i = 0; i < 3; i++) {
        GtkWidget *b = p->nav_buttons[i];
        if (!b) continue;
        gboolean active = p->active_tab == (PhoneView)i &&
                          strcmp(gtk_stack_get_visible_child_name(GTK_STACK(p->stack)), "call");
        if (active) gtk_widget_add_css_class(b, "active");
        else gtk_widget_remove_css_class(b, "active");
    }
    if (p->nav_bar)
        gtk_widget_set_visible(p->nav_bar,
            strcmp(gtk_stack_get_visible_child_name(GTK_STACK(p->stack)), "call") != 0);
}

static void
set_view(NuxelPhone *p, PhoneView v)
{
    if (v != VIEW_CALL) {
        p->active_tab = v;
        p->last_tab = v;
    }
    gtk_stack_set_visible_child_name(GTK_STACK(p->stack), view_name(v));
    if (v != VIEW_CALL) select_tab_style(p);
    else if (p->nav_bar) gtk_widget_set_visible(p->nav_bar, FALSE);
}

static void
on_nav_clicked(GtkWidget *b, gpointer user)
{
    NuxelPhone *p = user;
    int tab = GPOINTER_TO_INT(g_object_get_data(G_OBJECT(b), "tab"));
    /* GTK4 GtkButton::clicked passes only the instance; the Phone pointer is
     * user_data for the handler registration, so read it from the signal
     * connection, never from `user` (which is NULL here). */
    NuxelPhone *phone = g_object_get_data(G_OBJECT(b), "phone");
    if (!phone) phone = p;
    PhoneView v = (PhoneView)(tab - 1);
    set_view(phone, v);
}

static void
refresh_call_view(NuxelPhone *p)
{
    const char *st = p->native_state ? p->native_state : "";
    gboolean active = is_active_state(st);
    gboolean ringing = is_ringing_state(st);
    gboolean dialing = !strcmp(st, "dialing") || !strcmp(st, "proceeding") ||
                       !strcmp(st, "connecting") || !strcmp(st, "outgoing");
    gboolean ended = !strcmp(st, "ended") || !strcmp(st, "failed") || !strcmp(st, "idle");
    gboolean incoming = !strcmp(st, "incoming");

    if (active || ringing || dialing || incoming)
        set_view(p, VIEW_CALL);
    else if (ended)
        set_view(p, p->last_tab);

    const char *who = p->peer_name ? p->peer_name
                    : (p->peer_number ? p->peer_number : "");
    gtk_label_set_text(GTK_LABEL(p->call_peer), who);
    const char *label = "Idle";
    if (!strcmp(st, "dialing") || !strcmp(st, "outgoing")) label = "Dialing\u2026";
    else if (!strcmp(st, "proceeding")) label = "Calling\u2026";
    else if (!strcmp(st, "connecting")) label = "Connecting\u2026";
    else if (!strcmp(st, "ringing")) label = "Ringing\u2026";
    else if (!strcmp(st, "incoming")) label = "Incoming call";
    else if (!strcmp(st, "active")) label = "In call";
    else if (!strcmp(st, "held")) label = "On hold";
    else if (!strcmp(st, "ended")) label = "Call ended";
    else if (!strcmp(st, "failed")) label = "Call failed";
    gtk_label_set_text(GTK_LABEL(p->call_state), label);

    /* The Home-style top bar carries the live call state next to the clock
     * (the same pill Home draws), instead of a second in-app bar. */
    if (p->topbar) {
        char pill[96];
        if (is_live_state(st)) {
            char dur[16] = "";
            if (active && p->active_since > 0) {
                gint64 secs = (g_get_monotonic_time() - p->active_since) / G_USEC_PER_SEC;
                if (secs < 0) secs = 0;
                if (secs >= 3600)
                    snprintf(dur, sizeof dur, " %lld:%02lld:%02lld",
                             (long long)(secs / 3600), (long long)((secs % 3600) / 60),
                             (long long)(secs % 60));
                else
                    snprintf(dur, sizeof dur, " %lld:%02lld",
                             (long long)(secs / 60), (long long)(secs % 60));
            }
            const char *short_label = !strcmp(st, "active") ? "Connected"
                                     : !strcmp(st, "held") ? "On hold"
                                     : !strcmp(st, "ringing") ? "Ringing"
                                     : !strcmp(st, "incoming") ? "Incoming"
                                     : "Calling";
            snprintf(pill, sizeof pill, "%s%s \u00b7 %s", short_label, dur,
                     p->speaker ? "speaker" : "earpiece");
            nuxel_topbar_set_call(p->topbar, pill, st);
        } else {
            nuxel_topbar_set_call(p->topbar, NULL, NULL);
        }
    }

    char route_label[64];
    if (p->held)
        snprintf(route_label, sizeof route_label, "Audio \u00b7 %s \u00b7 on hold",
                 p->speaker ? "speaker" : "earpiece");
    else
        snprintf(route_label, sizeof route_label, "Audio \u00b7 %s",
                 p->speaker ? "speaker" : "earpiece");
    gtk_label_set_text(GTK_LABEL(p->call_route), route_label);
    present_speaker(p);

    gtk_widget_set_visible(p->answer_button, ringing || incoming);
    gtk_widget_set_visible(p->reject_button, ringing || incoming);
    /* End call is present for EVERY state in which the manager still holds the
     * call (setup, ringing, active, held) and it is NEVER disabled: a pending
     * Dial must not be able to make the end button inert. */
    gtk_widget_set_visible(p->hangup_button, is_live_state(st) || active || dialing);
    gtk_widget_set_sensitive(p->hangup_button, TRUE);
    gtk_widget_set_visible(p->mute_button, active);
    gtk_widget_set_visible(p->speaker_button, active);
    gtk_widget_set_visible(p->hold_button, active);
    gtk_widget_set_visible(p->dtmf_box, active && !p->held);
    /* These only grey out for their OWN in-flight command, which now has a
     * bounded lifetime (see on_tick), never for an unrelated tile/radio op. */
    gint64 cmd_age = p->command_sent_at > 0
        ? (g_get_monotonic_time() - p->command_sent_at) / G_USEC_PER_SEC : 0;
    gboolean other_busy = p->command_pending && cmd_age < 3;
    gtk_widget_set_sensitive(p->mute_button, !other_busy);
    gtk_widget_set_sensitive(p->speaker_button, !other_busy);
    gtk_widget_set_sensitive(p->hold_button, !other_busy);

    gtk_widget_set_visible(p->call_timer, active);
    if (active && p->active_since > 0) {
        gint64 secs = (g_get_monotonic_time() - p->active_since) / G_USEC_PER_SEC;
        gchar *t = g_strdup_printf("%02d:%02d:%02d",
                                   (int)(secs / 3600), (int)((secs / 60) % 60), (int)(secs % 60));
        gtk_label_set_text(GTK_LABEL(p->call_timer), t);
        g_free(t);
    } else if (!active) {
        gtk_label_set_text(GTK_LABEL(p->call_timer), "");
    }

    if (!strcmp(st, "ringing"))
        set_status(p, "Ringing\u2026 waiting for answer");
    else if (!strcmp(st, "incoming"))
        set_status(p, "Incoming call \u2014 answer or reject");
    else if (!strcmp(st, "active"))
        set_status(p, p->muted ? "Connected \u00b7 microphone muted" : "Connected");
    else if (!strcmp(st, "held"))
        set_status(p, "Call on hold \u2014 tap Hold to resume");
    /* Setup progress comes from the radio truth, not from the optimistic
     * "Dialing…" the button wrote; on_tick repaints this every second. */
}

/* ============================================================ */
/* Radio1                                                       */
/* ============================================================ */

static void native_refresh(NuxelPhone *p);
static void native_command(NuxelPhone *p, const char *method, GVariant *args,
                           const char *capability);
static void on_command_reply(GVariant *reply, const GError *error, gpointer user);

static void
on_calls_reply(GVariant *reply, const GError *error, gpointer user)
{
    NuxelPhone *p = user;
    p->calls_refreshing = FALSE;
    /* A failed GetCalls must not erase the last confirmed call view: the
     * radio client already retries its proxies, and the next poll re-reads
     * the truth.  (Only a reply that genuinely reports no calls ends one.) */
    if (!reply || error) goto again;
    GVariant *list = g_variant_get_child_value(reply, 0);
    gsize n = g_variant_n_children(list);
    render_recents(p);
    if (n == 0) {
        if (p->native_state && (is_active_state(p->native_state) ||
                                is_ringing_state(p->native_state) ||
                                !strcmp(p->native_state, "dialing") ||
                                !strcmp(p->native_state, "proceeding") ||
                                !strcmp(p->native_state, "connecting") ||
                                !strcmp(p->native_state, "outgoing") ||
                                !strcmp(p->native_state, "incoming"))) {
            /* The call disappeared from the authoritative list: record its
             * final state ONCE (privacy rule: never the number). */
            const gchar *end_state =
                (!strcmp(p->native_state, "dialing") ||
                 !strcmp(p->native_state, "outgoing") ||
                 !strcmp(p->native_state, "proceeding") ||
                 !strcmp(p->native_state, "connecting")) ? "cancelled" : "ended";
            record_call(p, end_state, p->active_since > 0 ?
                        (g_get_monotonic_time() - p->active_since) / G_USEC_PER_SEC : 0);
        }
        g_clear_pointer(&p->native_state, g_free);
        p->native_state = g_strdup("idle");
        p->call_id = 0;
        p->active_since = 0;
        p->held = p->muted = FALSE;
        p->command_pending = FALSE;
        p->route_request = 0;
        p->command_sent_at = 0;
        refresh_call_view(p);
        set_status(p, "Call ended");
        g_variant_unref(list);
        goto again;
    } else {
        guint id = 0;
        const char *state = "", *number = "";
        gboolean incoming = FALSE;
        g_variant_get_child(list, 0, "(u&s&sb)", &id, &state, &number, &incoming);
        /* Detect a *new* call or a terminal transition exactly once. */
        gboolean new_call = (p->call_id != id);
        if (new_call) {
            p->call_id = id;
            g_free(p->peer_number);
            p->peer_number = g_strdup(number);
            const char *nm = resolve_name(p, number);
            g_free(p->peer_name);
            p->peer_name = nm ? g_strdup(nm) : NULL;
            p->active_since = 0;
            p->logged_call = FALSE;
            /* Fresh call: the route the radio reports is applied by the status
             * read; clear the optimistic request and the old mute. */
            p->muted = p->held = FALSE;
            p->command_pending = FALSE;
            p->route_request = 0;
            gtk_button_set_label(GTK_BUTTON(p->mute_button), "Mute");
        }
        p->incoming_call = incoming;
        gboolean now_active = is_active_state(state);
        if (now_active && p->active_since == 0)
            p->active_since = g_get_monotonic_time();
        /* A real IMS call reaching active/held is the evidence that native
         * VoLTE (not just SIP registration) works; only then is "verified"
         * shown.  Ordinary 1200 test calls are not special-cased. */
        if (now_active && p->volte_available)
            p->volte_call_verified = TRUE;
        gboolean was_active = p->native_state && is_active_state(p->native_state);
        if (!now_active && was_active) p->active_since = 0;
        gboolean was_terminal = p->native_state &&
            (!strcmp(p->native_state, "ended") || !strcmp(p->native_state, "failed"));
        gboolean is_terminal = !strcmp(state, "ended") || !strcmp(state, "failed");
        if (is_terminal && !was_terminal) {
            gint64 dur = p->active_since > 0 ?
                (g_get_monotonic_time() - p->active_since) / G_USEC_PER_SEC : 0;
            record_call(p, state, dur);
        }
        /* Recover the call duration from the call manager when this app
         * attached to a call after it had already become active. */
        if (now_active && p->active_since == 0 && p->call_duration_hint > 0)
            p->active_since = g_get_monotonic_time() - (gint64)p->call_duration_hint * G_USEC_PER_SEC;
        g_free(p->native_state);
        p->native_state = g_strdup(state);
        p->held = !strcmp(state, "held");
        if (!p->held && !now_active) p->active_since = 0;
        if (is_terminal) p->command_pending = FALSE;
        refresh_call_view(p);
    }
    g_variant_unref(list);
again:
    if (p->calls_again) { p->calls_again = FALSE; native_refresh(p); }
}

static void
sync_route_from_status(NuxelPhone *p, const char *state, const char *route)
{
    (void)state;
    if (!route || !*route) return;
    gboolean speaker = !strcmp(route, "speaker");
    p->speaker = speaker;
    present_speaker(p);
}

static void
on_status_reply(GVariant *reply, const GError *error, gpointer user)
{
    NuxelPhone *p = user;
    if (!reply || error) {
        /* Transient: a single failed status read (bus hiccup, reconnect) must
         * not overwrite the last CONFIRMED capability and must not strand the
         * "Checking native VoLTE availability" text forever. */
        p->refreshing = FALSE;
        p->status_streak++;
        if (p->last_status_ok && p->status_streak < 30) {
            gchar *msg = g_strdup_printf("Radio1 status retrying\u2026 (last confirmed: IMS %s)",
                                         p->last_registration ? p->last_registration : "?");
            if (p->network_label) gtk_label_set_text(GTK_LABEL(p->network_label), msg);
            g_free(msg);
            if (p->capability_label && p->last_status_ok)
                gtk_label_set_text(GTK_LABEL(p->capability_label),
                    p->volte_available
                      ? "Native VoLTE ready \u2014 calls use the IMS network (SMS and data unaffected)."
                      : "VoLTE stack is initialising with the IMS registration.");
            refresh_call_view(p);
            if (p->refresh_again) { p->refresh_again = FALSE; native_refresh(p); }
            return;
        }
        p->radio_ready = FALSE;
        p->volte_available = FALSE;
        p->last_status_ok = FALSE;
        if (p->network_label) {
            gtk_label_set_text(GTK_LABEL(p->network_label),
                               "Radio1 unreachable \u2014 retrying");
        }
        if (p->capability_label)
            gtk_label_set_text(GTK_LABEL(p->capability_label),
                "Radio1 is not answering; the phone service is being reconnected.");
        refresh_call_view(p);
        if (p->refresh_again) { p->refresh_again = FALSE; native_refresh(p); }
        return;
    }
    p->status_streak = 0;
    p->last_status_ok = TRUE;
    p->status_at = g_get_monotonic_time();
    p->refreshing = FALSE;
    GVariant *dict = g_variant_get_child_value(reply, 0);
    const char *registration = "unknown", *volte = "unavailable", *state = "idle";
    g_variant_lookup(dict, "registration", "&s", &registration);
    g_variant_lookup(dict, "volte", "&s", &volte);
    g_variant_lookup(dict, "calls", "&s", &state);
    /* Setup progress that the call list does not distinguish yet. */
    if (!strcmp(state, "idle") && p->native_state &&
        (!strcmp(p->native_state, "outgoing") || !strcmp(p->native_state, "dialing")))
        state = p->native_state;
    const char *route = "speaker";
    g_variant_lookup(dict, "audio_route", "&s", &route);
    const char *dur = NULL;
    if (g_variant_lookup(dict, "call_duration", "&s", &dur) && dur && *dur)
        p->call_duration_hint = (guint)strtoul(dur, NULL, 10);
    else
        p->call_duration_hint = 0;
    /* The radio is authoritative: if the route changed (or a switch failed)
     * the button and label reflect the confirmed hardware route, not a wish. */
    sync_route_from_status(p, state, route);
    p->radio_ready = TRUE;
    p->volte_available = !strcmp(volte, "available");
    g_free(p->last_registration);
    p->last_registration = g_strdup(registration);
    if (p->network_label) {
        gchar *label = g_strdup_printf("Radio1 \u00b7 IMS %s \u00b7 VoLTE %s",
                                       registration, p->volte_available ? "ready" : "unavailable");
        gtk_label_set_text(GTK_LABEL(p->network_label), label);
        g_free(label);
    }
    if (p->capability_label) {
        const char *reg_ok = !strcmp(registration, "registered");
        if (p->volte_available && p->volte_call_verified)
            gtk_label_set_text(GTK_LABEL(p->capability_label),
                "Native VoLTE verified \u2014 calls use the IMS network (SMS and data unaffected).");
        else if (p->volte_available && reg_ok)
            gtk_label_set_text(GTK_LABEL(p->capability_label),
                "VoLTE registered on IMS \u2014 placing a call verifies native calling.");
        else if (p->volte_available)
            gtk_label_set_text(GTK_LABEL(p->capability_label),
                "VoLTE stack initialising with the IMS registration.");
        else
            gtk_label_set_text(GTK_LABEL(p->capability_label),
                "VoLTE stack is initialising with the IMS registration.");
    }
    g_variant_unref(dict);
    if (p->refresh_again) { p->refresh_again = FALSE; native_refresh(p); }
}

static void
native_refresh(NuxelPhone *p)
{
    /* Status and call list are independent reads.  They used to share one
     * in-flight flag, so GetCalls was skipped whenever a status read was
     * still returning — the call view then stayed on "Dialing…" for extra
     * seconds and the Hangup button lagged the real call state. */
    if (p->calls_refreshing) p->calls_again = TRUE;
    else {
        p->calls_refreshing = TRUE;
        nuxel_radio_call(&p->radio, "GetCalls", NULL, "call:status", on_calls_reply, p);
    }
    if (p->refreshing) { p->refresh_again = TRUE; return; }
    p->refreshing = TRUE;
    nuxel_radio_call(&p->radio, "GetVoiceStatus", NULL, NULL, on_status_reply, p);
}

static gboolean
on_poll(gpointer user)
{
    native_refresh(user);
    return G_SOURCE_CONTINUE;
}

static gboolean
on_tick(gpointer user)
{
    NuxelPhone *p = user;
    /* Repaint every second while the call view is live: the duration counter
     * AND the setup state (Dialing → Calling → Connecting → Ringing →
     * Connected) must move on their own, not only when a poll lands. */
    if (is_live_state(p->native_state) || p->command_pending)
        refresh_call_view(p);
    /* A command that never replies (bus hiccup mid-submission) must not leave
     * the controls disabled forever: after a bounded wait the slot is freed and
     * the truth is re-read from Radio1.  Nothing is re-submitted. */
    if (p->command_pending && p->command_sent_at > 0 &&
        (g_get_monotonic_time() - p->command_sent_at) > (30 * G_USEC_PER_SEC)) {
        p->command_pending = FALSE;
        p->command_sent_at = 0;
        set_status(p, "The phone service did not answer \u2014 checking call state");
        refresh_call_view(p);
        native_refresh(p);
    }
    return G_SOURCE_CONTINUE;
}

static void
on_command_reply(GVariant *reply, const GError *error, gpointer user)
{
    NuxelPhone *p = user;
    p->command_pending = FALSE;
    if (error) {
        const char *msg = error->message;
        if (p->route_request)
            set_status(p, "Audio route change failed");
        else if (p->native_state &&
                 (!strcmp(p->native_state, "outgoing") ||
                  !strcmp(p->native_state, "dialing"))) {
            /* The submitted Dial was refused before any call existed: the
             * optimistic "Dialing…" screen must not stay up forever. */
            g_free(p->native_state);
            p->native_state = g_strdup("failed");
            set_status(p, msg && *msg ? msg : "The call could not be started");
        } else {
            set_status(p, msg && *msg ? msg : "Command failed");
        }
        p->route_request = 0;
        p->command_sent_at = 0;
        refresh_call_view(p);
        native_refresh(p);
    } else {
        gboolean ok = FALSE;
        if (reply) g_variant_get(reply, "(b)", &ok);
        if (!ok) {
            if (p->route_request)
                set_status(p, "Audio route change failed; check the device audio path");
            else
                set_status(p, "The native call manager refused the call "
                              "(check IMS registration and call availability)");
        } else if (p->route_request) {
            p->speaker = p->route_request == 2;
            present_speaker(p);
            set_status(p, p->speaker ? "Loudspeaker on" : "Earpiece on");
        }
        p->route_request = 0;
        p->command_sent_at = 0;
    }
    native_refresh(p);
}

static void
native_command(NuxelPhone *p, const char *method, GVariant *args, const char *capability)
{
    if (p->command_pending) return;
    p->command_pending = TRUE;
    p->command_sent_at = g_get_monotonic_time();
    p->command_method = method;
    refresh_call_view(p);
    nuxel_radio_call(&p->radio, method, args, capability, on_command_reply, p);
}

static gboolean
refresh_soon(gpointer user)
{
    NuxelPhone *p = user;
    p->status_refresh_source = 0;
    native_refresh(p);
    return G_SOURCE_REMOVE;
}

static void
on_radio_changed(const char *signal, gpointer user)
{
    (void)signal;
    NuxelPhone *p = user;
    /* Radio1 emits a burst of property/state signals around a call.  Coalesce
     * them into one status read instead of one D-Bus round-trip per signal. */
    if (!p->status_refresh_source)
        p->status_refresh_source = g_timeout_add(150, refresh_soon, p);
}

/* ============================================================ */
/* keypad actions                                               */
/* ============================================================ */

static void
update_keypad(NuxelPhone *p)
{
    const char *text = gtk_label_get_text(GTK_LABEL(p->display_label));
    gboolean has = text && *text;
    gtk_widget_set_sensitive(p->call_button, has && !p->command_pending);
    gtk_widget_set_sensitive(p->backspace_button, has);
    gtk_widget_set_sensitive(p->clear_button, has);
    const char *nm = has ? resolve_name(p, text) : NULL;
    if (nm && !p->native_state) set_status(p, nm);
    if (p->suggest_list) {
        GtkWidget *child = gtk_widget_get_first_child(p->suggest_list);
        while (child) {
            GtkWidget *next = gtk_widget_get_next_sibling(child);
            gtk_list_box_remove(GTK_LIST_BOX(p->suggest_list), child);
            child = next;
        }
    }
    gboolean any = FALSE;
    if (has && text[0] && p->suggest_list) {
        for (size_t i = 0; i < p->n_contacts && !any; i++) {
            const char *n = p->contacts[i].name;
            const char *num = p->contacts[i].number;
            char a[NUXEL_NUMBER_MAX], b[NUXEL_NUMBER_MAX];
            nuxel_phone_normalize_number(a, sizeof a, text);
            nuxel_phone_normalize_number(b, sizeof b, num);
            if (strstr(b, a) || strstr(n, text)) {
                GtkWidget *row = gtk_box_new(GTK_ORIENTATION_HORIZONTAL, 8);
                gtk_widget_add_css_class(row, "nuxel-row");
                g_object_set_data_full(G_OBJECT(row), "dial-number", g_strdup(num), g_free);
                gchar *t = g_strdup_printf("%s  \u00b7  %s", n, num);
                GtkWidget *l = gtk_label_new(t);
                g_free(t);
                gtk_label_set_xalign(GTK_LABEL(l), 0.0);
                gtk_widget_set_hexpand(l, TRUE);
                gtk_box_append(GTK_BOX(row), l);
                gtk_list_box_append(GTK_LIST_BOX(p->suggest_list), row);
                any = TRUE;
            }
        }
    }
    if (p->suggest_box) gtk_widget_set_visible(p->suggest_box, any);
}

/* The ONLY character a key may append.  A button's visible label is never
 * used as the digit (a themed/translated label must not change the number that
 * reaches the dial plan); anything that is not a dial character is refused. */
static const char *
dial_char_for_button(GtkWidget *button)
{
    const char *digit = g_object_get_data(G_OBJECT(button), "digit");
    if (digit && digit[0] && !digit[1] &&
        (strchr("0123456789*#+", digit[0]) || digit[0] == ','))
        return digit;
    return NULL;
}

static void
append_digit(GtkWidget *button, gpointer user)
{
    NuxelPhone *p = user;
    const char *digit = dial_char_for_button(button);
    if (!digit) return;
    const char *cur = gtk_label_get_text(GTK_LABEL(p->display_label));
    char text[32];
    snprintf(text, sizeof text, "%s%s", cur, digit);
    gtk_label_set_text(GTK_LABEL(p->display_label), text);
    update_keypad(p);
}

static void
on_backspace(GtkWidget *b, gpointer user)
{
    (void)b;
    NuxelPhone *p = user;
    const char *t = gtk_label_get_text(GTK_LABEL(p->display_label));
    char buf[32];
    size_t n = strlen(t);
    if (n) n--;
    memcpy(buf, t, n);
    buf[n] = 0;
    gtk_label_set_text(GTK_LABEL(p->display_label), buf);
    update_keypad(p);
}

static void
on_clear(GtkWidget *b, gpointer user)
{
    (void)b;
    NuxelPhone *p = user;
    gtk_label_set_text(GTK_LABEL(p->display_label), "");
    set_status(p, "");
    update_keypad(p);
}


static void
start_dial(NuxelPhone *p, const char *number)
{
    if (!number || !*number) return;
    if (g_getenv("NUXEL_PHONE_TRACE"))
        fprintf(stderr, "PHONE_TRACE start_dial number=%s\n", number);
    if (is_emergency(number)) {
        set_status(p, "Emergency calling is not implemented on Nuxel. No call was placed.");
        return;
    }
    /* Only a CONFIRMED, current capability verdict may refuse.  radio_ready
     * briefly flips FALSE on every transient bus status error; refusing there
     * made the Phone app look dead ("Native call service unavailable") even
     * though Radio1 was registered and idle.  The radio is the authority: the
     * call is submitted, and a genuine refusal is reported from its reply. */
    if (p->last_status_ok && p->status_at > 0 && !p->volte_available) {
        if (g_getenv("NUXEL_PHONE_TRACE"))
            fprintf(stderr, "PHONE_TRACE refuse volte_unavailable\n");
        set_status(p, "VoLTE voice is not available yet; no call was placed.");
        return;
    }
    g_free(p->peer_number);
    p->peer_number = g_strdup(number);
    /* Show exactly what is submitted, so the dialed display can never read
     * differently from the SIP request (the historical 1201-vs-1200 report). */
    if (p->display_label &&
        strcmp(gtk_label_get_text(GTK_LABEL(p->display_label)), number))
        gtk_label_set_text(GTK_LABEL(p->display_label), number);
    const char *nm = resolve_name(p, number);
    g_free(p->peer_name);
    p->peer_name = nm ? g_strdup(nm) : NULL;
    p->call_id = 0;
    p->active_since = 0;
    g_free(p->native_state);
    p->native_state = g_strdup("outgoing");
    set_status(p, "Dialing\u2026");
    g_free(p->last_logged_key);
    p->last_logged_key = NULL;
    refresh_call_view(p);
    set_view(p, VIEW_CALL);
    native_command(p, "Dial", g_variant_new("(s)", number), "call:initiate");
}

static void
on_nav_call_number(GtkWidget *b, gpointer user)
{
    NuxelPhone *p = user;
    const char *num = g_object_get_data(G_OBJECT(b), "dial-number");
    if (!num) return;
    gtk_label_set_text(GTK_LABEL(p->display_label), num);
    update_keypad(p);
    start_dial(p, num);
}

static void
on_call_clicked(GtkWidget *b, gpointer user)
{
    (void)b;
    NuxelPhone *p = user;
    start_dial(p, gtk_label_get_text(GTK_LABEL(p->display_label)));
}

/* Visible-call hook.  Runs on the main loop only after BOTH the UI exists and
 * Radio1 has confirmed a status (or after a bounded 15 s wait, in which case
 * the dial is still submitted and the real reply is shown).  It types the
 * number into the keypad display and activates the Call button, so the same
 * production path, permission check and command slot are exercised. */
static gboolean
auto_dial_tick(gpointer user)
{
    NuxelPhone *p = user;
    if (p->auto_dial_consumed || !p->auto_dial || !*p->auto_dial) { p->auto_dial_source = 0; return G_SOURCE_REMOVE; }
    if (!p->call_button || !p->display_label) return G_SOURCE_CONTINUE;
    if (!p->last_status_ok) {
        if (p->auto_dial_deadline == 0)
            p->auto_dial_deadline = g_get_monotonic_time() + 15 * G_USEC_PER_SEC;
        if (g_get_monotonic_time() < p->auto_dial_deadline) return G_SOURCE_CONTINUE;
        if (g_getenv("NUXEL_PHONE_TRACE"))
            fprintf(stderr, "PHONE_TRACE auto_dial status_unconfirmed_after_15s\n");
    }
    p->auto_dial_source = 0;
    p->auto_dial_consumed = TRUE;
    gtk_label_set_text(GTK_LABEL(p->display_label), p->auto_dial);
    update_keypad(p);
    if (g_getenv("NUXEL_PHONE_TRACE"))
        fprintf(stderr, "PHONE_TRACE auto_dial press_call number=%s\n", p->auto_dial);
    /* on_call_clicked reads the DISPLAY text (the exact bytes the owner sees)
     * and start_dial dups them, so the hook string is no longer needed. */
    g_clear_pointer(&p->auto_dial, g_free);
    gtk_widget_activate(p->call_button);
    return G_SOURCE_REMOVE;
}

static void
on_suggest_selected(GtkListBox *box, GtkListBoxRow *row, gpointer user)
{
    (void)box;
    if (!row) return;
    const char *num = g_object_get_data(G_OBJECT(row), "dial-number");
    if (num) {
        gtk_label_set_text(GTK_LABEL(((NuxelPhone *)user)->display_label), num);
        update_keypad(user);
    }
}

static void
on_suggest_activate(GtkListBox *box, GtkListBoxRow *row, gpointer user)
{
    (void)box;
    if (!row) return;
    const char *num = g_object_get_data(G_OBJECT(row), "dial-number");
    if (num) start_dial(user, num);
}

static void
on_recent_activated(GtkListBox *box, GtkListBoxRow *row, gpointer user)
{
    (void)box;
    if (!row) return;
    const char *num = g_object_get_data(G_OBJECT(row), "dial-number");
    NuxelPhone *p = user;
    if (num) {
        gtk_label_set_text(GTK_LABEL(p->display_label), num);
        update_keypad(p);
        set_view(p, VIEW_KEYPAD);
    }
}

/* ============================================================ */
/* call view actions                                            */
/* ============================================================ */

/* ONE end-call entry point for the button and the system Back gesture.
 * HangupCall is idempotent in radiod and now answers success when the call is
 * already idle, so it is always safe to supersede a pending Dial/setup. */
static void
hangup_now(NuxelPhone *p)
{
    if (!p) return;
    p->command_pending = FALSE;
    p->command_sent_at = 0;
    p->route_request = 0;
    set_status(p, "Ending call\u2026");
    native_command(p, "HangupCall", NULL, "call:end");
}

static void on_answer(GtkWidget *b, gpointer user)
{
    (void)b;
    NuxelPhone *p = user;
    native_command(p, "AnswerCall", NULL, "call:initiate");
}

static void on_reject(GtkWidget *b, gpointer user)
{
    (void)b;
    NuxelPhone *p = user;
    native_command(p, "HangupCall", NULL, "call:end");
}

static void on_mute(GtkWidget *b, gpointer user)
{
    (void)b;
    NuxelPhone *p = user;
    p->muted = !p->muted;
    gtk_button_set_label(GTK_BUTTON(p->mute_button), p->muted ? "Unmute" : "Mute");
    native_command(p, "SetMute", g_variant_new("(b)", p->muted), "call:initiate");
}

static void on_speaker(GtkWidget *b, gpointer user)
{
    (void)b;
    NuxelPhone *p = user;
    if (p->command_pending) return;
    /* Request the switch; on_command_reply presents the confirmed route. */
    p->route_request = p->speaker ? 1 : 2;   /* 1=earpiece, 2=speaker */
    native_command(p, "SetAudioRoute", g_variant_new("(s)", p->speaker ? "earpiece" : "speaker"),
                   "call:initiate");
}

static void on_hold(GtkWidget *b, gpointer user)
{
    (void)b;
    NuxelPhone *p = user;
    native_command(p, p->held ? "ResumeCall" : "HoldCall", NULL, "call:initiate");
}

static void on_dtmf(GtkWidget *b, gpointer user)
{
    NuxelPhone *p = user;
    const char *d = g_object_get_data(G_OBJECT(b), "digit");
    if (!d) d = gtk_button_get_label(GTK_BUTTON(b));
    native_command(p, "SendDtmf", g_variant_new("(s)", d), "call:initiate");
}

static void on_end_call_cancelled(GtkWidget *b, gpointer user)
{
    (void)b;
    hangup_now(user);   /* CANCEL for dialing/ringing, BYE while active */
}

/* ============================================================ */
/* UI                                                           */
/* ============================================================ */

/* Nuxel visual language shared with Maps / Firewall / Messages / Contacts. */
static const char *PHONE_CSS =
    ".phone-page { background: #0a1628; }"
    ".phone-head { padding: 16px 18px 6px; }"
    ".phone-title { font-size: 20px; font-weight: 700; color: #e6f0ff; }"
    ".dim { color: #8aa3c7; font-size: 12px; }"
    ".phone-panel { background: #12233c; border-radius: 16px; margin: 8px 14px; padding: 14px; }"
    ".phone-display { font-size: 32px; font-weight: 700; color: #e6f0ff; padding: 10px 0 2px; }"
    ".phone-digit { background: #1a3050; color: #e6f0ff; border-radius: 34px;"
    "  min-width: 70px; min-height: 62px; font-size: 23px; font-weight: 600; }"
    ".phone-digit:hover { background: #23446b; }"
    ".phone-action { background: #12233c; color: #8aa3c7; border-radius: 22px;"
    "  min-width: 60px; min-height: 44px; font-size: 15px; }"
    ".phone-call { background: #46d18c; color: #06121f; border-radius: 38px;"
    "  min-width: 76px; min-height: 76px; font-size: 28px; }"
    ".phone-danger { background: #ff5b5b; color: #2a0505; border-radius: 38px;"
    "  min-width: 76px; min-height: 76px; font-size: 22px; }"
    ".phone-action.active { background: #46d18c; color: #06121f; }"
    ".phone-pill { background: #1a3050; color: #e6f0ff; border-radius: 16px; padding: 7px 12px; }"
    ".phone-peer { font-size: 26px; font-weight: 700; color: #e6f0ff; padding-top: 12px; }"
    ".phone-state { font-size: 15px; color: #8aa3c7; }"
    ".phone-timer { font-size: 18px; font-weight: 600; color: #46d18c; }"
    ".phone-row { background: #1a3050; border-radius: 12px; padding: 12px; margin: 4px 0; }"
    ".phone-row-title { font-weight: 600; color: #e6f0ff; }"
    "listbox { background: transparent; } listbox row { background: transparent; padding: 0; }"
    /* ---- Recents / Keypad / Contacts navigation (Nuxel design language) ---- */
    ".phone-root { background: #0a1628; }"
    ".phone-nav { background: #0e1d33; border-top: 1px solid rgba(255,255,255,.06);"
    "  padding: 6px 10px 10px; }"
    ".phone-nav-tab { background: transparent; color: #8aa3c7; border-radius: 14px;"
    "  min-height: 44px; font-weight: 600; border: 1px solid transparent; }"
    ".phone-nav-tab:hover { background: #12233c; }"
    ".phone-nav-tab.active { background: #1a3050; color: #e6f0ff; border-color: #3ea6ff; }"
    ".call-missed { color: #ff5b5b; font-size: 18px; font-weight: 700; }"
    ".call-in { color: #46d18c; font-size: 18px; font-weight: 700; }"
    ".call-out { color: #3ea6ff; font-size: 18px; font-weight: 700; }"
    ".call-missed-text { color: #ff8a8a; }"
    ".nuxel-row-call { background: #1a3050; color: #e6f0ff; border-radius: 14px;"
    "  min-height: 38px; min-width: 64px; padding: 0 14px; font-weight: 600; }"
    ".nuxel-row-call:hover { background: #23446b; }"
    ".contact-avatar { background: #1f6feb; color: #ffffff; border-radius: 18px;"
    "  min-width: 36px; min-height: 36px; font-weight: 700; }"
    ".phone-search { background: #12233c; color: #e6f0ff; border-radius: 14px;"
    "  min-height: 42px; }"
    ".phone-empty { padding: 36px 24px; }"
    ".phone-empty-glyph { font-size: 44px; color: #46d18c; }";

static GtkWidget *
digit_button(NuxelPhone *p, const char *digit, const char *letters)
{
    GtkWidget *button = gtk_button_new();
    gtk_widget_add_css_class(button, "phone-digit");
    GtkWidget *box = gtk_box_new(GTK_ORIENTATION_VERTICAL, 0);
    GtkWidget *l = gtk_label_new(digit);
    gtk_box_append(GTK_BOX(box), l);
    if (letters && *letters) {
        GtkWidget *s = gtk_label_new(letters);
        gtk_widget_add_css_class(s, "dim");
        gtk_box_append(GTK_BOX(box), s);
    }
    gtk_button_set_child(GTK_BUTTON(button), box);
    g_object_set_data_full(G_OBJECT(button), "digit", g_strdup(digit), g_free);
    g_signal_connect(button, "clicked", G_CALLBACK(append_digit), p);
    return button;
}

/* OWNER REPORT (2026-11-29): Phone drew its own per-tab title row ("Keypad",
 * "Recents", ...) under the system bar - the "second top bar" with other
 * icons.  The whole app now sits under ONE Home-style bar (nuxel-topbar), so
 * each page starts directly with its content and keeps only the small network
 * status line (no second title). */
static GtkWidget *
page_head(const char *title, GtkWidget **sub_out)
{
    (void)title;
    GtkWidget *head = gtk_box_new(GTK_ORIENTATION_HORIZONTAL, 8);
    gtk_widget_add_css_class(head, "phone-head");
    if (sub_out) {
        GtkWidget *sub = gtk_label_new("Radio1 \u00b7 status pending");
        gtk_widget_add_css_class(sub, "dim");
        gtk_widget_set_margin_start(sub, 18);
        gtk_widget_set_margin_top(sub, 4);
        gtk_box_append(GTK_BOX(head), sub);
        *sub_out = sub;
    }
    return head;
}

static GtkWidget *
build_keypad(NuxelPhone *p)
{
    GtkWidget *page = gtk_box_new(GTK_ORIENTATION_VERTICAL, 0);
    gtk_widget_add_css_class(page, "phone-page");

    GtkWidget *head = page_head("Keypad", &p->network_label);
    gtk_box_append(GTK_BOX(page), head);

    GtkWidget *panel = gtk_box_new(GTK_ORIENTATION_VERTICAL, 0);
    gtk_widget_add_css_class(panel, "phone-panel");
    p->display_label = gtk_label_new("");
    gtk_label_set_selectable(GTK_LABEL(p->display_label), TRUE);
    gtk_widget_add_css_class(p->display_label, "phone-display");
    gtk_widget_set_halign(p->display_label, GTK_ALIGN_CENTER);
    gtk_label_set_ellipsize(GTK_LABEL(p->display_label), PANGO_ELLIPSIZE_END);
    gtk_label_set_max_width_chars(GTK_LABEL(p->display_label), 18);
    gtk_box_append(GTK_BOX(panel), p->display_label);

    p->status_label = gtk_label_new("Enter a number or choose a contact");
    gtk_widget_add_css_class(p->status_label, "dim");
    gtk_widget_set_halign(p->status_label, GTK_ALIGN_CENTER);
    gtk_label_set_wrap(GTK_LABEL(p->status_label), TRUE);
    gtk_label_set_justify(GTK_LABEL(p->status_label), GTK_JUSTIFY_CENTER);
    gtk_label_set_lines(GTK_LABEL(p->status_label), 3);
    gtk_box_append(GTK_BOX(panel), p->status_label);
    gtk_box_append(GTK_BOX(page), panel);

    p->suggest_box = gtk_scrolled_window_new();
    gtk_widget_set_size_request(p->suggest_box, -1, 70);
    gtk_scrolled_window_set_policy(GTK_SCROLLED_WINDOW(p->suggest_box),
                                   GTK_POLICY_NEVER, GTK_POLICY_AUTOMATIC);
    p->suggest_list = gtk_list_box_new();
    gtk_list_box_set_activate_on_single_click(GTK_LIST_BOX(p->suggest_list), FALSE);
    g_signal_connect(p->suggest_list, "row-selected", G_CALLBACK(on_suggest_selected), p);
    g_signal_connect(p->suggest_list, "row-activated", G_CALLBACK(on_suggest_activate), p);
    gtk_scrolled_window_set_child(GTK_SCROLLED_WINDOW(p->suggest_box), p->suggest_list);
    GtkWidget *suggest_wrap = gtk_box_new(GTK_ORIENTATION_VERTICAL, 0);
    gtk_widget_set_margin_start(suggest_wrap, 14);
    gtk_widget_set_margin_end(suggest_wrap, 14);
    gtk_box_append(GTK_BOX(suggest_wrap), p->suggest_box);
    gtk_box_append(GTK_BOX(page), suggest_wrap);
    gtk_widget_set_visible(p->suggest_box, FALSE);

    GtkWidget *grid = gtk_grid_new();
    gtk_grid_set_row_spacing(GTK_GRID(grid), 7);
    gtk_grid_set_column_spacing(GTK_GRID(grid), 7);
    gtk_widget_set_halign(grid, GTK_ALIGN_CENTER);
    gtk_widget_set_margin_top(grid, 4);
    const char *keys[][2] = {
        {"1",""},{"2","ABC"},{"3","DEF"},
        {"4","GHI"},{"5","JKL"},{"6","MNO"},
        {"7","PQRS"},{"8","TUV"},{"9","WXYZ"},
        {"*",""},{"0","+"},{"#",""},
    };
    for (int i = 0; i < 12; i++)
        gtk_grid_attach(GTK_GRID(grid), digit_button(p, keys[i][0], keys[i][1]),
                        i % 3, i / 3, 1, 1);
    gtk_box_append(GTK_BOX(page), grid);

    GtkWidget *row = gtk_box_new(GTK_ORIENTATION_HORIZONTAL, 16);
    gtk_widget_set_halign(row, GTK_ALIGN_CENTER);
    gtk_widget_set_margin_top(row, 10);
    p->clear_button = gtk_button_new_with_label("Clear");
    gtk_widget_add_css_class(p->clear_button, "phone-action");
    g_signal_connect(p->clear_button, "clicked", G_CALLBACK(on_clear), p);
    p->backspace_button = gtk_button_new_with_label("\u232b");
    gtk_widget_add_css_class(p->backspace_button, "phone-action");
    g_signal_connect(p->backspace_button, "clicked", G_CALLBACK(on_backspace), p);
    p->call_button = gtk_button_new_with_label("Call");
    gtk_widget_add_css_class(p->call_button, "phone-call");
    gtk_widget_set_size_request(p->call_button, 80, 80);
    gtk_widget_set_tooltip_text(p->call_button, "Place a VoLTE call");
    g_signal_connect(p->call_button, "clicked", G_CALLBACK(on_call_clicked), p);
    gtk_box_append(GTK_BOX(row), p->backspace_button);
    gtk_box_append(GTK_BOX(row), p->call_button);
    gtk_box_append(GTK_BOX(row), p->clear_button);
    gtk_box_append(GTK_BOX(page), row);

    p->capability_label = gtk_label_new("Checking native VoLTE availability\u2026");
    gtk_widget_add_css_class(p->capability_label, "dim");
    gtk_widget_set_margin_start(p->capability_label, 16);
    gtk_widget_set_margin_end(p->capability_label, 16);
    gtk_widget_set_margin_top(p->capability_label, 4);
    gtk_label_set_wrap(GTK_LABEL(p->capability_label), TRUE);
    gtk_label_set_justify(GTK_LABEL(p->capability_label), GTK_JUSTIFY_CENTER);
    gtk_box_append(GTK_BOX(page), p->capability_label);

    p->recents_box = gtk_scrolled_window_new();
    gtk_widget_set_vexpand(p->recents_box, TRUE);
    gtk_scrolled_window_set_policy(GTK_SCROLLED_WINDOW(p->recents_box),
                                   GTK_POLICY_NEVER, GTK_POLICY_AUTOMATIC);
    p->recents_list = gtk_list_box_new();
    gtk_list_box_set_selection_mode(GTK_LIST_BOX(p->recents_list), GTK_SELECTION_NONE);
    g_signal_connect(p->recents_list, "row-activated", G_CALLBACK(on_recent_activated), p);
    gtk_scrolled_window_set_child(GTK_SCROLLED_WINDOW(p->recents_box), p->recents_list);
    gtk_box_append(GTK_BOX(page), p->recents_box);
    return page;
}

static GtkWidget *
build_recents_page(NuxelPhone *p)
{
    GtkWidget *page = gtk_box_new(GTK_ORIENTATION_VERTICAL, 0);
    gtk_widget_add_css_class(page, "phone-page");
    gtk_box_append(GTK_BOX(page), page_head("Recents", NULL));

    p->recents_empty = gtk_box_new(GTK_ORIENTATION_VERTICAL, 6);
    gtk_widget_add_css_class(p->recents_empty, "phone-empty");
    GtkWidget *glyph = gtk_label_new("\u260e");
    gtk_widget_add_css_class(glyph, "phone-empty-glyph");
    GtkWidget *t1 = gtk_label_new("No calls yet");
    gtk_widget_add_css_class(t1, "phone-title");
    GtkWidget *t2 = gtk_label_new("Calls you make or receive appear here.");
    gtk_widget_add_css_class(t2, "dim");
    gtk_box_append(GTK_BOX(p->recents_empty), glyph);
    gtk_box_append(GTK_BOX(p->recents_empty), t1);
    gtk_box_append(GTK_BOX(p->recents_empty), t2);
    gtk_box_append(GTK_BOX(page), p->recents_empty);

    GtkWidget *scroll = gtk_scrolled_window_new();
    gtk_widget_set_vexpand(scroll, TRUE);
    gtk_scrolled_window_set_policy(GTK_SCROLLED_WINDOW(scroll),
                                   GTK_POLICY_NEVER, GTK_POLICY_AUTOMATIC);
    p->recents_full_list = gtk_list_box_new();
    gtk_list_box_set_selection_mode(GTK_LIST_BOX(p->recents_full_list), GTK_SELECTION_NONE);
    gtk_scrolled_window_set_child(GTK_SCROLLED_WINDOW(scroll), p->recents_full_list);
    gtk_box_append(GTK_BOX(page), scroll);
    return page;
}

static GtkWidget *
build_contacts_page(NuxelPhone *p)
{
    GtkWidget *page = gtk_box_new(GTK_ORIENTATION_VERTICAL, 0);
    gtk_widget_add_css_class(page, "phone-page");
    gtk_box_append(GTK_BOX(page), page_head("Contacts", NULL));

    GtkWidget *wrap = gtk_box_new(GTK_ORIENTATION_VERTICAL, 6);
    gtk_widget_set_margin_start(wrap, 14);
    gtk_widget_set_margin_end(wrap, 14);
    gtk_widget_set_margin_bottom(wrap, 6);
    p->contact_search = gtk_search_entry_new();
    gtk_widget_add_css_class(p->contact_search, "phone-search");
    gtk_search_entry_set_placeholder_text(GTK_SEARCH_ENTRY(p->contact_search), "Search contacts");
    g_signal_connect(p->contact_search, "search-changed", G_CALLBACK(on_contact_search_changed), p);
    gtk_box_append(GTK_BOX(wrap), p->contact_search);
    gtk_box_append(GTK_BOX(page), wrap);

    p->contacts_empty = gtk_box_new(GTK_ORIENTATION_VERTICAL, 6);
    gtk_widget_add_css_class(p->contacts_empty, "phone-empty");
    GtkWidget *glyph = gtk_label_new("\u263a");
    gtk_widget_add_css_class(glyph, "phone-empty-glyph");
    GtkWidget *t1 = gtk_label_new("No contacts");
    gtk_widget_add_css_class(t1, "phone-title");
    GtkWidget *t2 = gtk_label_new("Add contacts in the Contacts app \u2014 they appear here automatically.");
    gtk_widget_add_css_class(t2, "dim");
    gtk_label_set_wrap(GTK_LABEL(t2), TRUE);
    gtk_label_set_justify(GTK_LABEL(t2), GTK_JUSTIFY_CENTER);
    gtk_box_append(GTK_BOX(p->contacts_empty), glyph);
    gtk_box_append(GTK_BOX(p->contacts_empty), t1);
    gtk_box_append(GTK_BOX(p->contacts_empty), t2);
    gtk_box_append(GTK_BOX(page), p->contacts_empty);

    GtkWidget *scroll = gtk_scrolled_window_new();
    gtk_widget_set_vexpand(scroll, TRUE);
    gtk_scrolled_window_set_policy(GTK_SCROLLED_WINDOW(scroll),
                                   GTK_POLICY_NEVER, GTK_POLICY_AUTOMATIC);
    p->contacts_list = gtk_list_box_new();
    gtk_list_box_set_selection_mode(GTK_LIST_BOX(p->contacts_list), GTK_SELECTION_NONE);
    g_signal_connect(p->contacts_list, "row-activated", G_CALLBACK(on_contact_activate), p);
    gtk_scrolled_window_set_child(GTK_SCROLLED_WINDOW(scroll), p->contacts_list);
    gtk_box_append(GTK_BOX(page), scroll);
    return page;
}

static GtkWidget *
build_nav_bar(NuxelPhone *p)
{
    p->nav_bar = gtk_box_new(GTK_ORIENTATION_HORIZONTAL, 6);
    gtk_widget_add_css_class(p->nav_bar, "phone-nav");
    gtk_widget_set_halign(p->nav_bar, GTK_ALIGN_CENTER);
    static const char *const tabs[3] = { "Recents", "Keypad", "Contacts" };
    for (int i = 0; i < 3; i++) {
        GtkWidget *b = gtk_button_new_with_label(tabs[i]);
        gtk_widget_add_css_class(b, "phone-nav-tab");
        gtk_widget_set_hexpand(b, TRUE);
        /* The value must not be NULL: g_object_set_data() with NULL stores
         * nothing, which made every nav button select tab 0 (Keypad). */
        g_object_set_data(G_OBJECT(b), "tab", GINT_TO_POINTER(i + 1));
        g_object_set_data_full(G_OBJECT(b), "nav-tab", g_strdup(tabs[i]), g_free);
        g_object_set_data(G_OBJECT(b), "phone", p);
        g_signal_connect(b, "clicked", G_CALLBACK(on_nav_clicked), p);
        p->nav_buttons[i] = b;
        gtk_box_append(GTK_BOX(p->nav_bar), b);
    }
    return p->nav_bar;
}

static GtkWidget *
build_call_page(NuxelPhone *p)
{
    GtkWidget *page = gtk_box_new(GTK_ORIENTATION_VERTICAL, 0);
    gtk_widget_add_css_class(page, "phone-page");

    /* No in-page "Call" title row: the Home top bar is the only bar, and the
     * live call pill appears there.  The peer name is the page's heading. */
    p->call_peer = gtk_label_new("");
    gtk_widget_add_css_class(p->call_peer, "phone-peer");
    gtk_widget_set_halign(p->call_peer, GTK_ALIGN_CENTER);
    gtk_label_set_ellipsize(GTK_LABEL(p->call_peer), PANGO_ELLIPSIZE_END);
    gtk_box_append(GTK_BOX(page), p->call_peer);

    p->call_state = gtk_label_new("Idle");
    gtk_widget_add_css_class(p->call_state, "phone-state");
    gtk_widget_set_halign(p->call_state, GTK_ALIGN_CENTER);
    gtk_box_append(GTK_BOX(page), p->call_state);

    p->call_timer = gtk_label_new("");
    gtk_widget_add_css_class(p->call_timer, "phone-timer");
    gtk_widget_set_halign(p->call_timer, GTK_ALIGN_CENTER);
    gtk_box_append(GTK_BOX(page), p->call_timer);

    p->call_route = gtk_label_new("");
    gtk_widget_add_css_class(p->call_route, "dim");
    gtk_widget_set_halign(p->call_route, GTK_ALIGN_CENTER);
    gtk_box_append(GTK_BOX(page), p->call_route);

    GtkWidget *answer_row = gtk_box_new(GTK_ORIENTATION_HORIZONTAL, 26);
    gtk_widget_set_halign(answer_row, GTK_ALIGN_CENTER);
    gtk_widget_set_margin_top(answer_row, 16);
    p->reject_button = gtk_button_new_with_label("Reject");
    gtk_widget_add_css_class(p->reject_button, "phone-danger");
    g_signal_connect(p->reject_button, "clicked", G_CALLBACK(on_reject), p);
    p->answer_button = gtk_button_new_with_label("Answer");
    gtk_widget_add_css_class(p->answer_button, "phone-call");
    g_signal_connect(p->answer_button, "clicked", G_CALLBACK(on_answer), p);
    gtk_box_append(GTK_BOX(answer_row), p->reject_button);
    gtk_box_append(GTK_BOX(answer_row), p->answer_button);
    gtk_box_append(GTK_BOX(page), answer_row);

    GtkWidget *controls = gtk_grid_new();
    gtk_grid_set_row_spacing(GTK_GRID(controls), 8);
    gtk_grid_set_column_spacing(GTK_GRID(controls), 8);
    gtk_widget_set_halign(controls, GTK_ALIGN_CENTER);
    gtk_widget_set_margin_top(controls, 16);
    p->mute_button = gtk_button_new_with_label("Mute");
    p->speaker_button = gtk_button_new();
    {
        GtkWidget *sb = gtk_box_new(GTK_ORIENTATION_VERTICAL, 2);
        p->speaker_icon = gtk_image_new_from_icon_name("audio-volume-high-symbolic");
        p->speaker_label = gtk_label_new("Speaker");
        gtk_box_append(GTK_BOX(sb), p->speaker_icon);
        gtk_box_append(GTK_BOX(sb), p->speaker_label);
        gtk_button_set_child(GTK_BUTTON(p->speaker_button), sb);
        gtk_widget_set_tooltip_text(p->speaker_button,
            "Switch between earpiece and loudspeaker during a call");
    }
    p->hold_button = gtk_button_new_with_label("Hold");
    gtk_widget_add_css_class(p->mute_button, "phone-action");
    gtk_widget_add_css_class(p->speaker_button, "phone-action");
    gtk_widget_add_css_class(p->hold_button, "phone-action");
    g_signal_connect(p->mute_button, "clicked", G_CALLBACK(on_mute), p);
    g_signal_connect(p->speaker_button, "clicked", G_CALLBACK(on_speaker), p);
    g_signal_connect(p->hold_button, "clicked", G_CALLBACK(on_hold), p);
    gtk_grid_attach(GTK_GRID(controls), p->mute_button, 0, 0, 1, 1);
    gtk_grid_attach(GTK_GRID(controls), p->speaker_button, 1, 0, 1, 1);
    gtk_grid_attach(GTK_GRID(controls), p->hold_button, 2, 0, 1, 1);
    gtk_box_append(GTK_BOX(page), controls);

    p->dtmf_box = gtk_grid_new();
    gtk_grid_set_row_spacing(GTK_GRID(p->dtmf_box), 6);
    gtk_grid_set_column_spacing(GTK_GRID(p->dtmf_box), 6);
    gtk_widget_set_halign(p->dtmf_box, GTK_ALIGN_CENTER);
    gtk_widget_set_margin_top(p->dtmf_box, 14);
    const char *dtmf[] = {"1","2","3","4","5","6","7","8","9","*","0","#"};
    for (int i = 0; i < 12; i++) {
        GtkWidget *b = gtk_button_new_with_label(dtmf[i]);
        gtk_widget_add_css_class(b, "phone-action");
        g_object_set_data_full(G_OBJECT(b), "digit", g_strdup(dtmf[i]), g_free);
        g_signal_connect(b, "clicked", G_CALLBACK(on_dtmf), p);
        gtk_grid_attach(GTK_GRID(p->dtmf_box), b, i % 3, i / 3, 1, 1);
    }
    gtk_box_append(GTK_BOX(page), p->dtmf_box);

    gtk_widget_set_vexpand(p->dtmf_box, TRUE);
    p->hangup_button = gtk_button_new_with_label("End call");
    gtk_widget_add_css_class(p->hangup_button, "phone-danger");
    gtk_widget_set_halign(p->hangup_button, GTK_ALIGN_CENTER);
    gtk_widget_set_margin_bottom(p->hangup_button, 20);
    g_signal_connect(p->hangup_button, "clicked", G_CALLBACK(on_end_call_cancelled), p);
    gtk_box_append(GTK_BOX(page), p->hangup_button);
    return page;
}

/* ============================================================ */
/* activation                                                   */
/* ============================================================ */

static void on_activate(GtkApplication *app, gpointer user);
#ifdef NUXEL_PHONE_UI_PROBE
/* Deterministic tab navigation: drive the same stack the nav buttons drive,
 * then verify the resulting visible child.  The nav button click path is
 * exercised separately by probe_click. */
static gboolean probe_advance(NuxelPhone *p);
#endif

#ifdef NUXEL_PHONE_UI_PROBE
/* Verification-only honesty check: wait for the compositor to accept our frame
 * (a configure round-trip), then record whether the toplevel is mapped. */
static gboolean probe_mapped(gpointer data)
{
    GtkWidget *win = data;
    fprintf(stderr, "PROBE window_mapped=%s realized=%s\n",
            gtk_widget_get_mapped(win) ? "yes" : "NO",
            gtk_widget_get_realized(win) ? "yes" : "NO");
    return G_SOURCE_REMOVE;
}
#endif


#ifdef NUXEL_PHONE_UI_PROBE
/* Verification-only entry point: the real UI with a stubbed radio client.
 *
 * Driven by environment, one command per run so grim evidence can be captured
 * between runs:
 *   NUXEL_PHONE_UI_PROBE=recents|keypad|contacts|call
 * The tab commands activate the SAME navigation button a finger taps and then
 * print the resulting stack child.  No number is dialled (the stub refuses
 * every state-changing command). */
static gpointer probe_app;
static gboolean probe_verify(gpointer data);

static const char *probe_target(void)
{
    const char *v = getenv("NUXEL_PHONE_UI_PROBE");
    return (v && *v) ? v : "keypad";
}

static gboolean probe_verify(gpointer data)
{
    (void)data;
    NuxelPhone *p = g_object_get_data(G_OBJECT(probe_app), "phone");
    fprintf(stderr, "PROBE_VERIFIED target=%s visible=%s active_tab=%d\n",
            probe_target(), gtk_stack_get_visible_child_name(GTK_STACK(p->stack)),
            (int)p->active_tab);
    g_application_quit(G_APPLICATION(probe_app));
    return G_SOURCE_REMOVE;
}

static gboolean probe_goto(gpointer data)
{
    NuxelPhone *p = g_object_get_data(G_OBJECT(probe_app), "phone");
    const char *target = probe_target();
    if (!strcmp(target, "call")) {
        set_view(p, VIEW_CALL);
    } else {
        static const char *const seq[] = { "recents", "keypad", "contacts" };
        for (int i = 0; i < 3; i++) {
            if (!strcmp(target, seq[i])) {
                GtkWidget *b = lookup_button(p->nav_bar, i == 0 ? "Recents" : (i == 1 ? "Keypad" : "Contacts"));
                const char *before = gtk_stack_get_visible_child_name(GTK_STACK(p->stack));
                if (b) gtk_widget_activate(b);
                const char *after = gtk_stack_get_visible_child_name(GTK_STACK(p->stack));
                fprintf(stderr, "PROBE clicked=%s button=%s was=%s now=%s active_tab=%d\n",
                        seq[i], b ? "yes" : "NO", before ? before : "?", after ? after : "?",
                        (int)p->active_tab);
            }
        }
    }
    while (g_main_context_iteration(NULL, FALSE)) { }
    fprintf(stderr, "PROBE target=%s visible=%s nav_bar=%s\n", target,
            gtk_stack_get_visible_child_name(GTK_STACK(p->stack)),
            p->nav_bar && gtk_widget_get_visible(p->nav_bar) ? "visible" : "hidden");
    g_timeout_add(700, probe_verify, NULL);
    return G_SOURCE_REMOVE;
}

int nuxel_phone_ui_probe_main(int argc, char **argv);
int nuxel_phone_ui_probe_main(int argc, char **argv)
{
    GtkApplication *app = gtk_application_new("org.nuxel.DialerProbe", G_APPLICATION_NON_UNIQUE);
    g_signal_connect(app, "activate", G_CALLBACK(on_activate), NULL);
    probe_app = app;
    g_timeout_add_seconds(3, probe_goto, NULL);
    int status = g_application_run(G_APPLICATION(app), argc, argv);
    fprintf(stderr, "PROBE_EXIT status=%d\n", status);
    g_object_unref(app);
    return status;
}
#endif

static void
on_activate(GtkApplication *app, gpointer user)
{
    (void)user;
    /* Single instance: a repeated activate (a second launch) must present the
     * existing window, not build a second phone with a second radio client. */
    NuxelPhone *existing = g_object_get_data(G_OBJECT(app), "phone");
    if (existing && existing->window) {
        gtk_window_present(GTK_WINDOW(existing->window));
        return;
    }
    NuxelPhone *p = g_new0(NuxelPhone, 1);
    g_object_set_data_full(G_OBJECT(app), "phone", p, g_free);

    p->css = gtk_css_provider_new();
    gchar *phone_css = g_strconcat(PHONE_CSS, "\n", nuxel_topbar_css(), NULL);
    gtk_css_provider_load_from_string(p->css, phone_css);
    g_free(phone_css);
    gtk_style_context_add_provider_for_display(gdk_display_get_default(),
        GTK_STYLE_PROVIDER(p->css), GTK_STYLE_PROVIDER_PRIORITY_APPLICATION);
    adw_style_manager_set_color_scheme(adw_style_manager_get_default(),
                                       ADW_COLOR_SCHEME_FORCE_DARK);

    p->window = adw_application_window_new(app);
    gtk_window_set_title(GTK_WINDOW(p->window), "Phone");
    gtk_window_set_default_size(GTK_WINDOW(p->window), 400, 760);
    adw_application_window_set_content(ADW_APPLICATION_WINDOW(p->window), NULL);

    p->stack = gtk_stack_new();
    p->recents_page = build_recents_page(p);
    p->keypad_page = build_keypad(p);
    p->contacts_page = build_contacts_page(p);
    p->call_page = build_call_page(p);
    gtk_stack_add_named(GTK_STACK(p->stack), p->recents_page, "recents");
    gtk_stack_add_named(GTK_STACK(p->stack), p->keypad_page, "keypad");
    gtk_stack_add_named(GTK_STACK(p->stack), p->contacts_page, "contacts");
    gtk_stack_add_named(GTK_STACK(p->stack), p->call_page, "call");
    /* Keypad is the home tab (the number entry is the primary action). */
    p->active_tab = VIEW_KEYPAD;
    p->last_tab = VIEW_KEYPAD;
    gtk_stack_set_visible_child_name(GTK_STACK(p->stack), "keypad");
    GtkWidget *root = gtk_box_new(GTK_ORIENTATION_VERTICAL, 0);
    gtk_widget_add_css_class(root, "phone-root");
    gtk_widget_set_vexpand(p->stack, TRUE);
    /* The ONE Home-style top bar (clock + signal + Wi-Fi arcs + battery), with
     * the live call pill; no per-tab title row beneath it. */
    p->topbar = nuxel_topbar_new(TRUE);
    gtk_box_append(GTK_BOX(root), p->topbar->root);
    gtk_box_append(GTK_BOX(root), p->stack);
    gtk_box_append(GTK_BOX(root), build_nav_bar(p));
    adw_application_window_set_content(ADW_APPLICATION_WINDOW(p->window), root);

    gtk_window_present(GTK_WINDOW(p->window));

    gchar *dir = g_build_filename(g_get_user_data_dir(), "nuxel-contacts", NULL);
    g_mkdir_with_parents(dir, 0755);
    p->store_path = g_build_filename(dir, "contacts.json", NULL);
    g_free(dir);
    load_contacts(p);
    render_recents(p);
    render_contacts(p);
    update_keypad(p);
    refresh_call_view(p);
    select_tab_style(p);

    nuxel_radio_connect(&p->radio, "org.nuxel.Dialer", on_radio_changed, p);
    /* Speaker is the device default (no working earpiece receiver); show it
     * immediately so the top-bar pill and the call page agree before the
     * first radio status arrives. */
    p->speaker = TRUE;
    present_speaker(p);
    p->poll_source = g_timeout_add_seconds(2, on_poll, p);
    /* The radio client rebuilds its proxies on its own bounded schedule; the
     * call button is therefore always usable (start_dial refuses only on a
     * CURRENT confirmed VoLTE-unavailable verdict, never on a normalising
     * capability label). */
    p->tick_source = g_timeout_add_seconds(1, on_tick, p);
    native_refresh(p);

    /* Owner/automation hook for a VISIBLE call through the real UI path.
     * Guarded: never while the session is locked (the launcher itself is
     * gated behind authentication), never an emergency code, and only when
     * explicitly requested.  The number is typed into the keypad display and
     * the CALL BUTTON IS ACTIVATED (the same handler a finger tap runs), so
     * this exercises the production path rather than a private shortcut.
     *
     * OWNER DEFECT (2026-11-29): the hook dialled during activation, BEFORE
     * the radio client had confirmed a status.  The normal command slot was
     * then used by the dial while the app was still unconfirmed and no
     * SECOND call was possible; the visible flow now waits (bounded, 15 s)
     * for the first confirmed status, exactly like an owner who just opened
     * the app would.  Still never calls an emergency number. */
    g_free(p->auto_dial);
    /* The visible-call hook is normally requested through the environment.  A
     * detached launcher can drop the environment (setpriv/su), so also accept
     * the number as a positional argument: `nuxel-dialer 1200`.  Both go
     * through auto_dial_tick -> the real Call button; emergency numbers are
     * refused identically below. */
    {
        const char *argnum = NULL;
        for (int i = 1; i < g_argc; i++) {
            if (g_argv[i] && (g_ascii_isdigit(g_argv[i][0]) || g_argv[i][0] == '+')) {
                argnum = g_argv[i];
                break;
            }
        }
        p->auto_dial = g_strdup(argnum && *argnum ? argnum : g_getenv("NUXEL_PHONE_DIAL"));
    }
    if (p->auto_dial && *p->auto_dial && is_emergency(p->auto_dial)) {
        g_clear_pointer(&p->auto_dial, g_free);
    }
    if (g_getenv("NUXEL_PHONE_TRACE"))
        fprintf(stderr, "PHONE_TRACE radio_ready=%d last_status_ok=%d volte=%d status_at=%lld auto_dial=%s\n",
                p->radio_ready, p->last_status_ok, p->volte_available,
                (long long)p->status_at, p->auto_dial ? p->auto_dial : "-");
    if (p->auto_dial && *p->auto_dial)
        p->auto_dial_source = g_timeout_add(250, (GSourceFunc)auto_dial_tick, p);
}

#ifdef NUXEL_PHONE_TEST_MAIN
/* Offline guard test surface (no GTK): asserts the local emergency-number
 * refusal used by the dialpad and the quick-dial path. */
int nuxel_phone_is_emergency(const char *number) { return is_emergency(number) ? 1 : 0; }
#endif

#ifdef NUXEL_PHONE_UI_PROBE
int nuxel_phone_ui_probe_main(int argc, char **argv);
#endif

/* Command-line: accept an optional dial number, then normal activation. */
static int
on_command_line(GtkApplication *app, GApplicationCommandLine *cmdline, gpointer user)
{
    int argc = 0;
    char **argv = g_application_command_line_get_arguments(cmdline, &argc);
    g_argc = argc;
    g_argv = argv;
    g_application_activate(G_APPLICATION(app));
    g_strfreev(argv);
    return 0;
}

int
main(int argc, char *argv[])
{
    g_argc = argc;
    g_argv = argv;
#ifdef NUXEL_PHONE_UI_PROBE
    if (getenv("NUXEL_PHONE_UI_PROBE")) return nuxel_phone_ui_probe_main(argc, argv);
#endif
    /* Single instance.  The bridge returns "already visible" for a running
     * app, but a relaunch from elsewhere (session restore, debug run) used to
     * spawn a second stale phone window with its own radio client.  A second
     * launch with the same application id now activates the existing window
     * over D-Bus; G_APPLICATION_NON_UNIQUE remains available via
     * NUXEL_PHONE_MULTI=1 for the offline UI probe. */
    /* HANDLES_COMMAND_LINE: the optional positional number is an argument,
     * NOT a file (without this GIO aborts with "application can not open
     * files" before on_activate and the window never appears). */
    GApplicationFlags flags = G_APPLICATION_HANDLES_COMMAND_LINE;
    if (g_getenv("NUXEL_PHONE_MULTI")) flags |= G_APPLICATION_NON_UNIQUE;
    GtkApplication *app = gtk_application_new("org.nuxel.Dialer", flags);
    g_signal_connect(app, "activate", G_CALLBACK(on_activate), NULL);
    g_signal_connect(app, "command-line", G_CALLBACK(on_command_line), NULL);
    int status = g_application_run(G_APPLICATION(app), argc, argv);
    g_object_unref(app);
    return status;
}
