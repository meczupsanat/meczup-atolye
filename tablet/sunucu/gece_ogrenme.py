"""GEL-026-B4 · Gece öğrenmesi: gündüz tableti yormadan, gece (01–06, Wi-Fi + şarj; gece yedeğiyle aynı koşul)
ağır öğrenme işleri bir kez yapılır; sabah Bugün özetinde tek satır kalır (yalnız bir şey olduysa).

Gündüz S28 (`owner_touch.py`) ve M4 (`owner_actions.py`) aynen çalışır; burada yalnız:

1. **Düzeltme damıtma** (B1): Bugün'de bekleyen kural önerilerinin yerel (0 token) metnine ücretsiz modelle tek,
   somut, uygulanabilir bir "Damıtılmış kural" satırı eklenir; sahibin cümlesi, farktan çıkan izler ve altın örnek
   aynen kalır. Ücretsiz model yoksa atlanır (ücretli model çağrılmaz).
2. **Beceri evrimi**: etkin bir kuraldan sonra aynı yönde en az 2 yeni düzeltme geldiyse kural yetmiyor demektir;
   yeni kanıtla güncellenmiş sürüm önerisi açılır (onaylanınca aynı becerinin yeni sürümü olur; B3 kapısı yeniden
   ölçer).
3. **Hafıza budaması**: kalıcı olmuş bir kurala (B3 "kalıcı") dönüşmüş düzeltmelerin ayrı ajan notları istemlere
   tekrar tekrar girmesin diye emekliye ayrılır (silinmez; satır "Geri al" ile yerine döner). Çelişen eski kararlar
   zaten `memory_layers` yerine-geçme kaydıyla istem dışındadır; burada dokunulmaz.

§6.2 soğuk başlangıç: hiçbir şey kendiliğinden etkinleşmez — damıtma ve evrim yalnız öneriyi değiştirir/açar.
"""
from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone

import workspace_tools as studio

NIGHT_START, NIGHT_END = 1, 6
EVOLVE_NEW = 2         # etkin kuraldan sonra aynı yöndeki yeni düzeltme sayısı


def initialize(db):
    db.executescript("""
        CREATE TABLE IF NOT EXISTS night_learning_runs(
            night TEXT PRIMARY KEY, started TEXT NOT NULL, summary TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS memory_retired(
            id TEXT PRIMARY KEY, row_json TEXT NOT NULL, reason TEXT NOT NULL, night TEXT NOT NULL, retired TEXT NOT NULL);
    """)
    if 'distilled' not in {r[1] for r in db.execute('PRAGMA table_info(edit_rules)')}:
        db.execute("ALTER TABLE edit_rules ADD COLUMN distilled TEXT NOT NULL DEFAULT ''")


def _night_of(now):
    local = now.astimezone()
    return (local - timedelta(hours=NIGHT_END)).date().isoformat()  # 01–06 arası bir önceki günün gecesi


def due(db, now=None, local_hour=None, hours=None):
    """``hours``: L5 kota saati penceresi (yerel başlangıç, bitiş); yoksa 01–06."""
    now = now or datetime.now(timezone.utc)
    hour = local_hour if local_hour is not None else now.astimezone().hour
    start, end = hours or (NIGHT_START, NIGHT_END)
    inside = start <= hour < end if start < end else (hour >= start or hour < end)
    if not inside:
        return False
    return not db.execute('SELECT 1 FROM night_learning_runs WHERE night=?', (_night_of(now),)).fetchone()


# ------------------------------------------------------------------ 1. damıtma

def _distill_prompt(rule, rows):
    notes = [r['note'] for r in rows if r['note'].strip()][:6]
    import learning_loop
    pairs = [dict(zip(('önce', 'sonra'), learning_loop.ornek(r['before'], r['after'], 300)))
             for r in rows if r['before'] and r['after']][:3]
    return ('Sen bir ajan kural yazarı­sın. Aşağıda sahibin aynı ajana verdiği birbirine benzer düzeltmeler ve '
            'yerel olarak çıkarılmış kural var. Bunlardan TEK, somut, uygulanabilir bir kural yaz: en çok iki cümle, '
            'Türkçe, emir kipi; soyut tavsiye ("daha iyi yaz") değil, ajanın bir sonraki teslimde neyi farklı '
            'yapacağını söyle. Sahibin istediğinin tersini söyleme. Yalnız kural cümlesini döndür.\n'
            + json.dumps({'yerel_kural': rule, 'düzeltme_notları': notes, 'önce_sonra': pairs}, ensure_ascii=False))


def _distill_plan(db):
    """Damıtılacak kuralları kısa bir okumayla toplar; model çağrısı burada yapılmaz."""
    plan = []
    for er in db.execute("SELECT e.* FROM edit_rules e JOIN skill_growth_candidates c ON c.id=e.candidate "
                         "WHERE c.state='pending' AND c.proposal_id='' AND e.distilled='' LIMIT 10").fetchall():
        rows = [dict(r) for r in db.execute('SELECT * FROM edit_diffs WHERE cluster=? ORDER BY created', (er['cluster'],))]
        plan.append((dict(er), rows))
    return plan


def _distill_ask(plan, model_call):
    """Ağ çağrıları: hiçbir veritabanı bağlantısı ve yazma kilidi açıkken yapılmaz (yol haritası 35)."""
    answers = []
    for er, rows in plan:
        try:
            text = ' '.join(str(model_call(_distill_prompt(er['rule'], rows)) or '').split())[:400]
        except Exception:  # model düşerse yerel kural kalır
            text = ''
        if len(text) >= 12:
            answers.append((er, text))
    return answers


def _distill_apply(db, answers):
    """Yanıtları kısa bir yazmayla işler; bu arada sahip karar verdiyse o kural atlanır."""
    done = 0
    for er, text in answers:
        cand = db.execute("SELECT c.proposed_instructions FROM skill_growth_candidates c JOIN edit_rules e "
                          "ON e.candidate=c.id WHERE c.id=? AND e.cluster=? AND c.state='pending' "
                          "AND c.proposal_id='' AND e.distilled=''", (er['candidate'], er['cluster'])).fetchone()
        if cand is None:
            continue
        db.execute('UPDATE skill_growth_candidates SET proposed_instructions=?,description=? WHERE id=?',
                   (('Damıtılmış kural: ' + text + '\n\n' + cand['proposed_instructions'])[:3500], text[:280], er['candidate']))
        db.execute('UPDATE edit_rules SET distilled=? WHERE cluster=?', (text, er['cluster']))
        done += 1
    return done


def _distill(database, model_call):
    if model_call is None:
        return 0
    with database() as db:
        plan = _distill_plan(db)
    if not plan:
        return 0
    answers = _distill_ask(plan, model_call)
    if not answers:
        return 0
    with database() as db:
        return _distill_apply(db, answers)


# ------------------------------------------------------------------ 2. beceri evrimi

def _evolve(db):
    import learning_loop
    opened = 0
    for er in db.execute("SELECT e.*, c.work AS cwork, c.skill_id, c.skill_name, c.decided FROM edit_rules e "
                         "JOIN skill_growth_candidates c ON c.id=e.candidate WHERE c.state='approved'").fetchall():
        fresh = [dict(r) for r in db.execute('SELECT * FROM edit_diffs WHERE cluster=? AND created>? ORDER BY created',
                                             (er['cluster'], er['decided']))]
        if len(fresh) < EVOLVE_NEW:
            continue
        version_key = 'diff:' + er['cluster'] + ':' + fresh[-1]['id'][:8]
        if db.execute('SELECT 1 FROM skill_growth_candidates WHERE lesson_id=?', (version_key,)).fetchone():
            continue
        all_rows = [dict(r) for r in db.execute('SELECT * FROM edit_diffs WHERE cluster=? ORDER BY created', (er['cluster'],))]
        head, rule, example = learning_loop.rule_from(all_rows)
        old = db.execute('SELECT proposed_instructions FROM skill_growth_candidates WHERE id=?', (er['candidate'],)).fetchone()
        reach = next((line for line in old['proposed_instructions'].split('\n') if line.startswith('Kapsam: ')), '')
        text = (rule + ('\n' + reach if reach else '')
                + f'\nKural etkinken aynı yönde {len(fresh)} düzeltme daha geldi; bu sürüm onları da kapsar.'
                + ('\n\nAltın örnek (sahibin onayladığı hâl):\n' + example if example else ''))
        name = er['skill_name']
        db.execute('INSERT INTO skill_growth_candidates VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)',
                   (studio.identifier(), er['cwork'], er['room'], er['agent'], version_key, er['skill_id'],
                    (name + ' · yeni sürüm')[:100], rule.split('\n')[0][:280], text[:3500],
                    f'Etkin kurala rağmen {len(fresh)} benzer düzeltme geldi; onaylarsan kuralın yeni sürümü olur.',
                    'pending', '', studio.stamp(), ''))
        opened += 1
    return opened


# ------------------------------------------------------------------ 3. budama

def _prune(db, night):
    if not db.execute("SELECT 1 FROM sqlite_master WHERE name='skill_gates'").fetchone():
        return 0
    retired = 0
    for er in db.execute("SELECT e.cluster FROM edit_rules e JOIN skill_gates g ON g.candidate=e.candidate "
                         "WHERE g.state='kalici'").fetchall():
        lessons = [r['lesson'] for r in db.execute("SELECT lesson FROM edit_diffs WHERE cluster=? AND lesson!=''",
                                                   (er['cluster'],))]
        for lesson in lessons:
            for m in db.execute('SELECT * FROM memory WHERE source=?', ('lesson:' + lesson,)).fetchall():
                if db.execute('SELECT 1 FROM memory WHERE supersedes=?', (m['id'],)).fetchone():
                    continue
                db.execute('INSERT OR IGNORE INTO memory_retired VALUES(?,?,?,?,?)',
                           (m['id'], json.dumps(dict(m), ensure_ascii=False), 'kalıcı kurala dönüştü', night, studio.stamp()))
                db.execute('DELETE FROM memory WHERE id=?', (m['id'],))
                retired += 1
    return retired


def restore(db, night):
    """Sabah satırındaki "Geri al": o gece emekliye ayrılan notlar yerine döner."""
    back = 0
    for r in db.execute('SELECT * FROM memory_retired WHERE night=?', (night,)).fetchall():
        row = json.loads(r['row_json'])
        cols = ('id', 'work', 'room', 'agent', 'kind', 'note', 'supersedes', 'source', 'url', 'created')
        db.execute('INSERT OR IGNORE INTO memory(' + ','.join(cols) + ') VALUES(' + ','.join('?' * len(cols)) + ')',
                   tuple(row.get(c) for c in cols))
        db.execute('DELETE FROM memory_retired WHERE id=?', (r['id'],))
        back += 1
    return back


# ------------------------------------------------------------------ döngü

def cycle(database, *, model_call=None, conditions=None, now=None, local_hour=None, force=False, root=None, hours=None):
    """Gece bir kez. Döner: {'kind': 'not_due'|'waiting'|'done', ...}."""
    import nightly_backup
    now = now or datetime.now(timezone.utc)
    with database() as db:
        initialize(db)
        if not force and not due(db, now, local_hour, hours):
            return {'kind': 'not_due'}
    reason = nightly_backup.wait_reason(conditions() if callable(conditions) else conditions)
    if reason:
        return {'kind': 'waiting', 'reason': reason}
    night = _night_of(now)
    distilled = _distill(database, model_call)
    with database() as db:
        evolved = _evolve(db)
        pruned = _prune(db, night)
        import kutuphane  # GEL-026-B6: reddedilen üretimin ağır dosyası 7 gün sonra kalkar; istem + neden kalır
        files = kutuphane.prune(db, root, now)
        summary = {'distilled': distilled, 'evolved': evolved, 'pruned': pruned, 'files': files}
        db.execute('INSERT OR REPLACE INTO night_learning_runs VALUES(?,?,?)', (night, studio.stamp(), json.dumps(summary)))
        parts = ([f'{distilled} kural önerisi damıtıldı'] if distilled else []) + \
                ([f'{evolved} kuralın yeni sürümü önerildi'] if evolved else []) + \
                ([f'{pruned} eski not kalıcı kurala katıldı'] if pruned else []) + \
                ([f'{files} reddedilen üretim dosyası kaldırıldı (istemi ve nedeni kayıtlı)'] if files else [])
        if parts:
            import owner_actions
            owner_actions.night_learned(db, night, 'Gece öğrenmesi: ' + ' · '.join(parts) + '.', undo=bool(pruned))
    return {'kind': 'done', 'night': night, **summary}
