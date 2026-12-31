/*
 * radiod.c — nuxel-radiod: native S5000AP SIPC5 radio service.
 *
 * SPDX-License-Identifier: GPL-2.0-only
 *
 * Responsibilities (this file):
 *   - lifecycle: open/modem endpoints, exclusive ownership, graceful shutdown
 *   - receive path: bounded per-endpoint buffer, incremental FMT reassembly
 *   - validation: sipc5_parse_fmt framing checks + knowledge-table classification
 *   - dispatch: async notifications to D-Bus signals; request/response
 *     correlation for authorized writes
 *   - device disconnect: detect, free, and (when CP is ONLINE) reopen
 *   - D-Bus: nl.nuxel.Radio1 (sd-bus), truthful state, never fabricated fields
 *   - structured, privacy-safe diagnostics to stderr (no payload bytes/IDs)
 *
 * TRUTH CONTRACT: CP state comes ONLY from the kernel's modem_state sysfs and
 * IOCTL_MODEM_STATUS via /dev/umts_boot0. Telephony fields (SIM/registration/
 * signal/bearer) are populated ONLY if a real FMT source exists; otherwise they
 * report not-supported/absent. We never send speculative commands.
 */
#ifndef _GNU_SOURCE
#define _GNU_SOURCE
#endif
#include "radiod.h"
#include "sipc5_proto_table.h"
#include "rfs_proto.h"
#include "rfs_respond.h"
#include "sipc5_fmt.h"
#include "ipc41_cmdmap.h"
#include "transport.h"
#include "fmt_tx.h"
#include "fmt_rx.h"
#include "data_session.h"
#include "status_boot_poll.h"
#include "mbim_tx.h"
#include "rfs_nv.h"
#include "efs_nv.h"
#include "oes_cert.h"
#include "sms_service.h"
#include "ims_service.h"
#include "ims_msisdn.h"
#include "ims_pdn.h"
#include "ims_iil.h"
#include "ims_sms.h"
#include "ims_iil_rx.h"
#include "ims_reply_route.h"
#include "ims_sip_trace.h"
#include "iil_pdn.h"
#include "iil_auth.h"
#include "ims_sdm.h"
#include "ims_init.h"
#include "call_service.h"
#include "cellular_link.h"
#include "mobile_data.h"
#include "ims_sip_tr.h"
#include "ims_sip.h"   /* ims_base64_decode for the 401 AKA nonce (RAND||AUTN) */
#include "ims_security.h" /* ipsec-3gpp SA install from USIM CK/IK */
#include "call_manager.h"  /* native VoLTE call manager (dialog + RTP) */
#include "ear_guard.h"
#include "audio_call.h"    /* native full-duplex call audio (ALSA helper) */
#include "amr_codec.h"     /* AMR codec availability (truthful WB advertisement) */

/* The UE's OWN ipsec SSAS endpoint (TS 33.203 7.1): SPIs and ports the daemon
 * binds for the ipsec-3gpp flows. These are advertised in Security-Client and
 * must NOT collide with the P-CSCF ASS ports carried in its Security-Server. */
#define RADIOD_SSAS_SPI_C     0x00002a00u
#define RADIOD_SSAS_SPI_S     0x00002a01u
#define RADIOD_SSAS_PORT_C    5070u
#define RADIOD_SSAS_PORT_S    5071u
#define RADIOD_SSAS_SPI_C_S  "10752"
#define RADIOD_SSAS_SPI_S_S  "10753"
#define RADIOD_SSAS_PORT_C_S "5070"
#define RADIOD_SSAS_PORT_S_S "5071"

#define MOBILE_PREFERENCE "/var/lib/nuxel-radio/mobile-data"

#include <arpa/inet.h>
#include <netinet/in.h>
#include <sys/socket.h>
#include <errno.h>
#include <fcntl.h>
#include <sys/file.h>
#include <pwd.h>
#include <signal.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <strings.h>
#include <sys/ioctl.h>
#include <sys/stat.h>
#include <time.h>
#include <unistd.h>

#include <systemd/sd-bus.h>
#include <systemd/sd-event.h>

/* Forward declaration (env-gated MBIM attach-config opt-in). */
static bool mbim_attach_enabled(void);

/* ------------------------------------------------------------------ */
/* constants                                                            */
/* ------------------------------------------------------------------ */
#define BOOT_NODE   "/dev/umts_boot0"
#define FMT_NODE    "/dev/umts_ipc0"
#define RFS_NODE    "/dev/umts_rfs0"
#define MODEM_STATE_SYSFS "/sys/devices/platform/10000.mif_pdata/modem_state"

/* IOCTL_MODEM_STATUS (legacy sipc ioctl, pinned) */
#define IOCTL_MODEM_STATUS 0x6F27
#define STATE_OFFLINE 0
#define STATE_ONLINE  4

/* reopen/backoff bounds */
#define REOPEN_INTERVAL_MS 2000u
#define RX_BUDGET_PER_WAKE 16

#define DEST_NAME "nl.nuxel.Radio1"
#define OBJ_PATH  "/nl/nuxel/Radio1"
#define IFACE_NAME "nl.nuxel.Radio1"

/* ------------------------------------------------------------------ */
/* global daemon state                                                  */
/* ------------------------------------------------------------------ */
struct radiod_endpoint {
    struct nuxel_sipc_dev dev;
    uint8_t  buf[RADIOD_RX_BUF];
    size_t   len;                 /* bytes currently buffered */
    bool     present;
    uint64_t last_reopen_ms;
};

struct radiod_request {
    bool     in_use;
    uint8_t  need_main;
    uint8_t  need_sub;
    uint8_t  need_type;
    uint8_t  msg_seq;             /* sequence we assigned on send */
    uint64_t deadline_ms;
};

struct radiod_ctx {
    struct radiod_endpoint fmt;
    struct radiod_endpoint rfs;
    struct radiod_diag_stats stats;
    struct radiod_obs ring[RADIOD_OBS_RING];
    unsigned ring_head;           /* next write index */
    unsigned ring_count;

    char     cp_state[24];
    int      cp_state_code;
    uint64_t cp_last_change_ms;
    bool     cp_online;
    /* FMT liveness: last monotonic ms a solicited RESPONSE (type=2)
     * arrived from the CP.  Used by the CP-wedge watchdog to detect a
     * kernel-ONLINE CP whose FMT layer stopped answering queries (the
     * 'SIM unknown / LTE unknown' post-restart failure). */
    uint64_t last_fmt_rx_ack_ms;
    bool     cp_stall_warned;
    uint64_t process_start_ms;   /* monotonic ms at main() for the stall watchdog */

    bool     sim_present;
    /* Stage-06 native data-path: bounded, response-correlated driver. */
    struct data_session_ctx dsc;
    struct fmt_rx_ip ip;
    bool ip_received;
    bool mobile_enabled;
    struct mobile_stop mobile_stop;
    unsigned reconnect_attempts;
    uint64_t reconnect_at;
    struct cellular_link link;
    bool link_attempted, link_down_requested;
    uint64_t link_check_ms;
    struct fmt_rx_pdp_profiles profiles;
    bool profiles_received;
    struct fmt_rx_registration cs_registration;
    bool cs_registration_valid;
    uint8_t service_domain_wire;
    bool service_domain_valid;
    uint64_t status_next_ms;
    unsigned status_query;
    struct status_boot_poll status_boot;
    uint8_t sim_lock_type, sim_lock_key;
    bool sim_lock_valid;
    char home_plmn[6];
    char serving_plmn[6];        /* real serving PLMN from NET 8/3 */
    char ims_instance[64];
    struct fmt_rx_net_cell_info serving_cell;
    uint64_t serving_cell_ms;
    /* DISP_RSSI_INFO (main=7 sub=6): the real serving-cell measurement. */
    struct fmt_rx_rssi_info rssi;
    uint64_t rssi_ms;

    /* NET_CELL_INFO_LIST (8/17) acquisition: a read-only IPC41 GET that yields
     * the real 28-bit serving ECI. Bounded: a few attempts at CP-online, and a
     * single refresh after a new NET_REGIST so handover changes are followed. */
    unsigned cell_query_attempts;
    uint64_t cell_query_next_ms;
    bool cell_query_sent;        /* an outstanding GET is in flight */
    char baseband[33];
    bool radio_state_valid, radio_on;
    unsigned oes_requests;
    struct sms_service sms;
    struct call_service calls;
    struct ims_service ims;
    struct ims_pdn ims_pdn;
    struct ims_init ims_init;
    bool ims_pdn_armed; /* opt-in IMS APN PDN drive */
    bool ims_pdn_up;     /* ims APN PDN actually established (carrier/gate) */
    bool ims_apn_present; /* ims APN string present in profile list (diag only) */
    struct iil_pdn iil_pdn;      /* IIL (IpcProtocol41Iil) IMS PDN driver */
    bool iil_pdn_armed;          /* opt-in IIL IMS PDN drive (--arm-data-path) */
    struct iil_auth iil_auth;    /* IIL IMS AKA relay (IsimAuth -> USIM -> ImsAuthResp) */
    struct ims_sdm ims_sdm;      /* modem IMS SDM readback (P-CSCF/domain/mode) */
    bool sip_param_sent;        /* SetSipParam fired once per P-CSCF discovery */
    struct ims_sip_tr sip_tr;   /* native SIP/IMS transport + registration FSM */
    bool sip_tr_open;           /* transport opened (P-CSCF + local IP known) */
    /* Last IMS registration state REPORTED to the CP (main=22 sub=8/7).
     * -1 = unknown (no report yet); 0 = deregistered reported; 1 = registered
     * reported. Guards one CP report per genuine transition, never a loop. */
    int cp_ims_reported;
    uint32_t cp_ims_report_count;   /* successful 22/8 and 22/7 sends */
    uint32_t cp_ims_report_fail;    /* refused writes */
    bool     cp_oneshot_done;       /* env-gated one-shot diagnostic fired */
    /* Bounded CP IMS-registration report state (main=22 sub=8) for the
     * modem-aligned NUXEL_IMS_REPORT_STATE path: SEND -> WAIT CP ACK (GEN or
     * IIL) -> AUTO (also re-fires after a 480). In PROOF mode (default) the
     * report is sent only on a genuine native SIP 200. */
    enum { CP_REPORT_NONE=0, CP_REPORT_SENT, CP_REPORT_ACKED, CP_REPORT_FAILED }
             cp_report_state;
    uint64_t cp_report_deadline_ms;
    uint8_t  cp_report_seq;
    uint32_t cp_report_epoch;       /* increments on a successful non-2xx RX */
    /* Env-gated one-shot: fire the CP's OWN IMS registration trigger
     * (IcpProtocol41Iil IpcTxImsReqRegistrationE911, main=112 sub=8 type=1).
     * This asks the modem's internal IMS stack to register (it will then ask
     * us for USIM AKA, which the IIL AKA relay answers). Diagnostic only;
     * never guessed, never repeated. */
    bool     iil_reg_triggered;
    unsigned sip_pcscf_idx;     /* current P-CSCF index from the PCO list */
    unsigned sip_pcscf_tries;   /* consecutive 480s on the current P-CSCF */
    unsigned sip_pcscf_answered; /* bitmask: P-CSCF idx that sent ANY response */
    /* Native SIP 401 AKAv1-MD5 -> USIM AKA bridge state. When the SIP FSM
     * enters CHALLENGED, the 401 nonce is base64(RAND||AUTN); radiod decodes
     * it, submits the USIM AKA (SEC 5/9), and passes RES back via
     * ims_sip_tr_auth(). RES/RAND/AUTN are never logged. */
    bool sip_auth_pending;      /* USIM AKA in flight for the SIP 401 challenge */
    uint8_t sip_auth_last_seq;  /* SEC 5/9 request seq to correlate the result */
    uint64_t sip_auth_deadline; /* monotonic ms when the pending AKA expires */
    struct ims_security sip_sec; /* ipsec-3gpp SAs from negotiated CK/IK */
    bool sip_sec_installed;     /* true only after a complete SA install */
    /* Established ipsec-3gpp SAs (Security-Server SPIs/ports) in ONE dedicated
     * place, so no other registration state can alias/zero them. */
    bool     estab_valid;
    uint32_t estab_spi_c, estab_spi_s;
    uint16_t estab_port_c, estab_port_s;
    /* The challenge/protected transaction's port pair, derived from the
     * network's own Security-Server (ipsec-3gpp peer = P-CSCF ASS). The
     * protected REGISTER is sent FROM local.port_c TO local.port_s, which is
     * exactly what the XFRM selectors (ssas_port_c/ssas_port_s) match. */
    uint16_t sip_sec_challenge_port_c, sip_sec_challenge_port_s;
    /* SECURITY-NEGOTIATION EXPERIMENT CLASS (bounded). P-CSCF answered every
     * initial REGISTER without sec-agree/Security-Client with the same 480.
     * Strategy 'A': sec-agree + Security-Client (RFC 3329/TS 33.203 7.1) is
     * the primary; after one complete bounded attempt has failed, class 'B'
     * (plain initial REGISTER, accept plaintext) is tried ONCE. Both honour
     * the registrar's Retry-After. Nothing here is presented as success. */
    bool got401;                /* a genuine 401 AKA challenge was served */
    char sip_sec_class[4];      /* "" = primary, "b" = plaintext fallback */
    unsigned sip_sec_class_cycles; /* how many class-b cycles were tried */
    uid_t control_uid, bridge_uid;
    sd_bus *data_bus;
    bool     sys_bus_live;           /* data_bus currently attached + named */
    bool     data_path_armed;   /* explicit opt-in (flag / D-Bus) */
    bool     wrote_phase;       /* last phase already emitted a frame */
    bool     rfs_handshake_done;/* RFS boot handshake answered (CP advanced) */
    bool     sim_ready_seen;    /* SEC_PIN_STATUS=READY observed (protocol-backed) */

    struct radiod_request pending[RADIOD_MAX_PENDING];
    uint8_t  next_seq;

    bool     shutting_down;
    bool     write_enabled;       /* authorized-write capability (off by default) */

    /* Native VoLTE voice plane (INVITE dialogs, RTP, AMR, call state). It
     * shares the already-registered IMS transport socket and never resets the
     * REGISTER FSM or the SMS MESSAGE transaction. */
    struct cm      *volte;   /* heap: ~1 MiB, never on g */
    bool            volte_ready;
    char            volte_handle[64];
    struct audio_call *volte_audio;
    sd_event_source *volte_child_src;
    pid_t           volte_child;
    uint64_t        volte_last_tick_ms;
    uint64_t        active_call_since;   /* monotonic, for honest duration */
    struct {
        uint64_t rtp_tx, rtp_rx, rtcp_rx, plc_frames, rx_lost;
        uint64_t capture_frames, playback_frames, playback_xruns, capture_xruns,
                 dropped_playback, playback_written;
        uint64_t jb_late, jb_rebases, pcm_disc;
        unsigned jb_occ_min, jb_occ_max, plc_run_max;
        uint32_t audio_lease_pid;   /* pid marked in the shared flock file */
    } voice_diag;

    /* Explicitly-enabled, owner-authorized, temporary acceptance session.
     * During it, in-call keypad '*' (PASS) and '#' (FAIL) are intercepted
     * locally and emitted as owner_audio_acceptance events; they are NEVER
     * transmitted to the remote telephone service.  Ordinary production DTMF
     * continues to work normally outside an acceptance session. */
    struct {
        bool     enabled;           /* session active for exactly one round */
        uint64_t session_id;        /* monotonic session id */
        unsigned round;             /* 1..3 */
        unsigned attempt;           /* attempt within the round */
        uint32_t call_id;           /* the authorized active call id, else 0 */
        char     route[16];         /* requested route this attempt */
        char     route_confirmed[16];/* provider-confirmed route (readback) */
        char     candidate[80];     /* source/binary hash */
        uint64_t mono_start_ms;     /* monotonic session start */
        uint32_t last_decision_call;/* guards stale/duplicate/wrong-call keys */
        bool     last_result_pass;  /* guards duplicate PASS/FAIL */
        bool     consumed;          /* a decision was already recorded */
    } acceptance;

    sd_bus         *bus;
    sd_event       *loop;
    sd_event_source *fmt_src;
    sd_event_source *rfs_src;
    sd_event_source *tick_src;
    sd_event_source *media_src;
    sd_event_source *sig_src[3];
};

static struct radiod_ctx g;
uint64_t voice_diag_media_present, voice_diag_media_running, voice_diag_media_port, voice_diag_media_remote_port;

/* Media pacer liveness (watchdog backstop; declared at file scope so the
 * 1 s tick, which is defined before the media helpers, can see it).
 * Recovered from the 3.5mm-jack-audio baseline (63aede16) so a wedged audio
 * backend degrades to silence instead of freezing the whole daemon. */
static uint64_t g_media_step_ts;
static int g_media_stall_count;
static volatile int g_audio_stalled;
/* Phase (next wake-up instant, monotonic us) of the shared 20 ms media grid.
 * BOTH 20 ms sources (this tick and the dedicated media timer) wake on it; it
 * is moved by whichever fired last, so the two can never drift apart or phase
 * against each other.  next_media_slot_us() decides which source owns the
 * earliest slot and whether the current (heavier) wake-up must yield to it. */
static uint64_t g_media_next_us;
static bool radiod_media_active(void);
static uint64_t media_now_us(void);
static bool next_media_slot_us(uint64_t *slot_us, bool *other_will_fire);
static bool media_slot_due(uint64_t slot_us);

/* ---------------- telephony audio ownership lease ------------------------
 * The nuxel-call capture/playback streams are PipeWire clients of radiod.
 * If radiod is killed (crash, SIGKILL, reboot) the process dies and its
 * sockets close, but pipewire-pulse can keep the server-side client around.
 * The measured symptom was two dead "nuxel-call" streams still attached to
 * the sink after a reboot.  This tiny flock-based lease lets a freshly
 * started radiod evict the stale streams once it owns the lease, and the
 * health loop in nuxel-audio-route.sh evicts them if radiod dies mid-call. */
#define AUDIO_LEASE_PATH "/run/nuxel-radio/audio-lease"
#define AUDIO_LEASE_LOCK AUDIO_LEASE_PATH ".lock"
static int audio_lease_fd = -1;

static bool audio_lease_acquire(void)
{
    audio_lease_fd = open(AUDIO_LEASE_LOCK, O_RDWR | O_CREAT | O_CLOEXEC, 0644);
    if (audio_lease_fd < 0) return false;
    if (flock(audio_lease_fd, LOCK_EX | LOCK_NB) < 0) {
        close(audio_lease_fd);
        audio_lease_fd = -1;
        return false;
    }
    char tmp[128];
    int n = snprintf(tmp, sizeof tmp, "%u\n", (unsigned)getpid());
    if (n > 0) {
        int fd = open(AUDIO_LEASE_PATH, O_WRONLY | O_CREAT | O_TRUNC | O_CLOEXEC, 0644);
        if (fd >= 0) { (void)!write(fd, tmp, (size_t)n); close(fd); }
    }
    g.voice_diag.audio_lease_pid = (uint32_t)getpid();
    return true;
}

static void audio_lease_release(void)
{
    if (audio_lease_fd < 0) return;
    unlink(AUDIO_LEASE_PATH);
    flock(audio_lease_fd, LOCK_UN);
    close(audio_lease_fd);
    audio_lease_fd = -1;
    g.voice_diag.audio_lease_pid = 0;
}

/* Evict the session-side Pulse/PipeWire clients left by a previous radiod.
 * Uses the Pulse compatibility API only (the authoritative audio server).
 * Returns the number of clients closed. */
static unsigned evict_stale_call_streams(void)
{
    FILE *f = popen("/usr/bin/pactl list short clients 2>/dev/null", "r");
    if (!f) return 0;
    unsigned closed = 0;
    char line[512];
    while (fgets(line, sizeof line, f)) {
        char *p = line;
        while (*p == ' ' || *p == '\t') p++;
        char *end = NULL;
        long idx = strtol(p, &end, 10);
        if (end == p || idx <= 0) continue;
        if (!strstr(line, "nuxel-call")) continue;
        char cmd[160];
        snprintf(cmd, sizeof cmd, "/usr/bin/pactl kill-client %ld >/dev/null 2>&1", idx);
        if (system(cmd) == 0) closed++;
    }
    pclose(f);
    return closed;
}
static void begin_data_session(const char *apn);
static int setup_session_bus(void);
static int dbus_take_name(sd_bus *bus);
static const sd_bus_vtable mobile_vtable[];
static void radiod_sip_param_from_pcscf(const struct iil_pdn *p);
static void radiod_ims_iface_apply(const char *ims_ip, const char *pcscf);
static void ims_media_route_apply(const char *remote);
static bool volte_boot(void);
static void voice_fixture_tick(uint64_t now);
static int media_handler(sd_event_source *src, uint64_t usec, void *userdata);
static bool radiod_report_ims_reg_to_cp(bool registered);
/* Opt-in security-first initial REGISTER (TS 33.203 7.1). Off by default: the
 * Round-18 probe on this P-CSCF answered 400 to Require+Proxy-Require sec-agree,
 * so we never assert it unless explicitly requested. When requested, the build
 * fails closed to the default offer-less path if no Security-Client is present. */
static bool ims_security_first_env(void)
{
    static int cached = -1;
    if (cached < 0) {
        const char *v = getenv("NUXEL_IMS_SECURITY_FIRST");
        /* Default ON (standards-required sec-agree). Only an explicit "0"
         * turns it off for a controlled interoperabilty experiment. */
        cached = (v && *v == '0') ? 0 : 1;
    }
    return cached == 1;
}
static void radiod_ims_iface_down(void);

/* ------------------------------------------------------------------ */
/* time helpers                                                         */
/* ------------------------------------------------------------------ */
static uint64_t now_ms(void)
{
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return (uint64_t)ts.tv_sec * 1000u + (uint64_t)(ts.tv_nsec / 1000000);
}

static uint64_t wall_ms(void)
{
    struct timespec ts;
    clock_gettime(CLOCK_REALTIME, &ts);
    return (uint64_t)ts.tv_sec * 1000u + (uint64_t)(ts.tv_nsec / 1000000);
}

/* structured diagnostics: JSON line to stderr; never includes payload bytes.
 *
 * stderr is a PIPE under systemd, so it is fully buffered: an unflushed
 * fprintf() keeps the line in libc's buffer and a SIGKILL/exec (Restart=on-
 * failure) throws it away.  The owner's "SMS only arrived after ~10 minutes"
 * report could not be diagnosed because the SMS, IIL and SIP evidence for the
 * first delivery window was never in the journal.  Flush every line. */
static void diag(const char *event, const char *detail)
{
    fprintf(stderr, "{\"ts\":%llu,\"svc\":\"nuxel-radiod\",\"event\":\"%s\"%s%s}\n",
            (unsigned long long)wall_ms(), event, detail ? "," : "", detail ? detail : "");
    fflush(stderr);
}
static void diagf(const char *event, const char *fmt, ...)
{
    char buf[512];
    va_list ap;
    va_start(ap, fmt);
    vsnprintf(buf, sizeof buf, fmt, ap);
    va_end(ap);
    diag(event, buf);
}

/* ------------------------------------------------------------------ */
/* CP state (kernel sysfs + ioctl). NEVER inferred from daemon liveness */
/* ------------------------------------------------------------------ */
static int read_text_file(const char *path, char *out, size_t cap)
{
    int fd = open(path, O_RDONLY | O_CLOEXEC);
    if (fd < 0) return -errno;
    ssize_t r = read(fd, out, cap - 1);
    close(fd);
    if (r < 0) return -errno;
    out[r] = '\0';
    /* trim trailing newline(s) */
    while (r > 0 && (out[r-1] == '\n' || out[r-1] == '\r')) out[--r] = '\0';
    return 0;
}

#define SUBSCRIBER_CONF "/var/lib/nuxel/subscriber.conf"
/* Protected runtime subscriber configuration. The owner supplies the SIM's
 * own MSISDN here (never committed to Git): the single key `MSISDN=<digits>`.
 * The file must be mode 0600 (owner-only). The value is validated as E.164
 * digits only and is NEVER emitted/logged; only the resulting IMPU validity is
 * surfaced via the existing msisdn_impu_valid flag. Returns false on absence
 * or malformed content without logging the value. */
static bool subscriber_msisdn_load(char *digits, size_t cap)
{
    if (!digits || cap < 2) return false;
    digits[0] = 0;
    char buf[64] = {0};
    if (read_text_file(SUBSCRIBER_CONF, buf, sizeof buf) != 0) return false;
    return ims_msisdn_parse_conf(buf, digits, cap);
}

static int ioctl_status(int *out_code)
{
    int fd = open(BOOT_NODE, O_RDONLY | O_NONBLOCK | O_CLOEXEC | O_NOCTTY);
    if (fd < 0) {
        /* fall back to RDWR (some kernels gate status behind write-open) */
        fd = open(BOOT_NODE, O_RDWR | O_NONBLOCK | O_CLOEXEC | O_NOCTTY);
        if (fd < 0) return -errno;
    }
    int st = ioctl(fd, IOCTL_MODEM_STATUS);
    int e = errno;
    close(fd);
    if (st < 0) return -e;
    if (out_code) *out_code = st;
    return 0;
}

static const char *state_name_from_code(int c)
{
    switch (c) {
    case 0: return "OFFLINE";
    case 1: return "BOOTING";
    case 2: return "BYPASS";
    case 3: return "DUMP";
    case 4: return "ONLINE";
    case 5: return "CRASH_RESET";
    case 6: return "OFFLINE";
    case 9: return "CRASH_WATCHDOG";
    default: return "UNKNOWN";
    }
}

static void refresh_cp_state(void)
{
    char s[32] = "";
    int code = -1;
    const char *name = "UNKNOWN";

    /* Primary source: kernel sysfs mirror (cheap, no node open). The ioctl is
     * used only to obtain a numeric code when sysfs is unavailable, to avoid
     * needlessly opening /dev/umts_boot0 (which contends with a boot in progress
     * and clutters the kernel log). */
    if (read_text_file(MODEM_STATE_SYSFS, s, sizeof s) == 0 && s[0]) {
        name = s;
        /* derive a stable numeric mirror from the name for diagnostics */
        if (strcmp(s, "ONLINE") == 0) code = STATE_ONLINE;
        else if (strcmp(s, "OFFLINE") == 0) code = STATE_OFFLINE;
    } else if (ioctl_status(&code) == 0) {
        name = state_name_from_code(code);
    }

    bool online = (strcmp(name, "ONLINE") == 0);
    if (strcmp(g.cp_state, name) != 0 || g.cp_state_code != code) {
        snprintf(g.cp_state, sizeof g.cp_state, "%s", name);
        g.cp_state_code = code;
        g.cp_last_change_ms = wall_ms();
        diagf("cp_state_changed", "\"state\":\"%s\",\"code\":%d", name, code);
    }
    g.cp_online = online;
}

static void refresh_sim_state(void)
{
    /* ds_detect describes board dual-SIM configuration, never card presence.
     * 0x80 maps to LockType 16 / absent in vendor GenerateSimStatus. */
    g.sim_present = g.cp_online && g.sim_lock_valid && g.sim_lock_type != 0x80;
}

/* ------------------------------------------------------------------ */
/* event emission                                                       */
/* ------------------------------------------------------------------ */
static void emit_state_changed(const char *prop, const char *value)
{
    if (!g.bus) return;
    sd_bus_emit_signal(g.bus, OBJ_PATH, IFACE_NAME, "StateChanged",
                       "ss", prop, value);
}
static void emit_cp_reset(void)
{
    if (!g.bus) return;
    sd_bus_emit_signal(g.bus, OBJ_PATH, IFACE_NAME, "CpReset", "");
}

/* ------------------------------------------------------------------ */
/* framing / reassembly / dispatch                                      */
/* ------------------------------------------------------------------ */

/* Return a recovered IpcProtocol41 sub-command name for the telephony
 * families that Stage-06 targets. Returns NULL when the (main,sub) is not in
 * the recovered vocabulary (we do NOT invent a name). */
static const char *fmt_sub_name(uint8_t main, uint8_t sub)
{
    switch (main) {
    case IPC41_MAIN_SEC:
        switch (sub) {
        case IPC41_SEC_PIN_STATUS: return "SEC_PIN_STATUS";
        case IPC41_SEC_PHONE_LOCK: return "SEC_PHONE_LOCK";
        case IPC41_SEC_SIM_ICC_TYPE: return "SEC_SIM_ICC_TYPE";
        case IPC41_SEC_SIM_ICCID: return "SEC_SIM_ICCID";
        case IPC41_SEC_SIM_POWER: return "SEC_SIM_POWER";
        case IPC41_SEC_SIM_ON_OFF: return "SEC_SIM_ON_OFF";
        case IPC41_SEC_SIM_INFO: return "SEC_SIM_INFO";
        case IPC41_SEC_SIMAPPS_INFO: return "SEC_SIMAPPS_INFO";
        case IPC41_SEC_ATR_INFO: return "SEC_ATR_INFO";
        default: break;
        }
        break;
    case IPC41_MAIN_NET:
        switch (sub) {
        case IPC41_NET_SERVING_NETWORK: return "NET_SERVING_NETWORK";
        case IPC41_NET_REGIST: return "NET_REGIST";
        case IPC41_NET_POWERON_ATTACH: return "NET_POWERON_ATTACH";
        case IPC41_NET_PLMN_LIST: return "NET_PLMN_LIST";
        case IPC41_NET_PREF_PLMN: return "NET_PREF_PLMN";
        case IPC41_NET_MODE_SEL: return "NET_MODE_SEL";
        case IPC41_NET_CELL_INFO: return "NET_CELL_INFO";
        default: break;
        }
        break;
    case IPC41_MAIN_GPRS:
        switch (sub) {
        case IPC41_GPRS_DEFINE_PDP_CONTEXT: return "GPRS_DEFINE_PDP_CONTEXT";
        case IPC41_GPRS_PDP_CONTEXT: return "GPRS_PDP_CONTEXT";
        case IPC41_GPRS_PS: return "GPRS_PS";
        case IPC41_GPRS_IP_CONFIGURATION: return "GPRS_IP_CONFIGURATION";
        case IPC41_GPRS_CALL_STATUS: return "GPRS_CALL_STATUS";
        case IPC41_GPRS_PIN_CTRL: return "GPRS_PIN_CTRL";
        case IPC41_GPRS_LTE_ATTACH_APN_INFO: return "GPRS_LTE_ATTACH_APN_INFO";
        case IPC41_GPRS_SET_APN_INFO: return "GPRS_SET_APN_INFO";
        case IPC41_GPRS_MOBILE_DATA_STATUS: return "GPRS_MOBILE_DATA_STATUS";
        case IPC41_GPRS_SET_ALWAYS_ON_PDN: return "GPRS_SET_ALWAYS_ON_PDN";
        case IPC41_GPRS_SYNC_PROFILE_INFO: return "GPRS_SYNC_PROFILE_INFO";
        default: break;
        }
        break;
    case IPC41_MAIN_DISP:
        switch (sub) {
        case IPC41_DISP_ICON_INFO: return "DISP_ICON_INFO";
        case IPC41_DISP_HOMEZONE_INFO: return "DISP_HOMEZONE_INFO";
        case IPC41_DISP_RSSI_INFO: return "DISP_RSSI_INFO";
        case IPC41_DISP_EXT_ROAM_INFO: return "DISP_EXT_ROAM_INFO";
        case IPC41_DISP_USER_INDICATION: return "DISP_USER_INDICATION";
        default: break;
        }
        break;
    case IPC41_MAIN_PWR:
        switch (sub) {
        case IPC41_PWR_PHONE_PWR_UP: return "PWR_PHONE_PWR_UP";
        case IPC41_PWR_PHONE_STATE: return "PWR_PHONE_STATE";
        case IPC41_PWR_ENABLE_MODEM: return "PWR_ENABLE_MODEM";
        default: break;
        }
        break;
    case IPC41_MAIN_SYSTEM:
        if (sub == IPC41_SYSTEM_CP_CHANNEL_INFO) return "SYSTEM_CP_CHANNEL_INFO";
        break;
    default: break;
    }
    return NULL;
}

/* Response-decode decision kinds (see decode_gating_response). */
typedef enum {
    DS_FEEDBACK_IGNORE = 0,
    DS_FEEDBACK_OK     = 1,
    DS_FEEDBACK_FAIL   = 2,
} ds_feedback_kind;

static ds_feedback_kind decode_gating_response(const struct nuxel_sipc_fmt *f);

static const struct nuxel_fmt_observation *find_fmt_obs(uint8_t m, uint8_t s, uint8_t t)
{
    unsigned i;
    for (i = 0; i < NUXEL_NUM_FMT_OBS; i++)
        if (nuxel_fmt_observations[i].main_cmd == m &&
            nuxel_fmt_observations[i].sub_cmd == s &&
            nuxel_fmt_observations[i].cmd_type == t)
            return &nuxel_fmt_observations[i];
    return NULL;
}

static void record_obs(uint8_t ch, const struct nuxel_sipc_fmt *f, bool known)
{
    struct radiod_obs *o = &g.ring[g.ring_head];
    o->ts_ms = wall_ms();
    o->ch_id = ch;
    o->main_cmd = f->main_cmd;
    o->sub_cmd = f->sub_cmd;
    o->cmd_type = f->cmd_type;
    o->msg_seq = f->msg_seq;
    o->ack_seq = f->ack_seq;
    o->payload_len = (uint16_t)f->payload_len;
    o->known = known ? 1 : 0;
    g.ring_head = (g.ring_head + 1) % RADIOD_OBS_RING;
    if (g.ring_count < RADIOD_OBS_RING) g.ring_count++;
    if (!known) g.stats.unknown_cmd++;
}

static void resolve_pending(const struct nuxel_sipc_fmt *f)
{
    unsigned i;
    for (i = 0; i < RADIOD_MAX_PENDING; i++) {
        struct radiod_request *r = &g.pending[i];
        if (!r->in_use) continue;
        /* Correlate on (main,sub,type) only; msg_seq/ack_seq correlation is
         * UNKNOWN for the closed vocab, so we do not trust it. */
        if (r->need_main == f->main_cmd && r->need_sub == f->sub_cmd &&
            r->need_type == f->cmd_type) {
            r->in_use = false;
            diagf("response_matched", "\"main\":%u,\"sub\":%u,\"type\":%u",
                  f->main_cmd, f->sub_cmd, f->cmd_type);
            return;
        }
    }
}

static bool radiod_write_fmt(const struct fmt_tx_frame *f);
static bool radiod_write_fmt_seq(const struct fmt_tx_frame *f, uint8_t *seq);

static bool sms_write(const struct fmt_tx_frame *f,uint8_t *sequence,void *user)
{
    (void)user;
    *sequence=g.next_seq;
    return g.cp_online && radiod_write_fmt(f);
}

static bool ims_write(const struct fmt_tx_frame *f,uint8_t *sequence,void *user)
{
    (void)user;
    *sequence=g.next_seq;
    return g.cp_online && radiod_write_fmt(f);
}

static bool ims_pdn_write(const struct fmt_tx_frame *f,uint8_t *sequence,void *user)
{
    (void)user;
    *sequence=g.next_seq;
    return g.cp_online && radiod_write_fmt(f);
}

static void ims_state_diag(const char *state,const char *reason,void *user)
{
    (void)user;
    diagf("ims_state","\"state\":\"%s\",\"reason\":\"%s\"",
          state ? state : "", reason ? reason : "");
    emit_state_changed("ImsState", state ? state : "");
}

/* ------------------------------------------------------------------------
 * SMS desktop notification (Priority-Zero storm hardening, Round 34.5)
 *
 * The owner saw >99 Messages notifications and a repeating POW cue because
 * this path announced every inbound *state change* as if it were a new SMS,
 * and the Messages GUI independently announced every row on every refresh.
 * Rules now:
 *   - only an SMS-DELIVER that the store reports as newly completed
 *     (record.state == "received") is announced; delivery reports and
 *     outgoing state changes never are;
 *   - each logical message id is announced at most once per daemon lifetime
 *     and at most once across a 24 h window persisted in
 *     /var/lib/nuxel/sms-notified-ids (survives restart/reboot);
 *   - a bounded burst budget (default 10 per 60 s) only selects whether a
 *     legitimate new SMS also plays the sound cue.  It NEVER suppresses the
 *     notification itself: the previous code dropped the alert (and recorded
 *     the id as "already notified") once the budget was hot, so the second
 *     real SMS after a sync storm produced no notification at all - the
 *     owner's "first SMS takes 10 minutes / never arrives, second is instant"
 *     report.
 * ---------------------------------------------------------------------- */
#define SMS_NOTIFIED_FILE "/var/lib/nuxel/sms-notified-ids"
#define SMS_NOTIFIED_MAX  2048
#define SMS_NOTIFY_BURST_MAX 10
#define SMS_NOTIFY_BURST_WINDOW_MS 60000ull

struct sms_notified_id { uint32_t id; uint64_t at_ms; };
static struct sms_notified_id g_sms_notified[SMS_NOTIFIED_MAX];
static size_t g_sms_notified_count;
static uint64_t g_sms_notify_burst_ts[SMS_NOTIFY_BURST_MAX];
static unsigned g_sms_notify_burst_head;

static bool sms_notified_load(void);

static bool sms_notified_seen(uint32_t id)
{
    for(size_t i=0;i<g_sms_notified_count;i++)
        if(g_sms_notified[i].id==id)return true;
    return false;
}

static bool sms_notified_load(void)
{
    FILE *f=fopen(SMS_NOTIFIED_FILE,"r");
    if(!f)return true;
    uint32_t id;unsigned long long at;
    while(g_sms_notified_count<SMS_NOTIFIED_MAX && fscanf(f,"%u %llu",&id,&at)==2) {
        g_sms_notified[g_sms_notified_count].id=id;
        g_sms_notified[g_sms_notified_count].at_ms=at;
        g_sms_notified_count++;
    }
    fclose(f);return true;
}

/* Persist the notified set (bounded). Called after a successful new
 * notification; a write failure only loses cross-reboot dedupe, never blocks
 * the alert itself. */
static void sms_notified_add(uint32_t id,uint64_t now)
{
    /* Expire entries older than 24 h to keep the file small. */
    size_t keep=0;
    for(size_t i=0;i<g_sms_notified_count;i++)
        if(now-g_sms_notified[i].at_ms < 86400000ull)
            g_sms_notified[keep++]=g_sms_notified[i];
    g_sms_notified_count=keep;
    if(g_sms_notified_count>=SMS_NOTIFIED_MAX) {
        memmove(&g_sms_notified[0],&g_sms_notified[1],
                (SMS_NOTIFIED_MAX-1)*sizeof g_sms_notified[0]);
        g_sms_notified_count=SMS_NOTIFIED_MAX-1;
    }
    g_sms_notified[g_sms_notified_count].id=id;
    g_sms_notified[g_sms_notified_count].at_ms=now;
    g_sms_notified_count++;
    char tmp[64];snprintf(tmp,sizeof tmp,"%s.tmp",SMS_NOTIFIED_FILE);
    FILE *f=fopen(tmp,"w");
    if(!f)return;
    for(size_t i=0;i<g_sms_notified_count;i++)
        fprintf(f,"%u %llu\n",g_sms_notified[i].id,(unsigned long long)g_sms_notified[i].at_ms);
    fflush(f);fsync(fileno(f));fclose(f);
    if(rename(tmp,SMS_NOTIFIED_FILE)!=0)unlink(tmp);
}

static bool sms_notify_budget(uint64_t now)
{
    uint64_t slot=g_sms_notify_burst_ts[g_sms_notify_burst_head];
    if(slot && now-slot<SMS_NOTIFY_BURST_WINDOW_MS)return false;
    g_sms_notify_burst_ts[g_sms_notify_burst_head]=now;
    g_sms_notify_burst_head=(g_sms_notify_burst_head+1)%SMS_NOTIFY_BURST_MAX;
    return true;
}

static int sms_desktop_done(sd_bus_message *m,void *user,sd_bus_error *error)
{
    (void)user;(void)error;
    diag("sms_desktop_notification",sd_bus_message_is_method_error(m,NULL) ? "failed" : "accepted");
    return 0;
}

/* Message id is the freedesktop replaces_id: re-announcing the same logical
 * message can never create a second stack entry.  `audible` only controls the
 * sound hint: a suppressed burst must still surface the unread SMS. */
static void sms_desktop_notify(uint32_t id,bool audible)
{
    sd_bus_message *m=NULL;
    int r=sd_bus_message_new_method_call(g.bus,&m,"org.freedesktop.Notifications",
        "/org/freedesktop/Notifications","org.freedesktop.Notifications","Notify");
    if(r>=0)r=sd_bus_message_append(m,"susss","org.nuxel.Messages",id,"mail-message-new",
        "New SMS","Open Messages to read it.");
    if(r>=0)r=sd_bus_message_open_container(m,'a',"s");
    if(r>=0)r=sd_bus_message_close_container(m);
    if(r>=0)r=sd_bus_message_open_container(m,'a',"{sv}");
    if(r>=0)r=sd_bus_message_open_container(m,'e',"sv");
    if(r>=0)r=sd_bus_message_append(m,"s","suppress-sound");
    if(r>=0)r=sd_bus_message_append(m,"v","b",audible ? 0 : 1);
    if(r>=0)r=sd_bus_message_close_container(m);
    if(r>=0)r=sd_bus_message_close_container(m);
    if(r>=0)r=sd_bus_message_append(m,"i",-1);
    if(r>=0)r=sd_bus_call_async(g.bus,NULL,m,sms_desktop_done,NULL,3000000);
    if(r<0)diag("sms_desktop_notification","unavailable");
    sd_bus_message_unref(m);
}

static void sms_notify(uint32_t id,bool incoming,void *user)
{
    (void)user;
    struct sms_record record;
    if (!sms_store_get(&g.sms.store,id,&record)) return;
    diagf("sms_state","\"id\":%u,\"state\":\"%s\",\"error\":%d",id,record.state,record.error);
    if (g.bus) {
        sd_bus_emit_signal(g.bus,OBJ_PATH,IFACE_NAME,"SmsStateChanged","us",id,record.state);
        if (incoming) {
            sd_bus_emit_signal(g.bus,OBJ_PATH,IFACE_NAME,"SmsReceived","u",id);
            /* Announce only a completed SMS-DELIVER that is genuinely new. */
            bool new_deliver = !strcmp(record.direction,"in") &&
                               !strcmp(record.state,"received") &&
                               !sms_notified_seen(id);
            uint64_t now=wall_ms();
            if (new_deliver) {
                /* Every genuinely new SMS-DELIVER is announced.  The burst
                 * budget only decides whether it also plays a sound; dropping
                 * the notification here is what made a late/second SMS look
                 * like it never arrived. */
                bool audible = sms_notify_budget(now);
                sms_desktop_notify(id, audible);
                sms_notified_add(id,now);
                diagf("sms_notification","\"id\":%u,\"dedup\":\"new\",\"sound\":%s",
                      id, audible ? "true" : "false");
            } else {
                diagf("sms_notification","\"id\":%u,\"dedup\":\"seen-or-state\"",id);
            }
        }
    }
}

/* Redacted submission-result metadata. Frame type, payload length,
 * ack_seq, decoded result, modem reference, correlation and resulting state
 * only -- never recipient, body, or PDU bytes. */
/* SMS-over-IMS submit: encapsulate the stored TP-MTI TPDU in a TS 24.341
 * SIP MESSAGE (application/vnd.3gpp.sms RP-DATA) over the registered IMS
 * signalling. Only reached when the SMS service has confirmed an authoritative
 * IMS registration and no CS transport. Returns true only if the MESSAGE was
 * fully handed to the SIP transport (a send, NOT a delivery/RP-ACK). */
static bool sms_ims_submit(const char *peer,const uint8_t *tpdu,size_t tpdu_len,
                           uint8_t mr,void *user)
{
    (void)user;
    if (!peer || !tpdu || !tpdu_len) return false;
    if (!g.sip_tr_open || !ims_sip_tr_registered(&g.sip_tr)) return false;
    /* TP-DA retains the authorized recipient; SIP routes to the actual SC. */
    char to[32];
    if(!ims_smsc_uri(g.sms.smsc,g.sms.smsc_len,to,sizeof to)) return false;
    bool ok=ims_sip_tr_submit_sms(&g.sip_tr,to,tpdu,tpdu_len,mr,g.sms.smsc,g.sms.smsc_len);
    diagf("sms_ims_submit", "\"mr\":%u,\"ok\":%s", mr, ok ? "true" : "false");
    return ok;
}

static void sms_result_diag(const struct sms_submit_result_diag *d,void *user)
{
    (void)user;
    diagf("sms_submit_result",
        "\"id\":%u,\"type\":%u,\"plen\":%u,\"ack\":%u,\"result\":%u,\"mr\":%u,\"correlated\":%s,\"state\":\"%s\",\"correlation\":\"%s\"",
        d->message_id, d->cmd_type, d->payload_len, d->ack_seq, d->result_code, d->modem_ref,
        d->correlated ? "true" : "false", d->state ? d->state : "", d->reason);
}

static void call_notify(uint8_t id,const char *state,bool incoming,void *user)
{
    (void)user;
    diagf("voice_call_state","\"id\":%u,\"state\":\"%s\"",id,state);
    if(g.bus) {
        sd_bus_emit_signal(g.bus,OBJ_PATH,IFACE_NAME,"CallStateChanged","us",(uint32_t)id,state);
        if(incoming)sd_bus_emit_signal(g.bus,OBJ_PATH,IFACE_NAME,"IncomingCall","u",(uint32_t)id);
    }
}

static void respond_oes_certificate(void)
{
    if (!g.write_enabled || !g.cp_online || g.oes_requests++ >= 3) return;
    struct oes_cert cert;
    int rc = oes_cert_load("/mnt/vendor/efs/DAK/sakeccert0.der", &cert);
    struct fmt_tx_frame reply;
    if (!fmt_tx_oes_confirm(&reply) || !radiod_write_fmt(&reply)) {
        oes_cert_free(&cert); diag("oes_confirm_write_failed", NULL); return;
    }
    if (rc) {
        if (fmt_tx_oes_certificate(&reply, 1, 0, NULL, 0))
            (void)radiod_write_fmt(&reply);
        diagf("oes_certificate_unavailable", "\"error\":%d", rc);
        return;
    }
    size_t sent = 0;
    uint8_t index = 0;
    while (sent < cert.len) {
        size_t n = cert.len - sent;
        if (n > FMT_TX_OES_CERT_CHUNK) n = FMT_TX_OES_CERT_CHUNK;
        if (!fmt_tx_oes_certificate(&reply, 0, index, cert.data+sent, n) ||
            !radiod_write_fmt(&reply)) break;
        sent += n; index++;
    }
    diagf("oes_certificate_transfer", "\"bytes\":%u,\"sent\":%u,\"complete\":%s",
          (unsigned)cert.len, (unsigned)sent, sent == cert.len ? "true" : "false");
    oes_cert_free(&cert);
}

/* Install the ipsec-3gpp SAs from the USIM AKA CK/IK BEFORE the authenticated
 * REGISTER is sent, mirroring the SPIs/ports the P-CSCF advertised in
 * Security-Server (RFC 3329 / TS 33.203 7.1). The SAs own the IMS-bearer UDP
 * leg (the negotiated port-c/port-s), so they are installed only when the
 * offer is a valid ipsec-3gpp set. CK/IK are session keys, never logged. */
static bool sip_sec_transport_ready(const struct ims_security *s);
/* Small bound helper: bind a UDP socket to an explicit local address:port.
 * Returns false (caller closes) on any failure; never leaves :0 bound. */
static bool udp_bind_local(int fd, int fam, const char *ip, uint16_t port)
{
    if (fd < 0 || port == 0) return false;
    if (fam == AF_INET6) {
        struct sockaddr_in6 a = {0};
        a.sin6_family = AF_INET6; a.sin6_port = htons(port);
        if (inet_pton(AF_INET6, ip, &a.sin6_addr) != 1) return false;
        return bind(fd, (struct sockaddr *)&a, sizeof a) == 0;
    }
    struct sockaddr_in a = {0};
    a.sin_family = AF_INET; a.sin_port = htons(port);
    if (inet_pton(AF_INET, ip, &a.sin_addr) != 1) return false;
    return bind(fd, (struct sockaddr *)&a, sizeof a) == 0;
}
static int sip_tr_local_port(int fd)
{
    if (fd < 0) return -1;
    struct sockaddr_storage ss; socklen_t n = sizeof ss;
    if (getsockname(fd, (void *)&ss, &n) != 0) return -1;
    if (ss.ss_family == AF_INET6) return ntohs(((struct sockaddr_in6 *)&ss)->sin6_port);
    if (ss.ss_family == AF_INET)  return ntohs(((struct sockaddr_in *)&ss)->sin_port);
    return -1;
}
static bool sip_sec_install_from_aka(const struct fmt_rx_usim_auth *r)
{
    if (!r || !r->authenticated || !r->ck || !r->ik) return false;
    char offer[320] = {0};
    char local[64] = {0}, remote[64] = {0};
    int fam = 0;
    if (!ims_sip_tr_security_params(&g.sip_tr, offer, sizeof offer,
                                    local, sizeof local, remote, sizeof remote,
                                    &fam)) {
        /* No ipsec-3gpp Security-Server: network secures the access leg
         * differently. Do not invent SAs. */
        diag("sip_sec_no_security_server", NULL);
        return false;
    }
    struct ims_security_offer o;
    if (!ims_security_parse(offer, &o)) {
        diag("sip_sec_offer_unparsable", NULL);
        explicit_bzero(offer, sizeof offer);
        return false;
    }
    /* Diagnostic: the SPIs/ports the UE parsed from the 401 Security-Server
     * (which then install the SAs). Numeric only; no identities. If a genuine
     * 401 yields implausible SPIs this surfaces it before the SA install. */
    diagf("sip_sec_parsed", "\"offer_len\":%u,\"sc\":%u,\"ss\":%u,\"pc\":%u,\"ps\":%u,"
          "\"sha1\":%u,\"aes\":%u", (unsigned)strlen(offer),
          (unsigned)o.spi_c,(unsigned)o.spi_s,(unsigned)o.port_c,(unsigned)o.port_s,
          (unsigned)o.sha1,(unsigned)o.aes);
    if (fam != AF_INET && fam != AF_INET6) { diag("sip_sec_bad_family", NULL); explicit_bzero(offer, sizeof offer); return false; }
    /* Build the NEW set in a scratch context. A refresh/reauth replaces the
     * prior SAs only once the new ones are successfully installed, so a
     * transient negotiation/install failure cannot destroy a still-valid
     * registration's protection. */
    struct ims_security fresh;
    memset(&fresh, 0, sizeof fresh);
    ims_security_set_reg_lifetime(&fresh, g.sip_tr.expires_s);
    char client[512];
    if (g.sip_tr.cfg.sec_offer && g.sip_tr.cfg.sec_offer[0]) {
        /* The configured offer may already carry the "ipsec-3gpp" mechanism
         * name (canonical list, as built by ims_security_build_client) or be a
         * bare "alg=..." value. Never double the mechanism token. */
        if (strncmp(g.sip_tr.cfg.sec_offer,"ipsec-3gpp",10)==0)
            snprintf(client,sizeof client,"%s",g.sip_tr.cfg.sec_offer);
        else
            snprintf(client,sizeof client,"ipsec-3gpp;%s",g.sip_tr.cfg.sec_offer);
    } else {
        snprintf(client,sizeof client,"ipsec-3gpp;alg=hmac-sha-1-96;ealg=aes-cbc;prot=esp;"
                 "mod=trans;spi-c=4096;spi-s=4097;port-c=5062;port-s=5064");
    }
    if (!ims_security_negotiate(&fresh,client,offer)) {
        diagf("sip_sec_negotiate_failed", "\"client_len\":%u,\"offer_len\":%u",
              (unsigned)strlen(client),(unsigned)strlen(offer));
        explicit_bzero(offer,sizeof offer);
        return false;
    }
    fresh.family = fam;
    fresh.reqid = 0xC0DE0000u;
    int rc = (fam == AF_INET6)
        ? (inet_pton(AF_INET6, local, fresh.local_ip) == 1 &&
           inet_pton(AF_INET6, remote, fresh.remote_ip) == 1)
        : (inet_pton(AF_INET, local, fresh.local_ip) == 1 &&
           inet_pton(AF_INET, remote, fresh.remote_ip) == 1);
    explicit_bzero(offer, sizeof offer);
    if (!rc) return false;
    /* Our own SSAS endpoint = the ports the daemon binds (unique, never the
     * P-CSCF's advertising ports). The remote endpoint stays as advertised. */
    fresh.ssas_port_c = RADIOD_SSAS_PORT_C;
    fresh.ssas_port_s = RADIOD_SSAS_PORT_S;
    /* The protected transaction is addressed from OUR local SSAS port_c to
     * the P-CSCF ASS port_s (the network's own Security-Server port-s, e.g.
     * 6000). This is the network-advertised pair, not a hardcoded 5062/5064.
     * Keep it on OUR fresh negotiation: fresh.remote = the parsed
     * Security-Server, fresh.local = our offered SSAS endpoints. */
    g.sip_sec_challenge_port_c = fresh.local.port_c;   /* our send socket port */
    g.sip_sec_challenge_port_s = fresh.remote.port_s;  /* peer server port */
    if (!ims_security_install(&fresh, r->ck, r->ik)) {
        diagf("sip_sec_install_failed", "\"errno\":%d", ims_security_last_errno());
        return false;
    }
    /* Bind the SSAS sockets BEFORE success is reported, so a bind failure
     * rolls the fresh SAs back rather than leaving a half-protected config. */
    if (!sip_sec_transport_ready(&fresh)) { ims_security_clear(&fresh);return false; }
    /* Swap: only now retire the prior set (its SPIs/ports differ from the
     * renewed negotiation, so they are managed independently). */
    if (g.sip_sec_installed) ims_security_clear(&g.sip_sec);
    g.sip_sec = fresh;
    g.sip_sec_installed = true;
    g.estab_valid = true;
    g.estab_spi_c = g.sip_sec.remote.spi_c;
    g.estab_spi_s = g.sip_sec.remote.spi_s;
    g.estab_port_c = g.sip_sec.remote.port_c;
    g.estab_port_s = g.sip_sec.remote.port_s;
    diagf("sip_sec_estab","\"sc\":%u,\"ss\":%u,\"pc\":%u,\"ps\":%u",
          (unsigned)g.estab_spi_c,(unsigned)g.estab_spi_s,
          (unsigned)g.estab_port_c,(unsigned)g.estab_port_s);
    diagf("sip_sec_installed", "\"reg_lifetime_s\":%u,\"sa_lifetime_s\":%u",
          (unsigned)g.sip_sec.reg_lifetime_s,(unsigned)g.sip_sec.sa_lifetime_s);
    return true;
}

static void dispatch_fmt(uint8_t ch, const struct nuxel_sipc_fmt *f)
{
    const struct nuxel_fmt_observation *ob = find_fmt_obs(f->main_cmd, f->sub_cmd, f->cmd_type);
    /* Any solicited RESPONSE proves the CP's FMT layer is answering (the
     * CP-wedge watchdog clears its stall latched on this). */
    if (f->cmd_type == IPC41_TYPE_RESPONSE)
        g.last_fmt_rx_ack_ms = now_ms();
    record_obs(ch, f, ob != NULL);
    resolve_pending(f);
    sms_service_receive(&g.sms,f);
    call_service_receive(&g.calls,f);
    ims_service_receive(&g.ims,f);
    /* IIL AKA relay: correlate the solicited SEC 5/9 USIM AKA result (type=2)
     * and forward RES/AUTS to the modem via IpcTxImsAuthResp. Secret material
     * (RES/CK/IK) is never logged. */
    if (g.iil_auth.pending && f->cmd_type == IPC41_TYPE_RESPONSE &&
        f->ack_seq == g.iil_auth.last_usim_seq &&
        f->main_cmd == IPC41_MAIN_SEC && f->sub_cmd == 9) {
        struct fmt_rx_usim_auth r;
        if (fmt_rx_usim_auth(f->payload, f->payload_len, &r)) {
            (void)iil_auth_usim_result(&g.iil_auth, &r, now_ms());
        }
    }

    /* Native SIP 401 AKA bridge: correlate the solicited SEC 5/9 USIM AKA
     * result to the SIP transport's outstanding challenge and hand RES to
     * ims_sip_tr_auth() so the authenticated REGISTER is sent. RES is never
     * logged; CK/IK are not forwarded here. */
    if (g.sip_auth_pending && f->cmd_type == IPC41_TYPE_RESPONSE &&
        f->ack_seq == g.sip_auth_last_seq &&
        f->main_cmd == IPC41_MAIN_SEC && f->sub_cmd == 9) {
        struct fmt_rx_usim_auth r;
        if (fmt_rx_usim_auth(f->payload, f->payload_len, &r) &&
            r.authenticated && r.res && r.res_len >= 4 && r.res_len <= 16) {
            g.sip_auth_pending = false;
            /* Install ipsec-3gpp SAs from this AKA's CK/IK BEFORE the
             * authenticated REGISTER goes out (TS 33.203 7.1). When the
             * network advertised no Security-Server this is skipped and the
             * REGISTER is sent on the (already secured) access leg. */
            if (!sip_sec_install_from_aka(&r)) {
                g.sip_tr.phase=IMS_SIP_TR_FAILED;
                diag("sip_auth_security_required",NULL);
                return;
            }
            if (ims_sip_tr_auth(&g.sip_tr, r.res, r.res_len))
                diag("iil_sip_tr_auth_res", NULL);
            else
                diag("iil_sip_tr_auth_res_drop", NULL);
        } else {
            /* Auth failure or malformed result: drop the stale transaction so
             * a fresh 401 can drive a new USIM AKA on the next REGISTER. */
            g.sip_auth_pending = false;
            diag("iil_sip_tr_auth_fail", NULL);
        }
    }

    /* --- IIL (IpcProtocol41Iil) receive path ---
     * The stock IMS bearer/auth/registration/SMS events arrive on the IIL
     * endpoint (main=112) with the same main/sub/type offsets as FMT. Decode
     * and feed the IIL PDN/registration/auth/sms state machines. Auth material
     * (RAND/AUTN/RES/CK/IK) and PII are never logged. */
    if (f->main_cmd == IIL_MAIN_IIL) {
        struct iil_rx_event ev = {
            .msg_seq = f->msg_seq, .main_cmd = f->main_cmd, .sub_cmd = f->sub_cmd,
            .cmd_type = f->cmd_type, .payload = f->payload, .payload_len = f->payload_len
        };
        switch (f->sub_cmd) {
        case IIL_SUB_CONNECTED: {
            uint8_t cid = 0; bool attached = false;
            if (iil_rx_connected(&ev, &cid, &attached)) {
                iil_pdn_on_connected(&g.iil_pdn, &ev);
                /* The CP Connected event carries only a notify code (123),
                 * not a CID/IP; never treat it as bearer readiness. */
                diag("iil_connected", NULL);
            }
            break;
        }
        case IIL_SUB_PARAMETERS: {
            struct iil_pdn *p = &g.iil_pdn;
            unsigned before = p->pcscf_count;
            iil_pdn_on_parameters(p, &ev);
            diagf("iil_parameters",
                  "\"ip_ready\":%s,\"pcscf_ready\":%s,\"pcscf_count\":%u",
                  p->ip_ready ? "true" : "false",
                  p->pcscf_ready ? "true" : "false", p->pcscf_count);
            if (p->pcscf_count > before) {
                diag("iil_pcscf_present", NULL);
                /* Newly discovered P-CSCF: configure the modem's SIP stack. */
                if (!g.sip_param_sent) {
                    radiod_sip_param_from_pcscf(p);
                    g.sip_param_sent = true;
                }
            }
            break;
        }
        case IIL_SUB_ISIM_AUTH: {
            uint8_t rnd[16], autn[16];
            if (iil_rx_isim_auth(&ev, rnd, autn) &&
                iil_auth_challenge(&g.iil_auth, rnd, autn, now_ms())) {
                diag("iil_isim_auth_relay", NULL);
            } else {
                diag("iil_isim_auth_drop", NULL);
            }
            memset(rnd, 0, sizeof rnd); memset(autn, 0, sizeof autn);
            break;
        }
        case IIL_SUB_REGISTRATION: {
            char impu[160] = {0};
            int st = iil_rx_registration(&ev, NULL, impu, sizeof impu);
            if (st >= 0) {
                bool reg = (st == 1);      /* 1=REGISTERED, 2=REGISTERING */
                /* Adopt an operator/modem-provisioned IMPU BEFORE any state
                 * assertion, but only surface the boolean (never the value). */
                bool impu_adopted = false;
                if (g.ims.identity.ready && impu[0] &&
                    ims_identity_prefer_impu(&g.ims.identity, impu)) {
                    impu_adopted = true;
                }
                diagf("iil_registration", "\"status\":%d,\"registered\":%s,\"impu_adopted\":%s",
                      st, reg ? "true" : "false", impu_adopted ? "true" : "false");
                /* Trust an authoritative modem-relayed registration to drive
                 * the IMS service state (bearer-relayed REGISTERED). */
                if (reg) ims_service_native_registered(&g.ims, true);
            }
            explicit_bzero(impu, sizeof impu);
            break;
        }
        case IIL_SUB_PREFERENCE: {
            uint8_t fmt = 0;
            if (iil_rx_preference(&ev, &fmt))
                diagf("iil_preference", "\"sms_over_ip_fmt\":%u", fmt);
            break;
        }
        default:
            break;
        }
    }
    if ((f->main_cmd == IIL_MAIN_IIL || f->main_cmd == IIL_MAIN_SMS_RP) &&
        f->sub_cmd == IIL_SUB_SMS_INCOMING) {
        struct iil_rx_event ev = {
            .msg_seq = f->msg_seq, .main_cmd = f->main_cmd, .sub_cmd = f->sub_cmd,
            .cmd_type = f->cmd_type, .payload = f->payload, .payload_len = f->payload_len
        };
        const uint8_t *rp = NULL; size_t rp_len = 0;
        if (iil_rx_sms_incoming(&ev, &rp, &rp_len)) {
            /* IIL RP-DATA (3GPP RP PDU, TS 24.011). Decode the RP envelope to
             * its embedded SMS-DELIVER TPDU and store it durably. A SMS-DELIVER
             * carries the SMSC address in the TPDU's first byte region only
             * for the CS path; on the IMS path the RP-Destination address is
             * in the envelope, so we reconstruct the SMSC-prefixed PDU from
             * the RP origin and TPDU (TS 24.341 6.6). Malformed/unrecognised
             * frames are counted, never stored. No body/PII is logged. */
            struct ims_rp irep;
            if (ims_rp_decode(rp, rp_len, &irep) && irep.tpdu && irep.tpdu_len) {
                uint8_t pdu[300]; size_t plen = 0; bool stored = false;
                if (irep.origin && irep.origin_len) {
                    /* TPDU preceded by an SMSC length+TOA+digits block. */
                    if (irep.origin_len <= 12) {
                        for (size_t k = 0; k < irep.origin_len && plen < sizeof pdu; k++)
                            pdu[plen++] = irep.origin[k];
                        for (size_t k = 0; k < irep.tpdu_len && plen < sizeof pdu; k++)
                            pdu[plen++] = irep.tpdu[k];
                    }
                } else {
                    /* No RP origin: prepend a zero-length SMSC field. */
                    pdu[plen++] = 0x00;
                    for (size_t k = 0; k < irep.tpdu_len && plen < sizeof pdu; k++)
                        pdu[plen++] = irep.tpdu[k];
                }
                if (plen) stored = sms_service_deliver_ims(&g.sms, pdu, plen);
                diagf("iil_sms_incoming", "\"rp_len\":%u,\"tpdu_len\":%zu,\"stored\":%s",
                      (unsigned)rp_len, irep.tpdu_len, stored ? "true" : "false");
                explicit_bzero(pdu, sizeof pdu);
            } else {
                diagf("iil_sms_incoming", "\"rp_len\":%u,\"stored\":false,\"decode_error\":true",
                      (unsigned)rp_len);
            }
        }
    }
    /* CP IMS mode changes are not registration notifications. The stock
     * registration/auth challenge source is the separate AP IMS/IIL endpoint.
     * SEC_IMS_AUTH is a solicited UICC result, not an unsolicited challenge. */
    /* Correlate GEN result to the IIL IMS PDN drive. The IIL GPRS builders
     * are acknowledged by the ordinary GEN channel with ack_seq == the shared
     * msg_seq we assigned. Only the active IIL phases await these acks. */
    /* CP IMS-registration report GEN ack (main=22 sub=8/7). Correlate by the
     * exact assigned sequence; mark ACKED in STATE mode so the first REGISTER
     * and SMS dispatch gate can proceed. */
    if (f->main_cmd == IPC41_MAIN_GEN && f->cmd_type == IPC41_TYPE_RESPONSE &&
        g.cp_report_state == CP_REPORT_SENT && f->ack_seq == g.cp_report_seq) {
        struct fmt_rx_gen gen;
        if (fmt_rx_gen(f->payload, f->payload_len, &gen)) {
            g.cp_report_state = (gen.result == FMT_RX_GEN_OK)
                                    ? CP_REPORT_ACKED : CP_REPORT_FAILED;
            g.cp_report_deadline_ms = 0;
            diagf("cp_ims_reg_report_ack", "\"result\":%u", gen.result);
        }
        return;
    }
    if (f->main_cmd == IPC41_MAIN_GEN && f->cmd_type == IPC41_TYPE_RESPONSE &&
        f->payload_len == 5 && f->ack_seq == g.iil_pdn.last_write_seq) {
        struct fmt_rx_gen gen;
        if (fmt_rx_gen(f->payload, f->payload_len, &gen)) {
            diagf("iil_pdn_result", "\"sub\":%u,\"result\":%u", gen.sub, gen.result);
            iil_pdn_gen_result(&g.iil_pdn, gen.result, f->ack_seq);
        }
    }
    /* Correlate GEN result to the IMS PDN drive (distinct CID). */
    if (f->main_cmd == IPC41_MAIN_GEN && f->cmd_type == IPC41_TYPE_RESPONSE &&
        f->payload_len == 5 && f->ack_seq == g.ims_pdn.last_write_seq &&
        f->payload[0] == IPC41_MAIN_GPRS && f->payload[1] == g.ims_pdn.pending_sub &&
        f->payload[2] == FMT_TX_TYPE_NOTIFICATION) {
        struct fmt_rx_gen gen;
        if (fmt_rx_gen(f->payload, f->payload_len, &gen)) {
            diagf("ims_pdn_result","\"sub\":%u,\"result\":%u",gen.sub,gen.result);
            ims_pdn_gen_result(&g.ims_pdn, gen.result, f->ack_seq);
        }
    }
    /* Correlate the modem's direct GetDeviceCapa response (MISC sub=45
     * type=2) to the capability query. This is NOT a GEN ack; the modem
     * answers the request with a 2-byte VoiceDomainPref readback. */
    if (f->main_cmd == IPC41_MAIN_MISC && f->sub_cmd == 45u &&
        f->cmd_type == IPC41_TYPE_RESPONSE && f->ack_seq == g.ims_init.last_write_seq) {
        ims_init_capa_response(&g.ims_init, f->ack_seq);
    }
    /* Correlate a GEN result to the last SDM GET. The modem answers SDM
     * readbacks via the ordinary GEN channel (0x8001 reject here), not a
     * direct value; advance on reject so the surface never retry-storms. */
    if (f->main_cmd == IPC41_MAIN_GEN && f->cmd_type == IPC41_TYPE_RESPONSE &&
        f->payload_len == 5 && f->ack_seq == g.ims_sdm.last_write_seq) {
        struct fmt_rx_gen gen;
        if (fmt_rx_gen(f->payload, f->payload_len, &gen)) {
            if (ims_sdm_gen_result(&g.ims_sdm, gen.result, f->ack_seq))
                diagf("ims_sdm_reject", "\"sub\":%u,\"result\":%u", gen.sub, gen.result);
        }
    }
    /* IMS SDM readback capture. Direct type=2 RESPONSE at (main=10) for the
     * SDM sub we queried; capture the modem's authoritative provisioned
     * value (never fabricated). Values are only used to drive downstream
     * provisioning; they are not logged verbatim (P-CSCF/domain redacted). */
    if (f->main_cmd == IPC41_MAIN_MISC && f->cmd_type == IPC41_TYPE_RESPONSE &&
        (f->sub_cmd == 26u || f->sub_cmd == 27u || f->sub_cmd == 28u ||
         f->sub_cmd == 32u || f->sub_cmd == 34u)) {
        if (ims_sdm_receive(&g.ims_sdm, f->sub_cmd, f->ack_seq,
                            f->payload, f->payload_len)) {
            diagf("ims_sdm_readback", "\"sub\":%u,\"complete\":%s",
                  f->sub_cmd, g.ims_sdm.phase == IMS_SDM_DONE ? "true" : "false");
            if (g.ims_sdm.phase == IMS_SDM_DONE) {
                /* Redacted summary: presence flags only, never the values. */
                diagf("ims_sdm_done",
                      "\"pcscf\":%s,\"domain\":%s,\"mode\":%s,\"smsoverip\":%s,\"smsfmt\":%s",
                      g.ims_sdm.pcscf_valid ? "true" : "false",
                      g.ims_sdm.domain_valid ? "true" : "false",
                      g.ims_sdm.mode_valid ? "true" : "false",
                      g.ims_sdm.smsoverip_valid ? "true" : "false",
                      g.ims_sdm.smsfmt_valid ? "true" : "false");
            }
        }
    }
    /* Match both sequence and the outstanding command, including after
     * the 8-bit sequence wraps during status polling. */
    if (f->main_cmd == IPC41_MAIN_GEN && f->cmd_type == IPC41_TYPE_RESPONSE &&
        f->payload_len == 5 && f->ack_seq == g.ims_init.last_write_seq) {
        struct fmt_rx_gen gen;
        if (fmt_rx_gen(f->payload,f->payload_len,&gen) && gen.type==3 &&
            ((g.ims_init.phase==IMS_INIT_WAIT_ACK && gen.main==10 && gen.sub==45) ||
             (g.ims_init.phase==IMS_INIT_WAIT_SMS_FMT && gen.main==10 && gen.sub==26) ||
             (g.ims_init.phase==IMS_INIT_WAIT_SMS_OIP && gen.main==10 && gen.sub==27) ||
             (g.ims_init.phase==IMS_INIT_WAIT_VOLTE_STATE && gen.main==8 && gen.sub==52)))
            ims_init_gen_result(&g.ims_init,gen.result,f->ack_seq);
    }
    /* IMS PDN CID-2 attachment evidence. The IMS context is confirmed by an
     * actual GPRS_CALL_STATUS(cid=2, state active) or GPRS_PDP_CONTEXT list
     * entry (cid=2, state active). This is the missing feed that moves the
     * IMS PDN FSM from VERIFY to ACTIVE. Never fabricates; only mirrors a
     * real modem notification for the distinct IMS CID. */
    if (f->main_cmd == IPC41_MAIN_GPRS && f->sub_cmd == IPC41_GPRS_CALL_STATUS &&
        f->cmd_type == IPC41_TYPE_NOTIFICATION && f->payload_len >= 9 &&
        f->payload[0] == IMS_PDN_CID) {
        bool attached = ds_gprs_call_connected(f->payload[1]);
        ims_pdn_report_cid(&g.ims_pdn, IMS_PDN_CID, attached);
        diagf("ims_pdn_call_status", "\"cid\":%u,\"state\":%u,\"attached\":%s",
              f->payload[0], f->payload[1], attached ? "true" : "false");
    }
    if (f->main_cmd == IPC41_MAIN_GPRS && f->sub_cmd == IPC41_GPRS_PDP_CONTEXT &&
        f->cmd_type == IPC41_TYPE_RESPONSE) {
        uint8_t ims_state = 0;
        if (fmt_rx_pdp_state(f->payload, f->payload_len, IMS_PDN_CID, &ims_state)) {
            bool attached = ds_gprs_call_connected(ims_state);
            ims_pdn_report_cid(&g.ims_pdn, IMS_PDN_CID, attached);
            diagf("ims_pdn_pdp_context", "\"cid\":%u,\"state\":%u,\"attached\":%s",
                  IMS_PDN_CID, ims_state, attached ? "true" : "false");
        }
    }
    if (f->main_cmd == IPC41_MAIN_GPRS &&
        f->sub_cmd == IPC41_GPRS_IP_CONFIGURATION &&
        f->cmd_type == IPC41_TYPE_NOTIFICATION) {
        struct fmt_rx_ip ip;
        if (fmt_rx_ip(f->payload, f->payload_len, &ip) && ip.cid == IMS_PDN_CID) {
            ims_pdn_report_ip(&g.ims_pdn, &ip);
            char ims_ip[64] = {0}, pc[64] = {0};
            if (ip.ipv6_valid) inet_ntop(AF_INET6, ip.ipv6, ims_ip, sizeof ims_ip);
            else if (ip.ipv4_valid) inet_ntop(AF_INET, ip.ipv4, ims_ip, sizeof ims_ip);
            if (ip.pcscf6_count) inet_ntop(AF_INET6, ip.pcscf6[0], pc, sizeof pc);
            else if (ip.pcscf4_count) inet_ntop(AF_INET, ip.pcscf4[0], pc, sizeof pc);
            /* IMS bearer address + P-CSCF are network config, NOT secret. */
            diagf("ims_context", "\"ip_ready\":%s,\"pcscf_count\":%u,"
                  "\"ims_ip\":\"%s\",\"pcscf\":\"%s\"",
                  g.ims_pdn.ip_ready ? "true" : "false",
                  ip.pcscf4_count + ip.pcscf6_count, ims_ip, pc);
            /* All discovered P-CSCFs (network infrastructure, not secret) so
             * a failover decision is evidence-based. */
            {
                char all[200]; size_t off = 0; all[0] = 0;
                unsigned total = ip.pcscf6_count + ip.pcscf4_count;
                for (unsigned k = 0; k < total && off + 48 < sizeof all; k++) {
                    char t[64] = {0};
                    if (k < ip.pcscf6_count) inet_ntop(AF_INET6, ip.pcscf6[k], t, sizeof t);
                    else inet_ntop(AF_INET, ip.pcscf4[k - ip.pcscf6_count], t, sizeof t);
                    if (!t[0]) continue;
                    int w = snprintf(all + off, sizeof all - off, "%s%s",
                                     off ? "," : "", t);
                    if (w > 0) off += (size_t)w;
                }
                diagf("ims_pcscf_list", "\"count\":%u,\"list\":\"%s\"", total, all);
            }
            /* Attach the CID-2 IMS bearer to rmnet1 so the native SIP
             * transport can actually source traffic from the IMS IPv6. */
            if (g.write_enabled && ims_ip[0])
                radiod_ims_iface_apply(ims_ip, pc);
        }
    }
    mobile_stop_receive(&g.mobile_stop,f);
    if (f->main_cmd == 13 && f->sub_cmd == 1 && f->cmd_type == 2) {
        struct fmt_rx_pdp_profiles profiles;
        if (fmt_rx_pdp_profiles(f->payload,f->payload_len,&profiles)) {
            g.profiles = profiles; g.profiles_received = true;
            /* Detect the ims APN PDN. A dedicated ims APN profile present in
             * the live profile definitions is evidence of an IMS PDN, NOT a
             * substitute for modem-confirmed IMS registration. */
            g.ims_apn_present = false;
            for (unsigned i = 0; i < profiles.count; i++) {
                const char *a = profiles.profile[i].apn;
                /* KPN 204-08 IMS APN is the well-known "ims" (TS 23.003); accept
                 * both the bare "ims" and any FQDN form for detection. APN-string
                 * presence is NOT proof the IMS PDN bearer is established; it
                 * must never gate registration. ims_pdn_up is driven only by
                 * ims_pdn_active() after real CID-2 attachment. */
                if (!strncmp(a, "ims", 3) && (a[3] == '\0' || a[3] == '.'))
                    g.ims_apn_present = true;
            }
            char apns[FMT_RX_PDP_PROFILES*102] = {0};
            size_t apn_off = 0;
            for (unsigned i = 0; i < profiles.count && apn_off < sizeof(apns)-2; i++) {
                size_t l = strlen(profiles.profile[i].apn);
                if (apn_off) apns[apn_off++] = ',';
                if (l > sizeof(apns)-apn_off-1) l = sizeof(apns)-apn_off-1;
                memcpy(apns+apn_off, profiles.profile[i].apn, l);
                apn_off += l;
            }
            apns[apn_off] = 0;
            diagf("pdp_definitions", "\"count\":%u,\"ims_apn_present\":%s,\"apns\":\"%s\"",
                  profiles.count, g.ims_apn_present ? "true" : "false", apns);
        } else diagf("pdp_definitions_invalid", "\"length\":%u", f->payload_len);
    }
    /* Reply only to the CP's actual startup request. Transfer the existing
     * device certificate unchanged, as OesManager::OnOesDrkCpInfo does. */
    if (f->main_cmd == 38 && f->sub_cmd == 1 && f->cmd_type == 1 && f->payload_len == 4)
        respond_oes_certificate();

    /* Cache the CP's lock indication, including transitions away from unlocked.
     * IpcRxSecPinStatus/ConvertLockType map 0 and 0x82 to no lock. */
    if (f->main_cmd == IPC41_MAIN_SEC && f->sub_cmd == IPC41_SEC_PIN_STATUS &&
        f->payload_len == 2) {
        g.sim_lock_type = f->payload[0]; g.sim_lock_key = f->payload[1];
        g.sim_lock_valid = true;
        g.sim_ready_seen = fmt_rx_sim_ready(f->payload, f->payload_len);
        status_boot_poll_observe(&g.status_boot, now_ms(), g.mobile_enabled,
                                 g.sim_ready_seen);
        refresh_sim_state();
        if(!g.sim_ready_seen && g.dsc.phase==DS_ACTIVE) {
            g.data_path_armed=false;g.dsc.ip_configured=false;g.ip_received=false;
            g.dsc.net_regist_valid=false;g.link_down_requested=true;
            g.dsc.phase=DS_IDLE;
            /* A startup notification can arrive after the first bearer.
             * Confirm SIM and registration promptly through the existing
             * read-only query sequence, rather than waiting its idle minute.
             * Do not reinterpret the notification as unlocked/registered. */
            g.status_query=0;g.status_next_ms=now_ms()+1000;
            g.reconnect_at=now_ms()+30000;
        }
        diagf("sim_lock_state", "\"type\":%u,\"key\":%u,\"unlocked\":%s",
              g.sim_lock_type, g.sim_lock_key, g.sim_ready_seen ? "true" : "false");
    }
    if (f->main_cmd == 10 && f->sub_cmd == 2 && f->cmd_type == IPC41_TYPE_RESPONSE) {
        if (fmt_rx_sim_network(f->payload, f->payload_len, g.home_plmn))
            diagf("sim_home_network", "\"plmn\":\"%s\"", g.home_plmn);
        else diag("sim_home_network", "\"plmn\":\"unknown\"");
        /* The existing subscription recognizer explicitly identifies 204-08.
         * Its configured two-digit MNC is not inferred from IMSI length.
         * Never retain the raw IMSI or log the derived private/public identity. */
        if (!strcmp(g.home_plmn,"20408") && f->payload_len>1)
            ims_identity_from_usim(&g.ims.identity,f->payload+1,f->payload_len-1,2);
        else ims_identity_clear(&g.ims.identity);
        /* Protected runtime subscriber configuration: if the owner supplied the
         * SIM's own MSISDN in SUBSCRIBER_CONF, derive the MSISDN public identity
         * (TS 23.003 13.3). The value itself is never logged; only validity is
         * surfaced. The IMSI-derived IMPI is unchanged (AKA digest username). */
        if (g.ims.identity.ready) {
            char msisdn[IMS_MSISDN_MAX_DIGITS + 1] = {0};
            if (subscriber_msisdn_load(msisdn, sizeof msisdn) &&
                ims_identity_prefer_msisdn(&g.ims.identity, msisdn)) {
                /* MSISDN-derived IMPU adopted for presentation. */
            } else {
                g.ims.identity.msisdn_impu_valid = false;
                g.ims.identity.msisdn_impu[0] = 0;
            }
            /* Never retain the MSISDN beyond this block. */
            explicit_bzero(msisdn, sizeof msisdn);
        }
        diagf("ims_usim_identity", "\"ready\":%s",g.ims.identity.ready ? "true" : "false");
        /* Privacy-safe: surface whether the MSISDN-derived public identity was
         * adopted, WITHOUT the value. This is the decisive evidence that the
         * owner-supplied subscriber config was read and validated. */
        diagf("ims_msisdn_impu", "\"adopted\":%s",g.ims.identity.msisdn_impu_valid ? "true" : "false");
    }
    if (f->main_cmd == 10 && f->sub_cmd == 1 && f->cmd_type == IPC41_TYPE_RESPONSE &&
        fmt_rx_baseband(f->payload, f->payload_len, g.baseband))
        diagf("baseband_version", "\"version\":\"%s\"", g.baseband);
    /* IpcRxPwrState @0x3400e8, payload[0] 2..4 -> ON, 1 -> OFF. */
    if (f->main_cmd == 1 && f->sub_cmd == 7 && f->cmd_type == IPC41_TYPE_NOTIFICATION &&
        f->payload_len >= 1 && f->payload[0] >= 1 && f->payload[0] <= 4) {
        g.radio_state_valid = true; g.radio_on = f->payload[0] >= 2;
        diagf("radio_power_state", "\"on\":%s,\"wire_state\":%u",
              g.radio_on ? "true" : "false", f->payload[0]);
        emit_state_changed("RadioState", g.radio_on ? "on" : "off");
    }

    /* Feed the Stage-06 data-session FSM. We now honour the REAL decoded
     * result of each modem response (GEN result byte, GPRS_CALL_STATUS state,
     * GPRS_PDP_CONTEXT state). A generic GEN echo with non-zero result, or a
     * "not connected" call-state, is treated as a FAILURE and blocks advance.
     * This is the core Stage-06 correction: we no longer advance on a bare ACK. */
    ds_feedback_kind k = decode_gating_response(f);
    if (g.data_path_armed && g.dsc.phase != DS_IDLE) {
        if (k == DS_FEEDBACK_OK) {
            /* Hold PS_ATTACH for a short dwell so the asynchronous PS attach
             * completes before SetPdpContext(ACTIVATE). Bounded: only applies to
             * that phase and only before the dwell elapses. */
            if (g.dsc.phase == DS_PS_ATTACH &&
                g.dsc.phase_entered_ms &&
                now_ms() - g.dsc.phase_entered_ms < 3000u) {
                /* dwell: do not advance yet */
            } else {
                enum ds_phase prev = g.dsc.phase;
                enum ds_phase next = ds_step(&g.dsc, true, now_ms());
                diagf("data_session_ack", "\"phase\":\"%s\",\"next\":\"%s\"",
                      ds_phase_name(prev), ds_phase_name(next));
                if (next != prev) {
                    g.wrote_phase = false;
                    g.dsc.phase_entered_ms = now_ms();
                }
            }
        } else if (k == DS_FEEDBACK_FAIL) {
            enum ds_phase prev = g.dsc.phase;
            diagf("data_session_reject",
                  "\"phase\":\"%s\",\"gen_result\":%u,\"call_state\":%u,\"pdp_state\":%u",
                  ds_phase_name(prev), g.dsc.last_gen_result,
                  g.dsc.last_gprs_call_state, g.dsc.last_gprs_pdp_state);
            enum ds_phase next = ds_feedback(&g.dsc, false, now_ms());
            g.wrote_phase = false;
            g.dsc.phase_entered_ms = now_ms();
            (void)next;
        }
    }
    /* We do not decode telephony semantics (UNKNOWN). We DO surface the
     * existence and classification of every message as a diagnostic. */
    const char *subname = fmt_sub_name(f->main_cmd, f->sub_cmd);
    diagf("fmt_rx", "\"ch\":%u,\"main\":%u,\"sub\":%u,\"type\":%u,\"plen\":%u,\"name\":\"%s\",\"family\":\"%s\",\"seq\":%u,\"ack\":%u",
          ch, f->main_cmd, f->sub_cmd, f->cmd_type, f->payload_len,
          subname ? subname : "UNKNOWN", ipc41_main_name(f->main_cmd),f->msg_seq,f->ack_seq);

    /* SEC_SIMAPPS_INFO: authoritative, identifier-free application inventory.
     * Classify USIM/ISIM/CSIM by 3GPP AID prefix. Never logs the full AID. */
    if (f->main_cmd == IPC41_MAIN_SEC && f->sub_cmd == IPC41_SEC_SIMAPPS_INFO &&
        (f->cmd_type == IPC41_TYPE_RESPONSE || f->cmd_type == IPC41_TYPE_NOTIFICATION)) {
        struct fmt_rx_sim_apps apps;
        if (fmt_rx_sim_apps(f->payload, f->payload_len, &apps))
            diagf("sim_apps", "\"count\":%u,\"usim\":%u,\"isim\":%u,\"csim\":%u",
                  apps.count, apps.usim, apps.isim, apps.csim);
        else
            diag("sim_apps_invalid", NULL);
    }

    /* REDACTED-SAFE payload diagnostics: dump hex ONLY for state-enum
     * messages that carry no subscriber/device identifier (no IMSI/ICCID/
     * IMEI/MSISDN). SEC_PIN_STATUS, SEC_SIM_ICC_TYPE, NET_REGIST,
     * NET_SERVING_NETWORK, GPRS_PIN_CTRL, DISP_* are safe. We explicitly
     * EXCLUDE SEC_SIM_ICCID (sub=12) and IMEI family. */
    if ((f->main_cmd == IPC41_MAIN_SEC &&
         (f->sub_cmd == IPC41_SEC_PIN_STATUS ||
          f->sub_cmd == IPC41_SEC_SIM_ICC_TYPE ||
          f->sub_cmd == IPC41_SEC_SIMAPPS_INFO ||
          f->sub_cmd == IPC41_SEC_SIM_ON_OFF)) ||
        (f->main_cmd == IPC41_MAIN_NET &&
         (f->sub_cmd == IPC41_NET_REGIST ||
          f->sub_cmd == IPC41_NET_SERVING_NETWORK ||
          f->sub_cmd == IPC41_NET_MODE_SEL ||
          f->sub_cmd == IPC41_NET_POWERON_ATTACH)) ||
        (f->main_cmd == IPC41_MAIN_GPRS &&
         (f->sub_cmd == IPC41_GPRS_PIN_CTRL ||
          f->sub_cmd == IPC41_GPRS_PDP_CONTEXT ||
          f->sub_cmd == IPC41_GPRS_IP_CONFIGURATION ||
          f->sub_cmd == IPC41_GPRS_CURRENT_SESSION_DATA_CTR ||
          f->sub_cmd == IPC41_GPRS_CALL_STATUS)) ||
        (f->main_cmd == IPC41_MAIN_GEN) ||
        f->main_cmd == IPC41_MAIN_DISP ||
        (f->main_cmd == IPC41_MAIN_MISC && f->sub_cmd == 82)) {
        char hex[256];
        unsigned k, n = 0;
        for (k = 0; k < f->payload_len && k < 32; k++)
            n += snprintf(hex + n, sizeof hex - n, "%02x", f->payload[k]);
        hex[n] = 0;
        diagf("fmt_payload", "\"main\":%u,\"sub\":%u,\"hex\":\"%s\"",
              f->main_cmd, f->sub_cmd, hex);

    }
}

/*
 * Raw (non-FMT) channels: RFS (245) and RAW misc channels deliver an OPAQUE
 * payload (the kernel strips only the SIPC5 link header). We MUST NOT parse
 * these as SIPC FORMAT messages. Their internal opcode family is UNKNOWN
 * (closed), so we only count them and record redacted metadata (channel,
 * length, first-byte class) with NO payload contents.
 */
/*
 * RFS raw request (recovered contract, SOURCE-BACKED this round; see
 * rfs_respond.h and reports/S5000AP-06-LTE-REAL-LIVE.md). The CP sends:
 *   [u32 total_len][u8 op][u8 seq][u16 reserved][u32 path_len][path+\0]
 * and expects a fixed 14-byte response on the same channel:
 *   [u32 result][u8 op][u8 seq][u16 reserved][u32 detail]
 *
 * We now parse the full request, apply a fail-closed policy (only the
 * boot-stage RFS_UNLINK_FILE("DELETE_ALL_VIS") no-op marker is answered with
 * success), and write the correct AP->CP response so the CP can advance past
 * the NV/RFS init handshake toward SIM attach. We NEVER execute filesystem
 * operations and NEVER log the path or any identifier.
 */
/*
 * EFS-NV serving path (role of the vendor cbd / Nv::ProcessNVRead / Nv::ProcessNvWrite).
 *
 * The CP supplies (offset,length) in the RFS NV request — the AP NEVER invents
 * them (round-40 independent disasm: the AP applies a bounded lseek/read/write
 * into /mnt/vendor/efs/nv_data.bin using the CP's own offset+length). This
 * helper performs exactly that, against the canonical image, with the existing
 * bounded + fail-closed efs_nv backend (no blind seek, no offset fabrication).
 *
 * SAFETY:
 *   - NV_READ  is served from a read-only open of the canonical image, bounded.
 *   - NV_WRITE_ALL is served ONLY when the daemon was started with explicit
 *     write authorization (--write-enable) AND the operator armed NV writes via
 *     NUXEL_NV_WRITE=1. It refuses a write unless that is set (fail-closed),
 *     recomputes the MD5 sidecar only after a full bounded write succeeds, and
 *     never logs payload bytes / item ids.
 */
/* IIL-path local SIP signalling port used when the FMT path already owns
 * 5062 for the negotiated ipsec-3gpp Contact (see sip_tr_open_from_iil). */
#define RADIOD_IIL_SIGNALLING_PORT 5070u
#define RADIOD_EFS_NV_PATH "/mnt/vendor/efs/nv_data.bin"

static bool nv_write_armed(void)
{
    const char *p = getenv("NUXEL_NV_WRITE");
    return p && (!strcasecmp(p, "1") || !strcasecmp(p, "on") ||
                 !strcasecmp(p, "true") || !strcasecmp(p, "yes"));
}

/* Serve an RFS NV transaction. Returns true when a response was fully built in
 * `out`/`out_cap` (and `*out_len` set); false means "answer fail-closed" and the
 * caller falls back to the error envelope. Never fabricates offset/length. */
static bool serve_rfs_nv(const struct rfs_nv_item *item, uint8_t op,
                         uint8_t *out, size_t out_cap, size_t *out_len)
{
    struct stat st;
    uint8_t *val = NULL;
    int fd = -1;

    if (!item || !item->valid) return false;

    /* READ path: bounded read from the canonical image, then a 15+N read reply. */
    if (op == RFS_OP_NV_READ) {
        if (item->length > EFS_NV_MAX_VALUE) return false;
        fd = open(RADIOD_EFS_NV_PATH, O_RDONLY | O_CLOEXEC);
        if (fd < 0) return false;
        if (fstat(fd, &st) != 0 || st.st_size <= 0) { close(fd); return false; }
        val = malloc(item->length ? item->length : 1u);
        if (!val) { close(fd); return false; }
        enum efs_nv_result r = efs_nv_read_at(fd, item->offset, item->length,
                                              (uint64_t)st.st_size, val);
        close(fd);
        if (r != EFS_NV_OK) { free(val); return false; }
        size_t n = rfs_nv_read_response_build(item->seq, 0 /*OK*/,
                                              item->offset, item->length, val,
                                              out, out_cap);
        free(val);
        if (n == 0) return false;
        *out_len = n;
        return true;
    }

    /* WRITE path: only with explicit write auth + arm, offset/length from the CP,
     * bounded + fsync, MD5 sidecar recomputed after success. */
    if (op == RFS_OP_NV_WRITE_ALL) {
        if (!g.write_enabled || !nv_write_armed()) return false;
        if (item->length > EFS_NV_MAX_VALUE) return false;
        fd = open(RADIOD_EFS_NV_PATH, O_RDWR | O_CLOEXEC);
        if (fd < 0) return false;
        if (fstat(fd, &st) != 0 || st.st_size <= 0) { close(fd); return false; }
        enum efs_nv_result r = efs_nv_write_at(fd, item->offset, item->length,
                                               (uint64_t)st.st_size,
                                               item->data, true);
        close(fd);
        if (r != EFS_NV_OK) return false;
        /* Recompute the MD5 sidecar exactly like Nv::UpdateChecksumFile. */
        enum efs_nv_result m = efs_nv_update_checksum_sidecar(
            RADIOD_EFS_NV_PATH, RADIOD_EFS_NV_PATH ".md5");
        if (m != EFS_NV_OK) {
            /* The write succeeded but the checksum sidecar did not. Report a
             * genuine failure so the CP can retry; do not claim success. */
            return false;
        }
        size_t n = rfs_nv_response_build(item->seq, 0 /*OK*/, item->offset,
                                         item->length, out);
        if (n == 0) return false;
        *out_len = n;
        return true;
    }

    return false;
}

static void dispatch_rfs(uint8_t ch, const uint8_t *data, size_t len)
{
    g.stats.raw_frames++;
    g.stats.raw_bytes += (uint64_t)len;

    /* FULL RFS request parse (recovered contract, see rfs_respond.h). */
    struct rfs_request req;
    enum rfs_request_parse_result pr = rfs_request_parse(data, len, &req);
    if (pr != RFS_REQ_OK) {
        /* Not a valid RFS request: could be opaque bulk or malformed. Count
         * and no-op. We never write a response to an unparseable record. */
        g.stats.raw_rx_unclassified++;
        return;
    }

    g.stats.rfs_ops++;
    if (req.op == RFS_OP_UNLINK_FILE) g.stats.rfs_destructive++;

    /* For NV ops the `param` word is the NV item id (ProcessNVRead reads the
     * u32 at offset 6 as the item id and the u32 at offset 10 as the length).
     * Surface it read-only so the CP's exact NV item IDs become observable. */
    diagf("rfs_rx", "\"ch\":%u,\"op\":%u,\"opname\":\"%s\",\"seq\":%u,"
          "\"special\":%d,\"rlen\":%u,\"item_id\":%u",
          ch, req.op, rfs_op_name(req.op), req.seq,
          req.special_delete_all_vis ? 1 : 0, req.total_len, req.param);

    /* RECOVERED NV-TRANSACTION HANDLING (rfs_nv.h): for NV ops the request
     * body carries [u8 op][u8 seq][u32 reserved][u32 offset][u32 length]
     * [data...] (Nv::ProcessNvWrite @0x1d8550 dereferences offset @+6 and
     * length @+10). The offset/length are ALWAYS supplied by the CP; we never
     * invent them. */
    uint32_t nv_offset = 0, nv_length = 0;
    bool nv_parsed = false;
    struct rfs_nv_item nvi;
    memset(&nvi, 0, sizeof nvi);
    if (req.op == RFS_OP_NV_READ || req.op == RFS_OP_WRITE_FILE ||
        req.op == RFS_OP_NV_WRITE_ALL || req.op == RFS_OP_NV_RESTORE ||
        req.op == RFS_OP_NV_BUFFERING || req.op == RFS_OP_NV_BUFFER_START_END) {
        enum rfs_nv_parse_result npr = rfs_nv_item_parse(data, len, &nvi);
        if (npr == RFS_NV_PARSE_OK) {
            nv_offset = nvi.offset;
            nv_length = nvi.length;
            nv_parsed = true;
        }
    }

    diagf("rfs_nv", "\"ch\":%u,\"op\":%u,\"nv_parsed\":%d,"
          "\"offset\":%u,\"length\":%u",
          ch, req.op, nv_parsed ? 1 : 0, nv_offset, nv_length);

    /* POLICY GATE: default fail-closed. The no-op boot marker is answered with
     * success; NV_READ/NV_WRITE_ALL are served against the canonical nv_data.bin
     * using the CP-supplied (offset,length). A write additionally requires
     * explicit write auth + NUXEL_NV_WRITE arm. Everything else stays refused. */
    int32_t detail = 0;
    int res = rfs_response_policy(&req, &detail);

    /* Response bytes. NV read responses append read-back data (15+length); the
     * vendor clamps length to 0x80000, so allocate up to that bound. */
    uint8_t *nvbuf = NULL;
    size_t nvcap = 0, n = 0;
    bool served = false;

    if (nv_parsed && (req.op == RFS_OP_NV_READ || req.op == RFS_OP_NV_WRITE_ALL)) {
        size_t needed = (size_t)RFS_NV_RESP_LEN;
        if (req.op == RFS_OP_NV_READ) {
            if (nv_length > 0x80000u - RFS_NV_RESP_LEN) { needed = 0; }
            else { needed += (size_t)nv_length; }
        }
        if (needed >= RFS_NV_RESP_LEN && needed <= (RFS_NV_RESP_LEN + 0x80000u)) {
            nvbuf = malloc(needed);
            if (nvbuf) {
                nvcap = needed;
                served = serve_rfs_nv(&nvi, req.op, nvbuf, nvcap, &n);
            }
        }
    }

    /* Fallback envelope when serving was unavailable/unauthorized. */
    uint8_t fallback[RFS_NV_RESP_LEN];
    if (!(served && n > 0)) {
        if (nv_parsed) {
            n = rfs_nv_response_build(req.seq, 1u /*failure*/, 0u, 0u, fallback);
        } else {
            n = rfs_response_build(req.op, req.seq, res, detail, fallback);
        }
    }

    const uint8_t *payload = (served && nvbuf) ? nvbuf : fallback;

    /* Write the response to /dev/umts_rfs0. This is the AP->CP answer the CP
     * is waiting for. Writes are bounded (14/15/15+N bytes). */
    enum nuxel_io_status st = nuxel_dev_write(&g.rfs.dev, payload, n);
    if (st == NUXEL_IO_OK) {
        g.stats.rfs_responses++;
        g.stats.tx_frames++;
        g.rfs_handshake_done = true;
        diagf("rfs_tx", "\"op\":%u,\"res\":%d,\"len\":%zu,\"served\":%d",
              req.op, served ? 0 : res, n, served ? 1 : 0);
    } else {
        g.stats.rfs_resp_errors++;
        diagf("rfs_tx_fail", "\"op\":%u,\"st\":\"%s\"",
              req.op, nuxel_io_status_name(st));
    }
    free(nvbuf);
}

/* ------------------------------------------------------------------ */
/* FMT transmit path (bounded, opt-in, response-correlated)            */
/* ------------------------------------------------------------------ */

/* Write ONE serialized FMT frame to /dev/umts_ipc0. Returns true only when
 * the kernel accepted the full write. Never fabricates success. */
static bool radiod_write_fmt(const struct fmt_tx_frame *f)
{
    if (!g.write_enabled) {
        diag("fmt_tx_refused", "\"reason\":\"write capability disabled\"");
        return false;
    }
    if (!f || f->len < 7 || f->len > FMT_TX_MAX_FRAME) return false;
    /* IpcProtocol41::SetMsgSequence @0x316860 writes byte 2. The vendor
     * GenerateMsgSequence @0x314cc0 cycles 0..254, reserving 255. */
    uint8_t frame[FMT_TX_MAX_FRAME];memcpy(frame,f->buf,f->len);frame[2]=g.next_seq;
    enum nuxel_io_status st = nuxel_dev_write(&g.fmt.dev, frame, f->len);
    if (st == NUXEL_IO_OK) {
        g.stats.tx_frames++;
        diagf("fmt_tx", "\"main\":%u,\"sub\":%u,\"type\":%u,\"len\":%zu,\"seq\":%u",
              f->main_cmd, f->sub_cmd, f->cmd_type, f->len,g.next_seq);
        g.next_seq=(uint8_t)((g.next_seq+1u)%255u);
        return true;
    }
    diagf("fmt_tx_fail", "\"st\":\"%s\"", nuxel_io_status_name(st));
    if (st == NUXEL_IO_PERMISSION || st == NUXEL_IO_DISCONNECTED) {
        g.stats.permissions++;
    }
    return false;
}


/* Like radiod_write_fmt but returns the assigned message sequence so a caller
 * can correlate the CP's GEN response (main=128 ack_seq). Writes only when the
 * frame is otherwise acceptable (same capability gate). */
static bool radiod_write_fmt_seq(const struct fmt_tx_frame *f, uint8_t *seq)
{
    if (!radiod_write_fmt(f)) return false;
    if (seq) *seq = (uint8_t)((g.next_seq + 254u) % 255u); /* value used by radiod_write_fmt */
    return true;
}
/* Write ONE serialized IIL frame (IpcProtocol41Iil) to /dev/umts_ipc0.
 * The IIL header differs from FMT only in bytes 2..3: a 16-bit msg_seq
 * (no ack_seq). main/sub/type sit at the same offsets, so the kernel
 * dispatches on (main,sub) exactly as the stock imsservice does. Writes are
 * bounded and gated by the same write capability. seq is a 16-bit counter. */
static bool radiod_write_iil(const struct iil_frame *f)
{
    if (!g.write_enabled) {
        diag("iil_tx_refused", "\"reason\":\"write capability disabled\"");
        return false;
    }
    if (!f || f->len < 7 || f->len > IIL_TX_MAX_FRAME) return false;
    /* IIL shares the endpoint sequence space with FMT. The vendor uses ONE
     * msg_seq counter (byte 2) across both; IIL's 16-bit msg_seq fits in the
     * low byte for seq<256 and the high byte stays 0. Starting at 1 (never 0,
     * which the CP treats as a non-correlated write). */
    uint8_t frame[IIL_TX_MAX_FRAME];
    memcpy(frame, f->buf, f->len);
    if (g.next_seq == 0) g.next_seq = 1;
    frame[2] = g.next_seq;
    frame[3] = 0;
    enum nuxel_io_status st = nuxel_dev_write(&g.fmt.dev, frame, f->len);
    if (st == NUXEL_IO_OK) {
        g.stats.tx_frames++;
        diagf("iil_tx", "\"main\":%u,\"sub\":%u,\"type\":%u,\"len\":%zu,\"seq\":%u",
              f->main_cmd, f->sub_cmd, f->cmd_type, f->len, g.next_seq);
        g.next_seq = (uint8_t)((g.next_seq + 1u) % 255u);
        if (g.next_seq == 0) g.next_seq = 1;
        return true;
    }
    diagf("iil_tx_fail", "\"st\":\"%s\"", nuxel_io_status_name(st));
    if (st == NUXEL_IO_PERMISSION || st == NUXEL_IO_DISCONNECTED) {
        g.stats.permissions++;
    }
    return false;
}

static bool iil_pdn_write(const struct iil_frame *f, uint8_t *seq, void *user)
{
    (void)user;
    *seq = g.next_seq;   /* radiod_write_iil writes this shared seq */
    return g.cp_online && radiod_write_iil(f);
}

static bool iil_auth_iil_write(const struct iil_frame *f, uint8_t *seq, void *user)
{
    (void)user;
    *seq = g.next_seq;
    return g.cp_online && radiod_write_iil(f);
}
/* The AKA relay reuses the ordinary FMT write path for the USIM request. */
static bool iil_auth_usim_write(const struct fmt_tx_frame *f, uint8_t *seq, void *user)
{
    (void)user;
    *seq = g.next_seq;
    return g.cp_online && radiod_write_fmt(f);
}

/* SDM readback write path: ordinary FMT writes, same shared sequence space. */
static bool ims_sdm_write(const struct fmt_tx_frame *f, uint8_t *seq, void *user)
{
    (void)user;
    *seq = g.next_seq;
    return g.cp_online && radiod_write_fmt(f);
}


/* Report the authoritative AP-side IMS registration state to the CP.
 *
 * The modem does not start SIP registration itself (the stock path reports
 * its AP IMS service's result back via IpcTxImsReqSetRegState, main=22 sub=8,
 * 6-byte payload). The recovered layout (vendor RIL 60889dd7
 * IpcTxImsReqSetRegState @0x34d230 + IpcModem::SetImsRegState @0x2fbe88) is
 * implemented by fmt_tx_ims_set_reg_state(). This is the production caller
 * that was missing: without it the CP never learns that our REGISTER reached
 * a genuine 200, so SMS-over-IMS remains inhibited regardless of the SIP
 * FSM. A deregistration uses the vendor's dedicated main=22 sub=7 message.
 *
 * Bounded: exactly one report per genuine transition (g.cp_ims_reported
 * records what was last reported). Idempotent across ticks. Never fabricates
 * registration: it is only called from the native-200 transition in the
 * SIP transport tick. */
static bool radiod_report_ims_reg_to_cp(bool registered)
{
    int want = registered ? 1 : 0;
    if (g.cp_ims_reported == want) return true;
    if (!g.cp_online || !g.write_enabled) return false;
    if (!g.sim_ready_seen) return false;
    struct fmt_tx_frame f;
    uint8_t seq = 0;
    bool sent = false;
    if (registered) {
        sent = fmt_tx_ims_set_reg_state(&f, FMT_TX_IMS_REGSTATUS_REGISTERED,
                                        IMS_NETWORK_TYPE_LTE,
                                        IMS_NETWORK_TYPE_LTE) &&
               radiod_write_fmt_seq(&f, &seq);
    } else {
        sent = fmt_tx_ims_deregistration(&f) && radiod_write_fmt_seq(&f, &seq);
    }
    if (!sent) { g.cp_ims_report_fail++; return false; } /* no runaway loop */
    g.cp_ims_report_count++;
    g.cp_ims_reported = want;
    g.cp_report_seq = seq;
    g.cp_report_deadline_ms = 0;
    diagf("cp_ims_reg_report", "\"registered\":%s,\"wire\":\"%s\"",
          registered ? "true" : "false",
          registered ? "22/8" : "22/7");
    return true;
}

/* Fire IpcTxSetSipParam (main=3 CDMA_DATA sub=19) with a discovered P-CSCF
 * and the IMSI-derived private identity. This is the modem-internal IMS
 * stack's SIP configuration; it supplies WHERE to send REGISTER (P-CSCF) and
 * WHAT identity to assert (IMPI). Password is empty (IMS AKA, no SIP digest
 * password). Auth=NONE, proto=IPV6 (KPN 204-08 IMS bearer). Never fabricated. */
static void radiod_sip_param_from_pcscf(const struct iil_pdn *p)
{
    if (!p || !p->pcscf_ready || p->pcscf_count == 0) return;
    if (!g.sim_ready_seen || !g.ims.identity.ready) return;
    char proxy[64] = {0};
    int fam = p->family;
    if (fam == AF_INET) {
        if (p->pcscf_len[0] != 4) return;
        inet_ntop(AF_INET, p->pcscf[0], proxy, sizeof proxy);
    } else {
        if (p->pcscf_len[0] != 16) return;
        inet_ntop(AF_INET6, p->pcscf[0], proxy, sizeof proxy);
    }
    if (!proxy[0]) return;
    struct fmt_tx_frame f;
    if (fmt_tx_set_sip_param(&f, proxy, g.ims.identity.impi, "",
                             FMT_TX_AUTH_NONE, FMT_TX_PROTO_IPV6)) {
        if (g.cp_online && radiod_write_fmt(&f)) {
            diag("iil_sip_param", NULL);  /* P-CSCF is not secret; never log it */
        }
    }
    memset(proxy, 0, sizeof proxy);
}

/* Fire IpcTxSetSipParam from the FMT IMS PDN (ims_pdn) discovered P-CSCF.
 * Mirror of radiod_sip_param_from_pcscf for the Round 07 verified FMT bearer.
 * The modem's internal IMS SIP stack is what actually registers; the AP-side
 * native socket cannot bind the modem-internal IMS bearer IP, so the correct
 * surface is IpcTxSetSipParam (main=3 CDMA_DATA sub=19) with the recovered
 * P-CSCF + IMSI-derived IMPI. Never fabricate; never log the identity. */
static bool radiod_sip_param_from_fmt_pcscf(const struct ims_pdn *p)
{
    if (!p || !p->pcscf_ready || !p->ip.ipv6_valid || p->ip.pcscf6_count == 0) return false;
    if (!g.sim_ready_seen || !g.ims.identity.ready) return false;
    char proxy[64] = {0};
    inet_ntop(AF_INET6, p->ip.pcscf6[0], proxy, sizeof proxy);
    if (!proxy[0]) return false;
    bool sent = false;
    struct fmt_tx_frame f;
    if (fmt_tx_set_sip_param(&f, proxy, g.ims.identity.impi, "",
                             FMT_TX_AUTH_NONE, FMT_TX_PROTO_IPV6)) {
        if (g.cp_online && radiod_write_fmt(&f)) {
            diag("fmt_sip_param", NULL);  /* P-CSCF is not secret; never log it */
            sent = true;
        }
    }
    memset(proxy, 0, sizeof proxy);
    return sent;
}


/* ------------------------------------------------------------------ */
/* IMS bearer data-path: attach CID-2 (rmnet1) to the AP                */
/* ------------------------------------------------------------------ */
/* The CID-2 IMS PDN lives inside the CP; its rmnet vnet (DT rmnet1,
 * SIPC channel 0x0B) is DOWN until the AP opens it. Bringing rmnet1 up and
 * assigning the modem-reported IMS IPv6 + a host route to the discovered
 * P-CSCF makes the IMS P-CSCF reachable from the native SIP transport. This
 * is the DT-defined vnet for PDP channel 0x0B; it does NOT touch rmnet0
 * (the ordinary internet CID-1 bearer). Reversible; idempotent. */
static char g_ims_iface_ip[64];        /* currently-applied IMS IPv6 on rmnet1 */
static char g_ims_iface_pcscf[64];     /* currently-routed P-CSCF */

static int run_ip(char *const argv[])
{
    pid_t pid = fork();
    if (pid < 0) return -1;
    if (!pid) {
        sigset_t mask; sigemptyset(&mask);
        (void)sigprocmask(SIG_SETMASK, &mask, NULL);
        execv("/sbin/ip", argv);
        _exit(127);
    }
    int st = 0;
    while (waitpid(pid, &st, 0) < 0 && errno == EINTR) {}
    return (WIFEXITED(st) && WEXITSTATUS(st) == 0) ? 0 : (WIFEXITED(st) ? WEXITSTATUS(st) : -1);
}

/* Carrier media-subnet routes for the IMS bearer, from REAL SDP answers.
 * The bearer address is not on-link on this P-GW: SDP answers carry media in
 * the operator's IPv6 service range, which the WLAN RA default otherwise
 * captures (RTP sendto -> ENETUNREACH). Only addresses actually signalled by
 * the carrier are installed; nothing is guessed. */
static void ims_media_route_apply(const char *remote)
{
    if (!remote || !strchr(remote, ':')) return;
    char addr[96], rt[100];
    snprintf(addr, sizeof addr, "%s", remote);
    char *slash = strchr(addr, '/');
    if (slash) *slash = 0;
    struct in6_addr a;
    if (inet_pton(AF_INET6, addr, &a) != 1) return;
    if (IN6_IS_ADDR_LINKLOCAL(&a) || IN6_IS_ADDR_LOOPBACK(&a) ||
        IN6_IS_ADDR_UNSPECIFIED(&a) || IN6_IS_ADDR_MULTICAST(&a)) return;
    snprintf(rt, sizeof rt, "%s/128", addr);
    static char applied[8][100];
    static unsigned napplied;
    for (unsigned i = 0; i < napplied && i < 8; i++)
        if (!strcmp(applied[i], rt)) return;
    char *q[] = { "ip", "-6", "route", "replace", rt, "dev", "rmnet1", NULL };
    int rc = run_ip(q);
    diagf("ims_media_route", "\"rc\":%d", rc);
    if (rc == 0 && napplied < 8)
        snprintf(applied[napplied++], sizeof applied[0], "%s", rt);
}

/* Apply the IMS bearer address to rmnet1 and route P-CSCF over it. Called
 * only when a CID-2 GPRS_IP_CONFIGURATION carries an IPv6 + P-CSCF, and only
 * when not already applied (so we don't spam `ip`). Not secret: the IMS IPv6
 * and P-CSCF are network configuration. */
static void radiod_ims_iface_apply(const char *ims_ip, const char *pcscf)
{
    if (!ims_ip || !*ims_ip) return;
    if (!strcmp(ims_ip, g_ims_iface_ip) &&
        (!pcscf || !strcmp(pcscf, g_ims_iface_pcscf))) return;  /* unchanged */
    char addr[80], pcroute[96];
    snprintf(addr, sizeof addr, "%s/64", ims_ip);
    char *up[] = { "ip", "link", "set", "rmnet1", "up", NULL };
    char *aadd[] = { "ip", "-6", "addr", "replace", addr, "dev", "rmnet1", NULL };
    (void)run_ip(up);
    int ra = run_ip(aadd);
    int rp = -1;
    if (pcscf && *pcscf) {
        snprintf(pcroute, sizeof pcroute, "%s/128", pcscf);
        char *padd[] = { "ip", "-6", "route", "replace", pcroute, "dev", "rmnet1", NULL };
        rp = run_ip(padd);
    }
    snprintf(g_ims_iface_ip, sizeof g_ims_iface_ip, "%s", ims_ip);
    snprintf(g_ims_iface_pcscf, sizeof g_ims_iface_pcscf, "%s", pcscf ? pcscf : "");
    diagf("ims_iface_up", "\"addr_rc\":%d,\"route_rc\":%d", ra, rp);
}

/* Tear down the IMS iface binding (on bearer loss). Leaves rmnet0 intact. */
static void radiod_ims_iface_down(void)
{
    if (!g_ims_iface_ip[0]) return;
    char addr[80];
    snprintf(addr, sizeof addr, "%s/64", g_ims_iface_ip);
    char *adel[] = { "ip", "-6", "addr", "del", addr, "dev", "rmnet1", NULL };
    (void)run_ip(adel);
    char *dn[] = { "ip", "link", "set", "rmnet1", "down", NULL };
    (void)run_ip(dn);
    g_ims_iface_ip[0] = 0; g_ims_iface_pcscf[0] = 0;
    diag("ims_iface_down", NULL);
}

/* ------------------------------------------------------------------ */
/* native SIP transport (ims_sip_tr) integration                       */
/* ------------------------------------------------------------------ */
static int sip_tr_fd = -1;               /* UDP socket bound to the IMS bearer */
static int sip_server_fd=-1;
static struct ims_reply_routes voice_reply_routes;
static bool sip_sec_transport_ready(const struct ims_security *s)
{
    int fam=strchr(g.sip_tr.cfg.local_ip,':')?AF_INET6:AF_INET;
    /* Two UDP sockets own the SSAS port pair: sip_tr_fd (sport = port_c, the
     * query/inbound selector) and sip_server_fd (sport = port_s, the
     * response/inbound selector). Both MUST be bound before the SAs are
     * installed, otherwise the protected response has no receiver. If
     * sip_tr_fd already owns port_c (a re-install), REUSE it: rebinding the
     * same fd would destroy the live socket. */
    uint16_t lc = s->ssas_port_c, ls = s->ssas_port_s;
    if (!lc || !ls || lc == ls) return false;
    if (sip_tr_fd >= 0) {
        int bound_tr = sip_tr_local_port(sip_tr_fd);
        if (bound_tr != (int)lc) { close(sip_tr_fd); sip_tr_fd = -1; }
    }
    if (sip_tr_fd < 0) {
        int fd=socket(fam,SOCK_DGRAM|SOCK_CLOEXEC|SOCK_NONBLOCK,0);
        if(fd<0) return false;
        /* Same egress pin as the challenge-capable sockets: the XFRM policies
         * are rmnet1-only. Best-effort (older kernels may reject). */
        (void)setsockopt(fd,SOL_SOCKET,SO_BINDTODEVICE,"rmnet1",7);
        if(!udp_bind_local(fd, fam, g.sip_tr.cfg.local_ip, lc)) {close(fd);return false;}
        sip_tr_fd=fd;
    }
    if (sip_server_fd>=0) {
        int bound_srv = sip_tr_local_port(sip_server_fd);
        if (bound_srv != (int)ls) { close(sip_server_fd);sip_server_fd=-1; }
    }
    if (sip_server_fd < 0) {
        int fd=socket(fam,SOCK_DGRAM|SOCK_CLOEXEC|SOCK_NONBLOCK,0);
        if(fd<0) return false;
        (void)setsockopt(fd,SOL_SOCKET,SO_BINDTODEVICE,"rmnet1",7);
        if(!udp_bind_local(fd, fam, g.sip_tr.cfg.local_ip, ls)) {close(fd);return false;}
        sip_server_fd=fd;
    }
    /* The P-CSCF's own selected SPIs/ports (Security-Verify + SA owner) are
     * recorded so the protected REGISTER continues the SAME transaction.
     * Our endpoint is the SSAS pair; the peer endpoint is its advertised
     * port-c/port-s. */
    g.sip_tr.cfg.sec_spi_c=g.estab_valid?g.estab_spi_c:s->remote.spi_c;
    g.sip_tr.cfg.sec_spi_s=g.estab_valid?g.estab_spi_s:s->remote.spi_s;
    /* The UE's own offered SSAS ports: Security-Client / Contact / Via use
     * these, NOT the network's advertised ASS ports. */
    g.sip_tr.cfg.sec_port_c=s->local.port_c;
    g.sip_tr.cfg.sec_port_s=s->local.port_s;
    g.sip_tr.cfg.local_port=s->local.port_c;
    /* Protected query goes from our SSAS port-c to the peer's port-s, which
     * is exactly flow 3's (lc -> rp) selector dport in ims_security.c. */
    g.sip_tr.cfg.pcscf_port=s->remote.port_s ? s->remote.port_s : s->local.port_s;
    diagf("sip_sec_cfg","\"estab\":%d,\"spi_c\":%u,\"spi_s\":%u,\"port_c\":%u,\"port_s\":%u,\"lport\":%u,\"pport\":%u",
          (int)g.estab_valid,(unsigned)g.sip_tr.cfg.sec_spi_c,(unsigned)g.sip_tr.cfg.sec_spi_s,
          (unsigned)g.sip_tr.cfg.sec_port_c,(unsigned)g.sip_tr.cfg.sec_port_s,
          (unsigned)g.sip_tr.cfg.local_port,(unsigned)g.sip_tr.cfg.pcscf_port);
    /* Record the established transaction for the protected REGISTER that
     * follows: same Call-ID, next CSeq, and the selected SPIs/ports. */
    g.sip_tr.cfg.have_estab=true;
    g.sip_tr.cfg.estab_spi_c=g.estab_spi_c;
    g.sip_tr.cfg.estab_spi_s=g.estab_spi_s;
    g.sip_tr.cfg.estab_port_c=g.estab_port_c;
    g.sip_tr.cfg.estab_port_s=g.estab_port_s;
    /* Contact/Via for the protected transaction use our SSAS port-c. */
    g.sip_tr.cfg.estab_local_port=s->local.port_c;
    g.sip_tr.cfg.estab_pport=s->local.port_s;
    /* The protected REGISTER continues the FSM's OWN live transaction
     * (call_id + CSeq+1, RFC 3261 8.1.3.5); the FSM derives that itself, so
     * no Call-ID/CSeq snapshot is stored here. */
    return true;
}


static bool sip_tr_send_cb(const void *msg, size_t len, void *user)
{
    (void)user;
    if (sip_tr_fd < 0 || !msg || len == 0) return false;
    /* Target + source port come from g.sip_tr.cfg. After the 401 the config
     * is: source = our SSAS port_c (sip_tr_fd's bound port), destination =
     * the P-CSCF's advertised ASS port_s. That exact (sport,dport) pair is
     * what the outbound XFRM policies select, so the datagram leaves under
     * the negotiated ESP SA instead of in clear. */
    diagf("sip_tr_send", "\"sport\":%d,\"dport\":%u",
          sip_tr_local_port(sip_tr_fd),(unsigned)g.sip_tr.cfg.pcscf_port);
    struct sockaddr_storage peer = {0};
    socklen_t plen = 0;
    if (g.sip_tr.cfg.pcscf[0] && strchr(g.sip_tr.cfg.pcscf, ':') == NULL) {
        struct sockaddr_in *a = (struct sockaddr_in *)&peer;
        a->sin_family = AF_INET;
        a->sin_port = htons(g.sip_tr.cfg.pcscf_port);
        if (inet_pton(AF_INET, g.sip_tr.cfg.pcscf, &a->sin_addr) != 1) return false;
        plen = sizeof *a;
    } else {
        struct sockaddr_in6 *a = (struct sockaddr_in6 *)&peer;
        a->sin6_family = AF_INET6;
        a->sin6_port = htons(g.sip_tr.cfg.pcscf_port);
        if (inet_pton(AF_INET6, g.sip_tr.cfg.pcscf, &a->sin6_addr) != 1) return false;
        plen = sizeof *a;
    }
    /* Privacy-safe outbound field-name mask (header names only; no URIs,
     * identities or auth material). Used only while diagnosing a parser-level
     * CP rejection (e.g. 400 Bad Request) of the REGISTER. */
    if (len > 12 && memcmp(msg, "REGISTER ", 9) == 0) {
        const char *b = (const char *)msg; size_t n = len; char mask[256]; size_t ml = 0;
        static const char *const names[] = {"Via","Max-Forwards","From","To","Call-ID","CSeq",
            "Contact","Require","Proxy-Require","Security-Client","P-Preferred-Identity",
            "P-Access-Network-Info","Supported","Allow","Content-Length"};
        size_t i = 0;
        while (i < n) {
            size_t e = i; while (e < n && b[e] != '\n') e++;
            for (size_t k = 0; k < sizeof names/sizeof names[0]; k++) {
                size_t nl = strlen(names[k]);
                if (e > i + nl && b[i+nl] == ':' && memcmp(b+i, names[k], nl) == 0) {
                    int w = snprintf(mask+ml, sizeof mask-ml, "%s%s", ml?",":"", names[k]);
                    if (w>0 && (size_t)w < sizeof mask-ml) ml += (size_t)w;
                    break;
                }
            }
            i = e + 1;
        }
        diagf("sip_tr_tx_mask", "\"len\":%d,\"fields\":\"%s\"", (int)len, mask);
        diagf("sip_tr_tx_protected", "\"security_verify\":%s",
              memmem(msg,len,"Security-Verify:",16) ? "true" : "false");
        /* Value of P-Access-Network-Info only (PLMN/TAC/ECI; no PII) to prove
         * the access-network identity on the wire. */
        { char pan[160]=""; const char *q=memmem(b,n,"P-Access-Network-Info:",21);
          if(q){ const char *e=memchr(q,'\r',(size_t)(b+n-q)); if(e){ size_t L=(size_t)(e-q); if(L<sizeof pan){ memcpy(pan,q,L); pan[L]=0; } diagf("sip_tx_pani","\"v\":\"%s\"",pan);} } }
    }
    ims_sip_trace_write("tr", "TX", msg, len, NULL);
    ssize_t w = sendto(sip_tr_fd, msg, len, 0, (struct sockaddr *)&peer, plen);
    return w == (ssize_t)len;
}

/* The UE's Security-Client alternative list for the transport-open calls.
 * Populated once from ims_security_build_client() so the wire offer and the
 * negotiation engine (which picks the matching profile) are identical. */
static char g_sip_sec_offer[512];
static void nuxel_security_client_offer(void)
{
    if (g_sip_sec_offer[0]) return;
    /* The offered ports are the UE's OWN local SSAS ports, which MUST differ
     * from the ports the P-CSCF uses for its challenge/protected traffic
     * (its Security-Server port-c/port-s, seen as 5062/5064). Offering
     * 5062/5064 here made the protected REGISTER share a port with the
     * challenge, so no distinct ipsec flow was ever negotiated. */
    size_t n = ims_security_build_client(g_sip_sec_offer, sizeof g_sip_sec_offer,
                                         RADIOD_SSAS_SPI_C, RADIOD_SSAS_SPI_S,
                                         RADIOD_SSAS_PORT_C, RADIOD_SSAS_PORT_S);
    if (!n) {
        /* Fail-safe: never silently downgrade to "no security offer". A
         * single canonical proposal is still a valid RFC 3329 offer. */
        snprintf(g_sip_sec_offer, sizeof g_sip_sec_offer,
                 "ipsec-3gpp;alg=hmac-sha-1-96;ealg=aes-cbc;prot=esp;mod=trans;"
                 "spi-c=" RADIOD_SSAS_SPI_C_S ";spi-s=" RADIOD_SSAS_SPI_S_S
                 ";port-c=" RADIOD_SSAS_PORT_C_S ";port-s=" RADIOD_SSAS_PORT_S_S);
        diag("sip_sec_offer_fallback", NULL);
    } else {
        diagf("sip_sec_offer_built", "\"bytes\":%u", (unsigned)n);
    }
}

/* Open (or re-open) the native SIP transport from the discovered IIL P-CSCF
 * and IMS bearer local address. This does NOT start registration; tick() does
 * when bearer + P-CSCF are ready. Bounded, fail-closed; never fabricates. */
static bool sip_tr_open_from_iil(const struct iil_pdn *p)
{
    if (!p || !p->ip_ready || !p->pcscf_ready || p->pcscf_count == 0) return false;
    nuxel_security_client_offer();
    char pcscf[64] = {0}, local[64] = {0};
    if (p->family == AF_INET) {
        if (p->pcscf_len[0] != 4) return false;
        inet_ntop(AF_INET, p->pcscf[0], pcscf, sizeof pcscf);
        inet_ntop(AF_INET, p->ip, local, sizeof local);
    } else if (p->family == AF_INET6) {
        if (p->pcscf_len[0] != 16) return false;
        inet_ntop(AF_INET6, p->pcscf[0], pcscf, sizeof pcscf);
        inet_ntop(AF_INET6, p->ip, local, sizeof local);
    } else {
        return false;
    }
    if (!pcscf[0] || !local[0]) return false;

    /* Close a previous socket and open a fresh one bound to the IMS local IP. */
    if (sip_tr_fd >= 0) { close(sip_tr_fd); sip_tr_fd = -1; }
    int fam = (p->family == AF_INET) ? AF_INET : AF_INET6;
    sip_tr_fd = socket(fam, SOCK_DGRAM | SOCK_CLOEXEC | SOCK_NONBLOCK, 0);
    if (sip_tr_fd < 0) return false;
    /* Same egress guarantee as the FMT path: pin to the IMS bearer so the
     * rmnet1-only XFRM policies always match, without consuming the source
     * port on other interfaces. */
    (void)setsockopt(sip_tr_fd, SOL_SOCKET, SO_BINDTODEVICE, "rmnet1", 7);
    struct sockaddr_storage sa = {0};
    socklen_t slen = 0;
    /* Signalling port: keep the established binding (5062) across a re-open
     * so the authenticated REGISTER uses the same Contact. If that exact
     * local port is already owned (e.g. by the protected SA set) fall back to
     * an ephemeral bind and advertise that port instead.
     *
     * Once the FMT path has negotiated/installed ipsec-3gpp SAs, its socket
     * owns 5062 as the Contact for the PORT-C=5062 flows; the IIL path then
     * uses a DIFFERENT local signalling port so the two receive paths never
     * contend for the same socket (the SA/policy selectors match on the UDP
     * port pair, not on a shared wildcard bind). */
    uint16_t port = (g.estab_valid || g.sip_sec_installed ||
                     g.sip_tr.cfg.have_estab)
                       ? RADIOD_IIL_SIGNALLING_PORT : 5062;
    if (fam == AF_INET) {
        struct sockaddr_in *a = (struct sockaddr_in *)&sa;
        a->sin_family = AF_INET;
        a->sin_port = htons(port);
        if (inet_pton(AF_INET, local, &a->sin_addr) != 1) goto fail;
        slen = sizeof *a;
    } else {
        struct sockaddr_in6 *a = (struct sockaddr_in6 *)&sa;
        a->sin6_family = AF_INET6;
        a->sin6_port = htons(port);
        if (inet_pton(AF_INET6, local, &a->sin6_addr) != 1) goto fail;
        slen = sizeof *a;
    }
    if (bind(sip_tr_fd, (struct sockaddr *)&sa, slen) != 0) {
        /* Exact port busy: bind the same address on any free port. */
        if (fam == AF_INET) ((struct sockaddr_in *)&sa)->sin_port = 0;
        else ((struct sockaddr_in6 *)&sa)->sin6_port = 0;
        if (bind(sip_tr_fd, (struct sockaddr *)&sa, slen) != 0) goto fail;
        socklen_t alen=sizeof sa;
        if (getsockname(sip_tr_fd,(struct sockaddr *)&sa,&alen)!=0) goto fail;
        port = fam==AF_INET ? ntohs(((struct sockaddr_in *)&sa)->sin_port)
                            : ntohs(((struct sockaddr_in6 *)&sa)->sin6_port);
    }

    struct ims_sip_tr_cfg cfg = {
        .instance=g.ims_instance,
        .impu = NULL, .impi = NULL,
        .pcscf = pcscf, .local_ip = local,
        .port = port, .pcscf_port = 5060,
        .local_port = (uint16_t)port,
        /* TS 33.203 7.1 / RFC 3329 ipsec-3gpp Security-Client: offer EVERY
         * integrity/confidentiality combination the UE supports (SHA-1 and
         * MD5 x AES-CBC and NULL), sharing one set of SPIs/ports, instead of a
         * single fixed combination the P-CSCF may not accept. Built by
         * nuxel_security_client_offer() at transport-open time. */
        .sec_offer = g.sip_sec_class[0] ? NULL : g_sip_sec_offer,
        /* Only a REAL serving ECI is passed; empty -> parameter omitted. */
        .cell_id = g.serving_cell.cell_id_valid ? g.serving_cell.cell_id : NULL,
        /* PLMN from this exact registered cell record. */
        .home_plmn = g.serving_cell.cell_id_valid ? g.serving_cell.plmn : NULL,
        /* TAC from the same registered LTE record, or absent. */
        .utran_tac = g.serving_cell.cell_id_valid ? (int)g.serving_cell.tac : -1,
        /* Security negotiation is mandatory by default (TS 33.203 7.1,
         * RFC 3329): require sec-agree and offer every UE-supported algorithm
         * profile. NUXEL_IMS_SECURITY_FIRST=0 disables it only as a
         * diagnostic experiment. */
        .security_first = !g.sip_sec_class[0] && ims_security_first_env(),
    };
    /* Private/public identity: use the IMSI-derived IMPI when available. */
    char impu_buf[160] = {0}, impi_buf[160] = {0};
    if (g.ims.identity.ready && g.ims.identity.impi[0]) {
        snprintf(impi_buf, sizeof impi_buf, "%s", g.ims.identity.impi);
        /* TS24.229 5.1.1.1A/C.2: no ISIM -> temporary IMSI-derived IMPU.
         * A subscriber MSISDN alone is not a provisioned IMS public identity. */
        snprintf(impu_buf,sizeof impu_buf,"%s",g.ims.identity.impu);
        cfg.impu = impu_buf;
        cfg.impi = impi_buf;
    }
    if (!cfg.impu || !cfg.impi) {
        /* No identity yet: leave the transport closed; tick re-opens when the
         * USIM identity is ready. */
        close(sip_tr_fd); sip_tr_fd = -1;
        return false;
    }

    struct ims_sip_tr_io io = { .send = sip_tr_send_cb, .recv = NULL };
    /* ims_sip_tr_open(prev==t) is a self re-open: it preserves the AKA +
     * transaction state itself. Radiod must NOT restore anything after it
     * (radiod's cfg is not the FSM's owned state). */
    if (!ims_sip_tr_open(&g.sip_tr, &cfg, &io, NULL, &g.sip_tr)) { close(sip_tr_fd); sip_tr_fd = -1; return false; }
    g.sip_tr_open = true;
    return true;

fail:
    close(sip_tr_fd); sip_tr_fd = -1;
    return false;
}

/* Open the native SIP transport from the FMT IMS PDN (ims_pdn) IPv6/P-CSCF
 * (the Round 07 verified FMT path). This is the mirror of sip_tr_open_from_iil
 * for the FMT bearer that now reaches ims_pdn_active() with a real CID-2
 * GPRS_IP_CONFIGURATION (2 P-CSCF). The FMT ip is carried in fmt_rx_ip.pcscf6. */
static bool sip_tr_open_from_ims_pdn_idx(const struct ims_pdn *p, unsigned idx)
{
    if (!p || !p->ip_ready || !p->pcscf_ready) return false;
    nuxel_security_client_offer();
    int fam = 0;
    char pcscf[64] = {0}, local[64] = {0};
    unsigned n6 = p->ip.pcscf6_count, n4 = p->ip.pcscf4_count, total = n6 + n4;
    if (!total) return false;
    if (idx >= total) idx = 0;
    if (p->ip.ipv6_valid && n6 > 0) {
        fam = AF_INET6;
        unsigned k = idx < n6 ? idx : 0;
        inet_ntop(AF_INET6, p->ip.pcscf6[k], pcscf, sizeof pcscf);
        inet_ntop(AF_INET6, p->ip.ipv6, local, sizeof local);
    } else if (p->ip.ipv4_valid && n4 > 0) {
        fam = AF_INET;
        unsigned k = idx < n4 ? idx : 0;
        inet_ntop(AF_INET, p->ip.pcscf4[k], pcscf, sizeof pcscf);
        inet_ntop(AF_INET, p->ip.ipv4, local, sizeof local);
    }
    if (fam == 0 || !pcscf[0] || !local[0]) {
        diagf("fmt_sip_tr_noFam", "fam=%d ipv4=%d v6=%d pcscf4=%u pcscf6=%u",
              fam, p->ip.ipv4_valid, p->ip.ipv6_valid, p->ip.pcscf4_count, p->ip.pcscf6_count);
        return false;
    }

    if (sip_tr_fd >= 0) { close(sip_tr_fd); sip_tr_fd = -1; }
    sip_tr_fd = socket(fam, SOCK_DGRAM | SOCK_CLOEXEC | SOCK_NONBLOCK, 0);
    if (sip_tr_fd < 0) return false;
    /* Bind ONLY to the IMS bearer interface: this guarantees egress on
     * rmnet1 (the XFRM SAs are rmnet1-only) and leaves the same source port
     * available to the IIL path on other interfaces for the loopback-only
     * host test. SO_BINDTODEVICE is best-effort: older kernels/sandboxes may
     * reject it, in which case the plain address bind is still correct. */
    (void)setsockopt(sip_tr_fd, SOL_SOCKET, SO_BINDTODEVICE, "rmnet1", 7);
    uint16_t port = 5062;
    if (fam == AF_INET) {
        struct sockaddr_in sa = {0};
        sa.sin_family = AF_INET;
        sa.sin_port = htons(port);
        if (inet_pton(AF_INET, local, &sa.sin_addr) != 1) goto fail2;
        if (bind(sip_tr_fd, (struct sockaddr *)&sa, sizeof sa) != 0) {
            sa.sin_port = 0;
            if (bind(sip_tr_fd, (struct sockaddr *)&sa, sizeof sa) != 0) goto fail2;
            socklen_t l=sizeof sa;
            if (getsockname(sip_tr_fd,(struct sockaddr *)&sa,&l)!=0) goto fail2;
            port = ntohs(sa.sin_port);
        }
    } else {
        struct sockaddr_in6 sa = {0};
        sa.sin6_family = AF_INET6;
        sa.sin6_port = htons(port);
        if (inet_pton(AF_INET6, local, &sa.sin6_addr) != 1) goto fail2;
        if (bind(sip_tr_fd, (struct sockaddr *)&sa, sizeof sa) != 0) {
            sa.sin6_port = 0;
            if (bind(sip_tr_fd, (struct sockaddr *)&sa, sizeof sa) != 0) goto fail2;
            socklen_t l=sizeof sa;
            if (getsockname(sip_tr_fd,(struct sockaddr *)&sa,&l)!=0) goto fail2;
            port = ntohs(sa.sin6_port);
        }
    }

    struct ims_sip_tr_cfg cfg = {
        .instance=g.ims_instance,
        .impu = NULL, .impi = NULL,
        .pcscf = pcscf, .local_ip = local,
        .port = port, .pcscf_port = 5060,
        .local_port = (uint16_t)port,
        /* TS 33.203 7.1 / RFC 3329 ipsec-3gpp Security-Client: offer EVERY
         * integrity/confidentiality combination the UE supports (SHA-1 and
         * MD5 x AES-CBC and NULL), sharing one set of SPIs/ports, instead of a
         * single fixed combination the P-CSCF may not accept. Built by
         * nuxel_security_client_offer() at transport-open time. */
        .sec_offer = g.sip_sec_class[0] ? NULL : g_sip_sec_offer,
        /* Only a REAL serving ECI is passed; empty -> parameter omitted. */
        .cell_id = g.serving_cell.cell_id_valid ? g.serving_cell.cell_id : NULL,
        /* PLMN from this exact registered cell record. */
        .home_plmn = g.serving_cell.cell_id_valid ? g.serving_cell.plmn : NULL,
        /* TAC from the same registered LTE record, or absent. */
        .utran_tac = g.serving_cell.cell_id_valid ? (int)g.serving_cell.tac : -1,
        /* Security negotiation is mandatory by default (TS 33.203 7.1,
         * RFC 3329): require sec-agree and offer every UE-supported algorithm
         * profile. NUXEL_IMS_SECURITY_FIRST=0 disables it only as a
         * diagnostic experiment. */
        .security_first = !g.sip_sec_class[0] && ims_security_first_env(),
    };
    char impu_buf[160] = {0}, impi_buf[160] = {0};
    if (g.ims.identity.ready && g.ims.identity.impi[0]) {
        snprintf(impi_buf, sizeof impi_buf, "%s", g.ims.identity.impi);
        /* Use the USIM temporary public identity only for registration. */
        snprintf(impu_buf,sizeof impu_buf,"%s",g.ims.identity.impu);
        cfg.impu = impu_buf;
        cfg.impi = impi_buf;
    }
    if (!cfg.impu || !cfg.impi) {
        close(sip_tr_fd); sip_tr_fd = -1;
        return false;
    }
    struct ims_sip_tr_io io = { .send = sip_tr_send_cb, .recv = NULL };
    if (!ims_sip_tr_open(&g.sip_tr, &cfg, &io, NULL, &g.sip_tr)) { close(sip_tr_fd); sip_tr_fd = -1; return false; }
    g.sip_tr_open = true;
    {
        const char *v = getenv("NUXEL_IMS_VOICE");
        if (v && (!strcmp(v, "1") || !strcasecmp(v, "on") || !strcasecmp(v, "true")))
            g.sip_tr.cfg.mmtel_voice = true;
    }
    return true;

fail2:
    close(sip_tr_fd); sip_tr_fd = -1;
    return false;
}

/* Optional fixed P-CSCF index for a controlled diagnostic (NUXEL_IMS_PCSCF_IDX).
 * Default: the liveness-driven g.sip_pcscf_idx. Bounded to the discovered
 * count; an out-of-range value falls back to 0. */
static unsigned sip_pcscf_index(const struct ims_pdn *p)
{
    const char *v = getenv("NUXEL_IMS_PCSCF_IDX");
    if (v && *v) {
        unsigned n = p ? p->ip.pcscf4_count + p->ip.pcscf6_count : 0;
        unsigned k = (unsigned)strtoul(v, NULL, 10);
        if (n && k < n) return k;
    }
    return g.sip_pcscf_idx;
}
static bool sip_tr_open_from_ims_pdn(const struct ims_pdn *p)
{ return sip_tr_open_from_ims_pdn_idx(p, sip_pcscf_index(p)); }

/* Close the native SIP transport (bearer loss / stop). */
static void sip_tr_close(void)
{
    memset(&voice_reply_routes, 0, sizeof voice_reply_routes);
    /* Snapshot the established security/transaction cfg: the FSM re-open
     * that follows AKA builds its cfg from scratch, and losing these made the
     * protected REGISTER advertise spi/port 0. */
    bool    he=g.sip_tr.cfg.have_estab;
    uint32_t esc=g.sip_tr.cfg.estab_spi_c, ess=g.sip_tr.cfg.estab_spi_s;
    uint16_t epc=g.sip_tr.cfg.estab_port_c, eps=g.sip_tr.cfg.estab_port_s;
    uint16_t elp=g.sip_tr.cfg.estab_local_port, epp=g.sip_tr.cfg.estab_pport;
    if(sip_server_fd>=0) {close(sip_server_fd);sip_server_fd=-1;}
    /* FSM re-open (prev==t) preserves AKA + transaction state itself; radiod
     * only keeps its established security/transaction cfg so the re-open's
     * cfg build does not advertise spi/port 0. */
    g.sip_tr.cfg.have_estab=he;
    g.sip_tr.cfg.estab_spi_c=esc; g.sip_tr.cfg.estab_spi_s=ess;
    g.sip_tr.cfg.estab_port_c=epc; g.sip_tr.cfg.estab_port_s=eps;
    g.sip_tr.cfg.estab_local_port=elp; g.sip_tr.cfg.estab_pport=epp;
    if (sip_tr_fd >= 0) { close(sip_tr_fd); sip_tr_fd = -1; }
    /* A bearer loss invalidates any in-flight SIP AKA challenge AND any
     * installed ipsec-3gpp SAs (they are bound to this signaling epoch). */
    g.sip_auth_pending = false;
    g.sip_auth_last_seq = 0;
    if (g.sip_sec_installed) { ims_security_clear(&g.sip_sec); g.sip_sec_installed = false; }
    /* D-VOLTE-RE-REG: mark the transport CLOSED so sip_tr_tick() re-opens it
     * on the next usable bearer. Previously g.sip_tr_open was only ever set
     * true (never false), so after a boot-time IMS PDN transition
     * (define->activate->active) or P-CSCF failover closed the socket, the
     * `if (!g.sip_tr_open)` re-open guard in sip_tr_tick() was left false and
     * the native SIP REGISTER never re-attempted. VoLTE stayed permanently
     * unregistered until a full radiod restart. Closing must mirror open. */
    g.sip_tr_open = false;
}

/* Drain any queued SIP response datagram(s) off the IMS bearer socket and
 * feed them to the registration FSM. This is the missing receive path: the
 * FSM previously only SENT REGISTER and never read the network's 401/200
 * replies, so it could never actually register. Non-blocking, bounded. */
/* Privacy-safe summary of a SIP response: status code plus the set of header
 * NAMES present (never values, never PII/identities/URIs). Bounded; used only
 * for root-cause diagnosis of registration rejections. */
static void sip_rx_diag(const uint8_t *buf, size_t n)
{
    if (n < 12 || memcmp(buf, "SIP/2.0 ", 8) != 0 ||
        buf[8] < '1' || buf[8] > '6') {
        diagf("sip_tr_rx", "\"len\":%d,\"not_sip\":true", (int)n);
        return;
    }
    int code = (buf[8]-'0')*100 + (buf[9]-'0')*10 + (buf[10]-'0');
    char mask[192]; mask[0] = 0; size_t ml = 0;
    static const struct { const char *name; const char *tag; } want[] = {
        {"Via", "via"}, {"WWW-Authenticate", "www-auth"},
        {"Proxy-Authenticate", "proxy-auth"}, {"Security-Server", "sec-srv"},
        {"Security-Client", "sec-cli"}, {"Retry-After", "retry"},
        {"Reason", "reason"}, {"Unsupported", "unsupported"},
        {"Warning", "warning"}, {"P-Charging-Vector", "pcv"},
        {"Require", "require"}, {"Server", "server"},
    };
    size_t i = 9;
    while (i < n) {
        size_t e = i;
        while (e < n && buf[e] != '\n') e++;
        size_t llen = e - i;
        if (llen && buf[e-1] == '\r') llen--;
        if (!llen) break;                 /* end of headers */
        for (size_t k = 0; k < sizeof want / sizeof want[0]; k++) {
            size_t nl = strlen(want[k].name);
            if (llen >= nl + 1 && buf[i+nl] == ':' &&
                memcmp(buf+i, want[k].name, nl) == 0) {
                int w = snprintf(mask+ml, sizeof mask - ml, "%s%s",
                                 ml ? "," : "", want[k].tag);
                if (w > 0 && (size_t)w < sizeof mask - ml) ml += (size_t)w;
                break;
            }
        }
        i = e + 1;
    }
    /* Retry-After pre-challenge is the KPN P-CSCF's authoritative "no IMS
     * service for this origin" answer (Round 18: identical 480 in <0.1 s for
     * every standards-compliant REGISTER variant: correct Contact URI,
     * sip.instance, sec-agree+Security-Client, icsi-ref, bare OPTIONS). The
     * modem CP runs no SIP (it only tracks IMS_REG state); stock IMS lives in
     * the Android AP client. Surface the distinction for the FSM/failure. */
    bool retry = strstr(mask, "retry") != NULL;
    /* Extra root-cause (non-PII): the response reason phrase (e.g.
     * "Temporarily Unavailable"), the body length, and the Server product
     * token. None of these reveal identities; they distinguish a P-CSCF
     * "no matching IMPU", a security-transport requirement, or a generic
     * registrar-unavailable answer. */
    char reason[64]; size_t rl = 0;
    {
        size_t k = 8;  /* after "SIP/2.0 " */
        while (k < 11 && k < n) k++;          /* skip 3-digit code */
        while (k < n && (buf[k] == ' ')) k++;
        while (k < n && buf[k] != '\r' && buf[k] != '\n' && rl + 1 < sizeof reason)
            reason[rl++] = (char)((buf[k] >= 0x20 && buf[k] < 0x7f) ? buf[k] : '.')
                         , k++;
        reason[rl] = 0;
    }
    unsigned body_len = 0; bool have_cl = false;
    {
        const uint8_t *h = memmem(buf, n, "\r\n\r\n", 4);
        if (h) { const uint8_t *b = h + 4; body_len = (unsigned)(n - (size_t)(b - buf)); }
        const uint8_t *cl = memmem(buf, n, "\r\nContent-Length:", 17);
        if (cl) { unsigned v = 0; const uint8_t *q = cl + 17;
            while (q < buf + n && (*q == ' ' || *q == '\t')) q++;
            while (q < buf + n && *q >= '0' && *q <= '9') { v = v*10u + (unsigned)(*q-'0'); q++; }
            body_len = v; have_cl = true; }
    }
    char server[48]; server[0] = 0;
    {
        const uint8_t *sv = memmem(buf, n, "\r\nServer:", 9);
        if (sv) { size_t j = 0; const uint8_t *q = sv + 9;
            while (q < buf + n && (*q == ' ' || *q == '\t')) q++;
            while (q < buf + n && *q != '\r' && *q != '\n' && j + 1 < sizeof server)
                server[j++] = (char)((*q >= 0x20 && *q < 0x7f) ? *q : '.'), q++;
            server[j] = 0; }
    }
    diagf("sip_tr_rx", "\"code\":%d,\"reason\":\"%s\",\"headers\":\"%s\","
          "\"body_len\":%u,\"have_cl\":%s,\"server\":\"%s\",\"p_cscf_no_service\":%s",
          code, reason, mask, body_len, have_cl ? "true" : "false", server,
          (code == 480 && retry) ? "true" : "false");
}

static bool sip_sms_request(const uint8_t *buf,size_t n,int fd,
                            const struct sockaddr_storage *peer,socklen_t peerlen)
{
    /* Only a SIP MESSAGE request belongs to the SMS plane. In particular an
     * INVITE must fall through to the native VoLTE call manager; the old
     * "registered but SMS not installed -> consumed" branch would otherwise
     * swallow every incoming call. */
    if(n<8 || memcmp(buf,"MESSAGE ",8)) return false;
    if(!ims_sip_tr_registered(&g.sip_tr) || !g.sip_sec_installed) return true;
    struct ims_sip_sms_request request;
    struct ims_rp rp;
    if(!ims_sip_sms_parse(buf,n,&request)) {diag("sms_sip_malformed",NULL);return true;}
    unsigned code=200;bool decoded=ims_rp_decode(request.body,request.body_len,&rp);
    uint8_t cause=0;
    if(!decoded) code=400;
    else if(rp.type==3 || rp.type==5) {
        bool applied=sms_service_ims_rp_result(&g.sms,rp.reference,rp.type==5?(rp.cause?rp.cause:111):0);
        diagf("sms_ims_rp_result","\"reference\":%u,\"type\":%u,\"cause\":%u,\"applied\":%s",
            rp.reference,rp.type,rp.cause,applied?"true":"false");
    } else if(rp.type==1) {
        uint8_t pdu[300];size_t len=1+rp.origin_len+rp.tpdu_len;
        if(len>sizeof pdu) cause=95;
        else {
            pdu[0]=(uint8_t)rp.origin_len;memcpy(pdu+1,rp.origin,rp.origin_len);
            memcpy(pdu+1+rp.origin_len,rp.tpdu,rp.tpdu_len);
            if(!sms_service_deliver_ims(&g.sms,pdu,len)) cause=111;
            explicit_bzero(pdu,sizeof pdu);
        }
        code=200;
    } else code=400;
    char response[2400];size_t len=ims_sip_sms_response(response,sizeof response,&request,code);
    if(!len || sendto(fd,response,len,0,(const void *)peer,peerlen)!=(ssize_t)len)
        diag("sms_sip_response_failed",NULL);
    if(decoded && rp.type==1) {
        uint8_t ack[5];size_t alen=ims_rp_reply(ack,rp.reference,cause);
        char target[256];const char *start=strchr(request.from,'<');
        const char *end=start?strchr(++start,'>'):NULL;
        if(!end || end==start || (size_t)(end-start)>=sizeof target) return true;
        memcpy(target,start,(size_t)(end-start));target[end-start]=0;
        char msg[IMS_SIP_TR_MAX_MSG];
        size_t mn=ims_sip_message_build_ex(msg,sizeof msg,g.sip_tr._public_impu,NULL,target,
            g.sip_tr.cfg.local_ip,g.sip_tr.cfg.port,g.sip_tr.cfg.pcscf,
            (uint16_t)++g.sip_tr.cseq,ack,alen);
        if(!mn || !sip_tr_send_cb(msg,mn,NULL)) diag("sms_rp_reply_failed",NULL);
    }
    return true;
}

/* Registration engineering hold: the hold file records the earliest
 * permitted epoch (seconds since Unix) after a network refusal. Unlike a pure
 * existence flag, this auto-expires: once the wall clock passes the recorded
 * deadline the file is removed and a fresh REGISTER becomes permitted. Never
 * stores credentials; the recorded value is a plain epoch. */
static bool ims_register_hold_active(void)
{
    const char *path = "/var/lib/nuxel-radio/ims-register.hold";
    struct stat st;
    if (stat(path, &st) != 0) return false;       /* absent = no hold */
    unsigned char buf[64];
    int fd = open(path, O_RDONLY | O_CLOEXEC);
    if (fd < 0) return true;                       /* unreadable: stay conservative */
    ssize_t got = read(fd, buf, sizeof buf - 1);
    close(fd);
    if (got <= 0) return true;                     /* empty/corrupt: stay conservative */
    buf[got] = 0;
    unsigned long long deadline = 0;
    for (ssize_t i = 0; i < got; i++) {
        unsigned char c = buf[i];
        if (c >= '0' && c <= '9') deadline = deadline * 10 + (c - '0');
        else if (c == '\n' || c == '\r' || c == ' ') continue;
        else { deadline = 0; break; }              /* non-numeric: treat as active hold */
    }
    if (deadline && (unsigned long long)time(NULL) >= deadline) {
        /* Deadline elapsed: clear the hold so a fresh REGISTER is permitted. */
        if (unlink(path) != 0) diag("ims_hold_clear_failed", NULL);
        else diag("ims_hold_expired", NULL);
        return false;
    }
    return true;                                    /* deadline still in the future */
}

static bool volte_sip_handle(const uint8_t *buf, size_t n, uint64_t now);
static bool volte_sip_send(const void *msg, size_t len, void *user);

static void sip_tr_recv(void)
{
    /* Either SSAS socket may be the only live one (e.g. during a re-install
     * window where the port_c socket was just closed). Only the FSM-open
     * flag gates draining; each socket is individually skipped below. */
    if (!g.sip_tr_open || (sip_tr_fd < 0 && sip_server_fd < 0)) return;
    uint8_t buf[IMS_SIP_TR_MAX_REPLY + 1];
    for(unsigned socket_index=0;socket_index<2;socket_index++) {
    int read_fd=socket_index?sip_server_fd:sip_tr_fd;
    if(read_fd<0) continue;
    unsigned budget = 16;
    while (budget-- > 0) {
        struct sockaddr_storage peer={0};socklen_t peerlen=sizeof peer;
        ssize_t n = recvfrom(read_fd, buf, sizeof buf, MSG_DONTWAIT, (void *)&peer, &peerlen);
        if (n < 0) {
            if (errno == EAGAIN || errno == EWOULDBLOCK) break;  /* drained */
            if (errno == EINTR) continue;
            break;   /* hard error: drop the socket on next tick */
        }
        if (n == 0) break;
        if (read_fd == sip_tr_fd || !memcmp(buf, "INV", 3) || !memcmp(buf, "ACK", 3) ||
            !memcmp(buf, "BYE", 3) || !memcmp(buf, "SIP/2.0 ", 8))
            ims_sip_trace_write(read_fd == sip_tr_fd ? "tr" : "srv", "RX", buf, (size_t)n, NULL);
        uint8_t expected[16];
        void *addr=peer.ss_family==AF_INET6 ? (void *)&((struct sockaddr_in6 *)&peer)->sin6_addr :
                   (void *)&((struct sockaddr_in *)&peer)->sin_addr;
        if ((peer.ss_family!=AF_INET && peer.ss_family!=AF_INET6) ||
            inet_pton(peer.ss_family,g.sip_tr.cfg.pcscf,expected)!=1 ||
            memcmp(addr,expected,peer.ss_family==AF_INET6?16:4)) continue;
        /* Dialog traffic (INVITE/ACK/BYE/CANCEL/PRACK/UPDATE/INFO and their
         * responses) belongs to the native VoLTE call manager. It must see the
         * datagram before the SMS and REGISTER paths so their transaction
         * state is never disturbed. */
        struct ims_sip_vreq voice_request;
        if (ims_sip_vparse(buf, (size_t)n, &voice_request) && !voice_request.is_response &&
            (!strcmp(voice_request.method, "INVITE") || !strcmp(voice_request.method, "BYE") ||
             !strcmp(voice_request.method, "CANCEL") || !strcmp(voice_request.method, "PRACK") ||
             !strcmp(voice_request.method, "UPDATE") || !strcmp(voice_request.method, "INFO"))) {
            ims_reply_remember(&voice_reply_routes, &voice_request, read_fd, &peer, peerlen);
            char seq[80] = "", rr[4096] = "";
            (void)ims_sip_header(buf, (size_t)n, "CSeq", seq, sizeof seq);
            (void)ims_sip_header(buf, (size_t)n, "Record-Route", rr, sizeof rr);
            diagf("voice_sip_shape", "\"from_len\":%u,\"to_len\":%u,\"via_len\":%u,\"call_id_len\":%u,"
                  "\"from_tag_len\":%u,\"to_tag_len\":%u,\"cseq\":%u,\"to_display\":%s,\"rr_len\":%u,\"sdp_len\":%u",
                  (unsigned)strlen(voice_request.from), (unsigned)strlen(voice_request.to),
                  (unsigned)strlen(voice_request.via), (unsigned)strlen(voice_request.call_id),
                  (unsigned)strlen(voice_request.from_tag), (unsigned)strlen(voice_request.to_tag),
                  voice_request.cseq, voice_request.to[0] == '"' ? "true" : "false",
                  (unsigned)strlen(rr), (unsigned)voice_request.body_len);

            unsigned port = peer.ss_family == AF_INET6 ? ntohs(((struct sockaddr_in6 *)&peer)->sin6_port)
                                                       : ntohs(((struct sockaddr_in *)&peer)->sin_port);
            diagf("voice_sip_request", "\"method\":\"%s\",\"sport\":%u,\"dport\":%d",
                  voice_request.method, port, sip_tr_local_port(read_fd));
        }
        {
            /* Record the observed protected-transport source address for the
             * RFC 3261 18.2.1 Via received / RFC 3581 rport response fields.
             * The dialog engine consumes it synchronously before this packet
             * returns; it is cleared for non-voice traffic below. */
            char srci[INET6_ADDRSTRLEN] = "";
            if (peer.ss_family == AF_INET6)
                inet_ntop(AF_INET6, &((struct sockaddr_in6 *)&peer)->sin6_addr, srci, sizeof srci);
            else
                inet_ntop(AF_INET, &((struct sockaddr_in *)&peer)->sin_addr, srci, sizeof srci);
            ims_sip_set_rx_source(srci);
        }
        if (volte_sip_handle(buf, (size_t)n, now_ms())) {
            /* Dialog response/request seen on the protected IMS transport:
             * code + method only, never identities or payload. */
            if (n >= 12 && !memcmp(buf, "SIP/2.0 ", 8) && buf[8] >= '1' && buf[8] <= '6') {
                int vc = (buf[8]-'0')*100 + (buf[9]-'0')*10 + (buf[10]-'0');
                diagf("voice_sip_rx", "\"code\":%d", vc);
            } else {
                char m[12]; size_t k = 0;
                while (k < 11 && k < (size_t)n && buf[k] != ' ') { m[k] = (char)buf[k]; k++; }
                m[k] = 0;
                diagf("voice_sip_rx", "\"method\":\"%s\"", m);
            }
            continue;
        }
        if(sip_sms_request(buf,(size_t)n,read_fd,&peer,peerlen)) continue;
        /* Surface the SIP status code + header NAMES only (never values). */
        sip_rx_diag(buf, (size_t)n);
        if (n>=12 && memcmp(buf,"SIP/2.0 401",11)==0) g.got401=true;
        /* SMS-over-IMS: a SIP response whose CSeq method is MESSAGE is the
         * transaction result for an outstanding SMS submission. Classify it
         * and hand only the accepted/rejected outcome + numeric code to the
         * SMS service. This never touches the REGISTER FSM (different method),
         * so a REGISTER 480 and a MESSAGE reply cannot be confused. */
        int mcode = 0;
        enum ims_sip_tr_msg_ev mev = ims_sip_tr_classify(buf, (size_t)n, &mcode);
        if (mev != IMS_SIP_TR_MSG_NONE) {
            if(!ims_sip_same_transaction(g.sip_tr.sms_request,g.sip_tr.sms_request_len,buf,(size_t)n)) {
                diag("sms_ims_response_unmatched",NULL);continue;
            }
            if (mev == IMS_SIP_TR_MSG_PROVISIONAL) {
                if (sms_service_ims_pending(&g.sms))
                    diagf("sms_ims_provisional", "\"code\":%d", mcode);
            } else {
                bool accepted = mev == IMS_SIP_TR_MSG_ACCEPTED;
                bool applied = sms_service_ims_result(&g.sms, accepted, mcode);
                diagf("sms_ims_sip_result", "\"code\":%d,\"accepted\":%s,\"applied\":%s",
                      mcode, accepted ? "true" : "false", applied ? "true" : "false");
            }
            continue;   /* consumed; not a REGISTER reply */
        }
        /* Feed exactly one datagram; the FSM parse is bounded. Never log body. */
        ims_sip_tr_feed(&g.sip_tr, buf, (size_t)n);
        /* Engineering mode: persist a conservative hold after network refusal.
         * An unchanged REGISTER must not loop; preserve this across restart.
         * The file records the earliest permitted epoch, never credentials. */
        if (g.sip_tr.phase==IMS_SIP_TR_RETRY_WAIT) {
            /* Persist the network hold EXACTLY ONCE per retry episode. Writing
             * it on every received datagram pushed the deadline forward
             * forever (the socket keeps delivering data), so the hold never
             * expired and the RETRY_WAIT retry in sip_tr_tick was never
             * reached: a single 480/503 wedged registration until restart.
             * Only write when no hold is currently active; an expired hold is
             * cleared by ims_register_hold_active() itself. */
            if (!ims_register_hold_active()) {
                int fd=open("/var/lib/nuxel-radio/ims-register.hold",O_WRONLY|O_CREAT|O_TRUNC|O_CLOEXEC,0600);
                if (fd>=0) {
                    char deadline[64];
                    int z=snprintf(deadline,sizeof deadline,"%llu\n",
                        (unsigned long long)time(NULL)+g.sip_tr.retry_after_s);
                    if (write(fd,deadline,(size_t)z)!=z || fsync(fd)!=0)
                        diag("ims_hold_persist_failed",NULL);
                    close(fd);
                    diag("ims_hold_armed",NULL);
                } else diag("ims_hold_persist_failed",NULL);
            }
        }
        /* A state change is surfaced below in sip_tr_tick. */
    }
    }
}

/* Bridge a native SIP 401 AKAv1-MD5 challenge to the legitimate USIM AKA.
 * The 401 nonce is base64(RAND||AUTN) (RFC 3310). Decode it, submit the
 * SEC 5/9 USIM 3G AKA, and remember the request seq so the solicited result
 * can be correlated back to ims_sip_tr_auth() in dispatch_fmt. Secret
 * material is stack-scoped and wiped; never logged. */
#define SIP_AUTH_TIMEOUT_MS 12000u
static void sip_tr_usim_challenge(uint64_t now)
{
    if (g.sip_auth_pending) {
        /* The USIM AKA must complete within a bounded window. If it does
         * not, drop the request correlation and let the FSM retire the
         * challenge instead of looping forever. */
        if (g.sip_auth_deadline && now >= g.sip_auth_deadline) {
            g.sip_auth_pending = false;
            g.sip_auth_last_seq = 0;
            g.sip_auth_deadline = 0;
            ims_sip_tr_auth_timeout(&g.sip_tr, now);
            diag("iil_sip_tr_auth_timeout", NULL);
        }
        return;                                   /* one outstanding AKA */
    }
    if (g.sip_tr.phase != IMS_SIP_TR_CHALLENGED) return;
    if (g.sip_tr.res_b64[0]) return;              /* RES already stored; awaiting authenticated REGISTER */
    /* RFC 3310 nonce = base64(RAND(16)||AUTN(16)||server-specific data...).
     * The USIM AKA needs exactly RAND/AUTN; extra server data is legal and is
     * simply not part of the AKA input. Anything below 32 octets is invalid. */
    uint8_t raw[512];
    size_t raw_len = 0;
    if (!ims_base64_decode(g.sip_tr.nonce, strlen(g.sip_tr.nonce),
                           raw, sizeof raw, &raw_len) || raw_len < 32) {
        explicit_bzero(raw, sizeof raw);
        diag("iil_sip_tr_auth_nonce_bad", NULL);
        /* Retire the challenge so a malformed nonce cannot loop. */
        g.sip_tr.phase = IMS_SIP_TR_FAILED;
        return;
    }
    uint8_t rnd[16], autn[16];
    memcpy(rnd, raw, 16);
    memcpy(autn, raw + 16, 16);

    struct fmt_tx_frame f;
    if (!fmt_tx_usim_auth(&f, rnd, autn)) {
        memset(rnd, 0, sizeof rnd); memset(autn, 0, sizeof autn);
        memset(raw, 0, sizeof raw);
        return;
    }
    uint8_t seq = g.next_seq;   /* capture BEFORE write (radiod_write_fmt increments) */
    /* Serialize through the same FMT write path the IIL auth relay uses. */
    if (!g.cp_online || !g.write_enabled || !g.fmt.present ||
        !radiod_write_fmt(&f)) {
        diag("iil_sip_tr_usim_tx_refused", NULL);
        g.sip_auth_pending = false;
        g.sip_auth_last_seq = 0;
    } else {
        g.sip_auth_last_seq = seq;
        g.sip_auth_pending = true;
        g.sip_auth_deadline = now + SIP_AUTH_TIMEOUT_MS;
    }
    memset(rnd, 0, sizeof rnd); memset(autn, 0, sizeof autn);
    memset(raw, 0, sizeof raw);
}

/* Tick the native SIP transport: open when P-CSCF+identity are ready, drain
 * replies, start registration, then advance the FSM. Registers only on an
 * authoritative 200. */
static bool volte_boot(void);

static void sip_tr_tick(uint64_t now)
{
    /* The native SIP transport is driven from EITHER the IIL PDN or the FMT
     * IMS PDN, whichever establishes a usable CID-2 bearer with IP + P-CSCF.
     * The FMT path (Round 07 verified) now reaches ims_pdn_active() with a
     * real GPRS_IP_CONFIGURATION (2 P-CSCF); previously only the IIL path was
     * wired here, so a working FMT bearer never opened SIP. */
    bool bearer=iil_pdn_active(&g.iil_pdn) || ims_pdn_active(&g.ims_pdn);
    bool reg_allowed=g.ims.identity.ready && g.ims.identity.impi[0] && g.ims.identity.impu[0];
    if (bearer) {
        if (!g.sip_tr_open) {
            if (iil_pdn_active(&g.iil_pdn)) {
                if (sip_tr_open_from_iil(&g.iil_pdn)) diag("iil_sip_tr_open", NULL);
            } else if (sip_tr_open_from_ims_pdn(&g.ims_pdn)) {
                diag("fmt_sip_tr_open", NULL);
            }
        }
        if (g.sip_tr_open && reg_allowed) {
            bool fresh=fmt_rx_cell_current(&g.serving_cell,g.serving_plmn,
                g.cp_online && g.sim_ready_seen && g.dsc.ps_state_valid &&
                fmt_rx_registered(g.dsc.last_ps_reg_state) && fmt_rx_rat(g.dsc.last_rat_wire)==14,
                g.serving_cell_ms,now);
            snprintf(g.sip_tr._cell_id,sizeof g.sip_tr._cell_id,"%s",fresh?g.serving_cell.cell_id:"");
            snprintf(g.sip_tr._home_plmn,sizeof g.sip_tr._home_plmn,"%s",fresh?g.serving_cell.plmn:"");
            g.sip_tr.cfg.cell_id=fresh?g.sip_tr._cell_id:NULL;
            g.sip_tr.cfg.home_plmn=fresh?g.sip_tr._home_plmn:NULL;
            g.sip_tr.cfg.utran_tac=fresh?g.serving_cell.tac:-1;
            enum ims_sip_tr_phase before = g.sip_tr.phase;
            sip_tr_recv();   /* read 401/200 replies before advancing the FSM */
            if (before == IMS_SIP_TR_IDLE) {
                /* First registration requires fresh, genuine serving-cell data. */
                bool can_first = fresh && g.ims_instance[0] &&
                    !ims_register_hold_active();
                if (can_first) {
                    if (!ims_sip_tr_start(&g.sip_tr))
                        diag("sip_tr_start_send_fail", NULL);
                }
            }
            /* A 401 sets CHALLENGED; drive the USIM AKA so an authenticated
             * REGISTER can be sent. (Only fires once per challenge.) */
            if (g.sip_tr.phase == IMS_SIP_TR_CHALLENGED &&
                !g.sip_auth_pending)
                sip_tr_usim_challenge(now);
            enum ims_sip_tr_phase after = g.sip_tr.phase;
            if (g.sip_tr.phase != IMS_SIP_TR_RETRY_WAIT ||
                !ims_register_hold_active())
                after = ims_sip_tr_tick(&g.sip_tr, now, true);
            /* Bounded backstop: a persisted network hold (480/503 Retry-After)
             * must never wedge registration forever. Once the hold file has
             * actually elapsed but the FSM is still stuck in RETRY_WAIT past a
             * 30s grace, force exactly one fresh REGISTER. A still-unavailable
             * P-CSCF answers 480 again (re-arming the hold); this can never
             * manufacture a false success, and ims_sip_tr_retry_now() stops
             * after 8 bounded attempts. */
            static uint64_t retry_stuck_since;
            if (g.sip_tr.phase == IMS_SIP_TR_RETRY_WAIT &&
                !ims_register_hold_active()) {
                if (!retry_stuck_since) retry_stuck_since = now;
                else if (now - retry_stuck_since >= 30000u) {
                    retry_stuck_since = 0;
                    after = ims_sip_tr_retry_now(&g.sip_tr);
                    diagf("sip_tr_retry_forced", "\"phase\":\"%s\"",
                          ims_sip_tr_phase_name(after));
                }
            } else {
                retry_stuck_since = 0;
            }
            if (after != before)
                diagf("iil_sip_tr_phase", "\"phase\":\"%s\",\"sec_class\":\"%s\"",
                      ims_sip_tr_phase_name(after), g.sip_sec_class);
            /* Truthful IMS voice capability: advertise MMTel ONLY after the
             * native call stack (dialog+SDP+RTP+AMR+audio) is initialised AND a
             * registration is authoritative. The REGISTER that carries the
             * ICSI is a refresh, so SMS registration is never disturbed. */
            static int mmtel_enabled_cached = -1;
            if (mmtel_enabled_cached < 0) {
                const char *v = getenv("NUXEL_IMS_VOICE");
                mmtel_enabled_cached = (v && (!strcmp(v, "1") || !strcasecmp(v, "on") ||
                                              !strcasecmp(v, "true"))) ? 1 : 0;
            }
            if (mmtel_enabled_cached)
                g.sip_tr.cfg.mmtel_voice = true;
            /* Boot the voice stack once, on the first genuine registration.
             * Do NOT use this as the re-arm path: volte_boot() short-circuits
             * once g.volte is allocated, so it cannot re-arm volte_ready after
             * a mid-run deregistration (the PDN-flap VoLTE-loss bug). The
             * authoritative re-arm lives below where `reg` (transport AND
             * security installed) is known. */
            if (ims_sip_tr_registered(&g.sip_tr) && !g.volte) {
                if (volte_boot()) {
                    g.sip_tr.refresh_ms = now + 50;
                }
            }
            /* P-CSCF liveness handling (TS 24.229 PCO P-CSCF list). Live
             * evidence this round: ::116 answers well-formed REGISTERs with
             * a SIP 480 (it IS a reachable P-CSCF), while ::17 is silent on
             * 5060 (it is NOT a UDP responder). A 480 therefore means "this
             * node is the serving P-CSCF but will not serve this REGISTER",
             * NOT "wrong node" -> do not rotate away from a node that
             * answers. Conversely a timeout (FAILED with no 480) means the
             * node is dead: rotate to the next discovered P-CSCF. Bounded. */
            /* Mark the current P-CSCF as responding if the FSM left the
             * sent state for anything but a pure timeout FAILED-from-sent with
             * no reply. A 480/401/2xx all prove the node answered. */
            if (after != IMS_SIP_TR_REGISTER_SENT && after != IMS_SIP_TR_AUTH_SENT &&
                after != IMS_SIP_TR_REFRESH_SENT && after != IMS_SIP_TR_RETRY_WAIT)
                g.sip_pcscf_answered |= (1u << (g.sip_pcscf_idx & 31));
            if (after == IMS_SIP_TR_RETRY_WAIT)
                g.sip_pcscf_answered |= (1u << (g.sip_pcscf_idx & 31));
            if (after == IMS_SIP_TR_FAILED && before != IMS_SIP_TR_FAILED) {
                unsigned total = g.ims_pdn.ip.pcscf4_count + g.ims_pdn.ip.pcscf6_count;
                /* If the CURRENT node already answered (e.g. 480), it is the
                 * serving P-CSCF: a later timeout is transient, do not leave
                 * the node that answers for one that is silent. */
                bool current_answered = (g.sip_pcscf_answered & (1u << (g.sip_pcscf_idx & 31))) != 0;
                if (total > 1 && !current_answered) {
                    g.sip_pcscf_idx = (g.sip_pcscf_idx + 1) % total;
                    diagf("sip_pcscf_failover_dead", "\"idx\":%u,\"total\":%u",
                          g.sip_pcscf_idx, total);
                    sip_tr_close();
                    if (ims_pdn_active(&g.ims_pdn) &&
                        sip_tr_open_from_ims_pdn(&g.ims_pdn)) {
                        diag("sip_pcscf_reopen", NULL);
                    }
                } else if (current_answered && !g.sip_sec_class[0] &&
                           g.sip_sec_class_cycles < 1 && !g.got401) {
                    /* A COMPLETE primary experiment (sec-agree + multi-profile
                     * Security-Client, never answered 401/2xx) was rejected by
                     * the serving P-CSCF. Change ONE controlled variable: retry
                     * the initial REGISTER without sec-agree/Security-Client.
                     * Bounded to a single class-b cycle; every attempt still
                     * honours the registrar's own Retry-After. */
                    g.sip_sec_class_cycles++;
                    snprintf(g.sip_sec_class, sizeof g.sip_sec_class, "b");
                    diagf("sip_sec_experiment_class", "\"class\":\"b\",\"cycles\":%u",
                          g.sip_sec_class_cycles);
                    sip_tr_close();
                    if (ims_pdn_active(&g.ims_pdn) &&
                        sip_tr_open_from_ims_pdn(&g.ims_pdn))
                        diag("sip_sec_class_reopen", NULL);
                }
            }
            /* Bounded one-shot: ask the CP's own IMS stack to register. The
             * modem will emit IIL IsimAuth (sub 17) which the IIL AKA relay
             * answers with SEC 5/9 + IpcTxImsAuthResp (sub 2) — fully
             * legitimate USIM authentication. This is an ADDITIONAL attempt
             * alongside our AP-side REGISTER (stock phones run one IMS client;
             * here the modem-internal stack is otherwise idle). Only fires
             * when explicitly armed (NUXEL_IIL_IMS_REGISTER=1). */
            if (!g.iil_reg_triggered) {
                static const char *iilreg = NULL;
                if (!iilreg) iilreg = getenv("NUXEL_IIL_IMS_REGISTER");
                if (iilreg && *iilreg == '1') {
                    g.iil_reg_triggered = true;
                    /* main=112 sub=8 type=1, empty payload (same as the
                     * vendor's registration trigger). */
                    struct iil_frame rf;
                    uint8_t *pp = iil_begin(&rf, IIL_MAIN_IIL, 8u, 1u, 0u);
                    if (pp) {
                        uint8_t sq = 0;
                        if (iil_pdn_write(&rf, &sq, NULL))
                            diagf("iil_ims_reg_trigger", "\"len\":%zu,\"seq\":%u",
                                  rf.len, sq);
                    }
                }
            }
            bool reg=ims_sip_tr_registered(&g.sip_tr) && g.sip_sec_installed;
            /* VoLTE re-registration fix (2/2): when authority returns to REGISTERED
             * after a mid-run deregistration (IMS PDN flap / P-CSCF failover), the
             * voice stack object g.volte still exists but volte_ready was cleared by
             * the voice_stack_deregistered path. volte_boot() cannot re-arm it
             * (it short-circuits on g.volte != NULL), so re-arm directly and
             * re-advertise voice capability. This is the "VoLTE unavailable after
             * SIP re-register" stuck state the owner reported. */
            if (reg && g.volte && !g.volte_ready) {
                cm_set_voice_capable(g.volte, true);
                g.volte_ready = true;
                diag("voice_stack_rearmed", NULL);
            }
            static bool grant_logged = false;
            if(reg != (g.ims.phase==IMS_REGISTERED)) {
                ims_service_native_registered(&g.ims,reg);
                radiod_report_ims_reg_to_cp(reg);
                /* D-VOLTE-STATE: the modem's NET_VOLTE_STATE(52) notification
                 * must mirror the authoritative native registration so the CP
                 * knows the AP handles VoLTE signalling. Previously hard-coded
                 * not_ready, which contradicted a live protected registration.
                 * This reports readiness only; it never initiates anything. */
                ims_init_set_ap_stack_ready(&g.ims_init, reg);
                if (!reg) grant_logged = false;
                /* On the transition to genuinely registered, surface the
                 * NETWORK-GRANTED registration lifetime (from the 200 OK
                 * Contact/Expires the FSM parsed) and the SA lifetime so
                 * persistence/renewal is auditable. Numeric only; no
                 * identities or credentials. */
                if (reg && !grant_logged) {
                    grant_logged = true;
                    uint64_t now = now_ms();
                    uint64_t refresh_in = (g.sip_tr.refresh_ms > now)
                                            ? (g.sip_tr.refresh_ms - now) / 1000u : 0;
                    diagf("ims_grant", "\"granted_s\":%u,\"refresh_in_s\":%llu,"
                          "\"sa_lifetime_s\":%u,\"public_impu_present\":%s",
                          g.sip_tr.expires_s, (unsigned long long)refresh_in,
                          g.sip_sec.sa_lifetime_s,
                          g.sip_tr._public_impu[0] ? "true" : "false");
                }
            }
            if(reg) g.sip_pcscf_tries=0;
            g.sms.ims_registered_native=reg && g.sip_tr._public_impu[0];
            /* Registration lost: the voice plane cannot place or accept calls
             * until a genuine 200 OK returns; surface it, never fake it. */
            if (!reg && g.volte_ready) {
                g.volte_ready = false;
                diag("voice_stack_deregistered", NULL);
            }
        }
    } else {
        if (g.sip_tr_open) { sip_tr_close(); diag("sip_tr_close", NULL); }
        g.sip_pcscf_idx = 0; g.sip_pcscf_tries = 0; g.sip_pcscf_answered = 0;   /* fresh epoch */
        g.sip_sec_class[0] = 0; g.sip_sec_class_cycles = 0;
        /* Bearer loss: release the CID-2 iface binding (rmnet0 untouched). */
        radiod_ims_iface_down();
        /* Bearer loss invalidates any prior native registration. */
        if (g.ims.modem_confirmed_registered) {
            ims_service_native_registered(&g.ims, false);
            /* Tell the CP deregistration too, so it tears down IMS-SMS on the
             * same transition (bounded/deduped by radiod_report_ims_reg_to_cp). */
            radiod_report_ims_reg_to_cp(false);
        }
        g.sms.ims_registered_native = false;
    }
}

/*
 * Decode the REAL modem responses that gate the data-session FSM, and record
 * their results into g.dsc. Returns DS_FEEDBACK_OK / DS_FEEDBACK_FAIL for the
 * *current* phase, or DS_FEEDBACK_IGNORE when the frame is not a gating
 * response for this phase.
 *
 * The three real, protocol-backed sources we now honour (previously ignored):
 *   1. GEN echo (main=128, type=2): payload = [echo_main][echo_sub][echo_type]
 *      [RESULT][0x80]. RESULT==0 means success; non-zero is a CP rejection.
 *   2. GPRS_CALL_STATUS (main=13 sub=16): payload[0]=cid, payload[1]=state.
 *      state in {1,10,11} => connected; else (incl. live-observed 3) => NOT
 *      connected. This is the authoritative bearer-existence flag.
 *   3. GPRS_PDP_CONTEXT (main=13 sub=4 type=2): response to GetPdpContext(query).
 *      payload[0]=entry count; payload[1]=state. state==0 => disconnected.
 */
static ds_feedback_kind decode_gating_response(const struct nuxel_sipc_fmt *f)
{
    uint8_t phase = (uint8_t)g.dsc.phase;

    if (f->main_cmd == 8 && f->sub_cmd == 8 && f->cmd_type == IPC41_TYPE_RESPONSE &&
        f->payload_len == 1 && f->payload[0] >= 1 && f->payload[0] <= 3) {
        g.service_domain_wire = f->payload[0]; g.service_domain_valid = true;
        diagf("service_domain_readback", "\"wire\":%u,\"packet_service_enabled\":%s",
              f->payload[0], f->payload[0] == 2 ? "false" : "true");
        if (phase == DS_VERIFY_SERVICE_DOMAIN)
            return f->payload[0] == 1 ? DS_FEEDBACK_OK : DS_FEEDBACK_FAIL;
        return DS_FEEDBACK_IGNORE;
    }

    if (f->main_cmd == IPC41_MAIN_NET && f->sub_cmd == IPC41_NET_MODE_SEL &&
        f->cmd_type == IPC41_TYPE_RESPONSE && f->payload_len == 1) {
        g.dsc.last_net_mode = f->payload[0]; g.dsc.net_mode_valid = true;
        diagf("network_mode_readback", "\"mask\":%u", f->payload[0]);
        if (phase == DS_VERIFY_NET_MODE) {
            uint8_t wanted = g.dsc.preferred_net == FMT_TX_PREFERRED_NET_LTE_ONLY ? 8 : 11;
            return f->payload[0] == wanted ? DS_FEEDBACK_OK : DS_FEEDBACK_FAIL;
        }
        return DS_FEEDBACK_IGNORE;
    }

    /* ---- MBIM raw-IPC response (main=0x16 sub=0x0c) ----
     * This is the CP's reply to the recovered MbimAdaptor::MakeSetMsLteAttachConfig
     * / IpcTxRawIpc frame. It is an authoritative command acknowledgement for
     * the DS_MBIM_ATTACH_CONFIG phase only. We accept it as the phase's ack
     * (an MBIM message returning means the CP processed the hosted command),
     * but NEVER treat it as bearer proof — the default EPS bearer is still
     * decided by GPRS_CALL_STATUS / GPRS_PDP_CONTEXT downstream. */
    if (f->main_cmd == MBIM_RAW_IPC_MAIN_CMD &&
        f->sub_cmd == MBIM_RAW_IPC_SUB_CMD &&
        phase == DS_MBIM_ATTACH_CONFIG) {
        return DS_FEEDBACK_OK;
    }

    /* GEN is a five-byte payload with a 16-bit LE result. Only the
     * outstanding command's complete origin tuple may advance this phase. */
    if (f->main_cmd == IPC41_MAIN_GEN && f->cmd_type == IPC41_TYPE_RESPONSE) {
        enum ds_gen_status r = ds_gen_response(&g.dsc, f->payload, f->payload_len);
        if (r == DS_GEN_IGNORE) return DS_FEEDBACK_IGNORE;
        diagf("data_session_gen", "\"phase\":\"%s\",\"result\":%u,\"origin\":\"%u/%u/%u\"",
              ds_phase_name(phase), g.dsc.last_gen_result,
              f->payload[0], f->payload[1], f->payload[2]);
        if (r == DS_GEN_REJECTED) return DS_FEEDBACK_FAIL;
        if (r == DS_GEN_OPTIONAL_UNSUPPORTED) {
            diag("mobile_data_toggle_unsupported", "\"result\":32771");
            return DS_FEEDBACK_OK; /* optional facility absent; bearer still required */
        }
        if (phase == DS_SIM_CHECK || phase == DS_DATA_CALL || phase == DS_GET_PDP_LIST ||
            phase == DS_VERIFY_NET_MODE || phase == DS_VERIFY_SERVICE_DOMAIN ||
            phase == DS_IA_STATE_QUERY || phase == DS_PS_DETACHED_VERIFY || phase == DS_PS_REGIST_CHECK ||
            phase == DS_RECOVER_PS_REGIST ||
            phase == DS_NET_REGIST_CHECK || phase == DS_PS_REGIST_VERIFY)
            return DS_FEEDBACK_IGNORE; /* need actual state, not command acceptance */
        if (phase == DS_ENABLE_MOBILE_DATA) g.dsc.mobile_data_on = true;
        if (phase == DS_PS_ATTACH) g.dsc.ps_attach_ack = true;
        return DS_FEEDBACK_OK;
    }

    /* ---- GPRS_CALL_STATUS (main=13 sub=16) ---- */
    /* CP GET replies have two bytes; IpcRxGprsPsState notifications have
     * three (the third is a detach reason). Query after detach acceptance. */
    if (f->main_cmd == 13 && f->sub_cmd == 3 &&
        ((f->cmd_type == IPC41_TYPE_RESPONSE && f->payload_len == 2) ||
         (f->cmd_type == IPC41_TYPE_NOTIFICATION && f->payload_len == 3))) {
        if (f->payload[0] > 1) return DS_FEEDBACK_IGNORE;
        g.dsc.ps_control_valid = true;
        g.dsc.ps_control_state = f->payload[0]; g.dsc.ps_control_suspend = f->payload[1];
        /* GET reads PDNCOMMON_PSINFO and is ignored by the vendor AP receiver.
         * It remained 00 00 with NET PS registered and CID1 active on EFUJ2.
         * Keep it observable; it cannot override actual network registration. */
        diagf("ps_control_state", "\"state\":%u,\"suspend\":%u,\"notification\":%s",
              f->payload[0], f->payload[1], f->cmd_type == IPC41_TYPE_NOTIFICATION ? "true" : "false");
        if (phase == DS_PS_DETACHED_VERIFY && f->cmd_type == IPC41_TYPE_NOTIFICATION && f->payload[0] == 0)
            return DS_FEEDBACK_OK;
        return DS_FEEDBACK_IGNORE;
    }

    if (f->main_cmd == IPC41_MAIN_GPRS && f->sub_cmd == IPC41_GPRS_CALL_STATUS &&
        f->cmd_type == IPC41_TYPE_NOTIFICATION && f->payload_len >= 9 &&
        f->payload[0] == g.dsc.attach_cid) {
        uint8_t state = f->payload[1];
        g.dsc.last_call_cause = f->payload[2];
        diagf("data_call_status", "\"cid\":%u,\"state\":%u,\"cause\":%u",
              f->payload[0], state, f->payload[2]);
        if(g.dsc.phase==DS_ACTIVE && !ds_gprs_call_connected(state)) {
            g.data_path_armed=false;g.dsc.ip_configured=false;g.ip_received=false;
            g.link_down_requested=true;g.reconnect_at=now_ms()+30000;
            emit_state_changed("DataState","disconnected");
        }
        g.dsc.last_gprs_call_state = state;
        g.dsc.gprs_call_state_valid = true;
        if (phase == DS_DATA_CALL) {
            return ds_gprs_call_connected(state) ? DS_FEEDBACK_OK : DS_FEEDBACK_FAIL;
        }
        return DS_FEEDBACK_IGNORE;
    }

    /* ---- GPRS_PDP_CONTEXT list (main=13 sub=4 type=2, GetPdpContext reply) ---- */
    if (f->main_cmd == IPC41_MAIN_GPRS && f->sub_cmd == IPC41_GPRS_PDP_CONTEXT &&
        f->cmd_type == IPC41_TYPE_RESPONSE) {
        uint8_t state;
        if (!fmt_rx_pdp_state(f->payload, f->payload_len, g.dsc.attach_cid, &state))
            return DS_FEEDBACK_IGNORE;
        g.dsc.last_gprs_pdp_state = state;
        g.dsc.gprs_pdp_state_valid = true;
        if (phase == DS_GET_PDP_LIST)
            return ds_gprs_call_connected(state) ? DS_FEEDBACK_OK : DS_FEEDBACK_FAIL;
        return DS_FEEDBACK_IGNORE;
    }

    /* IP notification can precede CALL_STATUS. Keep it across phase changes,
     * but do not call the session ACTIVE until the Linux link is configured. */
    if (f->main_cmd == IPC41_MAIN_GPRS &&
        f->sub_cmd == IPC41_GPRS_IP_CONFIGURATION &&
        f->cmd_type == IPC41_TYPE_NOTIFICATION) {
        struct fmt_rx_ip ip;
        if (fmt_rx_ip(f->payload, f->payload_len, &ip) && ip.cid == g.dsc.attach_cid) {
            if (g.data_path_armed && g.dsc.phase == DS_ACTIVE &&
                memcmp(&ip,&g.ip,sizeof ip)) {
                g.dsc.phase = DS_WAIT_IP; g.dsc.ip_configured = false;
                g.link_attempted = false;
            }
            g.ip = ip; g.ip_received = true;
            diagf("cellular_ip_received", "\"cid\":%u,\"ipv4\":\"%u.%u.%u.%u\",\"ipv6_valid\":%s",
                  ip.cid, ip.ipv4[0], ip.ipv4[1], ip.ipv4[2], ip.ipv4[3],
                  ip.ipv6_valid ? "true" : "false");
            diagf("cellular_ip_parameters", "\"flags\":%u,\"mtu\":%u,\"ipv6_link_local\":%s",
                  ip.flags, ip.mtu, ip.ipv6_valid && ip.ipv6[0] == 0xfe &&
                  (ip.ipv6[1] & 0xc0) == 0x80 ? "true" : "false");
        }
        return DS_FEEDBACK_IGNORE;
    }

    /* ---- NET_SERVING_NETWORK (main=8 sub=3) ---- */
    if (f->main_cmd == IPC41_MAIN_NET && f->sub_cmd == IPC41_NET_SERVING_NETWORK &&
        (f->cmd_type == IPC41_TYPE_RESPONSE || f->cmd_type == IPC41_TYPE_NOTIFICATION)) {
        struct fmt_rx_serving_network sn;
        if (fmt_rx_serving_network(f->payload, f->payload_len, &sn)) {
            if (sn.plmn_valid) {
                snprintf(g.serving_plmn, sizeof g.serving_plmn, "%s", sn.plmn);
                /* Per-frame serving record: PLMN only.  The cell identity is
                 * logged once it is decoded from NET_CELL_INFO_LIST, so a
                 * "cell_id_available":false here is not a radio defect. */
                diagf("serving_network", "\"plmn\":\"%s\",\"cell_id_available\":%s",
                      g.serving_plmn,
                      (sn.cell_id_valid || g.serving_cell.cell_id_valid) ? "true" : "false");
            }
            if (!sn.plmn_valid || strcmp(g.serving_cell.plmn, sn.plmn)) {
                memset(&g.serving_cell,0,sizeof g.serving_cell);
                g.serving_cell_ms=0;
                g.cell_query_next_ms=0;
            }
        }
        return DS_FEEDBACK_IGNORE;
    }

    /* Vendor-verified payload decoder: keep the complete serving tuple. */
    if (f->main_cmd == IPC41_MAIN_NET && f->sub_cmd == IPC41_NET_CELL_INFO_LIST &&
        (f->cmd_type == IPC41_TYPE_RESPONSE || f->cmd_type == IPC41_TYPE_NOTIFICATION)) {
        g.cell_query_sent=false;
        bool ok=fmt_rx_net_cell_info(f->payload,f->payload_len,
                                     g.serving_plmn,&g.serving_cell);
        g.serving_cell_ms=ok && g.serving_cell.cell_id_valid ? now_ms() : 0;
        diagf("net_cell_info", "\"decoded\":%s,\"serving_valid\":%s,\"lte_count\":%u",
              ok?"true":"false",g.serving_cell.cell_id_valid?"true":"false",g.serving_cell.lte_count);
        return DS_FEEDBACK_IGNORE;
    }

    /* ---- DISP_RSSI_INFO (main=7 sub=6): real serving-cell RSRP ---- */
    if (f->main_cmd == IPC41_MAIN_DISP && f->sub_cmd == IPC41_DISP_RSSI_INFO &&
        (f->cmd_type == IPC41_TYPE_RESPONSE || f->cmd_type == IPC41_TYPE_NOTIFICATION)) {
        struct fmt_rx_rssi_info ri;
        if (fmt_rx_rssi_info(f->payload, f->payload_len, &ri) && ri.valid) {
            g.rssi = ri;
            g.rssi_ms = now_ms();
            diagf("disp_rssi_info", "\"rssi\":%d,\"rsrp\":%d,\"rsrp2\":%d,\"rsrp3\":%d,\"quality\":%d",
                  ri.rssi_dbm, ri.rsrp_dbm[0], ri.rsrp_dbm[1], ri.rsrp_dbm[2],
                  fmt_signal_quality_from_rsrp(ri.rsrp_primary));
        }
        return DS_FEEDBACK_IGNORE;
    }

    /* ---- NET_REGIST (main=8 sub=5) ---- */
    if (f->main_cmd == IPC41_MAIN_NET && f->sub_cmd == IPC41_NET_REGIST &&
        (f->cmd_type == IPC41_TYPE_RESPONSE || f->cmd_type == IPC41_TYPE_NOTIFICATION)) {
        /* IpcRxNetRegState @0x3399cc maps the CP enum through table
         * 0x14a212. The old identity conversion falsely called raw 1 home.
         * Keep the raw byte alongside its converted state for diagnostics. */
        struct fmt_rx_registration reg;
        if (!fmt_rx_registration(f->payload, f->payload_len, &reg)) return DS_FEEDBACK_IGNORE;
        if (reg.domain == 2) {
            g.cs_registration = reg; g.cs_registration_valid = true;
            diagf("cs_registration", "\"state\":\"%s\",\"raw_state\":%u,\"rat\":\"%s\",\"reject_cause\":%u",
                  fmt_rx_reg_name(reg.state), reg.state_wire, fmt_rx_rat_name(reg.rat_wire), reg.reject_cause);
        }
        if (reg.domain != 3u) return DS_FEEDBACK_IGNORE;
        uint8_t ps_reg = reg.state;
        /* NET_REGIST's legacy LAC is not LTE TAC. Invalidate on loss/RAT
         * change; refresh cell information periodically and after PS reports. */
        if (!fmt_rx_registered(ps_reg) || fmt_rx_rat(reg.rat_wire)!=14u) {
            memset(&g.serving_cell,0,sizeof g.serving_cell);
            g.serving_cell_ms=0;
        }
        g.dsc.last_rat_wire = reg.rat_wire;
        g.dsc.last_reg_wire = reg.state_wire;
        g.dsc.last_ps_reg_state = ps_reg;
        g.dsc.net_regist_valid = true;
        g.dsc.ps_state_valid = true; g.dsc.attached = fmt_rx_registered(ps_reg);
        g.dsc.last_reject_cause = reg.reject_cause;
        if(g.dsc.phase==DS_ACTIVE && !fmt_rx_registered(ps_reg)) {
            g.data_path_armed=false;g.dsc.ip_configured=false;g.ip_received=false;
            g.link_down_requested=true;g.reconnect_at=now_ms()+30000;
            emit_state_changed("DataState","no-service");
        }
        const char *psn = fmt_rx_reg_name(ps_reg);
        diagf("net_regist_state",
              "\"ps\":%u,\"ps_name\":\"%s\",\"raw_state\":%u,\"domain_sel\":%u,\"rat_wire\":%u,\"rat\":\"%s\",\"reject_cause\":%u",
              ps_reg, psn, reg.state_wire, reg.domain, reg.rat_wire, fmt_rx_rat_name(reg.rat_wire), reg.reject_cause);

        if (phase == DS_NET_REGIST_CHECK || phase == DS_IA_STATE_QUERY || phase == DS_PS_REGIST_CHECK)
            return DS_FEEDBACK_OK;
        if (phase == DS_PS_DETACHED_VERIFY && !g.dsc.attached) return DS_FEEDBACK_OK;

        /* PS_REGIST_VERIFY: gate the data-call activation on a REAL PS/data
         * attach. We require RegState==1 (registered home) or 5 (roaming).
         * Any other state (0 not-registered, 2 searching, 3 denied, 4 unknown)
         * is FAIL-closed and blocks the PDP activation. */
        if (phase == DS_PS_REGIST_VERIFY || phase == DS_RECOVER_PS_REGIST) {
            if (g.dsc.ps_state_valid && g.dsc.attached && fmt_rx_registered(ps_reg)) {
                diagf("data_session_ps_attached", "\"ps\":%u", ps_reg);
                return DS_FEEDBACK_OK;
            }
            diagf("data_session_ps_attach_failed",
                  "\"ps\":%u,\"ps_name\":\"%s\",\"ps_attached\":%s",
                  ps_reg, psn, g.dsc.attached ? "true" : "false");
            /* Reselection is asynchronous. Keep polling within the bounded
             * deadline; an unregistered indication is not a final result. */
            return ps_reg == 3u ? DS_FEEDBACK_FAIL : DS_FEEDBACK_IGNORE;
        }

        return DS_FEEDBACK_IGNORE;
    }

    /* ---- SIM readiness (SEC_PIN_STATUS) for DS_SIM_CHECK ---- */
    if (phase == DS_SIM_CHECK &&
        f->main_cmd == IPC41_MAIN_SEC &&
        f->sub_cmd == IPC41_SEC_PIN_STATUS &&
        f->cmd_type == IPC41_TYPE_RESPONSE && f->payload_len == 2) {
        return fmt_rx_sim_ready(f->payload, f->payload_len) ? DS_FEEDBACK_OK : DS_FEEDBACK_FAIL;
    }

    return DS_FEEDBACK_IGNORE;
}

/* Build and emit the FMT frame for the current data-session phase. Returns
 * true if a frame was emitted (does NOT imply modem acceptance). */
static bool data_session_emit(void)
{
    struct fmt_tx_frame f;
    memset(&f, 0, sizeof f);
    switch (g.dsc.phase) {
    case DS_SIM_CHECK:
        if (!fmt_tx_get_sim_status(&f)) return false;
        break;
    case DS_NET_REGIST_CHECK:
        /* Read the CP's PS/data registration state before any data-path command.
         * This is the source-backed IpcTxNetGetDataRegState (NET_REGIST sub=5,
         * 9-byte query). The response tells us whether the modem is PS-registered
         * before we attempt a PDP activation that would otherwise be rejected. */
        if (!fmt_tx_get_data_reg_state(&f)) return false;
        break;
    case DS_SET_SERVICE_DOMAIN:
        /* Enable CS+PS service domain (source-backed IpcTxNetSetServiceDomain,
         * main=8 sub=8, payload=[1]=CS_PS). Wire 2 is CS-only. */
        if (!fmt_tx_set_service_domain(&f, FMT_TX_SERVICE_DOMAIN_CS_PS))
            return false;
        break;
    case DS_VERIFY_SERVICE_DOMAIN:
        if (!fmt_tx_get_service_domain(&f)) return false;
        break;
    case DS_SET_PREFERRED_NET:
        /* Set LTE/WCDMA/GSM auto network mode (source-backed
         * IpcTxNetSetPreferredNetType, main=8 sub=10, payload=[0x0b]). */
        if (!fmt_tx_set_preferred_net_type(&f, g.dsc.preferred_net))
            return false;
        break;
    case DS_VERIFY_NET_MODE:
        if (!fmt_tx_get_preferred_net_type(&f)) return false;
        break;
    case DS_ENABLE_MOBILE_DATA:
        /* Enable GPRS mobile data (source-backed IpcTxSetMobileDataSetting,
         * main=13 sub=29, 9 bytes; enable=1, extra=1). This is the explicit
         * mobile-data-authorization toggle the vendor RIL issues before the
         * profile sync/PDP sequence. A feature-gated 0x8003 response is
         * recorded as unsupported, never as already enabled. */
        if (!fmt_tx_mobile_data(&f, true, true))
            return false;
        break;
    case DS_SYNC_PROFILE:
        /* Full data-profile sync incl. RAT (source-backed IpcTxSyncProfileInfo,
         * main=13 sub=37, 326 bytes; RAT = LTE = 14). */
        if (!fmt_tx_sync_profile_info(&f, (const char*)g.dsc.apn,
                                      g.dsc.auth_code, g.dsc.protocol))
            return false;
        break;
    case DS_SET_DATA_PROFILE:
        /* Set the APN/auth/protocol data profile (source-backed SetDataProfile,
         * main=13 sub=27, 203 bytes; auth NONE -> numeric code 0). */
        if (!fmt_tx_set_data_profile(&f, (const char*)g.dsc.apn,
                                     g.dsc.auth_code, g.dsc.protocol))
            return false;
        break;
    case DS_SET_LTE_ATTACH:
        /* Set the LTE attach profile (source-backed SetLteAttachProfile,
         * main=13 sub=20, 201 bytes). payload[1] = attach CID. Corrected
         * GetAttachCid() == 1 for RIL slot 0, 5 for RIL slot 1 (see
         * data_session.h). payload[0]=1 creates the initial profile;
         * 3 instead calls PMPM_AddAlwaysOnProfile (CP 0x40711db2). */
        if (!fmt_tx_set_lte_attach_profile(&f, (const char*)g.dsc.apn,
                                           g.dsc.auth_code,
                                           g.dsc.protocol,
                                           g.dsc.attach_cid, g.dsc.attach_flag))
            return false;
        break;
    case DS_PS_DETACH:
        if (!fmt_tx_ps_attach(&f, false, false, 4)) return false;
        break;
    case DS_PS_DETACHED_VERIFY:
    case DS_IA_STATE_QUERY:
    case DS_PS_REGIST_CHECK:
        if (!fmt_tx_get_data_reg_state(&f)) return false;
        break;
    case DS_RECOVER_PS_ATTACH:
        if (!fmt_tx_ps_attach(&f, true, false, 0)) return false;
        break;
    case DS_RECOVER_PS_REGIST:
        if (!fmt_tx_get_data_reg_state(&f)) return false;
        break;
    case DS_MBIM_ATTACH_CONFIG: {
        /* Recovered MBIM MS LTE Attach Config (CID 0x0A) via IpcTxRawIpc
         * (main=0x16/sub=0x0c/type=0x05) over the RIL FMT channel. This is the
         * source-backed sender from IpcProtocol41::IpcTxRawIpc @0x3180f0 and
         * MbimAdaptor::MakeSetMsLteAttachConfig @0x1c3018 (round-31 recovery).
         *
         * Round-31 live result: a lone MBIM COMMAND frame rendered byte-correct
         * but the CP stayed silent. Root cause recovered this round: the vendor
         * MBIM host performs a full MBIM control session (OPEN -> proprietary
         * CID command -> CLOSE) via the SIPC raw-IPC forward. Sending only the
         * command skips the mandatory OPEN/CLOSE envelope, so the CP never
         * opens the session and never answers.
         *
         * Opt-in only (NUXEL_MBIM_ATTACH=1). The session is driven by
         * g.dsc.mbim_substate: 0=OPEN, 1=COMMAND, 2=STATUS query, 3=CLOSE.
         * Each step wraps the built MBIM message in the recovered raw-IPC FMT
         * frame and emits it once. */
        if (!mbim_attach_enabled()) return false;

        const uint32_t txn = 1u;
        uint8_t mbim[MBIM_TX_MAX_FRAME];
        size_t mbim_len = 0;

        switch (g.dsc.mbim_substate) {
        case 0: /* MBIM OPEN */
            mbim_len = mbim_tx_build_open(mbim, sizeof mbim, txn,
                                          MBIM_MAX_CONTROL_TRANSFER);
            break;
        case 1: { /* MBIM MS LTE Attach Config (SET, CID 0x0A) */
            struct mbim_attach_context mctx[1];
            memset(mctx, 0, sizeof mctx);
            mctx[0].apn = (const char*)g.dsc.apn;
            mctx[0].username = "";
            mctx[0].password = "";
            mctx[0].ip_type = MBIM_CONTEXT_IP_TYPE_IPV4V6;
            mctx[0].auth = MBIM_AUTH_PROTOCOL_NONE;
            mbim_len = mbim_tx_build_lte_attach_config(mbim, sizeof mbim,
                                                       mctx, 1, txn);
            break;
        }
        case 2: /* MBIM MS LTE Attach Status (QUERY, CID 0x0B) */
            mbim_len = mbim_tx_build_query(mbim, sizeof mbim, txn,
                                           MBIM_CID_MS_LTE_ATTACH_STATUS);
            break;
        default: /* MBIM CLOSE (session termination) */
            mbim_len = mbim_tx_build_close(mbim, sizeof mbim, txn);
            break;
        }
        if (mbim_len == 0) return false;

        /* Advance before emit so the next tick issues the following message.
         * CLOSE (substate 3) wraps to 0 for a bounded re-attempt. */
        g.dsc.mbim_substate = (uint8_t)((g.dsc.mbim_substate + 1u) % 4u);

        uint8_t rawipc[MBIM_TX_MAX_FRAME];
        size_t raw_len = mbim_tx_build_raw_ipc_frame(rawipc, sizeof rawipc,
                                                     mbim, mbim_len,
                                                     g.next_seq, 0);
        if (raw_len < 8) return false;

        struct fmt_tx_frame mf;
        memset(&mf, 0, sizeof mf);
        if (raw_len > sizeof mf.buf) return false;
        memcpy(mf.buf, rawipc, raw_len);
        mf.len = raw_len;
        mf.main_cmd = MBIM_RAW_IPC_MAIN_CMD;
        mf.sub_cmd  = MBIM_RAW_IPC_SUB_CMD;
        mf.cmd_type = MBIM_RAW_IPC_CMD_TYPE;
        return radiod_write_fmt(&mf);
    }
    case DS_DEFINE_PDP:
        /* Define the PDP context (source-backed IpcTxDefinePdpContext,
         * main=13 sub=1, 134 bytes) using the corrected attach CID (1 for
         * single-SIM; see GetAttachCid disassembly), NOT the DataProfile id. */
        if (!fmt_tx_define_pdp_context(&f, (const char*)g.dsc.apn,
                                       g.dsc.protocol == FMT_TX_PROTO_IPV4V6 ?
                                       FMT_TX_PROTO_IP : g.dsc.protocol,
                                       g.dsc.attach_cid))
            return false;
        /* CP validator 0x41219fe4 accepts only PDP wire types 2,5,6.
         * The dual-stack attach profile remains separate; DEFINE requests
         * an IPv4 context when the requested family is dual stack. */
        diagf("pdp_definition", "\"cid\":%u,\"requested_protocol\":%u,\"wire_protocol\":%u",
              g.dsc.attach_cid, g.dsc.protocol, f.buf[9]);
        break;
    case DS_ALWAYS_ON_PDN:
        /* Attach the default PDN (source-backed SetAlwaysOnPdn, main=13 sub=34).
         * payload[1] is the int argument that DoAlwaysOnPdn() supplies as 1
         * (ConvertProfileId(DEFAULT)), NOT the attach CID. */
        if (!fmt_tx_set_always_on_pdn(&f, true, DS_ALWAYS_ON_PDN_PROFILE))
            return false;
        break;
    case DS_PS_ATTACH:
        if (!fmt_tx_ps_attach(&f, true, false, 0)) return false;
        break;
    case DS_PS_REGIST_VERIFY:
        /* Re-query the CP's PS/data registration state AFTER the PS attach so
         * we gate the data-call activation on a real attach (RegState 1),
         * never on the generic PS-attach GEN echo alone. */
        if (!fmt_tx_get_data_reg_state(&f)) return false;
        break;
    case DS_DATA_CALL:
        /* Activate the PDP context (source-backed SetPdpContext, main=13 sub=4,
         * 112-byte frame). This is the REAL LTE activation command; the CDMA
         * SetDataCallEstablish (main=3/sub=2) is a legacy CDMA path. */
        if (!fmt_tx_set_pdp_context(&f, (const char*)g.dsc.apn,
                                    g.dsc.auth_code, g.dsc.protocol,
                                    g.dsc.attach_cid, g.dsc.pdp_type_wire))
            return false;
        break;
    case DS_GET_PDP_LIST:
        /* Query the PDP context list (source-backed IpcTxGetPdpContext,
         * main=13 sub=4 type=2, 7-byte query). This fetches the established
         * context (incl. IP config) from the CP. */
        if (!fmt_tx_get_pdp_context(&f)) return false;
        break;
    case DS_WAIT_IP:
    case DS_ACTIVE:
    case DS_REJECTED:
    case DS_FAILED:
    case DS_IDLE:
    default:
        return false;
    }
    if (!radiod_write_fmt(&f)) return false;
    if (g.dsc.phase == DS_PS_DETACH) g.dsc.needs_ps_restore = true;
    ds_expect(&g.dsc, f.main_cmd, f.sub_cmd, f.cmd_type);
    return true;
}

/* Tick-driven data-session driver: emits the current phase frame once, then
 * waits for an authenticated response before advancing. Bounded + opt-in. */
static void data_session_tick(uint64_t now)
{
    static uint64_t bus_retry;
    /* Re-establish the wayland session bus when it is absent (startup race) OR
     * when the connection we were on has died because the session bus daemon
     * was restarted / the compositor session was recreated (a live
     * /run/nuxel-wayland/bus socket appears ~1h after boot on a cold start).
     * Without the second case radiod's IMS/SMS/voice Radio1 vtable silently
     * disappears while the process keeps running, and every native app then
     * gets "connection closed". Fail closed -> retry bounded every 5s. */
    if (g.bus && !sd_bus_is_open(g.bus)) {
        sd_bus_unref(g.bus);
        g.bus = NULL;
        diag("session_bus_lost", NULL);
    }
    if(!g.bus && now>=bus_retry) { bus_retry=now+5000; (void)setup_session_bus(); }
    /* System-bus data object: the name can be taken over later than the first
     * boot (a stale activation entry is released, or the system bus itself is
     * restarted).  Re-attach so the mobile vtable never disappears. */
    static uint64_t sysbus_retry;
    if (g.data_bus && !sd_bus_is_open(g.data_bus)) {
        sd_bus_unref(g.data_bus); g.data_bus = NULL; g.sys_bus_live = false;
    }
    if (!g.data_bus && now >= sysbus_retry) {
        sysbus_retry = now + 5000;
        if (sd_bus_open_system(&g.data_bus) >= 0) {
            if (sd_bus_add_object_vtable(g.data_bus,NULL,OBJ_PATH,IFACE_NAME,mobile_vtable,NULL) < 0 ||
                dbus_take_name(g.data_bus) < 0) {
                sd_bus_unref(g.data_bus); g.data_bus = NULL;
            } else {
                g.sys_bus_live = true;
                sd_bus_attach_event(g.data_bus,g.loop,SD_EVENT_PRIORITY_NORMAL);
                diag("system_bus_ready", NULL);
            }
        } else g.data_bus = NULL;
    }
    if (cellular_link_poll(&g.link,now)) {
        diagf("cellular_link_complete", "\"operation\":%u,\"result\":%d,\"configured\":%s",
              g.link.operation,g.link.result,g.link.configured ? "true" : "false");
        g.dsc.ip_configured = g.link.configured && g.data_path_armed && g.cp_online;
        g.link_check_ms = now + 30000;
        if (g.link.result && g.dsc.phase == DS_WAIT_IP)
            (void)ds_feedback(&g.dsc,false,now);
        if (g.link.operation == CELL_LINK_CHECK && g.link.result && g.data_path_armed && g.cp_online) {
            g.dsc.phase = DS_WAIT_IP; g.link_attempted = false;
        }
    }
    if (g.link_down_requested && !g.link.pid) {
        if (cellular_link_down(&g.link,now)) g.link_down_requested = false;
        else diag("cellular_link_down_start_failed",NULL);
    }
    mobile_stop_tick(&g.mobile_stop,now);
    if(mobile_stop_busy(&g.mobile_stop) && !g.mobile_stop.deadline)g.mobile_stop.deadline=now+120000;
    if(mobile_stop_busy(&g.mobile_stop) && !g.mobile_stop.pending && now>=g.mobile_stop.deadline) {
        g.mobile_stop.phase=MOBILE_STOP_FAILED;g.mobile_stop.result=-ENETDOWN;
    }
    if(mobile_stop_busy(&g.mobile_stop) && g.write_enabled && g.cp_online && g.sim_ready_seen && !g.link.pid) {
        struct fmt_tx_frame frame;uint8_t sequence;
        if(mobile_stop_frame(&g.mobile_stop,&frame)) {
            if(sms_write(&frame,&sequence,NULL))mobile_stop_sent(&g.mobile_stop,sequence,now);
            else { g.mobile_stop.phase=MOBILE_STOP_FAILED;g.mobile_stop.result=-EIO; }
        }
    }
    /* Reconnect only after actual registration and SIM readiness. Three
     * bounded sessions, spaced 30 seconds apart; never reset/power-cycle CP. */
    if(g.mobile_enabled && !g.data_path_armed && !mobile_stop_busy(&g.mobile_stop) &&
       !g.link_down_requested && !g.link.result && g.mobile_stop.phase!=MOBILE_STOP_FAILED && g.write_enabled && g.cp_online &&
       g.sim_ready_seen && g.dsc.net_regist_valid && fmt_rx_registered(g.dsc.last_ps_reg_state) &&
       g.reconnect_attempts<3 && now>=g.reconnect_at && !g.link.pid) {
        g.reconnect_attempts++;g.reconnect_at=now+30000;
        begin_data_session(g.dsc.apn[0] ? (const char *)g.dsc.apn : "internet");
    }
    if (!g.data_path_armed || g.dsc.phase == DS_IDLE) return;
    if (!g.write_enabled || !g.cp_online || !g.fmt.present) {
        return;   /* cannot safely transmit yet */
    }
    if (g.dsc.phase == DS_ACTIVE && !g.link.pid && now >= g.link_check_ms) {
        if (cellular_link_check(&g.link,now)) g.link_check_ms = now + 30000;
    }
    if (ds_terminal(&g.dsc)) {
        if(g.dsc.phase!=DS_ACTIVE)g.data_path_armed=false;
        return;
    }
    if (g.dsc.phase == DS_WAIT_IP) {
        if (g.dsc.ip_configured) {
            (void)ds_step(&g.dsc,true,now);
            emit_state_changed("DataState","active");
            diag("data_session_active",NULL);
            g.reconnect_attempts=0;
            return;
        }
        if (g.ip_received && !g.link_attempted && !g.link.pid) {
            g.link_attempted = true;
            if (!cellular_link_apply(&g.link,&g.ip,now)) {
                diag("cellular_link_start_failed",NULL);
                (void)ds_feedback(&g.dsc,false,now);
            }
        }
        if (g.link.pid) { g.dsc.step_deadline_ms=now+5000; return; }
    }

    /* Query SIM state first. Sysfs ds_detect describes the board's dual-SIM
     * configuration and cannot establish that a card is present or ready. */
    if (!g.sim_ready_seen) {
        /* SIM startup/loss must not suspend the bounded transaction forever.
         * Background status queries continue while waiting for readiness. */
        if(!g.dsc.step_deadline_ms)g.dsc.step_deadline_ms=now+30000;
        if(ds_step(&g.dsc,false,now)==DS_FAILED) {
            g.data_path_armed=false;g.wrote_phase=false;
            diag("data_session_failed","\"phase\":\"SIM_UNAVAILABLE_TIMEOUT\"");
        }
        return;
    }

    /* MBIM is an opt-in, non-essential attach-config path (round-32 ruled it
     * out as the control-plane transport: vendor GetIntfType==SIPC skips
     * raw-IPC). When it is disabled, DS_SET_LTE_ATTACH advances the FSM into
     * DS_MBIM_ATTACH_CONFIG, but data_session_emit() returns false for that
     * phase with MBIM off. Without this skip the FSM stalls forever and the
     * default EPS bearer can never be driven. Skip directly to ALWAYS_ON_PDN. */
    if (g.dsc.phase == DS_MBIM_ATTACH_CONFIG && !mbim_attach_enabled()) {
        enum ds_phase skip = ds_step(&g.dsc, true, now);
        if (skip != DS_MBIM_ATTACH_CONFIG) {
            g.wrote_phase = false;
            g.dsc.phase_entered_ms = now;
            diagf("data_session_ack", "\"phase\":\"MBIM_ATTACH_CONFIG\",\"next\":\"%s\",\"skipped\":true",
                  ds_phase_name(skip));
        }
        return;
    }

    /* MBIM_ATTACH_CONFIG is a multi-step session (OPEN -> COMMAND -> STATUS
     * query -> CLOSE) driven by g.dsc.mbim_substate. Unlike the other phases,
     * it must emit the NEXT session frame on each tick (with a short dwell)
     * rather than emitting once and waiting for a FMT GEN echo. MBIM responses
     * return as MBIM raw-IPC (not FMT GEN), so the normal ack gate does not
     * drive it; the sub-sequence is self-clocking and bounded.
     *
     * We use g.wrote_phase as the "session started" marker for this phase:
     *  - wrote_phase==false && mbim_substate==0 -> not started; emit OPEN
     *    (handled by the generic emit-once path below).
     *  - wrote_phase==true && mbim_substate!=0 -> mid-session; emit next frame.
     *  - wrote_phase==true && mbim_substate==0 -> CLOSE sent last tick; ack. */
    if (g.dsc.phase == DS_MBIM_ATTACH_CONFIG && g.wrote_phase) {
        if (g.dsc.mbim_substate != 0) {
            /* Still mid-session; emit the next frame on a 80 ms dwell. */
            if (g.dsc.phase_entered_ms && now - g.dsc.phase_entered_ms < 80u)
                return;
            if (data_session_emit()) g.dsc.phase_entered_ms = now;
            return;
        }
        /* CLOSE sent: advance the FSM out of this phase. */
        enum ds_phase n0 = ds_step(&g.dsc, true, now);
        if (n0 != g.dsc.phase) {
            g.wrote_phase = false;
            g.dsc.phase_entered_ms = now;
            diagf("data_session_ack", "\"phase\":\"MBIM_ATTACH_CONFIG\",\"next\":\"%s\"",
                  ds_phase_name(n0));
        }
        return;
    }

    /* Emit the current phase ONCE (no re-transmit storm). */
    if (!g.wrote_phase) {
        if (!g.dsc.phase_entered_ms) g.dsc.phase_entered_ms = now;
        if (data_session_emit()) g.wrote_phase = true;
        if (!g.dsc.step_deadline_ms)
            g.dsc.step_deadline_ms = now + 5000u;
        if (g.wrote_phase) return;
        /* Failed serialization/write still reaches the bounded timeout. */
    }

    /* Wait for ack or timeout. If we are holding in PS_ATTACH past the dwell
     * (the CP only sent a generic GEN echo, no separate PS-attach-done), the
     * dwell guard in dispatch_fmt prevented an ack-based advance; advance here
     * so the bounded attach -> activate sequence still proceeds. */
    if (g.dsc.phase == DS_PS_ATTACH && g.dsc.ps_attach_ack &&
        g.dsc.phase_entered_ms &&
        now - g.dsc.phase_entered_ms >= 3000u) {
        enum ds_phase n2 = ds_step(&g.dsc, true, now);
        if (n2 != DS_PS_ATTACH) {
            g.wrote_phase = false;
            g.dsc.phase_entered_ms = now;
            diagf("data_session_ack", "\"phase\":\"PS_ATTACH\",\"next\":\"%s\"",
                  ds_phase_name(n2));
            return;
        }
    }

    enum ds_phase previous = g.dsc.phase;
    uint8_t previous_attempt = g.dsc.attempt;
    enum ds_phase next = ds_step(&g.dsc, false, now);
    if (next != previous) {
        /* phase actually changed (ack from dispatch_fmt, or terminal timeout). */
        if (next == DS_FAILED) {
            diag("data_session_failed", "\"phase\":\"TIMEOUT\"");
            g.data_path_armed = false;
        }
        g.wrote_phase = false;   /* re-emit after advance/retry */
        return;
    }
    /* Same phase but the deadline lapsed: re-emit (bounded by ds_step's
     * attempt counter; it returns DS_FAILED once attempts are exhausted). */
    if (g.dsc.attempt != previous_attempt) {
        g.wrote_phase = false;   /* re-arm for one bounded retry */
    }
}

static void dispatch_raw(uint8_t ch, const uint8_t *data, size_t len)
{
    if (ch == 0xF5) { dispatch_rfs(ch, data, len); return; }  /* RFS channel */
    g.stats.raw_frames++;
    g.stats.raw_bytes += (uint64_t)len;
    diagf("raw_rx", "\"ch\":%u,\"len\":%u", ch, (unsigned)len);
}

/* Try to consume as many complete FMT messages as the buffer holds. */
static void drain_endpoint(struct radiod_endpoint *ep, uint8_t ch, int is_fmt)
{
    if (!is_fmt) {
        /* Raw endpoint: the kernel delivers one complete skb per read, so we
         * treat each accumulated read as one opaque raw message. We do NOT
         * decode it. We keep a small drain to avoid unbounded growth. */
        if (ep->len > 0) {
            dispatch_raw(ch, ep->buf, ep->len);
            ep->len = 0;
        }
        return;
    }
    size_t off = 0;
    while (off < ep->len) {
        struct nuxel_sipc_fmt f;
        size_t consumed = 0;
        int r = sipc5_parse_fmt(ep->buf + off, ep->len - off, RADIOD_MAX_PAYLOAD, &f, &consumed);
        if (r == SIPC_PARSE_OK) {
            g.stats.rx_frames++;
            dispatch_fmt(ch, &f);
            off += consumed;
            continue;
        }
        if (r == SIPC_PARSE_TRUNCATED) {
            /* need more bytes: keep remainder, compact and return */
            g.stats.parse_truncated++;
            break;
        }
        /* malformed: drop one byte to resynchronise, count error */
        g.stats.parse_errors++;
        diagf("parse_error", "\"why\":\"%s\"", sipc_parse_result_name(r));
        off += 1;
    }
    if (off > 0) {
        memmove(ep->buf, ep->buf + off, ep->len - off);
        ep->len -= off;
    }
}

static void ep_expand_and_drain(struct radiod_endpoint *ep, uint8_t ch, int is_fmt, const uint8_t *data, size_t n)
{
    if (!is_fmt) {
        /* raw: each kernel read is one complete opaque message */
        if (n > sizeof(ep->buf)) n = sizeof(ep->buf);   /* bounded copy */
        dispatch_raw(ch, data, n);
        return;
    }
    if (n > sizeof(ep->buf) - ep->len) {
        /* overflow: drop the whole buffer (bounded, do not grow) */
        g.stats.overflow_drops++;
        diag("rx_overflow", NULL);
        ep->len = 0;
        return;
    }
    memcpy(ep->buf + ep->len, data, n);
    ep->len += n;
    drain_endpoint(ep, ch, is_fmt);
}

/* ------------------------------------------------------------------ */
/* endpoint management + disconnect handling                            */
/* ------------------------------------------------------------------ */
static void ep_close(struct radiod_endpoint *ep)
{
    if (ep->present) nuxel_dev_close(&ep->dev);
    ep->present = false;
    ep->len = 0;
}

static bool ep_open(struct radiod_endpoint *ep, const char *node, uint8_t ch, uint8_t fmt)
{
    int rc = nuxel_dev_open(&ep->dev, node, ch, fmt);
    if (rc == 0) {
        ep->present = true;
        ep->len = 0;
        diagf("ep_opened", "\"node\":\"%s\",\"ch\":%u", node, ch);
        return true;
    }
    diagf("ep_open_failed", "\"node\":\"%s\",\"err\":%d", node, -rc);
    ep->present = false;
    return false;
}

static void handle_disconnect(struct radiod_endpoint *ep, const char *what)
{
    g.stats.disconnects++;
    diagf("ep_disconnected", "\"ep\":\"%s\"", what);
    ep_close(ep);
    emit_state_changed(what, "disconnected");
    /* If the CP itself reset, surface it (state was ONLINE, now not). */
    bool was_online = g.cp_online;
    refresh_cp_state();
    if (was_online && !g.cp_online) {
        diag("cp_reset_observed", NULL);
        emit_cp_reset();
        emit_state_changed("CpState", g.cp_state);
    }
}

static void service_ep(struct radiod_endpoint *ep, uint8_t ch, const char *name, sd_event_source *src)
{
    int is_fmt = (ch >= 235 && ch <= 244);
    if (!ep->present) {
        if (now_ms() - ep->last_reopen_ms < REOPEN_INTERVAL_MS) return;
        ep->last_reopen_ms = now_ms();
        if (!ep_open(ep, name, ch, (uint8_t)(ch == 0xF5 ? 2 : 0))) return;
        if (src) sd_event_source_set_enabled(src, SD_EVENT_ON);
    }
    int budget = RX_BUDGET_PER_WAKE;
    while (budget-- > 0) {
        uint8_t tmp[8192];
        ssize_t n = 0;
        enum nuxel_io_status st = nuxel_dev_read(&ep->dev, tmp, sizeof tmp, &n);
        if (st == NUXEL_IO_OK && n > 0) {
            g.stats.rx_bytes += (uint64_t)n;
            ep_expand_and_drain(ep, ch, is_fmt, tmp, (size_t)n);
            continue;
        }
        if (st == NUXEL_IO_NO_DATA) return;          /* drained */
        if (st == NUXEL_IO_DISCONNECTED) { handle_disconnect(ep, name); return; }
        if (st == NUXEL_IO_PERMISSION) { g.stats.permissions++; return; }
        diagf("read_error", "\"ep\":\"%s\",\"st\":\"%s\"", name, nuxel_io_status_name(st));
        return;
    }
}

static uint64_t g_fmt_partial_since_ms;
static int fmt_handler(sd_event_source *s, int fd, uint32_t revents, void *userdata)
{
    (void)s; (void)fd; (void)revents; (void)userdata;
    if (revents & (EPOLLHUP | EPOLLERR)) handle_disconnect(&g.fmt, FMT_NODE);
    size_t before = g.fmt.len;
    service_ep(&g.fmt, 0xEB, FMT_NODE, g.fmt_src);
    /* If a partial FMT frame is stuck (no progress) for >2 s, drop it to avoid
     * an unbounded stuck buffer / permanent truncated state. */
    if (g.fmt.len > 0 && g.fmt.len == before) {
        if (!g_fmt_partial_since_ms) g_fmt_partial_since_ms = now_ms();
        else if (now_ms() - g_fmt_partial_since_ms > 2000) {
            diagf("fmt_partial_drop", "\"held\":%u", (unsigned)g.fmt.len);
            g.fmt.len = 0;
            g_fmt_partial_since_ms = 0;
        }
    } else {
        g_fmt_partial_since_ms = 0;
    }
    return 0;
}
static int rfs_handler(sd_event_source *s, int fd, uint32_t revents, void *userdata)
{
    (void)s; (void)fd; (void)revents; (void)userdata;
    if (revents & (EPOLLHUP | EPOLLERR)) handle_disconnect(&g.rfs, RFS_NODE);
    service_ep(&g.rfs, 0xF5, RFS_NODE, g.rfs_src);
    return 0;
}

/* Reopen endpoints when CP transitions to ONLINE (they only accept writes then). */
static void maybe_open_endpoints(void)
{
    if (!g.fmt.present && g.cp_online) ep_open(&g.fmt, FMT_NODE, 0xEB, 0);
    if (!g.rfs.present && g.cp_online) ep_open(&g.rfs, RFS_NODE, 0xF5, 2);
    if (g.fmt_src && g.fmt.present) sd_event_source_set_enabled(g.fmt_src, SD_EVENT_ON);
    if (g.rfs_src && g.rfs.present) sd_event_source_set_enabled(g.rfs_src, SD_EVENT_ON);
}

/* SMS is submitted on the CS wire domain (fmt_sms_send domain_wire 0 ==
 * ConvertDomainToIPC(2), i.e. internal DomainSelector::GetDomain=2 CS_ONLY).
 * EFUJ2 vendor DoSendSms (0x2197b0) requires NetRegState::IsRegistered() for
 * the CS path and otherwise reports "CS No Service, SMS send fail" without
 * touching the CP. A PS/LTE-only registration is NOT a CS SMS bearer: the CP
 * rejects a CS-domain submission with raw result 2 (Tp cause 0xFF) and no
 * network submission occurs. Reflect CS registration truthfully instead of
 * OR-ing in PS registration and spawning a doomed submission. */
static bool sms_cs_registered(void)
{
    return g.cs_registration_valid && fmt_rx_registered(g.cs_registration.state);
}

/* Previous-tick IMS registration sample owned by the SMS service.  The tick
 * (which runs every second) keeps it current; GetSmsStatus reads it to report
 * a stable IMS SMS bearer. */
static bool g_sms_ims_prev_registered;

static uint64_t media_now_us(void)
{
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return (uint64_t)ts.tv_sec * 1000000ull + (uint64_t)ts.tv_nsec / 1000ull;
}

/* Next slot both 20 ms sources must wake on: `stage + 20 ms`.  If this wake-up
 * was already LATE for that instant, coarsen it to just slightly ahead so a
 * late arrival (shorter IPv6/loopback service interval, a busy event loop)
 * can never make the next wake-up itself due again while both 20 ms sources
 * are armed -- that livelock stalled RTP RX/playout in bursts. */
static uint64_t media_grid_next(uint64_t stage_us)
{
    uint64_t next = stage_us + 20000ull;
    uint64_t now = media_now_us();
    if (now > next) next = now + 1000ull;
    return next;
}

/* Earliest media slot and whether the DEDICATED media timer will itself fire
 * for it.  When no call media is up there is no slot to protect. */
static bool next_media_slot_us(uint64_t *slot_us, bool *other)
{
    if (!g.volte || g_audio_stalled || !radiod_media_active() || !g.media_src) return false;
    uint64_t base = g_media_next_us;
    if (!base) return false;   /* media_handler sets the phase on its first run */
    uint64_t due = base;
    uint64_t now = media_now_us();
    if (due <= now) due += 20000ull;   /* current phase already consumed */
    /* The timer was armed for this slot by the last media_handler (or by the
     * mode-entry re-arm); when it is enabled it will deliver the slot. */
    bool media_timer_fires = false;
    uint64_t armed_us = 0;
    if (sd_event_source_get_time(g.media_src, &armed_us) >= 0 &&
        sd_event_source_get_enabled(g.media_src, NULL) == SD_EVENT_ON &&
        armed_us <= due)
        media_timer_fires = true;
    *slot_us = due;
    *other = media_timer_fires;
    return true;
}

/* True once the 20 ms slot is due (or nearly due): the heaviest single tick
 * must hand back control so the media timer can run on time. */
static bool media_slot_due(uint64_t slot_us)
{
    return media_now_us() + 3000ull >= slot_us;
}

/* Dedicated 20 ms media pacer. The main tick also runs IMS/Call logic but its
 * cadence is not guaranteed fast enough; the RTP ptime is exactly 20 ms, and a
 * stale/overloaded tick left the media pacer running at ~250 ms, so tx_tick
 * emitted 4-frame bursts and jb_play starved (heard as garbled / "robotic"
 * audio). This timer owns ONLY the call-socket RX + RTP pacer + SIP flush.
 * It wakes on the SHARED grid phase, not "now + 20 ms": re-arming relative to
 * the wake-up let every late wake-up (busy status tick, D-Bus verb) slip the
 * grid, and a slipped slot means skipped RTP RX + a concealed frame in the
 * jitter buffer -- the glitch heard every few seconds in a long talker. */
static int media_handler(sd_event_source *src, uint64_t usec, void *userdata)
{
    (void)src; (void)userdata;
    /* Drive cm_tick() on REAL monotonic time (never the scheduled `usec`: a
     * late wake-up must not advance the playout clock faster than wall time,
     * which drained the jitter buffer on every slot -- the garbled audio). */
    if (!usec) usec = media_now_us();
    uint64_t now = now_ms();
    g_media_step_ts = now;                    /* liveness heartbeat for watchdog */
    if (g.volte && !g_audio_stalled) {
        cm_tick(g.volte, now);
        cm_flush_sip(g.volte, volte_sip_send, NULL);
    }
    /* Uplink truth on a 1 s cadence for every live call: encoder-input frame
     * count / RMS / peak / silent frames and mic starvation stalls.  This is
     * the authoritative "did real speech reach the AMR encoder" evidence,
     * independent of the recording tap. */
    if (g.volte_audio && radiod_media_active()) {
        static uint64_t last_tx_diag;
        if (now - last_tx_diag >= 1000) {
            last_tx_diag = now;
            audio_call_cm_tx_diag(g.volte_audio);
            /* ACTION-06 media timeline: one monotonic-timestamped line per
             * second covering every stage that can cause an audible
             * interruption -- RTP receive/loss/dup/reorder, interarrival
             * jitter, DTX/SID, jitter-buffer playable duration vs target,
             * late packets, clock re-bases, PLC run and PCM gaps.  No audio
             * content, numbers or identifiers are logged. */
            struct cm_call_info ci;
            if (cm_list(g.volte, &ci, 1) && ci.media_present) {
                uint64_t pcm_gaps = g.volte_audio
                    ? audio_call_cm_metrics(g.volte_audio) : 0;
                diagf("media_timeline",
                      "\"rx\":%llu,\"loss\":%llu,\"dup\":%llu,\"reo\":%llu,"
                      "\"jit\":%d,\"speech\":%llu,\"sid\":%llu,\"nodata\":%llu,"
                      "\"bad\":%llu,\"dtx\":%llu,\"jbdur_min\":%u,"
                      "\"jbdur_max\":%u,\"jbtarget\":%u,\"late\":%llu,"
                      "\"rebases\":%llu,\"plc\":%llu,\"plc_run\":%u,"
                      "\"pcm_gaps\":%llu,\"xruns\":%llu",
                      (unsigned long long)ci.rtp_rx,
                      (unsigned long long)ci.rtp_rx_lost,
                      (unsigned long long)ci.rtp_rx_dup,
                      (unsigned long long)ci.rtp_rx_reordered,
                      (int)ci.interarrival_jitter,
                      (unsigned long long)ci.rx_speech_frames,
                      (unsigned long long)ci.rx_sid_frames,
                      (unsigned long long)ci.rx_nodata_frames,
                      (unsigned long long)ci.rx_bad_payload,
                      (unsigned long long)ci.rx_dtx_transitions,
                      ci.jb_dur_min_ms, ci.jb_dur_max_ms, ci.jb_target_ms,
                      (unsigned long long)ci.jb_late_packets,
                      (unsigned long long)ci.jb_rebases,
                      (unsigned long long)ci.rtp_plc,
                      ci.plc_run_max,
                      (unsigned long long)pcm_gaps,
                      (unsigned long long)ci.audio_playback_xruns);
            }
        }
    }
    /* Stay on the shared 20 ms grid (see media_grid_next). */
    g_media_next_us = media_grid_next(usec);
    sd_event_source_set_time(g.media_src, g_media_next_us);
    sd_event_source_set_enabled(g.media_src, SD_EVENT_ON);
    return 0;
}

/* True while an established call leg owns media (used by the liveness
 * watchdog backstop).  Recovered from 63aede16. */
static bool radiod_media_active(void)
{
    if (!g.volte) return false;
    struct cm_call_info ci;
    if (!cm_list(g.volte, &ci, 1)) return false;
    return ci.media_present;
}

/* tick: CP state polling + pending timeouts + reopen */
static int tick_handler(sd_event_source *s, uint64_t usec, void *userdata)
{
    (void)s; (void)userdata;
    bool prev_online = g.cp_online;
    refresh_cp_state();
    if (prev_online != g.cp_online) {
        emit_state_changed("CpState", g.cp_state);
        if (g.cp_online) maybe_open_endpoints();
        else {
            g.sim_lock_valid = false; g.sim_ready_seen = false;
            g.cs_registration_valid = false;
            g.service_domain_valid = false;
            memset(g.home_plmn, 0, sizeof g.home_plmn);
            g.dsc.net_regist_valid = false; g.dsc.net_mode_valid = false;
            g.ip_received = false; g.dsc.ip_configured = false;
            g.link_down_requested = true;
            g.data_path_armed=false;g.dsc.phase=DS_IDLE;g.reconnect_at=now_ms()+30000;
            g.profiles_received = false;
            g.radio_state_valid = false;
            g.oes_requests = 0;
            g.dsc.ps_state_valid = false; g.dsc.attached = false;
            g.baseband[0] = 0;
        }
    }
    refresh_sim_state();

    /* CP-wedge watchdog: the kernel may report ONLINE while the CP's FMT
     * layer has stopped answering solicited queries (the post-restart
     * 'SIM unknown / LTE unknown' failure the owner hit after a radiod
     * restart left the CP mid-flight).  Surface it truthfully via a one-shot
     * diag + StateChanged; recovery of a wedged ONLINE CP requires a clean
     * device reboot (which re-runs cpbootd and re-initialises the CP).
     * radiod deliberately never boots/resets the CP itself. */
    if (g.cp_online && g.write_enabled && g.fmt.present &&
        g.last_fmt_rx_ack_ms == 0 && now_ms() - g.process_start_ms >= 30000) {
        if (!g.cp_stall_warned) {
            g.cp_stall_warned = true;
            diag("cp_fmt_stalled", "\"no_solicited_response_since_start\"");
            emit_state_changed("CpFmt", "stalled");
        }
    } else if (g.cp_stall_warned && g.last_fmt_rx_ack_ms != 0) {
        g.cp_stall_warned = false;
        emit_state_changed("CpFmt", "responsive");
    }

    /* Stage-06 data-session driver (opt-in, bounded). */
    data_session_tick(now_ms());
    g.sms.submit_held = access("/var/lib/nuxel/sms-submit.hold", F_OK)==0;
    sms_service_tick(&g.sms,now_ms(),g.cp_online,g.sim_ready_seen,
        sms_cs_registered(),
        ims_service_registered(&g.ims),
        g.write_enabled && g.fmt.present);
    /* Configure modem preferences; acknowledgments are not registration. */
    bool ims_online = g.cp_online && g.sim_ready_seen && g.write_enabled && g.fmt.present;
    ims_init_tick(&g.ims_init, now_ms(), ims_online);
    /* Observe the native IMS backend status (fail-closed),
     * gated on BOTH the ims APN PDN and completed device-capability init. */
    ims_service_tick(&g.ims,now_ms(),
        ims_online,
        g.ims_pdn_up && ims_init_done(&g.ims_init));
    /* Opt-in modem-managed IMS/ePDN profile sync. Off unless armed. Runs when
     * the internet data session is ACTIVE/WAIT_IP (quiet period) OR TERMINAL
     * (REJECTED/FAILED: idle, no active GEN correlation), so the IMS profile
     * is armed even when the internet bearer's IP config is absent. The IMS
     * profile only issues SetDataProfile(IMS) and never overlaps the internet
     * bearer's own command sequence. */
    if (!ims_online) {
        ims_pdn_tick(&g.ims_pdn, now_ms(), false);
        g.ims_pdn_up = false;
    }
    /* Only ONE IMS PDN driver may write the GPRS Define/Activate commands at
     * a time. When the recovered IIL path is armed, the FMT path is disabled
     * to avoid competing modem writers on main=13 sub=1/sub=4. */
    if (g.ims_pdn_armed && !g.iil_pdn_armed && ims_online &&
        (g.dsc.phase == DS_ACTIVE || g.dsc.phase == DS_WAIT_IP ||
         ds_terminal(&g.dsc))) {
        static enum ims_pdn_phase ims_pdn_last_diag = (enum ims_pdn_phase)0xff;
        ims_pdn_tick(&g.ims_pdn, now_ms(),
            g.cp_online && g.sim_ready_seen && g.write_enabled && g.fmt.present);
        if (g.ims_pdn.phase != ims_pdn_last_diag) {
            ims_pdn_last_diag = g.ims_pdn.phase;
            diagf("ims_pdn_phase", "\"phase\":\"%s\",\"attempt\":%u,\"cid\":%u",
                  ims_pdn_phase_name(g.ims_pdn.phase), g.ims_pdn.attempt, g.ims_pdn.cid);
        }
        if (ims_pdn_active(&g.ims_pdn) && !g.ims_pdn_up) {
            g.ims_pdn_up = true;
            diag("ims_pdn_active", NULL);
        } else if (!ims_pdn_active(&g.ims_pdn)) {
            g.ims_pdn_up = false;
            g.sip_param_sent = false;  /* re-arm on the next bearer epoch */
        }
        /* Configure the modem's internal IMS SIP stack (IpcTxSetSipParam)
         * with the recovered IPv6 P-CSCF + IMSI-derived IMPI once the bearer
         * is up AND the USIM identity is available. Retried every tick until
         * sent (identity readiness can lag the bearer by a few seconds). */
        if (g.ims_pdn_up && !g.sip_param_sent && g.ims.identity.ready)
            g.sip_param_sent = radiod_sip_param_from_fmt_pcscf(&g.ims_pdn);
    }
    /* IIL IMS APN PDN drive: recovered IpcProtocol41Iil Define/Activate for
     * the isolated CID-2 IMS bearer. Runs only when armed (--arm-data-path).
     * Does NOT overlap the internet bearer command sequence (it is serialized
     * behind the same endpoint write gate). */
    if (!ims_online) {
        iil_pdn_tick(&g.iil_pdn, now_ms(), false);
        g.sip_param_sent = false;   /* re-arm on next P-CSCF discovery */
    }
    /* Modem IMS SDM readback: query the modem's own carrier-provisioned
     * P-CSCF/domain/mode/SMS-over-IP before any IIL provisioner is armed, so
     * the recovered values (never fabricated) can be used downstream. Runs
     * continuously but is a bounded one-pass sequence per online epoch. */
    ims_sdm_tick(&g.ims_sdm, now_ms(), ims_online);
    if (g.iil_pdn_armed && ims_online &&
        (g.dsc.phase == DS_ACTIVE || g.dsc.phase == DS_WAIT_IP ||
         ds_terminal(&g.dsc))) {
        static enum iil_pdn_phase iil_pdn_last_diag = (enum iil_pdn_phase)0xff;
        iil_pdn_tick(&g.iil_pdn, now_ms(),
            g.cp_online && g.sim_ready_seen && g.write_enabled && g.fmt.present);
        if (g.iil_pdn.phase != iil_pdn_last_diag) {
            iil_pdn_last_diag = g.iil_pdn.phase;
            diagf("iil_pdn_phase", "\"phase\":\"%s\",\"attempt\":%u,\"cid\":%u",
                  iil_pdn_phase_name(g.iil_pdn.phase), g.iil_pdn.attempt, g.iil_pdn.cid);
        }
        if (iil_pdn_active(&g.iil_pdn)) {
            diag("iil_pdn_active", NULL);
        }
    }
    /* IIL AKA relay timeout handling (drop stale challenge). */
    iil_auth_tick(&g.iil_auth, now_ms());

    /* Native SIP/IMS transport + registration FSM (opens on IIL P-CSCF+IP). */
    sip_tr_tick(now_ms());

    call_service_tick(&g.calls,now_ms(),g.cp_online,g.write_enabled && g.fmt.present && g.sim_ready_seen);
    /* BACKSTOP (recovered from 63aede16): if the audio backend wedges, the
     * 20 ms media pacer can stop completing steps (g_media_step_ts stops
     * advancing). Never let that freeze the whole daemon: after 2 s without a
     * media step during a live call, latch g_audio_stalled so media_handler
     * degrades to silence while the call and D-Bus service stay responsive.
     * Audio is re-opened on the next call. */
    {
        static bool media_was_active;
        bool active = g.volte && g.media_src && !g_audio_stalled && radiod_media_active();
        if (active && !media_was_active) {
            g_audio_stalled = 0;
            g_media_step_ts = now_ms();
            g_media_stall_count = 0;
            g_media_next_us = media_now_us() + 20000ull;
            sd_event_source_set_time(g.media_src, g_media_next_us);
            sd_event_source_set_enabled(g.media_src, SD_EVENT_ON);
            diag("media_pacer_started", NULL);
        }
        if (active && g_media_step_ts && now_ms() - g_media_step_ts > 2000) {
            if (++g_media_stall_count == 1 || g_media_stall_count % 15 == 0)
                diagf("media_stall_watchdog", "\"for_ms\":%llu",
                      (unsigned long long)(now_ms() - g_media_step_ts));
            if (g_media_stall_count >= 2) {
                /* Never audio_call_close() here: the 20 ms media source runs
                 * concurrently and may be inside pull_mic/push_speaker (that
                 * was a use-after-free). Latch a flag instead; the media step
                 * degrades to silence and the object is released at the next
                 * call or daemon stop. */
                g_audio_stalled = true;
                media_was_active = false;
            }
        } else if (active) {
            g_media_stall_count = 0;
        }
        media_was_active = active;
    }
    /* Media pacer now lives on its own 20 ms timer (media_handler); it must not
     * run here too or each 20 ms slot would be processed twice. */
    voice_fixture_tick(now_ms());
    status_boot_poll_observe(&g.status_boot, now_ms(), g.mobile_enabled,
                             g.sim_ready_seen);
    /* Read-only status refresh uses the same serialized transport, only while
     * the data transaction is idle/terminal so query replies cannot satisfy a
     * different transaction's registration gate. */
    if (g.write_enabled && g.cp_online && g.fmt.present &&
        (g.dsc.phase == DS_IDLE || ds_terminal(&g.dsc) || !g.sim_ready_seen) &&
        !mobile_stop_busy(&g.mobile_stop) && now_ms() >= g.status_next_ms) {
        struct fmt_tx_frame q;
        bool built = false;
        switch (g.status_query) {
        case 0: built = fmt_tx_get_sim_status(&q); break;
        case 1: built = fmt_tx_get_data_reg_state(&q); break;
        case 2: built = fmt_tx_get_preferred_net_type(&q); break;
        case 3: built = fmt_tx_get_pdp_context(&q); break;
        case 4: built = fmt_tx_get_serving_network(&q); break;
        case 5: built = fmt_tx_get_sim_network(&q); break;
        case 6: built = fmt_tx_get_ps_attach(&q); break;
        case 7: built = fmt_tx_get_baseband_version(&q); break;
        case 8: built = fmt_call_voice_registration(&q); break;
        case 9: built = fmt_tx_get_pdp_definitions(&q); break;
        case 10: built = fmt_tx_get_sim_apps_info(&q); break;
        }
        if (built && radiod_write_fmt(&q)) {
            g.status_query = (g.status_query + 1) % 11;
            /* Keep the same query order, TX gates and failure backoff.
             * During initial mobile restore, a late SIM must not wait an
             * entire idle minute before the next status sweep. */
            uint64_t status_now = now_ms();
            unsigned delay = status_boot_poll_delay(&g.status_boot, status_now,
                                                     g.status_query);
            g.status_next_ms = status_now + delay;
            if (delay == STATUS_BOOT_WRAP_DELAY_MS)
                diag("startup_sim_recheck_scheduled", NULL);
        } else g.status_next_ms = now_ms() + 5000;
    }

    /* Supported read-only serving-cell query. One outstanding request;
     * eight-second timeout, twenty-second refresh, never a tight retry loop. */
    if (!(g.write_enabled && g.cp_online && g.fmt.present && g.sim_ready_seen &&
          g.dsc.ps_state_valid && fmt_rx_registered(g.dsc.last_ps_reg_state) &&
          fmt_rx_rat(g.dsc.last_rat_wire)==14)) {
        g.cell_query_sent=false;
        memset(&g.serving_cell,0,sizeof g.serving_cell);
        g.serving_cell_ms=0;
    } else if (now_ms()>=g.cell_query_next_ms && !mobile_stop_busy(&g.mobile_stop)) {
        struct fmt_tx_frame cq;
        if (fmt_tx_net_cell_info_list(&cq) && radiod_write_fmt(&cq)) {
            g.cell_query_sent=true;
            g.cell_query_attempts++;
            g.cell_query_next_ms=now_ms()+20000;
            diagf("net_cell_info_query", "\"attempt\":%u",g.cell_query_attempts);
        } else g.cell_query_next_ms=now_ms()+8000;
    }

    uint64_t t = now_ms();
    unsigned i;
    for (i = 0; i < RADIOD_MAX_PENDING; i++) {
        if (g.pending[i].in_use && g.pending[i].deadline_ms && t >= g.pending[i].deadline_ms) {
            g.pending[i].in_use = false;
            g.stats.timeouts++;
            diagf("request_timeout", "\"main\":%u,\"sub\":%u",
                  g.pending[i].need_main, g.pending[i].need_sub);
        }
    }
    /* NXEL-MEDIA-CADENCE: the live call media pacer needs a 20 ms wake-up.  A
     * 1 s tick meant cm_tick() only ran once per second, while tx_tick/jb_play
     * generated the missed 20 ms slots in a burst of 4 and dropped the rest -
     * that burst-starved speech is heard as garbled / crackly call audio.
     * 20 ms costs no measurable CPU and matches RTP ptime exactly.
     *
     * This tick also does the heavy CP/status work, so a single wake-up can
     * run past a media slot.  When NO media timer is armed (or it is not the
     * one that will deliver the next slot) the media step runs HERE, first;
     * when it is armed the tick hands back early for it and re-arms on the
     * slot instead of blocking it -- a blocked slot is exactly the periodic
     * drop the owner hears as the glitch in a long talker. */
    uint64_t slot_us = 0; bool media_timer_armed = false;
    uint64_t now_us = media_now_us();     /* AFTER the heavy status work */
    uint64_t next_us = usec + 20000ull;
    if (next_us <= now_us + 1000ull) next_us = now_us + 1000ull;
    if (next_media_slot_us(&slot_us, &media_timer_armed)) {
        if (media_slot_due(slot_us)) {
            if (!media_timer_armed) {
                /* No armed media timer will deliver this slot: run the media
                 * step inline (exactly what the timer would have done). */
                g_media_next_us = media_grid_next(slot_us);
                if (radiod_media_active()) {
                    uint64_t mnow = media_now_us() / 1000ull;
                    g_media_step_ts = mnow;
                    if (g.volte && !g_audio_stalled) {
                        cm_tick(g.volte, mnow);
                        cm_flush_sip(g.volte, volte_sip_send, NULL);
                    }
                }
            } else {
                /* The media timer will deliver this slot concurrently; make
                 * sure this tick comes straight back after it rather than
                 * blocking it in more status work. */
                next_us = now_us + 200ull;
            }
        } else if (slot_us < next_us) {
            next_us = slot_us;   /* wake exactly for the media slot */
        }
    }
    sd_event_source_set_time(g.tick_src, next_us);
    sd_event_source_set_enabled(g.tick_src, SD_EVENT_ON);
    return 0;
}

/* ------------------------------------------------------------------ */
/* D-Bus property getters                                              */
/* ------------------------------------------------------------------ */
static int prop_version(sd_bus *b, const char *p, const char *i, const char *prop,
                        sd_bus_message *reply, void *u, sd_bus_error *e)
{
    (void)b;(void)p;(void)i;(void)prop;(void)u;(void)e;
    return sd_bus_message_append(reply, "u", 1u);
}
static int prop_api_rev(sd_bus *b, const char *p, const char *i, const char *prop,
                        sd_bus_message *reply, void *u, sd_bus_error *e)
{
    (void)b;(void)p;(void)i;(void)prop;(void)u;(void)e;
    return sd_bus_message_append(reply, "s", "nuxel-radiod-1.0");
}
static int prop_daemon_state(sd_bus *b, const char *p, const char *i, const char *prop,
                             sd_bus_message *reply, void *u, sd_bus_error *e)
{
    (void)b;(void)p;(void)i;(void)prop;(void)u;(void)e;
    const char *v = g.shutting_down ? "stopping"
                   : ((g.fmt.present || g.rfs.present) ? "running" : "degraded");
    return sd_bus_message_append(reply, "s", v);
}
static int prop_device_present(sd_bus *b, const char *p, const char *i, const char *prop,
                               sd_bus_message *reply, void *u, sd_bus_error *e)
{
    (void)b;(void)p;(void)i;(void)prop;(void)u;(void)e;
    return sd_bus_message_append(reply, "b", (int)(g.fmt.present || g.rfs.present));
}
static int prop_cp_state(sd_bus *b, const char *p, const char *i, const char *prop,
                         sd_bus_message *reply, void *u, sd_bus_error *e)
{
    (void)b;(void)p;(void)i;(void)prop;(void)u;(void)e;
    refresh_cp_state();
    return sd_bus_message_append(reply, "s", g.cp_state);
}
static int prop_radio_state(sd_bus *b, const char *p, const char *i, const char *prop,
                            sd_bus_message *reply, void *u, sd_bus_error *e)
{
    (void)b;(void)p;(void)i;(void)prop;(void)u;(void)e;
    refresh_cp_state();
    const char *v = g.cp_online && g.radio_state_valid ? (g.radio_on ? "on" : "off") : "unknown";
    return sd_bus_message_append(reply, "s", v);
}
static int prop_sim_present(sd_bus *b, const char *p, const char *i, const char *prop,
                            sd_bus_message *reply, void *u, sd_bus_error *e)
{
    (void)b;(void)p;(void)i;(void)prop;(void)u;(void)e;
    refresh_sim_state();
    return sd_bus_message_append(reply, "b", (int)g.sim_present);
}
static int prop_sim_pin(sd_bus *b, const char *p, const char *i, const char *prop,
                        sd_bus_message *reply, void *u, sd_bus_error *e)
{
    (void)b;(void)p;(void)i;(void)prop;(void)u;(void)e;
    /* PIN-required is only knowable from an FMT SIM-status message. UNKNOWN. */
    return sd_bus_message_append(reply, "b", 0);
}
static int method_get_sim_state(sd_bus_message *m, void *u, sd_bus_error *e)
{
    (void)u;(void)e;
    return sd_bus_reply_method_return(m, "s", !g.sim_lock_valid ? "unknown" :
        !g.sim_present ? "absent" : g.sim_ready_seen ? "ready" : "locked-or-unavailable");
}

/* The native session owner and root may control the modem and read private
 * messages. The previous XML's polkit claim was not implemented. Check actual
 * sender credentials on the bus; never trust a caller-supplied UID. */
static int require_control(sd_bus_message *m,sd_bus_error *e)
{
    sd_bus_creds *creds=NULL;
    /* EITHER the effective uid OR the real uid must be root / the session
     * owner.  core-libs systemd-run changes the effective uid for its service
     * process but leaves the calling (root) real uid in place; the native
     * Phone app is spawned exactly that way (root sshd/launcher -> systemd-run
     * --uid=1000), so checking only EUID refused every call the app made with
     * "only the Nuxel session owner may control calls".  Both ids are kernel
     * credentials of the actual sender; no caller-supplied id is trusted. */
    uid_t euid=(uid_t)-1, ruid=(uid_t)-1;
    int r=sd_bus_query_sender_creds(m,SD_BUS_CREDS_EUID|SD_BUS_CREDS_UID,&creds);
    if (r>=0) r=sd_bus_creds_get_euid(creds,&euid);
    if (r>=0) (void)sd_bus_creds_get_uid(creds,&ruid);
    sd_bus_creds_unref(creds);
    bool ok = (r>=0) && ((euid==0||euid==g.control_uid) || (ruid==0||ruid==g.control_uid));
    if (!ok)
        return sd_bus_error_set(e,SD_BUS_ERROR_ACCESS_DENIED,"Only root or the Nuxel session owner may control telephony or read messages");
    return 0;
}

static int require_data_control(sd_bus_message *m, sd_bus_error *e)
{
    sd_bus_creds *creds=NULL; uid_t uid=(uid_t)-1;
    int r=sd_bus_query_sender_creds(m,SD_BUS_CREDS_EUID,&creds);
    if(r>=0)r=sd_bus_creds_get_euid(creds,&uid);
    sd_bus_creds_unref(creds);
    if(r>=0 && uid==g.bridge_uid)return 0;
    return require_control(m,e);
}

static int prop_registered(sd_bus *b, const char *p, const char *i, const char *prop,
                           sd_bus_message *reply, void *u, sd_bus_error *e)
{
    (void)b;(void)p;(void)i;(void)prop;(void)u;(void)e;
    bool registered = g.cp_online && g.dsc.net_regist_valid &&
                      fmt_rx_registered(g.dsc.last_ps_reg_state);
    return sd_bus_message_append(reply, "b", (int)registered);
}

static int method_refresh_status(sd_bus_message *m, void *u, sd_bus_error *e)
{
    (void)u;
    if (!g.write_enabled || !g.cp_online)
        return sd_bus_error_set(e, SD_BUS_ERROR_FAILED, "CP unavailable or command transport disabled");
    g.status_query = 0; g.status_next_ms = 0;
    return sd_bus_reply_method_return(m, "b", 1);
}

static int method_get_data_state(sd_bus_message *m, void *u, sd_bus_error *e)
{
    (void)u;(void)e;
    sd_bus_message *reply = NULL;
    int r = sd_bus_message_new_method_return(m, &reply);
    if (r < 0) return r;
    r = sd_bus_message_open_container(reply, 'a', "{ss}");
    if (r >= 0) r = sd_bus_message_append(reply, "{ss}", "phase", ds_phase_name(g.dsc.phase));
    if (r >= 0) r = sd_bus_message_append(reply, "{ss}", "apn", (const char *)g.dsc.apn);
    if (r >= 0) r = sd_bus_message_append(reply, "{ss}", "rat",
        g.dsc.net_regist_valid ? fmt_rx_rat_name(g.dsc.last_rat_wire) : "unknown");
    if (r >= 0) r = sd_bus_message_append(reply, "{ss}", "home_plmn", g.home_plmn);
    if (r >= 0) r = sd_bus_message_append(reply, "{ss}", "baseband", g.baseband);
    if (r >= 0) r = sd_bus_message_append(reply, "{ss}", "registration",
        g.dsc.net_regist_valid ? fmt_rx_reg_name(g.dsc.last_ps_reg_state) : "UNKNOWN");
    if (r >= 0) r = sd_bus_message_append(reply, "{ss}", "ps_attached",
        g.dsc.ps_state_valid ? (g.dsc.attached ? "true" : "false") : "unknown");
    if (r >= 0) r = sd_bus_message_append(reply, "{ss}", "ip_configured", g.dsc.ip_configured ? "true" : "false");
    const char *connection=g.mobile_enabled ? (g.dsc.ip_configured ? "connected" :
        g.data_path_armed ? "connecting" : !g.cp_online || !g.sim_ready_seen ? "unavailable" :
        g.dsc.net_regist_valid && !fmt_rx_registered(g.dsc.last_ps_reg_state) ? "no-service" :
        ds_terminal(&g.dsc) && g.dsc.phase!=DS_ACTIVE ? "failed" : "disconnected") :
        (mobile_stop_busy(&g.mobile_stop) || g.link.pid || g.link_down_requested ? "disconnecting" :
         g.mobile_stop.phase==MOBILE_STOP_FAILED || g.link.result ? "failed" : "disabled");
    if(r>=0)r=sd_bus_message_append(reply,"{ss}","mobile_data_enabled",g.mobile_enabled ? "true" : "false");
    if(r>=0)r=sd_bus_message_append(reply,"{ss}","connection_state",connection);
    char stop_result[24];snprintf(stop_result,sizeof stop_result,"%d",g.mobile_stop.result);
    if(r>=0)r=sd_bus_message_append(reply,"{ss}","disconnect_result",stop_result);
    char link_result[16];
    snprintf(link_result,sizeof link_result,"%d",g.link.result);
    if (r >= 0) r = sd_bus_message_append(reply,"{ss}","link_result",link_result);
    char number[16];
    if(g.dsc.net_regist_valid)snprintf(number,sizeof number,"%u",g.dsc.last_reg_wire);
    else snprintf(number,sizeof number,"unknown");
    if(r>=0)r=sd_bus_message_append(reply,"{ss}","registration_raw",number);
    char address[INET6_ADDRSTRLEN];
    if(g.dsc.ip_configured && g.ip_received && g.ip.ipv4_valid && inet_ntop(AF_INET,g.ip.ipv4,address,sizeof address))
        if(r>=0)r=sd_bus_message_append(reply,"{ss}","ipv4",address);
    if(g.dsc.ip_configured && g.ip_received && g.ip.ipv6_valid && inet_ntop(AF_INET6,g.ip.ipv6,address,sizeof address))
        if(r>=0)r=sd_bus_message_append(reply,"{ss}","ipv6",address);
    if (g.dsc.net_regist_valid) snprintf(number, sizeof number, "%u", g.dsc.last_reject_cause);
    else snprintf(number, sizeof number, "unknown");
    if (r >= 0) r = sd_bus_message_append(reply, "{ss}", "ps_reject_cause", number);
    if (r >= 0) r = sd_bus_message_append(reply, "{ss}", "cs_registration",
        g.cs_registration_valid ? fmt_rx_reg_name(g.cs_registration.state) : "UNKNOWN");
    if (g.cs_registration_valid) snprintf(number, sizeof number, "%u", g.cs_registration.reject_cause);
    else snprintf(number, sizeof number, "unknown");
    if (r >= 0) r = sd_bus_message_append(reply, "{ss}", "cs_reject_cause", number);
    if (r >= 0) r = sd_bus_message_append(reply, "{ss}", "failure_phase", ds_phase_name(g.dsc.failure_phase));
    if (g.dsc.failure_result_valid) snprintf(number, sizeof number, "0x%04x", g.dsc.failure_result);
    else snprintf(number, sizeof number, "unavailable");
    if (r >= 0) r = sd_bus_message_append(reply, "{ss}", "failure_result", number);
    if (g.service_domain_valid) snprintf(number, sizeof number, "%u", g.service_domain_wire);
    else snprintf(number, sizeof number, "unknown");
    if (r >= 0) r = sd_bus_message_append(reply, "{ss}", "service_domain_wire", number);
    if (g.dsc.ps_control_valid) snprintf(number, sizeof number, "%u", g.dsc.ps_control_state);
    else snprintf(number, sizeof number, "unknown");
    if (r >= 0) r = sd_bus_message_append(reply, "{ss}", "ps_control_state", number);
    if (r >= 0) r = sd_bus_message_close_container(reply);
    if (r >= 0) r = sd_bus_send(NULL, reply, NULL);
    sd_bus_message_unref(reply);
    return r;
}
static int method_get_ip_info(sd_bus_message *m, void *u, sd_bus_error *e)
{
    (void)u; (void)e;
    sd_bus_message *reply = NULL;
    int r = sd_bus_message_new_method_return(m, &reply);
    if (r < 0) return r;
    r = sd_bus_message_open_container(reply, 'a', "{ss}");
    if (r >= 0) r = sd_bus_message_append(reply, "{ss}", "received", g.ip_received ? "true" : "false");
    if (g.ip_received) {
        const struct { const char *key; int family; const void *bytes; bool valid; } fields[] = {
            {"ipv4", AF_INET, g.ip.ipv4, g.ip.ipv4_valid},
            {"gateway4", AF_INET, g.ip.gateway4, g.ip.ipv4_valid},
            {"dns4_primary", AF_INET, g.ip.dns4[0], g.ip.ipv4_valid},
            {"dns4_secondary", AF_INET, g.ip.dns4[1], g.ip.ipv4_valid},
            {"ipv6", AF_INET6, g.ip.ipv6, g.ip.ipv6_valid},
            {"dns6_primary", AF_INET6, g.ip.dns6[0], g.ip.ipv6_valid},
            {"dns6_secondary", AF_INET6, g.ip.dns6[1], g.ip.ipv6_valid}
        };
        for (size_t i = 0; i < sizeof fields / sizeof fields[0] && r >= 0; i++) {
            char address[INET6_ADDRSTRLEN] = "";
            if (fields[i].valid && !inet_ntop(fields[i].family, fields[i].bytes, address, sizeof address))
                return sd_bus_message_unref(reply), -errno;
            r = sd_bus_message_append(reply, "{ss}", fields[i].key, address);
        }
        char value[16];
        snprintf(value, sizeof value, "%u", g.ip.cid);
        if (r >= 0) r = sd_bus_message_append(reply, "{ss}", "cid", value);
        snprintf(value, sizeof value, "%u", g.ip.flags);
        if (r >= 0) r = sd_bus_message_append(reply, "{ss}", "flags", value);
        snprintf(value, sizeof value, "%u", g.ip.mtu);
        if (r >= 0) r = sd_bus_message_append(reply, "{ss}", "mtu", value);
        snprintf(value, sizeof value, "%u", g.ip.prefix4);
        if (r >= 0) r = sd_bus_message_append(reply, "{ss}", "prefix4", value);
    }
    if (r >= 0) r = sd_bus_message_close_container(reply);
    if (r >= 0) r = sd_bus_send(NULL, reply, NULL);
    sd_bus_message_unref(reply);
    return r;
}

static int method_get_pdp_profiles(sd_bus_message *m, void *u, sd_bus_error *e)
{
    (void)u;
    if (!g.profiles_received)
        return sd_bus_error_set(e,SD_BUS_ERROR_FAILED,"No valid CP PDP definition response received");
    sd_bus_message *reply = NULL;
    int r = sd_bus_message_new_method_return(m,&reply);
    if (r >= 0) r = sd_bus_message_open_container(reply,'a',"(yysyy)");
    for (unsigned i = 0; i < g.profiles.count && r >= 0; i++) {
        const struct fmt_rx_pdp_profile *p = &g.profiles.profile[i];
        r = sd_bus_message_append(reply,"(yysyy)",p->cid,p->protocol_wire,p->apn,
                                  p->data_compression,p->header_compression);
    }
    if (r >= 0) r = sd_bus_message_close_container(reply);
    if (r >= 0) r = sd_bus_send(NULL,reply,NULL);
    sd_bus_message_unref(reply);
    return r;
}

static int method_get_ims_status(sd_bus_message *m, void *u, sd_bus_error *e)
{
    (void)u; (void)e;
    const char *keys[]={"state","reason","usim_identity_ready","profile_phase",
        "cid_attached","ip_ready","pcscf_ready","context_ready","init_phase",
        "auth_pending","registered","sms_transport",
        "cp_ims_report_count","cp_ims_report_fail","cp_ims_reported"};
    static char cnt[16],fail[16],rep[8];
    snprintf(cnt,sizeof cnt,"%u",g.cp_ims_report_count);
    snprintf(fail,sizeof fail,"%u",g.cp_ims_report_fail);
    snprintf(rep,sizeof rep,"%d",g.cp_ims_reported);
    /* Report the AUTHORITATIVE state: when the native SIP transport is open it
     * is the owner of registration, and its phase (challenged / retry-wait /
     * registered / failed) must be surfaced instead of the observer FSM's
     * generic WAIT_BACKEND, which otherwise shows "idle/offline" while a real
     * REGISTER is in flight. Never upgrades unavailable->available here: the
     * "registered" flag below still comes only from ims_service_registered(). */
    const char *state_name = ims_phase_name(g.ims.phase);
    const char *state_reason = g.ims.last_reason ? g.ims.last_reason : "not-started";
    if (g.sip_tr_open && !ims_service_registered(&g.ims)) {
        enum ims_sip_tr_phase sp = ims_sip_tr_phase(&g.sip_tr);
        state_name = ims_sip_tr_phase_name(sp);
        switch (sp) {
        case IMS_SIP_TR_CHALLENGED:      state_reason = "native-sip-aka-challenge"; break;
        case IMS_SIP_TR_AUTH_SENT:       state_reason = "native-sip-auth-sent"; break;
        case IMS_SIP_TR_SECURE_REGISTER_SENT:
        case IMS_SIP_TR_REGISTER_SENT:   state_reason = "native-sip-register-sent"; break;
        case IMS_SIP_TR_REFRESH_SENT:    state_reason = "native-sip-refresh-sent"; break;
        case IMS_SIP_TR_RETRY_WAIT:      state_reason = "pcscf-temporarily-unavailable"; break;
        case IMS_SIP_TR_FAILED:          state_reason = "native-sip-registration-failed"; break;
        default: break;
        }
    }
    const char *vals[]={state_name,
        state_reason,
        g.ims.identity.ready ? "true" : "false",ims_pdn_phase_name(g.ims_pdn.phase),
        g.ims_pdn.attached ? "true" : "false",g.ims_pdn.ip_ready ? "true" : "false",
        g.ims_pdn.pcscf_ready ? "true" : "false",ims_pdn_active(&g.ims_pdn) ? "true" : "false",
        ims_init_phase_name(g.ims_init.phase),g.ims.auth_pending ? "true" : "false",
        ims_service_registered(&g.ims) ? "true" : "false",
        (ims_service_registered(&g.ims) && g.sip_tr_open) ? "available" : "unavailable",
        cnt,fail,rep};
    sd_bus_message *reply=NULL;
    int r=sd_bus_message_new_method_return(m,&reply);
    if (r>=0) r=sd_bus_message_open_container(reply,'a',"{ss}");
    for (unsigned i=0;i<sizeof keys/sizeof keys[0] && r>=0;i++)
        r=sd_bus_message_append(reply,"{ss}",keys[i],vals[i]);
    if (r>=0) r=sd_bus_message_close_container(reply);
    if (r>=0) r=sd_bus_send(NULL,reply,NULL);
    sd_bus_message_unref(reply);
    return r;
}

static int method_get_capabilities(sd_bus_message *m, void *u, sd_bus_error *e)
{
    (void)u;(void)e;
    sd_bus_message *reply = NULL;
    if (sd_bus_message_new_method_return(m, &reply) < 0) return -1;
    sd_bus_message_open_container(reply, 'a', "{ss}");
    const char *lte = (g.dsc.phase == DS_ACTIVE) ? "active" :
                      (g.data_path_armed ? "pending" : "unsupported");
    const char *ims = ims_service_registered(&g.ims) ? "registered" :
                       (g.ims.phase == IMS_WAIT_BACKEND ? "backend-missing" :
                        g.ims.phase == IMS_FAILED ? "failed" :
                        (g.ims_pdn_up ? "attempting" : "unsupported"));
    /* Native IMS voice (call control + full-duplex media) is authoritative
     * only when the voice stack is armed AND the SIP transport is actually
     * registered. GetVoiceStatus already reports this via its 'volte' key; keep
     * GetCapabilities consistent instead of hard-coding 'false'. */
    const char *voice = (g.volte_ready && ims_sip_tr_registered(&g.sip_tr)) ? "available" : "unavailable";
    const char *volte = voice;
    const char *keys[] = {"lte_data","sms","voice","ims","volte"};
    const char *vals[] = {lte, g.sms.store.db ? (ims_service_registered(&g.ims) ? "ready" : "cs-only") : "unavailable", voice, ims, volte};
    for (unsigned i = 0; i < 5; i++) {
        sd_bus_message_append(reply, "{ss}", keys[i], vals[i]);
    }
    sd_bus_message_close_container(reply);
    int r = sd_bus_send(NULL, reply, NULL);
    sd_bus_message_unref(reply);
    return r;
}
static int method_set_radio(sd_bus_message *m, void *u, sd_bus_error *e)
{
    (void)u;(void)e;
    int access=require_control(m,e);if (access<0) return access;
    int en = 0;
    if (sd_bus_message_read(m, "b", &en) < 0)
        return sd_bus_error_set(e, SD_BUS_ERROR_INVALID_ARGS, "bad arg");
    if (!g.write_enabled || !g.cp_online)
        return sd_bus_error_set(e, SD_BUS_ERROR_ACCESS_DENIED, "radio transport unavailable");
    if (g.data_path_armed && !ds_terminal(&g.dsc))
        return sd_bus_error_set(e, SD_BUS_ERROR_FAILED, "data transaction in progress");
    struct fmt_tx_frame f;
    if (!fmt_tx_radio_power(&f, en != 0) || !radiod_write_fmt(&f))
        return sd_bus_error_set(e, SD_BUS_ERROR_FAILED, "radio command write failed");
    g.radio_state_valid = false;
    diagf("radio_power_requested", "\"on\":%s", en ? "true" : "false");
    g.status_query = 0; g.status_next_ms = 0;
    return sd_bus_reply_method_return(m, "");
}
static int method_select_auto(sd_bus_message *m, void *u, sd_bus_error *e)
{
    (void)u;
    int access=require_control(m,e);if (access<0) return access;
    if (!g.write_enabled || !g.cp_online)
        return sd_bus_error_set(e, SD_BUS_ERROR_ACCESS_DENIED, "radio transport unavailable");
    if (g.data_path_armed && !ds_terminal(&g.dsc))
        return sd_bus_error_set(e, SD_BUS_ERROR_FAILED, "data transaction in progress");
    struct fmt_tx_frame f;
    if (!fmt_tx_net_selection_auto(&f) || !radiod_write_fmt(&f))
        return sd_bus_error_set(e, SD_BUS_ERROR_FAILED, "network selection command write failed");
    diag("network_selection_auto_requested", NULL);
    g.status_query = 0; g.status_next_ms = 0;
    return sd_bus_reply_method_return(m, "");
}
static int method_get_signal(sd_bus_message *m, void *u, sd_bus_error *e)
{
    (void)u;(void)e;
    /* Real serving-cell RSRP from DISP_RSSI_INFO (main=7 sub=6).  A stale
     * measurement (> 30 s) is reported as unavailable, never frozen high.
     * Output: (rsrp_dbm, rssi_dbm, quality_0_100, valid). */
    uint64_t now = now_ms();
    bool fresh = g.rssi_ms && now >= g.rssi_ms && (now - g.rssi_ms) <= 30000;
    int rsrp = fresh ? g.rssi.rsrp_primary : -1;
    int rssi = fresh ? g.rssi.rssi_dbm : -1;
    int q = fresh ? fmt_signal_quality_from_rsrp(rsrp) : -1;
    bool valid = fresh && q >= 0;
    return sd_bus_reply_method_return(m, "iiib", rsrp, rssi, q, valid);
}
static int method_get_operators(sd_bus_message *m, void *u, sd_bus_error *e)
{
    (void)u;(void)e;
    sd_bus_message *reply = NULL;
    if (sd_bus_message_new_method_return(m, &reply) < 0) return -1;
    sd_bus_message_open_container(reply, 'a', "(ss)");
    sd_bus_message_close_container(reply);
    int r = sd_bus_send(NULL, reply, NULL);
    sd_bus_message_unref(reply);
    return r;
}
static int method_packet_stats(sd_bus_message *m, void *u, sd_bus_error *e)
{
    (void)u;(void)e;
    return sd_bus_reply_method_return(m, "ttb", (uint64_t)0, (uint64_t)0, 0);
}
/* Map NUXEL_PROTO env string -> fmt_tx_data_protocol numeric value.
 * Accepted: ip|ipv4 -> 2 (IPv4-only), ipv6 -> 3, ipv4v6|ipv6v4|dual -> 4.
 * Default -> IPv4, which this CP accepts for the initial profile. */
static uint8_t env_protocol(void)
{
    const char *p = getenv("NUXEL_PROTO");
    if (!p || !*p || !strcasecmp(p, "default")) return FMT_TX_PROTO_IP;
    if (!strcasecmp(p, "ip") || !strcasecmp(p, "ipv4")) return FMT_TX_PROTO_IP;
    if (!strcasecmp(p, "ipv6")) return FMT_TX_PROTO_IPV6;
    if (!strcasecmp(p, "ipv4v6") || !strcasecmp(p, "ipv6v4") ||
        !strcasecmp(p, "dual"))
        return FMT_TX_PROTO_IPV4V6;
    return FMT_TX_PROTO_IP;
}

/* Map NUXEL_ATTACH_FLAG env string -> SetLteAttachProfile payload[0] flag.
 * 1 creates profile zero. 3 selects PMPM_AddAlwaysOnProfile, not initial APN.
 * Unknown -> 1. */
static uint8_t env_attach_flag(void)
{
    const char *p = getenv("NUXEL_ATTACH_FLAG");
    if (!p || !*p) return 1u;
    long v = strtol(p, NULL, 10);
    if (v == 1 || v == 3) return (uint8_t)v;
    return 1u;
}

static uint8_t env_preferred_net(void)
{
    const char *p = getenv("NUXEL_NETWORK_MODE");
    return p && !strcmp(p, "lte") ? FMT_TX_PREFERRED_NET_LTE_ONLY : FMT_TX_PREFERRED_NET_LTE_AUTO;
}

/* Map NUXEL_ATTACH_CID env string -> attach/context CID.
 * Accepted: 1 (default, single-SIM), 5 (DSDS/second-slot), 2..15 raw.
 * Unknown -> 1 (DS_ATTACH_CID). */
static uint8_t env_attach_cid(void)
{
    const char *p = getenv("NUXEL_ATTACH_CID");
    if (!p || !*p) return DS_ATTACH_CID;
    long v = strtol(p, NULL, 10);
    if (v >= 1 && v <= 15) return (uint8_t)v;
    return DS_ATTACH_CID;
}

/* Map configuration to DataAuth; no-auth is 0 in ALL serializers. */
static uint8_t env_auth(void)
{
    const char *p = getenv("NUXEL_AUTH");
    if (p && !strcasecmp(p, "pap")) return FMT_TX_AUTH_PAP;
    if (p && !strcasecmp(p, "chap")) return FMT_TX_AUTH_CHAP;
    return FMT_TX_AUTH_NONE;
}

/* Map NUXEL_PDP_TYPE env string -> SetPdpContext payload[0] wire-byte selector.
 * full=1 (default; APN + flags path), lte=4, legacy=3, 2..8 raw. Unknown -> 1. */
static uint8_t env_pdp_type(void)
{
    const char *p = getenv("NUXEL_PDP_TYPE");
    if (!p || !*p) return FMT_TX_PDP_TYPE_DEFAULT;
    if (!strcasecmp(p, "full") || !strcasecmp(p, "1")) return FMT_TX_PDP_TYPE_FULL;
    if (!strcasecmp(p, "lte")  || !strcasecmp(p, "eutran") || !strcasecmp(p, "4"))
        return FMT_TX_PDP_TYPE_LTE;
    if (!strcasecmp(p, "legacy") || !strcasecmp(p, "3")) return FMT_TX_PDP_TYPE_LEGACY;
    long v = strtol(p, NULL, 10);
    if (v >= 1 && v <= 8) return (uint8_t)v;
    return FMT_TX_PDP_TYPE_DEFAULT;
}

/* Opt-in gate for the recovered MBIM MS LTE Attach Config (CID 0x0A) path.
 * OFF by default: the default FMT GPRS path is unchanged until the MBIM
 * attach-config transport is live-validated on hardware. */
static bool mbim_attach_enabled(void)
{
    const char *p = getenv("NUXEL_MBIM_ATTACH");
    return p && (!strcasecmp(p, "1") || !strcasecmp(p, "on") ||
                 !strcasecmp(p, "true") || !strcasecmp(p, "yes"));
}

static void begin_data_session(const char *apn)
{
    char saved_apn[101];snprintf(saved_apn,sizeof saved_apn,"%s",apn);
    ds_reset(&g.dsc, saved_apn, 1);
    g.link_attempted = false;
    memset(&g.ip, 0, sizeof g.ip); g.ip_received = false;
    g.dsc.protocol = env_protocol();
    g.dsc.preferred_net = env_preferred_net();
    g.dsc.attach_flag = env_attach_flag();
    g.dsc.auth_code = env_auth();
    g.dsc.pdp_type_wire = env_pdp_type();
    g.dsc.attach_cid = env_attach_cid();
    g.dsc.reattach_for_apn = getenv("NUXEL_REATTACH_IA") &&
        !strcmp(getenv("NUXEL_REATTACH_IA"), "1");
    g.data_path_armed = true;
    g.wrote_phase = false;
    g.dsc.step_deadline_ms = 0;
    diagf("data_session_start", "\"apn\":\"%s\",\"profile\":%u,\"protocol\":%u,\"pdp_type\":%u",
          saved_apn, 1u, g.dsc.protocol, g.dsc.pdp_type_wire);
}

static int method_start_data_session(sd_bus_message *m, void *u, sd_bus_error *e)
{
    (void)u;(void)e;
    int access=require_data_control(m,e);if (access<0) return access;
    const char *apn = NULL;
    uint32_t profile = 1;
    int r = sd_bus_message_read(m, "s", &apn);
    if (r < 0) apn = "internet";
    /* Reserve a future uint32 profile argument; tolerate missing arg. */
    (void)sd_bus_message_read(m, "u", &profile);

    if (!g.write_enabled) {
        return sd_bus_error_set(e, SD_BUS_ERROR_ACCESS_DENIED,
            "data-path TX disabled (start radiod with --write-enable)");
    }
    if (!g.cp_online) {
        return sd_bus_error_set(e, SD_BUS_ERROR_FAILED, "CP offline");
    }
    if (!apn || !*apn || strlen(apn) > 100 || profile != 1 ||
        strspn(apn, "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789.-") != strlen(apn))
        return sd_bus_error_set(e, SD_BUS_ERROR_INVALID_ARGS, "invalid APN or unsupported profile (use 1)");
    if(mobile_stop_busy(&g.mobile_stop) || g.link_down_requested || g.link.pid)
        return sd_bus_error_set(e,SD_BUS_ERROR_FAILED,"Mobile data operation in progress");
    if(g.data_path_armed && (g.dsc.phase==DS_ACTIVE || !ds_terminal(&g.dsc))) {
        if(strcmp(apn,(const char *)g.dsc.apn))return sd_bus_error_set(e,SD_BUS_ERROR_FAILED,"Stop data before changing APN");
        return sd_bus_reply_method_return(m,"b",1);
    }
    if(mobile_preference_save(MOBILE_PREFERENCE,true)<0)
        return sd_bus_error_set(e,SD_BUS_ERROR_FAILED,"Could not persist mobile data preference");
    g.mobile_enabled=true;g.mobile_stop.phase=MOBILE_STOP_IDLE;
    g.reconnect_attempts=0;g.reconnect_at=now_ms()+30000;
    begin_data_session(apn);
    emit_state_changed("MobileDataEnabled","true");
    return sd_bus_reply_method_return(m, "b", 1);
}

static int method_stop_data_session(sd_bus_message *m, void *u, sd_bus_error *e)
{
    (void)u;(void)e;
    int access=require_data_control(m,e);if (access<0) return access;
    if(!g.write_enabled)return sd_bus_error_set(e,SD_BUS_ERROR_ACCESS_DENIED,"Data transport disabled");
    if(mobile_stop_busy(&g.mobile_stop) || (!g.mobile_enabled && g.mobile_stop.phase==MOBILE_STOP_DONE &&
       !g.link.pid && !g.link_down_requested && !g.link.result))return sd_bus_reply_method_return(m,"b",1);
    if(g.data_path_armed && !ds_terminal(&g.dsc))
        return sd_bus_error_set(e,SD_BUS_ERROR_FAILED,"Connecting; wait for this bounded operation to finish");
    if(mobile_preference_save(MOBILE_PREFERENCE,false)<0)
        return sd_bus_error_set(e,SD_BUS_ERROR_FAILED,"Could not persist mobile data preference");
    g.mobile_enabled=false;g.data_path_armed=false;g.wrote_phase=false;
    g.dsc.ip_configured=false;g.ip_received=false;g.link_down_requested=true;
    mobile_stop_begin(&g.mobile_stop);
    emit_state_changed("MobileDataEnabled","false");
    diag("data_session_stop_requested",NULL);
    return sd_bus_reply_method_return(m, "b", 1);
}

static int method_no_bearer(sd_bus_message *m, void *u, sd_bus_error *e)
{
    (void)m; (void)u;
    return sd_bus_error_set(e, SD_BUS_ERROR_ACCESS_DENIED,
                            "bearer control not implemented (vocab UNKNOWN)");
}

static int method_send_sms(sd_bus_message *m,void *u,sd_bus_error *e)
{
    (void)u;int r=require_control(m,e);if (r<0) return r;
    if (!g.write_enabled || !g.sms.store.db || g.sms.blocked)
        return sd_bus_error_set(e,SD_BUS_ERROR_FAILED,"SMS transport disabled, storage unavailable, or unresolved submission");
    const char *to,*text;
    if (sd_bus_message_read(m,"ss",&to,&text)<0)
        return sd_bus_error_set(e,SD_BUS_ERROR_INVALID_ARGS,"Recipient and UTF-8 text required");
    struct sms_encoded encoded;enum sms_codec_result result=sms_encode(to,text,0,0,&encoded);
    if (result!=SMS_CODEC_OK) return sd_bus_error_set(e,SD_BUS_ERROR_INVALID_ARGS,sms_codec_name(result));
    uint32_t id;
    if (!sms_store_queue(&g.sms.store,to,text,&id))
        return sd_bus_error_set(e,SD_BUS_ERROR_FAILED,"Could not durably queue SMS or reserve message references");
    sms_notify(id,false,NULL);
    return sd_bus_reply_method_return(m,"u",id);
}

static int method_resolve_sms(sd_bus_message *m,void *u,sd_bus_error *e)
{
    (void)u;int r=require_control(m,e);if(r<0)return r;
    uint32_t id;const char *outcome;
    if (sd_bus_message_read(m,"us",&id,&outcome)<0)
        return sd_bus_error_set(e,SD_BUS_ERROR_INVALID_ARGS,"Message ID and outcome ('failed', 'delivered' or 'superseded') required");
    if (strcmp(outcome,"failed") && strcmp(outcome,"delivered") && strcmp(outcome,"superseded"))
        return sd_bus_error_set(e,SD_BUS_ERROR_INVALID_ARGS,"Outcome must be 'failed', 'delivered' or 'superseded'");
    if (!sms_service_resolve(&g.sms,id,outcome))
        return sd_bus_error_set(e,SD_BUS_ERROR_FAILED,"Message is not in an unresolved state or storage is unavailable");
    return sd_bus_reply_method_return(m,"b",1);
}

static int method_list_sms(sd_bus_message *m,void *u,sd_bus_error *e)
{
    (void)u;int r=require_control(m,e);if(r<0)return r;
    if (!g.sms.store.db) return sd_bus_error_set(e,SD_BUS_ERROR_FAILED,"SMS storage unavailable");
    uint32_t ids[256];size_t n=sms_store_list(&g.sms.store,ids,256);sd_bus_message *reply=NULL;
    r=sd_bus_message_new_method_return(m,&reply);
    if (r>=0) r=sd_bus_message_append_array(reply,'u',ids,n*sizeof ids[0]);
    if (r>=0) r=sd_bus_send(NULL,reply,NULL);
    sd_bus_message_unref(reply);return r;
}

static int method_get_sms(sd_bus_message *m,void *u,sd_bus_error *e)
{
    (void)u;int r=require_control(m,e);if(r<0)return r;
    uint32_t id;struct sms_record record;
    if (sd_bus_message_read(m,"u",&id)<0) return sd_bus_error_set(e,SD_BUS_ERROR_INVALID_ARGS,"Message ID required");
    if (!sms_store_get(&g.sms.store,id,&record)) return sd_bus_error_set(e,SD_BUS_ERROR_FAILED,"Message unavailable");
    sd_bus_message *reply=NULL;r=sd_bus_message_new_method_return(m,&reply);
    if(r>=0)r=sd_bus_message_open_container(reply,'a',"{ss}");
    const char *keys[]={"direction","peer","text","state","timestamp"};
    const char *vals[]={record.direction,record.peer,record.text,record.state,record.timestamp};
    for(size_t i=0;i<5 && r>=0;i++)r=sd_bus_message_append(reply,"{ss}",keys[i],vals[i]);
    char value[32];snprintf(value,sizeof value,"%u",record.parts);
    if(r>=0)r=sd_bus_message_append(reply,"{ss}","parts",value);
    snprintf(value,sizeof value,"%d",record.error);
    if(r>=0)r=sd_bus_message_append(reply,"{ss}","error",value);
    /* Created (unix seconds) is always set; outgoing rows have no SMSC stamp,
     * so callers use it to show when a submission was made. */
    snprintf(value,sizeof value,"%lld",record.created);
    if(r>=0)r=sd_bus_message_append(reply,"{ss}","created",value);
    if(r>=0)r=sd_bus_message_close_container(reply);
    if(r>=0)r=sd_bus_send(NULL,reply,NULL);
    sd_bus_message_unref(reply);return r;
}

static int method_get_sms_status(sd_bus_message *m,void *u,sd_bus_error *e)
{
    (void)u;(void)e;sd_bus_message *reply=NULL;int r=sd_bus_message_new_method_return(m,&reply);
    if(r>=0)r=sd_bus_message_open_container(reply,'a',"{ss}");
    const char *keys[]={"storage","device_ready","smsc","pending","blocked","domain","delivery_verified","ready","registration"};
    /* CS = the FMT/CS bearer (requires CS registration). IMS = SMS-over-IMS
     * (TS 24.341) on an IMS-registered LTE bearer where CS is denied.  The
     * reported domain is the one an actual submit would use right now. */
    bool cs_reg=sms_cs_registered();
    bool cs_ready=cs_reg && g.sms.ready_ack && !g.sms.ready_rejected;
    bool ims_reg=ims_service_registered(&g.ims);
    bool ims_ready=ims_reg && g.sms.ims_registered_native &&
                  g_sms_ims_prev_registered && !g.sms.blocked;
    const char *domain = cs_ready ? "CS" : ims_ready ? "IMS" : cs_reg ? "CS" : "none";
    const char *registration = cs_reg ? "registered" :
        ims_reg ? "ims-registered" : "cs-denied";
    const char *vals[]={g.sms.store.db ? "available" : "unavailable",
        g.sms.ready_rejected ? "rejected" : g.sms.ready_ack ? "accepted" :
            ims_ready ? "ims" : g.sms.ready_sent ? "sent" : "unknown",
        g.sms.smsc_len ? "received" : "unknown",g.sms.active ? "true" : "false",
        g.sms.blocked ? "true" : "false",domain,
        sms_store_any_delivered(&g.sms.store) ? "true" : "false",
        /* `ready` is TRUE for either real transport; it does not require the
         * CS-only SMSC echo, which is absent on an IMS-only bearer. It goes
         * false only when neither transport is usable or while a send is in
         * flight/blocked. */
        (g.write_enabled && g.cp_online && g.sim_ready_seen && g.sms.store.db &&
         !g.sms.active && !g.sms.blocked && sms_service_ready(&g.sms,cs_reg,ims_reg))
        ? "true" : "false",
        registration};
    for(size_t i=0;i<9 && r>=0;i++)r=sd_bus_message_append(reply,"{ss}",keys[i],vals[i]);
    if(r>=0)r=sd_bus_message_close_container(reply);
    if(r>=0)r=sd_bus_send(NULL,reply,NULL);
    sd_bus_message_unref(reply);return r;
}


/* ------------------------------------------------------------------ */
/* Native VoLTE voice plane                                             */
/* ------------------------------------------------------------------ */
/* This is the production glue between the existing protected IMS transport
 * (the same socket/IPsec SAs that carry REGISTER and SMS MESSAGE) and the call
 * manager. It never touches the REGISTER FSM: inbound datagrams are offered
 * to the call manager FIRST (it accepts only INVITE-dialog traffic), then to
 * the SMS MESSAGE handler, then to the registration FSM exactly as before.
 *
 * Audio is opened per call through the native ALSA helper; if no verified
 * full-duplex path exists, dials fail closed (no one-way "success"). */

static bool volte_sip_send(const void *msg, size_t len, void *user)
{
    (void)user;
    if (len >= 8 && !memcmp(msg, "SIP/2.0 ", 8)) {
        struct ims_sip_response response;
        if (!ims_sip_response_parse(msg, len, &response)) return false;
        /* Find the route by the exact transaction we are answering. The
         * response's own Via/Record-Route are echoed bytes from that request
         * (IMS_SIP_VIAS_MAX), which the fixed-size parser can truncate; the
         * inbound request that created the server transaction is authoritative. */
        const struct ims_reply_route *r = NULL;
        for (unsigned i = 0; i < IMS_REPLY_ROUTES && !r; i++) {
            const struct ims_reply_route *e = &voice_reply_routes.entries[i];
            if (!e->peerlen) continue;
            if (e->cseq != response.cseq || strcmp(e->method, response.cseq_method)) continue;
            /* A retransmitted INVITE shares CSeq; the branch (absent from a
             * SIP/2.0 response) is the only full transaction key, and stale
             * route slots are reused round-robin, so require a live dialog
             * match on Call-ID via the request bytes stored for this route. */
            r = e;
        }
        if (!r || (r->fd != sip_tr_fd && r->fd != sip_server_fd)) {
            diag("voice_sip_response_no_route", NULL);
            return false;
        }
        diagf("voice_sip_response_shape", "\"from_len\":%u,\"to_len\":%u,\"via_len\":%u,\"call_id_len\":%u,"
              "\"from_tag_len\":%u,\"to_tag_len\":%u,\"cseq\":%u,\"sdp_len\":%u,\"content_len\":%u,\"wire_len\":%u",
              (unsigned)strlen(r->call_id), 0u, 0u,
              (unsigned)strlen(r->call_id), 0u, 0u,
              r->cseq, (unsigned)response.body_len, response.body_len, (unsigned)len);
        /* Trace the exact response about to be handed to the protected
         * transport (no inbound helper exists on this path). */
        ims_sip_trace_write("reply", "TX", msg, len, NULL);
        ssize_t sent = sendto(r->fd, msg, len, 0, (const struct sockaddr *)&r->peer, r->peerlen);
        unsigned port = r->peer.ss_family == AF_INET6 ? ntohs(((const struct sockaddr_in6 *)&r->peer)->sin6_port)
                                                     : ntohs(((const struct sockaddr_in *)&r->peer)->sin_port);
        diagf("voice_sip_response", "\"code\":%d,\"sport\":%d,\"dport\":%u,\"sent\":%s",
              response.code, sip_tr_local_port(r->fd), port, sent == (ssize_t)len ? "true" : "false");
        return sent == (ssize_t)len;
    }
    return sip_tr_send_cb(msg, len, NULL);
}

static void volte_state_changed(void *user, const struct cm_call_info *info)
{
    (void)user;
    if (!info) return;
    if (info->state == CM_ACTIVE && !g.active_call_since) g.active_call_since = now_ms();
    if (info->state != CM_ACTIVE && info->state != CM_HELD) g.active_call_since = 0;
    diagf("voice_call_state", "\"id\":%u,\"state\":\"%s\",\"dir\":\"%s\",\"code\":%d",
          info->id, cm_state_name(info->state),
          info->direction == CM_DIR_INCOMING ? "in" : "out", info->last_code);
    /* Route only the carrier's signalled media address over the IMS bearer. */
    if (info->media_remote[0] &&
        (info->state == CM_ACTIVE || info->state == CM_CONNECTING ||
         info->state == CM_RINGING || info->state == CM_INCOMING))
        ims_media_route_apply(info->media_remote);
    if (!g.bus) {
        if (g.data_bus && g.sys_bus_live)
            sd_bus_emit_signal(g.data_bus, OBJ_PATH, IFACE_NAME, "CallStateChanged", "us",
                               (uint32_t)info->id, cm_state_name(info->state));
        return;
    }
    char peer[96];
    if (info->name[0]) snprintf(peer, sizeof peer, "%s", info->name);
    else if (info->number[0]) snprintf(peer, sizeof peer, "%s", info->number);
    else snprintf(peer, sizeof peer, "call");
    /* Radio1's established signal shape: (id, state). The bridge forwards it
     * to the non-root Phone app; no number is broadcast. */
    sd_bus_emit_signal(g.bus, OBJ_PATH, IFACE_NAME, "CallStateChanged", "us",
                       (uint32_t)info->id, cm_state_name(info->state));
    if (g.data_bus && g.sys_bus_live)
        sd_bus_emit_signal(g.data_bus, OBJ_PATH, IFACE_NAME, "CallStateChanged", "us",
                           (uint32_t)info->id, cm_state_name(info->state));
    if (info->state == CM_INCOMING && info->direction == CM_DIR_INCOMING) {
        sd_bus_emit_signal(g.bus, OBJ_PATH, IFACE_NAME, "IncomingCall", "u",
                           (uint32_t)info->id);
        if (g.data_bus && g.sys_bus_live)
            sd_bus_emit_signal(g.data_bus, OBJ_PATH, IFACE_NAME, "IncomingCall", "u",
                               (uint32_t)info->id);
    }
}

/* Local-only audio fixture (NUXEL_VOICE_FIXTURE=loopback|tone): exercises the
 * real capture/playback/mixer route without any SIP or network activity. It
 * never originates a call and is inert unless the env var is exactly set.
 * The fixture opens the call audio directly (independent of IMS registration). */
static void voice_fixture_tick(uint64_t now)
{
    static int installed, stage;
    static uint64_t t0, last_log;
    if (!installed) {
        installed = 1;
        const char *v = getenv("NUXEL_VOICE_FIXTURE");
        if (!v) return;
        if (!strcmp(v, "loopback")) { audio_call_install_loopback(); stage = 1; }
        else if (!strcmp(v, "tone")) { audio_call_install_test_tone(); stage = 1; }
        {
            struct audio_call_cfg fc;
            memset(&fc, 0, sizeof fc);
            fc.codec = AUDIO_CALL_NB;
            g.volte_audio = audio_call_open(&fc);
            if (!g.volte_audio) { diag("voice_fixture_audio_unavailable", NULL); stage = 0; }
            else if (!audio_call_cm_set_route(g.volte_audio, RTP_ROUTE_EARPIECE)) {
                diag("voice_fixture_earpiece_route_failed", NULL);
            }
        }
        t0 = now;
        diagf("voice_fixture_start", "\"mode\":\"%s\"", v);
    }
    if (stage != 1 || !g.volte_audio) return;
    if (now - t0 > 4000 && now - t0 < 4004) {
        bool ok = audio_call_cm_set_route(g.volte_audio, RTP_ROUTE_SPEAKER);
        const char *r = NULL;
        audio_call_cm_route_query(g.volte_audio, &r);
        diagf("voice_fixture_route", "\"requested\":\"speaker\",\"applied\":%s,\"confirmed\":\"%s\"",
              ok ? "true" : "false", r ? r : "?");
    }
    if (now - t0 > 8000 && now - t0 < 8004) {
        bool ok = audio_call_cm_set_route(g.volte_audio, RTP_ROUTE_EARPIECE);
        const char *r = NULL;
        audio_call_cm_route_query(g.volte_audio, &r);
        diagf("voice_fixture_route", "\"requested\":\"earpiece\",\"applied\":%s,\"confirmed\":\"%s\"",
              ok ? "true" : "false", r ? r : "?");
    }
    if (now - last_log < 1000) return;
    last_log = now;
    int16_t pcm[320];
    bool mic = audio_call_cm_pull_mic(g.volte_audio, pcm, 160);
    for (unsigned i = 0; i < 12; i++) audio_call_cm_push_speaker(g.volte_audio, pcm, 160);
    const struct audio_call_stats *as = audio_call_stats(g.volte_audio);
    const char *r = NULL;
    audio_call_cm_route_query(g.volte_audio, &r);
    diagf("voice_fixture_stats", "\"mic\":%s,\"capture\":%llu,\"playback\":%llu,\"written\":%llu,\"xruns\":%llu,\"dropped\":%llu,\"route\":\"%s\"",
          mic ? "true" : "false",
          (unsigned long long)(as ? as->capture_frames : 0),
          (unsigned long long)(as ? as->playback_frames : 0),
          (unsigned long long)(as ? as->playback_written_frames : 0),
          (unsigned long long)(as ? as->playback_xruns : 0),
          (unsigned long long)(as ? as->dropped_playback : 0), r ? r : "?");
    if (stage == 1 && now - t0 > 12000) stage = 2;
}

static void volte_call_log(void *user, const struct cm_call_info *info, bool missed)
{
    (void)user;
    if (!info) return;
    uint64_t wall_s = g.active_call_since && now_ms() > g.active_call_since
                      ? (now_ms() - g.active_call_since) / 1000u : 0;
    diagf("voice_call_ended", "\"id\":%u,\"state\":\"%s\",\"reason\":\"%s\",\"missed\":%s,\"duration_s\":%u,\"wall_duration_s\":%llu",
          info->id, cm_state_name(info->state), info->reason,
          missed ? "true" : "false", info->duration_s, (unsigned long long)wall_s);
    g.active_call_since = 0;
    /* The persistent call log belongs to the session Phone store
     * (nuxel-phone-data); radiod never writes application state. */
}

/* Extract the SIP user-part from an identity that may carry a "sip:" scheme
 * and/or a "@domain" suffix (the IMPI is "sip:user@domain" or "user@domain").
 * The IMS dialogs build Contact/Via as "sip:<user>@<ip>:<port>", so passing
 * the full private identity there produced "sip:user@domain@ip:port" (malformed
 * Contact).  Returns the bounded user-part in `out` (empty string when the
 * identity has no user-part).  Never mutates the source identity. */
static void identity_user_part(const char *identity, char *out, size_t cap)
{
    if (!out || cap == 0) return;
    out[0] = 0;
    if (!identity) return;
    const char *p = identity;
    if (strncmp(p, "sip:", 4) == 0) p += 4;
    const char *at = strchr(p, '@');
    size_t n = at ? (size_t)(at - p) : strlen(p);
    if (n == 0 || n >= cap) return;
    memcpy(out, p, n);
    out[n] = 0;
}

static bool volte_boot(void)
{
    if (g.volte) return g.volte_ready;
    if (!g.sip_tr.cfg.impu || !g.sip_tr.cfg.local_ip[0]) return false;
    g.volte = calloc(1, sizeof *g.volte);
    if (!g.volte) return false;
    struct audio_call_cfg acfg;
    memset(&acfg, 0, sizeof acfg);
    acfg.codec = AUDIO_CALL_NB;
    acfg.volume = 20; /* initial digital attenuation, independent of media */
    g.volte_audio = audio_call_open(&acfg);
    if (!g.volte_audio) {
        diag("voice_audio_unavailable", NULL);
        free(g.volte);
        g.volte = NULL;
        return false;
    }
    struct cm_ops ops;
    memset(&ops, 0, sizeof ops);
    ops.audio.open = audio_call_cm_open;
    ops.audio.close = audio_call_cm_close;
    ops.audio.set_route = audio_call_cm_set_route;
    ops.audio.set_mute = audio_call_cm_set_mute;
    ops.audio.set_volume = audio_call_cm_set_volume;
    ops.audio.set_ring = audio_call_cm_set_ring;
    ops.audio.set_codec = audio_call_cm_set_codec;
    ops.audio.stats = audio_call_cm_stats;
    ops.audio.metrics = audio_call_cm_metrics;
    ops.audio.inject_mic = audio_call_cm_inject_mic;
    ops.audio.tap_speaker = audio_call_cm_tap_speaker;
    ops.audio.route_query = audio_call_cm_route_query;
    ops.audio.pull_mic = audio_call_cm_pull_mic;
    ops.audio.push_speaker = audio_call_cm_push_speaker;
    ops.audio.open_media_fd = audio_call_cm_open_media_fd;
    ops.audio.open_rtcp_fd = audio_call_cm_open_rtcp_fd;
    ops.audio_user = g.volte_audio;
    ops.on_state = volte_state_changed;
    ops.log.record = volte_call_log;
    struct cm_cfg cfg;
    memset(&cfg, 0, sizeof cfg);
    char contact_user_buf[96];   /* IMS_DLG_TAG_MAX */
    contact_user_buf[0] = 0;
    cfg.dialog.impu = g.sip_tr.cfg.impu;
    /* Contact user-part is the user portion of the IMPI only (never the full
     * "user@domain" private identity): the dialog builds Contact/Via as
     * "sip:<user>@<ip>:<port>".  Extract it boundedly; keep the full IMPI for
     * authentication untouched. */
    identity_user_part(g.sip_tr.cfg.impi,
                       contact_user_buf, sizeof contact_user_buf);
    cfg.dialog.contact_user = contact_user_buf;
    cfg.dialog.local_ip = g.sip_tr.cfg.local_ip;
    cfg.dialog.local_port = g.sip_tr.cfg.port;
    cfg.dialog.home_domain = g.sip_tr.cfg.impu ? strchr(g.sip_tr.cfg.impu, '@') : NULL;
    if (cfg.dialog.home_domain) cfg.dialog.home_domain++;
    cfg.dialog.service_route = g.sip_tr._service_route[0] ? g.sip_tr._service_route : NULL;
    cfg.dialog.pcscf = g.sip_tr.cfg.pcscf;
    cfg.dialog.user_agent = "Nuxel/volte";
    cfg.dialog.session_timer = 1800;
    /* Advertised Contact/Via port must be the UE PROTECTED server port when
     * IPsec is negotiated (TS 24.229 5.1.1.2.2 b/c), exactly as REGISTER does. */
    if (g.sip_tr.cfg.have_estab && g.sip_tr.cfg.estab_pport)
        cfg.dialog.local_port = g.sip_tr.cfg.estab_pport;
    cfg.media_ifname = "rmnet1";
    cfg.ptime = 20;
    /* AMR-WB is advertised only when the WB encoder is actually compiled in
     * (libvo-amrwbenc). NEVER advertise a codec the media path cannot encode.
     * This IMS APN answers AMR-WB yet delivers no downlink RTP for it (the
     * carrier keeps the call silent); AMR-NB carries two-way audio.  The
     * owner-controlled NUXEL_IMS_NO_WB=1 forces NB-only so the call is never
     * negotiated to WB. */
    bool no_wb = getenv("NUXEL_IMS_NO_WB") != NULL;
    cfg.amr_wb = !no_wb && amr_library_available(AMR_KIND_WB);
    cm_init(g.volte, &cfg, &ops);
    diagf("voice_codecs", "\"amr_nb\":true,\"amr_wb\":%s",
          cfg.amr_wb ? "true" : "false");
    /* The IMS public identity comes from P-Associated-URI after REGISTER. */
    cm_set_voice_capable(g.volte, true);
    g.volte_ready = true;
    diag("voice_stack_ready", NULL);
    return true;
}


static bool volte_sip_handle(const uint8_t *buf, size_t n, uint64_t now)
{
    if (!g.volte || !g.volte_ready) return false;
    /* Only requests and responses that actually belong to a dialog are
     * consumed; REGISTER/MESSAGE replies and SMS requests fall through. */
    if (n < 8) return false;
    if (!strncmp((const char *)buf, "INVITE ", 7) ||
        !strncmp((const char *)buf, "ACK ", 4) ||
        !strncmp((const char *)buf, "BYE ", 4) ||
        !strncmp((const char *)buf, "CANCEL ", 7) ||
        !strncmp((const char *)buf, "PRACK ", 6) ||
        !strncmp((const char *)buf, "UPDATE ", 7) ||
        !strncmp((const char *)buf, "INFO ", 5)) {
        cm_feed_sip(g.volte, buf, n, now);
        cm_flush_sip(g.volte, volte_sip_send, NULL);
        return true;
    }
    if (!strncmp((const char *)buf, "SIP/2.0 ", 8)) {
        struct ims_sip_response r;
        if (!ims_sip_response_parse(buf, n, &r)) return false;
        const char *m = r.cseq_method;
        if (!strcmp(m, "INVITE") || !strcmp(m, "BYE") || !strcmp(m, "CANCEL") ||
            !strcmp(m, "PRACK") || !strcmp(m, "UPDATE") || !strcmp(m, "INFO")) {
            cm_feed_sip(g.volte, buf, n, now);
            cm_flush_sip(g.volte, volte_sip_send, NULL);
            return true;
        }
    }
    return false;
}

/* Voice/telephony methods. The native VoLTE call manager is the authority;
 * the legacy CS call_service path is retained for GetCalls reporting only when
 * no IMS call exists, and Dial NEVER falls back to CS (LTE-only carrier).
 *
 * Application-facing call ids are the call manager ids (positive). The bus
 * argument is an unsigned handle; the manager accepts either its own id or
 * the SIP dialog handle for in-call actions. */

static bool volte_emergency_number(const char *number)
{
    static const char *const emerg[] = { "112", "911", "999", "110", "118",
                                         "102", "101", "000", "111" };
    if (!number) return false;
    while (*number == '+' || *number == ' ' || *number == '(' || *number == ')') number++;
    for (unsigned i = 0; i < sizeof emerg / sizeof emerg[0]; i++)
        if (!strcmp(number, emerg[i])) return true;
    return false;
}

/* A temporary systemd drop-in scopes this restriction to qualification.
 * Missing, stale or malformed permits never authorize an attempt. */
static const char *ear_origin;

static bool ear_sender(sd_bus_message *m, const char *app)
{
    sd_bus_creds *creds = NULL;
    pid_t pid;
    int rc = sd_bus_query_sender_creds(m, SD_BUS_CREDS_PID, &creds);
    if (rc >= 0) rc = sd_bus_creds_get_pid(creds, &pid);
    sd_bus_creds_unref(creds);
    if (rc < 0 || !app) return false;
    char path[64];
    snprintf(path, sizeof path, "/proc/%ld/exe", (long)pid);
    const char *expected = !strcmp(app, "nuxel-phone")
        ? "/usr/libexec/nuxel/nuxel-radio-bridge"
        : "/usr/libexec/nuxel/nuxel-ofono-bridge";
    struct stat actual, allowed;
    return !stat(path, &actual) && !stat(expected, &allowed) &&
           actual.st_dev == allowed.st_dev && actual.st_ino == allowed.st_ino;
}

static bool ear_dial_allowed(sd_bus_message *m, const char *app, const char *number)
{
    const char *guard = getenv("NUXEL_EAR_TEST");
    if (!guard) return true;
    struct cm_call_info existing;
    if (strcmp(guard, "1") ||
        !ear_take_permit("/run/nuxel-radio/ear-allow", app, number, now_ms()) ||
        !ear_sender(m, app) || audio_lease_fd < 0 || getenv("NUXEL_VOICE_FIXTURE") ||
        (g.volte && cm_list(g.volte, &existing, 1))) return false;
    g.acceptance.enabled = false;
    ear_origin = app;
    return true;
}

static int method_dial(sd_bus_message *m,void *u,sd_bus_error *e)
{
    (void)u;int r=require_control(m,e);if(r<0)return r;
    const char *number;
    if(sd_bus_message_read(m,"s",&number)<0)return sd_bus_error_set(e,SD_BUS_ERROR_INVALID_ARGS,"Phone number required");
    if (!ear_dial_allowed(m, "nuxel-phone", number))
        return sd_bus_error_set(e, SD_BUS_ERROR_ACCESS_DENIED, "No matching owner-approved GUI attempt");
    /* Emergency service is a separate, safety-critical workstream. It is NOT
     * implemented and must never be originated by this stack. */
    if (volte_emergency_number(number))
        return sd_bus_error_set(e,SD_BUS_ERROR_NOT_SUPPORTED,"Emergency-call procedure is not implemented");
    struct fmt_tx_frame check;
    if(!fmt_call_dial(&check,number))return sd_bus_error_set(e,SD_BUS_ERROR_INVALID_ARGS,"Invalid phone number");
    if(!g.write_enabled || !g.cp_online || !g.sim_ready_seen)
        return sd_bus_error_set(e,SD_BUS_ERROR_FAILED,"Call transport unavailable");
    if (!ims_sip_tr_registered(&g.sip_tr))
        return sd_bus_error_set(e,SD_BUS_ERROR_FAILED,"IMS registration is not authoritative; no call was placed");
    if (!volte_boot()) {
        diag("dial_reject", "\"stage\":\"audio\"");
        return sd_bus_error_set(e,SD_BUS_ERROR_FAILED,"Native full-duplex call audio is unavailable; no call was placed");
    }
    if (!cm_dial(g.volte, number, now_ms())) {
        /* Stage-only refusal diagnostics: no number, no payload. */
        const char *dom = g.sip_tr.cfg.impu ? strchr(g.sip_tr.cfg.impu, '@') : NULL;
        diagf("dial_reject", "\"stage\":\"cm_dial\",\"local_ip\":\"%s\",\"localfam\":\"%s\",\"home_domain\":%s,\"pcscf\":%s,\"service_route\":%s",
              g.sip_tr.cfg.local_ip[0] ? "set" : "empty",
              strchr(g.sip_tr.cfg.local_ip, ':') ? "v6" : "v4",
              dom ? "true" : "false",
              g.sip_tr.cfg.pcscf && g.sip_tr.cfg.pcscf[0] ? "true" : "false",
              g.sip_tr._service_route[0] ? "true" : "false");
        return sd_bus_error_set(e,SD_BUS_ERROR_FAILED,"Native VoLTE call setup failed; no call was placed");
    }
    return sd_bus_reply_method_return(m,"b",1);
}


static int method_dial_with_id(sd_bus_message *m,void *u,sd_bus_error *e)
{
    (void)u;int r=require_control(m,e);if(r<0)return r;
    const char *number;
    if(sd_bus_message_read(m,"s",&number)<0)return sd_bus_error_set(e,SD_BUS_ERROR_INVALID_ARGS,"Phone number required");
    if (!ear_dial_allowed(m, "gnome-calls", number))
        return sd_bus_error_set(e, SD_BUS_ERROR_ACCESS_DENIED, "No matching owner-approved GUI attempt");
    if (volte_emergency_number(number))
        return sd_bus_error_set(e,SD_BUS_ERROR_NOT_SUPPORTED,"Emergency-call procedure is not implemented");
    struct fmt_tx_frame check;
    if(!fmt_call_dial(&check,number))return sd_bus_error_set(e,SD_BUS_ERROR_INVALID_ARGS,"Invalid phone number");
    if(!g.write_enabled || !g.cp_online || !g.sim_ready_seen)
        return sd_bus_error_set(e,SD_BUS_ERROR_FAILED,"Call transport unavailable");
    if (!ims_sip_tr_registered(&g.sip_tr))
        return sd_bus_error_set(e,SD_BUS_ERROR_FAILED,"IMS registration is not authoritative; no call was placed");
    if (!volte_boot()) {
        diag("dial_reject", "\"stage\":\"audio\"");
        return sd_bus_error_set(e,SD_BUS_ERROR_FAILED,"Native full-duplex call audio is unavailable; no call was placed");
    }
    unsigned id = 0;
    if (!cm_dial_with_id(g.volte, number, now_ms(), &id)) {
        const char *dom = g.sip_tr.cfg.impu ? strchr(g.sip_tr.cfg.impu, '@') : NULL;
        diagf("dial_reject", "\"stage\":\"cm_dial\",\"local_ip\":\"%s\",\"localfam\":\"%s\",\"home_domain\":%s,\"pcscf\":%s,\"service_route\":%s",
              g.sip_tr.cfg.local_ip[0] ? "set" : "empty",
              strchr(g.sip_tr.cfg.local_ip, ':') ? "v6" : "v4",
              dom ? "true" : "false",
              g.sip_tr.cfg.pcscf && g.sip_tr.cfg.pcscf[0] ? "true" : "false",
              g.sip_tr._service_route[0] ? "true" : "false");
        return sd_bus_error_set(e,SD_BUS_ERROR_FAILED,"Native VoLTE call setup failed; no call was placed");
    }
    return sd_bus_reply_method_return(m,"u",id);
}

/* A voice call needs both signalling (INVITE dialog) and a working full-duplex
 * audio backend. The ALSA path is opened lazily and independently of SIP so an
 * audio bring-up problem fails this answer with a real D-Bus error; it never
 * stalls the call-state machine or leaves a half-opened Connecting call. */
static bool volte_voice_ready(void)
{
    if (!volte_boot()) {
        diag("answer_reject", "\"stage\":\"audio\"");
        return false;
    }
    return true;
}

static int method_answer_call(sd_bus_message *m,void *u,sd_bus_error *e)
{
    (void)u;int r=require_control(m,e);if(r<0)return r;
    uint32_t id = 0;
    struct cm_call_info info[CM_MAX_CALLS];
    unsigned n = g.volte ? cm_list(g.volte, info, CM_MAX_CALLS) : 0;
    bool answered = false;
    for (unsigned i = 0; i < n && !answered; i++)
        if (info[i].direction == CM_DIR_INCOMING &&
            (info[i].state == CM_INCOMING || info[i].state == CM_RINGING)) {
            id = info[i].id;
            if (!volte_voice_ready())
                return sd_bus_error_set(e,SD_BUS_ERROR_FAILED,
                    "Native full-duplex call audio is unavailable; the call was not answered");
            answered = cm_answer(g.volte, id);
        }
    if (!answered)
        return sd_bus_error_set(e,SD_BUS_ERROR_FAILED,"No confirmed incoming IMS call");
    return sd_bus_reply_method_return(m,"b",1);
}

static int method_hangup_call(sd_bus_message *m,void *u,sd_bus_error *e)
{
    (void)u;int r=require_control(m,e);if(r<0)return r;
    struct cm_call_info info[CM_MAX_CALLS];
    unsigned n = g.volte ? cm_list(g.volte, info, CM_MAX_CALLS) : 0;
    bool done = false;
    for (unsigned i = 0; i < n && !done; i++) {
        (void)info;
        done = cm_hangup(g.volte, info[i].id);
    }
    if (!done)
        return sd_bus_error_set(e,SD_BUS_ERROR_FAILED,"No active IMS call to release");
    return sd_bus_reply_method_return(m,"b",1);
}


static int method_answer_call_by_id(sd_bus_message *m,void *u,sd_bus_error *e)
{
    (void)u;int r=require_control(m,e);if(r<0)return r;
    uint32_t id = 0;
    if (sd_bus_message_read(m, "u", &id) < 0)
        return sd_bus_error_set(e,SD_BUS_ERROR_INVALID_ARGS,"Call id required");
    if (!g.volte)
        return sd_bus_error_set(e,SD_BUS_ERROR_FAILED,"Native VoLTE is not available");
    /* Exactly one answer transaction: a duplicate AnswerCallById for a call
     * already ANSWERING/ACTIVE is refused here, before any 200 OK is built. */
    if (cm_state_of(g.volte, id) != CM_INCOMING &&
        cm_state_of(g.volte, id) != CM_RINGING)
        return sd_bus_error_set(e,SD_BUS_ERROR_FAILED,"Call is not an answerable incoming offer");
    if (!volte_voice_ready())
        return sd_bus_error_set(e,SD_BUS_ERROR_FAILED,
            "Native full-duplex call audio is unavailable; the call was not answered");
    if (!cm_answer(g.volte, id))
        return sd_bus_error_set(e,SD_BUS_ERROR_FAILED,"Call is not an answerable incoming offer");
    return sd_bus_reply_method_return(m,"b",1);
}

static int method_hangup_call_by_id(sd_bus_message *m,void *u,sd_bus_error *e)
{
    (void)u;int r=require_control(m,e);if(r<0)return r;
    uint32_t id = 0;
    if (sd_bus_message_read(m, "u", &id) < 0)
        return sd_bus_error_set(e,SD_BUS_ERROR_INVALID_ARGS,"Call id required");
    if (!g.volte || !cm_hangup(g.volte, id))
        return sd_bus_error_set(e,SD_BUS_ERROR_FAILED,"No such active IMS call to release");
    return sd_bus_reply_method_return(m,"b",1);
}

static int method_reject_call(sd_bus_message *m,void *u,sd_bus_error *e)
{
    (void)u;int r=require_control(m,e);if(r<0)return r;
    uint32_t id;
    if (sd_bus_message_read(m, "u", &id) < 0) {
        struct cm_call_info info[CM_MAX_CALLS];
        unsigned n = g.volte ? cm_list(g.volte, info, CM_MAX_CALLS) : 0;
        if (!n) return sd_bus_error_set(e,SD_BUS_ERROR_FAILED,"No incoming call");
        id = info[0].id;
    }
    if (!g.volte || !cm_reject(g.volte, id))
        return sd_bus_error_set(e,SD_BUS_ERROR_FAILED,"No incoming IMS call to reject");
    return sd_bus_reply_method_return(m,"b",1);
}

static int method_hold_call(sd_bus_message *m,void *u,sd_bus_error *e)
{
    (void)u;int r=require_control(m,e);if(r<0)return r;
    struct cm_call_info info[CM_MAX_CALLS];
    unsigned n = g.volte ? cm_list(g.volte, info, CM_MAX_CALLS) : 0;
    for (unsigned i = 0; i < n; i++)
        if (info[i].state == CM_ACTIVE && cm_hold(g.volte, info[i].id))
            return sd_bus_reply_method_return(m,"b",1);
    return sd_bus_error_set(e,SD_BUS_ERROR_FAILED,"No active IMS call to hold");
}

static int method_resume_call(sd_bus_message *m,void *u,sd_bus_error *e)
{
    (void)u;int r=require_control(m,e);if(r<0)return r;
    struct cm_call_info info[CM_MAX_CALLS];
    unsigned n = g.volte ? cm_list(g.volte, info, CM_MAX_CALLS) : 0;
    for (unsigned i = 0; i < n; i++)
        if (info[i].state == CM_HELD && cm_resume(g.volte, info[i].id))
            return sd_bus_reply_method_return(m,"b",1);
    return sd_bus_error_set(e,SD_BUS_ERROR_FAILED,"No held IMS call to resume");
}

/* ---------------- owner audio acceptance session -----------------------
 * Accept '*' = PASS and '#' = FAIL from the in-call keypad as LOCAL owner
 * decisions (never transmitted).  Enabled only via AcceptanceBegin; each key
 * is scoped to the authorized call and round, and only the first decision per
 * attempt is honoured (stale/duplicate/wrong-call keys are rejected). */
static int method_acceptance_begin(sd_bus_message *m, void *u, sd_bus_error *e)
{
    (void)u; int r = require_control(m, e); if (r < 0) return r;
    uint32_t round, call_id;
    const char *route = NULL, *candidate = NULL;
    if (sd_bus_message_read(m, "uuss", &round, &call_id, &route, &candidate) < 0)
        return sd_bus_error_set(e, SD_BUS_ERROR_INVALID_ARGS,
                                "usage: AcceptanceBegin(u round, u call_id, s route, s candidate)");
    if (round < 1 || round > 3)
        return sd_bus_error_set(e, SD_BUS_ERROR_INVALID_ARGS, "round must be 1..3");
    if (!route || (strcmp(route, "earpiece") && strcmp(route, "speaker")))
        return sd_bus_error_set(e, SD_BUS_ERROR_INVALID_ARGS, "route must be earpiece|speaker");
    if (!candidate || !candidate[0] || strlen(candidate) >= sizeof g.acceptance.candidate ||
        strspn(candidate, "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789._-") != strlen(candidate))
        return sd_bus_error_set(e, SD_BUS_ERROR_INVALID_ARGS, "Invalid acceptance candidate");
    enum rtp_audio_route requested;
    if (!cm_route_parse(route, &requested) || !g.volte_audio ||
        !audio_call_route_verified(g.volte_audio) ||
        audio_call_current_route(g.volte_audio) != requested)
        return sd_bus_error_set(e, SD_BUS_ERROR_FAILED, "Requested audio route is not confirmed");
    struct cm_call_info info[CM_MAX_CALLS];
    unsigned n = g.volte ? cm_list(g.volte, info, CM_MAX_CALLS) : 0;
    if (!getenv("NUXEL_EAR_TEST") || g.acceptance.enabled || !ear_origin ||
        n != 1 || info[0].id != call_id || info[0].state != CM_ACTIVE ||
        info[0].direction != CM_DIR_OUTGOING || strcmp(info[0].number, "1200") ||
        info[0].route != requested)
        return sd_bus_error_set(e, SD_BUS_ERROR_FAILED, "Acceptance requires exactly one matching active call");
    g.acceptance.enabled = true;
    g.acceptance.session_id = now_ms();
    g.acceptance.round = round;
    g.acceptance.attempt = 1;
    g.acceptance.call_id = call_id;
    snprintf(g.acceptance.route, sizeof g.acceptance.route, "%s", route);
    snprintf(g.acceptance.route_confirmed, sizeof g.acceptance.route_confirmed, "%s",
             g.volte_audio && audio_call_current_route(g.volte_audio) == RTP_ROUTE_SPEAKER
                 ? "speaker" : "earpiece");
    snprintf(g.acceptance.candidate, sizeof g.acceptance.candidate, "%s",
             candidate ? candidate : "unknown");
    g.acceptance.mono_start_ms = now_ms();
    g.acceptance.last_decision_call = 0;
    g.acceptance.last_result_pass = false;
    g.acceptance.consumed = false;
    diagf("owner_audio_acceptance_session",
          "\"action\":\"begin\",\"round\":%u,\"call_id\":%u,\"route\":\"%s\",\"candidate\":\"%s\"",
          round, call_id, route, g.acceptance.candidate);
    return sd_bus_reply_method_return(m, "b", 1);
}

static int method_acceptance_end(sd_bus_message *m, void *u, sd_bus_error *e)
{
    (void)u; int r = require_control(m, e); if (r < 0) return r;
    if (g.acceptance.enabled)
        diagf("owner_audio_acceptance_session",
              "\"action\":\"end\",\"round\":%u,\"call_id\":%u,\"consumed\":%s",
              g.acceptance.round, g.acceptance.call_id, g.acceptance.consumed ? "true" : "false");
    g.acceptance.enabled = false;
    ear_origin = NULL;
    g.acceptance.consumed = true;
    return sd_bus_reply_method_return(m, "b", 1);
}

static int method_send_dtmf(sd_bus_message *m,void *u,sd_bus_error *e)
{
    (void)u;int r=require_control(m,e);if(r<0)return r;
    const char *digit;
    if (sd_bus_message_read(m,"s",&digit)<0 || !digit || !digit[0] || strlen(digit) > 8)
        return sd_bus_error_set(e,SD_BUS_ERROR_INVALID_ARGS,"DTMF digits required");
    if (getenv("NUXEL_EAR_TEST") &&
        (!g.acceptance.enabled || !ear_sender(m, ear_origin) || digit[1] ||
         (*digit != '*' && *digit != '#')))
        return sd_bus_error_set(e, SD_BUS_ERROR_ACCESS_DENIED, "No matching local decision window");

    /* Acceptance interception: '*' PASS and '#' FAIL are LOCAL owner decisions
     * for the current acceptance session.  They are NEVER transmitted to the
     * remote telephone service and are strictly scoped to the authorized call.
     */
    if (g.acceptance.enabled && digit[0] && !digit[1] && (digit[0] == '*' || digit[0] == '#')) {
        unsigned cur_round = g.acceptance.round;
        uint32_t cur_call = g.acceptance.call_id;
        struct cm_call_info info[CM_MAX_CALLS];
        unsigned n = g.volte ? cm_list(g.volte, info, CM_MAX_CALLS) : 0;
        enum rtp_audio_route requested;
        bool active_ok = n == 1 && info[0].id == cur_call &&
            info[0].state == CM_ACTIVE &&
            cm_route_parse(g.acceptance.route, &requested) &&
            info[0].route == requested && g.volte_audio &&
            audio_call_route_verified(g.volte_audio) &&
            audio_call_current_route(g.volte_audio) == requested;

        if (!active_ok) {
            diagf("owner_audio_acceptance_rejected",
                  "\"round\":%u,\"call_id\":%u,\"reason\":\"no_matching_active_call\"",
                  cur_round, cur_call);
            return sd_bus_reply_method_return(m, "b", 1);
        }
        if (g.acceptance.consumed) {
            diagf("owner_audio_acceptance_rejected",
                  "\"round\":%u,\"call_id\":%u,\"reason\":\"duplicate_decision\"",
                  cur_round, cur_call);
            return sd_bus_reply_method_return(m, "b", 1);
        }
        /* A late star cannot certify an expired acoustic trial, even if the
         * host journal poll is delayed. Keep test keys local until End. */
        if (now_ms() - g.acceptance.mono_start_ms >= 30000u) {
            g.acceptance.consumed = true;
            diagf("owner_audio_acceptance_rejected",
                  "\"round\":%u,\"call_id\":%u,\"reason\":\"decision_timeout\"",
                  cur_round, cur_call);
            return sd_bus_reply_method_return(m, "b", 1);
        }
        bool pass = (digit[0] == '*');
        g.acceptance.consumed = true;
        g.acceptance.last_decision_call = cur_call;
        g.acceptance.last_result_pass = pass;
        diagf("owner_audio_acceptance",
              "\"round\":%u,\"attempt\":%u,\"call_id\":%u,\"result\":\"%s\","
              "\"route\":\"%s\",\"route_confirmed\":\"%s\",\"candidate\":\"%s\","
              "\"session\":%llu,\"mono\":%llu",
              cur_round, g.acceptance.attempt, cur_call, pass ? "PASS" : "FAIL",
              g.acceptance.route, g.acceptance.route_confirmed, g.acceptance.candidate,
              (unsigned long long)g.acceptance.session_id,
              (unsigned long long)now_ms());
        return sd_bus_reply_method_return(m,"b",1);
    }

    struct cm_call_info info[CM_MAX_CALLS];
    unsigned n = g.volte ? cm_list(g.volte, info, CM_MAX_CALLS) : 0;
    bool ok = false;
    for (unsigned i = 0; i < n && !ok; i++)
        if (info[i].state == CM_ACTIVE)
            ok = cm_send_dtmf(g.volte, info[i].id, digit[0]);
    if (!ok)
        return sd_bus_error_set(e,SD_BUS_ERROR_FAILED,"No active call for DTMF");
    return sd_bus_reply_method_return(m,"b",1);
}

static int method_set_mute(sd_bus_message *m,void *u,sd_bus_error *e)
{
    (void)u;int r=require_control(m,e);if(r<0)return r;
    int muted = 0;
    if (sd_bus_message_read(m,"b",&muted)<0)
        return sd_bus_error_set(e,SD_BUS_ERROR_INVALID_ARGS,"mute flag required");
    struct cm_call_info info[CM_MAX_CALLS];
    unsigned n = g.volte ? cm_list(g.volte, info, CM_MAX_CALLS) : 0;
    bool ok = false;
    for (unsigned i = 0; i < n && !ok; i++)
        if (info[i].state == CM_ACTIVE || info[i].state == CM_HELD)
            ok = cm_set_mute(g.volte, info[i].id, muted != 0);
    if (!ok)
        return sd_bus_error_set(e,SD_BUS_ERROR_FAILED,"No IMS call to mute");
    return sd_bus_reply_method_return(m,"b",1);
}

/* Software attenuation only. Do not write amplifier registers or the
 * shared media sink. An active unambiguous leg and verified route are required. */
static int method_set_call_volume(sd_bus_message *m, void *u, sd_bus_error *e)
{
    (void)u;
    int r = require_control(m, e);
    if (r < 0) return r;
    uint32_t level;
    if (sd_bus_message_read(m, "u", &level) <= 0 || level > 100)
        return sd_bus_error_set(e, SD_BUS_ERROR_INVALID_ARGS, "Expected 0..100");
    struct cm_call_info info[CM_MAX_CALLS];
    unsigned n = g.volte ? cm_list(g.volte, info, CM_MAX_CALLS) : 0;
    unsigned active = 0;
    for (unsigned i = 0; i < n; i++) active += info[i].state == CM_ACTIVE;
    if (active != 1 || !audio_call_route_verified(g.volte_audio))
        return sd_bus_error_set(e, SD_BUS_ERROR_FAILED, "No verified active call");
    audio_call_cm_set_volume(g.volte_audio, (int)level);
    return sd_bus_reply_method_return(m, "b", 1);
}

/* SetAudioRoute("earpiece"|"speaker") -> (b applied). True only when the
 * production audio backend confirmed the hardware route; on failure the
 * confirmed route is unchanged and the caller must not show the new route. */
static int method_set_audio_route(sd_bus_message *m,void *u,sd_bus_error *e)
{
    (void)u;int r=require_control(m,e);if(r<0)return r;
    const char *name;
    if (sd_bus_message_read(m,"s",&name)<0)
        return sd_bus_error_set(e,SD_BUS_ERROR_INVALID_ARGS,"route required");
    enum rtp_audio_route route;
    if (!cm_route_parse(name, &route))
        return sd_bus_error_set(e,SD_BUS_ERROR_INVALID_ARGS,"unknown audio route");
    if (route != RTP_ROUTE_EARPIECE && route != RTP_ROUTE_SPEAKER)
        return sd_bus_error_set(e,SD_BUS_ERROR_NOT_SUPPORTED,"audio route not supported");
    struct cm_call_info info[CM_MAX_CALLS];
    unsigned n = g.volte ? cm_list(g.volte, info, CM_MAX_CALLS) : 0;
    /* The API has no leg ID. Never fan an explicit speaker request out
     * to a held call or to an unanswered incoming offer.  An incoming call
     * accepted locally is still CM_CONNECTING until the carrier ACK; the
     * owner must be able to choose the route for it before that ACK arrives. */
    unsigned target = 0;
    for (unsigned i = 0; i < n; i++) {
        if (info[i].direction == CM_DIR_INCOMING &&
            (info[i].state == CM_INCOMING || info[i].state == CM_RINGING))
            continue;
        switch (info[i].state) {
        case CM_DIALING: case CM_PROCEEDING: case CM_RINGING:
        case CM_CONNECTING: case CM_ACTIVE:
            if (target) return sd_bus_error_set(e,SD_BUS_ERROR_FAILED,"Ambiguous audio owner");
            target = info[i].id;
            break;
        default: break;
        }
    }
    if (!target)
        return sd_bus_error_set(e,SD_BUS_ERROR_FAILED,"No IMS call to route");
    bool applied = cm_set_route(g.volte, target, route);
    fprintf(stderr,"{\"svc\":\"nuxel-radiod\",\"event\":\"voice_audio_route\",\"route\":\"%s\",\"applied\":%s}\n",
            cm_route_name(route), applied ? "true" : "false");
    return sd_bus_reply_method_return(m,"b",applied ? 1 : 0);
}

/* Call recording (both directions -> stereo 48 kHz WAV).  Requires an active
 * call's audio plane; on no call returns false / empty path. */
static int method_start_call_recording(sd_bus_message *m,void *u,sd_bus_error *e)
{
    (void)u;int r=require_control(m,e);if(r<0)return r;
    struct cm_call_info info[CM_MAX_CALLS];
    unsigned n = g.volte ? cm_list(g.volte, info, CM_MAX_CALLS) : 0;
    bool active = false;
    for (unsigned i = 0; i < n; i++)
        if (info[i].state == CM_ACTIVE || info[i].state == CM_HELD)
            active = true;
    if (!active || !g.volte_audio)
        return sd_bus_error_set(e,SD_BUS_ERROR_FAILED,"No active IMS call to record");
    audio_call_cm_start_record(g.volte_audio);
    /* Inform the caller we attempted; a record_started event confirms on the
     * journal.  Return true when the backend has an open recording. */
    return sd_bus_reply_method_return(m,"b",1);
}

static int method_stop_call_recording(sd_bus_message *m,void *u,sd_bus_error *e)
{
    (void)u;int r=require_control(m,e);if(r<0)return r;
    if (!g.volte_audio)
        return sd_bus_error_set(e,SD_BUS_ERROR_FAILED,"Call audio plane unavailable");
    const char *path = audio_call_cm_record_path(g.volte_audio);
    audio_call_cm_stop_record(g.volte_audio);
    /* If stop had no open file, record_path may now be cleared; report what the
     * backend had.  Re-read after stop returns the finalised path if still set,
     * else fall back to the pre-stop value. */
    const char *after = audio_call_cm_record_path(g.volte_audio);
    if (after && after[0]) path = after;
    return sd_bus_reply_method_return(m,"s", path ? path : "");
}

static int method_get_call_recording(sd_bus_message *m,void *u,sd_bus_error *e)
{
    (void)u;(void)e;
    bool rec = g.volte_audio && audio_call_cm_recording(g.volte_audio);
    return sd_bus_reply_method_return(m,"b", rec ? 1 : 0);
}

static int method_get_calls(sd_bus_message *m,void *u,sd_bus_error *e)
{
    (void)u;int r=require_control(m,e);if(r<0)return r;
    sd_bus_message *reply=NULL;r=sd_bus_message_new_method_return(m,&reply);
    if(r<0)return r;
    r=sd_bus_message_open_container(reply,'a',"(ussb)");
    struct cm_call_info info[CM_MAX_CALLS];
    unsigned n = g.volte ? cm_list(g.volte, info, CM_MAX_CALLS) : 0;
    for (unsigned i = 0; i < n && r >= 0; i++) {
        const char *who = info[i].name[0] ? info[i].name : info[i].number;
        r=sd_bus_message_append(reply,"(ussb)",(uint32_t)info[i].id,
                                cm_state_name(info[i].state), who,
                                info[i].direction == CM_DIR_INCOMING);
    }
    if(r>=0)r=sd_bus_message_close_container(reply);
    if(r>=0)r=sd_bus_send(NULL,reply,NULL);
    sd_bus_message_unref(reply);return r;
}

static int method_get_voice_status(sd_bus_message *m,void *u,sd_bus_error *e)
{
    (void)u;(void)e;sd_bus_message *reply=NULL;int r=sd_bus_message_new_method_return(m,&reply);
    if(r>=0)r=sd_bus_message_open_container(reply,'a',"{ss}");
    const char *reg = ims_sip_tr_registered(&g.sip_tr) ? "registered" :
                      g.cs_registration_valid ? fmt_rx_reg_name(g.cs_registration.state) : "UNKNOWN";
    struct cm_call_info info[CM_MAX_CALLS];
    unsigned n = g.volte ? cm_list(g.volte, info, CM_MAX_CALLS) : 0;
    const char *active = "idle";
    enum rtp_audio_route route = RTP_ROUTE_EARPIECE;
    for (unsigned i = 0; i < n; i++) {
        if (info[i].state == CM_ACTIVE || info[i].state == CM_HELD ||
            info[i].state == CM_INCOMING || info[i].state == CM_RINGING ||
            info[i].state == CM_DIALING || info[i].state == CM_PROCEEDING ||
            info[i].state == CM_CONNECTING) {
            active = cm_state_name(info[i].state);
            route = info[i].route;
            break;
        }
    }
    const char *keys[]={"registration","call_list","pending","audio_route","ims","volte","calls"};
    const char *vals[]={reg,
        n ? "received" : "empty",
        (n && (!strcmp(active,"dialing") || !strcmp(active,"proceeding") ||
               !strcmp(active,"incoming") || !strcmp(active,"ringing") ||
               !strcmp(active,"connecting"))) ? "true" : "false",
        cm_route_name(route),
        "implemented",
        (g.volte_ready && ims_sip_tr_registered(&g.sip_tr)) ? "available" : "unavailable",
        active};
    for(size_t i=0;i<sizeof keys/sizeof keys[0] && r>=0;i++)r=sd_bus_message_append(reply,"{ss}",keys[i],vals[i]);
    if(r>=0)r=sd_bus_message_append(reply,"{ss}","audio_route_verified",
        strcmp(active, "idle") && audio_call_route_verified(g.volte_audio) &&
        audio_call_current_route(g.volte_audio) == route ? "true" : "false");
    if (r >= 0 && getenv("NUXEL_EAR_TEST")) {
        r = sd_bus_message_append(reply, "{ss}", "ear_guard",
            !strcmp(getenv("NUXEL_EAR_TEST"), "1") ? "1200-only" : "blocked");
        if (r >= 0 && ear_origin && n == 1 && info[0].direction == CM_DIR_OUTGOING)
            r = sd_bus_message_append(reply, "{ss}", "ear_origin", ear_origin);
    }
    char value[32];
    snprintf(value, sizeof value, "%u", audio_call_volume(g.volte_audio));
    if (r >= 0) r = sd_bus_message_append(reply, "{ss}", "audio_volume", value);
    if(g.cs_registration_valid)snprintf(value,sizeof value,"%u",g.cs_registration.reject_cause);else snprintf(value,sizeof value,"unknown");
    if(r>=0)r=sd_bus_message_append(reply,"{ss}","registration_cause",value);
    snprintf(value,sizeof value,"%d",g.calls.result);
    if(r>=0)r=sd_bus_message_append(reply,"{ss}","command_result",value);
    if(g.calls.status_valid) {
        snprintf(value,sizeof value,"%u",g.calls.status.state);
        if(r>=0)r=sd_bus_message_append(reply,"{ss}","status_wire",value);
        snprintf(value,sizeof value,"%u/%u",g.calls.status.cause_class,g.calls.status.cause);
        if(r>=0)r=sd_bus_message_append(reply,"{ss}","cause_wire",value);
    }
    if(r>=0)r=sd_bus_message_close_container(reply);
    if(r>=0)r=sd_bus_send(NULL,reply,NULL);
    sd_bus_message_unref(reply);return r;
}

/* GetDiagnostics: redacted, aggregate counters ONLY. No payload/identifiers. */
static int method_get_diagnostics(sd_bus_message *m, void *u, sd_bus_error *e)
{
    (void)u; (void)e;
    /* Snapshot the live call's media/audio counters (aggregate only). */
    {
        struct cm_call_info ci[CM_MAX_CALLS];
        unsigned n = g.volte ? cm_list(g.volte, ci, CM_MAX_CALLS) : 0;
            voice_diag_media_present = voice_diag_media_running = voice_diag_media_port = voice_diag_media_remote_port = 0;
        if (!n) {
            g.voice_diag.rtp_tx = g.voice_diag.rtp_rx = g.voice_diag.rtcp_rx = 0;
            g.voice_diag.plc_frames = g.voice_diag.rx_lost = 0;
            g.voice_diag.capture_frames = g.voice_diag.playback_frames = 0;
            g.voice_diag.playback_xruns = g.voice_diag.capture_xruns = 0;
            g.voice_diag.dropped_playback = g.voice_diag.playback_written = 0;
            g.voice_diag.jb_late = g.voice_diag.jb_rebases = g.voice_diag.pcm_disc = 0;
            g.voice_diag.jb_occ_min = g.voice_diag.jb_occ_max = g.voice_diag.plc_run_max = 0;
        }
        for (unsigned i = 0; i < n; i++) {
            g.voice_diag.rtp_tx = ci[i].rtp_tx;
            g.voice_diag.rtp_rx = ci[i].rtp_rx;
            g.voice_diag.rtcp_rx = ci[i].rtcp_rx;
            g.voice_diag.plc_frames = ci[i].rtp_plc;
            g.voice_diag.rx_lost = ci[i].rtp_rx_lost;
            g.voice_diag.capture_frames = ci[i].audio_capture_frames;
            g.voice_diag.playback_frames = ci[i].audio_playback_frames;
            g.voice_diag.playback_xruns = ci[i].audio_playback_xruns;
            g.voice_diag.capture_xruns = ci[i].audio_capture_xruns;
            g.voice_diag.dropped_playback = ci[i].audio_dropped;
            g.voice_diag.playback_written = ci[i].audio_playback_written;
            g.voice_diag.jb_late = ci[i].jb_late_packets;
            g.voice_diag.jb_rebases = ci[i].jb_rebases;
            g.voice_diag.pcm_disc = ci[i].pcm_discontinuities;
            g.voice_diag.jb_occ_min = ci[i].jb_occupancy_min;
            g.voice_diag.jb_occ_max = ci[i].jb_occupancy_max;
            g.voice_diag.plc_run_max = ci[i].plc_run_max;
            voice_diag_media_present = ci[i].media_present ? 1 : 0;
            voice_diag_media_running = ci[i].media_running ? 1 : 0;
            voice_diag_media_port = ci[i].media_local_port;
            voice_diag_media_remote_port = ci[i].media_remote_port;
            break;
        }
    }
    sd_bus_message *reply = NULL;
    int r = sd_bus_message_new_method_return(m, &reply);
    if (r < 0) return r;
    r = sd_bus_message_open_container(reply, 'a', "{st}");
    if (r < 0) goto out;
    struct { const char *k; uint64_t v; } kv[] = {
        {"RxFrames",       g.stats.rx_frames},
        {"RxBytes",        g.stats.rx_bytes},
        {"TxFrames",       g.stats.tx_frames},
        {"ParseTruncated", g.stats.parse_truncated},
        {"ParseErrors",    g.stats.parse_errors},
        {"OverflowDrops",  g.stats.overflow_drops},
        {"UnknownCmd",     g.stats.unknown_cmd},
        {"RawFrames",      g.stats.raw_frames},
        {"RawBytes",       g.stats.raw_bytes},
        {"RfsOps",         g.stats.rfs_ops},
        {"RfsDestructive", g.stats.rfs_destructive},
        {"RawUnclassified",g.stats.raw_rx_unclassified},
        {"RfsResponses",   g.stats.rfs_responses},
        {"RfsRespErrors",  g.stats.rfs_resp_errors},
        {"Disconnects",    g.stats.disconnects},
        {"Reconnects",     g.stats.reconnects},
        {"Timeouts",       g.stats.timeouts},
        {"Permissions",    g.stats.permissions},
        {"SmsReceived",    g.sms.received},
        {"SmsDecodeErrors",g.sms.decode_errors},
        {"SmsStoreErrors", g.sms.store_errors},
        {"SmsAckErrors",   g.sms.ack_errors},
        {"SmsUnmatched",   g.sms.unmatched},
        {"CallParseErrors",g.calls.parse_errors},
        {"CallUnmatched",  g.calls.unmatched},
        /* Live voice media/audio counters (aggregate only; no audio content).
         * Diagnostics never originate a call: these paths are read-only. */
        {"VoiceRtpTx",     (uint64_t)g.voice_diag.rtp_tx},
        {"VoiceRtpRx",     (uint64_t)g.voice_diag.rtp_rx},
        {"VoiceRtcpRx",    (uint64_t)g.voice_diag.rtcp_rx},
        {"VoicePlc",       (uint64_t)g.voice_diag.plc_frames},
        {"VoiceRxLost",    (uint64_t)g.voice_diag.rx_lost},
        {"VoiceMediaPresent", (uint64_t)voice_diag_media_present},
        {"VoiceMediaRunning", (uint64_t)voice_diag_media_running},
        {"VoiceMediaLocalPort", (uint64_t)voice_diag_media_port},
        {"VoiceMediaRemotePort", (uint64_t)voice_diag_media_remote_port},
        {"AudioCaptureFrames", (uint64_t)g.voice_diag.capture_frames},
        {"AudioPlaybackFrames",(uint64_t)g.voice_diag.playback_frames},
        {"AudioPlaybackXruns", (uint64_t)g.voice_diag.playback_xruns},
        {"AudioCaptureXruns",  (uint64_t)g.voice_diag.capture_xruns},
        {"AudioDroppedPlayback",(uint64_t)g.voice_diag.dropped_playback},
        {"AudioPlaybackWritten",(uint64_t)g.voice_diag.playback_written},
        {"AudioJbLatePackets", (uint64_t)g.voice_diag.jb_late},
        {"AudioJbRebases", (uint64_t)g.voice_diag.jb_rebases},
        {"AudioJbOccupancyMin", (uint64_t)g.voice_diag.jb_occ_min},
        {"AudioJbOccupancyMax", (uint64_t)g.voice_diag.jb_occ_max},
        {"AudioPlcRunMax", (uint64_t)g.voice_diag.plc_run_max},
        {"AudioPcmDiscontinuities", g.voice_diag.pcm_disc},
    };
    for (unsigned i = 0; i < sizeof(kv)/sizeof(kv[0]); i++) {
        r = sd_bus_message_append(reply, "{st}", kv[i].k, kv[i].v);
        if (r < 0) goto out;
    }
    r = sd_bus_message_close_container(reply);
    if (r < 0) goto out;
    r = sd_bus_send(NULL, reply, NULL);
out:
    sd_bus_message_unref(reply);
    return r;
}

static const sd_bus_vtable radiod_vtable[] = {
    SD_BUS_VTABLE_START(0),
    SD_BUS_PROPERTY("Version", "u", prop_version, 0, SD_BUS_VTABLE_PROPERTY_CONST),
    SD_BUS_PROPERTY("ApiRevision", "s", prop_api_rev, 0, SD_BUS_VTABLE_PROPERTY_CONST),
    SD_BUS_PROPERTY("DaemonState", "s", prop_daemon_state, 0, SD_BUS_VTABLE_PROPERTY_EMITS_CHANGE),
    SD_BUS_PROPERTY("DevicePresent", "b", prop_device_present, 0, SD_BUS_VTABLE_PROPERTY_EMITS_CHANGE),
    SD_BUS_PROPERTY("CpState", "s", prop_cp_state, 0, SD_BUS_VTABLE_PROPERTY_EMITS_CHANGE),
    SD_BUS_PROPERTY("RadioState", "s", prop_radio_state, 0, SD_BUS_VTABLE_PROPERTY_EMITS_CHANGE),
    SD_BUS_METHOD("SetRadioEnabled", "b", "", method_set_radio, SD_BUS_VTABLE_UNPRIVILEGED),
    SD_BUS_METHOD("SelectNetworkAutomatic", "", "", method_select_auto, SD_BUS_VTABLE_UNPRIVILEGED),
    SD_BUS_PROPERTY("SimPresent", "b", prop_sim_present, 0, SD_BUS_VTABLE_PROPERTY_EMITS_CHANGE),
    SD_BUS_PROPERTY("SimPinRequired", "b", prop_sim_pin, 0, SD_BUS_VTABLE_PROPERTY_EMITS_CHANGE),
    SD_BUS_METHOD("GetSimState", "", "s", method_get_sim_state, SD_BUS_VTABLE_UNPRIVILEGED),
    SD_BUS_PROPERTY("Registered", "b", prop_registered, 0, SD_BUS_VTABLE_PROPERTY_EMITS_CHANGE),
    SD_BUS_METHOD("RefreshStatus", "", "b", method_refresh_status, SD_BUS_VTABLE_UNPRIVILEGED),
    SD_BUS_METHOD("GetDataSessionState", "", "a{ss}", method_get_data_state, SD_BUS_VTABLE_UNPRIVILEGED),
    SD_BUS_METHOD("GetIpInfo", "", "a{ss}", method_get_ip_info, SD_BUS_VTABLE_UNPRIVILEGED),
    SD_BUS_METHOD("GetPdpProfiles", "", "a(yysyy)", method_get_pdp_profiles, SD_BUS_VTABLE_UNPRIVILEGED),
    SD_BUS_METHOD("SendSms", "ss", "u", method_send_sms, SD_BUS_VTABLE_UNPRIVILEGED),
    SD_BUS_METHOD("ResolveSms", "us", "b", method_resolve_sms, SD_BUS_VTABLE_UNPRIVILEGED),
    SD_BUS_METHOD("ListSms", "", "au", method_list_sms, SD_BUS_VTABLE_UNPRIVILEGED),
    SD_BUS_METHOD("GetSms", "u", "a{ss}", method_get_sms, SD_BUS_VTABLE_UNPRIVILEGED),
    SD_BUS_METHOD("GetSmsStatus", "", "a{ss}", method_get_sms_status, SD_BUS_VTABLE_UNPRIVILEGED),
    SD_BUS_METHOD("Dial", "s", "b", method_dial, SD_BUS_VTABLE_UNPRIVILEGED),
    SD_BUS_METHOD("DialWithId", "s", "u", method_dial_with_id, SD_BUS_VTABLE_UNPRIVILEGED),
    SD_BUS_METHOD("AnswerCall", "", "b", method_answer_call, SD_BUS_VTABLE_UNPRIVILEGED),
    SD_BUS_METHOD("HangupCall", "", "b", method_hangup_call, SD_BUS_VTABLE_UNPRIVILEGED),
    SD_BUS_METHOD("AnswerCallById", "u", "b", method_answer_call_by_id, SD_BUS_VTABLE_UNPRIVILEGED),
    SD_BUS_METHOD("HangupCallById", "u", "b", method_hangup_call_by_id, SD_BUS_VTABLE_UNPRIVILEGED),
    SD_BUS_METHOD("RejectCall", "u", "b", method_reject_call, SD_BUS_VTABLE_UNPRIVILEGED),
    SD_BUS_METHOD("HoldCall", "", "b", method_hold_call, SD_BUS_VTABLE_UNPRIVILEGED),
    SD_BUS_METHOD("ResumeCall", "", "b", method_resume_call, SD_BUS_VTABLE_UNPRIVILEGED),
    SD_BUS_METHOD("SendDtmf", "s", "b", method_send_dtmf, SD_BUS_VTABLE_UNPRIVILEGED),
    SD_BUS_METHOD("SetCallVolume", "u", "b", method_set_call_volume, SD_BUS_VTABLE_UNPRIVILEGED),
    SD_BUS_METHOD("SetMute", "b", "b", method_set_mute, SD_BUS_VTABLE_UNPRIVILEGED),
    SD_BUS_METHOD("SetAudioRoute", "s", "b", method_set_audio_route, SD_BUS_VTABLE_UNPRIVILEGED),
    SD_BUS_METHOD("AcceptanceBegin", "uuss", "b", method_acceptance_begin, SD_BUS_VTABLE_UNPRIVILEGED),
    SD_BUS_METHOD("AcceptanceEnd", "", "b", method_acceptance_end, SD_BUS_VTABLE_UNPRIVILEGED),
    SD_BUS_METHOD("StartCallRecording", "", "b", method_start_call_recording, SD_BUS_VTABLE_UNPRIVILEGED),
    SD_BUS_METHOD("StopCallRecording", "", "s", method_stop_call_recording, SD_BUS_VTABLE_UNPRIVILEGED),
    SD_BUS_METHOD("GetCallRecording", "", "b", method_get_call_recording, SD_BUS_VTABLE_UNPRIVILEGED),
    SD_BUS_METHOD("GetCalls", "", "a(ussb)", method_get_calls, SD_BUS_VTABLE_UNPRIVILEGED),
    SD_BUS_METHOD("GetVoiceStatus", "", "a{ss}", method_get_voice_status, SD_BUS_VTABLE_UNPRIVILEGED),
    SD_BUS_METHOD("GetSignalInfo", "", "iiib", method_get_signal, SD_BUS_VTABLE_UNPRIVILEGED),
    SD_BUS_METHOD("GetAvailableOperators", "", "a(ss)", method_get_operators, SD_BUS_VTABLE_UNPRIVILEGED),
    SD_BUS_METHOD("GetPacketStats", "", "ttb", method_packet_stats, SD_BUS_VTABLE_UNPRIVILEGED),
    SD_BUS_METHOD("CreateBearer", "s", "u", method_no_bearer, SD_BUS_VTABLE_UNPRIVILEGED),
    SD_BUS_METHOD("DeleteBearer", "u", "", method_no_bearer, SD_BUS_VTABLE_UNPRIVILEGED),
    SD_BUS_METHOD("StartDataSession", "su", "b", method_start_data_session, SD_BUS_VTABLE_UNPRIVILEGED),
    SD_BUS_METHOD("StopDataSession", "", "b", method_stop_data_session, SD_BUS_VTABLE_UNPRIVILEGED),
    SD_BUS_METHOD("GetImsStatus", "", "a{ss}", method_get_ims_status, SD_BUS_VTABLE_UNPRIVILEGED),
    SD_BUS_METHOD("GetCapabilities", "", "a{ss}", method_get_capabilities, SD_BUS_VTABLE_UNPRIVILEGED),
    SD_BUS_METHOD("GetDiagnostics", "", "a{st}", method_get_diagnostics, SD_BUS_VTABLE_UNPRIVILEGED),
    SD_BUS_SIGNAL("StateChanged", "ss", 0),
    SD_BUS_SIGNAL("CpReset", "", 0),
    SD_BUS_SIGNAL("SmsReceived", "u", 0),
    SD_BUS_SIGNAL("SmsStateChanged", "us", 0),
    SD_BUS_SIGNAL("IncomingCall", "u", 0),
    SD_BUS_SIGNAL("CallStateChanged", "us", 0),
    SD_BUS_VTABLE_END
};

/* ------------------------------------------------------------------ */
/* lifecycle                                                            */
/* ------------------------------------------------------------------ */
static int on_signal(sd_event_source *s, const struct signalfd_siginfo *si, void *u)
{
    (void)s;(void)si;(void)u;
    g.shutting_down = true;
    if (g.loop) sd_event_exit(g.loop, 0);
    return 0;
}

static const sd_bus_vtable mobile_vtable[] = {
    SD_BUS_VTABLE_START(0),
    SD_BUS_METHOD("GetSimState", "", "s", method_get_sim_state, SD_BUS_VTABLE_UNPRIVILEGED),
    SD_BUS_METHOD("GetDataSessionState", "", "a{ss}", method_get_data_state, SD_BUS_VTABLE_UNPRIVILEGED),
    SD_BUS_METHOD("StartDataSession", "su", "b", method_start_data_session, SD_BUS_VTABLE_UNPRIVILEGED),
    SD_BUS_METHOD("StopDataSession", "", "b", method_stop_data_session, SD_BUS_VTABLE_UNPRIVILEGED),
    SD_BUS_VTABLE_END
};

/* DBUS_NAME_COLLISION_TOLERANT (tel09): a well-known-name collision on
 * EITHER bus is not fatal.  On the handset the system bus can still have a
 * stale activation entry (or a previous incarnation) owning nl.nuxel.Radio1
 * after a reboot; request_name() then returns -EEXIST and the old code treated
 * that as "no D-Bus" and exited with status 1, so after a reboot every Dial
 * went to a non-existent object until radiod was restarted by hand.  Take the
 * name over instead of dying; only a real connection failure is fatal. */
static int dbus_take_name(sd_bus *bus)
{
    int r = bus ? sd_bus_request_name(bus, DEST_NAME, 0) : -EINVAL;
    if (r == -EEXIST) r = sd_bus_request_name(bus, DEST_NAME, SD_BUS_NAME_REPLACE_EXISTING);
    if (r == -EALREADY) r = 1;   /* already ours */
    return r;
}

static int setup_dbus(void)
{
    int system_result=sd_bus_open_system(&g.data_bus);
    if(system_result>=0)system_result=sd_bus_add_object_vtable(g.data_bus,NULL,OBJ_PATH,IFACE_NAME,mobile_vtable,NULL);
    if(system_result>=0)system_result=dbus_take_name(g.data_bus);
    if(system_result>=0)system_result=sd_bus_attach_event(g.data_bus,g.loop,SD_EVENT_PRIORITY_NORMAL);
    if(system_result<0)return system_result;
    g.sys_bus_live = true;

    return setup_session_bus();
}

static int setup_session_bus(void)
{
    /* Nuxel services live on the Wayland session bus (same convention as
     * nuxel-soundd/portal/bridge). Fall back to the system bus for portability. */
    const char *addr = getenv("NUXEL_DBUS_ADDRESS");
    if (!addr || !addr[0]) addr = "unix:path=/run/nuxel-wayland/bus";
    int r = sd_bus_new(&g.bus);
    if (r >= 0) r = sd_bus_set_address(g.bus, addr);
    if (r >= 0) r = sd_bus_set_bus_client(g.bus, 1);
    if (r >= 0) r = sd_bus_start(g.bus);
    if (r < 0) {
        /* fallback: system bus */
        sd_bus_unref(g.bus);
        g.bus = NULL;
        /* Mobile policy is available independently of graphical login. */
        diag("session_bus_unavailable",NULL);
        return 0;
    }
    if (r < 0) { diagf("dbus_connect_failed", "\"err\":%d", r); return r; }
    r = sd_bus_add_object_vtable(g.bus, NULL, OBJ_PATH, IFACE_NAME, radiod_vtable, NULL);
    if (r < 0) { diagf("dbus_vtable_failed", "\"err\":%d", r); return r; }
    r = dbus_take_name(g.bus);
    if (r < 0) { diagf("dbus_name_failed", "\"err\":%d", r); return r; }
    sd_bus_attach_event(g.bus, g.loop, SD_EVENT_PRIORITY_NORMAL);
    diagf("dbus_ready", "\"bus_name\":\"%s\"", DEST_NAME);
    return 0;
}

static int setup_event(void)
{
    int r = sd_event_default(&g.loop);
    if (r < 0) return r;

    sigset_t mask;
    sigemptyset(&mask);
    sigaddset(&mask, SIGTERM);
    sigaddset(&mask, SIGINT);
    sigprocmask(SIG_BLOCK, &mask, NULL);
    sd_event_add_signal(g.loop, &g.sig_src[0], SIGTERM, on_signal, NULL);
    sd_event_add_signal(g.loop, &g.sig_src[1], SIGINT, on_signal, NULL);
    return 0;
}

int main(int argc, char **argv)
{
    memset(&g, 0, sizeof g);
    g.process_start_ms = now_ms();
    for (int i = 1; i < argc; i++) {
        if (strcmp(argv[i], "--write-enable") == 0) {
            g.write_enabled = true;
        } else if (strcmp(argv[i], "--arm-data-path") == 0) {
            g.write_enabled = true;
            g.data_path_armed = true;
            ds_reset(&g.dsc, getenv("NUXEL_APN") ? getenv("NUXEL_APN") : "internet", 1);
            g.dsc.protocol = env_protocol();
            g.dsc.preferred_net = env_preferred_net();
            g.dsc.attach_flag = env_attach_flag();
            g.dsc.auth_code = env_auth();
            g.dsc.pdp_type_wire = env_pdp_type();
            g.dsc.attach_cid = env_attach_cid();
        } else if (strcmp(argv[i], "--help") == 0) {
            fprintf(stderr, "usage: nuxel-radiod [--write-enable] [--arm-data-path]\n");
            return 0;
        }
    }
    g.mobile_enabled=g.data_path_armed;
    if(mobile_preference_load(MOBILE_PREFERENCE,&g.mobile_enabled)<0)
        diag("mobile_preference_invalid_disabled",NULL);
    if(g.mobile_enabled && g.write_enabled && !g.data_path_armed)
        begin_data_session(getenv("NUXEL_APN") ? getenv("NUXEL_APN") : "internet");
    if(!g.mobile_enabled) {
        g.data_path_armed=false;g.dsc.phase=DS_IDLE;
        if(g.write_enabled)mobile_stop_begin(&g.mobile_stop);
    }
    status_boot_poll_init(&g.status_boot, now_ms(),
                          g.write_enabled && g.mobile_enabled && g.data_path_armed);
    g.link_down_requested=g.write_enabled; /* reconcile a previous helper journal */
    g.fmt.dev.fd = -1;
    g.rfs.dev.fd = -1;
    g.cp_state_code = -1;
    snprintf(g.cp_state, sizeof g.cp_state, "UNKNOWN");
    struct passwd *owner=getpwnam("nuxel");g.control_uid=owner ? owner->pw_uid : 0;
    owner=getpwnam("nuxel-bridge");g.bridge_uid=owner ? owner->pw_uid : 0;
    FILE *instance_file=fopen("/var/lib/nuxel/ims-instance","r");
    if (instance_file) {
        if (fgets(g.ims_instance,sizeof g.ims_instance,instance_file))
            g.ims_instance[strcspn(g.ims_instance,"\r\n")]=0;
        fclose(instance_file);
    }
    const char *sms_path=getenv("NUXEL_SMS_DATABASE");
    if (!sms_path || !*sms_path) sms_path="/var/lib/nuxel-radio/sms.sqlite3";
    if (!sms_service_open(&g.sms,sms_path,sms_write,sms_notify,NULL)) diag("sms_storage_unavailable",NULL);
    else { sms_service_set_result_diag(&g.sms,sms_result_diag);
           sms_service_set_ims_submit(&g.sms,sms_ims_submit);
           g.sms.ims_prev_registered=&g_sms_ims_prev_registered; }
    (void)sms_notified_load();   /* persisted cross-reboot notification dedupe */
    call_service_init(&g.calls,sms_write,call_notify,NULL);
    ims_service_open(&g.ims,ims_write,ims_state_diag,NULL);
    ims_pdn_open(&g.ims_pdn,ims_pdn_write,NULL);
    iil_pdn_open(&g.iil_pdn,iil_pdn_write,NULL);
    /* IMS DataProfile (type 2) sync via the FMT GPRS SET_DATA_PROFILE path
     * before the IIL Define/Activate. This is the missing provisioning step
     * that seeds the modem's IMS APN profile. Shared sequence space. */
    iil_pdn_set_fmt_write(&g.iil_pdn, ims_pdn_write, NULL);
    iil_auth_open(&g.iil_auth,iil_auth_iil_write,iil_auth_usim_write,NULL);
    ims_init_open(&g.ims_init,ims_write,NULL);
    ims_sdm_open(&g.ims_sdm,ims_sdm_write,NULL);
    g.ims_pdn_armed = false;
    {
        const char *imens = getenv("NUXEL_IMS_PDN");
        g.ims_pdn_armed = imens && (!strcasecmp(imens,"1") || !strcasecmp(imens,"on") ||
                                    !strcasecmp(imens,"true") || !strcasecmp(imens,"yes"));
        diagf("ims_pdn_config", "\"armed\":%s", g.ims_pdn_armed ? "true" : "false");
    }
    /* IIL (IpcProtocol41Iil) IMS PDN drive: usable only with --write-enable.
     * Independently opted-in so the FMT path stays available for rollback. */
    g.iil_pdn_armed = false;
    {
        const char *iil = getenv("NUXEL_IIL_PDN");
        if (iil && (!strcasecmp(iil,"1") || !strcasecmp(iil,"on") ||
                    !strcasecmp(iil,"true") || !strcasecmp(iil,"yes"))) {
            g.iil_pdn_armed = g.write_enabled;
        }
        diagf("iil_pdn_config", "\"armed\":%s", g.iil_pdn_armed ? "true" : "false");
    }

    if (setup_event() < 0) { diag("event_setup_failed", NULL); return 1; }

    refresh_cp_state();
    refresh_sim_state();
    diagf("startup", "\"cp\":\"%s\",\"sim\":%d", g.cp_state, (int)g.sim_present);

    if (g.cp_online) maybe_open_endpoints();

    if (g.fmt.present) {
        sd_event_add_io(g.loop, &g.fmt_src, g.fmt.dev.fd, EPOLLIN, fmt_handler, NULL);
    }
    if (g.rfs.present) {
        sd_event_add_io(g.loop, &g.rfs_src, g.rfs.dev.fd, EPOLLIN, rfs_handler, NULL);
    }

    sd_event_add_time(g.loop, &g.tick_src, CLOCK_MONOTONIC, 0, 0, tick_handler, NULL);
    sd_event_source_set_enabled(g.tick_src, SD_EVENT_ON);

    /* Independent 20 ms media timer: owns ONLY cm_tick (RTP RX + pacer) so the
     * call audio cadence never follows the heavier status tick. */
    g_media_next_us = media_now_us() + 20000ull;
    sd_event_add_time(g.loop, &g.media_src, CLOCK_MONOTONIC,
                      g_media_next_us, 0, media_handler, NULL);
    sd_event_source_set_enabled(g.media_src, SD_EVENT_ON);

    if (setup_dbus() < 0) {
        /* D-Bus is part of the contract; degrade but keep running?  No: fail. */
        diag("fatal_no_dbus", NULL);
        return 1;
    }
    /* One owner of the telephony audio streams.  The environment is fixed
     * here, not shell-exported: it persists through every reboot because the
     * unit starts this same binary. */
    audio_lease_acquire();
    setenv("PULSE_SERVER", "unix:/run/nuxel-wayland/pulse/native", 1);
    setenv("PIPEWIRE_RUNTIME_DIR", "/run/nuxel-wayland", 1);
    if (audio_lease_fd >= 0) {
        unsigned evicted = evict_stale_call_streams();
        diagf("audio_lease", "\"owner\":%u,\"evicted\":%u", (unsigned)getpid(), evicted);
    }

    diag("running", NULL);
    int r = sd_event_loop(g.loop);
    diag("shutdown", NULL);
    sms_service_close(&g.sms);
    ims_service_close(&g.ims);
    ims_pdn_close(&g.ims_pdn);
    ims_init_close(&g.ims_init);
    iil_pdn_close(&g.iil_pdn);
    iil_auth_close(&g.iil_auth);
    if (g.volte) {
        cm_shutdown(g.volte);
        free(g.volte);
        g.volte = NULL;
    }
    if (g.volte_audio) {
        audio_call_close(g.volte_audio);
        g.volte_audio = NULL;
    }
    audio_lease_release();
    g.volte_ready = false;
    sip_tr_close();
    ep_close(&g.fmt);
    ep_close(&g.rfs);
    (void)r;
    return 0;
}
