#!/bin/sh
# One-time per-user integration for GNOME Calls (Flatpak) against the
# nuxel-ofono-bridge. Idempotent; safe to re-run.
#
# Flatpak sandbox permissions are per-user. GNOME Calls runs as uid 1000
# (nuxel), so the override MUST be set as that user, not root. The GNOME
# runtime has no dconf GSettings module, so the launcher forces the keyfile
# backend; this script also writes org.gnome.Calls autoload-plugins to include
# 'ofono' so the oFono provider autoloads (the app default is ['mm','sip']).
#
# Run AS NUEXEL:  sudo -u nuxel services/nuxel-ofono-bridge/setup-flatpak-calls.sh
set -eu

# TELEPHONAGEDDON R5: GNOME Calls qualification is retired.  Keep this script
# fail-closed so invoking setup cannot re-enable a competing presenter.
echo "GNOME Calls setup is retired; use Nuxel Phone." >&2
exit 2
APP=org.gnome.Calls
CONFIG="${XDG_CONFIG_HOME:-$HOME/.var/app/$APP/config}"
KEYFILE="$CONFIG/glib-2.0/settings/keyfile"
DEFAULT_PLUGINS="['mm', 'ofono', 'sip']"

# 1) Allow GNOME Calls to talk to org.ofono on the SYSTEM bus (narrow, only
#    the single well-known name; no unrestricted system-bus access).
flatpak override --user --system-talk-name=org.ofono "$APP"

# 2) Ensure the oFono provider is in the autoload list (keyfile backend; the
#    gsettings strv is stored as the Python-ish ['a','b','c'] literal).
mkdir -p "$(dirname "$KEYFILE")"
touch "$KEYFILE"
if grep -q '^autoload-plugins=' "$KEYFILE"; then
    sed -i 's|^autoload-plugins=.*|autoload-plugins='"$DEFAULT_PLUGINS"'|' "$KEYFILE"
else
    # Append under an explicit section if present; otherwise create the section.
    if grep -q '^\[org/gnome/Calls\]' "$KEYFILE"; then
        sed -i '/^\[org\/gnome\/Calls\]/a autoload-plugins='"$DEFAULT_PLUGINS" "$KEYFILE"
    else
        printf '[org/gnome/Calls]\nautoload-plugins=%s\n' "$DEFAULT_PLUGINS" >> "$KEYFILE"
    fi
fi

echo "flatpak override for $APP:"
flatpak override --show --user "$APP"
echo "effective autoload-plugins:"
grep 'autoload-plugins' "$KEYFILE"
