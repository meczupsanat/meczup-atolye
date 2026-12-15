"""S30 — dış servis bağlantıları (5 Aralık 2026 sahip kararı: 1–6 eklenir, 7–8 gerekçeli elle, 9 sonraya).

Ayrıntılı tablo: ``docs/S30_DIS_SERVISLER.md``. Kurallar:
- K17: her bağlantı bir kez kurulur, kalıcıdır; belirteçler yalnız gizli kasada (``secret_store``).
- S2: gönderim/yayın her zaman sahibin onayıyla (Gmail gönderimi, Facebook/Threads aynı onayın uzantısı).
- 1–3 mevcut Google bağlantısına ek kapsamdır; eski bağlantıda iz yoksa "Google izinlerini genişlet" bir kez.
- Ağ çağrıları veritabanı işleminin dışında yapılır; burada yalnız saf yardımcılar ve kayıt işleri vardır.

Bölümler: ortak (izin denetimi, durum) · 1 Gmail taslak + onaylı gönderim · 2 Drive/Docs okuma ve içe alma · 3 Google Takvim · 4 Facebook Sayfası (aynı kararla) · 5 Threads · 6 TCMB EVDS · 7 dağıtım paketi (yükleme elle).
"""
import base64
import json
import re
from pathlib import Path
from email.message import EmailMessage
from email.utils import parseaddr
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, build_opener

from oauth_refresh import ConnectionRequired, NoRedirect
import social_accounts
import workspace_tools as studio

GOOGLE = 'youtube'  # Google bağlantısı YouTube sağlayıcısının kaydında durur (tek onay ekranı)
SCOPE = 'https://www.googleapis.com/auth/'
NEEDS = {
    'gmail': (SCOPE + 'gmail.compose', 'Gmail taslak ve onaylı gönderim'),
    # M21-d: Google raporları bağlı hesaptan (yalnız okuma).
    'gmail_read': (SCOPE + 'gmail.readonly', 'Gmail gelen kutusunu okuma'),
    'search': (SCOPE + 'webmasters.readonly', 'Search Console raporları (yalnız okuma)'),
    'adsense': (SCOPE + 'adsense.readonly', 'AdSense raporları (yalnız okuma)'),
    'ads': (SCOPE + 'adwords', 'Google Ads raporları (yalnız okuma sorgusu)'),
    'drive': (SCOPE + 'drive.readonly', "Drive/Docs'tan okuma ve içe alma"),
    'calendar': (SCOPE + 'calendar.app.created', 'Atölye\'nin "Meczup" takvimi (yayın ve teslim tarihleri)'),
    'calendar_read': (SCOPE + 'calendar.events.readonly', 'Takvimlerini okuma (özel gün ve gündem)'),
}
CALENDAR = 'https://www.googleapis.com/calendar/v3/'
CALENDAR_EVERY_MIN = 60
CALENDAR_STATES = ('Onaylandı', 'Planlandı', 'Onay bekliyor')
GRAPH = 'https://graph.facebook.com/v24.0/'
GRAPH_VIDEO = 'https://graph-video.facebook.com/v24.0/'
PUBLISHED = ('Yayımlandı', 'Reels yayımlandı')
# Aynı kararla ikinci yer (S30-4/5): kaynak platform → hedef. Sahip kaynağı onayladığında hedef de onaylıdır.
MIRRORS = {'Instagram': 'facebook', 'X': 'threads'}
THREADS = 'https://graph.threads.net/v1.0/'
THREADS_LIMIT = 500
MIRROR_LABEL = {'facebook': 'Facebook Sayfası', 'threads': 'Threads'}
FB_MEDIA_LIMIT = 200 * 1024 * 1024
DRIVE = 'https://www.googleapis.com/drive/v3/files'
DOC_MIME = 'application/vnd.google-apps.document'
DOCX_MIME = 'application/vnd.openxmlformats-officedocument.wordprocessingml.document'
# İçe alınabilenler: Google Docs (DOCX olarak dışa aktarılır, şiir biçimi korunur), DOCX, PDF, düz metin/Markdown.
DRIVE_TYPES = {DOC_MIME: '.docx', DOCX_MIME: '.docx', 'application/pdf': '.pdf', 'text/plain': '.txt',
               'text/markdown': '.md'}
DRIVE_LIMIT = 16 * 1024 * 1024
GMAIL = 'https://gmail.googleapis.com/gmail/v1/users/me/'


class ServiceError(RuntimeError):
    pass


def initialize(db):
    db.executescript('''
      CREATE TABLE IF NOT EXISTS gmail_drafts(
        id TEXT PRIMARY KEY, draft_id TEXT NOT NULL DEFAULT '', thread TEXT NOT NULL DEFAULT '',
        to_addr TEXT NOT NULL, subject TEXT NOT NULL, body TEXT NOT NULL, room TEXT NOT NULL DEFAULT 'mail',
        work TEXT NOT NULL DEFAULT '', state TEXT NOT NULL, note TEXT NOT NULL DEFAULT '',
        created TEXT NOT NULL, updated TEXT NOT NULL);
      CREATE INDEX IF NOT EXISTS gmail_drafts_state ON gmail_drafts(state, created);
      CREATE TABLE IF NOT EXISTS service_state(key TEXT PRIMARY KEY, value TEXT NOT NULL);
      CREATE TABLE IF NOT EXISTS calendar_links(publication TEXT PRIMARY KEY, event TEXT NOT NULL,
        signature TEXT NOT NULL);
      CREATE TABLE IF NOT EXISTS meta_mirror(id TEXT PRIMARY KEY, publication TEXT NOT NULL, target TEXT NOT NULL,
        state TEXT NOT NULL, result TEXT NOT NULL DEFAULT '', created TEXT NOT NULL, updated TEXT NOT NULL,
        UNIQUE(publication, target));
      CREATE TABLE IF NOT EXISTS calendar_upcoming(id TEXT PRIMARY KEY, start TEXT NOT NULL, summary TEXT NOT NULL,
        all_day INTEGER NOT NULL);
    ''')


# ------------------------------------------------------------------ ortak

def http(method, url, token='', body=None, *, form=False, headers=None, raw=False, limit=8 * 1024 * 1024):
    data = None
    hdrs = {'User-Agent': 'MeczupAtolye/0.86', 'Accept': 'application/json', **(headers or {})}
    if token:
        hdrs['Authorization'] = 'Bearer ' + token
    if body is not None:
        if form:
            data = urlencode(body).encode()
            hdrs['Content-Type'] = 'application/x-www-form-urlencoded'
        elif isinstance(body, (bytes, bytearray)):
            data = bytes(body)
        else:
            data = json.dumps(body).encode()
            hdrs['Content-Type'] = 'application/json'
    try:
        with build_opener(NoRedirect()).open(Request(url, data=data, headers=hdrs, method=method), timeout=30) as r:
            payload = r.read(limit + 1)
    except HTTPError as exc:
        if exc.code in (401, 403):
            raise ConnectionRequired(f'Servis izni reddetti (HTTP {exc.code}). Bağlantıyı ya da izinleri yenile.') from None
        raise ServiceError(f'Servis HTTP {exc.code} döndü.') from None
    except OSError:
        raise ServiceError('Servise ulaşılamadı.') from None
    if len(payload) > limit:
        raise ServiceError('Servis yanıtı çok büyük.')
    if raw:
        return payload
    return json.loads(payload or b'{}')


def missing(db, need):
    """Gereken Google izni verilmiş mi? Eski bağlantıda (iz yok) eksik sayılır: genişletme bir kez istenir."""
    scope = NEEDS[need][0]
    return scope not in social_accounts.granted_scopes(db, GOOGLE)


def google_token(db, folder, need):
    if not db.execute("SELECT 1 FROM social_accounts WHERE provider=? AND connected=1", (GOOGLE,)).fetchone():
        raise ConnectionRequired('Google hesabı bağlı değil. Önce YouTube/Google hesabını bağla.')
    if missing(db, need):
        raise ConnectionRequired(f'Google izni eksik: {NEEDS[need][1]}. "Google izinlerini genişlet" ile bir kez onay ver.')
    token, _ = social_accounts.get_valid_token(db, folder, GOOGLE)
    return token


def extend_start(db, folder, provider, redirect_uri=''):
    """Kayıtlı istemci kimliğiyle aynı sağlayıcının izin ekranını yeniden açar (yeni kapsamlar bir kez onaylanır)."""
    import secret_store
    row = db.execute('SELECT account_id FROM social_accounts WHERE provider=? AND connected=1 '
                     'ORDER BY is_primary DESC, updated DESC LIMIT 1', (provider,)).fetchone()
    if not row:
        raise ConnectionRequired('Önce hesabı bağla; genişletme mevcut bağlantının üstüne kurulur.')
    sec = secret_store.get_secret(folder, social_accounts.SECRET_NAMESPACE,
                                  key=social_accounts._secret_key(provider, row[0])) or {}
    if not sec.get('client_id'):
        raise ConnectionRequired('Kayıtlı istemci kimliği yok; Dış servisler’de “Google’ı bağla” ile bir kez yeniden bağla.')
    data = {'provider': provider, 'client_id': sec['client_id'], 'client_secret': sec.get('client_secret', ''),
            'remember': True, 'is_primary': True}
    if redirect_uri:
        data['redirect_uri'] = redirect_uri
    return social_accounts.oauth_start_platform(data)


GOOGLE_CLIENT = 'google_oauth_client'  # L3: bir kez girilen istemci kimliği (kasada; yedeğe girmez)
NEED_CLIENT = ('Google’ı ilk kez bağlamak için Google Cloud’daki OAuth istemci kimliği bir kez gerekiyor; '
               'sonra “Google’ı bağla” tek dokunuş.')


def _remembered_client(db, folder):
    import secret_store
    saved = secret_store.get_secret(folder, GOOGLE_CLIENT) or {}
    if isinstance(saved, dict) and saved.get('client_id'):
        return saved
    for (account,) in db.execute('SELECT account_id FROM social_accounts WHERE provider=? ORDER BY updated DESC',
                                 (GOOGLE,)):
        sec = secret_store.get_secret(folder, social_accounts.SECRET_NAMESPACE,
                                      key=social_accounts._secret_key(GOOGLE, account)) or {}
        if sec.get('client_id'):
            return {'client_id': sec['client_id'], 'client_secret': sec.get('client_secret', '')}
    return {}


def google_connect(db, folder, client_id='', client_secret='', redirect_uri=''):
    """L3 (Ö40): Google için tek "Bağla". Bağlıysa izinleri genişletir; değilse hatırlanan istemciyle izin
    ekranını açar. İstemci hiç yoksa ``{'need_client': True}`` döner (bir kez sorulur, sonra hatırlanır).
    Tek onay ekranı: YouTube, Drive yedeği, Gmail, takvim ve okuma izinleri birlikte istenir."""
    import secret_store
    if db.execute('SELECT 1 FROM social_accounts WHERE provider=? AND connected=1', (GOOGLE,)).fetchone():
        try:
            return extend_start(db, folder, GOOGLE, redirect_uri)
        except ConnectionRequired:
            pass  # bağlı ama istemci kaydı yok: aşağıda hatırlanan istemciyle yeniden bağlanır
    client_id = str(client_id or '').strip()
    if client_id:
        if not re.fullmatch(r'[A-Za-z0-9._-]{8,200}', client_id):
            raise ValueError('OAuth istemci kimliği geçersiz görünüyor.')
        client = {'client_id': client_id, 'client_secret': str(client_secret or '').strip()[:300]}
        secret_store.put_secret(folder, GOOGLE_CLIENT, client)
    else:
        client = _remembered_client(db, folder)
    if not client.get('client_id'):
        return {'need_client': True, 'line': NEED_CLIENT}
    data = {'provider': GOOGLE, 'client_id': client['client_id'], 'client_secret': client.get('client_secret', ''),
            'remember': True, 'is_primary': True}
    if redirect_uri:
        data['redirect_uri'] = redirect_uri
    return social_accounts.oauth_start_platform(data)


def status(db, folder=None):
    google = db.execute("SELECT label FROM social_accounts WHERE provider=? AND connected=1 "
                        "ORDER BY is_primary DESC, updated DESC LIMIT 1", (GOOGLE,)).fetchone()
    granted = social_accounts.granted_scopes(db, GOOGLE)
    rows = []
    for key, (scope, label) in NEEDS.items():
        rows.append({'key': key, 'label': label, 'scope': scope.removeprefix(SCOPE),
                     'state': 'hazir' if google and scope in granted else ('izin' if google else 'bagli_degil')})
    drafts = [dict(r) for r in db.execute(
        "SELECT id,to_addr,subject,body,state,note,created,updated FROM gmail_drafts "
        "WHERE state IN ('taslak','hata') ORDER BY created DESC LIMIT 20")]
    works = [{'id': r[0], 'title': r[1]} for r in db.execute('SELECT id,title FROM works ORDER BY created DESC LIMIT 80')]
    mirrors = {t: {'label': MIRROR_LABEL[t], 'on': mirror_enabled(db, t), 'ready': _target_ready(db, t)}
               for t in MIRROR_LABEL}
    recent = [dict(r) for r in db.execute(
        "SELECT m.target,m.state,m.result,m.updated,p.title FROM meta_mirror m JOIN publication p ON p.id=m.publication "
        "ORDER BY m.updated DESC LIMIT 8")]
    evds = evds_config(folder) if folder else None
    evds_error = db.execute("SELECT value FROM finance_meta WHERE key='evds_error'").fetchone() if db.execute(
        "SELECT 1 FROM sqlite_master WHERE name='finance_meta'").fetchone() else None
    calendar = {'id': _get_state(db, 'calendar_id'), 'last': _get_state(db, 'calendar_last'),
                'error': _get_state(db, 'calendar_error'), 'brief': calendar_brief(db)}
    return {'google': google[0] if google else '', 'google_connect': not google, 'google_extend': bool(google) and any(
        r['state'] == 'izin' for r in rows), 'services': rows, 'gmail_drafts': drafts, 'works': works,
            'calendar': calendar, 'evds': {'connected': bool(evds), 'series': (evds or {}).get('series', ''),
                                           'error': evds_error[0] if evds_error else ''},
            'mirrors': mirrors, 'mirror_recent': recent,
            'meta_extend': bool(db.execute("SELECT 1 FROM social_accounts WHERE provider='instagram' AND connected=1")
                                .fetchone()) and 'pages_manage_posts' not in social_accounts.granted_scopes(db, 'instagram')}


# ------------------------------------------------------------------ 1 · Gmail taslak + onaylı gönderim

def _address(value):
    name, addr = parseaddr(str(value or ''))
    if not re.fullmatch(r'[^@\s<>,;]{1,64}@[A-Za-z0-9.-]{1,190}\.[A-Za-z]{2,24}', addr or ''):
        raise ValueError('Geçerli bir alıcı e-posta adresi gir.')
    return addr if not name else f'{name} <{addr}>'


def gmail_raw(to_addr, subject, body, in_reply_to=''):
    msg = EmailMessage()
    msg['To'] = to_addr
    msg['Subject'] = subject
    if in_reply_to:
        msg['In-Reply-To'] = in_reply_to
        msg['References'] = in_reply_to
    msg.set_content(body)
    return base64.urlsafe_b64encode(msg.as_bytes()).decode('ascii').rstrip('=')


def gmail_prepare(db, data):
    """Taslağı kayda geçirir (Gmail'e gönderim ayrı adımda, işlem dışında). Döner: kayıt kimliği."""
    to_addr = _address(data.get('to'))
    subject = studio.field(data, 'subject', 300)
    body = studio.field(data, 'body', 20000)
    thread = studio.field(data, 'thread', 64, False)
    if thread and not re.fullmatch(r'[A-Za-z0-9_-]{1,64}', thread):
        raise ValueError('Gmail ileti dizisi kimliği geçersiz.')
    room = studio.field(data, 'room', 30, False) or 'mail'
    identity = studio.identifier()
    now = studio.stamp()
    db.execute('INSERT INTO gmail_drafts VALUES(?,?,?,?,?,?,?,?,?,?,?,?)',
               (identity, '', thread, to_addr, subject, body, room, studio.field(data, 'work', 32, False),
                'yaziliyor', '', now, now))
    return identity


def gmail_push(database, folder, identity, *, call=None, quiet=False):
    """Gmail'de taslak oluşturur. Gönderim yok; sahip karttan "Gönder" der."""
    call = call or http
    with database() as db:
        row = db.execute('SELECT * FROM gmail_drafts WHERE id=?', (identity,)).fetchone()
        if not row or row['state'] != 'yaziliyor':
            raise ValueError('Yazılacak taslak bulunamadı.')
        token = google_token(db, folder, 'gmail')
    message = {'raw': gmail_raw(row['to_addr'], row['subject'], row['body'])}
    if row['thread']:
        message['threadId'] = row['thread']
    try:
        result = call('POST', GMAIL + 'drafts', token, {'message': message})
        state, draft, note = 'taslak', str(result.get('id') or ''), ''
    except (ServiceError, ConnectionRequired) as exc:
        state, draft, note = 'hata', '', str(exc)[:300]
    with database() as db:
        db.execute('UPDATE gmail_drafts SET state=?,draft_id=?,note=?,updated=? WHERE id=?',
                   (state, draft, note, studio.stamp(), identity))
        if state == 'taslak' and not quiet:  # GEL-026-D1: onaylı gönderimin taslağı ayrıca haber olmaz
            import chain_voice
            chain_voice.post(db, 'gmail-taslak:' + identity, chain_voice.line(
                row['room'], 'Gmail', f"“{row['subject'][:80]}” yanıt taslağı Gmail'de hazır ({row['to_addr']}). "
                'Göndermeden önce bakman gerek.'))
    return {'id': identity, 'state': state, 'note': note}


def gmail_send(database, folder, identity, *, confirmed=False, call=None):
    """S2: gönderim her zaman sahibin açık onayıyla. Gmail'deki taslak olduğu gibi gönderilir."""
    call = call or http
    if confirmed is not True:
        raise ValueError('E-posta göndermek için açık onay gerekli.')
    with database() as db:
        row = db.execute('SELECT * FROM gmail_drafts WHERE id=?', (identity,)).fetchone()
        if not row or row['state'] != 'taslak' or not row['draft_id']:
            raise ValueError('Gönderilecek Gmail taslağı bulunamadı.')
        token = google_token(db, folder, 'gmail')
        _audit(db, 'gmail_send', row['work'], f"Sahip onayladı · {row['to_addr']} · {row['subject'][:80]}")
    result = call('POST', GMAIL + 'drafts/send', token, {'id': row['draft_id']})
    with database() as db:
        db.execute("UPDATE gmail_drafts SET state='gonderildi',note=?,updated=? WHERE id=?",
                   ('Gmail ileti kimliği · ' + str(result.get('id') or '')[:64], studio.stamp(), identity))
    return {'id': identity, 'state': 'gonderildi'}


def gmail_discard(database, folder, identity, *, call=None):
    call = call or http
    with database() as db:
        row = db.execute('SELECT * FROM gmail_drafts WHERE id=?', (identity,)).fetchone()
        if not row or row['state'] not in ('taslak', 'hata', 'yaziliyor'):
            raise ValueError('Silinecek taslak bulunamadı.')
        token = google_token(db, folder, 'gmail') if row['draft_id'] else ''
    if row['draft_id']:
        try:
            call('DELETE', GMAIL + 'drafts/' + row['draft_id'], token, raw=True)
        except ServiceError:
            pass  # Gmail'de zaten silinmişse kayıt yine kapanır
    with database() as db:
        db.execute("UPDATE gmail_drafts SET state='silindi',updated=? WHERE id=?", (studio.stamp(), identity))
    return {'id': identity, 'state': 'silindi'}


def _audit(db, kind, work, detail):
    if db.execute("SELECT 1 FROM sqlite_master WHERE name='autonomy_audit_log'").fetchone():
        db.execute('INSERT INTO autonomy_audit_log VALUES(?,?,?,?,?,?,?)',
                   (studio.identifier(), kind, 3, 'owner_approved', work or '', detail[:400], studio.stamp()))


# ------------------------------------------------------------------ 2 · Drive/Docs okuma ve içe alma

def drive_search(database, folder, text='', *, call=None):
    """Ada göre arar (çöp kutusu hariç), yalnız içe alınabilen türler. Boş arama: son değişenler."""
    call = call or http
    text = str(text or '').strip()[:120]
    mimes = ' or '.join(f"mimeType='{m}'" for m in DRIVE_TYPES)
    q = f'trashed=false and ({mimes})'
    if text:
        q += " and name contains '" + text.replace('\\', '').replace("'", "\\'") + "'"
    with database() as db:
        token = google_token(db, folder, 'drive')
    params = urlencode({'q': q, 'pageSize': 25, 'orderBy': 'modifiedTime desc',
                        'fields': 'files(id,name,mimeType,modifiedTime,size)'})
    files = call('GET', DRIVE + '?' + params, token).get('files', [])
    return [{'id': f['id'], 'name': f.get('name', '')[:200], 'type': DRIVE_TYPES.get(f.get('mimeType'), ''),
             'modified': f.get('modifiedTime', ''), 'bytes': int(f.get('size') or 0)}
            for f in files if f.get('mimeType') in DRIVE_TYPES and re.fullmatch(r'[A-Za-z0-9_-]{8,128}', f.get('id', ''))]


def drive_import(database, folder, root, work, file_id, *, call=None):
    """Dosyayı indirir ve esere ekler (Yazı Atölyesi taslakları). Döner: kayıt + içe aktarmaya uygunluk."""
    call = call or http
    import project_center
    if not re.fullmatch(r'[A-Za-z0-9_-]{8,128}', str(file_id or '')):
        raise ValueError('Drive dosya kimliği geçersiz.')
    with database() as db:
        studio.work_row(db, work)
        token = google_token(db, folder, 'drive')
    meta = call('GET', f'{DRIVE}/{file_id}?' + urlencode({'fields': 'id,name,mimeType,size'}), token)
    mime = meta.get('mimeType')
    if mime not in DRIVE_TYPES:
        raise ValueError('Bu dosya türü içe alınamıyor (Docs, DOCX, PDF, metin).')
    if int(meta.get('size') or 0) > DRIVE_LIMIT:
        raise ValueError('Dosya 16 MB sınırını aşıyor.')
    if mime == DOC_MIME:
        content = call('GET', f'{DRIVE}/{file_id}/export?' + urlencode({'mimeType': DOCX_MIME}), token,
                       raw=True, limit=DRIVE_LIMIT)
    else:
        content = call('GET', f'{DRIVE}/{file_id}?alt=media', token, raw=True, limit=DRIVE_LIMIT)
    stem = re.sub(r'[\\/:*?"<>|\x00-\x1f]', ' ', str(meta.get('name') or 'Drive belgesi')).strip()[:100] or 'Drive belgesi'
    suffix = DRIVE_TYPES[mime]
    name = stem if stem.lower().endswith(suffix) else stem + suffix
    with database() as db:
        db.execute('BEGIN IMMEDIATE')
        saved = project_center.save_file(db, root, work, name, content, room='Redaktör', agent='Editör')
        has_text = bool(db.execute('SELECT 1 FROM document_versions WHERE work=?', (work,)).fetchone())
    return {**saved, 'work': work, 'title': stem.removesuffix(suffix)[:120] or 'Drive belgesi',
            'auto_import': not has_text}


# ------------------------------------------------------------------ 3 · Google Takvim

def _get_state(db, key, default=''):
    row = db.execute('SELECT value FROM service_state WHERE key=?', (key,)).fetchone()
    return row[0] if row else default


def _set_state(db, key, value):
    db.execute('INSERT INTO service_state VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value', (key, value))


def _calendar_wanted(db, now):
    """Planlı yayınlar (60 gün) → {yayın: (imza, etkinlik gövdesi)}."""
    from datetime import datetime, timedelta
    horizon = (now + timedelta(days=60)).isoformat()
    out = {}
    for r in db.execute("SELECT id,platform,title,due,status FROM publication WHERE status IN (?,?,?) AND due>? AND due<?",
                        (*CALENDAR_STATES, now.isoformat(), horizon)):
        start = datetime.fromisoformat(r['due'])
        body = {'summary': f"Yayın · {r['platform']} · {r['title']}"[:250],
                'description': f"Meczup Atölye yayın takvimi · durum: {r['status']}",
                'start': {'dateTime': start.isoformat()}, 'end': {'dateTime': (start + timedelta(minutes=15)).isoformat()}}
        out[r['id']] = (json.dumps(body, sort_keys=True, ensure_ascii=False), body)
    return out


def calendar_sync(database, folder, *, call=None, now=None, force=False):
    """Saatte bir (ya da elle): Atölye'nin "Meczup" takvimini kurar, planlı yayınları oraya yazar/günceller/siler,
    önümüzdeki 14 günün takvim etkinliklerini (okuma) Meczup'un günlük özeti için önbelleğe alır."""
    from datetime import datetime, timedelta, timezone
    call = call or http
    now = now or datetime.now(timezone.utc)
    with database() as db:
        if not force:
            last = _get_state(db, 'calendar_last')
            if last and datetime.fromisoformat(last) > now - timedelta(minutes=CALENDAR_EVERY_MIN):
                return None
        if missing(db, 'calendar') or missing(db, 'calendar_read'):
            return None
        token = google_token(db, folder, 'calendar')
        own = _get_state(db, 'calendar_id')
        wanted = _calendar_wanted(db, now)
        links = {r[0]: (r[1], r[2]) for r in db.execute('SELECT publication,event,signature FROM calendar_links')}
        _set_state(db, 'calendar_last', now.isoformat())
    if not own:
        own = str(call('POST', CALENDAR + 'calendars', token,
                       {'summary': 'Meczup', 'description': 'Meczup Atölye: yayın ve teslim tarihleri',
                        'timeZone': 'Europe/Istanbul'}).get('id') or '')
        if not own:
            raise ServiceError('Meczup takvimi oluşturulamadı.')
        with database() as db:
            _set_state(db, 'calendar_id', own)
    base = CALENDAR + 'calendars/' + own.replace('@', '%40') + '/events'
    written, removed = 0, 0
    for pub, (signature, body) in wanted.items():
        link = links.get(pub)
        if link and link[1] == signature:
            continue
        if link:
            event = call('PATCH', base + '/' + link[0], token, body)
        else:
            event = call('POST', base, token, body)
        with database() as db:
            db.execute('INSERT INTO calendar_links VALUES(?,?,?) ON CONFLICT(publication) DO UPDATE SET '
                       'event=excluded.event,signature=excluded.signature', (pub, str(event.get('id') or (link[0] if link else '')), signature))
        written += 1
    for pub, (event, _) in links.items():
        if pub in wanted:
            continue
        try:
            call('DELETE', base + '/' + event, token, raw=True)
        except ServiceError:
            pass
        with database() as db:
            db.execute('DELETE FROM calendar_links WHERE publication=?', (pub,))
        removed += 1
    params = urlencode({'timeMin': now.isoformat(), 'timeMax': (now + timedelta(days=14)).isoformat(),
                        'singleEvents': 'true', 'orderBy': 'startTime', 'maxResults': 20})
    items = call('GET', CALENDAR + 'calendars/primary/events?' + params, token).get('items', [])
    with database() as db:
        _set_state(db, 'calendar_error', '')
        db.execute('DELETE FROM calendar_upcoming')
        for item in items:
            start = item.get('start') or {}
            when = start.get('dateTime') or start.get('date') or ''
            if item.get('id') and when and item.get('status') != 'cancelled':
                db.execute('INSERT OR REPLACE INTO calendar_upcoming VALUES(?,?,?,?)',
                           (str(item['id'])[:200], when, str(item.get('summary') or '(başlıksız)')[:200],
                            int('date' in start and 'dateTime' not in start)))
    return {'written': written, 'removed': removed, 'upcoming': len(items), 'calendar': own}


def calendar_brief(db, now=None):
    """Meczup'un günlük özetine tek satır: takvimdeki bir sonraki etkinlik (0 token, önbellekten)."""
    from datetime import datetime, timezone
    if not db.execute("SELECT 1 FROM sqlite_master WHERE name='calendar_upcoming'").fetchone():
        return ''
    now = now or datetime.now(timezone.utc)
    rows = db.execute('SELECT start,summary FROM calendar_upcoming WHERE start>=? ORDER BY start LIMIT 3',
                      (now.date().isoformat(),)).fetchall()
    if not rows:
        return ''
    first = rows[0]
    more = f' (+{len(rows) - 1} etkinlik daha)' if len(rows) > 1 else ''
    return f"Takvimde: {first['summary']} · {first['start'][:16].replace('T', ' ')}{more}."


# ------------------------------------------------------------------ 4 · Facebook Sayfası (aynı kararla)

def mirror_enabled(db, target):
    """Varsayılan açık: bağlantıyı kurmak tercihin kendisidir; panelden kapatılabilir."""
    return _get_state(db, 'mirror_' + target, '1') == '1'


def set_mirror(db, target, on):
    if target not in MIRROR_LABEL:
        raise ValueError('Aynı kararla paylaşım hedefini seç.')
    _set_state(db, 'mirror_' + target, '1' if on else '0')
    return {'target': target, 'on': bool(on)}


def _target_ready(db, target):
    if target == 'facebook':
        row = db.execute("SELECT page_id FROM social_accounts WHERE provider='instagram' AND connected=1 "
                         "ORDER BY is_primary DESC, updated DESC LIMIT 1").fetchone()
        return bool(row and row[0]) and 'pages_manage_posts' in social_accounts.granted_scopes(db, 'instagram')
    return bool(db.execute("SELECT 1 FROM social_accounts WHERE provider='threads' AND connected=1").fetchone())


def on_published(db, publication):
    """Yayın sonuçlandığında (aynı işlemde): hedef açık ve bağlıysa ikinci yer kuyruğa girer. Ağ çağrısı yok."""
    row = db.execute('SELECT platform,status FROM publication WHERE id=?', (publication,)).fetchone()
    if not row or row['status'] not in PUBLISHED:
        return None
    target = MIRRORS.get(row['platform'])
    if not target or not mirror_enabled(db, target) or not _target_ready(db, target):
        return None
    now = studio.stamp()
    added = db.execute("INSERT OR IGNORE INTO meta_mirror VALUES(?,?,?,'bekliyor','',?,?)",
                       (studio.identifier(), publication, target, now, now)).rowcount
    return target if added else None


def _facebook_page(db, folder, call):
    row = db.execute("SELECT account_id,page_id FROM social_accounts WHERE provider='instagram' AND connected=1 "
                     "ORDER BY is_primary DESC, updated DESC LIMIT 1").fetchone()
    user_token, _ = social_accounts.get_valid_token(db, folder, 'instagram', row['account_id'])
    return row['page_id'], user_token


def _multipart(fields, file_field, name, content, mime):
    boundary = 'meczup' + studio.identifier()
    out = bytearray()
    for key, value in fields.items():
        out += f'--{boundary}\r\nContent-Disposition: form-data; name="{key}"\r\n\r\n{value}\r\n'.encode()
    out += (f'--{boundary}\r\nContent-Disposition: form-data; name="{file_field}"; filename="{name}"\r\n'
            f'Content-Type: {mime}\r\n\r\n').encode() + content + f'\r\n--{boundary}--\r\n'.encode()
    return bytes(out), 'multipart/form-data; boundary=' + boundary


def facebook_post(page, page_token, message, media=None, *, call=None):
    """Metin → /feed, görsel → /photos, video → /videos (çok parçalı tek yükleme, ≤ 200 MB)."""
    call = call or http
    if not media:
        return call('POST', GRAPH + page + '/feed', page_token, {'message': message}, form=True)
    name, content = media
    suffix = name.rsplit('.', 1)[-1].lower()
    if len(content) > FB_MEDIA_LIMIT:
        raise ServiceError('Medya 200 MB sınırını aşıyor.')
    if suffix in ('mp4', 'mov', 'webm'):
        body, ctype = _multipart({'description': message}, 'source', name, content, 'video/' + ('quicktime' if suffix == 'mov' else suffix))
        return call('POST', GRAPH_VIDEO + page + '/videos', page_token, body, headers={'Content-Type': ctype})
    if suffix in ('jpg', 'jpeg', 'png'):
        body, ctype = _multipart({'caption': message}, 'source', name, content, 'image/' + ('jpeg' if suffix == 'jpg' else suffix))
        return call('POST', GRAPH + page + '/photos', page_token, body, headers={'Content-Type': ctype})
    return call('POST', GRAPH + page + '/feed', page_token, {'message': message}, form=True)


def run_mirrors(database, folder, root, *, call=None, limit=2):
    """Yayın işçisinden: bekleyen ikinci yer paylaşımları (ağ çağrısı işlem dışında, kayıt başına bir deneme)."""
    call = call or http
    with database() as db:
        if not db.execute("SELECT 1 FROM sqlite_master WHERE name='meta_mirror'").fetchone():
            return []
        rows = [dict(r) for r in db.execute(
            "SELECT m.id,m.target,p.title,p.body,p.asset,p.platform,p.work FROM meta_mirror m "
            "JOIN publication p ON p.id=m.publication WHERE m.state='bekliyor' ORDER BY m.created LIMIT ?", (limit,))]
    done = []
    for row in rows:
        message = (row['body'] or row['title'] or '').strip()
        try:
            if row['target'] == 'facebook':
                with database() as db:
                    page, user_token = _facebook_page(db, folder, call)
                    media = None
                    if row['asset']:
                        asset = db.execute('SELECT name FROM assets WHERE id=?', (row['asset'],)).fetchone()
                        if asset:
                            media = (asset['name'], (root / row['asset']).read_bytes())
                page_token = str(call('GET', GRAPH + page + '?' + urlencode({'fields': 'access_token'}),
                                      user_token).get('access_token') or '')
                if not page_token:
                    raise ConnectionRequired('Facebook Sayfası belirteci alınamadı; Meta izinlerini genişlet.')
                result = facebook_post(page, page_token, message, media, call=call)
                state, note = 'tamam', 'Facebook gönderi kimliği · ' + str(result.get('post_id') or result.get('id') or '')[:80]
            else:
                with database() as db:
                    uid, token = threads_token(db, folder)
                result = threads_publish(uid, token, message, call=call)
                state, note = 'tamam', 'Threads gönderi kimliği · ' + str(result.get('id') or '')[:80]
        except (ServiceError, ConnectionRequired, ValueError, OSError) as exc:
            state, note = 'hata', str(exc)[:300]
        with database() as db:
            db.execute('UPDATE meta_mirror SET state=?,result=?,updated=? WHERE id=?',
                       (state, note, studio.stamp(), row['id']))
            if state == 'hata':
                import chain_voice
                chain_voice.post(db, 'mirror-hata:' + row['id'], chain_voice.line(
                    'social', row['title'][:60], f"{MIRROR_LABEL[row['target']]} paylaşımı gitmedi: {note}", ask=False))
        done.append({'id': row['id'], 'target': row['target'], 'state': state, 'note': note})
    return done


# ------------------------------------------------------------------ 5 · Threads (aynı kararla, metin)

def threads_token(db, folder):
    row = db.execute("SELECT account_id FROM social_accounts WHERE provider='threads' AND connected=1 "
                     "ORDER BY is_primary DESC, updated DESC LIMIT 1").fetchone()
    if not row:
        raise ConnectionRequired('Threads hesabı bağlı değil.')
    token, _ = social_accounts.get_valid_token(db, folder, 'threads', row[0])
    return row[0], token


def threads_publish(uid, token, text, *, call=None):
    """X'e onaylanan metin Threads'e: önce kapsayıcı, sonra yayın. 500 karakteri aşan metin kesilmez, gitmez."""
    call = call or http
    text = str(text or '').strip()
    if not text:
        raise ServiceError('Threads için metin boş.')
    if len(text) > THREADS_LIMIT:
        raise ServiceError(f"Metin {len(text)} karakter; Threads sınırı {THREADS_LIMIT}. Kesmedim, Threads'e gitmedi.")
    if not re.fullmatch(r'[0-9]{1,32}', str(uid)):
        raise ServiceError('Threads hesap kimliği geçersiz.')
    container = call('POST', THREADS + uid + '/threads', token, {'media_type': 'TEXT', 'text': text}, form=True)
    creation = str(container.get('id') or '')
    if not re.fullmatch(r'[0-9]{1,40}', creation):
        raise ServiceError('Threads kapsayıcısı oluşmadı.')
    return call('POST', THREADS + uid + '/threads_publish', token, {'creation_id': creation}, form=True)


# ------------------------------------------------------------------ 6 · TCMB EVDS (BIST 100)

def evds_config(folder):
    import secret_store
    saved = secret_store.get_secret(folder, 'evds')
    return saved if isinstance(saved, dict) and saved.get('key') else None


def evds_save(folder, data, *, fetch=None):
    """Anahtarı (ve isteğe bağlı seri kodunu) kasaya yazar ve bir kez dener; deneme başarısızsa yazmaz."""
    import finance_desk
    import secret_store
    from datetime import datetime, timezone
    key = studio.field(data, 'key', 80)
    if not re.fullmatch(r'[A-Za-z0-9]{6,80}', key):
        raise ValueError('EVDS API anahtarını EVDS → Profilim sayfasından olduğu gibi yapıştır.')
    series = studio.field(data, 'series', 40, False) or finance_desk.EVDS_DEFAULT_SERIES
    if not re.fullmatch(r'[A-Z0-9_]{1,12}(\.[A-Z0-9_]{1,16}){1,5}', series):
        raise ValueError('EVDS seri kodu biçimi: TP.MK.F.BILESIK gibi.')
    today = datetime.now(timezone.utc).date()
    try:
        raw = (fetch or finance_desk.http_get)(finance_desk.evds_url(series, today), headers={'key': key})
        points = finance_desk.parse_evds(raw, series)
    except Exception as exc:
        raise ServiceError(f'EVDS denemesi başarısız ({type(exc).__name__}); anahtarı ve seri kodunu denetle.') from None
    if not points:
        raise ServiceError(f'EVDS yanıt verdi ama {series} serisi boş; EVDS\'de BIST 100 kapanış serisinin kodunu gir.')
    secret_store.put_secret(folder, 'evds', {'key': key, 'series': series})
    last = max(points)
    return {'connected': True, 'series': series, 'points': len(points), 'last_day': last, 'last': points[last]}


def evds_forget(folder):
    import secret_store
    secret_store.remove_secret(folder, 'evds')
    return {'connected': False}


# ------------------------------------------------------------------ 7 · Dağıtım paketi (S30: gerekçeli elle)
# Spotify / Apple Music'e herkese açık yükleme API'si yok; yüklemeyi sahip dağıtımcıda yapar. Atölye paketi hazırlar.

AUDIO = ('.wav', '.flac', '.aiff', '.mp3', '.m4a', '.aac', '.ogg', '.opus')
LOSSLESS = ('.wav', '.flac', '.aiff')
IMAGES = ('.png', '.jpg', '.jpeg')


def _latest(db, work, suffixes, exclude=()):
    for row in db.execute('SELECT id,name,created FROM assets WHERE work=? ORDER BY created DESC, rowid DESC', (work,)):
        lowered = row['name'].lower()
        if lowered.endswith(suffixes) and not any(x in lowered for x in exclude):
            return dict(row)
    return None


def _to_wav(path, *, run=None):
    """FFmpeg'li cihazda (bilgisayar istasyonu, masaüstü) kayıpsız WAV 44,1 kHz / 16 bit; yoksa None."""
    import shutil
    import subprocess
    import tempfile
    if not shutil.which('ffmpeg'):
        return None
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / 'ses.wav'
        (run or subprocess.run)(['ffmpeg', '-v', 'error', '-y', '-i', str(path), '-ar', '44100', '-sample_fmt', 's16',
                                 str(out)], check=True, capture_output=True, timeout=300)
        return out.read_bytes()


def distribution_package(database, root, work, *, now=None):
    """Müzisyen odasının çıktısı: ses (WAV tercih), kapak, künye (JSON + metin), söz → eserde tek ZIP.
    Eksikler pakette ve sonuçta açıkça yazılır; hiçbir şey yüklenmez."""
    import io
    import zipfile
    from datetime import datetime, timezone
    import project_center
    now = now or datetime.now(timezone.utc)
    with database() as db:
        row = studio.work_row(db, work)
        audio = _latest(db, work, AUDIO, exclude=('dağıtım paketi',))
        cover = _latest(db, work, IMAGES)
        text = db.execute('SELECT body FROM document_versions WHERE work=? ORDER BY version DESC LIMIT 1', (work,)).fetchone()
        lyric_file = _latest(db, work, ('.txt', '.md'))
        ai = bool(db.execute("SELECT 1 FROM sqlite_master WHERE name='suno_jobs'").fetchone() and db.execute(
            "SELECT 1 FROM suno_jobs WHERE work=? AND state IN ('secim','tamam')", (work,)).fetchone())
    if not audio:
        raise ValueError('Eserde ses dosyası yok; önce müziği üret ya da yükle.')
    title = row['title']
    notes, files = [], {}
    audio_path = root / audio['id']
    suffix = Path(audio['name']).suffix.lower()
    if suffix in LOSSLESS:
        files['01-ses' + suffix] = audio_path.read_bytes()
    else:
        try:
            wav = _to_wav(audio_path)
        except Exception:
            wav = None
        if wav:
            files['01-ses.wav'] = wav
            notes.append(f"Ses {suffix} kaynaktan WAV 44,1 kHz / 16 bit'e çevrildi (kayıplı kaynaktan; kalite artmaz).")
        else:
            files['01-ses' + suffix] = audio_path.read_bytes()
            notes.append(f'WAV yok: ses {suffix}. Dağıtımcılar WAV/FLAC ister — bilgisayar açıkken paketi yeniden hazırla '
                         '(FFmpeg ile WAV) ya da Suno\'dan WAV indir.')
    if cover:
        data = (root / cover['id']).read_bytes()
        files['02-kapak' + Path(cover['name']).suffix.lower()] = data
        try:
            from PIL import Image
            with Image.open(io.BytesIO(data)) as img:
                w, h = img.size
            if w != h or w < 3000:
                notes.append(f'Kapak {w}×{h}: dağıtımcılar kare ve en az 3000×3000 ister.')
        except Exception:
            notes.append('Kapak ölçüsü okunamadı; kare ve en az 3000×3000 olmalı.')
    else:
        notes.append('Kapak yok: kare, en az 3000×3000 bir görsel ekle.')
    lyrics = ''
    if text and text[0].strip():
        lyrics = text[0]
    elif lyric_file:
        lyrics = (root / lyric_file['id']).read_bytes().decode('utf-8', errors='replace')
    if lyrics:
        files['03-soz.txt'] = lyrics.encode('utf-8')
    else:
        notes.append('Söz yok (enstrümantalse sorun değil).')
    meta = {'baslik': title, 'sanatci': 'Meczup', 'dil': 'tr', 'tur': row['kind'], 'soz_yazari': 'Meczup',
            'besteci': 'Meczup' + (' (Suno ile yapay zekâ destekli üretim)' if ai else ''),
            'yapay_zeka': ai, 'acik_icerik': False, 'isrc': '', 'upc': '', 'yayin_tarihi': '',
            'hazirlandi': now.isoformat(), 'dosyalar': sorted(files), 'eksikler': notes,
            'not': 'ISRC/UPC dağıtımcı verir. Yükleme sende: Spotify/Apple Music için herkese açık yükleme API\'si yok.'}
    files['00-kunye.json'] = json.dumps(meta, ensure_ascii=False, indent=2).encode('utf-8')
    files['00-kunye.txt'] = '\n'.join([f'Başlık: {title}', 'Sanatçı: Meczup', f"Besteci: {meta['besteci']}",
                                       'Söz yazarı: Meczup', 'Dil: Türkçe',
                                       f"Yapay zekâ beyanı: {'evet (Suno)' if ai else 'hayır'}", '', 'Eksikler:',
                                       *(['- ' + n for n in notes] or ['- yok'])]).encode('utf-8')
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, 'w', zipfile.ZIP_DEFLATED) as zf:
        for name in sorted(files):
            zf.writestr(name, files[name])
    name = f'{title[:80]} · dağıtım paketi.zip'
    with database() as db:
        db.execute('BEGIN IMMEDIATE')
        saved = project_center.save_file(db, root, work, name, buffer.getvalue(), room='Müzisyen', agent='Müzisyen')
        import chain_voice
        chain_voice.post(db, 'dagitim:' + saved['asset'], chain_voice.line(
            'Müzisyen', title, 'dağıtım paketi hazır (ses, kapak, künye, söz)'
            + (f' · {len(notes)} eksik' if notes else '') + '. Yükleme sende.', ask=False))
    return {**saved, 'files': sorted(files), 'missing': notes, 'ai': ai}
