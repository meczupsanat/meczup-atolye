"""Read-only Google reports and mailbox excerpts for the local workspace."""
import json
import re
from datetime import datetime, timedelta, timezone
from urllib.error import HTTPError
from urllib.parse import quote, urlencode
from urllib.request import Request, build_opener

from oauth_refresh import NoRedirect
import workspace_tools as studio


def request(url, token, payload=None, headers=None):
    req = Request(url, data=None if payload is None else json.dumps(payload).encode(),
                  headers={'Authorization':'Bearer ' + token, 'Content-Type':'application/json', **(headers or {})})
    try:
        with build_opener(NoRedirect()).open(req, timeout=15) as response:
            raw = response.read(1024 * 1024 + 1)
        if len(raw) > 1024 * 1024:
            raise ValueError()
        return json.loads(raw)
    except HTTPError as exc:
        raise RuntimeError(f'Google HTTP {exc.code}. Hesabı, API iznini ve kotayı kontrol et.') from None
    except (OSError, ValueError):
        raise RuntimeError('Google yanıtı okunamadı.') from None


def run(data, *, fallback_token=''):
    service = studio.field(data, 'service', 20)
    token = studio.field(data, 'token', 2000, False) or str(fallback_token or '').strip()
    if not token or not re.fullmatch(r'[A-Za-z0-9._~+/=-]+', token):
        raise ValueError('Geçerli bir Google erişim belirteci gir veya YouTube/Google hesabını kalıcı bağla.')
    target = studio.field(data, 'target', 600, False)
    end = datetime.now(timezone.utc).date() - timedelta(days=3)
    start = end - timedelta(days=27)
    if service == 'search':
        if not target.startswith(('https://', 'http://', 'sc-domain:')):
            raise ValueError('Search Console mülk adresini gir.')
        url = 'https://www.googleapis.com/webmasters/v3/sites/' + quote(target, safe='') + '/searchAnalytics/query'
        rows = request(url, token, {'startDate':str(start), 'endDate':str(end),
                       'dimensions':['query'], 'rowLimit':25}).get('rows', [])
        return {'headers':['Arama', 'Tıklama', 'Gösterim', 'TO', 'Konum'],
                'rows':[[row['keys'][0], row['clicks'], row['impressions'], row['ctr'], row['position']]
                        for row in rows], 'period':f'{start} – {end}'}
    if service == 'ads':
        customer = target.replace('-', '')
        manager = studio.field(data, 'manager', 14, False).replace('-', '')
        developer = studio.field(data, 'developer_token', 100)
        if not re.fullmatch(r'\d{10}', customer) or (manager and not re.fullmatch(r'\d{10}', manager)):
            raise ValueError('Google Ads müşteri ve yönetici kimliklerini kontrol et.')
        if not re.fullmatch(r'[A-Za-z0-9_-]+', developer):
            raise ValueError('Google Ads geliştirici belirtecini kontrol et.')
        headers = {'developer-token':developer}
        if manager:
            headers['login-customer-id'] = manager
        query = ('SELECT campaign.id, campaign.name, customer.currency_code, metrics.impressions, metrics.clicks, '
                 'metrics.cost_micros FROM campaign WHERE segments.date DURING LAST_30_DAYS '
                 'ORDER BY metrics.cost_micros DESC LIMIT 25')
        url = f'https://googleads.googleapis.com/v24/customers/{customer}/googleAds:search'
        results = request(url, token, {'query':query}, headers).get('results', [])
        return {'headers':['Kampanya', 'Gösterim', 'Tıklama', 'Harcama', 'Para birimi'],
                'rows':[[row['campaign']['name'], row['metrics'].get('impressions','0'),
                         row['metrics'].get('clicks','0'), int(row['metrics'].get('costMicros','0')) / 1000000,
                         row['customer']['currencyCode']] for row in results], 'period':'Son 30 gün'}
    if service == 'adsense':
        if not re.fullmatch(r'pub-\d{16}', target):
            raise ValueError('AdSense yayıncı kimliğini pub- ile başlayan biçimde gir.')
        params = urlencode([('dateRange','LAST_30_DAYS'), ('metrics','ESTIMATED_EARNINGS'),
                            ('metrics','IMPRESSIONS'), ('dimensions','DATE')])
        report = request(f'https://adsense.googleapis.com/v2/accounts/{target}/reports:generate?{params}', token)
        return {'headers':[item['name'] + (' (' + item['currencyCode'] + ')' if item.get('currencyCode') else '')
                            for item in report.get('headers', [])],
                'rows':[[cell['value'] for cell in row['cells']] for row in report.get('rows', [])],
                'period':'Son 30 gün · Tahmini kazanç'}
    if service == 'gmail':
        base = 'https://gmail.googleapis.com/gmail/v1/users/me/messages'
        params = urlencode({'labelIds':'INBOX', 'maxResults':5, 'q':target or 'newer_than:30d'})
        entries = request(base + '?' + params, token).get('messages', [])
        rows = []
        for entry in entries:
            identity = entry['id']
            if not re.fullmatch(r'[A-Za-z0-9_-]{1,128}', identity):
                continue
            fields = urlencode([('format','metadata'), *[('metadataHeaders', key)
                                for key in ('From', 'Subject', 'Date')]])
            message = request(base + '/' + identity + '?' + fields, token)
            headers = {item['name'].lower():item['value'] for item in message['payload'].get('headers', [])}
            rows.append([headers.get('from','')[:300], headers.get('subject','')[:500],
                         headers.get('date','')[:150], message.get('snippet','')[:800]])
        return {'headers':['Gönderen', 'Konu', 'Tarih', 'Önizleme'], 'rows':rows,
                'period':'Gelen kutusu · En çok 5 ileti'}
    raise ValueError('Google hizmetini seç.')
