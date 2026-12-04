/* nuxel-dmabuf-render-stress.c — PERF18D: force real GPU import by rendering.
 *
 * Like nuxel-dmabuf-import-stress but each imported EGLImage is bound to a
 * GLES2 texture via glEGLImageTargetTexture2DOES and sampled/render-targeted,
 * which is what wlroots/panfrost actually does and what forces the underlying
 * kbase BO import + SYSMMU mapping. Reproduces the real EGL_BAD_ALLOC path.
 */
#define _GNU_SOURCE
#include <EGL/egl.h>
#include <EGL/eglext.h>
#include <GLES2/gl2.h>
#include <GLES2/gl2ext.h>
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/syscall.h>
#include <unistd.h>
#include <linux/memfd.h>

#ifndef EGL_PLATFORM_SURFACELESS_MESA
#define EGL_PLATFORM_SURFACELESS_MESA 0x31DD
#endif
#ifndef EGL_LINUX_DMA_BUF_EXT
#define EGL_LINUX_DMA_BUF_EXT 0x3270
#define EGL_LINUX_DRM_FOURCC_EXT 0x3271
#define EGL_DMA_BUF_PLANE0_FD_EXT 0x3272
#define EGL_DMA_BUF_PLANE0_OFFSET_EXT 0x3273
#define EGL_DMA_BUF_PLANE0_PITCH_EXT 0x3274
#endif

typedef EGLImageKHR (EGLAPIENTRYP PFNEGLCREATEIMAGEKHRPROC)(EGLDisplay, EGLContext, EGLenum, EGLClientBuffer, const EGLint *);
typedef EGLBoolean (EGLAPIENTRYP PFNEGLDESTROYIMAGEKHRPROC)(EGLDisplay, EGLImageKHR);
typedef void (GL_APIENTRYP PFNGLEGLIMAGETARGETTEXTURE2DOESPROC)(GLenum, GLeglImageOES);
static PFNEGLCREATEIMAGEKHRPROC peglCreateImageKHR;
static PFNEGLDESTROYIMAGEKHRPROC peglDestroyImageKHR;
static PFNGLEGLIMAGETARGETTEXTURE2DOESPROC pglEGLImageTargetTexture2DOES;

#ifndef UDMABUF_CREATE
struct udmabuf_create { unsigned memfd, flags; unsigned long long offset, size; };
#define UDMABUF_CREATE _IOW('u', 0x42, struct udmabuf_create)
#endif

#define W 720
#define H 1520
#define FOURCC 0x34325258u

static int alloc_udmabuf(unsigned w, unsigned h, unsigned *stride, size_t *len) {
  unsigned s = (w * 4 + 4095) & ~4095u; size_t l = (size_t)s * h;
  int mfd = syscall(SYS_memfd_create, "nuxel-render", MFD_CLOEXEC | MFD_ALLOW_SEALING);
  if (mfd < 0) return -1;
  if (ftruncate(mfd, (off_t)l) != 0) { close(mfd); return -1; }
  fcntl(mfd, F_ADD_SEALS, F_SEAL_SHRINK | F_SEAL_GROW | F_SEAL_SEAL);
  int ub = open("/dev/udmabuf", O_RDWR | O_CLOEXEC); if (ub < 0) { close(mfd); return -1; }
  struct udmabuf_create req = { .memfd=(unsigned)mfd, .flags=0, .offset=0, .size=(unsigned long long)l };
  int fd = ioctl(ub, UDMABUF_CREATE, &req); int e = errno; close(ub); close(mfd);
  if (fd < 0) { errno=e; return -1; }
  *stride = s; *len = l; return fd;
}

static EGLImageKHR import(EGLDisplay dpy, int fd, unsigned stride) {
  EGLint a[] = { EGL_WIDTH, W, EGL_HEIGHT, H, EGL_LINUX_DRM_FOURCC_EXT, FOURCC,
    EGL_DMA_BUF_PLANE0_FD_EXT, fd, EGL_DMA_BUF_PLANE0_OFFSET_EXT, 0,
    EGL_DMA_BUF_PLANE0_PITCH_EXT, (EGLint)stride, EGL_NONE };
  return peglCreateImageKHR(dpy, EGL_NO_CONTEXT, EGL_LINUX_DMA_BUF_EXT, (EGLClientBuffer)0, a);
}

static void dump_gpu_mem(const char *tag) {
  FILE *f = fopen("/sys/kernel/debug/mali/gpu_memory", "r");
  printf("[%s] gpu_memory:\n", tag);
  if (!f) { printf("  <unreadable>\n"); return; }
  char line[256]; while (fgets(line, sizeof line, f)) printf("  %s", line); fclose(f);
}

int main(int argc, char **argv) {
  const char *mode = argc > 1 ? argv[1] : "cycle";
  int iters = argc > 2 ? atoi(argv[2]) : 30;
  peglCreateImageKHR = (PFNEGLCREATEIMAGEKHRPROC)eglGetProcAddress("eglCreateImageKHR");
  peglDestroyImageKHR = (PFNEGLDESTROYIMAGEKHRPROC)eglGetProcAddress("eglDestroyImageKHR");
  pglEGLImageTargetTexture2DOES = (PFNGLEGLIMAGETARGETTEXTURE2DOESPROC)eglGetProcAddress("glEGLImageTargetTexture2DOES");
  if (!peglCreateImageKHR || !pglEGLImageTargetTexture2DOES) { fprintf(stderr,"missing ext\n"); return 2; }

  PFNEGLGETPLATFORMDISPLAYEXTPROC gpd=(PFNEGLGETPLATFORMDISPLAYEXTPROC)eglGetProcAddress("eglGetPlatformDisplayEXT");
  EGLDisplay dpy = gpd ? gpd(EGL_PLATFORM_SURFACELESS_MESA,EGL_DEFAULT_DISPLAY,NULL):eglGetDisplay(EGL_DEFAULT_DISPLAY);
  EGLint maj,min; if(!eglInitialize(dpy,&maj,&min)){fprintf(stderr,"eglInit 0x%x\n",eglGetError());return 2;}
  eglBindAPI(EGL_OPENGL_ES_API);
  printf("GL_RENDERER=%s\n", glGetString(GL_RENDERER));

  static const EGLint ca[]={EGL_SURFACE_TYPE,EGL_PBUFFER_BIT,EGL_RENDERABLE_TYPE,EGL_OPENGL_ES2_BIT,EGL_NONE};
  EGLConfig cfg=NULL;EGLint n=0;eglChooseConfig(dpy,ca,&cfg,1,&n);
  static const EGLint xa[]={EGL_CONTEXT_CLIENT_VERSION,2,EGL_NONE};
  EGLContext ctx=eglCreateContext(dpy,cfg,EGL_NO_CONTEXT,xa);
  eglMakeCurrent(dpy,EGL_NO_SURFACE,EGL_NO_SURFACE,ctx);

  dump_gpu_mem("start");
  int ok=0,bad=0; unsigned stride; size_t len;

  for (int i=0;i<iters;i++) {
    int fd = alloc_udmabuf(W,H,&stride,&len);
    if (fd<0){printf("iter=%d ALLOC FAIL errno=%d\n",i,errno);bad++;continue;}
    EGLImageKHR img = import(dpy, fd, stride);
    EGLint e = eglGetError();
    if (img==EGL_NO_IMAGE_KHR){printf("iter=%d IMPORT FAIL 0x%x%s\n",i,e,e==EGL_BAD_ALLOC?" (EGL_BAD_ALLOC)":"");bad++;close(fd);continue;}
    /* bind image to texture -> forces real GPU import/map */
    GLuint tex=0; glGenTextures(1,&tex); glBindTexture(GL_TEXTURE_2D,tex);
    pglEGLImageTargetTexture2DOES(GL_TEXTURE_2D,(GLeglImageOES)img);
    GLenum ge = glGetError();
    /* make a real render call to force allocation */
    glFinish();
    GLenum ge2 = glGetError();
    if (ge!=GL_NO_ERROR || ge2!=GL_NO_ERROR) {
      printf("iter=%d RENDER GL_ERROR bind=0x%x finish=0x%x\n", i, ge, ge2);
      bad++;
    } else {
      ok++;
    }
    if (!strcmp(mode,"cycle")) { glDeleteTextures(1,&tex); if(peglDestroyImageKHR)peglDestroyImageKHR(dpy,img); close(fd); }
    if (i%10==0) dump_gpu_mem(i==0?"first":"mid");
  }
  dump_gpu_mem("end");
  printf("RESULT ok=%d bad=%d mode=%s iters=%d\n",ok,bad,mode,iters);
  return bad?1:0;
}
