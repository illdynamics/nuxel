#!/bin/bash
# Detached launcher for tzdaemon inside the compatibility chroot.
ROOT=/root/fp-ree-shim/rootfs
exec chroot "$ROOT" /vendor/bin/tzdaemon --log=file --verbose=dbg
