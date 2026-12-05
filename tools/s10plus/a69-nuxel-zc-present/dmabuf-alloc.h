/* Linear RGB allocation shared by production and diagnostics. No CPU mapping.
 * Rows need pixel/DPP alignment, not page alignment; only UDMABUF_CREATE's
 * offset and allocation size need page alignment. src.f_w must be pitch / 4.
 */
#ifndef NUXEL_DMABUF_ALLOC_H
#define NUXEL_DMABUF_ALLOC_H
#include <errno.h>
#include <fcntl.h>
#include <limits.h>
#include <stdint.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <unistd.h>
#include <linux/udmabuf.h>
static inline int nuxel_dmabuf_alloc(unsigned w, unsigned h,
    unsigned *pitch, size_t *size) {
  long page = sysconf(_SC_PAGESIZE);
  if (!w || !h || w > 16384 || h > 16384 || page <= 0) {
    errno = EINVAL; return -1;
  }
  *pitch = (w * 4 + 63) & ~63u;
  *size = ((size_t)*pitch * h + page - 1) / page * page;
  int memfd = memfd_create("nuxel-display", MFD_CLOEXEC | MFD_ALLOW_SEALING);
  if (memfd < 0) return -1;
  int allocfd = -1, fd = -1;
  if (ftruncate(memfd, *size) < 0 ||
      fcntl(memfd, F_ADD_SEALS, F_SEAL_SHRINK | F_SEAL_GROW | F_SEAL_SEAL) < 0) goto out;
  allocfd = open("/dev/udmabuf", O_RDWR | O_CLOEXEC);
  if (allocfd < 0) goto out;
  struct udmabuf_create req = { .memfd = memfd, .flags = UDMABUF_FLAGS_CLOEXEC,
    .size = *size };
  fd = ioctl(allocfd, UDMABUF_CREATE, &req);
out:;
  int saved = errno;
  if (allocfd >= 0) close(allocfd);
  close(memfd);
  errno = saved;
  return fd;
}
#endif
