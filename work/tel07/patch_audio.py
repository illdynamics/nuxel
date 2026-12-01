import re, sys
p = 'work/tel07/src/audio_call.c'
s = open(p).read()
orig = s

# 1) Single source of truth for the default route.  Measured on this unit:
#    the earpiece receiver path is dead, so a call defaulting to "earpiece"
#    is silent no matter what the RTP plane does.  Default to the loudspeaker,
#    which the phone app also shows as its default.
anchor = "static bool loopback_mode;\n"
assert anchor in s
s = s.replace(anchor, anchor + """/* Default call route.  The S10+ earpiece receiver is measured dead on this
 * unit (owner reports total silence on a connected 1200 call while the
 * loudspeaker path works), so a normal call starts on the loudspeaker.  The
 * dialer's Speaker toggle still switches to/from the receiver, but the
 * receiver is not the start state.  Override with NUXEL_CALL_DEFAULT_ROUTE=earpiece. */
static enum rtp_audio_route default_route(void)
{
    const char *e = getenv("NUXEL_CALL_DEFAULT_ROUTE");
    if (e && (!strcmp(e, "earpiece") || !strcmp(e, "receiver"))) return RTP_ROUTE_EARPIECE;
    return RTP_ROUTE_SPEAKER;
}
""", 1)

# 2) audio_call_open: route comes from default_route() and honoured at open.
old = """    a->route = RTP_ROUTE_SPEAKER;
    a->desired_route = RTP_ROUTE_SPEAKER;
    a->media_fd = -1;"""
assert old in s
s = s.replace(old, """    a->route = default_route();
    a->desired_route = a->route;
    a->media_fd = -1;""", 1)

# 3) audio_call_cm_close: reset to the configured default.
old2 = """    a->route = RTP_ROUTE_SPEAKER;
    a->desired_route = RTP_ROUTE_SPEAKER;
    a->pq_head = a->pq_tail = a->pq_count = 0;"""
assert old2 in s
s = s.replace(old2, """    a->route = default_route();
    a->desired_route = a->route;
    a->pq_head = a->pq_tail = a->pq_count = 0;""", 1)

# 4) Capture failure must not silence the call.  Only playback missing means
#    "cannot hear"; missing mic -> uplink sends silence (push path unchanged).

old4 = """        if (a->pcap && a->pplay) {
            a->available = true;
            (void)route_apply("hw:0", a->desired_route);
            a->route = a->desired_route;
            fprintf(stderr, "{\\"svc\\":\\"nuxel-radiod\\",\\"event\\":\\"audio_pulse_open_ok\\",\\"rate\\":%u}\\n", ss.rate);
            return 0;
        }
        fprintf(stderr, "{\\"svc\\":\\"nuxel-radiod\\",\\"event\\":\\"audio_pulse_partial\\",\\"capture\\":%s,\\"playback\\":%s}\\n",
                a->pcap ? "true" : "false", a->pplay ? "true" : "false");
        /* Treat a missing pair as unavailable so the call manager can record
         * the honest "audio not ready yet" state; a later call retries. */
        a->available = false;
        return -1;"""
assert old4 in s, 'old4'
s = s.replace(old4, """        fprintf(stderr, "{\\"svc\\":\\"nuxel-radiod\\",\\"event\\":\\"audio_pulse_partial\\",\\"capture\\":%s,\\"playback\\":%s}\\n",
                a->pcap ? "true" : "false", a->pplay ? "true" : "false");
        /* Playback is what the owner hears: without it the call is silent.
         * A missing capture stream only means the uplink is silent (the mic
         * TX path sends zeros); it must not tear the call audio down. */
        if (!a->pplay) { a->available = false; return -1; }
        a->available = true;
        (void)route_apply("hw:0", a->desired_route);
        a->route = a->desired_route;
        fprintf(stderr, "{\\"svc\\":\\"nuxel-radiod\\",\\"event\\":\\"audio_pulse_open_ok\\",\\"rate\\":%u,\\"capture\\":%s,\\"route\\":\\"%s\\"}\\n",
                ss.rate, a->pcap ? "true" : "false",
                a->route == RTP_ROUTE_SPEAKER ? "speaker" : "earpiece");
        return 0;""", 1)

# 5) Same in the init-time open path.
old5 = """        if (a->pcap && a->pplay) {
            a->available = true;
            a->cap_rate = a->play_rate = ss.rate;
            fprintf(stderr, "{\\"svc\\":\\"nuxel-radiod\\",\\"event\\":\\"audio_pulse_open_ok\\",\\"rate\\":%u}\\n", ss.rate);
            return a;
        }"""
assert old5 in s, 'old5'
s = s.replace(old5, """        if (a->pplay) {
            a->available = true;
            a->cap_rate = a->play_rate = ss.rate;
            a->route = a->desired_route;
            (void)route_apply("hw:0", a->desired_route);
            fprintf(stderr, "{\\"svc\\":\\"nuxel-radiod\\",\\"event\\":\\"audio_pulse_open_ok\\",\\"rate\\":%u,\\"capture\\":%s}\\n",
                    ss.rate, a->pcap ? "true" : "false");
            return a;
        }""", 1)

open(p, 'w').write(s)
print('patched', len(orig), '->', len(s))
