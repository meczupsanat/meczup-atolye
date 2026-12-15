"""Eser bazlı YouTube ölçümleri ve mevcut mali kayıtların ortak görünümü."""
import json
from datetime import date, datetime, timedelta, timezone

from marketing import amount

import workspace_tools as studio


def initialize(db):
    db.execute("""
        CREATE TABLE IF NOT EXISTS youtube_measurements (
            work TEXT NOT NULL REFERENCES works(id), account TEXT NOT NULL,
            video TEXT NOT NULL, start TEXT NOT NULL, end TEXT NOT NULL,
            checked TEXT NOT NULL, title TEXT NOT NULL, metrics TEXT NOT NULL,
            PRIMARY KEY (work, account, video, start, end)
        )
    """)

    db.executescript('''
        CREATE TABLE IF NOT EXISTS youtube_tracking (
            work TEXT NOT NULL REFERENCES works(id), account TEXT NOT NULL, video TEXT NOT NULL,
            enabled INTEGER NOT NULL, revision TEXT NOT NULL, next_check TEXT NOT NULL,
            last_success TEXT, error TEXT,
            PRIMARY KEY (work, account, video)
        );
        CREATE INDEX IF NOT EXISTS youtube_tracking_due ON youtube_tracking(enabled, account, next_check);
        CREATE TABLE IF NOT EXISTS work_payments (
            id TEXT PRIMARY KEY, work TEXT NOT NULL REFERENCES works(id), kind TEXT NOT NULL,
            title TEXT NOT NULL, counterparty TEXT NOT NULL, currency TEXT NOT NULL,
            amount INTEGER NOT NULL, due TEXT NOT NULL, created TEXT NOT NULL,
            document TEXT REFERENCES assets(id), settled TEXT, cancelled TEXT
        );
        CREATE INDEX IF NOT EXISTS work_payments_due ON work_payments(work, due);
    ''')


def tracking(db, work):
    return studio.rows(db.execute('''
        SELECT t.*, (SELECT m.title FROM youtube_measurements m
                     WHERE m.work=t.work AND m.account=t.account AND m.video=t.video
                     ORDER BY m.end DESC LIMIT 1) AS title
        FROM youtube_tracking t WHERE work=? ORDER BY enabled DESC, next_check
    ''', (work,)))


def set_tracking(db, work, account, video, enabled):
    if type(enabled) is not bool:
        raise ValueError('Takip işlemini seç.')
    studio.work_row(db, work)
    if enabled and not db.execute('''
        SELECT 1 FROM youtube_measurements WHERE work=? AND account=? AND video=?
    ''', (work, account, video)).fetchone():
        raise ValueError('Takibi açmadan önce bağlı kanaldan bir ölçüm al.')
    next_check = (datetime.now(timezone.utc) + timedelta(days=1)).isoformat(timespec='microseconds')
    db.execute('''
        INSERT INTO youtube_tracking (work,account,video,enabled,revision,next_check) VALUES (?,?,?,?,?,?)
        ON CONFLICT(work,account,video) DO UPDATE SET enabled=excluded.enabled,
          revision=excluded.revision, next_check=excluded.next_check, error=NULL
    ''', (work, account, video, int(enabled), studio.identifier(), next_check))


def link_and_track(database, youtube, work, video):
    """M21: videoyu esere bağlar — ilk ölçümü bağlı kanaldan çeker (yalnız okuma), günlük takibe alır. Döner: rapor."""
    account = youtube.account() if youtube is not None else None
    if not account:
        raise ValueError('YouTube kanalı bağlı değil; bağlanınca videoyu kendim takibe alırım.')
    report = youtube.analytics(account['id'], video)
    with database() as db:
        db.execute('BEGIN IMMEDIATE')
        save_measurement(db, work, video, report)
        set_tracking(db, work, account['id'], video, True)
    return report


AUTO_RETRY_HOURS = 6
AUTO_MAX_TRIES = 5


def auto_track(database, youtube, stop=None):
    """M21: Atölye'den yayımlanan YouTube videoları kendiliğinden esere bağlanır ve günlük takibe girer.
    Sahip takibi durdurduysa (kayıt var, kapalı) yeniden açılmaz. Döner: takibe alınan video sayısı."""
    import youtube_test
    account = youtube.account() if youtube is not None else None
    if not account:
        return 0
    now = datetime.now(timezone.utc)
    with database() as db:
        db.execute("""CREATE TABLE IF NOT EXISTS youtube_auto_track(
            video TEXT PRIMARY KEY, work TEXT NOT NULL, tries INTEGER NOT NULL, next_try TEXT NOT NULL, error TEXT)""")
        rows = studio.rows(db.execute("""SELECT work,result FROM publication WHERE platform='YouTube'
            AND status='Yayımlandı' AND work IS NOT NULL AND account=? ORDER BY created DESC LIMIT 100""", (account['id'],)))
        attempts = {r['video']: r for r in studio.rows(db.execute('SELECT * FROM youtube_auto_track'))}
        tracked = {r[0] for r in db.execute('SELECT video FROM youtube_tracking WHERE account=?', (account['id'],))}
    due = []
    for row in rows:
        try:
            video = youtube_test.video_id(row['result'] or '')
        except (ValueError, TypeError):
            continue
        tried = attempts.get(video)
        if not video or video in tracked or (tried and (tried['tries'] >= AUTO_MAX_TRIES
                                                        or tried['next_try'] > now.isoformat())):
            continue
        if video not in {v for _, v in due}:
            due.append((row['work'], video))
    added = 0
    for work, video in due[:3]:
        if stop is not None and stop.is_set():
            break
        try:
            link_and_track(database, youtube, work, video)
            added += 1
        except (ValueError, RuntimeError, OSError) as exc:
            with database() as db:
                tries = (attempts.get(video) or {}).get('tries', 0) + 1
                db.execute('INSERT OR REPLACE INTO youtube_auto_track VALUES (?,?,?,?,?)',
                           (video, work, tries, (now + timedelta(hours=AUTO_RETRY_HOURS)).isoformat(), str(exc)[:300]))
    return added


def tracking_cycle(database, youtube, stop):
    account = youtube.account()
    if not account:
        return
    with database() as db:
        due = studio.rows(db.execute('''
            SELECT * FROM youtube_tracking WHERE enabled=1 AND account=? AND next_check<=?
            ORDER BY next_check LIMIT 5
        ''', (account['id'], studio.stamp())))
    for item in due:
        if stop.is_set():
            break
        try:
            report = youtube.analytics(item['account'], item['video'])
        except (ValueError, RuntimeError) as exc:
            report, error = None, str(exc)
        except OSError:
            report, error = None, 'YouTube bağlantısı tamamlanamadı.'
        else:
            error = None
        if stop.is_set():
            break
        with database() as db:
            db.execute('BEGIN IMMEDIATE')
            delay = timedelta(hours=4) if error else timedelta(days=1)
            following = (datetime.now(timezone.utc) + delay).isoformat(timespec='microseconds')
            updated = db.execute('''
                UPDATE youtube_tracking SET next_check=?, error=?, last_success=COALESCE(?,last_success)
                WHERE work=? AND account=? AND video=? AND enabled=1 AND revision=?
            ''', (following, error, studio.stamp() if report else None, item['work'],
                  item['account'], item['video'], item['revision']))
            if updated.rowcount and report:
                save_measurement(db, item['work'], item['video'], report)


def payments(db, work):
    return studio.rows(db.execute('''
        SELECT p.*, a.name AS document_name
        FROM work_payments p LEFT JOIN assets a ON a.id=p.document AND a.work=p.work
        WHERE p.work=? ORDER BY p.settled IS NOT NULL OR p.cancelled IS NOT NULL, p.due, p.created DESC
    ''', (work,)))


def payment_action(db, data):
    work = studio.field(data, 'work', 32)
    studio.work_row(db, work)
    action = data.get('action')
    document = studio.field(data, 'document', 32, False) or None
    if document and not db.execute('SELECT 1 FROM assets WHERE id=? AND work=? AND url IS NULL',
                                   (document, work)).fetchone():
        raise ValueError('Bu esere yüklenmiş yerel bir belge seç.')
    if action == 'create':
        kind = data.get('kind')
        currency = studio.field(data, 'currency', 3)
        value = amount(data, 'amount')
        if kind not in ('Ödeme', 'Tahsilat') or currency not in ('TRY', 'USD', 'EUR') or value <= 0:
            raise ValueError('İşlem türü, para birimi ve tutarı kontrol et.')
        due = date.fromisoformat(studio.field(data, 'due', 10)).isoformat()
        db.execute('''
            INSERT INTO work_payments (id,work,kind,title,counterparty,currency,amount,due,created,document)
            VALUES (?,?,?,?,?,?,?,?,?,?)
        ''', (studio.identifier(), work, kind, studio.field(data, 'title', 150),
              studio.field(data, 'counterparty', 150, False), currency, value, due, studio.stamp(), document))
    else:
        identity = studio.field(data, 'id', 32)
        if action == 'document':
            updated = db.execute('UPDATE work_payments SET document=? WHERE id=? AND work=?',
                                 (document, identity, work))
        elif action in ('settle', 'cancel'):
            settled, cancelled = (studio.stamp(), None) if action == 'settle' else (None, studio.stamp())
            updated = db.execute('''
                UPDATE work_payments SET settled=?,cancelled=?
                WHERE id=? AND work=? AND settled IS NULL AND cancelled IS NULL
            ''', (settled, cancelled, identity, work))
        else:
            raise ValueError('Geçerli bir ödeme işlemi seç.')
        if not updated.rowcount:
            raise ValueError('Ödeme kaydı bulunamadı veya durumu değişti.')
    return {'ok': True}


def save_measurement(db, work, video, report):
    studio.work_row(db, work)
    db.execute("""
        INSERT INTO youtube_measurements VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(work, account, video, start, end) DO UPDATE SET
          checked=excluded.checked, title=excluded.title, metrics=excluded.metrics
    """, (work, report['account']['id'], video, report['start'], report['end'],
          studio.stamp(), report['title'], json.dumps(report['metrics'])))


def measurements(db, work):
    studio.work_row(db, work)
    rows = studio.rows(db.execute("""
        SELECT * FROM youtube_measurements WHERE work=? ORDER BY end DESC, checked DESC LIMIT 40
    """, (work,)))
    for row in rows:
        row['metrics'] = json.loads(row['metrics'])
    return rows


def ledger(db, query):
    work = studio.field(query, 'work', 32)
    studio.work_row(db, work)
    start, end = (studio.field(query, key, 10, False) for key in ('start', 'end'))
    if start:
        start = date.fromisoformat(start).isoformat()
    if end:
        end = date.fromisoformat(end).isoformat()
    if start and end and start > end:
        raise ValueError('Başlangıç tarihi bitişten sonra olamaz.')
    records = studio.rows(db.execute("""
        WITH entries AS (
            SELECT id, created, 'Proje gideri' AS source, 'Gider' AS kind, note,
                   'TRY' AS currency, cents AS amount, 100 AS scale
            FROM company_costs WHERE work=:work
            UNION ALL
            SELECT id, created, 'Fatura / fiş', 'Gider', subject || ' · ' || counterparty || ' · ' || note,
                   currency, cents, 100 FROM accounting_documents WHERE work=:work
            UNION ALL
            SELECT e.id, e.created, 'Kampanya', CASE e.kind
                   WHEN 'Gelir kaydı' THEN 'Gelir' WHEN 'Sonuç kaydı' THEN 'Sonuç' ELSE 'Gider' END,
                   c.title || ' · ' || e.note, c.currency, e.amount, 100
            FROM campaign_events e JOIN campaigns c ON c.id=e.campaign
            WHERE c.work=:work AND (e.amount>0 OR e.kind='Sonuç kaydı')
            UNION ALL
            SELECT id, created, 'Model kullanımı', state, purpose || ' · ' || model, 'USD', micros, 1000000
            FROM model_usage WHERE work=:work AND state!='Bütçe bekliyor'
        )
        SELECT * FROM entries
        WHERE (:start='' OR date(created,'+3 hours')>=:start)
          AND (:end='' OR date(created,'+3 hours')<=:end)
        ORDER BY created DESC, id
    """, {'work': work, 'start': start, 'end': end}))
    production = studio.rows(db.execute("""
        SELECT title, options, chosen, actual, completed
        FROM production_quotes
        WHERE work=:work AND actual IS NOT NULL
          AND ((:start='' AND :end='') OR
               completed IS NOT NULL AND (:start='' OR date(completed,'+3 hours')>=:start)
               AND (:end='' OR date(completed,'+3 hours')<=:end))
        ORDER BY completed DESC, created DESC
    """, {'work': work, 'start': start, 'end': end}))
    for row in production:
        choice = json.loads(row.pop('options'))[row.pop('chosen')]
        row.update(currency=choice['currency'], model=choice['model'], planned=choice['total'])
    return {'records': records, 'production': production}
