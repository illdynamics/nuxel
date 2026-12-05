/* Shared lifetime-held ownership of the physical Samsung panel.
 *
 * Two independent mechanisms guard /dev/fb0 and the DECON presentation path:
 *   1. flock(LOCK_EX|LOCK_NB) on the lock inode — kernel-authoritative, used by
 *      the native nuxel-decon backend and any flock-aware writer.
 *   2. A plain-file PID record (readable via `cat`) that nuxel-wl-fb and the
 *      CPU screencopy bridge also honor by PID/comm-name identity.
 *
 * PERF18D (DEFECT R): both mechanisms MUST be honored by every writer, or a
 * process that holds only one can spuriously overwrite the other's ownership.
 * The native backend therefore (a) takes flock, and (b) verifies no live Nuxel
 * framebuffer writer already owns the PID record before claiming it. This makes
 * native-DECON Phoc and the CPU bridge mutually exclusive in both directions.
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

/* comm names known to hold the panel as a framebuffer writer. */
static inline int nuxel_comm_is_fb_writer(const char *comm) {
  if (!comm) return 0;
  static const char *names[] = {
    "nuxel-wl-fb", "nuxel-anim", "nuxel-fb-phone", "nuxel-verbose",
    "phoc",        /* native nuxel-decon backend (Phoc is the DECON owner) */
    NULL
  };
  for (int i = 0; names[i]; i++)
    if (strstr(comm, names[i])) return 1;
  return 0;
}

static inline int nuxel_display_acquire(const char *path) {
  int fd = open(path, O_RDWR | O_CREAT | O_CLOEXEC | O_NOFOLLOW, 0644);
  if (fd < 0) return -1;

  /* Refuse if a live, recognized Nuxel framebuffer writer already owns the
   * panel per the plain-file PID record (matches nuxel-wl-fb semantics). */
  {
    char buf[64] = {0};
    ssize_t n = pread(fd, buf, sizeof(buf) - 1, 0);
    if (n > 0) {
      long pid = strtol(buf, NULL, 10);
      if (pid > 0 && pid != (long)getpid()) {
        char commpath[64], comm[64] = {0};
        snprintf(commpath, sizeof commpath, "/proc/%ld/comm", pid);
        int cfd = open(commpath, O_RDONLY | O_CLOEXEC);
        if (cfd >= 0) {
          ssize_t m = read(cfd, comm, sizeof(comm) - 1);
          close(cfd);
          if (m > 0 && nuxel_comm_is_fb_writer(comm)) {
            close(fd);
            errno = EBUSY;
            return -1;
          }
        }
      }
    }
  }

  if (flock(fd, LOCK_EX | LOCK_NB) < 0) { close(fd); return -1; }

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
