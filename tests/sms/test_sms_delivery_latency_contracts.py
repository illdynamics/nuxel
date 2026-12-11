#!/usr/bin/env python3
"""Source contracts for the SMS delivery-latency fixes (v0.9.73-beta).

Owner report: logging into a portal needed an SMS; the first one only arrived
after ~10 minutes (a manual "Sync Messages" did not help) while the second
identical SMS arrived instantly.  Four concrete defects were found and fixed:

  1. ``tools/s10plus/s5000ap-05/src/radiod.c`` only announced a genuinely new
     SMS-DELIVER while the burst budget was cold; otherwise it silently
     recorded the id as "already notified", so a real SMS that landed during
     (or after) a notification storm never produced an alert.
  2. ``sms_service_ready()`` required the IMS bearer to have been observed on
     the PREVIOUS tick, so a fresh native SIP 200 OK reported "no transport"
     until a later tick.
  3. ``services/nuxel-radio-bridge`` bound forwarding to the root compositor
     bus at startup. If radiod was not there yet (or the name lived on the
     system bus) every ListSms/GetSms answered UpstreamDown and the inbox
     stayed empty until the bridge happened to restart.
  4. The Messages "Sync Messages" action wedged forever when a ListSms/GetSms
     reply was dropped (``syncing`` stayed TRUE), so later taps did nothing.

These are source-level contracts (no phone, modem or GUI required).
"""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]
failures = []


def check(name, condition):
    if condition:
        print('PASS', name)
    else:
        print('FAIL', name)
        failures.append(name)


radiod = (ROOT / 'tools/s10plus/s5000ap-05/src/radiod.c').read_text()
check('new SMS-DELIVER is always announced (budget only gates sound)',
      'bool audible = sms_notify_budget(now);' in radiod and
      'sms_desktop_notify(id, audible);' in radiod and
      '"suppress-sound"' in radiod and
      'burst-suppressed' not in radiod)

sms_service = (ROOT / 'tools/s10plus/s5000ap-05/src/sms_service.c').read_text()
ready_body = sms_service[sms_service.index('bool sms_service_ready('):]
ready_body = ready_body[:ready_body.index('}')]
check('SMS readiness does not require a previous-tick IMS sample',
      'ims_prev_registered' not in ready_body and
      'bool ims_ready = s->ims_registered_native && s->ims_submit;' in ready_body)
check('SMS readiness never relies on the modem IIL claim alone',
      '(void)ims_registered;' in ready_body)

bridge = (ROOT / 'services/nuxel-radio-bridge/nuxel-radio-bridge.c').read_text()
check('radio bridge resolves the bus that actually owns nl.nuxel.Radio1',
      'upstream_connection(' in bridge and 'system_bus_owns_radio(' in bridge and
      'NameOwnerChanged' in bridge)
check('radio bridge forwards on the resolved bus, not only the root bus',
      'g_dbus_connection_call_sync(forward_bus,' in bridge)

messages = (ROOT / 'shell/nuxel-shell/nuxel-messages/main.c').read_text()
check('Messages sync cannot wedge forever',
      'SYNC_TIMEOUT_SECONDS' in messages and 'sync_watchdog' in messages and
      'native SMS backend did not answer in time' in messages)
check('Messages reports an already-running sync instead of ignoring the tap',
      'A sync is already in progress' in messages)

# The live-delta payload must not require the gitignored camera capture binary.
package_live = (ROOT / 'tools/s10plus/a43/package-live.py').read_text()
check('live payload no longer requires the gitignored fimc-capture binary',
      'tools/s10plus/fimc-capture/nuxel-fimc-capture' not in
      re.sub(r'#.*', '', package_live))
check('live payload fails with a readable error, never a bare assert',
      'Live payload member missing from checkout' in package_live and
      'assert source.is_file()' not in package_live)

if failures:
    print('%d failing contract(s)' % len(failures))
    raise SystemExit(1)
print('SMS delivery-latency contracts: PASS')
