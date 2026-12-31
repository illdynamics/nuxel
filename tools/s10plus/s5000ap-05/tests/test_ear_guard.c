/* Private-file unit tests. No radio, D-Bus or transport. */
#include "ear_guard.h"
#include <assert.h>
#include <stdlib.h>

int main(void)
{
    char dir[] = "/tmp/nuxel-ear-guard.XXXXXX";
    assert(mkdtemp(dir) && !chdir(dir));
    umask(077);
    const char *app = "nuxel-phone";
    const char *cases[] = {"1200", "", " 1200", "+1200", "1200 ", "1200#", "12000", "01200", "1200\n", "x"};
    for (unsigned i = 0; i < sizeof cases / sizeof *cases; i++) {
        FILE *f = fopen("permit", "wx");
        assert(f);
        fprintf(f, "1000 %ld %s\n", (long)getpid(), app);
        assert(!fclose(f));
        assert(ear_take_permit("permit", app, cases[i], 90999) == (i == 0));
        assert(!ear_take_permit("permit", app, "1200", 90999));
    }
    for (unsigned i = 0; i < 6; i++) {
        FILE *f = fopen("permit", "wx");
        assert(f);
        fprintf(f, "1000 %ld %s\n", (long)getpid() + (i == 3), app);
        if (i == 4) fputs("extra", f);
        assert(!fclose(f));
        if (i == 5) assert(!chmod("permit", 0644));
        assert(!ear_take_permit("permit", i == 2 ? "gnome-calls" : app,
                                "1200", i == 0 ? 91000 : i == 1 ? 999 : 1001));
    }
    assert(!chdir("/") && !rmdir(dir));
    puts("Scoped single-attempt permit PASS");
}
