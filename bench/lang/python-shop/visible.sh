#!/bin/sh
cd "$1" || exit 2
exec pytest -q -p no:cacheprovider tests --ignore=tests/hidden
