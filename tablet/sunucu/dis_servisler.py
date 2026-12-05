"""S30 — dış servis bağlantıları (5 Aralık 2026 sahip kararı: 1–6 eklenir, 7–8 gerekçeli elle, 9 sonraya).

Ayrıntılı tablo: ``docs/S30_DIS_SERVISLER.md``. Kurallar:
- K17: her bağlantı bir kez kurulur, kalıcıdır; belirteçler yalnız gizli kasada (``secret_store``).
- S2: gönderim/yayın her zaman sahibin onayıyla (Gmail gönderimi, Facebook/Threads aynı onayın uzantısı).
- 1–3 mevcut Google bağlantısına ek kapsamdır; eski bağlantıda iz yoksa "Google izinlerini genişlet" bir kez.
- Ağ çağrıları veritabanı işleminin dışında yapılır; burada yalnız saf yardımcılar ve kayıt işleri vardır.

Bölümler: ortak (izin denetimi, durum) · 1 Gmail taslak + onaylı gönderim · 2 Drive/Docs okuma ve içe alma · 3 Google Takvim.
"""
import base64
import json
import re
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
    'drive': (SCOPE + 'drive.readonly', "Drive/Docs'tan okuma ve içe alma"),
    'calendar': (SCOPE + 'calendar.app.created', 'Atölye\'nin "Meczup" takvimi (yayın ve teslim tarihleri)'),
    'calendar_read': (SCOPE + 'calendar.events.readonly', 'Takvimlerini okuma (özel gün ve gündem)'),
}
CALENDAR = 'https://www.googleapis.com/calendar/v3/'
CALENDAR_EVERY_MIN = 60
CALENDAR_STATES = ('Onaylandı', 'Planlandı', 'Onay bekliyor')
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
        raise ConnectionRequired('Kayıtlı istemci kimliği yok; hesabı tek tıkla OAuth formundan yeniden bağla.')
    data = {'provider': provider, 'client_id': sec['client_id'], 'client_secret': sec.get('client_secret', ''),
            'remember': True, 'is_primary': True}
    if redirect_uri:
        data['redirect_uri'] = redirect_uri
    return social_accounts.oauth_start_platform(data)


def status(db):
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
    calendar = {'id': _get_state(db, 'calendar_id'), 'last': _get_state(db, 'calendar_last'),
                'error': _get_state(db, 'calendar_error'), 'brief': calendar_brief(db)}
    return {'google': google[0] if google else '', 'google_extend': bool(google) and any(
        r['state'] == 'izin' for r in rows), 'services': rows, 'gmail_drafts': drafts, 'works': works,
            'calendar': calendar}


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


def gmail_push(database, folder, identity, *, call=None):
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
        if state == 'taslak':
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
