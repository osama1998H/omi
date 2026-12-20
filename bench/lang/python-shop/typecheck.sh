#!/bin/sh
cd "$1" || exit 2
exec python3 -m compileall -q shop
