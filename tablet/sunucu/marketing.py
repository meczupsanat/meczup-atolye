"""Local campaign plans, approvals and expense records."""
import json
from datetime import date
from decimal import Decimal
import re

from workspace_tools import field, https_link, identifier, rows, stamp, work_row


METHODS = {
    'Kampanya Stratejisti': 'Hedef kitle, mesaj, mecra, takvim ve başarı ölçütü içeren kampanya öner. Organik ve ücretli kanallar için ayrı varsayımlar yaz. Marka konumu, içerik, e-posta ve açılış sayfası uyumunu değerlendir.',
    'SEO ve GEO Uzmanı': 'SEO ve üretken arama görünürlüğünü ayrı değerlendir. Başlık, arama niyeti, kaynak kalitesi ve ölçüm öner. Görünürlük garantisi verme.',
    'ASO ve Mobil Reklam Uzmanı': 'Mağaza adı, açıklaması, görselleri ve dönüşüm deneylerini planla. Mobil edinim kampanyasının hedefini, olaylarını ve ölçümünü öner.',
    'Reklam ve Bütçe Uzmanı': 'Mecra bütçesi, harcama üst sınırı ve ölçülebilir durdurma eşiği öner. Test varyantı, UTM ve dönüşüm ölçümü öner. Harcama kaydı ya da hesap erişimi uydurma.',
    'AdSense ve Gelir Uzmanı': 'Reklam harcamasını yayıncı gelirinden ayır. AdSense ve YouTube gelir verisi için kaynak, dönem ve doğrulama adımı öner.',
    'Tanıtım İş Birlikleri Uzmanı': 'Potansiyel ortak, karşılıklı katkı, teslim ve duyuru koşullarını değerlendir. Gönderilmeye hazır bir taslak önerebilirsin.',
}
AREAS = ('Genel kampanya', 'SEO / GEO', 'ASO', 'Mobil uygulama reklamı', 'Ücretli reklam',
         'AdSense / gelir', 'Tanıtım iş birliği', 'Kitle ve marka', 'E-posta / bülten',
         'Açılış sayfası / dönüşüm', 'Ölçüm / UTM / deney')


def initialize(db):
    db.executescript("""
        CREATE TABLE IF NOT EXISTS campaigns (
            id TEXT PRIMARY KEY, work TEXT NOT NULL REFERENCES works(id),
            title TEXT NOT NULL, area TEXT NOT NULL, goal TEXT NOT NULL,
            audience TEXT NOT NULL, channel TEXT NOT NULL, metric TEXT NOT NULL,
            plan TEXT NOT NULL, partner TEXT NOT NULL, url TEXT NOT NULL,
            currency TEXT NOT NULL, budget INTEGER NOT NULL,
            starts TEXT NOT NULL, ends TEXT NOT NULL, status TEXT NOT NULL, created TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS campaign_events (
            id TEXT PRIMARY KEY, campaign TEXT NOT NULL REFERENCES campaigns(id),
            kind TEXT NOT NULL, note TEXT NOT NULL, amount INTEGER NOT NULL, created TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS campaign_history ON campaign_events(campaign, created);
    """)


def amount(data, key):
    raw = field(data, key, 18)
    if not re.fullmatch(r'\d{1,10}([.,]\d{1,2})?', raw):
        raise ValueError('Tutarı en fazla iki ondalık basamakla gir.')
    return int(Decimal(raw.replace(',', '.')) * 100)


def day(data, key):
    raw = field(data, key, 10, False)
    return date.fromisoformat(raw).isoformat() if raw else ''


def save(db, data):
    work = field(data, 'work', 32)
    # Work-level marketing access is explicit for new and existing works.
    if 'marketing' not in json.loads(work_row(db, work)['rooms']):
        raise ValueError('Önce esere Reklam ve Pazarlama Odası erişimi ver.')
    area = field(data, 'area', 40)
    if area not in AREAS:
        raise ValueError('Kampanya alanını seç.')
    currency = field(data, 'currency', 3)
    if currency not in ('TRY', 'USD', 'EUR'):
        raise ValueError('Para birimini seç.')
    starts, ends = day(data, 'starts'), day(data, 'ends')
    if starts and ends and starts > ends:
        raise ValueError('Bitiş tarihi başlangıçtan önce olamaz.')
    entry = identifier()
    db.execute('INSERT INTO campaigns VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)', (
        entry, work, field(data, 'title', 120), area, field(data, 'goal', 700), field(data, 'audience', 250, False),
        field(data, 'channel', 180, False), field(data, 'metric', 250), field(data, 'plan', 3000, False),
        field(data, 'partner', 180, False), https_link(data), currency, amount(data, 'budget'),
        starts, ends, 'Onay bekliyor', stamp()))
    event(db, entry, 'Taslak oluşturuldu')
    return entry


def event(db, campaign, kind, note='', value=0):
    db.execute('INSERT INTO campaign_events VALUES (?,?,?,?,?,?)', (identifier(), campaign, kind, note, value, stamp()))


def change(db, data):
    entry = field(data, 'id', 32)
    row = db.execute('SELECT c.*, w.rooms FROM campaigns c JOIN works w ON w.id=c.work WHERE c.id=?', (entry,)).fetchone()
    if not row or 'marketing' not in json.loads(row['rooms']):
        raise ValueError('Kampanya bulunamadı veya oda erişimi kaldırıldı.')
    action = field(data, 'action', 20)
    transitions = {'approve': ('Onay bekliyor', 'Plan onaylandı'),
                   'reject': ('Onay bekliyor', 'Reddedildi'),
                   'close': ('Plan onaylandı', 'Kapandı')}
    if action in transitions:
        previous, following = transitions[action]
        if row['status'] != previous:
            raise ValueError('Kampanya durumu değişti. Kartı yeniden aç.')
        if action == 'approve':
            import opportunity_campaigns
            opportunity_campaigns.require_plan_review(db, entry)
        db.execute('UPDATE campaigns SET status=? WHERE id=?', (following, entry))
        event(db, entry, following)
        return
    if row['status'] != 'Plan onaylandı' or action not in ('spend', 'revenue', 'result'):
        raise ValueError('Harcama, gelir veya sonuç girmek için açık ve onaylanmış plan gerekli.')
    note = field(data, 'note', 1000)
    if action == 'result':
        event(db, entry, 'Sonuç kaydı', note)
        return
    value = amount(data, 'amount')
    if value <= 0:
        raise ValueError('Tutar sıfırdan büyük olmalı.')
    if action == 'revenue':
        event(db, entry, 'Gelir kaydı', note, value)
        return
    spent = db.execute("SELECT COALESCE(SUM(amount),0) FROM campaign_events WHERE campaign=? AND kind!='Gelir kaydı'", (entry,)).fetchone()[0]
    # The ledger records actuals even if they exceeded the plan; it never spends money.
    event(db, entry, 'Bütçe aşımı · Harcama kaydı' if spent + value > row['budget'] else 'Harcama kaydı', note, value)


def listing(db):
    records = rows(db.execute("""
        SELECT c.*, w.title AS work_title, w.rooms
        FROM campaigns c JOIN works w ON w.id=c.work
        ORDER BY c.created DESC
    """))
    records = [record for record in records if 'marketing' in json.loads(record.pop('rooms'))]
    history = {}
    for item in rows(db.execute('SELECT * FROM campaign_events ORDER BY created DESC')):
        history.setdefault(item['campaign'], []).append(item)
    for record in records:
        record['events'] = history.get(record['id'], [])
        record['revenue'] = sum(item['amount'] for item in record['events'] if item['kind'] == 'Gelir kaydı')
        record['spent'] = sum(item['amount'] for item in record['events']) - record['revenue']
        import opportunity_campaigns
        link = db.execute('SELECT job FROM opportunity_campaigns WHERE campaign=?', (record['id'],)).fetchone()
        record['opportunity'] = opportunity_campaigns.job_context(db, link[0]) if link else None
        import kampanya_sonuc
        record['result_state'] = kampanya_sonuc.card_state(db, record['id'])  # M22
        record['learnings'] = [item for item in opportunity_campaigns.work_context(db, record['work'])['learnings']
                               if item['campaign'] == record['id']] if link else []
    return {'entries': records, 'areas': AREAS}
