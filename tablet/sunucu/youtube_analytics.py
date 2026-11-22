"""Bounded, read-only episode reports. Missing dates never mean zero views."""
import hashlib
import json
import math
import re
from datetime import date, datetime, timedelta, timezone
from urllib.error import HTTPError
from urllib.parse import urlencode
from zoneinfo import ZoneInfo

ENDPOINT = 'https://youtubeanalytics.googleapis.com/v2/reports'
METRICS = ('views', 'estimatedMinutesWatched')
PACIFIC = 'America/Los_Angeles'


def window(observed, days):
    if type(days) is not int or days not in (1, 3, 7):
        raise ValueError('Ölçüm dönemi 1, 3 veya 7 gün olmalı.')
    moment = datetime.fromisoformat(observed)
    if moment.tzinfo is None:
        raise ValueError('Kamuya yayın gözleminin saat dilimi gerekli.')
    start = moment.astimezone(ZoneInfo(PACIFIC)).date()
    end = start + timedelta(days=days - 1)
    closed = datetime.combine(end + timedelta(days=1), datetime.min.time(), ZoneInfo(PACIFIC))
    due = max(moment + timedelta(days=days), closed).astimezone(timezone.utc)
    return start.isoformat(), end.isoformat(), due.isoformat()


def rows(report, dimension, limit):
    if not isinstance(report, dict):
        raise ValueError('Ölçüm yanıtı nesne olmalı.')
    headers = report.get('columnHeaders')
    expected = (dimension, *METRICS)
    if not isinstance(headers, list) or len(headers) != 3:
        raise ValueError('Ölçüm sütunları doğrulanamadı.')
    names = [item.get('name') for item in headers if isinstance(item, dict)]
    if len(names) != 3 or set(names) != set(expected):
        raise ValueError('Ölçüm sütunları kapsamla eşleşmiyor.')
    for item in headers:
        if item.get('columnType') != ('DIMENSION' if item['name'] == dimension else 'METRIC'):
            raise ValueError('Ölçüm sütun türü doğrulanamadı.')
        allowed = ('STRING',) if item['name'] == dimension else (('INTEGER',) if item['name'] == 'views' else ('INTEGER', 'FLOAT'))
        if item.get('dataType') not in allowed:
            raise ValueError('Ölçüm veri türü doğrulanamadı.')
    values = report.get('rows', [])
    if not isinstance(values, list) or len(values) > limit:
        raise ValueError('Ölçüm satır sınırı aşıldı.')
    output = []
    for value in values:
        if not isinstance(value, list) or len(value) != 3:
            raise ValueError('Ölçüm satırı doğrulanamadı.')
        row = dict(zip(names, value))
        if type(row['views']) is not int or row['views'] < 0 or row['views'] > 10**15:
            raise ValueError('İzlenme sayısı doğrulanamadı.')
        minutes = row['estimatedMinutesWatched']
        if type(minutes) not in (int, float) or not math.isfinite(minutes) or not 0 <= minutes <= 10**15:
            raise ValueError('İzlenme süresi doğrulanamadı.')
        if not isinstance(row[dimension], str):
            raise ValueError('Ölçüm boyutu doğrulanamadı.')
        output.append(row)
    return output


def collect(session, transport, account, video, start, end, now=None):
    """At most three report queries; no writes, revenue or viewer-language guesses."""
    begin, finish = date.fromisoformat(start), date.fromisoformat(end)
    now = now or datetime.now(timezone.utc)
    if not 1 <= (finish - begin).days + 1 <= 7 or finish >= now.astimezone(ZoneInfo(PACIFIC)).date():
        raise ValueError('Yalnız kapanmış 1–7 Pasifik takvim günü ölçülebilir.')
    metadata = session.episode_metadata(account, video)
    if metadata.get('status', {}).get('privacyStatus') != 'public':
        raise ValueError('Ölçüm yalnız seçilen kamuya açık video için yapılır.')
    token, _ = session._access(account)
    queries = []

    def query(dimension, offset=1):
        params = {'ids': 'channel==' + account, 'filters': 'video==' + video,
                  'startDate': start, 'endDate': end, 'metrics': ','.join(METRICS),
                  'dimensions': dimension, 'sort': dimension, 'maxResults': 200, 'startIndex': offset}
        try:
            with transport(ENDPOINT + '?' + urlencode(params), token) as response:
                raw = response.read(256 * 1024 + 1)
            if len(raw) > 256 * 1024:
                raise ValueError('Ölçüm yanıtı boyut sınırını aştı.')
            report = json.loads(raw)
            result = rows(report, dimension, 7 if dimension == 'day' else 200)
        except HTTPError as exc:
            raise RuntimeError('YouTube ölçümü HTTP ' + str(exc.code) + '; kanal ve yt-analytics.readonly iznini kontrol et.') from None
        except (OSError, KeyError, TypeError, json.JSONDecodeError):
            raise RuntimeError('YouTube ölçüm yanıtı doğrulanamadı.') from None
        queries.append({'parameters': params, 'response_sha256': hashlib.sha256(raw).hexdigest(), 'response': report})
        return result

    daily = query('day')
    seen = set()
    for row in daily:
        day = date.fromisoformat(row['day']).isoformat()
        if not start <= day <= end or day in seen:
            raise ValueError('Günlük ölçüm tarihi kapsam dışında veya yinelenmiş.')
        seen.add(day)
    countries = query('country')
    if len(countries) == 200:
        countries += query('country', 201)
        if len(countries) == 400:
            raise ValueError('Ülke raporu sınırlı sorguda tamamlanamadı.')
    country_codes = [row['country'] for row in countries]
    if len(set(country_codes)) != len(country_codes) or any(not re.fullmatch('[A-Z]{2}', code) for code in country_codes):
        raise ValueError('Ülke kodu geçersiz veya yinelenmiş.')
    missing = [(begin + timedelta(days=i)).isoformat() for i in range((finish - begin).days + 1)
               if (begin + timedelta(days=i)).isoformat() not in seen]
    return {'account': account, 'video': video, 'start': start, 'end': end, 'timezone': PACIFIC,
            'checked': now.isoformat(), 'daily': sorted(daily, key=lambda row: row['day']),
            'countries': countries, 'missing_days': missing, 'complete': not missing,
            'reported_totals': {key: sum(row[key] for row in daily) for key in METRICS},
            'audience_languages_observed': None, 'queries': queries,
            'notice': 'Kümülatif Pasifik takvim günleri; ilk gün kısmi olabilir. Eksik gün sıfır değildir. Ülke satırları yalnız sağlayıcının döndürdüğü veridir; ülke dil kanıtı değildir. İzlenme süresi tahminidir.'}
