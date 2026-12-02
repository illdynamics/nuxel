# Phone launch investigation

Exact error located at services/nuxel-bridge/src/api.py. The preferred frontend nativeAppId is org.nuxel.Dialer; fixed NATIVE_LAUNCH contains nuxel-dialer. Both inspected deployed registries contain the native binary /usr/bin/nuxel-dialer under nuxel-dialer. Deployed api.py matches tracked source.

This identity mismatch is a concrete suspect for not_native_or_unknown; the full live launch/focus/cache path has not yet been exercised. Any correction must normalize only this trusted identity and retain unknown-app rejection and locked-device authorization.

Phone launch, dial pad, contacts/history, SMS, registration presentation and audio call: NOT_RUN. No call placed. Modem and telephony code unchanged.
