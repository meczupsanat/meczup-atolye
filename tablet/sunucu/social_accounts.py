"""GEL-025 (K10 + K17): Persistent multi-account social & platform connections.

Supports multiple accounts per platform (e.g. primary Meczup account + future
per-room accounts like Music or Finance) stored in SQLite metadata while ALL
tokens/secrets live exclusively in `secret_store` (AndroidKeyStore / AES-256-GCM
encrypted local vault) — never in SQLite, backups, or GitHub.

Also provides:
- 1-click browser OAuth2 PKCE flow for YouTube, X, Instagram (Meta), and TikTok
  using the shared `/oauth/callback` endpoint.
- Automatic token renewal (`refresh_token` for YouTube/X/TikTok, `fb_exchange_token`
  extension for Meta/Instagram long-lived tokens) so connections stay alive
  until the owner explicitly changes or disconnects them.
- Default `remember=True` across all platforms (K17).
"""
from base64 import b64encode, urlsafe_b64encode
from datetime import datetime, timedelta, timezone
import hashlib
import html
import json
import re
import secrets
import threading
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, build_opener

from oauth_refresh import ConnectionRequired, NoRedirect, RefreshGrant
import secret_store
import workspace_tools as studio

SECRET_NAMESPACE = 'social_accounts_v1'
LOCK = threading.RLock()
OAUTH_PENDING = {}

OAUTH_PROVIDERS = {
    'youtube': {
        'platform': 'YouTube',
        'mode': 'youtube_private',
        'auth_url': 'https://accounts.google.com/o/oauth2/v2/auth',
        'token_url': 'https://oauth2.googleapis.com/token',
        'scopes': (
            'https://www.googleapis.com/auth/youtube.upload '
            'https://www.googleapis.com/auth/youtube.force-ssl '
            'https://www.googleapis.com/auth/yt-analytics.readonly '
            'https://www.googleapis.com/auth/gmail.readonly '
            # S7: gece yedeği — yalnız Atölye'nin oluşturduğu Drive klasörü ve dosyaları.
            'https://www.googleapis.com/auth/drive.file '
            # S30 (5 Aralık 2026 kararı, 1–3): Gmail taslak + onaylı gönderim, Drive/Docs yalnız okuma,
            # Atölye'nin kendi "Meczup" takvimi + takvimleri yalnız okuma. En dar kapsamlar.
            'https://www.googleapis.com/auth/gmail.compose '
            'https://www.googleapis.com/auth/drive.readonly '
            'https://www.googleapis.com/auth/calendar.app.created '
            'https://www.googleapis.com/auth/calendar.events.readonly '
            # M21-d: Google raporları bağlı hesaptan (Search Console, AdSense yalnız okuma; Ads API kapsamı tektir).
            'https://www.googleapis.com/auth/webmasters.readonly '
            'https://www.googleapis.com/auth/adsense.readonly '
            'https://www.googleapis.com/auth/adwords'
        ),
        'extra_auth': {'access_type': 'offline', 'prompt': 'consent', 'include_granted_scopes': 'true'},
    },
    'x': {
        'platform': 'X',
        'mode': 'live',
        'auth_url': 'https://x.com/i/oauth2/authorize',
        'token_url': 'https://api.x.com/2/oauth2/token',
        'scopes': 'tweet.read tweet.write users.read offline.access media.write',
        'extra_auth': {},
    },
    'instagram': {
        'platform': 'Instagram',
        'mode': 'instagram_reel',
        'auth_url': 'https://www.facebook.com/v24.0/dialog/oauth',
        'token_url': 'https://graph.facebook.com/v24.0/oauth/access_token',
        # S30-4: pages_manage_posts — Facebook Sayfası'na aynı kararla gönderi (aynı Meta bağlantısı).
        'scopes': ('instagram_basic,instagram_content_publish,instagram_manage_comments,pages_show_list,'
                   'pages_read_engagement,pages_manage_posts,'
                   # 23 (açık not 97): işletme portföyündeki Sayfa bu izin olmadan me/accounts'ta görünmez.
                   'business_management,'
                   # M21-c: Reels izlenme/paylaşım/kaydetme ölçümü (yalnız okuma).
                   'instagram_manage_insights'),
        'extra_auth': {},
    },
    # S30-5: Threads aynı Meta uygulamasının Threads kullanım alanı; yetki ayrı akışla (threads.net) verilir.
    'threads': {
        'platform': 'Threads',
        'mode': 'threads_text',
        'auth_url': 'https://threads.net/oauth/authorize',
        'token_url': 'https://graph.threads.net/oauth/access_token',
        # L21 (Ö43): yorumları okuma ve yanıtlama izni.
        'scopes': 'threads_basic,threads_content_publish,threads_read_replies,threads_manage_replies',
        'extra_auth': {},
    },
    'tiktok': {
        'platform': 'TikTok',
        'mode': 'tiktok_draft',
        'auth_url': 'https://www.tiktok.com/v2/auth/authorize/',
        'token_url': 'https://open.tiktokapis.com/v2/oauth/token/',
        # M21-c: video.list — paylaşılan videonun izlenme/beğeni/yorum/paylaşım ölçümü (yalnız okuma).
        'scopes': 'user.info.basic,video.upload,video.list',
        'extra_auth': {},
    },
}

PROVIDER_BY_PLATFORM = {
    'YouTube': 'youtube',
    'X': 'x',
    'Instagram': 'instagram',
    'TikTok': 'tiktok',
    'Threads': 'threads',
}

PROVIDER_BY_MODE = {
    'youtube_private': 'youtube',
    'live': 'x',
    'instagram_reel': 'instagram',
    'tiktok_draft': 'tiktok',
    'threads_text': 'threads',
}


def initialize(db):
    db.executescript('''
      CREATE TABLE IF NOT EXISTS social_accounts(
        id TEXT PRIMARY KEY,
        provider TEXT NOT NULL,
        platform TEXT NOT NULL,
        mode TEXT NOT NULL,
        account_id TEXT NOT NULL,
        label TEXT NOT NULL,
        handle TEXT NOT NULL DEFAULT '',
        page_id TEXT NOT NULL DEFAULT '',
        room TEXT NOT NULL DEFAULT '',
        is_primary INTEGER NOT NULL DEFAULT 0,
        connected INTEGER NOT NULL DEFAULT 1,
        remembered INTEGER NOT NULL DEFAULT 1,
        has_refresh INTEGER NOT NULL DEFAULT 0,
        token_expires_at TEXT NOT NULL DEFAULT '',
        last_refreshed TEXT NOT NULL DEFAULT '',
        last_error TEXT NOT NULL DEFAULT '',
        created TEXT NOT NULL,
        updated TEXT NOT NULL,
        UNIQUE(provider, account_id)
      );
      CREATE INDEX IF NOT EXISTS social_accounts_provider ON social_accounts(provider, is_primary DESC, updated DESC);
    ''')
    if 'scopes' not in {r[1] for r in db.execute('PRAGMA table_info(social_accounts)')}:
        # S30: sağlayıcının gerçekten verdiği izinler (eksik izin "bir kez genişlet" ile istenir).
        db.execute("ALTER TABLE social_accounts ADD COLUMN scopes TEXT NOT NULL DEFAULT ''")


def granted_scopes(db, provider):
    """Ana hesabın verilmiş izinleri (boşluk/virgülle ayrık). İz yoksa (eski bağlantı) boş küme."""
    row = db.execute('SELECT scopes FROM social_accounts WHERE provider=? AND connected=1 '
                     'ORDER BY is_primary DESC, updated DESC LIMIT 1', (provider,)).fetchone()
    return set(re.split(r'[\s,]+', row[0].strip())) - {''} if row and row[0] else set()


def _pkce_challenge(verifier):
    digest = hashlib.sha256(verifier.encode('ascii')).digest()
    return urlsafe_b64encode(digest).decode('ascii').rstrip('=')


def _http_post_form(url, fields, headers=None):
    hdrs = {'Content-Type': 'application/x-www-form-urlencoded', 'User-Agent': 'MeczupAtolye/0.85', **(headers or {})}
    req = Request(url, data=urlencode(fields).encode('utf-8'), headers=hdrs, method='POST')
    with build_opener(NoRedirect()).open(req, timeout=25) as resp:
        return json.loads(resp.read(1024 * 1024).decode('utf-8'))


def _http_get_json(url, token='', params=None):
    full = url + (('?' + urlencode(params)) if params else '')
    hdrs = {'User-Agent': 'MeczupAtolye/0.85', 'Accept': 'application/json'}
    if token:
        hdrs['Authorization'] = 'Bearer ' + token
    req = Request(full, headers=hdrs, method='GET')
    with build_opener(NoRedirect()).open(req, timeout=25) as resp:
        return json.loads(resp.read(1024 * 1024).decode('utf-8'))


def _secret_key(provider, account_id):
    return f'{provider}:{account_id}'


def save_account(db, data_dir, *, provider, account_id, label, handle='', page_id='',
                 room='', is_primary=None, access_token='', refresh_token='',
                 client_id='', client_secret='', expires_in=0, remember=True, scopes=''):
    """Upsert a multi-account record + encrypted vault secret (default remember=True)."""
    if provider not in OAUTH_PROVIDERS:
        raise ValueError('Desteklenmeyen sosyal medya sağlayıcısı.')
    meta = OAUTH_PROVIDERS[provider]
    acc_id = str(account_id or '').strip()[:120]
    lbl = str(label or '').strip()[:160]
    if not acc_id or not lbl:
        raise ValueError('Hesap kimliği ve adı gerekli.')
    room_val = str(room or '').strip()[:40]
    if room_val and room_val not in studio.ROOMS:
        raise ValueError('Hesaba bağlanacak oda geçerli değil.')

    now_dt = datetime.now(timezone.utc)
    now_iso = now_dt.isoformat()
    exp_iso = ''
    if isinstance(expires_in, (int, float)) and expires_in > 0:
        exp_iso = (now_dt + timedelta(seconds=int(expires_in))).isoformat()

    with LOCK:
        existing = db.execute(
            'SELECT * FROM social_accounts WHERE provider=? AND account_id=?',
            (provider, acc_id),
        ).fetchone()
        if is_primary is None:
            has_any = db.execute(
                'SELECT 1 FROM social_accounts WHERE provider=? AND is_primary=1', (provider,)
            ).fetchone()
            primary_flag = 1 if (not has_any or (existing and existing['is_primary'])) else 0
        else:
            primary_flag = 1 if is_primary else 0
            if primary_flag:
                db.execute('UPDATE social_accounts SET is_primary=0 WHERE provider=?', (provider,))

        has_refresh = 1 if (refresh_token or (provider == 'instagram' and client_id and client_secret and access_token)) else 0
        if existing:
            rec_id = existing['id']
            db.execute(
                '''UPDATE social_accounts
                   SET label=?,handle=?,page_id=?,room=?,is_primary=?,connected=1,remembered=?,
                       has_refresh=?,token_expires_at=?,last_refreshed=?,last_error='',updated=?
                   WHERE id=?''',
                (lbl, str(handle or '')[:120], str(page_id or '')[:64], room_val, primary_flag,
                 1 if remember else 0, has_refresh, exp_iso, now_iso, now_iso, rec_id),
            )
            if scopes:
                db.execute('UPDATE social_accounts SET scopes=? WHERE id=?', (str(scopes)[:2000], rec_id))
        else:
            rec_id = studio.identifier()
            db.execute(
                '''INSERT INTO social_accounts(id,provider,platform,mode,account_id,label,handle,page_id,room,
                   is_primary,connected,remembered,has_refresh,token_expires_at,last_refreshed,last_error,
                   created,updated,scopes) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)''',
                (rec_id, provider, meta['platform'], meta['mode'], acc_id, lbl,
                 str(handle or '')[:120], str(page_id or '')[:64], room_val, primary_flag,
                 1, 1 if remember else 0, has_refresh, exp_iso, now_iso, '', now_iso, now_iso,
                 str(scopes or '')[:2000]),
            )

        if data_dir is not None:
            skey = _secret_key(provider, acc_id)
            if remember and (access_token or refresh_token):
                prev = secret_store.get_secret(data_dir, SECRET_NAMESPACE, key=skey) or {}
                secret_store.put_secret(
                    data_dir, SECRET_NAMESPACE,
                    {
                        'access_token': access_token or prev.get('access_token', ''),
                        'refresh_token': refresh_token or prev.get('refresh_token', ''),
                        'client_id': client_id or prev.get('client_id', ''),
                        'client_secret': client_secret or prev.get('client_secret', ''),
                        'page_id': page_id or prev.get('page_id', ''),
                        'expires_at': exp_iso or prev.get('expires_at', ''),
                    },
                    key=skey,
                )
            elif not remember:
                secret_store.remove_secret(data_dir, SECRET_NAMESPACE, key=skey)

        row = dict(db.execute('SELECT * FROM social_accounts WHERE id=?', (rec_id,)).fetchone())
        return row


def remove_account(db, data_dir, *, record_id='', provider='', account_id=''):
    with LOCK:
        if record_id:
            row = db.execute('SELECT * FROM social_accounts WHERE id=?', (record_id,)).fetchone()
        else:
            row = db.execute(
                'SELECT * FROM social_accounts WHERE provider=? AND account_id=?',
                (provider, account_id),
            ).fetchone()
        if not row:
            return {'removed': False}
        db.execute('DELETE FROM social_accounts WHERE id=?', (row['id'],))
        if data_dir is not None:
            secret_store.remove_secret(data_dir, SECRET_NAMESPACE, key=_secret_key(row['provider'], row['account_id']))
        # Promote another account of same provider to primary if needed
        if row['is_primary']:
            nxt = db.execute(
                'SELECT id FROM social_accounts WHERE provider=? ORDER BY updated DESC LIMIT 1',
                (row['provider'],),
            ).fetchone()
            if nxt:
                db.execute('UPDATE social_accounts SET is_primary=1 WHERE id=?', (nxt['id'],))
        return {'removed': True, 'id': row['id'], 'provider': row['provider'], 'account_id': row['account_id']}


def update_account_binding(db, record_id, *, room=None, is_primary=None, label=None):
    row = db.execute('SELECT * FROM social_accounts WHERE id=?', (record_id,)).fetchone()
    if not row:
        raise ValueError('Sosyal medya hesabı bulunamadı.')
    new_room = row['room'] if room is None else str(room).strip()[:40]
    if new_room and new_room not in studio.ROOMS:
        raise ValueError('Geçerli bir oda seç.')
    new_label = row['label'] if label is None else (str(label).strip()[:160] or row['label'])
    new_primary = row['is_primary'] if is_primary is None else (1 if is_primary else 0)
    if new_primary:
        db.execute('UPDATE social_accounts SET is_primary=0 WHERE provider=?', (row['provider'],))
    db.execute(
        'UPDATE social_accounts SET room=?,label=?,is_primary=?,updated=? WHERE id=?',
        (new_room, new_label, new_primary, studio.stamp(), record_id),
    )
    return dict(db.execute('SELECT * FROM social_accounts WHERE id=?', (record_id,)).fetchone())


def listing(db, data_dir=None, *, provider='', room=''):
    clauses, args = [], []
    if provider:
        clauses.append('provider=?')
        args.append(provider)
    if room:
        clauses.append('room=?')
        args.append(room)
    where = (' WHERE ' + ' AND '.join(clauses)) if clauses else ''
    rows = [dict(r) for r in db.execute(
        f'SELECT * FROM social_accounts{where} ORDER BY provider, is_primary DESC, updated DESC', args
    )]
    saved = secret_store.get_secret(data_dir, SECRET_NAMESPACE) if data_dir else {}
    saved = saved if isinstance(saved, dict) else {}
    for r in rows:
        skey = _secret_key(r['provider'], r['account_id'])
        sec = saved.get(skey) if isinstance(saved.get(skey), dict) else {}
        r['has_token'] = bool(sec.get('access_token') or sec.get('refresh_token'))
        r['room_label'] = r['room'] or 'Ana Meczup Hesabı'
    return rows


def resolve_account_for_room(db, provider, room=''):
    """Pick a room-dedicated account if present, else fall back to primary Meczup account."""
    if room:
        exact = db.execute(
            'SELECT * FROM social_accounts WHERE provider=? AND room=? AND connected=1 ORDER BY updated DESC LIMIT 1',
            (provider, room),
        ).fetchone()
        if exact:
            return dict(exact)
    primary = db.execute(
        'SELECT * FROM social_accounts WHERE provider=? AND connected=1 ORDER BY is_primary DESC, updated DESC LIMIT 1',
        (provider,),
    ).fetchone()
    return dict(primary) if primary else None


def _gecti(stamp, **ago):
    try:
        return datetime.now(timezone.utc) - datetime.fromisoformat(str(stamp)) >= timedelta(**ago)
    except (TypeError, ValueError):
        return True


def get_valid_token(db, data_dir, provider, account_id='', *, requester=None):
    """Return a valid access token for (provider, account_id), auto-refreshing if expired."""
    row = (
        db.execute('SELECT * FROM social_accounts WHERE provider=? AND account_id=?', (provider, account_id)).fetchone()
        if account_id
        else db.execute('SELECT * FROM social_accounts WHERE provider=? ORDER BY is_primary DESC, updated DESC LIMIT 1', (provider,)).fetchone()
    )
    if not row:
        raise ConnectionRequired(f'{provider} için bağlı hesap bulunamadı.')
    skey = _secret_key(row['provider'], row['account_id'])
    sec = secret_store.get_secret(data_dir, SECRET_NAMESPACE, key=skey) if data_dir else None
    if not isinstance(sec, dict):
        raise ConnectionRequired(f"{row['label']} hesabı için kayıtlı belirteç bulunamadı. Hesabı yeniden bağla.")

    token = str(sec.get('access_token') or '').strip()
    refresh = str(sec.get('refresh_token') or '').strip()
    client_id = str(sec.get('client_id') or '').strip()
    client_secret = str(sec.get('client_secret') or '').strip()
    exp_str = str(sec.get('expires_at') or row['token_expires_at'] or '').strip()

    needs_refresh = not token
    if exp_str and not needs_refresh:
        try:
            exp_dt = datetime.fromisoformat(exp_str)
            margin = timedelta(days=10) if provider in ('instagram', 'threads') else timedelta(minutes=5)
            if datetime.now(timezone.utc) + margin >= exp_dt:
                needs_refresh = True
        except ValueError:
            pass
    if provider == 'threads' and token:
        # Elle eklenen belirtecin süresi yazılı değildir; "dolmamış" sayılırsa altmış gün sonra sessizce ölür. Meta yirmi dört
        # saatten genç belirteci yenilemez. Başarısız deneme altı saat yinelenmez (belirteç o arada geçerlidir).
        if not exp_str:
            needs_refresh = _gecti(row['last_refreshed'], hours=24)
        needs_refresh = needs_refresh and (not row['last_error'] or _gecti(row['updated'], hours=6))

    if needs_refresh and provider == 'threads' and token:
        # Threads uzun ömürlü belirteci (60 gün) süresi dolmadan kendini yeniler; istemci sırrı gerekmez.
        url = 'https://graph.threads.net/refresh_access_token'
        form = {'grant_type': 'th_refresh_token', 'access_token': token}
        try:
            res = requester(url, form, {}) if requester is not None else _http_get_json(url, params=form)
            fresh = str((res or {}).get('access_token') or '').strip()
            if fresh:
                save_account(db, data_dir, provider='threads', account_id=row['account_id'], label=row['label'],
                             handle=row['handle'], room=row['room'], is_primary=bool(row['is_primary']),
                             access_token=fresh, client_id=client_id, client_secret=client_secret,
                             expires_in=int((res or {}).get('expires_in') or 60 * 86400), remember=True)
                return fresh, dict(row)
        except Exception as exc:
            db.execute('UPDATE social_accounts SET last_error=?,updated=? WHERE id=?',
                       (str(exc)[:300], studio.stamp(), row['id']))
        return token, dict(row)
    if needs_refresh:
        if provider == 'instagram' and token and client_id and client_secret:
            # Meta long-lived token exchange (extends 60 days without user interaction)
            form = {
                'grant_type': 'fb_exchange_token',
                'client_id': client_id,
                'client_secret': client_secret,
                'fb_exchange_token': token,
            }
            try:
                res = (requester or _http_post_form)(OAUTH_PROVIDERS['instagram']['token_url'], form)
                fresh = str((res or {}).get('access_token') or '').strip()
                if fresh:
                    exp_sec = int((res or {}).get('expires_in') or (60 * 86400))
                    save_account(
                        db, data_dir, provider='instagram', account_id=row['account_id'],
                        label=row['label'], handle=row['handle'], page_id=row['page_id'],
                        room=row['room'], is_primary=bool(row['is_primary']),
                        access_token=fresh, client_id=client_id, client_secret=client_secret,
                        expires_in=exp_sec, remember=True,
                    )
                    return fresh, dict(row)
            except Exception as exc:
                db.execute('UPDATE social_accounts SET last_error=?,updated=? WHERE id=?',
                           (str(exc)[:300], studio.stamp(), row['id']))
                if token:
                    return token, dict(row)
                raise ConnectionRequired('Instagram belirteci yenilenemedi; hesabı yeniden bağla.') from None
        elif refresh and client_id and provider in ('youtube', 'x', 'tiktok'):
            cfg = OAUTH_PROVIDERS[provider]
            form = {
                'grant_type': 'refresh_token',
                'refresh_token': refresh,
                'client_key' if provider == 'tiktok' else 'client_id': client_id,
            }
            headers = {}
            if client_secret:
                if provider == 'x':
                    headers['Authorization'] = 'Basic ' + b64encode(f'{client_id}:{client_secret}'.encode()).decode('ascii')
                    form.pop('client_id', None)
                else:
                    form['client_secret'] = client_secret
            try:
                if requester is not None:
                    res = requester(cfg['token_url'], form, headers)
                else:
                    res = _http_post_form(cfg['token_url'], form, headers=headers)
                fresh = str((res or {}).get('access_token') or '').strip()
                new_refresh = str((res or {}).get('refresh_token') or '').strip() or refresh
                exp_sec = int((res or {}).get('expires_in') or 3500)
                if not fresh:
                    raise ValueError('Yeni erişim belirteci alınamadı.')
                save_account(
                    db, data_dir, provider=provider, account_id=row['account_id'],
                    label=row['label'], handle=row['handle'], page_id=row['page_id'],
                    room=row['room'], is_primary=bool(row['is_primary']),
                    access_token=fresh, refresh_token=new_refresh,
                    client_id=client_id, client_secret=client_secret,
                    expires_in=exp_sec, remember=True, scopes=str((res or {}).get('scope') or ''),
                )
                return fresh, dict(row)
            except Exception as exc:
                db.execute('UPDATE social_accounts SET last_error=?,updated=? WHERE id=?',
                           (str(exc)[:300], studio.stamp(), row['id']))
                gone = ConnectionRequired(f"{row['label']} oturumu yenilenemedi. Hesabı yeniden bağla.")
                # Sağlayıcı reddetmediyse (ağ yok, 5xx) oturum ölmüş sayılmaz; çağıran bekleyip yeniden dener.
                gone.gecici = isinstance(exc, OSError) and not (isinstance(exc, HTTPError) and exc.code < 500)
                raise gone from None

    if not token:
        raise ConnectionRequired(f"{row['label']} oturumu eksik. Hesabı yeniden bağla.")
    return token, dict(row)


def meta_izinleri(token):
    """Meta belirteç cevabında izinleri yazmaz; verilenler ayrıca okunur ('' : okunamadı, sonra yeniden denenir)."""
    try:
        rows = _http_get_json('https://graph.facebook.com/v24.0/me/permissions', token=token).get('data') or []
    except (OSError, ValueError, AttributeError):
        return ''
    return ' '.join(str(r.get('permission')) for r in rows if isinstance(r, dict) and r.get('status') == 'granted')


def izinleri_tamamla(database, data_dir):
    """ADR-078: izinleri kaydedilmemiş Meta bağlantısı sahip yeniden bağlamadan tamamlanır. Döner: tamamlanan hesap sayısı."""
    with database() as db:
        rows = [r[0] for r in db.execute("SELECT account_id FROM social_accounts WHERE provider='instagram' AND connected=1 AND COALESCE(scopes,'')=''")]
    done = 0
    for account in rows:
        try:
            with database() as db:
                token, _ = get_valid_token(db, data_dir, 'instagram', account)
        except (OSError, ValueError, RuntimeError):
            continue
        found = meta_izinleri(token)  # ağ, kilit dışında
        if found:
            with database() as db:
                done += db.execute("UPDATE social_accounts SET scopes=? WHERE provider='instagram' AND account_id=?", (found[:2000], account)).rowcount
    return done


def refresh_due_accounts(database, data_dir, *, requester=None):
    """Background keep-alive loop: proactively refreshes expiring tokens so sessions stay alive."""
    refreshed = []
    with database() as db:
        rows = [dict(r) for r in db.execute(
            "SELECT * FROM social_accounts WHERE connected=1 AND remembered=1 "
            "AND (has_refresh=1 OR provider IN ('instagram','threads'))"
        )]
    for row in rows:
        exp_str = row.get('token_expires_at') or ''
        due = not exp_str
        if exp_str:
            try:
                exp_dt = datetime.fromisoformat(exp_str)
                margin = timedelta(days=10) if row['provider'] in ('instagram', 'threads') else timedelta(minutes=15)
                due = datetime.now(timezone.utc) + margin >= exp_dt
            except ValueError:
                due = True
        if not due:
            continue
        try:
            with database() as db:
                get_valid_token(db, data_dir, row['provider'], row['account_id'], requester=requester)
                refreshed.append(row['id'])
        except Exception:
            pass
    return refreshed


def return_address(provider, port):
    """İzin ekranının döneceği adres. Meta şifresiz dönüşü yalnız `localhost` adına kabul eder (geliştirme kipi); ötekilerde kayıtlı
    adres 127.0.0.1'dir. İkisi de bu cihazdır."""
    return f"http://{'localhost' if provider == 'instagram' else '127.0.0.1'}:{port}/oauth/callback"


def oauth_start_platform(data, ek_izin=''):
    """Start 1-click browser OAuth2 PKCE flow for YouTube, X, Instagram, or TikTok."""
    provider = studio.field(data, 'provider', 24).lower()
    if provider not in OAUTH_PROVIDERS:
        raise ValueError('OAuth için geçerli platform seç (youtube, x, instagram, tiktok, threads).')
    cfg = OAUTH_PROVIDERS[provider]
    client_id = studio.field(data, 'client_id', 500)
    client_secret = studio.field(data, 'client_secret', 500, False)
    redirect_uri = studio.field(data, 'redirect_uri', 500, False) or 'http://127.0.0.1:8765/oauth/callback'
    if not (redirect_uri.startswith('http://127.0.0.1:') or redirect_uri.startswith('http://localhost:') or redirect_uri.startswith('https://')):
        raise ValueError('Geçerli bir OAuth dönüş adresi gerekli.')
    room = studio.field(data, 'room', 40, False)
    if room and room not in studio.ROOMS:
        raise ValueError('Oda seçimi geçersiz.')
    page_id = studio.field(data, 'page_id', 64, False)
    remember = data.get('remember', True) is not False
    is_primary = data.get('is_primary')

    verifier = secrets.token_urlsafe(48)
    state = 'plat_' + secrets.token_hex(16)
    with LOCK:
        OAUTH_PENDING[state] = {
            'provider': provider,
            'client_id': client_id,
            'client_secret': client_secret,
            'redirect_uri': redirect_uri,
            'verifier': verifier,
            'room': room,
            'page_id': page_id,
            'remember': remember,
            'is_primary': is_primary,
            'created': studio.stamp(),
        }
        if len(OAUTH_PENDING) > 40:
            for old in list(OAUTH_PENDING)[:-20]:
                OAUTH_PENDING.pop(old, None)

    params = {
        'response_type': 'code',
        'client_key' if provider == 'tiktok' else 'client_id': client_id,
        'redirect_uri': redirect_uri,
        'scope': cfg['scopes'] + ek_izin,
        'state': state,
        **cfg['extra_auth'],
    }
    if provider in ('youtube', 'x', 'tiktok'):
        params['code_challenge'] = _pkce_challenge(verifier)
        params['code_challenge_method'] = 'S256'
    full_url = cfg['auth_url'] + '?' + urlencode(params)
    return {
        'state': state,
        'provider': provider,
        'platform': cfg['platform'],
        'auth_url': full_url,
        'authorize_url': full_url,
        'redirect_uri': redirect_uri,
    }


def has_pending_state(state):
    with LOCK:
        return bool(state and state in OAUTH_PENDING)


def _fetch_profile(provider, access_token, page_id='', profile_reader=None):
    if profile_reader is not None:
        return profile_reader(provider, access_token, page_id)
    if provider == 'youtube':
        res = _http_get_json(
            'https://www.googleapis.com/youtube/v3/channels',
            token=access_token,
            params={'part': 'snippet', 'mine': 'true'},
        )
        items = res.get('items') or []
        if not items:
            raise ValueError('YouTube kanalı bulunamadı.')
        ch = items[0]
        snip = ch.get('snippet') or {}
        return {
            'account_id': str(ch.get('id') or ''),
            'label': str(snip.get('title') or ch.get('id') or 'YouTube Kanalı'),
            'handle': str(snip.get('customUrl') or ''),
            'page_id': '',
        }
    if provider == 'x':
        res = _http_get_json('https://api.x.com/2/users/me', token=access_token)
        u = res['data']
        return {'account_id': u['id'], 'label': '@' + u['username'], 'handle': '@' + u['username'], 'page_id': ''}
    if provider == 'instagram':
        import social_posts
        pid = page_id
        if not pid:
            pages = _http_get_json('https://graph.facebook.com/v24.0/me/accounts', token=access_token,
                                   params={'fields': 'id,name,instagram_business_account'}).get('data', [])
            linked = [p for p in pages if p.get('instagram_business_account')]
            if not linked:
                raise ValueError('Instagram hesabına bağlı Facebook Sayfasını göremedim. “Bağla”ya yeniden bas; izin ekranında hem '
                                 'Sayfayı hem Instagram hesabını (işletme portföyündeyse portföyü de) seç.')
            pid = str(linked[0]['id'])
        acc = social_posts.read_account(social_posts.INSTAGRAM, access_token, pid)
        return {'account_id': acc['id'], 'label': acc['label'], 'handle': acc['label'], 'page_id': pid}
    if provider == 'tiktok':
        import social_posts
        acc = social_posts.read_account(social_posts.TIKTOK, access_token)
        return {'account_id': acc['id'], 'label': acc['label'], 'handle': acc['label'], 'page_id': ''}
    if provider == 'threads':
        me = _http_get_json('https://graph.threads.net/v1.0/me', token=access_token, params={'fields': 'id,username'})
        return {'account_id': str(me['id']), 'label': '@' + str(me.get('username') or me['id']),
                'handle': '@' + str(me.get('username') or ''), 'page_id': ''}
    raise ValueError('Profil okunamadı.')


def oauth_finish_platform(db, data_dir, data, *, exchanger=None, profile_reader=None):
    """Complete 1-click platform OAuth callback and persist encrypted tokens."""
    return oauth_save(db, data_dir, oauth_exchange(data, exchanger=exchanger, profile_reader=profile_reader))


def oauth_exchange(data, *, exchanger=None, profile_reader=None):
    """Dönüşün ağ kısmı: kodu belirtece çevirir, hesabı okur. Veritabanına dokunmaz; kilit ağ beklerken tutulmaz (32).
    Döner: ``save_account`` alanları."""
    state = studio.field(data, 'state', 80)
    code = studio.field(data, 'code', 2000)
    with LOCK:
        pending = OAUTH_PENDING.pop(state, None)
    if not pending:
        raise ValueError('Platform OAuth oturumu geçersiz veya süresi doldu; bağlantıyı yeniden başlat.')
    provider = pending['provider']
    cfg = OAUTH_PROVIDERS[provider]

    form = {
        'grant_type': 'authorization_code',
        'code': code,
        'redirect_uri': pending['redirect_uri'],
        'client_key' if provider == 'tiktok' else 'client_id': pending['client_id'],
    }
    if provider in ('youtube', 'x', 'tiktok'):
        form['code_verifier'] = pending['verifier']
    headers = {}
    if pending['client_secret']:
        if provider == 'x':
            auth = pending['client_id'] + ':' + pending['client_secret']
            headers['Authorization'] = 'Basic ' + b64encode(auth.encode()).decode('ascii')
            form.pop('client_id', None)
        else:
            form['client_secret'] = pending['client_secret']

    if exchanger is not None:
        token_data = exchanger(cfg['token_url'], form, headers)
    else:
        token_data = _http_post_form(cfg['token_url'], form, headers=headers)

    access_token = str((token_data or {}).get('access_token') or '').strip()
    if not access_token:
        raise ValueError(f"{cfg['platform']} geçerli erişim belirteci döndürmedi.")
    refresh_token = str((token_data or {}).get('refresh_token') or '').strip()
    expires_in = int((token_data or {}).get('expires_in') or (60 * 86400 if provider == 'instagram' else 3600))

    # Automatically upgrade Instagram short-lived OAuth token to 60-day long-lived token
    if provider == 'instagram' and pending['client_secret'] and exchanger is None:
        try:
            ext = _http_get_json(cfg['token_url'], params={
                'grant_type': 'fb_exchange_token',
                'client_id': pending['client_id'],
                'client_secret': pending['client_secret'],
                'fb_exchange_token': access_token,
            })
            if ext.get('access_token'):
                access_token = str(ext['access_token']).strip()
                expires_in = int(ext.get('expires_in') or (60 * 86400))
        except Exception:
            pass

    if provider == 'threads' and pending['client_secret'] and exchanger is None:
        try:  # kısa ömürlü (1 sa) → uzun ömürlü (60 gün)
            ext = _http_get_json('https://graph.threads.net/access_token', params={
                'grant_type': 'th_exchange_token', 'client_secret': pending['client_secret'],
                'access_token': access_token})
            if ext.get('access_token'):
                access_token = str(ext['access_token']).strip()
                expires_in = int(ext.get('expires_in') or (60 * 86400))
        except Exception:
            pass

    prof = _fetch_profile(provider, access_token, page_id=pending['page_id'], profile_reader=profile_reader)
    return dict(
        provider=provider,
        account_id=prof['account_id'],
        label=prof['label'],
        handle=prof.get('handle', ''),
        page_id=prof.get('page_id', pending['page_id']),
        room=pending['room'],
        is_primary=pending['is_primary'],
        access_token=access_token,
        refresh_token=refresh_token,
        client_id=pending['client_id'],
        client_secret=pending['client_secret'],
        expires_in=expires_in,
        remember=pending['remember'],
        scopes=str((token_data or {}).get('scope') or (cfg['scopes'] if provider == 'threads' else '')
                   or (meta_izinleri(access_token) if provider == 'instagram' and exchanger is None else '')),
    )


def oauth_save(db, data_dir, got):
    return {
        'connected': True,
        'account': save_account(db, data_dir, **got),
        **{key: got[key] for key in ('access_token', 'refresh_token', 'client_id', 'client_secret')},
    }


def oauth_callback_html(database, data_dir, params, *, on_connected=None):
    err = str(params.get('error') or '').strip()
    state = str(params.get('state') or '').strip()
    code = str(params.get('code') or '').strip()
    ok = False
    if err:
        msg = f'Platform bağlantısı reddedildi: {html.escape(err)}'
    elif not state or not code:
        msg = 'Eksik OAuth state veya code parametresi.'
    else:
        try:
            got = oauth_exchange({'state': state, 'code': code})
            with database() as db:
                db.execute('BEGIN IMMEDIATE')
                done = oauth_save(db, data_dir, got)
            if on_connected:
                on_connected(done)
            ok = True
            acc = done['account']
            msg = f"{html.escape(acc['platform'])} hesabı ({html.escape(acc['label'])}) kalıcı şifreli kasaya bağlandı. Bu sekmeyi kapatıp Atölye’ye dönebilirsin."
        except Exception as exc:
            msg = f'Platform bağlantısı tamamlanamadı: {html.escape(str(exc))}'
    status = 200 if ok else 400
    doc = (
        '<!doctype html><html lang="tr"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1"><title>Meczup Atölye · Platform Bağlantısı</title>'
        '<style>body{font-family:system-ui,sans-serif;background:#101821;color:#f4efe5;display:grid;place-items:center;min-height:100vh;margin:0;padding:1rem}'
        'main{max-width:460px;padding:1.4rem;border-radius:14px;background:#17222d;border:1px solid #34434e}'
        'h1{margin:0 0 .6rem;color:#edc486;font-size:1.3rem}p{margin:0;line-height:1.5}</style></head>'
        f'<body><main><h1>{"Bağlantı Kalıcı Kaydedildi" if ok else "Bağlantı Hatası"}</h1><p>{msg}</p></main></body></html>'
    )
    return status, doc
