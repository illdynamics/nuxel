#ifndef NUXEL_PRESENT_FENCE_H
#define NUXEL_PRESENT_FENCE_H
#include <errno.h>
#include <poll.h>
#include <string.h>
#include <sys/ioctl.h>
#include <linux/sync_file.h>
/* 1 complete; 0 pending; -1 invalid/failed. EINTR is pending, never success.
 * Caller owns the descriptor and deadline. This helper never closes it. */
static inline int nuxel_fence_status(int fd) {
  if (fd < 0) { errno = EBADF; return -1; }
  struct pollfd p = { .fd = fd, .events = POLLIN };
  int n = poll(&p, 1, 0);
  if (n < 0) return errno == EINTR ? 0 : -1;
  if (!n) return 0;
  if (p.revents & (POLLERR | POLLHUP | POLLNVAL)) { errno = EIO; return -1; }
  if (!(p.revents & POLLIN)) return 0;
  struct sync_file_info info = {0};
  if (ioctl(fd, SYNC_IOC_FILE_INFO, &info) < 0) return errno == EINTR ? 0 : -1;
  if (info.status < 0) { errno = EIO; return -1; }
  return info.status == 1 ? 1 : 0;
}
#endif
