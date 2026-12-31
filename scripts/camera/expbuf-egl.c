#define _GNU_SOURCE
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include <errno.h>
#include <fcntl.h>
#include <unistd.h>
#include <poll.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <linux/videodev2.h>
#include <EGL/egl.h>
#include <EGL/eglext.h>
#include <GLES2/gl2.h>
#include <GLES2/gl2ext.h>

#ifndef EGL_PLATFORM_SURFACELESS_MESA
#define EGL_PLATFORM_SURFACELESS_MESA 0x31DD
#endif
#ifndef EGL_LINUX_DMA_BUF_EXT
#define EGL_LINUX_DMA_BUF_EXT 0x3270
#define EGL_LINUX_DRM_FOURCC_EXT 0x3271
#define EGL_DMA_BUF_PLANE0_FD_EXT 0x3272
#define EGL_DMA_BUF_PLANE0_OFFSET_EXT 0x3273
#define EGL_DMA_BUF_PLANE0_PITCH_EXT 0x3274
#define EGL_DMA_BUF_PLANE0_MODIFIER_LO_EXT 0x3278
#define EGL_DMA_BUF_PLANE0_MODIFIER_HI_EXT 0x3279
#endif

int main(int argc, char **argv) {
    const char *dev = argc > 1 ? argv[1] : "/dev/video0";
    int w = argc > 2 ? atoi(argv[2]) : 2016, h = argc > 3 ? atoi(argv[3]) : 1512;
    int fd = open(dev, O_RDWR | O_NONBLOCK);
    if (fd < 0) { perror("open"); return 1; }
    struct v4l2_format f; memset(&f,0,sizeof f);
    f.type = V4L2_BUF_TYPE_VIDEO_CAPTURE; f.fmt.pix.width=w; f.fmt.pix.height=h;
    f.fmt.pix.pixelformat = V4L2_PIX_FMT_SGRBG10; f.fmt.pix.field = V4L2_FIELD_NONE;
    if (ioctl(fd, VIDIOC_S_FMT, &f)<0){ perror("S_FMT"); return 1; }
    unsigned sizeimage = f.fmt.pix.sizeimage, stride = f.fmt.pix.bytesperline;
    struct v4l2_requestbuffers r; memset(&r,0,sizeof r);
    r.count=8; r.type=V4L2_BUF_TYPE_VIDEO_CAPTURE; r.memory=V4L2_MEMORY_MMAP;
    if (ioctl(fd, VIDIOC_REQBUFS, &r)<0){ perror("REQBUFS"); return 1; }
    int expfd[8]; memset(expfd,0xff,sizeof expfd);
    for (unsigned i=0;i<r.count;i++){
        struct v4l2_buffer b; memset(&b,0,sizeof b);
        b.type=V4L2_BUF_TYPE_VIDEO_CAPTURE; b.memory=V4L2_MEMORY_MMAP; b.index=i;
        ioctl(fd, VIDIOC_QUERYBUF, &b);
        struct v4l2_exportbuffer eb; memset(&eb,0,sizeof eb);
        eb.type=V4L2_BUF_TYPE_VIDEO_CAPTURE; eb.index=i; eb.plane=0; eb.flags=O_CLOEXEC|O_RDONLY;
        if (ioctl(fd, VIDIOC_EXPBUF, &eb)==0) expfd[i]=eb.fd;
        if (ioctl(fd, VIDIOC_QBUF, &b)<0){ perror("QBUF"); return 1; }
    }
    unsigned type=V4L2_BUF_TYPE_VIDEO_CAPTURE;
    if (ioctl(fd, VIDIOC_STREAMON, &type)<0){ perror("STREAMON"); return 1; }
    struct pollfd p={.fd=fd,.events=POLLIN};
    struct v4l2_buffer b; memset(&b,0,sizeof b);
    b.type=V4L2_BUF_TYPE_VIDEO_CAPTURE; b.memory=V4L2_MEMORY_MMAP;
    if (poll(&p,1,3000)<=0 || ioctl(fd,VIDIOC_DQBUF,&b)<0){ perror("DQBUF"); return 1; }
    printf("got frame idx=%u seq=%u bytesused=%u expfd=%d\n", b.index, b.sequence, b.bytesused, expfd[b.index]);

    PFNEGLGETPLATFORMDISPLAYEXTPROC gpd=(PFNEGLGETPLATFORMDISPLAYEXTPROC)eglGetProcAddress("eglGetPlatformDisplayEXT");
    EGLDisplay dpy=gpd(EGL_PLATFORM_SURFACELESS_MESA,EGL_DEFAULT_DISPLAY,NULL);
    EGLint maj,min; eglInitialize(dpy,&maj,&min); eglBindAPI(EGL_OPENGL_ES_API);
    EGLConfig cfg; EGLint n; EGLint ca[]={EGL_SURFACE_TYPE,EGL_PBUFFER_BIT,EGL_RENDERABLE_TYPE,EGL_OPENGL_ES2_BIT,EGL_NONE};
    eglChooseConfig(dpy,ca,&cfg,1,&n);
    EGLint cx[]={EGL_CONTEXT_CLIENT_VERSION,2,EGL_NONE};
    EGLContext ctx=eglCreateContext(dpy,cfg,EGL_NO_CONTEXT,cx);
    eglMakeCurrent(dpy,EGL_NO_SURFACE,EGL_NO_SURFACE,ctx);
    printf("GL_RENDERER=%s\n", glGetString(GL_RENDERER));
    PFNEGLCREATEIMAGEKHRPROC create=(PFNEGLCREATEIMAGEKHRPROC)eglGetProcAddress("eglCreateImageKHR");
    PFNGLEGLIMAGETARGETTEXTURE2DOESPROC imgtex=(PFNGLEGLIMAGETARGETTEXTURE2DOESPROC)eglGetProcAddress("glEGLImageTargetTexture2DOES");
    /* GR88: two 8-bit planes packed -> R=byte0, G=byte1 = little endian RAW10 */
    EGLint attrs[]={EGL_WIDTH,w,EGL_HEIGHT,h,
        EGL_LINUX_DRM_FOURCC_EXT,0x38385247 /*DRM_FORMAT_GR88*/,
        EGL_DMA_BUF_PLANE0_FD_EXT,expfd[b.index],EGL_DMA_BUF_PLANE0_OFFSET_EXT,0,
        EGL_DMA_BUF_PLANE0_PITCH_EXT,(EGLint)stride,
        EGL_DMA_BUF_PLANE0_MODIFIER_LO_EXT,0,EGL_DMA_BUF_PLANE0_MODIFIER_HI_EXT,0,EGL_NONE};
    EGLImageKHR img=create(dpy,EGL_NO_CONTEXT,EGL_LINUX_DMA_BUF_EXT,NULL,attrs);
    printf("EGLImage GR88=%p eglErr=0x%x\n", img, eglGetError());
    if (img!=EGL_NO_IMAGE_KHR) {
        GLuint tex=0,fbo=0; glGenTextures(1,&tex); glBindTexture(GL_TEXTURE_2D,tex);
        imgtex(GL_TEXTURE_2D,img);
        GLenum e=glGetError();
        glGenFramebuffers(1,&fbo); glBindFramebuffer(GL_FRAMEBUFFER,fbo);
        glFramebufferTexture2D(GL_FRAMEBUFFER,GL_COLOR_ATTACHMENT0,GL_TEXTURE_2D,tex,0);
        printf("texture import err=0x%x fbo=0x%x\n", e, glCheckFramebufferStatus(GL_FRAMEBUFFER));
        unsigned char *px=malloc((size_t)w*h*4);
        glReadPixels(0,0,w,h,GL_RGBA,GL_UNSIGNED_BYTE,px);
        printf("readback err=0x%x first=%02x%02x%02x%02x\n", glGetError(), px[0],px[1],px[2],px[3]);
        unsigned long sum=0; for(size_t i=0;i<(size_t)w*h*4;i+=4) sum+=px[i]+px[i+1];
        printf("readback sum=%lu (nonzero=%s)\n", sum, sum?"yes":"no");
    }
    ioctl(fd, VIDIOC_QBUF, &b);
    ioctl(fd, VIDIOC_STREAMOFF, &type);
    close(fd);
    return 0;
}
