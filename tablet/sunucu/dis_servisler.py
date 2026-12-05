"""S30 — dış servis bağlantıları (5 Aralık 2026 sahip kararı: 1–6 eklenir, 7–8 gerekçeli elle, 9 sonraya).

Ayrıntılı tablo: ``docs/S30_DIS_SERVISLER.md``. Kurallar:
- K17: her bağlantı bir kez kurulur, kalıcıdır; belirteçler yalnız gizli kasada (``secret_store``).
- S2: gönderim/yayın her zaman sahibin onayıyla (Gmail gönderimi, Facebook/Threads aynı onayın uzantısı).
- 1–3 mevcut Google bağlantısına ek kapsamdır; eski bağlantıda iz yoksa "Google izinlerini genişlet" bir kez.
- Ağ çağrıları veritabanı işleminin dışında yapılır; burada yalnız saf yardımcılar ve kayıt işleri vardır.

Bölümler: ortak (izin denetimi, durum) · 1 Gmail taslak + onaylı gönderim.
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
}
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
    return {'google': google[0] if google else '', 'google_extend': bool(google) and any(
        r['state'] == 'izin' for r in rows), 'services': rows, 'gmail_drafts': drafts}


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


def gmail_push(database, folder, identity, *, call=http):
    """Gmail'de taslak oluşturur. Gönderim yok; sahip karttan "Gönder" der."""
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


def gmail_send(database, folder, identity, *, confirmed=False, call=http):
    """S2: gönderim her zaman sahibin açık onayıyla. Gmail'deki taslak olduğu gibi gönderilir."""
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


def gmail_discard(database, folder, identity, *, call=http):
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
