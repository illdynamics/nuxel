/* Shared lifetime-held ownership of the physical Samsung panel.
 * Never unlink this inode: that would allow two independent flock owners.
 * The PID is diagnostic only; the kernel lock is authoritative.
 */
#ifndef NUXEL_DISPLAY_OWNER_H
#define NUXEL_DISPLAY_OWNER_H
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <sys/file.h>
#include <unistd.h>
static inline int nuxel_display_acquire(const char *path) {
  int fd = open(path, O_RDWR | O_CREAT | O_CLOEXEC | O_NOFOLLOW, 0644);
  if (fd < 0) return -1;
  if (flock(fd, LOCK_EX | LOCK_NB) < 0) goto fail;
  char pid[32];
  int len = snprintf(pid, sizeof pid, "%ld\n", (long)getpid());
  if (ftruncate(fd, 0) < 0 || pwrite(fd, pid, len, 0) != len) goto fail;
  return fd;
fail:;
  int saved = errno;
  close(fd);
  errno = saved;
  return -1;
}
static inline void nuxel_display_release(int *fd) {
  if (*fd >= 0) { close(*fd); *fd = -1; }
}
#endif
