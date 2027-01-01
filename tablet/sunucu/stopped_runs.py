"""Duran Meczup işleri sessiz kalmasın (cihazda görüldü, 5 Aralık 2026); M26 (8 Aralık): takılan işi Meczup kendisi
yeniden dener, gerçekten yapamıyorsa yalnız tek satır neden.

Bir oda adımı düşünce (kota, zaman aşımı, ağ, model yok…) koşu "durdu" olur ve neden kaydedilir. Burada (0 token):

* Ücretsiz katmanda (ücretli anahtar yok; çift ücret olamaz) her geçici neden — kota/hız sınırı, zaman aşımı, ağ
  kopması, boş cevap — **sessizce** yeniden denenir: 10, 20, 40, 80, 160 dakika arayla en çok 5 kez; kotada 1, 3, sonra 10 dakikada bir ve model cevap verince hemen (ADR-069). Ara haber
  yok (M26 ana ilkesi: ara durum raporu yok); satırın durumu "Takıldı · yeniden deniyorum".
* Ücretli anahtar varken yalnız isteğin işlenmediği kesin olan neden (429/503) kendiliğinden denenir; zaman
  aşımı ve ağda istek işlenmiş olabilir (çift ücret), karar sahibin (Bugün'de Yeniden dene / Geri al).
* Anahtar, izin ya da model hatası (400/403/404) yeniden denemeyle düzelmez: hemen tek satır.
* Denemeler bitince ya da düzelmeyecek nedende sohbete tek satır: "“…” işini bitiremedim: <neden>."
* Her turda ``chain_keeper.keep_alive``: sonuçlanmamış zincirin hedef süresi dolmaz (M26 kök nedeni).
"""
from __future__ import annotations

import re
from datetime import datetime, timedelta, timezone

import owner_actions
import workspace_tools as studio

RETRY_MINUTES = 10
MAX_TRIES = 5
_TRANSIENT = re.compile(r'429|kota|hız sınırı|hiz siniri|ücretsiz sınır|ucretsiz sinir|işlenmedi|islenmedi|\b503\b',
                        re.IGNORECASE)


def _has(db, table):
    return bool(db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (table,)).fetchone())


def initialize(db):
    db.execute("""CREATE TABLE IF NOT EXISTS stopped_runs(
        run TEXT PRIMARY KEY, tries INTEGER NOT NULL, next_try TEXT NOT NULL, state TEXT NOT NULL,
        reason TEXT NOT NULL, updated TEXT NOT NULL)""")


WAIT_MINUTES = 30
_MODEL_WAIT = re.compile(r'Model bağlı değil|Model bütçesi bu işe yetmiyor|Kitap metni(?:nin tamamı)? (?:ücretsiz modele gitmez|olabilir)|Ekran açılınca çizerim|Ekran açıkken kaydederim')


def model_waiting(reason):
    """L4: model/bütçe beklenen durma: şablon yazılmadı, iş vazgeçmeden bekler."""
    return bool(_MODEL_WAIT.search(str(reason or '')))


def wake_model_waits(db, now=None):
    """Model anahtarı girilince bekleyen işler yarım saat beklemeden hemen denenir."""
    initialize(db)
    stamp = (now or datetime.now(timezone.utc)).isoformat(timespec='microseconds')
    for row in _blocked(db):  # az önce durdu, arka plan turu daha görmedi: o da yarım saat beklemesin
        if model_waiting(row['error']):
            db.execute("INSERT OR IGNORE INTO stopped_runs VALUES(?,0,?,'waiting',?,?)", (row['run'], stamp, reason_text(row['error']), stamp))
    return db.execute("UPDATE stopped_runs SET next_try=? WHERE state='waiting' AND "
                      "(reason LIKE 'Model bağlı değil%' OR reason LIKE 'Model bütçesi%' OR reason LIKE 'Kitap metni%')", (stamp,)).rowcount


_PERMANENT = re.compile(r'HTTP (400|401|403|404)\b|izni yok|kullanılamıyor|kullanilamiyor|anahtar', re.IGNORECASE)


def transient(reason):
    return bool(_TRANSIENT.search(str(reason or '')))


def retryable(db, reason):
    """M26: Meczup bu durmayı kendisi yeniden dener mi? Ücretsiz katmanda kalıcı olmayan her neden; ücretli
    anahtarda yalnız işlenmediği kesin olan (çift ücret olmaz)."""
    if transient(reason):
        return True
    if _PERMANENT.search(str(reason or '')):
        return False
    return owner_actions.retry_free_allowed(db, reason)


KOTA_ARA = (1, 3, 10)  # dakika; dakikalık kota bir dakikada, günlük kota gece yenilenir. Geri çevrilen istek işlenmez, ücret doğurmaz.


def delay(tries, reason=''):
    """ADR-069: kota ve hız sınırında sık bakılır; öteki nedenlerde ara her denemede ikiye katlanır."""
    if transient(reason):
        return timedelta(minutes=KOTA_ARA[min(max(0, int(tries)), len(KOTA_ARA) - 1)])
    return timedelta(minutes=RETRY_MINUTES * (2 ** max(0, int(tries))))


def max_tries(reason=''):
    """Günlük kota yenilenene kadar (26 saat) vazgeçilmez."""
    return 26 * 60 // KOTA_ARA[-1] if transient(reason) else MAX_TRIES


def model_geldi(row, now):
    """Kota yüzünden bekleyen satır yazıldıktan sonra model cevap verdi mi?"""
    import model_hali
    answered = model_hali.cevap_ani(now)
    return bool(answered and transient(row['reason']) and answered > datetime.fromisoformat(row['updated']) + timedelta(seconds=1))


def reason_text(error):
    """Ekrana giden kısa neden: tek satır, ham kimlik/JSON yok."""
    text = ' '.join(str(error or '').split())
    text = re.sub(r'\b[0-9a-f]{24,}\b', '', text)
    text = re.sub(r'\{.*\}', '', text).strip(' .:-')
    return (text[:140].rstrip() + ('…' if len(text) > 140 else '')) or 'nedeni kaydedilmedi'


def _clear_requests(db, run):
    """Duran adımların "belirsiz" istek kaydı silinir; aksi halde aynı adım yeniden çalışmaz. ADR-068: iş ilk düşüşte durur ama adımı "pending"
    kalır; yalnız "blocked" adıma bakınca ilk yeniden deneme "Bu istek belirsiz. Yeni ücretli işlem başlatılmadı" diye boşa gidiyordu."""
    import hashlib
    if not _has(db, 'paid_requests'):
        return
    for op in db.execute("SELECT ordinal,generation FROM personal_tool_operations WHERE run=? AND (state='blocked' OR state='pending' AND attempt>0)", (run,)):
        rid = hashlib.sha256((run + ':' + str(op['ordinal']) + ':' + str(op['generation'])).encode()).hexdigest()[:32]
        db.execute("DELETE FROM paid_requests WHERE id=? AND state='Belirsiz'", (rid,))
    db.execute("UPDATE personal_tool_operations SET attempt=0 WHERE run=? AND state='pending'", (run,))


def _blocked(db):
    if not (_has(db, 'hierarchy_chains') and _has(db, 'personal_runs')):
        return []
    return db.execute("""SELECT c.run,c.work,c.goal,p.error,p.goal AS goal_id FROM hierarchy_chains c
        JOIN personal_runs p ON p.id=c.run WHERE c.state='running' AND p.state='blocked'""").fetchall()


def cycle(db, now=None):
    """Arka plan turu: duran zincirleri bulur, haber verir, geçici olanı vaktinde yeniden dener. Döner: olaylar."""
    import chain_keeper
    import chain_voice
    initialize(db)
    now = now or datetime.now(timezone.utc)
    stamp = now.isoformat(timespec='microseconds')
    chain_keeper.keep_alive(db, now)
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
        if model_waiting(row['error']):
            # L4 (K1): model ya da bütçe yok; iş vazgeçmeden bekler, sohbete haber gitmez, yarım saatte bir bakılır.
            if not saved or saved['state'] != 'waiting':
                db.execute('INSERT INTO stopped_runs VALUES(?,?,?,?,?,?) ON CONFLICT(run) DO UPDATE SET '
                           "next_try=excluded.next_try,state='waiting',reason=excluded.reason,updated=excluded.updated",
                           (run, tries, (now + timedelta(minutes=WAIT_MINUTES)).isoformat(timespec='microseconds'),
                            'waiting', reason, stamp))
                out.append(('waiting', run))
            elif saved['next_try'] <= stamp:
                _clear_requests(db, run)  # kitap kapısı çağrıdan önce durdurur: istek gönderilmedi
                db.execute("UPDATE personal_tool_operations SET state='pending',error='',attempt=0 WHERE run=? AND state='blocked'",
                           (run,))
                db.execute("UPDATE personal_runs SET state='running',error='',owner='',lease_until='' WHERE id=?", (run,))
                db.execute("UPDATE stopped_runs SET state='resumed',updated=? WHERE run=?", (stamp, run))
                out.append(('retried', run))
            continue
        if retryable(db, row['error']) and tries < max_tries(row['error']):
            if not saved or saved['state'] == 'resumed':
                nxt = (now + delay(tries, row['error'])).isoformat(timespec='microseconds')
                db.execute('INSERT INTO stopped_runs VALUES(?,?,?,?,?,?) ON CONFLICT(run) DO UPDATE SET '
                           "next_try=excluded.next_try,state='waiting',reason=excluded.reason,updated=excluded.updated",
                           (run, tries, nxt, 'waiting', reason, stamp))
                out.append(('waiting', run))  # M26: sessiz; sohbete ara haber gitmez
                continue
            if saved['next_try'] <= stamp or model_geldi(saved, now):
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
            '', title, f'“{goal}” işini bitiremedim: {reason}{tail}.', ask=False))
        out.append(('gave_up', run))
    return out


def owner_retry(db, run):
    """Sahip Bugün'den "Yeniden dene": denemeler sıfırlanır, iş sürer. M4: zaman aşımında sayılır (öneri)."""
    initialize(db)
    blocked = db.execute("SELECT error FROM personal_runs WHERE id=? AND state='blocked'", (run,)).fetchone()
    if not blocked:
        raise ValueError('Bu iş durmuş değil.')
    import chain_keeper
    chain_keeper.keep_alive(db, run=run)
    owner_actions.note_owner_retry(db, blocked['error'])
    _clear_requests(db, run)
    db.execute("UPDATE personal_tool_operations SET state='pending',error='',attempt=0 WHERE run=? AND state='blocked'",
               (run,))
    db.execute("UPDATE personal_runs SET state='running',error='',owner='',lease_until='' WHERE id=?", (run,))
    db.execute('DELETE FROM stopped_runs WHERE run=?', (run,))
    return {'ok': True, 'run': run}
