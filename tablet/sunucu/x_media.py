"""Upload one local image or video using X API v2."""
import json
import re
import secrets
import time
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, build_opener

from oauth_refresh import NoRedirect

FORMATS = {'.jpg': ('image/jpeg', 'tweet_image'), '.jpeg': ('image/jpeg', 'tweet_image'),
           '.png': ('image/png', 'tweet_image'), '.mp4': ('video/mp4', 'tweet_video')}
CHUNK = 4 * 1024 * 1024


def request(path, token, method='POST', data=None, content_type='application/json'):
    req = Request('https://api.x.com/2/' + path, data=data, method=method,
                  headers={'Authorization': 'Bearer ' + token, 'Content-Type': content_type})
    with build_opener(NoRedirect()).open(req, timeout=25) as response:
        data = response.read()
    result = json.loads(data) if data else {}
    if result.get('errors'):
        raise ValueError('X medya yüklemesini kabul etmedi.')
    return result


def format_for(name, size):
    suffix = Path(name).suffix.lower()
    format_info = FORMATS.get(suffix)
    if not format_info or not 0 < size <= (256 if suffix == '.mp4' else 5) * 1024 * 1024:
        raise ValueError('En fazla 5 MB JPG/PNG veya 256 MB MP4 seç.')
    return format_info


def upload(token, path, name, size):
    mime, category = format_for(name, size)
    base = 'media/upload'
    with path.open('rb') as handle:
        head = handle.read(12)
        valid = {'image/jpeg': head.startswith(b'\xff\xd8\xff'), 'image/png': head.startswith(b'\x89PNG\r\n\x1a\n'),
                 'video/mp4': head[4:8] == b'ftyp'}[mime]
        if not valid or handle.seek(0, 2) != size:
            raise ValueError('X medya dosyası okunamadı veya biçimi değişti.')
        handle.seek(0)
        result = request(base + '/initialize', token, data=json.dumps({
            'total_bytes': size, 'media_type': mime, 'media_category': category,
        }).encode())
        media = result['data']['id']
        if not isinstance(media, str) or not re.fullmatch(r'[0-9]{1,25}', media):
            raise ValueError('X medya kimliği doğrulanamadı.')
        for index in range((size + CHUNK - 1) // CHUNK):
            chunk = handle.read(min(CHUNK, size - index * CHUNK))
            if len(chunk) != min(CHUNK, size - index * CHUNK):
                raise ValueError('Dosya yükleme sırasında değişti.')
            boundary = 'meczup-' + secrets.token_hex(16)
            prefix = (f'--{boundary}\r\nContent-Disposition: form-data; name="segment_index"\r\n\r\n{index}\r\n'
                      f'--{boundary}\r\nContent-Disposition: form-data; name="media"; filename="chunk"\r\n'
                      f'Content-Type: {mime}\r\n\r\n').encode()
            suffix = f'\r\n--{boundary}--\r\n'.encode()
            request(f'{base}/{media}/append', token, data=prefix + chunk + suffix,
                    content_type='multipart/form-data; boundary=' + boundary)
    result = request(f'{base}/{media}/finalize', token)
    processing = result['data'].get('processing_info')
    for _ in range(6):
        if not processing or processing.get('state') == 'succeeded':
            return media
        if processing.get('state') not in ('pending', 'in_progress'):
            raise ValueError('X medya dosyasını işleyemedi.')
        wait = processing.get('check_after_secs', 1)
        if type(wait) is not int or wait < 0 or wait > 15:
            break
        time.sleep(max(1, wait))
        query = urlencode({'command': 'STATUS', 'media_id': media})
        processing = request(base + '?' + query, token, method='GET')['data'].get('processing_info')
    if processing and processing.get('state') == 'succeeded':
        return media
    raise ValueError('X medya işleme durumunu zamanında doğrulamadı. Gönderi oluşturulmadı.')
