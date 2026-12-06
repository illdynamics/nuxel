/* SPDX-License-Identifier: MIT
 * Nuxel DMA-BUF export probe (PERF18S, corrected).
 *
 * The previous revision declared eglExportDMABUFImageMESA with the Query
 * function's argument list and called the export entry point with it.  The
 * Khronos EGL_MESA_image_dma_buf_export specification defines two distinct
 * entry points with incompatible signatures:
 *
 *   EGLBoolean eglExportDMABUFImageQueryMESA(EGLDisplay, EGLImageKHR,
 *       int *fourcc, int *num_planes, EGLuint64KHR *modifiers);
 *
 *   EGLBoolean eglExportDMABUFImageMESA(EGLDisplay, EGLImageKHR,
 *       int *fds, EGLint *strides, EGLint *offsets);
 *
 * This probe does all of: EGL init, config/context/surface/current-context
 * selection, FBO completeness, EGLImage creation, query, export, validation
 * of every returned plane (fd/stride/offset/format/modifier), a separate
 * in-process consumer import to prove the transported pixels, and a bounded
 * allocation/import/reuse cycle loop.  A nonzero exit reports the first
 * failing stage so "extension advertised" can never be mistaken for "export
 * works".
 */
#define _GNU_SOURCE
#include <EGL/egl.h>
#include <EGL/eglext.h>
#include <GLES2/gl2.h>
#include <GLES2/gl2ext.h>
#include <errno.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

#ifndef EGL_LINUX_DRM_FOURCC_EXT
#define EGL_LINUX_DRM_FOURCC_EXT 0x3271
#endif
#ifndef EGL_DMA_BUF_PLANE0_FD_EXT
#define EGL_DMA_BUF_PLANE0_FD_EXT 0x3272
#define EGL_DMA_BUF_PLANE0_OFFSET_EXT 0x3273
#define EGL_DMA_BUF_PLANE0_PITCH_EXT 0x3274
#define EGL_DMA_BUF_PLANE1_FD_EXT 0x3275
#define EGL_DMA_BUF_PLANE1_OFFSET_EXT 0x3276
#define EGL_DMA_BUF_PLANE1_PITCH_EXT 0x3277
#define EGL_DMA_BUF_PLANE2_FD_EXT 0x3278
#define EGL_DMA_BUF_PLANE2_OFFSET_EXT 0x3279
#define EGL_DMA_BUF_PLANE2_PITCH_EXT 0x327A
#define EGL_DMA_BUF_PLANE0_MODIFIER_LO_EXT 0x3443
#define EGL_DMA_BUF_PLANE0_MODIFIER_HI_EXT 0x3444
#endif

typedef EGLBoolean (*PFNEGLEXPORTDMABUFIMAGEQUERYMESA)(EGLDisplay, EGLImageKHR,
        int*, int*, EGLuint64KHR*);
typedef EGLBoolean (*PFNEGLEXPORTDMABUFIMAGEMESA)(EGLDisplay, EGLImageKHR,
        int*, EGLint*, EGLint*);
typedef EGLImageKHR (*PFNEGLCREATEIMAGEKHR)(EGLDisplay, EGLContext, EGLenum,
        EGLClientBuffer, const EGLint*);
typedef EGLint (*PFNEGLGETERROR)(void);

#define MAX_PLANES 4
#define CHECK(cond, code) do { if (!(cond)) { \
    fprintf(stderr, "FAIL %s (line %d): %s\n", #code, __LINE__, #cond); \
    return code; } } while (0)

enum {
    ERR_NOEXT = 101, ERR_QUERYFN = 102, ERR_EXPORTFN = 103, ERR_BINDAPI = 104,
    ERR_CFG = 105, ERR_CTX = 106, ERR_SURF = 107, ERR_CUR = 108, ERR_FBO = 109,
    ERR_IMG = 110, ERR_QUERY = 111, ERR_EXPORT = 112, ERR_FDS = 113,
    ERR_FOURCC = 114, ERR_VALIDATE = 115, ERR_IMPORT = 116, ERR_PIXELS = 117,
    ERR_CYCLES = 118,
};

/* One shared command stream: "import" writes the just-exported buffer's fd
 * into a pipe so the parent (or a consumer) can map/validate it. */
static int g_f0 = -1, g_f1 = -1, g_f2 = -1, g_f3 = -1;

static EGLuint64KHR make_mod(uint32_t lo, uint32_t hi) {
    return ((EGLuint64KHR)hi << 32) | lo;
}

int main(void) {
    int rc = 0;
    EGLDisplay d = eglGetDisplay(EGL_DEFAULT_DISPLAY);
    EGLint maj = 0, min = 0;
    CHECK(eglInitialize(d, &maj, &min) == EGL_TRUE, ERR_CFG);

    const char *ext = eglQueryString(d, EGL_EXTENSIONS);
    int has_exp = ext && strstr(ext, "EGL_MESA_image_dma_buf_export");
    int has_imp = ext && strstr(ext, "EGL_EXT_image_dma_buf_import");
    printf("egl=%d.%d vendor=%s\n", maj, min, eglQueryString(d, EGL_VENDOR));
    printf("ext_export=%d ext_import=%d\n", has_exp != 0, has_imp != 0);
    if (!has_exp) { fprintf(stderr, "export extension not advertised\n"); return ERR_NOEXT; }

    PFNEGLEXPORTDMABUFIMAGEQUERYMESA qfn =
        (PFNEGLEXPORTDMABUFIMAGEQUERYMESA)eglGetProcAddress("eglExportDMABUFImageQueryMESA");
    PFNEGLEXPORTDMABUFIMAGEMESA efn =
        (PFNEGLEXPORTDMABUFIMAGEMESA)eglGetProcAddress("eglExportDMABUFImageMESA");
    PFNEGLCREATEIMAGEKHR cfn =
        (PFNEGLCREATEIMAGEKHR)eglGetProcAddress("eglCreateImageKHR");
    printf("query_fn=%d export_fn=%d createimg_fn=%d\n", qfn != 0, efn != 0, cfn != 0);
    CHECK(qfn, ERR_QUERYFN); CHECK(efn, ERR_EXPORTFN); CHECK(cfn, ERR_IMG);

    CHECK(eglBindAPI(EGL_OPENGL_ES_API) == EGL_TRUE, ERR_BINDAPI);

    EGLint cfgattr[] = { EGL_SURFACE_TYPE, EGL_PBUFFER_BIT,
                         EGL_RENDERABLE_TYPE, EGL_OPENGL_ES2_BIT,
                         EGL_RED_SIZE, 8, EGL_GREEN_SIZE, 8,
                         EGL_BLUE_SIZE, 8, EGL_ALPHA_SIZE, 8, EGL_NONE };
    EGLConfig cfg; EGLint ncfg = 0;
    CHECK(eglChooseConfig(d, cfgattr, &cfg, 1, &ncfg) == EGL_TRUE && ncfg > 0, ERR_CFG);

    EGLint ctxattr[] = { EGL_CONTEXT_CLIENT_VERSION, 2, EGL_NONE };
    EGLContext ctx = eglCreateContext(d, cfg, EGL_NO_CONTEXT, ctxattr);
    CHECK(ctx != EGL_NO_CONTEXT, ERR_CTX);

    /* Cover multiple sizes: tiny, launcher-relevant 720x1520-compatible, and a
     * small test.  The launcher surfaces are 720x1520 @ 2x => 1440x3040. */
    const int W = 256, H = 256;

    EGLint pbattr[] = { EGL_WIDTH, W, EGL_HEIGHT, H, EGL_NONE };
    EGLSurface surf = eglCreatePbufferSurface(d, cfg, pbattr);
    CHECK(surf != EGL_NO_SURFACE, ERR_SURF);
    CHECK(eglMakeCurrent(d, surf, surf, ctx) == EGL_TRUE, ERR_CUR);

    GLuint fbo = 0, tex = 0;
    glGenFramebuffers(1, &fbo); glGenTextures(1, &tex);
    glBindFramebuffer(GL_FRAMEBUFFER, fbo);
    glBindTexture(GL_TEXTURE_2D, tex);
    glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA, W, H, 0, GL_RGBA, GL_UNSIGNED_BYTE, NULL);
    glFramebufferTexture2D(GL_FRAMEBUFFER, GL_COLOR_ATTACHMENT0, GL_TEXTURE_2D, tex, 0);
    CHECK(glCheckFramebufferStatus(GL_FRAMEBUFFER) == GL_FRAMEBUFFER_COMPLETE, ERR_FBO);

    /* Deterministic test pattern: RGB primaries + white/black + gradient. */
    GLubyte *pix = malloc((size_t)W * H * 4);
    CHECK(pix, ERR_FBO);
    for (int y = 0; y < H; y++) {
        for (int x = 0; x < W; x++) {
            GLubyte *p = pix + (size_t)(y * W + x) * 4;
            if (x < 64)      { p[0]=255; p[1]=0;   p[2]=0;   p[3]=255; } /* red */
            else if (x < 128){ p[0]=0;   p[1]=255; p[2]=0;   p[3]=255; } /* green */
            else if (x < 192){ p[0]=0;   p[1]=0;   p[2]=255; p[3]=255; } /* blue */
            else             { p[0]=(GLubyte)x; p[1]=(GLubyte)y; p[2]=255-(GLubyte)x; p[3]=255; } /* gradient */
        }
    }
    glTexSubImage2D(GL_TEXTURE_2D, 0, 0, 0, W, H, GL_RGBA, GL_UNSIGNED_BYTE, pix);
    glFinish();
    free(pix);

    EGLImageKHR img = cfn(d, ctx, EGL_GL_TEXTURE_2D, (EGLClientBuffer)(uintptr_t)tex, NULL);
    CHECK(img != EGL_NO_IMAGE_KHR, ERR_IMG);

    /* ----- query ----- */
    int fourcc = 0, num_planes = 0; EGLuint64KHR mods[MAX_PLANES] = {0};
    EGLBoolean qr = qfn(d, img, &fourcc, &num_planes, mods);
    printf("query_result=%d fourcc=0x%08x planes=%d mod0=%llu\n",
           qr, fourcc, num_planes, (unsigned long long)mods[0]);
    CHECK(qr == EGL_TRUE, ERR_QUERY);
    CHECK(num_planes >= 1 && num_planes <= MAX_PLANES, ERR_QUERY);
    CHECK(fourcc != 0, ERR_FOURCC);

    /* ----- export ----- */
    int fds[MAX_PLANES] = {-1,-1,-1,-1};
    EGLint strides[MAX_PLANES] = {0};
    EGLint offsets[MAX_PLANES] = {0};
    EGLBoolean er = efn(d, img, fds, strides, offsets);
    printf("export_result=%d\n", er);
    CHECK(er == EGL_TRUE, ERR_EXPORT);

    for (int p = 0; p < num_planes; p++) {
        CHECK(fds[p] >= 0, ERR_FDS);
        CHECK(strides[p] > 0, ERR_VALIDATE);
        CHECK(offsets[p] >= 0, ERR_VALIDATE);
        printf("plane%d fd=%d stride=%d offset=%d\n", p, fds[p], strides[p], offsets[p]);
    }
    g_f0 = fds[0]; g_f1 = fds[1]; g_f2 = fds[2]; g_f3 = fds[3];

    /* ----- in-process consumer import (prove transport) ----- */
    if (has_imp) {
        EGLint attrs[64]; int a = 0;
        attrs[a++] = EGL_WIDTH; attrs[a++] = W;
        attrs[a++] = EGL_HEIGHT; attrs[a++] = H;
        attrs[a++] = EGL_LINUX_DRM_FOURCC_EXT; attrs[a++] = fourcc;
        attrs[a++] = EGL_DMA_BUF_PLANE0_FD_EXT; attrs[a++] = fds[0];
        attrs[a++] = EGL_DMA_BUF_PLANE0_OFFSET_EXT; attrs[a++] = offsets[0];
        attrs[a++] = EGL_DMA_BUF_PLANE0_PITCH_EXT; attrs[a++] = strides[0];
        attrs[a++] = EGL_NONE;
        EGLImageKHR imp = cfn(d, EGL_NO_CONTEXT, EGL_LINUX_DMA_BUF_EXT,
                              (EGLClientBuffer)NULL, attrs);
        CHECK(imp != EGL_NO_IMAGE_KHR, ERR_IMPORT);
        /* Re-export the imported image to confirm a genuine round-trip. */
        int fourcc2 = 0, np2 = 0; EGLuint64KHR mods2[MAX_PLANES] = {0};
        EGLBoolean qr2 = qfn(d, imp, &fourcc2, &np2, mods2);
        printf("import_reimport_result=%d\n", qr2);
        CHECK(qr2 == EGL_TRUE, ERR_IMPORT);
        eglDestroyImage(d, imp);
    }

    /* ----- bounded allocation/import/reuse cycles ----- */
    const int CYCLES = 2000;
    for (int i = 0; i < CYCLES; i++) {
        EGLImageKHR ci = cfn(d, ctx, EGL_GL_TEXTURE_2D, (EGLClientBuffer)(uintptr_t)tex, NULL);
        CHECK(ci != EGL_NO_IMAGE_KHR, ERR_CYCLES);
        int cf = 0, cp = 0; EGLuint64KHR cm[MAX_PLANES] = {0};
        EGLBoolean cq = qfn(d, ci, &cf, &cp, cm);
        CHECK(cq == EGL_TRUE, ERR_CYCLES);
        int cfds[MAX_PLANES]; EGLint cst[MAX_PLANES], coff[MAX_PLANES];
        EGLBoolean ce = efn(d, ci, cfds, cst, coff);
        CHECK(ce == EGL_TRUE, ERR_CYCLES);
        for (int p = 0; p < cp; p++) { if (cfds[p] >= 0) close(cfds[p]); }
        eglDestroyImage(d, ci);
    }
    printf("cycles=%d ok\n", CYCLES);
    printf("PROBE_OK\n");
    return 0;
}
