// nuxel-touch-inject.c — synthesize touchscreen gestures via /dev/uinput.
// Routes through libinput -> wlroots/seatd -> compositor, identical to the
// authorized ydotoold facility. Single MT slot (0), BTN_TOUCH + ABS_MT_*.
// Usage: nuxel-touch-inject <swipe|tap|scroll> [args]
//   swipe y0 y1 [duration_ms]   vertical swipe (open drawer: y0<y1 downward? use 1400->500 up)
//   tap x y
//   scroll n [dy]               repeated up/down drags for kinetic scrolling
#define _GNU_SOURCE
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <fcntl.h>
#include <unistd.h>
#include <errno.h>
#include <linux/input.h>
#include <linux/uinput.h>

static int fd;
static void emit(int type, int code, int val){
  struct input_event ev; memset(&ev,0,sizeof ev);
  ev.type=type; ev.code=code; ev.value=val;
  if(write(fd,&ev,sizeof ev)!=sizeof ev){ perror("write"); exit(1);}
}
static void syn(){ emit(EV_SYN,SYN_REPORT,0); }
#define W 720
#define H 1520

int main(int argc,char**argv){
  fd=open("/dev/uinput",O_WRONLY|O_NONBLOCK);
  if(fd<0){ perror("open /dev/uinput"); return 2; }
  struct uinput_setup us; memset(&us,0,sizeof us);
  us.id.bustype=BUS_USB; us.id.vendor=1; us.id.product=1; us.id.version=1;
  strncpy(us.name,"nuxel-test-touch",UINPUT_MAX_NAME_SIZE-1);
  ioctl(fd,UI_SET_EVBIT,EV_KEY); ioctl(fd,UI_SET_KEYBIT,BTN_TOUCH);
  ioctl(fd,UI_SET_EVBIT,EV_ABS);
  ioctl(fd,UI_SET_ABSBIT,ABS_MT_SLOT);
  ioctl(fd,UI_SET_ABSBIT,ABS_MT_TOUCH_MAJOR);
  ioctl(fd,UI_SET_ABSBIT,ABS_MT_POSITION_X);
  ioctl(fd,UI_SET_ABSBIT,ABS_MT_POSITION_Y);
  ioctl(fd,UI_SET_ABSBIT,ABS_MT_TRACKING_ID);
  ioctl(fd,UI_SET_ABSBIT,ABS_X); ioctl(fd,UI_SET_ABSBIT,ABS_Y);
  struct uinput_abs_setup ax; memset(&ax,0,sizeof ax);
  ax.code=ABS_MT_POSITION_X; ax.absinfo.maximum=W-1; ax.absinfo.minimum=0; ioctl(fd,UI_ABS_SETUP,&ax);
  ax.code=ABS_MT_POSITION_Y; ax.absinfo.maximum=H-1; ioctl(fd,UI_ABS_SETUP,&ax);
  ax.code=ABS_X; ax.absinfo.maximum=W-1; ioctl(fd,UI_ABS_SETUP,&ax);
  ax.code=ABS_Y; ax.absinfo.maximum=H-1; ioctl(fd,UI_ABS_SETUP,&ax);
  ax.code=ABS_MT_TOUCH_MAJOR; ax.absinfo.maximum=255; ioctl(fd,UI_ABS_SETUP,&ax);
  if(ioctl(fd,UI_DEV_SETUP,&us)<0){ perror("UI_DEV_SETUP"); return 2; }
  if(ioctl(fd,UI_DEV_CREATE)<0){ perror("UI_DEV_CREATE"); return 2; }
  usleep(150000); // let libinput pick up the new device

  const char*cmd = argc>1?argv[1]:"swipe";
  if(!strcmp(cmd,"tap")){
    int x=argc>2?atoi(argv[2]):W/2, y=argc>3?atoi(argv[3]):H/2;
    emit(EV_ABS,ABS_MT_SLOT,0);
    emit(EV_ABS,ABS_MT_TRACKING_ID,900);
    emit(EV_ABS,ABS_MT_POSITION_X,x); emit(EV_ABS,ABS_MT_POSITION_Y,y);
    emit(EV_ABS,ABS_MT_TOUCH_MAJOR,50);
    emit(EV_ABS,ABS_X,x); emit(EV_ABS,ABS_Y,y);
    emit(EV_KEY,BTN_TOUCH,1); syn();
    usleep(60000);
    emit(EV_ABS,ABS_MT_TRACKING_ID,-1);
    emit(EV_KEY,BTN_TOUCH,0); syn();
  } else if(!strcmp(cmd,"swipe")){
    int y0=argc>2?atoi(argv[2]):1400, y1=argc>3?atoi(argv[3]):300;
    int dur=argc>4?atoi(argv[4]):300, x=W/2;
    int steps=20, dy=y1-y0, dx=0;
    emit(EV_ABS,ABS_MT_SLOT,0);
    emit(EV_ABS,ABS_MT_TRACKING_ID,901);
    for(int i=0;i<=steps;i++){
      int yy=y0+dy*i/steps, xx=x+dx*i/steps;
      emit(EV_ABS,ABS_MT_POSITION_X,xx); emit(EV_ABS,ABS_MT_POSITION_Y,yy);
      emit(EV_ABS,ABS_MT_TOUCH_MAJOR,50);
      emit(EV_ABS,ABS_X,xx); emit(EV_ABS,ABS_Y,yy);
      if(i==0) emit(EV_KEY,BTN_TOUCH,1);
      syn(); usleep(dur*1000/steps);
    }
    emit(EV_ABS,ABS_MT_TRACKING_ID,-1);
    emit(EV_KEY,BTN_TOUCH,0); syn();
  } else if(!strcmp(cmd,"scroll")){
    int n=argc>2?atoi(argv[2]):20, dy=argc>3?atoi(argv[3]):-300;
    int x=W/2;
    for(int k=0;k<n;k++){
      int y0 = (k%2==0)? 1200 : 400;
      int y1 = y0+dy;
      emit(EV_ABS,ABS_MT_SLOT,0);
      emit(EV_ABS,ABS_MT_TRACKING_ID,902+k);
      int steps=12;
      for(int i=0;i<=steps;i++){
        int yy=y0+(y1-y0)*i/steps;
        emit(EV_ABS,ABS_MT_POSITION_X,x); emit(EV_ABS,ABS_MT_POSITION_Y,yy);
        emit(EV_ABS,ABS_MT_TOUCH_MAJOR,50);
        emit(EV_ABS,ABS_X,x); emit(EV_ABS,ABS_Y,yy);
        if(i==0) emit(EV_KEY,BTN_TOUCH,1);
        syn(); usleep(10000);
      }
      emit(EV_ABS,ABS_MT_TRACKING_ID,-1);
      emit(EV_KEY,BTN_TOUCH,0); syn();
      usleep(30000);
    }
  } else {
    fprintf(stderr,"unknown cmd %s\n",cmd); return 1;
  }
  sleep(1); ioctl(fd,UI_DEV_DESTROY); close(fd);
  printf("TOUCH_INJECT %s ok\n",cmd);
  return 0;
}
