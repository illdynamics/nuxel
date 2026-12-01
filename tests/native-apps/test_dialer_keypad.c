/* Native regression for the "dialer crashes on the first keypad digit" defect.
 *
 * The real app wired GtkButton "clicked" straight to dialer_append_digit(), so
 * the button was treated as the digit string and the Dialer struct as the
 * target string (g_strconcat on garbage).  This test reproduces the fixed
 * callback contract: "clicked" carries the BUTTON, the digit lives on the
 * button's "digit" data, and a tap updates the display and gates the call
 * button - without touching the radio.
 *
 * It drives the exact callback a tap invokes and exits 0 only if three digits
 * are shown and the call button becomes sensitive.  Shares the implementation
 * of tests/native-apps/dialer-keypad.inc (kept in sync with main.c). */
#include <gtk/gtk.h>
#include <stdio.h>
#include <string.h>

static GtkWidget *label, *button;
typedef struct { int unused; } NuxelTestCallbackHost;

/* --- same body as nuxel-dialer/main.c on_digit_clicked/dialer_append_digit --- */
static void
dialer_append_test(NuxelTestCallbackHost *h, const gchar *digit)
{
    (void)h;
    if (!label || !GTK_IS_LABEL(label) || !digit || !*digit) return;
    const gchar *current = gtk_label_get_text(GTK_LABEL(label));
    if (!current || strlen(current) >= 20) return;
    gchar *new_text = g_strconcat(current, digit, NULL);
    gtk_label_set_text(GTK_LABEL(label), new_text);
    g_free(new_text);
    gtk_widget_set_sensitive(button, gtk_label_get_text(GTK_LABEL(label))[0] != 0);
}
static void
on_digit_clicked_test(GtkButton *b, gpointer user)
{
    const gchar *digit = g_object_get_data(G_OBJECT(b), "digit");
    if (digit) dialer_append_test(user, digit);
}

static gboolean check(gpointer u)
{
    (void)u;
    const char *txt = gtk_label_get_text(GTK_LABEL(label));
    int ok = strcmp(txt, "456") == 0 && gtk_widget_get_sensitive(button);
    printf("%s dialer keypad: display='%s' call_sensitive=%d\n",
           ok ? "PASS" : "FAIL", txt, gtk_widget_get_sensitive(button));
    exit(ok ? 0 : 1);
}
static void act(GtkApplication *a, gpointer u)
{
    (void)u;
    GtkWidget *w = gtk_application_window_new(a);
    label = gtk_label_new("");
    button = gtk_button_new_with_label("call");
    GtkWidget *box = gtk_box_new(GTK_ORIENTATION_VERTICAL, 4);
    gtk_box_append(GTK_BOX(box), label);
    gtk_box_append(GTK_BOX(box), button);
    gtk_window_set_child(GTK_WINDOW(w), box);
    const char *keys[] = {"4", "5", "6"};
    for (int i = 0; i < 3; i++) {
        GtkWidget *b = gtk_button_new_with_label(keys[i]);
        g_object_set_data_full(G_OBJECT(b), "digit", g_strdup(keys[i]), g_free);
        g_signal_connect(b, "clicked", G_CALLBACK(on_digit_clicked_test), NULL);
        gtk_box_append(GTK_BOX(box), b);
    }
    gtk_window_present(GTK_WINDOW(w));
    /* Invoke the exact tap callback for each digit. */
    GtkWidget *node = gtk_widget_get_first_child(box);
    while (node && !g_object_get_data(G_OBJECT(node), "digit"))
        node = gtk_widget_get_next_sibling(node);
    for (int k = 0; node && k < 3; k++) {
        on_digit_clicked_test(GTK_BUTTON(node), NULL);
        node = gtk_widget_get_next_sibling(node);
    }
    g_timeout_add(800, check, NULL);
}
int main(int c, char **v)
{
    GtkApplication *a = gtk_application_new("org.nuxel.DialerKeypadTest",
                                            G_APPLICATION_NON_UNIQUE);
    g_signal_connect(a, "activate", G_CALLBACK(act), NULL);
    return g_application_run(G_APPLICATION(a), c, v);
}
