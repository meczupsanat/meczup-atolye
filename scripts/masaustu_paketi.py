#!/usr/bin/env python3
"""Yol haritası 29: Windows, macOS ve Linux için çift tıklanan masaüstü paketi (ZIP).

Paket yalnız masaüstü Atölye'sini taşır: sunucu, kurulum, gereksinimler, o sisteme ait başlatıcı ve kısa
BENI_OKU. Kişisel veri (veri/), çalışma ortamı, testler, Android ve imza dosyaları pakete girmez.

    python scripts/masaustu_paketi.py --os windows --cikti dist
    python scripts/masaustu_paketi.py --dene dist/meczup-atolye-windows.zip   # aç, kur, Atölye açılıyor mu
"""
import argparse
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
import zipfile

ROOT = Path(__file__).resolve().parents[1]
TABLET = ROOT / 'tablet'
FOLDER = 'Meczup Atolye'
LAUNCHERS = {'windows': 'Meczup Atolye.cmd', 'macos': 'Meczup Atolye.command', 'linux': 'Meczup Atolye.sh'}
SKIP_DIRS = {'__pycache__', 'veri', 'calisma-ortami'}
SKIP_SUFFIXES = ('.pyc', '.pyo', '.sqlite3', '.p12', '.jks', '.keystore')


def version():
    namespace = {}
    exec((TABLET / 'sunucu/build_info.py').read_text(encoding='utf-8'), namespace)
    return namespace['VERSION']


def readme(target):
    launcher = LAUNCHERS[target]
    steps = {
        'windows': [f'"{launcher}" dosyasına çift tıkla.',
                    'Python yoksa pencere nereden kuracağını söyler: python.org/downloads, kurulumda '
                    '"Add python.exe to PATH" kutusunu işaretle.'],
        'macos': [f'"{launcher}" dosyasına sağ tıkla, Aç de (ilk seferde macOS bilinmeyen geliştirici uyarısı verir).',
                  'Python yoksa pencere söyler: python.org/downloads adresinden macOS için kur.'],
        'linux': [f'Terminalde bu klasöre gir ve sh "{launcher}" çalıştır. İlk kurulumdan sonra uygulama menüsünde '
                  '"Meczup Atölye" olarak durur.',
                  'Python yoksa: sudo apt install python3 python3-venv (Ubuntu ve benzerleri).'],
    }[target]
    lines = [f'Meczup Atölye {version()} · masaüstü paketi ({target})', '',
             *[f'{n}. {step}' for n, step in enumerate(steps, 1)],
             f'{len(steps) + 1}. İlk açılışta gerekenler bir kez kurulur (internet gerekir); sonraki açılışlar hızlıdır.',
             f'{len(steps) + 2}. Atölye tarayıcıda kendiliğinden açılır ve bağlanır. Pencereyi kapatınca Atölye de kapanır.',
             '', 'Çalışma verin bu klasördeki "veri" klasöründe durur. Yeni sürüme geçerken "veri" klasörünü yeni pakete taşı.',
             'Video ve ses için FFmpeg, belge okuma için Tesseract ayrıca kurulursa ilgili araçlar açılır.']
    return '\r\n'.join(lines) + '\r\n' if target == 'windows' else '\n'.join(lines) + '\n'


def _server_files():
    """Depoda izlenen sunucu dosyaları (yerel çalışma artığı pakete girmez); git yoksa klasörün kendisi."""
    try:
        listed = subprocess.run(['git', '-C', str(ROOT), 'ls-files', '-z', 'tablet/sunucu'], check=True,
                                capture_output=True).stdout.decode('utf-8').split('\0')
        files = [ROOT / name for name in listed if name]
    except (OSError, subprocess.CalledProcessError):
        files = []
    return sorted(files or (TABLET / 'sunucu').rglob('*'))


def members(target):
    """(zip içindeki yol, kaynak dosya ya da metin, çalıştırılabilir mi) üçlüleri."""
    yield f'{FOLDER}/{LAUNCHERS[target]}', TABLET / 'masaustu' / LAUNCHERS[target], target != 'windows'
    yield f'{FOLDER}/BENI_OKU.txt', readme(target), False
    for name in ('kurulum.py', 'requirements.txt'):
        yield f'{FOLDER}/{name}', TABLET / name, False
    for path in _server_files():
        rel = path.relative_to(TABLET)
        if path.is_dir() or SKIP_DIRS.intersection(rel.parts) or path.name.endswith(SKIP_SUFFIXES):
            continue
        yield f'{FOLDER}/{rel.as_posix()}', path, False


def build(target, out_dir):
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / f'meczup-atolye-{target}.zip'
    with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as archive:
        for name, source, executable in members(target):
            info = zipfile.ZipInfo(name, date_time=(2026, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.create_system = 3  # Unix izinleri okunur (macOS Arşiv İzlencesi ve unzip)
            info.external_attr = (0o100755 if executable else 0o100644) << 16
            data = source.encode('utf-8') if isinstance(source, str) else Path(source).read_bytes()
            archive.writestr(info, data)
    return out


def _free_port():
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 0))
        return sock.getsockname()[1]


def smoke(package, timeout=120):
    """Paketi boş bir klasörde açar, kurulumu çalıştırır, Atölye'yi başlatıp ana sayfanın geldiğini dener."""
    with tempfile.TemporaryDirectory() as temp:
        with zipfile.ZipFile(package) as archive:
            archive.extractall(temp)
        base = Path(temp) / FOLDER
        subprocess.run([sys.executable, str(base / 'kurulum.py'), '--kisayolsuz'], check=True)
        python = base / 'calisma-ortami' / ('Scripts/python.exe' if os.name == 'nt' else 'bin/python')
        port = _free_port()
        env = {**os.environ, 'PYTHONIOENCODING': 'utf-8'}
        server = subprocess.Popen([str(python), str(base / 'sunucu/atolye.py'), '--data-dir', str(base / 'veri'),
                                   '--port', str(port), '--phone-port', str(_free_port())], env=env)
        try:
            deadline, last = time.time() + timeout, None
            while time.time() < deadline:
                if server.poll() is not None:
                    raise SystemExit(f'Atölye açılırken kapandı (çıkış {server.returncode}).')
                try:
                    with urllib.request.urlopen(f'http://127.0.0.1:{port}/', timeout=5) as response:
                        body = response.read().decode('utf-8', 'replace')
                    if response.status == 200 and 'Meczup' in body:
                        print(f'Paket çalışıyor: {package} · Atölye 127.0.0.1:{port} açıldı.')
                        return True
                except OSError as exc:
                    last = exc
                time.sleep(1)
            raise SystemExit(f'Atölye {timeout} saniyede açılmadı: {last}')
        finally:
            server.terminate()
            try:
                server.wait(15)
            except subprocess.TimeoutExpired:
                server.kill()
            # Windows'ta sunucu kapanmadan klasör silinemez.
            shutil.rmtree(base / 'veri', ignore_errors=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--os', choices=sorted(LAUNCHERS), action='append', help='Paket hazırlanacak sistem')
    parser.add_argument('--cikti', default='dist', help='Paketlerin yazılacağı klasör')
    parser.add_argument('--dene', help='Hazır paketi açıp kur ve Atölye açılıyor mu dene')
    args = parser.parse_args(argv)
    if args.dene:
        smoke(args.dene)
        return
    for target in args.os or sorted(LAUNCHERS):
        print(build(target, args.cikti))


if __name__ == '__main__':
    main()
