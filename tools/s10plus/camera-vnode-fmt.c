#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include <fcntl.h>
#include <unistd.h>
#include <sys/ioctl.h>
#include <linux/videodev2.h>

int main(int argc, char **argv){
    if(argc<3){ fprintf(stderr,"usage: %s get|set dev [w h fourcc]\n",argv[0]); return 2; }
    int fd = open(argv[2], O_RDWR); if(fd<0){ perror("open"); return 1; }
    struct v4l2_format f; memset(&f,0,sizeof f); f.type=V4L2_BUF_TYPE_VIDEO_CAPTURE;
    if(!strcmp(argv[1],"set")){
        f.fmt.pix.width=atoi(argv[3]); f.fmt.pix.height=atoi(argv[4]);
        f.fmt.pix.pixelformat = v4l2_fourcc(argv[5][0],argv[5][1],argv[5][2],argv[5][3]);
        f.fmt.pix.field=V4L2_FIELD_NONE;
        if(ioctl(fd,VIDIOC_S_FMT,&f)<0){ perror("S_FMT"); return 1; }
    } else {
        if(ioctl(fd,VIDIOC_G_FMT,&f)<0){ perror("G_FMT"); return 1; }
    }
    printf("%s: %ux%u fourcc=%c%c%c%c (%08x) stride=%u size=%u\n", argv[2],
        f.fmt.pix.width, f.fmt.pix.height,
        f.fmt.pix.pixelformat&0xff,(f.fmt.pix.pixelformat>>8)&0xff,(f.fmt.pix.pixelformat>>16)&0xff,(f.fmt.pix.pixelformat>>24)&0xff,
        f.fmt.pix.pixelformat, f.fmt.pix.bytesperline, f.fmt.pix.sizeimage);
    close(fd); return 0;
}
