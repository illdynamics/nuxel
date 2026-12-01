/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef NUXEL_IMS_SECURITY_H
#define NUXEL_IMS_SECURITY_H
#include <stdbool.h>
#include <stdint.h>
#include <stddef.h>
struct ims_security_offer {
    uint32_t spi_c,spi_s;
    uint16_t port_c,port_s;
    bool sha1,aes;
};
/* Parse ONE ipsec-3gpp mechanism (TS 33.203 7.1 / RFC 3329). prot (esp) and
 * mod (trans) are OPTIONAL and default; alg/ealg/SPIs/ports are mandatory.
 * Unknown extensions are ignored; unknown algorithms, duplicate known
 * parameters and out-of-range SPIs/ports fail closed. */
bool ims_security_parse(const char *value,struct ims_security_offer *out);
/* Serialize the UE's supported ipsec-3gpp Security-Client alternative list
 * (SHA-1/AES-CBC, SHA-1/null, MD5/AES-CBC, MD5/null) with the UE's SPIs/ports.
 * Returns the length written, 0 on overflow. */
size_t ims_security_build_client(char *out,size_t cap,
                                 uint32_t sc,uint32_t ss,uint16_t pc,uint16_t ps);
struct ims_security {
    struct ims_security_offer local,remote;
    int family;
    /* Network-granted registration lifetime (seconds) the SAs are sized for;
     * 0 = not yet known (caller must set before install). */
    uint32_t reg_lifetime_s;
    /* Requested XFRM lifetime actually programmed (seconds), 0 = unset. */
    uint32_t sa_lifetime_s;
    uint8_t local_ip[16],remote_ip[16];
    /* UE SSAS local UDP ports (the ports our SIP sockets actually own). The
     * XFRM selectors use THESE for our endpoint; remote.port_c/port_s are the
     * P-CSCF ASS ports. 0 = fall back to local.port_c/port_s. */
    uint16_t ssas_port_c,ssas_port_s;
    uint32_t reqid;
    unsigned states,policies;
    bool active;
};
/* Select the first P-CSCF ipsec-3gpp mechanism matching a UE-supported
 * profile, retaining each peer's independent SPIs/ports. No keys involved. */
bool ims_security_negotiate(struct ims_security *s,const char *client,const char *server);
/* Session CK/IK only, never the private USIM key. Netlink keys never enter
 * argv, logs or files. Installation rolls back a partially installed set.
 * When s->reg_lifetime_s is set the SAs expire just AFTER the registration
 * they protect (lifetime = 2 x reg lifetime, RFC 3261 default 2 x 3600); an
 * unset lifetime falls back to 7200s. */
void ims_security_set_reg_lifetime(struct ims_security *s, uint32_t seconds);
bool ims_security_install(struct ims_security *s,const uint8_t ck[16],const uint8_t ik[16]);
void ims_security_clear(struct ims_security *s);
/* Last XFRM netlink errno from the most recent install/clear operation
 * (thread-unsafe, diagnostic only). 0 = no error recorded. */
int ims_security_last_errno(void);
/* Pure selector view (no netlink): flow 0/1 inbound, 2/3 outbound. Lets the
 * RFC 3329 / TS 33.203 endpoint model be unit-tested directly. */
bool ims_security_selector(const struct ims_security *s,unsigned i,
                           uint16_t *sport,uint16_t *dport,uint32_t *spi,bool *in);
#endif
