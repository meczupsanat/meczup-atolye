"""S20 — Çökme ve hata kaydı (otomatik, özel içerik ayıklanmış).

Kaydedilenler: köken (sunucu / ekran / telefon), sürüm, ekran adı, hata iletisi,
yığın (yalnız dosya:satır ve işlev adı) ve son ~15 arayüz adımı (düğme/sekme adları).
Kaydedilmeyenler: yazılan metinler, eser içerikleri, anahtarlar, e-posta, bağlantı
parametreleri, tırnak içindeki her şey (eser/kişi adı olabilir), uzun sayılar.

Aynı hata yeni satır açmaz; sayaç ve son görülme güncellenir. Kayıt en çok 300 satır
tutar. "Hata taslağı" GitHub için sürüm/ekran/adım/yığın içeren bir metin üretir;
gönderim sahibin elindedir (S16 kabul sihirbazı aynı taslağı kullanır). Sahibin sohbette bildirdiği
hata ise GitHub bağlıysa kendiliğinden gider ve Meczup sonucunu söyler (ADR-072, ``bildir``). Yoksaymak ve
yeniden açmak tek dokunuştur.
"""
import hashlib
import json
import re
import traceback

import build_info
import workspace_tools as studio

MAX_ROWS = 300
ORIGINS = {'server': 'Sunucu', 'web': 'Ekran', 'phone': 'Telefon', 'worker': 'Arka plan işi',
           'android': 'Android (yerel)'}
CRASH_FILE = 'android-crash.txt'  # TabletActivity/WorkshopService CrashLog yazar; açılışta bir kez okunur
# L15 (Ö29): karşı taraf bağlantıyı kapattı (sayfa kapandı, ekran kapandı, telefon ağdan çıktı).
# Atölye'nin hatası değil; kayda yazılmaz, yazılmışsa açılışta temizlenir.
CLIENT_GONE = (BrokenPipeError, ConnectionResetError, ConnectionAbortedError)
_CLIENT_GONE_PREFIXES = tuple(cls.__name__ + ':' for cls in CLIENT_GONE)
STATE_LABELS = {'new': 'Yeni', 'drafted': 'Taslak hazır', 'ignored': 'Yoksayıldı'}

_REDACTIONS = (
    (re.compile(r'AIza[0-9A-Za-z_\-]{10,}'), '[anahtar]'),
    (re.compile(r'(?i)bearer\s+[0-9A-Za-z._\-]+'), 'Bearer [anahtar]'),
    (re.compile(r'[\w.+-]+@[\w-]+\.[\w.-]+'), '[e-posta]'),
    (re.compile(r'(https?://[^\s?#"\']+)\?[^\s"\']*'), r'\1?[parametre]'),
    (re.compile(r'"[^"\n]{1,200}"|“[^”\n]{1,200}”|«[^»\n]{1,200}»'), '"…"'),
    (re.compile(r"(?<![\w])'[^'\n]{1,200}'(?![\w])"), "'…'"),
    (re.compile(r'\b[0-9a-fA-F]{24,}\b|\b[0-9A-Za-z+/=_\-]{40,}\b'), '[kimlik]'),
    (re.compile(r'\d{6,}'), '[sayı]'),
)


def scrub(text, limit=600, tirnak=True):
    """``tirnak=False``: sahibin kendi bildirimi; tırnak içi (etiket, düğme adı) hatanın kendisini anlatır, kalır."""
    value = str(text or '')
    for pattern, repl in _REDACTIONS:
        if not tirnak and '…' in repl:
            continue
        value = pattern.sub(repl, value)
    return value.replace('\x00', '')[:limit]


def initialize(db):
    db.executescript('''
      CREATE TABLE IF NOT EXISTS app_errors(
        id TEXT PRIMARY KEY,
        fingerprint TEXT NOT NULL UNIQUE,
        origin TEXT NOT NULL,
        screen TEXT NOT NULL DEFAULT '',
        version TEXT NOT NULL,
        message TEXT NOT NULL,
        location TEXT NOT NULL DEFAULT '',
        stack TEXT NOT NULL DEFAULT '',
        steps TEXT NOT NULL DEFAULT '[]',
        count INTEGER NOT NULL DEFAULT 1,
        first_seen TEXT NOT NULL,
        last_seen TEXT NOT NULL,
        state TEXT NOT NULL DEFAULT 'new',
        decided TEXT NOT NULL DEFAULT ''
      );
      CREATE INDEX IF NOT EXISTS app_errors_seen ON app_errors(last_seen);
    ''')
    columns = {r[1] for r in db.execute('PRAGMA table_info(app_errors)')}
    for name in ('issue_url', 'told'):  # GitHub'daki işin adresi · Meczup'un haber verdiği sürüm
        if name not in columns:
            db.execute(f"ALTER TABLE app_errors ADD COLUMN {name} TEXT NOT NULL DEFAULT ''")
    if 'gonder' not in columns:  # ADR-072: '' · bekliyor · belirsiz; sira: bir sonraki deneme
        db.execute("ALTER TABLE app_errors ADD COLUMN gonder TEXT NOT NULL DEFAULT ''")
        db.execute("ALTER TABLE app_errors ADD COLUMN sira TEXT NOT NULL DEFAULT ''")
        db.execute("UPDATE app_errors SET gonder='bekliyor' WHERE screen=? AND issue_url='' AND state!='ignored'", (SAHIP,))  # önceden bildirilip kalanlar
    for prefix in _CLIENT_GONE_PREFIXES:
        db.execute("DELETE FROM app_errors WHERE origin='server' AND message LIKE ?", (prefix + '%',))


def _ready(db):
    return bool(db.execute("SELECT 1 FROM sqlite_master WHERE name='app_errors'").fetchone())


def _clean_steps(steps):
    if not isinstance(steps, list):
        return []
    return [scrub(s, 80) for s in steps[-15:] if isinstance(s, str) and s.strip()]


def _clean_stack(stack):
    lines = [scrub(ln.strip(), 200) for ln in str(stack or '').splitlines() if ln.strip()]
    return '\n'.join(lines[:25])


def record(db, *, origin, message, stack='', screen='', steps=None, location='', version='', tirnak=True):
    """Hata kaydeder; aynı hata için sayaç artar. Kayıt hiçbir zaman çağıranı düşürmez."""
    try:
        if not _ready(db):
            return None
        origin = origin if origin in ORIGINS else 'web'
        if origin == 'server' and str(message or '').startswith(_CLIENT_GONE_PREFIXES):
            return None
        message = scrub(message, 400, tirnak) or 'Bilinmeyen hata'
        stack = _clean_stack(stack)
        location = scrub(location, 200)
        first_frame = next((ln for ln in stack.splitlines() if ln), location)
        normalized = re.sub(r'\d+', '#', message)
        fp = hashlib.sha256('|'.join((origin, normalized, first_frame)).encode()).hexdigest()[:32]
        now = studio.stamp()
        version = scrub(version, 40) or build_info.VERSION
        steps_json = json.dumps(_clean_steps(steps), ensure_ascii=False)
        row = db.execute('SELECT id, state FROM app_errors WHERE fingerprint=?', (fp,)).fetchone()
        if row:
            # Yoksayılmış hata yeniden görülürse sessiz kalır; taslağı hazır olan güncellenir.
            db.execute('UPDATE app_errors SET count=count+1, last_seen=?, version=?, screen=?, steps=? WHERE id=?',
                       (now, version, scrub(screen, 120), steps_json, row['id']))
            return row['id']
        identity = studio.identifier()
        db.execute('INSERT INTO app_errors(id,fingerprint,origin,screen,version,message,location,stack,steps,'
                   'count,first_seen,last_seen,state) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)',
                   (identity, fp, origin, scrub(screen, 120), version, message, location, stack, steps_json,
                    1, now, now, 'new'))
        extra = db.execute('SELECT COUNT(*) FROM app_errors').fetchone()[0] - MAX_ROWS
        if extra > 0:
            db.execute('DELETE FROM app_errors WHERE id IN (SELECT id FROM app_errors ORDER BY last_seen LIMIT ?)',
                       (extra,))
        return identity
    except Exception:
        return None


# ------------------------------------------------------------------ ADR-072: sahibin bildirdiği hata GitHub'a kendiliğinden gider

SAHIP = 'Sohbet · sahip bildirdi'
GERI_SANIYE = 60   # "geri al" payı: bildirim bu kadar bekler, sonra gider
ARA_DAKIKA = 10    # gidemeyen bildirim bu arayla yeniden denenir


def bildir(db, message):
    """Sahibin sohbette bildirdiği hata: kaydedilir ve GitHub sırasına girer. Döner: (kayıt, sahibe cümle)."""
    identity = record(db, origin='web', message=message, screen=SAHIP, tirnak=False)
    if not identity:
        return None, 'Hatayı kaydedemedim; bir daha söyler misin?'
    row = db.execute('SELECT issue_url FROM app_errors WHERE id=?', (identity,)).fetchone()
    if row['issue_url']:
        return identity, 'Bu hata zaten GitHub’da: ' + row['issue_url']
    db.execute("UPDATE app_errors SET gonder='bekliyor', sira='', state='new' WHERE id=?", (identity,))
    return identity, 'Hata kaydına ekledim. Birazdan GitHub’a gönderip sonucunu söyleyeceğim.'


def _sonra(now, **delta):
    from datetime import timedelta
    return (now + timedelta(**delta)).isoformat()


def gidecekler(db, now):
    if not _ready(db):
        return []
    return db.execute("SELECT * FROM app_errors WHERE gonder='bekliyor' AND issue_url='' AND state!='ignored' AND last_seen<=? AND sira<=? ORDER BY first_seen LIMIT 5",
                      (_sonra(now, seconds=-GERI_SANIYE), now.isoformat())).fetchall()


def gitmedi(db, row, reason, now, belirsiz=False):
    """Neden gitmediği bir kez söylenir; belirsiz kalan yeniden gönderilmez (aynı iş iki kez açılmasın)."""
    import chain_voice
    db.execute('UPDATE app_errors SET gonder=?, sira=? WHERE id=?', ('belirsiz' if belirsiz else 'bekliyor', _sonra(now, minutes=ARA_DAKIKA), row['id']))
    chain_voice.post(db, f"bildirim-gitmedi:{row['id']}:{reason}", f"Bildirdiğin hata GitHub’a gitmedi: «{studio.clip(row['message'], 140)}». {reason}"
                     + ('' if belirsiz else ' Kaydım duruyor, gidebildiği an göndereceğim.'))


def gitti(db, row, sent):
    import chain_voice
    gonderildi(db, row['id'], sent['url'])
    db.execute("UPDATE app_errors SET gonder='', sira='' WHERE id=?", (row['id'],))
    chain_voice.post(db, 'bildirim-gitti:' + row['id'], f"Bildirdiğin hata GitHub’a gitti (#{sent.get('number') or '—'}): «{studio.clip(row['message'], 140)}». {sent['url']}")


def yeniden_dene(db):
    """GitHub bağlantısı değişti: bekleyenler sırasını beklemeden denenir."""
    if _ready(db):
        db.execute("UPDATE app_errors SET sira='' WHERE gonder='bekliyor'")


def geri(db, identity):
    """C15: sahibin sohbette bildirdiği hata kaydı geri alınır; aynı hata başka kez de görüldüyse yalnız bu bildirim düşer."""
    if not _ready(db):
        return False
    if db.execute('UPDATE app_errors SET count=count-1 WHERE id=? AND count>1', (identity,)).rowcount:
        return True
    row = db.execute('SELECT issue_url FROM app_errors WHERE id=?', (identity,)).fetchone()
    if row and row[0]:
        return 'Bu hata GitHub’a gitti; oradaki kaydı silmedim: ' + row[0]
    return bool(db.execute('DELETE FROM app_errors WHERE id=?', (identity,)).rowcount)


def record_exception(db, exc, *, origin='server', screen='', location=''):
    frames = traceback.extract_tb(exc.__traceback__) if exc.__traceback__ else []
    stack = '\n'.join(f'{f.filename.rsplit("/", 1)[-1]}:{f.lineno} {f.name}' for f in frames[-12:])
    return record(db, origin=origin, message=f'{type(exc).__name__}: {exc}', stack=stack,
                  screen=screen, location=location)


def local_reason(exc):
    """Yol haritası 1: genel "Yerel işlem tamamlanamadı" uyarısının yerine tek satır Türkçe neden.
    Metin özel içerik taşımaz (yalnız hata türü ve gerekirse eksik alanın adı)."""
    import errno
    import sqlite3
    if isinstance(exc, sqlite3.OperationalError):
        text = str(exc).lower()
        if 'locked' in text or 'busy' in text:
            return 'Veritabanı o an başka bir işle meşguldü.'
        if 'no such table' in text or 'no such column' in text:
            return 'Veritabanında beklenen bir tablo ya da alan yok (sürüm geçişi eksik olabilir).'
        if 'disk' in text or 'full' in text:
            return 'Veritabanı diske yazamadı; cihazda yer kalmamış olabilir.'
        return 'Veritabanı işlemi tamamlanamadı.'
    if isinstance(exc, sqlite3.IntegrityError):
        return 'Kayıt veritabanı kuralına takıldı; aynı kayıt zaten var olabilir.'
    if isinstance(exc, sqlite3.Error):
        return 'Veritabanı işlemi tamamlanamadı.'
    if isinstance(exc, KeyError):
        name = scrub(exc.args[0] if exc.args else '', 40).strip("'\"")
        return f'İstekte beklenen bir bilgi eksik ({name}).' if name else 'İstekte beklenen bir bilgi eksik.'
    if isinstance(exc, TypeError):
        return 'İstek beklenmeyen biçimde geldi.'
    if isinstance(exc, FileNotFoundError):
        return 'Gerekli bir dosya bulunamadı.'
    try:
        from urllib.error import HTTPError, URLError
    except ImportError:  # pragma: no cover
        HTTPError = URLError = ()
    if HTTPError and isinstance(exc, HTTPError):
        return f'Karşı sunucu HTTP {exc.code} hatası döndürdü.'
    if URLError and isinstance(exc, URLError):
        return plain(str(getattr(exc, 'reason', '') or exc)) if _RAW.search(str(exc)) else 'Ağa ulaşılamadı.'
    if isinstance(exc, (TimeoutError,)):
        return 'Bağlantı zaman aşımına uğradı.'
    if isinstance(exc, ConnectionError):
        return 'Bağlantı kurulamadı ya da koptu.'
    if isinstance(exc, OSError):
        if getattr(exc, 'errno', None) == errno.ENOSPC:
            return 'Cihazda yer kalmadı.'
        if isinstance(exc, PermissionError):
            return 'Dosyaya erişim izni yok.'
        return 'Dosya ya da ağ işlemi tamamlanamadı.'
    return 'Beklenmeyen bir hata oluştu.'


# L15 (Ö59): "Türkçe seçiliyse her şey Türkçe". Sistemden gelen ham İngilizce hata metni
# ("[Errno -2] Name or service not known", "<urlopen error …>", "URLError") ekrana böyle çıkmaz.
_RAW = re.compile(r'\[Errno|urlopen error|HTTP Error|\b[A-Z][A-Za-z]*(?:Error|Exception)\b|timed out|'
                  r'Name or service|nodename|getaddrinfo|Temporary failure|Connection (?:refused|reset|aborted)|'
                  r'Broken pipe|Network is unreachable|No route to host|CERTIFICATE|SSL|No space left|'
                  r'Permission denied|No such file', re.I)
_PLAIN = (
    (re.compile(r'HTTP Error (\d{3})|HTTP (\d{3})'), None),
    (re.compile(r'Name or service|nodename|getaddrinfo|Temporary failure in name|gaierror', re.I),
     'Adres bulunamadı (ağ yok ya da adres yanlış).'),
    (re.compile(r'timed out|Timeout', re.I), 'Bağlantı zaman aşımına uğradı.'),
    (re.compile(r'Connection refused|ConnectionRefused', re.I), 'Karşı sunucu bağlantıyı reddetti.'),
    (re.compile(r'Connection reset|Connection aborted|ConnectionReset|ConnectionAborted|Broken ?pipe', re.I),
     'Bağlantı koptu.'),
    (re.compile(r'CERTIFICATE|SSL', re.I), 'Güvenli bağlantı kurulamadı (sertifika).'),
    (re.compile(r'Network is unreachable|No route to host|urlopen error|URLError', re.I), 'Ağa ulaşılamadı.'),
    (re.compile(r'No space left', re.I), 'Cihazda yer kalmadı.'),
    (re.compile(r'Permission denied|PermissionError', re.I), 'Dosyaya erişim izni yok.'),
    (re.compile(r'No such file|FileNotFoundError', re.I), 'Gerekli bir dosya bulunamadı.'),
    (re.compile(r'JSONDecodeError|Expecting value|ParseError|not well-formed', re.I),
     'Gelen cevap beklenen biçimde değildi.'),
    (re.compile(r'\bOSError\b|\[Errno'), 'Dosya ya da ağ işlemi tamamlanamadı.'),
)


def plain(value):
    """Ekrana gidecek tek satır Türkçe neden. Hata nesnesi ya da saklanmış metin alır; Atölye'nin kendi
    Türkçe cümlesi olduğu gibi kalır, ham sistem metni Türkçe karşılığına çevrilir."""
    if isinstance(value, BaseException):
        return local_reason(value)
    text = ' '.join(str(value or '').split())
    if not text or not _RAW.search(text):
        return text
    for pattern, reason in _PLAIN:
        hit = pattern.search(text)
        if hit:
            if reason is None:
                return f'Karşı sunucu HTTP {hit.group(1) or hit.group(2)} hatası döndürdü.'
            return reason
    return 'Beklenmeyen bir hata oluştu.'


def sahibe(exc):
    """Sahibin göreceği tek satır neden. Atölye'nin kendi yazılım hatası (``TypeError``, ``AttributeError``…) İngilizce ham
    metniyle gösterilmez; asıl metin hata kaydında kalır."""
    if isinstance(exc, (json.JSONDecodeError, UnicodeError)):
        return 'Gelen cevap beklenen biçimde değildi.'
    if isinstance(exc, (TypeError, LookupError, AttributeError, NameError, AssertionError, ArithmeticError, NotImplementedError)):
        return 'Atölye’nin kendi yazılım hatası; ayrıntısı hata kaydında.'
    text = ' '.join(str(exc).split())[:200]
    return plain(text or exc)


def local_failure(db, exc, *, screen=''):
    """Yakalanan yerel hatayı hata kaydına yazar ve ekrana gidecek tek satırı döndürür."""
    reason = local_reason(exc)
    saved = record_exception(db, exc, origin='server', screen=screen) if db is not None else None
    return reason + (' Hata kaydına yazıldı.' if saved else '')


def import_android_crashes(db, data_dir):
    """S16/S20: Android yerel (Java) çökmeleri. ``CrashLog`` her çökmeyi dosyaya bir blok olarak yazar
    (``---`` ile ayrılır: ilk satır zaman, ikinci satır iş parçacığı, üçüncü satır istisna, kalanı yığın);
    Atölye açılışta blokları hata kaydına alır ve dosyayı siler. Bozuk dosya sessizce silinir."""
    try:
        from pathlib import Path
        path = Path(data_dir) / CRASH_FILE
        if not path.is_file():
            return 0
        text = path.read_text(encoding='utf-8', errors='replace')[:64000]
        count = 0
        for block in text.split('\n---\n'):
            lines = [ln for ln in block.strip().splitlines() if ln.strip()]
            if len(lines) < 3:
                continue
            when, thread, message = lines[0], lines[1], lines[2]
            if record(db, origin='android', message=message, stack='\n'.join(lines[3:]),
                      screen='Android · ' + thread[:60], location=when[:40]):
                count += 1
        path.unlink()
        return count
    except Exception:
        return 0


def record_client(db, data, *, phone=False):
    return record(db, origin='phone' if phone else 'web',
                  message=data.get('message', ''), stack=data.get('stack', ''),
                  screen=data.get('screen', ''), steps=data.get('steps'),
                  location=data.get('source', ''), version=data.get('version', ''))


def listing(db, include_ignored=False):
    if not _ready(db):
        return {'items': [], 'open': 0}
    sql = 'SELECT * FROM app_errors' + ('' if include_ignored else " WHERE state!='ignored'")
    items = []
    for r in db.execute(sql + " ORDER BY state='ignored', last_seen DESC LIMIT 100"):
        item = dict(r)
        item['steps'] = json.loads(item['steps'] or '[]')
        item['origin_label'] = ORIGINS.get(item['origin'], item['origin'])
        item['state_label'] = 'GitHub’da' if item['issue_url'] and item['state'] != 'ignored' else STATE_LABELS.get(item['state'], item['state'])
        items.append(item)
    open_count = db.execute("SELECT COUNT(*) FROM app_errors WHERE state='new'").fetchone()[0]
    return {'items': items, 'open': open_count, 'ignored': db.execute("SELECT COUNT(*) FROM app_errors WHERE state='ignored'").fetchone()[0],
            'note': 'Hatalar kendiliğinden kaydedilir; yazdığın metinler ve eser içerikleri kayda girmez.'}


# ------------------------------------------------------------------ Tur 5b: Meczup hatayı bilir ve söyler

TEKRAR = 3  # bu kadar görülen hata tekrarlıyor demektir
_SINIF = re.compile(r'^\s*[A-Za-z_][\w.]*(?:Error|Exception|Timeout|Exceeded|Warning)\b:?\s*')


def adi(row):
    """Hatanın olduğu yer: "Gece yedeği", "Ekran · Gelişim"."""
    head = str(row['message']).split(':', 1)[0].strip()
    if ':' in str(row['message']) and row['origin'] in ('server', 'worker') and not _SINIF.match(head + ':') and len(head) <= 60:
        return head
    return ORIGINS.get(row['origin'], row['origin']) + (f" · {row['screen']}" if row['screen'] else '')


def sade(row):
    """Tek satır, sade Türkçe: nerede, ne oldu, kaç kez. Ham sistem metni girmez."""
    import meczup_self
    text = str(row['message'])
    if text.startswith(adi(row) + ':'):
        text = text.split(':', 1)[1]
    text = _SINIF.sub('', text).strip()
    reason = plain(text) if re.search('[çğıöşüÇĞİÖŞÜ]', text) or text and plain(text) != text else ''
    return f"{adi(row)}: {(reason or 'Atölye’nin kendi yazılım hatası').rstrip('.')} ({row['count']} kez, son {meczup_self.tr_time(row['last_seen'])})."


def _kayitlar(db, where, *args):
    if not _ready(db):
        return []
    return db.execute(f"SELECT * FROM app_errors WHERE state!='ignored' AND {where} ORDER BY last_seen DESC LIMIT 20", args).fetchall()


def suren(db):
    """Bu sürümde görülen, yoksayılmamış hatalar (son yedi gün)."""
    return _kayitlar(db, 'version=? AND last_seen>=?', build_info.VERSION, _once(7))


def kalan(db):
    """Yalnız önceki sürümde görülmüş hatalar (son otuz gün)."""
    return _kayitlar(db, 'version!=? AND last_seen>=?', build_info.VERSION, _once(30))


def _once(days):
    from datetime import datetime, timedelta, timezone
    return (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()


def haber_ver(db):
    """Tekrarlayan hatayı Meczup sohbette kendisi söyler: her hata bir sürümde bir kez, birkaçı tek mesajda."""
    import chain_voice
    rows = [r for r in suren(db) if r['count'] >= TEKRAR and r['told'] != build_info.VERSION]
    if not rows or not db.execute("SELECT 1 FROM sqlite_master WHERE name='meczup_conversation'").fetchone():
        return False
    lines = '\n'.join('- ' + sade(r) for r in rows[:5])
    said = chain_voice.post(db, 'hata:' + build_info.VERSION + ':' + ','.join(sorted(r['id'] for r in rows)),
                            f'Atölye’de tekrarlayan bir sorun var, haberin olsun:\n{lines}\n\nAyrıntısı Gelişim’de, Hata kaydı bölümünde.')
    db.executemany('UPDATE app_errors SET told=? WHERE id=?', [(build_info.VERSION, r['id']) for r in rows])
    return said


def gonderildi(db, identity, url):
    db.execute('UPDATE app_errors SET issue_url=? WHERE id=?', (url, identity))


def gonderilebilir(db, identity):
    row = db.execute('SELECT issue_url FROM app_errors WHERE id=?', (identity,)).fetchone()
    if row and row[0]:
        raise ValueError('Bu hata zaten GitHub’da: ' + row[0])


def draft(db, identity):
    row = db.execute('SELECT * FROM app_errors WHERE id=?', (identity,)).fetchone()
    if not row:
        raise ValueError('Hata kaydı bulunamadı.')
    steps = json.loads(row['steps'] or '[]')
    if row['screen'] == SAHIP:
        db.execute("UPDATE app_errors SET state='drafted', decided=? WHERE id=?", (studio.stamp(), identity))
        return {'id': identity, 'title': f"[Bildirim] {row['message'][:100]}", 'body': '\n'.join([
            row['message'], '', f"**Sürüm:** {row['version']}  ", f"**Bildirildi:** {row['first_seen'][:16]} (UTC) · {row['count']} kez", '',
            '_Sahip Meczup sohbetinde bildirdi; Atölye kendiliğinden gönderdi._'])}
    title = f"[Hata] {ORIGINS.get(row['origin'], row['origin'])} · {row['message'][:80]}"
    body = '\n'.join([
        f"**Sürüm:** {row['version']}  ",
        f"**Köken:** {ORIGINS.get(row['origin'], row['origin'])}  ",
        f"**Ekran:** {row['screen'] or '—'}  ",
        f"**Görülme:** {row['count']} kez · ilk {row['first_seen'][:16]} · son {row['last_seen'][:16]}",
        '', '**İleti**', '```', row['message'], '```',
        '', '**Son adımlar**', *(f'{i}. {s}' for i, s in enumerate(steps, 1)), *([] if steps else ['—']),
        '', '**Yığın**', '```', row['stack'] or row['location'] or '—', '```',
        '', '_Atölye hata kaydından otomatik taslak; özel içerik ayıklandı. Göndermeden önce gözden geçir._',
    ])
    db.execute("UPDATE app_errors SET state='drafted', decided=? WHERE id=?", (studio.stamp(), identity))
    return {'id': identity, 'title': title, 'body': body}


def decide(db, data):
    identity = studio.field(data, 'id', 32)
    action = studio.field(data, 'action', 16)
    if action == 'draft':
        return draft(db, identity)
    target = {'ignore': 'ignored', 'reopen': 'new'}.get(action)
    if not target:
        raise ValueError('Geçerli bir hata kaydı işlemi seç.')
    if not db.execute('SELECT 1 FROM app_errors WHERE id=?', (identity,)).fetchone():
        raise ValueError('Hata kaydı bulunamadı.')
    db.execute('UPDATE app_errors SET state=?, decided=? WHERE id=?', (target, studio.stamp(), identity))
    return {'id': identity, 'state': target}
