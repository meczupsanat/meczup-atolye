#!/bin/sh
# Meczup Atölye (Linux). İlk açılışta kurar, uygulama menüsüne ekler, sonra Atölye'yi tarayıcıda açar.
cd "$(dirname "$0")" || exit 1
bekle() { printf 'Kapatmak için Enter… '; read -r _; }
if ! command -v python3 >/dev/null 2>&1 || ! python3 -c 'import sys; sys.exit(sys.version_info < (3, 10))' 2>/dev/null; then
  echo "Python 3.10 veya üstü bulunamadı. Örneğin Ubuntu'da: sudo apt install python3 python3-venv"
  bekle; exit 1
fi
if [ ! -d calisma-ortami ] && ! python3 -c 'import ensurepip' 2>/dev/null; then
  echo "Python'un venv parçası eksik. Örneğin Ubuntu'da: sudo apt install python3-venv"
  bekle; exit 1
fi
python3 kurulum.py --baslat --ac || bekle
