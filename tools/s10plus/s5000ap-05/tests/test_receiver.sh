#!/bin/bash
# Host-only route test with a private card, marker, amixer and working directory.
set -euo pipefail
cd "$(dirname "$0")/.."
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cat >"$work/amixer" <<'MOCK'
#!/bin/sh
set -eu
[ -f call-audio.state ] || exit 9
shift 2
if [ "$1" = -q ]; then shift; fi
case "$1" in
cset)
    [ "$2" != "$FAIL" ] || exit 1
    printf '%s %s\n' "$2" "$3" >>log
    printf '%s\n' "$3" >"$2" ;;
cget)
    case "$2" in
        numid=642) echo "name='Left AMP Mute'" ;;
        numid=662) echo "name='Right AMP Mute'" ;;
    esac
    [ -f "$2" ] || exit 0
    value=$(cat "$2")
    [ "$2" != "$BAD" ] || value="$value,10"
    echo "  : values=$value" ;;
*) exit 8 ;;
esac
MOCK
chmod +x "$work/amixer"
cat >"$work/probe.c" <<'C'
#include "audio_call.c"
#include <assert.h>
int main(void)
{
    assert(internal_card());
    assert(default_route() == RTP_ROUTE_EARPIECE);
    assert(!route_apply("hw:0", RTP_ROUTE_BLUETOOTH));
    assert(!route_apply("hw:0", RTP_ROUTE_HEADSET));
    assert(route_apply("hw:0", RTP_ROUTE_EARPIECE));
    assert(route_apply("hw:0", RTP_ROUTE_SPEAKER));
    assert(route_apply("hw:0", RTP_ROUTE_EARPIECE));
    assert(!setenv("FAIL", "name=ABOX UAIF1 Switch", 1));
    assert(!route_apply("hw:0", RTP_ROUTE_SPEAKER));
    assert(!setenv("BAD", "numid=1031", 1));
    assert(!route_apply("hw:0", RTP_ROUTE_SPEAKER));
    int fd = open(".", O_RDONLY | O_DIRECTORY);
    assert(fd >= 0 && !flock(fd, LOCK_EX));
    assert(!route_apply("hw:0", RTP_ROUTE_SPEAKER));
    close(fd);
    call_audio_state_clear();
    assert(access(NUXEL_CALL_AUDIO_STATE, F_OK) != 0);
    // Absent card must fail closed.
    assert(!unlink("card"));
    assert(!route_apply("hw:0", RTP_ROUTE_SPEAKER));
    return 0;
}
C
CC_BIN=${CC:-gcc}
"$CC_BIN" -Wall -Wextra -Werror -std=gnu11 -Isrc -DNUXEL_AMR_STUB \
    -DNUXEL_RADIO_DIR='"."' -DNUXEL_CARD_ID='"card"' \
    "$work/probe.c" src/rtp_media.c src/amr_codec.c -pthread -lm -o "$work/probe"
cd "$work"
echo beyondmadera >card
unset NUXEL_CALL_DEFAULT_ROUTE
PATH="$work:$PATH" FAIL='' BAD='' ./probe
# The last failed transaction leaves both amps muted and the capture route
# restored.  The mock logs every cset; this is the dangerous output-side rule.
test "$(cat numid=642)" = 0
test "$(cat numid=662)" = 0
test "$(cat 'name=ABOX NSRC0')" = 8
unset NUXEL_NSRC0_DUPLEX_CANDIDATE
echo 'Receiver mixer sequence and failure isolation PASS'
