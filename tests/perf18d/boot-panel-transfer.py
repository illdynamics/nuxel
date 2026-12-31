"""Emit an AArch64 harness using the real player and receiver with a private test socket."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2] / "tools/s10plus"
player = (ROOT / "nuxel-anim-player.c").read_text()
backend = (ROOT / "a69-nuxel-zc-present/native/nuxel-decon.c").read_text()
code = r'''
#define _GNU_SOURCE
#include <asm/unistd.h>
#include <assert.h>
#include <fcntl.h>
#include <stdbool.h>
#include <stddef.h>
#include <stdio.h>
#include <sys/socket.h>
#include <sys/stat.h>
#include <sys/un.h>
#include <sys/wait.h>
#include <unistd.h>
static void closefd(int fd) { close(fd); }
static void close_fd(int *fd) { close(*fd); *fd=-1; }
'''
code += player[player.index('static long sys('):player.index('#define SYS_openat')]
code += player[player.index('static int pass_panel('):player.index('#endif /* NUXEL_HOST */', player.index('static int pass_panel('))]
code += backend[backend.index('static int boot_panel_listener('):backend.index('static bool boot_panel_handoff(')]
print(code.replace('nuxel.decon.boot.v1', 'nuxel.test.boot.r7'))
print(r'''
int main(void) {
    assert(geteuid() == 0);
    struct stat expected;
    assert(!stat("/dev/null", &expected));
    for (int test=0; test<4; ++test) {
        int listener=boot_panel_listener();
        assert(listener>=0);
        pid_t pid=fork();
        assert(pid>=0);
        if (!pid) {
            close(listener);
            if (test==3) assert(!setuid(65534));
            int fd=open(test==1 ? "/dev/zero" : "/dev/null", test==2 ? O_RDONLY : O_RDWR);
            assert(fd>=0 && pass_panel(fd));
            close(fd);
            _exit(0);
        }
        int status;
        assert(waitpid(pid,&status,0)==pid && WIFEXITED(status) && !WEXITSTATUS(status));
        int peer=accept4(listener,NULL,NULL,SOCK_CLOEXEC);
        assert(peer>=0);
        close(listener);
        int fd=boot_panel_receive(peer,&expected);
        close(peer);
        if (test) assert(fd==-1);
        else {
            assert(fd>=0 && (fcntl(fd,F_GETFD)&FD_CLOEXEC));
            assert(write(fd,"!",1)==1);
            close(fd);
        }
    }
    puts("PASS: sender exit, retained O_RDWR fd, CLOEXEC, wrong device, wrong mode, wrong uid");
}
''')
