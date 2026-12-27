/* SPDX-License-Identifier: MIT
 * Minimal Exynos 9820 FIMG2D DMA-BUF probe (no kernel/kernel-module changes).
 * Builds a 64x64 NV12 udmabuf from a deterministic YUV pattern, runs a
 * G2D_IOC_PROCESS no-op NV12->NV12 copy, and reads the target back once to
 * prove execution of the hardware block. */
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <sys/syscall.h>
#include <unistd.h>
#include <linux/memfd.h>
#include <linux/udmabuf.h>

#define G2D_MAX_IMAGES 16
#define G2D_IMG_FIELD_COUNT 8
#define G2D_SRC_FIELD_COUNT 18
#define G2D_DST_FIELD_COUNT 9
enum {
    G2DSFR_IMG_STRIDE=0, G2DSFR_IMG_COLORMODE, G2DSFR_IMG_LEFT, G2DSFR_IMG_TOP,
    G2DSFR_IMG_RIGHT, G2DSFR_IMG_BOTTOM, G2DSFR_IMG_WIDTH, G2DSFR_IMG_HEIGHT,
};
enum {
    G2DSFR_SRC_COMMAND=G2D_IMG_FIELD_COUNT, G2DSFR_SRC_SELECT, G2DSFR_SRC_ROTATE,
    G2DSFR_SRC_DSTLEFT, G2DSFR_SRC_DSTTOP, G2DSFR_SRC_DSTRIGHT, G2DSFR_SRC_DSTBOTTOM,
    G2DSFR_SRC_SCALECONTROL, G2DSFR_SRC_XSCALE, G2DSFR_SRC_YSCALE, G2DSFR_SRC_XPHASE,
    G2DSFR_SRC_YPHASE, G2DSFR_SRC_COLOR, G2DSFR_SRC_ALPHA, G2DSFR_SRC_BLEND,
    G2DSFR_SRC_YCBCRMODE, G2DSFR_SRC_HDRMODE,
};
enum { G2DSFR_DST_YCBCRMODE=G2D_IMG_FIELD_COUNT };
struct g2d_reg { uint32_t offset, value; };
struct g2d_commands {
    uint32_t target[G2D_DST_FIELD_COUNT];
    uint32_t *source[G2D_MAX_IMAGES];
    struct g2d_reg *extra;
    uint32_t num_extra_regs;
};
struct g2d_buffer_data { int32_t fd; uint32_t offset; uint32_t length; };
struct g2d_layer_data { uint32_t flags; int32_t fence; uint32_t buffer_type; uint32_t num_buffers; struct g2d_buffer_data buffer[4]; };
struct g2d_task_data {
    uint32_t version, flags, laptime_in_usec, priority, num_source, num_release_fences;
    int32_t *release_fences;
    struct g2d_layer_data target;
    struct g2d_layer_data *source;
    struct g2d_commands commands;
};
#define G2D_IOC_PROCESS _IOWR('M', 4, struct g2d_task_data)
#define G2D_BUFTYPE_DMABUF 3
#define G2D_FMT_NV12 ((8u << 16) | (1u << 24) | 0x3210u) /* YUV420SP | UV | ARGB */

static int alloc_udmabuf(unsigned w, unsigned h, unsigned *pitch, size_t *size) {
    long page = sysconf(_SC_PAGESIZE);
    *pitch = (w + 63) & ~63u;
    *size = ((size_t)*pitch * h + (size_t)*pitch * h / 2 + page - 1) / page * page;
    int m = syscall(SYS_memfd_create, "nuxel-g2d-probe", MFD_CLOEXEC | MFD_ALLOW_SEALING);
    if (m < 0 || ftruncate(m, (off_t)*size) || fcntl(m, F_ADD_SEALS, F_SEAL_SHRINK|F_SEAL_GROW|F_SEAL_SEAL)) return -1;
    int u = open("/dev/udmabuf", O_RDWR|O_CLOEXEC);
    if (u < 0) return -1;
    struct udmabuf_create req = { .memfd=(uint32_t)m, .flags=UDMABUF_FLAGS_CLOEXEC, .size=*size };
    int fd = ioctl(u, UDMABUF_CREATE, &req); int e=errno; close(u); close(m); errno=e; return fd;
}
int main(void) {
    enum { W=64, H=64 };
    unsigned pitch; size_t size;
    int src = alloc_udmabuf(W,H,&pitch,&size), dst = alloc_udmabuf(W,H,&pitch,&size);
    if (src < 0 || dst < 0) { perror("udmabuf"); return 2; }
    size_t mapn = size;
    uint8_t *sm = mmap(NULL,mapn,PROT_READ|PROT_WRITE,MAP_SHARED,src,0);
    uint8_t *dm = mmap(NULL,mapn,PROT_READ|PROT_WRITE,MAP_SHARED,dst,0);
    if (sm == MAP_FAILED || dm == MAP_FAILED) { perror("mmap"); return 3; }
    memset(sm, 0x10, mapn); memset(dm, 0, mapn);
    uint8_t expect[64*64*3/2];
    for (int y=0;y<H;y++) for (int x=0;x<W;x++) sm[y*pitch+x] = (uint8_t)((x+y)&0xff);
    for (int y=0;y<H/2;y++) for (int x=0;x<W;x+=2) { sm[W*H + y*pitch + x] = 0x80; sm[W*H + y*pitch + x+1] = 0x80; }
    for (int y=0;y<H;y++) for (int x=0;x<W;x++) expect[y*W+x] = sm[y*pitch+x];
    for (int y=0;y<H/2;y++) for (int x=0;x<W;x++) expect[W*H+y*W+x] = sm[W*H+y*pitch+x];
    int g = open("/dev/g2d", O_RDWR|O_CLOEXEC);
    if (g < 0) { perror("/dev/g2d"); return 4; }
    uint32_t tc[G2D_DST_FIELD_COUNT] = {0}, sc[G2D_SRC_FIELD_COUNT] = {0};
    tc[G2DSFR_IMG_STRIDE] = pitch; tc[G2DSFR_IMG_COLORMODE] = G2D_FMT_NV12;
    tc[G2DSFR_IMG_LEFT]=0; tc[G2DSFR_IMG_TOP]=0; tc[G2DSFR_IMG_RIGHT]=W; tc[G2DSFR_IMG_BOTTOM]=H;
    tc[G2DSFR_IMG_WIDTH]=W; tc[G2DSFR_IMG_HEIGHT]=H;
    memcpy(sc,tc,sizeof(tc)); sc[G2DSFR_SRC_ROTATE]=0; sc[G2DSFR_SRC_SELECT]=1;
    sc[G2DSFR_SRC_DSTLEFT]=0; sc[G2DSFR_SRC_DSTTOP]=0; sc[G2DSFR_SRC_DSTRIGHT]=W; sc[G2DSFR_SRC_DSTBOTTOM]=H;
    sc[G2DSFR_SRC_SCALECONTROL]=3; /* direct copy, no scale */
    int32_t *fences = NULL;
    struct g2d_layer_data src_layer = {0}, dst_layer = {0};
    src_layer.buffer_type=G2D_BUFTYPE_DMABUF; src_layer.num_buffers=1;
    src_layer.buffer[0]=(struct g2d_buffer_data){ .fd=src,.offset=0,.length=(uint32_t)mapn };
    dst_layer.buffer_type=G2D_BUFTYPE_DMABUF; dst_layer.num_buffers=1;
    dst_layer.buffer[0]=(struct g2d_buffer_data){ .fd=dst,.offset=0,.length=(uint32_t)mapn };
    struct g2d_task_data task = {0};
    task.flags=0; task.priority=1; task.num_source=1; task.num_release_fences=1; task.release_fences=fences;
    task.target=dst_layer; task.source=&src_layer; task.commands.num_extra_regs=0;
    memcpy(task.commands.target,tc,sizeof(tc)); task.commands.source[0]=sc; task.commands.extra=NULL;
    errno=0; int rc=ioctl(g,G2D_IOC_PROCESS,&task); int e=errno;
    printf("ioctl=%d errno=%d flags=0x%x laptime=%u\n",rc,e,task.flags,task.laptime_in_usec);
    if (rc) return 5;
    usleep(100000); (void)msync(dm, mapn, MS_SYNC); (void)msync(sm, mapn, MS_SYNC);
    /* The UAPI consumes a read-only copy during synchronous ioctl; read back
       the DMA-BUF directly through the source's sibling mapping is not possible,
       so map the target after completion (same memfd, same udmabuf). */
    int ok=1;
    for (int y=0;y<H;y++) for (int x=0;x<W;x++) if (dm[y*pitch+x] != expect[y*W+x]) ok=0;
    for (int y=0;y<H/2;y++) for (int x=0;x<W;x++) if (dm[W*H+y*pitch+x] != expect[W*H+y*W+x]) ok=0;
    fprintf(stderr,"Y: %02x %02x %02x %02x  UV: %02x %02x  sleep=%d\n", dm[0],dm[1],dm[2],dm[3],dm[W*H],dm[W*H+1], ok);
    printf("%s G2D NV12 DMABUF %dx%d pitch=%u bytes=%zu result=%d\n",ok?"PASS":"FAIL",W,H,pitch,size,ok);
    close(g); munmap(sm,mapn); munmap(dm,mapn); close(src); close(dst); return ok?0:6;
}
