#!/usr/bin/env python3
"""Create the personal desktop runtime without changing system Python or user data."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
import venv


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--kontrol',action='store_true',help='Yalnız bağımlılıkları göster; kurulum yapma')
    parser.add_argument('--baslat',action='store_true',help='Kurulumdan sonra Atölye’yi aç')
    args=parser.parse_args();base=Path(__file__).resolve().parent
    if sys.version_info<(3,10):raise SystemExit('Python 3.10 veya üzeri gerekli.')
    for name in ('ffmpeg','ffprobe','tesseract','pdftoppm','whisper-cli'):
        print(name+': '+('mevcut' if shutil.which(name) else 'kurulu değil · ilgili araç açık bir engel gösterecek'))
    if args.kontrol:return
    folder=base/'calisma-ortami'
    if not folder.exists():venv.EnvBuilder(with_pip=True).create(folder)
    python=folder/('Scripts/python.exe' if os.name=='nt' else 'bin/python')
    subprocess.run([str(python),'-m','pip','install','-r',str(base/'requirements.txt')],check=True)
    print('Meczup kişisel masaüstü ortamı hazır. Veri tablet/veri altında korunur.')
    if args.baslat:subprocess.run([str(python),str(base/'sunucu/atolye.py'),'--data-dir',str(base/'veri')],check=True)


if __name__=='__main__':main()
