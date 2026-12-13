#!/usr/bin/env python3
"""Create the personal desktop runtime without changing system Python or user data."""
import argparse
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import sys
import venv

TOOLS = ('ffmpeg', 'ffprobe', 'tesseract', 'pdftoppm', 'whisper-cli')
MARKER = '.kurulum-tamam'


def runtime_python(folder):
    return folder / ('Scripts/python.exe' if os.name == 'nt' else 'bin/python')


def requirements_digest(base):
    return hashlib.sha256((base / 'requirements.txt').read_bytes()).hexdigest()


def ready(base):
    """Yol haritası 29: çalışma ortamı kurulu ve gereksinimler değişmediyse ikinci açılış pip'e (ağa) gitmez."""
    folder = base / 'calisma-ortami'
    marker = folder / MARKER
    return (runtime_python(folder).exists() and marker.exists()
            and marker.read_text(encoding='utf-8').strip() == requirements_digest(base))


def install(base):
    folder = base / 'calisma-ortami'
    if not folder.exists():
        venv.EnvBuilder(with_pip=True).create(folder)
    python = runtime_python(folder)
    subprocess.run([str(python), '-m', 'pip', 'install', '--disable-pip-version-check', '-r',
                    str(base / 'requirements.txt')], check=True)
    (folder / MARKER).write_text(requirements_digest(base) + '\n', encoding='utf-8')
    return python


def linux_shortcut(base, home=None):
    """Linux'ta uygulama menüsüne "Meczup Atölye" kısayolu (yalnız kullanıcının kendi menüsü)."""
    launcher = base / 'Meczup Atolye.sh'
    if not sys.platform.startswith('linux') or not launcher.exists():
        return None
    target = Path(home or Path.home()) / '.local/share/applications/meczup-atolye.desktop'
    target.parent.mkdir(parents=True, exist_ok=True)
    icon = base / 'sunucu/web/simge-192.png'
    target.write_text('[Desktop Entry]\nType=Application\nName=Meczup Atölye\n'
                      f'Exec=sh "{launcher}"\nIcon={icon}\nTerminal=true\nCategories=AudioVideo;Office;\n',
                      encoding='utf-8')
    return target


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--kontrol', action='store_true', help='Yalnız bağımlılıkları göster; kurulum yapma')
    parser.add_argument('--baslat', action='store_true', help='Kurulumdan sonra Atölye’yi aç')
    parser.add_argument('--ac', action='store_true', help='Atölye açılınca tarayıcıda kendiliğinden bağlan')
    parser.add_argument('--yenile', action='store_true', help='Gereksinimleri yeniden kur')
    parser.add_argument('--kisayolsuz', action='store_true', help='Linux menü kısayolu ekleme (paket denemesi)')
    args, rest = parser.parse_known_args(argv)
    base = Path(__file__).resolve().parent
    if sys.version_info < (3, 10):
        raise SystemExit('Python 3.10 veya üzeri gerekli.')
    for name in TOOLS:
        print(name + ': ' + ('mevcut' if shutil.which(name) else 'kurulu değil · ilgili araç açık bir engel gösterecek'))
    if args.kontrol:
        return
    folder = base / 'calisma-ortami'
    if args.yenile or not ready(base):
        python = install(base)
        shortcut = None if args.kisayolsuz else linux_shortcut(base)
        print('Meczup kişisel masaüstü ortamı hazır. Veri ' + str(base / 'veri') + ' altında korunur.')
        if shortcut:
            print('Uygulama menüsüne "Meczup Atölye" eklendi.')
    else:
        python = runtime_python(folder)
    if args.baslat:
        extra = ['--tarayicida-ac'] if args.ac else []
        subprocess.run([str(python), str(base / 'sunucu/atolye.py'), '--data-dir', str(base / 'veri'), *extra, *rest],
                       check=True)


if __name__ == '__main__':
    main()
