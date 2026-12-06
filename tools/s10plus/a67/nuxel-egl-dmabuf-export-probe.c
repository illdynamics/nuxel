/* SPDX-License-Identifier: MIT
 * Native two-process EGL export/import pixel qualification. No display writer.
 * Build: cc probe.c $(pkg-config --cflags --libs egl glesv2) -o probe
 * Run with EGL_PLATFORM=surfaceless. Arguments: cycles width height.
 * Producer completion is glFinish; consumer ACK follows read completion. This
 * intentionally tests storage correctness, not asynchronous fence performance.
 */
#define _GNU_SOURCE
#include <EGL/egl.h>
#include <EGL/eglext.h>
#include <GLES2/gl2.h>
#include <GLES2/gl2ext.h>
#include <errno.h>
#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <sys/wait.h>
#include <unistd.h>

#define REQUIRE(x) do { if (!(x)) { fprintf(stderr,"pid=%d line=%d %s errno=%d EGL=%x GL=%x\n",getpid(),__LINE__,#x,errno,eglGetError(),glGetError()); exit(1); } } while(0)
struct metadata { int width,height,fourcc,planes,stride,offset,sequence; uint64_t modifier; };
struct egl_state { EGLDisplay d; EGLContext c; EGLSurface s; };
static PFNEGLCREATEIMAGEKHRPROC create_image;
static PFNEGLDESTROYIMAGEKHRPROC destroy_image;
static PFNEGLEXPORTDMABUFIMAGEQUERYMESAPROC query_image;
static PFNEGLEXPORTDMABUFIMAGEMESAPROC export_image;
static PFNGLEGLIMAGETARGETTEXTURE2DOESPROC bind_image;

static struct egl_state initialize(void) {
    struct egl_state e = { .d=eglGetDisplay(EGL_DEFAULT_DISPLAY) };
    EGLint major,minor,count;
    REQUIRE(e.d!=EGL_NO_DISPLAY && eglInitialize(e.d,&major,&minor));
    REQUIRE(eglBindAPI(EGL_OPENGL_ES_API));
    EGLint attrs[]={EGL_SURFACE_TYPE,EGL_PBUFFER_BIT,EGL_RENDERABLE_TYPE,EGL_OPENGL_ES2_BIT,EGL_RED_SIZE,8,EGL_GREEN_SIZE,8,EGL_BLUE_SIZE,8,EGL_ALPHA_SIZE,8,EGL_NONE};
    EGLConfig cfg; REQUIRE(eglChooseConfig(e.d,attrs,&cfg,1,&count) && count==1);
    EGLint ca[]={EGL_CONTEXT_CLIENT_VERSION,2,EGL_NONE};
    EGLint sa[]={EGL_WIDTH,1,EGL_HEIGHT,1,EGL_NONE};
    e.c=eglCreateContext(e.d,cfg,EGL_NO_CONTEXT,ca); REQUIRE(e.c!=EGL_NO_CONTEXT);
    e.s=eglCreatePbufferSurface(e.d,cfg,sa); REQUIRE(e.s!=EGL_NO_SURFACE);
    REQUIRE(eglMakeCurrent(e.d,e.s,e.s,e.c));
    create_image=(PFNEGLCREATEIMAGEKHRPROC)eglGetProcAddress("eglCreateImageKHR");
    destroy_image=(PFNEGLDESTROYIMAGEKHRPROC)eglGetProcAddress("eglDestroyImageKHR");
    query_image=(PFNEGLEXPORTDMABUFIMAGEQUERYMESAPROC)eglGetProcAddress("eglExportDMABUFImageQueryMESA");
    export_image=(PFNEGLEXPORTDMABUFIMAGEMESAPROC)eglGetProcAddress("eglExportDMABUFImageMESA");
    bind_image=(PFNGLEGLIMAGETARGETTEXTURE2DOESPROC)eglGetProcAddress("glEGLImageTargetTexture2DOES");
    REQUIRE(create_image && destroy_image && query_image && export_image && bind_image);
    printf("pid=%d renderer=%s\n",getpid(),glGetString(GL_RENDERER)); fflush(stdout);
    return e;
}
static void terminate(struct egl_state e) {
    REQUIRE(eglMakeCurrent(e.d,EGL_NO_SURFACE,EGL_NO_SURFACE,EGL_NO_CONTEXT));
    REQUIRE(eglDestroySurface(e.d,e.s)); REQUIRE(eglDestroyContext(e.d,e.c));
    REQUIRE(eglTerminate(e.d)); eglReleaseThread();
}
static void color(int x,int width,int frame,unsigned char out[4]) {
    static const unsigned char colors[5][3]={{255,0,0},{0,255,0},{0,0,255},{255,255,255},{0,0,0}};
    int band=getenv("NUXEL_PROBE_SOLID") ? 0 : x*8/width;
    out[3]=255;
    if(band<5) memcpy(out,colors[(band+frame)%5],3);
    else {out[0]=(x+frame)&255;out[1]=(frame>>8)&255;out[2]=(255-x+frame)&255;}
}
static void pattern(int width,int height,int frame) {
    if (getenv("NUXEL_PROBE_SOLID")) {
        unsigned char c[4];color(0,width,frame,c);
        glClearColor(c[0]/255.f,c[1]/255.f,c[2]/255.f,1);
        glClear(GL_COLOR_BUFFER_BIT);glFinish();REQUIRE(glGetError()==GL_NO_ERROR);
        return;
    }
    glEnable(GL_SCISSOR_TEST);
    for(int x=0;x<width;x++) {
        unsigned char c[4];color(x,width,frame,c);
        glScissor(x,0,1,height);glClearColor(c[0]/255.f,c[1]/255.f,c[2]/255.f,1);
        glClear(GL_COLOR_BUFFER_BIT);
    }
    glDisable(GL_SCISSOR_TEST);glFinish();REQUIRE(glGetError()==GL_NO_ERROR);
}
static void transfer(int socket,struct metadata *m,int *fd,int sending) {
    union { struct cmsghdr align; unsigned char bytes[CMSG_SPACE(sizeof(int))]; } control={0};
    struct iovec io={m,sizeof *m};
    struct msghdr msg={.msg_iov=&io,.msg_iovlen=1,.msg_control=control.bytes,.msg_controllen=sizeof control};
    if(sending) {
        struct cmsghdr *c=CMSG_FIRSTHDR(&msg);c->cmsg_level=SOL_SOCKET;c->cmsg_type=SCM_RIGHTS;c->cmsg_len=CMSG_LEN(sizeof(int));
        memcpy(CMSG_DATA(c),fd,sizeof *fd);
        REQUIRE(sendmsg(socket,&msg,MSG_NOSIGNAL)==sizeof *m);
    } else {
        REQUIRE(recvmsg(socket,&msg,MSG_CMSG_CLOEXEC)==sizeof *m);
        REQUIRE(!(msg.msg_flags&(MSG_TRUNC|MSG_CTRUNC)));
        struct cmsghdr *c=CMSG_FIRSTHDR(&msg);
        REQUIRE(c && c->cmsg_level==SOL_SOCKET && c->cmsg_type==SCM_RIGHTS && c->cmsg_len==CMSG_LEN(sizeof(int)));
        memcpy(fd,CMSG_DATA(c),sizeof *fd); REQUIRE(*fd>=0);
    }
}
static void consumer(int socket,int cycles,int width,int height) {
    struct egl_state e=initialize();
    unsigned char *pixels=malloc((size_t)width*height*4);REQUIRE(pixels);
    for(int n=0;n<cycles;n++) {
        struct metadata m;int fd=-1;transfer(socket,&m,&fd,0);
        REQUIRE(m.width==width && m.height==height && m.sequence==n && m.planes==1);
        REQUIRE(m.stride>=width*4 && m.offset>=0 && m.modifier==0);
        off_t size=lseek(fd,0,SEEK_END);
        REQUIRE(size>0 && (uint64_t)m.offset+(uint64_t)m.stride*(height-1)+(uint64_t)width*4<=(uint64_t)size);
        EGLint attrs[]={EGL_WIDTH,width,EGL_HEIGHT,height,EGL_LINUX_DRM_FOURCC_EXT,m.fourcc,
            EGL_DMA_BUF_PLANE0_FD_EXT,fd,EGL_DMA_BUF_PLANE0_OFFSET_EXT,m.offset,EGL_DMA_BUF_PLANE0_PITCH_EXT,m.stride,
            EGL_DMA_BUF_PLANE0_MODIFIER_LO_EXT,0,EGL_DMA_BUF_PLANE0_MODIFIER_HI_EXT,0,EGL_NONE};
        EGLImageKHR image=create_image(e.d,EGL_NO_CONTEXT,EGL_LINUX_DMA_BUF_EXT,NULL,attrs);REQUIRE(image!=EGL_NO_IMAGE_KHR);
        GLuint tex,fbo;glGenTextures(1,&tex);glBindTexture(GL_TEXTURE_2D,tex);
        glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,GL_NEAREST);
        glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MAG_FILTER,GL_NEAREST);
        bind_image(GL_TEXTURE_2D,image);REQUIRE(glGetError()==GL_NO_ERROR);
        glGenFramebuffers(1,&fbo);glBindFramebuffer(GL_FRAMEBUFFER,fbo);
        glFramebufferTexture2D(GL_FRAMEBUFFER,GL_COLOR_ATTACHMENT0,GL_TEXTURE_2D,tex,0);
        REQUIRE(glCheckFramebufferStatus(GL_FRAMEBUFFER)==GL_FRAMEBUFFER_COMPLETE);
        glReadPixels(0,0,width,height,GL_RGBA,GL_UNSIGNED_BYTE,pixels);REQUIRE(glGetError()==GL_NO_ERROR);
        for(int y=0;y<height;y++) for(int x=0;x<width;x++) {
            unsigned char expected[4];color(x,width,n,expected);
            if(memcmp(expected,pixels+((size_t)y*width+x)*4,4)) {
                fprintf(stderr,"pixel mismatch frame=%d x=%d y=%d expected=%u,%u,%u,%u got=%u,%u,%u,%u\n",n,x,y,expected[0],expected[1],expected[2],expected[3],pixels[((size_t)y*width+x)*4],pixels[((size_t)y*width+x)*4+1],pixels[((size_t)y*width+x)*4+2],pixels[((size_t)y*width+x)*4+3]);exit(2);
            }
        }
        glDeleteFramebuffers(1,&fbo);glDeleteTextures(1,&tex);REQUIRE(destroy_image(e.d,image));close(fd);
        REQUIRE(send(socket,&n,sizeof n,MSG_NOSIGNAL)==sizeof n);
    }
    free(pixels);terminate(e);close(socket);
}
int main(int argc,char **argv) {
    int cycles=argc>1?atoi(argv[1]):2000,width=argc>2?atoi(argv[2]):64,height=argc>3?atoi(argv[3]):64;
    REQUIRE(cycles>0 && cycles<=100000 && width>=8 && width<=4096 && height>0 && height<=4096);
    int sockets[2];REQUIRE(socketpair(AF_UNIX,SOCK_SEQPACKET|SOCK_CLOEXEC,0,sockets)==0);
    struct timeval limit={.tv_sec=30};
    for(int i=0;i<2;i++) { REQUIRE(!setsockopt(sockets[i],SOL_SOCKET,SO_RCVTIMEO,&limit,sizeof limit));REQUIRE(!setsockopt(sockets[i],SOL_SOCKET,SO_SNDTIMEO,&limit,sizeof limit)); }
    pid_t pid=fork();REQUIRE(pid>=0);
    if(!pid) {close(sockets[0]);consumer(sockets[1],cycles,width,height);return 0;}
    close(sockets[1]);struct egl_state e=initialize();
    GLuint tex=0,fbo=0;EGLImageKHR image=EGL_NO_IMAGE_KHR;
    for(int n=0;n<cycles;n++) {
        /* Four uses per allocation: ACK is the consumer release contract. */
        if(n%4==0) {
            if(image!=EGL_NO_IMAGE_KHR) {REQUIRE(destroy_image(e.d,image));glDeleteFramebuffers(1,&fbo);glDeleteTextures(1,&tex);}
            glGenTextures(1,&tex);glBindTexture(GL_TEXTURE_2D,tex);
            glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,GL_NEAREST);glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MAG_FILTER,GL_NEAREST);
            glTexImage2D(GL_TEXTURE_2D,0,GL_RGBA,width,height,0,GL_RGBA,GL_UNSIGNED_BYTE,NULL);
            glGenFramebuffers(1,&fbo);glBindFramebuffer(GL_FRAMEBUFFER,fbo);
            glFramebufferTexture2D(GL_FRAMEBUFFER,GL_COLOR_ATTACHMENT0,GL_TEXTURE_2D,tex,0);
            REQUIRE(glGetError()==GL_NO_ERROR && glCheckFramebufferStatus(GL_FRAMEBUFFER)==GL_FRAMEBUFFER_COMPLETE);
            image=create_image(e.d,e.c,EGL_GL_TEXTURE_2D_KHR,(EGLClientBuffer)(uintptr_t)tex,NULL);REQUIRE(image!=EGL_NO_IMAGE_KHR);
        }
        pattern(width,height,n);
        /* Local reference isolates rendering faults from cross-process import. */
        if (getenv("NUXEL_PROBE_LOCAL_REFERENCE")) {
            unsigned char *reference=malloc((size_t)width*height*4);REQUIRE(reference);
            glReadPixels(0,0,width,height,GL_RGBA,GL_UNSIGNED_BYTE,reference);
            REQUIRE(glGetError()==GL_NO_ERROR);
            for(int y=0;y<height;y++) for(int x=0;x<width;x++) {
                unsigned char expected[4];color(x,width,n,expected);
                if(memcmp(expected,reference+((size_t)y*width+x)*4,4)) {
                    unsigned char *p=reference+((size_t)y*width+x)*4;
                    fprintf(stderr,"PRODUCER mismatch frame=%d x=%d y=%d expected=%u,%u,%u,%u got=%u,%u,%u,%u\n",n,x,y,expected[0],expected[1],expected[2],expected[3],p[0],p[1],p[2],p[3]);exit(3);
                }
            }
            free(reference);
        }
        struct metadata m={.width=width,.height=height,.sequence=n};
        EGLuint64KHR modifiers[4]={0};
        REQUIRE(query_image(e.d,image,&m.fourcc,&m.planes,modifiers));
        if(n==0) fprintf(stderr,"query planes=%d fourcc=%08x modifier=%llx\n",m.planes,m.fourcc,(unsigned long long)modifiers[0]);
        REQUIRE(m.planes==1 && modifiers[0]==0);m.modifier=modifiers[0];
        int fds[4]={-1,-1,-1,-1};EGLint strides[4]={0},offsets[4]={0};
        REQUIRE(export_image(e.d,image,fds,strides,offsets));REQUIRE(fds[0]>=0);
        m.stride=strides[0];m.offset=offsets[0];
        transfer(sockets[0],&m,&fds[0],1);close(fds[0]);
        int ack=-1;REQUIRE(recv(sockets[0],&ack,sizeof ack,0)==sizeof ack && ack==n);
        if(n==0) {printf("fourcc=%08x modifier=%llu stride=%d offset=%d\n",m.fourcc,(unsigned long long)m.modifier,m.stride,m.offset);fflush(stdout);}
    }
    REQUIRE(destroy_image(e.d,image));glDeleteFramebuffers(1,&fbo);glDeleteTextures(1,&tex);terminate(e);close(sockets[0]);
    int status;REQUIRE(waitpid(pid,&status,0)==pid && WIFEXITED(status) && WEXITSTATUS(status)==0);
    printf("PASS cross-process pixels cycles=%d allocations=%d reuse=%d dimensions=%dx%d\n",cycles,(cycles+3)/4,cycles-(cycles+3)/4,width,height);
    return 0;
}
