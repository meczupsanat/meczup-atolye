"""Yol haritası 21: görülüp geçilen kart.

Bugün'ün "Kuyrukta ve yürüyen" bölümündeki bilgi kartları için 0 token sayım: hangi tür kart hangi gün
göründü, sahip açtı mı. İçerik girmez; yalnız kart türü ve gün. Bir tür kart 14 günün en az 7'sinde
görünüp hiç açılmadıysa Bugün'e "Bu kartlar gelmesin mi?" önerisi düşer (owner_actions, Geri al ile).

Gizleme yalnız bilgi kartlarına uygulanır: onay bekleyen, işlem gereken ve sıradaki ekip işi kartları
hiçbir zaman gizlenmez. Gizlenen kart kendi ekranında (Ajanlar, Yayın, Meczup Paketi) yerinde durur.
"""
from datetime import datetime, timedelta, timezone

import workspace_tools as studio

HIDEABLE_LANES = {'running'}
KINDS = {
    'agent': 'Yürüyen ajan görevi',
    'team': 'Yürüyen ekip işi',
    'publication': 'Planlanan yayın',
    'hierarchy': 'Çalışan Meczup Paketi',
    'plan_wait': 'Plan bekleyen iş',
    'production': 'Üretim',
}
WINDOW_DAYS = 14
MIN_DAYS = 7
RULE = 'kart_gizle:'


def initialize(db):
    db.executescript('''
      CREATE TABLE IF NOT EXISTS card_views(
        kind TEXT NOT NULL, day TEXT NOT NULL,
        views INTEGER NOT NULL DEFAULT 0, opens INTEGER NOT NULL DEFAULT 0,
        PRIMARY KEY(kind, day)
      );
    ''')


def _ready(db):
    return bool(db.execute("SELECT 1 FROM sqlite_master WHERE name='card_views'").fetchone())


def _today(now=None):
    return (now or datetime.now(timezone.utc)).astimezone(timezone(timedelta(hours=3))).date().isoformat()


def record(db, data, now=None):
    """İstemci: {seen: [tür, …]} ya da {opened: tür}. Bilinmeyen tür sessizce atlanır."""
    if not isinstance(data, dict):
        raise ValueError('Kart görünümü alanları nesne olmalı.')
    if not _ready(db):
        initialize(db)
    day = _today(now)
    seen = data.get('seen') if isinstance(data.get('seen'), list) else []
    kinds = {k for k in seen[:20] if k in KINDS}
    for kind in kinds:
        db.execute('INSERT INTO card_views(kind,day,views) VALUES(?,?,1) '
                   'ON CONFLICT(kind,day) DO UPDATE SET views=views+1', (kind, day))
    opened = data.get('opened')
    if opened in KINDS:
        db.execute('INSERT INTO card_views(kind,day,opens) VALUES(?,?,1) '
                   'ON CONFLICT(kind,day) DO UPDATE SET opens=opens+1', (opened, day))
    return {'ok': True, 'kinds': len(kinds) + (1 if opened in KINDS else 0)}


def passed(db, now=None):
    """Görülüp hiç açılmayan türler: [(tür, gün sayısı)]."""
    if not _ready(db):
        return []
    since = _today((now or datetime.now(timezone.utc)) - timedelta(days=WINDOW_DAYS - 1))
    out = []
    for row in db.execute('SELECT kind, COUNT(*) AS days, SUM(opens) AS opens FROM card_views '
                          'WHERE day>=? AND views>0 GROUP BY kind', (since,)):
        if row[1] >= MIN_DAYS and not row[2]:
            out.append((row[0], row[1]))
    return out


def hidden(db):
    """Sahibin "gelmesin" dediği türler."""
    import owner_actions
    return {kind for kind in KINDS if owner_actions.rule_on(db, RULE + kind)}


def filter_items(db, items):
    """Gizlenen türün bilgi kartı Bugün'den düşer; karar ve duran iş kartı hiçbir zaman düşmez."""
    gone = hidden(db)
    if not gone:
        return items
    return [i for i in items if not (i.get('lane') in HIDEABLE_LANES and i.get('kind') in gone)]
