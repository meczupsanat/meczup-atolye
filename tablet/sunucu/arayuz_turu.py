"""Yol haritası 19: arayüz turu.

Masa her yeni sürümde bir kez, boştayken pencereleri gizli bir çerçevede kendisi açar ve
boş, yarım, yavaş ya da hata veren pencereyi bildirir. Bu modül sonucu saklar ve her sorunu
Hata kaydına (origin=web) düşürür. Tur hiçbir şey kaydetmez ya da göndermez: tarayıcı tarafı
tur kipinde POST isteklerini kendisi reddeder.
"""
import json

import build_info
import error_log
import workspace_tools as studio

STATUSES = {
    'tamam': 'Sorunsuz',
    'bos': 'Boş açıldı',
    'yarim': 'Bir kısmı yüklenemedi',
    'yuklenemedi': 'Yüklenemedi',
    'hata': 'Ekran hatası verdi',
    'yavas': 'Geç açıldı',
    'acilmadi': 'Açılmadı',
    'atlandi': 'Turda denenmedi (açılırken kayıt isteği yapıyor)',
}
PROBLEMS = set(STATUSES) - {'tamam', 'atlandi'}
MAX_WINDOWS = 60
KEEP = 20


def initialize(db):
    db.executescript('''
      CREATE TABLE IF NOT EXISTS ui_tours(
        id TEXT PRIMARY KEY,
        version TEXT NOT NULL,
        ran_at TEXT NOT NULL,
        windows INTEGER NOT NULL,
        problems INTEGER NOT NULL,
        results TEXT NOT NULL DEFAULT '[]'
      );
    ''')


def _clean(item):
    if not isinstance(item, dict):
        return None
    window = error_log.scrub(item.get('window', ''), 80).strip()
    status = str(item.get('status', ''))
    if not window or status not in STATUSES:
        return None
    try:
        ms = max(0, min(int(item.get('ms') or 0), 600000))
    except (TypeError, ValueError):
        ms = 0
    return {'window': window, 'status': status, 'detail': error_log.scrub(item.get('detail', ''), 200), 'ms': ms}


def record(db, data):
    """Turun sonucunu saklar; her sorunlu pencere Hata kaydına bir satır olur."""
    if not isinstance(data, dict) or not isinstance(data.get('results'), list):
        raise ValueError('Tur sonucu listesi gerekli.')
    results = [r for r in (_clean(i) for i in data['results'][:MAX_WINDOWS]) if r]
    if not results:
        raise ValueError('Turda geçerli pencere sonucu yok.')
    version = error_log.scrub(data.get('version', ''), 40) or build_info.VERSION
    problems = [r for r in results if r['status'] in PROBLEMS]
    identity = studio.identifier()
    db.execute('INSERT INTO ui_tours(id,version,ran_at,windows,problems,results) VALUES(?,?,?,?,?,?)',
               (identity, version, studio.stamp(), len(results), len(problems),
                json.dumps(results, ensure_ascii=False)))
    db.execute('DELETE FROM ui_tours WHERE id NOT IN (SELECT id FROM ui_tours ORDER BY ran_at DESC, rowid DESC LIMIT ?)',
               (KEEP,))
    for r in problems:
        message = f"Arayüz turu: {r['window']} penceresi — {STATUSES[r['status']].lower()}"
        if r['detail']:
            message += f": {r['detail']}"
        error_log.record(db, origin='web', message=message, screen=r['window'],
                         location='arayuz-turu', version=version,
                         steps=[f"Tur {r['window']} penceresini açtı ({r['ms']} ms)"])
    return {'id': identity, 'windows': len(results), 'problems': len(problems)}


def latest(db):
    if not db.execute("SELECT 1 FROM sqlite_master WHERE name='ui_tours'").fetchone():
        return None
    row = db.execute('SELECT * FROM ui_tours ORDER BY ran_at DESC, rowid DESC LIMIT 1').fetchone()
    if not row:
        return None
    item = dict(row)
    item['results'] = json.loads(item['results'] or '[]')
    return item
