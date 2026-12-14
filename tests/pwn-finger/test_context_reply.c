/* Offline framing checks only; these fixtures never reach hardware. */
#define main probe_main
#include "../../tools/fingerprint/teegris-context-probe.c"
#undef main
#include <assert.h>
int main(void)
{
    struct reply r = {12, 0, 0, 3, 0, 0};
    assert(valid_reply(&r, 24, 24, 12, 0));
    assert(!valid_reply(&r, 16, 24, 12, 0));
    assert(!valid_reply(&r, -1, 24, 12, 0));
    assert(!valid_reply(&r, 24, 24, 14, 0));
    assert(!valid_reply(&r, 24, 24, 12, 1));
    r.origin = 0;
    assert(!valid_reply(&r, 24, 24, 12, 0));
    r.origin = 5;
    assert(!valid_reply(&r, 24, 24, 12, 0));
    return 0;
}
