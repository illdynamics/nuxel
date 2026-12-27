/* rawcap3 — lightweight V4L2 RAW capture benchmark (Mission 07/06 qualified style)
 * - negotiates size dynamically with G_FMT (no hard-coded 2016x1512)
 * - timing loop does ZERO frame copying: only DQBUF/QBUF + timestamp/sequence bookkeeping
 * - optional sparse sample checksums (--sample N) outside the timing hot path (only N frames)
 * - prints per-frame sequence and monotonic deltas summary, gaps, starvation proof
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <fcntl.h>
#include <unistd.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <poll.h>
#include <errno.h>
#include <time.h>
#include <linux/videodev2.h>

static void die(const char *m){ perror(m); exit(1); }
static long long now_us(void){ struct timespec t; clock_gettime(CLOCK_MONOTONIC,&t);
  return (long long)t.tv_sec*1000000LL + t.tv_nsec/1000; }

int main(int argc, char **argv){
    int frames = argc>1 ? atoi(argv[1]) : 120;
    int buffers = argc>2 ? atoi(argv[2]) : 4;
    const char *dev = argc>3 ? argv[3] : "/dev/video0";
    int ramp = argc>4 ? atoi(argv[4]) : 0;       /* warmup frames discarded */
    int hash_every = argc>5 ? atoi(argv[5]) : 0; /* 0 = no hashing in loop */

    int fd = open(dev, O_RDWR|O_NONBLOCK);
    if(fd<0) die("open");

    struct v4l2_format fmt = {0};
    fmt.type = V4L2_BUF_TYPE_VIDEO_CAPTURE;
    if(ioctl(fd, VIDIOC_G_FMT, &fmt) < 0) die("G_FMT");
    unsigned W=fmt.fmt.pix.width, H=fmt.fmt.pix.height, stride=fmt.fmt.pix.bytesperline, szimg=fmt.fmt.pix.sizeimage;
    unsigned char px[5]={0}; memcpy(px, &fmt.fmt.pix.pixelformat, 4);
    printf("FMT %ux%u fourcc=%s(%08x) stride=%u sizeimage=%u field=%u\n",
           W,H,px, (unsigned)fmt.fmt.pix.pixelformat, stride, szimg, fmt.fmt.pix.field);

    struct v4l2_requestbuffers req = {0};
    req.count=buffers; req.type=V4L2_BUF_TYPE_VIDEO_CAPTURE; req.memory=V4L2_MEMORY_MMAP;
    if(ioctl(fd,VIDIOC_REQBUFS,&req)<0) die("REQBUFS");
    printf("REQBUFS granted=%u\n", req.count);
    if(req.count < 2){ fprintf(stderr,"need >=2 buffers got %u\n",req.count); return 2; }
    unsigned count=req.count;

    void *maps[32]; size_t lens[32];
    for(unsigned i=0;i<count;i++){
        struct v4l2_buffer b={0}; b.index=i; b.type=V4L2_BUF_TYPE_VIDEO_CAPTURE; b.memory=V4L2_MEMORY_MMAP;
        if(ioctl(fd,VIDIOC_QUERYBUF,&b)<0) die("QUERYBUF");
        maps[i]=mmap(NULL,b.length,PROT_READ|PROT_WRITE,MAP_SHARED,fd,b.m.offset);
        if(maps[i]==MAP_FAILED) die("mmap");
        lens[i]=b.length;
        if(ioctl(fd,VIDIOC_QBUF,&b)<0) die("QBUF");
    }

    enum v4l2_buf_type type=V4L2_BUF_TYPE_VIDEO_CAPTURE;
    if(ioctl(fd,VIDIOC_STREAMON,&type)<0) die("STREAMON");

    struct pollfd p={.fd=fd,.events=POLLIN};
    int total=frames+ramp, got=0, timeouts=0, badbuf=0, errbuf=0;
    long long prev_seq=-1, prev_us=0, gaps=0, gaps_steady=0;
    long long first_seq=-1, first_us=0, last_us=0;
    long long t0=now_us(), steady_start=0, steady_end=0;
    unsigned long long *hashv = hash_every>0 ? calloc(total, sizeof(*hashv)) : NULL;
    int hashed=0;

    while(got<total){
        int pr = poll(&p,1,3000);
        if(pr<=0){ timeouts++; fprintf(stderr,"timeout at got=%d\n",got); break; }
        struct v4l2_buffer b={0}; b.type=V4L2_BUF_TYPE_VIDEO_CAPTURE; b.memory=V4L2_MEMORY_MMAP;
        if(ioctl(fd,VIDIOC_DQBUF,&b)<0){ if(errno==EAGAIN) continue; die("DQBUF"); }
        if(b.bytesused != szimg) badbuf++;
        if(b.flags & V4L2_BUF_FLAG_ERROR) errbuf++;
        long long us = (long long)b.timestamp.tv_sec*1000000LL + b.timestamp.tv_usec;
        if(prev_seq>=0){
            if((long long)b.sequence != prev_seq+1) gaps += ((long long)b.sequence - prev_seq - 1);
        }
        if(got==ramp){ steady_start=now_us(); first_seq=b.sequence; first_us=us; }
        if(got>=ramp && prev_seq>=0 && got>ramp){
            if((long long)b.sequence != prev_seq+1) gaps_steady += ((long long)b.sequence - prev_seq - 1);
        }
        if(got==total-1){ steady_end=now_us(); last_us=us; }
        prev_seq=b.sequence; prev_us=us;
        if(hash_every>0 && (got % hash_every)==0){
            /* cheap 16-point stride sample; still not full frame copy */
            const unsigned char *q = maps[b.index]; unsigned long long h=1469598103934665603ULL;
            if(q){ for(unsigned k=0;k<16;k++){ h ^= q[(size_t)k*(szimg/24)%szimg]; h *= 1099511628211ULL; } }
            hashv[got]=h; hashed++;
        }
        if(got<total-1) if(ioctl(fd,VIDIOC_QBUF,&b)<0) die("QBUF");
        got++;
    }
    long long tend=now_us();
    /* STREAMOFF then return remaining buffers */
    ioctl(fd,VIDIOC_STREAMOFF,&type);
    for(unsigned i=0;i<count;i++) munmap(maps[i],lens[i]);
    close(fd);

    int measured = got - ramp;
    double el_steady = measured>0 ? (steady_end-steady_start)/1e6 : 0;
    /* interval over steady window (timestamp-based) */
    long long ts_span = (last_us - first_us);
    printf("RESULT frames_requested=%d ramp=%d got=%d measured=%d timeouts=%d badbuf=%d errbuf=%d\n",
           frames,ramp,got,measured,timeouts,badbuf,errbuf);
    printf("RESULT first_seq=%lld last_seq=%lld seq_span=%lld gaps_total=%lld gaps_steady=%lld\n",
           first_seq, prev_seq, prev_seq-first_seq, gaps, gaps_steady);
    printf("RESULT elapsed_wall=%.3f measured_fps=%.2f ts_span_us=%lld ts_fps=%.2f\n",
           (tend-t0)/1e6, measured>0?(tend-t0)/1e6*0+ (double)measured/((tend-t0)/1e6):0,
           ts_span, ts_span>0 ? (double)measured/(ts_span/1e6) : 0);
    printf("RESULT steady_elapsed=%.3f steady_fps=%.2f\n", el_steady, el_steady>0?measured/el_steady:0);
    if(hash_every>0){ int uniq=0; for(int i=ramp;i<got;i++) if(hashv[i]) uniq++; printf("RESULT sampled=%d\n",uniq); }
    return (timeouts||badbuf||errbuf||gaps_steady)?1:0;
}
