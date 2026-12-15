#!/usr/bin/env python3
"""Meczup Atölye MP4 istasyonu (S8) — Mac ve Windows.

Bilgisayar açıkken tablete (Tailscale ile) kendisi bağlanır, sıradaki MP4 işlerini alır, FFmpeg ile
üretir ve sonucu geri yükler. Bilgisayar kapalıyken iş tablette bekler; bu betik bir şey kaçırmaz.

İlk çalıştırmada Atölye'nin gösterdiği adres ve kodla bir kez eşleşir ve bilgisayar her açıldığında
kendiliğinden başlayacak şekilde kendini kaydeder. `--kaldir` ikisini de geri alır.
Gerekenler: Python 3.9+ ve FFmpeg (Mac: `brew install ffmpeg` · Windows: `winget install Gyan.FFmpeg`).
"""
import argparse
import base64
import ipaddress
import json
import os
from pathlib import Path
import platform
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from urllib.parse import urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parent / 'sunucu'))
import cinecode_studio  # noqa: E402
import local_studio_tools  # noqa: E402
import uzak_arac  # noqa: E402
import workspace_tools  # noqa: E402

VERSION = 1
IDLE_SECONDS = 30
OFFLINE_SECONDS = 60
HEARTBEAT_SECONDS = 30
LAUNCH_AGENT = 'com.meczup.mp4istasyonu'
STARTUP_NAME = 'Meczup MP4 istasyonu.cmd'


class Unpaired(Exception):
    """Tablet bu bilgisayarın eşleşmesini kaldırmış ya da anahtar geçersiz."""


def system():
    name = platform.system()
    return {'Darwin': 'mac', 'Windows': 'windows'}.get(name, name.lower() or 'bilinmiyor')


def config_dir():
    if system() == 'mac':
        base = Path.home() / 'Library' / 'Application Support' / 'MeczupIstasyon'
    elif system() == 'windows':
        base = Path(os.environ.get('APPDATA') or Path.home()) / 'MeczupIstasyon'
    else:
        base = Path(os.environ.get('XDG_CONFIG_HOME') or Path.home() / '.config') / 'meczup-istasyon'
    return Path(os.environ.get('MECZUP_ISTASYON_DIZINI') or base)


def config_path():
    return config_dir() / 'istasyon.json'


def load_config():
    try:
        return json.loads(config_path().read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return None


def save_config(data):
    path = config_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix('.tmp')
    temp.write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8')
    try:
        os.chmod(temp, 0o600)
    except OSError:
        pass
    os.replace(temp, path)


def log(message):
    line = time.strftime('%Y-%m-%d %H:%M:%S ') + message
    try:
        if sys.stdout:
            print(line, flush=True)
    except (OSError, ValueError):
        pass
    try:
        path = config_dir() / 'istasyon.log'
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.exists() and path.stat().st_size > 1024 * 1024:
            os.replace(path, path.with_suffix('.log.1'))
        with path.open('a', encoding='utf-8') as stream:
            stream.write(line + '\n')
    except OSError:
        pass


def capabilities():
    whisper = os.environ.get('MECZUP_WHISPER_MODEL', '')
    ffmpeg = bool(shutil.which('ffmpeg') and shutil.which('ffprobe'))
    import istasyon_araclari  # GEL-026-D4: yerel ComfyUI açıksa yetenek (isteğe bağlı; yalnız 127.0.0.1)
    return {'ffmpeg': ffmpeg, 'tesseract': bool(shutil.which('tesseract')),
            'whisper': bool(ffmpeg and shutil.which('whisper-cli') and whisper and Path(whisper).is_file()),
            'comfyui': istasyon_araclari.comfyui_ready()}


def check_address(url):
    """HTTPS her yerde; HTTP yalnız bu bilgisayarda ya da Tailscale ağında (100.64.0.0/10, WireGuard şifreli)."""
    parsed = urlsplit(url.strip())
    if parsed.scheme not in ('https', 'http') or not parsed.hostname or parsed.username or parsed.password \
            or parsed.query or parsed.fragment or parsed.path not in ('', '/'):
        raise ValueError('Atölye adresini yol eklemeden yaz (ör. http://100.101.102.103:8766).')
    if parsed.scheme == 'http' and parsed.hostname not in ('127.0.0.1', 'localhost', '::1'):
        try:
            tailnet = ipaddress.ip_address(parsed.hostname) in ipaddress.ip_network('100.64.0.0/10')
        except ValueError:
            tailnet = False
        if not tailnet:
            raise ValueError('Şifresiz bağlantı yalnız Tailscale adresine (100.x) izinli; başka adres için HTTPS kullan.')
    return url.strip().rstrip('/')


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


class Client:
    def __init__(self, url, token='', opener=None):
        self.endpoint = check_address(url) + '/api/mp4-istasyon'
        self.token = token
        self.opener = opener or urllib.request.build_opener(NoRedirect())

    def __call__(self, data):
        headers = {'Content-Type': 'application/json'}
        if self.token:
            headers['Authorization'] = 'Bearer ' + self.token
        req = urllib.request.Request(self.endpoint, json.dumps(data).encode(), headers)
        try:
            with self.opener.open(req, timeout=90) as response:
                raw = response.read(2_000_001)
        except urllib.error.HTTPError as exc:
            try:
                message = json.loads(exc.read(20000)).get('error') or str(exc)
            except ValueError:
                message = str(exc)
            if exc.code == 403:
                raise Unpaired(message) from None
            raise ValueError(message) from None
        if len(raw) > 2_000_000:
            raise ValueError('İstasyon yanıtı fazla büyük.')
        return json.loads(raw)


def pair(url, code, opener=None):
    client = Client(url, opener=opener)
    answer = client({'action': 'pair', 'code': code, 'name': (platform.node() or 'Bilgisayar')[:60],
                     'platform': system(), 'capabilities': capabilities(), 'version': VERSION})
    data = {'url': check_address(url), 'token': answer['token'], 'station': answer['station'], 'name': answer['name']}
    save_config(data)
    return data


class KeepAwake:
    """İş sürerken bilgisayarın uykuya geçmesini engeller (yalnız iş boyunca)."""

    def __enter__(self):
        self.process = None
        try:
            if system() == 'mac' and shutil.which('caffeinate'):
                self.process = subprocess.Popen(['caffeinate', '-i', '-w', str(os.getpid())])
            elif system() == 'windows':
                import ctypes
                ctypes.windll.kernel32.SetThreadExecutionState(0x80000000 | 0x00000001)
        except Exception:
            self.process = None
        return self

    def __exit__(self, *exc):
        try:
            if self.process:
                self.process.terminate()
            elif system() == 'windows':
                import ctypes
                ctypes.windll.kernel32.SetThreadExecutionState(0x80000000)
        except Exception:
            pass
        return False


def _insert_board(db, work, board):
    stamp = workspace_tools.stamp()
    db.execute('''INSERT INTO cinecode_storyboards(id,work,title,aspect,fps,audio_asset,audio_sha256,loudness_profile,
        beat_grid,scenes,style_frames_approved,approved_frame_indices,style_note,preview_html_asset,rendered_mp4_asset,
        version,created,updated,rendered_webm_asset) VALUES(?,?,?,?,?,?,?,?,'',?,?,?,?,'','',?,?,?,?)''',
               (board['id'], work, board['title'], board['aspect'], board['fps'], board['audio_asset'] or '',
                board['audio_sha256'] or '', board['loudness_profile'], json.dumps(board['scenes'], ensure_ascii=False),
                1 if board['style_frames_approved'] else 0, json.dumps(board['approved_frame_indices']),
                board.get('style_note') or '', board['version'], stamp, stamp,
                board.get('rendered_webm_asset') or ''))  # S15: 3B mekânlı planda çevrilecek kayıt


def process(client, packet):
    """Tek işi işler: indir → FFmpeg → yükle → bitir. Hata tablete bildirilir."""
    job, claim, spec = packet['job'], packet['claim'], packet['spec']
    chunk = packet.get('chunk') or 512 * 1024
    stop = threading.Event()
    errors = []

    def call(data):
        return client({**data, 'job': job, 'claim': claim})

    def beat():
        while not stop.wait(HEARTBEAT_SECONDS):
            try:
                call({'action': 'heartbeat'})
            except Exception as exc:  # kira kaybolduysa iş durur
                errors.append(str(exc))
                return

    thread = threading.Thread(target=beat, daemon=True)
    thread.start()
    control = local_studio_tools.CONTROL.set(lambda: not errors)
    try:
        with KeepAwake(), tempfile.TemporaryDirectory(prefix='meczup-istasyon-') as temp:
            root = Path(temp) / 'eser-dosyalari'
            root.mkdir()
            with sqlite3.connect(Path(temp) / 'istasyon.sqlite3') as db:
                db.row_factory = sqlite3.Row
                work = packet['work']
                if packet['kind'] == 'storyboard':
                    board = spec['board']
                    uzak_arac.prepare_db(db, work, spec['room'], None, title=board['title'], kind='Video')
                    cinecode_studio.initialize(db)
                else:
                    uzak_arac.prepare_db(db, work, spec['room'], spec['args'].get('_creative_preferences'))
                uzak_arac.download(db, root, work, spec['files'],
                                   lambda asset, offset: call({'action': 'read', 'asset': asset, 'offset': offset}))
                db.commit()
                if packet['kind'] == 'storyboard':
                    _insert_board(db, work, board)
                    result = cinecode_studio.render_mp4(db, root, work, board['id'], room=spec['room'], agent=spec['agent'])
                    outputs = [result['video']]
                else:
                    result = local_studio_tools.execute(db, root, work, spec['tool'], spec['args'],
                                                        room=spec['room'], agent=spec['agent'])
                    outputs = result['outputs']
                db.commit()
                uploads = uzak_arac.upload(
                    root, outputs,
                    lambda out: call({'action': 'upload_start', 'name': out['name'], 'size': out['bytes'],
                                      'sha256': out['sha256']})['upload'],
                    lambda upload, offset, data: call({'action': 'upload_chunk', 'upload': upload, 'offset': offset,
                                                       'data': base64.b64encode(data).decode()}),
                    size=chunk)
                return call({'action': 'finish', 'uploads': uploads})
    except Unpaired:
        raise
    except Exception as exc:
        message = str(exc) or exc.__class__.__name__
        if not errors:
            try:
                call({'action': 'fail', 'error': message[:700]})
            except Exception:
                pass
        raise ValueError(message) from None
    finally:
        local_studio_tools.CONTROL.reset(control)
        stop.set()
        thread.join(timeout=5)


def cycle(client):
    """Bir tur: kendini bildir, iş varsa al ve işle. İşlenen iş sayısını döndürür."""
    caps = capabilities()
    hello = client({'action': 'hello', 'capabilities': caps, 'name': (platform.node() or 'Bilgisayar')[:60],
                    'platform': system(), 'version': VERSION})
    if hello.get('blocked') and not caps['ffmpeg']:
        log('Sırada FFmpeg isteyen iş var ama FFmpeg bulunamadı. Mac: brew install ffmpeg · Windows: winget install Gyan.FFmpeg')
    done = 0
    while True:
        packet = client({'action': 'claim'})
        if not packet.get('job'):
            return done
        log('İş alındı: ' + packet.get('label', packet['job']))
        try:
            process(client, packet)
            log('İş tamamlandı: ' + packet.get('label', packet['job']))
        except ValueError as exc:
            log('İş tamamlanamadı: ' + str(exc))
        done += 1


def run(config, once=False):
    client = Client(config['url'], config['token'])
    log(f"MP4 istasyonu çalışıyor · {config['url']}")
    while True:
        try:
            cycle(client)
            wait = IDLE_SECONDS
        except Unpaired as exc:
            log('Eşleşme geçersiz: ' + str(exc) + ' Atölye’de yeni kod alıp --eslestir ile yeniden eşle.')
            return 2
        except (OSError, ValueError) as exc:
            log('Atölye’ye ulaşılamadı (tablet uykuda ya da Tailscale kapalı olabilir): ' + str(exc))
            wait = OFFLINE_SECONDS
        if once:
            return 0
        time.sleep(wait)


# ---------------------------------------------------------------- oturum açılışında başlatma

def _launch_agent_path():
    return Path.home() / 'Library' / 'LaunchAgents' / (LAUNCH_AGENT + '.plist')


def _startup_path():
    base = Path(os.environ.get('APPDATA') or Path.home())
    return base / 'Microsoft' / 'Windows' / 'Start Menu' / 'Programs' / 'Startup' / STARTUP_NAME


def install_autostart():
    script = str(Path(__file__).resolve())
    if system() == 'mac':
        import plistlib
        path = _launch_agent_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open('wb') as stream:
            plistlib.dump({'Label': LAUNCH_AGENT, 'ProgramArguments': [sys.executable, script],
                           'RunAtLoad': True, 'KeepAlive': {'SuccessfulExit': False},
                           'StandardOutPath': str(config_dir() / 'launchd.log'),
                           'StandardErrorPath': str(config_dir() / 'launchd.log')}, stream)
        subprocess.run(['launchctl', 'load', '-w', str(path)], check=False, capture_output=True)
        return path
    if system() == 'windows':
        path = _startup_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        pythonw = Path(sys.executable).with_name('pythonw.exe')
        runner = str(pythonw if pythonw.exists() else Path(sys.executable))
        path.write_text(f'@echo off\r\nstart "" /min "{runner}" "{script}"\r\n', encoding='utf-8')
        return path
    return None


def remove_autostart():
    removed = []
    if system() == 'mac':
        path = _launch_agent_path()
        if path.exists():
            subprocess.run(['launchctl', 'unload', '-w', str(path)], check=False, capture_output=True)
            path.unlink()
            removed.append(path)
    elif system() == 'windows':
        path = _startup_path()
        if path.exists():
            path.unlink()
            removed.append(path)
    return removed


def ask_pairing():
    print('Atölye → Yönetim → MP4 istasyonu → “Bilgisayarı eşle” ekranındaki adres ve kodu yaz.')
    url = input('Atölye adresi (ör. http://100.101.102.103:8766): ').strip()
    code = input('Eşleştirme kodu: ').strip()
    return url, code


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--eslestir', nargs='*', metavar=('ADRES', 'KOD'), help='Atölye adresi ve eşleştirme koduyla eşleş.')
    parser.add_argument('--bir-kez', action='store_true', help='Sıradaki işleri bir kez işle ve çık.')
    parser.add_argument('--kaldir', action='store_true', help='Oturum açılışında başlatmayı ve eşleşme bilgisini kaldır.')
    parser.add_argument('--oturumda-baslatma', action='store_true', help='Eşleşince kendini oturum açılışına kaydetme.')
    args = parser.parse_args(argv)
    if args.kaldir:
        for path in remove_autostart():
            print('Kaldırıldı: ' + str(path))
        config_path().unlink(missing_ok=True)
        print('Eşleşme bilgisi bu bilgisayardan silindi. Tabletteki kaydı Atölye → MP4 istasyonu → “Eşleşmeyi kaldır” ile sil.')
        return 0
    config = load_config()
    if args.eslestir is not None or not config:
        if args.eslestir and len(args.eslestir) == 2:
            url, code = args.eslestir
        else:
            url, code = ask_pairing()
        try:
            config = pair(url, code)
        except (Unpaired, ValueError, OSError) as exc:
            print('Eşleşemedi: ' + str(exc), file=sys.stderr)
            return 1
        print(f"Eşleşti: {config['name']}.")
        if not capabilities()['ffmpeg']:
            print('FFmpeg bulunamadı. Mac: brew install ffmpeg · Windows: winget install Gyan.FFmpeg')
        if not args.oturumda_baslatma:
            path = install_autostart()
            if path:
                print('Bilgisayar her açıldığında kendiliğinden başlayacak (' + str(path) + '). Geri almak için: --kaldir')
    return run(config, once=args.bir_kez)


if __name__ == '__main__':
    sys.exit(main())
