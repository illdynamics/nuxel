/* Regression: Operation Penguin Post — Messages compose / recipient / sync.
 *
 * Offline, GTK-free coverage of the recipient validation, shortcode handling,
 * manual-number normalization and the sync coalescing guard that the restored
 * New Message / Sync Messages / pull-to-refresh path depends on. No real SMS is
 * sent; no modem/display is required.
 */
#include "nuxel-phone-data.h"
#include <stdio.h>
#include <string.h>

/* Mirrors recipient_is_valid() in shell/nuxel-shell/nuxel-messages/main.c. */
static int recipient_valid(const char *peer) {
    if (!peer || !*peer) return 0;
    char norm[NUXEL_NUMBER_MAX];
    if (nuxel_phone_normalize_number(norm, sizeof norm, peer) != 0) return 0;
    if (!norm[0]) return 0;
    size_t digits = 0;
    for (const char *p = norm; *p; p++) {
        if (*p >= '0' && *p <= '9') digits++;
        else if (*p != '+') return 0;
    }
    return digits >= 3;
}

/* Mirrors the sync coalescing guard: only one reconciliation may be in flight;
 * a second request while syncing is dropped. */
typedef struct { int syncing; int ran; } Sync;
static void sync_run(Sync *s) {
    if (s->syncing) return;      /* coalesced away */
    s->syncing = 1;
    s->ran++;
}
static void sync_done(Sync *s) { s->syncing = 0; }

int main(void) {
    int fails = 0;

    /* Local Dutch mobile number. */
    printf("%s valid local NL mobile '0612345678'\n", recipient_valid("0612345678") ? "PASS" : "FAIL");
    fails += !recipient_valid("0612345678");

    /* International with leading plus. */
    printf("%s valid international '+31612345678'\n", recipient_valid("+31612345678") ? "PASS" : "FAIL");
    fails += !recipient_valid("+31612345678");

    /* Pasted number with spaces and +. */
    printf("%s normalizes pasted '+31 6 1234 5678'\n", recipient_valid("+31 6 1234 5678") ? "PASS" : "FAIL");
    fails += !recipient_valid("+31 6 1234 5678");

    /* Shortcode (3 digits) is a valid destination. */
    printf("%s valid shortcode '1233'\n", recipient_valid("1233") ? "PASS" : "FAIL");
    fails += !recipient_valid("1233");

    /* Too-short / garbage rejected. */
    printf("%s rejects '12'\n", !recipient_valid("12") ? "PASS" : "FAIL");
    fails += recipient_valid("12");
    printf("%s rejects empty\n", !recipient_valid("") ? "PASS" : "FAIL");
    fails += recipient_valid("");
    printf("%s rejects letters-only 'Alice'\n", !recipient_valid("Alice") ? "PASS" : "FAIL");
    fails += recipient_valid("Alice");

    /* Alphanumeric sender must NOT be accepted as a dialable destination but
     * remains storable as an incoming peer (backend handles that); here we only
     * assert it is not silently mis-normalized into a wrong number. */
    {
        char norm[NUXEL_NUMBER_MAX];
        int rc = nuxel_phone_normalize_number(norm, sizeof norm, "DigiD");
        printf("%s alphanumeric sender 'DigiD' is not treated as a callable number\n",
               (rc != 0 || !norm[0] || !recipient_valid(norm)) ? "PASS" : "FAIL");
        fails += (rc != 0 || !norm[0] || !recipient_valid(norm)) ? 0 : 1;
    }

    /* Sync coalescing: second request while syncing must not run again. */
    {
        Sync s = {0, 0};
        sync_run(&s);
        sync_run(&s);
        sync_run(&s);
        printf("%s sync coalesces overlapping requests (ran once)\n", s.ran == 1 ? "PASS" : "FAIL");
        fails += s.ran != 1;
        sync_done(&s);
        sync_run(&s);
        printf("%s sync can run again after completion (ran twice)\n", s.ran == 2 ? "PASS" : "FAIL");
        fails += s.ran != 2;
    }

    printf("%d failure(s)\n", fails);
    return fails;
}
