"""Yol haritası 24 — tek dokunuşla güncelleme.

Atölye altı saatte bir GitHub'a bakar: main dalında "Meczup Atölye tam doğrulama" işinin son başarılı koşusu hangi
sürümü kurdu? O koşunun ``build_info.py`` dosyasındaki sürüm kodu bu cihazdakinden büyükse Bugün'e tek satır gelir:
"Yeni sürüm X hazır: güncellensin mi?" · Güncelle · Hayır.

"Güncelle" dokunuşu sahibin onayıdır. Tablet uygulaması (``TabletActivity``) Termux'ta mevcut
``termux_guncelle.sh`` betiğini beklenen sürümle başlatır: betik CI çıktısını indirir, SHA-256'yı ve sürümü denetler,
özgün anahtarla imzalar, sertifikayı doğrular ve Android'in kurulum ekranını açar. Atölye APK imzalamaz, anahtara
dokunmaz; elle kalan tek şey Android'in "Güncelle" onayıdır.

L13 (sahip kararı 2, 16 Aralık): imza deposunun parolası cihaz kasasında durur (``secret_store``, Android Keystore).
İlk "Güncelle"de Bugün kartının altındaki gizli kutuya iki kez yazılır, doğrudan kasaya gider; veritabanına, yedeğe,
sohbete ve sayfaya geri hiç girmez. "Güncelle"de tablet uygulaması parolayı kasadan kendisi okur
(``signing_password``, yalnız Java köprüsü çağırır) ve Termux komutuna verir; terminalde parola yazılmaz.

A17: imza parolası kasadan ancak paketin main'den geldiği biliniyorsa çıkar (``paket``). Ölçü GitHub'ın o koşunun kurulum çıktısı
için bildirdiği özettir; koşu bu deponun main'ine yapılan push'un başarılı doğrulaması olmalıdır (``_mainden``). Özet Termux
betiğine de gider, betik indirdiği dosyayı onunla karşılaştırır. Özet okunamıyorsa Meczup sorar: parolasız sürülsün mü?

Ağ okuması salt okumadır (0 token). Depo gizliyse GitHub bağlantısındaki belirteç kullanılır; belirteç yalnız okuma
için başlığa girer, hiçbir şey yazılmaz.

L13 (Ö55): depo Private olunca kimliksiz okuma 404 alır. Bağlantıdaki ince ayarlı belirtecin Issues yazmanın yanında
"Actions: Read" ve "Contents: Read" izni de taşıması gerekir; eksikse denetim susmaz, Bugün'e tek satır düşer
(``attention``). Geçici hata (ağ yok) ancak bir gün boyunca sürerse satır olur.
"""
import json
import re
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone

import build_info

REPO = 'meczupsanat/meczup-atolye'
WORKFLOW = 'verify-atolye.yml'
BRANCH = 'main'
SOURCE = 'tablet/sunucu/build_info.py'
ARTIFACT = 'meczup-unsigned-build'
HAZIR, SOR = KARTLAR = ('guncelleme', 'guncelleme_sor')  # owner_actions: doğrulandı / doğrulanamadı, Meczup sorar
API = 'https://api.github.com'
CHECK_HOURS = 6
QUIET_HOURS = 24  # L13: geçici ağ hatası bu süre dolmadan Bugün'e düşmez
RETRY_HOURS = 2   # L13: "Güncelle"den sonra sürüm hâlâ kurulmadıysa satır bu süreden sonra yeniden açılır
# L13: sahibin bir şey yapması gereken hatalar (Bugün'e hemen düşer); öteki hatalar geçici sayılır.
NO_ACCESS = 'depo gizli ve GitHub bağlı değil; GitHub bağlantısının belirtecine Actions ve Contents okuma izni gerekir'
NO_PERMISSION = 'GitHub belirtecinin bu depoda Actions ve Contents okuma izni yok'
BAD_TOKEN = 'GitHub belirteci geçersiz ya da süresi doldu'
OWNER_ERRORS = (NO_ACCESS, NO_PERMISSION, BAD_TOKEN)
VERSION_RE = re.compile(r'^[0-9A-Za-z][0-9A-Za-z.\-]{0,31}$')


def initialize(db):
    db.execute('CREATE TABLE IF NOT EXISTS update_checks(id INTEGER PRIMARY KEY CHECK(id=1), checked TEXT NOT NULL, '
               "version TEXT NOT NULL DEFAULT '', code INTEGER NOT NULL DEFAULT 0, run_id INTEGER NOT NULL DEFAULT 0, "
               "error TEXT NOT NULL DEFAULT '', failing_since TEXT NOT NULL DEFAULT '', digest TEXT NOT NULL DEFAULT '')")
    columns = {r[1] for r in db.execute('PRAGMA table_info(update_checks)')}
    if 'failing_since' not in columns:  # L13: eski kurulum
        db.execute("ALTER TABLE update_checks ADD COLUMN failing_since TEXT NOT NULL DEFAULT ''")
    if 'digest' not in columns:  # A17
        db.execute("ALTER TABLE update_checks ADD COLUMN digest TEXT NOT NULL DEFAULT ''")


SIGN_NAMESPACE = 'apk_imza'


def signing_state(data_dir):
    """Bugün kartı için: 'saved' (kasada) ya da 'missing'. Parolanın kendisi hiçbir zaman dönmez."""
    try:
        import secret_store
        saved = secret_store.get_secret(data_dir, SIGN_NAMESPACE) or {}
    except (OSError, ValueError, ImportError):
        return 'missing'
    return 'saved' if saved.get('password') else 'missing'


def save_signing_password(data_dir, password, confirm=None):
    import secret_store
    password = str(password or '')
    if not password or len(password) > 256 or '\n' in password or '\x00' in password:
        raise ValueError('İmza deposu parolasını yaz (tek satır, en çok 256 karakter).')
    if confirm is not None and str(confirm) != password:
        raise ValueError('İki parola aynı değil; yeniden yaz.')
    secret_store.put_secret(data_dir, SIGN_NAMESPACE, {'password': password})
    return {'signing': 'saved'}


def signing_action(data_dir, data):
    """/api/guncelleme-islem: parolayı kaydet ya da unut. Telefon bu uca ulaşmaz (yalnız tablet)."""
    action = str((data or {}).get('action') or '')
    if action == 'signing_password':
        return save_signing_password(data_dir, data.get('password'), data.get('confirm'))
    if action == 'signing_forget':
        import secret_store
        secret_store.remove_secret(data_dir, SIGN_NAMESPACE)
        return {'signing': 'missing'}
    raise ValueError('Bilinmeyen güncelleme işlemi.')


def paket(files_dir, version):
    """A17 · Yalnız tablet hizmetinin Java köprüsü (``WorkshopService.runUpdate``) çağırır; HTTP ucu yok. Döner: JSON
    {'password', 'run', 'digest'}. Bu sürümün paketi main'in çıktısı diye doğrulanmadıysa parola kasadan hiç çıkmaz."""
    import sqlite3
    from contextlib import closing
    from pathlib import Path
    out = {'password': '', 'run': '', 'digest': ''}
    try:
        path = Path(files_dir) / 'Meczup' / 'atolye.sqlite3'
        with closing(sqlite3.connect(path.as_uri() + '?mode=ro', uri=True, timeout=10)) as db:
            row = db.execute('SELECT run_id,digest FROM update_checks WHERE id=1 AND version=?', (str(version),)).fetchone()
        if row and re.fullmatch('[0-9a-f]{64}', row[1]) and int(row[0]) > 0:
            out = {'password': signing_password(files_dir), 'run': str(int(row[0])), 'digest': row[1]}
    except (sqlite3.Error, ValueError, TypeError):
        pass  # okunamadı: doğrulanmamış sayılır
    return json.dumps(out)


def signing_password(files_dir):
    """Yalnız ``paket`` çağırır; HTTP ucu yok.
    ``files_dir`` Android'in uygulama dizinidir; Atölye verisi onun altındaki ``Meczup`` klasöründe
    (``android_atolye._start``). Kasada parola yoksa boş döner; betik o zaman Termux'ta eskisi gibi sorar."""
    from pathlib import Path
    try:
        import secret_store
        saved = secret_store.get_secret(Path(files_dir) / 'Meczup', SIGN_NAMESPACE) or {}
    except (OSError, ValueError, ImportError):
        return ''
    return str(saved.get('password') or '')


def needs_owner(error):
    return str(error or '').startswith(OWNER_ERRORS)


def on_android():
    try:
        from java import jclass  # noqa: F401
    except ImportError:
        return False
    return True


def _iso(dt):
    return dt.astimezone(timezone.utc).isoformat(timespec='seconds')


def due(db, now=None):
    initialize(db)
    now = now or datetime.now(timezone.utc)
    row = db.execute('SELECT checked FROM update_checks WHERE id=1').fetchone()
    if not row:
        return True
    try:
        last = datetime.fromisoformat(row[0])
    except ValueError:
        return True
    return now - last >= timedelta(hours=CHECK_HOURS)


def _token(data_dir):
    if not data_dir:
        return ''
    try:
        import secret_store
        saved = secret_store.get_secret(data_dir, 'github_issues') or {}
    except (OSError, ValueError, ImportError):
        return ''
    return saved.get('token', '') if saved.get('repo') == REPO else ''


def _get(url, token='', raw=False):
    headers = {'Accept': 'application/vnd.github.raw' if raw else 'application/vnd.github+json',
               'X-GitHub-Api-Version': '2022-11-28', 'User-Agent': 'MeczupAtolye/1 (surum denetimi)'}
    if token:
        headers['Authorization'] = 'Bearer ' + token
    request = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            body = response.read(1_000_000)
    except urllib.error.HTTPError as exc:
        raise ValueError(http_reason(exc.code, bool(token), exc.headers)) from None
    return body.decode('utf-8', 'replace') if raw else json.loads(body)


def http_reason(code, with_token, headers=None):
    """L13: GitHub hatasını sahibin anlayacağı tek cümleye çevirir. Private depo kimliksiz okumada 404 verir."""
    if code == 401:
        return BAD_TOKEN
    if code == 403 and str((headers or {}).get('x-ratelimit-remaining', '')) == '0':
        return 'GitHub okuma sınırı doldu; Atölye sonra yeniden bakacak'
    if code in (403, 404):
        return NO_PERMISSION if with_token else NO_ACCESS
    return f'GitHub HTTP {code}'


def parse_build_info(text):
    version = re.search(r"^VERSION\s*=\s*['\"]([^'\"]+)['\"]", text or '', re.M)
    code = re.search(r'^VERSION_CODE\s*=\s*(\d+)', text or '', re.M)
    if not version or not code or not VERSION_RE.fullmatch(version.group(1)):
        raise ValueError('sürüm bilgisi okunamadı')
    return version.group(1), int(code.group(1))


def latest(data_dir=None, fetch=None):
    """main'in son başarılı doğrulama koşusu: {'version', 'code', 'run_id', 'digest'} (özet okunamadıysa boş)."""
    fetch = fetch or _get
    token = _token(data_dir)
    runs = fetch(f'{API}/repos/{REPO}/actions/workflows/{WORKFLOW}/runs?branch={BRANCH}&event=push&status=success&per_page=5',
                 token)
    items = [r for r in (runs or {}).get('workflow_runs') or [] if _mainden(r)]
    if not items:
        raise ValueError('main dalında başarılı koşu yok')
    run = items[0]
    sha = str(run.get('head_sha') or '')
    if not re.fullmatch(r'[0-9a-f]{40}', sha):
        raise ValueError('koşunun işlemesi okunamadı')
    version, code = parse_build_info(fetch(f'{API}/repos/{REPO}/contents/{SOURCE}?ref={sha}', token, True))
    run_id = int(run.get('id') or 0)
    digest = ''
    if code > build_info.VERSION_CODE:
        try:
            digest = _ozet(fetch(f'{API}/repos/{REPO}/actions/runs/{run_id}/artifacts?per_page=50', token))
        except (ValueError, OSError):
            pass  # sürüm bilinir, paketi doğrulanamaz: Meczup sorar
    return {'version': version, 'code': code, 'run_id': run_id, 'digest': digest}


def _mainden(run):
    """Koşu bu deponun main'ine yapılan push'un başarılı doğrulaması mı? Aynı adlı dal başka bir depoda da olabilir."""
    return (run.get('event'), run.get('head_branch'), (run.get('head_repository') or {}).get('full_name'), run.get('path'),
            run.get('conclusion')) == ('push', BRANCH, REPO, '.github/workflows/' + WORKFLOW, 'success')


def _ozet(data):
    """Koşunun kurulum çıktısının GitHub'daki SHA-256 özeti; süresi dolduysa ya da bildirilmediyse boş."""
    for item in (data or {}).get('artifacts') or []:
        found = re.fullmatch('sha256:([0-9a-f]{64})', str(item.get('digest') or ''))
        if item.get('name') == ARTIFACT and not item.get('expired') and found:
            return found.group(1)
    return ''


def record(db, result, now=None, error=''):
    """Denetim sonucunu yazar; yeni sürüm varsa Bugün'e öneri açar. Döner: açılan önerinin kimliği ya da None.
    Hata olursa son bilinen sürüm korunur; hatanın ne zamandan beri sürdüğü tutulur (L13)."""
    import owner_actions
    initialize(db)
    now = now or datetime.now(timezone.utc)
    result = result or {}
    if error:
        db.execute("INSERT INTO update_checks(id,checked,error,failing_since) VALUES(1,?,?,?) "
                   'ON CONFLICT(id) DO UPDATE SET checked=excluded.checked,error=excluded.error,'
                   "failing_since=CASE WHEN failing_since='' THEN excluded.failing_since ELSE failing_since END",
                   (_iso(now), str(error)[:200], _iso(now)))
        return None
    digest = str(result.get('digest') or '')
    db.execute("INSERT INTO update_checks(id,checked,version,code,run_id,digest,error,failing_since) VALUES(1,?,?,?,?,?,'','') "
               'ON CONFLICT(id) DO UPDATE SET checked=excluded.checked,version=excluded.version,code=excluded.code,'
               "run_id=excluded.run_id,digest=excluded.digest,error='',failing_since=''",
               (_iso(now), result.get('version', ''), int(result.get('code') or 0), int(result.get('run_id') or 0), digest))
    if int(result.get('code') or 0) <= build_info.VERSION_CODE:
        _close_stale(db, '')
        return None
    version = result['version']
    remedy = HAZIR if digest else SOR
    _close_stale(db, version, remedy)
    retry = _unfinished(db, version, now)
    detail = ('Önceki “Güncelle” bu sürümü kurmadı (Termux’ta durmuş olabilir); yeniden deneyelim mi? ' if retry
              else '') + (owner_actions.UPDATE_DETAIL if digest else owner_actions.UPDATE_ASK)
    return owner_actions.offer_update(db, version, now, detail, remedy)


def _unfinished(db, version, now):
    """L13: "Güncelle" dendi ama sürüm hâlâ kurulmadıysa (imza parolası yanlış, ağ koptu, Termux kapandı) uygulanmış
    satır bir süre sonra kapanır, öneri yeniden açılır. Döner: yeniden açılıyorsa True."""
    if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='owner_actions'").fetchone():
        return False
    row = db.execute("SELECT id,decided FROM owner_actions WHERE remedy IN (?,?) AND subject=? AND state='applied' "
                     'ORDER BY decided DESC LIMIT 1', (*KARTLAR, version)).fetchone()
    if not row or not row['decided'] or row['decided'][:19] > _iso(now - timedelta(hours=RETRY_HOURS))[:19]:
        return False
    db.execute("UPDATE owner_actions SET state='superseded' WHERE id=?", (row['id'],))
    return True


def _close_stale(db, keep, remedy=HAZIR):
    """Kurulan ya da yerini yenisine bırakan sürümün açık satırı Bugün'den kalkar (karar sayılmaz); aynı sürümde paketin
    doğrulanıp doğrulanmadığı değiştiyse eski satır da."""
    if db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='owner_actions'").fetchone():
        db.execute("UPDATE owner_actions SET state='superseded' WHERE remedy IN (?,?) AND state='open' "
                   'AND (subject<>? OR remedy<>?)', (*KARTLAR, keep, remedy))


def status(db, now=None):
    """Son denetimin durumu. ``attention`` doğruysa ``line`` Bugün'e tek satır olarak düşer (L13)."""
    initialize(db)
    now = now or datetime.now(timezone.utc)
    row = db.execute('SELECT * FROM update_checks WHERE id=1').fetchone()
    current = {'version': build_info.VERSION, 'code': build_info.VERSION_CODE}
    if not row:
        return {'current': current, 'checked': '', 'line': 'Henüz yeni sürüm denetimi yapılmadı.', 'attention': False}
    attention = False
    if row['error']:
        line = 'Yeni sürüm denetimi yapılamadı: ' + row['error'].rstrip('.') + '.'
        if needs_owner(row['error']):
            attention = True
        else:
            try:
                since = datetime.fromisoformat(row['failing_since'])
            except ValueError:
                since = now
            attention = now - since >= timedelta(hours=QUIET_HOURS)
            if attention:
                line = 'Yeni sürüm denetimi bir gündür yapılamadı: ' + row['error'].rstrip('.') + \
                       '; Atölye altı saatte bir kendisi yeniden deniyor.'
    elif row['code'] > build_info.VERSION_CODE:
        line = f"Yeni sürüm {row['version']} hazır."
    else:
        line = 'Atölye güncel.'
    return {'current': current, 'checked': row['checked'], 'latest': row['version'], 'line': line,
            'attention': attention}
