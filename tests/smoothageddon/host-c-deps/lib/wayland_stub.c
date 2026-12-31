/* Wayland/Cairo/Pango runtime stubs used only by the Darwin signature harness. */
#include <wayland-client.h>
static const char *nm(const char *s){return s;}
const struct wl_interface wl_surface_interface = { "wl_surface", 6, 0, 0, 0, 0 };
const struct wl_interface wl_compositor_interface = { "wl_compositor", 6, 0, 0, 0, 0 };
const struct wl_interface wl_shm_interface = { "wl_shm", 2, 0, 0, 0, 0 };
const struct wl_interface wl_output_interface = { "wl_output", 4, 0, 0, 0, 0 };
const struct wl_interface wl_seat_interface = { "wl_seat", 9, 0, 0, 0, 0 };
struct wl_touch *wl_seat_get_touch(struct wl_seat *s){ (void)s; return 0; }
void wl_touch_add_listener(struct wl_touch *t, const struct wl_touch_listener *l, void *d){ (void)t;(void)l;(void)d; }
void wl_touch_destroy(struct wl_touch *t){ (void)t; }
int smooth_wayland_stub_anchor = 0;
