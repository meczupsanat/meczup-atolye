#!/bin/sh
# Meczup Atölye MP4 istasyonu (Mac). İlk açılışta adres ve kod sorar, sonra her oturumda kendiliğinden başlar.
cd "$(dirname "$0")" || exit 1
exec python3 mp4_istasyonu.py "$@"
