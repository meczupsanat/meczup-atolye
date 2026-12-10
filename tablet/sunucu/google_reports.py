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


# ------------------------------------------------------------------ M21-d: bağlı hesaptan kendiliğinden
# Sahip (9 Aralık): her seferinde belirteç isteyen form otomasyona ters. Raporlar bağlı Google hesabından
# (YouTube/Google kaydı, gizli kasa) kendiliğinden gelir: mülk/hesap listesi API'den bulunur, günde en çok bir kez
# yenilenir, son hâli saklanır; ekran açılınca bayatsa yenilenir; sohbette "Search Console raporu" denince getirilir.
# Google Ads geliştirici belirteci Google'ın kişiye verdiği ayrı bir anahtardır: bir kez kasaya yazılır.

SERVICES = {'search': 'Search Console', 'adsense': 'AdSense', 'ads': 'Google Ads', 'gmail': 'Gmail gelen kutusu'}
STALE_HOURS = 20
MAX_TARGETS = 3
ADS_SECRET = 'google_ads'


def initialize(db):
    db.executescript("""
        CREATE TABLE IF NOT EXISTS google_report_latest(
            service TEXT NOT NULL, target TEXT NOT NULL, period TEXT NOT NULL, headers TEXT NOT NULL,
            rows TEXT NOT NULL, created TEXT NOT NULL, PRIMARY KEY(service, target));
        CREATE TABLE IF NOT EXISTS google_report_state(
            service TEXT PRIMARY KEY, note TEXT NOT NULL, checked TEXT NOT NULL);
    """)


def ads_config(folder):
    import secret_store
    saved = secret_store.get_secret(folder, ADS_SECRET)
    return saved if isinstance(saved, dict) and saved.get('developer_token') else None


def ads_remember(folder, data):
    """Elle sorguda verilen Ads geliştirici belirteci ve müşteri kimliği başarılı sorgudan sonra bir kez saklanır."""
    import secret_store
    developer = str(data.get('developer_token') or '').strip()
    if not developer:
        return
    secret_store.put_secret(folder, ADS_SECRET, {
        'developer_token': developer, 'customer': str(data.get('target') or '').replace('-', ''),
        'manager': str(data.get('manager') or '').replace('-', '')})


def discover(service, token, folder=None):
    """Bağlı hesabın erişebildiği mülk/hesaplar (yalnız okuma)."""
    if service == 'search':
        sites = request('https://www.googleapis.com/webmasters/v3/sites', token).get('siteEntry', [])
        return [s['siteUrl'] for s in sites if s.get('permissionLevel') != 'siteUnverifiedUser'][:MAX_TARGETS]
    if service == 'adsense':
        accounts = request('https://adsense.googleapis.com/v2/accounts', token).get('accounts', [])
        return [a['name'].split('/')[-1] for a in accounts if re.fullmatch(r'accounts/pub-\d{16}', a.get('name', ''))][:MAX_TARGETS]
    if service == 'ads':
        conf = ads_config(folder) if folder else None
        return [conf['customer']] if conf and re.fullmatch(r'\d{10}', conf.get('customer', '')) else []
    if service == 'gmail':
        return ['']
    return []


def _waiting(db, service, note, now):
    db.execute('INSERT OR REPLACE INTO google_report_state VALUES(?,?,?)', (service, note, now.isoformat()))


def refresh(database, folder, *, only='', force=False, now=None):
    """Bayat (ya da istenen) hizmetleri bağlı hesaptan yeniler. Ağ çağrıları veritabanı işlemi dışında. Döner: yenilenen sayı."""
    import dis_servisler
    from oauth_refresh import ConnectionRequired
    now = now or datetime.now(timezone.utc)
    stale = (now - timedelta(hours=STALE_HOURS)).isoformat()
    done = 0
    for service in ([only] if only else SERVICES):
        with database() as db:
            initialize(db)
            last = db.execute('SELECT checked FROM google_report_state WHERE service=?', (service,)).fetchone()
            if not force and last and last[0] > stale:
                continue
            try:
                token = dis_servisler.google_token(db, folder, 'gmail_read' if service == 'gmail' else service)
            except ConnectionRequired as exc:
                _waiting(db, service, str(exc), now)
                continue
            except (ValueError, RuntimeError):
                _waiting(db, service, 'Google bağlantısı okunamadı.', now)
                continue
        conf = ads_config(folder) if service == 'ads' else None
        try:
            targets = discover(service, token, folder)
            if not targets:
                note = ('Google Ads geliştirici belirteci yok.' if service == 'ads'
                        else f'Bağlı hesapta {SERVICES[service]} mülkü ya da hesabı bulunamadı.')
                with database() as db:
                    _waiting(db, service, note, now)
                continue
            reports = []
            for target in targets:
                data = {'service': service, 'target': target}
                if conf:
                    data.update(developer_token=conf['developer_token'], manager=conf.get('manager', ''))
                reports.append((target, run(data, fallback_token=token)))
        except (RuntimeError, ValueError, KeyError, IndexError, TypeError) as exc:
            with database() as db:
                _waiting(db, service, str(exc) if isinstance(exc, (RuntimeError, ValueError)) else
                         'Google raporunun biçimi okunamadı.', now)
            continue
        with database() as db:
            db.execute('DELETE FROM google_report_latest WHERE service=?', (service,))
            for target, report in reports:
                db.execute('INSERT INTO google_report_latest VALUES(?,?,?,?,?,?)',
                           (service, target, report['period'], json.dumps(report['headers'], ensure_ascii=False),
                            json.dumps(report['rows'], ensure_ascii=False), now.isoformat()))
            _waiting(db, service, '', now)
        done += 1
    return done


def latest(db):
    """Ekran ve sohbet için son raporlar ve bekleyen hizmetlerin tek satırlık nedeni."""
    initialize(db)
    items = []
    for row in db.execute('SELECT * FROM google_report_latest ORDER BY service, target'):
        items.append({'service': row['service'], 'label': SERVICES.get(row['service'], row['service']),
                      'target': row['target'], 'period': row['period'], 'headers': json.loads(row['headers']),
                      'rows': json.loads(row['rows']), 'created': row['created']})
    waiting = [{'service': r['service'], 'label': SERVICES.get(r['service'], r['service']), 'note': r['note']}
               for r in db.execute("SELECT * FROM google_report_state WHERE note!='' ORDER BY service")]
    return {'items': items, 'waiting': waiting}


SERVICE_WORDS = (('search', ('search console', 'arama', 'seo', 'sorgu')), ('adsense', ('adsense', 'gelir', 'kazanç', 'kazanc')),
                 ('ads', ('google ads', 'reklam', 'kampanya harcama')), ('gmail', ('gmail', 'posta', 'gelen kutusu', 'e-posta')))


def service_from(text):
    low = str(text or '').lower()
    for service, words in SERVICE_WORDS:
        if any(word in low for word in words):
            return service
    return ''


def summary(report_items, service):
    """Sohbet için kısa özet: hizmet başına ilk üç satır."""
    picked = [i for i in report_items if i['service'] == service]
    if not picked:
        return ''
    lines = []
    for item in picked:
        head = item['label'] + (f' · {item["target"]}' if item['target'] else '') + f' ({item["period"]})'
        if not item['rows']:
            lines.append(head + ': kayıt yok.')
            continue
        top = '; '.join(' · '.join(str(cell) for cell in row[:3]) for row in item['rows'][:3])
        lines.append(f'{head}: {top}.')
    return '\n'.join(lines)
