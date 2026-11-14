#!/bin/sh
set -eu
base=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
exec python3 "$base/sunucu/atolye.py" --data-dir "$base/veri" "$@"
