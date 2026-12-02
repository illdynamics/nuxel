# Actual handset build and deployment

Continuation supersedes the earlier diagnostic-only checkpoint.

| Component | Validation/build on handset | Production artifact | Verification |
|---|---|---|---|
| Radio1 bridge | make with -O2 -Wall -Wextra -Werror, gio/glib | /usr/libexec/nuxel/nuxel-radio-bridge | Built/installed/running SHA256 517277cc43c9285554e3fdb2b36255d53968f79b2204f24cf07c48fde8f49e50 |
| cellular.py | python3 -m py_compile | /usr/lib/nuxel/nuxel-bridge/cellular.py | Live parsed PS state ACTIVE/REGISTERED_HOME/connected |
| Home assets | gjs new Function syntax validation | /usr/share/nuxel/pwa/nuxel-home/{js,sw.js} | Installed comparisons; live code/mode/registry/model inspected |
| Firewall loader | bash -n, nft -c, live reload tests | /usr/bin/nuxel-firewall.sh | Repeated scoped replacement and fresh connectivity PASS |
| ZeroTier helper/units | py_compile, systemd-analyze verify | /usr/libexec/nuxel/nuxel-zerotier-trust.py and /etc/systemd/system/nuxel-zerotier-trust.* | Timer enabled; real TCP/UDP echo through authorized interface PASS |

Home assets are interpreted; no invented compilation step. GJS reports an existing unreachable-code warning in fingerprint handling. Unit verification reports existing unrelated service warnings. Only radio bridge and main bridge were restarted; Home was reloaded through its existing control FIFO. restorecon run on installed artifacts. Native modem daemon/boot sequence was not restarted or modified. Amp package and audio stack unchanged. No native build was substituted with a host build. Final persistence reboot NOT_RUN.
