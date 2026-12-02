# Network icon investigation

Live model /run/nuxel/statusbar-model.json: wifi=connected, wifi_on=true, wifi_signal=63, mobile=unknown, mobile_data=true, signal=1. iw reports -57 dBm on wlan0. Interface-bound HTTPS passes for Wi-Fi and LTE.

Native nuxel-topbar.c marks mobile registered only for the exact value registered, explaining why unknown is rendered disconnected despite mobile_data=true. The underlying registration provider must be traced; mapping data=true to four bars would be wrong.

Candidate history: 82ba17dd canonical topbar/Wi-Fi work; 08f5e001 mobile tile hydration; e59eb572 hotspot glyph. Current source already contains four-level native signal handling. Exact live renderer artifact and physical four-arc geometry/colors remain unverified. No assets, native bars or navdock replaced.
