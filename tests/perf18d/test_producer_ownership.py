"""Compile the actual producer helpers; exercise buffer-local FD ownership."""
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[2]


def test_native_producer_ownership(tmp_path):
    source = (ROOT / "tools/s10plus/a69-nuxel-zc-present/native/nuxel-decon.c").read_text()
    helpers = source.split("struct producer_sync {", 1)[1].split("static int64_t monotonic_ms", 1)[0]
    harness = r'''
#include <assert.h>
#include <stdbool.h>
#include <stdlib.h>
#include <stddef.h>
#include <unistd.h>
#include <fcntl.h>
#define wl_container_of(ptr, sample, member) \
    ((__typeof__(sample))((char *)(ptr) - offsetof(__typeof__(*sample), member)))
struct wlr_addon;
struct wlr_addon_interface { const char *name; void (*destroy)(struct wlr_addon *); };
struct wlr_addon_set { struct wlr_addon *addon; };
struct wlr_addon { struct wlr_addon_set *set; const struct wlr_addon_interface *impl; };
struct wlr_buffer { struct wlr_addon_set addons; };
struct decon_backend { bool failed, active; struct wlr_buffer *front; };
struct wlr_output { struct decon_backend *backend; };
static bool wlr_output_is_nuxel_decon(struct wlr_output *out) { return out && out->backend; }
static struct decon_backend *from_output(struct wlr_output *out) { return out->backend; }
static void close_fd(int *fd) { if (*fd >= 0) close(*fd); *fd = -1; }
static void wlr_addon_init(struct wlr_addon *a, struct wlr_addon_set *s,
        const void *owner, const struct wlr_addon_interface *impl) {
    (void)owner; assert(!s->addon); a->set=s; a->impl=impl; s->addon=a;
}
static void wlr_addon_finish(struct wlr_addon *a) { a->set->addon=NULL; }
static struct wlr_addon *wlr_addon_find(struct wlr_addon_set *s,
        const void *owner, const struct wlr_addon_interface *impl) {
    (void)owner; return s->addon && s->addon->impl==impl ? s->addon : NULL;
}
'''
    exercise = r'''
int main(void) {
    struct decon_backend b={0}; struct wlr_output out={.backend=&b};
    struct wlr_buffer a={0}, other={0};
    assert(!wlr_nuxel_decon_buffer_prepared(&a));
    b.active=true; assert(!wlr_nuxel_decon_prepare_buffer(&out,&a)); b.active=false;
    b.failed=true; assert(!wlr_nuxel_decon_prepare_buffer(&out,&a)); b.failed=false;
    b.front=&a; assert(!wlr_nuxel_decon_prepare_buffer(&out,&a)); b.front=NULL;
    assert(wlr_nuxel_decon_prepare_buffer(&out,&a));
    assert(wlr_nuxel_decon_prepare_buffer(&out,&other));
    int fds[2]; assert(pipe(fds)==0);
    wlr_nuxel_decon_buffer_ready(&a,fds[0]);
    wlr_nuxel_decon_buffer_ready(&other,fds[1]);
    assert(!wlr_nuxel_decon_buffer_prepared(&a));
    assert(producer_get(&a)->fd==fds[0] && producer_get(&other)->fd==fds[1]);
    /* Rejected/unsubmitted work is retired before a new render, not leaked. */
    assert(wlr_nuxel_decon_prepare_buffer(&out,&a));
    assert(fcntl(fds[0],F_GETFD)==-1 && fcntl(fds[1],F_GETFD)>=0);
    wlr_nuxel_decon_buffer_ready(&a,-1);
    a.addons.addon->impl->destroy(a.addons.addon);
    assert(fcntl(fds[1],F_GETFD)>=0);
    other.addons.addon->impl->destroy(other.addons.addon);
    assert(fcntl(fds[1],F_GETFD)==-1);
    /* Descriptor zero is owned too. */
    close(0); assert(pipe(fds)==0 && fds[0]==0);
    assert(wlr_nuxel_decon_prepare_buffer(&out,&a));
    wlr_nuxel_decon_buffer_ready(&a,0);
    a.addons.addon->impl->destroy(a.addons.addon);
    assert(fcntl(0,F_GETFD)==-1); close(fds[1]);
    return 0;
}
'''
    c = tmp_path / "producer.c"
    c.write_text(harness + "struct producer_sync {" + helpers + exercise)
    binary = tmp_path / "producer"
    subprocess.run(["cc", "-std=gnu11", "-Wall", "-Wextra", "-Werror", str(c), "-o", str(binary)], check=True)
    subprocess.run([str(binary)], check=True)
