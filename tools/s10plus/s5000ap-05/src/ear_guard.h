/* SPDX-License-Identifier: GPL-2.0-only
 * One owner-approved GUI attempt. Only the root daemon can read its private
 * runtime directory. A failed attempt consumes the permit too. */
#ifndef NUXEL_EAR_GUARD_H
#define NUXEL_EAR_GUARD_H
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <fcntl.h>
#include <sys/stat.h>
#include <unistd.h>

static bool ear_take_permit(const char *path, const char *app, const char *number,
                            uint64_t now_ms)
{
    int fd = open(path, O_RDONLY | O_NOFOLLOW | O_CLOEXEC | O_NONBLOCK);
    if (fd < 0) return false;
    struct stat st;
    char data[96], canonical[96];
    bool ok = unlink(path) == 0 && !fstat(fd, &st) && S_ISREG(st.st_mode)
        && st.st_uid == geteuid() && !(st.st_mode & 077) && st.st_nlink == 0;
    ssize_t n = ok ? read(fd, data, sizeof data - 1) : -1;
    close(fd);
    if (n <= 0 || n != st.st_size || !number || strcmp(number, "1200")) return false;
    data[n] = 0;
    unsigned long long issued;
    if (sscanf(data, "%16llu", &issued) != 1 || issued > now_ms ||
        now_ms - issued >= 90000) return false;
    int len = snprintf(canonical, sizeof canonical, "%llu %ld %s\n",
                       issued, (long)getpid(), app);
    return len == n && len < (int)sizeof canonical && !memcmp(data, canonical, n);
}
#endif
