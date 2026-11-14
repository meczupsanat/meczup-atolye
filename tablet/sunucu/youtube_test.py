"""One-off, private YouTube test uploads from the local Atölye session."""

import json
import re
from datetime import datetime, timedelta, timezone
from threading import Lock
from urllib.error import HTTPError
from urllib.parse import parse_qs, urlencode, urlsplit
from urllib.request import Request, build_opener
from oauth_refresh import ConnectionRequired, NoRedirect, verified_access
from youtube_session import YouTubeSession

API = 'https://www.googleapis.com'
VIDEO_PATH = '/upload/youtube/v3/videos'
ANALYTICS = 'https://youtubeanalytics.googleapis.com/v2/reports'
METRICS = ('views', 'estimatedMinutesWatched', 'subscribersGained', 'subscribersLost')


def video_id(link):
    parts = urlsplit(link)
    path = parts.path.strip('/').split('/')
    candidate = ''
    if parts.scheme == 'https' and parts.hostname == 'youtu.be' and len(path) == 1:
        candidate = path[0]
    elif parts.scheme == 'https' and parts.hostname in ('www.youtube.com', 'youtube.com', 'm.youtube.com', 'studio.youtube.com'):
        if path == ['watch']:
            candidate = parse_qs(parts.query).get('v', [''])[0]
        elif len(path) >= 2 and path[0] in ('shorts', 'live', 'video'):
            candidate = path[1]
    if not re.fullmatch(r'[A-Za-z0-9_-]{11}', candidate):
        raise ValueError('Geçerli bir YouTube video bağlantısı gir.')
    return candidate


def request(url, token, method='GET', body=None, headers=None, timeout=25):
    return build_opener(NoRedirect()).open(Request(
        url, method=method, data=body, headers={'Authorization': 'Bearer ' + token, **(headers or {})},
    ), timeout=timeout)


def read_channel(token):
    try:
        with request(API + '/youtube/v3/channels?' + urlencode({'part': 'snippet', 'mine': 'true'}), token) as response:
            channels = json.load(response)['items']
        if len(channels) != 1:
            raise ValueError('Belirteç tek bir YouTube kanalını doğrulamalı.')
        channel = channels[0]
        channel_id = channel['id']
        if not isinstance(channel_id, str) or not re.fullmatch(r'UC[A-Za-z0-9_-]{22}', channel_id):
            raise ValueError('YouTube kanal kimliği doğrulanamadı.')
        return {'id': channel_id, 'title': channel['snippet']['title'],
                'handle': channel['snippet'].get('customUrl', '')}
    except HTTPError as exc:
        if exc.code == 401:
            raise ConnectionRequired('YouTube oturumu geçersiz. Onaylanan kanalı yeniden bağla.') from None
        raise ValueError(f'YouTube kanal erişimini doğrulayamadı (HTTP {exc.code}). Belirteci ve izinlerini kontrol et.') from None
    except (OSError, KeyError, TypeError, json.JSONDecodeError):
        raise RuntimeError('YouTube kanal doğrulaması tamamlanamadı.') from None


class UploadOutcomeUnknown(RuntimeError):
    """The provider may already have accepted the video."""


class PrivateTest:
    def __init__(self):
        self._token = ''
        self._account = None
        self._grant = None
        self._session = None
        self._saved_refresh_token = None
        self._lock = Lock()

    def restore(self, data_dir):
        session = YouTubeSession(data_dir)
        with self._lock:
            self._session = session
            self._token = ''
            self._account = self._grant = None
            self._saved_refresh_token = None
            try:
                saved = session.read()
            except (OSError, ValueError, KeyError, TypeError):
                return 'Kayıtlı YouTube oturumu okunamadı. Yayın takviminde kanalı yeniden bağla.'
            if saved:
                self._account, self._grant = saved
                self._saved_refresh_token = self._grant.token
        return None

    def account(self):
        with self._lock:
            return self._account.copy() if self._account else None

    def connect(self, token, grant=None, *, remember=False):
        if remember and (not grant or not token or not self._session or not self._session.available()):
            raise ValueError('Kalıcı YouTube bağlantısı için desteklenen bir cihazda OAuth yenileme bilgilerini gir.')
        account = read_channel(token) if token else None
        if remember:
            token = grant.renew()
            if read_channel(token)['id'] != account['id']:
                raise ValueError('Yenileme belirteci doğrulanan YouTube kanalıyla eşleşmiyor.')
        with self._lock:
            if remember:
                self._session.save(account, grant)
            elif self._session:
                self._session.remove()
            self._token = token
            self._account = account
            self._grant = grant
            self._saved_refresh_token = grant.token if remember else None
            return account.copy() if account else None

    def _access(self, account_id):
        with self._lock:
            if not self._account or self._account['id'] != account_id:
                raise ConnectionRequired('Önce onaylanan YouTube kanalını bağla.')
            if self._token:
                token, account = verified_access(self._token, self._grant, read_channel)
            else:
                token = self._grant.renew()
                account = read_channel(token)
            if account['id'] != account_id:
                raise ValueError('Belirteç onaylanan YouTube kanalıyla eşleşmiyor. Kanalı yeniden bağla.')
            if self._saved_refresh_token is not None and self._grant.token != self._saved_refresh_token:
                self._session.save(account, self._grant)
                self._saved_refresh_token = self._grant.token
            self._token = token
            return token, account

    def analytics(self, account_id, video=None):
        token, account = self._access(account_id)
        end = datetime.now(timezone.utc).date() - timedelta(days=1)
        start = end - timedelta(days=27)
        params = {'ids': 'channel==' + account_id, 'startDate': start.isoformat(),
                  'endDate': end.isoformat(), 'metrics': ','.join(METRICS)}
        try:
            title = account['title']
            if video:
                metadata = urlencode({'part': 'snippet', 'id': video})
                with request(API + '/youtube/v3/videos?' + metadata, token) as response:
                    videos = json.load(response).get('items', [])
                if len(videos) != 1 or videos[0]['snippet']['channelId'] != account_id:
                    raise RuntimeError('Video bağlı YouTube kanalına ait olmalı.')
                title = videos[0]['snippet']['title']
                params['filters'] = 'video==' + video
            with request(ANALYTICS + '?' + urlencode(params), token) as response:
                report = json.loads(response.read(256 * 1024 + 1))
            values = report.get('rows', [])
            if not values:
                return {'account': account, 'title': title, 'start': start.isoformat(), 'end': end.isoformat(), 'metrics': None}
            names = [column['name'] for column in report['columnHeaders']]
            if len(values) != 1 or len(names) != len(METRICS) or set(names) != set(METRICS) or len(values[0]) != len(METRICS):
                raise ValueError()
            metrics = dict(zip(names, values[0]))
            if any(type(value) is not int or value < 0 for value in metrics.values()):
                raise ValueError()
            return {'account': account, 'title': title, 'start': start.isoformat(), 'end': end.isoformat(), 'metrics': metrics}
        except HTTPError as exc:
            raise RuntimeError(f'YouTube Analytics yanıtı HTTP {exc.code}. Kanalı ve yt-analytics.readonly iznini kontrol et.') from None
        except (OSError, ValueError, KeyError, TypeError):
            raise RuntimeError('YouTube Analytics raporu doğrulanamadı.') from None

    def upload(self, account_id, path, size, title, for_children, synthetic, *, description=''):
        token, _ = self._access(account_id)
        with path.open('rb') as video:
            if video.read(8)[4:] != b'ftyp' or video.seek(0, 2) != size:
                raise ValueError('MP4 dosyası okunamadı veya boyutu değişti.')
            video.seek(0)
            metadata = {
                'snippet': {'title': title, 'description': description, 'categoryId': '22'},
                'status': {'privacyStatus': 'private', 'selfDeclaredMadeForKids': for_children,
                           'containsSyntheticMedia': synthetic},
            }
            try:
                with request(API + VIDEO_PATH + '?' + urlencode({'part': 'snippet,status', 'uploadType': 'resumable'}),
                             token, 'POST', json.dumps(metadata).encode(),
                             {'Content-Type': 'application/json; charset=UTF-8',
                              'X-Upload-Content-Type': 'video/mp4',
                              'X-Upload-Content-Length': str(size)}) as response:
                    location = response.headers.get('Location', '')
                target = urlsplit(location)
                if (target.scheme, target.netloc, target.path) != ('https', 'www.googleapis.com', VIDEO_PATH):
                    raise ValueError('YouTube yükleme adresi doğrulanamadı.')
            except HTTPError as exc:
                if exc.code == 401:
                    raise ConnectionRequired('YouTube oturumu geçersiz. Onaylanan kanalı yeniden bağla.') from None
                raise RuntimeError(f'YouTube yüklemeyi başlatamadı (HTTP {exc.code}).') from None
            except OSError:
                raise RuntimeError('YouTube yükleme oturumu başlatılamadı.') from None
            try:
                with request(location, token, 'PUT', video,
                             {'Content-Type': 'video/mp4', 'Content-Length': str(size)}, timeout=120) as response:
                    result = json.load(response)
                video_id = result['id']
                if (not isinstance(video_id, str) or not re.fullmatch(r'[A-Za-z0-9_-]{11}', video_id) or
                    result['status']['privacyStatus'] != 'private' or result['snippet']['channelId'] != account_id):
                    raise ValueError()
                return {'url': 'https://studio.youtube.com/video/' + video_id + '/edit'}
            except HTTPError as exc:
                if exc.code == 401:
                    raise ConnectionRequired('YouTube oturumu geçersiz. Onaylanan kanalı yeniden bağla.') from None
                if exc.code in (400, 403, 413, 415):
                    raise RuntimeError(f'YouTube videoyu kabul etmedi (HTTP {exc.code}).') from None
            except (OSError, ValueError, KeyError, TypeError):
                pass
        raise UploadOutcomeUnknown('Yükleme sonucu doğrulanamadı. YouTube Studio’da teslimi kontrol et.')
