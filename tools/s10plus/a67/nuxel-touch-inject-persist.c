// nuxel-touch-inject-persist.c — long-lived uinput touch device for automated
// physical-UI qualification.
//
// The one-shot nuxel-touch-inject creates a /dev/uinput device and
// UI_DEV_DESTROYs it on exit.  On this vendor 4.14 kernel the compositor's
// evdev_release() then calls synchronize_rcu() while TrustZone D-state kernel
// threads starve the grace period, wedging phoc permanently (measured
// 2026-12-24: the whole Wayland session froze until nuxel-wayland.service was
// restarted, with the main thread in __wait_rcu_gp <- synchronize_rcu <-
// evdev_release).  Keeping ONE device alive avoids the hotplug/unplug path
// entirely: the compositor sees the same persistent touchscreen it sees for
// the real panel.
//
// Usage: nuxel-touch-inject-persist [--max-x 720] [--max-y 1520]
// Reads commands from stdin, one per line:
//   tap X Y      press + release at physical panel pixels (720x1520)
//   down X Y     press only
//   move X Y     move the pressed contact
//   up           release
//   quit         exit (WARNING: destroys the device -> avoid; kill -9 instead)
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <fcntl.h>
#include <unistd.h>
#include <linux/input.h>
#include <linux/uinput.h>

static int fd;
static int W = 720, H = 1520;
static int tracking = 1000;

static void emit(int type, int code, int val){
  struct input_event ev; memset(&ev,0,sizeof ev);
  ev.type=type; ev.code=code; ev.value=val;
  if(write(fd,&ev,sizeof ev)!=sizeof ev){ perror("write"); exit(1);}
}
static void syn(void){ emit(EV_SYN,SYN_REPORT,0); }
static void touch_down(int x, int y){
  emit(EV_ABS,ABS_MT_SLOT,0);
  emit(EV_ABS,ABS_MT_TRACKING_ID,tracking++);
  emit(EV_ABS,ABS_MT_POSITION_X,x); emit(EV_ABS,ABS_MT_POSITION_Y,y);
  emit(EV_ABS,ABS_MT_TOUCH_MAJOR,50);
  emit(EV_ABS,ABS_X,x); emit(EV_ABS,ABS_Y,y);
  emit(EV_KEY,BTN_TOUCH,1); syn();
}
static void touch_move(int x, int y){
  emit(EV_ABS,ABS_MT_POSITION_X,x); emit(EV_ABS,ABS_MT_POSITION_Y,y);
  emit(EV_ABS,ABS_X,x); emit(EV_ABS,ABS_Y,y);
  syn();
}
static void touch_up(void){
  emit(EV_ABS,ABS_MT_TRACKING_ID,-1);
  emit(EV_KEY,BTN_TOUCH,0); syn();
}

int main(int argc, char **argv){
  for(int i=1;i<argc;i++){
    if(!strcmp(argv[i],"--max-x") && i+1<argc) W=atoi(argv[++i]);
    else if(!strcmp(argv[i],"--max-y") && i+1<argc) H=atoi(argv[++i]);
  }
  fd=open("/dev/uinput",O_WRONLY|O_NONBLOCK);
  if(fd<0){ perror("open /dev/uinput"); return 2; }
  struct uinput_setup us; memset(&us,0,sizeof us);
  us.id.bustype=BUS_USB; us.id.vendor=1; us.id.product=1; us.id.version=1;
  strncpy(us.name,"nuxel-persist-touch",UINPUT_MAX_NAME_SIZE-1);
  // The Nuxel libinput path shim only admits a touch surface whose device
  // advertises INPUT_PROP_DIRECT (the panel's own property); without it the
  // injected device is rejected ("INPUT_PROP_DIRECT absent").
  ioctl(fd,UI_SET_PROPBIT,INPUT_PROP_DIRECT);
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
  ax.code=ABS_MT_POSITION_Y; ax.absinfo.maximum=H-1; ax.absinfo.minimum=0; ioctl(fd,UI_ABS_SETUP,&ax);
  ax.code=ABS_X; ax.absinfo.maximum=W-1; ax.absinfo.minimum=0; ioctl(fd,UI_ABS_SETUP,&ax);
  ax.code=ABS_Y; ax.absinfo.maximum=H-1; ax.absinfo.minimum=0; ioctl(fd,UI_ABS_SETUP,&ax);
  ax.code=ABS_MT_TOUCH_MAJOR; ax.absinfo.maximum=255; ioctl(fd,UI_ABS_SETUP,&ax);
  if(ioctl(fd,UI_DEV_SETUP,&us)<0){ perror("UI_DEV_SETUP"); return 2; }
  if(ioctl(fd,UI_DEV_CREATE)<0){ perror("UI_DEV_CREATE"); return 2; }
  usleep(200000);
  fprintf(stderr,"READY %dx%d\n",W,H);
  char line[256];
  while(fgets(line,sizeof line,stdin)){
    int x,y;
    if(sscanf(line,"tap %d %d",&x,&y)==2){
      touch_down(x,y); usleep(60000); touch_up(); usleep(30000);
      printf("OK tap %d %d\n",x,y); fflush(stdout);
    } else if(sscanf(line,"down %d %d",&x,&y)==2){
      touch_down(x,y); printf("OK down %d %d\n",x,y); fflush(stdout);
    } else if(sscanf(line,"move %d %d",&x,&y)==2){
      touch_move(x,y); printf("OK move %d %d\n",x,y); fflush(stdout);
    } else if(!strncmp(line,"up",2)){
      touch_up(); printf("OK up\n"); fflush(stdout);
    } else if(!strncmp(line,"quit",4)){
      break;
    }
  }
  // NOTE: deliberately do NOT UI_DEV_DESTROY on normal exit in the field:
  // the caller should keep this process alive or SIGKILL it (a killed
  // process's device is removed by the kernel on release of /dev/uinput fd —
  // this still deregisters the evdev node!).  Keep it running for the whole
  // test session; a fresh session restart re-creates the device registration.
  ioctl(fd,UI_DEV_DESTROY); close(fd);
  return 0;
}
