/* SPDX-License-Identifier: GPL-2.0-only
 * Linux linker wrappers for ordinary memory lifetime tests. All device opens
 * and ioctls are intercepted; no real device or secure-world operations.
 */
#define _GNU_SOURCE
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <unistd.h>
#include <stdarg.h>
#include <assert.h>
#include <string.h>
#include "teegris-client.h"

static unsigned opens, closes, maps, unmaps, releases;
static int reject_registration;
static struct tg_mem_register registration;
static _Alignas(4096) unsigned char memory[16384];
int __wrap_open(const char *path, int flags, ...)
{
    (void)flags;
    assert(strcmp(path, "/dev/tzdev") == 0);
    ++opens;
    return 42;
}
int __wrap_close(int fd) { assert(fd == 42); ++closes; return 0; }
long __wrap_sysconf(int name) { assert(name == _SC_PAGESIZE); return 4096; }
void *__wrap_mmap(void *addr, size_t len, int prot, int flags, int fd, off_t off)
{
    (void)addr; (void)prot; (void)flags; (void)fd; (void)off;
    assert(len && len <= sizeof(memory)); ++maps; return memory;
}
int __wrap_munmap(void *addr, size_t len)
{
    assert(addr == memory && len == 64); ++unmaps; return 0;
}
int __wrap_ioctl(int fd, unsigned long request, ...)
{
    assert(fd == 42);
    va_list ap; va_start(ap, request);
    int result;
    if (request == TG_IOC_MEM_REGISTER) {
        registration = *va_arg(ap, struct tg_mem_register *);
        result = reject_registration ? -1 : 7;
    } else {
        assert(request == TG_IOC_MEM_RELEASE);
        assert(va_arg(ap, int) == 7);
        ++releases; result = 0;
    }
    va_end(ap); return result;
}
int main(void)
{
    tg_context ctx = {0};
    tg_shmem external = { .buffer = memory + 8, .size = 4096, .flags = 1 };
    assert(tg_register_shared_memory(&ctx, &external) == TG_SUCCESS);
    assert(registration.size == 8192 && registration.ptr == (uintptr_t)memory);
    void *handle = external.imp;
    assert(tg_allocate_shared_memory(&ctx, &external) == TG_ERROR_BAD_STATE);
    assert(external.imp == handle && external.buffer == memory + 8 && maps == 0);
    tg_release_shared_memory(&external);
    assert(external.imp == NULL && external.buffer == memory + 8 && unmaps == 0);
    tg_release_shared_memory(&external);
    assert(releases == 1 && closes == 1);
    tg_shmem invalid = { .buffer = memory + 8, .size = SIZE_MAX, .flags = 1 };
    assert(tg_register_shared_memory(&ctx, &invalid) == TG_ERROR_BAD_PARAMETERS && opens == 1);

    /* A partial reference whose uint32 offset+size wraps must be rejected in
     * 64-bit arithmetic before any wire request is emitted. */
    {
        unsigned before_releases = releases, before_closes = closes;
        tg_shmem region = { .buffer = memory, .size = 4096, .flags = 1 };
        assert(tg_register_shared_memory(&ctx, &region) == TG_SUCCESS);
        tg_session bogus = { .imp = &ctx }; /* never dereferenced on marshal reject */
        tg_operation badop = {0};
        badop.param_types = TG_PARAM_TYPES(TG_MEMREF_PARTIAL_INPUT, 0, 0, 0);
        badop.params[0].regmemref.parent = &region;
        badop.params[0].regmemref.offset = UINT32_MAX;
        badop.params[0].regmemref.size = 2;
        uint32_t origin = 0;
        assert(tg_invoke_command(&bogus, 0, &badop, &origin) == TG_ERROR_BAD_PARAMETERS);
        tg_release_shared_memory(&region);
        assert(releases == before_releases + 1 && closes == before_closes + 1);
    }
    tg_shmem allocated = { .size = 64, .flags = 1 };
    assert(tg_allocate_shared_memory(&ctx, &allocated) == TG_SUCCESS);
    assert(allocated.buffer == memory && maps == 1);
    assert(tg_allocate_shared_memory(&ctx, &allocated) == TG_ERROR_BAD_STATE && maps == 1);
    tg_release_shared_memory(&allocated);
    assert(!allocated.buffer && !allocated.imp && unmaps == 1);
    tg_release_shared_memory(&allocated);
    assert(unmaps == 1 && releases == 3 && closes == 3);
    reject_registration = 1;
    assert(tg_allocate_shared_memory(&ctx, &allocated) == TG_ERROR_COMMUNICATION);
    assert(!allocated.buffer && !allocated.imp && maps == 2 && unmaps == 2 && closes == 4);
    assert(opens == 4 && releases == 3);
    return 0;
}
