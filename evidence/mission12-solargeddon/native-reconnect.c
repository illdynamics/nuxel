/* Mission 12 ownership-safety probe: connect, receive, disconnect (link
 * removal while the client stays alive), reconnect, receive again; also
 * renegotiate caps mid-stream.  Counts frames per generation and PTS/seq
 * continuity inside each generation. */
#include <pipewire/pipewire.h>
#include <spa/param/video/format-utils.h>
#include <spa/param/video/raw.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>
#include <errno.h>
#include <signal.h>

static struct pw_stream *stream;
static struct pw_thread_loop *loop;
static const char *target;
static char cur_gen = 0;

typedef struct {
    unsigned long frames, invalid, duplicates, pts_gaps, nulls, busy;
    uint64_t prev_seq, seq_gaps, seq_dup;
    int have_seq;
    int64_t previous;
} G;

static G g[4];
static double t_first, t_last;

static double now(void){ struct timespec t; clock_gettime(CLOCK_MONOTONIC,&t); return t.tv_sec+t.tv_nsec/1e9; }

static void process(void *data)
{
    struct pw_buffer *b = pw_stream_dequeue_buffer(stream);
    G *x = &g[(unsigned char)cur_gen & 3];
    if (!b) { x->nulls++; if (errno == EBUSY) x->busy++; return; }
    if (!t_first) t_first = now();
    t_last = now();
    struct spa_meta_header *h = spa_buffer_find_meta_data(b->buffer, SPA_META_Header, sizeof(*h));
    if (!h || h->pts == SPA_TIME_INVALID) x->invalid++;
    else {
        if (x->previous != SPA_TIME_INVALID) {
            if (x->previous == h->pts) x->duplicates++;
            if (h->pts - x->previous > 50000000) x->pts_gaps++;
        }
        x->previous = h->pts;
    }
    if (h) {
        if (x->have_seq) {
            if (h->seq == x->prev_seq) x->seq_dup++;
            else if (h->seq > x->prev_seq + 1) x->seq_gaps += h->seq - x->prev_seq - 1;
        }
        x->prev_seq = h->seq; x->have_seq = 1;
    }
    x->frames++;
    pw_stream_queue_buffer(stream, b);
}

static void state_changed(void *d, enum pw_stream_state old, enum pw_stream_state st, const char *e)
{ fprintf(stderr, "state %s -> %s %s\n", pw_stream_state_as_string(old), pw_stream_state_as_string(st), e ? e : ""); }

static void param_changed(void *d, uint32_t id, const struct spa_pod *p)
{
    if (id != SPA_PARAM_Format || !p) return;
    uint8_t bytes[256];
    struct spa_pod_builder b = SPA_POD_BUILDER_INIT(bytes, sizeof(bytes));
    const struct spa_pod *params[] = { spa_pod_builder_add_object(&b,
        SPA_TYPE_OBJECT_ParamMeta, SPA_PARAM_Meta,
        SPA_PARAM_META_type, SPA_POD_Id(SPA_META_Header),
        SPA_PARAM_META_size, SPA_POD_Int(sizeof(struct spa_meta_header))) };
    pw_stream_update_params(stream, params, 1);
}

static const struct pw_stream_events events = {
    PW_VERSION_STREAM_EVENTS, .process = process, .state_changed = state_changed,
    .param_changed = param_changed };

static void connect_stream(void)
{
    uint8_t bytes[1024];
    struct spa_pod_builder b = SPA_POD_BUILDER_INIT(bytes, sizeof(bytes));
    struct spa_video_info_raw info = { .format = SPA_VIDEO_FORMAT_NV12,
        .size = { 1920, 1080 }, .framerate = { 30, 1 } };
    const struct spa_pod *params[] = { spa_format_video_raw_build(&b, SPA_PARAM_EnumFormat, &info) };
    if (pw_stream_connect(stream, PW_DIRECTION_INPUT, PW_ID_ANY,
            PW_STREAM_FLAG_AUTOCONNECT | PW_STREAM_FLAG_MAP_BUFFERS, params, 1) < 0) {
        fprintf(stderr, "connect failed\n"); exit(2);
    }
}

int main(int argc, char **argv)
{
    target = argv[1] ? argv[1] : "org.nuxel.Camera.main";
    int iters = argc > 2 ? atoi(argv[2]) : 3;   /* number of link-removal cycles */
    pw_init(NULL, NULL);
    loop = pw_thread_loop_new("native-reconnect", NULL);
    stream = pw_stream_new_simple(pw_thread_loop_get_loop(loop), "native-reconnect",
        pw_properties_new(PW_KEY_MEDIA_TYPE, "Video", PW_KEY_MEDIA_CATEGORY, "Capture",
                          PW_KEY_MEDIA_ROLE, "Camera", PW_KEY_TARGET_OBJECT, target, NULL),
        &events, NULL);
    pw_thread_loop_start(loop);
    for (int it = 0; it < iters; it++) {
        cur_gen = (char)it;
        pw_thread_loop_lock(loop);
        connect_stream();
        pw_thread_loop_unlock(loop);
        /* let it deliver ~1.5 s */
        usleep(1500000);
        /* link removal while the client stays alive */
        pw_thread_loop_lock(loop);
        pw_stream_disconnect(stream);
        pw_thread_loop_unlock(loop);
        usleep(300000);
        /* renegotiate caps and resume */
        pw_thread_loop_lock(loop);
        uint8_t bytes[512];
        struct spa_pod_builder b = SPA_POD_BUILDER_INIT(bytes, sizeof(bytes));
        struct spa_video_info_raw info = { .format = SPA_VIDEO_FORMAT_NV12,
            .size = { 1920, 1080 }, .framerate = { 30, 1 } };
        const struct spa_pod *params[] = { spa_format_video_raw_build(&b, SPA_PARAM_EnumFormat, &info) };
        pw_stream_update_params(stream, params, 1);
        pw_thread_loop_unlock(loop);
        usleep(200000);
    }
    cur_gen = (char)iters;
    pw_thread_loop_lock(loop);
    connect_stream();
    pw_thread_loop_unlock(loop);
    usleep(1500000);
    pw_thread_loop_stop(loop);
    printf("{\n \"generations\": %d,\n \"per_generation\": [\n", iters + 1);
    for (int i = 0; i <= iters && i < 4; i++) {
        G *x = &g[i];
        printf("  {\"gen\":%d,\"frames\":%lu,\"invalid\":%lu,\"duplicates\":%lu,\"pts_gaps\":%lu,\"nulls\":%lu,\"busy\":%lu,\"seq_gaps\":%llu,\"seq_dup\":%llu}%s\n",
               i, x->frames, x->invalid, x->duplicates, x->pts_gaps, x->nulls, x->busy,
               (unsigned long long)x->seq_gaps, (unsigned long long)x->seq_dup,
               i < iters ? "," : "");
    }
    printf(" ],\n \"tail_s\":%.3f\n}\n", t_last ? now() - t_last : 0.0);
    pw_stream_destroy(stream);
    pw_thread_loop_destroy(loop);
    pw_deinit();
    return 0;
}
