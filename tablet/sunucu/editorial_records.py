"""Local records for memory review and before/after observations."""

from datetime import date, datetime, timedelta, timezone

import workspace_tools as studio


ISTANBUL = timezone(timedelta(hours=3))


def initialize(db):
    db.executescript("""
        CREATE TABLE IF NOT EXISTS editorial_measurements (
            id TEXT PRIMARY KEY, work TEXT NOT NULL, series TEXT NOT NULL,
            phase TEXT NOT NULL, metric TEXT NOT NULL, method TEXT NOT NULL,
            observed TEXT NOT NULL, value TEXT NOT NULL, url TEXT, created TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS editorial_measurement_scope
          ON editorial_measurements(work,series,observed);
        CREATE TABLE IF NOT EXISTS editorial_memory_reviews (
            memory TEXT PRIMARY KEY, note TEXT NOT NULL, reviewed TEXT NOT NULL,
            review_after TEXT NOT NULL
        );
    """)


def list_records(db, work):
    today = datetime.now(ISTANBUL).date()
    cutoff = (today - timedelta(days=90)).isoformat()
    memories = studio.rows(db.execute("""
        SELECT m.id,m.kind,m.note,m.url,m.source,m.created,m.room,m.agent,
               r.note AS review_note,r.reviewed,r.review_after
        FROM memory m LEFT JOIN editorial_memory_reviews r ON r.memory=m.id
        WHERE m.work=? AND NOT EXISTS(SELECT 1 FROM memory n WHERE n.supersedes=m.id)
        AND (m.kind='Açık soru' OR (m.url IS NULL OR m.url='') AND m.source IS NULL
             OR r.review_after<=? OR r.review_after IS NULL AND substr(m.created,1,10)<=?)
        ORDER BY m.created DESC LIMIT 60
    """, (work, today.isoformat(), cutoff)))
    for item in memories:
        item['flags'] = []
        if item['kind'] == 'Açık soru':
            item['flags'].append('Açık soru')
        if not item['url'] and not item['source']:
            item['flags'].append('Kaynak bağı yok')
        if (item['review_after'] and item['review_after'] <= today.isoformat()) or (
                not item['review_after'] and item['created'][:10] <= cutoff):
            item['flags'].append('Gözden geçirme zamanı')
    return {
        'memories': [item for item in memories if item['flags']],
        'measurements': studio.rows(db.execute(
            'SELECT * FROM editorial_measurements WHERE work=? ORDER BY observed DESC,created DESC LIMIT 100', (work,))),
    }


def save_measurement(db, data):
    work = studio.field(data, 'work', 32)
    studio.work_row(db, work)
    series = studio.field(data, 'series', 100)
    metric = studio.field(data, 'metric', 100)
    method = studio.field(data, 'method', 800)
    value = studio.field(data, 'value', 300)
    phase = data.get('phase')
    observed = date.fromisoformat(studio.field(data, 'observed', 10)).isoformat()
    if phase not in ('Başlangıç', 'Sonraki ölçüm', 'Ölçülemedi'):
        raise ValueError('Ölçüm aşamasını seç.')
    if phase == 'Sonraki ölçüm' and not db.execute("""
        SELECT 1 FROM editorial_measurements
        WHERE work=? AND series=? AND metric=? AND method=? AND phase='Başlangıç' AND observed<=?
    """, (work, series, metric, method, observed)).fetchone():
        raise ValueError('Aynı deney, ölçüt ve yöntemle bir başlangıç kaydı ekle.')
    identity = studio.identifier()
    db.execute('INSERT INTO editorial_measurements VALUES (?,?,?,?,?,?,?,?,?,?)',
               (identity, work, series, phase, metric, method, observed, value, studio.https_link(data), studio.stamp()))
    return {'id': identity}


def review_memory(db, data):
    work = studio.field(data, 'work', 32)
    identity = studio.field(data, 'memory', 32)
    note = studio.field(data, 'note', 1000)
    due = date.fromisoformat(studio.field(data, 'review_after', 10))
    if due <= datetime.now(ISTANBUL).date():
        raise ValueError('Sonraki kontrol için ilerideki bir tarihi seç.')
    if not db.execute("""
        SELECT 1 FROM memory m WHERE m.id=? AND m.work=?
        AND NOT EXISTS(SELECT 1 FROM memory n WHERE n.supersedes=m.id)
    """, (identity, work)).fetchone():
        raise ValueError('Bu eserin güncel bir hafıza kaydını seç.')
    db.execute("""
        INSERT INTO editorial_memory_reviews VALUES (?,?,?,?)
        ON CONFLICT(memory) DO UPDATE SET
            note=excluded.note,reviewed=excluded.reviewed,review_after=excluded.review_after
    """, (identity, note, studio.stamp(), due.isoformat()))
    return {'ok': True}
