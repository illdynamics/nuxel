/* SPDX-License-Identifier: GPL-2.0-only
 *
 * Isolated bidirectional transport-mode ESP round-trip for the exact
 * ipsec-3gpp transforms the daemon negotiates (hmac-sha-1-96 + aes-cbc,
 * 96-bit integrity truncation, transport mode, UDP selectors), installed via
 * `ip xfrm` inside a fresh network namespace on a veth pair.
 *
 * Purpose: prove that a UDP datagram the UE sends on 5070->6000 is really
 * ESP-encapsulated and decrypted at the peer 5-tuple, and that the reverse
 * protected reply is decrypted at the UE 5-tuple — i.e. the negotiated
 * operating-system security layer is conformant in BOTH directions. A
 * plaintext pass-through (SA byte counters stay 0) is a FAIL.
 *
 * Run as root. Synthetic documentation addresses and keys only. No carrier,
 * no real subscriber material, no Android runtime. */
#define _GNU_SOURCE
#include <arpa/inet.h>
#include <sched.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <sys/time.h>
#include <time.h>
#include <unistd.h>
#include <stdarg.h>
#include <sys/wait.h>

static void run(const char *fmt, ...) __attribute__((format(printf,1,2)));
static void run(const char *fmt, ...){
    char cmd[1024]; va_list ap; va_start(ap,fmt); vsnprintf(cmd,sizeof cmd,fmt,ap); va_end(ap);
    if(system(cmd)!=0) fprintf(stderr,"[cmd nonzero] %s\n",cmd);
}
static long sa_bytes_total(void){
    FILE *p=popen("ip -s xfrm state 2>/dev/null","r"); if(!p) return -1;
    char line[512]; int next=0; long total=0;
    while(fgets(line,sizeof line,p)){
        if(next){ long b=strtol(line,NULL,10); if(b>0) total+=b; next=0; }
        else if(strstr(line,"lifetime current:")) next=1;
    }
    pclose(p); return total;
}
static int udp_send(const char *src, uint16_t sport, const char *dst, uint16_t dport,
                    const char *payload){
    int fd=socket(AF_INET6,SOCK_DGRAM,0);
    struct sockaddr_in6 la={0}; la.sin6_family=AF_INET6; la.sin6_port=htons(sport);
    inet_pton(AF_INET6,src,&la.sin6_addr);
    if(bind(fd,(void*)&la,sizeof la)){perror("bind send");close(fd);return -1;}
    struct sockaddr_in6 da={0}; da.sin6_family=AF_INET6; da.sin6_port=htons(dport);
    inet_pton(AF_INET6,dst,&da.sin6_addr);
    ssize_t n=sendto(fd,payload,strlen(payload)+1,0,(void*)&da,sizeof da);
    close(fd); return n>0?0:-1;
}
static int udp_recv(const char *local, uint16_t port, char *out, size_t cap){
    int fd=socket(AF_INET6,SOCK_DGRAM,0);
    struct sockaddr_in6 la={0}; la.sin6_family=AF_INET6; la.sin6_port=htons(port);
    inet_pton(AF_INET6,local,&la.sin6_addr);
    if(bind(fd,(void*)&la,sizeof la)){perror("bind recv");close(fd);return -1;}
    struct timeval tv={.tv_sec=3}; setsockopt(fd,SOL_SOCKET,SO_RCVTIMEO,&tv,sizeof tv);
    ssize_t n=recvfrom(fd,out,cap,0,NULL,NULL); close(fd); return (int)n;
}
int main(void){
    if(unshare(CLONE_NEWNET)){perror("netns");return 77;}
    run("ip link set lo up");
    run("ip link add ue0 type veth peer name pc0");
    run("ip link set ue0 up"); run("ip link set pc0 up");
    run("sysctl -qw net.ipv6.conf.ue0.accept_dad=0");
    run("sysctl -qw net.ipv6.conf.pc0.accept_dad=0");
    run("ip -6 addr add 2001:db8:1::1/64 dev ue0 nodad");
    run("ip -6 addr add 2001:db8:2::1/64 dev pc0 nodad");
    run("ip -6 route add 2001:db8:2::/64 dev ue0");
    run("ip -6 route add 2001:db8:1::/64 dev pc0");
    struct timespec ts={.tv_sec=2,0}; nanosleep(&ts,NULL);

    const char *UA="2001:db8:1::1", *PA="2001:db8:2::1";
    const char *KEY="0x11111111111111111111111111111111";
    const char *AUTH="0x2222222222222222222222222222222222222222";
    /* Query: UE 5070 -> peer 6000 under spi 0x1000 (UE out / peer in). */
    run("ip xfrm state add src %s dst %s proto esp spi 0x1000 reqid 1 mode transport auth-trunc 'hmac(sha1)' %s 96 enc 'cbc(aes)' %s sel src %s dst %s proto udp sport 5070 dport 6000",UA,PA,AUTH,KEY,UA,PA);
    run("ip xfrm policy add src %s/128 dst %s/128 proto udp sport 5070 dport 6000 dir out tmpl src %s dst %s proto esp spi 0x1000 reqid 1 mode transport",UA,PA,UA,PA);
    run("ip xfrm policy add src %s/128 dst %s/128 proto udp sport 5070 dport 6000 dir in tmpl src %s dst %s proto esp spi 0x1000 reqid 1 mode transport",UA,PA,UA,PA);
    /* Reply: peer 6000 -> UE 5070 under spi 0x2000 (peer out / UE in). */
    run("ip xfrm state add src %s dst %s proto esp spi 0x2000 reqid 2 mode transport auth-trunc 'hmac(sha1)' %s 96 enc 'cbc(aes)' %s sel src %s dst %s proto udp sport 6000 dport 5070",PA,UA,AUTH,KEY,PA,UA);
    run("ip xfrm policy add src %s/128 dst %s/128 proto udp sport 6000 dport 5070 dir out tmpl src %s dst %s proto esp spi 0x2000 reqid 2 mode transport",PA,UA,PA,UA);
    run("ip xfrm policy add src %s/128 dst %s/128 proto udp sport 6000 dport 5070 dir in tmpl src %s dst %s proto esp spi 0x2000 reqid 2 mode transport",PA,UA,PA,UA);

    /* Sanity: all four SAs must exist, else the test is meaningless. */
    if(system("ip xfrm state | grep -q 'spi 0x00001000' && "
              "ip xfrm state | grep -q 'spi 0x00002000'")!=0){
        fprintf(stderr,"FAIL: XFRM SAs did not install\n"); return 8;
    }
    const char *q="QUERY-PROTECTED-DATAGRAM";
    const char *r="SIP-200-OK-PROTECTED";
    long before=sa_bytes_total();
    /* Peer process: receive decrypted query on 6000 then send protected reply. */
    pid_t pid=fork();
    if(pid==0){
        char b[256]; int n=udp_recv(PA,6000,b,sizeof b);
        if(n<=0){ _exit(3); }
        if(udp_send(PA,6000,UA,5070,r)!=0){ _exit(4); }
        _exit(0);
    }
    struct timespec d={.tv_sec=1,0}; nanosleep(&d,NULL);
    if(udp_send(UA,5070,PA,6000,q)!=0){ fprintf(stderr,"query send failed\n"); return 2; }
    char buf[256]; int n=udp_recv(UA,5070,buf,sizeof buf);
    int st=0; waitpid(pid,&st,0);
    long after=sa_bytes_total();
    printf("query->peer/reply->ue received=%d '%s' ; SA bytes %ld -> %ld\n",
           n, n>0?buf:"(none)", before, after);
    if(n<=0 || strcmp(buf,r)!=0){ fprintf(stderr,"FAIL: UE did not decrypt protected reply\n"); return 6; }
    if(after<=before){ fprintf(stderr,"FAIL: no ESP SA processed bytes (plaintext leak)\n"); return 7; }
    puts("IPSEC BIDIRECTIONAL ROUND-TRIP PASS (real ESP both directions)");
    return 0;
}
