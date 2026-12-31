/* SPDX-License-Identifier: GPL-2.0-only
 *
 * ims_sip.c — bounded SIP/IMS wire codec. See ims_sip.h.
 * No network I/O; no registration-state claim. Never logs secret material.
 */
#include "ims_sip.h"
#include "nv_items.h"   /* nv_md5_hex() RFC 1321 MD5 */
#include <string.h>
#include <stdio.h>
#include <unistd.h>
#include <sys/random.h>
#include <ctype.h>
#include <stdarg.h>
#include <stdlib.h>

static void sip_wipe(void *p,size_t n)
{ volatile unsigned char *v=p;while(n--) *v++=0; }

/* ---- base64 (RFC 4648, no padding requirement enforced) ---- */
static const char b64[]="ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
static int b64val(char c)
{
    if (c>='A'&&c<='Z') return c-'A';
    if (c>='a'&&c<='z') return c-'a'+26;
    if (c>='0'&&c<='9') return c-'0'+52;
    if (c=='+') return 62;
    if (c=='/') return 63;
    return -1;
}
size_t ims_base64_encode(const uint8_t *in, size_t n, char *out, size_t cap)
{
    if (!in || (n && !out)) return 0;
    size_t o=0;
    for (size_t i=0;i<n;i+=3) {
        uint32_t v=in[i]<<16;
        v |= i+1<n ? in[i+1]<<8 : 0;
        v |= i+2<n ? in[i+2] : 0;
        if (o>=cap) return 0;
        out[o++]=b64[(v>>18)&63];
        if (o>=cap) return 0;
        out[o++]=b64[(v>>12)&63];
        if (o>=cap) return 0;
        out[o++]= i+1<n ? b64[(v>>6)&63] : '=';
        if (o>=cap) return 0;
        out[o++]= i+2<n ? b64[v&63] : '=';
    }
    return o;
}
bool ims_base64_decode(const char *in, size_t n, uint8_t *out, size_t cap, size_t *out_len)
{
    if (!in || !out || !out_len) return false;
    size_t o=0; uint32_t acc=0; int bits=0;
    for (size_t i=0;i<n;i++) {
        char c=in[i];
        if (c=='=' || c=='\r' || c=='\n') break;
        int v=b64val(c); if (v<0) return false;
        acc=(acc<<6)|(uint32_t)v; bits+=6;
        if (bits>=8) { bits-=8; if (o>=cap) return false; out[o++]= (acc>>bits)&0xff; }
    }
    *out_len=o; return true;
}

/* ---- bounded append ---- */
struct buf { char *p; size_t cap, len; };
static bool add(struct buf *b, const char *s)
{ size_t n=strlen(s); if (b->len+n>=b->cap) return false;
  memcpy(b->p+b->len,s,n); b->len+=n; b->p[b->len]=0; return true; }
static bool addn(struct buf *b, const char *s, size_t n)
{ if (n && b->len+n>=b->cap) return false;
  if (n) { memcpy(b->p+b->len,s,n); b->len+=n; b->p[b->len]=0; } return true; }
static bool addf(struct buf *b, const char *fmt, ...)
{
    char tmp[512]; va_list ap; va_start(ap,fmt);
    int n=vsnprintf(tmp,sizeof tmp,fmt,ap); va_end(ap);
    if (n<0 || (size_t)n>=sizeof tmp) return false;
    return add(b,tmp);
}

size_t ims_sip_register_build(char *out, size_t cap, const char *impu,
                              const char *impi, const char *pcscf,
                              const char *local_ip, uint16_t port,
                              const char *sec_offer)
{
    return ims_sip_register_build_ex2(out, cap, impu, impi, pcscf, local_ip,
                                      port, sec_offer, NULL, NULL);
}

/* Persistent UUID or actual IMEI only. Never invent an IMEI. */
static size_t sip_instance_urn(const char *instance, char *out, size_t cap)
{
    if (!instance || !*instance) { if(cap) out[0]=0; return 0; }
    if (strlen(instance)==45 && !strncmp(instance,"urn:uuid:",9)) {
        for (size_t i=9;i<45;i++) {
            bool dash=i==17 || i==22 || i==27 || i==32;
            if (dash ? instance[i]!='-' : !isxdigit((unsigned char)instance[i])) return 0;
        }
        int n=snprintf(out,cap,"%s",instance);
        return n>0 && (size_t)n<cap ? (size_t)n : 0;
    }
    if (strlen(instance)!=15) return 0;
    for (unsigned i=0;i<15;i++) if(instance[i]<'0' || instance[i]>'9') return 0;
    int n=snprintf(out,cap,"urn:gsma:imei:%.8s-%.6s-0",instance,instance+8);
    return n>0 && (size_t)n<cap ? (size_t)n : 0;
}

size_t ims_sip_register_build_ex(char *out, size_t cap, const char *impu,
                                 const char *impi, const char *pcscf,
                                 const char *local_ip, uint16_t port,
                                 const char *sec_offer, const char *imei)
{
    return ims_sip_register_build_ex2(out, cap, impu, impi, pcscf, local_ip,
                                      port, sec_offer, imei, NULL);
}

/* TS 24.229 5.1.1.2.1: a USIM-only UE with no provisioned IMPU derives a
 * *temporary* public identity from the IMSI. A temporary identity is NOT a
 * confirmed public identity, so the UE MUST NOT assert it in a
 * P-Preferred-Identity header (which would claim a preferred identity the
 * subscriber is not provisioned to use). Detect it by its all-digit userpart
 * (an IMSI); a real provisioned IMPU is a named userpart or a sip:+<MSISDN>
 * or tel: URI. */
static bool impu_is_temporary(const char *impu_uri)
{
    if (!impu_uri) return false;
    const char *s = (strncmp(impu_uri, "sip:", 4) == 0) ? impu_uri + 4 : impu_uri;
    const char *at = strchr(s, '@');
    if (!at || at == s) return true;   /* no userpart => nothing to assert */
    size_t n = (size_t)(at - s);
    if (n == 0) return true;
    for (size_t i = 0; i < n; i++)
        if (s[i] < '0' || s[i] > '9') return false;   /* named/MSISDN/tel */
    return true;   /* all digits => IMSI-derived temporary identity */
}

static size_t ims_sip_register_build_core(char *out, size_t cap,
                                          const char *impu, const char *impi,
                                          const char *pcscf, const char *local_ip,
                                          uint16_t port, const char *sec_offer,
                                          const char *imei, const char *cell_id,
                                          const char *home_plmn, int utran_tac,
                                          bool require_sec_agree,
                                          const char *pub_impu,
                                          unsigned contact_expires,
                                          bool mtel, bool with_smsip);

size_t ims_sip_register_build_ex2(char *out, size_t cap, const char *impu,
                                  const char *impi, const char *pcscf,
                                  const char *local_ip, uint16_t port,
                                  const char *sec_offer, const char *imei,
                                  const char *cell_id)
{
    return ims_sip_register_build_core(out, cap, impu, impi, pcscf, local_ip,
                                       port, sec_offer, imei, cell_id, NULL, -1, false, NULL, 0, false, true);
}
size_t ims_sip_register_build_ex3(char *out, size_t cap, const char *impu,
                                  const char *impi, const char *pcscf,
                                  const char *local_ip, uint16_t port,
                                  const char *sec_offer, const char *imei,
                                  const char *cell_id, const char *home_plmn)
{
    return ims_sip_register_build_core(out, cap, impu, impi, pcscf, local_ip,
                                       port, sec_offer, imei, cell_id, home_plmn,
                                       -1, false, NULL, 0, false, true);
}
size_t ims_sip_register_build_ex4(char *out, size_t cap, const char *impu,
                                  const char *impi, const char *pcscf,
                                  const char *local_ip, uint16_t port,
                                  const char *sec_offer, const char *imei,
                                  const char *cell_id, const char *home_plmn,
                                  int utran_tac)
{
    return ims_sip_register_build_core(out, cap, impu, impi, pcscf, local_ip,
                                       port, sec_offer, imei, cell_id, home_plmn,
                                       utran_tac, false, NULL, 0, false, true);
}
/* ex6: explicit public (P-Preferred-Identity) identity and Contact expiry.
 * Used by the production transport for renewals/refresh and for a network-
 * provisioned IMPU (TS 24.229 5.1.1.2.1 / 5.1.1.2). */
size_t ims_sip_register_build_ex6(char *out, size_t cap,
                                  const char *impu, const char *impi,
                                  const char *pcscf, const char *local_ip,
                                  uint16_t port, const char *sec_offer,
                                  const char *imei, const char *cell_id,
                                  const char *home_plmn, int utran_tac,
                                  const char *pub_impu, unsigned contact_expires)
{
    return ims_sip_register_build_core(out, cap, impu, impi, pcscf, local_ip,
                                       port, sec_offer, imei, cell_id, home_plmn,
                                       utran_tac, false, pub_impu, contact_expires,
                                       false, true);
}

size_t ims_sip_register_build_voice(char *out, size_t cap,
                                    const char *impu, const char *impi,
                                    const char *pcscf, const char *local_ip,
                                    uint16_t port, const char *sec_offer,
                                    const char *imei, const char *cell_id,
                                    const char *home_plmn, int utran_tac,
                                    const char *pub_impu, unsigned contact_expires,
                                    bool with_smsip, bool require_sec_agree)
{
    /* SECURITY REGRESSION (found in VoLTE physical endgame): the pre-voice
     * secure_ex4 path asserted Require/Proxy-Require: sec-agree for the
     * security-first initial REGISTER; the MMTel voice path hard-coded
     * `false` here, silently dropping sec-agree from the first REGISTER
     * whenever voice advertisement was live. Both the SMS-only and the
     * MMTel registration MUST carry the identical security surface. */
    return ims_sip_register_build_core(out, cap, impu, impi, pcscf, local_ip,
                                       port, sec_offer, imei, cell_id, home_plmn,
                                       utran_tac, require_sec_agree, pub_impu,
                                       contact_expires, true, with_smsip);
}

/* Security-first initial REGISTER (TS 33.203 7.1 / TS 24.229 5.1.2A). Some
 * P-CSCFs refuse a plaintext initial REGISTER (answering 480) and require the
 * UE to assert sec-agree + a valid Security-Client offer before they issue the
 * 401/407 AKA challenge. This variant adds `Require: sec-agree` and
 * `Proxy-Require: sec-agree` alongside the canonical ipsec-3gpp Security-Client
 * offer. The offer/proxy MUST be self-consistent; callers only use this when a
 * complete ipsec-3gpp offer with real SPI/port values is supplied. */
size_t ims_sip_register_build_secure(char *out, size_t cap, const char *impu,
                                     const char *impi, const char *pcscf,
                                     const char *local_ip, uint16_t port,
                                     const char *sec_offer, const char *imei,
                                     const char *cell_id)
{
    return ims_sip_register_build_core(out, cap, impu, impi, pcscf, local_ip,
                                       port, sec_offer, imei, cell_id, NULL, -1, true, NULL, 0, false, true);
}
size_t ims_sip_register_build_secure_ex3(char *out, size_t cap,
                                         const char *impu, const char *impi,
                                         const char *pcscf, const char *local_ip,
                                         uint16_t port, const char *sec_offer,
                                         const char *imei, const char *cell_id,
                                         const char *home_plmn)
{
    return ims_sip_register_build_core(out, cap, impu, impi, pcscf, local_ip,
                                       port, sec_offer, imei, cell_id, home_plmn,
                                       -1, true, NULL, 0, false, true);
}
size_t ims_sip_register_build_secure_ex4(char *out, size_t cap,
                                         const char *impu, const char *impi,
                                         const char *pcscf, const char *local_ip,
                                         uint16_t port, const char *sec_offer,
                                         const char *imei, const char *cell_id,
                                         const char *home_plmn, int utran_tac)
{
    return ims_sip_register_build_core(out, cap, impu, impi, pcscf, local_ip,
                                       port, sec_offer, imei, cell_id, home_plmn,
                                       utran_tac, true, NULL, 0, false, true);
}

static size_t ims_sip_register_build_core(char *out, size_t cap,
                                          const char *impu, const char *impi,
                                          const char *pcscf, const char *local_ip,
                                          uint16_t port, const char *sec_offer,
                                          const char *imei, const char *cell_id,
                                          const char *home_plmn, int utran_tac,
                                          bool require_sec_agree,
                                          const char *pub_impu,
                                          unsigned contact_expires,
                                          bool mtel, bool with_smsip)
{
    if (!out || !impu || !impi || !pcscf || !local_ip) return 0;
    /* Accept impu with or without the "sip:" scheme; derive (a) the full SIP
     * URI and (b) the registrar domain (the part after '@') for the R-URI.
     * A REGISTER Request-URI is the registrar/home domain, e.g.
     *   REGISTER sip:ims.mnc008.mcc204.3gppnetwork.org
     * NOT "sip:sip:IMSI@domain" (a previously emitted malformed R-URI that the
     * P-CSCF answered with 403). To/From/Contact use the IMPU SIP URI. */
    const char *impu_uri = (strncmp(impu, "sip:", 4) == 0) ? impu : NULL;
    char impu_buf[256];
    if (!impu_uri) {
        int k = snprintf(impu_buf, sizeof impu_buf, "sip:%s", impu);
        if (k < 0 || (size_t)k >= sizeof impu_buf) return 0;
        impu_uri = impu_buf;
    }
    const char *dom = strchr(impu_uri, '@');
    const char *ruri = dom ? dom + 1 : (impu_uri + 4);
    /* Contact userpart: the user part of the IMPI (before '@'), e.g. the
     * IMSI. The Contact host is the UE's local IMS IP/port. */
    const char *impi_n = (strncmp(impi, "sip:", 4) == 0) ? impi + 4 : impi;
    char cuser_buf[128];
    const char *at = strchr(impi_n, '@');
    size_t clen = at ? (size_t)(at - impi_n) : strlen(impi_n);
    if (clen == 0 || clen >= sizeof cuser_buf) return 0;
    memcpy(cuser_buf, impi_n, clen); cuser_buf[clen] = 0;
    const char *cuser = cuser_buf;
    char inst[64]="", instance_param[96]="";
    if (imei && *imei) {
        if (!sip_instance_urn(imei,inst,sizeof inst)) return 0;
        snprintf(instance_param,sizeof instance_param,";+sip.instance=\"<%s>\"",inst);
    }
    struct buf r={out,cap,0};
    if (!addf(&r,"REGISTER sip:%s SIP/2.0\r\n", ruri)) return 0;
    if (!addf(&r,"Via: SIP/2.0/UDP [%s]:%u;branch=z9hG4bKnuxel\r\n", local_ip, port)) return 0;
    if (!addf(&r,"Max-Forwards: 70\r\n")) return 0;
    if (!addf(&r,"From: <%s>;tag=nuxel\r\n", impu_uri)) return 0;
    if (!addf(&r,"To: <%s>\r\n", impu_uri)) return 0;
    if (!addf(&r,"Call-ID: nuxel-%x@%s\r\n", (unsigned)(uintptr_t)out, local_ip)) return 0;
    if (!addf(&r,"CSeq: 1 REGISTER\r\n")) return 0;
    /* Reachable local contact; SMS capability, not unimplemented IMS voice.
     * The contact's registered-device expiry MUST NOT exceed the To expires;
     * the caller supplies the value that follows the registration interval. */
    unsigned cexp = contact_expires ? contact_expires : 600u;
    /* Feature tags: SMS-over-IP whenever that plane is registered; MMTel
     * audio ONLY when the native voice stack is enabled (never advertise a
     * capability that is not implemented). */
    char features[256] = "";
    if (mtel)
        snprintf(features + strlen(features), sizeof features - strlen(features),
                 ";+g.3gpp.icsi-ref=\"urn%%3Aurn-7%%3A3gpp-service.ims.icsi.mmtel\"");
    if (with_smsip)
        snprintf(features + strlen(features), sizeof features - strlen(features),
                 ";+g.3gpp.smsip");
    if (strchr(local_ip, ':')) {
        if (!addf(&r,"Contact: <sip:%s@[%s]:%u;transport=udp>%s%s;expires=%u\r\n",
                  cuser,local_ip,(unsigned)port,instance_param,features,cexp)) return 0;
    } else {
        if (!addf(&r,"Contact: <sip:%s@%s:%u;transport=udp>%s%s;expires=%u\r\n",
                  cuser,local_ip,(unsigned)port,instance_param,features,cexp)) return 0;
    }
    if (mtel) {
        /* TS 24.229 5.1.1.2: state the ICSI explicitly for the registration. */
        if (!add(&r,"Accept-Contact: *;+g.3gpp.icsi-ref=\"urn%3Aurn-7%3A3gpp-service.ims.icsi.mmtel\";require\r\n")) return 0;
    }
    /* The INVITE/REGISTER is sent directly to the P-CSCF address (outbound
     * proxy) on the transport; no Route header is needed and adding one that
     * points at the same P-CSCF caused the CP/P-CSCF to reject the request.
     * (Live: with a direct R-URI-to-domain REGISTER the P-CSCF responded 480
     *  "user unavailable" for an unknown IMPU instead of 403.) */
    /* TS 24.229 7.2A.4.3 item 12: MCC+MNC+TAC(4 hex)+ECI(7 hex).
     * Never mix a SIM home PLMN with serving-cell information. Unknown or
     * incomplete location leaves only the known access type. */
    bool cell_ok = cell_id && strlen(cell_id)==7;
    if (cell_ok) for (const char *q=cell_id;*q;q++)
        if (!isxdigit((unsigned char)*q)) cell_ok=false;
    size_t pn = home_plmn ? strlen(home_plmn) : 0;
    bool plmn_ok = pn==5 || pn==6;
    if (plmn_ok) for (const char *q=home_plmn;*q;q++)
        if (*q<'0' || *q>'9') plmn_ok=false;
    if (cell_ok && plmn_ok && utran_tac>0 && utran_tac<=0xffff && utran_tac!=0xfffe) {
        if (!addf(&r,"P-Access-Network-Info: 3GPP-E-UTRAN-FDD;utran-cell-id-3gpp=%s%04x%s\r\n",
                  home_plmn,(unsigned)utran_tac,cell_id)) return 0;
    } else if (!add(&r,"P-Access-Network-Info: 3GPP-E-UTRAN-FDD\r\n")) return 0;
    /* TS 33.203 7.1 / TS 24.229 5.1.2A: the first REGISTER in an IMS access
     * network carries an ipsec-3gpp Security-Client offer and the
     * Require/Proxy-Require: sec-agree headers so the P-CSCF returns the
     * 401 with Security-Server instead of treating the registration as
     * unauthenticated. */
    /* Round 18 live evidence: the KPN P-CSCF returns 400 Bad Request when the
     * first REGISTER carries "Require: sec-agree" + "Proxy-Require: sec-agree"
     * together with Security-Client (it does not accept IPsec-3gpp negotiation
     * this way). Dropping the two Require headers but keeping Security-Client
     * makes the request parse cleanly (-> 480 Retry-After), so the offer alone
     * is transmitted here and sec-agree is asserted only when continuing after
     * a 401 that advertises Security-Server (handled by the FSM). */
    if (sec_offer && *sec_offer) {
        /* RFC 3329 2.1 / TS 33.203 7.1: the header value MUST begin with the
         * security mechanism name ("ipsec-3gpp"), followed by the parameters.
         * The caller's offer may or may not already carry it; enforce it. */
        if (strncmp(sec_offer, "ipsec-3gpp", 10) == 0)
            { if (!addf(&r,"Security-Client: %s\r\n", sec_offer)) return 0; }
        else
            { if (!addf(&r,"Security-Client: ipsec-3gpp;%s\r\n", sec_offer)) return 0; }
        /* TS 33.203 7.1 / RFC 3329: also advertise every OTHER integrity/
         * confidentiality combination the UE supports, sharing the SAME local
         * SPIs and ports, so a P-CSCF offering e.g. ealg=null is not answered
         * with "no acceptable security". The SERIALIZED list and the
         * negotiation engine must agree (see ims_security.c). */
    }
    /* TS 33.203 7.1: when this variant is requested, assert sec-agree so the
     * P-CSCF MUST negotiate integrity/confidentiality (requires the full
     * Security-Client offer to be present). */
    if (require_sec_agree && sec_offer && *sec_offer) {
        if (!addf(&r,"Require: sec-agree\r\n")) return 0;
        if (!addf(&r,"Proxy-Require: sec-agree\r\n")) return 0;
    }
    /* P-Preferred-Identity: assert a preferred public identity ONLY when the
     * UE actually has a provisioned one. A IMSI-derived temporary identity
     * (USIM-only, no ISIM) is NOT asserted here: the network assigns the
     * real IMPU via P-Associated-URI in the 200 OK (TS 24.229 5.1.1.2.1).
     * Asserting an unprovisioned temporary IMPU can cause the P-CSCF/registrar
     * to answer 480 instead of issuing the 401 AKA challenge. */
    {
        /* A provisioned identity supplied by the caller always wins. Otherwise
         * a non-temporary IMPU is asserted; a USIM-only temporary IMPU is not. */
        const char *ppi = NULL;
        if (pub_impu && *pub_impu) ppi = pub_impu;
        else if (!impu_is_temporary(impu_uri)) ppi = impu_uri;
        if (ppi && !addf(&r,"P-Preferred-Identity: <%s>\r\n", ppi)) return 0;
    }
    if (!addf(&r,"Supported: path, outbound, 100rel%s\r\n", mtel ? ", timer" : "")) return 0;
    if (!addf(&r,"Allow: REGISTER, MESSAGE, OPTIONS%s\r\n",
              mtel ? ", INVITE, ACK, CANCEL, BYE, PRACK, UPDATE, INFO" : "")) return 0;
    if (!addf(&r,"Content-Length: 0\r\n\r\n")) return 0;
    return r.len;
}

/* Extract "<key>=<quoted-or-token>", respecting RFC 2617 quoted-string. */
static bool param(const char *hdr, size_t n, const char *key, size_t keylen,
                  char *out, size_t outcap)
{
    const char *p=hdr; size_t remain=n;
    while (remain >= keylen) {
        const char *eq = (const char*)memchr(p, key[0], remain);
        if (!eq) return false;
        size_t skip=(size_t)(eq-p);
        if (skip+keylen>remain) return false;
        if (memcmp(eq,key,keylen)!=0) { p=eq+1; remain-=skip+1; continue; }
        size_t v=keylen; const char *val=eq+v; size_t vn=remain-skip-v;
        bool q = vn>0 && *val=='"';
        size_t j=0; const char *c=val+(q?1:0); size_t cn=vn-(q?1:0);
        while (cn>0 && j+1<outcap) {
            char ch=*c;
            if (q) { if (ch=='"' ) { c++; cn--; break; } }
            else   { if (ch==',' || ch==' ' || ch=='\t') break; }
            out[j++]=ch; c++; cn--;
        }
        out[j]=0;
        return j>0;
    }
    return false;
}
/* Validate an RFC 3310 nonce: base64 of RAND(16)||AUTN(16) followed by ZERO
 * OR MORE server-specific octets (RFC 3310 3.2 / TS 33.203). Decoded length
 * must be >= 32 and <= the caller's buffer; anything else is rejected before
 * the USIM bridge is touched. */
bool ims_sip_nonce_valid(const char *nonce, size_t cap)
{
    if (!nonce || !*nonce) return false;
    size_t n = strlen(nonce);
    if (n < 44 || n > 512) return false;      /* 32B -> 43 b64 chars + '=' */
    uint8_t tmp[400]; size_t out = 0;
    /* The decoded length must fit the caller's buffer; decode into that exact
     * bound so truncation is detected rather than silently accepted. */
    if (cap > sizeof tmp) cap = sizeof tmp;
    if (!ims_base64_decode(nonce, n, tmp, cap, &out)) return false;
    bool ok = out >= 32;
    sip_wipe(tmp, sizeof tmp);
    return ok;
}

bool ims_sip_challenge_parse(const char *hdr, size_t n, char realm[64], char nonce[128],
                             char qop[16], char alg[24], char cnonce[16])
{
    if (!hdr || !realm || !nonce || !qop || !alg || !cnonce) return false;
    realm[0]=nonce[0]=qop[0]=alg[0]=cnonce[0]=0;
    bool ok = param(hdr,n,"realm=",6,realm,64) &&
              param(hdr,n,"nonce=",6,nonce,128) &&
              param(hdr,n,"algorithm=",10,alg,24);
    /* qop is quoted (qop="auth" / qop="auth,auth-int"): the RFC 2617 value is
     * the whole quoted string, so read until the closing quote (the generic
     * param() would stop at the first comma). The value is length-bounded to
     * 15 chars; anything longer simply leaves qop empty/failing validation. */
    (void)param(hdr,n,"qop=",4,qop,16);      /* optional; validated below */
    if (!ok) return false;
    /* IMS AKA supports AKAv1-MD5 (RFC 3310) and AKAv2-MD5 (RFC 4169).
     * This parser, the transport FSM and the Authorization builder MUST agree
     * on exactly this set; anything else (MD5, unknown) fails closed rather
     * than being silently substituted. */
    if (strcmp(alg,"AKAv1-MD5") && strcmp(alg,"AKAv2-MD5")) return false;
    /* qop is OPTIONAL in RFC 3310. When offered it MUST contain "auth"; a
     * quoted list ("auth,auth-int") is accepted because we select auth. */
    if (qop[0]) {
        /* Token list match: the challenge is acceptable ONLY if it offers the
         * "auth" qop (we compute a qop=auth response). A quoted list such as
         * "auth,auth-int" is acceptable; "auth-int" alone is NOT (it is a
         * different, unimplemented digest) and fails closed. */
        bool has_auth=false;
        const char *p=qop;
        while (*p) {
            while (*p==' '||*p=='\t'||*p==',') p++;
            size_t len=strcspn(p,", \t");
            if (len==4 && !strncmp(p,"auth",4)) { has_auth=true; break; }
            p+=len;
        }
        if (!has_auth) return false;
    }
    uint8_t random[7];if(getentropy(random,sizeof random)) return false;
    for(unsigned i=0;i<sizeof random;i++) snprintf(cnonce+2*i,3,"%02x",random[i]);
    return true;
}

/* Copy the first Safety-Server "ipsec-3gpp" offer value (the whole header
 * value is one offer list; we take the leading ipsec-3gpp token only). */
bool ims_sip_security_server(const char *hdr, size_t hdr_len,
                             char *out, size_t outcap)
{
    if (!hdr || !out || outcap == 0) return false;
    out[0] = 0;
    size_t i = 0;
    while (i < hdr_len) {
        while (i < hdr_len && (hdr[i] == ' ' || hdr[i] == '\t' || hdr[i] == ',')) i++;
        if (hdr_len - i < 11 || strncmp(hdr + i, "ipsec-3gpp", 10) != 0) {
            /* Not an ipsec-3gpp offer here; skip to the next comma. */
            const char *c = memchr(hdr + i, ',', hdr_len - i);
            if (!c) break;
            i = (size_t)(c - hdr) + 1;
            continue;
        }
        size_t j = i;
        while (j < hdr_len && hdr[j] != ',') j++;
        size_t len = j - i;
        while (len && (hdr[i + len - 1] == ' ' || hdr[i + len - 1] == '\t')) len--;
        if (len >= outcap) len = outcap - 1;
        memcpy(out, hdr + i, len);
        out[len] = 0;
        return len > 0;
    }
    return false;
}

/* RFC 2617 digest = H( H(A1) : nonce : nc : cnonce : qop : H(A2) )
 * IMS AKA: A1 = impi : realm : RESPONSE, where RESPONSE is base64(RES).
 * A2 for REGISTER = method : uri. */
static bool md5cathex(const char **parts, size_t np, char out[33])
{
    size_t total=1; int rc;
    for (size_t i=0;i<np;i++) total+=strlen(parts[i])+(i+1<np?1:0);
    char *sbuf=(char *)malloc(total); if(!sbuf) return false;
    size_t off=0;
    for (size_t i=0;i<np;i++) {
        size_t l=strlen(parts[i]);
        memcpy(sbuf+off,parts[i],l); off+=l;
        if (i+1<np) { sbuf[off++]=':'; }
    }
    sbuf[off]=0;
    rc=nv_md5_hex((const uint8_t*)sbuf,off,out);
    free(sbuf);
    return rc==0;
}
size_t ims_sip_authorization_build(char *out, size_t cap,
                                   const struct ims_sip_digest_params *p, bool is_aka)
{
    if (!out || !p) return 0;
    char ha1[33], ha2[33], resp[33];
    const char *a1 = p->response ? p->response : "";
    const char *a1user = p->impu ? p->impu : "";
    /* IMPI includes its realm; AKA password is binary RES, not base64 text. */
    const char *username=!strncmp(a1user,"sip:",4)?a1user+4:a1user;
    const char *realm=p->realm?p->realm:"";
    if (is_aka) {
        uint8_t res[16], a1buf[512];size_t rn=0;
        if (!ims_base64_decode(a1,strlen(a1),res,sizeof res,&rn) || rn<4 || rn>16) return 0;
        int n=snprintf((char *)a1buf,sizeof a1buf,"%s:%s:",username,realm);
        if (n<0 || (size_t)n+rn>sizeof a1buf) { sip_wipe(res,sizeof res);return 0; }
        memcpy(a1buf+n,res,rn);
        int rc=nv_md5_hex(a1buf,(size_t)n+rn,ha1);
        sip_wipe(a1buf,sizeof a1buf);sip_wipe(res,sizeof res);
        if(rc) return 0;
    } else {
        const char *pp[]={username,realm,a1};
        if (!md5cathex(pp,3,ha1)) return 0;
    }
    const char *a2u=p->uri?p->uri:""; const char *m=p->method?p->method:"REGISTER";
    const char *pa2[]={m,a2u};
    if (!md5cathex(pa2,2,ha2)) return 0;
    /* The challenged algorithm is echoed verbatim (AKAv1-MD5 or AKAv2-MD5);
     * it is NEVER substituted. RFC 3310: qop is OPTIONAL; when the challenge
     * offered it respond with qop=auth + nc, otherwise legacy digest form. */
    const char *alg = (p->algorithm && *p->algorithm) ? p->algorithm
                                                      : (is_aka ? "AKAv1-MD5" : "MD5");
    bool use_qop = !(p->qop && (strcmp(p->qop,"none")==0 || p->qop[0]==0));
    struct buf b={out,cap,0};
    if (use_qop) {
        char nc[9];snprintf(nc,sizeof nc,"%08x",p->nonce_count?p->nonce_count:1u);
        const char *pd[]={ha1,p->nonce?p->nonce:"",nc,p->cnonce?p->cnonce:"","auth",ha2};
        if (!md5cathex(pd,6,resp)) return 0;
        if (!addf(&b,"Authorization: Digest username=\"%s\", realm=\"%s\", nonce=\"%s\", uri=\"%s\", "
                  "response=\"%s\", algorithm=%s, cnonce=\"%s\", nc=%s, qop=auth\r\n",
                  username, realm, p->nonce?p->nonce:"", a2u,
                  resp, alg, p->cnonce?p->cnonce:"", nc)) return 0;
    } else {
        const char *pd[]={ha1,p->nonce?p->nonce:"",ha2};
        if (!md5cathex(pd,3,resp)) return 0;
        if (!addf(&b,"Authorization: Digest username=\"%s\", realm=\"%s\", nonce=\"%s\", uri=\"%s\", "
                  "response=\"%s\", algorithm=%s\r\n",
                  username, realm, p->nonce?p->nonce:"", a2u, resp, alg)) return 0;
    }
    return b.len;
}

size_t ims_sip_message_build(char *out, size_t cap, const char *impu, const char *to,
                             const char *from, const char *route_uri, uint16_t tag,
                             const void *body, size_t body_len)
{
    if (!out || !impu || !to || !from || !body) return 0;
    /* Legacy signature: no home domain / local IP available. Delegate to the
     * standards builder with the recipient used verbatim and the IMPU host as
     * the home domain so a bare number still yields a valid R-URI. */
    const char *dom = from ? strchr(from, '@') : NULL;
    char home[128] = {0};
    if (dom) snprintf(home, sizeof home, "%s", dom + 1);
    return ims_sip_message_build_ex(out, cap, impu, home, to, NULL, 0,
                                    route_uri, tag, body, body_len);
}

size_t ims_sip_message_build_ex(char *out, size_t cap,
                                const char *impu, const char *home_domain,
                                const char *to, const char *local_ip,
                                uint16_t local_port, const char *route_uri,
                                uint16_t tag, const void *body, size_t body_len)
{
    if (!out || !impu || !to || !body || body_len == 0) return 0;
    /* Request-URI: a supplied sip:/tel: URI is used verbatim. A bare number is
     * encoded as "sip:<digits>@<home_domain>" (KPN terminates via the IMS
     * domain); a "+" prefix is preserved. */
    char ruri[256];
    if (!strncmp(to, "sip:", 4) || !strncmp(to, "tel:", 4))
        snprintf(ruri, sizeof ruri, "%s", to);
    else {
        const char *host = (home_domain && *home_domain) ? home_domain : "localhost";
        snprintf(ruri, sizeof ruri, "sip:%s@%s", to, host);
    }
    uint8_t random[16];char token[33];
    if(getentropy(random,sizeof random)) return 0;
    for(unsigned i=0;i<sizeof random;i++) snprintf(token+2*i,3,"%02x",random[i]);
    struct buf b={out,cap,0};
    if (!addf(&b,"MESSAGE %s SIP/2.0\r\n", ruri)) return 0;
    if (local_ip && *local_ip) {
        if (strchr(local_ip, ':'))
            { if (!addf(&b,"Via: SIP/2.0/UDP [%s]:%u;branch=z9hG4bK%s\r\n",
                        local_ip, (unsigned)local_port, token)) return 0; }
        else
            { if (!addf(&b,"Via: SIP/2.0/UDP %s:%u;branch=z9hG4bK%s\r\n",
                        local_ip, (unsigned)local_port, token)) return 0; }
    } else {
        if (!addf(&b,"Via: SIP/2.0/UDP ims;branch=z9hG4bK%s\r\n", token)) return 0;
    }
    if (!addf(&b,"Max-Forwards: 70\r\n")) return 0;
    /* From carries an originator tag; To has none (it is the callee). */
    if (!addf(&b,"From: <%s>;tag=nuxel%u\r\n", impu, (unsigned)tag)) return 0;
    if (!addf(&b,"To: <%s>\r\n", ruri)) return 0;
    if (!addf(&b,"Call-ID: nuxel-msg-%s\r\n", token)) return 0;
    if (!addf(&b,"CSeq: 1 MESSAGE\r\n")) return 0;
    /* Route: only a real sip:/tel: URI is used; a bare host is wrapped with an
     * explicit scheme and the loose-route ;lr flag (RFC 3261 8.1.2). */
    if (route_uri && *route_uri) {
        if (*route_uri=='<') {
            if (!addf(&b,"Route: %s\r\n",route_uri)) return 0;
        } else if (!strncmp(route_uri, "sip:", 4) || !strncmp(route_uri, "tel:", 4)) {
            if (strstr(route_uri, ";lr"))
                { if (!addf(&b,"Route: <%s>\r\n", route_uri)) return 0; }
            else
                { if (!addf(&b,"Route: <%s;lr>\r\n", route_uri)) return 0; }
        } else {
            if (!addf(&b,"Route: <sip:%s;lr>\r\n", route_uri)) return 0;
        }
    }
    /* UE-originated identity is P-Preferred-Identity, not P-Asserted. */
    if (!addf(&b,"P-Preferred-Identity: <%s>\r\n", impu)) return 0;
    if (!addf(&b,"Content-Type: application/vnd.3gpp.sms\r\n")) return 0;
    if (!addf(&b,"Content-Length: %u\r\n\r\n", (unsigned)body_len)) return 0;
    if (!addn(&b,body,body_len)) return 0;
    return b.len;
}

/* Find a header value by case-insensitive name in a SIPS response; bounded. */
static const uint8_t *ragain_header(const uint8_t *msg, size_t len, const char *name,
                                    size_t *vlen)
{
    size_t nlen = strlen(name);
    if (len < nlen + 2) return NULL;
    const uint8_t *end = msg + len;
    const uint8_t *le = memchr(msg, '\n', len);
    if (!le) return NULL;
    const uint8_t *p = le + 1;
    while (p + nlen + 1 < end) {
        const uint8_t *e = memchr(p, '\n', (size_t)(end - p));
        if (!e) break;
        size_t llen = (size_t)(e - p);
        if(llen==0 || (llen==1 && *p=='\r')) break;
        if (llen >= nlen + 1 && p[nlen] == ':' &&
            strncasecmp((const char *)p, name, nlen) == 0) {
            const uint8_t *v = p + nlen + 1;
            while (v < e && (*v == ' ' || *v == '\t')) v++;
            size_t vl = (size_t)(e - v);
            if (vl && v[vl - 1] == '\r') vl--;
            if (vlen) *vlen = vl;
            return v;
        }
        p = e + 1;
    }
    return NULL;
}

bool ims_sip_response_parse(const void *msg, size_t len, struct ims_sip_response *out)
{
    if (!msg || !out) return false;
    const uint8_t *b = (const uint8_t *)msg;
    out->code = 0;
    out->cseq = 0;
    out->cseq_method[0] = 0;
    out->body_len = 0;
    out->have_content_length = false;
    if (len < 12 || memcmp(b, "SIP/2.0 ", 8) != 0) return false;
    if (b[8] < '1' || b[8] > '6' || b[9] < '0' || b[9] > '9' ||
        b[10] < '0' || b[10] > '9') return false;
    out->code = (b[8] - '0') * 100 + (b[9] - '0') * 10 + (b[10] - '0');
    /* CSeq: "<seq> <METHOD>" — take the method token after the first SP. */
    size_t vl = 0;
    const uint8_t *c = ragain_header(b, len, "CSeq", &vl);
    if (c) {
        size_t i = 0;
        while (i < vl && (c[i] == ' ' || c[i] == '\t')) i++;
        unsigned long seq = 0;
        size_t d0 = i;
        while (i < vl && c[i] >= '0' && c[i] <= '9' && i - d0 < 10)
            seq = seq * 10u + (unsigned long)(c[i++] - '0');
        out->cseq = (uint32_t)seq;
        while (i < vl && (c[i] == ' ' || c[i] == '\t')) i++;
        size_t j = 0;
        while (i < vl && j + 1 < sizeof out->cseq_method &&
               ((c[i] >= 'A' && c[i] <= 'Z') || (c[i] >= 'a' && c[i] <= 'z')))
            out->cseq_method[j++] = (char)toupper(c[i++]);
        out->cseq_method[j] = 0;
    }
    const uint8_t *hdr_end = memmem(b, len, "\r\n\r\n", 4);
    const uint8_t *body = hdr_end ? hdr_end + 4 : NULL;
    const uint8_t *cl = ragain_header(b, len, "Content-Length", &vl);
    if (cl) {
        unsigned v = 0;
        for (size_t i = 0; i < vl && cl[i] >= '0' && cl[i] <= '9' && i < 9; i++)
            v = v * 10u + (unsigned)(cl[i] - '0');
        out->body_len = v;
        out->have_content_length = true;
    } else if (body) {
        out->body_len = (unsigned)(len - (size_t)(body - b));
    }
    return true;
}

/* Copies only header values, never scans into a binary RP body. */
bool ims_sip_header(const void *msg,size_t n,const char *name,char *out,size_t cap)
{
    size_t len=0;const uint8_t *v=ragain_header(msg,n,name,&len);
    if (!v || !len || len>=cap) return false;
    /* A header value inside the request body may be terminated by a
     * whitespace/CR/LF boundary; stop at the first line break. */
    size_t vlen = 0;
    while (vlen < len && v[vlen] != '\r' && v[vlen] != '\n') {
        if (v[vlen] < 32 && v[vlen] != '\t') return false;
        vlen++;
    }
    if (!vlen) return false;
    memcpy(out,v,vlen);out[vlen]=0;return true;
}
/* Parse the leading sequence number of a "CSeq: <n> <METHOD>" value. */
static bool sip_cseq_number(const char *v,unsigned *out)
{
    while(*v==' '||*v=='\t') v++;
    if(*v<'0'||*v>'9') return false;
    unsigned n=0;
    for(const char *c=v;*c>='0'&&*c<='9';c++){ if(n>100000000u) return false; n=n*10u+(unsigned)(*c-'0'); }
    *out=n; return true;
}

/* RFC 3261 17.1.3 / 8.1.3.5 transaction match: same top Via branch, same
 * Call-ID and same CSeq sequence number. The CSeq NUMBER (not its textual
 * form) is authoritative: a responder may echo it with different spacing, and
 * the method is fixed by the caller's request. */
bool ims_sip_same_transaction(const void *request,size_t rn,const void *reply,size_t n)
{
    char a[256],b[256];
    if(!ims_sip_header(request,rn,"Call-ID",a,sizeof a) ||
       !ims_sip_header(reply,n,"Call-ID",b,sizeof b) || strcmp(a,b)) return false;
    unsigned na=0,nb=0;
    if(!ims_sip_header(request,rn,"CSeq",a,sizeof a) ||
       !ims_sip_header(reply,n,"CSeq",b,sizeof b)) return false;
    if(!sip_cseq_number(a,&na) || !sip_cseq_number(b,&nb) || na!=nb) return false;
    /* RFC 3581 5: a crossed response may lack our Via/branch; Call-ID +
     * CSeq above already bind the reply to OUR transaction there. When the
     * reply DOES carry one of our branches, it must be the SAME branch. */
    bool req_via = ims_sip_header(request,rn,"Via",a,sizeof a);
    bool rep_via = ims_sip_header(reply,n,"Via",b,sizeof b);
    if(!req_via || !rep_via) return true;
    char *ap=strstr(a,"branch="),*bp=strstr(b,"branch=");
    if(!ap || !bp) return true;
    size_t an=strcspn(ap,"; ,\t"),bn=strcspn(bp,"; ,\t");
    return an==bn && !memcmp(ap,bp,an);
}
bool ims_sip_sms_parse(const void *msg,size_t n,struct ims_sip_sms_request *r)
{
    if(!msg || !r || n<16 || memcmp(msg,"MESSAGE ",8)) return false;
    memset(r,0,sizeof *r);
    const uint8_t *p=msg,*end=memmem(p,n,"\r\n\r\n",4);
    if(!end) return false;
    char type[80],length[16],seq[80];
    if(!ims_sip_header(msg,n,"Content-Type",type,sizeof type) ||
       strcasecmp(type,"application/vnd.3gpp.sms") ||
       !ims_sip_header(msg,n,"Content-Length",length,sizeof length) ||
       !ims_sip_header(msg,n,"CSeq",seq,sizeof seq) ||
       !ims_sip_header(msg,n,"Via",r->via,sizeof r->via) ||
       !ims_sip_header(msg,n,"From",r->from,sizeof r->from) ||
       !ims_sip_header(msg,n,"To",r->to,sizeof r->to) ||
       !ims_sip_header(msg,n,"Call-ID",r->call_id,sizeof r->call_id)) return false;
    unsigned long len=0;
    for(const char *q=length;*q;q++) {if(*q<'0'||*q>'9') return false;len=len*10+*q-'0';if(len>300)return false;}
    char *se;unsigned long cs=strtoul(seq,&se,10);
    if(se==seq || cs>0x7fffffff || strcmp(se," MESSAGE")) return false;
    r->cseq=(uint32_t)cs;r->body=end+4;r->body_len=n-(size_t)(r->body-p);
    return r->body_len==len && len>=2;
}
size_t ims_sip_sms_response(char *out,size_t cap,const struct ims_sip_sms_request *r,unsigned code)
{
    if(!out || !r || (code!=200 && code!=202 && code!=400 && code!=500)) return 0;
    const char *reason=code==200?"OK":code==202?"Accepted":code==400?"Bad Request":"Server Internal Error";
    struct buf b={out,cap,0};
    if(!addf(&b,"SIP/2.0 %u %s\r\nVia: %s\r\nFrom: %s\r\nTo: %s%s\r\nCall-ID: %s\r\nCSeq: %u MESSAGE\r\nContent-Length: 0\r\n\r\n",
        code,reason,r->via,r->from,r->to,strstr(r->to,";tag=")?"":";tag=nuxel-rp",r->call_id,r->cseq))return 0;
    return b.len;
}

/* ======================= VOICE / DIALOG WIRE CODEC ======================= */
static bool vhdr_copy(const void *msg, size_t n, const char *name, char *out, size_t cap)
{
    if (!out || cap == 0) return false;
    out[0] = 0;
    if (!ims_sip_header(msg, n, name, out, cap)) { out[0] = 0; return false; }
    return true;
}

bool ims_sip_unbracket(const char *in, char *out, size_t cap)
{
    if (!in || !out || !cap) return false;
    while (*in == ' ' || *in == '\t') in++;
    if (*in == '<') {
        const char *e = strchr(in + 1, '>');
        size_t l = e ? (size_t)(e - in - 1) : 0;
        if (!e || l == 0 || l >= cap) return false;
        memcpy(out, in + 1, l); out[l] = 0; return true;
    }
    size_t l = strcspn(in, ";, \t\r\n");
    if (!l || l >= cap) return false;
    memcpy(out, in, l); out[l] = 0;
    return true;
}

bool ims_sip_addr_tag(const char *addr, char *out, size_t cap)
{
    if (!addr || !out || !cap) return false;
    out[0] = 0;
    const char *p = addr;
    while ((p = strstr(p, "tag=")) != NULL) {
        /* Must be a parameter start: at the beginning or after ';'. */
        if (p == addr || p[-1] == ';' || p[-1] == ' ' || p[-1] == '\t' || p[-1] == '>') {
            p += 4;
            if (*p == '"') p++;
            size_t l = strcspn(p, ";,> \t\r\n\"");
            if (l == 0 || l >= cap) return false;
            memcpy(out, p, l); out[l] = 0;
            return true;
        }
        p += 4;
    }
    return false;
}

bool ims_sip_addr_uri(const char *addr, char *out, size_t cap)
{
    if (!addr || !out || !cap) return false;
    while (*addr == ' ' || *addr == '\t') addr++;
    const char *lt = strchr(addr, '<');
    if (lt) {
        const char *gt = strchr(lt + 1, '>');
        size_t l = gt ? (size_t)(gt - lt - 1) : 0;
        if (!gt || !l || l >= cap) return false;
        memcpy(out, lt + 1, l); out[l] = 0;
        return true;
    }
    size_t l = strcspn(addr, "; \t\r\n");
    if (!l || l >= cap) return false;
    memcpy(out, addr, l); out[l] = 0;
    /* Unbracketed display-name form: keep the last token if it is a URI. */
    const char *sp = strrchr(out, ' ');
    if (sp && (strstr(sp, "sip:") || strstr(sp, "tel:"))) {
        char tmp[IMS_SIP_URI_MAX];
        size_t tl = strlen(sp + 1);
        if (tl && tl < sizeof tmp) {
            memcpy(tmp, sp + 1, tl + 1);
            snprintf(out, cap, "%s", tmp);
        }
    }
    return true;
}

size_t ims_sip_addr_format(char *out, size_t cap, const char *uri, const char *tag)
{
    if (!out || !uri || !cap) return 0;
    /* RFC 3261 25.1: accept a bare URI or a name-addr (display-name followed
     * by <URI>). Rebuild exactly one header-level tag. URI parameters inside
     * <...> are retained; header parameters after '>' (including a stale tag)
     * are replaced. Quoted display names may contain '<' or '>'. */
    while (*uri == ' ' || *uri == '\t') uri++;
    const char *open = NULL;
    bool quoted = false, escaped = false;
    for (const char *q = uri; *q; q++) {
        if (escaped) { escaped = false; continue; }
        if (quoted && *q == '\\') { escaped = true; continue; }
        if (*q == '"') { quoted = !quoted; continue; }
        if (!quoted && *q == '<') { open = q; break; }
    }
    bool have_tag = tag && *tag;
    char addr[IMS_SIP_ADDR_MAX * 2];
    if (open) {
        const char *close = strchr(open + 1, '>');
        if (!close || close == open + 1) return 0;
        const char *display_end = open;
        while (display_end > uri && (display_end[-1] == ' ' || display_end[-1] == '\t'))
            display_end--;
        const char *after = close + 1;
        while (*after == ' ' || *after == '\t') after++;
        if (*after && *after != ';') return 0;
        int k;
        if (display_end > uri)
            k = have_tag ? snprintf(addr, sizeof addr, "%.*s <%.*s>;tag=%s",
                                    (int)(display_end - uri), uri,
                                    (int)(close - open - 1), open + 1, tag)
                         : snprintf(addr, sizeof addr, "%.*s <%.*s>",
                                    (int)(display_end - uri), uri,
                                    (int)(close - open - 1), open + 1);
        else
            k = have_tag ? snprintf(addr, sizeof addr, "<%.*s>;tag=%s",
                                    (int)(close - open - 1), open + 1, tag)
                         : snprintf(addr, sizeof addr, "<%.*s>",
                                    (int)(close - open - 1), open + 1);
        if (k < 0 || (size_t)k >= sizeof addr) return 0;
    } else {
        int k = have_tag ? snprintf(addr, sizeof addr, "<%s>;tag=%s", uri, tag)
                         : snprintf(addr, sizeof addr, "<%s>", uri);
        if (k < 0 || (size_t)k >= sizeof addr) return 0;
    }
    if (strlen(addr) >= cap) return 0;
    memcpy(out, addr, strlen(addr) + 1);
    return strlen(out);
}

unsigned ims_sip_session_expires_seconds(const char *value)
{
    if (!value) return 0;
    while (*value == ' ' || *value == '\t') value++;
    unsigned long v = 0;
    const char *p = value;
    while (*p >= '0' && *p <= '9') { v = v * 10 + (unsigned long)(*p - '0'); p++; }
    if (p == value) return 0;
    if (*p && *p != ';' && *p != ' ' && *p != '\t' && *p != '\r' && *p != '\n') return 0;
    return v > 86400 ? 86400u : (unsigned)v;
}

bool ims_sip_token_list_has(const char *value, const char *token)
{
    if (!value || !token || !*token) return false;
    size_t tl = strlen(token);
    const char *p = value;
    while (*p) {
        while (*p == ' ' || *p == '\t' || *p == ',') p++;
        const char *e = p;
        while (*e && *e != ',') e++;
        const char *te = e;
        while (te > p && (te[-1] == ' ' || te[-1] == '\t')) te--;
        if ((size_t)(te - p) == tl && strncasecmp(p, token, tl) == 0) return true;
        p = e;
    }
    return false;
}

/* Append a complete "Name: value" header line. */
static bool vadd_line(struct buf *b, const char *name, const char *value)
{
    return add(b, name) && add(b, ": ") && add(b, value) && add(b, "\r\n");
}

/* RFC 3261 18.2.1 / RFC 3581: add "received" and honour rport in the top
 * Via of a response. The branch, transport, sent-by and every downstream Via
 * remain as received. The top Via may already carry checks against spoofing
 * (received/rport) and must not be rewritten here. */
static bool via_add_response_params(struct buf *b, const char *via,
                                    const char *source_ip)
{
    if (!via || !*via || !source_ip || !*source_ip)
        return via && *via && add(b, via);
    const char *end = via + strlen(via);
    const char *semi = memchr(via, ';', (size_t)(end - via));
    const char *p = semi;
    bool have_received = false, have_rport = false, rport_value = false;
    while (p && p < end) {
        const char *q = p + 1;
        while (q < end && (*q == ' ' || *q == '\t')) q++;
        const char *name = q;
        while (q < end && *q != '=' && *q != ';' && *q != ' ' && *q != '\t') q++;
        size_t nl = (size_t)(q - name);
        bool has_value = false;
        if (q < end && *q == '=') {
            has_value = true;
            while (q < end && *q != ';') q++;
        }
        if (nl == 8 && !strncasecmp(name, "received", 8)) have_received = true;
        if (nl == 5 && !strncasecmp(name, "rport", 5)) {
            have_rport = true;
            rport_value = has_value;
        }
        p = (q < end && *q == ';') ? q + 1 : NULL;
    }
    bool ok = addn(b, via, (size_t)(end - via));
    if (!have_received) ok = ok && add(b, ";received=") && add(b, source_ip);
    if (have_rport && !rport_value) ok = ok && add(b, ";rport");
    return ok;
}

/* Preserve every proxy hop, including compact Via headers. Never silently
 * truncate a routing chain: a partial response cannot reach the caller. */
static bool voice_headers(const void *msg, size_t len, const char *name, const char *compact, char *out, size_t cap)
{
    const char *p = msg, *end = p + len;
    size_t used = 0;
    bool continuation = false;
    out[0] = 0;
    while (p < end) {
        const char *nl = memchr(p, '\n', (size_t)(end - p));
        if (!nl) break;
        const char *e = nl;
        if (e > p && e[-1] == '\r') e--;
        if (e == p) break;
        const char *v = NULL;
        bool folded = *p == ' ' || *p == '\t';
        if (folded && continuation) v = p;
        else if (!folded) {
            continuation = false;
            const char *colon = memchr(p, ':', (size_t)(e - p));
            if (colon && (((size_t)(colon - p) == strlen(name) && !strncasecmp(p, name, strlen(name))) ||
                          (compact && (colon - p) == 1 && tolower((unsigned char)*p) == *compact))) {
                v = colon + 1;
                continuation = true;
            }
        }
        if (v) {
            while (v < e && (*v == ' ' || *v == '\t')) v++;
            size_t n = (size_t)(e - v);
            size_t sep = used ? (folded ? 1 : 2) : 0;
            if (!n || used + sep + n >= cap) return false;
            if (sep) { out[used++] = folded ? ' ' : ','; if (!folded) out[used++] = ' '; }
            memcpy(out + used, v, n); used += n; out[used] = 0;
        }
        p = nl + 1;
    }
    return true;
}

static bool vparse(const void *msg, size_t len, struct ims_sip_vreq *o)
{
    if (!msg || !o || len < 16) return false;
    const uint8_t *m = (const uint8_t *)msg;
    memset(o, 0, sizeof *o);
    const uint8_t *he = memmem(m, len, "\r\n\r\n", 4);
    if (!he) he = memmem(m, len, "\n\n", 2);
    if (!he) return false;
    if (!memcmp(m, "SIP/2.0 ", 8)) {
        o->is_response = true;
    } else {
        /* METHOD SP Request-URI SP SIP/2.0 */
        size_t i = 0;
        while (i < len && m[i] != ' ') i++;
        if (i == 0 || i >= sizeof o->method || i + 1 >= len) return false;
        memcpy(o->method, m, i); o->method[i] = 0;
        for (size_t k = 0; k < i; k++) {
            char c = o->method[k];
            if (!((c >= 'A' && c <= 'Z') || (c >= 'a' && c <= 'z'))) return false;
        }
        size_t u = i + 1, j = u;
        while (j < len && m[j] != ' ' && m[j] != '\r' && m[j] != '\n') j++;
        size_t ul = j - u;
        if (ul == 0 || ul >= sizeof o->ruri) return false;
        memcpy(o->ruri, m + u, ul); o->ruri[ul] = 0;
        /* Request-Line: METHOD SP Request-URI SP SIP/2.0 (trailing CRLF or
         * extra spaces are legal; the version token is mandatory). */
        while (j < len && m[j] == ' ') j++;
        if (j + 8 > len || memcmp(m + j, "SIP/2.0", 7) != 0) return false;
        if (j + 7 < len && m[j + 7] != '\r' && m[j + 7] != '\n' && m[j + 7] != ' ') return false;
    }
    (void)vhdr_copy(msg, len, "Call-ID", o->call_id, sizeof o->call_id);
    if (!o->call_id[0]) (void)vhdr_copy(msg, len, "i", o->call_id, sizeof o->call_id);
    (void)vhdr_copy(msg, len, "From", o->from, sizeof o->from);
    (void)vhdr_copy(msg, len, "To", o->to, sizeof o->to);
    if (!voice_headers(msg, len, "Via", "v", o->via, sizeof o->via) || !o->via[0]) return false;
    if (!voice_headers(msg, len, "Record-Route", NULL, o->record_routes, sizeof o->record_routes)) return false;
    (void)vhdr_copy(msg, len, "Contact", o->contact, sizeof o->contact);
    o->raw = msg;
    o->raw_len = len;
    /* TS 24.229 5.4.7.4: on the terminating side the authorized (trusted)
     * caller identity is the P-Asserted-Identity the serving network inserted;
     * From can be edited by the originator. Keep the FIRST value only (a PAI
     * may carry a sip: URI plus a tel: URI); bounded, verbatim. */
    (void)vhdr_copy(msg, len, "P-Asserted-Identity", o->p_asserted, sizeof o->p_asserted);
    {   /* first entry of a comma-separated PAI list, angle brackets kept */
        size_t l = strcspn(o->p_asserted, ","); o->p_asserted[l] = 0;
    }
    (void)vhdr_copy(msg, len, "Record-Route", o->record_route, sizeof o->record_route);
    (void)vhdr_copy(msg, len, "Session-Expires", o->session_expires, sizeof o->session_expires);
    (void)vhdr_copy(msg, len, "Content-Type", o->content_type, sizeof o->content_type);
    (void)ims_sip_addr_tag(o->from, o->from_tag, sizeof o->from_tag);
    (void)ims_sip_addr_tag(o->to, o->to_tag, sizeof o->to_tag);
    {
        const char *p = strstr(o->via, "branch=");
        if (p) {
            p += 7;
            size_t l = strcspn(p, ";, \t\r\n");
            if (l && l < sizeof o->branch) { memcpy(o->branch, p, l); o->branch[l] = 0; }
        }
        /* RFC 3261 22.1: a request from a proxy/endpoint must carry the
         * mandatory magic-cookie branch. Rejecting it here keeps the reply
         * builder from addressing a transaction that cannot be matched. */
        if (!o->is_response && strncmp(o->branch, "z9hG4bK", 7) != 0) return false;
    }
    {
        char cseq[80];
        if (vhdr_copy(msg, len, "CSeq", cseq, sizeof cseq)) {
            char *e = NULL;
            unsigned long v = strtoul(cseq, &e, 10);
            if (e && e != cseq) o->cseq = v > 0x7fffffffUL ? 0 : (uint32_t)v;
        }
    }
    /* First Record-Route entry only. */
    {
        char tmp[IMS_SIP_ADDR_MAX + 64];
        if (ims_sip_unbracket(o->record_route, tmp, sizeof tmp)) {
            if (strlen(tmp) >= sizeof o->record_route) return false;
            memcpy(o->record_route, tmp, strlen(tmp) + 1);
        } else {
            size_t l = strcspn(o->record_route, ",");
            o->record_route[l] = 0;
        }
    }
    const uint8_t *body = he + ((he[0] == '\r') ? 4 : 2);
    char cl[24];
    size_t avail = (size_t)((m + len) - body);
    if (vhdr_copy(msg, len, "Content-Length", cl, sizeof cl)) {
        unsigned long v = 0;
        for (const char *p = cl; *p >= '0' && *p <= '9'; p++) {
            v = v * 10 + (unsigned long)(*p - '0');
            if (v > 65536) return false;
        }
        if (v > avail) return false;
        avail = (size_t)v;
    }
    o->body = body;
    o->body_len = avail;
    return true;
}

bool ims_sip_vparse(const void *msg, size_t len, struct ims_sip_vreq *out)
{
    return vparse(msg, len, out);
}

static char ims_sip_rx_source[64];
void ims_sip_set_rx_source(const char *ip)
{
    if (!ip) { ims_sip_rx_source[0] = 0; return; }
    snprintf(ims_sip_rx_source, sizeof ims_sip_rx_source, "%s", ip);
}
const char *ims_sip_get_rx_source(void) { return ims_sip_rx_source; }

size_t ims_sip_vreq_build(char *out, size_t cap, const struct ims_sip_vreq_build *b)
{
    if (!out || !b || !b->method || !b->ruri || !b->impu || !b->local_ip ||
        !b->from_tag || !b->call_id || !b->branch)
        return 0;
    uint16_t adv = b->advertised_port ? b->advertised_port : b->local_port;
    const int v6 = strchr(b->local_ip, ':') != NULL;
    uint8_t random[8]; char dflt_branch[40];
    const char *branch = b->branch;
    if (!branch[0]) {
        if (getentropy(random, sizeof random)) return 0;
        char t[24] = {0};
        for (unsigned i = 0; i < sizeof random; i++) snprintf(t + 2 * i, 3, "%02x", random[i]);
        snprintf(dflt_branch, sizeof dflt_branch, "z9hG4bKnx%s", t);
        branch = dflt_branch;
    }
    struct buf r = {out, cap, 0};
    if (!addf(&r, "%s %s SIP/2.0\r\n", b->method, b->ruri)) return 0;
    if (v6)
        { if (!addf(&r, "Via: SIP/2.0/UDP [%s]:%u;branch=%s\r\n", b->local_ip, (unsigned)adv, branch)) return 0; }
    else
        { if (!addf(&r, "Via: SIP/2.0/UDP %s:%u;branch=%s\r\n", b->local_ip, (unsigned)adv, branch)) return 0; }
    if (!add(&r, "Max-Forwards: 70\r\n")) return 0;
    {
        char from[IMS_SIP_ADDR_MAX + IMS_SIP_TAG_MAX];
        if (!ims_sip_addr_format(from, sizeof from, b->impu, b->from_tag)) return 0;
        if (!vadd_line(&r, "From", from)) return 0;
    }
    {
        char to[IMS_SIP_ADDR_MAX + IMS_SIP_TAG_MAX];
        if (!ims_sip_addr_format(to, sizeof to, b->to_uri ? b->to_uri : b->ruri, b->to_tag)) return 0;
        if (!vadd_line(&r, "To", to)) return 0;
    }
    if (!vadd_line(&r, "Call-ID", b->call_id)) return 0;
    if (!addf(&r, "CSeq: %u %s\r\n", b->cseq, b->method)) return 0;
    for (unsigned i = 0; i < b->route_count; i++) {
        if (!b->routes || !b->routes[i]) continue;
        if (!addf(&r, "Route: <%s>\r\n", b->routes[i])) return 0;
    }
    if (b->contact) {
        if (v6)
            { if (!addf(&r, "Contact: <sip:%s@[%s]:%u;transport=udp>\r\n", b->contact, b->local_ip, (unsigned)adv)) return 0; }
        else
            { if (!addf(&r, "Contact: <sip:%s@%s:%u;transport=udp>\r\n", b->contact, b->local_ip, (unsigned)adv)) return 0; }
    }
    if (b->ppreferred && !vadd_line(&r, "P-Preferred-Identity", b->ppreferred)) return 0;
    if (b->passerted && !vadd_line(&r, "P-Asserted-Identity", b->passerted)) return 0;
    if (b->session_expires && !vadd_line(&r, "Session-Expires", b->session_expires)) return 0;
    if (b->extra && !add(&r, b->extra)) return 0;
    if (b->body && b->body_len) {
        if (!vadd_line(&r, "Content-Type", b->content_type ? b->content_type : "application/sdp")) return 0;
        if (!addf(&r, "Content-Length: %u\r\n\r\n", (unsigned)b->body_len)) return 0;
        if (!addn(&r, (const char *)b->body, b->body_len)) return 0;
    } else {
        if (!add(&r, "Content-Length: 0\r\n\r\n")) return 0;
    }
    return r.len;
}

/* Copy one request header verbatim (incl. CRLF) into a response. Multiple
 * occurrences (Via, Record-Route) are all copied in wire order. */
static bool ragain_vcopy(struct buf *r, const void *msg, size_t len, const char *name)
{
    const char *p = msg, *end = p + len;
    size_t nl_name = strlen(name);
    while (p < end) {
        const char *nl = memchr(p, '\n', (size_t)(end - p));
        if (!nl) return true;
        const char *e = nl;
        if (e > p && e[-1] == '\r') e--;
        if (e == p) return true;   /* end of headers */
        const char *c = memchr(p, ':', (size_t)(e - p));
        if (c) {
            size_t kl = (size_t)(c - p);
            if (kl == nl_name && !strncasecmp(p, name, nl_name)) {
                if (!addn(r, p, (size_t)(nl + 1 - p))) return false;
            }
        }
        p = nl + 1;
    }
    return true;
}

/* The Via line whose name is spelled exactly `via_name` (or the compact
 * lowercase form of `compact`) is the top response Via and is the one to
 * receive RFC 3581/18.2.1 response parameters. */
static bool ragain_via_copy(struct buf *r, const void *msg, size_t len,
                            const char *via_name, const char *compact,
                            const char *source_ip)
{
    const char *p = msg, *end = p + len;
    size_t nl_name = strlen(via_name);
    bool first = true;
    while (p < end) {
        const char *nl = memchr(p, '\n', (size_t)(end - p));
        if (!nl) return false;   /* cut off before end of headers */
        const char *e = nl;
        if (e > p && e[-1] == '\r') e--;
        if (e == p) return first == false;
        const char *c = memchr(p, ':', (size_t)(e - p));
        if (c) {
            size_t kl = (size_t)(c - p);
            bool named = (kl == nl_name && !strncasecmp(p, via_name, nl_name)) ||
                         (compact && kl == strlen(compact) &&
                          !strncasecmp(p, compact, strlen(compact)));
            if (named) {
                const char *v = c + 1;
                while (v < e && (*v == ' ' || *v == '\t')) v++;
                size_t vl = (size_t)(e - v);
                if (!first) {
                    if (!addn(r, p, (size_t)(nl + 1 - p))) return false;
                } else {
                    char value[IMS_SIP_VIAS_MAX];
                    if (!vl || vl >= sizeof value) return false;
                    memcpy(value, v, vl); value[vl] = 0;
                    if (!addn(r, p, (size_t)(c - p + 1))) return false;
                    if (!add(r, " ")) return false;
                    if (!via_add_response_params(r, value, source_ip)) return false;
                    if (!add(r, "\r\n")) return false;
                }
                first = false;
            }
        }
        p = nl + 1;
    }
    return true;
}

/* Echo the request's identity-bearing headers verbatim. Only To may be
 * modified (append the local tag when the request had none, RFC 3261
 * 8.2.6.2). Everything else is copied as received, so a differential
 * carrier sees the exact routing/security/contact fields it sent. */
static bool echo_request_headers(struct buf *r, const struct ims_sip_vreq *q,
                                 const char *to_tag, const char *source_ip)
{
    char to[IMS_SIP_ADDR_MAX + IMS_SIP_TAG_MAX];
    bool have_to = false;
    const char *p = q->raw, *end = p + q->raw_len;
    if (!ragain_via_copy(r, q->raw, q->raw_len, "Via", "v", source_ip)) return false;
    if (!ragain_vcopy(r, q->raw, q->raw_len, "Record-Route")) return false;
    if (!ragain_vcopy(r, q->raw, q->raw_len, "From")) return false;
    while (p < end) {
        const char *nl = memchr(p, '\n', (size_t)(end - p));
        if (!nl) break;
        const char *e = nl;
        if (e > p && e[-1] == '\r') e--;
        if (e == p) break;
        if (e - p == 2 && !strncasecmp(p, "To", 2)) {
            const char *c = memchr(p, ':', (size_t)(e - p));
            if (!c) return false;
            const char *v = c + 1;
            while (v < e && (*v == ' ' || *v == '\t')) v++;
            size_t vl = (size_t)(e - v);
            char val[IMS_SIP_ADDR_MAX];
            if (!vl || vl >= sizeof val) return false;
            memcpy(val, v, vl);
            val[vl] = 0;
            char existing[IMS_SIP_TAG_MAX];
            if (ims_sip_addr_tag(val, existing, sizeof existing)) {
                if (!addn(r, p, (size_t)(nl + 1 - p))) return false;
            } else if (to_tag && to_tag[0]) {
                /* The incoming To is a bare URI (the local tag is ours), so
                 * append the tag at the URI/address end per RFC 3261. */
                const char *end = val + vl;
                while (end > val && (end[-1] == ' ' || end[-1] == '\t')) end--;
                if (strchr(val, '<') && end > val && end[-1] == '>') {
                    int k = snprintf(to, sizeof to, "To: %.*s;tag=%s\r\n",
                                     (int)(end - val), val, to_tag);
                    if (k < 0 || (size_t)k >= sizeof to) return false;
                } else {
                    int k = snprintf(to, sizeof to, "To: %.*s;tag=%s\r\n",
                                     (int)(end - val), val, to_tag);
                    if (k < 0 || (size_t)k >= sizeof to) return false;
                }
                if (!add(r, to)) return false;
            } else if (!addn(r, p, (size_t)(nl + 1 - p))) {
                return false;
            }
            have_to = true;
        }
        p = nl + 1;
    }
    if (!have_to) {
        /* No To in the request cannot happen for a valid dialog message. */
        char t[IMS_SIP_ADDR_MAX + IMS_SIP_TAG_MAX];
        if (!q->to[0] || !ims_sip_addr_format(t, sizeof t, q->to, to_tag)) return false;
        if (!vadd_line(r, "To", t)) return false;
    }
    if (!ragain_vcopy(r, q->raw, q->raw_len, "Call-ID")) return false;
    if (!ragain_vcopy(r, q->raw, q->raw_len, "CSeq")) return false;
    if (!ragain_vcopy(r, q->raw, q->raw_len, "Contact")) return false;
    return true;
}

size_t ims_sip_vresp_build(char *out, size_t cap, unsigned code,
                           const char *reason, const struct ims_sip_vresp_build *b)
{
    if (!out || !b || code < 100 || code > 699 || !b->call_id || !b->branch ||
        !b->cseq_method || !b->from) return 0;
    uint16_t adv = b->advertised_port ? b->advertised_port : b->local_port;
    const int v6 = b->local_ip && strchr(b->local_ip, ':');
    struct buf r = {out, cap, 0};
    if (!addf(&r, "SIP/2.0 %u %s\r\n", code, reason ? reason : "Nuxel")) return 0;
    const struct ims_sip_vreq *q = b->request;
    if (q && q->raw && q->raw_len) {
        if (!echo_request_headers(&r, q, b->to_tag && b->to_tag[0] ? b->to_tag : NULL,
                                  b->source_ip)) return 0;
        if (b->require && !vadd_line(&r, "Require", b->require)) return 0;
        if (b->rseq && !vadd_line(&r, "RSeq", b->rseq)) return 0;
        if (b->session_expires && !vadd_line(&r, "Session-Expires", b->session_expires)) return 0;
        if (b->extra && !add(&r, b->extra)) return 0;
        if (b->body && b->body_len) {
            if (!vadd_line(&r, "Content-Type", b->content_type ? b->content_type : "application/sdp")) return 0;
            if (!addf(&r, "Content-Length: %u\r\n\r\n", (unsigned)b->body_len)) return 0;
            if (!addn(&r, (const char *)b->body, b->body_len)) return 0;
        } else if (!add(&r, "Content-Length: 0\r\n\r\n")) {
            return 0;
        }
        return r.len;
    }
    if (b->via && b->via[0]) {
        if (!vadd_line(&r, "Via", b->via)) return 0;
    } else if (v6)
        { if (!addf(&r, "Via: SIP/2.0/UDP [%s]:%u;branch=%s\r\n", b->local_ip, (unsigned)adv, b->branch)) return 0; }
    else
        { if (!addf(&r, "Via: SIP/2.0/UDP %s:%u;branch=%s\r\n", b->local_ip ? b->local_ip : "ims", (unsigned)adv, b->branch)) return 0; }
    if (!vadd_line(&r, "From", b->from)) return 0;
    {
        /* The To header echoes the request's To value verbatim and only adds
         * our tag (RFC 3261 8.2.6.2). Re-formatting it with angle brackets
         * would double-bracket a To that is already "<sip:...>". */
        char to[IMS_SIP_ADDR_MAX + IMS_SIP_TAG_MAX];
        if (b->to && b->to[0]) {
            char tagv[IMS_SIP_TAG_MAX];
            if (ims_sip_addr_tag(b->to, tagv, sizeof tagv)) {
                /* Retransmission or re-answer: keep the tagged To verbatim. */
                if (strlen(b->to) >= sizeof to) return 0;
                snprintf(to, sizeof to, "%s", b->to);
            } else {
                /* Echo the complete address, including any quoted display
                 * name. Wrapping it again creates an invalid nested address. */
                if (strchr(b->to, '<')) {
                    int k = b->to_tag ? snprintf(to, sizeof to, "%s;tag=%s", b->to, b->to_tag)
                                      : snprintf(to, sizeof to, "%s", b->to);
                    if (k < 0 || (size_t)k >= sizeof to) return 0;
                } else if (!ims_sip_addr_format(to, sizeof to, b->to, b->to_tag)) return 0;
            }
        } else {
            const char *turi = b->impu;
            if (!turi || !ims_sip_addr_format(to, sizeof to, turi, b->to_tag)) return 0;
        }
        if (!vadd_line(&r, "To", to)) return 0;
    }
    if (!vadd_line(&r, "Call-ID", b->call_id)) return 0;
    if (!addf(&r, "CSeq: %u %s\r\n", b->cseq, b->cseq_method)) return 0;
    if (b->record_route && b->record_route[0] &&
        !vadd_line(&r, "Record-Route", b->record_route)) return 0;
    if (b->contact && b->local_ip) {
        if (v6)
            { if (!addf(&r, "Contact: <sip:%s@[%s]:%u;transport=udp>\r\n", b->contact, b->local_ip, (unsigned)adv)) return 0; }
        else
            { if (!addf(&r, "Contact: <sip:%s@%s:%u;transport=udp>\r\n", b->contact, b->local_ip, (unsigned)adv)) return 0; }
    }
    if (b->require && !vadd_line(&r, "Require", b->require)) return 0;
    if (b->supported_100rel && !vadd_line(&r, "Supported", "100rel")) return 0;
    if (b->rseq && !vadd_line(&r, "RSeq", b->rseq)) return 0;
    if (b->session_expires && !vadd_line(&r, "Session-Expires", b->session_expires)) return 0;
    if (b->extra && !add(&r, b->extra)) return 0;
    if (b->body && b->body_len) {
        if (!vadd_line(&r, "Content-Type", b->content_type ? b->content_type : "application/sdp")) return 0;
        if (!addf(&r, "Content-Length: %u\r\n\r\n", (unsigned)b->body_len)) return 0;
        if (!addn(&r, (const char *)b->body, b->body_len)) return 0;
    } else {
        if (!add(&r, "Content-Length: 0\r\n\r\n")) return 0;
    }
    return r.len;
}
