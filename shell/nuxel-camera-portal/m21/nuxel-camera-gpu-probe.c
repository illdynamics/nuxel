/* SPDX-License-Identifier: MIT
 * nuxel-camera-gpu-probe — prove Mali-G76/Panfrost + EGL DMA-BUF import on the S10+.
 * Surfaceless EGL 2, one GLES2 shader, one udmabuf-backed XR24 render, one
 * readback only for the probe receipt (never in production).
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
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <sys/syscall.h>
#include <unistd.h>
#include <linux/memfd.h>
#include <linux/udmabuf.h>

#ifndef EGL_PLATFORM_SURFACELESS_MESA
#define EGL_PLATFORM_SURFACELESS_MESA 0x31DD
#endif

static int alloc_udmabuf(unsigned w, unsigned h, unsigned *pitch, size_t *size) {
    long page = sysconf(_SC_PAGESIZE);
    if (page <= 0) return -1;
    *pitch = (w * 4 + 63) & ~63u;
    *size = ((size_t)*pitch * h + page - 1) / page * page;
    int mfd = syscall(SYS_memfd_create, "nuxel-camera-gpu-probe", MFD_CLOEXEC | MFD_ALLOW_SEALING);
    if (mfd < 0) return -1;
    if (ftruncate(mfd, (off_t)*size) != 0 || fcntl(mfd, F_ADD_SEALS, F_SEAL_SHRINK | F_SEAL_GROW | F_SEAL_SEAL) != 0) {
        close(mfd); return -1;
    }
    int ud = open("/dev/udmabuf", O_RDWR | O_CLOEXEC);
    if (ud < 0) { close(mfd); return -1; }
    struct udmabuf_create req = { .memfd = (uint32_t)mfd, .flags = UDMABUF_FLAGS_CLOEXEC, .size = *size };
    int fd = ioctl(ud, UDMABUF_CREATE, &req);
    int e = errno; close(ud); close(mfd); errno = e;
    return fd;
}

int main(int argc, char **argv) {
    unsigned w = argc > 1 ? atoi(argv[1]) : 64, h = argc > 2 ? atoi(argv[2]) : 64;
    int iters = argc > 3 ? atoi(argv[3]) : 1;
    if (w < 16 || h < 16 || w > 4096 || h > 4096 || iters < 1 || iters > 100) return 2;
    PFNEGLGETPLATFORMDISPLAYEXTPROC gpd = (PFNEGLGETPLATFORMDISPLAYEXTPROC)eglGetProcAddress("eglGetPlatformDisplayEXT");
    EGLDisplay dpy = gpd ? gpd(EGL_PLATFORM_SURFACELESS_MESA, EGL_DEFAULT_DISPLAY, NULL) : EGL_NO_DISPLAY;
    if (dpy == EGL_NO_DISPLAY) { fprintf(stderr, "no surfaceless EGL display\n"); return 3; }
    EGLint maj = 0, min = 0;
    if (!eglInitialize(dpy, &maj, &min) || !eglBindAPI(EGL_OPENGL_ES_API)) {
        fprintf(stderr, "eglInitialize failed 0x%x\n", eglGetError()); return 3;
    }
    EGLConfig cfg = EGL_NO_CONFIG_KHR; EGLint ncfg = 0;
    static const EGLint cfgattrs[] = { EGL_SURFACE_TYPE, EGL_PBUFFER_BIT, EGL_RENDERABLE_TYPE, EGL_OPENGL_ES2_BIT, EGL_NONE };
    eglChooseConfig(dpy, cfgattrs, &cfg, 1, &ncfg);
    static const EGLint ctxattrs[] = { EGL_CONTEXT_CLIENT_VERSION, 2, EGL_NONE };
    EGLContext ctx = eglCreateContext(dpy, cfg, EGL_NO_CONTEXT, ctxattrs);
    if (ctx == EGL_NO_CONTEXT || !eglMakeCurrent(dpy, EGL_NO_SURFACE, EGL_NO_SURFACE, ctx)) {
        fprintf(stderr, "eglCreateContext/makeCurrent failed 0x%x\n", eglGetError()); return 4;
    }
    const char *renderer = (const char *)glGetString(GL_RENDERER);
    const char *version = (const char *)glGetString(GL_VERSION);
    printf("GL_RENDERER=%s\nGL_VERSION=%s\n", renderer ? renderer : "NULL", version ? version : "NULL");
    if (!renderer || !strstr(renderer, "Mali-G76") || !strstr(renderer, "Panfrost")) {
        fprintf(stderr, "not Mali-G76/Panfrost: %s\n", renderer ? renderer : "NULL"); return 5;
    }
    struct { unsigned pitch; size_t size; } m = {0};
    int fd = alloc_udmabuf(w, h, &m.pitch, &m.size);
    if (fd < 0) { perror("udmabuf"); return 6; }
    PFNEGLCREATEIMAGEKHRPROC create_image = (PFNEGLCREATEIMAGEKHRPROC)eglGetProcAddress("eglCreateImageKHR");
    PFNEGLDESTROYIMAGEKHRPROC destroy_image = (PFNEGLDESTROYIMAGEKHRPROC)eglGetProcAddress("eglDestroyImageKHR");
    PFNGLEGLIMAGETARGETTEXTURE2DOESPROC image_texture = (PFNGLEGLIMAGETARGETTEXTURE2DOESPROC)eglGetProcAddress("glEGLImageTargetTexture2DOES");
    if (!create_image || !destroy_image || !image_texture) { fprintf(stderr, "missing EGL image symbols\n"); return 7; }
    EGLint attrs[] = {
        EGL_WIDTH, (EGLint)w, EGL_HEIGHT, (EGLint)h,
        EGL_LINUX_DRM_FOURCC_EXT, (EGLint)DRM_FORMAT_XRGB8888,
        EGL_DMA_BUF_PLANE0_FD_EXT, fd, EGL_DMA_BUF_PLANE0_OFFSET_EXT, 0,
        EGL_DMA_BUF_PLANE0_PITCH_EXT, (EGLint)m.pitch,
        EGL_DMA_BUF_PLANE0_MODIFIER_LO_EXT, 0, EGL_DMA_BUF_PLANE0_MODIFIER_HI_EXT, 0,
        EGL_NONE
    };
    EGLImageKHR image = create_image(dpy, EGL_NO_CONTEXT, EGL_LINUX_DMA_BUF_EXT, NULL, attrs);
    if (image == EGL_NO_IMAGE_KHR) { fprintf(stderr, "EGLImage import failed 0x%x\n", eglGetError()); close(fd); return 8; }
    GLuint tex = 0, fbo = 0;
    glGenTextures(1, &tex); glBindTexture(GL_TEXTURE_2D, tex);
    image_texture(GL_TEXTURE_2D, image);
    if (glGetError() != GL_NO_ERROR) { fprintf(stderr, "glEGLImageTargetTexture2DOES failed\n"); return 9; }
    glGenFramebuffers(1, &fbo); glBindFramebuffer(GL_FRAMEBUFFER, fbo);
    glFramebufferTexture2D(GL_FRAMEBUFFER, GL_COLOR_ATTACHMENT0, GL_TEXTURE_2D, tex, 0);
    if (glCheckFramebufferStatus(GL_FRAMEBUFFER) != GL_FRAMEBUFFER_COMPLETE) { fprintf(stderr, "FBO incomplete\n"); return 10; }
    static const GLfloat verts[] = { -1,-1, 1,-1, -1,1, 1,1 };
    glViewport(0, 0, (GLsizei)w, (GLsizei)h);
    glEnableVertexAttribArray(0); glVertexAttribPointer(0, 2, GL_FLOAT, GL_FALSE, 0, verts);
    unsigned char *px = malloc((size_t)w * h * 4);
    if (!px) return 11;
    for (int i = 0; i < iters; i++) {
        glFinish();
        if (glGetError() != GL_NO_ERROR) { fprintf(stderr, "GL error iteration %d\n", i); return 12; }
        glReadPixels(0, 0, (GLsizei)w, (GLsizei)h, GL_RGBA, GL_UNSIGNED_BYTE, px);
        if (glGetError() != GL_NO_ERROR) { fprintf(stderr, "readback error iteration %d\n", i); return 13; }
        if (i == 0) {
            unsigned char *p = px;
            for (size_t k = 0; k < (size_t)w * h * 4; k += 4) { if (p[k] != 0 || p[k+1] != 0 || p[k+2] != 0 || p[k+3] != 255) {
                fprintf(stderr, "unexpected initial pixel %u,%u,%u,%u\n", p[k], p[k+1], p[k+2], p[k+3]); return 14; } }
        }
    }
    printf("PASS backend=panfrost-kbase dmabuf=import gl_finish=ok pixels=%ux%u iterations=%d pitch=%u\n", w, h, iters, m.pitch);
    free(px); glDeleteFramebuffers(1, &fbo); glDeleteTextures(1, &tex); destroy_image(dpy, image);
    close(fd); eglMakeCurrent(dpy, EGL_NO_SURFACE, EGL_NO_SURFACE, EGL_NO_CONTEXT);
    eglDestroyContext(dpy, ctx); eglTerminate(dpy); eglReleaseThread();
    return 0;
}
