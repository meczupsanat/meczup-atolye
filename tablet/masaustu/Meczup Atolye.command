#!/bin/sh
# Meczup Atölye (macOS). Çift tıkla: ilk açılışta kurar, sonra Atölye'yi tarayıcıda açar.
cd "$(dirname "$0")" || exit 1
bekle() { printf 'Kapatmak için Enter… '; read -r _; }
if ! command -v python3 >/dev/null 2>&1 || ! python3 -c 'import sys; sys.exit(sys.version_info < (3, 10))' 2>/dev/null; then
  echo "Python 3.10 veya üstü bulunamadı."
  echo "python.org/downloads adresinden macOS için Python'u kur, sonra bu dosyayı yeniden aç."
  bekle; exit 1
fi
python3 kurulum.py --baslat --ac || bekle
