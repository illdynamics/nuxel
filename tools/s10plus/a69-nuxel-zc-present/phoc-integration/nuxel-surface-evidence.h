/* SPDX-License-Identifier: GPL-3.0-or-later
 * Bounded, compositor-owned surface evidence. Included once by server.c.
 * No pixel mapping/readback, client strings, credentials or window titles.
 * Output completion is counted only for the exact output commit drawn into.
 */
#include <inttypes.h>
#include <jansson.h>
#include <fcntl.h>
#include <sys/stat.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>
#include <glib.h>
#include <wlr/types/wlr_buffer.h>
#include <wlr/types/wlr_compositor.h>
#include <wlr/types/wlr_output.h>
#include <wlr/types/wlr_xdg_shell.h>
#include <wlr/render/dmabuf.h>

#define NUXEL_EVIDENCE_SLOTS 128
struct nuxel_surface_evidence {
  struct wlr_surface *surface;
  struct wlr_output *output;
  struct wl_listener commit, destroy, present, output_destroy, release;
  pid_t pid;
  uint32_t id, output_seq;
  uint64_t generation, client_start_ticks, dmabuf, shm, unknown, imports, import_failures;
  uint64_t draws, completed, discarded;
  uint64_t dmabuf_draws, dmabuf_completed;
  bool pending, current_imported_dmabuf, pending_dmabuf;
  bool boot_lock;
  struct wlr_buffer *watched_buffer;
};
static struct nuxel_surface_evidence nuxel_surfaces[NUXEL_EVIDENCE_SLOTS];
static uint64_t nuxel_surface_generation, nuxel_surface_overflow;
static char nuxel_evidence_boot[64];
static guint nuxel_evidence_timer;
static uint64_t nuxel_compositor_start_ticks;
static uint64_t nuxel_cpu_readbacks, nuxel_buffer_releases;

/* Linux stat field 22 is the exact process generation in clock ticks.
 * Capture once when tracking a client, not when publishing an old record.
 * Parse after the final ')' because comm can contain spaces/parentheses.
 * Zero means unreadable/invalid and can never qualify a surface. */
static uint64_t nuxel_evidence_start_ticks(pid_t pid) {
  if (pid <= 0) return 0;
  char path[64];
  snprintf(path, sizeof(path), "/proc/%d/stat", (int)pid);
  gchar *stat = NULL;
  if (!g_file_get_contents(path, &stat, NULL, NULL)) return 0;
  const char *field = strrchr(stat, ')');
  uint64_t ticks = 0;
  if (field) {
    field++;
    for (int n = 3; n <= 22; n++) {
      while (*field == ' ') field++;
      const char *end = field;
      while (*end && *end != ' ' && *end != '\n') end++;
      if (end == field) break;
      if (n == 22) {
        char *parsed = NULL;
        guint64 value = g_ascii_strtoull(field, &parsed, 10);
        if (parsed == end && *field >= '0' && *field <= '9') ticks = value;
        break;
      }
      field = end;
    }
  }
  g_free(stat);
  return ticks;
}


/* A released imported buffer means the producer may reuse it: real lifetime
 * measurement, not an inference from descriptor existence. */
static void nuxel_evidence_release(struct wl_listener *listener, void *data) {
  struct nuxel_surface_evidence *e = wl_container_of(listener, e, release);
  nuxel_buffer_releases++;
  e->watched_buffer = NULL;
  wl_list_remove(&e->release.link);
  wl_list_init(&e->release.link);
}

/* Called from the renderer only when GPU pixels are downloaded to CPU memory
 * (screencopy/export readback). Zero means the qualified path did not read. */
void nuxel_evidence_cpu_readback(void);
void nuxel_evidence_cpu_readback(void) {
  nuxel_cpu_readbacks++;
}

static bool nuxel_evidence_is_home_toplevel(struct wlr_surface *surface) {
  struct wlr_xdg_toplevel *toplevel = wlr_xdg_toplevel_try_from_wlr_surface(surface);
  /* Never publish arbitrary app IDs or titles. Only a fixed identity bit.
   * The reader additionally verifies the real client PID/start ticks. */
  return toplevel && g_strcmp0(toplevel->app_id, "nuxel-pwa-host") == 0;
}

/* The window hint orders a repaint, never grants trust. Check the actual
 * Wayland client, executable and process generation, and read the private
 * provider state afresh for the composition going to the panel. */
bool nuxel_boot_lock_surface(struct wlr_surface *surface);
bool nuxel_boot_lock_surface(struct wlr_surface *surface) {
  for (size_t i = 0; i < NUXEL_EVIDENCE_SLOTS; i++) {
    struct nuxel_surface_evidence *e = &nuxel_surfaces[i];
    if (e->surface != surface) continue;
    if (!e->boot_lock || !e->current_imported_dmabuf || !nuxel_evidence_is_home_toplevel(surface) ||
        !e->client_start_ticks || nuxel_evidence_start_ticks(e->pid) != e->client_start_ticks)
      return false;
    uid_t uid;
    wl_client_get_credentials(wl_resource_get_client(surface->resource), NULL, &uid, NULL);
    char path[64];
    snprintf(path, sizeof path, "/proc/%d/exe", e->pid);
    struct stat client, home;
    if (uid != 0 || stat(path, &client) || stat("/usr/lib/nuxel/nuxel-pwa-host", &home) ||
        home.st_uid != 0 || (home.st_mode & 0022) || client.st_dev != home.st_dev ||
        client.st_ino != home.st_ino) return false;
    int fd = open("/run/nuxel/security/lock-state.json", O_RDONLY | O_CLOEXEC | O_NOFOLLOW | O_NONBLOCK);
    if (fd < 0) return false;
    struct stat st;
    json_t *state = NULL;
    if (!fstat(fd, &st) && S_ISREG(st.st_mode) && st.st_uid == 0 &&
        !(st.st_mode & 0077) && st.st_size > 0 && st.st_size < 4096)
      state = json_loadfd(fd, JSON_REJECT_DUPLICATES, NULL);
    close(fd);
    bool locked = state && json_is_true(json_object_get(state, "locked")) &&
      json_integer_value(json_object_get(state, "schema_version")) == 1 &&
      g_strcmp0(json_string_value(json_object_get(state, "owner")), "security_provider") == 0;
    json_decref(state);
    return locked;
  }
  return false;
}

static void nuxel_evidence_detach_output(struct nuxel_surface_evidence *e) {
  if (!e->output) return;
  wl_list_remove(&e->present.link);
  wl_list_remove(&e->output_destroy.link);
  e->output = NULL;
  if (e->pending) e->discarded++;
  e->pending = false;
}
static void nuxel_evidence_present(struct wl_listener *listener, void *data) {
  struct nuxel_surface_evidence *e = wl_container_of(listener, e, present);
  struct wlr_output_event_present *event = data;
  if (!e->pending || event->commit_seq != e->output_seq) return;
  if (event->presented) {
    e->completed++;
    if (e->pending_dmabuf) e->dmabuf_completed++;
  } else e->discarded++;
  e->pending = false;
  e->pending_dmabuf = false;
}
static void nuxel_evidence_output_destroy(struct wl_listener *listener, void *data) {
  struct nuxel_surface_evidence *e = wl_container_of(listener, e, output_destroy);
  nuxel_evidence_detach_output(e);
}
static void nuxel_evidence_commit(struct wl_listener *listener, void *data) {
  struct nuxel_surface_evidence *e = wl_container_of(listener, e, commit);
  struct wlr_surface *s = e->surface;
  if (!(s->current.committed & WLR_SURFACE_STATE_BUFFER)) return;
  /* A previous lock repaint cannot authorize a later unmarked import. */
  e->boot_lock = false;
  e->current_imported_dmabuf = false;
  struct wlr_buffer *buffer = s->current.buffer;
  if (!buffer && s->buffer) buffer = s->buffer->source;
  if (!buffer) return; /* unmap/null-buffer commit */
  struct wlr_dmabuf_attributes dmabuf;
  struct wlr_shm_attributes shm;
  if (wlr_buffer_get_dmabuf(buffer, &dmabuf)) {
    e->dmabuf++;
    if (s->buffer && s->buffer->source == buffer && s->buffer->texture) {
      e->imports++;
      e->current_imported_dmabuf = true;
      struct wlr_xdg_toplevel *top = wlr_xdg_toplevel_try_from_wlr_surface(s);
      if (top && g_strcmp0(top->title, "Nuxel Home (boot lock)") == 0)
        e->boot_lock = true;
      /* Measure this buffer's lifetime: count when the compositor releases
       * it back to the producer. Guard against double-attachment. */
      if (!e->watched_buffer) {
        e->watched_buffer = buffer;
        e->release.notify = nuxel_evidence_release;
        wl_signal_add(&buffer->events.release, &e->release);
      }
    } else
      e->import_failures++;
  } else if (wlr_buffer_get_shm(buffer, &shm)) e->shm++;
  else e->unknown++;
}
static void nuxel_evidence_destroy(struct wl_listener *listener, void *data) {
  struct nuxel_surface_evidence *e = wl_container_of(listener, e, destroy);
  nuxel_evidence_detach_output(e);
  wl_list_remove(&e->commit.link);
  wl_list_remove(&e->destroy.link);
  if (e->watched_buffer) {
    wl_list_remove(&e->release.link);
    wl_list_init(&e->release.link);
    e->watched_buffer = NULL;
  }
  e->surface = NULL;
}
static gboolean nuxel_evidence_flush(gpointer data) {
  /* g_file_set_contents uses replacement, so readers never see partial JSON. */
  GString *json = g_string_new(NULL);
  g_string_append_printf(json, "{\"schema\":2,\"boot_id\":\"%s\",\"compositor_pid\":%d,"
    "\"compositor_start_ticks\":%"PRIu64",\"monotonic_us\":%"G_GINT64_FORMAT
    ",\"overflow\":%"PRIu64",\"surfaces\":[",
    nuxel_evidence_boot, getpid(), nuxel_compositor_start_ticks,
    g_get_monotonic_time(), nuxel_surface_overflow);
  bool comma = false;
  for (size_t i = 0; i < NUXEL_EVIDENCE_SLOTS; i++) {
    struct nuxel_surface_evidence *e = &nuxel_surfaces[i];
    if (!e->surface) continue;
    g_string_append_printf(json, "%s{\"pid\":%d,\"surface_id\":%u,\"generation\":%"PRIu64
      ",\"client_start_ticks\":%"PRIu64",\"home_toplevel\":%s,\"current_imported_dmabuf\":%s"
      ",\"dmabuf_commits\":%"PRIu64",\"shm_commits\":%"PRIu64",\"unknown_commits\":%"PRIu64
      ",\"imported_commits\":%"PRIu64",\"import_failures\":%"PRIu64",\"draws\":%"PRIu64
      ",\"completed\":%"PRIu64",\"discarded\":%"PRIu64
      ",\"dmabuf_draws\":%"PRIu64",\"dmabuf_completed\":%"PRIu64"}", comma ? "," : "",
      e->pid, e->id, e->generation, e->client_start_ticks,
      nuxel_evidence_is_home_toplevel(e->surface) ? "true" : "false",
      e->current_imported_dmabuf ? "true" : "false",
      e->dmabuf, e->shm, e->unknown,
      e->imports, e->import_failures, e->draws, e->completed, e->discarded,
      e->dmabuf_draws, e->dmabuf_completed);
    comma = true;
  }
  g_string_append_printf(json, "],\"cpu_readbacks\":%"PRIu64",\"buffer_releases\":%"PRIu64"}\n",
    nuxel_cpu_readbacks, nuxel_buffer_releases);
  if (!g_file_set_contents("/run/nuxel-surface-evidence.json", json->str, json->len, NULL))
    g_warning("Cannot write surface evidence");
  g_string_free(json, TRUE);
  return G_SOURCE_CONTINUE;
}
static void nuxel_evidence_track(struct wlr_surface *surface) {
  struct nuxel_surface_evidence *e = NULL;
  for (size_t i = 0; i < NUXEL_EVIDENCE_SLOTS; i++)
    if (!nuxel_surfaces[i].surface) { e = &nuxel_surfaces[i]; break; }
  if (!e) { nuxel_surface_overflow++; return; }
  *e = (struct nuxel_surface_evidence){.surface = surface,
    .generation = ++nuxel_surface_generation,
    .id = wl_resource_get_id(surface->resource)};
  wl_client_get_credentials(wl_resource_get_client(surface->resource), &e->pid, NULL, NULL);
  e->client_start_ticks = nuxel_evidence_start_ticks(e->pid);
  e->commit.notify = nuxel_evidence_commit;
  wl_signal_add(&surface->events.commit, &e->commit);
  e->destroy.notify = nuxel_evidence_destroy;
  wl_signal_add(&surface->events.destroy, &e->destroy);
  if (!nuxel_evidence_timer) {
    nuxel_compositor_start_ticks = nuxel_evidence_start_ticks(getpid());
    FILE *f = fopen("/proc/sys/kernel/random/boot_id", "r");
    if (f) { if (!fgets(nuxel_evidence_boot, sizeof(nuxel_evidence_boot), f)) nuxel_evidence_boot[0] = 0; fclose(f); }
    nuxel_evidence_boot[strcspn(nuxel_evidence_boot, "\n")] = 0;
    nuxel_evidence_timer = g_timeout_add_seconds(1, nuxel_evidence_flush, NULL);
  }
}
/* Called only AFTER an actual textured render command was queued. */
void nuxel_evidence_draw(struct wlr_surface *surface, struct wlr_output *output);
void nuxel_evidence_draw(struct wlr_surface *surface, struct wlr_output *output) {
  for (size_t i = 0; i < NUXEL_EVIDENCE_SLOTS; i++) {
    struct nuxel_surface_evidence *e = &nuxel_surfaces[i];
    if (e->surface != surface) continue;
    if (e->output != output) {
      nuxel_evidence_detach_output(e);
      e->output = output;
      e->present.notify = nuxel_evidence_present;
      wl_signal_add(&output->events.present, &e->present);
      e->output_destroy.notify = nuxel_evidence_output_destroy;
      wl_signal_add(&output->events.destroy, &e->output_destroy);
    }
    uint32_t seq = output->commit_seq + 1;
    if (e->pending && e->output_seq == seq) return;
    if (e->pending) e->discarded++;
    e->draws++;
    e->pending = true;
    e->pending_dmabuf = e->current_imported_dmabuf;
    if (e->pending_dmabuf) e->dmabuf_draws++;
    e->output_seq = seq;
    return;
  }
}
