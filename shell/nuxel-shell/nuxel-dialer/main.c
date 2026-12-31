/**
 * Nuxel Phone (Dialer) — native GTK4/libadwaita dialer.
 *
 * Nuxel reference language (deep navy ground, rounded panel cards, cyan
 * accent, muted dim text, large safe touch targets).
 *
 *   - The keypad, backspace/clear, call action and call log remain.
 *   - Native VoLTE is the only call path: Radio1 Dial/Answer/Hangup drive the
 *     S5000AP IMS call manager and its full-duplex AMR/RTP audio plane.
 *   - In-call the keypad row becomes mute + speaker + keypad so the earpiece /
 *     loudspeaker route can be switched from the phone itself (SetAudioRoute).
 *   - Current calls are rendered only from Radio1 GetCalls; nothing is
 *     manufactured locally.
 *
 * No ModemManager dependency and no Android runtime: Radio1 (via the bridge)
 * is the only telephony authority.
 */

#include <adwaita.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <strings.h>
#include <glib.h>
#include <gio/gio.h>
#include "nuxel-phone-data.h"
#include "nuxel-radio-client.h"

typedef struct {
    GtkWidget *window;
    GtkWidget *stack;
    GtkWidget *display_label;
    GtkWidget *call_button;
    GtkWidget *end_button;
    GtkWidget *call_status;
    GtkWidget *reject_button;
    GtkWidget *tab_keypad;
    gboolean call_snapshot_valid;
    GtkWidget *network_label;
    GtkWidget *call_log_list;
    GtkWidget *call_log_empty;
    GtkWidget *voicemail_row;
    GtkWidget *capability_label;
    GtkWidget *keypad_grid;
    GtkWidget *call_action_box;  /* dial-only row: Clear | call | backspace */
    GtkWidget *in_call_box;
    GtkWidget *mute_button;
    GtkWidget *speaker_button;
    GtkWidget *keypad_button;      /* in-call DTMF keypad toggle */
    GtkWidget *record_button;      /* in-call Record / Stop recording toggle */
    GtkWidget *answer_offer_button;/* "Answer waiting call" in-call (which call) */
    gboolean offer_answered;       /* "Answer waiting" accepted; don't repeat */
    GtkWidget *in_call_keypad;     /* 3x4 DTMF pad shown over the call UI */
    GtkWidget *in_call_digits;     /* digits sent during the call */
    GtkWidget *duration_label;     /* live mm:ss call duration in-call */


    NuxelRadioClient radio;
    gboolean modem_ready;
    gboolean incoming, command_pending, refreshing, refresh_again;
    /* Call offers must not wait behind registration/status. Each read is
     * independently single-flight; the RadioClient always completes requests
     * (including its finite timeout). */
    gboolean refresh_status_inflight;
    guint call_id;
    guint answer_submitted_id;
    gboolean ended_before_connection;
    guint offer_id;               /* id of a waiting (second) incoming offer */
    gchar *native_state;
    gchar *current_number;
    gchar *dtmf_digits;    /* digits typed in-call, shown after the number */
    gboolean in_call;
    gboolean muted;
    gboolean audio_sync;   /* programmatic button sync, not a user action */
    gchar *route;          /* confirmed radiod audio route: earpiece|speaker */
    gchar *route_pending;  /* requested route not yet confirmed by provider */
    guint audio_op_gen;    /* incremented per in-call audio operation; stale
                              asynchronous replies carry the older generation. */
    guint route_req_gen;   /* incremented per route request; guards rollback. */

    /* In-call duration: monotonic time the active call became connected, and
     * the 1 Hz timer that repaints mm:ss while a call is up. */
    gint64 call_connected_us;
    guint duration_timer;

    GPtrArray *contacts;
    NuxelPhoneStore store;
    NuxelPhoneCapabilities caps;
    gchar *store_path;
} NuxelDialer;

static void dialer_append_digit(NuxelDialer *dialer, const gchar *digit);
static void dialer_clear(NuxelDialer *dialer);
static void dialer_backspace(NuxelDialer *dialer);
static void on_clear_clicked(GtkButton *button, gpointer user);
static void on_backspace_clicked(GtkButton *button, gpointer user);
static void dialer_initiate_call(NuxelDialer *dialer);
static void dialer_update_ui(NuxelDialer *dialer);
static void modem_connect(NuxelDialer *dialer);
static void dialer_update_capabilities(NuxelDialer *dialer);
static void dialer_log_call(NuxelDialer *dialer, const gchar *number, const gchar *state);
static void native_refresh(gpointer user);
static void dialer_render_log(NuxelDialer *dialer);
static void dialer_set_in_call_layout(NuxelDialer *dialer, gboolean in_call);
static gboolean dialer_autodial_tick(gpointer user);
static gboolean dialer_selftest_press(gpointer user);
static void dialer_refresh_audio_controls(NuxelDialer *dialer);
static void dialer_reset_call_audio_state(NuxelDialer *dialer);
static void on_mute_toggled(GtkToggleButton *b, gpointer user);
static void on_speaker_toggled(GtkToggleButton *b, gpointer user);
static void on_keypad_toggled(GtkToggleButton *b, gpointer user);
static void on_record_toggled(GtkToggleButton *b, gpointer user);
static void on_answer_offer(GtkButton *b, gpointer user);
static gboolean dialer_duration_tick(gpointer user);
static void dialer_stop_duration(NuxelDialer *dialer);
static void dialer_start_duration(NuxelDialer *dialer);
static void dialer_refresh_display(NuxelDialer *dialer);

/* ============================================================
 * Shared data / honest capability
 * ============================================================ */

static void
dialer_update_capabilities(NuxelDialer *dialer)
{
    if (!dialer->capability_label) return;
    if (!nuxel_radio_available(&dialer->radio)) {
        gtk_label_set_text(GTK_LABEL(dialer->capability_label),
                           "Native call service unavailable");
        return;
    }
    if (!dialer->modem_ready) {
        gtk_label_set_text(GTK_LABEL(dialer->capability_label),
                           "No voice network · calls cannot be placed");
        return;
    }
    gtk_label_set_text(GTK_LABEL(dialer->capability_label),
        "VoLTE over LTE (IMS) · call audio on the earpiece/speaker");
}

/* ============================================================
 * ONE top bar
 *
 * The device has exactly ONE top bar: the desktop / Home shell bar (the DOM
 * status bar and its native layer-shell presentation over fullscreen apps).
 * The Dialer must not paint a second clock/Wi-Fi/cellular strip of its own;
 * that duplicate was the wrong top bar shown inside Phone.  The keypad page
 * starts directly with the app content and the shell owns all chrome.
 * ============================================================ */

static void
dialer_log_call(NuxelDialer *dialer, const gchar *number, const gchar *state)
{
    if (!number || !*number || !dialer->store_path) return;
    /* Locked read-modify-write: the shared file also carries Contacts'
     * address book and Messages' SIM mirror.  Without the cross-process lock a
     * save here could drop an edit another app wrote at the same moment. */
    int lockfd = nuxel_phone_store_lock(dialer->store_path);
    if (lockfd < 0) return;
    nuxel_phone_store_free(&dialer->store);
    nuxel_phone_store_init(&dialer->store);
    if (nuxel_phone_store_load(&dialer->store, dialer->store_path) < 0) {
        nuxel_phone_store_unlock(lockfd);
        return;
    }
    nuxel_phone_add_call(&dialer->store, number, dialer->incoming ? "in" : "out",
                         state, nuxel_phone_now(), 0);
    nuxel_phone_store_save(&dialer->store, dialer->store_path);
    nuxel_phone_store_unlock(lockfd);
    dialer_render_log(dialer);
}

/* ============================================================
 * Native path (Radio1)
 * ============================================================ */

/* ---- call duration ----------------------------------------------------
 * The GetCalls replay has no connect timestamp, so the dialer records the
 * monotonic time the call first reaches "active" (connected) and repaints a
 * mm:ss duration label every second for as long as the call is up. */
static void
dialer_stop_duration(NuxelDialer *dialer)
{
    if (dialer->duration_timer) {
        g_source_remove(dialer->duration_timer);
        dialer->duration_timer = 0;
    }
    dialer->call_connected_us = 0;
    if (dialer->duration_label)
        gtk_label_set_text(GTK_LABEL(dialer->duration_label), "");
}

static gboolean
dialer_duration_tick(gpointer user)
{
    NuxelDialer *dialer = user;
    if (!dialer || !dialer->duration_label || !GTK_IS_LABEL(dialer->duration_label))
        return G_SOURCE_REMOVE;
    if (!dialer->in_call || dialer->call_connected_us == 0) {
        gtk_label_set_text(GTK_LABEL(dialer->duration_label), "");
        return G_SOURCE_CONTINUE;
    }
    guint64 elapsed = (g_get_monotonic_time() - dialer->call_connected_us) / 1000000ull;
    guint h = elapsed / 3600, m = (elapsed % 3600) / 60, sec = elapsed % 60;
    gchar *txt;
    if (h) txt = g_strdup_printf("%u:%02u:%02u", h, m, sec);
    else    txt = g_strdup_printf("%02u:%02u", m, sec);
    gtk_label_set_text(GTK_LABEL(dialer->duration_label), txt);
    g_free(txt);
    return G_SOURCE_CONTINUE;
}

static void
dialer_start_duration(NuxelDialer *dialer)
{
    /* First tick: the moment a call becomes connected.  Keep repainting. */
    dialer->call_connected_us = g_get_monotonic_time();
    dialer_duration_tick(dialer);
    if (!dialer->duration_timer)
        dialer->duration_timer = g_timeout_add_seconds(1, dialer_duration_tick, dialer);
}

static gboolean
is_incoming_offer(const char *state, gboolean incoming)
{
    return incoming && (!strcmp(state, "incoming") || !strcmp(state, "ringing") ||
                        !strcmp(state, "waiting"));
}

static void
native_calls(GVariant *reply, const GError *error, gpointer user)
{
    NuxelDialer *dialer = user;
    if (!dialer || !dialer->display_label || !GTK_IS_LABEL(dialer->display_label))
        return;
    dialer->refreshing = FALSE;
    dialer->call_snapshot_valid = FALSE;
    /* A signal arrived after this request began: fetch its newer snapshot. */
    if (dialer->refresh_again) goto replay;
    if (!reply || error) {
        /* A transport failure is not an authoritative empty call list.
         * Keep the last snapshot/UI intact and clear only transient operation
         * flags; a later authoritative GetCalls poll will reconcile. */
        dialer_reset_call_audio_state(dialer);
        dialer_stop_duration(dialer);
        gtk_label_set_text(GTK_LABEL(dialer->call_status), error ? error->message : "Call state unknown");
    } else {
        GVariant *list = NULL;
        if (g_variant_is_of_type(reply, G_VARIANT_TYPE("(a(ussb))")))
            list = g_variant_get_child_value(reply, 0);
        else if (g_variant_is_of_type(reply, G_VARIANT_TYPE("a(ussb)")))
            list = g_variant_ref(reply);
        if (!list) {
            dialer->refreshing = FALSE;
            gtk_label_set_text(GTK_LABEL(dialer->call_status), "Call list reply malformed");
            dialer_update_ui(dialer);
            goto replay;
        }
        dialer->call_snapshot_valid = TRUE;
        gboolean was_call = dialer->in_call;
        if (g_variant_n_children(list)) {
            guint id; const char *state, *number; gboolean incoming;
            /* Pick the leg the call controls act on: a connected call first
             * (so answering a waiting call no longer hijacks the running
             * one), then an outgoing call in progress, then an offered call.
             * The first entry used to win blindly, and the offered leg could
             * even insert itself, so Speaker acted on the wrong call and the
             * status flipped between "incoming" and "active". */
            int pick = 0, pick_rank = -1;
            for (gsize k = 0; k < g_variant_n_children(list); k++) {
                guint kid; const char *ks, *kn; gboolean kin;
                g_variant_get_child(list, k, "(u&s&sb)", &kid, &ks, &kn, &kin);
                int rank = (!strcmp(ks, "active") || !strcmp(ks, "held")) ? 3
                         : is_incoming_offer(ks, kin) ? 1
                         : (!strcmp(ks, "dialing") || !strcmp(ks, "proceeding") ||
                            !strcmp(ks, "ringing") || !strcmp(ks, "connecting")) ? 2 : 0;
                if (rank > pick_rank) { pick = (int)k; pick_rank = rank; }
            }
            g_variant_get_child(list, (gsize)pick, "(u&s&sb)", &id, &state, &number, &incoming);
            gboolean new_offer = is_incoming_offer(state, incoming) &&
                (!dialer->incoming || dialer->call_id != id);
            if (dialer->call_id != id) dialer_stop_duration(dialer);
            dialer->ended_before_connection = FALSE;
            dialer->in_call = TRUE;
            dialer->incoming = is_incoming_offer(state, incoming);
            gboolean new_call = dialer->call_id != id;
            if (new_call) dialer_reset_call_audio_state(dialer);
            if (new_offer && dialer->tab_keypad) {
                gtk_toggle_button_set_active(GTK_TOGGLE_BUTTON(dialer->tab_keypad), TRUE);
                gtk_stack_set_visible_child_name(GTK_STACK(dialer->stack), "keypad");
            }
            if (new_call || g_strcmp0(dialer->native_state, state)) {
                dialer_log_call(dialer, number, state);
                dialer->call_id = id;
                g_free(dialer->native_state);
                dialer->native_state = g_strdup(state);
            }
            /* Keep the operator-entered number stable; a refresh must never
             * wipe the DTMF digits appended to it. */
            g_free(dialer->current_number);
            dialer->current_number = g_strdup(number);
            gboolean connected = !strcmp(state, "active") || !strcmp(state, "held");
            if (connected && dialer->call_connected_us == 0)
                dialer_start_duration(dialer);
            dialer_refresh_display(dialer);
            gtk_label_set_text(GTK_LABEL(dialer->call_status), state);
            dialer_set_in_call_layout(dialer, TRUE);
            dialer_refresh_audio_controls(dialer);
            if (dialer->answer_offer_button) {
                /* An offered leg exists next to a different, connected/out
                 * leg: that is the call-waiting case the button is for. */
                guint previous_offer_id = dialer->offer_id;
                dialer->offer_id = 0;
                for (gsize k = 0; k < g_variant_n_children(list); k++) {
                    guint kid; const char *ks, *kn; gboolean kin;
                    g_variant_get_child(list, k, "(u&s&sb)", &kid, &ks, &kn, &kin);
                    if (is_incoming_offer(ks, kin)) {
                        if (kid != id) dialer->offer_id = kid;
                    }
                }
                if (previous_offer_id != dialer->offer_id) {
                    dialer->offer_answered = FALSE;
                    if (dialer->offer_id && dialer->tab_keypad) {
                        gtk_toggle_button_set_active(GTK_TOGGLE_BUTTON(dialer->tab_keypad), TRUE);
                        gtk_stack_set_visible_child_name(GTK_STACK(dialer->stack), "keypad");
                    }
                }
                gtk_widget_set_visible(dialer->answer_offer_button,
                                       !dialer->offer_answered && dialer->offer_id);
            }
        } else {
            if (was_call && dialer->current_number)
                dialer_log_call(dialer, dialer->current_number, "ended");
            dialer->offer_answered = FALSE;
            if (dialer->answer_offer_button)
                gtk_widget_set_visible(dialer->answer_offer_button, FALSE);
            /* A call that just ended clears the number; a plain idle poll must
             * NOT wipe digits the owner is entering.  The old code freed
             * current_number and called dialer_clear() unconditionally here,
             * so every ~3 s GetCalls refresh (while idle) erased the number
             * the owner had typed -- the "number disappears every couple of
             * seconds" bug that also made Clear/backspace look broken (the
             * periodic refresh resurrected/erased their result). */
            if (was_call)
                dialer->ended_before_connection = dialer->native_state &&
                    !strcmp(dialer->native_state, "connecting") && !dialer->call_connected_us;
            dialer->answer_submitted_id = 0;
            dialer->in_call = FALSE; dialer->incoming = FALSE; dialer->call_id = 0; dialer->offer_id = 0;
            dialer_reset_call_audio_state(dialer);
            g_clear_pointer(&dialer->native_state, g_free);
            dialer_stop_duration(dialer);
            g_clear_pointer(&dialer->dtmf_digits, g_free);
            /* A command in flight is NOT a call that ended.  The earlier
             * `was_call || command_pending` test wiped the number and reset the
             * keypad view every time an idle GetCalls landed while the Dial /
             * Hangup request was still awaiting its reply: the owner saw the
             * freshly dialed number vanish and the app snap back to the home
             * keypad ("as if we never called"), and the next Hangup was sent
             * for a phantom call.  Only a call that truly ended cleans up. */
            if (was_call) {
                g_free(dialer->current_number);
                dialer->current_number = NULL;
                dialer_reset_call_audio_state(dialer);
            }
            if (!dialer->command_pending)
                gtk_label_set_text(GTK_LABEL(dialer->call_status), dialer->ended_before_connection
                    ? "Call ended before the network confirmed connection" : "No active call");
            dialer_set_in_call_layout(dialer, FALSE);
            /* Preserve any owner-typed number and any in-flight command's
             * number; only clear when a call truly ended. */
            if (was_call)
                dialer_clear(dialer);
            else
                dialer_refresh_display(dialer);
        }
        g_variant_unref(list);
    }
    dialer_update_ui(dialer);
replay:
    if (dialer->refresh_again) {
        dialer->refresh_again = FALSE;
        native_refresh(dialer);
    }
}

static void
native_status(GVariant *reply, const GError *error, gpointer user)
{
    NuxelDialer *dialer = user;
    if (!dialer || !dialer->display_label || !GTK_IS_LABEL(dialer->display_label))
        return;
    dialer->refresh_status_inflight = FALSE;
    if (!reply || error) {
        dialer->modem_ready = FALSE;
        /* The status request is advisory; do not tear down a fresh call list
         * snapshot on a transient status timeout.  Still invalidate an audio
         * operation reply that belongs to a now-unknown generation. */
        dialer_reset_call_audio_state(dialer);
        /* The status request is advisory; do not tear down a fresh call list
         * snapshot on a transient status timeout. */
        if (getenv("NUXEL_DIALER_TRACE"))
            g_message("[DialerProbe] status unavailable: %s", error ? error->message : "no reply");
        if (!dialer->call_snapshot_valid)
            gtk_label_set_text(GTK_LABEL(dialer->call_status), "Radio status unavailable");
        if (dialer->network_label)
            gtk_label_set_text(GTK_LABEL(dialer->network_label), "Radio1 unavailable");
        dialer_update_ui(dialer);
        return;
    }
    /* Both D-Bus shapes are accepted: the MethodReturn "(a{ss})" tuple and a
     * bare a{ss}.  Dereferencing the tuple as a dict made g_variant_lookup
     * fail, so the Dialer never saw the live registration/call list even
     * though the reply arrived (the "not answering" UI). */
    GVariant *dict = NULL;
    if (g_variant_is_of_type(reply, G_VARIANT_TYPE("(a{ss})")))
        dict = g_variant_get_child_value(reply, 0);
    else if (g_variant_is_of_type(reply, G_VARIANT_TYPE("a{ss}")))
        dict = g_variant_ref(reply);
    else {
        dialer_update_ui(dialer);
        return;
    }
    const char *registration = "unknown", *audio = "unknown", *list = "unknown";
    const char *ims = "unknown", *voice = "unknown", *call_audio = "unknown";
    g_variant_lookup(dict, "registration", "&s", &registration);
    g_variant_lookup(dict, "audio_route", "&s", &audio);
    g_variant_lookup(dict, "call_list", "&s", &list);
    /* radiod's GetVoiceStatus a{ss} carries the voice/IMS/audio truth under
     * these exact keys: ims ("implemented"/"unavailable"), volte
     * ("available"/"unavailable"), audio_route ("earpiece"/"speaker").  The
     * dialer used to read ims_registered/voice/call_audio, which radiod never
     * emits, so the status line printed "unknown" for all three. */
    g_variant_lookup(dict, "ims", "&s", &ims);
    g_variant_lookup(dict, "volte", "&s", &voice);
    /* The audio status is the same audio_route reported above; there is no
     * separate "call_audio" key. */
    call_audio = audio;
    /* Radio1Bridge reports the raw 3GPP name ("registered"); radiod's short
     * vtable reports "REGISTERED_HOME"/"REGISTERED_ROAMING".  Accept every
     * authoritative registered spelling, never treat the bridge's lowercase
     * answer as "no voice network". */
    if (getenv("NUXEL_DIALER_TRACE"))
        g_message("[DialerProbe] status parse reg=%s audio=%s list=%s", registration, audio, list);
    dialer->modem_ready = !strcasecmp(registration, "REGISTERED_HOME") ||
                          !strcasecmp(registration, "REGISTERED_ROAMING") ||
                          !strcasecmp(registration, "registered") ||
                          !strcasecmp(registration, "registered_roaming");
    /* On this LTE-only subscription the CS domain can report DENIED while IMS
     * is registered and voice is available.  GetVoiceStatus carries the IMS
     * fields; use them so the call button is armed when calls can really be
     * placed. */
    if (!dialer->modem_ready &&
        (!strcasecmp(ims, "available") || !strcasecmp(ims, "registered") ||
         !strcasecmp(ims, "implemented") || !strcasecmp(ims, "true") ||
         !strcasecmp(voice, "available") || !strcasecmp(voice, "registered")))
        dialer->modem_ready = TRUE;
    /* Report exactly what radiod confirmed.  An unknown field keeps the
     * locally known state; it must never paint Speaker on while the call is
     * really on the handset earpiece. */
    if (!strcmp(audio, "speaker") || !strcmp(audio, "earpiece")) {
        g_free(dialer->route);
        dialer->route = g_strdup(audio);
    } else if (!dialer->route) {
        dialer->route = g_strdup("earpiece");
    }
    if (dialer->network_label) {
        /* Map radiod's raw a{ss} values to a single honest status line. */
        const char *ims_txt =
            !strcasecmp(ims, "available") || !strcasecmp(ims, "registered") ||
            !strcasecmp(ims, "implemented") ? "IMS ready"
            : "IMS unavailable";
        const char *voice_txt =
            !strcasecmp(voice, "available") || !strcasecmp(voice, "registered") ? "VoLTE ready"
            : !strcasecmp(voice, "unavailable") ? "VoLTE unavailable"
            : "voice unknown";
        const char *audio_txt =
            !strcmp(call_audio, "speaker") ? "speaker"
            : !strcmp(call_audio, "earpiece") ? "earpiece"
            : "audio unknown";
        gchar *label = g_strdup_printf("LTE · %s · %s · %s · %s",
                                       registration, ims_txt, voice_txt, audio_txt);
        gtk_label_set_text(GTK_LABEL(dialer->network_label), label);
        g_free(label);
    }
    dialer_update_capabilities(dialer);
    gboolean valid = !strcmp(list, "received") || !strcmp(list, "empty");
    g_variant_unref(dict);
    if (getenv("NUXEL_DIALER_TRACE"))
        g_message("[DialerProbe] status valid=%d modem_ready=%d", valid, dialer->modem_ready);
    /* The status call is advisory; never overwrite a fresh GetCalls offer. */
    (void)valid;
    dialer_update_ui(dialer);
}

static void
native_refresh(gpointer user)
{
    NuxelDialer *dialer = user;
    if (dialer->refreshing) {
        dialer->refresh_again = TRUE;
    } else {
        dialer->refreshing = TRUE;
        nuxel_radio_call(&dialer->radio, "GetCalls", NULL, "call:status", native_calls, dialer);
    }
    if (!dialer->refresh_status_inflight) {
        dialer->refresh_status_inflight = TRUE;
        nuxel_radio_call(&dialer->radio, "GetVoiceStatus", NULL, NULL, native_status, dialer);
    }
}

static gboolean
native_poll(gpointer user)
{ native_refresh(user); return G_SOURCE_CONTINUE; }

static void
dialer_radio_changed(const char *signal, gpointer user)
{
    (void)signal;
    native_refresh(user);
}

static void
modem_connect(NuxelDialer *dialer)
{
    nuxel_radio_connect(&dialer->radio, "org.nuxel.Dialer", dialer_radio_changed, dialer);
    g_timeout_add_seconds(3, native_poll, dialer);
}

static void
native_command_done(GVariant *reply, const GError *error, gpointer user)
{
    NuxelDialer *dialer = user;
    dialer->command_pending = FALSE;
    gboolean accepted = FALSE;
    if (reply && g_variant_is_of_type(reply, G_VARIANT_TYPE("(b)")))
        g_variant_get(reply, "(b)", &accepted);
    if (error || !accepted) {
        dialer->offer_answered = FALSE;
        dialer->answer_submitted_id = 0;
    }
    if (error) {
        /* Radio1 refuses or fails a command: say exactly what it said, never
         * a fake "calling". */
        gtk_label_set_text(GTK_LABEL(dialer->call_status), error->message);
    } else if (!accepted) {
        gtk_label_set_text(GTK_LABEL(dialer->call_status), "Command rejected");
    } else if (dialer->in_call) {
        /* A refresh in flight may already have reported the new leg.  The
         * "waiting for call state" note (meant for the few ms before that
         * reply) must not overwrite the live state, or the status line jumps
         * back from "active" to "Command accepted..." after every call. */
        gtk_label_set_text(GTK_LABEL(dialer->call_status),
                           dialer->native_state ? dialer->native_state
                                                : "Command accepted");
    } else {
        gtk_label_set_text(GTK_LABEL(dialer->call_status),
                           "Command accepted; waiting for call state");
    }
    dialer_update_ui(dialer);
    native_refresh(dialer);
}

static void
native_command(NuxelDialer *dialer, const char *method, GVariant *args, const char *capability)
{
    if (getenv("NUXEL_DIALER_TRACE"))
        g_message("[DialerProbe] native_command %s pending=%d", method, dialer->command_pending);
    if (dialer->command_pending) return;
    if (!strcmp(method, "AnswerCallById")) {
        guint id = 0;
        g_variant_get(args, "(u)", &id);
        if (dialer->answer_submitted_id == id) { g_variant_ref_sink(args); g_variant_unref(args); return; }
        dialer->answer_submitted_id = id;
    }
    dialer->command_pending = TRUE;
    dialer_update_ui(dialer);
    nuxel_radio_call(&dialer->radio, method, args, capability, native_command_done, dialer);
}

static void
native_answer(GtkWidget *button, gpointer user)
{
    (void)button;
    NuxelDialer *dialer = user;
    if (!dialer->call_snapshot_valid) return;
    if (dialer->incoming && dialer->call_id)
        native_command(dialer, "AnswerCallById", g_variant_new("(u)", dialer->call_id), "call:initiate");
    else if (dialer->in_call && dialer->call_id)
        native_command(dialer, "HangupCallById", g_variant_new("(u)", dialer->call_id), "call:end");
}

static void
native_reject(GtkButton *button, gpointer user)
{
    (void)button;
    NuxelDialer *dialer = user;
    if (!dialer->call_snapshot_valid) return;
    if (dialer->incoming && dialer->call_id)
        native_command(dialer, "RejectCall", g_variant_new("(u)", dialer->call_id), "call:end");
    else if (dialer->offer_id)
        native_command(dialer, "RejectCall", g_variant_new("(u)", dialer->offer_id), "call:end");
}

static void
dialer_reset_call_audio_state(NuxelDialer *dialer)
{
    if (!dialer) return;
    /* Invalidate any in-flight route/mute reply from the previous call and
     * restore the per-call defaults.  radiod resets its software mute on
     * teardown and starts every new call on the earpiece. */
    dialer->audio_op_gen++;
    dialer->muted = FALSE;
    g_clear_pointer(&dialer->route_pending, g_free);
    dialer->route_req_gen = 0;
}

/* ---- in-call controls ----------------------------------------------------
 * The mute and earpiece/speaker route live in radiod's call audio plane
 * (SetMute / SetAudioRoute -> AMR/RTP audio plane + ALSA mixer path).
 * The buttons show exactly what radiod confirms; a rejected route change puts
 * the previous state back instead of pretending it switched. */
typedef struct {
    NuxelDialer *dialer;
    guint gen;        /* generation identifier captured at request time */
    enum { AUDIO_OP_ROUTE, AUDIO_OP_MUTE } kind;
    gchar *route;     /* route requested (owned, AUDIO_OP_ROUTE) */
    gboolean muted;   /* mute state requested (AUDIO_OP_MUTE only) */
} DialerAudioOp;

static void
dialer_audio_done(GVariant *reply, const GError *error, gpointer user)
{
    DialerAudioOp *op = user;
    NuxelDialer *dialer = op->dialer;
    gboolean ok = FALSE;
    if (reply) g_variant_get(reply, "(b)", &ok);

    /* Discard a reply that belongs to a previous call or a previous operation
     * generation: the route/mute state has moved on since this was issued. */
    if (op->gen != dialer->audio_op_gen) {
        g_free(op->route);
        g_free(op);
        return;
    }

    if (error || !ok) {
        /* Provider refused or failed.  For a route request, restore the last
         * CONFIRMED route (rollback), never leave the unconfirmed pending one;
         * for a mute request, restore the last confirmed mute. */
        if (error) gtk_label_set_text(GTK_LABEL(dialer->call_status), error->message);
        else gtk_label_set_text(GTK_LABEL(dialer->call_status),
                                "The call audio route was not changed");
        g_free(dialer->route_pending);
        dialer->route_pending = NULL;
        dialer_refresh_audio_controls(dialer);
        g_free(op->route);
        g_free(op);
        return;
    }

    if (op->kind == AUDIO_OP_ROUTE && op->route) {
        /* Provider confirmed the route: promote pending -> confirmed. */
        g_free(dialer->route);
        dialer->route = g_strdup(op->route);
        g_free(dialer->route_pending);
        dialer->route_pending = NULL;
    } else if (op->kind == AUDIO_OP_MUTE) {
        /* Provider confirmed the mute.  Mute is independent of route. */
        dialer->muted = op->muted;
    }

    g_free(op->route);
    g_free(op);
    dialer_refresh_audio_controls(dialer);
}

static void
dialer_send_route(NuxelDialer *dialer, const char *route)
{
    guint gen = ++dialer->audio_op_gen;
    DialerAudioOp *op = g_new0(DialerAudioOp, 1);
    op->dialer = dialer;
    op->gen = gen;
    op->kind = AUDIO_OP_ROUTE;
    op->route = g_strdup(route);
    /* Record the pending (requested) route; it is only promoted to confirmed
     * once the provider acknowledges. */
    g_free(dialer->route_pending);
    dialer->route_pending = g_strdup(route);
    dialer->route_req_gen = gen;
    nuxel_radio_call(&dialer->radio, "SetAudioRoute", g_variant_new("(s)", route),
                     "call:audio", dialer_audio_done, op);
}

static void
on_answer_offer(GtkButton *b, gpointer user)
{
    (void)b;
    NuxelDialer *dialer = user;
    if (!dialer) return;
    if (!nuxel_radio_available(&dialer->radio) || !dialer->call_snapshot_valid ||
        !dialer->offer_id || dialer->command_pending) return;
    /* AnswerCall in radiod picks the offered leg; the running call stays up
     * until the owner ends it, so the speaker toggle keeps acting on it.
     * Hide the button for this offer so a refresh cannot re-present it. */
    dialer->offer_answered = TRUE;
    if (dialer->answer_offer_button)
        gtk_widget_set_visible(dialer->answer_offer_button, FALSE);
    if (dialer->offer_id)
        native_command(dialer, "AnswerCallById", g_variant_new("(u)", dialer->offer_id), "call:initiate");
}

static void
dialer_send_mute(NuxelDialer *dialer, gboolean muted)
{
    guint gen = ++dialer->audio_op_gen;
    DialerAudioOp *op = g_new0(DialerAudioOp, 1);
    op->dialer = dialer;
    op->gen = gen;
    op->kind = AUDIO_OP_MUTE;
    op->muted = muted;
    nuxel_radio_call(&dialer->radio, "SetMute", g_variant_new("(b)", muted ? TRUE : FALSE),
                     "call:audio", dialer_audio_done, op);
}

static void
dialer_refresh_audio_controls(NuxelDialer *dialer)
{
    if (!dialer->speaker_button || !dialer->mute_button) return;
    /* Reflect the route radiod reports in GetVoiceStatus (audio_route): the
     * radio service's call audio plane is the single truth for earpiece vs
     * speaker, so the button never shows a route that was not applied. */
    dialer->audio_sync = TRUE;
    if (dialer->route && dialer->route[0])
        gtk_toggle_button_set_active(GTK_TOGGLE_BUTTON(dialer->speaker_button),
                                     g_strcmp0(dialer->route, "speaker") == 0);
    gtk_toggle_button_set_active(GTK_TOGGLE_BUTTON(dialer->mute_button), dialer->muted);
    dialer->audio_sync = FALSE;
}

static void
on_mute_toggled(GtkToggleButton *b, gpointer user)
{
    NuxelDialer *dialer = user;
    if (!dialer->in_call) {
        gtk_toggle_button_set_active(b, FALSE);
        return;
    }
    if (dialer->audio_sync) return;
    dialer->muted = gtk_toggle_button_get_active(b);
    /* Mute is independent of speaker selection.  Unmuting explicitly clears
     * the microphone mute and never re-requests an audio route: the confirmed
     * route stays exactly where it was. */
    dialer_send_mute(dialer, dialer->muted);
}

static void
on_speaker_toggled(GtkToggleButton *b, gpointer user)
{
    NuxelDialer *dialer = user;
    if (!dialer->in_call) {
        dialer->audio_sync = TRUE;
        gtk_toggle_button_set_active(b, FALSE);
        dialer->audio_sync = FALSE;
        return;
    }
    if (dialer->audio_sync) return;
    gboolean speaker = gtk_toggle_button_get_active(b);
    /* Request the new route WITHOUT optimistic overwrite: the button reflects
     * what the user asked for only as "pending"; the confirmed route only
     * changes when the provider acknowledges, and a rejection rolls back to
     * the last confirmed route.  Route and mute are independent. */
    dialer_send_route(dialer, speaker ? "speaker" : "earpiece");
}

/* ---- call recording (Record / Stop) ------------------------------------ */
typedef struct {
    NuxelDialer *dialer;
    gboolean starting;
} DialerRecordOp;

static void
dialer_record_done(GVariant *reply, const GError *error, gpointer user)
{
    DialerRecordOp *op = user;
    NuxelDialer *dialer = op->dialer;
    if (error) {
        gtk_label_set_text(GTK_LABEL(dialer->call_status), error->message);
        /* Roll the toggle back: recording did not change. */
        gtk_toggle_button_set_active(GTK_TOGGLE_BUTTON(dialer->record_button), !op->starting);
        return;
    }
    if (op->starting) {
        gtk_label_set_text(GTK_LABEL(dialer->call_status),
                           "Recording both call sides to WAV");
    } else {
        gchar *path = NULL;
        if (reply) g_variant_get(reply, "(s)", &path);
        if (path && path[0])
            gtk_label_set_text(GTK_LABEL(dialer->call_status),
                               g_strdup_printf("Recording saved: %s", path));
        else
            gtk_label_set_text(GTK_LABEL(dialer->call_status), "Recording stopped");
        g_free(path);
    }
    g_free(op);
}

static void
on_record_toggled(GtkToggleButton *b, gpointer user)
{
    NuxelDialer *dialer = user;
    if (!dialer->in_call) {
        gtk_toggle_button_set_active(b, FALSE);
        return;
    }
    gboolean start = gtk_toggle_button_get_active(b);
    DialerRecordOp *op = g_new0(DialerRecordOp, 1);
    op->dialer = dialer;
    op->starting = start;
    if (start) {
        gtk_button_set_label(GTK_BUTTON(b), "Stop");
        nuxel_radio_call(&dialer->radio, "StartCallRecording", NULL,
                         "call:audio", dialer_record_done, op);
    } else {
        gtk_button_set_label(GTK_BUTTON(b), "Rec");
        nuxel_radio_call(&dialer->radio, "StopCallRecording", NULL,
                         "call:audio", dialer_record_done, op);
    }
}


static gboolean
dialer_selftest_press(gpointer user)
{
    NuxelDialer *dialer = user;
    if (!dialer || !dialer->call_button || !dialer->display_label) return G_SOURCE_REMOVE;
    gtk_label_set_text(GTK_LABEL(dialer->display_label), g_getenv("NUXEL_SELFTEST_DIAL"));
    dialer_update_ui(dialer);
    if (!dialer->modem_ready) return G_SOURCE_CONTINUE;   /* wait for live status */
    /* Press the REAL on-screen call button: the same handler a finger runs. */
    g_signal_emit_by_name(dialer->call_button, "clicked");
    return G_SOURCE_REMOVE;
}

static gboolean
dialer_autodial_tick(gpointer user)
{
    NuxelDialer *dialer = user;
    static guint waits;
    if (!dialer || !dialer->display_label || !GTK_IS_LABEL(dialer->display_label)) {
        if (getenv("NUXEL_DIALER_TRACE"))
            g_message("[DialerProbe] autodial aborted: dialer=%p display=%p", (void*)dialer,
                      dialer ? (void*)dialer->display_label : NULL);
        return G_SOURCE_REMOVE;
    }
    if (dialer->in_call || dialer->command_pending) { waits = 0; return G_SOURCE_REMOVE; }
    if (!dialer->modem_ready || !nuxel_radio_available(&dialer->radio)) {
        /* Wait for registration AND an owned radio proxy.  A one-shot dial at
         * the first tick raced the async proxy setup (name-owner not yet
         * cached) and silently gave up, so the acceptance call never fired. */
        if (++waits > 30) { waits = 0; return G_SOURCE_REMOVE; }
        if (getenv("NUXEL_DIALER_TRACE"))
            g_message("[DialerProbe] autodial waiting (reg=%d radio=%d, %u)",
                      dialer->modem_ready, nuxel_radio_available(&dialer->radio), waits);
        return G_SOURCE_CONTINUE;
    }
    waits = 0;
    dialer_initiate_call(dialer);
    /* dialer_initiate_call issues a Dial and sets command_pending; the next
     * tick (2 s) sees command_pending and removes the source.  If it returned
     * without arming (still no radio), keep retrying. */
    if (dialer->command_pending)
        return G_SOURCE_REMOVE;
    return G_SOURCE_CONTINUE;
}

static void
dialer_set_in_call_layout(NuxelDialer *dialer, gboolean in_call)
{
    if (!dialer->keypad_grid || !dialer->in_call_box) return;
    gtk_widget_set_visible(dialer->keypad_grid, !in_call);
    gtk_widget_set_visible(dialer->in_call_box, in_call);
    if (dialer->call_action_box)
        gtk_widget_set_visible(dialer->call_action_box, !in_call);
    /* The DTMF pad visibility is owned by the Keypad toggle, NOT by layout
     * refreshes: the pad must stay open until the keypad button is pressed
     * again.  Layout switches only hide it when the call itself is gone. */
    if (!in_call) {
        if (dialer->in_call_keypad) gtk_widget_set_visible(dialer->in_call_keypad, FALSE);
        if (dialer->keypad_button) {
            dialer->audio_sync = TRUE;
            gtk_toggle_button_set_active(GTK_TOGGLE_BUTTON(dialer->keypad_button), FALSE);
            dialer->audio_sync = FALSE;
        }
        if (dialer->in_call_digits)
            gtk_label_set_text(GTK_LABEL(dialer->in_call_digits), "");
        if (dialer->duration_label)
            gtk_label_set_text(GTK_LABEL(dialer->duration_label), "");
        if (dialer->record_button) {
            dialer->audio_sync = TRUE;
            gtk_toggle_button_set_active(GTK_TOGGLE_BUTTON(dialer->record_button), FALSE);
            gtk_button_set_label(GTK_BUTTON(dialer->record_button), "Rec");
            dialer->audio_sync = FALSE;
        }
    }
}

/* ============================================================
 * Dialer logic
 * ============================================================ */

/* Keypad edits own the dial display.  They never call dialer_update_ui():
 * that routine also repaints the call button / in-call controls from radio
 * state, and the old handler reached it from the button's "clicked" signal
 * while the periodic Radio1 status chain was mid-refresh.  Coupling a keypad
 * tap to the network refresh is what produced the first-digit crash: the tap
 * must only gate the call button on whether there is a number. */
static gboolean
dialer_ready(NuxelDialer *dialer)
{
    return dialer && dialer->display_label && GTK_IS_LABEL(dialer->display_label) &&
           dialer->window && GTK_IS_WINDOW(dialer->window);
}

static void
dialer_sync_call_button(NuxelDialer *dialer)
{
    if (!dialer_ready(dialer) || !dialer->call_button || !GTK_IS_BUTTON(dialer->call_button))
        return;
    const gchar *number = gtk_label_get_text(GTK_LABEL(dialer->display_label));
    gtk_widget_set_sensitive(dialer->call_button,
                             !dialer->command_pending && ((number && *number) || dialer->in_call));
}

static void
dialer_append_digit(NuxelDialer *dialer, const gchar *digit)
{
    if (!dialer_ready(dialer) || !digit || !*digit) return;
    /* current_number is the single source of truth for the pre-call number.
     * The display label is recomputed from it on every refresh, so appending
     * must update the field too -- otherwise the periodic GetCalls/autodial
     * refresh (every ~2-3 s) wipes the digits the owner just typed. */
    const gchar *current = dialer->current_number ? dialer->current_number : "";
    gsize len = strlen(current);
    if (len >= 20) return;
    gchar *new_text = g_strconcat(current, digit, NULL);
    g_free(dialer->current_number);
    dialer->current_number = new_text;
    dialer_refresh_display(dialer);
}

/* GTK "clicked" callbacks: first argument is the button, the dialer is the
 * user data.  Never pass the button through as the dialer. */
static void
on_clear_clicked(GtkButton *button, gpointer user)
{
    (void)button;
    if (user) dialer_clear(user);
}

static void
on_backspace_clicked(GtkButton *button, gpointer user)
{
    (void)button;
    if (user) dialer_backspace(user);
}

static void
dialer_clear(NuxelDialer *dialer)
{
    if (!dialer_ready(dialer)) return;
    /* Clear the authoritative number (not just the label) so the next
     * periodic refresh does not resurrect the erased digits.  In-call, this
     * clears only the pre-call number and the DTMF trail is emptied. */
    g_free(dialer->current_number);
    dialer->current_number = NULL;
    g_free(dialer->dtmf_digits);
    dialer->dtmf_digits = NULL;
    dialer_refresh_display(dialer);
}

static void
dialer_backspace(NuxelDialer *dialer)
{
    if (!dialer_ready(dialer)) return;
    const gchar *current = dialer->current_number ? dialer->current_number : "";
    gint len = strlen(current);
    if (len > 0) {
        gchar *new_text = g_strndup(current, len - 1);
        g_free(dialer->current_number);
        dialer->current_number = new_text;
    }
    dialer_refresh_display(dialer);
}

/* Recompute the dial display as number + in-call DTMF digits.  Out of a call
 * (or before connect) the number alone shows; once a call is up, each pressed
 * digit is appended so the owner sees "1200" become "12005" etc. */
static void
dialer_refresh_display(NuxelDialer *dialer)
{
    if (!dialer_ready(dialer)) return;
    const gchar *num = dialer->current_number ? dialer->current_number : "";
    const gchar *dtmf = dialer->dtmf_digits ? dialer->dtmf_digits : "";
    gchar *text = g_strconcat(num, dtmf, NULL);
    gtk_label_set_text(GTK_LABEL(dialer->display_label), text);
    g_free(text);
    dialer_sync_call_button(dialer);
}

static void
on_call_button(GtkWidget *button, gpointer user)
{
    (void)button;
    NuxelDialer *dialer = user;
    if (dialer->in_call) return;   /* the red hang-up button is the only end */
    dialer_initiate_call(dialer);
}

static void
dialer_initiate_call(NuxelDialer *dialer)
{
    /* The Phone app is a single instance; if the window was already built by
     * another activation (a second launch request), the widgets are valid.  A
     * NULL/critical widget means the window is mid-build: report it instead of
     * calling GTK with invalid objects. */
    if (!dialer || !dialer->display_label || !GTK_IS_LABEL(dialer->display_label) ||
        !dialer->call_status || !GTK_IS_LABEL(dialer->call_status)) return;
    const char *number = gtk_label_get_text(GTK_LABEL(dialer->display_label));
    if (!number || !*number) return;
    if (!nuxel_radio_available(&dialer->radio)) {
        gtk_label_set_text(GTK_LABEL(dialer->call_status), "Native call service unavailable");
        return;
    }
    if (!dialer->modem_ready) {
        gtk_label_set_text(GTK_LABEL(dialer->call_status), "No voice network registered");
        return;
    }
    /* Qualification guard: this build is intentionally scoped to the one
     * owner-approved test destination.  Incoming calls and in-call DTMF are
     * separate paths and remain available. */
    if (strcmp(number, "1200") != 0) {
        gtk_label_set_text(GTK_LABEL(dialer->call_status),
                           "Only 1200 is permitted in this qualification build");
        return;
    }
    if (getenv("NUXEL_DIALER_TRACE"))
        g_message("[DialerProbe] initiate modem_ready=%d pending=%d", dialer->modem_ready, dialer->command_pending);
    native_command(dialer, "Dial", g_variant_new("(s)", number), "call:initiate");
}


static void
dialer_update_ui(NuxelDialer *dialer)
{
    if (!dialer || !dialer->display_label || !GTK_IS_LABEL(dialer->display_label) ||
        !dialer->call_button || !GTK_IS_BUTTON(dialer->call_button)) return;
    const gchar *number = gtk_label_get_text(GTK_LABEL(dialer->display_label));
    gboolean has_number = (number && strlen(number) > 0);
    (void)has_number;
    /* Exactly ONE hang-up control: the red button below.  The keypad action
     * stays the green call button; it is disabled while a call is up so it
     * can never start a second call or turn red. */
    gtk_button_set_label(GTK_BUTTON(dialer->call_button), "📞");
    gtk_widget_remove_css_class(dialer->call_button, "nuxel-end");
    gtk_widget_add_css_class(dialer->call_button, "nuxel-call");
    gtk_widget_set_sensitive(dialer->call_button,
                             !dialer->command_pending && has_number && !dialer->in_call);
    if (dialer->end_button) {
        /* ONE control only.  While ringing it answers; otherwise it is the
         * single red Hang up button (the call keypad keeps the green key). */
        gtk_button_set_label(GTK_BUTTON(dialer->end_button),
                             dialer->incoming ? "Answer" : "Hang up");
        gtk_widget_remove_css_class(dialer->end_button,
                                    dialer->incoming ? "nuxel-end" : "nuxel-call");
        gtk_widget_add_css_class(dialer->end_button,
                                 dialer->incoming ? "nuxel-call" : "nuxel-end");
        gtk_widget_set_visible(dialer->end_button, dialer->in_call);
        gtk_widget_set_sensitive(dialer->end_button, !dialer->command_pending && dialer->call_snapshot_valid &&
            !(dialer->incoming && dialer->answer_submitted_id == dialer->call_id));
    }
    if (dialer->reject_button) {
        gtk_widget_set_visible(dialer->reject_button, dialer->in_call && (dialer->incoming || dialer->offer_id));
        gtk_widget_set_sensitive(dialer->reject_button, !dialer->command_pending && dialer->call_snapshot_valid);
    }
    dialer_update_capabilities(dialer);
}

/* ============================================================
 * UI
 * ============================================================ */

static const char *DIALER_CSS =
    "window { background-color: #0b0f15; color: #e9f2f6; }"
    ".nuxel-page { background-color: #0b0f15; color: #e9f2f6; }"
    ".nuxel-head { padding: 14px 16px 10px; }"
    ".nuxel-title { font-size: 19px; font-weight: 700; color: #00e5ef; }"
    ".nuxel-panel { background-color: #060b10; background-image: linear-gradient(to bottom, #101b24, #060b10 28%); border: 1px solid #526370; border-top-color: #00b7c1; border-bottom-color: #00b7c1; border-radius: 6px; box-shadow: inset 0 0 0 2px #111b23; margin: 0 12px 12px 12px; padding: 11px; }"
    ".nuxel-row { background-color: #1a212b; background-image: linear-gradient(to bottom, #262f3b, #151b23); border: 1px solid #3b4b59; border-left: 3px solid #00b7c1; border-radius: 5px; padding: 10px; margin: 4px; }"
    ".nuxel-row-title { font-weight: 700; font-size: 15px; color: #e9f2f6; }"
    ".dim { color: #a5b8c6; font-size: 12px; }"
    ".nuxel-panel .dim { color: #8edce1; }"
    ".nuxel-display { font-family: monospace; font-size: 34px; font-weight: 700; color: #00e5ef; padding: 12px 0 4px 0; }"
    "button.nuxel-digit, button.nuxel-action, .nuxel-tabs button { background-color: #202833; background-image: linear-gradient(to bottom, #303b48, #212a35 45%, #151b23); color: #e9f2f6; border: 1px solid #536471; border-bottom-color: #10151c; border-radius: 6px; box-shadow: inset 0 1px #70808b, inset 0 -2px #0b1017; text-shadow: none; }"
    "button.nuxel-digit { min-width: 64px; min-height: 58px; padding: 4px 6px; font-size: 24px; font-weight: 700; }"
    "button.nuxel-digit .dim { color: #72d8df; font-size: 11px; font-weight: 600; }"
    "button.nuxel-action { min-width: 42px; min-height: 44px; font-size: 15px; padding: 4px 6px; }"
    "button.nuxel-call, button.nuxel-end { border: 1px solid #79faff; border-radius: 8px; min-width: 68px; min-height: 68px; padding: 0 6px; font-weight: 700; text-shadow: none; box-shadow: inset 0 1px #b4fcff, inset 0 -2px #008c98; }"
    "button.nuxel-call { background-color: #00dce8; background-image: linear-gradient(to bottom, #42f4f7, #00dce8 45%, #00aebf); color: #061316; font-size: 26px; }"
    "button.nuxel-end { background-color: #b62d43; background-image: linear-gradient(to bottom, #e64a58, #b62d43 50%, #8b2032); color: #fff5f5; border-color: #ff8290; box-shadow: inset 0 1px #ff9ca7, inset 0 -2px #771726; font-size: 18px; }"
    "button.nuxel-digit:hover, button.nuxel-action:hover, .nuxel-tabs button:hover { background-image: linear-gradient(to bottom, #374652, #20343d); border-color: #00cbd5; }"
    "button.nuxel-digit:active, button.nuxel-action:active, .nuxel-tabs button:active { background-image: linear-gradient(to bottom, #09272c, #16414a); border-color: #00e5ef; box-shadow: inset 0 2px 3px #071015; }"
    "button.nuxel-call:hover { background-image: linear-gradient(to bottom, #8effff, #00c8d6); }"
    "button.nuxel-call:active { background-image: linear-gradient(to bottom, #009da9, #00dce8); }"
    "button.nuxel-end:hover { background-image: linear-gradient(to bottom, #f86572, #bd3145); }"
    "button.nuxel-end:active { background-image: linear-gradient(to bottom, #8b2032, #d83b4e); }"
    "button.nuxel-action:checked, .nuxel-tabs button:checked { background-color: #103139; background-image: linear-gradient(to bottom, #193e47, #10282f); border-color: #00e5ef; color: #80f5fa; box-shadow: inset 0 -2px #00cbd5; }"
    "button.nuxel-digit:focus-visible, button.nuxel-action:focus-visible, button.nuxel-call:focus-visible, button.nuxel-end:focus-visible, .nuxel-tabs button:focus-visible { outline: 2px solid #e9f2f6; outline-offset: -4px; }"
    "button.nuxel-digit:disabled, button.nuxel-action:disabled, button.nuxel-call:disabled, button.nuxel-end:disabled, .nuxel-tabs button:disabled { background-color: #242c34; background-image: none; border-color: #48535e; color: #8995a1; box-shadow: none; }"
    ".nuxel-tabs { padding: 0 0 4px 0; }"
    ".nuxel-tabs button { min-height: 36px; padding: 3px 8px; font-size: 15px; font-weight: 700; }"
    ".nuxel-badge { background: #35291a; color: #ffcb77; border-radius: 4px; padding: 2px 9px; font-size: 11px; font-weight: 700; }"
    ".nuxel-page listbox, .nuxel-page listbox row, .nuxel-page scrolledwindow { background-color: transparent; }"
    ".nuxel-page scrollbar slider { background-color: #00aebf; border-radius: 4px; }";

/* "clicked" passes the BUTTON as the first argument; the digit lives on the
 * button's "digit" data.  The old wiring handed "clicked" straight to
 * dialer_append_digit(), which then treated the button and the dialer struct as
 * these two strings and appended garbage/crashed on the first key. */
static void
on_digit_clicked(GtkButton *button, gpointer user)
{
    NuxelDialer *dialer = user;
    const gchar *digit = g_object_get_data(G_OBJECT(button), "digit");
    if (digit) dialer_append_digit(dialer, digit);
}

static GtkWidget *
create_digit_button(NuxelDialer *dialer, const gchar *digit, const gchar *subtitle)
{
    GtkWidget *button = gtk_button_new();
    GtkWidget *box = gtk_box_new(GTK_ORIENTATION_VERTICAL, 0);
    GtkWidget *label = gtk_label_new(digit);
    gtk_widget_set_size_request(button, 80, 76);
    gtk_widget_add_css_class(button, "nuxel-digit");
    gtk_box_append(GTK_BOX(box), label);
    if (subtitle && *subtitle) {
        GtkWidget *sub = gtk_label_new(subtitle);
        gtk_widget_add_css_class(sub, "dim");
        gtk_box_append(GTK_BOX(box), sub);
    }
    gtk_button_set_child(GTK_BUTTON(button), box);
    g_object_set_data_full(G_OBJECT(button), "digit", g_strdup(digit), g_free);
    g_signal_connect(button, "clicked", G_CALLBACK(on_digit_clicked), dialer);
    return button;
}

static void
dialer_render_log(NuxelDialer *dialer)
{
    GtkWidget *list = dialer->call_log_list;
    if (!list) return;
    GtkWidget *child = gtk_widget_get_first_child(list);
    while (child) {
        GtkWidget *next = gtk_widget_get_next_sibling(child);
        gtk_list_box_remove(GTK_LIST_BOX(list), child);
        child = next;
    }
    if (nuxel_phone_store_load(&dialer->store, dialer->store_path) < 0) return;
    size_t shown = 0;
    for (size_t i = dialer->store.n_calls; i > 0 && shown < 50; i--, shown++) {
        NuxelCall *call = &dialer->store.calls[i - 1];
        GtkWidget *row = gtk_box_new(GTK_ORIENTATION_HORIZONTAL, 10);
        gtk_widget_add_css_class(row, "nuxel-row");
        const gchar *arrow = !strcmp(call->direction, "in") ? "↓" : "↑";
        gchar *title = g_strdup_printf("%s  %s", arrow,
            call->name[0] ? call->name : call->number);
        GtkWidget *name = gtk_label_new(title);
        g_free(title);
        gtk_widget_add_css_class(name, "nuxel-row-title");
        gtk_label_set_xalign(GTK_LABEL(name), 0.0);
        gtk_widget_set_hexpand(name, TRUE);
        gtk_label_set_ellipsize(GTK_LABEL(name), PANGO_ELLIPSIZE_END);
        gtk_box_append(GTK_BOX(row), name);
        gchar *when = NULL;
        if (call->started_at > 0) {
            GDateTime *dt = g_date_time_new_from_unix_local(call->started_at);
            when = dt ? g_date_time_format(dt, "%H:%M") : NULL;
            if (dt) g_date_time_unref(dt);
        }
        GtkWidget *state = gtk_label_new(when ? when : call->state);
        gtk_widget_add_css_class(state, "dim");
        gtk_box_append(GTK_BOX(row), state);
        g_free(when);
        gtk_list_box_append(GTK_LIST_BOX(list), row);
    }
    if (dialer->call_log_empty)
        gtk_widget_set_visible(dialer->call_log_empty, shown == 0);
}

/* ---- in-call DTMF keypad ------------------------------------------------
 * Digits are sent as RFC 4733 telephone-events over the live media stream
 * (SendDtmf).  The keypad is the SAME 3x4 pad as the dialer, only its target
 * changes; the dial string and the call are never modified by a DTMF tone. */
static void
on_in_call_digit(GtkButton *button, gpointer user)
{
    NuxelDialer *dialer = user;
    const gchar *digit = g_object_get_data(G_OBJECT(button), "digit");
    if (!dialer || !dialer->in_call || !digit || !*digit) return;
    nuxel_radio_call(&dialer->radio, "SendDtmf", g_variant_new("(s)", digit),
                     "call:audio", NULL, NULL);
    /* Append to the in-call digit sequence, trim to 24 chars keeping the
     * tail, and repaint BOTH the keypad strip and the main number display so
     * the digit appears right after the number being called. */
    const gchar *cur = dialer->dtmf_digits ? dialer->dtmf_digits : "";
    gchar *next = g_strconcat(cur, digit, NULL);
    gsize len = strlen(next);
    if (len > 24) {
        gchar *trim = g_strdup(next + (len - 24));
        g_free(next);
        next = trim;
    }
    g_free(dialer->dtmf_digits);
    dialer->dtmf_digits = next;
    if (dialer->in_call_digits)
        gtk_label_set_text(GTK_LABEL(dialer->in_call_digits), dialer->dtmf_digits);
    dialer_refresh_display(dialer);
}

static GtkWidget *
create_in_call_digit(NuxelDialer *dialer, const gchar *digit)
{
    GtkWidget *b = gtk_button_new_with_label(digit);
    gtk_widget_add_css_class(b, "nuxel-digit");
    g_object_set_data_full(G_OBJECT(b), "digit", g_strdup(digit), g_free);
    g_signal_connect(b, "clicked", G_CALLBACK(on_in_call_digit), dialer);
    return b;
}

static void
on_keypad_toggled(GtkToggleButton *b, gpointer user)
{
    NuxelDialer *dialer = user;
    if (!dialer || !dialer->in_call_keypad) return;
    if (dialer->audio_sync) return;
    if (!dialer->in_call) { gtk_toggle_button_set_active(b, FALSE); return; }
    gtk_widget_set_visible(dialer->in_call_keypad,
                           gtk_toggle_button_get_active(b));
}

static GtkWidget *
build_dialer_page(NuxelDialer *dialer)
{
    GtkWidget *page = gtk_box_new(GTK_ORIENTATION_VERTICAL, 0);
    gtk_widget_add_css_class(page, "nuxel-page");

    /* Keypad card */
    GtkWidget *panel = gtk_box_new(GTK_ORIENTATION_VERTICAL, 0);
    gtk_widget_add_css_class(panel, "nuxel-panel");

    dialer->display_label = gtk_label_new("");
    gtk_label_set_selectable(GTK_LABEL(dialer->display_label), TRUE);
    gtk_widget_add_css_class(dialer->display_label, "nuxel-display");
    gtk_widget_set_halign(dialer->display_label, GTK_ALIGN_CENTER);
    gtk_label_set_ellipsize(GTK_LABEL(dialer->display_label), PANGO_ELLIPSIZE_END);
    gtk_label_set_max_width_chars(GTK_LABEL(dialer->display_label), 16);
    gtk_box_append(GTK_BOX(panel), dialer->display_label);

    dialer->call_status = gtk_label_new("No active call");
    gtk_widget_add_css_class(dialer->call_status, "dim");
    gtk_widget_set_halign(dialer->call_status, GTK_ALIGN_CENTER);
    gtk_label_set_wrap(GTK_LABEL(dialer->call_status), TRUE);
    gtk_label_set_justify(GTK_LABEL(dialer->call_status), GTK_JUSTIFY_CENTER);
    gtk_box_append(GTK_BOX(panel), dialer->call_status);

    /* Live call duration (mm:ss), shown only while a call is connected. */
    dialer->duration_label = gtk_label_new("");
    gtk_widget_add_css_class(dialer->duration_label, "nuxel-display");
    gtk_widget_set_halign(dialer->duration_label, GTK_ALIGN_CENTER);
    gtk_box_append(GTK_BOX(panel), dialer->duration_label);

    gtk_box_append(GTK_BOX(page), panel);

    GtkWidget *grid = gtk_grid_new();
    dialer->keypad_grid = grid;
    gtk_grid_set_row_spacing(GTK_GRID(grid), 8);
    gtk_grid_set_column_spacing(GTK_GRID(grid), 8);
    gtk_widget_set_halign(grid, GTK_ALIGN_CENTER);
    gtk_widget_set_margin_top(grid, 4);
    const gchar *keys[] = {
        "1", "", "2", "ABC", "3", "DEF",
        "4", "GHI", "5", "JKL", "6", "MNO",
        "7", "PQRS", "8", "TUV", "9", "WXYZ",
        "*", "", "0", "+", "#", "",
    };
    int n_keys = sizeof(keys) / sizeof(keys[0]);
    for (int i = 0; i < n_keys; i += 2) {
        int row = (i / 2) / 3;
        int col = (i / 2) % 3;
        GtkWidget *btn = create_digit_button(dialer, keys[i], keys[i + 1]);
        gtk_grid_attach(GTK_GRID(grid), btn, col, row, 1, 1);
    }
    gtk_box_append(GTK_BOX(page), grid);

    /* Call actions */
    GtkWidget *call_box = gtk_box_new(GTK_ORIENTATION_HORIZONTAL, 18);
    gtk_widget_set_halign(call_box, GTK_ALIGN_CENTER);
    gtk_widget_set_margin_top(call_box, 12);
    gtk_widget_set_margin_bottom(call_box, 8);
    GtkWidget *clear_btn = gtk_button_new_with_label("Clear");
    gtk_widget_add_css_class(clear_btn, "nuxel-action");
    /* GTK hands the BUTTON as the first argument; wiring dialer_clear() (which
     * takes the dialer) straight to "clicked" made the button pointer the
     * dialer and SEGV'd the whole app on every Clear tap. */
    g_signal_connect(clear_btn, "clicked", G_CALLBACK(on_clear_clicked), dialer);
    gtk_box_append(GTK_BOX(call_box), clear_btn);
    dialer->call_button = gtk_button_new_with_label("📞");
    gtk_widget_add_css_class(dialer->call_button, "nuxel-call");
    gtk_widget_set_size_request(dialer->call_button, 72, 72);
    gtk_widget_set_tooltip_text(dialer->call_button, "Call (VoLTE voice pending)");
    g_signal_connect(dialer->call_button, "clicked", G_CALLBACK(on_call_button), dialer);
    gtk_box_append(GTK_BOX(call_box), dialer->call_button);
    dialer->call_action_box = call_box;
    GtkWidget *backspace_btn = gtk_button_new_with_label("←");
    gtk_widget_add_css_class(backspace_btn, "nuxel-action");
    /* Same callback-contract fix as Clear above: backspace tapped the app. */
    g_signal_connect(backspace_btn, "clicked", G_CALLBACK(on_backspace_clicked), dialer);
    gtk_box_append(GTK_BOX(call_box), backspace_btn);
    gtk_box_append(GTK_BOX(page), call_box);

    /* In-call controls: mute and earpiece<->speaker.  Hidden until GetCalls
     * reports an active call. */
    dialer->in_call_box = gtk_box_new(GTK_ORIENTATION_HORIZONTAL, 8);
    gtk_widget_set_halign(dialer->in_call_box, GTK_ALIGN_CENTER);
    gtk_widget_set_margin_top(dialer->in_call_box, 2);
    gtk_widget_set_margin_bottom(dialer->in_call_box, 6);
    dialer->mute_button = gtk_toggle_button_new_with_label("Mute");
    gtk_widget_add_css_class(dialer->mute_button, "nuxel-action");
    g_signal_connect(dialer->mute_button, "toggled", G_CALLBACK(on_mute_toggled), dialer);
    gtk_box_append(GTK_BOX(dialer->in_call_box), dialer->mute_button);
    dialer->speaker_button = gtk_toggle_button_new_with_label("Spkr");
    gtk_widget_add_css_class(dialer->speaker_button, "nuxel-action");
    gtk_widget_set_tooltip_text(dialer->speaker_button, "Switch call audio between earpiece and speaker");
    g_signal_connect(dialer->speaker_button, "toggled", G_CALLBACK(on_speaker_toggled), dialer);
    gtk_box_append(GTK_BOX(dialer->in_call_box), dialer->speaker_button);
    dialer->keypad_button = gtk_toggle_button_new_with_label("Keys");
    gtk_widget_add_css_class(dialer->keypad_button, "nuxel-action");
    gtk_widget_set_tooltip_text(dialer->keypad_button, "Show the in-call keypad (DTMF)");
    g_signal_connect(dialer->keypad_button, "toggled", G_CALLBACK(on_keypad_toggled), dialer);
    gtk_box_append(GTK_BOX(dialer->in_call_box), dialer->keypad_button);
    dialer->record_button = gtk_toggle_button_new_with_label("Rec");
    gtk_widget_add_css_class(dialer->record_button, "nuxel-action");
    gtk_widget_set_tooltip_text(dialer->record_button, "Record both call sides to a WAV file");
    g_signal_connect(dialer->record_button, "toggled", G_CALLBACK(on_record_toggled), dialer);
    gtk_box_append(GTK_BOX(dialer->in_call_box), dialer->record_button);
    /* Which call the call controls act on.  Answering no longer silently
     * jumps to the newest (offered) leg: the owner picks the waiting call. */
    dialer->answer_offer_button = gtk_button_new_with_label("Answer waiting");
    gtk_widget_add_css_class(dialer->answer_offer_button, "nuxel-action");
    gtk_widget_set_tooltip_text(dialer->answer_offer_button,
                                "Accept the call that is waiting while this call is up");
    g_signal_connect(dialer->answer_offer_button, "clicked", G_CALLBACK(on_answer_offer), dialer);
    gtk_box_append(GTK_BOX(dialer->in_call_box), dialer->answer_offer_button);
    gtk_widget_set_visible(dialer->answer_offer_button, FALSE);
    gtk_widget_set_visible(dialer->in_call_box, FALSE);

    gtk_box_append(GTK_BOX(page), dialer->in_call_box);

    /* In-call DTMF pad + the digits sent so far; hidden until Keypad is on. */
    dialer->in_call_keypad = gtk_box_new(GTK_ORIENTATION_VERTICAL, 6);
    gtk_widget_set_halign(dialer->in_call_keypad, GTK_ALIGN_CENTER);
    dialer->in_call_digits = gtk_label_new("");
    gtk_widget_add_css_class(dialer->in_call_digits, "nuxel-display");
    gtk_widget_set_halign(dialer->in_call_digits, GTK_ALIGN_CENTER);
    gtk_box_append(GTK_BOX(dialer->in_call_keypad), dialer->in_call_digits);
    GtkWidget *icg = gtk_grid_new();
    gtk_grid_set_row_spacing(GTK_GRID(icg), 6);
    gtk_grid_set_column_spacing(GTK_GRID(icg), 6);
    const gchar *ick[] = { "1", "2", "3", "4", "5", "6", "7", "8", "9", "*", "0", "#" };
    for (int i = 0; i < 12; i++)
        gtk_grid_attach(GTK_GRID(icg), create_in_call_digit(dialer, ick[i]),
                        i % 3, i / 3, 1, 1);
    gtk_box_append(GTK_BOX(dialer->in_call_keypad), icg);
    gtk_widget_set_visible(dialer->in_call_keypad, FALSE);
    gtk_box_append(GTK_BOX(page), dialer->in_call_keypad);

    dialer->end_button = gtk_button_new_with_label("Answer");
    gtk_widget_add_css_class(dialer->end_button, "nuxel-call");
    g_signal_connect(dialer->end_button, "clicked", G_CALLBACK(native_answer), dialer);
    gtk_widget_set_visible(dialer->end_button, FALSE);
    gtk_widget_set_halign(dialer->end_button, GTK_ALIGN_CENTER);
    gtk_box_append(GTK_BOX(page), dialer->end_button);
    dialer->reject_button = gtk_button_new_with_label("Decline");
    gtk_widget_add_css_class(dialer->reject_button, "nuxel-end");
    gtk_widget_set_halign(dialer->reject_button, GTK_ALIGN_CENTER);
    g_signal_connect(dialer->reject_button, "clicked", G_CALLBACK(native_reject), dialer);
    gtk_widget_set_visible(dialer->reject_button, FALSE);
    gtk_box_append(GTK_BOX(page), dialer->reject_button);

    dialer->capability_label = gtk_label_new("Modem status unknown - not probed yet.");
    gtk_label_set_wrap(GTK_LABEL(dialer->capability_label), TRUE);
    gtk_label_set_justify(GTK_LABEL(dialer->capability_label), GTK_JUSTIFY_CENTER);
    gtk_widget_set_margin_start(dialer->capability_label, 16);
    gtk_widget_set_margin_end(dialer->capability_label, 16);
    gtk_widget_add_css_class(dialer->capability_label, "dim");
    gtk_box_append(GTK_BOX(page), dialer->capability_label);

    dialer->network_label = gtk_label_new("Network · status pending");
    gtk_widget_add_css_class(dialer->network_label, "dim");
    gtk_widget_set_halign(dialer->network_label, GTK_ALIGN_CENTER);
    gtk_widget_set_margin_bottom(dialer->network_label, 6);
    gtk_box_append(GTK_BOX(page), dialer->network_label);
    return page;
}

static GtkWidget *
build_recents_page(NuxelDialer *dialer)
{
    GtkWidget *page = gtk_box_new(GTK_ORIENTATION_VERTICAL, 0);
    gtk_widget_add_css_class(page, "nuxel-page");
    /* NO app title row on the Recents page either: the owner's single top bar
     * is the shell bar (nuxel-statusbar) shown on the desktop.  The old
     * "Recents" title row under it read as a second/wrong top bar.  The page
     * starts directly with the call log. */

    dialer->call_log_list = gtk_list_box_new();
    gtk_list_box_set_selection_mode(GTK_LIST_BOX(dialer->call_log_list), GTK_SELECTION_NONE);
    GtkWidget *scroll = gtk_scrolled_window_new();
    gtk_scrolled_window_set_policy(GTK_SCROLLED_WINDOW(scroll), GTK_POLICY_NEVER, GTK_POLICY_AUTOMATIC);
    gtk_scrolled_window_set_child(GTK_SCROLLED_WINDOW(scroll), dialer->call_log_list);
    gtk_widget_set_vexpand(scroll, TRUE);
    gtk_box_append(GTK_BOX(page), scroll);
    dialer->call_log_empty = gtk_label_new("No recent calls");
    gtk_widget_add_css_class(dialer->call_log_empty, "dim");
    gtk_widget_set_margin_top(dialer->call_log_empty, 24);
    gtk_box_append(GTK_BOX(page), dialer->call_log_empty);
    return page;
}

static void
on_tab_keypad(GtkToggleButton *b, gpointer user)
{
    NuxelDialer *dialer = user;
    if (gtk_toggle_button_get_active(b))
        gtk_stack_set_visible_child_name(GTK_STACK(dialer->stack), "keypad");
}

static void
on_tab_recents(GtkToggleButton *b, gpointer user)
{
    NuxelDialer *dialer = user;
    if (gtk_toggle_button_get_active(b)) {
        dialer_render_log(dialer);
        gtk_stack_set_visible_child_name(GTK_STACK(dialer->stack), "recents");
    }
}

/* ============================================================
 * Shell chrome safe area (ONE top bar + triple-button dock)
 * ============================================================
 * The shell's nuxel-statusbar (top) and nuxel-navdock (bottom) are OVERLAY
 * layer-shell surfaces mapped for the whole unlocked session.  Phone is a
 * fullscreen toplevel, so its first/last row must stay clear of both bands:
 *   * top   = the native bar height + a small breathing gap.  The app has NO
 *             header of its own (the owner: "REMOVE that top bar"; the shell
 *             bar is the only top bar, and it is the same bar as on Home).
 *   * bottom = the full three-button dock so the buttons are never covered.
 * Reserving insets is presentation only: no second bar is drawn here.
 */
#define NUXEL_SHELL_BAR_INSET 44
#define NUXEL_SHELL_DOCK_INSET 68

static void nuxel_safe_area_reserve(GtkWidget *w)
{
    gtk_widget_set_margin_top(w, NUXEL_SHELL_BAR_INSET);
    gtk_widget_set_margin_bottom(w, NUXEL_SHELL_DOCK_INSET);
}

/* ============================================================
 * Entry point
 * ============================================================ */

static void
activate_cb(GtkApplication *app, gpointer user_data)
{
    (void)user_data;
    GtkWindow *existing = gtk_application_get_active_window(app);
    if (existing) { gtk_window_present(existing); return; }
    NuxelDialer *dialer = g_new0(NuxelDialer, 1);

    GtkCssProvider *provider = gtk_css_provider_new();
    gtk_css_provider_load_from_string(provider, DIALER_CSS);
    gtk_style_context_add_provider_for_display(gdk_display_get_default(),
        GTK_STYLE_PROVIDER(provider), GTK_STYLE_PROVIDER_PRIORITY_APPLICATION);
    g_object_unref(provider);

    /* Plain toplevel, NOT adw_application_window_new(): the libadwaita header
     * bar was the extra top bar over the phone. */
    dialer->window = gtk_application_window_new(GTK_APPLICATION(app));
    /* No server-side title strip: the shell's Home top bar is the only top
     * bar.  Phoc renders SSD for plain xdg_toplevels; this removes it at the
     * source so no theme/decoration setting can bring a second bar back. */
    gtk_window_set_decorated(GTK_WINDOW(dialer->window), FALSE);
    gtk_window_set_title(GTK_WINDOW(dialer->window), "Phone");
    /* FULLSCREEN toplevel: the app's content begins at the very top of the
     * glass, under the shell's single top bar, exactly like Home.  A plain
     * maximised window let the compositor place the content below the bar
     * band, which read as a second/foreign top bar over the app.  The shell
     * bar (nuxel-statusbar) is mapped for the whole unlocked session and a
     * swipe down from the top opens the SAME panel as on the desktop. */
    gtk_window_fullscreen(GTK_WINDOW(dialer->window));
    gtk_window_set_default_size(GTK_WINDOW(dialer->window), 400, 700);
    gtk_window_set_resizable(GTK_WINDOW(dialer->window), TRUE);
    AdwStyleManager *style = adw_style_manager_get_default();
    adw_style_manager_set_color_scheme(style, ADW_COLOR_SCHEME_FORCE_DARK);


    dialer->stack = gtk_stack_new();
    GtkWidget *keypad = build_dialer_page(dialer);
    GtkWidget *recents = build_recents_page(dialer);
    gtk_stack_add_named(GTK_STACK(dialer->stack), keypad, "keypad");
    gtk_stack_add_named(GTK_STACK(dialer->stack), recents, "recents");
    gtk_stack_set_visible_child_name(GTK_STACK(dialer->stack), "keypad");

    GtkWidget *switcher = gtk_box_new(GTK_ORIENTATION_HORIZONTAL, 6);
    gtk_widget_add_css_class(switcher, "nuxel-tabs");
    gtk_widget_set_margin_start(switcher, 12);
    gtk_widget_set_margin_end(switcher, 12);
    gtk_widget_set_margin_bottom(switcher, 6);
    GtkWidget *tab_keypad = gtk_toggle_button_new_with_label("Keypad");
    dialer->tab_keypad = tab_keypad;
    GtkWidget *tab_recents = gtk_toggle_button_new_with_label("Recents");
    gtk_toggle_button_set_group(GTK_TOGGLE_BUTTON(tab_recents), GTK_TOGGLE_BUTTON(tab_keypad));
    gtk_toggle_button_set_active(GTK_TOGGLE_BUTTON(tab_keypad), TRUE);
    gtk_widget_set_hexpand(tab_keypad, TRUE);
    gtk_widget_set_hexpand(tab_recents, TRUE);
    g_signal_connect(tab_keypad, "toggled", G_CALLBACK(on_tab_keypad), dialer);
    g_signal_connect(tab_recents, "toggled", G_CALLBACK(on_tab_recents), dialer);
    gtk_box_append(GTK_BOX(switcher), tab_keypad);
    gtk_box_append(GTK_BOX(switcher), tab_recents);

    GtkWidget *root = gtk_box_new(GTK_ORIENTATION_VERTICAL, 0);
    /* Reserve the shell chrome bands: the mapped desktop top bar (clock/Wi-Fi/
     * battery) sits ABOVE this row and the three-button dock BELOW the app.
     * Without the reserves the app painted under the bar, which read as a
     * second/foreign top bar and hid the triple buttons. */
    nuxel_safe_area_reserve(root);
    gtk_box_append(GTK_BOX(root), switcher);
    gtk_widget_set_vexpand(dialer->stack, TRUE);
    gtk_box_append(GTK_BOX(root), dialer->stack);
    gtk_window_set_child(GTK_WINDOW(dialer->window), root);

    dialer->in_call = FALSE;
    dialer->modem_ready = FALSE;
    dialer->contacts = g_ptr_array_new_with_free_func(g_free);
    {
        gchar *dir = g_build_filename(g_get_user_data_dir(), "nuxel-contacts", NULL);
        g_mkdir_with_parents(dir, 0755);
        dialer->store_path = g_build_filename(dir, "contacts.json", NULL);
        g_free(dir);
    }
    nuxel_phone_store_init(&dialer->store);
    nuxel_phone_capabilities_init(&dialer->caps);
    if (dialer->store_path) {
        if (nuxel_phone_store_load(&dialer->store, dialer->store_path) == -1)
            g_warning("[Dialer] stored phone data is unreadable; call log starts empty");
    }
    {
        /* Acceptance trace: if a widget pointer is empty right after the UI
         * build, the auto-dial hook cannot press the call button. */
        if (getenv("NUXEL_DIALER_TRACE"))
            g_message("[DialerProbe] built display=%p call_button=%p status=%p keypad=%p",
                  (void *)dialer->display_label, (void *)dialer->call_button,
                  (void *)dialer->call_status, (void *)dialer->keypad_grid);
    }
    dialer_update_capabilities(dialer);
    dialer_update_ui(dialer);
    dialer_set_in_call_layout(dialer, FALSE);

    dialer_render_log(dialer);

    /* Operator/acceptance hook: with NUXEL_PHONE_DIAL=<number> the Phone UI
     * types the number and presses the SAME on-screen call button the owner
     * uses (after the voice registration is confirmed), so a live test call is
     * visible and audible on the phone itself.  The emergency-number guard in
     * radiod still applies; never call emergency numbers. */
    {
        const char *auto_num = g_getenv("NUXEL_PHONE_DIAL");
        if (auto_num && *auto_num) {
            gtk_label_set_text(GTK_LABEL(dialer->display_label), auto_num);
            dialer_update_ui(dialer);
            g_timeout_add_seconds(2, dialer_autodial_tick, dialer);
        }
    }
    modem_connect(dialer);
    gtk_window_present(GTK_WINDOW(dialer->window));
    if (g_getenv("NUXEL_SELFTEST_DIAL"))
        g_timeout_add_seconds(4, dialer_selftest_press, dialer);
    if (g_getenv("NUXEL_PHONE_DIAL"))
        if (getenv("NUXEL_DIALER_TRACE"))
            g_message("[DialerProbe] dial_hook=%s ims=%s", g_getenv("NUXEL_PHONE_DIAL"),
                  "requested");
    /* Keep the call log list populated for the Recents tab (the list is only
     * rendered on tab switch otherwise, so the tab opens blank). */
    dialer_render_log(dialer);
}

int
main(int argc, char *argv[])
{
    GtkApplication *app = gtk_application_new("org.nuxel.Dialer",
                                              G_APPLICATION_DEFAULT_FLAGS);
    g_signal_connect(app, "activate", G_CALLBACK(activate_cb), NULL);
    int status = g_application_run(G_APPLICATION(app), argc, argv);
    g_object_unref(app);
    return status;
}
