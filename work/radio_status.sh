#!/bin/bash
export DBUS_SESSION_BUS_ADDRESS=unix:path=/run/nuxel-wayland/bus
call() { gdbus call --session --dest nl.nuxel.Radio1 --object-path /nl/nuxel/Radio1 --method "nl.nuxel.Radio1.$1" 2>&1; }
echo "## GetVoiceStatus"; call GetVoiceStatus
echo "## GetImsStatus"; call GetImsStatus
echo "## GetCapabilities"; call GetCapabilities
echo "## GetCalls"; call GetCalls
echo "## GetSignalInfo"; call GetSignalInfo
echo "## GetSmsStatus"; call GetSmsStatus
echo "## GetSimState"; call GetSimState
