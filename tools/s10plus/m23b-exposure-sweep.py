#!/usr/bin/env python3
"""M23B R6 Darknessageddon exposure/gain sweep (physical, front sensors).

Multi-frame RAW10 BA10 capture from the V4L2 CSIS video node with sensor
subdev exposure/gain control. Black-level-subtracted statistics over an
auto-detected active region (padding/optical-black border excluded),
illuminated-region statistics, temporal noise at fixed control points,
fresh-sequence verification and repeated default control points.

Usage: m23b-exposure-sweep.py [--role front_aux|front_main] [--out DIR]
                              [--frames N] [--video /dev/videoN] [--subdev PATH]
"""
import argparse, json, os, struct, sys, time
from pathlib import Path

V4L2_CID_EXPOSURE = 0x00980911          # V4L2_CID_BASE+17
V4L2_CID_ANALOGUE_GAIN_CANDIDATES = (0x009a0903, 0x00980a03)  # IMAGE_SOURCE_CLASS_BASE+3 / user fallback

def ioctl(fd, req, arg=0):
    import fcntl
    return fcntl.ioctl(fd, req, arg)

# v4l2 ioctls
VIDIOC_QUERYCTRL = 0xC02C5644
VIDIOC_G_CTRL = 0xC02C5647
VIDIOC_S_CTRL = 0xC02C5648
VIDIOC_G_FMT = 0xC06C5612  # struct v4l2_format ~ 0x6c? compute below properly
