/* SPDX-License-Identifier: LGPL-2.1-or-later
 * nuxelisp — native calibrated GRBG10 -> NV12 hardened ISP core.
 *
 * Plain C ABI so the camera provider runs the demosaic in-process against the
 * V4L2 mmap ring with zero per-frame 6 MB pixel copies.  Integer linearization
 * (LUT built once) + integer BT.601 limited-range; no FP in the per-pixel loop.
 *
 *   typedef struct NuxelIsp NuxelIsp;
 *   NuxelIsp *nuxel_isp_new(int black, int white, double rg, double gg,
 *                           double bg);     // NULL on bad args
 *   int nuxel_isp_demosaic(NuxelIsp *isp, const void *raw, int stride,
 *                          void *nv12_out, int w, int h);  // 0 ok
 *   void nuxel_isp_free(NuxelIsp *isp);
 *   void nuxel_isp_set_cal(NuxelIsp *isp, int black, int white,
 *                          double rg, double gg, double bg); // rebuild LUTs
 */
#include <stdint.h>
#include <stddef.h>
#include <stdlib.h>
#include "nuxel-tone-curve.h"

typedef struct NuxelIsp {
    uint8_t lr[1024], lg[1024], lb[1024];
} NuxelIsp;

static uint8_t c8i(int x) { return x <= 0 ? 0 : (x >= 255 ? 255 : (uint8_t)x); }
static uint16_t r16le(const uint8_t *p) { return (uint16_t)(p[0] | ((uint16_t)p[1] << 8)); }

#define YR 66
#define YG 129
#define YB 25
#define UR (-38)
#define UG (-74)
#define UB 112
#define VR 112
#define VG (-94)
#define VB (-18)

void nuxel_isp_set_cal(NuxelIsp *isp, int black, int white,
                       double red_gain, double green_gain, double blue_gain) {
    if (!isp) return;
    if (black < 0) black = 0; if (black > 1023) black = 1023;
    if (white <= black) white = black + 1; if (white > 1023) white = 1023;
    int range = white - black;
    int64_t rg = (int64_t)(red_gain   * 65536.0 + (red_gain   >= 0 ? 0.5 : -0.5));
    int64_t gg = (int64_t)(green_gain * 65536.0 + (green_gain >= 0 ? 0.5 : -0.5));
    int64_t bg = (int64_t)(blue_gain  * 65536.0 + (blue_gain  >= 0 ? 0.5 : -0.5));
    for (int v = 0; v < 1024; v++) {
        int d = v - black;
        int r = c8i(d <= 0 ? 0 : (int)((d * rg) / (range * 256)));
        int g = c8i(d <= 0 ? 0 : (int)((d * gg) / (range * 256)));
        int b = c8i(d <= 0 ? 0 : (int)((d * bg) / (range * 256)));
        /* Same gamma-2.2 display curve as the live engine. */
        isp->lr[v] = nuxel_tone_curve[r];
        isp->lg[v] = nuxel_tone_curve[g];
        isp->lb[v] = nuxel_tone_curve[b];
    }
}

NuxelIsp *nuxel_isp_new(int black, int white, double rg, double gg, double bg) {
    NuxelIsp *isp = (NuxelIsp *)calloc(1, sizeof(NuxelIsp));
    if (!isp) return NULL;
    nuxel_isp_set_cal(isp, black, white, rg, gg, bg);
    return isp;
}

void nuxel_isp_free(NuxelIsp *isp) { if (isp) free(isp); }

int nuxel_isp_demosaic(NuxelIsp *isp, const void *raw, int stride,
                       void *nv12_out, int w, int h) {
    if (!isp || !raw || !nv12_out || w < 2 || h < 2 || w > 8192 || h > 8192
        || stride < w * 2)
        return -22;
    const uint8_t *src = (const uint8_t *)raw;
    uint8_t *dst = (uint8_t *)nv12_out;
    const uint8_t *lr = isp->lr, *lg = isp->lg, *lb = isp->lb;
    uint8_t *yplane = dst;
    uint8_t *uv = dst + (size_t)w * h;
    for (int y = 0; y < h; y++) {
        int y0 = y ? y - 1 : y, y1 = y + 1 < h ? y + 1 : y;
        const uint8_t *row  = src + (size_t)y  * stride;
        const uint8_t *row0 = src + (size_t)y0 * stride;
        const uint8_t *row1 = src + (size_t)y1 * stride;
        uint8_t *ydst = yplane + (size_t)y * w;
        uint8_t *uvdst = uv + (size_t)(y / 2) * w;
        for (int x = 0; x < w; x++) {
            int x0 = x ? x - 1 : x, x1 = x + 1 < w ? x + 1 : x;
            uint16_t c = r16le(row + x * 2);
            int rr, gv, bb;
            if (!(y & 1) && !(x & 1)) {
                gv = lg[c]; rr = lr[r16le(row + x1 * 2)]; bb = lb[r16le(row1 + x * 2)];
            } else if (!(y & 1) && (x & 1)) {
                rr = lr[c];
                int gavg = (r16le(row + x0 * 2) + r16le(row + x1 * 2) +
                            r16le(row0 + x * 2) + r16le(row1 + x * 2) + 2) >> 2;
                gv = lg[gavg]; bb = lb[r16le(row1 + x0 * 2)];
            } else if ((y & 1) && !(x & 1)) {
                bb = lb[c];
                int gavg = (r16le(row + x0 * 2) + r16le(row + x1 * 2) +
                            r16le(row0 + x * 2) + r16le(row1 + x * 2) + 2) >> 2;
                gv = lg[gavg]; rr = lr[r16le(row0 + x1 * 2)];
            } else {
                gv = lg[c]; rr = lr[r16le(row0 + x * 2)]; bb = lb[r16le(row + x0 * 2)];
            }
            int Y = (YR * rr + YG * gv + YB * bb + 128) >> 8;
            ydst[x] = c8i(Y + 16);
            if (!(x & 1) && !(y & 1)) {
                int U = (UR * rr + UG * gv + UB * bb + 128) >> 8;
                int V = (VR * rr + VG * gv + VB * bb + 128) >> 8;
                uint8_t *uvo = uvdst + (x / 2) * 2;
                uvo[0] = c8i(U + 128);
                uvo[1] = c8i(V + 128);
            }
        }
    }
    return 0;
}
