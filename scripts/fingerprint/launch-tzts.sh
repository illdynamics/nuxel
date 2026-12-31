#!/bin/bash
ROOT=/root/fp-ree-shim/rootfs
exec chroot "$ROOT" /vendor/bin/tzts_daemon
