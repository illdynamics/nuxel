#include <EGL/egl.h>
#include <stdio.h>
#include <string.h>
int main(){
  EGLDisplay d = eglGetDisplay(EGL_DEFAULT_DISPLAY);
  EGLint maj,min; eglInitialize(d,&maj,&min);
  const char* client = eglQueryString(d,EGL_EXTENSIONS);
  const char* egl = eglQueryString(EGL_NO_DISPLAY,EGL_EXTENSIONS);
  printf("EGL client ext dma_buf_import=%d export=%d surfaceless=%d\n",
    client&&strstr(client,"EGL_EXT_image_dma_buf_import")!=0,
    client&&strstr(client,"EGL_MESA_image_dma_buf_export")!=0,
    client&&strstr(client,"EGL_MESA_platform_surfaceless")!=0);
  printf("EGL_NODISPLAY ext device_query=%d device_kbase=%d\n",
    egl&&strstr(egl,"EGL_EXT_device_query")!=0,
    egl&&strstr(egl,"EGL_EXT_device_drm")!=0);
  printf("vendor=%s\n", eglQueryString(d,EGL_VENDOR));
  printf("version=%d.%d\n", maj,min);
  return 0;
}
