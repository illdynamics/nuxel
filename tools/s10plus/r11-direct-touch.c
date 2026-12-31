#include <linux/uinput.h>
#include <linux/input.h>
#include <sys/ioctl.h>
#include <fcntl.h>
#include <unistd.h>
#include <string.h>
#include <stdio.h>
#include <stdlib.h>

static void ev(int fd, int type, int code, int value) {
    struct input_event e;
    memset(&e, 0, sizeof(e));
    e.type = type; e.code = code; e.value = value;
    ssize_t r = write(fd, &e, sizeof(e));
    (void)r;
}

static void setabs(int fd, int code, int lo, int hi) {
    struct uinput_abs_setup a;
    memset(&a, 0, sizeof(a));
    a.code = code;
    a.absinfo.value = lo;
    a.absinfo.minimum = lo;
    a.absinfo.maximum = hi;
    ioctl(fd, UI_ABS_SETUP, &a);
}

int main(int argc, char **argv) {
    const char *fifo = argc > 1 ? argv[1] : "/tmp/touch2.in";
    int u = open("/dev/uinput", O_WRONLY | O_NONBLOCK);
    if (u < 0) { perror("open /dev/uinput"); return 1; }

    ioctl(u, UI_SET_PROPBIT, INPUT_PROP_DIRECT);
    ioctl(u, UI_SET_EVBIT, EV_KEY);
    ioctl(u, UI_SET_KEYBIT, BTN_TOUCH);
    ioctl(u, UI_SET_EVBIT, EV_ABS);
    int codes[] = { ABS_MT_SLOT, 0x30, ABS_MT_POSITION_X, ABS_MT_POSITION_Y,
                    ABS_MT_TRACKING_ID, ABS_X, ABS_Y };
    for (int i = 0; i < 7; i++) ioctl(u, UI_SET_ABSBIT, codes[i]);

    setabs(u, ABS_X, 0, 719);
    setabs(u, ABS_Y, 0, 1519);
    setabs(u, ABS_MT_POSITION_X, 0, 719);
    setabs(u, ABS_MT_POSITION_Y, 0, 1519);
    setabs(u, ABS_MT_TRACKING_ID, 0, 65535);
    setabs(u, 0x30, 0, 255); /* MT_TOUCH_MAJOR: min==max made libinput reject the device */

    struct uinput_setup s;
    memset(&s, 0, sizeof(s));
    strcpy(s.name, "r11-direct-touch");
    s.id.bustype = BUS_USB; s.id.vendor = 1; s.id.product = 1; s.id.version = 1;
    int r1 = ioctl(u, UI_DEV_SETUP, &s);
    int r2 = ioctl(u, UI_DEV_CREATE, &s);
    if (r1 < 0 || r2 < 0) { perror("uinput setup/create"); return 1; }

    fprintf(stderr, "READY r11-direct-touch 720x1520\n");
    fflush(stderr);

    int tid = 100;
    char line[256];
    FILE *f = NULL;
    for (;;) {
        if (!f) {
            f = fopen(fifo, "r");
            if (!f) { usleep(200000); continue; }
        }
        if (!fgets(line, sizeof(line), f)) { fclose(f); f = NULL; continue; }
        char cmd[32]; int x = 0, y = 0;
        int n = sscanf(line, "%31s %d %d", cmd, &x, &y);
        if (n < 1) continue;
        if (!strcmp(cmd, "quit")) { ioctl(u, UI_DEV_DESTROY, 0); close(u); return 0; }
        if (!strcmp(cmd, "tap") || !strcmp(cmd, "down") || !strcmp(cmd, "move")) {
            tid = (tid + 1) % 65000 + 1;
            ev(u, EV_ABS, ABS_MT_SLOT, 0);
            ev(u, EV_ABS, 0x30, 10);
            ev(u, EV_ABS, ABS_MT_POSITION_X, x);
            ev(u, EV_ABS, ABS_MT_POSITION_Y, y);
            ev(u, EV_ABS, ABS_MT_TRACKING_ID, tid);
            ev(u, EV_ABS, ABS_X, x);
            ev(u, EV_ABS, ABS_Y, y);
            if (strcmp(cmd, "move")) ev(u, EV_KEY, BTN_TOUCH, 1);
            ev(u, EV_SYN, SYN_REPORT, 0);
            if (!strcmp(cmd, "tap")) {
                usleep(90000);
                ev(u, EV_ABS, ABS_MT_TRACKING_ID, -1);
                ev(u, EV_KEY, BTN_TOUCH, 0);
                ev(u, EV_SYN, SYN_REPORT, 0);
            }
        }
    }
    return 0;
}
