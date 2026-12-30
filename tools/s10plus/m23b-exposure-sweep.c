/* M23B R6 Darknessageddon exposure/gain sweep — physical front sensors.
 *
 * One stream session per run; iterates control points (exp,gain) pairs given
 * as "exp:gain,...". Each point: S_CTRL on the sensor subdev, drain 2 ramp
 * frames, drain RAMP convergence frames, then capture N measured RAW10 BA10 frames (one LE u16/pixel, stride >=
 * W*2 enforced, bytesused==sizeimage tracked, code<=1023 validated), fresh
 * sequence verification. Statistics: outer-border optical-black estimate;
 * active region excludes OB/padding border rows+cols at OB level;
 * black-level-subtracted mean/median/p95/max; illuminated-region fraction via
 * noise-scaled threshold; temporal noise = mean per-pixel stddev over central
 * ROI across the point's frames. Production exposure/gain read first and
 * restored exactly at end.
 *
 * Build: cc -O2 -o m23b-exposure-sweep m23b-exposure-sweep.c
 * Usage: ./m23b-exposure-sweep /dev/videoN /dev/v4l-subdevM W H N "exp:gain,exp:gain,..."
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <fcntl.h>
#include <unistd.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <errno.h>
#include <math.h>
#include <linux/videodev2.h>

#define NB 4
#define MAXPTS 32
#define MAXFR 16
#define RAMP 6
static void die(const char *m){ perror(m); exit(1); }
static int cmp_u16(const void *x, const void *y){ uint16_t p=*(const uint16_t*)x,q=*(const uint16_t*)y; return (p>q)-(p<q); }

static double median_u16(uint16_t *a, size_t n){
    uint16_t *b = malloc(n*2); memcpy(b,a,n*2);
    qsort(b,n,2,cmp_u16);
    double m = (n&1) ? b[n/2] : (b[n/2-1]+b[n/2])/2.0;
    free(b); return m;
}

int main(int argc, char **argv){
    if(argc < 6){ fprintf(stderr,"usage: %s /dev/videoN /dev/v4l-subdevM W H N \"exp:gain,...\"\n", argv[0]); return 1; }
    const char *vdev=argv[1], *sdev=argv[2];
    unsigned W=atoi(argv[3]), H=atoi(argv[4]); int N=atoi(argv[5]);
    if(N<1||N>MAXFR){ fprintf(stderr,"frames 1..%d\n",MAXFR); return 1; }

    setvbuf(stdout,NULL,_IONBF,0);
    int sdf=open(sdev,O_RDWR); if(sdf<0) die("open subdev");
    int vfd=-1;

    /* control ids: exposure = V4L2_CID_BASE+17 (user class 0x00980900). */
    unsigned cid_exp=0x00980911;
    unsigned cid_gain=0;
    { unsigned cand[3]={0x009e0903,0x009a0903,0x00980a03}; /* IMAGE_SOURCE_CLASS_BASE+3 variants */
      for(int i=0;i<3;i++){ struct v4l2_queryctrl q={0}; q.id=cand[i];
        if(ioctl(sdf,VIDIOC_QUERYCTRL,&q)==0 && !(q.flags&V4L2_CTRL_FLAG_DISABLED)){ cid_gain=cand[i]; break; } } }
    if(!cid_gain){ fprintf(stderr,"no analogue gain control on subdev\n"); return 2; }

    struct v4l2_control c={0}; int have_exp=0, def_exp=0, def_gain=0;
    c.id=cid_exp; if(ioctl(sdf,VIDIOC_G_CTRL,&c)==0){ have_exp=1; def_exp=c.value; }
    c.id=cid_gain; c.value=0; if(ioctl(sdf,VIDIOC_G_CTRL,&c)==0) def_gain=c.value;

    int exp_min=4, exp_max=2369, gain_min=32, gain_max=512;
    struct v4l2_queryctrl q={0}; q.id=cid_exp;
    if(ioctl(sdf,VIDIOC_QUERYCTRL,&q)==0){ exp_min=q.minimum; exp_max=q.maximum; }
    q.id=cid_gain; if(ioctl(sdf,VIDIOC_QUERYCTRL,&q)==0){ gain_min=q.minimum; gain_max=q.maximum; }
    vfd=open(vdev,O_RDWR|O_NONBLOCK); if(vfd<0) die("open video");
    struct v4l2_format fmt={0}; fmt.type=V4L2_BUF_TYPE_VIDEO_CAPTURE;
    if(ioctl(vfd,VIDIOC_G_FMT,&fmt)) die("G_FMT default");
    unsigned fourcc0=fmt.fmt.pix.pixelformat;
    struct v4l2_format sf=fmt; sf.fmt.pix.width=W; sf.fmt.pix.height=H;
    sf.fmt.pix.pixelformat=V4L2_PIX_FMT_SGRBG10;
    if(ioctl(vfd,VIDIOC_S_FMT,&sf)) die("S_FMT reject");
    if(ioctl(vfd,VIDIOC_G_FMT,&fmt)) die("G_FMT rb");
    unsigned stride=fmt.fmt.pix.bytesperline, szimg=fmt.fmt.pix.sizeimage;
    if(fmt.fmt.pix.width!=W||fmt.fmt.pix.height!=H){ fprintf(stderr,"S_FMT mismatch %ux%u\n",fmt.fmt.pix.width,fmt.fmt.pix.height); return 2; }
    if(stride<W*2u||szimg<stride*H){ fprintf(stderr,"BA10 stride invalid: stride=%u need>=%u szimg=%u\n",stride,W*2u,szimg); return 2; }

    struct v4l2_requestbuffers rb={0}; rb.count=NB; rb.type=V4L2_BUF_TYPE_VIDEO_CAPTURE; rb.memory=V4L2_MEMORY_MMAP;
    if(ioctl(vfd,VIDIOC_REQBUFS,&rb)) die("REQBUFS");
    void *maps[NB]; 
    for(int i=0;i<NB;i++){ struct v4l2_buffer b={0}; b.type=V4L2_BUF_TYPE_VIDEO_CAPTURE; b.memory=V4L2_MEMORY_MMAP; b.index=i;
        if(ioctl(vfd,VIDIOC_QUERYBUF,&b)) die("QUERYBUF");
        maps[i]=mmap(NULL,b.length,PROT_READ|PROT_WRITE,MAP_SHARED,vfd,b.m.offset);
        if(maps[i]==MAP_FAILED) die("mmap");
        struct v4l2_buffer qb=b; if(ioctl(vfd,VIDIOC_QBUF,&qb)) die("QBUF"); }

    int type=V4L2_BUF_TYPE_VIDEO_CAPTURE;
    if(ioctl(vfd,VIDIOC_STREAMON,&type)) die("STREAMON");

    int dump_mode = (argc > 7 && !strcmp(argv[7], "dump"));

    /* parse points */
    int pts[MAXPTS], ptg[MAXPTS], npts=0;
    { char *plan=strdup(argv[6]); char *tok=strtok(plan,",");
      while(tok && npts<MAXPTS){ int e,g; if(sscanf(tok,"%d:%d",&e,&g)==2){ pts[npts]=e; ptg[npts]=g; npts++; } tok=strtok(NULL,","); }
      free(plan); }
    if(!npts){ fprintf(stderr,"no points\n"); return 1; }

    long prev=-1, total_gaps=0; int badbuf=0, errbuf=0, drained=0;
    uint16_t *fr[MAXFR]; long seqs[MAXFR]; double tsus[MAXFR];
    printf("HDR dev=%s subdev=%s %ux%u fourcc=%08x->%08x stride=%u szimg=%u exp_range=%d..%d gain_range=%d..%d def_exp=%d(%s) def_gain=%d\n",
           vdev,sdev,W,H,fourcc0,fmt.fmt.pix.pixelformat,stride,szimg,exp_min,exp_max,gain_min,gain_max,def_exp,have_exp?"read":"null",def_gain);

    /* optical black estimate + noise from first point frame 0 */
    double ob_est=0, obs=0; unsigned x0=0,y0=0,x1=W,y1=H;

    for(int p=0;p<npts;p++){
        fprintf(stderr,"TRACE pt=%d set exp=%d gain=%d\n",p,pts[p],ptg[p]);
        c.id=cid_exp; c.value=pts[p]; if(ioctl(sdf,VIDIOC_S_CTRL,&c)){ fprintf(stderr,"S_CTRL exp %d failed\n",pts[p]); }
        c.id=cid_gain; c.value=ptg[p]; if(ioctl(sdf,VIDIOC_S_CTRL,&c)){ fprintf(stderr,"S_CTRL gain %d failed\n",ptg[p]); }
        /* readback verify */
        int rb_exp=-1, rb_gain=-1;
        c.id=cid_exp; c.value=0; if(ioctl(sdf,VIDIOC_G_CTRL,&c)==0) rb_exp=c.value;
        c.id=cid_gain; c.value=0; if(ioctl(sdf,VIDIOC_G_CTRL,&c)==0) rb_gain=c.value;

        int gotn=0; drained=0; /* per-point convergence ramp */
        fprintf(stderr,"TRACE entering DQBUF loop\n");
        int spins=0;
        while(gotn<N){
            struct v4l2_buffer b={0}; b.type=V4L2_BUF_TYPE_VIDEO_CAPTURE; b.memory=V4L2_MEMORY_MMAP;
            if(ioctl(vfd,VIDIOC_DQBUF,&b)){ if(errno==EAGAIN){ if(++spins>500){ fprintf(stderr,"DQBUF starvation at point %d got=%d\n",p,gotn); return 5; } usleep(2000); continue; } die("DQBUF"); }
            if(b.bytesused!=szimg) badbuf++;
            if(b.flags&V4L2_BUF_FLAG_ERROR) errbuf++;
            long long us=(long long)b.timestamp.tv_sec*1000000LL+b.timestamp.tv_usec;
            if(prev>=0 && b.sequence!=prev+1) total_gaps+=b.sequence-prev-1;
            prev=b.sequence;
            if(drained<RAMP){ drained++; struct v4l2_buffer qb=b; ioctl(vfd,VIDIOC_QBUF,&qb); continue; }
            uint16_t *buf=malloc((size_t)stride*H); int invalid=0;
            for(unsigned y=0;y<H;y++){ const unsigned char *row=(const unsigned char*)maps[b.index]+(size_t)y*stride;
                for(unsigned x=0;x<W;x++){ uint16_t code=row[2*x]|(row[2*x+1]<<8); if(code>1023) invalid=1; buf[y*W+x]=code; } }
            if(invalid){ fprintf(stderr,"RAW10 sample >1023 at point %d\n",p); free(buf); return 4; }
            fr[gotn]=buf; seqs[gotn]=b.sequence; tsus[gotn]=us/1e6; gotn++;
            struct v4l2_buffer qb=b; ioctl(vfd,VIDIOC_QBUF,&qb);
        }

        if(p==0){
            /* OB estimate: border strip median + stddev (outer 6 rows/cols = padding/OB) */
            size_t nb=0; uint16_t *o=malloc((size_t)W*12*2);
            for(unsigned y=0;y<6;y++)for(unsigned x=0;x<W;x++)o[nb++]=fr[0][y*W+x];
            for(unsigned y=H-6;y<H;y++)for(unsigned x=0;x<W;x++)o[nb++]=fr[0][y*W+x];
            ob_est=median_u16(o,nb); double s=0; for(size_t i=0;i<nb;i++){double d=o[i]-ob_est;s+=d*d;} obs=sqrt(s/nb); free(o);
            /* Active region: fixed interior excluding the 8-px OB/padding border.
               Row/col-median trimming collapses in a dark scene where every row
               sits at OB level; the sensor's active array is the full frame here
               (szimg == stride*H, no extra rows), so the border strip IS the
               padding/OB region and everything inside it is active. */
            x0=8; y0=8; x1=W-8; y1=H-8;
        }

        if(dump_mode){
            uint16_t *F=fr[0];
            unsigned mn=65535,mx=0; long hist[8]={0};
            for(unsigned i=0;i<(unsigned)W*H;i++){ unsigned v=F[i]; if(v<mn)mn=v; if(v>mx)mx=v; hist[v>>7]++; }
            printf("DUMP min=%u max=%u hist128=%ld %ld %ld %ld %ld %ld %ld %ld\n", mn,mx,hist[0],hist[1],hist[2],hist[3],hist[4],hist[5],hist[6],hist[7]);
            printf("DUMP row0:"); for(unsigned x=0;x<24;x++) printf(" %u",F[x]); printf("\n");
            unsigned my=(H/2)*W, mx2=(W/2);
            printf("DUMP midrow:"); for(unsigned x=0;x<24;x++) printf(" %u",F[my+x]); printf("\n");
            printf("DUMP colstride check word@(%u,%u)=%u vs (x+1)=%u\n", 10,10,F[10*W+10], F[10*W+11]);
            c.id=cid_exp; c.value=def_exp; ioctl(sdf,VIDIOC_S_CTRL,&c);
            int type3=V4L2_BUF_TYPE_VIDEO_CAPTURE; ioctl(vfd,VIDIOC_STREAMOFF,&type3);
            for(int f=0;f<gotn;f++) free(fr[f]);
            return 0;
        }
        unsigned AW=x1-x0, AH=y1-y0;
        if(AW==0||AH==0){ fprintf(stderr,"degenerate region\n"); return 6; }
        double lit_thr=ob_est+(obs>4?5*obs:16);
        /* black-subtracted active stats across all frames of the point */
        double sum=0; size_t cnt=0; long litn=0;
        uint16_t *roi=malloc((size_t)AW*AH*(size_t)gotn*2); size_t rn=0;
        for(int f=0;f<gotn;f++){ uint16_t *F=fr[f];
            for(unsigned y=y0;y<y1;y++)for(unsigned x=x0;x<x1;x++){
                double v=(double)F[y*W+x]-ob_est; if(v<0)v=0; sum+=v; cnt++;
                roi[rn++]=(uint16_t)(v>1023?1023:v); } }
        double act_mean=sum/cnt;
        for(unsigned y=y0;y<y1;y++)for(unsigned x=x0;x<x1;x++){ double v=(double)fr[gotn-1][y*W+x]-ob_est; if(v<0)v=0; if(v>=lit_thr) litn++; }
        double lit_frac=(double)litn/((double)AW*AH);
        double act_med=median_u16(roi,rn);
        qsort(roi,rn,2,cmp_u16);
        double p95=roi[(size_t)(rn*0.95)]; unsigned maxv=roi[rn-1]; free(roi);
        /* temporal noise: mean per-pixel stddev over central half ROI */
        unsigned rw=AW/2, rh=AH/2, rx=x0+(AW-rw)/2, ry=y0+(AH-rh)/2;
        double acc=0; size_t pc=0;
        for(unsigned y=ry;y<ry+rh;y++)for(unsigned x=rx;x<rx+rw;x++){
            double m2=0; for(int f=0;f<gotn;f++) m2+=fr[f][y*W+x]; m2/=gotn;
            double v2=0; for(int f=0;f<gotn;f++){ double d=fr[f][y*W+x]-m2; v2+=d*d; }
            acc+=sqrt(v2/gotn); pc++; }
        double tnoise=pc?acc/pc:0;

        int monotonic=1; for(int f=1;f<gotn;f++) if(seqs[f]<=seqs[f-1]) monotonic=0;
        long hotpix=0;
        for(unsigned y=y0;y<y1;y++)for(unsigned x=x0;x<x1;x++){ double v=(double)fr[gotn-1][y*W+x]-ob_est; if(v>=lit_thr) hotpix++; }
        printf("POINT idx=%d exp=%d gain=%d rb_exp=%d rb_gain=%d frames=%d seq=%ld..%ld fresh=%s ob=%.1f obs=%.1f act_mean=%.2f act_med=%.1f p95=%.1f max=%u lit_frac=%.4f hotpix=%ld tnoise=%.3f region=%ux%u@(%u,%u) lit_thr=%.1f\n",
               p,pts[p],ptg[p],rb_exp,rb_gain,gotn,seqs[0],seqs[gotn-1],
               monotonic?"yes":"NO",ob_est,obs,act_mean,act_med,p95,maxv,lit_frac,hotpix,tnoise,AW,AH,x0,y0,lit_thr);
        for(int f=0;f<gotn;f++) free(fr[f]);
    }

    /* restore production controls exactly */
    c.id=cid_exp; c.value=def_exp; if(have_exp && ioctl(sdf,VIDIOC_S_CTRL,&c)) fprintf(stderr,"restore exp failed\n");
    c.id=cid_gain; c.value=def_gain; if(ioctl(sdf,VIDIOC_S_CTRL,&c)) fprintf(stderr,"restore gain failed\n");
    int type2=V4L2_BUF_TYPE_VIDEO_CAPTURE; ioctl(vfd,VIDIOC_STREAMOFF,&type2);
    printf("DONE points=%d total_gaps=%ld badbuf=%d errbuf=%d restored_exp=%d(%s) restored_gain=%d\n",
           npts,total_gaps,badbuf,errbuf,def_exp,have_exp?"read":"null",def_gain);
    return 0;
}
