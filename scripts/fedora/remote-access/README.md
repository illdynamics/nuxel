# Remote-access and terminal helpers

Recovered from Fedora user/system service definitions and `~/.local/bin`:

- `vibetunnel.service.template` — sanitized loopback-only unit template derived
  from `/etc/systemd/system/vibetunnel.service`. Replace `<USER>` and
  `<VIBETUNNEL_CHECKOUT>` before use.
- `vibetunnel-systemd.sh` — locator wrapper adapted from
  `~/.local/bin/vibetunnel-systemd`; hard-coded user/home values were removed.
- `tmux.service` — generic persistent `tmux` user unit recovered from
  `~/.config/systemd/user/tmux.service`.

The original Fedora host also had a second VibeTunnel user unit bound to a
private LAN address. That address was replaced by loopback in the committed
template; the raw configuration remains in the private vault only.

VibeTunnel with `--no-auth` is safe only on loopback or behind an authenticated
tunnel. No service was started, stopped, reloaded or enabled during rescue.
