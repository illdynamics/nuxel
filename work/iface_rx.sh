#!/bin/bash
echo "=== ims ifaces ==="; ip -br addr 2>/dev/null | grep -iE "ims|rmnet|wwan"; ip -br addr 2>/dev/null | grep -E "ImsMedia|ims"
echo "=== radiod sockets (udp) ==="; ss -lunp 2>/dev/null | grep -i radiod
echo "=== all udp listeners on radiod ==="; for p in $(pgrep -x nuxel-radiod); do ss -unp 2>/dev/null | grep "pid=$p" ; done
