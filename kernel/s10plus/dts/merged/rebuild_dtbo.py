#!/usr/bin/env python3
"""Retired unvalidated repacker; use the explicit offline packer instead."""
import sys

sys.exit('Refusing legacy hardcoded DTBO rebuild. Use tools/s10plus/camera-dtbo-pack.py '
         '--help with a fresh private full-partition readback. Offline packaging '
         'does not establish S-Boot acceptance or authorize flashing.')
