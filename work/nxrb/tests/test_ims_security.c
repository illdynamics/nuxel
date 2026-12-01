/* SPDX-License-Identifier: GPL-2.0-only */
#include "ims_security.h"
#include "ims_sip_tr.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
int main(void)
{
    struct ims_security_offer s;
    assert(ims_security_parse("ipsec-3gpp;alg=hmac-sha-1-96;ealg=aes-cbc;prot=esp;mod=trans;spi-c=4096;spi-s=4097;port-c=5062;port-s=5064",&s));
    assert(s.aes && s.sha1 && s.spi_s==4097);
    /* Parameters in ANY order are valid (RFC 3329 / TS 33.203 7.1 grammar). */
    assert(ims_security_parse("ipsec-3gpp; port-s=6064 ;spi-s=8193;mod=trans;port-c=6062;prot=esp;ealg=null;alg=hmac-md5-96;spi-c=8192",&s));
    assert(!s.aes && !s.sha1 && s.port_s==6064);
    /* RFC 3329: q= is legal on Security-Server and MUST be tolerated. */
    assert(ims_security_parse("ipsec-3gpp;q=0.5;alg=hmac-sha-1-96;ealg=aes-cbc;prot=esp;mod=trans;spi-c=4096;spi-s=4097;port-c=5062;port-s=5064",&s));
    /* Unknown extension parameters are ignored, not fatal. */
    assert(ims_security_parse("ipsec-3gpp;alg=hmac-sha-1-96;ealg=aes-cbc;prot=esp;mod=trans;spi-c=4096;spi-s=4097;port-c=5062;port-s=5064;x-ext=1",&s));
    /* Failing closed: unknown mechanism/algorithm, duplicate parameters,
     * invalid SPI/port ranges, proto/mode that are not ESP/transport. */
    assert(!ims_security_parse("ipsec-3gpp;alg=none",&s));
    assert(!ims_security_parse("ipsec-3gpp;alg=hmac-md5-96;ealg=null;prot=esp;mod=trans;spi-c=4294967296;spi-s=4097;port-c=5062;port-s=5064",&s));
    assert(!ims_security_parse("ipsec-3gpp;alg=hmac-md5-96;ealg=null;prot=esp;mod=trans;spi-c=4096;spi-s=4096;port-c=5062;port-s=5064",&s));
    assert(!ims_security_parse("ipsec-3gpp;alg=hmac-sha-1-96;alg=hmac-md5-96;ealg=null;prot=esp;mod=trans;spi-c=4096;spi-s=4097;port-c=5062;port-s=5064",&s));
    assert(!ims_security_parse("tls;alg=hmac-sha-1-96",&s));
    assert(!ims_security_parse("ipsec-3gpp;alg=hmac-sha-1-96;ealg=aes-cbc;prot=ah;mod=trans;spi-c=4096;spi-s=4097;port-c=5062;port-s=5064",&s));

    struct ims_security ctx={0};
    const char *client="ipsec-3gpp;alg=hmac-sha-1-96;ealg=aes-cbc;prot=esp;mod=trans;spi-c=4096;spi-s=4097;port-c=5062;port-s=5064";
    const char *server="ipsec-3gpp;alg=hmac-sha-1-96;ealg=aes-cbc;prot=esp;mod=trans;spi-c=8192;spi-s=8193;port-c=6062;port-s=6064";
    assert(ims_security_negotiate(&ctx,client,server));
    assert(ctx.local.spi_c==4096 && ctx.remote.spi_c==8192 && ctx.remote.port_s==6064);
    assert(ctx.local.aes && ctx.local.sha1);

    /* P-CSCF offers ONLY integrity (ealg=null): the UE supports it, so it must
     * be selected instead of failing ("no acceptable security"). */
    assert(ims_security_negotiate(&ctx,client,
        "ipsec-3gpp;alg=hmac-sha-1-96;ealg=null;prot=esp;mod=trans;spi-c=9000;spi-s=9001;port-c=7000;port-s=7001"));
    assert(!ctx.remote.aes && ctx.remote.sha1 && ctx.remote.spi_s==9001);

    /* Non-ipsec-3gpp mechanisms before a usable ipsec-3gpp one are skipped. */
    assert(ims_security_negotiate(&ctx,client,
        "tls, ipsec-3gpp;alg=hmac-sha-1-96;ealg=aes-cbc;prot=esp;mod=trans;spi-c=500;spi-s=502;port-c=5003;port-s=5004"));
    assert(ctx.remote.spi_c==500);

    /* Unsupported server algorithm (no profile match) must fail: never install
     * SAs the network did not agree to. */
    assert(!ims_security_negotiate(&ctx,client,
        "ipsec-3gpp;alg=hmac-sha-1-96;ealg=des-ede3-cbc;prot=esp;mod=trans;spi-c=8192;spi-s=8193;port-c=6062;port-s=6064"));

    /* The serialized client list and the negotiation engine agree: every
     * alternative emitted by ims_security_build_client must be selectable. */
    /* A realistic 320-byte production buffer MUST fit all four alternatives
     * (the former 384-byte caller buffer silently produced no offer at all). */
    {
        char small[IMS_SIP_TR_SEC_OFFER_MAX];
        size_t sn=ims_security_build_client(small,sizeof small,4096,4097,5062,5064);
        assert(sn>0 && sn==strlen(small));
        assert(strstr(small,"alg=hmac-md5-96;ealg=null"));
    }
    /* Too-small buffers fail explicitly (0) and leave a terminated string. */
    {
        char tiny[40]; memset(tiny,0x7f,sizeof tiny);
        assert(ims_security_build_client(tiny,sizeof tiny,4096,4097,5062,5064)==0);
    }
    char offer[512];
    size_t on=ims_security_build_client(offer,sizeof offer,4096,4097,5062,5064);
    assert(on>0 && on==strlen(offer) && strstr(offer,"alg=hmac-sha-1-96;ealg=aes-cbc"));
    assert(strstr(offer,"alg=hmac-sha-1-96;ealg=null"));
    assert(strstr(offer,"alg=hmac-md5-96"));
    assert(strstr(offer,", ipsec-3gpp")!=NULL);
    {
        const char *srv[4]={
            /* server SPIs 1/2 are IANA-reserved and rejected by the SPI rules;
             * use realistic values */
            "ipsec-3gpp;alg=hmac-sha-1-96;ealg=aes-cbc;prot=esp;mod=trans;spi-c=500;spi-s=502;port-c=5003;port-s=5004",
            "ipsec-3gpp;alg=hmac-sha-1-96;ealg=null;prot=esp;mod=trans;spi-c=500;spi-s=502;port-c=5003;port-s=5004",
            "ipsec-3gpp;alg=hmac-md5-96;ealg=aes-cbc;prot=esp;mod=trans;spi-c=500;spi-s=502;port-c=5003;port-s=5004",
            "ipsec-3gpp;alg=hmac-md5-96;ealg=null;prot=esp;mod=trans;spi-c=500;spi-s=502;port-c=5003;port-s=5004",
        };
        for (unsigned i=0;i<4;i++) {
            assert(ims_security_negotiate(&ctx,client,srv[i]));
            assert(ctx.local.spi_c==4096 && ctx.local.port_s==5064);
        }
    }

    /* SA lifetime must follow the network-granted registration lifetime, not a
     * hardcoded constant: 3600s registration -> 7200s SAS; 7200 -> 14400. */
    struct ims_security life={0};
    ims_security_set_reg_lifetime(&life,3600);
    assert(life.reg_lifetime_s==3600 && life.sa_lifetime_s==7200);
    ims_security_set_reg_lifetime(&life,7200);
    assert(life.sa_lifetime_s==14400);
    ims_security_set_reg_lifetime(&life,10);      /* clamped up to 3600 */
    assert(life.reg_lifetime_s==3600);
    ims_security_set_reg_lifetime(&life,999999);  /* clamped down to 86400 */
    assert(life.reg_lifetime_s==86400 && life.sa_lifetime_s==172800);

    /* ---- TS 33.203 7.1 / RFC 3329: the UE splits the SECURITY ASSOCIATIONS
     * asymmetrically. The peer picks the SPIs IT will use toward us
     * (remote.spi_c/spi_s), and the local endpoint is the UE's OWN port pair
     * (port_c for the client->server SA, port_s for the server->client SA).
     * Regression: the incoming server->client flow must use local.port_s, and
     * the local SPI (not the remote's) must protect the inbound leg. */
    {
        struct ims_security e = {0};
        assert(ims_security_negotiate(&e,
            "ipsec-3gpp;alg=hmac-sha-1-96;ealg=aes-cbc;prot=esp;mod=trans;"
            "spi-c=4096;spi-s=4097;port-c=5062;port-s=5064",
            "ipsec-3gpp; q=0.1; alg=hmac-sha-1-96; ealg=aes-cbc; "
            "spi-c=61154521; spi-s=61154520; port-c=33229; port-s=6000"));
        assert(e.local.spi_c==4096 && e.local.spi_s==4097);
        assert(e.remote.spi_c==61154521 && e.remote.spi_s==61154520);
        /* outbound leg: UE local port_c -> peer port_s, peer-chosen SPI */
        assert(e.local.port_c==5062 && e.remote.port_s==6000);
        /* inbound leg: peer port_s -> UE local port_c, local SPI */
        assert(e.remote.port_s==6000 && e.local.port_c==5062);
        /* the symmetric peer value: local port_s / remote port_c */
        assert(e.local.port_s==5064 && e.remote.port_c==33229);
    }

    /* ---- RFC 3329 ipsec-3gpp SSAS endpoint model (Round 30 regression).
     * UE owns lc/ls (ssas_port_c/ssas_port_s, else local.port_c/port_s); the
     * P-CSCF advertises rp=remote.port_s, rc=remote.port_c. With our SSAS
     * 5070/5071 and KPN's port-c=33230 port-s=6000:
     *   out query (3): 5070 -> 6000, remote.spi_s   <-- the REGISTER we send
     *   in  reply (1): 33230 -> 5071, local.spi_s    <-- its response
     *   out resp  (2): 5071 -> 33230, remote.spi_c
     *   in  answer(0): 6000 -> 5070, local.spi_c
     * The old model sent the protected REGISTER from 5064 to 5060/33230,
     * matching no SA (0 encrypted bytes). */
    {
        struct ims_security q = {0};
        assert(ims_security_negotiate(&q,
            "ipsec-3gpp;alg=hmac-sha-1-96;ealg=aes-cbc;prot=esp;mod=trans;"
            "spi-c=10752;spi-s=10753;port-c=5070;port-s=5071",
            "ipsec-3gpp; q=0.1; alg=hmac-sha-1-96; ealg=aes-cbc; "
            "spi-c=61157979; spi-s=61157978; port-c=33230; port-s=6000"));
        assert(q.local.spi_c==10752 && q.local.spi_s==10753);
        assert(q.remote.spi_c==61157979 && q.remote.spi_s==61157978);
        uint16_t sp,dp;uint32_t spi;bool in;
        /* TS 33.203 7.1/Annex H (fixed in Round 32): the ESP toward peer
         * port_s uses the peer's inbound-at-port_s SPI (spi_s); the reply on
         * UE port_s is decoded with the UE's inbound-at-port_s SPI. */
        assert(ims_security_selector(&q,3,&sp,&dp,&spi,&in));
        assert(!in && sp==5070 && dp==6000 && spi==61157978);
        assert(ims_security_selector(&q,0,&sp,&dp,&spi,&in));
        assert(in && sp==6000 && dp==5070 && spi==10752);
        assert(ims_security_selector(&q,2,&sp,&dp,&spi,&in));
        assert(!in && sp==5071 && dp==33230 && spi==61157979);
        assert(ims_security_selector(&q,1,&sp,&dp,&spi,&in));
        assert(in && sp==33230 && dp==5071 && spi==10753);
        /* SSAS override wins for OUR endpoint */
        q.ssas_port_c=5078; q.ssas_port_s=5079;
        assert(ims_security_selector(&q,3,&sp,&dp,&spi,&in));
        assert(sp==5078 && dp==6000);
        assert(ims_security_selector(&q,0,&sp,&dp,&spi,&in));
        assert(dp==5078 && sp==6000);
        assert(!ims_security_selector(&q,4,&sp,&dp,&spi,&in));
    }

    /* ---- Round 32 conformance: TS 24.229 5.1.1.2.2 NOTE 2 flow set +
     * TS 33.203 7.1/7.2 + Annex H SPI/port direction semantics.
     *
     * The four-flow IMS flow set is (TS 24.229):
     *   flow 2: (UE port_uc) <-> (P-CSCF port_ps)   -- UE-originated request leg
     *   flow 4: (UE port_us) <-> (P-CSCF port_pc)   -- P-CSCF-originated leg
     * Each Security-Server spi/port value describes the P-CSCF's OWN inbound
     * SA:
     *   spi-c = SPI of P-CSCF inbound SA at port_pc
     *   spi-s = SPI of P-CSCF inbound SA at port_ps
     * Therefore the ESP the UE sends toward P-CSCF port_ps (flow 2) MUST carry
     * the P-CSCF inbound-at-port_ps SPI = spi-s (remote.spi_s); and the ESP
     * reply arriving on UE port_us (flow 4) MUST be decoded with the UE
     * inbound-at-port_us SPI = spi-s (local.spi_s).
     *
     * (The pre-Round-32 selector model swapped these: it tagged the outbound
     * REGISTER toward port_ps with spi-c, and built the inbound SA for the
     * wrong port pair, so a genuine P-CSCF reply could never be decoded. This
     * is what produced "outbound ESP on the wire, zero inbound" on KPN.) */
    {
        struct ims_security c = {0};
        assert(ims_security_negotiate(&c,
            "ipsec-3gpp;alg=hmac-sha-1-96;ealg=aes-cbc;prot=esp;mod=trans;"
            "spi-c=10752;spi-s=10753;port-c=5070;port-s=5071",
            "ipsec-3gpp; q=0.1; alg=hmac-sha-1-96; ealg=aes-cbc; "
            "spi-c=8692931; spi-s=8692930; port-c=32829; port-s=6000"));
        uint16_t sp,dp;uint32_t spi;bool in;
        /* flow 2 (out): UE port_uc(5070) -> P-CSCF port_ps(6000), SPI=spi_s */
        assert(ims_security_selector(&c,3,&sp,&dp,&spi,&in));
        assert(!in && sp==5070 && dp==6000 && spi==8692930);
        /* flow 4 (in): P-CSCF port_pc(32829) -> UE port_us(5071), SPI=local spi_s */
        assert(ims_security_selector(&c,1,&sp,&dp,&spi,&in));
        assert(in && sp==32829 && dp==5071 && spi==10753);
        /* reverse pair: flow 4 out: UE port_us(5071)->P-CSCF port_pc(32829), spi_c */
        assert(ims_security_selector(&c,2,&sp,&dp,&spi,&in));
        assert(!in && sp==5071 && dp==32829 && spi==8692931);
        /* reverse pair: flow 2 in: P-CSCF port_ps(6000)->UE port_uc(5070), local spi_c */
        assert(ims_security_selector(&c,0,&sp,&dp,&spi,&in));
        assert(in && sp==6000 && dp==5070 && spi==10752);
    }

    puts("IMS security negotiation bounds: PASS");
    return 0;
}
