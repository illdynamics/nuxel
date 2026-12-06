#include <EGL/egl.h>
#include <EGL/eglext.h>
#include <GLES2/gl2.h>
#include <GLES2/gl2ext.h>
#include <stdio.h>
#include <string.h>
#define EGL_GL_TEXTURE_2D 0x30B1
typedef EGLBoolean (*PFNEGLEXPORTDMABUFIMAGEMESA)(EGLDisplay, EGLImageKHR, int*, int*, uint64_t*);
typedef EGLImageKHR (*PFNEGLCREATEIMAGEKHR)(EGLDisplay, EGLContext, EGLenum, EGLClientBuffer, const EGLint*);
static PFNEGLEXPORTDMABUFIMAGEMESA pfnExport = 0;
int main(){
  EGLDisplay d = eglGetDisplay(EGL_DEFAULT_DISPLAY);
  EGLint m,M; eglInitialize(d,&m,&M);
  const char* ext = eglQueryString(d, EGL_EXTENSIONS);
  int hasExport = ext && strstr(ext,"EGL_MESA_image_dma_buf_export")!=0;
  printf("has_export_ext=%d\n", hasExport);
  if(!hasExport){ return 1; }
  pfnExport = (PFNEGLEXPORTDMABUFIMAGEMESA)eglGetProcAddress("eglExportDMABUFImageMESA");
  printf("export_fn_present=%d\n", pfnExport!=0);
  if(!pfnExport){ return 2; }
  eglBindAPI(EGL_OPENGL_ES_API);
  EGLint cfgattr[] = { EGL_SURFACE_TYPE, EGL_PBUFFER_BIT, EGL_RENDERABLE_TYPE, EGL_OPENGL_ES2_BIT, EGL_RED_SIZE,8, EGL_NONE };
  EGLConfig cfg; EGLint ncfg; eglChooseConfig(d,cfgattr,&cfg,1,&ncfg);
  EGLint ctxattr[] = { EGL_CONTEXT_CLIENT_VERSION, 2, EGL_NONE };
  EGLContext ctx = eglCreateContext(d,cfg,EGL_NO_CONTEXT,ctxattr);
  EGLint pbattr[] = { EGL_WIDTH,256,EGL_HEIGHT,256,EGL_NONE };
  EGLSurface s = eglCreatePbufferSurface(d,cfg,pbattr);
  eglMakeCurrent(d,s,s,ctx);
  GLuint fbo,tex; glGenFramebuffers(1,&fbo); glBindFramebuffer(GL_FRAMEBUFFER,fbo);
  glGenTextures(1,&tex); glBindTexture(GL_TEXTURE_2D,tex);
  glTexImage2D(GL_TEXTURE_2D,0,GL_RGBA,256,256,0,GL_RGBA,GL_UNSIGNED_BYTE,NULL);
  glFramebufferTexture2D(GL_FRAMEBUFFER,GL_COLOR_ATTACHMENT0,GL_TEXTURE_2D,tex,0);
  glClearColor(0.5,0.25,0.75,1.0); glClear(GL_COLOR_BUFFER_BIT); glFinish();
  PFNEGLCREATEIMAGEKHR pfnCreate = (PFNEGLCREATEIMAGEKHR)eglGetProcAddress("eglCreateImageKHR");
  EGLImageKHR img = pfnCreate(d, ctx, EGL_GL_TEXTURE_2D, (EGLClientBuffer)(unsigned long)tex, NULL);
  int fourcc=0, num_planes=0; uint64_t modifier=0;
  EGLBoolean r = pfnExport(d, img, &fourcc, &num_planes, &modifier);
  printf("export_result=%d fourcc=0x%x planes=%d modifier=%d\n", r, fourcc, num_planes, modifier);
  return r==EGL_TRUE?0:5;
}
