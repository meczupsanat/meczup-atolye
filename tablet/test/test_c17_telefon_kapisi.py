"""C17: telefon kapısı (ağa açık tek kapı) yalnız ona ihtiyaç varken açıktır: eşli telefon, eşli bilgisayar istasyonu ya da süren bir
eşleştirme. Tabletin gerçek başlatıcısı (``android_atolye``) ayrı süreçte açılır; kapıya ağdan bakılır."""
import http.server
import json
import os
import socket
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.error
import urllib.request
from pathlib import Path

import telefon_kapisi

SERVER = Path(__file__).resolve().parents[1] / 'sunucu'
BASLAT = '''
import json, sys, os
sys.path.insert(0, sys.argv[1])
import android_atolye, atolye
info = android_atolye.start_tablet(sys.argv[2], 0, 0)
print(json.dumps({'admin': info['admin_url'].rstrip('/'), 'telefon': 'http://127.0.0.1:%d' % atolye.STATION_PORT, 'kod': info['admin_code'],
                  'adres': info['phone_url']}), flush=True)
for line in sys.stdin:
    exec(line)
    print('tamam', flush=True)
android_atolye.stop_tablet(3)
'''


class Tablet:
    def __init__(self, folder):
        dead = 'http://127.0.0.1:9'
        self.process = subprocess.Popen([sys.executable, '-c', BASLAT, str(SERVER), str(folder)], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                        stderr=subprocess.DEVNULL, text=True,
                                        env={**os.environ, 'HTTPS_PROXY': dead, 'HTTP_PROXY': dead, 'https_proxy': dead, 'http_proxy': dead})
        self.info = json.loads(self.process.stdout.readline())

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.process.stdin.close()
        self.process.wait(20)
        self.process.stdout.close()

    def calistir(self, code):
        """Sunucunun içinde tek satır (yalnız saat ilerletmek için)."""
        self.process.stdin.write(code + '\n')
        self.process.stdin.flush()
        assert self.process.stdout.readline().strip() == 'tamam'

    def istek(self, base, path, data=None, code=''):
        request = urllib.request.Request(base + path, None if data is None else json.dumps(data).encode(),
                                         {'Content-Type': 'application/json', 'Authorization': 'Bearer ' + code})
        try:
            with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(request, timeout=10) as reply:
                return json.loads(reply.read() or b'{}') if path.startswith('/api/') else reply.status
        except urllib.error.HTTPError as error:
            return error.code

    def yonet(self, path, data=None):
        return self.istek(self.info['admin'], path, data, self.info['kod'])

    def kapi(self):
        """Kapı ağdan bakınca açık mı?"""
        try:
            self.istek(self.info['telefon'], '/telefon')
            return True
        except (urllib.error.URLError, ConnectionError):
            return False

    def kapandi(self, seconds=5):
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            if not self.kapi():
                return True
            time.sleep(.2)
        return False


class TelefonKapisi(unittest.TestCase):
    def setUp(self):
        self.folder = Path(self.enterContext(tempfile.TemporaryDirectory()))

    def test_telefon_eslenince_acilir_kaldirilinca_kapanir(self):
        with Tablet(self.folder) as t:
            print('\n  eşli telefon yok → kapı', 'açık' if t.kapi() else 'kapalı')
            self.assertFalse(t.kapi())
            self.assertEqual(t.yonet('/api/telefon-eslestir', {'action': 'status'}), {'paired': False, 'ready': True})
            made = t.yonet('/api/telefon-eslestir', {'action': 'pair'})
            print('  QR oluşturuldu → kapı', 'açık' if t.kapi() else 'kapalı')
            self.assertTrue(t.kapi())  # QR ekrana gelmeden kapı hazır
            self.assertIn('/telefon', made['lan'])
            self.assertEqual(t.istek(made['lan'].removesuffix('/telefon'), '/telefon'), 200)  # ev Wi-Fi'sindeki adresten
            self.assertEqual(t.istek(t.info['telefon'], '/api/telefon-ozet', code='x' * 43), 401)
            self.assertIn('works', t.istek(t.info['telefon'], '/api/telefon-ozet', code=made['code']))
        with Tablet(self.folder) as t:  # ev Wi-Fi'si: eşli telefon ertesi gün de aynı yoldan bağlanır
            print('  ertesi gün, eşli telefon var → kapı', 'açık' if t.kapi() else 'kapalı')
            self.assertIn('works', t.istek(t.info['telefon'], '/api/telefon-ozet', code=made['code']))
            t.yonet('/api/telefon-eslestir', {'action': 'revoke'})
            self.assertTrue(t.kapandi())
            print('  eşleşme kaldırıldı → kapı kapalı')
            self.assertEqual(t.yonet('/api/telefon-eslestir', {'action': 'status'})['ready'], True)
            t.yonet('/api/telefon-eslestir', {'action': 'pair'})  # yeniden eşlenebilir
            self.assertTrue(t.kapi())

    def test_okutulmayan_qr_kapiyi_acik_birakmaz(self):
        with Tablet(self.folder) as t:
            t.yonet('/api/telefon-eslestir', {'action': 'pair'})
            self.assertTrue(t.kapi())
            t.calistir("import telefon_kapisi as k; k._now=lambda n=k._now: n()+k.QR_SURESI; k.tazele()")
            self.assertTrue(t.kapandi())
            self.assertFalse(t.yonet('/api/telefon-eslestir', {'action': 'status'})['paired'])  # pencere açılınca yeni QR kendiliğinden

    def test_bilgisayar_istasyonu(self):
        with Tablet(self.folder) as t:
            code = t.yonet('/api/mp4-istasyonu', {'action': 'code'})['code']
            self.assertTrue(t.kapi())  # kod beklenirken
            paired = t.istek(t.info['telefon'], '/api/mp4-istasyon', {'action': 'pair', 'code': code, 'name': 'Mac', 'capabilities': {'ffmpeg': True}})
            self.assertIn('token', paired)
            t.calistir("import telefon_kapisi as k; k._now=lambda n=k._now: n()+k.QR_SURESI; k.tazele()")
            self.assertTrue(t.kapi())  # eşli bilgisayar var
            t.yonet('/api/mp4-istasyonu', {'action': 'revoke', 'station': paired['station']})
            self.assertTrue(t.kapandi())

    def test_kapi_baskasindaysa_atolye_yine_acilir(self):
        with socket.socket() as other:
            other.bind(('0.0.0.0', 0))
            other.listen()
            door = telefon_kapisi.Kapi(other.getsockname()[1], lambda address: http.server.ThreadingHTTPServer(address, http.server.BaseHTTPRequestHandler))
            with self.assertRaises(OSError):
                door.ayarla(True)
        door.ayarla(True)  # öteki uygulama kapanınca açılır
        self.assertTrue(door.server)
        door.ayarla(True)
        door.ayarla(False)
        door.ayarla(True)  # kapanıp hemen yeniden açılabilir
        door.kapat()
        door.ayarla(True)
        self.assertIsNone(door.server)  # Atölye dururken yeniden açılmaz

    def test_uzak_arac_izni_ve_eski_surumun_eslesmesi(self):
        import sqlite3
        db = sqlite3.connect(':memory:')
        self.addCleanup(db.close)
        db.executescript('CREATE TABLE phone_session(digest TEXT); CREATE TABLE remote_tool_grants(revoked INT,state TEXT,expires TEXT);')
        self.assertFalse(telefon_kapisi.gerekli(db))
        db.execute("INSERT INTO remote_tool_grants VALUES(0,'ready','2020-01-01')")
        self.assertFalse(telefon_kapisi.gerekli(db))  # süresi dolmuş
        db.execute("INSERT INTO remote_tool_grants VALUES(0,'ready','2999-01-01')")
        self.assertTrue(telefon_kapisi.gerekli(db))
        db.execute('DELETE FROM remote_tool_grants')
        db.execute("INSERT INTO phone_session VALUES('eski')")  # önceki sürümde eşlenmiş telefon yeniden QR okutmaz
        self.assertTrue(telefon_kapisi.gerekli(db))


if __name__ == '__main__':
    unittest.main()
