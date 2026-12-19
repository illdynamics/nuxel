#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include <fcntl.h>
#include <unistd.h>
#include <sys/ioctl.h>
#include <linux/v4l2-subdev.h>
#include <linux/videodev2.h>

int main(int argc, char **argv){
    /* usage: subfmt <get|set> <dev> [w h code_hex] */
    if(argc<3){ fprintf(stderr,"usage: %s get|set dev [w h code]\n",argv[0]); return 2;}
    int fd = open(argv[2], O_RDWR);
    if(fd<0){ perror("open"); return 1; }
    struct v4l2_subdev_format f; memset(&f,0,sizeof f);
    f.which = V4L2_SUBDEV_FORMAT_ACTIVE;
    if(!strcmp(argv[1],"set")){
        if(argc<6){ fprintf(stderr,"set requires w h code\n"); return 2; }
        f.format.width = (unsigned)atoi(argv[3]);
        f.format.height = (unsigned)atoi(argv[4]);
        f.format.code = (unsigned)strtoul(argv[5],NULL,0);
        f.format.field = V4L2_FIELD_NONE;
        f.format.colorspace = V4L2_COLORSPACE_RAW;
        if(ioctl(fd, VIDIOC_SUBDEV_S_FMT, &f)<0){ perror("S_FMT"); return 1; }
    } else {
        if(ioctl(fd, VIDIOC_SUBDEV_G_FMT, &f)<0){ perror("G_FMT"); return 1; }
    }
    printf("%s: which=%u pad=%u w=%u h=%u code=0x%08x ('%c%c%c%c') field=%u cs=%u\n",
        argv[2], f.which, f.pad, f.format.width, f.format.height, f.format.code,
        (f.format.code)&0xff, (f.format.code>>8)&0xff, (f.format.code>>16)&0xff, (f.format.code>>24)&0xff,
        f.format.field, f.format.colorspace);
    close(fd);
    return 0;
}
