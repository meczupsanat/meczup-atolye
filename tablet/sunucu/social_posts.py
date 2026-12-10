"""Session-scoped credentials and approved Instagram/TikTok media actions."""
import json
import re
from threading import Lock
from urllib.error import HTTPError
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, build_opener

from oauth_refresh import ConnectionRequired, NoRedirect, verified_access
from platform_credentials import SocialCredentialFile

INSTAGRAM = 'instagram_reel'
TIKTOK = 'tiktok_draft'
SOCIAL_MODES = (INSTAGRAM, TIKTOK)
META = 'https://graph.facebook.com/v24.0/'
TIKTOK_API = 'https://open.tiktokapis.com/v2/'
CHUNK = 16 * 1024 * 1024


def request(url, token='', method='GET', data=None, headers=None, timeout=25):
    headers = dict(headers or {})
    if token:
        headers['Authorization'] = 'Bearer ' + token
    return build_opener(NoRedirect()).open(Request(url, data=data, headers=headers, method=method), timeout=timeout)


def api_json(url, token, body=None, form=False):
    headers = {}
    data = None
    if body is not None:
        data = urlencode(body).encode() if form else json.dumps(body).encode()
        headers['Content-Type'] = 'application/x-www-form-urlencoded' if form else 'application/json; charset=UTF-8'
    try:
        with request(url, token, 'POST' if body is not None else 'GET', data, headers) as response:
            value = json.load(response)
    except HTTPError as exc:
        expired = exc.code == 401
        if exc.code == 400 and url.startswith(META):
            try:
                expired = json.loads(exc.read(16384)).get('error', {}).get('code') == 190
            except (ValueError, AttributeError, TypeError):
                pass
        if expired:
            raise ConnectionRequired('Platform oturumunu yeniden bağla.') from None
        raise
    if not isinstance(value, dict):
        raise ValueError('Platform yanıtı okunamadı.')
    return value


def tiktok(path, token, body=None):
    result = api_json(TIKTOK_API + path, token, body)
    if result['error']['code'] != 'ok':
        code = result['error']['code']
        if code == 'access_token_invalid':
            raise ConnectionRequired('TikTok oturumunu yeniden bağla.')
        code = code if isinstance(code, str) and re.fullmatch(r'[a-z0-9_]{1,80}', code) else 'bilinmiyor'
        raise ValueError('TikTok işlemi kabul etmedi (' + code + ').')
    return result['data']


def read_account(mode, token, page=''):
    if mode == INSTAGRAM:
        if not re.fullmatch(r'[0-9]{1,32}', page):
            raise ValueError('Instagram hesabına bağlı Facebook Sayfasının kimliğini gir.')
        fields = urlencode({'fields': 'instagram_business_account{id,username}'})
        profile = api_json(META + page + '?' + fields, token)['instagram_business_account']
        identity, label = profile['id'], '@' + profile['username']
        if not isinstance(identity, str) or not re.fullmatch(r'[0-9]{1,32}', identity):
            raise ValueError('Instagram profesyonel hesap kimliği doğrulanamadı.')
    elif mode == TIKTOK:
        profile = tiktok('user/info/?fields=open_id,display_name', token)['user']
        identity, label = profile['open_id'], profile['display_name']
        if not isinstance(identity, str) or not 0 < len(identity) <= 100:
            raise ValueError('TikTok hesap kimliği doğrulanamadı.')
    else:
        raise ValueError('Platformu seç.')
    if not isinstance(label, str) or not label.strip():
        raise ValueError('Platformdaki hesap adı doğrulanamadı.')
    return {'id': identity, 'label': label}


class Sessions:
    def __init__(self):
        self._lock = Lock()
        self._sessions = {}
        self._files = {}
        self._remembered = set()

    def restore(self, data_dir):
        warnings = []
        with self._lock:
            self._sessions.clear()
            self._remembered.clear()
            self._files = {INSTAGRAM: SocialCredentialFile(data_dir, 'instagram'),
                           TIKTOK: SocialCredentialFile(data_dir, 'tiktok')}
            for mode, stored in self._files.items():
                try:
                    session = stored.read()
                    if session:
                        self._sessions[mode] = session
                        self._remembered.add(mode)
                except (OSError, ValueError, KeyError, TypeError):
                    warnings.append(f'Kayıtlı {stored.provider} oturumu okunamadı. Hesabı yeniden bağla.')
        return warnings

    def accounts(self):
        with self._lock:
            return {mode: account.copy() for mode, (_, _, account, _) in self._sessions.items()}

    def connect(self, mode, token, page='', grant=None, *, remember=False):
        if mode not in SOCIAL_MODES:
            raise ValueError('Platformu seç.')
        with self._lock:
            stored = self._files.get(mode)
            if not token:
                if stored:
                    stored.remove()
                self._sessions.pop(mode, None)
                self._remembered.discard(mode)
                return None
            if remember and (not stored or not stored.available() or (mode == TIKTOK and not grant)):
                raise ValueError('Bağlantıyı hatırlamak için desteklenen bir cihaz ve geçerli platform bilgileri gerekli.')
            try:
                account = read_account(mode, token, page)
                if remember and grant:
                    token = grant.renew()
                    if read_account(mode, token, page)['id'] != account['id']:
                        raise ValueError('Yenileme belirteci doğrulanan TikTok hesabıyla eşleşmiyor.')
            except HTTPError as exc:
                raise ValueError(f'Hesap doğrulanamadı (HTTP {exc.code}). OAuth izinlerini kontrol et.') from None
            except (OSError, KeyError, TypeError, json.JSONDecodeError):
                raise ValueError('Platform hesabı doğrulanamadı.') from None
            if remember:
                stored.remember(account, token, page, grant)
                self._remembered.add(mode)
            elif stored:
                stored.remove()
                self._remembered.discard(mode)
            self._sessions[mode] = (token, page, account, grant)
        return account.copy()

    def verified_token(self, mode, identity):
        with self._lock:
            session = self._sessions.get(mode)
            if not session or session[2]['id'] != identity:
                raise ConnectionRequired('Onaylanan hesabı ana cihazda yeniden bağla.')
            token, page, stored_account, grant = session
            def save_renewal():
                self._files[mode].remember(stored_account, '', page, grant)
            token, account = verified_access(
                token, grant, lambda value: read_account(mode, value, page),
                on_refresh=save_renewal if mode in self._remembered and grant else None,
            )
            if account['id'] != identity:
                raise ValueError('Bağlanan hesap onaylanan hesapla eşleşmiyor.')
            self._sessions[mode] = (token, page, stored_account, grant)
            return token


def remote_id(value, pattern):
    if not isinstance(value, str) or not re.fullmatch(pattern, value):
        raise ValueError('Platform işlem kimliğini doğrulayamadı.')
    return value


def instagram_start(token, account, link, caption):
    result = api_json(META + account + '/media', token, {
        'media_type': 'REELS', 'video_url': link, 'caption': caption, 'share_to_feed': 'true',
    }, form=True)
    return remote_id(result['id'], r'[0-9]{1,32}')


class InstagramUploadUnknown(RuntimeError):
    """The recorded container must be checked; never create another blindly."""


def instagram_start_local(token, account, path, size, caption, *, on_created):
    """Facebook Login resumable upload; local bytes go only to Meta's fixed host."""
    remote_id(account,r'[0-9]{1,32}')
    if type(size) is not int or not 0<size<=256*1024*1024:raise ValueError('Instagram yerel dosya boyutu geçersiz.')
    with path.open('rb') as video:
        if video.read(8)[4:]!=b'ftyp' or video.seek(0,2)!=size:raise ValueError('Instagram için onaylanan MP4 dosyası değişti.')
        video.seek(0)
        result=api_json(META+account+'/media',token,{'media_type':'REELS','upload_type':'resumable',
            'caption':caption,'share_to_feed':'true'},form=True)
        container=remote_id(result['id'],r'[0-9]{1,32}')
        # Persist the only container ID before the first video byte leaves the device.
        on_created(container)
        version=urlsplit(META).path.strip('/')
        target='https://rupload.facebook.com/ig-api-upload/'+version+'/'+container
        try:
            with request(target,'','POST',video,{'Authorization':'OAuth '+token,'offset':'0',
                    'file_size':str(size),'Content-Length':str(size),'Content-Type':'application/octet-stream'},timeout=120) as response:
                uploaded=json.load(response)
        except HTTPError as exc:
            if exc.code==401:raise ConnectionRequired('Instagram oturumunu yeniden bağla.') from None
            if 400<=exc.code<500 and exc.code not in (408,409,429):raise ValueError('Instagram yerel dosyayı kabul etmedi (HTTP '+str(exc.code)+').') from None
            raise InstagramUploadUnknown('Meta aktarım yanıtı alınamadı; mevcut kapsayıcı kontrol edilecek.') from None
        except (OSError,ValueError,TypeError):
            raise InstagramUploadUnknown('Meta aktarım yanıtı doğrulanamadı; mevcut kapsayıcı kontrol edilecek.') from None
        if not isinstance(uploaded,dict) or uploaded.get('success') is not True:raise ValueError('Meta yerel dosyanın aktarımını onaylamadı.')
    return container


def instagram_check(token, account, container, *, before_publish):
    status = api_json(META + container + '?fields=status_code', token)['status_code']
    if status == 'IN_PROGRESS':
        return None
    if status != 'FINISHED':
        if status == 'PUBLISHED':
            return 'Reels yayımlandı', 'Instagram medya kapsayıcısı · ' + container
        raise ValueError('Instagram videoyu işleyemedi veya kapsayıcının süresi doldu.')
    before_publish()
    result = api_json(META + account + '/media_publish', token, {'creation_id': container}, form=True)
    media = remote_id(result['id'], r'[0-9]{1,32}')
    return 'Reels yayımlandı', 'Instagram medya kimliği · ' + media


def tiktok_start(token, path, size):
    with path.open('rb') as video:
        if video.read(8)[4:] != b'ftyp' or video.seek(0, 2) != size or size <= 0:
            raise ValueError('MP4 dosyası okunamadı veya boyutu değişti.')
        video.seek(0)
        chunk = min(size, CHUNK)
        count = size // chunk
        session = tiktok('post/publish/inbox/video/init/', token, {'source_info': {
            'source': 'FILE_UPLOAD', 'video_size': size, 'chunk_size': chunk, 'total_chunk_count': count,
        }})
        identity = remote_id(session['publish_id'], r'[A-Za-z0-9_.~-]{1,120}')
        url = session['upload_url']
        target = urlsplit(url)
        if (target.scheme != 'https' or target.netloc != target.hostname or
            not (target.hostname or '').endswith('.tiktokapis.com') or target.path != '/video/'):
            raise ValueError('TikTok yükleme adresi doğrulanamadı.')
        offset = 0
        for part in range(count):
            length = size - offset if part == count - 1 else chunk
            data = video.read(length)
            if len(data) != length:
                raise ValueError('MP4 dosyası yükleme sırasında değişti.')
            with request(url, method='PUT', data=data, headers={
                'Content-Type': 'video/mp4', 'Content-Length': str(length),
                'Content-Range': f'bytes {offset}-{offset + length - 1}/{size}',
            }, timeout=120) as response:
                if response.status != (201 if part == count - 1 else 206):
                    raise ValueError('TikTok dosya aktarımını doğrulamadı.')
            offset += length
        return identity


def tiktok_check(token, identity):
    status = tiktok('post/publish/status/fetch/', token, {'publish_id': identity})['status']
    if status in ('PROCESSING_UPLOAD', 'PROCESSING_DOWNLOAD'):
        return None
    if status == 'SEND_TO_USER_INBOX':
        return 'TikTok gelen kutusuna gönderildi', 'Düzenlemek ve paylaşmak için TikTok bildirimini aç.'
    if status == 'PUBLISH_COMPLETE':
        return 'TikTok paylaşımı tamamlandı', 'TikTok Studio’dan gönderiyi kontrol et.'
    raise ValueError('TikTok videoyu işleyemedi veya durumunu doğrulayamadı.')
