"""S28 (5 Aralık 2026): sahip dokunuşu ölçümü ve odaların otomasyon önerileri.

Atölye sahibin her dokunuşunu 0 token ile kaydeder: nerede (ekran, kart türü), ne için (kategori),
hangi eser/oda/ajan. İçerik girmez: düğme metni yalnız sınıflamak için okunur, saklanmaz; ekran adı
kısaltılır. S2 "her zaman onay" kararları **korunan** işaretlenir; hiçbir öneri bunları kaldırmayı
hedeflemez.

Oda karnesinin (S18) yanında "Sahip dokunuşu" satırı: oda ve kategori başına sayı. Haftada bir, tekrar
eşiğini aşan elle adımlar için toplu öneri yazılır (Flash-Lite, bütçe içinde; model yoksa yerel metin),
Meczup tekrarları ayıklar, öneriler S21 "Sonraki tur" kutusuna düşer; karar sahipte.

S17'deki gerçek iş ilk ölçümdür: "amacımıza ne kadar yakınız?" sorusunun sayısal cevabı `progress()`.

M4 (6 Aralık 2026): döngü kapandı. Mekanizması kodda olan öneri (güven ver, onayı kaldır, bir adımı Meczup
yapsın) `owner_actions` ile Bugün'de tek dokunuş + Geri al; haftalık yol yalnız kod gerektirenleri Sonraki
tur'a yazar. Bugün'ün başında "Bugünkü dokunuş N (dün M)" (`daily_line`; gezinme sayılmaz).
"""
from __future__ import annotations

import re
from datetime import datetime, timedelta, timezone

import workspace_tools as studio

CATEGORIES = {
    'onay': 'Onay / ret',
    'duzeltme': 'Düzeltme / geri alma',
    'elle': 'Elle görev',
    'baglanti': 'Bağlantı',
    'yeniden': 'Yeniden deneme',
    'talimat': 'Talimat / sohbet',
    'gezinme': 'Gezinme',
    'ayar': 'Ayar',
    'diger': 'Diğer',
}
# Öneri metninde "N kez …" diye geçen fiil.
VERBS = {'onay': 'elle onaylandı', 'duzeltme': 'elle düzeltildi ya da geri alındı', 'elle': 'elle yapıldı',
         'baglanti': 'bağlantı elle kuruldu', 'yeniden': 'elle yeniden denendi', 'ayar': 'ayar elle değiştirildi'}
# Otomatiğe dönebilecek türler (gezinme ve talimat sahibin kendi işidir; öneri konusu olmaz).
AUTOMATABLE = ('onay', 'duzeltme', 'elle', 'baglanti', 'yeniden', 'ayar')
# M4: önizlemesi onay sayılan kartlar (web'de data-card).
CONFIRM_CARDS = ('baglam-onizleme',)
# Ekranda kart adı yerine (iç anahtar görünmesin, M9) — yalnız web'de data-card ile işaretlenenler.
# M23: bütün onay ve elle iş kartları adlı (web'de dokunus.js S28_CARDS / S28_NOTICES ile aynı adlar).
CARD_LABELS = {'paylasim-onayi': 'paylaşım onayı', 'yorum-onayi': 'yorum yanıtı onayı', 'duran-is': 'duran iş',
               'baglam-onizleme': 'sohbet bağlam önizlemesi', 'oda-teslimi': 'oda teslimi',
               'ajan-teslimi': 'ajan teslimi', 'yayin-onayi': 'yayın onayı', 'uretim-teklifi': 'üretim teklifi',
               'son-paket': 'son onay paketi', 'uzman-onerisi': 'uzman önerisi',
               'arastirma-onerisi': 'araştırma önerisi', 'beceri-onerisi': 'beceri gelişimi önerisi',
               'otomasyon-onerisi': 'otomasyon önerisi', 'sohbet-sorusu': 'sohbet sorusu',
               'ajan-ihtiyaci': 'ajan ihtiyacı ya da oda önerisi',
               'plan-bekliyor': 'bekleyen plan', 'fiyat-onerisi': 'fiyat kaydı önerisi',
               'karakter-onerisi': 'karakter önerisi', 'ogrenme-inisi': 'öğrenme satırı',
               'model-gecisi': 'model geçişi', 'model-bildirimi': 'model bildirimi', 'suno-isi': 'Suno işi',
               'muzik-odasi-isi': 'müzik odası işi', 'flow-sahnesi': 'Flow sahnesi', 'finans-raporu': 'finans raporu',
               'bugun-satiri': 'Bugün satırı', 'telefon-onayi': 'telefon onay kartı'}
TR = timezone(timedelta(hours=3))  # Türkiye saati (yaz saati yok)
WEEKLY_THRESHOLD = 5     # aynı oda × kategori × kart bir haftada en az bu kadar
MAX_PROPOSALS = 6        # haftalık toplu öneri sınırı
BATCH_LIMIT = 200

# Sıra önemli: ilk eşleşen kazanır. Metinler küçük harfe ve sadeleştirilmiş Türkçeye çevrilip aranır.
_RULES = (
    ('yeniden', r'yeniden dene|tekrar dene|yeniden baslat|yeniden calistir|yine de|tekrar uret|yeniden uret|kurtar'),
    ('duzeltme', r'duzelt|geri al|degistir|revize|yeniden yaz|duzenle|iptal|vazgec|kaldir'),
    ('baglanti', r'bagla|baglanti|esles|anahtar|oturum|giris yap|yetki|qr|hesab'),
    ('onay', r'onayla|onay ver|^evet|kabul|reddet|^hayir|yayinla|izin ver|guven|uygula|^devam|bu ay devam|surum \d+.*indir|^sec$|^secimi'),
    ('elle', r'yukle|dosya ekle|indir|kopyala|elle|kaydet|disa aktar|ice aktar|getir|yerlestir|panoya'),
    ('talimat', r'gonder|baslat|talimat|derle|sesle|sor$|meczup.a'),
    ('ayar', r'ayar|esik|sure|periyot|hedef|tavan|butce|ac/kapat|ac$|kapat$|varsayilan'),
)
_FOLD = str.maketrans('çğıöşüÇĞİÖŞÜâîû', 'cgiosuCGIOSUaiu')


def _fold(text):
    return re.sub(r'\s+', ' ', str(text or '').translate(_FOLD).lower()).strip()


def classify(label, *, tag='', nav=False, card=''):
    """Düğme metni + öğe türü → kategori. Metin saklanmaz."""
    if nav or tag in ('summary', 'tab'):
        return 'gezinme'
    folded = _fold(label)
    for category, pattern in _RULES:
        if re.search(pattern, folded):
            # M4: bağlam önizlemesindeki "gönder" bir onaydır (talimat sahibin önceki mesajıydı).
            return 'onay' if category == 'talimat' and card in CONFIRM_CARDS else category
    if tag == 'a':
        return 'gezinme'
    return 'diger'


def initialize(db):
    db.executescript("""
        CREATE TABLE IF NOT EXISTS owner_touches(
            id INTEGER PRIMARY KEY, at TEXT NOT NULL, device TEXT NOT NULL, screen TEXT NOT NULL,
            card TEXT NOT NULL, category TEXT NOT NULL, protected INTEGER NOT NULL DEFAULT 0,
            work TEXT NOT NULL DEFAULT '', room TEXT NOT NULL DEFAULT '', agent TEXT NOT NULL DEFAULT '',
            job TEXT NOT NULL DEFAULT '');
        CREATE INDEX IF NOT EXISTS owner_touches_at ON owner_touches(at);
        CREATE INDEX IF NOT EXISTS owner_touches_room ON owner_touches(room, category, at);
        CREATE TABLE IF NOT EXISTS owner_touch_proposals(
            week TEXT NOT NULL, room TEXT NOT NULL, category TEXT NOT NULL, card TEXT NOT NULL,
            count INTEGER NOT NULL, text TEXT NOT NULL, model TEXT NOT NULL, created TEXT NOT NULL,
            PRIMARY KEY(week, room, category, card));
        CREATE TABLE IF NOT EXISTS owner_touch_meta(key TEXT PRIMARY KEY, value TEXT NOT NULL);
    """)


def _clip(value, size):
    return re.sub(r'[\x00-\x1f]', ' ', str(value or '')).strip()[:size]


def record(db, data, *, device='tablet'):
    """İstemcinin topladığı dokunuşlar (POST /api/sahip-dokunusu). Döner: kaydedilen sayı."""
    items = data.get('touches') if isinstance(data, dict) else None
    if not isinstance(items, list):
        raise ValueError('Dokunuş listesi gerekli.')
    saved = 0
    now = datetime.now(timezone.utc)
    for item in items[:BATCH_LIMIT]:
        if not isinstance(item, dict):
            continue
        category = classify(item.get('label', ''), tag=_clip(item.get('tag'), 12), nav=bool(item.get('nav')),
                            card=_clip(item.get('card'), 40))
        protected = int(category == 'onay' and str(item.get('reason') or '').startswith('Her zaman onay'))
        at = now
        try:
            ago = float(item.get('ago_ms') or 0)
            if 0 <= ago <= 86_400_000:
                at = now - timedelta(milliseconds=ago)
        except (TypeError, ValueError):
            pass
        db.execute('INSERT INTO owner_touches(at,device,screen,card,category,protected,work,room,agent,job) '
                   'VALUES(?,?,?,?,?,?,?,?,?,?)',
                   (at.isoformat(timespec='seconds'), 'phone' if device == 'phone' else 'tablet',
                    _clip(item.get('screen'), 40), _clip(item.get('card'), 40), category, protected,
                    _clip(item.get('work'), 32), _clip(item.get('room'), 24), _clip(item.get('agent'), 60),
                    _clip(item.get('job'), 32)))
        saved += 1
    return {'saved': saved}


def _since(days):
    if not days:
        return ''
    return (datetime.now(timezone.utc) - timedelta(days=int(days))).isoformat(timespec='seconds')


def _ready(db):
    return bool(db.execute("SELECT 1 FROM sqlite_master WHERE name='owner_touches'").fetchone())


def summary(db, days=30, work=''):
    """Karne satırı: toplam, kategori, oda başına; korunanlar ayrı."""
    if not _ready(db):
        return {'total': 0, 'categories': {}, 'rooms': [], 'protected': 0, 'line': ''}
    where, args = ['1=1'], []
    since = _since(days)
    if since:
        where.append('at>=?')
        args.append(since)
    if work:
        where.append('work=?')
        args.append(work)
    cond = ' AND '.join(where)
    cats = {r[0]: r[1] for r in db.execute(f'SELECT category,COUNT(*) FROM owner_touches WHERE {cond} GROUP BY category', args)}
    protected = db.execute(f'SELECT COUNT(*) FROM owner_touches WHERE {cond} AND protected=1', args).fetchone()[0]
    rooms = {}
    for r in db.execute(f"SELECT room,category,COUNT(*) FROM owner_touches WHERE {cond} AND room!='' "
                        'GROUP BY room,category', args):
        rooms.setdefault(r[0], {'room': r[0], 'total': 0, 'categories': {}})
        rooms[r[0]]['categories'][r[1]] = r[2]
        rooms[r[0]]['total'] += r[2]
    total = sum(cats.values())
    work_touch = total - cats.get('gezinme', 0)
    parts = [f'{CATEGORIES[c]} {n}' for c, n in sorted(cats.items(), key=lambda kv: -kv[1]) if c in CATEGORIES]
    line = (f'Sahip dokunuşu: {total} ({", ".join(parts)})' + (f' · {protected} korunan onay' if protected else '')
            if total else 'Sahip dokunuşu: bu dönemde kayıt yok.')
    return {'total': total, 'work_touches': work_touch, 'categories': cats, 'protected': protected,
            'rooms': sorted(rooms.values(), key=lambda r: -r['total']), 'line': line}


def daily(db, now=None):
    """M4: bugün ve dün (Türkiye saatiyle) sahibin iş dokunuşu; gezinme sayılmaz (S28 `work_touches`)."""
    if not _ready(db):
        return {'today': 0, 'yesterday': 0}
    now = now or datetime.now(timezone.utc)
    start = now.astimezone(TR).replace(hour=0, minute=0, second=0, microsecond=0).astimezone(timezone.utc)
    prev = start - timedelta(days=1)
    sql = "SELECT COUNT(*) FROM owner_touches WHERE category!='gezinme' AND at>=? AND at<?"
    iso = lambda t: t.isoformat(timespec='seconds')
    return {'today': db.execute(sql, (iso(start), iso(now + timedelta(seconds=1)))).fetchone()[0],
            'yesterday': db.execute(sql, (iso(prev), iso(start))).fetchone()[0]}


def daily_line(db, now=None):
    """Bugün'ün başındaki satır: "Bugünkü dokunuş N (dün M)." Hiç kayıt yoksa boş."""
    d = daily(db, now)
    if not (d['today'] or d['yesterday']):
        return ''
    return f"Bugünkü dokunuş {d['today']} (dün {d['yesterday']})."


def progress(db, work):
    """S17 ilk ölçüm: bir işte sahip kaç kez, ne için dokundu; korunan dışında kalanlar otomasyon payı."""
    s = summary(db, 0, work)
    automatable = sum(n for c, n in s['categories'].items() if c in AUTOMATABLE) - s['protected']
    return {**s, 'automatable': max(0, automatable),
            'answer': (f"Bu işte {s['total']} dokunuş; {s['protected']} korunan onay sende kalmalı, "
                       f"{max(0, automatable)} dokunuş otomatiğe dönebilecek türde.") if s['total'] else
                      'Bu iş için henüz dokunuş kaydı yok.'}


def _week_key(now):
    iso = now.isocalendar()
    return f'{iso[0]}-W{iso[1]:02d}'


def candidates(db, now=None):
    """Son 7 günde eşiği aşan (oda, kategori, kart) grupları; korunanlar hariç."""
    now = now or datetime.now(timezone.utc)
    since = (now - timedelta(days=7)).isoformat(timespec='seconds')
    marks = ','.join('?' * len(AUTOMATABLE))
    rows = db.execute(f"""SELECT room, category, card, COUNT(*) AS n, COUNT(DISTINCT screen) AS screens
                          FROM owner_touches WHERE at>=? AND protected=0 AND category IN ({marks})
                          GROUP BY room, category, card HAVING n>=? ORDER BY n DESC""",
                      (since, *AUTOMATABLE, WEEKLY_THRESHOLD)).fetchall()
    return [dict(r) for r in rows]


def _already(db, room, category, card):
    """Meczup ayıklaması: aynı grup daha önce önerildiyse (her hafta) yeniden yazılmaz."""
    return bool(db.execute('SELECT 1 FROM owner_touch_proposals WHERE room=? AND category=? AND card=?',
                           (room, category, card)).fetchone())


def _local_text(room_label, item):
    label = CARD_LABELS.get(item['card'])
    where = f'{label} kartında' if label else 'aynı ekranda'
    return (f"Sonraki tur önerisi: {room_label} — {where} {item['n']} kez {VERBS[item['category']]}; "
            "bu adım otomatiğe dönebilir mi?")


def weekly(database, *, now=None, model_call=None, model_name='', room_labels=None):
    """Haftada bir (Pazartesi yerel 09:00 sonrası ilk tur) toplu öneri. Döner: yazılan öneriler.

    Model çağrısı veritabanı bağlantısı dışında yapılır (yazma kilidi tutulmaz)."""
    import scope_brake
    now = now or datetime.now(timezone.utc)
    local = now.astimezone()
    week = _week_key(local)
    if local.weekday() != 0 or local.hour < 9:
        return []
    with database() as db:
        row = db.execute("SELECT value FROM owner_touch_meta WHERE key='week'").fetchone()
        if row and row[0] == week:
            return []
        db.execute("INSERT INTO owner_touch_meta VALUES('week',?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                   (week,))
        # M4: mekanizması kodda olan grup (güven, rutin yorum, Meczup yeniden dener, önizleme ayarı) Bugün'de tek
        # dokunuşla önerilir (owner_actions.sweep); Sonraki tur'a yalnız kod gerektirenler düşer.
        import owner_actions
        items = [c for c in candidates(db, now) if not owner_actions.covers(c['card'])
                 and not _already(db, c['room'], c['category'], c['card'])][:MAX_PROPOSALS]
    if not items:
        return []
    labels = room_labels or {}
    texts = {}
    used = ''
    if model_call:
        prompt = ('Atölye sahibinin geçen hafta elle yaptığı tekrarlı adımlar aşağıda (yalnız sayılar). Her satır için '
                  'ilgili oda/ajanın ağzından, tek cümlelik, gerekçeli bir otomasyon önerisi yaz; bunlar Atölye\'de kod '
                  'değişikliği gerektirir (sonraki tur). Kart ya da iç anahtar adı yazma. "Her zaman onay" '
                  'gerektiren işler (para, ana eser yayını, gerçek kişi, telif, acı gündem, siyasi/dinî, yazışma, hesap, '
                  'söz/fiyat, mühürlü kitap) listede yok; onları önerme. Biçim: her satır "N: öneri".\n' +
                  '\n'.join(f"{i + 1}: oda={labels.get(c['room'], c['room'] or 'genel')}, "
                            f"kart={CARD_LABELS.get(c['card'], 'ekrandaki bir kart')}, "
                            f"tür={CATEGORIES[c['category']]}, sayı={c['n']}" for i, c in enumerate(items)))
        try:
            answer = str(model_call(prompt) or '')
            for m in re.finditer(r'(?m)^\s*(\d+)\s*[:.)-]\s*(.+)$', answer):
                index = int(m.group(1)) - 1
                if 0 <= index < len(items):
                    texts[index] = m.group(2).strip()[:300]
            used = model_name if texts else ''
        except Exception:
            texts = {}
    out = []
    with database() as db:
        for i, c in enumerate(items):
            label = labels.get(c['room'], c['room'] or 'Genel')
            text = (f"Sonraki tur önerisi: {label} — {texts[i]} ({c['n']} kez {VERBS[c['category']]})"
                    if i in texts else _local_text(label, c))
            text = re.sub(r'[.!?…]+\s+(?=\S)', '; ', re.sub(r'\s*\n+\s*', ' ', text))  # S21 tek cümle okur
            scope_brake.capture(db, text, source=f'Sahip dokunuşu · {label}', room=c['room'] or '')
            db.execute('INSERT OR IGNORE INTO owner_touch_proposals VALUES(?,?,?,?,?,?,?,?)',
                       (week, c['room'], c['category'], c['card'], c['n'], text[:400], used, studio.stamp()))
            out.append({**c, 'text': text, 'model': used})
    return out


def overview(db, days=30):
    return {**summary(db, days), 'categories_label': CATEGORIES,
            'proposals': [dict(r) for r in db.execute(
                'SELECT * FROM owner_touch_proposals ORDER BY created DESC LIMIT 20')] if _ready(db) else [],
            'rule': 'Yalnız sayı tutulur; düğme metni ve içerik saklanmaz. Her zaman onay kararları korunur, '
                    'öneri konusu olmaz. Haftada bir, 5+ tekrar eden elle adımlar Sonraki tur kutusuna önerilir.'}


