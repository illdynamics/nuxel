#!/usr/bin/env bash
# Offline-only CI-parity regression runner. Never deploys, opens hardware,
# starts a TEE service, or authorizes authentication. Run on a Linux build host.
set -euo pipefail
if [[ $(uname -s) != Linux ]]; then
  printf '%s\n' 'Use a Linux build host (GNU linker wrappers required).' >&2; exit 2
fi
root=$(git -C "$(dirname "${BASH_SOURCE[0]}")" rev-parse --show-toplevel)
cd "$root"
for cmd in cc python3 node git; do command -v "$cmd" >/dev/null || { echo "Missing tool: $cmd" >&2; exit 2; }; done
build=$(mktemp -d "${TMPDIR:-/tmp}/nuxel-fp-preflight.XXXXXXXX")
revision=$(git rev-parse HEAD)
phase=setup
native_pass=0
finish() {
  local rc=$?
  trap - EXIT
  rm -rf -- "$build" || true
  if (( rc != 0 )); then
    printf 'PREFLIGHT_RESULT=FAIL revision=%s phase=%s native_pass=%s exit=%s\n' "$revision" "$phase" "$native_pass" "$rc" >&2
  else
    printf 'PREFLIGHT_RESULT=PASS revision=%s native_pass=%s sanitizers=%s\n' "$revision" "$native_pass" "${sanitizer:-unknown}"
  fi
  exit "$rc"
}
trap finish EXIT
printf 'OFFLINE ONLY | commit=%s\n' "$revision"
git status --short --untracked-files=no
flags=(-std=c11 -O2 -Wall -Wextra -Werror -Itools/fingerprint)
case "${FP_SANITIZE:-0}" in
  0) sanitizer=none ;;
  1|all) sanitizer=address,undefined ;;
  ubsan|undefined) sanitizer=undefined ;;
  asan|address) sanitizer=address ;;
  *) echo "Invalid FP_SANITIZE: use 0, 1, ubsan or asan" >&2; exit 2 ;;
esac
printf 'Sanitizers: %s\n' "$sanitizer"
if [[ $sanitizer != none ]]; then
  flags+=(-g "-fsanitize=$sanitizer" -fno-omit-frame-pointer)
fi
if [[ $sanitizer == *undefined* ]]; then
  export UBSAN_OPTIONS="${UBSAN_OPTIONS:+$UBSAN_OPTIONS:}halt_on_error=1"
fi
compile_run() {
  local name=$1; shift
  phase="native:$name:compile"
  printf 'TEST %s\n' "$name"
  cc "${flags[@]}" "$@" -o "$build/$name"
  phase="native:$name:run"
  "$build/$name"
  native_pass=$((native_pass + 1))
  printf 'TEST_RESULT=PASS name=%s\n' "$name"
}
phase=compile-only
# Build production diagnostic/loader binaries, but NEVER execute them.
cc "${flags[@]}" tools/fingerprint/teegris-context-probe.c -o "$build/context-probe-build-only"
cc "${flags[@]}" -c tools/fingerprint/teegris-client.c -o "$build/client.o"
cc "${flags[@]}" tools/fingerprint/tzts-loader.c tools/fingerprint/teegris-client.c -o "$build/loader-build-only"
# Compile the new diagnostic sources only; never link or execute the probe.
cc "${flags[@]}" -c tools/fingerprint/bauth/bauth.c -o "$build/bauth.o"
cc "${flags[@]}" -c tools/fingerprint/bauth/sha256.c -o "$build/sha256.o"
cc "${flags[@]}" -c tools/fingerprint/bauth/bauth-probe.c -o "$build/bauth-probe.o"
# Property-service stub: compile-only (correct prop_msg ABI + validation).
cc "${flags[@]}" -c tools/fingerprint/teecompat/propcore.c -o "$build/propcore.o"
# Gatekeeper probe: compile-only (non-mutating session open; never executed).
cc "${flags[@]}" -c tools/fingerprint/gatekeeper/gk-probe.c -o "$build/gk-probe.o"
# Owner-facing credential + fingerprint drivers: compile-only (storage-affecting
# and physical; NEVER executed by offline preflight). These must build against
# the same client exactly as the live driver build.
cc "${flags[@]}" tools/fingerprint/gatekeeper/gk-tool.c tools/fingerprint/gatekeeper/gatekeeper.c tools/fingerprint/bauth/bauth.c tools/fingerprint/teegris-client.c -o "$build/gk-tool-build-only"
cc "${flags[@]}" tools/fingerprint/bauth/fp-tool.c tools/fingerprint/bauth/bauth.c tools/fingerprint/bauth/sha256.c tools/fingerprint/gatekeeper/gatekeeper.c tools/fingerprint/teegris-client.c -o "$build/fp-tool-build-only"
compile_run context-reply tests/pwn-finger/test_context_reply.c
compile_run context-lifecycle tests/pwn-finger/test_context_lifecycle.c
compile_run client-abi tests/pwn-finger/test_teegris_client_abi.c
compile_run uuid-parse tests/pwn-finger/test_tzts_uuid_parse.c
compile_run bauth-token -Wl,--wrap=tg_invoke_command tests/pwn-finger/test_bauth_token.c tools/fingerprint/bauth/bauth.c tools/fingerprint/teegris-client.c
compile_run gatekeeper-client tests/pwn-finger/test_gatekeeper_client.c tools/fingerprint/gatekeeper/gatekeeper.c tools/fingerprint/bauth/bauth.c tools/fingerprint/teegris-client.c
compile_run propcore-msg tests/pwn-finger/test_propcore_msg.c
compile_run relay-fixture tests/pwn-finger/test_storage_relay_fixture.c
compile_run client-rejections tests/pwn-finger/test_teegris_client_rejections.c tools/fingerprint/teegris-client.c
compile_run memory-lifetime tests/pwn-finger/test_teegris_memory_lifetime.c tools/fingerprint/teegris-client.c -Wl,--wrap=open,--wrap=close,--wrap=ioctl,--wrap=sysconf,--wrap=mmap,--wrap=munmap
phase=python-and-js-syntax
export PYTHONPYCACHEPREFIX="$build/pycache"
python3 -m py_compile services/nuxel-bridge/src/fingerprint_events.py tools/fingerprint/live-monitor.py services/nuxel-bridge/src/fingerprint_provider.py services/nuxel-bridge/src/security_provider.py services/nuxel-bridge/src/native_tee_backend.py services/nuxel-bridge/src/api.py tools/a80/fingerprint-enroll.py
node --check pwa/nuxel-apps/settings/pwange45000-settings.js
node --check pwa/nuxel-home/js/lockscreen-auth.js
phase=python-regression
python3 -m pytest -q -p no:cacheprovider tests/pwn-finger/test_fail_closed.py tests/pwn-finger/test_vendor_inputs.py tests/pwn-finger/test_identify_failure_surface.py tests/pwn-finger/test_recognition_events.py tests/pwn-finger/test_one_shot.py tests/pwn-finger/test_identify_contract.py tests/pwn-finger/test_monitor_cursor.py tests/pwnage110000/test_security_provider_pin_fallback.py tests/v086/test_lock_security.py tests/perf02/test_lock_state.py
phase=a80
python3 tests/pwnage_a80/test_a80_lockscreen.py
phase=a84
python3 tests/pwnage_a84/test_a84_security_presets.py
phase=fingerprint-enrollment-ui-regression
node tests/pwn-finger/test_fp_enroll_ui.js
phase=lockscreen-pin-regression
node tests/pwnage110000/test_lockscreen_pin_verify_as.js
phase=lockscreen-mode-regression
node tests/pwnage110000/test_lockscreen_mode_reconcile.js
phase=diff-check
git diff --check
phase=complete
printf 'PASS: offline regression only; sanitizers=%s; physical enrollment, matching, unlock and deployment remain unqualified.\n' "$sanitizer"
if [[ $sanitizer != *address* ]]; then
  printf '%s\n' 'ASan not exercised in this invocation.'
fi
