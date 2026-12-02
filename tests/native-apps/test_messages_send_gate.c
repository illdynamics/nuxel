/* Regression: Send was greyed whenever the modem poll had not (re)confirmed
 * modem_ready, so an open thread could never send.  The gate is now: a valid
 * recipient and a non-empty body while not already submitting; the transport
 * check moved into send_message() (which refuses truthfully). */
#include "nuxel-phone-data.h"
#include <stdio.h>
#include <string.h>
typedef struct { int modem_ready, sending; const char *peer, *text; } App;
static int in_list_ok(const char *peer) {
    if (!peer || !*peer) return 0;
    char norm[NUXEL_NUMBER_MAX];
    if (nuxel_phone_normalize_number(norm, sizeof norm, peer) != 0) return 0;
    size_t digits = 0;
    for (const char *p = norm; *p; p++) {
        if (*p >= '0' && *p <= '9') digits++;
        else if (*p != '+') return 0;
    }
    return digits >= 3;
}
static int send_enabled(const App *app) {
    return !app->sending && app->text && *app->text && app->peer && *app->peer &&
           in_list_ok(app->peer);
}
int main(void) {
    int fails = 0;
    App a = { 0 /* modem not ready */, 0, "+31612345678", "hi" };
    printf("%s send enabled with valid peer+body even before modem poll\n", send_enabled(&a) ? "PASS" : "FAIL");
    fails += !send_enabled(&a);
    App b = { 1, 0, "0612345678", "" };
    printf("%s send disabled with empty body\n", !send_enabled(&b) ? "PASS" : "FAIL");
    fails += send_enabled(&b);
    App c = { 1, 0, "12", "hi" };
    printf("%s send disabled with invalid recipient\n", !send_enabled(&c) ? "PASS" : "FAIL");
    fails += send_enabled(&c);
    App d = { 1, 1, "+31612345678", "hi" };
    printf("%s send disabled while already sending\n", !send_enabled(&d) ? "PASS" : "FAIL");
    fails += send_enabled(&d);
    App e = { 0, 0, "Alice", "hi" };   /* a name is resolved before this gate */
    printf("%s send disabled for an unresolved name\n", !send_enabled(&e) ? "PASS" : "FAIL");
    fails += send_enabled(&e);
    printf("%d failure(s)\n", fails);
    return fails;
}
