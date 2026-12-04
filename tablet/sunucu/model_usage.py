"""Local model usage ledger, in millionths of a US dollar."""

from contextlib import contextmanager
from datetime import datetime, timezone
import hashlib
import json

import workspace_tools as studio


# Standard paid text rates. Integer units are tenths of a USD per million tokens.
RATES = {
    'gemini-3.5-flash-lite': (3, 25),
    'gemini-3.8-flash': (15, 75),
    'gemini-3.1-pro-preview': (20, 120),
    'gemini-3.1-pro-preview-customtools': (20, 120),
    'gemini-3.1-flash-lite-preview': (3, 25),
    'gemini-4-argon': (40, 200),
    # Gemini 4 Hydrogen (GA 12 Kasım 2026): ücretli 1,50 $ / 7,50 $ (1M); ücretsiz katmanda hız sınırıyla 0 $.
    'gemini-4-hydrogen': (15, 75),
    'gemini-3-flash-preview': (5, 30),
    'gemini-3-pro-preview': (20, 120),
    'gemini-2.5-flash-lite': (1, 4),
    'gemini-2.5-flash-lite-preview-06-17': (1, 4),
    'gemini-2.5-flash': (3, 25),
    'gemini-2.5-pro': (13, 100),
    'gemini-2.0-flash': (1, 4),
    'gemini-2.0-flash-001': (1, 4),
    'gemini-2.0-flash-lite': (1, 3),
    'gemini-2.0-flash-lite-001': (1, 3),
    'gemini-flash-latest': (3, 25),
    'gemini-flash-lite-latest': (1, 4),
    'gemini-pro-latest': (13, 100),
}
LYRIA_CLIP = 40_000
OUTPUT_LIMIT = 1600
PRICING_SOURCE='https://ai.google.dev/gemini-api/docs/pricing/'
PRICING_CHECKED='2026-12-04'
# Ajanlar/oda denetimi/odalar arası soru ücretsiz katmanda bu modelle çalışır; ücretli kanala hiç gitmez
# (ücretli fiyatı Flash'tan yüksek): kota biter ya da anahtar ücretliyse daha ucuz Flash kullanılır.
HYDROGEN = 'gemini-4-hydrogen'


def rate_for(model):
    if not isinstance(model, str) or not model:
        return None
    if model in RATES:
        return RATES[model]
    lower = model.lower()
    if not any(lower.startswith(p) for p in ('gemini-2.0-', 'gemini-2.5-', 'gemini-3.', 'gemini-3-flash', 'gemini-3-pro')):
        return None
    if 'flash-lite' in lower or 'lite' in lower:
        return (1, 4) if lower.startswith(('gemini-2.0-', 'gemini-2.5-')) else (3, 25)
    if 'flash' in lower:
        return (3, 25) if lower.startswith(('gemini-2.0-', 'gemini-2.5-')) else (15, 75)
    if 'pro' in lower:
        return (13, 100) if lower.startswith(('gemini-2.0-', 'gemini-2.5-')) else (20, 120)
    return None


def is_priced(model):
    return rate_for(model) is not None


def free_limit_active(db, resource='gemini_free'):
    if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='orchestra_free_limits'").fetchone():
        return False
    row = db.execute('SELECT limit_units FROM orchestra_free_limits WHERE resource=?', (resource,)).fetchone()
    return bool(row and row[0] > 0)


def initialize(db):
    db.executescript("""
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


def estimate(model, input_tokens, output_tokens):
    rates = rate_for(model)
    if not rates or any(type(n) is not int or not 0 <= n <= 10_000_000 for n in (input_tokens, output_tokens)):
        return None
    if model.startswith('gemini-3.1-pro-preview') and input_tokens > 200_000:
        rates = (40, 180)
    if model == 'gemini-4-argon' and datetime.now(timezone.utc) < datetime(2026, 12, 1, tzinfo=timezone.utc):
        rates = (20, 100)
    if model=='gemini-3.8-flash' and datetime.now(timezone.utc)<datetime(2027,1,1,tzinfo=timezone.utc):
        # Standard introductory USD $0.75 / $3.75 per million, including thinking.
        return (input_tokens*75+output_tokens*375+99)//100
    return (input_tokens * rates[0] + output_tokens * rates[1] + 9) // 10


def rate_fingerprint(model):
    values={'model':model,'input_million':estimate(model,1000000,0),
            'output_million':estimate(model,0,1000000),'output_limit':OUTPUT_LIMIT}
    return hashlib.sha256(json.dumps(values,sort_keys=True).encode()).hexdigest()


def budget(db, work):
    row = db.execute('SELECT limit_micros FROM model_budgets WHERE work=?', (work,)).fetchone()
    return row[0] if row else None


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


def record(db, identity, work, subject, purpose, model, state, micros, note=''):
    db.execute('INSERT INTO model_usage VALUES (?,?,?,?,?,?,?,?,?,?,?)',
               (identity, work, subject, purpose, model, state, micros, None, None, note, studio.stamp()))


@contextmanager
def reserve(database, work, subject, purpose, model, maximum, *, required_cap=None, free_resource=None, now_iso=None):
    import math
    identity = studio.identifier()
    reason = ''
    now_str = now_iso or studio.stamp()
    with database() as db:
        db.execute('BEGIN IMMEDIATE')
        cap = budget(db, work)
        if required_cap is not None and cap != required_cap:
            reason = 'Onaylanan model bütçesi değişti. Yeniden önizle.'
        elif cap is not None:
            spent, unknown = db.execute("""
                SELECT COALESCE(SUM(micros),0), COUNT(*)-COUNT(micros)
                FROM model_usage WHERE work=? AND state!='Bütçe bekliyor'
            """, (work,)).fetchone()
            if cap == 0:
                reason = 'Model bütçesi sıfır. Yönetim’den sınırı kontrol et.'
            elif maximum is None:
                reason = 'Bu model isteğinin üst maliyeti hesaplanamadı.'
            elif unknown:
                reason = 'Tutarı belirsiz model kullanımı var. Yönetim’den sağlayıcı kaydını kontrol et.'
            elif maximum > cap - spent:
                reason = 'Model bütçesi bu istek için yetersiz. Yönetim’den sınırı kontrol et.'
        # K4 Layer 2: Enforce monthly and per-work spending caps from autonomy_settings when no explicit model_budgets cap overrides
        if not reason and cap is None and db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='autonomy_settings'").fetchone():
            k4 = db.execute('SELECT * FROM autonomy_settings WHERE id=1').fetchone()
            if k4:
                k4 = dict(k4)
                m_cap = int(k4['layer2_monthly_cap_micros'] or 0)
                if m_cap > 0 and k4.get('overage_month') == now_str[:7]:
                    m_cap += max(0, int(k4.get('overage_extra_micros') or 0))  # S4 one-time owner overage
                w_cap = int(k4['layer2_work_cap_micros'] or 0)
                est = maximum if (type(maximum) is int and maximum > 0) else 0
                if m_cap > 0:
                    month_spent = db.execute(
                        "SELECT COALESCE(SUM(micros),0) FROM model_usage WHERE created LIKE ? AND state NOT IN ('Bütçe bekliyor','cancelled')",
                        (now_str[:7] + '%',),
                    ).fetchone()[0]
                    if (est > 0 and month_spent + est > m_cap) or (month_spent >= m_cap and month_spent > 0):
                        reason = f"K4 aylık ücretli model üst sınırı (${m_cap / 1_000_000:.2f}) aşılıyor; sahip onayı gerekir."
                if not reason and work and w_cap > 0:
                    work_spent = db.execute(
                        "SELECT COALESCE(SUM(micros),0) FROM model_usage WHERE work=? AND state NOT IN ('Bütçe bekliyor','cancelled')",
                        (work,),
                    ).fetchone()[0]
                    if (est > 0 and work_spent + est > w_cap) or (work_spent >= w_cap and work_spent > 0):
                        reason = f"K4 eser başı ücretli model üst sınırı (${w_cap / 1_000_000:.2f}) aşılıyor; sahip onayı gerekir."
        tracked = free_resource if free_resource is not None else ('gemini_free' if str(model or '').startswith('gemini-') else '')
        if not reason and tracked and db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='orchestra_free_limits'").fetchone():
            lim = db.execute('SELECT label, period, limit_units, used_units, updated FROM orchestra_free_limits WHERE resource=?', (tracked,)).fetchone()
            if lim:
                period = str(lim['period'] or 'daily').strip().lower()
                prev_u = str(lim['updated'] or '')
                reset = (
                    (period == 'daily' and prev_u[:10] and prev_u[:10] != now_str[:10])
                    or (period == 'monthly' and prev_u[:7] and prev_u[:7] != now_str[:7])
                    or (period == 'hourly' and prev_u[:13] and prev_u[:13] != now_str[:13])
                )
                used = 0 if reset else int(lim['used_units'])
                ceiling = max(1, math.floor(lim['limit_units'] * 0.99))
                if used + 1 > ceiling:
                    reason = f"{lim['label']} ücretsiz sınırının %99 tavanına ({ceiling}/{lim['limit_units']}) ulaşıldı; ücretliye taşmadan durduruldu."
                else:
                    db.execute('UPDATE orchestra_free_limits SET used_units=?, updated=? WHERE resource=?',
                               (used + 1, now_str, tracked))
        record(db, identity, work, subject, purpose, model,
               'Bütçe bekliyor' if reason else 'Çalışıyor', maximum, reason)
    if reason:
        raise RuntimeError(reason)
    try:
        yield identity
    finally:
        with database() as db:
            db.execute("UPDATE model_usage SET state='Belirsiz', note=? WHERE id=? AND state='Çalışıyor'",
                       ('Sağlayıcı kullanım bilgisi alınamadı. Tekrar denemeden önce kontrol et.', identity))


def finish(database, identity, micros, input_tokens=None, output_tokens=None, note=''):
    with database() as db:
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


def management(db):
    return {
        'model_budgets': studio.rows(db.execute("""
            SELECT scopes.work, w.title, b.limit_micros,
                   COALESCE(SUM(CASE WHEN u.state IN ('Tamamlandı','Elle teyit edildi') THEN u.micros END),0) AS used,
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
