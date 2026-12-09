/* fake-toplevel — a minimal xdg-toplevel holder for QUALIFICATION ONLY.
 *
 * The bridge reaper and the orientation scopes release an app's claim when its
 * compositor toplevel disappears.  To exercise that lifecycle on the device
 * without a streaming account, this helper maps an xdg-toplevel with an
 * arbitrary app_id (e.g. "Stremio"), stays alive until killed, and therefore
 * looks exactly like the app's window to zwlr_foreign_toplevel_manager_v1.
 *
 * It never renders a frame, never talks to the bridge and is not installed in
 * the production image.  It exists so the acceptance table (open -> exit) can
 * be measured on hardware.
 */
#define _DEFAULT_SOURCE
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/prctl.h>
#include <signal.h>
#include <fcntl.h>
#include <errno.h>
#include <unistd.h>
#include <wayland-client.h>
#include <wayland-client-protocol.h>
#include "xdg-shell-client-protocol.h"
#include "wlr-foreign-toplevel-unstable-v1-client-protocol.h"

static struct wl_display *dpy;
static struct wl_compositor *comp;
static struct wl_shm *shm;
static struct xdg_wm_base *wm;
static struct wl_surface *surf;
static struct xdg_surface *xs;
static struct xdg_toplevel *tl;
static const char *app_id;
static volatile int configured_ready;

static void wm_ping(void *d, struct xdg_wm_base *w, uint32_t serial) {
    (void)d; xdg_wm_base_pong(w, serial);
}
static const struct xdg_wm_base_listener wm_listener = { wm_ping };

static void xs_configure(void *d, struct xdg_surface *s, uint32_t serial) {
    (void)d; xdg_surface_ack_configure(s, serial); configured_ready = 1;
}
static const struct xdg_surface_listener xs_listener = { xs_configure };

static void reg_global(void *d, struct wl_registry *reg, uint32_t name,
                       const char *iface, uint32_t ver) {
    (void)d;
    if (!strcmp(iface, wl_compositor_interface.name))
        comp = wl_registry_bind(reg, name, &wl_compositor_interface, ver < 4 ? ver : 4);
    else if (!strcmp(iface, wl_shm_interface.name))
        shm = wl_registry_bind(reg, name, &wl_shm_interface, 1);
    else if (!strcmp(iface, xdg_wm_base_interface.name)) {
        wm = wl_registry_bind(reg, name, &xdg_wm_base_interface, 1);
        xdg_wm_base_add_listener(wm, &wm_listener, NULL);
    }
}
static const struct wl_registry_listener reg_listener = { reg_global, NULL };

int main(int argc, char **argv) {
    app_id = (argc > 1) ? argv[1] : "Stremio";
    /* Never leave an orphan toplevel behind when the qualification shell is
       killed (a stale fixture looked exactly like a live app claim). */
    prctl(PR_SET_PDEATHSIG, SIGTERM);
    if (getppid() == 1) return 0;
    dpy = wl_display_connect(NULL);
    if (!dpy) { fprintf(stderr, "CONNECT_FAIL\n"); return 2; }
    struct wl_registry *reg = wl_display_get_registry(dpy);
    wl_registry_add_listener(reg, &reg_listener, NULL);
    wl_display_roundtrip(dpy);
    if (!comp || !wm) { fprintf(stderr, "MISSING_GLOBALS comp=%p wm=%p\n", (void*)comp, (void*)wm); return 3; }
    if (!shm) { fprintf(stderr, "MISSING_SHM\n"); return 4; }
    /* phoc maps an xdg-toplevel only after a buffer-backed commit. */
    int w = 8, h = 8, stride = w * 4, shm_size = 8 * 8 * 4, fd = -1;
    struct wl_buffer *buf = NULL;
    char name[] = "/nuxel-fake-XXXXXX";
    fd = shm_open(name, O_RDWR | O_CREAT | O_EXCL, 0600);
    if (fd >= 0) {
        if (ftruncate(fd, shm_size) == 0) {
            void *data = mmap(NULL, shm_size, PROT_READ | PROT_WRITE, MAP_SHARED, fd, 0);
            if (data != MAP_FAILED) {
                memset(data, 0xFF, shm_size);
                struct wl_shm_pool *pool = wl_shm_create_pool(shm, fd, shm_size);
                buf = wl_shm_pool_create_buffer(pool, 0, w, h, stride, WL_SHM_FORMAT_ARGB8888);
                wl_shm_pool_destroy(pool);
            }
        }
        shm_unlink(name);
    }
    if (!buf) { fprintf(stderr, "NO_BUFFER\n"); return 5; }
    surf = wl_compositor_create_surface(comp);
    xs = xdg_wm_base_get_xdg_surface(wm, surf);
    xdg_surface_add_listener(xs, &xs_listener, NULL);
    tl = xdg_surface_get_toplevel(xs);
    xdg_toplevel_set_app_id(tl, app_id);
    xdg_toplevel_set_title(tl, app_id);
    /* First commit (no buffer) maps the toplevel; phoc sends its configure;
       after xdg_surface.ack_configure we attach a real SHM frame. */
    wl_surface_commit(surf);
    /* Pump the event queue until the first configure has been acked (phoc
       sends a shm format event first, so a fixed count is not reliable). */
    for (int i = 0; i < 200 && !configured_ready; i++) {
        if (wl_display_dispatch(dpy) < 0) break;
    }
    wl_surface_attach(surf, buf, 0, 0);
    wl_surface_damage_buffer(surf, 0, 0, w, h);
    wl_surface_commit(surf);
    wl_display_roundtrip(dpy);
    printf("FAKE_TOPLEVEL app_id=%s ready\n", app_id);
    fflush(stdout);
    for (;;) {
        if (wl_display_dispatch(dpy) < 0) break;
    }
    return 0;
}
