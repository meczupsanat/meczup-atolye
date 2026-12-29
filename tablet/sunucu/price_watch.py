"""D14(c) — yeni model fiyatı elle yazılmaz: Atölye resmî fiyat sayfasını okur, karşılaştırır, fark varsa sorar.

S27'de "elle kalan tek iş" yeni fiyatı ``model_usage.RATES``'e yazmaktı. Artık haftada bir (ve canlı listede fiyatı
doğrulanmamış model varken günde bir) resmî Gemini API fiyat sayfası okunur (0 token, düz HTTP). Sayfadaki standart
(ücretli katman, ≤200k bağlam) giriş/çıkış fiyatı Atölye'nin bildiğinden farklıysa ya da model hiç bilinmiyorsa Bugün'de
tek satır: "Resmî fiyat … · Kaydedeyim mi?" — Kaydet sahibin kararıdır (S2: para ile ilgili). Onaylanan fiyat
``model_price_overrides``'a yazılır ve bütçe hesabına hemen girer. Sayfa okunamazsa sessiz kalınır (eski temkinli
"ailesinin en pahalısı" kuralı sürer).
"""
import html as _html
import json
import re
from datetime import datetime, timedelta, timezone

import model_catalog
import model_usage
import workspace_tools as studio

SOURCE = model_usage.PRICING_SOURCE
MODEL = re.compile(r'\b(gemini-(?:[0-9][0-9a-z.\-]*[0-9a-z]|helium))\b')
MONEY = re.compile(r'\$\s?([0-9]+(?:[.,][0-9]+)?)')
WEEK, DAY = timedelta(days=7), timedelta(days=1)


def _text(page):
    page = re.sub(r'(?is)<(script|style)\b.*?</\1>', ' ', page or '')
    return ' '.join(_html.unescape(re.sub(r'<[^>]+>', ' ', page)).split())


def parse(page):
    """Model kimliği → (giriş, çıkış) 1M token başına sent. Model adından sonraki ilk "Input/Giriş" ve
    "Output/Çıkış" etiketli dolar tutarları alınır; bulunamayan model listeye girmez. Ücretsiz katmanın
    "Free of charge" satırı tutar içermediği için atlanır, ücretli satır okunur."""
    text = _text(page)
    marks = [(m.start(), m.group(1)) for m in MODEL.finditer(text)]
    prices = {}
    for index, (start, model) in enumerate(marks):
        if model in prices or model.endswith(('-latest',)):
            continue
        end = next((pos for pos, other in marks[index + 1:] if other != model), len(text))
        segment = text[start:end]
        found = []
        for label in (r'(?:input|giriş)', r'(?:output|çıkış)'):
            hit = re.search(label + r'[^$]{0,160}?' + MONEY.pattern, segment, re.I)
            found.append(float(hit.group(1).replace(',', '.')) if hit else None)
        if None not in found:
            prices[model] = (round(found[0] * 100, 2), round(found[1] * 100, 2))
    return prices


RETRY_FIRST, RETRY_MAX = timedelta(hours=1), DAY


def due(db, now=None, unverified=False):
    now = now or datetime.now(timezone.utc)
    retry = db.execute("SELECT value FROM price_watch_state WHERE key='retry_at'").fetchone()
    if retry and now < datetime.fromisoformat(retry[0]):
        return False  # L15: başarısız denetimden sonra aralık açılır, 5 dakikada bir yeniden denenmez
    row = db.execute("SELECT value FROM price_watch_state WHERE key='checked'").fetchone()
    if not row:
        return True
    last = datetime.fromisoformat(row[0])
    return now - last >= (DAY if unverified else WEEK)


def initialize(db):
    db.execute('CREATE TABLE IF NOT EXISTS price_watch_state (key TEXT PRIMARY KEY, value TEXT NOT NULL)')


def failed(db, now=None):
    """L15 (Tur 5 küçüğü): sayfa okunamadı. Sonraki deneme 1 saat, sonra 2, 4… en çok 1 gün sonra.
    Döner: (art arda başarısızlık sayısı, sonraki deneme zamanı)."""
    now = now or datetime.now(timezone.utc)
    row = db.execute("SELECT value FROM price_watch_state WHERE key='failures'").fetchone()
    count = (int(row[0]) if row else 0) + 1
    wait = min(RETRY_FIRST * (2 ** (count - 1)), RETRY_MAX)
    retry_at = now + wait
    for key, value in (('failures', str(count)), ('retry_at', retry_at.isoformat())):
        db.execute('INSERT INTO price_watch_state VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value',
                   (key, value))
    return count, retry_at


def compare(db, prices, models, now=None):
    """Canlı listedeki (ya da Atölye'nin fiyat tablosundaki) modeller için fark varsa açık "price_offer" bildirimi.
    Aynı fiyat için daha önce "Hayır" denmişse yeniden sorulmaz."""
    now = now or datetime.now(timezone.utc)
    db.execute("INSERT INTO price_watch_state VALUES('checked',?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
               (now.isoformat(),))
    db.execute("DELETE FROM price_watch_state WHERE key IN ('failures','retry_at')")
    interesting = set(models or []) | set(model_usage.RATES) | set(model_usage.OVERRIDES)
    offers = []
    for model, (cin, cout) in sorted(prices.items()):
        if model not in interesting or model_catalog.role_of(model) is None:
            continue
        known = model_usage.OVERRIDES.get(model) or model_usage.RATES.get(model)
        if known and abs(known[0] - cin) < 0.01 and abs(known[1] - cout) < 0.01:
            continue
        payload = {'input': cin, 'output': cout, 'old': list(known) if known else None, 'source': SOURCE}
        refused = db.execute("SELECT payload FROM model_notices WHERE kind='price_offer' AND model=? AND state='seen'",
                             (model,)).fetchall()
        if any(json.loads(r[0]).get('input') == cin and json.loads(r[0]).get('output') == cout for r in refused):
            continue
        offers.append(model_catalog.note(db, 'price_offer', model, '', payload))
    return offers


def money(cents):
    return f'{cents / 100:.2f} $'.replace('.', ',')


def line(row):
    data = json.loads(row['payload'])
    old = data.get('old')
    have = f"bende {money(old[0])} / {money(old[1])}" if old else 'bende fiyatı yok, ailesinin en pahalısıyla sayılıyor'
    return (f"Resmî fiyat sayfası: {row['model']} · giriş {money(data['input'])} / çıkış {money(data['output'])} "
            f"(1M token; {have}). Kaydedeyim mi?")


def accept(db, identity):
    row = db.execute("SELECT * FROM model_notices WHERE id=? AND kind='price_offer' AND state='open'",
                     (identity,)).fetchone()
    if not row:
        raise ValueError('Kaydedilecek fiyat önerisi bulunamadı.')
    data = json.loads(row['payload'])
    db.execute('INSERT INTO model_price_overrides VALUES(?,?,?,?,?) ON CONFLICT(model) DO UPDATE SET '
               'input_cents=excluded.input_cents, output_cents=excluded.output_cents, source=excluded.source, '
               'approved=excluded.approved', (row['model'], data['input'], data['output'], data['source'], studio.stamp()))
    db.execute("UPDATE model_notices SET state='accepted', updated=? WHERE id=?", (studio.stamp(), identity))
    model_usage.load_overrides(db)
    return {'ok': True, 'model': row['model'], 'rate': [data['input'], data['output']]}
