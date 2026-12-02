# Network icon investigation

Live model /run/nuxel/statusbar-model.json: wifi=connected, wifi_on=true, wifi_signal=63, mobile=unknown, mobile_data=true, signal=1. iw reports -57 dBm on wlan0. Interface-bound HTTPS passes for Wi-Fi and LTE.

Native nuxel-topbar.c marks mobile registered only for the exact value registered, explaining why unknown is rendered disconnected despite mobile_data=true. The underlying registration provider must be traced; mapping data=true to four bars would be wrong.

Candidate history: 82ba17dd canonical topbar/Wi-Fi work; 08f5e001 mobile tile hydration; e59eb572 hotspot glyph. Current source already contains four-level native signal handling. Exact live renderer artifact and physical four-arc geometry/colors remain unverified. No assets, native bars or navdock replaced.

## Continuation evidence, 2026-12-02 evening

Confirmed additional causes: statusbar conflates CS voice DENIED with PS registration; Radio1Bridge omitted the read-only GetDataSessionState method requested by cellular.py; its busctl dictionary parser retained quoted keys. Added only this read-only bridge method, shared shlex parser, and independent packet registration mapping. Native bridge built on handset; live statusbar now mobile=registered. Actual GetSignalInfo returns -1,-1,-1,false; recent DISP reports contain no accepted LTE RSRP. Signal remains null, not fabricated. Wi-Fi provider reports internet and measured quality 59; existing four-arc renderer retained. Physical Wi-Fi appearance and complete mobile bars remain unverified.
