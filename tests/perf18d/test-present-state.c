#define _GNU_SOURCE
#include <assert.h>
#include <stdlib.h>
#include <sys/wait.h>
#include <sys/stat.h>
#include <string.h>
#include "../../tools/s10plus/a69-nuxel-zc-present/present-state.h"
#include "../../tools/s10plus/common/nuxel-display-owner.h"

static void lifecycle(void) {
  struct slot_lifecycle slots[3]={0};
  struct slot_lifecycle *front=NULL;
  for (uint64_t frame=1;frame<=10000;frame++) {
    struct slot_lifecycle *next=&slots[frame%3];
    assert(slot_begin(next,frame,7,3));
    assert(!slot_begin(next,frame+1,7,3));
    assert(!slot_submit(next,7,3)); /* Producer incomplete. */
    slot_release(next); /* release alone does not establish producer completion. */
    assert(!slot_submit(next,7,3));
    assert(slot_produced(next));
    assert(!slot_submit(next,6,3)); /* stale lock */
    assert(!slot_submit(next,7,2)); /* stale wake */
    assert(slot_submit(next,7,3));
    assert(!slot_retire(next,front,0)); /* timeout/pending */
    assert(next->state==SLOT_QUEUED);
    if (front) assert(front->state==SLOT_DISPLAY_OWNED);
    assert(!slot_retire(next,front,-1)); /* error */
    assert(!slot_begin(next,frame+1,7,3));
    assert(slot_retire(next,front,1));
    if (front) assert(front->state==SLOT_FREE);
    front=next;
    assert(!slot_begin(front,frame+1,7,3)); /* The new front remains owned! */
    assert(slot_wake_confirmed(front,7,3,frame));
    assert(!slot_wake_confirmed(front,7,4,frame));
    assert(!slot_wake_confirmed(front,8,3,frame));
    assert(!slot_wake_confirmed(front,7,3,frame+1));
  }
  assert(slot_retire(NULL,front,1)); /* Color replacement retires last front. */
  assert(front->state==SLOT_FREE);
  struct slot_lifecycle s={0};
  assert(slot_begin(&s,1,1,1)); assert(slot_cancel(&s));
  assert(!slot_begin(&s,2,1,1));
  slot_release(&s); assert(s.state==SLOT_CANCELLED);
  assert(slot_cancel_done(&s)); assert(slot_begin(&s,2,1,1));
  assert(slot_produced(&s)); assert(slot_submit(&s,1,1));
  assert(slot_retire(&s,NULL,1));
  assert(slot_retire(NULL,&s,1)); assert(s.state==SLOT_RETIRED);
  slot_release(&s); assert(s.state==SLOT_FREE);
  s.state=SLOT_QUARANTINED;
  assert(!slot_begin(&s,3,1,1)); assert(!slot_cancel_done(&s));
}
static void ownership(void) {
  char path[]="/tmp/nuxel-owner-test-XXXXXX";
  int tmp=mkstemp(path); assert(tmp>=0); close(tmp);
  int fd=nuxel_display_acquire(path); assert(fd>=0);
  struct stat before, after; assert(fstat(fd,&before)==0);
  pid_t child=fork(); assert(child>=0);
  if (!child) {
    close(fd); /* Child must not keep an inherited reference to the lock. */
    assert(nuxel_display_acquire(path)<0); _exit(0);
  }
  int status; assert(waitpid(child,&status,0)==child && status==0);
  nuxel_display_release(&fd); assert(fd==-1);
  assert(access(path,F_OK)==0); /* Never unlink the shared lock inode. */
  fd=nuxel_display_acquire(path); assert(fd>=0);
  assert(fstat(fd,&after)==0 && before.st_ino==after.st_ino);
  nuxel_display_release(&fd);
  /* Metadata naming a live parent does not block the child once flock is
   * released. Its exit also releases ownership without unlinking the inode. */
  child=fork(); assert(child>=0);
  if (!child) { assert(nuxel_display_acquire(path)>=0); _exit(0); }
  assert(waitpid(child,&status,0)==child && status==0);
  fd=nuxel_display_acquire(path); assert(fd>=0);
  assert(fstat(fd,&after)==0 && before.st_ino==after.st_ino);
  nuxel_display_release(&fd); unlink(path);
}
int main(void) { lifecycle(); ownership(); puts("PASS persistent lifecycle, generations, cancellation, ownership"); }
