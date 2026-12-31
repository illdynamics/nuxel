#ifndef SMOOTH_STUB_WAYLAND_CLIENT_H
#define SMOOTH_STUB_WAYLAND_CLIENT_H
#include <stddef.h>
#include <stdint.h>
#include <stdlib.h>
struct wl_display; struct wl_registry; struct wl_registry_listener;
struct wl_compositor; struct wl_output; struct wl_output_listener;
struct wl_surface; struct wl_shm; struct wl_shm_pool; struct wl_buffer;
struct wl_callback; struct wl_callback_listener; struct wl_seat;
struct wl_keyboard; struct wl_pointer; struct wl_region; struct wl_array;
struct wl_surface_listener; struct wl_keyboard_listener; struct wl_pointer_listener;
struct wl_touch; struct wl_touch_listener;
typedef int32_t wl_fixed_t;
static inline int wl_fixed_to_int(wl_fixed_t f) { return (int)(f / 256); }
#define WL_SHM_FORMAT_ARGB8888 0
#define WL_SEAT_CAPABILITY_TOUCH 8
#define WL_SEAT_CAPABILITY_POINTER 1
#define WL_SEAT_CAPABILITY_KEYBOARD 2
struct wl_registry_listener { void (*global)(void *d, struct wl_registry *r, uint32_t n, const char *i, uint32_t v); void (*global_remove)(void *d, struct wl_registry *r, uint32_t n); };
struct wl_output_listener { void (*geometry)(void *d, struct wl_output *o, int32_t x, int32_t y, int32_t w, int32_t h, int32_t s, const char *m, const char *mk, int32_t t); void (*mode)(void *d, struct wl_output *o, uint32_t f, int32_t w, int32_t h, int32_t r); void (*done)(void *d, struct wl_output *o); void (*scale)(void *d, struct wl_output *o, int32_t s); void (*name)(void *d, struct wl_output *o, const char *n); void (*description)(void *d, struct wl_output *o, const char *n); };
struct wl_seat_listener { void (*capabilities)(void *d, struct wl_seat *s, uint32_t c); void (*name)(void *d, struct wl_seat *s, const char *n); };
struct wl_pointer_listener { void (*enter)(void *d, struct wl_pointer *p, uint32_t s, struct wl_surface *v, wl_fixed_t x, wl_fixed_t y); void (*leave)(void *d, struct wl_pointer *p, uint32_t s, struct wl_surface *v); void (*motion)(void *d, struct wl_pointer *p, uint32_t t, wl_fixed_t x, wl_fixed_t y); void (*button)(void *d, struct wl_pointer *p, uint32_t s, uint32_t t, uint32_t b, uint32_t st); void (*axis)(void *d, struct wl_pointer *p, uint32_t t, uint32_t a, wl_fixed_t v); void (*frame)(void *d, struct wl_pointer *p); void (*axis_source)(void *d, struct wl_pointer *p, uint32_t a); void (*axis_stop)(void *d, struct wl_pointer *p, uint32_t t, uint32_t a); void (*axis_discrete)(void *d, struct wl_pointer *p, uint32_t a, int32_t v); void (*axis_value120)(void *d, struct wl_pointer *p, uint32_t a, int32_t v); void (*axis_relative_direction)(void *d, struct wl_pointer *p, uint32_t a, uint32_t v); };
struct wl_touch_listener { void (*down)(void *d, struct wl_touch *t, uint32_t s, uint32_t ti, struct wl_surface *su, int32_t id, wl_fixed_t x, wl_fixed_t y); void (*up)(void *d, struct wl_touch *t, uint32_t s, uint32_t ti, int32_t id); void (*motion)(void *d, struct wl_touch *t, uint32_t time, int32_t id, wl_fixed_t x, wl_fixed_t y); void (*frame)(void *d, struct wl_touch *t); void (*cancel)(void *d, struct wl_touch *t); void (*shape)(void *d, struct wl_touch *t, int32_t id, wl_fixed_t x, wl_fixed_t y); void (*orientation)(void *d, struct wl_touch *t, int32_t id, wl_fixed_t x, wl_fixed_t y); };
struct wl_surface_listener { void (*enter)(void *d, struct wl_surface *s, struct wl_output *o); void (*leave)(void *d, struct wl_surface *s, struct wl_output *o); void (*preferred_buffer_scale)(void *d, struct wl_surface *s, int32_t f); void (*preferred_buffer_transform)(void *d, struct wl_surface *s, uint32_t t); };
struct wl_keyboard_listener { void (*keymap)(void *d, struct wl_keyboard *k, uint32_t f, int32_t fd, uint32_t s); void (*enter)(void *d, struct wl_keyboard *k, uint32_t s, struct wl_surface *su, struct wl_array *k2); void (*leave)(void *d, struct wl_keyboard *k, uint32_t s, struct wl_surface *su); void (*key)(void *d, struct wl_keyboard *k, uint32_t s, uint32_t t, uint32_t k2, uint32_t st); void (*modifiers)(void *d, struct wl_keyboard *k, uint32_t s, uint32_t m, uint32_t l, uint32_t g); void (*repeat_info)(void *data, struct wl_keyboard *k, int32_t r, int32_t delay); };
#ifndef WAYLAND_UTIL_H
struct wl_interface { const char *name; int version; int method_count; const void *methods; int event_count; const void *events; };
#define WAYLAND_UTIL_H 1
#endif
extern const struct wl_interface wl_compositor_interface;
extern const struct wl_interface wl_shm_interface;
extern const struct wl_interface wl_output_interface;
extern const struct wl_interface wl_seat_interface;
extern struct wl_touch *wl_seat_get_touch(struct wl_seat *s);
extern void wl_touch_add_listener(struct wl_touch *t, const struct wl_touch_listener *l, void *d);
extern void wl_touch_destroy(struct wl_touch *t);
static inline void *wl_registry_bind(struct wl_registry *r, uint32_t n, const struct wl_interface *i, uint32_t v){(void)r;(void)n;(void)i;(void)v;return NULL;}
static inline void wl_proxy_marshal(void *p, uint32_t op, ...){(void)p;(void)op;}

static inline struct wl_display *wl_display_connect(const char *n){(void)n;return NULL;}
static inline void wl_display_disconnect(struct wl_display *d){(void)d;}
static inline int wl_display_dispatch_pending(struct wl_display *d){(void)d;return 0;}
static inline int wl_display_flush(struct wl_display *d){(void)d;return 0;}
static inline int wl_display_roundtrip(struct wl_display *d){(void)d;return 0;}
static inline int wl_display_prepare_read(struct wl_display *d){(void)d;return 0;}
static inline int wl_display_read_events(struct wl_display *d){(void)d;return 0;}
static inline void wl_display_cancel_read(struct wl_display *d){(void)d;}
static inline int wl_display_dispatch(struct wl_display *d){(void)d;return 0;}
static inline int wl_display_get_fd(struct wl_display *d){(void)d;return -1;}
static inline struct wl_registry *wl_display_get_registry(struct wl_display *d){(void)d;return NULL;}
static inline uint32_t wl_proxy_get_version(void *p){(void)p;return 1;}
#define WL_MARSHAL_FLAG_DESTROY 1
static inline void wl_proxy_set_user_data(void *p, void *d){(void)p;(void)d;}
static inline void *wl_proxy_get_user_data(void *p){(void)p;return NULL;}
static inline int wl_proxy_add_listener(void *p, void (*f)(void), void *d){(void)p;(void)f;(void)d;return 0;}
typedef int memfd_t;
static inline int memfd_create(const char *n, unsigned f){(void)n;(void)f;return -1;}
#define MFD_CLOEXEC 1

static inline void *wl_proxy_marshal_flags(void *p, uint32_t op, const void *i, uint32_t v, uint32_t f, ...){(void)p;(void)op;(void)i;(void)v;(void)f;return NULL;}
static inline struct wl_display *wl_proxy_get_display(void *p){(void)p;return NULL;}
static inline void wl_registry_add_listener(struct wl_registry *r, const struct wl_registry_listener *l, void *d){(void)r;(void)l;(void)d;}
static inline int wl_registry_destroy(struct wl_registry *r){(void)r;return 0;}
static inline void wl_compositor_destroy(struct wl_compositor *c){(void)c;}
static inline struct wl_surface *wl_compositor_create_surface(struct wl_compositor *c){(void)c;return NULL;}
static inline void wl_surface_add_listener(struct wl_surface *s, const struct wl_surface_listener *l, void *d){(void)s;(void)l;(void)d;}
static inline void wl_surface_damage(struct wl_surface *s, int32_t x, int32_t y, int32_t w, int32_t h){(void)s;(void)x;(void)y;(void)w;(void)h;}
static inline void wl_surface_commit(struct wl_surface *s){(void)s;}
static inline void wl_surface_destroy(struct wl_surface *s){(void)s;}
static inline void wl_surface_set_buffer_scale(struct wl_surface *s, int32_t n){(void)s;(void)n;}
static inline void wl_surface_attach(struct wl_surface *s, struct wl_buffer *b, int32_t x, int32_t y){(void)s;(void)b;(void)x;(void)y;}
static inline void wl_surface_set_opaque_region(struct wl_surface *s, struct wl_region *r){(void)s;(void)r;}
static inline void wl_surface_set_input_region(struct wl_surface *s, struct wl_region *r){(void)s;(void)r;}
static inline struct wl_callback *wl_surface_frame(struct wl_surface *s){(void)s;return NULL;}
static inline void wl_callback_add_listener(struct wl_callback *c, const struct wl_callback_listener *l, void *d){(void)c;(void)l;(void)d;}
static inline void wl_callback_destroy(struct wl_callback *c){(void)c;}
static inline struct wl_shm_pool *wl_shm_create_pool(struct wl_shm *s, int32_t fd, int32_t size){(void)s;(void)fd;(void)size;return NULL;}
static inline struct wl_buffer *wl_shm_pool_create_buffer(struct wl_shm_pool *p, int32_t o, int32_t w, int32_t h, int32_t s, uint32_t f){(void)p;(void)o;(void)w;(void)h;(void)s;(void)f;return NULL;}
static inline void wl_shm_pool_destroy(struct wl_shm_pool *p){(void)p;}
static inline void wl_buffer_destroy(struct wl_buffer *b){(void)b;}
static inline void wl_buffer_add_listener(struct wl_buffer *b, const void *l, void *d){(void)b;(void)l;(void)d;}
static inline void wl_output_add_listener(struct wl_output *o, const struct wl_output_listener *l, void *d){(void)o;(void)l;(void)d;}
static inline void wl_output_destroy(struct wl_output *o){(void)o;}
static inline struct wl_region *wl_compositor_create_region(struct wl_compositor *c){(void)c;return NULL;}
static inline void wl_region_add(struct wl_region *r, int32_t x, int32_t y, int32_t w, int32_t h){(void)r;(void)x;(void)y;(void)w;(void)h;}
static inline void wl_region_subtract(struct wl_region *r, int32_t x, int32_t y, int32_t w, int32_t h){(void)r;(void)x;(void)y;(void)w;(void)h;}
static inline void wl_region_destroy(struct wl_region *r){(void)r;}
static inline void wl_seat_add_listener(struct wl_seat *s, const void *l, void *d){(void)s;(void)l;(void)d;}
static inline void wl_seat_destroy(struct wl_seat *s){(void)s;}
static inline void wl_keyboard_add_listener(struct wl_keyboard *k, const struct wl_keyboard_listener *l, void *d){(void)k;(void)l;(void)d;}
static inline void wl_keyboard_destroy(struct wl_keyboard *k){(void)k;}
static inline void wl_pointer_add_listener(struct wl_pointer *p, const struct wl_pointer_listener *l, void *d){(void)p;(void)l;(void)d;}
static inline void wl_pointer_destroy(struct wl_pointer *p){(void)p;}
static inline struct wl_array *wl_array_init(void){(void)0;return NULL;}
#endif
