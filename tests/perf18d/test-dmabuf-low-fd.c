/* Native hardware diagnostic: valid fd 0 through SCM_RIGHTS and EGL import.
 * Does not touch display ownership, stdio of another process or app content. */
#define main import_stress_main
#include "../../tools/s10plus/a69-nuxel-zc-present/diag/nuxel-dmabuf-import-stress.c"
#undef main
#include <assert.h>
#include <sys/socket.h>
#include <sys/stat.h>
#include <dirent.h>
static unsigned count_fds(void) {
  DIR *d=opendir("/proc/self/fd");assert(d);unsigned n=0;
  while(readdir(d))n++;closedir(d);return n;
}
int main(void) {
  PFNEGLGETPLATFORMDISPLAYEXTPROC get_display=(void*)eglGetProcAddress("eglGetPlatformDisplayEXT");
  peglCreateImageKHR=(void*)eglGetProcAddress("eglCreateImageKHR");
  peglDestroyImageKHR=(void*)eglGetProcAddress("eglDestroyImageKHR");
  assert(get_display && peglCreateImageKHR && peglDestroyImageKHR);
  EGLDisplay dpy=get_display(EGL_PLATFORM_SURFACELESS_MESA,EGL_DEFAULT_DISPLAY,NULL);
  assert(eglInitialize(dpy,NULL,NULL));
  unsigned stride;size_t bytes;
  int original=alloc_udmabuf(W,H,&stride,&bytes);assert(original>=3);
  struct stat before,after;assert(fstat(original,&before)==0);
  assert(lseek(original,0,SEEK_END)==(off_t)bytes);
  int saved=fcntl(0,F_DUPFD_CLOEXEC,3);assert(saved>=3);
  int pair[2];assert(socketpair(AF_UNIX,SOCK_DGRAM|SOCK_CLOEXEC,0,pair)==0);
  unsigned baseline=count_fds();
  for(int i=0;i<1000;i++) {
    char byte=0,control[CMSG_SPACE(sizeof(int))]={0};
    struct iovec vec={&byte,1};
    struct msghdr msg={.msg_iov=&vec,.msg_iovlen=1,.msg_control=control,.msg_controllen=sizeof control};
    struct cmsghdr *c=CMSG_FIRSTHDR(&msg);c->cmsg_level=SOL_SOCKET;c->cmsg_type=SCM_RIGHTS;c->cmsg_len=CMSG_LEN(sizeof(int));
    memcpy(CMSG_DATA(c),&original,sizeof original);assert(sendmsg(pair[0],&msg,0)==1);
    close(0);memset(control,0,sizeof control);msg.msg_controllen=sizeof control;
    assert(recvmsg(pair[1],&msg,MSG_CMSG_CLOEXEC)==1);
    int received=-1;memcpy(&received,CMSG_DATA(CMSG_FIRSTHDR(&msg)),sizeof received);assert(received==0);
    assert(fstat(received,&after)==0 && before.st_ino==after.st_ino && before.st_dev==after.st_dev);
    assert(lseek(received,0,SEEK_END)==(off_t)bytes);
    EGLImageKHR image=import_dmabuf(dpy,received,stride,W,H);
    if(image==EGL_NO_IMAGE_KHR){fprintf(stderr,"low fd EGL failure 0x%x iteration=%d\n",eglGetError(),i);return 1;}
    assert(peglDestroyImageKHR(dpy,image));
    int hoisted=fcntl(received,F_DUPFD_CLOEXEC,3);assert(hoisted>=3);close(received);
    assert(fstat(hoisted,&after)==0 && before.st_ino==after.st_ino);
    image=import_dmabuf(dpy,hoisted,stride,W,H);assert(image!=EGL_NO_IMAGE_KHR);
    assert(peglDestroyImageKHR(dpy,image));close(hoisted);assert(dup2(saved,0)==0);
    assert(count_fds()==baseline);
  }
  close(original);close(saved);close(pair[0]);close(pair[1]);eglTerminate(dpy);
  printf("PASS 1000 fd-0 SCM_RIGHTS transfers; 2000 EGL imports; stable inode, size and FD count\n");
}
