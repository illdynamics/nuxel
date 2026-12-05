#define _GNU_SOURCE
#include <assert.h>
#include <errno.h>
#include <poll.h>
#include <sys/ioctl.h>
#include <linux/sync_file.h>
static int poll_result, poll_errno, info_result, info_errno, status;
static short events;
static int fake_poll(struct pollfd *p,nfds_t n,int timeout) {
  assert(n==1 && timeout==0 && p->events==POLLIN);
  p->revents=events; errno=poll_errno; return poll_result;
}
static int fake_ioctl(int fd,unsigned long request,struct sync_file_info *info) {
  assert(fd==7 && request==SYNC_IOC_FILE_INFO);
  info->status=status; errno=info_errno; return info_result;
}
#define poll fake_poll
#define ioctl fake_ioctl
#include "../../tools/s10plus/a69-nuxel-zc-present/present-fence.h"
int main(void) {
  assert(nuxel_fence_status(-1)==-1 && errno==EBADF);
  assert(nuxel_fence_status(7)==0);
  poll_result=-1; poll_errno=EINTR; assert(nuxel_fence_status(7)==0);
  poll_errno=EIO; assert(nuxel_fence_status(7)==-1);
  poll_result=1;
  short errors[]={POLLERR,POLLHUP,POLLNVAL,POLLIN|POLLERR};
  for (unsigned i=0;i<sizeof errors/sizeof errors[0];i++) { events=errors[i]; assert(nuxel_fence_status(7)==-1); }
  events=POLLIN; info_result=-1; info_errno=EINTR; assert(nuxel_fence_status(7)==0);
  info_errno=ENOTTY; assert(nuxel_fence_status(7)==-1);
  info_result=0; status=-EIO; assert(nuxel_fence_status(7)==-1);
  status=0; assert(nuxel_fence_status(7)==0);
  status=1; assert(nuxel_fence_status(7)==1);
  return 0;
}
