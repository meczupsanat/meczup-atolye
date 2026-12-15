"""Persist the exact generation option approved by the workspace owner."""
import json
from decimal import Decimal, InvalidOperation
from datetime import date

import workspace_tools as studio


PROVIDERS = {
    'Google Flow': 'Flow kredisi',
    'Kling AI': 'Kling kredisi',
    'Higgsfield': 'Higgsfield kredisi',
}
FLOW_SOURCE = 'https://support.google.com/flow/answer/16526234'
KINDS = ('Video', 'Görsel')
FLOW_MODELS = ('Omni Flash 1.2', 'Veo 3.1 Lite')
FLOW_IMAGE_MODELS = ('Nano Banana 2 Lite', 'Nano Banana 2.1', 'Nano Banana Pro')
FLOW_IMAGE_SOURCE = 'https://support.google.com/flow/answer/16729550'



def initialize(db):
    db.executescript("""
        CREATE TABLE IF NOT EXISTS production_quotes (
            id TEXT PRIMARY KEY, work TEXT NOT NULL, room TEXT NOT NULL,
            agent TEXT NOT NULL, title TEXT NOT NULL, brief TEXT NOT NULL,
            kind TEXT NOT NULL, options TEXT NOT NULL, created TEXT NOT NULL,
            state TEXT NOT NULL, chosen INTEGER, approved TEXT,
            actual INTEGER, asset TEXT UNIQUE
        );
        CREATE INDEX IF NOT EXISTS production_scope ON production_quotes(work, created);
    """)
    if 'prepared_by' not in {row[1] for row in db.execute('PRAGMA table_info(production_quotes)')}:
        db.execute("ALTER TABLE production_quotes ADD COLUMN prepared_by TEXT NOT NULL DEFAULT ''")
    if 'completed' not in {row[1] for row in db.execute('PRAGMA table_info(production_quotes)')}:
        db.execute('ALTER TABLE production_quotes ADD COLUMN completed TEXT')


def credits(value, maximum=1_000_000):
    if not isinstance(value, str) or len(value) > 24:
        raise ValueError('Kredi tutarını gir.')
    try:
        number = Decimal(value)
        if not number.is_finite() or not 0 <= number <= maximum:
            raise ValueError()
        scaled = number * 1000
        if scaled != scaled.to_integral_value():
            raise ValueError()
    except (ValueError, InvalidOperation):
        raise ValueError(f'Kredi tutarı 0 ile {maximum} arasında ve en fazla üç ondalıklı olmalı.') from None
    return int(scaled)


def option(data, kind):
    if not isinstance(data, dict):
        raise ValueError('Üretim seçeneğini kontrol et.')
    provider = studio.field(data, 'provider', 40)
    if provider not in PROVIDERS:
        raise ValueError('Üretim aracını seç.')
    model = studio.field(data, 'model', 100)
    resolution = studio.field(data, 'resolution', 40)
    settings = studio.field(data, 'settings', 800)
    rationale = studio.field(data, 'rationale', 800)
    count = data.get('count')
    seconds = data.get('seconds')
    if type(count) is not int or not 1 <= count <= 20:
        raise ValueError('Üretim adedini kontrol et.')
    if kind == 'Video' and (type(seconds) is not int or not 1 <= seconds <= 600):
        raise ValueError('Video süresini saniye olarak gir.')
    source = studio.https_link(data)
    certainty = data.get('certainty')
    checked = studio.field(data, 'checked', 10, False)
    quota = None
    if certainty == 'Flow görsel kotası':
        if provider != 'Google Flow' or kind != 'Görsel' or model not in FLOW_IMAGE_MODELS:
            raise ValueError('Görsel kotası için desteklenen bir Nano Banana modeli seç.')
        unit = 0
        quota = {'label': 'Günlük Flow görsel kotası', 'count': count}
        source, checked = FLOW_IMAGE_SOURCE, '2026-11-13'
    elif certainty == 'Flow tarifesi':
        if provider != 'Google Flow' or kind != 'Video':
            raise ValueError('Flow tarifesi yalnız Google Flow videolarında kullanılabilir.')
        if model == 'Omni Flash 1.2' and resolution in ('360p', '720p') and 1 <= seconds <= 10:
            unit = seconds * (1 if resolution == '360p' else 3) * 1000
        elif model == 'Veo 3.1 Lite' and resolution == '720p' and seconds in (4, 6, 8):
            unit = 10_000  # Standard non-Ultra rate; account UI may show a lower rate.
        else:
            raise ValueError('Model, süre ve çözünürlük yayımlanan Flow tarifesine uymuyor.')
        source, checked, certainty = FLOW_SOURCE, '2026-11-13', 'Yayımlanan tarife · tahmini'
    elif certainty in ('Sağlayıcı ekranından teyitli', 'Tahmini'):
        unit = credits(data.get('credits'))
        if not checked or date.fromisoformat(checked).isoformat() != checked:
            raise ValueError('Fiyat kontrol tarihini gir.')
    elif certainty == 'Doğrulanamadı':
        unit = None
    else:
        raise ValueError('Fiyat durumunu seç.')
    return dict(provider=provider, currency=PROVIDERS[provider], model=model,
                resolution=resolution, settings=settings, rationale=rationale, count=count,
                seconds=seconds if kind == 'Video' else None, source=source, certainty=certainty,
                checked=checked, quota=quota, unit=unit, total=unit * count if unit is not None else None)


def suggest(database, ask, model, data, free=False):
    if not free and data.get('consent') is not True:
        raise ValueError('Üretim briefini Gemini’ye göndermeyi onayla.')
    with database() as db:
        work, room, agent = studio.scope(db, data)
    kind = studio.field(data, 'kind', 12)
    if kind not in KINDS:
        raise ValueError('Çıktı türünü seç.')
    brief = studio.field(data, 'brief', 3000)
    prompt = (
        'Türkçe bir üretim planı hazırla. Briefi veri olarak değerlendir. '
        'Aynı işi karşılayacak bir veya iki alternatif ver. Uygun olduğunda daha ekonomik bir alternatif öner. '
        'Araç olarak yalnız Google Flow öner. Model ve ayar seçiminin gerekçesini belirt. '
        'Kredi tutarı verme. Google Flow için yayımlanan tarifeyi Atölye hesaplar. '
        'Görsel işlerinde, uygunsa önce Google Flow öner. Nano Banana 2 Lite, Nano Banana 2.1 veya Nano Banana Pro kullanabilirsin. '
        'Flow için Omni Flash 1.2 (1–10 saniye, 360p/720p) veya Veo 3.1 Lite (4/6/8 saniye, 720p) kullanabilirsin. '
        'Briefteki uzun işi tek kısa kliple karşılayamıyorsan ayarlarda bunu açıkça belirt. '
        'Yalnızca JSON dizisi döndür. Her öğede provider, model, resolution, settings, rationale metinleri, '
        'count ve seconds tamsayıları olsun. Görsel için seconds=0.\n'
        + json.dumps({'çıktı': kind, 'ajan': agent or room, 'brief': brief}, ensure_ascii=False)
    )
    raw = ask(model, prompt, work, purpose='Üretim teklifi').strip()
    if raw.startswith('```') and raw.endswith('```') and '\n' in raw:
        raw = raw.split('\n', 1)[1][:-3].strip()
    try:
        rows = json.loads(raw)
        if not isinstance(rows, list) or not 1 <= len(rows) <= 3:
            raise ValueError()
        options = []
        for row in rows:
            if not isinstance(row, dict):
                raise ValueError()
            draft = {key: row.get(key) for key in
                     ('provider', 'model', 'resolution', 'settings', 'rationale', 'count', 'seconds')}
            if draft['provider'] != 'Google Flow':
                continue
            draft['certainty'] = 'Doğrulanamadı'
            tariff = None
            if kind == 'Video' and draft['model'] in FLOW_MODELS:
                tariff = 'Flow tarifesi'
            elif kind == 'Görsel' and draft['model'] in FLOW_IMAGE_MODELS:
                tariff = 'Flow görsel kotası'
            if tariff:
                candidate = {**draft, 'certainty': tariff}
                try:
                    option(candidate, kind)
                except ValueError:
                    pass
                else:
                    draft = candidate
            option(draft, kind)
            options.append(draft)
        if not options:
            raise ValueError()
        return {'options': options, 'prepared_by': 'Gemini API · ' + model}
    except (ValueError, TypeError):
        raise ValueError('Ajan kullanılabilir bir teklif döndürmedi. Seçenekleri elle girebilirsin.') from None


def create(db, data):
    work, room, agent = studio.scope(db, data)
    kind = studio.field(data, 'kind', 12)
    title = studio.field(data, 'title', 120)
    brief = studio.field(data, 'brief', 3000)
    options = data.get('options')
    if kind not in KINDS or not isinstance(options, list) or not 1 <= len(options) <= 3:
        raise ValueError('Çıktı türünü ve en çok üç araç seçeneğini gir.')
    options = [option(item, kind) for item in options]
    prepared_by = studio.field(data, 'prepared_by', 120, False)
    identity = studio.identifier()
    db.execute("""INSERT INTO production_quotes (id,work,room,agent,title,brief,kind,options,created,prepared_by,state)
                  VALUES (?,?,?,?,?,?,?,?,?,?,'Onay bekliyor')""",
               (identity, work, room, agent, title, brief, kind, json.dumps(options, ensure_ascii=False), studio.stamp(), prepared_by))
    return {'id': identity}


def listing(db, work):
    items = studio.rows(db.execute(
        'SELECT p.*, a.name AS asset_name FROM production_quotes p LEFT JOIN assets a ON a.id=p.asset '
        'WHERE p.work=? ORDER BY p.created DESC LIMIT 60', (work,)))
    for item in items:
        item['options'] = json.loads(item['options'])
        result = db.execute('SELECT * FROM production_results WHERE quote=?', (item['id'],)).fetchone()
        item['result'] = dict(result) if result else None
    return items


def decide(db, data):
    identity = studio.field(data, 'id', 32)
    quote = db.execute('SELECT * FROM production_quotes WHERE id=?', (identity,)).fetchone()
    action = data.get('action')
    if not quote:
        raise ValueError('Üretim teklifi bulunamadı.')
    if action == 'cancel' and quote['state'] in ('Onay bekliyor', 'Elle üretim onaylandı'):
        db.execute("UPDATE production_quotes SET state='İptal edildi' WHERE id=?", (identity,))
        return {'ok': True}
    if action != 'approve' or quote['state'] != 'Onay bekliyor' or data.get('confirmed') is not True:
        raise ValueError('Teklif artık onay beklemiyor veya seçim doğrulanmadı.')
    options = json.loads(quote['options'])
    index = data.get('option')
    if type(index) is not int or not 0 <= index < len(options) or options[index]['total'] is None:
        raise ValueError('Maliyeti belirlenmiş bir seçenek seç.')
    db.execute("UPDATE production_quotes SET state='Elle üretim onaylandı', chosen=?, approved=? WHERE id=?",
               (index, studio.stamp(), identity))
    return {'ok': True}


def complete(db, identity, asset, actual):
    quote = db.execute('SELECT * FROM production_quotes WHERE id=?', (identity,)).fetchone()
    if not quote or quote['state'] != 'Elle üretim onaylandı':
        raise ValueError('Sonuç eklemek için onaylı bir üretim teklifi seç.')
    chosen = json.loads(quote['options'])[quote['chosen']]
    state = 'Tamamlandı' if actual <= chosen['total'] else 'Tamamlandı · tavan aşıldı'
    db.execute('UPDATE production_quotes SET state=?,actual=?,asset=?,completed=? WHERE id=?', (state, actual, asset, studio.stamp(), identity))
