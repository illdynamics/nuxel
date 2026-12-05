/* nuxel-dmabuf-import-stress.c — PERF18D root-cause probe. */
#define _GNU_SOURCE
#include <EGL/egl.h>
#include <EGL/eglext.h>
#include <GLES2/gl2.h>
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/syscall.h>
#include <linux/memfd.h>
#include <unistd.h>

#ifndef EGL_PLATFORM_SURFACELESS_MESA
#define EGL_PLATFORM_SURFACELESS_MESA 0x31DD
#endif
#ifndef EGL_NO_CONFIG_KHR
#define EGL_NO_CONFIG_KHR ((EGLConfig)0)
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
static PFNEGLCREATEIMAGEKHRPROC peglCreateImageKHR;
static PFNEGLDESTROYIMAGEKHRPROC peglDestroyImageKHR;

#ifndef UDMABUF_CREATE
struct udmabuf_create { unsigned memfd, flags; unsigned long long offset, size; };
#define UDMABUF_CREATE _IOW('u', 0x42, struct udmabuf_create)
#endif

#define W 720
#define H 1520
#define FOURCC 0x34325258u /* XRGB8888 'XR24' */

static int alloc_udmabuf(unsigned w, unsigned h, unsigned *out_stride, size_t *out_len) {
  unsigned stride = (w * 4 + 4095) & ~4095u;
  size_t len = (size_t)stride * h;
  int mfd = syscall(SYS_memfd_create, "nuxel-stress", MFD_CLOEXEC | MFD_ALLOW_SEALING);
  if (mfd < 0) { perror("memfd_create"); return -1; }
  if (ftruncate(mfd, (off_t)len) != 0) { perror("ftruncate"); close(mfd); return -1; }
  fcntl(mfd, F_ADD_SEALS, F_SEAL_SHRINK | F_SEAL_GROW | F_SEAL_SEAL);
  int ub = open("/dev/udmabuf", O_RDWR | O_CLOEXEC);
  if (ub < 0) { perror("open /dev/udmabuf"); close(mfd); return -1; }
  struct udmabuf_create req = { .memfd = (unsigned)mfd, .flags = 0, .offset = 0, .size = (unsigned long long)len };
  int fd = ioctl(ub, UDMABUF_CREATE, &req);
  int e = errno; close(ub); close(mfd);
  if (fd < 0) { errno = e; perror("UDMABUF_CREATE"); return -1; }
  *out_stride = stride; *out_len = len;
  return fd;
}

static void dump_gpu_mem(const char *tag) {
  FILE *f = fopen("/sys/kernel/debug/mali/gpu_memory", "r");
  if (!f) { printf("[%s] gpu_memory: <unreadable>\n", tag); return; }
  char line[256];
  printf("[%s] --- gpu_memory ---\n", tag);
  while (fgets(line, sizeof line, f)) { printf("  %s", line); }
  fclose(f);
}

static EGLImageKHR import_dmabuf(EGLDisplay dpy, int fd, unsigned stride, unsigned w, unsigned h) {
  EGLint attribs[] = {
    EGL_WIDTH, (EGLint)w, EGL_HEIGHT, (EGLint)h,
    EGL_LINUX_DRM_FOURCC_EXT, (EGLint)FOURCC,
    EGL_DMA_BUF_PLANE0_FD_EXT, fd,
    EGL_DMA_BUF_PLANE0_OFFSET_EXT, 0,
    EGL_DMA_BUF_PLANE0_PITCH_EXT, (EGLint)stride,
    EGL_NONE
  };
  return peglCreateImageKHR(dpy, EGL_NO_CONTEXT, EGL_LINUX_DMA_BUF_EXT, (EGLClientBuffer)0, attribs);
}

int main(int argc, char **argv) {
  const char *mode = argc > 1 ? argv[1] : "same";
  int iters = argc > 2 ? atoi(argv[2]) : 30;

  peglCreateImageKHR = (PFNEGLCREATEIMAGEKHRPROC)eglGetProcAddress("eglCreateImageKHR");
  peglDestroyImageKHR = (PFNEGLDESTROYIMAGEKHRPROC)eglGetProcAddress("eglDestroyImageKHR");
  if (!peglCreateImageKHR) { fprintf(stderr, "no eglCreateImageKHR\n"); return 2; }

  PFNEGLGETPLATFORMDISPLAYEXTPROC gpd = (PFNEGLGETPLATFORMDISPLAYEXTPROC)eglGetProcAddress("eglGetPlatformDisplayEXT");
  EGLDisplay dpy = gpd ? gpd(EGL_PLATFORM_SURFACELESS_MESA, EGL_DEFAULT_DISPLAY, NULL) : eglGetDisplay(EGL_DEFAULT_DISPLAY);
  if (dpy == EGL_NO_DISPLAY) { fprintf(stderr, "no display\n"); return 2; }
  EGLint maj = 0, min = 0;
  if (!eglInitialize(dpy, &maj, &min)) { fprintf(stderr, "eglInit 0x%x\n", eglGetError()); return 2; }
  eglBindAPI(EGL_OPENGL_ES_API);
  const char *ext = eglQueryString(dpy, EGL_EXTENSIONS);
  printf("EGL %d.%d extensions=%s\n", maj, min, ext);
  if (!strstr(ext, "EGL_EXT_image_dma_buf_import")) { fprintf(stderr, "NO EGL_EXT_image_dma_buf_import\n"); return 3; }

  static const EGLint cfg_attribs[] = { EGL_SURFACE_TYPE, EGL_PBUFFER_BIT,
    EGL_RENDERABLE_TYPE, EGL_OPENGL_ES2_BIT, EGL_RED_SIZE, 8, EGL_GREEN_SIZE, 8,
    EGL_BLUE_SIZE, 8, EGL_ALPHA_SIZE, 8, EGL_NONE };
  EGLConfig cfg = NULL; EGLint n = 0;
  eglChooseConfig(dpy, cfg_attribs, &cfg, 1, &n);
  static const EGLint ctx_a[] = { EGL_CONTEXT_CLIENT_VERSION, 2, EGL_NONE };
  EGLContext ctx = eglCreateContext(dpy, cfg, EGL_NO_CONTEXT, ctx_a);
  if (ctx == EGL_NO_CONTEXT) { fprintf(stderr, "no ctx 0x%x\n", eglGetError()); return 2; }
  eglMakeCurrent(dpy, EGL_NO_SURFACE, EGL_NO_SURFACE, ctx);
  printf("GL_RENDERER=%s\n", glGetString(GL_RENDERER));

  dump_gpu_mem("start");

  int ok = 0, bad = 0;
  unsigned stride = 0; size_t len = 0;

  if (!strcmp(mode, "same")) {
    int fd = alloc_udmabuf(W, H, &stride, &len);
    if (fd < 0) return 4;
    printf("mode=same fd=%d stride=%u len=%zu\n", fd, stride, len);
    for (int i = 0; i < iters; i++) {
      EGLImageKHR img = import_dmabuf(dpy, fd, stride, W, H);
      EGLint e = eglGetError();
      if (img == EGL_NO_IMAGE_KHR) {
        printf("iter=%d SAME-REIMPORT FAIL 0x%x%s\n", i, e, e==EGL_BAD_ALLOC?" (EGL_BAD_ALLOC)":e==EGL_BAD_PARAMETER?" (EGL_BAD_PARAMETER)":"");
        bad++;
      } else ok++;
    }
    dump_gpu_mem("same-end");
  } else if (!strcmp(mode, "cycle")) {
    for (int i = 0; i < iters; i++) {
      int fd = alloc_udmabuf(W, H, &stride, &len);
      if (fd < 0) { printf("iter=%d udmabuf alloc FAIL\n", i); bad++; continue; }
      EGLImageKHR img = import_dmabuf(dpy, fd, stride, W, H);
      EGLint e = eglGetError();
      if (img == EGL_NO_IMAGE_KHR) {
        printf("iter=%d CYCLE-FRESH IMPORT FAIL 0x%x%s\n", i, e, e==EGL_BAD_ALLOC?" (EGL_BAD_ALLOC)":"");
        bad++;
      } else {
        ok++;
        if (peglDestroyImageKHR) peglDestroyImageKHR(dpy, img);
      }
      close(fd);
    }
    dump_gpu_mem("cycle-end");
  } else {
    for (int i = 0; i < iters; i++) {
      int fd = alloc_udmabuf(W, H, &stride, &len);
      if (fd < 0) { printf("iter=%d udmabuf alloc FAIL\n", i); bad++; continue; }
      EGLImageKHR img = import_dmabuf(dpy, fd, stride, W, H);
      EGLint e = eglGetError();
      if (img == EGL_NO_IMAGE_KHR) {
        printf("iter=%d FRESH-KEEP IMPORT FAIL 0x%x%s\n", i, e, e==EGL_BAD_ALLOC?" (EGL_BAD_ALLOC)":"");
        bad++;
      } else ok++;
    }
    dump_gpu_mem("fresh-end");
  }

  printf("RESULT ok=%d bad=%d mode=%s iters=%d\n", ok, bad, mode, iters);
  return bad ? 1 : 0;
}
