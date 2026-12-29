"""Local model usage ledger, in millionths of a US dollar."""

from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
import hashlib
import json
import threading

import workspace_tools as studio


# S27: Güncel ücretli tarifeler, 1M token başına **USD sentı** (ör. 30 = 0,30 $). Kaynak ve tarih aşağıda.
# Eski kimlikler (Gemini 2.0/2.5, kapanan önizlemeler, -latest takma adları) kaldırıldı; listede olmayan
# yeni bir model ailesinin (rolünün) en pahalı bilinen fiyatıyla sayılır ve Bugün'de bildirilir.
RATES = {
    'gemini-3.5-flash-lite': (30, 250),
    'gemini-3.1-flash-lite': (25, 150),
    'gemini-3.8-flash': (150, 750),
    'gemini-3.6-flash': (150, 750),
    'gemini-3.1-pro-preview': (200, 1200),
    # Gemini 4 (GA: Argon 13 Ekim, Carbon 10 Kasım, Hydrogen 12 Kasım, Neon 18 Kasım 2026).
    'gemini-4-neon': (300, 1500),
    'gemini-4-argon': (400, 2000),
    'gemini-4-carbon': (400, 2000),
    # Ücretli 1,50 $ / 7,50 $; ücretsiz katmanda hız sınırıyla 0 $ (6q-H).
    'gemini-4-hydrogen': (150, 750),
    'gemini-helium': (150, 750),  # 18 Aralık 2026; Hydrogen'le aynı fiyat, o da ücretsiz katmanda
    # TTS: metin girdisi / ses çıktısı. Cloud TTS sayfası 1 Ocak 2027'den iki katını yazıyor (temkinli).
    'gemini-3.8-flash-tts': (100, 1800),
    'gemini-3.8-flash-lite-tts': (100, 1200),
}
# Tanıtım fiyatları: (bitiş, tarife). Bitişten sonra RATES geçerli.
PROMOTIONS = {
    'gemini-3.8-flash': ('2027-01-01', (75, 375)),
    'gemini-3.6-flash': ('2027-01-01', (75, 375)),
    'gemini-3.8-flash-tts': ('2027-01-01', (50, 900)),
    'gemini-3.8-flash-lite-tts': ('2027-01-01', (50, 600)),
}
LONG_CONTEXT = {'gemini-3.1-pro-preview': (200_000, (400, 1800))}
LYRIA_CLIP = 40_000
OUTPUT_LIMIT = 8192  # düşünme de bu sınırın içindedir; 1600 ile düşünen modelin yazısı yarıda kesiliyordu (Tur 2)
PRICING_SOURCE='https://ai.google.dev/gemini-api/docs/pricing/'
PRICING_CHECKED='2026-12-04'
PRICE_SOURCES = {
    'gemini-3.8-flash-tts': 'https://cloud.google.com/text-to-speech/pricing',
    'gemini-3.8-flash-lite-tts': 'https://cloud.google.com/text-to-speech/pricing',
    'gemini-3.6-flash': 'https://cloud.google.com/vertex-ai/generative-ai/pricing',
}
# Ses dökümü (yol haritası 4): resmî sayfa (2026-12-13 okundu) sesi çoğu modelde metinle aynı fiyatlıyor;
# ayrı ses girdisi fiyatı yazanlar burada (1M token başına USD sentı). Sahibe tarife sorulmaz.
AUDIO_INPUT = {'gemini-3.1-flash-lite': 50}
# Ajanlar/oda denetimi/odalar arası soru ücretsiz katmanda bu modelle çalışır (6q-H).
HYDROGEN = 'gemini-4-hydrogen'


def usage_note(free_tier, cached_tokens=None):
    """Defter notu. Yol haritası 25: Gemini'nin kendi önbelleğinden okuduğu giriş payı görünür olsun; ücret
    temkinli kalır (önbellek indirimi düşülmeden tam giriş fiyatıyla sayılır)."""
    parts = ['Ücretsiz katman (0 $).'] if free_tier else []
    if type(cached_tokens) is int and cached_tokens > 0:
        parts.append(f'Girişin {cached_tokens} tokenı önbellekten okundu.')
    return ' '.join(parts)


def _now():
    return datetime.now(timezone.utc)


# D14(c): sahibin onayladığı resmî fiyatlar (price_watch → Bugün "Kaydedeyim mi?" → Kaydet). RATES'in üstüne biner.
OVERRIDES = {}


def load_overrides(db):
    OVERRIDES.clear()
    if db.execute("SELECT 1 FROM sqlite_master WHERE name='model_price_overrides'").fetchone():
        for row in db.execute('SELECT model,input_cents,output_cents FROM model_price_overrides'):
            OVERRIDES[row[0]] = (row[1], row[2])
    return dict(OVERRIDES)


def _known(model, now=None):
    import model_catalog
    model = model_catalog.ayni(model)
    if model in OVERRIDES:
        return OVERRIDES[model]
    if model not in RATES:
        return None
    promo = PROMOTIONS.get(model)
    if promo and (now or _now()) < datetime.fromisoformat(promo[0]).replace(tzinfo=timezone.utc):
        return promo[1]
    return RATES[model]


def _family_max(model, now=None):
    import model_catalog
    role = model_catalog.role_of(model)
    if role is None:
        return None
    tts = role in ('tts', 'tts_lite')
    peers = [m for m in RATES if (model_catalog.role_of(m) == role) or
             (role == 'unknown' and model_catalog.role_of(m) not in ('tts', 'tts_lite'))]
    if not peers:
        peers = [m for m in RATES if (model_catalog.role_of(m) in ('tts', 'tts_lite')) == tts]
    # Temkinli: tanıtım fiyatı değil standart fiyat.
    rates = [RATES[m] for m in peers]
    return (max(r[0] for r in rates), max(r[1] for r in rates))


def audio_tariff(model, now=None):
    """Ses dökümü için bilinen tarife: ses_tarifesi tablosunun biçiminde (1M token başına milyonda bir USD)."""
    rate = rate_for(model, now)
    if rate is None:
        return None
    input_cents = max(rate[0], AUDIO_INPUT.get(model, 0))
    return {'model': model, 'input_rate': input_cents * 10000, 'output_rate': rate[1] * 10000,
            'source': PRICE_SOURCES.get(model, PRICING_SOURCE), 'checked': PRICING_CHECKED + 'T00:00:00+00:00',
            'known': True}


def rate_for(model, now=None):
    """Bilinen modelin güncel tarifesi; bilinmeyen Gemini modeli için ailesinin en pahalısı (temkinli)."""
    if not isinstance(model, str) or not model:
        return None
    return _known(model, now) or _family_max(model, now)


def is_priced(model):
    return rate_for(model) is not None


def price_verified(model):
    """Fiyatı kaynağıyla doğrulanmış mı (RATES'te)? Değilse Bugün'de "fiyatı doğrulanmadı"."""
    import model_catalog
    return model_catalog.ayni(model) in {*RATES, *OVERRIDES}


def free_limit_active(db, resource='gemini_free'):
    if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='orchestra_free_limits'").fetchone():
        return False
    row = db.execute('SELECT limit_units FROM orchestra_free_limits WHERE resource=?', (resource,)).fetchone()
    return bool(row and row[0] > 0)


def initialize(db):
    db.executescript("""
        CREATE TABLE IF NOT EXISTS model_price_overrides (
            model TEXT PRIMARY KEY, input_cents REAL NOT NULL, output_cents REAL NOT NULL,
            source TEXT NOT NULL, approved TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS model_budgets (
            work TEXT PRIMARY KEY, limit_micros INTEGER NOT NULL
        );
        CREATE TABLE IF NOT EXISTS model_usage (
            id TEXT PRIMARY KEY, work TEXT NOT NULL, subject TEXT NOT NULL,
            purpose TEXT NOT NULL, model TEXT NOT NULL, state TEXT NOT NULL,
            micros INTEGER, input_tokens INTEGER, output_tokens INTEGER,
            note TEXT NOT NULL, created TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS model_usage_scope ON model_usage(work, created);
    """)
    db.execute("UPDATE model_usage SET state='Belirsiz', note=? WHERE state='Çalışıyor'",
               ('Atölye çağrı sırasında kapandı. Sağlayıcıdaki kullanımı kontrol et.',))
    load_overrides(db)


def estimate(model, input_tokens, output_tokens):
    rates = rate_for(model)
    if not rates or any(type(n) is not int or not 0 <= n <= 10_000_000 for n in (input_tokens, output_tokens)):
        return None
    long = LONG_CONTEXT.get(model)
    if long and input_tokens > long[0]:
        rates = long[1]
    return (input_tokens * rates[0] + output_tokens * rates[1] + 99) // 100


def rate_fingerprint(model):
    values={'model':model,'input_million':estimate(model,1000000,0),
            'output_million':estimate(model,0,1000000),'output_limit':OUTPUT_LIMIT}
    return hashlib.sha256(json.dumps(values,sort_keys=True).encode()).hexdigest()


def budget(db, work):
    row = db.execute('SELECT limit_micros FROM model_budgets WHERE work=?', (work,)).fetchone()
    return row[0] if row else None


NO_CEILING = 1_000_000_000_000


def allowance(db, work):
    """L20 (Ö57, soru 7): eser başına model sınırı yok; bir işin önünde aylık bütçeden kalan vardır.
    Eskiden kaydedilmiş bir eser sınırı duruyorsa (Ayarlar'dan kaldırılana kadar) o geçerlidir."""
    cap = budget(db, work)
    if cap is not None:
        spent = db.execute("SELECT COALESCE(SUM(micros),0) FROM model_usage WHERE work=? AND state!='Bütçe bekliyor'",
                           (work,)).fetchone()[0]
        return max(0, cap - spent)
    import autonomy_policy
    status = autonomy_policy.budget_status(db)
    return max(0, status['cap_micros'] - status['spent_micros']) if status['cap_micros'] > 0 else NO_CEILING


def save_budget(db, data):
    work = studio.field(data, 'work', 32, False)
    if work:
        studio.work_row(db, work)
    amount = data.get('micros')
    if data.get('remove') is not True and (type(amount) is not int or not 0 <= amount <= 1_000_000_000_000):
        raise ValueError('Geçerli bir USD bütçesi gir.')
    if data.get('remove') is True:
        db.execute('DELETE FROM model_budgets WHERE work=?', (work,))
    else:
        db.execute('INSERT OR REPLACE INTO model_budgets VALUES (?,?)', (work, amount))
    return {'ok': True}


def record(db, identity, work, subject, purpose, model, state, micros, note='', created=''):
    db.execute('INSERT INTO model_usage VALUES (?,?,?,?,?,?,?,?,?,?,?)',
               (identity, work, subject, purpose, model, state, micros, None, None, note, created or studio.stamp()))


class BudgetExceeded(RuntimeError):
    """L5: aylık ücretli model bütçesi doldu; Meczup sahibe aşımı sorar (``butce_asimi``)."""


class KotaPayi(RuntimeError):
    """B2: arka plan sahibin ücretsiz payına girmez; iş sırasını bekler (hata değildir)."""


_ARKA = threading.local()


@contextmanager
def arka_plan():
    """Bu iş parçacığındaki ücretsiz çağrılar Atölye'nin kendiliğinden işidir (tarama, gündem, yorum, gece öğrenmesi). Sahibin
    sohbeti, verdiği iş ve "bakıp döneceğim" dönüşü buraya girmez."""
    before = getattr(_ARKA, 'on', False)
    _ARKA.on = True
    try:
        yield
    finally:
        _ARKA.on = before


NOT_PROCESSED = 'İşlenmedi'  # L5 (Ö46): 429/404 — istek işlenmedi, "Tamamlandı" sayılmaz


@contextmanager
def reserve(database, work, subject, purpose, model, maximum, *, required_cap=None, free_resource=None, now_iso=None):
    """Çağrıdan önce kayıt ve bütçe kapısı. ``maximum == 0`` ücretsiz katman çağrısıdır (L5): aylık ücretli
    tavana takılmaz, yalnız ücretsiz kaynak freni (%99) sayılır; ücretli çağrı o frene sayılmaz."""
    import math
    identity = studio.identifier()
    paid = maximum != 0
    over = False
    reason = ''
    now_str = now_iso or studio.stamp()
    with database() as db:
        db.execute('BEGIN IMMEDIATE')
        settle_uncertain(db)  # M3b-3: 24 saati geçen belirsiz kayıt elle teyit beklemeden kapanır
        cap = budget(db, work)
        if required_cap is not None and cap != required_cap:
            reason = 'Onaylanan model bütçesi değişti. Yeniden önizle.'
        elif cap is not None:
            spent, unknown = db.execute("""
                SELECT COALESCE(SUM(micros),0),
                       COALESCE(SUM(CASE WHEN micros IS NULL AND state!=? THEN 1 ELSE 0 END),0)
                FROM model_usage WHERE work=? AND state!='Bütçe bekliyor'
            """, (SETTLED, work)).fetchone()
            if cap == 0:
                reason = 'Model bütçesi sıfır. Ayarlar → Kurallar ve kurulum’dan sınırı kontrol et.'
            elif maximum is None:
                reason = 'Bu model isteğinin üst maliyeti hesaplanamadı.'
            elif unknown:
                reason = 'Tutarı belirsiz model kullanımı var; en geç 24 saatte kendiliğinden kapanır.'
            elif maximum > cap - spent:
                reason = 'Model bütçesi bu istek için yetersiz. Ayarlar → Kurallar ve kurulum’dan sınırı kontrol et.'
        # K4 Layer 2: Enforce monthly and per-work spending caps from autonomy_settings when no explicit model_budgets cap overrides
        # L5 (soru 7): eser başı tavan kalktı; yalnız aylık tavan (ücretli çağrıya) uygulanır.
        if not reason and paid and cap is None and db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='autonomy_settings'").fetchone():
            k4 = db.execute('SELECT * FROM autonomy_settings WHERE id=1').fetchone()
            if k4:
                k4 = dict(k4)
                m_cap = int(k4['layer2_monthly_cap_micros'] or 0)
                if m_cap > 0 and k4.get('overage_month') == now_str[:7]:
                    m_cap += max(0, int(k4.get('overage_extra_micros') or 0))  # S4 one-time owner overage
                est = maximum if (type(maximum) is int and maximum > 0) else 0
                if m_cap > 0:
                    month_spent = db.execute(
                        "SELECT COALESCE(SUM(micros),0) FROM model_usage WHERE created LIKE ? AND state NOT IN ('Bütçe bekliyor','cancelled')",
                        (now_str[:7] + '%',),
                    ).fetchone()[0]
                    if (est > 0 and month_spent + est > m_cap) or (month_spent >= m_cap and month_spent > 0):
                        reason = f"K4 aylık ücretli model üst sınırı (${m_cap / 1_000_000:.2f}) aşılıyor; sahip onayı gerekir."
                        over = True
        tracked = free_resource if free_resource is not None else (
            'gemini_free' if not paid and str(model or '').startswith('gemini-') else '')
        free_gemini, held, used, cap_units = tracked == 'gemini_free', '', 0, 0
        moment = datetime.fromisoformat(now_str)
        moment = moment if moment.tzinfo else moment.replace(tzinfo=timezone.utc)
        if not reason and tracked and db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='orchestra_free_limits'").fetchone():
            lim = db.execute('SELECT label, period, limit_units, used_units, updated FROM orchestra_free_limits WHERE resource=?', (tracked,)).fetchone()
            if lim:
                period = str(lim['period'] or 'daily').strip().lower()
                prev_u = str(lim['updated'] or '')
                reset = (
                    (period == 'daily' and prev_u[:10] and _day_key(tracked, prev_u) != _day_key(tracked, now_str))
                    or (period == 'monthly' and prev_u[:7] and prev_u[:7] != now_str[:7])
                    or (period == 'hourly' and prev_u[:13] and prev_u[:13] != now_str[:13])
                )
                used = 0 if reset else int(lim['used_units'])
                ceiling = max(1, math.floor(lim['limit_units'] * 0.99))
                cap_units = ceiling
                if used + 1 > ceiling and not (free_gemini and getattr(_ARKA, 'on', False)):
                    reason = f"{lim['label']} ücretsiz sınırının %99 tavanına ({ceiling}/{lim['limit_units']}) ulaşıldı; ücretliye taşmadan durduruldu."
        if free_gemini and (not reason or used + 1 > cap_units > 0):  # geri çevrilen sahip çağrısı da ihtiyaçtır, ölçüye girer
            import kota_saati
            if getattr(_ARKA, 'on', False):
                held = kota_saati.arka_plan_beklesin(db, model, cap_units, used, moment)
            else:
                kota_saati.sahip_cagirdi(db, model, moment)
        if not reason and not held and cap_units:
            db.execute('UPDATE orchestra_free_limits SET used_units=?, updated=? WHERE resource=?', (used + 1, now_str, tracked))
        if not held:
            record(db, identity, work, subject, purpose, model,
                   'Bütçe bekliyor' if reason else 'Çalışıyor', maximum, reason, now_str)
    if held:  # deftere satır yazılmaz: arka plan her turda yeniden dener
        raise KotaPayi(held)
    if reason:
        raise (BudgetExceeded if over else RuntimeError)(reason)
    try:
        yield identity
    finally:
        with database() as db:
            db.execute("UPDATE model_usage SET state='Belirsiz', note=? WHERE id=? AND state='Çalışıyor'",
                       ('Sağlayıcı kullanım bilgisi alınamadı. Tekrar denemeden önce kontrol et.', identity))


def _day_key(resource, stamp):
    """Günlük sayacın günü: Gemini ücretsiz kotası Pasifik gece yarısı yenilenir (L5 kota saati)."""
    if resource == 'gemini_free':
        try:
            import kota_saati
            moment = datetime.fromisoformat(stamp)
            return kota_saati.quota_day(moment if moment.tzinfo else moment.replace(tzinfo=timezone.utc))
        except ValueError:
            pass
    return stamp[:10]


def not_processed(database, identity, note):
    """L5 (Ö46): sağlayıcı isteği reddetti (429/404); ücret yok, kayıt "Tamamlandı" değil."""
    with database() as db:
        if '429' in note:
            _kota_say(db, identity, dolu=True)
        db.execute("UPDATE model_usage SET state=?, micros=0, note=? WHERE id=? AND state='Çalışıyor'",
                   (NOT_PROCESSED, note, identity))


def _kota_say(db, identity, *, dolu=False):
    """B2: ücretsiz Gemini çağrısının sonucu modelin günlük sayacına."""
    import kota_saati
    row = db.execute("SELECT model,micros,created FROM model_usage WHERE id=? AND state='Çalışıyor'", (identity,)).fetchone()
    if row and row[1] == 0 and str(row[0]).startswith('gemini-'):
        moment = datetime.fromisoformat(row[2])
        kota_saati.cagri_sonucu(db, row[0], moment if moment.tzinfo else moment.replace(tzinfo=timezone.utc), dolu=dolu)


def finish(database, identity, micros, input_tokens=None, output_tokens=None, note=''):
    with database() as db:
        _kota_say(db, identity)
        db.execute("""UPDATE model_usage SET state='Tamamlandı', micros=?, input_tokens=?,
                      output_tokens=?, note=? WHERE id=? AND state='Çalışıyor'""",
                   (micros, input_tokens, output_tokens, note, identity))


def reconcile(db, data):
    identity = studio.field(data, 'id', 32)
    amount = data.get('micros')
    if type(amount) is not int or not 0 <= amount <= 1_000_000_000_000:
        raise ValueError('Sağlayıcıda görülen tutarı USD olarak gir.')
    note = studio.field(data, 'note', 300)
    if not db.execute("""UPDATE model_usage SET state='Elle teyit edildi', micros=?, note=?
                         WHERE id=? AND state='Belirsiz'""", (amount, note, identity)).rowcount:
        raise ValueError('Bu model çağrısı teyit beklemiyor.')
    return {'ok': True}


SETTLED = 'Üst sınırla kapandı'
SETTLE_AFTER_HOURS = 24


def settle_uncertain(db, now=None):
    """M3b-3 (sahip, 21:35): "Teyidi kaydet" elle formu yerine Atölye'nin kendi kaydı.

    Sağlayıcı kullanımı okunamayan (Belirsiz) çağrı 24 saat sonra çağrıdan önce ayrılan üst sınırla
    kapanır: tutar harcanmış sayılır (bütçe tarafında ihtiyatlı; ayrılan tutar zaten bütçeden düşülmüştü).
    Tutarı bilinmeyen (micros NULL) kayıt da kapanır, tutar boş kalır; böyle kayıt yalnız bütçe sınırı yokken
    oluşabilir (sınır varken üst maliyeti hesaplanamayan çağrı hiç başlamaz), kapandıktan sonra bütçeyi kilitlemez."""
    now = now or datetime.now(timezone.utc)
    cutoff = (now - timedelta(hours=SETTLE_AFTER_HOURS)).isoformat(timespec='microseconds')
    return db.execute(
        "UPDATE model_usage SET state=?, note=? WHERE state='Belirsiz' AND created<=?",
        (SETTLED, 'Sağlayıcı kullanımı okunamadı; 24 saat sonra çağrıdan önce ayrılan üst sınır harcanmış sayıldı.',
         cutoff)).rowcount


SPENT_STATES = ('Tamamlandı', 'Elle teyit edildi', SETTLED)


def management(db):
    settle_uncertain(db)
    return {
        'model_budgets': studio.rows(db.execute("""
            SELECT scopes.work, w.title, b.limit_micros,
                   COALESCE(SUM(CASE WHEN u.state IN ('Tamamlandı','Elle teyit edildi','Üst sınırla kapandı') THEN u.micros END),0) AS used,
                   COALESCE(SUM(CASE WHEN u.state IN ('Çalışıyor','Belirsiz') THEN u.micros END),0) AS held
            FROM (SELECT '' AS work UNION SELECT id FROM works) scopes
            LEFT JOIN works w ON w.id=scopes.work
            LEFT JOIN model_budgets b ON b.work=scopes.work
            LEFT JOIN model_usage u ON u.work=scopes.work
            GROUP BY scopes.work ORDER BY w.title
        """)),
        'model_usage': studio.rows(db.execute("""
            SELECT u.*, w.title AS work_title, t.title AS task_title
            FROM model_usage u LEFT JOIN works w ON w.id=u.work LEFT JOIN tasks t ON t.id=u.subject
            ORDER BY CASE WHEN u.state='Belirsiz' THEN 0 ELSE 1 END, u.created DESC, u.rowid DESC LIMIT 40
        """)),
    }
