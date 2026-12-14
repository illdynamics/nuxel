# Fingerprint and PIN regression gate

These tests establish fail-closed software behavior, not hardware acceptance.
Use Node >=18, a C compiler and Python with pytest. Install the pinned test-only
browser dependency from the npm integrity lock, with lifecycle scripts disabled:

```sh
npm --prefix tests ci --ignore-scripts --no-fund --no-audit
python3 -m pytest -q tests/pwn-finger tests/pwnage110000/test_security_provider_pin_fallback.py tests/v086/test_lock_security.py tests/perf02/test_lock_state.py
python3 tests/pwnage_a80/test_a80_lockscreen.py
python3 tests/pwnage_a84/test_a84_security_presets.py
node tests/pwnage110000/test_lockscreen_pin_verify_as.js
node tests/pwnage110000/test_lockscreen_mode_reconcile.js
cc -std=c11 -O2 -Wall -Wextra -Werror tests/pwn-finger/test_context_reply.c -o /tmp/test-context-reply
/tmp/test-context-reply
cc -std=c11 -O2 -Wall -Wextra -Werror -Itools/fingerprint tests/pwn-finger/test_context_lifecycle.c -o /tmp/test-context-lifecycle
/tmp/test-context-lifecycle
```

All credentials in the existing test fixtures are synthetic test inputs. Never
supply a live credential to a test or capture live credential requests in logs.
The native diagnostic is not run by this suite. Do not retry its preparation
mode against an unchanged storage/authorization failure.
