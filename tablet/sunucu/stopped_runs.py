"""Duran Meczup işleri sessiz kalmasın (cihazda görüldü, 5 Aralık 2026).

Bir oda adımı düşünce (kota, zaman aşımı, ağ, model yok…) koşu "durdu" olur ve neden kaydedilir; ama zincir
"çalışıyor" görünmeye devam ediyordu: üst çubuk "1 iş çalışıyor", Meczup "Açık" diyordu; sohbete, Bugün'e,
telefona hiçbir şey gelmiyordu. Burada (0 token):

* İsteğin modelde **işlenmediği** kesin olan geçici nedenle (kota/hız sınırı, HTTP 429/503) duran iş 10 dakika
  sonra kendiliğinden yeniden denenir, en çok 3 kez; sohbete tek satır ("durdu: … · 10 dakika sonra kendim yeniden
  deneyeceğim"). Zaman aşımı ve ağ kopmasında istek işlenmiş olabilir (çift ücret riski): kendiliğinden denenmez,
  karar sahibin. M4: sahip Bugün'deki öneriyle "Meczup denesin" dediyse ve ücretli anahtar yoksa (her çağrı
  ücretsiz katmanda, çift ücret olamaz) bunlar da aynı kuralla kendiliğinden denenir.
* Geçici değilse ya da denemeler bittiyse sohbete tek satır ve Bugün'de "İşlem gerekiyor" altında satır;
  sahip Bugün'den yeniden dener ya da geri alır.
"""
from __future__ import annotations

import re
from datetime import datetime, timedelta, timezone

import owner_actions
import workspace_tools as studio

RETRY_MINUTES = 10
MAX_TRIES = 3
_TRANSIENT = re.compile(r'429|kota|hız sınırı|hiz siniri|ücretsiz sınır|ucretsiz sinir|işlenmedi|islenmedi|\b503\b',
                        re.IGNORECASE)


def _has(db, table):
    return bool(db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (table,)).fetchone())


def initialize(db):
    db.execute("""CREATE TABLE IF NOT EXISTS stopped_runs(
        run TEXT PRIMARY KEY, tries INTEGER NOT NULL, next_try TEXT NOT NULL, state TEXT NOT NULL,
        reason TEXT NOT NULL, updated TEXT NOT NULL)""")


def transient(reason):
    return bool(_TRANSIENT.search(str(reason or '')))


def reason_text(error):
    """Ekrana giden kısa neden: tek satır, ham kimlik/JSON yok."""
    text = ' '.join(str(error or '').split())
    text = re.sub(r'\b[0-9a-f]{24,}\b', '', text)
    text = re.sub(r'\{.*\}', '', text).strip(' .:-')
    return (text[:140].rstrip() + ('…' if len(text) > 140 else '')) or 'nedeni kaydedilmedi'


def _clear_requests(db, run):
    """Bloke adımların "belirsiz" ücretli istek kaydı silinir; aksi halde aynı adım yeniden çalışmaz."""
    import hashlib
    if not _has(db, 'paid_requests'):
        return
    for op in db.execute("SELECT ordinal,generation FROM personal_tool_operations WHERE run=? AND state='blocked'", (run,)):
        rid = hashlib.sha256((run + ':' + str(op['ordinal']) + ':' + str(op['generation'])).encode()).hexdigest()[:32]
        db.execute("DELETE FROM paid_requests WHERE id=? AND state='Belirsiz'", (rid,))


def _blocked(db):
    if not (_has(db, 'hierarchy_chains') and _has(db, 'personal_runs')):
        return []
    return db.execute("""SELECT c.run,c.work,c.goal,p.error,p.goal AS goal_id FROM hierarchy_chains c
        JOIN personal_runs p ON p.id=c.run WHERE c.state='running' AND p.state='blocked'""").fetchall()


def cycle(db, now=None):
    """Arka plan turu: duran zincirleri bulur, haber verir, geçici olanı vaktinde yeniden dener. Döner: olaylar."""
    import chain_voice
    initialize(db)
    now = now or datetime.now(timezone.utc)
    stamp = now.isoformat(timespec='microseconds')
    titles = {r['id']: r['title'] for r in db.execute('SELECT id,title FROM works')}
    out = []
    for row in _blocked(db):
        run = row['run']
        reason = reason_text(row['error'])
        goal = chain_voice._goal_text(db, row['goal'])
        title = titles.get(row['work'], '')
        saved = db.execute('SELECT * FROM stopped_runs WHERE run=?', (run,)).fetchone()
        if saved and saved['state'] == 'gave_up':
            continue
        tries = saved['tries'] if saved else 0
        # M4: sahip "Meczup denesin" dediyse ve ücretli anahtar yoksa (çift ücret olamaz) zaman aşımı da geçici.
        if (transient(row['error']) or owner_actions.retry_free_allowed(db, row['error'])) and tries < MAX_TRIES:
            if not saved or saved['state'] == 'resumed':
                nxt = (now + timedelta(minutes=RETRY_MINUTES)).isoformat(timespec='microseconds')
                db.execute('INSERT INTO stopped_runs VALUES(?,?,?,?,?,?) ON CONFLICT(run) DO UPDATE SET '
                           "next_try=excluded.next_try,state='waiting',reason=excluded.reason,updated=excluded.updated",
                           (run, tries, nxt, 'waiting', reason, stamp))
                chain_voice.post(db, f'durdu:{run}:{tries}', chain_voice.line(
                    '', title, f'“{goal}” işi durdu: {reason} · {RETRY_MINUTES} dakika sonra kendim yeniden deneyeceğim.',
                    ask=False))
                out.append(('waiting', run))
                continue
            if saved['next_try'] <= stamp:
                goal_state = db.execute('SELECT state FROM autonomous_goals WHERE id=?', (row['goal_id'],)).fetchone() \
                    if _has(db, 'autonomous_goals') else None
                if goal_state and goal_state[0] != 'running':
                    continue
                _clear_requests(db, run)
                db.execute("UPDATE personal_tool_operations SET state='pending',error='',attempt=0 WHERE run=? AND state='blocked'",
                           (run,))
                db.execute("UPDATE personal_runs SET state='running',error='',owner='',lease_until='' WHERE id=?", (run,))
                db.execute("UPDATE stopped_runs SET tries=tries+1,state='resumed',updated=? WHERE run=?", (stamp, run))
                out.append(('retried', run))
            continue
        db.execute('INSERT INTO stopped_runs VALUES(?,?,?,?,?,?) ON CONFLICT(run) DO UPDATE SET '
                   "state='gave_up',reason=excluded.reason,updated=excluded.updated",
                   (run, tries, stamp, 'gave_up', reason, stamp))
        tail = f' ({tries} kez yeniden denedim)' if tries else ''
        chain_voice.post(db, f'durdu-son:{run}:{tries}', chain_voice.line(
            '', title, f'“{goal}” işi durdu: {reason}{tail}. Bugün’de “İşlem gerekiyor” altında: yeniden dene ya da geri al.'))
        out.append(('gave_up', run))
    return out


def owner_retry(db, run):
    """Sahip Bugün'den "Yeniden dene": denemeler sıfırlanır, iş sürer. M4: zaman aşımında sayılır (öneri)."""
    initialize(db)
    blocked = db.execute("SELECT error FROM personal_runs WHERE id=? AND state='blocked'", (run,)).fetchone()
    if not blocked:
        raise ValueError('Bu iş durmuş değil.')
    owner_actions.note_owner_retry(db, blocked['error'])
    _clear_requests(db, run)
    db.execute("UPDATE personal_tool_operations SET state='pending',error='',attempt=0 WHERE run=? AND state='blocked'",
               (run,))
    db.execute("UPDATE personal_runs SET state='running',error='',owner='',lease_until='' WHERE id=?", (run,))
    db.execute('DELETE FROM stopped_runs WHERE run=?', (run,))
    return {'ok': True, 'run': run}
