/* SPDX-License-Identifier: MIT
 * Bounded PipeWire/GStreamer consumer for Mission 21 reconnect qualification.
 * Run under the authorized nuxel session; the caller must enforce an outer
 * timeout for cleanup if a library teardown itself hangs. */
#include <gst/gst.h>
#include <gst/app/gstappsink.h>
#include <gst/allocators/gstdmabuf.h>
#include <time.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static int compare_double(const void *a, const void *b) {
    double x = *(const double *)a, y = *(const double *)b;
    return (x > y) - (x < y);
}

static double now(void) {
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return (double)t.tv_sec + (double)t.tv_nsec / 1e9;
}
int main(int argc, char **argv) {
    if (argc != 5 || (strcmp(argv[1], "nv12") && strcmp(argv[1], "dma"))) {
        fprintf(stderr, "usage: %s nv12|dma node-id count timeout-seconds\n", argv[0]);
        return 2;
    }
    char *end;
    unsigned long node = strtoul(argv[2], &end, 10);
    if (*end || node == 0) return 2;
    unsigned long target = strtoul(argv[3], &end, 10);
    if (*end || target == 0 || target > 40000) return 2;
    double deadline = now() + strtod(argv[4], &end);
    if (*end || deadline <= now()) return 2;
    gst_init(&argc, &argv);
    setvbuf(stdout, NULL, _IOLBF, 0);  /* line-buffered: bounded tests grep progress live */
    char desc[512];
    snprintf(desc, sizeof(desc), "pipewiresrc path=%lu num-buffers=%lu ! %sappsink name=sink sync=false max-buffers=4 drop=false",
             node, target, strcmp(argv[1], "nv12") ? "" : "video/x-raw,format=NV12 ! ");
    GError *err = NULL;
    GstElement *pipe = gst_parse_launch(desc, &err);
    if (!pipe || err) {
        fprintf(stderr, "parse error: %s\n", err ? err->message : "unknown");
        if (err) g_error_free(err);
        if (pipe) gst_object_unref(pipe);
        return 2;
    }
    GstAppSink *sink = GST_APP_SINK(gst_bin_get_by_name(GST_BIN(pipe), "sink"));
    GstBus *bus = gst_element_get_bus(pipe);
    double start = now();
    gst_element_set_state(pipe, GST_STATE_PLAYING);
    unsigned long count = 0;
    unsigned dma = 0, memfd = 0, other = 0, empty = 0;
    double first_sample = 0, last_sample = 0, max_gap = 0;
    double *gaps = calloc(target, sizeof(*gaps));
    if (!gaps) {
        fprintf(stderr, "unable to allocate cadence samples\n");
        gst_element_set_state(pipe, GST_STATE_NULL);
        gst_object_unref(bus);
        gst_object_unref(sink);
        gst_object_unref(pipe);
        return 2;
    }
    gboolean eos = FALSE;
    while (now() < deadline) {
        GstSample *sample = gst_app_sink_try_pull_sample(sink, 200 * GST_MSECOND);
        if (sample) {
            GstBuffer *buf = gst_sample_get_buffer(sample);
            gsize size = gst_buffer_get_size(buf);
            guint nmem = gst_buffer_n_memory(buf);
            GstMemory *m = nmem ? gst_buffer_peek_memory(buf, 0) : NULL;
            gboolean is_dma = m && gst_is_dmabuf_memory(m);
            const char *mem_type = m && m->allocator ? m->allocator->mem_type : "none";
            gboolean is_memfd = strcmp(mem_type, "fd") == 0;
            dma += is_dma; memfd += is_memfd; other += !is_dma && !is_memfd;
            empty += size == 0;
            double received_at = now();
            if (count) {
                double gap = received_at - last_sample;
                gaps[count - 1] = gap;
                if (gap > max_gap) max_gap = gap;
            } else first_sample = received_at;
            last_sample = received_at;
            count++;
            if (count == 1 || count == target) {
                char *caps = gst_caps_to_string(gst_sample_get_caps(sample));
                printf("sample=%lu mono=%.6f size=%zu planes=%u memory=%s dmabuf=%d caps=%s\n",
                       count, received_at, size, nmem, mem_type, is_dma, caps);
                g_free(caps);
            }
            gst_sample_unref(sample);
        }
        GstMessage *msg;
        while ((msg = gst_bus_pop(bus))) {
            if (GST_MESSAGE_TYPE(msg) == GST_MESSAGE_EOS) eos = TRUE;
            if (GST_MESSAGE_TYPE(msg) == GST_MESSAGE_ERROR) {
                GError *e = NULL; char *debug = NULL;
                gst_message_parse_error(msg, &e, &debug);
                fprintf(stderr, "gst error: %s (%s)\n", e ? e->message : "unknown", debug ? debug : "");
                if (e) g_error_free(e);
                g_free(debug);
                gst_message_unref(msg);
                goto done;
            }
            gst_message_unref(msg);
        }
        if (eos || gst_app_sink_is_eos(sink)) { eos = TRUE; break; }
    }
done:
    double p95_gap = 0;
    if (count > 1) {
        qsort(gaps, count - 1, sizeof(gaps[0]), compare_double);
        p95_gap = gaps[((count - 2) * 95) / 100];
    }
    printf("result mono=%.6f elapsed=%.3f requested=%lu received=%lu eos=%d dma=%u memfd=%u other=%u empty=%u delivered_fps=%.3f max_gap_ms=%.3f p95_gap_ms=%.3f\n",
           now(), now() - start, target, count, eos, dma, memfd, other, empty,
           count > 1 ? (count - 1) / (last_sample - first_sample) : 0,
           max_gap * 1000, p95_gap * 1000);
    int rc = eos && count == target && empty == 0 &&
             ((strcmp(argv[1], "dma") == 0 && dma == count) ||
              (strcmp(argv[1], "nv12") == 0 && memfd == count)) ? 0 : 1;
    gst_element_set_state(pipe, GST_STATE_NULL);
    gst_object_unref(bus);
    gst_object_unref(sink);
    gst_object_unref(pipe);
    free(gaps);
    return rc;
}
