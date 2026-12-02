# Protected checkpoint and rollback limits

On-device private checkpoint: /var/lib/nuxel/rollback/stabilization-20261202-initial, directory mode 0700, files created with umask 077.

production.tar includes /etc/nftables, /etc/nuxel, /etc/systemd/system, active firewall executable, bridge/firewall providers, hotspot helper, installed PWA assets and Amp installed tree. Archive created with xattrs/SELinux metadata. SHA256: 5fe6f050d3cce20f48200f37fc0bbc3bfe96fec623708864440006d0ab4bc5ca. tar reported only leading-slash normalization, no missing files.

Additional private files: ruleset.nft, iptables.txt, ip6tables.txt, packages.txt, mixer.txt. These may contain sensitive system configuration; do not commit them. Host private diagnostics: /Users/wicked/.local/state/nuxel-stabilization-20261202, directory 0700, baseline mode 0600.

No production changes to roll back. Never blindly extract the entire archive onto a running system. Restore only affected files after recording their current state, preserve metadata, validate before targeted reload. nft ruleset snapshot is evidence, not an idempotent replacement transaction. Build a scoped delete/recreate batch and timed rollback before any future firewall application.

Working management: fresh ZeroTier SSH; USB listener present; host serial device visible but console access not verified. Do not assume an independent recovery path is tested. No boot/partition writes made.
