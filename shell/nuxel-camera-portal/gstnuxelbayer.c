/* SPDX-License-Identifier: LGPL-2.1-or-later
 * nuxelbayer2rgb — calibrated GRBG10 Bayer demosaic for Nuxel camera ISP.
 *
 * Built against the device GStreamer 1.26.11.  This element is the native
 * software-ISP replacement for stock bayer2rgb and adds black-level plus
 * RGB gain properties (missing from stock bayer2rgb 1.26).
 */
#include <gst/gst.h>
#include <gst/video/video.h>
#include <stdint.h>

static GType nuxel_bayer_get_type(void);
#define NUXEL_TYPE_BAYER (nuxel_bayer_get_type())
#define NUXEL_BAYER(o) ((NuxelBayer *)(o))
typedef struct _NuxelBayer NuxelBayer;
typedef struct _NuxelBayerClass NuxelBayerClass;
struct _NuxelBayer {
    GstElement element;
    GstPad *sinkpad, *srcpad;
    int black_level, white_level;
    double red_gain, green_gain, blue_gain;
};
struct _NuxelBayerClass { GstElementClass parent_class; };

static GstStaticPadTemplate sink_tpl = GST_STATIC_PAD_TEMPLATE("sink", GST_PAD_SINK, GST_PAD_ALWAYS,
    GST_STATIC_CAPS("video/x-bayer, format=(string){ grbg10le, grbg10be }, "
                    "width=(int)[16,8192], height=(int)[16,8192], framerate=(fraction)[0/1,240/1]"));
static GstStaticPadTemplate src_tpl = GST_STATIC_PAD_TEMPLATE("src", GST_PAD_SRC, GST_PAD_ALWAYS,
    GST_STATIC_CAPS("video/x-raw, format=(string)RGBA, width=(int)[16,8192], "
                    "height=(int)[16,8192], framerate=(fraction)[0/1,240/1]"));
enum { PROP_0, PROP_BLACK_LEVEL, PROP_WHITE_LEVEL, PROP_RED_GAIN, PROP_GREEN_GAIN, PROP_BLUE_GAIN };

static guint8 c8(double x) { return x <= 0.0 ? 0 : x >= 255.0 ? 255 : (guint8)(x + 0.5); }
static guint16 r16(const guint8 *p, gboolean be) {
    return be ? (guint16)(((guint16)p[0] << 8) | p[1]) : (guint16)(p[0] | ((guint16)p[1] << 8));
}

static void demosaic(const guint8 *src, gint stride, guint8 *dst, gint ds,
                     gint w, gint h, gint black, gint white,
                     double rg, double gg, double bg, gboolean be) {
    double inv = 255.0 / (double)(white - black);
    for (int y = 0; y < h; y++) {
        int y0 = y ? y - 1 : y, y1 = y + 1 < h ? y + 1 : y;
        for (int x = 0; x < w; x++) {
            int x0 = x ? x - 1 : x, x1 = x + 1 < w ? x + 1 : x;
            guint16 c = r16(src + (gsize)y * stride + (gsize)x * 2, be);
            double r, gr, b;
            if (!(y & 1) && !(x & 1)) { /* G in GRBG */
                gr = c;
                r = r16(src + (gsize)y * stride + (gsize)x1 * 2, be);
                b = r16(src + (gsize)y1 * stride + (gsize)x * 2, be);
            } else if (!(y & 1) && (x & 1)) { /* R */
                r = c;
                gr = (r16(src + (gsize)y * stride + (gsize)x0 * 2, be) +
                      r16(src + (gsize)y * stride + (gsize)x1 * 2, be) +
                      r16(src + (gsize)y0 * stride + (gsize)x * 2, be) +
                      r16(src + (gsize)y1 * stride + (gsize)x * 2, be) + 2) >> 2;
                b = r16(src + (gsize)y1 * stride + (gsize)x0 * 2, be);
            } else if ((y & 1) && !(x & 1)) { /* B */
                b = c;
                gr = (r16(src + (gsize)y * stride + (gsize)x0 * 2, be) +
                      r16(src + (gsize)y * stride + (gsize)x1 * 2, be) +
                      r16(src + (gsize)y0 * stride + (gsize)x * 2, be) +
                      r16(src + (gsize)y1 * stride + (gsize)x * 2, be) + 2) >> 2;
                r = r16(src + (gsize)y0 * stride + (gsize)x1 * 2, be);
            } else { /* G */
                gr = c;
                r = r16(src + (gsize)y0 * stride + (gsize)x * 2, be);
                b = r16(src + (gsize)y * stride + (gsize)x0 * 2, be);
            }
            guint8 *d = dst + (gsize)y * ds + (gsize)x * 4;
            d[0] = c8((r - black) * inv * rg);
            d[1] = c8((gr - black) * inv * gg);
            d[2] = c8((b - black) * inv * bg);
            d[3] = 255;
        }
    }
}

static GstFlowReturn chain(GstPad *pad, GstObject *parent, GstBuffer *in) {
    (void)pad;
    NuxelBayer *self = NUXEL_BAYER(parent);
    GstCaps *ic = gst_pad_get_current_caps(self->sinkpad);
    GstCaps *oc = gst_pad_get_current_caps(self->srcpad);
    GstVideoInfo ii, oi;
    GstMapInfo im, om;
    GstBuffer *out;
    if (!ic || !oc || !gst_video_info_from_caps(&ii, ic) || !gst_video_info_from_caps(&oi, oc)) {
        if (ic) gst_caps_unref(ic); if (oc) gst_caps_unref(oc);
        gst_buffer_unref(in); return GST_FLOW_NOT_NEGOTIATED;
    }
    const char *fmt = gst_structure_get_string(gst_caps_get_structure(ic, 0), "format");
    gboolean be = fmt && g_str_has_suffix(fmt, "be");
    if (!gst_buffer_map(in, &im, GST_MAP_READ)) {
        gst_caps_unref(ic); gst_caps_unref(oc); gst_buffer_unref(in); return GST_FLOW_ERROR;
    }
    int out_stride = GST_VIDEO_INFO_WIDTH(&oi) * 4;
    out = gst_buffer_new_allocate(NULL, (gsize)out_stride * GST_VIDEO_INFO_HEIGHT(&oi), NULL);
    if (!out || !gst_buffer_map(out, &om, GST_MAP_WRITE)) {
        if (out) gst_buffer_unref(out); gst_buffer_unmap(in, &im);
        gst_caps_unref(ic); gst_caps_unref(oc); gst_buffer_unref(in); return GST_FLOW_ERROR;
    }
    demosaic(im.data, GST_VIDEO_INFO_PLANE_STRIDE(&ii, 0), om.data,
             out_stride, GST_VIDEO_INFO_WIDTH(&ii),
             GST_VIDEO_INFO_HEIGHT(&ii), self->black_level, self->white_level,
             self->red_gain, self->green_gain, self->blue_gain, be);
    gst_buffer_unmap(in, &im); gst_buffer_unmap(out, &om);
    gst_buffer_copy_into(out, in, GST_BUFFER_COPY_METADATA, 0, -1);
    gst_caps_unref(ic); gst_caps_unref(oc); gst_buffer_unref(in);
    return gst_pad_push(self->srcpad, out);
}

static gboolean sink_event(GstPad *pad, GstObject *parent, GstEvent *event) {
    NuxelBayer *self = NUXEL_BAYER(parent);
    (void)pad;
    if (GST_EVENT_TYPE(event) == GST_EVENT_CAPS) {
        GstCaps *caps;
        gst_event_parse_caps(event, &caps);
        int w = 0, h = 0;
        const GstStructure *si = gst_caps_get_structure(caps, 0);
        gst_structure_get_int(si, "width", &w);
        gst_structure_get_int(si, "height", &h);
        GstCaps *out = gst_caps_new_simple("video/x-raw", "format", G_TYPE_STRING, "RGBA",
            "width", G_TYPE_INT, w, "height", G_TYPE_INT, h,
            "framerate", GST_TYPE_FRACTION, 30, 1, NULL);
        GstEvent *ev = gst_event_new_caps(out);
        gst_pad_push_event(self->srcpad, ev);
        gst_caps_unref(out);
        /* Do not forward the input Bayer caps downstream; src has its own RGBA
         * caps and fixed caps above. */
        gst_event_unref(event);
        return TRUE;
    }
    return gst_pad_event_default(pad, parent, event);
}

static void set_prop(GObject *o, guint id, const GValue *v, GParamSpec *p) {
    NuxelBayer *self = NUXEL_BAYER(o); (void)p;
    switch (id) {
    case PROP_BLACK_LEVEL: self->black_level = (int)CLAMP(g_value_get_int(v), 0, 1023); break;
    case PROP_WHITE_LEVEL: self->white_level = (int)CLAMP(g_value_get_int(v), self->black_level + 1, 1023); break;
    case PROP_RED_GAIN: self->red_gain = CLAMP(g_value_get_double(v), 0.25, 4.0); break;
    case PROP_GREEN_GAIN: self->green_gain = CLAMP(g_value_get_double(v), 0.25, 4.0); break;
    case PROP_BLUE_GAIN: self->blue_gain = CLAMP(g_value_get_double(v), 0.25, 4.0); break;
    }
}
static void get_prop(GObject *o, guint id, GValue *v, GParamSpec *p) {
    NuxelBayer *self = NUXEL_BAYER(o); (void)p;
    switch (id) {
    case PROP_BLACK_LEVEL: g_value_set_int(v, self->black_level); break;
    case PROP_WHITE_LEVEL: g_value_set_int(v, self->white_level); break;
    case PROP_RED_GAIN: g_value_set_double(v, self->red_gain); break;
    case PROP_GREEN_GAIN: g_value_set_double(v, self->green_gain); break;
    case PROP_BLUE_GAIN: g_value_set_double(v, self->blue_gain); break;
    }
}
static void instance_init(GTypeInstance *inst, gpointer klass) {
    (void)klass;
    NuxelBayer *self = (NuxelBayer *)inst;
    self->black_level = 64; self->white_level = 1023;
    self->red_gain = self->green_gain = self->blue_gain = 1.0;
    self->sinkpad = gst_pad_new_from_static_template(&sink_tpl, "sink");
    self->srcpad = gst_pad_new_from_static_template(&src_tpl, "src");
    gst_pad_use_fixed_caps(self->srcpad);
    gst_pad_set_chain_function(self->sinkpad, chain);
    gst_pad_set_event_function(self->sinkpad, sink_event);
    gst_element_add_pad(GST_ELEMENT(self), self->sinkpad);
    gst_element_add_pad(GST_ELEMENT(self), self->srcpad);
}
static void class_init(gpointer klass, gpointer data) {
    (void)data;
    GstElementClass *ec = (GstElementClass *)klass;
    GObjectClass *gc = (GObjectClass *)klass;
    gst_element_class_set_static_metadata(ec, "Nuxel calibrated Bayer ISP", "Filter/Converter/Video",
        "Calibrated GRBG10 Bayer to RGBA demosaic", "Nuxel camera stack");
    gst_element_class_add_pad_template(ec, gst_static_pad_template_get(&sink_tpl));
    gst_element_class_add_pad_template(ec, gst_static_pad_template_get(&src_tpl));
    gc->set_property = set_prop; gc->get_property = get_prop;
    g_object_class_install_property(gc, PROP_BLACK_LEVEL, g_param_spec_int("black-level", "black-level", "10-bit black level", 0, 1023, 64, G_PARAM_READWRITE));
    g_object_class_install_property(gc, PROP_WHITE_LEVEL, g_param_spec_int("white-level", "white-level", "10-bit white level", 1, 1023, 1023, G_PARAM_READWRITE));
    g_object_class_install_property(gc, PROP_RED_GAIN, g_param_spec_double("red-gain", "red-gain", "red gain", 0.25, 4.0, 1.0, G_PARAM_READWRITE));
    g_object_class_install_property(gc, PROP_GREEN_GAIN, g_param_spec_double("green-gain", "green-gain", "green gain", 0.25, 4.0, 1.0, G_PARAM_READWRITE));
    g_object_class_install_property(gc, PROP_BLUE_GAIN, g_param_spec_double("blue-gain", "blue-gain", "blue gain", 0.25, 4.0, 1.0, G_PARAM_READWRITE));
}
static GType nuxel_bayer_get_type(void) {
    static GType t = 0;
    if (!t) t = g_type_register_static_simple(GST_TYPE_ELEMENT, "NuxelBayer",
        sizeof(NuxelBayerClass), class_init, sizeof(NuxelBayer), instance_init, 0);
    return t;
}
static gboolean plugin_init(GstPlugin *plugin) {
    return gst_element_register(plugin, "nuxelbayer2rgb", GST_RANK_NONE, NUXEL_TYPE_BAYER);
}
#ifndef PACKAGE
#define PACKAGE "nuxelbayer"
#endif
GST_PLUGIN_DEFINE(GST_VERSION_MAJOR, GST_VERSION_MINOR, nuxelbayer,
    "Nuxel calibrated native Bayer ISP", plugin_init, "1.0", "LGPL",
    "nuxel", "https://nuxel.invalid/")
