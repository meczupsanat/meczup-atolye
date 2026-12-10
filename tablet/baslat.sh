#!/bin/sh
set -eu
base=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
python=python3
if [ -x "$base/calisma-ortami/bin/python" ]; then python="$base/calisma-ortami/bin/python"; fi
exec "$python" "$base/sunucu/atolye.py" --data-dir "$base/veri" "$@"
