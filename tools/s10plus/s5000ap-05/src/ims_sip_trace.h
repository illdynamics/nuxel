/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef NUXEL_IMS_SIP_TRACE_H
#define NUXEL_IMS_SIP_TRACE_H
#include <ctype.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

/* Gap diagnosis only: append a redacted copy of a SIP message to the file
 * named by NUXEL_SIP_TRACE. Identity-bearing header values are replaced by a
 * length marker; the caller may pass one extra annotation line (e.g.
 * "Security-Verify: present") that must already be privacy-safe. Disabled
 * when the environment variable is unset. */
static inline void ims_sip_trace_write(const char *tag, const char *dir,
                                       const void *msg, size_t len,
                                       const char *note)
{
    const char *path = getenv("NUXEL_SIP_TRACE");
    if (!path || !path[0] || !msg || !len) return;
    FILE *f = fopen(path, "a");
    if (!f) return;
    const char *p = (const char *)msg, *end = p + len;
    fprintf(f, "===== %s %s %zu bytes @%llu =====\n", tag ? tag : "-", dir, len,
            (unsigned long long)(uint64_t)time(NULL));
    while (p < end) {
        const char *nl = memchr(p, '\n', (size_t)(end - p));
        size_t l = nl ? (size_t)(nl - p) : (size_t)(end - p);
        if (l && p[l - 1] == '\r') l--;
        const char *c = memchr(p, ':', l);
        if (c) {
            size_t kl = (size_t)(c - p);
            const char *v = c + 1;
            while (v < p + l && (*v == ' ' || *v == '\t')) v++;
            size_t vl = (size_t)((p + l) - v);
            fprintf(f, "%.*s: ", (int)kl, p);
            if (kl == 13 && !strncasecmp(p, "Authorization", 13)) fprintf(f, "<auth:%zu>", vl);
            else if (kl == 14 && !strncasecmp(p, "P-Asserted-Ide", 14)) fprintf(f, "<pai:%zu>", vl);
            else if (kl == 8 && !strncasecmp(p, "Identity", 8)) fprintf(f, "<identity:%zu>", vl);
            else if (kl == 10 && !strncasecmp(p, "P-Preferred", 11)) fprintf(f, "<ppi:%zu>", vl);
            else if (kl == 15 && !strncasecmp(p, "Security-Verify", 15)) fprintf(f, "<verify:%zu>", vl);
            else if (vl > 0 && (v[0] == '\'' || v[0] == '"')) fprintf(f, "%.*s", (int)vl, v);
            else if (kl == 4 && !strncasecmp(p, "From", 4)) fprintf(f, "<from:%zu>", vl);
            else if (kl == 2 && !strncasecmp(p, "To", 2)) fprintf(f, "<to:%zu>", vl);
            else if (kl == 7 && !strncasecmp(p, "Call-ID", 7)) fprintf(f, "<callid:%zu>", vl);
            else if (kl == 7 && !strncasecmp(p, "Contact", 7)) fprintf(f, "<contact:%zu>", vl);
            else if (kl == 10 && !strncasecmp(p, "User-Agent", 10)) fprintf(f, "<ua:%zu>", vl);
            else fprintf(f, "%.*s", (int)vl, v);
            fputc('\n', f);
        } else if (l > 8 && !memcmp(p, "SIP/2.0 ", 8)) {
            fprintf(f, "%.*s\n", (int)l, p);
        } else if (l > 4 && (!memcmp(p, "INVI", 4) || !memcmp(p, "ACK ", 4) ||
                             !memcmp(p, "BYE ", 4) || !memcmp(p, "CANC", 4) ||
                             !memcmp(p, "PRAC", 4) || !memcmp(p, "UPDA", 4) ||
                             !memcmp(p, "INFO", 4))) {
            const char *sp = memchr(p, ' ', l);
            fprintf(f, "%.*s <ruri:%zu>\n", (int)(sp ? (size_t)(sp - p) : l), p,
                    sp ? l - (size_t)(sp - p) : 0);
        } else {
            fprintf(f, "[%.*s]\n", (int)(l > 8 ? 8 : l), p);
        }
        p = nl ? nl + 1 : end;
    }
    if (note && note[0]) fprintf(f, "note: %s\n", note);
    fclose(f);
}
#endif

/* Queue-for-wire record: radiod's protected transport must transmit inbound
 * responses byte-for-byte, so record the exact bytes handed to it. */
#define IMS_SIP_WIRE_MAX 4096
struct ims_sip_wire {
    size_t len;
    unsigned char data[IMS_SIP_WIRE_MAX];
};
static inline void ims_sip_wire_put(struct ims_sip_wire *w, const void *msg, size_t len)
{
    if (!w) return;
    w->len = (msg && len && len <= sizeof w->data) ? len : 0;
    if (w->len) memcpy(w->data, msg, len);
}
static inline bool ims_sip_wire_get(const struct ims_sip_wire *w, void *out, size_t cap, size_t *len)
{
    if (!w || !w->len || !out || cap < w->len) return false;
    memcpy(out, w->data, w->len);
    if (len) *len = w->len;
    return true;
}
