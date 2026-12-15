"""Yol haritası 24 — tek dokunuşla güncelleme.

Atölye altı saatte bir GitHub'a bakar: main dalında "Meczup Atölye tam doğrulama" işinin son başarılı koşusu hangi
sürümü kurdu? O koşunun ``build_info.py`` dosyasındaki sürüm kodu bu cihazdakinden büyükse Bugün'e tek satır gelir:
"Yeni sürüm X hazır: güncellensin mi?" · Güncelle · Hayır.

"Güncelle" dokunuşu sahibin onayıdır. Tablet uygulaması (``TabletActivity``) Termux'ta mevcut
``termux_guncelle.sh`` betiğini beklenen sürümle başlatır: betik CI çıktısını indirir, SHA-256'yı ve sürümü denetler,
özgün anahtarla imzalar, sertifikayı doğrular ve Android'in kurulum ekranını açar. Atölye APK imzalamaz, anahtara
dokunmaz; elle kalan tek şey Android'in "Güncelle" onayıdır.

Ağ okuması salt okumadır (0 token). Depo gizliyse GitHub bağlantısındaki belirteç kullanılır; belirteç yalnız okuma
için başlığa girer, hiçbir şey yazılmaz.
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
API = 'https://api.github.com'
CHECK_HOURS = 6
VERSION_RE = re.compile(r'^[0-9A-Za-z][0-9A-Za-z.\-]{0,31}$')


def initialize(db):
    db.execute('CREATE TABLE IF NOT EXISTS update_checks(id INTEGER PRIMARY KEY CHECK(id=1), checked TEXT NOT NULL, '
               "version TEXT NOT NULL DEFAULT '', code INTEGER NOT NULL DEFAULT 0, run_id INTEGER NOT NULL DEFAULT 0, "
               "error TEXT NOT NULL DEFAULT '')")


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
        reason = {401: 'GitHub belirteci geçersiz', 403: 'GitHub okuma sınırı doldu ya da izin yok',
                  404: 'depo görünmüyor (gizliyse GitHub bağlantısı gerekir)'}.get(exc.code, f'HTTP {exc.code}')
        raise ValueError(reason) from None
    return body.decode('utf-8', 'replace') if raw else json.loads(body)


def parse_build_info(text):
    version = re.search(r"^VERSION\s*=\s*['\"]([^'\"]+)['\"]", text or '', re.M)
    code = re.search(r'^VERSION_CODE\s*=\s*(\d+)', text or '', re.M)
    if not version or not code or not VERSION_RE.fullmatch(version.group(1)):
        raise ValueError('sürüm bilgisi okunamadı')
    return version.group(1), int(code.group(1))


def latest(data_dir=None, fetch=None):
    """main'in son başarılı doğrulama koşusu: {'version', 'code', 'run_id'}."""
    fetch = fetch or _get
    token = _token(data_dir)
    runs = fetch(f'{API}/repos/{REPO}/actions/workflows/{WORKFLOW}/runs?branch={BRANCH}&status=success&per_page=1',
                 token)
    items = (runs or {}).get('workflow_runs') or []
    if not items:
        raise ValueError('main dalında başarılı koşu yok')
    run = items[0]
    sha = str(run.get('head_sha') or '')
    if not re.fullmatch(r'[0-9a-f]{40}', sha):
        raise ValueError('koşunun işlemesi okunamadı')
    version, code = parse_build_info(fetch(f'{API}/repos/{REPO}/contents/{SOURCE}?ref={sha}', token, True))
    return {'version': version, 'code': code, 'run_id': int(run.get('id') or 0)}


def record(db, result, now=None, error=''):
    """Denetim sonucunu yazar; yeni sürüm varsa Bugün'e öneri açar. Döner: açılan önerinin kimliği ya da None."""
    import owner_actions
    initialize(db)
    now = now or datetime.now(timezone.utc)
    result = result or {}
    db.execute('INSERT INTO update_checks(id,checked,version,code,run_id,error) VALUES(1,?,?,?,?,?) '
               'ON CONFLICT(id) DO UPDATE SET checked=excluded.checked,version=excluded.version,code=excluded.code,'
               'run_id=excluded.run_id,error=excluded.error',
               (_iso(now), result.get('version', ''), int(result.get('code') or 0), int(result.get('run_id') or 0),
                str(error)[:200]))
    if error or int(result.get('code') or 0) <= build_info.VERSION_CODE:
        _close_stale(db, '')
        return None
    version = result['version']
    _close_stale(db, version)
    return owner_actions.offer_update(db, version, now)


def _close_stale(db, keep):
    """Kurulan ya da yerini yenisine bırakan sürümün açık satırı Bugün'den kalkar (karar sayılmaz)."""
    if db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='owner_actions'").fetchone():
        db.execute("UPDATE owner_actions SET state='superseded' WHERE remedy='guncelleme' AND state='open' "
                   'AND subject<>?', (keep,))


def status(db):
    initialize(db)
    row = db.execute('SELECT * FROM update_checks WHERE id=1').fetchone()
    current = {'version': build_info.VERSION, 'code': build_info.VERSION_CODE}
    if not row:
        return {'current': current, 'checked': '', 'line': 'Henüz yeni sürüm denetimi yapılmadı.'}
    if row['error']:
        line = 'Son denetim yapılamadı: ' + row['error'] + '.'
    elif row['code'] > build_info.VERSION_CODE:
        line = f"Yeni sürüm {row['version']} hazır."
    else:
        line = 'Atölye güncel.'
    return {'current': current, 'checked': row['checked'], 'latest': row['version'], 'line': line}

