#define _GNU_SOURCE
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <fcntl.h>
#include <unistd.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <time.h>
#include <linux/videodev2.h>
#include <openssl/sha.h>
static double now(void){struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);return t.tv_sec+t.tv_nsec/1e9;}
int main(int argc,char**argv){
  const char*dev=argc>1?argv[1]:"/dev/video0"; int w=2016,h=1512;
  int fd=open(dev,O_RDWR|O_NONBLOCK); if(fd<0){perror("open");return 1;}
  struct v4l2_format f={0}; f.type=V4L2_BUF_TYPE_VIDEO_CAPTURE; f.fmt.pix.width=w; f.fmt.pix.height=h; f.fmt.pix.pixelformat=V4L2_PIX_FMT_SGRBG10; f.fmt.pix.field=V4L2_FIELD_NONE;
  ioctl(fd,VIDIOC_S_FMT,&f);
  struct v4l2_requestbuffers r={0}; r.count=4; r.type=V4L2_BUF_TYPE_VIDEO_CAPTURE; r.memory=V4L2_MEMORY_MMAP;
  ioctl(fd,VIDIOC_REQBUFS,&r);
  struct v4l2_buffer b={0}; b.type=V4L2_BUF_TYPE_VIDEO_CAPTURE; b.memory=V4L2_MEMORY_MMAP; b.index=0;
  ioctl(fd,VIDIOC_QUERYBUF,&b);
  void*m=mmap(NULL,b.length,PROT_READ|PROT_WRITE,MAP_SHARED,fd,b.m.offset);
  struct v4l2_exportbuffer eb={0}; eb.type=V4L2_BUF_TYPE_VIDEO_CAPTURE; eb.index=0; eb.plane=0; eb.flags=O_CLOEXEC|O_RDONLY;
  int erc=ioctl(fd,VIDIOC_EXPBUF,&eb);
  void *dm = erc==0 ? mmap(NULL,b.length,PROT_READ,MAP_SHARED,eb.fd,0) : MAP_FAILED;
  ioctl(fd,VIDIOC_QBUF,&b);
  unsigned type=V4L2_BUF_TYPE_VIDEO_CAPTURE; ioctl(fd,VIDIOC_STREAMON,&type);
  usleep(200000);
  struct v4l2_buffer q={0}; q.type=type; q.memory=V4L2_MEMORY_MMAP;
  ioctl(fd,VIDIOC_DQBUF,&q);
  unsigned char md[32]; double t0,t1;
  for(int i=0;i<3;i++){t0=now();SHA256(m,b.length,md);t1=now();printf("wcmap hash %.1fms\n",(t1-t0)*1e3);}
  if(dm!=MAP_FAILED) for(int i=0;i<3;i++){t0=now();SHA256(dm,b.length,md);t1=now();printf("dmafd hash %.1fms\n",(t1-t0)*1e3);}
  else printf("dmabuf mmap failed\n");
  ioctl(fd,VIDIOC_QBUF,&q); ioctl(fd,VIDIOC_STREAMOFF,&type); close(fd); return 0;
}
