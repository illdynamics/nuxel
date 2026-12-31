"""Host regression of the exact native DECON startup handoff helpers.

Uses an isolated fake proc tree and /dev/null as the stand-in character
device. Never touches the real framebuffer, boot state or live processes.
"""
import os
from pathlib import Path
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[2]
NATIVE = ROOT / "tools/s10plus/a69-nuxel-zc-present/native/nuxel-decon.c"


def test_native_handoff_is_before_any_framebuffer_open():
    source = NATIVE.read_text()
    create = source.split("struct wlr_backend *wlr_nuxel_decon_backend_create(", 1)[1]
    assert create.index("nuxel_display_acquire(") < create.index("boot_panel_handoff(b)")
    assert 'if (!b->boot_pending && !boot_panel_handoff(b)) goto error;' in create
    assert 'open("/dev/fb0"' not in create
    assert 'b->black_needed=!b->boot_pending' in create
    submit = source.split("static bool submit(", 1)[1].split("struct decon_win_config_data", 1)[0]
    assert submit.index("producer->ready") < submit.index("boot_panel_handoff(b)")
    assert "if (!buffer || !producer || !b->generation" in submit


def test_native_handoff_helpers(tmp_path):
    cc = shutil.which(os.environ.get("CC", "cc"))
    assert cc, "C compiler required for native handoff tests"
    text = NATIVE.read_text()
    # Extract the production helper bodies, not a separately maintained model.
    helpers = text[text.index("static bool boot_stop_marker("):
                   text.index("static int boot_panel_listener(")]
    program = tmp_path / "handoff.c"
    program.write_text(r'''
#define _GNU_SOURCE
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <errno.h>
#include <dirent.h>
#include <fcntl.h>
#include <glob.h>
#include <unistd.h>
#include <sys/stat.h>
#include <time.h>
#include <stdint.h>
typedef enum { WLR_SILENT, WLR_ERROR, WLR_INFO } wlr_log_importance;
static inline void wlr_log_errno(wlr_log_importance i, const char *f, ...) { (void)i; (void)f; }
static inline void wlr_log(wlr_log_importance i, const char *f, ...) { (void)i; (void)f; }
static inline int64_t monotonic_ms(void) { return 0; }
''' + helpers + r'''
int main(int argc, char **argv) {
    if (argc != 3) return 99;
    if (!strcmp(argv[1], "marker")) return boot_stop_marker(argv[2]) ? 0 : 1;
    struct stat panel;
    if (stat("/dev/null", &panel) != 0) return 99;
    if (!strcmp(argv[1], "stop")) return boot_panel_stop_painters(&panel) ? 0 : 1;
    int result = boot_panel_busy(argv[2], &panel);
    return result < 0 ? 2 : result;
}
''')
    exe = tmp_path / "handoff"
    subprocess.run([cc, "-std=c11", "-Wall", "-Wextra", "-Werror",
                    str(program), "-o", str(exe)], check=True)
    proc = tmp_path / "proc"
    proc.mkdir()

    def scan():
        return subprocess.run([str(exe), "scan", str(proc)], check=False).returncode

    def process(pid, comm, executable=None, fd=None):
        d = proc / str(pid)
        d.mkdir()
        (d / "comm").write_text(comm + "\n")
        (d / "fd").mkdir()
        if executable:
            (d / "exe").symlink_to(executable)
        if fd:
            (d / "fd" / "7").symlink_to(fd)
        return d

    process(1, "systemd", "/usr/lib/systemd/systemd")
    assert scan() == 0
    early = process(123, "nuxel-anim-play", "/opt/nuxel/nuxel-anim-player (deleted)")
    assert scan() == 1
    # A zombie does not keep an executable or fd.
    (early / "exe").unlink()
    assert scan() == 0
    hold = process(124, "renamed", "/opt/nuxel/nuxel-fb-phone")
    assert scan() == 1
    shutil.rmtree(hold)
    # A completely unrelated process holding the device also refuses takeover.
    foreign = process(125, "foreign", "/tmp/foreign", "/dev/null")
    assert scan() == 1
    (foreign / "fd" / "7").unlink()
    (foreign / "fd" / "7").symlink_to("/dev/zero")
    assert scan() == 0
    marker = tmp_path / "anim-stop"
    assert subprocess.run([str(exe), "marker", str(marker)]).returncode == 0
    assert marker.read_text() == "NATIVE_DECON_HANDOFF_REQUESTED\n"
    assert subprocess.run([str(exe), "marker", str(marker)]).returncode == 0
    marker.unlink()
    victim = tmp_path / "victim"
    victim.write_text("unchanged")
    marker.symlink_to(victim)
    assert subprocess.run([str(exe), "marker", str(marker)]).returncode == 1
    assert victim.read_text() == "unchanged"


def test_panel_file_stays_alive_and_only_retirement_records_the_lock():
    source = NATIVE.read_text()
    transfer = source.split("static bool boot_panel_handoff(", 1)[1].split("return true;", 1)[0]
    assert transfer.index("boot_panel_listener()") < transfer.index("boot_stop_marker(")
    assert transfer.index("boot_panel_stop_painters(") < transfer.index("boot_panel_receive(")
    assert transfer.index("boot_panel_receive(") < transfer.index('open("/dev/fb0"')
    assert "brightness_write(0)" not in transfer.split("if (b->boot_transfer) {")[-1].split("} else")[0]
    wake = source.split("static bool finish_wake(struct decon_backend *b) {", 1)[1]
    assert wake.index("pending_generation != b->generation") < wake.index("brightness_write(")
    assert wake.index("brightness_write(") < wake.index("b->boot_lock_ms = monotonic_ms();")
    assert source.count("b->boot_pending = false;") == 1
