#!/bin/sh
set -eu
umask 077
install -d -m 700 -o brunata -g brunata /data/brunata
exec gosu brunata python -m app
