"""M4 (sahip, 6 Aralık 2026): S28 döngüsü kapansın — kod gerektirmeyen öneri Bugün'de tek dokunuş.

S28 (`owner_touch.py`) sahibin dokunuşlarını sayıyor ve haftada bir, 5+ tekrar eden elle adımları
"Sonraki tur" kutusuna öneri olarak yazıyordu; hiçbiri uygulanamıyordu, döngü kapanmıyordu. Burada (0 token):

* Kod gerektirmeyen öneriler — mekanizması kodda zaten var, yalnız sahibin "evet"i eksik — Bugün'de
  "Kararını bekleyenler" altında tek satır: uygula ya da Hayır. Uygulanınca özette tek satır kalır,
  tek dokunuşla geri alınır.
    - **Güven ver** (S1): bir türü art arda eşik kadar düzeltmeden onayladın → `trust_system.grant`;
      geri al → `trust_system.revoke`. S2 "her zaman onay" kapsamı değişmez.
    - **Onayı kaldır**: rutin yorum yanıtı otomatiği kapalıyken rutin yanıtları sen onaylıyorsun →
      `autonomy_settings.auto_reply_routine_comments`; sohbette bağlam önizlemesini açtın ve hep "gönder"
      diyorsun → bu cihazdaki ayar (`meczup-ayar-baglam-onizle`) kapanır.
    - **Bir adımı Meczup yapsın**: ücretli anahtar yokken (her çağrı ücretsiz katmanda, çift ücret
      olamaz) zaman aşımı ya da ağ kopmasıyla duran işi sen yeniden deniyorsun → `stopped_runs` bu
      durumda da kendisi yeniden dener (en çok 3 kez, 10 dakika arayla).
* Kod gerektirenler (eşleşen mekanizma yok) S28'in haftalık yolundan "Sonraki tur" kutusuna düşer;
  M2c'nin kod aracı önerileri de oraya gider (`model_learning`). Bir dokunuş grubu buradaki bir
  mekanizmanın kapsamındaysa (ör. paylaşım/yorum onayı S1 güveninin kapsamında) Sonraki tur'a yazılmaz.

Hayır denen öneri 30 gün yeniden açılmaz. Öneriler yalnız sayıya dayanır; içerik okunmaz.
"""
from __future__ import annotations

import re
from datetime import datetime, timedelta, timezone

import workspace_tools as studio

HOLD_DAYS = 30            # "Hayır"dan sonra aynı öneri bu kadar gün açılmaz
TOUCH_DAYS = 7
TOUCH_THRESHOLD = 5       # S28 haftalık eşiğiyle aynı
RETRY_DAYS = 14
RETRY_THRESHOLD = 3       # duran işi elle yeniden deneme
COMMENT_OFF_REASON = 'Otomatik yorum yanıtı kapalı'

# Sahibin dokunduğu kart (web'de data-card) → hangi mekanizmanın kapsamında. Bunlar Sonraki tur'a yazılmaz.
COVERED_CARDS = {
    'paylasim-onayi': 'güven (S1)',
    'yorum-onayi': 'güven (S1) ya da rutin yorum otomatiği',
    'duran-is': 'Meczup yeniden denesin',
    'baglam-onizleme': 'bağlam önizlemesi ayarı',
}

REMEDIES = {
    'yorum_rutin': {
        'kind': 'onay', 'apply': 'Meczup yanıtlasın',
        'title': 'Rutin yorum yanıtlarını Meczup versin mi?',
        'done': 'Rutin yorum yanıtlarını artık Meczup veriyor (soru, hassas ve her zaman onay gerekenler sana gelir).',
        'undone': 'Geri alındı: rutin yorum yanıtları yine senin onayına geliyor.'},
    'yeniden_ucretsiz': {
        'kind': 'meczup', 'apply': 'Meczup denesin',
        'title': 'Zaman aşımında duran işi Meczup kendisi yeniden denesin mi?',
        'done': 'Ücretsiz modelde zaman aşımı ya da ağ kopmasıyla duran işi artık Meczup kendisi yeniden deniyor.',
        'undone': 'Geri alındı: zaman aşımıyla duran iş yine senin kararını bekliyor.'},
    'baglam_onizle': {
        'kind': 'onay', 'apply': 'Önizleme kalksın', 'device': 'tablet',
        'client_pref': 'baglam-onizle', 'client_value': '0', 'undo_value': '1',
        'title': 'Sohbette “gönder” öncesi bağlam önizlemesi kalksın mı?',
        'done': 'Sohbette bağlam önizlemesi kalktı (bu cihazda); ücretli çağrıda onay yine sorulur.',
        'undone': 'Geri alındı: sohbette bağlam önizlemesi yine açık.'},
    'guven': {
        'kind': 'guven', 'apply': 'Güven ver',
        'done': 'Güven verdin: {label} · bu türde Meczup onaylayıp takvime alıyor.',
        'undone': 'Geri alındı: {label} yine senin onayına geliyor.'},
}

_UNCERTAIN = re.compile(r'cevap vermedi|zaman aşımı|ulaşılamadı|bağlantısı tamamlanamadı', re.IGNORECASE)


def _has(db, table):
    return bool(db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (table,)).fetchone())


def initialize(db):
    db.executescript("""
        CREATE TABLE IF NOT EXISTS owner_actions(
            id TEXT PRIMARY KEY, remedy TEXT NOT NULL, subject TEXT NOT NULL DEFAULT '',
            count INTEGER NOT NULL DEFAULT 0, state TEXT NOT NULL, title TEXT NOT NULL DEFAULT '',
            detail TEXT NOT NULL DEFAULT '', done TEXT NOT NULL DEFAULT '', previous TEXT NOT NULL DEFAULT '',
            created TEXT NOT NULL, decided TEXT NOT NULL DEFAULT '');
        CREATE INDEX IF NOT EXISTS owner_actions_state ON owner_actions(state, remedy);
        CREATE TABLE IF NOT EXISTS owner_action_events(remedy TEXT NOT NULL, at TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS owner_rules(key TEXT PRIMARY KEY, value TEXT NOT NULL, updated TEXT NOT NULL);
    """)


def _ready(db):
    if not _has(db, 'owner_actions'):
        initialize(db)


def _iso(dt):
    return dt.isoformat(timespec='seconds')


# ------------------------------------------------------------------ kurallar (mekanizmalar)

def rule_on(db, key):
    if not _has(db, 'owner_rules'):
        return False
    row = db.execute('SELECT value FROM owner_rules WHERE key=?', (key,)).fetchone()
    return bool(row and row[0] == '1')


def _set_rule(db, key, on):
    db.execute('INSERT INTO owner_rules VALUES(?,?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value,'
               'updated=excluded.updated', (key, '1' if on else '0', studio.stamp()))


def uncertain(reason):
    """Zaman aşımı / ağ kopması: istek modelde işlenmiş olabilir (ücretli anahtarda çift ücret riski)."""
    return bool(_UNCERTAIN.search(str(reason or '')))


def _paid_key():
    import autonomy_policy
    return autonomy_policy.paid_gemini_ready()


def retry_free_allowed(db, reason):
    """stopped_runs: sahip "Meczup denesin" dediyse ve ücretli anahtar yoksa belirsiz durmayı da yeniden dene."""
    return uncertain(reason) and rule_on(db, 'yeniden_ucretsiz') and not _paid_key()


def note_owner_retry(db, reason):
    """Sahip duran işi elle yeniden denedi (S28 dokunuşunun sunucudaki kesin karşılığı)."""
    if uncertain(reason):
        _ready(db)
        db.execute('INSERT INTO owner_action_events VALUES(?,?)', ('yeniden_ucretsiz', studio.stamp()))


# ------------------------------------------------------------------ öneri bulma (0 token)

def _blocked(db, remedy, subject, now):
    """Açık ya da uygulanmış öneri varsa yeni öneri açılmaz; Hayır / Geri al / kapatılan satır 30 gün bekletir
    (sahip uygulananı sonradan Ayarlar'dan kapattıysa o da onun kararıdır)."""
    rows = db.execute('SELECT state,decided FROM owner_actions WHERE remedy=? AND subject=?', (remedy, subject)).fetchall()
    hold = _iso(now - timedelta(days=HOLD_DAYS))
    for r in rows:
        if r['state'] in ('open', 'applied'):
            return True
        if r['decided'] and r['decided'][:19] >= hold[:19]:
            return True
    return False


def _open(db, remedy, count, detail, subject=''):
    spec = REMEDIES[remedy]
    identity = studio.identifier()
    db.execute('INSERT INTO owner_actions(id,remedy,subject,count,state,title,detail,done,created) '
               'VALUES(?,?,?,?,?,?,?,?,?)',
               (identity, remedy, subject, count, 'open', spec['title'], detail, spec['done'], studio.stamp()))
    return identity


def _touches(db, card, category, since):
    if not _has(db, 'owner_touches'):
        return 0
    return db.execute("SELECT COUNT(*) FROM owner_touches WHERE card=? AND category=? AND protected=0 AND at>=?",
                      (card, category, since)).fetchone()[0]


def sweep(db, now=None):
    """Arka plan turu: kod gerektirmeyen önerileri bulur, Bugün'e tek satır olarak açar. Döner: açılanlar."""
    import autonomy_policy
    _ready(db)
    now = now or datetime.now(timezone.utc)
    out = []
    week = _iso(now - timedelta(days=TOUCH_DAYS))
    # Onayı kaldır: rutin yorum otomatiği kapalı ve rutin yanıtları sahip onaylıyor.
    if _has(db, 'live_comments') and not autonomy_policy.get_policy(db)['auto_reply_routine_comments'] \
            and not _blocked(db, 'yorum_rutin', '', now):
        n = db.execute("SELECT COUNT(*) FROM live_comments WHERE approved_by='Sen' AND owner_reason LIKE ? "
                       'AND updated>=?', (COMMENT_OFF_REASON + '%', week)).fetchone()[0]
        if n >= TOUCH_THRESHOLD:
            out.append(_open(db, 'yorum_rutin', n, f'Son 7 günde {n} rutin yanıtı sen onayladın; otomatik yanıt kapalı. '
                                                   'Soru, hassas ve her zaman onay gerekenler yine sana gelir.'))
    # Bir adımı Meczup yapsın: ücretli anahtar yokken zaman aşımıyla duran işi sahip elle yeniden deniyor.
    if not rule_on(db, 'yeniden_ucretsiz') and not _paid_key() and not _blocked(db, 'yeniden_ucretsiz', '', now):
        n = db.execute("SELECT COUNT(*) FROM owner_action_events WHERE remedy='yeniden_ucretsiz' AND at>=?",
                       (_iso(now - timedelta(days=RETRY_DAYS)),)).fetchone()[0]
        if n >= RETRY_THRESHOLD:
            out.append(_open(db, 'yeniden_ucretsiz', n, f'Son 14 günde {n} kez zaman aşımıyla duran işi sen yeniden '
                                                        'denedin. Ücretli anahtar yok, çift ücret olmaz; en çok 3 kez, '
                                                        '10 dakika arayla.'))
    # Onayı kaldır (bu cihaz): bağlam önizlemesinde hep "gönder".
    if not _blocked(db, 'baglam_onizle', '', now):
        n = _touches(db, 'baglam-onizleme', 'onay', week)
        if n >= TOUCH_THRESHOLD:
            out.append(_open(db, 'baglam_onizle', n, f'Son 7 günde {n} kez önizlemeyi görüp “gönder” dedin. '
                                                     'Ücretli çağrıda onay yine sorulur.'))
    return out


def covers(card):
    """S28 haftalık yolu: bu kart bir mekanizmanın kapsamındaysa Sonraki tur'a yazılmaz."""
    return card in COVERED_CARDS


# ------------------------------------------------------------------ Bugün ve telefon

def pending(db, device='tablet'):
    """Kararını bekleyen otomasyon önerileri (güven önerileri dahil). Bildirim ve iki cihaz için tek kaynak."""
    _ready(db)
    out = []
    if _has(db, 'trust_units'):
        for r in db.execute("SELECT unit,label,clean_streak,updated FROM trust_units WHERE state='suggested' "
                            'ORDER BY updated DESC LIMIT 20'):
            out.append({'key': 'guven:' + r['unit'], 'remedy': 'guven', 'from': 'Meczup',
                        'title': r['label'] + ' · güvenmek ister misin?',
                        'detail': f"{r['clean_streak']} taslak düzeltmeden onaylandı; güvenirsen Meczup onaylar, her iş "
                                  'tek dokunuşla geri alınır. Her zaman onay gerekenler yine sana gelir.',
                        'apply_label': REMEDIES['guven']['apply'], 'created': r['updated']})
    for r in db.execute("SELECT * FROM owner_actions WHERE state='open' ORDER BY created DESC LIMIT 20"):
        spec = REMEDIES.get(r['remedy'])
        if not spec or (spec.get('device') and spec['device'] != device):
            continue
        item = {'key': 'oto:' + r['id'], 'remedy': r['remedy'], 'from': 'Meczup', 'title': r['title'],
                'detail': r['detail'], 'apply_label': spec['apply'], 'created': r['created']}
        if spec.get('client_pref'):
            item.update(client_pref=spec['client_pref'], client_value=spec['client_value'])
        out.append(item)
    return out


def notices(db, limit=3):
    """Uygulanan öneri özette tek satır: Geri al / Tamam."""
    if not _has(db, 'owner_actions'):
        return []
    out = []
    for r in db.execute("SELECT * FROM owner_actions WHERE state='applied' ORDER BY decided DESC LIMIT ?", (limit,)):
        spec = REMEDIES.get(r['remedy'], {})
        item = {'kind': 'owner_action', 'id': 'oto:' + r['id'], 'text': r['done'], 'undo': True}
        if spec.get('client_pref'):
            item.update(client_pref=spec['client_pref'], client_value=spec['undo_value'])
        out.append(item)
    return out


def owns(db, key):
    key = str(key or '')
    if key.startswith('guven:'):
        return True
    return key.startswith('oto:') and _has(db, 'owner_actions') and bool(
        db.execute('SELECT 1 FROM owner_actions WHERE id=?', (key[4:],)).fetchone())


def _row(db, key):
    row = db.execute('SELECT * FROM owner_actions WHERE id=?', (str(key)[4:],)).fetchone()
    if not row:
        raise ValueError('Bu otomasyon önerisi bulunamadı.')
    return row


def trust_granted(db, unit, label):
    """trust_system.grant öneriden geldiyse: özette "Güven verdin · Geri al" satırı."""
    _ready(db)
    spec = REMEDIES['guven']
    now = studio.stamp()
    db.execute("UPDATE owner_actions SET state='seen',decided=? WHERE remedy='guven' AND subject=? AND state='applied'",
               (now, unit))
    db.execute('INSERT INTO owner_actions(id,remedy,subject,count,state,title,detail,done,created,decided) '
               'VALUES(?,?,?,?,?,?,?,?,?,?)',
               (studio.identifier(), 'guven', unit, 0, 'applied', label, '', spec['done'].format(label=label), now, now))


def _apply(db, row):
    remedy = row['remedy']
    if remedy == 'yorum_rutin':
        import autonomy_policy
        autonomy_policy.update_policy(db, {'auto_reply_routine_comments': True})
    elif remedy == 'yeniden_ucretsiz':
        _set_rule(db, 'yeniden_ucretsiz', True)
    # baglam_onizle: ayar bu cihazda; istemci uygular (client_pref), sunucu kararı kaydeder.


def _undo(db, row):
    remedy = row['remedy']
    if remedy == 'yorum_rutin':
        import autonomy_policy
        autonomy_policy.update_policy(db, {'auto_reply_routine_comments': False})
    elif remedy == 'yeniden_ucretsiz':
        _set_rule(db, 'yeniden_ucretsiz', False)
    elif remedy == 'guven':
        import trust_system
        trust_system.revoke(db, row['subject'], reason='Sahip Bugün’den geri aldı.')


def decide(db, key, action):
    """apply / decline (Kararını bekleyenler) · undo / seen (uygulanan satır)."""
    import trust_system
    _ready(db)
    key = str(key or '')
    if key.startswith('guven:'):
        unit = {'unit': key[6:]}
        if action == 'apply':
            trust_system.grant(db, {**unit, 'scope': 'platform'})
            return {'ok': True, 'applied': True}
        if action == 'decline':
            trust_system.decline(db, unit)
            return {'ok': True}
        raise ValueError('Güven önerisi için karar seç.')
    row = _row(db, key)
    spec = REMEDIES.get(row['remedy'], {})
    now = studio.stamp()
    if action in ('apply', 'decline'):
        if row['state'] != 'open':
            raise ValueError('Bu öneri zaten karara bağlandı.')
        if action == 'apply':
            _apply(db, row)
        db.execute('UPDATE owner_actions SET state=?,decided=? WHERE id=?',
                   ('applied' if action == 'apply' else 'declined', now, row['id']))
        return {'ok': True, 'applied': action == 'apply'}
    if action == 'undo':
        if row['state'] not in ('applied', 'seen'):
            raise ValueError('Bu satır geri alınamaz.')
        _undo(db, row)
        db.execute("UPDATE owner_actions SET state='undone',decided=? WHERE id=?", (now, row['id']))
        return {'ok': True, 'undone': True, 'text': spec.get('undone', 'Geri alındı.').format(label=row['title'])}
    if action == 'seen':
        db.execute("UPDATE owner_actions SET state='seen' WHERE id=? AND state='applied'", (row['id'],))
        return {'ok': True}
    raise ValueError('Geçerli bir karar seç.')
