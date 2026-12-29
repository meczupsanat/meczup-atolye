"""C17 (ADR-042) · Telefon kapısı yalnız gerekince açık.

Tabletin ağa açık tek kapısı telefon panelinindir. Eskiden Atölye açıldığı an açılırdı; şimdi yalnız kullanacak biri varken açılır:
eşli telefon, eşli bilgisayar istasyonu, süren bir eşleştirme (QR ya da istasyon kodu) ya da sahibin verdiği uzak araç izni. Kapının
yeri (port, ev Wi-Fi'si, Tailscale) ve kimin girebildiği değişmedi. Okutulmayan QR yarım saat sonra eşleşme sayılmaz.
"""
from __future__ import annotations

import json
import socket
import threading
from datetime import datetime, timedelta, timezone

QR_SURESI = timedelta(minutes=30)
BAK = 20  # saniye: süresi dolan izin ve eşleştirme bu arayla fark edilir; açılması gerekince beklenmez
BEKLEYEN = 'telefon_eslesme_bekliyor'  # atelier_prefs: QR gösterildi, telefon henüz bağlanmadı

_kapi = None


def _now():
    return datetime.now(timezone.utc)


def _has(db, table):
    return bool(db.execute('SELECT 1 FROM sqlite_master WHERE name=?', (table,)).fetchone())


def _bekleyen(db):
    if not _has(db, 'atelier_prefs'):
        return {}
    row = db.execute('SELECT value FROM atelier_prefs WHERE key=?', (BEKLEYEN,)).fetchone()
    try:
        return json.loads(row[0]) if row and row[0] else {}
    except ValueError:
        return {}


def qr_gosterildi(db, digest):
    import atolye
    atolye._set_pref(db, BEKLEYEN, json.dumps({'digest': digest, 'until': (_now() + QR_SURESI).isoformat()}))


def gecerli(db, digest):
    wait = _bekleyen(db)
    return wait.get('digest') != digest or wait.get('until', '') > _now().isoformat()


def telefon_baglandi(db, digest):
    """Telefon QR'ı okuttu ve bağlandı: eşleşme kalıcıdır."""
    if _bekleyen(db).get('digest') == digest:
        db.execute('DELETE FROM atelier_prefs WHERE key=?', (BEKLEYEN,))


def telefon_esli(db, *, bekleyen=False):
    """Eşli telefon var mı? Okutulmamış QR eşleşme sayılmaz; ``bekleyen``: süresi dolmamışsa kapı için sayılır."""
    row = db.execute('SELECT digest FROM phone_session').fetchone()
    if not row:
        return False
    wait = _bekleyen(db)
    return wait.get('digest') != row[0] or bekleyen and wait.get('until', '') > _now().isoformat()


def gerekli(db):
    """Kapıyı şu an kullanacak biri var mı?"""
    stamp = _now().isoformat()
    return telefon_esli(db, bekleyen=True) \
        or _has(db, 'mp4_stations') and bool(db.execute('SELECT 1 FROM mp4_stations WHERE revoked=0').fetchone()) \
        or _has(db, 'mp4_station_codes') and bool(db.execute('SELECT 1 FROM mp4_station_codes WHERE used=0 AND expires>?', (stamp,)).fetchone()) \
        or _has(db, 'remote_tool_grants') and bool(db.execute(
            "SELECT 1 FROM remote_tool_grants WHERE revoked=0 AND state!='completed' AND expires>?", (stamp,)).fetchone())


class Kapi:
    """Açılıp kapanan telefon sunucusu. ``ac``: (host, port) → sunucu."""

    def __init__(self, port, ac):
        self.port, self.ac = int(port) or _bos_port(), ac
        self.server, self.closed, self.lock = None, False, threading.Lock()

    def ayarla(self, acik):
        with self.lock:
            if acik and not self.server and not self.closed:
                self.server = self.ac(('0.0.0.0', self.port))
                threading.Thread(target=self.server.serve_forever, daemon=True).start()
            elif not acik and self.server:
                server, self.server = self.server, None
                server.shutdown()
                server.socket.close()  # yeni bağlantı gelmez; süren istek kendi cevabını bitirir
                threading.Thread(target=server.server_close, daemon=True).start()

    def kapat(self):
        """Atölye duruyor: süren istekler biter, kapı yeniden açılmaz."""
        with self.lock:
            self.closed = True
            server, self.server = self.server, None
        if server:
            server.shutdown()
            server.server_close()


def _bos_port():
    with socket.socket() as probe:
        probe.bind(('0.0.0.0', 0))
        return probe.getsockname()[1]


def kur(port, ac):
    global _kapi
    _kapi = Kapi(port, ac)
    return _kapi


def tazele():
    """Kapıyı bugünkü ihtiyaca göre açar ya da kapatır. Kapı bu Atölye'de ayrı değilse (masaüstü) bir şey yapmaz."""
    if _kapi is None:
        return
    import atolye
    with atolye.database() as db:
        need = gerekli(db)
    try:
        _kapi.ayarla(need)
    except OSError as exc:
        raise ValueError(f'Telefon bağlantısı açılamadı: {_kapi.port} numaralı kapı başka bir uygulamada. Onu kapatıp yeniden dene.') from exc


def bekci(stop):
    """Arka plan: süresi dolan eşleştirmeyi ve izni kapatır."""
    import atolye
    while not stop.wait(BAK):
        try:
            tazele()
        except Exception as exc:
            atolye.background_failure('Telefon kapısı', exc, location='telefon_kapisi')
