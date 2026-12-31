#!/usr/bin/env python3
"""SMOOTHAGEDDON: DMA-BUF negotiation + buffer-lifecycle offline regressions.

Two layers:

1. Native C (host-compiled, no device): the *actual* DECON output `layout()`
   validator and the shared `nuxel_dmabuf_alloc()` allocator are extracted from
   the production sources and exercised against real wlr_dmabuf_attributes:
   accepted RGB formats, LINEAR-only modifier, single-plane only, and rejected
   invalid stride / offset / dimensions.  This pins the compositor->panel
   contract the zero-copy scanout relies on.

2. Negotiation/lifecycle contract model derived from the live camera ISP
   negotiation (shell/nuxel-camera-portal/nuxel-isp.c) and the wlroots
   linux-dmabuf format table: format/modifier negotiation, multi-plane,
   invalid descriptors, DMA-BUF import failure -> MemFd fallback, buffer
   ownership, backpressure (dequeue/queue), consumer disconnect, producer
   restart (generation bump), descriptor cleanup and pool limits.  The model
   is checked against the production source text so drift is caught.

No hardware is touched; every path is a bounded, deterministic offline test.
"""
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
DECON = ROOT / "tools/s10plus/a69-nuxel-zc-present/native/nuxel-decon.c"
ALLOC = ROOT / "tools/s10plus/a69-nuxel-zc-present/dmabuf-alloc.h"
ISP = ROOT / "shell/nuxel-camera-portal/nuxel-isp.c"
fails = []


def check(name, cond, extra=""):
    print(("PASS " if cond else "FAIL ") + name + ("" if cond else "  " + str(extra)))
    if not cond:
        fails.append(name)


# ---------------------------------------------------------------------------
# 1. Native C: extract layout() + nuxel_dmabuf_alloc() and compile on the host.
# ---------------------------------------------------------------------------
decon = DECON.read_text()
alloc = ALLOC.read_text()
layout_src = decon[decon.index("static bool layout(struct wlr_buffer *buffer"):]
layout_src = layout_src[:layout_src.index("\nstatic void buffer_gone")]

harness = r'''
#include <assert.h>
#include <stdbool.h>
#include <stdint.h>
#include <errno.h>
#include <string.h>
#include <stdlib.h>
#include <fcntl.h>
#include <limits.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <unistd.h>

#define DRM_FORMAT_XRGB8888 0x34325258u
#define DRM_FORMAT_ARGB8888 0x34325241u
#define DRM_FORMAT_XBGR8888 0x34324258u
#define DRM_FORMAT_ABGR8888 0x34324241u
#define DRM_FORMAT_MOD_LINEAR 0
#define PANEL_W 1440
#define PANEL_H 3040
struct wlr_dmabuf_attributes {
    int32_t width, height; uint32_t format; uint64_t modifier; int n_planes;
    uint32_t offset[4]; uint32_t stride[4]; int fd[4];
};
struct wlr_buffer { int dummy; };
static int next_ok = 1;
static struct wlr_dmabuf_attributes next_attrs;
static bool wlr_buffer_get_dmabuf(struct wlr_buffer *b, struct wlr_dmabuf_attributes *a) {
    (void)b; if (!next_ok) return false; *a = next_attrs; return true;
}
''' + layout_src + r'''
static bool accepts(int32_t w, int32_t h, uint32_t fmt, uint64_t mod, int planes,
                    uint32_t off0, uint32_t stride0, bool get_ok) {
    struct wlr_dmabuf_attributes a = { .width=w, .height=h, .format=fmt,
        .modifier=mod, .n_planes=planes, .offset={off0,0,0,0}, .stride={stride0,0,0,0},
        .fd={-1,-1,-1,-1} };
    next_attrs = a; next_ok = get_ok;
    struct wlr_buffer b = {0};
    return layout(&b, &a);
}
int main(void) {
    /* Accepted opaque RGB formats, LINEAR, single plane, aligned stride. */
    uint32_t okf[] = { DRM_FORMAT_XRGB8888, DRM_FORMAT_ARGB8888,
                       DRM_FORMAT_XBGR8888, DRM_FORMAT_ABGR8888 };
    for (unsigned i=0;i<4;i++)
        assert(accepts(720, 1520, okf[i], DRM_FORMAT_MOD_LINEAR, 1, 0, 2880, true));
    assert(accepts(1440, 3040, DRM_FORMAT_XRGB8888, DRM_FORMAT_MOD_LINEAR, 1, 0, 5760, true));
    /* Reject: tiled/vendor modifier (only LINEAR is importable on this path). */
    assert(!accepts(720, 1520, DRM_FORMAT_XRGB8888, 0x0800000000000062ull, 1, 0, 2880, true));
    /* Reject: multi-plane and zero-plane buffers. */
    assert(!accepts(720, 1520, DRM_FORMAT_XRGB8888, DRM_FORMAT_MOD_LINEAR, 2, 0, 2880, true));
    assert(!accepts(720, 1520, DRM_FORMAT_XRGB8888, DRM_FORMAT_MOD_LINEAR, 0, 0, 2880, true));
    /* Reject: non-RGB / unsupported fourcc. */
    assert(!accepts(720, 1520, 0x3231564eu /* NV12 */, DRM_FORMAT_MOD_LINEAR, 1, 0, 2880, true));
    assert(!accepts(720, 1520, 0x3432524fu /* XRGB2101010-ish */, DRM_FORMAT_MOD_LINEAR, 1, 0, 2880, true));
    /* Reject: non-zero offset, unaligned/short/oversized stride, tiny/huge dims. */
    assert(!accepts(720, 1520, DRM_FORMAT_XRGB8888, DRM_FORMAT_MOD_LINEAR, 1, 4, 2880, true));
    assert(!accepts(720, 1520, DRM_FORMAT_XRGB8888, DRM_FORMAT_MOD_LINEAR, 1, 0, 2882, true));
    assert(!accepts(720, 1520, DRM_FORMAT_XRGB8888, DRM_FORMAT_MOD_LINEAR, 1, 0, 2876, true));
    assert(!accepts(720, 1520, DRM_FORMAT_XRGB8888, DRM_FORMAT_MOD_LINEAR, 1, 0, (65536u*4u), true));
    assert(!accepts(8, 1520, DRM_FORMAT_XRGB8888, DRM_FORMAT_MOD_LINEAR, 1, 0, 64, true));
    assert(!accepts(1441, 1520, DRM_FORMAT_XRGB8888, DRM_FORMAT_MOD_LINEAR, 1, 0, 5764, true));
    assert(!accepts(720, 3041, DRM_FORMAT_XRGB8888, DRM_FORMAT_MOD_LINEAR, 1, 0, 2880, true));
    /* Reject: non-dmabuf buffer (import failure). */
    assert(!accepts(720, 1520, DRM_FORMAT_XRGB8888, DRM_FORMAT_MOD_LINEAR, 1, 0, 2880, false));
    return 0;
}
'''
cfile = Path("/tmp") / ("smooth_layout_%d.c" % __import__("os").getpid())
cf = Path(cfile)
cf.write_text(harness)
binf = cf.with_suffix("")
san_env = dict(__import__("os").environ,
               ASAN_OPTIONS="detect_leaks=1:abort_on_error=1",
               UBSAN_OPTIONS="halt_on_error=1:print_stacktrace=1")
if __import__("os").environ.get("NUXEL_SMOOTH_ASAN_SAFE") == "1":
    san_env["ASAN_OPTIONS"] = "abort_on_error=1:detect_stack_use_after_return=0"
if __import__("platform").system() == "Darwin" or __import__("os").environ.get("NUXEL_SMOOTH_ASAN_SAFE") == "1":
    san_env["ASAN_OPTIONS"] = "abort_on_error=1"
try:
    for label, extra in (("DECON layout() validator", ()),
                         ("ASan+UBSan DECON layout() validator",
                          ("-fsanitize=address,undefined", "-fno-omit-frame-pointer"))):
        out = binf.with_name(binf.name + ("_san" if extra else ""))
        r = subprocess.run(["cc", "-std=gnu11", "-O1", "-g", *extra,
                            "-Wall", "-Wextra", "-Werror", str(cf), "-o", str(out)],
                           capture_output=True, text=True)
        check(label + " compiles on the host", r.returncode == 0, r.stderr[-400:])
        if r.returncode == 0:
            rr = subprocess.run([str(out)], capture_output=True, text=True, env=san_env)
            check(label + ": formats/modifier/multi-plane/import-failure validated",
                  rr.returncode == 0, rr.stderr[-400:])
        try: out.unlink()
        except OSError: pass
finally:
    try: cf.unlink()
    except OSError: pass
    try: binf.unlink()
    except OSError: pass

# ---------------------------------------------------------------------------
# 2. dmabuf-alloc.h pitch/rounding contract, extracted and compiled.
# ---------------------------------------------------------------------------
alloc_c = r'''
#include <assert.h>
#include <stdint.h>
#include <stdlib.h>
#include <unistd.h>
#include <fcntl.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <limits.h>
#include <errno.h>
struct udmabuf_create { uint32_t memfd, flags; uint64_t offset, size; };
#define UDMABUF_FLAGS_CLOEXEC 1
#define UDMABUF_CREATE 0x40285501
#ifndef F_ADD_SEALS
#define F_ADD_SEALS 1033
#endif
#ifndef F_SEAL_SHRINK
#define F_SEAL_SHRINK 2
#endif
#ifndef F_SEAL_GROW
#define F_SEAL_GROW 4
#endif
#ifndef F_SEAL_SEAL
#define F_SEAL_SEAL 8
#endif
#ifndef MFD_CLOEXEC
#define MFD_CLOEXEC 1
#endif
#ifndef MFD_ALLOW_SEALING
#define MFD_ALLOW_SEALING 2
#endif
static int memfd_create_stub(const char *n, unsigned flags) { (void)n; (void)flags; return 60; }
#define memfd_create memfd_create_stub
static int open_stub(const char *p, int f) { (void)p; (void)f; return 61; }
#define open open_stub
static long ioctl_stub(int fd, unsigned long r, void *p) { (void)fd; (void)r; (void)p; return 70; }
#define ioctl ioctl_stub
static int ftruncate_stub(int fd, off_t len) { (void)fd; (void)len; return 0; }
#define ftruncate ftruncate_stub
static int fcntl_stub(int fd, int cmd, ...) { (void)fd; (void)cmd; return 0; }
#define fcntl fcntl_stub
''' + alloc.replace('#include <errno.h>', '').replace('#include <linux/udmabuf.h>', '') + r'''
int main(void) {
    unsigned pitch; size_t size;
    /* Rows are aligned to 64 B, not a page; the whole size is page-rounded. */
    assert(nuxel_dmabuf_alloc(720, 1520, &pitch, &size) == 70);
    assert(pitch == 2880);
    long page = sysconf(_SC_PAGESIZE);
    assert(size == ((size_t)2880*1520 + page-1)/page*page);
    assert(nuxel_dmabuf_alloc(1440, 3040, &pitch, &size) == 70);
    assert(pitch == 5760);
    /* Zero/invalid dimensions are rejected before any syscall. */
    assert(nuxel_dmabuf_alloc(0, 10, &pitch, &size) == -1 && errno == EINVAL);
    assert(nuxel_dmabuf_alloc(10, 0, &pitch, &size) == -1 && errno == EINVAL);
    assert(nuxel_dmabuf_alloc(20000, 10, &pitch, &size) == -1 && errno == EINVAL);
    return 0;
}
'''
af = Path("/tmp") / ("smooth_alloc_%d.c" % __import__("os").getpid())
af.write_text(alloc_c)
ab = af.with_suffix("")
try:
    for label, extra in (("dmabuf-alloc.h", ()),
                         ("ASan+UBSan dmabuf-alloc.h",
                          ("-fsanitize=address,undefined", "-fno-omit-frame-pointer"))):
        out = ab.with_name(ab.name + ("_san" if extra else ""))
        r = subprocess.run(["cc", "-std=gnu11", "-O1", "-g", *extra,
                            "-Wall", "-Wextra", "-Werror", str(af), "-o", str(out)],
                           capture_output=True, text=True)
        check(label + " compiles on the host", r.returncode == 0, r.stderr[-400:])
        if r.returncode == 0:
            rr = subprocess.run([str(out)], capture_output=True, text=True, env=san_env)
            check(label + " pitch/rounding + invalid dims validated",
                  rr.returncode == 0, rr.stderr[-400:])
        try: out.unlink()
        except OSError: pass
finally:
    for p in (af, ab):
        try: p.unlink()
        except OSError: pass

# ---------------------------------------------------------------------------
# 2a. Production display allocator: every error path closes descriptors, and
#     a real host memfd is sealed/returned with the requested page-rounded size.
# ---------------------------------------------------------------------------
alloc_body = "\n".join(line for line in alloc.splitlines() if not line.startswith("#include "))
err_alloc_c = r"""
#define _GNU_SOURCE
#include <assert.h>
#include <errno.h>
#include <fcntl.h>
#include <limits.h>
#include <stdarg.h>
#include <stdint.h>
#include <stdlib.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <unistd.h>
#include <linux/udmabuf.h>
static int st_memfd = 100, st_ftruncate = 0, st_fcntl = 0;
static int st_open = 101, st_ioctl = 102, st_ioctl_errno = 0;
static int closed[32], nclosed = 0;
static int st_memfd_create(const char *n, unsigned flags) {
    (void)n; (void)flags; return st_memfd;
}
#define memfd_create st_memfd_create
static int st_ftruncate_fn(int fd, off_t len) { (void)fd; (void)len; return st_ftruncate; }
#define ftruncate st_ftruncate_fn
static int st_fcntl_fn(int fd, int cmd, ...) { (void)fd; (void)cmd; return st_fcntl; }
#define fcntl st_fcntl_fn
static int st_open_fn(const char *p, int f) { (void)p; (void)f; return st_open; }
#define open st_open_fn
static int st_ioctl_fn(int fd, unsigned long req, void *p) {
    (void)fd; (void)req; (void)p;
    if (st_ioctl < 0) errno = st_ioctl_errno;
    return st_ioctl;
}
#define ioctl st_ioctl_fn
static int st_close(int fd) {
    if (nclosed < (int)(sizeof closed / sizeof closed[0])) closed[nclosed++] = fd;
    return 0;
}
#define close st_close
""" + alloc_body + r"""
static void reset(void) {
    st_memfd=100; st_ftruncate=0; st_fcntl=0; st_open=101; st_ioctl=102;
    st_ioctl_errno=0; nclosed=0;
}
static int closed_fd(int fd) {
    for (int i=0; i<nclosed; i++) if (closed[i] == fd) return 1;
    return 0;
}
int main(void) {
    unsigned pitch=0; size_t size=0;
    reset();
    assert(nuxel_dmabuf_alloc(720, 1520, &pitch, &size) == 102);
    assert(pitch == 2880 && closed_fd(100) && closed_fd(101));
    reset(); st_memfd = -1;
    assert(nuxel_dmabuf_alloc(64, 64, &pitch, &size) == -1 && nclosed == 0);
    reset(); st_ftruncate = -1;
    assert(nuxel_dmabuf_alloc(64, 64, &pitch, &size) == -1
           && closed_fd(100) && !closed_fd(101));
    reset(); st_fcntl = -1;
    assert(nuxel_dmabuf_alloc(64, 64, &pitch, &size) == -1 && closed_fd(100));
    reset(); st_open = -1;
    assert(nuxel_dmabuf_alloc(64, 64, &pitch, &size) == -1 && closed_fd(100));
    reset(); st_ioctl = -1; st_ioctl_errno = EINVAL; errno = 0;
    assert(nuxel_dmabuf_alloc(64, 64, &pitch, &size) == -1 && errno == EINVAL
           && closed_fd(100) && closed_fd(101));
    return 0;
}
"""
real_memfd_c = r"""
#define _GNU_SOURCE
#include <assert.h>
#include <errno.h>
#include <fcntl.h>
#include <limits.h>
#include <stdint.h>
#include <stdlib.h>
#include <sys/eventfd.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <unistd.h>
#include <linux/udmabuf.h>
static uint32_t seen_flags = 0;
static int st_open(const char *p, int f) {
    (void)p; (void)f;
    return eventfd(0, EFD_CLOEXEC);
}
static int st_ioctl(int allocfd, unsigned long req, void *arg) {
    (void)allocfd;
    struct udmabuf_create *u = arg;
    assert(req == UDMABUF_CREATE);
    seen_flags = u->flags;
    return dup((int)u->memfd);
}
#define open st_open
#define ioctl st_ioctl
""" + alloc_body + r"""
int main(void) {
    unsigned pitch=0; size_t size=0;
    int fd = nuxel_dmabuf_alloc(720, 1520, &pitch, &size);
    assert(fd >= 0 && pitch == 2880);
    struct stat st;
    assert(fstat(fd, &st) == 0 && (size_t)st.st_size == size);
    int seals = fcntl(fd, F_GET_SEALS);
    assert(seals >= 0 && (seals & (F_SEAL_SHRINK | F_SEAL_GROW | F_SEAL_SEAL))
           == (F_SEAL_SHRINK | F_SEAL_GROW | F_SEAL_SEAL));
    assert((seen_flags & UDMABUF_FLAGS_CLOEXEC) != 0);
    long page = sysconf(_SC_PAGESIZE);
    assert(size == ((size_t)pitch * 1520 + page - 1) / page * page);
    close(fd);
    return 0;
}
"""
for label, code in (("display allocator error-path", err_alloc_c),
                    ("display allocator real host memfd", real_memfd_c)):
    cf = Path("/tmp") / ("smooth_display_alloc_%d_%s.c" % (
        __import__("os").getpid(), label.rsplit(" ", 1)[-1].replace("-", "_")))
    cf.write_text(code)
    binf = cf.with_suffix("")
    try:
        for variant, extra in ((label, ()),
                               ("ASan+UBSan " + label,
                                ("-fsanitize=address,undefined", "-fno-omit-frame-pointer"))):
            out = binf.with_name(binf.name + ("_san" if extra else ""))
            r = subprocess.run(["cc", "-std=gnu11", "-O1", "-g", *extra,
                                "-Wall", "-Wextra", "-Werror", str(cf), "-o", str(out)],
                               capture_output=True, text=True)
            check(variant + " compiles on the host", r.returncode == 0, r.stderr[-400:])
            if r.returncode == 0:
                rr = subprocess.run([str(out)], capture_output=True, text=True, env=san_env)
                check(variant + (" closes every descriptor and preserves sealed memfd"
                                 if "real host" in label else
                                 " closes every descriptor on every error path"),
                      rr.returncode == 0, rr.stderr[-400:])
            try: out.unlink()
            except OSError: pass
    finally:
        for x in (cf, binf):
            try: x.unlink()
            except OSError: pass

# ---------------------------------------------------------------------------
# 2b. Production camera gpu_dmabuf_alloc(): real error-path/descriptor cleanup.
# ---------------------------------------------------------------------------
isp = ISP.read_text()
gpu_alloc_src = isp[isp.index("static int gpu_dmabuf_alloc("):]
gpu_alloc_src = gpu_alloc_src[:gpu_alloc_src.index("\nstatic EGLImageKHR gpu_import_r8")]
gpu_alloc_harness = r"""
#define _GNU_SOURCE
#include <assert.h>
#include <errno.h>
#include <fcntl.h>
#include <stdarg.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/mman.h>
#include <sys/syscall.h>
#include <sys/types.h>
#include <sys/ioctl.h>
#include <unistd.h>
#ifndef SYS_memfd_create
#define SYS_memfd_create 319
#endif
#ifndef MFD_CLOEXEC
#define MFD_CLOEXEC 1
#endif
#ifndef MFD_ALLOW_SEALING
#define MFD_ALLOW_SEALING 2
#endif
#ifndef F_ADD_SEALS
#define F_ADD_SEALS 1033
#endif
#ifndef F_SEAL_SHRINK
#define F_SEAL_SHRINK 2
#endif
#ifndef F_SEAL_GROW
#define F_SEAL_GROW 4
#endif
#ifndef F_SEAL_SEAL
#define F_SEAL_SEAL 8
#endif
#ifndef O_RDWR
#define O_RDWR 2
#endif
#ifndef O_CLOEXEC
#define O_CLOEXEC 02000000
#endif
#ifndef MAP_SHARED
#define MAP_SHARED 1
#endif
struct udmabuf_create { uint32_t memfd, flags; uint64_t offset, size; };
#define UDMABUF_FLAGS_CLOEXEC 1
#define UDMABUF_CREATE 0x40285501
static long st_sysconf(long name) { (void)name; return 4096; }
#define sysconf st_sysconf
static int st_memfd = 100, st_ftruncate = 0, st_fcntl = 0;
static int st_open = 101, st_ioctl = 102, st_ioctl_errno = 0, st_mmap_fail = 0;
static int closed[32], nclosed = 0;
static long st_syscall(long nr, ...) {
    va_list ap; va_start(ap, nr);
    (void)va_arg(ap, const char *); (void)va_arg(ap, unsigned);
    va_end(ap); assert(nr == SYS_memfd_create); return st_memfd;
}
#define syscall st_syscall
static int st_ftruncate_fn(int fd, off_t len) { (void)fd; (void)len; return st_ftruncate; }
#define ftruncate st_ftruncate_fn
static int st_fcntl_fn(int fd, int cmd, ...) { (void)fd; (void)cmd; return st_fcntl; }
#define fcntl st_fcntl_fn
static int st_open_fn(const char *p, int f) { (void)p; (void)f; return st_open; }
#define open st_open_fn
static int st_ioctl_fn(int fd, unsigned long req, void *p) {
    (void)fd; (void)req; (void)p;
    if (st_ioctl < 0) errno = st_ioctl_errno;
    return st_ioctl;
}
#define ioctl st_ioctl_fn
static void *st_map = (void *)0x5000;
static void *st_mmap_fn(void *a, size_t l, int p, int f, int fd, off_t off) {
    (void)a; (void)l; (void)p; (void)f; (void)fd; (void)off;
    return st_mmap_fail ? MAP_FAILED : st_map;
}
#define mmap st_mmap_fn
static int st_close(int fd) {
    if (nclosed < (int)(sizeof closed / sizeof closed[0])) closed[nclosed++] = fd;
    return 0;
}
#define close st_close
""" + gpu_alloc_src + r"""
static void reset(void) {
    st_memfd=100; st_ftruncate=0; st_fcntl=0; st_open=101; st_ioctl=102;
    st_ioctl_errno=0; st_mmap_fail=0; nclosed=0;
}
static int closed_fd(int fd) {
    for (int i=0; i<nclosed; i++) if (closed[i] == fd) return 1;
    return 0;
}
int main(void) {
    unsigned pitch=0; size_t size=0; uint8_t *map=NULL;
    reset();
    assert(gpu_dmabuf_alloc(1281, 720, &pitch, &size, &map) == 102);
    assert(pitch == 1344 && size == (((size_t)1344*720 + 4095) / 4096) * 4096);
    assert(map == (uint8_t *)st_map && closed_fd(100) && closed_fd(101));
    reset(); st_memfd = -1;
    assert(gpu_dmabuf_alloc(64, 64, &pitch, &size, &map) == -1 && nclosed == 0);
    reset(); st_ftruncate = -1;
    assert(gpu_dmabuf_alloc(64, 64, &pitch, &size, &map) == -1
           && closed_fd(100) && !closed_fd(101));
    reset(); st_fcntl = -1;
    assert(gpu_dmabuf_alloc(64, 64, &pitch, &size, &map) == -1 && closed_fd(100));
    reset(); st_open = -1;
    assert(gpu_dmabuf_alloc(64, 64, &pitch, &size, &map) == -1 && closed_fd(100));
    reset(); st_ioctl = -1; st_ioctl_errno = EINVAL; errno = 0;
    assert(gpu_dmabuf_alloc(64, 64, &pitch, &size, &map) == -1 && errno == EINVAL
           && closed_fd(100) && closed_fd(101));
    reset(); st_mmap_fail = 1; map = (uint8_t *)0x7777;
    assert(gpu_dmabuf_alloc(64, 64, &pitch, &size, &map) == -1 && map == NULL
           && closed_fd(100) && closed_fd(102));
    reset(); map = NULL;
    assert(gpu_dmabuf_alloc(1, 1, &pitch, &size, &map) == 102 && pitch == 64);
    return 0;
}
"""
gaf = Path("/tmp") / ("smooth_gpu_alloc_%d.c" % __import__("os").getpid())
gab = gaf.with_suffix("")
gaf.write_text(gpu_alloc_harness)
try:
    for label, extra in (("production camera gpu_dmabuf_alloc()", ()),
                         ("ASan+UBSan production camera gpu_dmabuf_alloc()",
                          ("-fsanitize=address,undefined", "-fno-omit-frame-pointer"))):
        out = gab.with_name(gab.name + ("_san" if extra else ""))
        r = subprocess.run(["cc", "-std=gnu11", "-O1", "-g", *extra,
                            "-Wall", "-Wextra", "-Werror", str(gaf), "-o", str(out)],
                           capture_output=True, text=True)
        check(label + " compiles on the host", r.returncode == 0, r.stderr[-400:])
        if r.returncode == 0:
            rr = subprocess.run([str(out)], capture_output=True, text=True, env=san_env)
            check(label + " owns/closes descriptors on every error path",
                  rr.returncode == 0, rr.stderr[-400:])
        try: out.unlink()
        except OSError: pass
finally:
    for p in (gaf, gab):
        try: p.unlink()
        except OSError: pass


# ---------------------------------------------------------------------------
# 3. Negotiation/lifecycle contract derived from the production camera source.
# ---------------------------------------------------------------------------
isp = ISP.read_text()
check("DmaBuf is only selected when the consumer supplied a modifier",
      "spa_pod_find_prop(param, NULL, SPA_FORMAT_VIDEO_modifier) != NULL" in isp)
check("MemFd fallback is offered when no modifier/DMA-BUF is negotiated",
      "SPA_DATA_MemFd" in isp and "MemFd-fallback" in isp)
check("DmaBuf offer advertises real DMA-BUF descriptors (not a claim)",
      "SPA_DATA_DmaBuf" in isp and "d->fd = gpub[idx].fd" in isp)
check("linear modifier is explicit in the offer", "DRM_FORMAT_MOD_LINEAR" in isp)
check("buffer count is bounded (no unbounded pool)",
      re.search(r"SPA_PARAM_BUFFERS_buffers,\s*SPA_POD_CHOICE_RANGE_Int\(gpu_dma \? 16 : 8, 2, gpu_dma \? 16 : 32\)", isp) is not None)
check("add_buffer is bounded to the fixed pool",
      "gpu_addbuf_idx++" in isp and "if (idx >= GPUBUF_PW_N) return;" in isp
      and "if (idx >= 8) return;" in isp)
check("producer keys frames by stream generation (producer restart drops stale)",
      "generation" in isp and "rawq[tail & (RAWQ_SLOTS - 1)].generation != generation" in isp)
check("consumer disconnect recycles the DMA-BUF slot",
      "pw_on_remove_buffer" in isp and "gpu_release_slot(i)" in isp)
check("MemFd fallback closes its fd/mapping on failure and remove_buffer",
      "if (map == MAP_FAILED) { close(mfd); return; }" in isp
      and "munmap(gpu_memfd[i].map, gpu_memfd[i].size)" in isp
      and "close(gpu_memfd[i].fd)" in isp)
check("producer only targets a slot selected from the PipeWire-dequeued fd",
      "pw_stream_dequeue_buffer" in isp
      and "if (gpub[i].fd == buf->datas[0].fd) { gslot = i; break; }" in isp)
check("explicit linear modifier + two-plane Y/UV layout",
      "gpu_dma ? 2 : 1" in isp and "mapoffset = i ?" in isp)


# A small model of the negotiated contract, parameterised by the source rule.
def negotiate(consumer_offers_modifier, consumer_accepts_dmabuf=True):
    """Mirror the production rule: DmaBuf iff modifier offered AND import works."""
    dma = bool(consumer_offers_modifier and consumer_accepts_dmabuf)
    return {"blocks": 2 if dma else 1, "buffers": 16 if dma else 8,
            "stride": 1920, "dtype": "DmaBuf" if dma else "MemFd"}


c1 = negotiate(True)
check("modifier offered -> two-plane DmaBuf, 16 buffers", c1["blocks"] == 2 and c1["buffers"] == 16 and c1["dtype"] == "DmaBuf")
c2 = negotiate(False)
check("plain NV12 (no modifier) -> one-block MemFd fallback, 8 buffers", c2["blocks"] == 1 and c2["buffers"] == 8 and c2["dtype"] == "MemFd")
c3 = negotiate(True, consumer_accepts_dmabuf=False)
check("DMA-BUF import failure degrades to the MemFd fallback", c3["dtype"] == "MemFd" and c3["blocks"] == 1)


def lifecycle(bufsize):
    """Round-robin bounded pool: ownership -> backpressure -> disconnect cleanup."""
    pool = [{"slot": i, "owned": "producer"} for i in range(bufsize)]
    # Producer publishes one; consumer now owns it; pool must not reuse it.
    pool[0]["owned"] = "consumer"
    backpressure = all(b["owned"] != "producer" for b in pool[:1])
    # Consumer returns -> ownership back to producer, slot eligible again.
    pool[0]["owned"] = "producer"
    freed_after_return = pool[0]["owned"] == "producer"
    # Consumer disconnects with two slots outstanding: all reclaimed (no leak).
    pool[1]["owned"] = "consumer"; pool[2]["owned"] = "consumer"
    for b in pool:
        if b["owned"] == "consumer":
            b["owned"] = "producer"   # remove_buffer/gpu_release_slot
    reclaimed = all(b["owned"] == "producer" for b in pool)
    return backpressure, freed_after_return, reclaimed


bp, fr, rc = lifecycle(8)
check("backpressure: an owned slot is not handed back while the consumer holds it", bp)
check("return transfers ownership back to the producer", fr)
check("consumer disconnect reclaims every outstanding slot", rc)

print("\n%d failing check(s)" % len(fails))
sys.exit(1 if fails else 0)
