"""S7: her gece şifreli, artımlı yedek (Google Drive varsayılan, tablet içi seçilebilir).

Biçim (hedef klasörde düz adlar; Drive klasörü de düzdür):
  ``<takım>.h``           açık başlık: tuz, PBKDF2 turu, parola doğrulama kaydı (sır taşımaz)
  ``<takım>.b.<ad>``      şifreli içerik bloğu; ``ad`` = HMAC(ad anahtarı, SHA-256(açık içerik)) →
                          aynı içerik bir kez yüklenir, ad içerikten bir şey sızdırmaz
  ``<takım>.s.<zaman>``   şifreli anlık görüntü listesi (veritabanı bloğu + eser dosyası → blok)

Eser dosyaları değişmez kimliklidir (``eser-dosyalari/<32 hex>``); SHA-256'ları bir kez hesaplanıp
yerelde saklanır. Veritabanı her gece tutarlı anlık görüntü olarak alınır (``yedekle.snapshot_database``:
telefon oturumu ve uzak araç izinleri ayıklanır). Saklama: son 14 gün + her ayın ilk yedeği; artık hiçbir
listenin göstermediği bloklar silinir. Yalnız kendi takımının adlarına dokunur: elle alınan ZIP yedekleri,
eski parolayla alınmış takımlar ve klasördeki başka dosyalar hiç silinmez.

Parola değişince yeni takım başlar (eski takım silinmez, eski parolayla açılır). Parola cihazda kasada
saklanır (gece çalışabilmek için); kaybedilirse yedek açılamaz — ayrıca saklanmalı.

L2 (K17): yeni cihazda (ya da uygulama silinip kurulunca) aynı parola girilince takım kimliği hedefte
aranır: parolayla açılan başlıklardan en yeni gecesi olan takım benimsenir (``discover``). Drive'da da
var olan "Meczup Atölye Yedek" klasörü aranır. Google bağlanana kadar yedek tablet içine geçici alınır.
"""
from datetime import datetime, timedelta, timezone
import hashlib
import hmac
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import struct
from tempfile import TemporaryDirectory
import threading
import time
from zipfile import ZIP_DEFLATED, ZipFile

import archive_crypto
import secret_store
import yedekle

FORMAT = 'meczup-gece-1'
BLOB_MAGIC = b'MECZUP-GECE-1\n'
CHUNK = 1024 * 1024
KEEP_DAYS = 14
SECRET_NAMESPACE = 'nightly_backup'
TARGETS = ('drive', 'tablet')
TARGET_LABELS = {'drive': 'Google Drive', 'tablet': 'Tablet içi'}
TABLET_WARNING = ('Tablet içi yedek cihaz kaybına, bozulmasına ve uygulamanın kaldırılmasına karşı korumaz; '
                  'asıl yedek Drive olmalı.')
PASSWORD_LINE = ('Yedek parolasını ayrıca (kâğıtta ya da parola yöneticisinde) sakla: tablet kaybolursa '
                 'yedeği yalnız bu parola açar.')
DRIVE_FOLDER = 'Meczup Atölye Yedek'
NIGHT_START, NIGHT_END = 1, 6
SET_RE = re.compile(r'[0-9a-f]{8}')
SNAP_RE = re.compile(r'(?P<set>[0-9a-f]{8})\.s\.(?P<stamp>\d{8}T\d{6}Z)')
BLOB_RE = re.compile(r'(?P<set>[0-9a-f]{8})\.b\.[0-9a-f]{40}')
ASSET_RE = re.compile(r'[0-9a-f]{32}')
_RUN_LOCK = threading.Lock()


class TargetNotReady(ValueError):
    """Hedef bağlı değil (ör. Drive izni yok); hata değil, sahibin tek adımı gerekir."""


# ---------------------------------------------------------------- anahtarlar ve şifreleme

def derive(password, salt):
    master = archive_crypto.password_key(password, salt)
    return {'enc': hmac.new(master, b'meczup-gece-enc', hashlib.sha256).digest(),
            'name': hmac.new(master, b'meczup-gece-name', hashlib.sha256).digest()}


def new_header():
    return {'format': FORMAT, 'salt': secrets.token_hex(16), 'rounds': archive_crypto.ROUNDS}


def header_check(keys):
    nonce = hashlib.sha256(keys['name'] + b'check').digest()[:12]
    return archive_crypto.crypt(keys['enc'], nonce, b'meczup-gece-ok').hex()


def keys_for_header(header, password):
    if header.get('format') != FORMAT or header.get('rounds') != archive_crypto.ROUNDS:
        raise ValueError('Yedek takımının biçimi tanınmadı.')
    keys = derive(password, bytes.fromhex(header['salt']))
    if 'check' in header and not hmac.compare_digest(header['check'], header_check(keys)):
        raise ValueError('Yedek parolası bu yedek takımıyla uyuşmuyor.')
    return keys


def blob_name(set_id, keys, sha256_hex):
    return f"{set_id}.b.{hmac.new(keys['name'], bytes.fromhex(sha256_hex), hashlib.sha256).hexdigest()[:40]}"


def _nonce(prefix, index):
    return prefix + struct.pack('>I', index)


def encrypt_file(source, target, keys, name):
    """Parçalı AES-GCM; her parça sırasını, son kayıt adı/boyutu/özeti doğrular (kesme/takas reddedilir)."""
    prefix = os.urandom(8)
    digest = hashlib.sha256()
    total = index = 0
    with Path(source).open('rb') as src, Path(target).open('xb') as dst:
        dst.write(BLOB_MAGIC + prefix)
        while True:
            block = src.read(CHUNK)
            if not block:
                break
            total += len(block)
            digest.update(block)
            sealed = archive_crypto.crypt(keys['enc'], _nonce(prefix, index), b'D' + struct.pack('>I', index) + block)
            dst.write(struct.pack('>I', len(sealed)) + sealed)
            index += 1
        final = json.dumps({'name': name, 'bytes': total, 'sha256': digest.hexdigest(), 'chunks': index},
                           sort_keys=True).encode()
        sealed = archive_crypto.crypt(keys['enc'], _nonce(prefix, index), b'F' + final)
        dst.write(struct.pack('>I', len(sealed)) + sealed)
    return {'bytes': total, 'sha256': digest.hexdigest()}


def decrypt_file(source, target, keys, name):
    try:
        with Path(source).open('rb') as src, Path(target).open('xb') as dst:
            if src.read(len(BLOB_MAGIC)) != BLOB_MAGIC:
                raise ValueError()
            prefix = src.read(8)
            digest = hashlib.sha256()
            total = index = 0
            while True:
                size = src.read(4)
                if len(size) != 4:
                    raise ValueError()
                count = struct.unpack('>I', size)[0]
                if not 17 <= count <= CHUNK + 128:
                    raise ValueError()
                raw = src.read(count)
                if len(raw) != count:
                    raise ValueError()
                clear = archive_crypto.crypt(keys['enc'], _nonce(prefix, index), raw, True)
                if clear.startswith(b'F'):
                    final = json.loads(clear[1:])
                    if final != {'name': name, 'bytes': total, 'sha256': digest.hexdigest(), 'chunks': index} or src.read(1):
                        raise ValueError()
                    return {'bytes': total, 'sha256': final['sha256']}
                if not clear.startswith(b'D' + struct.pack('>I', index)):
                    raise ValueError()
                block = clear[5:]
                total += len(block)
                digest.update(block)
                dst.write(block)
                index += 1
    except Exception:
        Path(target).unlink(missing_ok=True)
        raise ValueError('Yedek bloğu açılamadı: parola yanlış ya da blok bozuk.') from None


def file_sha256(path):
    value = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(CHUNK), b''):
            value.update(block)
    return value.hexdigest()


# ---------------------------------------------------------------- hedefler

class LocalStore:
    """Tablet içi (ya da test) klasör hedefi."""
    kind = 'tablet'

    def __init__(self, folder):
        self.folder = Path(folder)

    def prepare(self):
        self.folder.mkdir(parents=True, exist_ok=True)

    def list(self):
        if not self.folder.is_dir():
            return {}
        return {p.name: p.stat().st_size for p in self.folder.iterdir() if p.is_file() and not p.name.startswith('.')}

    def put(self, name, path):
        temp = self.folder / ('.yukleniyor-' + name)
        shutil.copyfile(path, temp)
        with temp.open('rb') as stream:
            os.fsync(stream.fileno())
        os.replace(temp, self.folder / name)

    def fetch(self, name, path):
        shutil.copyfile(self.folder / name, path)

    def remove(self, name):
        (self.folder / name).unlink(missing_ok=True)


class DriveStore:
    """Google Drive (``drive.file`` izni: yalnız Atölye'nin oluşturduğu klasör ve dosyalar)."""
    kind = 'drive'
    API = 'https://www.googleapis.com/drive/v3/files'
    UPLOAD = 'https://www.googleapis.com/upload/drive/v3/files'
    PART = 8 * 1024 * 1024  # 256 KB'nin katı olmalı

    def __init__(self, token_fn, folder_id='', on_folder=None, http=None):
        self.token_fn, self.folder_id, self.on_folder = token_fn, folder_id or '', on_folder
        self.http = http or _urllib_http
        self._ids = {}

    def _call(self, method, url, body=None, headers=None, *, stream_to=None):
        hdr = {'Authorization': 'Bearer ' + self.token_fn(), **(headers or {})}
        status, rhead, data = self.http(method, url, body, hdr, stream_to)
        if status in (401, 403):
            raise TargetNotReady('Drive izni yok ya da süresi doldu; Meczup Google’ı yeniden bağlamayı soruyor.')
        if status == 404:
            raise FileNotFoundError(url)
        if status >= 400 and status != 308:
            raise OSError(f'Drive HTTP {status}')
        return status, rhead, data

    def prepare(self):
        if self.folder_id:
            try:
                _, _, data = self._call('GET', f'{self.API}/{self.folder_id}?fields=id,trashed')
                if not json.loads(data).get('trashed'):
                    return
            except FileNotFoundError:
                pass
        found = self.find_folder()
        if found:
            self.folder_id = found
        else:
            meta = json.dumps({'name': DRIVE_FOLDER, 'mimeType': 'application/vnd.google-apps.folder'}).encode()
            _, _, data = self._call('POST', f'{self.API}?fields=id', meta, {'Content-Type': 'application/json'})
            self.folder_id = json.loads(data)['id']
        if self.on_folder:
            self.on_folder(self.folder_id)

    def find_folder(self):
        """L2: yeni kurulumda var olan yedek klasörünü bul (``drive.file`` izni Atölye'nin açtığını görür).
        Birden çoksa en eskisi (ilk açılan) seçilir; yeni klasör açılmaz."""
        from urllib.parse import quote
        query = quote(f"name='{DRIVE_FOLDER}' and mimeType='application/vnd.google-apps.folder' and trashed=false")
        _, _, data = self._call('GET', f'{self.API}?q={query}&orderBy=createdTime&pageSize=10&fields=files(id)')
        files = json.loads(data).get('files') or []
        return files[0]['id'] if files else ''

    def list(self):
        from urllib.parse import quote
        out, token = {}, ''
        query = quote(f"'{self.folder_id}' in parents and trashed=false")
        while True:
            url = (f'{self.API}?q={query}&pageSize=1000&fields=nextPageToken,files(id,name,size)'
                   + (f'&pageToken={quote(token)}' if token else ''))
            _, _, data = self._call('GET', url)
            page = json.loads(data)
            for item in page.get('files', []):
                out[item['name']] = int(item.get('size') or 0)
                self._ids[item['name']] = item['id']
            token = page.get('nextPageToken') or ''
            if not token:
                return out

    def put(self, name, path):
        size = Path(path).stat().st_size
        meta = json.dumps({'name': name, 'parents': [self.folder_id]}).encode()
        _, rhead, _ = self._call('POST', f'{self.UPLOAD}?uploadType=resumable&fields=id', meta, {
            'Content-Type': 'application/json; charset=UTF-8', 'X-Upload-Content-Type': 'application/octet-stream',
            'X-Upload-Content-Length': str(size)})
        session = rhead.get('location') or rhead.get('Location')
        if not session:
            raise OSError('Drive yükleme oturumu açılmadı.')
        sent = 0
        with Path(path).open('rb') as stream:
            while True:
                block = stream.read(self.PART)
                end = sent + len(block) - 1
                rng = f'bytes {sent}-{end}/{size}' if block else f'bytes */{size}'
                status, _, data = self._call('PUT', session, block, {'Content-Range': rng})
                sent += len(block)
                if status in (200, 201):
                    self._ids[name] = json.loads(data)['id']
                    return
                if not block:
                    raise OSError('Drive yüklemesi tamamlanmadı.')

    def fetch(self, name, path):
        if name not in self._ids:
            self.list()
        self._call('GET', f'{self.API}/{self._ids[name]}?alt=media', stream_to=path)

    def remove(self, name):
        if name not in self._ids:
            self.list()
        if name in self._ids:
            try:
                self._call('DELETE', f'{self.API}/{self._ids.pop(name)}')
            except FileNotFoundError:
                pass


def _urllib_http(method, url, body, headers, stream_to=None):
    from urllib.error import HTTPError
    from urllib.request import HTTPRedirectHandler, Request, build_opener

    class _NoRedirect(HTTPRedirectHandler):
        def redirect_request(self, *args, **kwargs):
            return None

    req = Request(url, data=body, headers=headers, method=method)
    try:
        with build_opener(_NoRedirect()).open(req, timeout=120) as response:
            head = {k.lower(): v for k, v in response.headers.items()}
            if stream_to:
                with Path(stream_to).open('xb') as out:
                    shutil.copyfileobj(response, out, CHUNK)
                return response.status, head, b''
            return response.status, head, response.read()
    except HTTPError as exc:
        return exc.code, {k.lower(): v for k, v in (exc.headers or {}).items()}, exc.read() if exc.fp else b''


# ---------------------------------------------------------------- saklama

def stamp_of(name):
    found = SNAP_RE.fullmatch(name)
    return datetime.strptime(found['stamp'], '%Y%m%dT%H%M%SZ').replace(tzinfo=timezone.utc) if found else None


def retained(snapshot_names, now):
    """Son 14 gün + her ayın ilk yedeği; en yeni yedek her zaman kalır."""
    dated = sorted((stamp_of(n), n) for n in snapshot_names if stamp_of(n))
    keep, months = set(), {}
    for when, name in dated:
        months.setdefault((when.year, when.month), name)
        if when >= now - timedelta(days=KEEP_DAYS):
            keep.add(name)
    keep |= set(months.values())
    if dated:
        keep.add(dated[-1][1])
    return keep


# ---------------------------------------------------------------- yerel durum

def initialize(db):
    db.executescript("""
        CREATE TABLE IF NOT EXISTS nightly_backup(
            id INTEGER PRIMARY KEY CHECK (id=1),
            target TEXT NOT NULL DEFAULT 'drive',
            set_id TEXT NOT NULL DEFAULT '',
            drive_folder TEXT NOT NULL DEFAULT '',
            last_ok TEXT NOT NULL DEFAULT '',
            last_try TEXT NOT NULL DEFAULT '',
            last_error TEXT NOT NULL DEFAULT '',
            last_wait TEXT NOT NULL DEFAULT '',
            last_snapshot TEXT NOT NULL DEFAULT '',
            last_summary TEXT NOT NULL DEFAULT '',
            updated TEXT NOT NULL DEFAULT ''
        );
        INSERT OR IGNORE INTO nightly_backup(id) VALUES (1);
        CREATE TABLE IF NOT EXISTS nightly_backup_files(
            asset TEXT PRIMARY KEY, size INTEGER NOT NULL, sha256 TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS nightly_backup_runs(
            at TEXT PRIMARY KEY, target TEXT NOT NULL, snapshot TEXT NOT NULL, files INTEGER NOT NULL,
            uploaded INTEGER NOT NULL, uploaded_bytes INTEGER NOT NULL, seconds REAL,
            encrypt_mb_per_s REAL
        );
        CREATE TABLE IF NOT EXISTS nightly_backup_restore_test(
            id INTEGER PRIMARY KEY CHECK (id=1), at TEXT NOT NULL DEFAULT '', ok INTEGER NOT NULL DEFAULT 0,
            snapshot TEXT NOT NULL DEFAULT '', line TEXT NOT NULL DEFAULT ''
        );
        INSERT OR IGNORE INTO nightly_backup_restore_test(id) VALUES (1);
    """)


def _now():
    return datetime.now(timezone.utc)


def settings(db):
    return dict(db.execute('SELECT * FROM nightly_backup WHERE id=1').fetchone())


def _update(database, **fields):
    fields['updated'] = _now().isoformat()
    with database() as db:
        db.execute('UPDATE nightly_backup SET ' + ','.join(f'{k}=?' for k in fields) + ' WHERE id=1',
                   tuple(fields.values()))


def password(data_dir):
    value = secret_store.get_secret(data_dir, SECRET_NAMESPACE, key='password')
    return value if isinstance(value, str) and value else ''


def set_password(database, data_dir, value):
    value = str(value or '')
    if not 10 <= len(value) <= 256:
        raise ValueError('Yedek parolası 10–256 karakter olmalı.')
    old = password(data_dir)
    secret_store.put_secret(data_dir, SECRET_NAMESPACE, value, key='password')
    if old != value:
        # Yeni parola → yeni takım; eski takım silinmez (eski parolayla açılır). L2: bu cihazda parola yoksa
        # (yeni cihaz/yeniden kurulum) takım boş bırakılır; ilk yedekten ya da listeden önce hedefte aynı
        # parolayla açılan takım aranır (``adopt``), bulunamazsa yenisi açılır.
        _update(database, set_id=secrets.token_hex(4) if old else '', last_ok='', last_error='', last_wait='')
    return {'ok': True, 'new_set': bool(old) and old != value, 'line': PASSWORD_LINE}


def set_target(database, target):
    if target not in TARGETS:
        raise ValueError('Yedek hedefini seç: Google Drive ya da tablet içi.')
    _update(database, target=target, last_ok='', last_error='', last_wait='')
    return {'ok': True, 'target': target, 'warning': TABLET_WARNING if target == 'tablet' else ''}


def tablet_folder(data_dir):
    return Path(data_dir).resolve().parent / 'Meczup-Yedek'


# ---------------------------------------------------------------- koşullar ve zamanlama

def android_conditions():
    """Android'de Wi-Fi ve şarj durumu (Chaquopy üzerinden ConnectivityManager / pil yayını).
    Android değilse None: masaüstünde koşul aranmaz."""
    try:
        from java import jclass
    except ImportError:
        return None
    try:
        context = jclass('com.chaquo.python.Python').getPlatform().getApplication()
        Context = jclass('android.content.Context')
        Intent = jclass('android.content.Intent')
        battery = context.registerReceiver(None, jclass('android.content.IntentFilter')(Intent.ACTION_BATTERY_CHANGED))
        charging = bool(battery and battery.getIntExtra('plugged', 0) != 0)
        caps_cls = jclass('android.net.NetworkCapabilities')
        manager = context.getSystemService(Context.CONNECTIVITY_SERVICE)
        network = manager.getActiveNetwork()
        caps = manager.getNetworkCapabilities(network) if network is not None else None
        wifi = bool(caps and (caps.hasTransport(caps_cls.TRANSPORT_WIFI) or caps.hasTransport(caps_cls.TRANSPORT_ETHERNET)))
        return {'wifi': wifi, 'charging': charging}
    except Exception:
        # Okunamazsa temkinli: koşul sağlanmamış say (hücresel veride büyük yükleme yapılmaz).
        return {'wifi': False, 'charging': False}


def wait_reason(cond):
    if cond is None:
        return ''
    missing = [label for key, label in (('wifi', 'Wi-Fi'), ('charging', 'şarj')) if not cond.get(key)]
    return (' ve '.join(missing) + ' bekleniyor') if missing else ''


NO_PASSWORD = 'Yedek parolası belirlenmedi.'
# Yalnız sahibin giderebileceği nedenler: parola ya da Google/Drive bağlantısı. Gerisi (ağ, geçici dosya,
# kota anlık hatası) geçicidir; Atölye saatte bir kendisi yeniden dener, sahibi Ayarlar'a göndermez.
OWNER_MARKERS = ('parola', 'Bağlantılar', 'Drive izni', 'Google hesabı')


def needs_owner(error):
    text = (error or '').casefold()
    return any(marker.casefold() in text for marker in OWNER_MARKERS)


def due(state, now=None, local_hour=None):
    now = now or _now()
    hour = local_hour if local_hour is not None else datetime.now().astimezone().hour
    last_ok = _parse(state.get('last_ok'))
    last_try = _parse(state.get('last_try'))
    if last_ok and now - last_ok < timedelta(hours=20):
        return False
    if state.get('last_error') and last_try and now - last_try < timedelta(hours=1):
        return False
    if state.get('last_error') and not needs_owner(state['last_error']):
        return True  # geçici hata: gece beklemeden saatte bir yeniden dene (Wi-Fi + şarj yine aranır)
    return last_ok is None or NIGHT_START <= hour < NIGHT_END or now - last_ok >= timedelta(hours=36)


def _parse(value):
    try:
        return datetime.fromisoformat(value) if value else None
    except ValueError:
        return None


# ---------------------------------------------------------------- yedek alma

def _open_set(store, set_id, secret, temp):
    names = store.list()
    head = f'{set_id}.h'
    if head in names:
        path = temp / 'baslik.json'
        path.unlink(missing_ok=True)
        store.fetch(head, path)
        keys = keys_for_header(json.loads(path.read_text()), secret)
    else:
        header = new_header()
        keys = derive(secret, bytes.fromhex(header['salt']))
        header['check'] = header_check(keys)
        path = temp / 'baslik.json'
        path.write_text(json.dumps(header))
        store.put(head, path)
        names[head] = path.stat().st_size
    return keys, names


def discover(store, secret):
    """L2 (K17): hedefte bu parolayla açılan takımları bulur; en yeni gecesi olanı döndürür (yoksa '').

    Yalnız parola ve hedef yeter: başka cihazda ya da temiz kurulumda eski yedek bu yolla bulunur."""
    names = store.list()
    best, best_stamp = '', None
    with TemporaryDirectory() as temp:
        for head in sorted(n for n in names if n.endswith('.h') and SET_RE.fullmatch(n[:-2])):
            path = Path(temp) / ('h-' + head)
            try:
                store.fetch(head, path)
                keys_for_header(json.loads(path.read_text()), secret)
            except (ValueError, OSError, KeyError):
                continue
            finally:
                path.unlink(missing_ok=True)
            set_id = head[:-2]
            stamps = [stamp_of(n) for n in names if SNAP_RE.fullmatch(n) and n.startswith(set_id + '.')]
            newest = max(stamps) if stamps else None
            if not best or (newest and (best_stamp is None or newest > best_stamp)):
                best, best_stamp = set_id, newest
    return best


def adopt(database, store, secret):
    """Bu cihaz henüz yedek almadıysa hedefteki aynı parolalı takımı benimser. Döner: takım kimliği."""
    with database() as db:
        state = settings(db)
    if state['last_ok'] and SET_RE.fullmatch(state['set_id'] or ''):
        return state['set_id']
    found = discover(store, secret)
    if found and found != state['set_id']:
        _update(database, set_id=found)
        return found
    if not SET_RE.fullmatch(state['set_id'] or ''):
        fresh = secrets.token_hex(4)
        _update(database, set_id=fresh)
        return fresh
    return state['set_id']


def run_backup(database, data_dir, store, secret, set_id, *, now=None, version=''):
    """Tek gece yedeği; özet döndürür. Hata olursa yarım bloklar kalabilir, bir sonraki gece kullanılır."""
    now = now or _now()
    started_at = time.monotonic()
    crypt_seconds = 0.0
    crypt_bytes = 0
    data_dir = Path(data_dir).resolve()
    work_dir = data_dir.parent / '.meczup-gece-gecici'
    work_dir.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=work_dir) as temp:
        temp = Path(temp)
        store.prepare()
        keys, names = _open_set(store, set_id, secret, temp)
        uploaded = uploaded_bytes = 0

        def ensure(path, sha):
            nonlocal uploaded, uploaded_bytes, crypt_seconds, crypt_bytes
            name = blob_name(set_id, keys, sha)
            if name not in names:
                sealed = temp / ('blok-' + secrets.token_hex(6))
                tick = time.monotonic()
                crypt_bytes += encrypt_file(path, sealed, keys, name)['bytes']
                crypt_seconds += time.monotonic() - tick
                store.put(name, sealed)
                names[name] = sealed.stat().st_size
                uploaded += 1
                uploaded_bytes += names[name]
                sealed.unlink()
            return name

        snap_db = temp / 'atolye.sqlite3'
        assets = yedekle.snapshot_database(data_dir, snap_db)
        db_sha = file_sha256(snap_db)
        manifest = {'format': FORMAT, 'created': now.isoformat(), 'version': version,
                    'database': {'blob': ensure(snap_db, db_sha), 'sha256': db_sha, 'bytes': snap_db.stat().st_size},
                    'files': {}}
        snap_db.unlink()
        with database() as db:
            cached = {r['asset']: (r['size'], r['sha256']) for r in db.execute('SELECT * FROM nightly_backup_files')}
        for asset, size in assets:
            if not ASSET_RE.fullmatch(asset):
                raise ValueError('Geçersiz eser dosyası kimliği.')
            path = data_dir / 'eser-dosyalari' / asset
            if path.stat().st_size != size:
                raise ValueError('Eser dosyasının boyutu kayıtla uyuşmuyor; yedek alınmadı.')
            sha = cached.get(asset, (None, None))[1] if cached.get(asset, (None,))[0] == size else None
            if not sha:
                sha = file_sha256(path)
                with database() as db:
                    db.execute('INSERT OR REPLACE INTO nightly_backup_files VALUES (?,?,?)', (asset, size, sha))
            manifest['files'][asset] = {'blob': ensure(path, sha), 'sha256': sha, 'bytes': size}
        snap_name = f"{set_id}.s.{now.strftime('%Y%m%dT%H%M%SZ')}"
        clear = temp / 'liste.json'
        clear.write_text(json.dumps(manifest, ensure_ascii=False, sort_keys=True))
        sealed = temp / 'liste.sealed'
        encrypt_file(clear, sealed, keys, snap_name)
        store.put(snap_name, sealed)  # liste en son: yarım kalan gece görünür yedek bırakmaz
        names[snap_name] = sealed.stat().st_size
        pruned, removed_blobs = prune(store, set_id, keys, names, now, temp)
    # D6: şifreleme hızı cihazda ölçülür (kabul sihirbazı kanıt olarak okur)
    return {'snapshot': snap_name, 'files': len(manifest['files']), 'uploaded': uploaded,
            'uploaded_bytes': uploaded_bytes, 'pruned': pruned, 'removed_blobs': removed_blobs,
            'seconds': round(time.monotonic() - started_at, 2), 'encrypt_seconds': round(crypt_seconds, 2),
            'encrypt_mb_per_s': round(crypt_bytes / 1048576 / crypt_seconds, 1) if crypt_seconds > 0.01 else None}


def _read_manifest(store, keys, name, temp):
    sealed, clear = temp / ('l-' + secrets.token_hex(6)), temp / ('a-' + secrets.token_hex(6))
    store.fetch(name, sealed)
    try:
        decrypt_file(sealed, clear, keys, name)
        return json.loads(clear.read_text())
    finally:
        sealed.unlink(missing_ok=True)
        clear.unlink(missing_ok=True)


def prune(store, set_id, keys, names, now, temp):
    """Saklama kuralı; yalnız bu takımın listeleri ve hiçbir kalan listenin göstermediği blokları siler."""
    snaps = [n for n in names if SNAP_RE.fullmatch(n) and n.startswith(set_id + '.')]
    keep = retained(snaps, now)
    drop = [n for n in snaps if n not in keep]
    referenced = set()
    for name in keep:
        try:
            manifest = _read_manifest(store, keys, name, temp)
        except Exception:
            return 0, 0  # okunamayan liste varken hiçbir şey silinmez
        referenced.add(manifest['database']['blob'])
        referenced.update(item['blob'] for item in manifest['files'].values())
    for name in drop:
        store.remove(name)
        names.pop(name, None)
    orphans = [n for n in list(names) if BLOB_RE.fullmatch(n) and n.startswith(set_id + '.') and n not in referenced]
    for name in orphans:
        store.remove(name)
        names.pop(name, None)
    return len(drop), len(orphans)


# ---------------------------------------------------------------- geri yükleme

def snapshots(store, set_id):
    names = store.list()
    return sorted((n for n in names if SNAP_RE.fullmatch(n) and n.startswith(set_id + '.')), reverse=True)


def restore_archive(store, set_id, secret, snapshot, output):
    """Seçilen geceyi, elle yedekle aynı biçimde (manifestli ZIP) ``output``a yazar; mevcut veriye dokunmaz.
    İçe aktarma ayrı ve bilinçli adımdır (mevcut "yedekten aktar" akışı)."""
    if not SNAP_RE.fullmatch(snapshot) or not snapshot.startswith(set_id + '.'):
        raise ValueError('Geri yüklenecek geceyi listeden seç.')
    output = Path(output)
    with TemporaryDirectory(dir=output.parent) as temp:
        temp = Path(temp)
        keys, names = _open_set(store, set_id, secret, temp)
        if snapshot not in names:
            raise ValueError('Bu gece yedeği hedefte bulunamadı.')
        manifest = _read_manifest(store, keys, snapshot, temp)
        members = {}
        with ZipFile(output, 'x', ZIP_DEFLATED) as archive:
            entries = [('atolye.sqlite3', manifest['database'])] + [
                ('eser-dosyalari/' + asset, item) for asset, item in sorted(manifest['files'].items())]
            for member, item in entries:
                if member != 'atolye.sqlite3' and not ASSET_RE.fullmatch(member.split('/', 1)[1]):
                    raise ValueError('Yedek listesinde geçersiz dosya adı.')
                sealed, clear = temp / 'b', temp / 'c'
                store.fetch(item['blob'], sealed)
                result = decrypt_file(sealed, clear, keys, item['blob'])
                sealed.unlink()
                if result['sha256'] != item['sha256'] or result['bytes'] != item['bytes']:
                    raise ValueError('Yedek bloğu listedeki özetle uyuşmuyor.')
                archive.write(clear, member)
                members[member] = {'bytes': item['bytes'], 'sha256': item['sha256']}
                clear.unlink()
            archive.writestr('manifest.json', json.dumps({
                'schema': 1, 'kind': 'private-backup', 'algorithm': 'SHA-256', 'members': members,
                'restore_policy': 'External schedules pause for user review; credentials and pairing excluded.',
                'nightly_snapshot': snapshot, 'version': manifest.get('version', '')}, ensure_ascii=False))
    return {'snapshot': snapshot, 'files': len(manifest['files'])}


# ---------------------------------------------------------------- durum ve döngü

NO_GOOGLE = 'Drive için Google hesabı bağlı değil; Meczup bağlamayı soruyor.'  # L9 (Ö54): yönlendirme yok
FALLBACK_LINE = 'Google bağlanana kadar yedek tablet içinde; bağlanınca Drive’a gider.'


def store_for(state, data_dir, drive_token=None, on_folder=None):
    if state['target'] == 'tablet':
        return LocalStore(tablet_folder(data_dir))
    if drive_token is None:
        raise TargetNotReady(NO_GOOGLE)
    return DriveStore(drive_token, state['drive_folder'], on_folder=on_folder)


def readable_store(state, data_dir, drive_token=None, on_folder=None):
    """Geri getirme için: hedef hazır değilse (Google yok) tablet içindeki geçici yedeğe bakılır."""
    try:
        store = store_for(state, data_dir, drive_token, on_folder)
        store.prepare()
        return store
    except TargetNotReady:
        return LocalStore(tablet_folder(data_dir))


def status(db, data_dir, conditions=None):
    state = settings(db)
    has_password = bool(password(data_dir))
    if not has_password:
        line = 'Gece yedeği için bir kez yedek parolası belirle.'
        level = 'action'
    elif state['last_error'] and not state['last_ok'] and needs_owner(state['last_error']):
        line, level = 'Gece yedeği alınamadı: ' + state['last_error'], 'action'
    elif state['last_error'] and not state['last_ok']:
        line, level = ('İlk yedek henüz alınamadı (' + state['last_error'].rstrip('.')
                       + '); Atölye saatte bir kendisi yeniden deniyor.'), 'waiting'
    elif state['last_wait'] and not state['last_ok']:
        line, level = 'İlk yedek: ' + state['last_wait'] + '.', 'waiting'
    elif state['last_ok']:
        summary = json.loads(state['last_summary'] or '{}')
        where = 'Tablet içi (geçici)' if summary.get('fallback') else TARGET_LABELS[state['target']]
        line = f"Son yedek {state['last_ok'][:16].replace('T', ' ')} UTC · {where}"
        if summary.get('fallback'):
            line += ' · ' + FALLBACK_LINE
        elif state['last_error']:
            line += ' · son deneme: ' + state['last_error']
        stale = _now() - (_parse(state['last_ok']) or _now()) > timedelta(days=3)
        retrying = bool(state['last_error']) and not needs_owner(state['last_error'])
        level = ('waiting' if retrying else 'action') if stale else 'ok'
        if stale:
            line = '3 günden uzun süredir yedek yok. ' + line
    else:
        line, level = 'İlk gece yedeği bekleniyor.', 'waiting'
    return {'target': state['target'], 'target_label': TARGET_LABELS[state['target']],
            'targets': [{'id': t, 'label': TARGET_LABELS[t]} for t in TARGETS],
            'warning': TABLET_WARNING if state['target'] == 'tablet' else '',
            'password_set': has_password, 'password_line': PASSWORD_LINE,
            'last_ok': state['last_ok'], 'last_error': state['last_error'], 'last_wait': state['last_wait'],
            'last_snapshot': state['last_snapshot'], 'summary': json.loads(state['last_summary'] or '{}'),
            'fallback': bool(json.loads(state['last_summary'] or '{}').get('fallback')),
            'line': line, 'level': level,
            'rule': 'Her gece, yalnız Wi-Fi’de ve şarjdayken; şifreli; son 14 gün + her ayın ilk yedeği; '
                    'değişmeyen dosya bir kez yüklenir.'}


def cycle(database, data_dir, *, drive_token=None, conditions=android_conditions, now=None, local_hour=None,
          version='', force=False, on_error=None, untouched=None):
    """Zamanı geldiyse ve koşullar uygunsa bir yedek alır. Döner: {'kind': ...}."""
    if not _RUN_LOCK.acquire(blocking=False):
        return {'kind': 'busy'}
    try:
        with database() as db:
            state = settings(db)
        secret = password(data_dir)
        if not secret:
            if state.get('last_error') != NO_PASSWORD:
                _update(database, last_error=NO_PASSWORD, last_wait='')
            return {'kind': 'no_password'}
        if not force and not due(state, now, local_hour):
            return {'kind': 'not_due'}
        reason = wait_reason(conditions() if callable(conditions) else conditions)
        if reason:
            _update(database, last_wait=reason)
            return {'kind': 'waiting', 'reason': reason}
        started = (now or _now()).isoformat()
        fallback = ''
        try:
            try:
                store = store_for(state, data_dir, drive_token,
                                  on_folder=lambda fid: _update(database, drive_folder=fid))
                store.prepare()
            except TargetNotReady as exc:
                # L2: Google (ya da Drive izni) yokken hiç yedeksiz kalınmaz; tablet içine geçici alınır.
                fallback = ' '.join(str(exc).split())[:200]
                store = LocalStore(tablet_folder(data_dir))
            set_id = adopt(database, store, secret)
            if untouched and untouched():
                # Boş yeni kurulum, hedefteki gerçek yedeğin üstüne "en yeni gece" olarak yazılmaz. A15: hedefte yedek
                # görünmüyorsa da yazılmaz; Google bağlanmadan tablete yazılan boş gece, Drive'daki takımı aratmıyordu.
                found = bool(snapshots(store, set_id))
                _update(database, last_wait='Önceki yedek bulundu; geri getirilmesini bekliyor' if found else
                        'Atölye henüz boş; ilk işinle başlar')
                return {'kind': 'restore_waiting' if found else 'empty', 'set': set_id}
            summary = run_backup(database, data_dir, store, secret, set_id, now=now, version=version)
        except Exception as exc:
            import error_log  # L15 (Ö59): ekranda Türkçe neden; hata kaydına asıl metin
            raw = ' '.join(str(exc).split())[:200] or type(exc).__name__
            message = error_log.plain(raw if str(exc).strip() else exc)
            _update(database, last_try=started, last_error=message, last_wait='')
            if on_error:
                on_error(raw if raw == message else f'{type(exc).__name__}: {raw}')
            return {'kind': 'error', 'error': message}
        if fallback:
            summary['fallback'] = True
        _update(database, last_try=started, last_ok=started, last_error=fallback, last_wait='',
                last_snapshot=summary['snapshot'], last_summary=json.dumps(summary))
        with database() as db:  # S29: gece geçmişi (ilk gece / ikinci gecenin küçük yüklemesi kanıtı)
            db.execute('INSERT OR REPLACE INTO nightly_backup_runs VALUES(?,?,?,?,?,?,?,?)',
                       (started, 'tablet' if fallback else state['target'], summary['snapshot'], summary['files'], summary['uploaded'],
                        summary['uploaded_bytes'], summary.get('seconds'), summary.get('encrypt_mb_per_s')))
        return {'kind': 'done', **summary}
    finally:
        _RUN_LOCK.release()


def available(database, data_dir, drive_token=None):
    """L2: geri getirilebilecek geceler (bu cihaz hiç yedek almamış olsa da). Döner: (store, set_id, adlar)."""
    secret = password(data_dir)
    if not secret:
        raise ValueError('Önce yedek parolasını gir; aynı parolayla alınmış yedekleri bulurum.')
    with database() as db:
        state = settings(db)
    store = readable_store(state, data_dir, drive_token, on_folder=lambda fid: _update(database, drive_folder=fid))
    set_id = adopt(database, store, secret)
    return store, set_id, snapshots(store, set_id)


def restore_test(database, data_dir, *, drive_token=None, conditions=android_conditions):
    """S29: ilk başarılı geceden sonra bir kez, son geceyi boş bir hedefe geri açmayı Atölye kendisi dener.

    Mevcut veriye dokunmaz: geceyi geçici bir ZIP'e çözer, `backup_archive.inspect_archive` ile boş geçici
    hedefe açıp doğrular, sonra siler. Yalnız Wi-Fi + şarjda (gece yedeğiyle aynı koşul)."""
    import backup_archive
    with database() as db:
        state = settings(db)
        done = db.execute('SELECT at FROM nightly_backup_restore_test WHERE id=1').fetchone()
    if not state['last_ok'] or not state['last_snapshot'] or (done and done[0]):
        return None
    if wait_reason(conditions() if callable(conditions) else conditions):
        return None
    secret = password(data_dir)
    if not secret:
        return None
    started = _now().isoformat()
    try:
        store = readable_store(state, data_dir, drive_token)
        # L2: başka bir kurulum gibi: takım kimliği kayıttan değil, yalnız parola ve hedeften bulunur.
        found = discover(store, secret)
        if not found:
            raise ValueError('Hedefte bu parolayla açılan yedek takımı bulunamadı.')
        latest = snapshots(store, found)
        if not latest:
            raise ValueError('Bulunan takımda gece yedeği yok.')
        work_dir = Path(data_dir).resolve().parent / '.meczup-gece-gecici'
        work_dir.mkdir(exist_ok=True)
        with TemporaryDirectory(dir=work_dir) as temp:
            target = Path(temp) / 'geri-acma.zip'
            out = restore_archive(store, found, secret, latest[0], target)
            size = target.stat().st_size
            checked = backup_archive.inspect_archive(target)
        ok = bool(checked.get('valid'))
        line = (f"{latest[0]} yalnız parola ve hedefle bulundu, boş bir hedefe açıldı: veritabanı + {out['files']} eser dosyası, "
                f"{max(1, size // 1048576)} MB; özetler tuttu, mevcut veriye dokunulmadı.")
    except Exception as exc:
        ok, line = False, 'Geri açma denemesi başarısız: ' + (' '.join(str(exc).split())[:200] or type(exc).__name__)
    with database() as db:
        db.execute('UPDATE nightly_backup_restore_test SET at=?, ok=?, snapshot=?, line=? WHERE id=1',
                   (started, int(ok), state['last_snapshot'], line))
    return {'ok': ok, 'line': line}
