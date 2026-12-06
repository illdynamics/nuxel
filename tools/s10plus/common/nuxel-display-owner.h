/* Shared lifetime-held ownership of the physical Samsung panel.
 *
 * flock on a permanent inode is the sole ownership authority. The PID stored
 * inside is diagnostic metadata: PID reuse, process names and stale contents
 * cannot grant or deny ownership. Process exit releases the kernel lock.
 * Never unlink the inode: doing so would spawn independent flock owners.
 */
#ifndef NUXEL_DISPLAY_OWNER_H
#define NUXEL_DISPLAY_OWNER_H
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <string.h>
#include <sys/file.h>
#include <unistd.h>

static inline int nuxel_display_acquire(const char *path) {
  int fd = open(path, O_RDWR | O_CREAT | O_CLOEXEC | O_NOFOLLOW, 0644);
  if (fd < 0) return -1;

  if (flock(fd, LOCK_EX | LOCK_NB) < 0) {
    int saved = errno; close(fd); errno = saved; return -1;
  }

  char pid[32];
  int len = snprintf(pid, sizeof pid, "%ld\n", (long)getpid());
  if (ftruncate(fd, 0) < 0 || pwrite(fd, pid, len, 0) != len) {
    int saved = errno; close(fd); errno = saved; return -1;
  }
  return fd;
}
static inline void nuxel_display_release(int *fd) {
  if (*fd >= 0) { close(*fd); *fd = -1; }
}
#endif
