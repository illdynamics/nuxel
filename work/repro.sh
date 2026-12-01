#!/bin/bash
set -e
HERE=/root/nx-radio-build
cd "$HERE"
sed -n '79,90p' install.sh
