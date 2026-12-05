/* PERF18D diagnostic: GPU render target + texture sampling + pixel verification.
 * CPU readback exists ONLY in this diagnostic, never in the presenter.
 * Usage: nuxel-dmabuf-render-stress [cycle|fresh] [iterations] [width] [height]
 */
#define _GNU_SOURCE
#include <EGL/egl.h>
#include <EGL/eglext.h>
#include <GLES2/gl2.h>
#include <GLES2/gl2ext.h>
#include <dirent.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "../dmabuf-alloc.h"

#define POOL 3
#define XR24 0x34325258u
struct target { int fd; unsigned pitch; size_t size; EGLImageKHR image; GLuint texture, fbo; };
static EGLDisplay display;
static PFNEGLCREATEIMAGEKHRPROC create_image;
static PFNEGLDESTROYIMAGEKHRPROC destroy_image;
static PFNGLEGLIMAGETARGETTEXTURE2DOESPROC image_texture;
static PFNEGLCREATESYNCKHRPROC create_sync;
static PFNEGLCLIENTWAITSYNCKHRPROC wait_sync;
static PFNEGLDESTROYSYNCKHRPROC destroy_sync;
static unsigned allocations, imports;

static void fail(const char *what) {
  fprintf(stderr, "FAIL %s EGL=0x%x GL=0x%x errno=%d\n", what, eglGetError(), glGetError(), errno);
  exit(1);
}
static void check_gl(const char *what) { if (glGetError() != GL_NO_ERROR) fail(what); }
static int fd_count(void) {
  DIR *d = opendir("/proc/self/fd");
  if (!d) return -1;
  int count = 0; struct dirent *e;
  while ((e = readdir(d))) if (e->d_name[0] != '.') count++;
  closedir(d); return count;
}
static void memory(const char *phase) {
  printf("MEM phase=%s fds=%d allocations=%u imports=%u\n", phase, fd_count(), allocations, imports);
  FILE *f = fopen("/sys/kernel/debug/mali/gpu_memory", "r");
  if (f) { char line[256]; while (fgets(line, sizeof line, f)) fputs(line, stdout); fclose(f); }
}
static GLuint shader(GLenum type, const char *source) {
  GLuint s = glCreateShader(type);
  glShaderSource(s, 1, &source, NULL); glCompileShader(s);
  GLint ok; glGetShaderiv(s, GL_COMPILE_STATUS, &ok);
  if (!ok) { char log[2048]; glGetShaderInfoLog(s, sizeof log, NULL, log); fprintf(stderr, "%s\n", log); fail("shader compile"); }
  return s;
}
static GLuint program(const char *fragment) {
  GLuint v = shader(GL_VERTEX_SHADER,
    "attribute vec2 pos; varying highp vec2 uv; void main(){uv=(pos+1.0)*0.5;gl_Position=vec4(pos,0.0,1.0);}");
  GLuint f = shader(GL_FRAGMENT_SHADER, fragment), p = glCreateProgram();
  glAttachShader(p, v); glAttachShader(p, f); glBindAttribLocation(p, 0, "pos"); glLinkProgram(p);
  GLint ok; glGetProgramiv(p, GL_LINK_STATUS, &ok);
  if (!ok) { char log[2048]; glGetProgramInfoLog(p, sizeof log, NULL, log); fprintf(stderr, "%s\n", log); fail("program link"); }
  glDeleteShader(v); glDeleteShader(f); return p;
}
static void draw(GLuint p) {
  static const GLfloat vertices[] = {-1,-1, 1,-1, -1,1, 1,1};
  glUseProgram(p); glEnableVertexAttribArray(0);
  glVertexAttribPointer(0, 2, GL_FLOAT, GL_FALSE, 0, vertices);
  glDrawArrays(GL_TRIANGLE_STRIP, 0, 4); check_gl("draw");
}
static void texture_parameters(void) {
  glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_NEAREST);
  glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_NEAREST);
  glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_CLAMP_TO_EDGE);
  glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_CLAMP_TO_EDGE);
}
static void target_create(struct target *t, unsigned width, unsigned height) {
  t->fd = nuxel_dmabuf_alloc(width, height, &t->pitch, &t->size);
  if (t->fd < 0) fail("udmabuf allocation");
  allocations++;
  EGLint attrs[] = { EGL_WIDTH, width, EGL_HEIGHT, height, EGL_LINUX_DRM_FOURCC_EXT, XR24,
    EGL_DMA_BUF_PLANE0_FD_EXT, t->fd, EGL_DMA_BUF_PLANE0_OFFSET_EXT, 0,
    EGL_DMA_BUF_PLANE0_PITCH_EXT, t->pitch,
    EGL_DMA_BUF_PLANE0_MODIFIER_LO_EXT, 0, EGL_DMA_BUF_PLANE0_MODIFIER_HI_EXT, 0, EGL_NONE };
  t->image = create_image(display, EGL_NO_CONTEXT, EGL_LINUX_DMA_BUF_EXT, NULL, attrs);
  if (t->image == EGL_NO_IMAGE_KHR) fail("EGLImage import");
  imports++;
  glGenTextures(1, &t->texture); glBindTexture(GL_TEXTURE_2D, t->texture);
  image_texture(GL_TEXTURE_2D, t->image); check_gl("import texture"); texture_parameters();
  glGenFramebuffers(1, &t->fbo); glBindFramebuffer(GL_FRAMEBUFFER, t->fbo);
  glFramebufferTexture2D(GL_FRAMEBUFFER, GL_COLOR_ATTACHMENT0, GL_TEXTURE_2D, t->texture, 0);
  if (glCheckFramebufferStatus(GL_FRAMEBUFFER) != GL_FRAMEBUFFER_COMPLETE) fail("imported framebuffer incomplete");
}
static void target_destroy(struct target *t) {
  glDeleteFramebuffers(1, &t->fbo); glDeleteTextures(1, &t->texture);
  if (!destroy_image(display, t->image)) fail("destroy image");
  close(t->fd); *t = (struct target){ .fd = -1 };
}
static void producer_wait(void) {
  EGLSyncKHR sync = create_sync(display, EGL_SYNC_FENCE_KHR, NULL);
  if (sync == EGL_NO_SYNC_KHR) fail("create producer fence");
  EGLint status = wait_sync(display, sync, EGL_SYNC_FLUSH_COMMANDS_BIT_KHR, 200000000);
  destroy_sync(display, sync);
  if (status != EGL_CONDITION_SATISFIED_KHR) fail("producer fence timeout/error");
}
int main(int argc, char **argv) {
  const char *mode = argc > 1 ? argv[1] : "cycle";
  int iterations = argc > 2 ? atoi(argv[2]) : 100;
  unsigned w = argc > 3 ? atoi(argv[3]) : 720, h = argc > 4 ? atoi(argv[4]) : 1520;
  if ((strcmp(mode,"cycle") && strcmp(mode,"fresh")) || iterations < 1 || iterations > 100000 ||
      w < 16 || h < 16 || w > 4096 || h > 4096) { fprintf(stderr,"invalid arguments\n"); return 2; }
  setvbuf(stdout, NULL, _IOLBF, 0);
#define PROC(var, type, name) var = (type)eglGetProcAddress(name); if (!var) fail(name)
  PROC(create_image, PFNEGLCREATEIMAGEKHRPROC, "eglCreateImageKHR");
  PROC(destroy_image, PFNEGLDESTROYIMAGEKHRPROC, "eglDestroyImageKHR");
  PROC(image_texture, PFNGLEGLIMAGETARGETTEXTURE2DOESPROC, "glEGLImageTargetTexture2DOES");
  PROC(create_sync, PFNEGLCREATESYNCKHRPROC, "eglCreateSyncKHR");
  PROC(wait_sync, PFNEGLCLIENTWAITSYNCKHRPROC, "eglClientWaitSyncKHR");
  PROC(destroy_sync, PFNEGLDESTROYSYNCKHRPROC, "eglDestroySyncKHR");
  PFNEGLGETPLATFORMDISPLAYEXTPROC get_display;
  PROC(get_display, PFNEGLGETPLATFORMDISPLAYEXTPROC, "eglGetPlatformDisplayEXT");
  display = get_display(EGL_PLATFORM_SURFACELESS_MESA, EGL_DEFAULT_DISPLAY, NULL);
  if (display == EGL_NO_DISPLAY) fail("create display");
  EGLint major, minor;
  if (!eglInitialize(display, &major, &minor) || !eglBindAPI(EGL_OPENGL_ES_API)) fail("initialize EGL");
  EGLint cfgattrs[] = { EGL_SURFACE_TYPE, EGL_PBUFFER_BIT, EGL_RENDERABLE_TYPE, EGL_OPENGL_ES2_BIT, EGL_NONE };
  EGLConfig cfg; EGLint n;
  if (!eglChooseConfig(display, cfgattrs, &cfg, 1, &n) || n != 1) fail("choose config");
  EGLint ctxattrs[] = { EGL_CONTEXT_CLIENT_VERSION, 2, EGL_NONE };
  EGLContext ctx = eglCreateContext(display, cfg, EGL_NO_CONTEXT, ctxattrs);
  if (ctx == EGL_NO_CONTEXT) fail("create context");
  if (!eglMakeCurrent(display, EGL_NO_SURFACE, EGL_NO_SURFACE, ctx)) fail("make current");
  const char *renderer = (const char *)glGetString(GL_RENDERER);
  printf("GL_RENDERER=%s EGL=%d.%d\n", renderer ? renderer : "NULL", major, minor);
  if (!renderer || !strstr(renderer,"Mali-G76") || !strstr(renderer,"Panfrost")) fail("hardware renderer identity");
  const char *extensions = eglQueryString(display, EGL_EXTENSIONS);
  if (!extensions || !strstr(extensions, "EGL_KHR_fence_sync")) fail("producer synchronization unavailable");
  GLuint pattern = program("precision highp float;varying highp vec2 uv;uniform float phase;uniform float width;uniform float height;"
    "void main(){vec2 p=floor(uv*vec2(width,height));gl_FragColor=vec4(mod(floor(p.x/8.0)+phase,2.0),"
    "mod(floor(p.y/8.0),2.0),step(width*0.5,p.x),1.0);}");
  GLuint sample = program("precision highp float;varying highp vec2 uv;uniform sampler2D image;"
    "void main(){gl_FragColor=texture2D(image,uv);}");
  glDisable(GL_DITHER); glViewport(0, 0, w, h);
  GLuint out_texture, out_fbo;
  glGenTextures(1, &out_texture); glBindTexture(GL_TEXTURE_2D, out_texture);
  glTexImage2D(GL_TEXTURE_2D,0,GL_RGBA,w,h,0,GL_RGBA,GL_UNSIGNED_BYTE,NULL); texture_parameters();
  glGenFramebuffers(1, &out_fbo); glBindFramebuffer(GL_FRAMEBUFFER, out_fbo);
  glFramebufferTexture2D(GL_FRAMEBUFFER, GL_COLOR_ATTACHMENT0, GL_TEXTURE_2D, out_texture, 0);
  if (glCheckFramebufferStatus(GL_FRAMEBUFFER) != GL_FRAMEBUFFER_COMPLETE) fail("sample framebuffer incomplete");
  unsigned char *pixels = malloc((size_t)w*h*4);
  if (!pixels) fail("verification memory");
  struct target targets[POOL] = {0};
  bool persistent = !strcmp(mode,"cycle");
  if (persistent) for (int i=0;i<POOL;i++) target_create(&targets[i],w,h);
  memory("start"); int baseline_fds = -1;
  for (int i=0;i<iterations;i++) {
    struct target *t = &targets[i % POOL];
    if (!persistent) target_create(t,w,h);
    glBindFramebuffer(GL_FRAMEBUFFER,t->fbo); glUseProgram(pattern);
    glUniform1f(glGetUniformLocation(pattern,"phase"),i%2);
    glUniform1f(glGetUniformLocation(pattern,"width"),w);
    glUniform1f(glGetUniformLocation(pattern,"height"),h); draw(pattern);
    /* Real imported-buffer sampling into a separate render target. */
    glBindFramebuffer(GL_FRAMEBUFFER,out_fbo); glActiveTexture(GL_TEXTURE0);
    glBindTexture(GL_TEXTURE_2D,t->texture); glUseProgram(sample);
    glUniform1i(glGetUniformLocation(sample,"image"),0); draw(sample); producer_wait();
    glReadPixels(0,0,w,h,GL_RGBA,GL_UNSIGNED_BYTE,pixels); check_gl("readback");
    for (unsigned y=0;y<h;y++) for (unsigned x=0;x<w;x++) {
      unsigned char *p = pixels+((size_t)y*w+x)*4;
      if (p[0] != ((x/8+i%2)%2)*255 || p[1] != ((y/8)%2)*255 ||
          p[2] != (x*2 >= w)*255 || p[3] != 255) {
        fprintf(stderr,"pixel mismatch iteration=%d x=%u y=%u rgba=%u,%u,%u,%u\n",i,x,y,p[0],p[1],p[2],p[3]); fail("pixel verification");
      }
    }
    if (!persistent) target_destroy(t);
    if (i == 9) baseline_fds = fd_count();
    if (i > 9 && fd_count() != baseline_fds) fail("FD count changed after warmup");
    if (i%50 == 0) memory("running");
  }
  memory("end");
  if (persistent) for (int i=0;i<POOL;i++) target_destroy(&targets[i]);
  free(pixels); glDeleteTextures(1,&out_texture); glDeleteFramebuffers(1,&out_fbo);
  glDeleteProgram(pattern); glDeleteProgram(sample); check_gl("cleanup");
  eglMakeCurrent(display,EGL_NO_SURFACE,EGL_NO_SURFACE,EGL_NO_CONTEXT);
  eglDestroyContext(display,ctx); eglTerminate(display); eglReleaseThread();
  printf("RESULT ok=%d bad=0 mode=%s allocations=%u imports=%u reuse=%u fds=%d\n",
    iterations, mode, allocations, imports, persistent && iterations>POOL ? iterations-POOL:0,fd_count());
  return 0;
}
