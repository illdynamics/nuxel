/* Regression: Contacts save_contacts() rebuilt the shared store from the contact
 * list, dropping the Dialer's call log and Messages' SIM mirror.  This mirrors
 * the fixed locked read-modify-write (ids/updated_at preserved, calls and
 * messages kept, only this session's deletions removed). */
#include "nuxel-phone-data.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>

static int fails;
static void ck(const char *what, int cond) {
    printf("%s %s\n", cond ? "PASS" : "FAIL", what);
    if (!cond) fails++;
}
typedef struct { const char *id, *name, *phone, *email, *avatar; } Model;
static int in_list(const Model *m, int n, const char *id) {
    for (int i = 0; i < n; i++) if (!strcmp(m[i].id, id)) return 1;
    return 0;
}

int main(void) {
    char dir[] = "/tmp/nuxel-contacts-save-XXXXXX";
    if (!mkdtemp(dir)) return 99;
    char path[512]; snprintf(path, sizeof path, "%s/contacts.json", dir);
    /* initial store: two contacts + one call + one message */
    NuxelPhoneStore s; nuxel_phone_store_init(&s);
    NuxelContact *a = nuxel_phone_add_contact_with_id(&s, "c-1", "Alice", "0612345678", "", 100);
    nuxel_phone_add_contact_with_id(&s, "c-2", "Bob", "0622222222", "bob@example.org", 200);
    nuxel_phone_add_call_with_id(&s, "call-1", "0612345678", "out", "completed", 1000, 12, "Alice");
    nuxel_phone_add_message_with_id(&s, "msg-1", "0612345678", "hello", "in", "stored", 1001);
    ck("seed writes", nuxel_phone_store_save(&s, path) == 0 && a != NULL);
    nuxel_phone_store_free(&s);

    /* simulate Contacts: load model, edit Bob's phone, delete nobody */
    NuxelPhoneStore disk; nuxel_phone_store_init(&disk);
    ck("load", nuxel_phone_store_load(&disk, path) == 0 && disk.n_contacts == 2);
    Model model[2] = {
        { "c-1", "Alice", "0612345678", "", NULL },
        { "c-2", "Bob", "0633333333", "bob@example.org", NULL },
    };
    int lockfd = nuxel_phone_store_lock(path);
    NuxelPhoneStore out; nuxel_phone_store_init(&out);
    long long old_updated = nuxel_phone_find_contact_by_id(&disk, "c-1")->updated_at;
    for (int i = 0; i < 2; i++) {
        NuxelContact *prior = nuxel_phone_find_contact_by_id(&disk, model[i].id);
        long long upd = (prior && !strcmp(prior->phone, model[i].phone)) ? prior->updated_at
                                                                        : nuxel_phone_now();
        nuxel_phone_add_contact_with_id(&out, model[i].id, model[i].name, model[i].phone,
                                        model[i].email, upd);
    }
    for (size_t i = 0; i < disk.n_contacts; i++) {
        NuxelContact *d = &disk.contacts[i];
        if (in_list(model, 2, d->id)) continue;
        nuxel_phone_add_contact_with_id(&out, d->id, d->name, d->phone, d->email, d->updated_at);
    }
    for (size_t i = 0; i < disk.n_calls; i++) {
        NuxelCall *c = &disk.calls[i];
        nuxel_phone_add_call_with_id(&out, c->id, c->number, c->direction, c->state,
                                     c->started_at, c->duration_s, c->name);
    }
    for (size_t i = 0; i < disk.n_messages; i++) {
        NuxelMessage *m = &disk.messages[i];
        nuxel_phone_add_message_with_id(&out, m->id, m->peer, m->body, m->direction,
                                        m->state, m->at);
    }
    int rc = nuxel_phone_store_save(&out, path);
    nuxel_phone_store_unlock(lockfd);
    ck("save keeps calls and messages", rc == 0 && out.n_calls == 1 && out.n_messages == 1);

    NuxelPhoneStore back; nuxel_phone_store_init(&back);
    nuxel_phone_store_load(&back, path);
    ck("reload: call log preserved", back.n_calls == 1 && !strcmp(back.calls[0].id, "call-1"));
    ck("reload: message preserved", back.n_messages == 1 && !strcmp(back.messages[0].id, "msg-1"));
    ck("reload: ids stable", nuxel_phone_find_contact_by_id(&back, "c-1") &&
       nuxel_phone_find_contact_by_id(&back, "c-2"));
    NuxelContact *u = nuxel_phone_find_contact_by_id(&back, "c-1");
    ck("reload: untouched record keeps updated_at", u && u->updated_at == old_updated);
    NuxelContact *b2 = nuxel_phone_find_contact_by_id(&back, "c-2");
    ck("reload: edit applied", b2 && !strcmp(b2->phone, "0633333333"));
    printf("%d failure(s)\n", fails);
    nuxel_phone_store_free(&disk); nuxel_phone_store_free(&out); nuxel_phone_store_free(&back);
    return fails;
}
