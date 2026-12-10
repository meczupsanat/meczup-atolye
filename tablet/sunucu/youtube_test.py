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

    def episode_analytics(self, account_id, video, start, end):
        import youtube_analytics
        return youtube_analytics.collect(self, request, account_id, video, start, end)

    def thumbnail_digest(self, url):
        """M19: kapak değişimini görmek için küçük resmin özeti (yalnız *.ytimg.com, belirteçsiz, ≤256 KB)."""
        import hashlib
        parts = urlsplit(str(url or ''))
        if parts.scheme != 'https' or not (parts.hostname or '').endswith('.ytimg.com'):
            raise ValueError('Küçük resim adresi YouTube görsel sunucusunda değil.')
        with build_opener(NoRedirect()).open(Request(url), timeout=15) as response:
            raw = response.read(256 * 1024 + 1)
        if not raw or len(raw) > 256 * 1024:
            raise ValueError('Küçük resim boyutu doğrulanamadı.')
        return hashlib.sha256(raw).hexdigest()

    def episode_metadata(self, account_id, video):
        if not re.fullmatch(r'[A-Za-z0-9_-]{11}',video):raise ValueError('Video kimliği geçersiz.')
        token,_=self._access(account_id)
        with request(API+'/youtube/v3/videos?'+urlencode({'part':'snippet,status,localizations','id':video}),token) as response:
            result=json.loads(response.read(512*1024+1))
        items=result.get('items',[])
        if len(items)!=1 or items[0].get('id')!=video or items[0].get('snippet',{}).get('channelId')!=account_id:
            raise ValueError('Video onaylanan YouTube kanalına ait değil.')
        return items[0]

    def public_read(self, account_id, resource, params):
        """GEL-026-D2: herkese açık veriyi bağlı kanalın okuma izniyle okur (yalnız GET; channels / playlistItems /
        videos). Yazma yok, başka kanala dokunma yok."""
        if resource not in ('channels', 'playlistItems', 'videos'):
            raise ValueError('Desteklenmeyen okuma.')
        token, _ = self._access(account_id)
        with request(API + '/youtube/v3/' + resource + '?' + urlencode(params), token) as response:
            return json.loads(response.read(1024 * 1024 + 1))

    def language_tracks(self, account_id, video):
        # Access checks bind every operation to the approved channel.
        self.episode_metadata(account_id,video);token,_=self._access(account_id)
        with request(API+'/youtube/v3/captions?'+urlencode({'part':'id,snippet','videoId':video}),token) as response:
            result=json.loads(response.read(512*1024+1))
        items=result.get('items',[])
        if not isinstance(items,list) or len(items)>100:raise ValueError('YouTube altyazı listesi doğrulanamadı.')
        for item in items:
            snippet=item.get('snippet',{})
            if not isinstance(item.get('id'),str) or not item['id'] or len(item['id'])>300 or snippet.get('videoId')!=video or not isinstance(snippet.get('language'),str) or not isinstance(snippet.get('name'),str) or snippet.get('status') not in ('serving','syncing','failed'):
                raise ValueError('YouTube altyazı kimliği veya durumu doğrulanamadı.')
        return items

    def caption_upload(self, account_id, video, language, name, content):
        metadata=self.episode_metadata(account_id,video)
        if metadata.get('status',{}).get('privacyStatus')!='private':raise ValueError('Altyazı aktarımı için onaylanan gizli video kapsamı değişti.')
        token,_=self._access(account_id)
        if not isinstance(content,bytes) or not 1<=len(content)<=256*1024:raise ValueError('Altyazı dosyası sınırı geçersiz.')
        if not re.fullmatch(r'[a-z]{2,3}(?:-[a-zA-Z0-9]{2,8})*',language) or not isinstance(name,str) or not 1<=len(name)<=150:
            raise ValueError('Altyazı dili veya tekil adı geçersiz.')
        import uuid
        boundary='meczup-'+uuid.uuid4().hex
        metadata={'snippet':{'videoId':video,'language':language,'name':name,'isDraft':False}}
        body=('--'+boundary+'\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n').encode()+json.dumps(metadata,ensure_ascii=False).encode()+('\r\n--'+boundary+'\r\nContent-Type: application/octet-stream\r\n\r\n').encode()+content+('\r\n--'+boundary+'--\r\n').encode()
        with request(API+'/upload/youtube/v3/captions?'+urlencode({'part':'id,snippet','uploadType':'multipart'}),token,'POST',body,{'Content-Type':'multipart/related; boundary='+boundary,'Content-Length':str(len(body))},timeout=60) as response:
            result=json.loads(response.read(512*1024+1))
        if not isinstance(result.get('id'),str) or not result['id'] or len(result['id'])>300 or any(result.get('snippet',{}).get(key)!=value for key,value in metadata['snippet'].items() if key!='isDraft'):
            raise RuntimeError('Altyazı ekleme sonucu doğrulanamadı. Yeni ekleme öncesi mevcut iz kontrol edilmeli.')
        return result

    def publish_public(self, account_id, video, expected_etag):
        current=self.episode_metadata(account_id,video)
        if not expected_etag or current.get('etag')!=expected_etag or current.get('status',{}).get('privacyStatus')!='private' or current['status'].get('publishAt'):
            raise ValueError('Uzak video görünürlüğü veya sürümü değişti.')
        fields=('embeddable','license','publicStatsViewable','selfDeclaredMadeForKids','containsSyntheticMedia')
        status={key:current['status'][key] for key in fields if key in current['status']}
        status['privacyStatus']='public'
        token,_=self._access(account_id)
        with request(API+'/youtube/v3/videos?'+urlencode({'part':'status'}),token,'PUT',
                json.dumps({'id':video,'status':status}).encode(),
                {'Content-Type':'application/json; charset=UTF-8','If-Match':expected_etag}) as response:
            result=json.loads(response.read(512*1024+1))
        if result.get('id')!=video or result.get('status',{}).get('privacyStatus')!='public':
            raise RuntimeError('Görünürlük güncelleme yanıtı doğrulanamadı.')
        observed=self.episode_metadata(account_id,video)
        if observed.get('status',{}).get('privacyStatus')!='public':raise RuntimeError('Video kamuya açık olarak okunamadı.')
        return observed

    def schedule_publish(self, account_id, video, expected_etag, publish_at):
        try:
            target = datetime.fromisoformat(str(publish_at).replace('Z', '+00:00'))
            if target.tzinfo is None or target <= datetime.now(timezone.utc) + timedelta(minutes=1):
                raise ValueError()
        except (ValueError, TypeError):
            raise ValueError('YouTube zamanlı yayın (publishAt) için gelecekte, saat dilimli bir tarih gerekli.') from None
        iso_utc = target.astimezone(timezone.utc).isoformat().replace('+00:00', 'Z')
        current = self.episode_metadata(account_id, video)
        if not expected_etag or current.get('etag') != expected_etag or current.get('status', {}).get('privacyStatus') != 'private':
            raise ValueError('Uzak video görünürlüğü veya sürümü değişti.')
        fields = ('embeddable', 'license', 'publicStatsViewable', 'selfDeclaredMadeForKids', 'containsSyntheticMedia')
        status = {key: current['status'][key] for key in fields if key in current['status']}
        status['privacyStatus'] = 'private'
        status['publishAt'] = iso_utc
        token, _ = self._access(account_id)
        with request(API + '/youtube/v3/videos?' + urlencode({'part': 'status'}), token, 'PUT',
                     json.dumps({'id': video, 'status': status}).encode(),
                     {'Content-Type': 'application/json; charset=UTF-8', 'If-Match': expected_etag}) as response:
            result = json.loads(response.read(512 * 1024 + 1))
        if result.get('id') != video or result.get('status', {}).get('publishAt') != iso_utc:
            raise RuntimeError('YouTube zamanlı yayın (publishAt) yanıtı doğrulanamadı.')
        observed = self.episode_metadata(account_id, video)
        if observed.get('status', {}).get('privacyStatus') != 'private' or observed.get('status', {}).get('publishAt') != iso_utc:
            raise RuntimeError('Video zamanlı yayın durumu okunamadı.')
        return observed

    def set_thumbnail(self, account_id, video, content, mime):
        if mime not in ('image/jpeg', 'image/png'):
            raise ValueError('YouTube küçük resmi JPEG veya PNG olmalı.')
        if not isinstance(content, bytes) or not 1 <= len(content) <= 2 * 1024 * 1024:
            raise ValueError('YouTube küçük resmi en fazla 2 MB olmalı.')
        if mime == 'image/png' and not content.startswith(b'\x89PNG\r\n\x1a\n'):
            raise ValueError('PNG küçük resim başlığı geçersiz.')
        if mime == 'image/jpeg' and not content.startswith(b'\xff\xd8\xff'):
            raise ValueError('JPEG küçük resim başlığı geçersiz.')
        self.episode_metadata(account_id, video)
        token, _ = self._access(account_id)
        with request(API + '/upload/youtube/v3/thumbnails/set?' + urlencode({'videoId': video, 'uploadType': 'media'}),
                     token, 'POST', content,
                     {'Content-Type': mime, 'Content-Length': str(len(content))}, timeout=60) as response:
            result = json.loads(response.read(256 * 1024 + 1))
        items = result.get('items', [])
        if not items:
            raise RuntimeError('YouTube küçük resim yükleme sonucu doğrulanamadı.')
        return items[0]

    def add_to_playlist(self, account_id, video, playlist_id):
        if not isinstance(playlist_id, str) or not re.fullmatch(r'PL[A-Za-z0-9_-]{10,64}', playlist_id):
            raise ValueError('Geçerli bir YouTube oynatma listesi kimliği (PL...) gir.')
        self.episode_metadata(account_id, video)
        token, _ = self._access(account_id)
        # Check existing membership first so retries never duplicate the playlist item.
        with request(API + '/youtube/v3/playlistItems?' + urlencode({'part': 'id,snippet', 'playlistId': playlist_id, 'videoId': video}),
                     token) as response:
            existing = json.loads(response.read(256 * 1024 + 1)).get('items', [])
        if existing:
            return {'id': existing[0]['id'], 'playlistId': playlist_id, 'videoId': video, 'already_present': True}
        payload = {'snippet': {'playlistId': playlist_id, 'resourceId': {'kind': 'youtube#video', 'videoId': video}}}
        with request(API + '/youtube/v3/playlistItems?' + urlencode({'part': 'id,snippet'}), token, 'POST',
                     json.dumps(payload).encode(), {'Content-Type': 'application/json; charset=UTF-8'}) as response:
            result = json.loads(response.read(256 * 1024 + 1))
        if not isinstance(result.get('id'), str) or not result['id']:
            raise RuntimeError('Oynatma listesine ekleme yanıtı doğrulanamadı.')
        return {'id': result['id'], 'playlistId': playlist_id, 'videoId': video, 'already_present': False}

    def upload(self, account_id, path, size, title, for_children, synthetic, *, description='', episode_languages=None, token_override=''):
        token = token_override or self._access(account_id)[0]
        with path.open('rb') as video:
            head = video.read(8)
            is_mp4 = len(head) >= 8 and head[4:8] == b'ftyp'
            is_webm = len(head) >= 4 and head[:4] == b'\x1a\x45\xdf\xa3'
            if (not is_mp4 and not is_webm) or video.seek(0, 2) != size:
                raise ValueError('MP4/WebM video dosyası okunamadı veya boyutu değişti.')
            video_mime = 'video/webm' if is_webm else 'video/mp4'
            video.seek(0)
            metadata = {
                'snippet': {'title': title, 'description': description, 'categoryId': '22'},
                'status': {'privacyStatus': 'private', 'selfDeclaredMadeForKids': for_children,
                           'containsSyntheticMedia': synthetic},
            }
            if episode_languages:
                metadata['snippet']['defaultLanguage']=episode_languages['default_language']
                metadata['localizations']=episode_languages['localizations']
            try:
                with request(API + VIDEO_PATH + '?' + urlencode({'part': 'snippet,status,localizations' if episode_languages else 'snippet,status', 'uploadType': 'resumable'}),
                             token, 'POST', json.dumps(metadata).encode(),
                             {'Content-Type': 'application/json; charset=UTF-8',
                              'X-Upload-Content-Type': video_mime,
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
                             {'Content-Type': video_mime, 'Content-Length': str(size)}, timeout=120) as response:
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
