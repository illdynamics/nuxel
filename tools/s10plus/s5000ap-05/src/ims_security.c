/* SPDX-License-Identifier: GPL-2.0-only */
#include "ims_security.h"
#include <string.h>
#include <stdlib.h>
#include <errno.h>
#include <limits.h>
#include <stdio.h>
static bool number(const char *s,uint32_t *n)
{
    if (!*s) return false;
    uint64_t v=0;
    for (;*s;s++) { if (*s<'0'||*s>'9') return false;v=v*10+(*s-'0');if(v>UINT32_MAX)return false; }
    *n=(uint32_t)v;return true;
}
/* Parse the FIRST ipsec-3gpp mechanism of a (possibly comma-separated)
 * Security-Client/Security-Server value (TS 33.203 7.1 / RFC 3329 2.3).
 * Parameters may appear in any order; unknown parameters are ignored (RFC
 * 3329 extension rule) but a repeated known parameter, an unknown mandatory
 * mechanism name or an out-of-range port FAILS CLOSED. q= is accepted and
 * ignored (it is only valid on Security-Server); prot/mod default per RFC. */
bool ims_security_parse(const char *value, struct ims_security_offer *out)
{
    if (!value || !out || strlen(value)>=512) return false;
    /* A comma-separated Security-Server list is N offers, not one: parse only
     * the FIRST mechanism here (callers select the matching one). */
    char buf[512];strcpy(buf,value);
    { char *c = strchr(buf, ','); if (c) *c = 0; }
    char *save=NULL,*t=strtok_r(buf,";",&save);
    if (!t || strcmp(t,"ipsec-3gpp")) return false;
    struct ims_security_offer r={0};unsigned seen=0;
    while ((t=strtok_r(NULL,";",&save))) {
        while (*t==' ' || *t=='\t') t++;
        char *end=t+strlen(t);while(end>t && (end[-1]==' ' || end[-1]=='\t'))*--end=0;
        if (!*t) continue;
        char *eq=strchr(t,'=');if(!eq)return false;*eq++=0;
        /* Trim key and value whitespace. */
        char *k=t; while(*k==' '||*k=='\t')k++;
        char *ke=k+strlen(k); while(ke>k&&(ke[-1]==' '||ke[-1]=='\t'))*--ke=0;
        char *v=eq; while(*v==' '||*v=='\t')v++;
        char *ve=v+strlen(v); while(ve>v&&(ve[-1]==' '||ve[-1]=='\t'))*--ve=0;
        unsigned bit=0;uint32_t n;
        if(!strcmp(k,"alg")) {bit=1;r.sha1=!strcmp(v,"hmac-sha-1-96");if(!r.sha1 && strcmp(v,"hmac-md5-96"))return false;}
        else if(!strcmp(k,"ealg")) {bit=2;r.aes=!strcmp(v,"aes-cbc");if(!r.aes && strcmp(v,"null"))return false;}
        else if(!strcmp(k,"prot")) {bit=4;if(strcmp(v,"esp"))return false;}
        else if(!strcmp(k,"mod")) {bit=8;if(strcmp(v,"trans"))return false;}
        /* RFC 4303 3.1: an SPI is a 32-bit value. The 0..255 "reserved"
         * range constrains a LOCAL allocator's choice, NOT what a peer may
         * advertise: a real P-CSCF legitimately offers values such as
         * 61153025 (well above 2^25) and 6000. Do not reject by range here. */
        else if(!strcmp(k,"spi-c")) {bit=16;if(!number(v,&n))return false;r.spi_c=n;}
        else if(!strcmp(k,"spi-s")) {bit=32;if(!number(v,&n))return false;r.spi_s=n;}
        else if(!strcmp(k,"port-c")) {bit=64;if(!number(v,&n)||!n||n>65535)return false;r.port_c=(uint16_t)n;}
        else if(!strcmp(k,"port-s")) {bit=128;if(!number(v,&n)||!n||n>65535)return false;r.port_s=(uint16_t)n;}
        else if(!strcmp(k,"q")) continue;       /* informational only */
        else continue;                          /* RFC 3329: ignore unknown ext */
        if (seen&bit) return false;             /* duplicate known parameter */
        seen|=bit;
    }
    /* RFC 3329 2.3: prot defaults to "esp" and mod to "trans"; the live
     * KPN P-CSCF omits BOTH ("alg=...; ealg=...; spi-c=..."), so requiring
     * them verbatim would discard every real Security-Server. SPIs/ports are
     * still mandatory and distinct. */
    if ((seen&(1u|2u|16u|32u|64u|128u))!=(1u|2u|16u|32u|64u|128u) ||
        r.spi_c==r.spi_s || r.port_c==r.port_s) return false;
    *out=r;return true;
}

/* The UE's supported ipsec-3gpp algorithm profiles (TS 33.203 7.1 / GSMA
 * IR.33). Security-Client MAY carry several comma-separated alternatives
 * that share the UE's own SPIs and ports. Order = preference. */
static bool profile_at(unsigned i,struct ims_security_offer *o)
{
    static const struct { bool sha1, aes; } prof[] = {
        { true,  true  },   /* hmac-sha-1-96 + aes-cbc : strongest, preferred */
        { true,  false },   /* hmac-sha-1-96 + null    : integrity only      */
        { false, true  },   /* hmac-md5-96   + aes-cbc : legacy fallback     */
        { false, false },   /* hmac-md5-96   + null    : legacy fallback     */
    };
    if (i >= sizeof prof/sizeof prof[0]) return false;
    o->sha1=prof[i].sha1;o->aes=prof[i].aes;return true;
}

/* Serialize the UE offer list ("ipsec-3gpp;alg=..., ealg=..." comma list) with
 * the UE's fixed SPIs/ports. Used by the security-first REGISTER builder and
 * the tests; keeps the wire offer and the negotiation preferences identical. */
size_t ims_security_build_client(char *out,size_t cap,
                                 uint32_t sc,uint32_t ss,uint16_t pc,uint16_t ps)
{
    if (!out || !cap) return 0;
    size_t off=0; bool first=true;
    for (unsigned i=0;i<4;i++) {
        struct ims_security_offer o; profile_at(i,&o);
        int w=snprintf(out+off,cap-off,
            "%sipsec-3gpp;alg=%s;ealg=%s;prot=esp;mod=trans;spi-c=%u;spi-s=%u;port-c=%u;port-s=%u",
            first?"":", ",o.sha1?"hmac-sha-1-96":"hmac-md5-96",
            o.aes?"aes-cbc":"null",(unsigned)sc,(unsigned)ss,
            (unsigned)pc,(unsigned)ps);
        if (w<0 || (size_t)w>=cap-off) { if (off<cap) out[off]=0; return 0; }
        off+=(size_t)w; first=false;
    }
    out[off]=0;
    return off;
}

/* Pick the FIRST server ipsec-3gpp mechanism that matches ANY UE profile;
 * retain the peer's independent SPIs/ports and the exact alg/ealg chosen. */
bool ims_security_negotiate(struct ims_security *s,const char *client,const char *server)
{
    struct ims_security_offer key;
    if (!s || !server) return false;
    /* `client` fixes the UE SPIs/ports; algorithms come from the profiles. */
    if (!client || !ims_security_parse(client,&key)) return false;
    const char *p=server; size_t n=strlen(server);
    while (p && *p) {
        while (*p==' '||*p=='\t'||*p==',') p++;
        if (!*p) break;
        const char *c=memchr(p,',',(size_t)(server+n-p));
        size_t len=c?(size_t)(c-p):strlen(p);
        if (len>=10 && !strncmp(p,"ipsec-3gpp",10) && len<512) {
            char one[512]; memcpy(one,p,len); one[len]=0;
            /* "ipsec-3gppX" is NOT the ipsec-3gpp mechanism: the name must be
             * terminated by ';', whitespace or end-of-token. */
            if (one[10] && one[10]!=';' && one[10]!=' ' && one[10]!='\t') {
                if (!c) break;
                p=c+1;
                continue;
            }
            struct ims_security_offer r;
            if (ims_security_parse(one,&r)) {
                for (unsigned i=0;i<4;i++) {
                    struct ims_security_offer cand; profile_at(i,&cand);
                    if (r.sha1==cand.sha1 && r.aes==cand.aes) {
                        struct ims_security_offer local;
                        local.sha1=r.sha1;local.aes=r.aes;
                        local.spi_c=key.spi_c;local.spi_s=key.spi_s;
                        local.port_c=key.port_c;local.port_s=key.port_s;
                        s->local=local;s->remote=r;return true;
                    }
                }
            }
        }
        if (!c) break;
        p=c+1;
    }
    return false;
}

void ims_security_set_reg_lifetime(struct ims_security *s,uint32_t seconds)
{
    if(!s)return;
    if(seconds<60)seconds=3600;          /* never below the RFC 3261 default */
    if(seconds>86400)seconds=86400;      /* registrar cap seen in practice   */
    s->reg_lifetime_s=seconds;
    uint64_t life=(uint64_t)seconds*2u; /* outlive the registration itself   */
    if(life>UINT32_MAX)life=UINT32_MAX;
    s->sa_lifetime_s=(uint32_t)life;
}

struct flow { const uint8_t *src,*dst;uint16_t sport,dport;uint32_t spi;bool in; };
static struct flow flow(const struct ims_security *s,unsigned i)
{
    /* Grounded selector model for a UE-side ipsec-3gpp SSAS.
     *
     * The UE owns ONE local endpoint pair: lc = ssas_port_c (the SIP socket
     * that sends/receives the protected transaction) and ls = ssas_port_s
     * (the optional response socket). The peer (P-CSCF) advertises its own
     * endpoint pair rc/rp. Per RFC 3329 2.3 each direction of each of the two
     * ports is one SA, so there are four UDP flows. The two that matter for a
     * UE-originated REGISTER are:
     *   out query : lc -> rp   (what sendto() actually emits)
     *   in  reply : rp -> lc   (the response we wait for)
     * The other two (ls <-> rc) cover the server/answer port pair so a P-CSCF
     * that answers on its port-c is also decapsulated.
     *
     * This makes the outbound selector dport EXACTLY the port sip_tr_send_cb
     * targets, which is the property that was missing (protected datagrams
     * went to :5062/:5060 and matched no SA -> 0 bytes encrypted). */
    struct flow f={0};
    f.in=i<2;
    f.src=f.in?s->remote_ip:s->local_ip;
    f.dst=f.in?s->local_ip:s->remote_ip;
    uint16_t lc=s->ssas_port_c?s->ssas_port_c:s->local.port_c;
    uint16_t ls=s->ssas_port_s?s->ssas_port_s:s->local.port_s;
    uint16_t rp=s->remote.port_s?s->remote.port_s:lc;   /* peer answers/listens on port-s */
    uint16_t rc=s->remote.port_c?s->remote.port_c:rp;  /* peer port-c (answer path) */
    switch(i) {
    /* Flow set per TS 24.229 5.1.1.2.2 NOTE 2: flow 2 = (UE port_uc)<->(peer
     * port_ps); flow 4 = (UE port_us)<->(peer port_pc). Each side's SPI names
     * ITS OWN INBOUND SA (TS 33.203 7.1 / Annex H): so the ESP the UE sends
     * toward peer port_ps carries the peer inbound-at-port_ps SPI (spi-s),
     * and the reply arriving on UE port_us is decoded with the UE inbound-at-
     * port_us SPI (local.spi_s). The pre-Round-32 model swapped the SPIs and
     * mis-paired the inbound port, so a genuine peer reply was undecodable. */
    case 0: f.sport=rp; f.dport=lc; f.spi=s->local.spi_c; break;   /* in : peer port_ps -> UE port_uc, UE spi_c */
    case 1: f.sport=rc; f.dport=ls; f.spi=s->local.spi_s; break;   /* in : peer port_pc -> UE port_us, UE spi_s */
    case 2: f.sport=ls; f.dport=rc; f.spi=s->remote.spi_c; break;  /* out: UE port_us -> peer port_pc, peer spi_c */
    default:f.sport=lc; f.dport=rp; f.spi=s->remote.spi_s; break;  /* out: UE port_uc -> peer port_ps, peer spi_s */
    }return f;
}
/* Public, pure view of one of the four SA/policy flows (0,1 inbound; 2,3
 * outbound). Used by tests to pin the RFC 3329 / TS 33.203 selector model
 * without opening netlink. Returns false for i>3. */
bool ims_security_selector(const struct ims_security *s,unsigned i,
                           uint16_t *sport,uint16_t *dport,uint32_t *spi,bool *in)
{
    if(!s || i>3) return false;
    struct flow f=flow(s,i);
    if(sport) *sport=f.sport;
    if(dport) *dport=f.dport;
    if(spi)   *spi=f.spi;
    if(in)    *in=f.in;
    return true;
}

#ifdef __linux__
#include <sys/socket.h>
#include <unistd.h>
#include <arpa/inet.h>
#include <linux/netlink.h>
#include <linux/rtnetlink.h>
#include <linux/xfrm.h>
struct request { struct nlmsghdr h; uint8_t data[2048]; };
static bool attr(struct request *r,unsigned type,const void *v,size_t n)
{
    size_t off=NLMSG_ALIGN(r->h.nlmsg_len),len=RTA_LENGTH(n);
    if(off+RTA_ALIGN(len)>sizeof *r)return false;
    struct rtattr *a=(void *)((uint8_t *)r+off);a->rta_type=type;a->rta_len=len;
    memcpy(RTA_DATA(a),v,n);r->h.nlmsg_len=off+RTA_ALIGN(len);return true;
}
static bool exchange(struct request *r)
{
    int fd=socket(AF_NETLINK,SOCK_RAW|SOCK_CLOEXEC,NETLINK_XFRM);if(fd<0)return false;
    struct timeval timeout={.tv_sec=2};setsockopt(fd,SOL_SOCKET,SO_RCVTIMEO,&timeout,sizeof timeout);
    struct sockaddr_nl peer={.nl_family=AF_NETLINK};
    r->h.nlmsg_seq=1;r->h.nlmsg_flags|=NLM_F_REQUEST|NLM_F_ACK;
    bool ok=false;
    if(sendto(fd,r,r->h.nlmsg_len,0,(void *)&peer,sizeof peer)==(ssize_t)r->h.nlmsg_len) {
        uint8_t buf[4096];ssize_t n=recv(fd,buf,sizeof buf,0);
        for(struct nlmsghdr *h=(void *)buf;n>0 && NLMSG_OK(h,n);h=NLMSG_NEXT(h,n))
            if(h->nlmsg_type==NLMSG_ERROR && h->nlmsg_seq==1 && h->nlmsg_len>=NLMSG_LENGTH(sizeof(struct nlmsgerr))) {
                int err=((struct nlmsgerr *)NLMSG_DATA(h))->error;ok=err==0;errno=-err;break;
            }
    }
    close(fd);return ok;
}
static void selector(struct xfrm_selector *sel,const struct ims_security *s,struct flow f)
{
    size_t n=s->family==AF_INET6?16:4;memset(sel,0,sizeof *sel);
    memcpy(&sel->saddr,f.src,n);memcpy(&sel->daddr,f.dst,n);sel->family=s->family;
    sel->prefixlen_s=sel->prefixlen_d=n*8;sel->proto=IPPROTO_UDP;
    sel->sport=htons(f.sport);sel->dport=htons(f.dport);sel->sport_mask=sel->dport_mask=0xffff;
}
static bool sa(struct ims_security *s,unsigned i,const uint8_t *ck,const uint8_t *ik,bool add)
{
    struct request r={0};struct flow f=flow(s,i);size_t n=s->family==AF_INET6?16:4;
    if(!add) {
        struct xfrm_usersa_id *v=(void *)r.data;r.h.nlmsg_type=XFRM_MSG_DELSA;r.h.nlmsg_len=NLMSG_LENGTH(sizeof *v);
        memcpy(&v->daddr,f.dst,n);v->spi=htonl(f.spi);v->family=s->family;v->proto=IPPROTO_ESP;
        return exchange(&r);
    }
    struct xfrm_usersa_info *v=(void *)r.data;r.h.nlmsg_type=XFRM_MSG_NEWSA;r.h.nlmsg_flags=NLM_F_CREATE|NLM_F_EXCL;r.h.nlmsg_len=NLMSG_LENGTH(sizeof *v);
    memcpy(&v->id.daddr,f.dst,n);memcpy(&v->saddr,f.src,n);v->id.spi=htonl(f.spi);v->id.proto=IPPROTO_ESP;
    v->family=s->family;v->mode=XFRM_MODE_TRANSPORT;v->reqid=s->reqid+i;v->replay_window=32;
    selector(&v->sel,s,f);v->lft.soft_byte_limit=v->lft.hard_byte_limit=XFRM_INF;
    v->lft.soft_packet_limit=v->lft.hard_packet_limit=XFRM_INF;
    v->lft.hard_add_expires_seconds=v->lft.soft_add_expires_seconds=s->sa_lifetime_s;
    /* Use the SA hard expiry as a last-resort cleanup trigger; the caller
     * normally removes/replaces the set on registration refresh. */
    v->lft.hard_use_expires_seconds=0;
    struct { struct xfrm_algo_auth a;uint8_t key[20]; } auth={0};
    strcpy(auth.a.alg_name,s->remote.sha1?"hmac(sha1)":"hmac(md5)");
    auth.a.alg_key_len=s->remote.sha1?160:128;auth.a.alg_trunc_len=96;memcpy(auth.key,ik,16);
    struct { struct xfrm_algo a;uint8_t key[16]; } enc={0};
    strcpy(enc.a.alg_name,s->remote.aes?"cbc(aes)":"ecb(cipher_null)");enc.a.alg_key_len=s->remote.aes?128:0;
    if(s->remote.aes)memcpy(enc.key,ck,16);
    bool ok=attr(&r,XFRMA_ALG_AUTH_TRUNC,&auth,sizeof auth.a+auth.a.alg_key_len/8) &&
        attr(&r,XFRMA_ALG_CRYPT,&enc,sizeof enc.a+enc.a.alg_key_len/8) && exchange(&r);
    explicit_bzero(&auth,sizeof auth);explicit_bzero(&enc,sizeof enc);explicit_bzero(&r,sizeof r);return ok;
}
static bool policy(struct ims_security *s,unsigned i,bool add)
{
    struct request r={0};struct flow f=flow(s,i);
    if(!add) {
        struct xfrm_userpolicy_id *v=(void *)r.data;r.h.nlmsg_type=XFRM_MSG_DELPOLICY;r.h.nlmsg_len=NLMSG_LENGTH(sizeof *v);
        selector(&v->sel,s,f);v->dir=f.in?XFRM_POLICY_IN:XFRM_POLICY_OUT;return exchange(&r);
    }
    struct xfrm_userpolicy_info *v=(void *)r.data;r.h.nlmsg_type=XFRM_MSG_NEWPOLICY;r.h.nlmsg_flags=NLM_F_CREATE|NLM_F_EXCL;r.h.nlmsg_len=NLMSG_LENGTH(sizeof *v);
    selector(&v->sel,s,f);v->dir=f.in?XFRM_POLICY_IN:XFRM_POLICY_OUT;v->action=XFRM_POLICY_ALLOW;v->priority=100;
    v->lft.soft_byte_limit=v->lft.hard_byte_limit=XFRM_INF;v->lft.soft_packet_limit=v->lft.hard_packet_limit=XFRM_INF;
    v->lft.hard_add_expires_seconds=s->sa_lifetime_s;
    struct xfrm_user_tmpl t={0};t.id.proto=IPPROTO_ESP;t.id.spi=htonl(f.spi);t.family=s->family;
    t.reqid=s->reqid+i;t.mode=XFRM_MODE_TRANSPORT;t.aalgos=t.ealgos=t.calgos=~0u;
    memcpy(&t.id.daddr,f.dst,s->family==AF_INET6?16:4);memcpy(&t.saddr,f.src,s->family==AF_INET6?16:4);
    return attr(&r,XFRMA_TMPL,&t,sizeof t) && exchange(&r);
}
/* Drop SIP (ESP dport 6000/5060) SAs left by a previous radiod instance,
 * leaving the P-CSCF registration SA (dport 33029) untouched.  A service
 * restart does not tear these down, so the next install's NLM_F_EXCL add
 * collides (EEXIST/EESIST) and registration wedges in "failed".  Uses the
 * read-only dump from `ip -o xfrm state` (dst/spi per line). */
int ims_security_flush_stale_sip(void);
int ims_security_flush_stale_sip(void)
{
    FILE *fp = popen("ip -6 -o xfrm state 2>/dev/null", "r");
    if (!fp) return 0;
    char line[512];
    int removed = 0;
    while (fgets(line, sizeof line, fp)) {
        if (!strstr(line, "proto esp")) continue;
        /* Only the media/SIP-port SAs; never the registration SA (33029). */
        char *dport = strstr(line, "dport 6000");
        if (!dport) dport = strstr(line, "dport 5060");
        char *sport = strstr(line, "sport 6000");
        if (!sport) sport = strstr(line, "sport 5060");
        if (!dport && !sport) continue;
        if (strstr(line, "33029")) continue;
        char *dst = strstr(line, "dst ");
        char *spi = strstr(line, "spi ");
        if (!dst || !spi) continue;
        char daddr[64] = "", spi_v[32] = "";
        sscanf(dst + 4, "%63s", daddr);
        sscanf(spi + 4, "%31s", spi_v);
        if (!daddr[0] || !spi_v[0]) continue;
        char cmd[256];
        snprintf(cmd, sizeof cmd,
                 "ip -6 xfrm state delete dst %s proto esp spi %s >/dev/null 2>&1",
                 daddr, spi_v);
        if (system(cmd) == 0) removed++;
    }
    pclose(fp);
    return removed;
}

void ims_security_clear(struct ims_security *s)
{
    if(!s)return;
    while(s->policies)policy(s,--s->policies,false);
    while(s->states)sa(s,--s->states,NULL,NULL,false);
    s->active=false;
}
/* Remove any user-space leftover with these identities.  A daemon restart does
 * not tear down the SAs the previous instance installed, so the new instance's
 * NLM_F_EXCL add hits EEXIST/EESIST and registration wedges in "failed" until
 * someone flushes by hand.  Deleting first (ignoring "not found") makes the
 * install idempotent across restarts. */
static void sa_del_quiet(struct ims_security *s, unsigned i)
{
    struct request r={0};struct flow f=flow(s,i);size_t n=s->family==AF_INET6?16:4;
    struct xfrm_usersa_id *v=(void *)r.data;
    r.h.nlmsg_type=XFRM_MSG_DELSA;r.h.nlmsg_len=NLMSG_LENGTH(sizeof *v);
    memcpy(&v->daddr,f.dst,n);v->spi=htonl(f.spi);v->family=s->family;v->proto=IPPROTO_ESP;
    (void)exchange(&r);
}
static void policy_del_quiet(struct ims_security *s, unsigned i)
{
    struct request r={0};struct flow f=flow(s,i);
    struct xfrm_userpolicy_id *v=(void *)r.data;
    r.h.nlmsg_type=XFRM_MSG_DELPOLICY;r.h.nlmsg_len=NLMSG_LENGTH(sizeof *v);
    selector(&v->sel,s,f);v->dir=f.in?XFRM_POLICY_IN:XFRM_POLICY_OUT;
    (void)exchange(&r);
}
bool ims_security_install(struct ims_security *s,const uint8_t ck[16],const uint8_t ik[16])
{
    if(!s || !ck || !ik || s->active || (s->family!=AF_INET && s->family!=AF_INET6))return false;
    if(!s->sa_lifetime_s){ ims_security_set_reg_lifetime(s,3600); }
    /* Idempotent install: clear same-identity leftovers first (policies before
     * states, the reverse of add), so NLM_F_EXCL never collides with a prior
     * instance's SAs. */
    for(unsigned i=0;i<4;i++) policy_del_quiet(s,i);
    for(unsigned i=0;i<4;i++) sa_del_quiet(s,i);
    for(unsigned i=0;i<4;i++) { if(!sa(s,i,ck,ik,true))goto fail;s->states++; }
    for(unsigned i=0;i<4;i++) { if(!policy(s,i,true))goto fail;s->policies++; }
    s->active=true;
    return true;
fail:ims_security_clear(s);return false;
}
#else
bool ims_security_install(struct ims_security *s,const uint8_t ck[16],const uint8_t ik[16])
{(void)s;(void)ck;(void)ik;return false;}
void ims_security_clear(struct ims_security *s) {if(s)s->active=false;}
#endif
