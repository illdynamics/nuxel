/* SPDX-License-Identifier: LGPL-2.1-or-later
 * nuxelnv12 — calibrated GRBG10 Bayer -> NV12 direct native ISP.
 */
#include <gst/gst.h>
#include <gst/video/video.h>
#include <stdint.h>

static GType nuxel_nv12_get_type(void);
#define NUXEL_TYPE_NV12 (nuxel_nv12_get_type())
#define NUXEL_NV12(o) ((NuxelNv12 *)(o))
typedef struct _NuxelNv12 NuxelNv12;
typedef struct _NuxelNv12Class NuxelNv12Class;
struct _NuxelNv12 { GstElement element; GstPad *sinkpad, *srcpad; int black_level, white_level; double red_gain, green_gain, blue_gain; };
struct _NuxelNv12Class { GstElementClass parent_class; };

static GstStaticPadTemplate sink_tpl = GST_STATIC_PAD_TEMPLATE("sink", GST_PAD_SINK, GST_PAD_ALWAYS,
    GST_STATIC_CAPS("video/x-bayer, format=(string){ grbg10le, grbg10be }, "
                    "width=(int)[16,8192], height=(int)[16,8192], framerate=(fraction)[0/1,240/1]"));
static GstStaticPadTemplate src_tpl = GST_STATIC_PAD_TEMPLATE("src", GST_PAD_SRC, GST_PAD_ALWAYS,
    GST_STATIC_CAPS("video/x-raw, format=(string)NV12, width=(int)[16,8192], "
                    "height=(int)[16,8192], framerate=(fraction)[0/1,240/1]"));
enum { PROP_0, PROP_BLACK_LEVEL, PROP_WHITE_LEVEL, PROP_RED_GAIN, PROP_GREEN_GAIN, PROP_BLUE_GAIN };
static guint8 c8(double x) { return x <= 0.0 ? 0 : x >= 255.0 ? 255 : (guint8)(x + 0.5); }
static guint16 r16(const guint8 *p, gboolean be) { return be ? (guint16)(((guint16)p[0] << 8) | p[1]) : (guint16)(p[0] | ((guint16)p[1] << 8)); }

static void demosaic_nv12(const guint8 *src, gint stride, guint8 *dst,
                          gint w, gint h, gint black, gint white,
                          double rg, double gg, double bg, gboolean be) {
    double inv = 255.0 / (double)(white - black);
    guint8 *yplane = dst;
    guint8 *uv = dst + (gsize)w * h;
    for (int y = 0; y < h; y++) {
        int y0 = y ? y - 1 : y, y1 = y + 1 < h ? y + 1 : y;
        for (int x = 0; x < w; x++) {
            int x0 = x ? x - 1 : x, x1 = x + 1 < w ? x + 1 : x;
            guint16 c = r16(src + (gsize)y * stride + (gsize)x * 2, be);
            double r, gr, b;
            if (!(y & 1) && !(x & 1)) { gr = c; r = r16(src + (gsize)y * stride + (gsize)x1 * 2, be); b = r16(src + (gsize)y1 * stride + (gsize)x * 2, be); }
            else if (!(y & 1) && (x & 1)) { r = c; gr = (r16(src + (gsize)y * stride + (gsize)x0 * 2, be) + r16(src + (gsize)y * stride + (gsize)x1 * 2, be) + r16(src + (gsize)y0 * stride + (gsize)x * 2, be) + r16(src + (gsize)y1 * stride + (gsize)x * 2, be) + 2) >> 2; b = r16(src + (gsize)y1 * stride + (gsize)x0 * 2, be); }
            else if ((y & 1) && !(x & 1)) { b = c; gr = (r16(src + (gsize)y * stride + (gsize)x0 * 2, be) + r16(src + (gsize)y * stride + (gsize)x1 * 2, be) + r16(src + (gsize)y0 * stride + (gsize)x * 2, be) + r16(src + (gsize)y1 * stride + (gsize)x * 2, be) + 2) >> 2; r = r16(src + (gsize)y0 * stride + (gsize)x1 * 2, be); }
            else { gr = c; r = r16(src + (gsize)y0 * stride + (gsize)x * 2, be); b = r16(src + (gsize)y * stride + (gsize)x0 * 2, be); }
            guint8 rr = c8((r - black) * inv * rg);
            guint8 ggv = c8((gr - black) * inv * gg);
            guint8 bb = c8((b - black) * inv * bg);
            /* BT.601 limited-range YUV conversion; U/V are stored interleaved
             * by 2x2 blocks (NV12). */
            double yy = 0.257 * rr + 0.504 * ggv + 0.098 * bb + 16.0;
            yplane[(gsize)y * w + x] = c8(yy);
            if (!(x & 1) && !(y & 1)) {
                double uu = -0.148 * rr - 0.291 * ggv + 0.439 * bb + 128.0;
                double vv = 0.439 * rr - 0.368 * ggv - 0.071 * bb + 128.0;
                gsize uvpos = (gsize)(y / 2) * w + (x / 2) * 2;
                uv[uvpos] = c8(uu);
                uv[uvpos + 1] = c8(vv);
            }
        }
    }
}
static GstFlowReturn chain(GstPad *pad, GstObject *parent, GstBuffer *in) {
    (void)pad; NuxelNv12 *self = NUXEL_NV12(parent);
    GstCaps *ic = gst_pad_get_current_caps(self->sinkpad), *oc = gst_pad_get_current_caps(self->srcpad);
    GstVideoInfo ii, oi; GstMapInfo im, om; GstBuffer *out;
    if (!ic || !oc || !gst_video_info_from_caps(&ii, ic) || !gst_video_info_from_caps(&oi, oc)) {
        if (ic) gst_caps_unref(ic); if (oc) gst_caps_unref(oc); gst_buffer_unref(in); return GST_FLOW_NOT_NEGOTIATED;
    }
    const char *fmt = gst_structure_get_string(gst_caps_get_structure(ic, 0), "format");
    gboolean be = fmt && g_str_has_suffix(fmt, "be");
    int w = GST_VIDEO_INFO_WIDTH(&ii), h = GST_VIDEO_INFO_HEIGHT(&ii);
    if (!gst_buffer_map(in, &im, GST_MAP_READ)) { gst_caps_unref(ic); gst_caps_unref(oc); gst_buffer_unref(in); return GST_FLOW_ERROR; }
    out = gst_buffer_new_allocate(NULL, (gsize)w * h * 3 / 2, NULL);
    if (!out || !gst_buffer_map(out, &om, GST_MAP_WRITE)) {
        if (out) gst_buffer_unref(out); gst_buffer_unmap(in, &im); gst_caps_unref(ic); gst_caps_unref(oc); gst_buffer_unref(in); return GST_FLOW_ERROR;
    }
    demosaic_nv12(im.data, GST_VIDEO_INFO_PLANE_STRIDE(&ii, 0), om.data, w, h,
                  self->black_level, self->white_level, self->red_gain, self->green_gain, self->blue_gain, be);
    gst_buffer_unmap(in, &im); gst_buffer_unmap(out, &om);
    gst_buffer_copy_into(out, in, GST_BUFFER_COPY_METADATA, 0, -1);
    gst_caps_unref(ic); gst_caps_unref(oc); gst_buffer_unref(in);
    return gst_pad_push(self->srcpad, out);
}
static gboolean sink_event(GstPad *pad, GstObject *parent, GstEvent *event) {
    NuxelNv12 *self = NUXEL_NV12(parent);
    if (GST_EVENT_TYPE(event) == GST_EVENT_CAPS) {
        GstCaps *caps; gst_event_parse_caps(event, &caps); const GstStructure *si = gst_caps_get_structure(caps, 0);
        int w = 0, h = 0; gst_structure_get_int(si, "width", &w); gst_structure_get_int(si, "height", &h);
        GstCaps *out = gst_caps_new_simple("video/x-raw", "format", G_TYPE_STRING, "NV12", "width", G_TYPE_INT, w, "height", G_TYPE_INT, h, "framerate", GST_TYPE_FRACTION, 30, 1, NULL);
        GstEvent *ev = gst_event_new_caps(out); gst_pad_push_event(self->srcpad, ev); gst_caps_unref(out);
        gst_event_unref(event); return TRUE;
    }
    return gst_pad_event_default(pad, parent, event);
}
static void set_prop(GObject *o, guint id, const GValue *v, GParamSpec *p) { NuxelNv12 *self = NUXEL_NV12(o); (void)p; switch (id) { case PROP_BLACK_LEVEL: self->black_level = (int)CLAMP(g_value_get_int(v), 0, 1023); break; case PROP_WHITE_LEVEL: self->white_level = (int)CLAMP(g_value_get_int(v), self->black_level + 1, 1023); break; case PROP_RED_GAIN: self->red_gain = CLAMP(g_value_get_double(v), 0.25, 4.0); break; case PROP_GREEN_GAIN: self->green_gain = CLAMP(g_value_get_double(v), 0.25, 4.0); break; case PROP_BLUE_GAIN: self->blue_gain = CLAMP(g_value_get_double(v), 0.25, 4.0); break; } }
static void get_prop(GObject *o, guint id, GValue *v, GParamSpec *p) { NuxelNv12 *self = NUXEL_NV12(o); (void)p; switch (id) { case PROP_BLACK_LEVEL: g_value_set_int(v, self->black_level); break; case PROP_WHITE_LEVEL: g_value_set_int(v, self->white_level); break; case PROP_RED_GAIN: g_value_set_double(v, self->red_gain); break; case PROP_GREEN_GAIN: g_value_set_double(v, self->green_gain); break; case PROP_BLUE_GAIN: g_value_set_double(v, self->blue_gain); break; } }
static void instance_init(GTypeInstance *inst, gpointer k) { (void)k; NuxelNv12 *self = (NuxelNv12 *)inst; self->black_level = 64; self->white_level = 1023; self->red_gain = self->green_gain = self->blue_gain = 1.0; self->sinkpad = gst_pad_new_from_static_template(&sink_tpl, "sink"); self->srcpad = gst_pad_new_from_static_template(&src_tpl, "src"); gst_pad_use_fixed_caps(self->srcpad); gst_pad_set_chain_function(self->sinkpad, chain); gst_pad_set_event_function(self->sinkpad, sink_event); gst_element_add_pad(GST_ELEMENT(self), self->sinkpad); gst_element_add_pad(GST_ELEMENT(self), self->srcpad); }
static void class_init(gpointer klass, gpointer data) { (void)data; GstElementClass *ec = (GstElementClass *)klass; GObjectClass *gc = (GObjectClass *)klass; gst_element_class_set_static_metadata(ec, "Nuxel calibrated NV12 Bayer ISP", "Filter/Converter/Video", "Calibrated GRBG10 Bayer to NV12", "Nuxel camera stack"); gst_element_class_add_pad_template(ec, gst_static_pad_template_get(&sink_tpl)); gst_element_class_add_pad_template(ec, gst_static_pad_template_get(&src_tpl)); gc->set_property = set_prop; gc->get_property = get_prop; g_object_class_install_property(gc, PROP_BLACK_LEVEL, g_param_spec_int("black-level", "black-level", "10-bit black level", 0, 1023, 64, G_PARAM_READWRITE)); g_object_class_install_property(gc, PROP_WHITE_LEVEL, g_param_spec_int("white-level", "white-level", "10-bit white level", 1, 1023, 1023, G_PARAM_READWRITE)); g_object_class_install_property(gc, PROP_RED_GAIN, g_param_spec_double("red-gain", "red-gain", "red gain", 0.25, 4.0, 1.0, G_PARAM_READWRITE)); g_object_class_install_property(gc, PROP_GREEN_GAIN, g_param_spec_double("green-gain", "green-gain", "green gain", 0.25, 4.0, 1.0, G_PARAM_READWRITE)); g_object_class_install_property(gc, PROP_BLUE_GAIN, g_param_spec_double("blue-gain", "blue-gain", "blue gain", 0.25, 4.0, 1.0, G_PARAM_READWRITE)); }
static GType nuxel_nv12_get_type(void) { static GType t = 0; if (!t) t = g_type_register_static_simple(GST_TYPE_ELEMENT, "NuxelNv12", sizeof(NuxelNv12Class), class_init, sizeof(NuxelNv12), instance_init, 0); return t; }
static gboolean plugin_init(GstPlugin *plugin) { return gst_element_register(plugin, "nuxelnv12", GST_RANK_NONE, NUXEL_TYPE_NV12); }
#ifndef PACKAGE
#define PACKAGE "nuxelnv12"
#endif
GST_PLUGIN_DEFINE(GST_VERSION_MAJOR, GST_VERSION_MINOR, nuxelnv12, "Nuxel direct NV12 Bayer ISP", plugin_init, "1.0", "LGPL", "nuxel", "https://nuxel.invalid/")
