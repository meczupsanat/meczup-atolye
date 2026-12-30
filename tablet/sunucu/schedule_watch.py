"""D8 (SON_HAL 8c): kaçan zamanlı iş bildirimi.

Zamanlı bir iş vaktinde çalışmadıysa Meczup bunu sohbette (telefonda da aynı sohbet) tek satırla söyler:
"Dün gece yedek alınmadı · tablet uykudaydı". Her iş ve gün için bir kez; 0 token.

Sebep sırası: (1) Atölye o pencerede hiç uyanık değildi (nabız boşluğu); (2) işin kendi bekleme/hata kaydı
(Wi-Fi/şarj bekleniyor, kaynak hatası); (3) bilinmiyor.

Boşluğun nedeni (20b, ADR-054): süreç değiştiyse Atölye kapanmıştır; süreç aynı ve cihazın uykusuz sayılan saati
ilerlememişse tablet uyumuştur; ikisi de değilse Atölye açıkken durmuştur. ``next_wake``: saati belli iş için cihazın
uyandırılacağı an (Android'in saatini `WakeReceiver` kurar).

Nabız: arka plan döngüsü her turda `beat()` çağırır; 15 dakikadan uzun aralar boşluk olarak saklanır
(son 30 gün). Android pil iyileştirmesi (D7) ya da uyku sürecini dondurursa boşluk buradan görünür.
"""
from __future__ import annotations

import time as clock
import uuid
from datetime import date, datetime, time, timedelta, timezone

SUREC = uuid.uuid4().hex  # bu açılışın kimliği: boşluktan sonra değiştiyse Atölye kapanıp yeniden açılmıştır
NEDEN = {'uyku': 'tablet uykudaydı', 'kapali': 'Atölye kapalıydı', 'durdu': 'Atölye açıktı ama durmuştu',
         '': 'tablet uykudaydı ya da Atölye kapalıydı'}  # sonuncusu: 0.87-test.2'nin nedeni yazılmamış kaydı
GAP = timedelta(minutes=15)
KEEP_DAYS = 30
FINANCE_GRACE_HOURS = 2  # 08:00 özeti 10:00'a kadar yazılmadıysa kaçtı sayılır


def initialize(db):
    db.executescript("""
        CREATE TABLE IF NOT EXISTS schedule_heartbeat(id INTEGER PRIMARY KEY CHECK(id=1), at TEXT NOT NULL, first TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS schedule_gaps(id INTEGER PRIMARY KEY, start TEXT NOT NULL, end TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS schedule_misses(
            job TEXT NOT NULL, day TEXT NOT NULL, reason TEXT NOT NULL, created TEXT NOT NULL,
            PRIMARY KEY(job, day));
    """)
    for table, column in (('schedule_heartbeat', "surec TEXT NOT NULL DEFAULT ''"), ('schedule_heartbeat', 'acik REAL'),
                          ('schedule_heartbeat', 'uykusuz REAL'), ('schedule_gaps', "neden TEXT NOT NULL DEFAULT ''")):
        if column.split()[0] not in {r[1] for r in db.execute(f'PRAGMA table_info({table})')}:
            db.execute(f'ALTER TABLE {table} ADD COLUMN {column}')


def _parse(value):
    try:
        out = datetime.fromisoformat(value) if value else None
    except ValueError:
        return None
    if out is not None and out.tzinfo is None:
        out = out.replace(tzinfo=timezone.utc)
    return out


def _saat():
    """(cihaz açıldığından beri geçen, bunun uykusuz kısmı) saniye. Cihaz uykuyu saymıyorsa (Windows, macOS) boş."""
    boot = getattr(clock, 'CLOCK_BOOTTIME', None)
    return (None, None) if boot is None else (clock.clock_gettime(boot), clock.monotonic())


def _neden(row, surec, saat, gap):
    if not row['surec']:
        return ''
    if row['surec'] != surec:
        return 'kapali'
    if row['acik'] is None or saat[0] is None:
        return ''
    asleep = (saat[0] - row['acik']) - (saat[1] - row['uykusuz'])
    return 'uyku' if asleep > gap.total_seconds() / 2 else 'durdu'


def beat(db, now=None, surec=None, saat=None):
    """Arka plan döngüsünün her turunda. Uzun ara → nedeniyle boşluk kaydı."""
    now, surec, saat = now or datetime.now(timezone.utc), surec or SUREC, saat or _saat()
    row = db.execute('SELECT at,surec,acik,uykusuz FROM schedule_heartbeat WHERE id=1').fetchone()
    last = _parse(row[0]) if row else None
    if last and now - last > GAP:
        db.execute('INSERT INTO schedule_gaps(start,end,neden) VALUES(?,?,?)',
                   (last.isoformat(), now.isoformat(), _neden(row, surec, saat, now - last)))
        db.execute('DELETE FROM schedule_gaps WHERE end<?', ((now - timedelta(days=KEEP_DAYS)).isoformat(),))
    db.execute('INSERT INTO schedule_heartbeat(id,at,first,surec,acik,uykusuz) VALUES(1,?,?,?,?,?) ON CONFLICT(id) DO UPDATE '
               'SET at=excluded.at,surec=excluded.surec,acik=excluded.acik,uykusuz=excluded.uykusuz',
               (now.isoformat(), now.isoformat(), surec, *saat))


def watching_since(db):
    """İlk nabız: Atölye bu cihazda ne zamandan beri izliyor (öncesindeki pencereler sayılmaz)."""
    row = db.execute('SELECT first FROM schedule_heartbeat WHERE id=1').fetchone()
    return _parse(row[0]) if row else None


def asleep_during(db, start, end):
    """[start, end) penceresinin yarısından fazlasında Atölye uyanık değilse nedeni (en uzun boşluğunki); uyanıksa ''."""
    total = (end - start).total_seconds()
    if total <= 0:
        return ''
    covered, longest = 0.0, (0.0, '')
    for g in db.execute('SELECT start,end,neden FROM schedule_gaps WHERE end>? AND start<?',
                        (start.isoformat(), end.isoformat())):
        a, b = max(_parse(g[0]), start), min(_parse(g[1]), end)
        inside = max(0.0, (b - a).total_seconds())
        covered, longest = covered + inside, max(longest, (inside, g[2]), key=lambda x: x[0])
    row = db.execute('SELECT at FROM schedule_heartbeat WHERE id=1').fetchone()
    last = _parse(row[0]) if row else None
    if last and last < end:  # pencere sonunda hâlâ uyanmamış (bu tur yeni uyandı)
        covered += max(0.0, (end - max(last, start)).total_seconds())
    return NEDEN[longest[1]] if covered > total / 2 else ''


def _local(now, tz):
    return now.astimezone(tz) if tz else now.astimezone()


def _window(day: date, start_hour, end_hour, tz):
    tzinfo = tz or datetime.now().astimezone().tzinfo
    return (datetime.combine(day, time(start_hour), tzinfo).astimezone(timezone.utc),
            datetime.combine(day, time(end_hour), tzinfo).astimezone(timezone.utc))


def _has(db, table):
    return bool(db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (table,)).fetchone())


def _backup_miss(db, now, tz, password_set):
    """Gece yedeği: yerel 01–06 penceresi bittiyse ve o gece başarılı yedek yoksa."""
    import nightly_backup
    if not password_set or not _has(db, 'nightly_backup'):
        return None
    local = _local(now, tz)
    if local.hour < nightly_backup.NIGHT_END:
        return None
    day = local.date()
    start, end = _window(day, nightly_backup.NIGHT_START, nightly_backup.NIGHT_END, tz)
    since = watching_since(db)
    if not since or since > start:
        return None  # pencere başladığında Atölye bu cihazda izlemiyordu (ilk kurulum günü)
    state = nightly_backup.settings(db)
    last_ok = _parse(state.get('last_ok'))
    if last_ok and last_ok >= start - timedelta(hours=20):
        return None  # bu gece ya da gün içinde (gece dışı yedek) alınmış
    away = asleep_during(db, start, end)
    if away:
        reason = away
    elif state.get('last_wait'):
        reason = state['last_wait'].replace('bekleniyor', 'yoktu')
    elif state.get('last_error'):
        reason = 'hata: ' + state['last_error'][:120]
    else:
        reason = 'sebebi kayıtlı değil'
    return {'job': 'gece-yedegi', 'day': day.isoformat(), 'reason': reason,
            'text': f'Dün gece yedek alınmadı · {reason}.' + (
                ' Bu gece yeniden denerim.' if away or 'yoktu' in reason else '')}


def _finance_miss(db, now, tz):
    import finance_desk
    if not _has(db, 'finance_reports'):
        return None
    local = _local(now, tz)
    if local.hour < finance_desk.REPORT_HOUR + FINANCE_GRACE_HOURS:
        return None
    day = local.date()
    if db.execute('SELECT 1 FROM finance_reports WHERE day=?', (day.isoformat(),)).fetchone():
        return None
    start, end = _window(day, finance_desk.REPORT_HOUR, finance_desk.REPORT_HOUR + FINANCE_GRACE_HOURS, tz)
    since = watching_since(db)
    if not since or since > start:
        return None
    err, failed = finance_desk._meta(db, 'last_error'), _parse(finance_desk._meta(db, 'last_failure'))
    if err and failed and failed >= start:  # o saatte uyanıktı (ya da uyandırıldı), veri alamadı
        reason = 'veri kaynaklarına ulaşılamadı'
    else:
        reason = asleep_during(db, start, end) or ('veri kaynaklarına ulaşılamadı' if err else 'sebebi kayıtlı değil')
    return {'job': 'finans-ozeti', 'day': day.isoformat(), 'reason': reason,
            'text': f'Bugünkü 08:00 piyasa özeti yazılmadı · {reason}. Birazdan yazarım.'}


def next_wake(db, now=None, tz=None, *, password_set=False):
    """Saati belli işlerden ilkinin anı. Tablet o an uykudaysa Android'in saatiyle uyandırılır, iş bitince bırakılır:
    08:00 özeti · gece yedeği (01, 03, 05; alınana kadar) · gece öğrenmesinin penceresi · onaylanmış paylaşımın saati."""
    import finance_desk
    import gece_ogrenme
    import kota_saati
    import nightly_backup
    now = now or datetime.now(timezone.utc)
    soon, times = now + timedelta(minutes=1), []
    local = finance_desk.local_now(now)
    morning = local.replace(hour=finance_desk.REPORT_HOUR, minute=0, second=0, microsecond=0)
    late = morning + timedelta(hours=FINANCE_GRACE_HOURS)
    if morning <= local < late and not (_has(db, 'finance_reports') and db.execute(
            'SELECT 1 FROM finance_reports WHERE day=?', (local.date().isoformat(),)).fetchone()):
        failed = _parse(finance_desk._meta(db, 'last_failure')) if _has(db, 'finance_meta') else None
        again = max(soon + timedelta(minutes=9), failed + timedelta(minutes=finance_desk.RETRY_MINUTES) if failed else now)
        if again < late:
            times.append(again)
    times.append(morning if morning > soon else morning + timedelta(days=1))
    if password_set and _has(db, 'nightly_backup'):
        last_ok = _parse(nightly_backup.settings(db).get('last_ok'))
        day = _local(now, tz).date()
        nights = (_window(day + timedelta(days=d), h, h + 1, tz)[0] for d in range(3)
                  for h in range(nightly_backup.NIGHT_START, nightly_backup.NIGHT_END, 2))
        times.append(next((t for t in nights if t > soon and (not last_ok or t - last_ok >= timedelta(hours=20))), None))
    learn = kota_saati.window(db, now)
    if learn['start'] <= soon:
        learn = kota_saati.window(db, learn['reset'] + timedelta(minutes=1))
    if _has(db, 'night_learning_runs') and not db.execute('SELECT 1 FROM night_learning_runs WHERE night=?',
                                                          (gece_ogrenme._night_of(learn['start']),)).fetchone():
        times.append(learn['start'])
    if _has(db, 'publication'):
        row = db.execute("SELECT MIN(due) FROM publication WHERE status='Planlandı' AND mode!='test' AND due>?",
                         (now.astimezone(timezone.utc).isoformat(timespec='microseconds'),)).fetchone()
        times.append(_parse(row[0]))
    return max(soon, min(t.astimezone(timezone.utc) for t in times if t))


def check(db, *, now=None, tz=None, password_set=False, post=None):
    """Kaçan işleri bulur, her (iş, gün) için bir kez Meczup sohbetine düşer. Döner: yeni kaçanlar."""
    now = now or datetime.now(timezone.utc)
    if post is None:
        import chain_voice
        post = chain_voice.post
    found = []
    for miss in (_backup_miss(db, now, tz, password_set), _finance_miss(db, now, tz)):
        if not miss:
            continue
        if db.execute('SELECT 1 FROM schedule_misses WHERE job=? AND day=?', (miss['job'], miss['day'])).fetchone():
            continue
        db.execute('INSERT INTO schedule_misses VALUES(?,?,?,?)',
                   (miss['job'], miss['day'], miss['reason'], now.isoformat()))
        post(db, f"kacan:{miss['job']}:{miss['day']}", miss['text'])
        found.append(miss)
    return found


def recent(db, limit=10):
    if not _has(db, 'schedule_misses'):
        return []
    return [dict(r) for r in db.execute('SELECT * FROM schedule_misses ORDER BY created DESC LIMIT ?', (limit,))]
