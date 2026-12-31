/* rawcap3 — V4L2 RAW capture benchmark + native still writer (Mission 22A).
 *
 * Benchmark path (unchanged contract): positional [frames][buffers][dev][ramp]
 * [hash_every]; negotiates size with G_FMT; zero-copy DQBUF/QBUF loop; prints
 * RESULT lines with sequence/gap/starvation bookkeeping.
 *
 * Still-output extensions (Mission 22A §09 full-resolution photography):
 *   --size WxH        S_FMT to exact geometry, fail-closed on reject/mismatch
 *   --pgm FILE        still frame as binary PGM (P5, maxval 1023, BE u16)
 *   --dng FILE        still frame as minimal DNG (16-bit linear RAW, GRBG CFAPattern)
 *   --raw16 FILE      still frame as RAW16 LE blob + JSON sidecar FILE.json
 *   --subdev FILE     sensor subdevice used for exposure/gain readback
 *   --synthesize WxH  offline synthetic mode: deterministic GRBG frame, no device.
 *                      Synthetic fixtures are algorithm/file-format evidence only,
 *                      never physical camera evidence.
 *   --model STR       DNG UniqueCameraModel (default NuxelS5K-M22A)
 *
 * Device BA10 still capture reads one little-endian 16-bit word per RAW10
 * pixel. Packed MIPI RAW10 uses a different V4L2 fourcc and is not accepted.
 * Exposure/gain readback (V4L2_CID_EXPOSURE, V4L2_CID_ANALOGUE_GAIN) is embedded
 * in the RAW16 sidecar when captured from a device; null for synthetic frames.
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

/* ---- synthetic frame: deterministic GRBG mosaic, mirrored by test-camera-rawcap.py
 * class bases: top-left G=64, R=320, B=576, bottom-right G=832
 * v(x,y) = (x*7 + y*13 + base(class)) & 0x3FF                              */
#define SYN_BASE_TOPG 64u
#define SYN_BASE_R   320u
#define SYN_BASE_B   576u
#define SYN_BASE_BOTG 832u
static unsigned synth_code(unsigned x, unsigned y){
    unsigned base;
    if ((y & 1u) == 0) base = (x & 1u) ? SYN_BASE_R : SYN_BASE_TOPG;
    else               base = (x & 1u) ? SYN_BASE_BOTG : SYN_BASE_B;
    return (x*7u + y*13u + base) & 0x3FFu;
}

static void put_u16le(unsigned char *d, unsigned v){ d[0]=v&0xFF; d[1]=(v>>8)&0xFF; }
static void put_u32le(unsigned char *d, unsigned long v){
    d[0]=v&0xFF; d[1]=(v>>8)&0xFF; d[2]=(v>>16)&0xFF; d[3]=(v>>24)&0xFF; }

/* ---- writers ---------------------------------------------------------- */
static int write_pgm(const char *path, unsigned W, unsigned H, const uint16_t *codes){
    FILE *f = fopen(path, "wb"); if(!f){ perror("pgm open"); return -1; }
    fprintf(f, "P5\n%u %u\n1023\n", W, H);
    for (unsigned i = 0; i < W*H; i++){
        unsigned v = codes[i];
        fputc((v>>8)&0xFF, f); fputc(v&0xFF, f);   /* BE u16 per netpbm spec */
    }
    fclose(f); return 0;
}

/* Minimal DNG: TIFF little-endian (II), single IFD0, uncompressed strip.
 * Tags: geometry + ColorLinearRAW(32803) + BitsPerSample=16 + WhiteLevel=1023
 * + DNGVersion/Backward + UniqueCameraModel + CFARepeatPatternDim/CFAPattern (GRBG). Tag numbers for
 * the CFA pair validated against exiftool. */
static int write_dng(const char *path, unsigned W, unsigned H, const uint16_t *codes,
                     const char *model){
    /* IFD layout mirrors exiftool's canonical DNG encoding (validated offline):
     * header 8B; IFD at 8: u16 count + n*12 + u32 next; n=15 tags sorted ascending.
     * All values inline except UniqueCameraModel ASCII (count>4 -> offset after IFD).
     * CFAPattern 0x828E type=1 count=4 inline {1,0,2,1} = GRBG (R=0,G=1,B=2).
     * DNGVersion 0xC612 / DNGBackwardVersion 0xC613 type=1(BYTE) count=4 inline. */
    unsigned ntags = 15;
    unsigned ifd_end = 8 + 2 + ntags*12 + 4;              /* 194 */
    unsigned model_off = ifd_end;                         /* 194 */
    unsigned mlen = (unsigned)strlen(model) + 1;
    unsigned data_off = model_off + mlen;
    unsigned strip_bytes = W*H*2u;

    unsigned char *buf = calloc(data_off + strip_bytes, 1);
    if(!buf){ perror("dng alloc"); return -1; }
    buf[0]='I'; buf[1]='I'; buf[2]=42; buf[3]=0; put_u32le(buf+4, 8);

    unsigned char *ifd = buf + 8;
    /* entries sorted by tag number: type 3=SHORT,4=LONG,2=BYTE/ASCII */
    struct { unsigned tag, type, count; unsigned long val; } e[15] = {
        {0x0100, 4, 1, W},                 /* ImageWidth */
        {0x0101, 4, 1, H},                 /* ImageLength */
        {0x0102, 3, 1, 16},                /* BitsPerSample */
        {0x0103, 3, 1, 1},                 /* Compression = uncompressed */
        {0x0106, 3, 1, 32803},             /* PhotometricInterpretation = ColorLinearRAW (CFA) */
        {0x0111, 4, 1, data_off},          /* StripOffsets */
        {0x0115, 3, 1, 1},                 /* SamplesPerPixel */
        {0x0116, 4, 1, H},                 /* RowsPerStrip */
        {0x0117, 4, 1, strip_bytes},       /* StripByteCounts */
        {0x828D, 3, 2, 0x00020002UL},      /* CFARepeatPatternDim = 2x2 */
        {0x828E, 1, 4, 0},                 /* CFAPattern GRBG inline: G R / B G = {1,0,2,1} */
        {0xC612, 1, 4, 0x00000401UL},      /* DNGVersion = 1.4.0.0 inline bytes {1,4,0,0} */
        {0xC613, 1, 4, 0x00000101UL},      /* DNGBackwardVersion = 1.1.0.0 inline {1,1,0,0} */
        {0xC614, 2, mlen, model_off},      /* UniqueCameraModel (ASCII, out-of-line) */
        {0xC61D, 4, 1, 1023},              /* WhiteLevel: RAW10 codes in 16-bit words */
    };
    unsigned short *p = (unsigned short *)ifd;
    p[0] = ntags;
    for (unsigned i = 0; i < ntags; i++){
        unsigned char *en = ifd + 2 + i*12;
        put_u16le(en, e[i].tag); put_u16le(en+2, e[i].type);
        put_u32le(en+4, e[i].count);
        if (e[i].tag == 0x828E){                         /* CFAPattern inline bytes */
            en[8] = 1; en[9] = 0; en[10] = 2; en[11] = 1; /* GRBG row-major: G R / B G */
        } else {
            put_u32le(en+8, e[i].val);
        }
    }
    put_u32le(ifd + 2 + ntags*12, 0);                    /* next IFD = 0 */
    memcpy(buf + model_off, model, mlen);
    for (unsigned i = 0; i < W*H; i++) put_u16le(buf + data_off + i*2, codes[i]);

    FILE *f = fopen(path, "wb"); if(!f){ perror("dng open"); free(buf); return -1; }
    fwrite(buf, 1, data_off + strip_bytes, f);
    fclose(f); free(buf); return 0;
}

/* ---- arg parsing ------------------------------------------------------- */
int main(int argc, char **argv){
    int frames = 120, buffers = 4, ramp = 0, hash_every = 0;
    const char *dev = "/dev/video0";
    const char *pgm_path = NULL, *dng_path = NULL, *raw16_path = NULL;
    const char *subdev = NULL;
    const char *model = "NuxelS5K-M22A";
    unsigned size_w = 0, size_h = 0, syn_w = 0, syn_h = 0;
    int have_size = 0, have_syn = 0;

    int pos[5] = {0,0,0,0,0}; /* frames,buffers,dev,ramp,hash_every */
    int npos = 0;
    for (int i = 1; i < argc; i++){
        const char *a = argv[i];
        if (!strncmp(a, "--", 2)){
            const char *val = strchr(a, '=');
            if (val) val++;
            else val = (i+1 < argc) ? argv[++i] : NULL;
            if (!val) die("flag missing value");
            if (!strcmp(a, "--size") || !strncmp(a, "--size=", 7)){
                unsigned w, h;
                if (sscanf(val, "%ux%u", &w, &h) != 2) die("--size wants WxH");
                size_w = w; size_h = h; have_size = 1;
            } else if (!strcmp(a, "--pgm") || !strncmp(a, "--pgm=", 6)){ pgm_path = val;
            } else if (!strcmp(a, "--dng") || !strncmp(a, "--dng=", 6)){ dng_path = val;
            } else if (!strcmp(a, "--raw16") || !strncmp(a, "--raw16=", 8)){ raw16_path = val;
            } else if (!strcmp(a, "--subdev") || !strncmp(a, "--subdev=", 9)){ subdev = val;
            } else if (!strcmp(a, "--model") || !strncmp(a, "--model=", 8)){ model = val;
            } else if (!strcmp(a, "--synthesize") || !strncmp(a, "--synthesize=", 13)){
                unsigned w, h;
                if (sscanf(val, "%ux%u", &w, &h) != 2) die("--synthesize wants WxH");
                syn_w = w; syn_h = h; have_syn = 1;
            } else { fprintf(stderr, "unknown flag %s\n", a); return 2; }
        } else {
            if (npos >= 5){ fprintf(stderr, "too many positional args\n"); return 2; }
            pos[npos++] = i;
        }
    }
    if (npos > 0) frames = atoi(argv[pos[0]]);
    if (npos > 1) buffers = atoi(argv[pos[1]]);
    if (npos > 2) dev = argv[pos[2]];
    if (npos > 3) ramp = atoi(argv[pos[3]]);
    if (npos > 4) hash_every = atoi(argv[pos[4]]);

    int want_still = pgm_path || dng_path || raw16_path;

    /* ---- synthetic mode: no device, deterministic GRBG frame ---- */
    if (have_syn){
        unsigned W = syn_w, H = syn_h;
        uint16_t *codes = malloc((size_t)W*H*2);
        if(!codes) die("synth alloc");
        for (unsigned y = 0; y < H; y++)
            for (unsigned x = 0; x < W; x++)
                codes[y*W+x] = (uint16_t)synth_code(x, y);
        printf("SYNTHETIC %ux%u fourcc=SGRBG10(0x30334247) bayer=GRBG source=synthetic\n", W, H);
        if (!want_still){ free(codes); return 0; }
        if (pgm_path && write_pgm(pgm_path, W, H, codes)) return 1;
        if (dng_path && write_dng(dng_path, W, H, codes, model)) return 1;
        if (raw16_path){
            /* sidecar without device metadata */
            FILE *f = fopen(raw16_path, "wb"); if(!f) die("raw16 open");
            for (unsigned i = 0; i < W*H; i++){ uint16_t le = codes[i]; fwrite(&le,2,1,f); }
            fclose(f);
            char side[512]; snprintf(side, sizeof side, "%s.json", raw16_path);
            FILE *j = fopen(side, "wb"); if(!j) die("sidecar open");
            fprintf(j, "{\"tool\":\"rawcap3\",\"source\":\"synthetic\",\"device\":null,"
                       "\"width\":%u,\"height\":%u,\"fourcc\":\"SGRBG10\",\"bayer\":\"GRBG\","
                       "\"frame_sequence\":0,\"timestamp_us\":%lld,"
                       "\"exposure\":null,\"gain\":null,"
                       "\"synthetic_formula\":\"v=(x*7+y*13+base)&0x3FF; bases topG=64,R=320,B=576,botG=832\"}\n",
                    W, H, now_us());
            fclose(j);
        }
        printf("SYNTH_WRITES pgm=%s dng=%s raw16=%s\n",
               pgm_path?pgm_path:"-", dng_path?dng_path:"-", raw16_path?raw16_path:"-");
        free(codes);
        return 0;
    }

    /* ---- device mode ---- */
    int fd = open(dev, O_RDWR|O_NONBLOCK);
    if(fd<0) die("open");

    struct v4l2_format fmt = {0};
    fmt.type = V4L2_BUF_TYPE_VIDEO_CAPTURE;
    if(ioctl(fd, VIDIOC_G_FMT, &fmt) < 0) die("G_FMT");
    unsigned W=fmt.fmt.pix.width, H=fmt.fmt.pix.height, stride=fmt.fmt.pix.bytesperline, szimg=fmt.fmt.pix.sizeimage;
    unsigned fourcc = fmt.fmt.pix.pixelformat;

    if (have_size){
        struct v4l2_format sf = fmt;
        sf.fmt.pix.width = size_w; sf.fmt.pix.height = size_h;
        if(ioctl(fd, VIDIOC_S_FMT, &sf) < 0) die("S_FMT rejected geometry");
        struct v4l2_format rb = {0}; rb.type = V4L2_BUF_TYPE_VIDEO_CAPTURE;
        if(ioctl(fd, VIDIOC_G_FMT, &rb) < 0) die("G_FMT readback");
        if(rb.fmt.pix.width != size_w || rb.fmt.pix.height != size_h){
            fprintf(stderr, "S_FMT mismatch: asked %ux%u got %ux%u\n",
                    size_w, size_h, rb.fmt.pix.width, rb.fmt.pix.height);
            return 2;
        }
        W = rb.fmt.pix.width; H = rb.fmt.pix.height;
        stride = rb.fmt.pix.bytesperline; szimg = rb.fmt.pix.sizeimage;
        fourcc = rb.fmt.pix.pixelformat;
    }

    unsigned char px[5]={0}; memcpy(px, &fourcc, 4);
    printf("FMT %ux%u fourcc=%s(%08x) stride=%u sizeimage=%u field=%u\n",
           W,H,px, fourcc, stride, szimg, fmt.fmt.pix.field);

    if (want_still && (fourcc != V4L2_PIX_FMT_SGRBG10 || stride < W * 2u || szimg < stride * H)){
        fprintf(stderr, "still output requires SGRBG10/BA10 with valid stride, got %08x stride=%u\n",
                fourcc, stride);
        return 2;
    }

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
    long long prev_seq=-1, gaps=0, gaps_steady=0;
    long long first_seq=-1, first_us=0, last_us=0;
    long long t0=now_us(), steady_start=0, steady_end=0;
    unsigned long long *hashv = hash_every>0 ? calloc(total, sizeof(*hashv)) : NULL;
    int hashed=0;

    uint16_t *still = want_still ? malloc((size_t)W*H*2) : NULL;
    int still_saved = 0, invalid_raw10 = 0; long still_seq = -1; long long still_us = 0;
    if (want_still && !still) die("still alloc");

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
            if((long long)b.sequence != prev_seq+1) gaps_steady += ((long long)b.sequence - prev_seq + 0 - 1);
        }
        if(got==total-1){ steady_end=now_us(); last_us=us; }

        /* still capture: first frame at the ramp boundary (or frame 0 when ramp=0) */
        if(want_still && !still_saved && got==ramp){
            for(unsigned y=0;y<H;y++){
                const unsigned char *row = (const unsigned char *)maps[b.index] + (size_t)y*stride;
                for(unsigned x=0;x<W;x++){
                    unsigned code = row[2u*x] | ((unsigned)row[2u*x+1] << 8);
                    if (code > 1023u) invalid_raw10 = 1;
                    still[(size_t)y*W+x] = (uint16_t)code;
                }
            }
            still_saved = 1; still_seq = b.sequence; still_us = us;
        }

        prev_seq=b.sequence;
        if(hash_every>0 && (got % hash_every)==0){
            const unsigned char *q = maps[b.index]; unsigned long long h=1469598103934665603ULL;
            if(q){ for(unsigned k=0;k<16;k++){ h ^= q[(size_t)k*(szimg/24)%szimg]; h *= 1099511628211ULL; } }
            hashv[got]=h; hashed++;
        }
        if(got<total-1) if(ioctl(fd,VIDIOC_QBUF,&b)<0) die("QBUF");
        got++;
    }
    long long tend=now_us();
    ioctl(fd,VIDIOC_STREAMOFF,&type);

    /* Exposure and gain belong to the sensor subdevice, not the CSIS video node. */
    int have_exp=0, exp_v=0, have_gain=0, gain_v=0;
    if (want_still){
        int ctrl_fd = subdev ? open(subdev, O_RDWR) : -1;
        struct v4l2_control c = {0};
        c.id = V4L2_CID_EXPOSURE;
        if(ctrl_fd >= 0 && ioctl(ctrl_fd, VIDIOC_G_CTRL, &c)==0){ have_exp=1; exp_v=c.value; }
        c.id = V4L2_CID_ANALOGUE_GAIN; c.value = 0;
        if(ctrl_fd >= 0 && ioctl(ctrl_fd, VIDIOC_G_CTRL, &c)==0){ have_gain=1; gain_v=c.value; }
        if(ctrl_fd >= 0) close(ctrl_fd);
    }

    for(unsigned i=0;i<count;i++) munmap(maps[i],lens[i]);
    close(fd);

    if(want_still && !still_saved){ fprintf(stderr,"still frame not captured\n"); return 1; }
    if(invalid_raw10){ fprintf(stderr,"RAW10 sample exceeds 10 bits; still not published\n"); return 2; }

    int measured = got - ramp;
    double el_steady = measured>0 ? (steady_end-steady_start)/1e6 : 0;
    long long ts_span = (last_us - first_us);
    printf("RESULT frames_requested=%d ramp=%d got=%d measured=%d timeouts=%d badbuf=%d errbuf=%d\n",
           frames,ramp,got,measured,timeouts,badbuf,errbuf);
    printf("RESULT first_seq=%lld last_seq=%lld seq_span=%lld gaps_total=%lld gaps_steady=%lld\n",
           first_seq, prev_seq, prev_seq-first_seq, gaps, gaps_steady);
    printf("RESULT elapsed_wall=%.3f measured_fps=%.2f ts_span_us=%lld ts_fps=%.2f\n",
           (tend-t0)/1e6, measured>0?(double)measured/((tend-t0)/1e6):0,
           ts_span, ts_span>0 ? (double)measured/(ts_span/1e6) : 0);
    printf("RESULT steady_elapsed=%.3f steady_fps=%.2f\n", el_steady,
           measured>1 && el_steady>0 ? measured/el_steady : 0);
    if(hash_every>0){
        int sampled=0, distinct=0;
        /* Bound the uniqueness check independently of a 600-second capture.
         * Count actual sampled hashes, not merely nonzero hash entries. */
        unsigned long long seen[64];
        for(int i=ramp;i<got;i++) if(hashv[i]){
            sampled++;
            if(sampled<=64){
                int found=0;
                for(int j=0;j<distinct;j++) if(seen[j]==hashv[i]){ found=1; break; }
                if(!found) seen[distinct++]=hashv[i];
            }
        }
        printf("RESULT sampled=%d distinct_first64=%d\n",sampled,distinct);
    }

    if(want_still){
        char side[512];
        if(pgm_path && write_pgm(pgm_path, W, H, still)) return 1;
        if(dng_path && write_dng(dng_path, W, H, still, model)) return 1;
        if(raw16_path){
            FILE *f = fopen(raw16_path, "wb"); if(!f) die("raw16 open");
            for(unsigned i=0;i<W*H;i++){ uint16_t le=still[i]; fwrite(&le,2,1,f); }
            fclose(f);
            snprintf(side, sizeof side, "%s.json", raw16_path);
            FILE *j = fopen(side, "wb"); if(!j) die("sidecar open");
            char expbuf[32], gainbuf[32];
            if (have_exp) snprintf(expbuf, sizeof expbuf, "%d", exp_v); else strcpy(expbuf, "null");
            if (have_gain) snprintf(gainbuf, sizeof gainbuf, "%d", gain_v); else strcpy(gainbuf, "null");
            fprintf(j, "{\"tool\":\"rawcap3\",\"source\":\"device\",\"device\":\"%s\","
                       "\"width\":%u,\"height\":%u,\"fourcc\":\"%08x\",\"bayer\":\"GRBG\","
                       "\"frame_sequence\":%ld,\"timestamp_us\":%lld,"
                       "\"exposure\":%s,\"gain\":%s}\n",
                    dev, W, H, fourcc, still_seq, still_us, expbuf, gainbuf);
            fclose(j);
        }
        printf("STILL_WRITES %ux%u pgm=%s dng=%s raw16=%s exposure=%s gain=%s\n",
               W, H, pgm_path?pgm_path:"-", dng_path?dng_path:"-", raw16_path?raw16_path:"-",
               have_exp?"read":"null", have_gain?"read":"null");
    }
    free(still);
    return (timeouts||badbuf||errbuf||gaps_steady)?1:0;
}
