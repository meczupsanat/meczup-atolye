"""L5 · Kota saati (sahip, 16 Aralık 2026: "gece demeyelim, ona uygun saat hangisiyse ona göre yapsın").

Gemini'nin günlük ücretsiz kotası Pasifik saatiyle gece yarısı yenilenir (Türkiye'de kışın 11:00, yazın 10:00).
Günün kalan kotasıyla yapılan ertelenebilir iş, yenilenmeden önceki saatlerde ve sahibin Atölye'yi en az
kullandığı zamanda yapılır. Refleks (şablon değil), üç parça:

1. **Başlangıç davranışı:** ölçüm yokken pencere, yenilenmeden önceki 12 saat içinde gece saatlerine (01–06)
   düşen ve yenilenmeye en yakın iki saat.
2. **Ölçme:** sahibin her sohbet mesajı saatiyle sayılır (son 28 gün; içerik saklanmaz).
3. **Kendini ayarlama:** pencere her seferinde ölçüme göre yeniden seçilir; sahip o saatlerde konuşmaya
   başlarsa pencere kendiliğinden kayar.

Saat dilimi verisine (tzdata) dayanmaz: tablette bulunmayabilir. Pasifik yaz saati kuralı (Mart'ın ikinci
pazarı – Kasım'ın ilk pazarı, yerel 02:00) burada hesaplanır; sahibin saati Türkiye (UTC+3, yaz saati yok).
"""
from __future__ import annotations

from datetime import date, datetime, timedelta, timezone

LOCAL = timedelta(hours=3)          # Europe/Istanbul
LOOKBACK = 12                       # yenilenmeden önceki kaç saat aday
BLOCK = 2                           # pencere uzunluğu (saat)
KEEP_DAYS = 28
NIGHT = range(1, 6)                 # başlangıç davranışı: yerel 01:00–06:00 arası


def _nth_sunday(year, month, n):
    first = date(year, month, 1)
    return first + timedelta(days=(6 - first.weekday()) % 7 + 7 * (n - 1))


def pacific_offset(now):
    """UTC'den Pasifik saatine fark (PST −8, PDT −7)."""
    now = now.astimezone(timezone.utc)
    start = datetime.combine(_nth_sunday(now.year, 3, 2), datetime.min.time(), timezone.utc) + timedelta(hours=10)
    end = datetime.combine(_nth_sunday(now.year, 11, 1), datetime.min.time(), timezone.utc) + timedelta(hours=9)
    return timedelta(hours=-7) if start <= now < end else timedelta(hours=-8)


def quota_day(now):
    """Kotanın ait olduğu gün (Pasifik tarihi): sayaç bu değişince sıfırlanır."""
    now = now.astimezone(timezone.utc)
    return (now + pacific_offset(now)).date().isoformat()


def next_reset(now):
    """Bir sonraki kota yenilenmesi (UTC)."""
    now = now.astimezone(timezone.utc)
    local = now + pacific_offset(now)
    midnight = datetime.combine(local.date() + timedelta(days=1), datetime.min.time(), timezone.utc)
    guess = midnight - pacific_offset(midnight - timedelta(hours=12))
    return guess if guess > now else guess + timedelta(days=1)


def initialize(db):
    db.execute("""CREATE TABLE IF NOT EXISTS owner_activity(
        day TEXT NOT NULL, hour INTEGER NOT NULL, n INTEGER NOT NULL, PRIMARY KEY(day, hour))""")


def note(db, now=None):
    """Sahip bir şey yazdı: o UTC saatine bir sayı (yalnız sayı; içerik yok)."""
    now = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
    initialize(db)
    db.execute('INSERT INTO owner_activity VALUES(?,?,1) ON CONFLICT(day,hour) DO UPDATE SET n=n+1',
               (now.date().isoformat(), now.hour))
    db.execute('DELETE FROM owner_activity WHERE day<?', ((now - timedelta(days=KEEP_DAYS)).date().isoformat(),))


def _weights(db, now):
    initialize(db)
    since = (now - timedelta(days=KEEP_DAYS)).date().isoformat()
    measured = {row[0]: row[1] for row in db.execute(
        'SELECT hour, SUM(n) FROM owner_activity WHERE day>=? GROUP BY hour', (since,))}
    weights = {}
    for hour in range(24):
        local = (hour + int(LOCAL.total_seconds() // 3600)) % 24
        weights[hour] = (0 if local in NIGHT else 1) + int(measured.get(hour, 0))
    return weights, bool(measured)


def window(db, now=None):
    """Yaklaşan yenilenmeden önceki araştırma penceresi: {'start','end' (UTC), 'local', 'measured'}."""
    now = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
    reset = next_reset(now)
    weights, measured = _weights(db, now)
    best = None
    for back in range(BLOCK, LOOKBACK + 1):  # yenilenmeye en yakın blok önce; eşitlikte o kalır
        start = reset - timedelta(hours=back)
        cost = sum(weights[(start + timedelta(hours=i)).hour] for i in range(BLOCK))
        if best is None or cost < best[0]:
            best = (cost, start)
    start = best[1]
    end = start + timedelta(hours=BLOCK)
    fmt = lambda t: (t + LOCAL).strftime('%H:%M')
    return {'start': start, 'end': end, 'reset': reset, 'measured': measured,
            'local': f'{fmt(start)}–{fmt(end)}', 'reset_local': fmt(reset)}


def in_window(db, now=None):
    now = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
    w = window(db, now)
    return w['start'] <= now < w['end']


def local_hours(db, now=None):
    """Pencere yerel saatlerle (başlangıç, bitiş) — saat başı; bitiş gece yarısını geçebilir (23, 1)."""
    w = window(db, now)
    a = (w['start'] + LOCAL).hour
    return a, (a + BLOCK) % 24
