"""Evidence-based skill feedback. Proposed changes never activate themselves."""
import json
import workspace_tools as studio


def initialize(db):
    db.executescript('''
      CREATE TABLE IF NOT EXISTS work_lessons(
        id TEXT PRIMARY KEY,work TEXT NOT NULL,room TEXT NOT NULL,agent TEXT NOT NULL,
        subject TEXT NOT NULL,kind TEXT NOT NULL,note TEXT NOT NULL,evidence TEXT NOT NULL,
        created TEXT NOT NULL,UNIQUE(work,subject,kind));
      CREATE TABLE IF NOT EXISTS skill_growth_candidates(
        id TEXT PRIMARY KEY,work TEXT NOT NULL,room TEXT NOT NULL,agent TEXT NOT NULL,
        lesson_id TEXT NOT NULL,skill_id TEXT NOT NULL,skill_name TEXT NOT NULL,
        description TEXT NOT NULL,proposed_instructions TEXT NOT NULL,
        rationale TEXT NOT NULL,state TEXT NOT NULL,proposal_id TEXT NOT NULL,
        created TEXT NOT NULL,decided TEXT NOT NULL,
        UNIQUE(work,lesson_id,skill_id));
      CREATE INDEX IF NOT EXISTS skill_growth_scope ON skill_growth_candidates(work,room,agent,state);
      CREATE TABLE IF NOT EXISTS edit_diffs(
        id TEXT PRIMARY KEY,work TEXT NOT NULL,room TEXT NOT NULL,agent TEXT NOT NULL,
        job TEXT NOT NULL,source TEXT NOT NULL,note TEXT NOT NULL,before TEXT NOT NULL,
        after TEXT NOT NULL,lesson TEXT NOT NULL,cluster TEXT NOT NULL,created TEXT NOT NULL);
      CREATE INDEX IF NOT EXISTS edit_diffs_scope ON edit_diffs(room,agent,cluster,created);
      CREATE INDEX IF NOT EXISTS edit_diffs_job ON edit_diffs(job,after);
      CREATE TABLE IF NOT EXISTS edit_rules(
        cluster TEXT PRIMARY KEY,candidate TEXT NOT NULL,room TEXT NOT NULL,agent TEXT NOT NULL,
        work TEXT NOT NULL,rule TEXT NOT NULL,example TEXT NOT NULL,members INTEGER NOT NULL,
        created TEXT NOT NULL,updated TEXT NOT NULL,scope TEXT NOT NULL DEFAULT 'oda');
    ''')
    db.execute('''CREATE TABLE IF NOT EXISTS skill_gates(
        candidate TEXT PRIMARY KEY,work TEXT NOT NULL,room TEXT NOT NULL,agent TEXT NOT NULL,scope TEXT NOT NULL,
        activated TEXT NOT NULL,base_ok INTEGER NOT NULL,base_n INTEGER NOT NULL,state TEXT NOT NULL,
        after_ok INTEGER NOT NULL DEFAULT 0,after_n INTEGER NOT NULL DEFAULT 0,decided TEXT NOT NULL DEFAULT '',
        note TEXT NOT NULL DEFAULT '')''')
    db.execute("CREATE INDEX IF NOT EXISTS skill_gates_open ON skill_gates(room,agent,state)")
    if 'scope' not in {r[1] for r in db.execute('PRAGMA table_info(edit_rules)')}:
        db.execute("ALTER TABLE edit_rules ADD COLUMN scope TEXT NOT NULL DEFAULT 'oda'")


def record(db,*,work,room,agent,subject,kind,note,evidence):
    studio.scope(db,{'work':work,'room':room,'agent':agent})
    if kind not in ('failure','verified_result','human_feedback','research_insight'):raise ValueError('Öğrenme kanıtı türü geçersiz.')
    if not evidence or not note:raise ValueError('Kanıt ve gerekçe gerekli.')
    identity=studio.identifier()
    db.execute('INSERT OR IGNORE INTO work_lessons VALUES(?,?,?,?,?,?,?,?,?)',
        (identity,work,room,agent,subject,kind,str(note)[:2000],str(evidence)[:2000],studio.stamp()))
    row=db.execute('SELECT * FROM work_lessons WHERE work=? AND subject=? AND kind=?',(work,subject,kind)).fetchone()
    source='lesson:'+row['id']
    if not db.execute('SELECT 1 FROM memory WHERE source=?',(source,)).fetchone():
        prefix={'failure':'Önceki başarısız deneme: ','research_insight':'Alan araştırması uzmanlık notu: '}.get(kind,'Kanıtlı çalışma gözlemi: ')
        db.execute('INSERT INTO memory VALUES(?,?,?,?,?,?,?,?,?,?)',
            (studio.identifier(),work,room,agent,'Ajan notu',prefix+row['note'],
             None,source,None,studio.stamp()))
    return dict(row)


def listing(db,work,room,agent):
    studio.scope(db,{'work':work,'room':room,'agent':agent})
    lessons=[dict(r) for r in db.execute('SELECT * FROM work_lessons WHERE work=? AND room=? AND agent=? ORDER BY created DESC LIMIT 100',(work,room,agent))]
    cases=[dict(r) for r in db.execute('SELECT r.verdict,r.method_version,r.created,r.case_id FROM agent_evaluation_runs r JOIN agent_evaluation_cases c ON c.id=r.case_id WHERE c.work=? AND c.room=? AND c.agent=? ORDER BY r.created DESC LIMIT 200',(work,room,agent))]
    versions={}
    for item in cases:
        counts=versions.setdefault(item['method_version'],{'evaluations':0,'passed':0,'failed':0})
        counts['evaluations']+=1;counts['passed']+=item['verdict']=='Geçti';counts['failed']+=item['verdict']=='Geçmedi'
    candidates=[dict(r) for r in db.execute('SELECT * FROM skill_growth_candidates WHERE work=? AND room=? AND agent=? ORDER BY created DESC LIMIT 50',(work,room,agent))]
    return {'lessons':lessons,'method_comparisons':versions,'growth_candidates':candidates,
            'notice':'Karşılaştırma yalnız kayıtlı insan değerlendirmelerine dayanır. Yöntem veya beceri otomatik değiştirilmez.'}


def propose(db,data):
    import agent_skills
    work,room,agent=studio.scope(db,data)
    lesson=db.execute('SELECT * FROM work_lessons WHERE id=? AND work=? AND room=? AND agent=?',(data.get('lesson'),work,room,agent)).fetchone()
    if not lesson:raise ValueError('Beceri önerisi için bu ajana ait gerçek ders kaydı seç.')
    # Delegate all version, scope and approval rules to the existing skill system.
    return agent_skills.propose(db,{**data,
        'instructions':studio.field(data,'instructions',2800)+'\n\nDayanak: '+lesson['id']+' · '+lesson['evidence'][:900]})


def extract_skill_candidate(db,data):
    """Post-task skill refinement proposal; strictly awaits explicit owner approval."""
    import re
    work,room,agent=studio.scope(db,data)
    lesson_id=studio.field(data,'lesson',32)
    lesson=db.execute('SELECT * FROM work_lessons WHERE id=? AND work=? AND room=? AND agent=?',(lesson_id,work,room,agent)).fetchone()
    if not lesson:raise ValueError('Beceri gelişim adayı için bu ajana ait gerçek ders kaydı seç.')
    raw_slug=studio.field(data,'skill_id',44,False) or ('ozel-ders-'+lesson['id'][:8])
    cleaned=re.sub(r'[^a-z0-9-]+','-',raw_slug.lower()).strip('-')
    if not cleaned.startswith('ozel-'):cleaned='ozel-'+cleaned
    skill_id=cleaned[:40]
    skill_name=studio.field(data,'skill_name',100)
    description=studio.field(data,'description',280)
    improvement=studio.field(data,'improvement',2000)
    rationale=studio.field(data,'rationale',600,False) or f"Ders ({lesson['kind']}): {lesson['note'][:300]}"
    existing=db.execute('SELECT * FROM skill_growth_candidates WHERE work=? AND lesson_id=? AND skill_id=?',(work,lesson_id,skill_id)).fetchone()
    if existing:return {**dict(existing),'replayed':True}
    proposed=improvement+'\n\nKanıt dersi: '+lesson['id']+' · '+lesson['evidence'][:500]
    identity=studio.identifier()
    db.execute('INSERT INTO skill_growth_candidates VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)',
        (identity,work,room,agent,lesson_id,skill_id,skill_name,description,proposed[:3500],
         rationale,'pending','',studio.stamp(),''))
    return {'id':identity,'work':work,'room':room,'agent':agent,'lesson_id':lesson_id,
            'skill_id':skill_id,'skill_name':skill_name,'state':'pending','replayed':False,
            'notice':'Beceri gelişim adayı oluşturuldu. Sizin açık onayınız olmadan etkinleşmez.'}


def decide_skill_growth(db,data):
    """Owner explicitly approves (immediately activating the versioned skill in one click), defers, or rejects."""
    import agent_skills
    work=studio.field(data,'work',32);studio.work_row(db,work)
    candidate_id=studio.field(data,'id',32)
    row=db.execute('SELECT * FROM skill_growth_candidates WHERE id=? AND work=?',(candidate_id,work)).fetchone()
    if not row:raise ValueError('Beceri gelişim adayını seç.')
    decision=studio.field(data,'decision',24)
    if decision not in ('approved','deferred','rejected'):
        raise ValueError('Karar approved, deferred veya rejected olmalı.')
    proposal_id=row['proposal_id']
    activated=None
    if decision=='approved':
        if data.get('confirmed') is not True:
            raise ValueError('Beceri önerisini onaylamak için açık onay gerekli.')
        if not proposal_id:
            created=agent_skills.propose(db,{
                'work':work,'room':row['room'],'agent':row['agent'],
                'skill_id':row['skill_id'],'name':row['skill_name'],
                'description':row['description'],'instructions':row['proposed_instructions'],
                'note':row['rationale'][:240]})
            proposal_id=created['id']
        # Single-click activation: owner already explicitly confirmed above, so activate immediately!
        activated=agent_skills.approve_proposal(db,{'id':proposal_id,'confirmed':True})
        # GEL-026-B2: kapsam mirası — B1 kuralı kendi çıkarılan kapsamıyla, öteki beceriler oda geneli.
        cluster=row['lesson_id'].split(':')[1] if row['lesson_id'].startswith('diff:') else ''
        rule=db.execute('SELECT scope FROM edit_rules WHERE cluster=?',(cluster,)).fetchone() if cluster else None
        ref=row['lesson_id'][4:] if row['lesson_id'].startswith('ref:') else ''  # GEL-026-B7: referans tekniği
        import referans
        agent_skills.set_scope(db,work,row['room'],row['agent'],row['skill_id'],
                               rule['scope'] if rule else referans.scope_of(db,ref) if ref else 'oda')
        if cluster:  # GEL-026-B4: gece önerilen yeni sürüm onaylandı — önceki sürüm ve kapısı yerini bırakır
            olds=[r['id'] for r in db.execute("SELECT id FROM skill_growth_candidates WHERE work=? AND room=? AND agent=? "
                  "AND skill_id=? AND state='approved' AND id!=?",(work,row['room'],row['agent'],row['skill_id'],candidate_id))]
            for old_id in olds:
                db.execute("UPDATE skill_growth_candidates SET state='superseded' WHERE id=?",(old_id,))
                if _gates_ready(db):
                    db.execute("UPDATE skill_gates SET state='yerine_gecti',decided=? WHERE candidate=? AND state='olcum'",(studio.stamp(),old_id))
            db.execute('UPDATE edit_rules SET candidate=? WHERE cluster=?',(candidate_id,cluster))
    db.execute('UPDATE skill_growth_candidates SET state=?,proposal_id=?,decided=? WHERE id=?',
        (decision,proposal_id,studio.stamp(),candidate_id))
    if row['lesson_id'].startswith('ref:'):  # GEL-026-B7: alınan kural olur, alınmayan bir daha önerilmez
        import referans
        referans.on_decision(db,row['lesson_id'][4:],decision)
    out=dict(db.execute('SELECT * FROM skill_growth_candidates WHERE id=?',(candidate_id,)).fetchone())
    if activated:
        out['activated']=True
        out['skill_version']=activated.get('version')
        import owner_actions  # GEL-026-B1: özette "Yeni kural etkin · Geri al"
        owner_actions.skill_activated(db,candidate_id,row['skill_name'])
        gate_open(db,candidate_id)  # GEL-026-B3: sonraki 5 iş ölçülür
    return out


def list_all_pending_candidates(db,limit=30):
    return [dict(r) for r in db.execute(
        "SELECT c.*, w.title AS work_title FROM skill_growth_candidates c "
        "LEFT JOIN works w ON w.id=c.work WHERE c.state='pending' ORDER BY c.created DESC LIMIT ?",
        (limit,),
    )]


def list_room_lessons(db,work,room,limit=8):
    """Return both current-work room lessons AND cross-work domain research expertise for this room."""
    if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='work_lessons'").fetchone():
        return []
    import bilgi_kasasi
    sinir=bilgi_kasasi.eski_sinir(db)  # eski sürümün habere uydurduğu fayda ders diye gitmez
    work_rows=[dict(r) for r in db.execute(
        "SELECT agent,kind,note,created FROM work_lessons WHERE work=? AND room=? AND (kind='human_feedback' OR kind='research_insight' AND created>=?) "
        "AND note NOT LIKE 'Kaynakları doğrulanan bu teslim%' ORDER BY created DESC LIMIT ?",  # kota hatası ve "onaylandı" ders değildir
        (work,room,sinir,limit))]
    research_rows=[dict(r) for r in db.execute(
        "SELECT agent,kind,note,created FROM work_lessons WHERE room=? AND kind='research_insight' AND created>=? "
        "ORDER BY created DESC LIMIT ?",
        (room,sinir,limit))]
    merged,seen=[],set()
    for row in work_rows+research_rows:
        key=(row['agent'],row['kind'],row['note'].strip()[:160])
        if key in seen:
            continue
        seen.add(key)
        merged.append({'agent':row['agent'],'kind':row['kind'],'note':row['note']})
        if len(merged)>=limit:
            break
    return merged





# ------------------------------------------------------------------ GEL-026-B1: düzenleme farkından öğrenme
# Sahibin düzeltmesi (not + önce → sonra) ya da onaylamadan önce kendi yaptığı düzenleme `edit_diffs`'e yazılır
# (0 token). Aynı oda × ajanda birbirine benzeyen 3 düzeltme biriktiğinde soyut tavsiye değil somut kural ve bir
# altın örnek (önce → sonra) çıkar; Bugün'de/telefonda "Beceri gelişimi" satırı olarak tek dokunuşla onaylanır,
# onaylanınca ajan becerisi olur (agent_skills; zincir istemine girer), özette "Geri al" kalır.
# §6.2 soğuk başlangıç: yalnız kayıt + öneri; kendiliğinden hiçbir şey etkinleşmez. Eşikler ilk gerçek kullanımdan
# sonra bir kez ayarlanır.
import re as _re
from datetime import datetime as _dt, timedelta as _td, timezone as _tz

DIFF_NEED = 3            # benzer düzeltme sayısı
DIFF_WINDOW_DAYS = 90    # ancak bu kadar yeni düzeltmeler birlikte sayılır
DIFF_MIN_SHARED = 2      # iki düzeltmenin ortak öz sayısı
DIFF_MIN_OVERLAP = 0.4   # ortak öz / küçük kümenin büyüklüğü
DIFF_LOCAL = 12          # bundan çok kelimesi değişen yazı yeniden yazılmıştır; tek tek kelimeler iz sayılmaz
ORNEK = 'Altın örnek'    # kural metninde örneğin başlığı
_STOP = {
    'bir', 'bu', 'su', 'şu', 'o', 've', 'ile', 'icin', 'için', 'da', 'de', 'daha', 'cok', 'çok', 'gibi', 'ama',
    'olsun', 'olarak', 'olan', 'yap', 'yaz', 'lutfen', 'lütfen', 'biraz', 'her', 'hep', 'sadece', 'yalniz', 'yalnız',
    'kullanici', 'kullanıcı', 'duzeltme', 'düzeltme', 'düzelt', 'bunu', 'talebi', 'metin', 'metni', 'burada', 'olmasin', 'olmasın',
    'ise', 'icinde', 'içinde', 'kadar', 'sonra', 'once', 'önce', 'tum', 'tüm', 'yeniden', 'tekrar',
}


def _fold(text):
    import work_context
    return work_context.folded(text)


def _words(text):
    return [w for w in _re.findall(r'[a-z0-9]{3,}', _fold(text)) if w not in {_fold(s) for s in _STOP}]


def _stem(word):
    return word if word.isdigit() else word[:5]


def _signals(before, after):
    """Önce → sonra farkının sözsüz izleri: kısaldı/uzadı, çıkarılan ve eklenen sözcükler."""
    out = set()
    if not before or not after:
        return out
    b, a = len(before.strip()), len(after.strip())
    if b and a <= b * 0.8:
        out.add('~kisalt')
    elif b and a >= b * 1.25:
        out.add('~uzat')
    bw, aw = {_stem(w) for w in _words(before)}, {_stem(w) for w in _words(after)}
    if len(bw ^ aw) <= DIFF_LOCAL:  # B13: yazının tamamı değiştiyse giden kelimeler "yasak" değildir
        out |= {'-' + w for w in bw - aw} | {'+' + w for w in aw - bw}
    return out


def _features(row):
    return {_stem(w) for w in _words(row['note'])} | _signals(row['before'], row['after'])


def _similar(f1, f2):
    def close(a, b):
        shared, small = a & b, min(len(a), len(b))
        return bool(small) and len(shared) >= min(DIFF_MIN_SHARED, small) and len(shared) / small >= DIFF_MIN_OVERLAP

    # B13: iki düzeltmede de sahibin sözü varsa ölçü odur: yazıların konusu (değişen kelimeler) ayrı olabilir, ikisinin
    # de kısalmış olması ise onları benzer yapmaz. Söz yoksa yalnız farkın izine bakılır.
    said1, said2 = ({x for x in f if x[0] not in '+-~'} for f in (f1, f2))
    if not (said1 and said2):
        return close(f1, f2)
    return close(said1, said2) or close(*({x for x in f if x[0] != '~'} for f in (f1, f2)))


def _ready(db):
    return bool(db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='edit_diffs'").fetchone())


def _kitapsiz(db, text):
    """Kural başka eserlerin istemine de girer: kitabın dizesi örnek olarak saklanmaz."""
    import kitap_metni
    try:
        return kitap_metni.gizle(db, str(text or ''))
    except RuntimeError:
        return ''


def capture(db, *, work, room, agent, source, before='', after='', note='', job='', lesson=''):
    """Bir düzeltmeyi (ya da onay öncesi düzenlemeyi) kaydeder; benzerleri 3'e ulaştıysa kural önerisi açar."""
    if not _ready(db):
        return None
    before, after, note = _kitapsiz(db, before)[:4000], _kitapsiz(db, after)[:4000], _kitapsiz(db, note)[:1000]
    if not room or not agent or not (note.strip() or (before.strip() and after.strip() and before.strip() != after.strip())):
        return None
    identity = studio.identifier()
    db.execute('INSERT INTO edit_diffs VALUES(?,?,?,?,?,?,?,?,?,?,?,?)',
               (identity, work or '', room, agent, job or '', source, note, before, after, lesson or '', '', studio.stamp()))
    return _consider(db, identity)


def fill_after(db, job, after):
    """Düzeltmeden sonra aynı işin yeni teslimi geldi: açık düzeltmenin "sonra"sı dolar."""
    if not job or not str(after or '').strip() or not _ready(db):
        return None
    row = db.execute("SELECT id FROM edit_diffs WHERE job=? AND after='' ORDER BY created DESC LIMIT 1", (job,)).fetchone()
    if not row:
        return None
    db.execute('UPDATE edit_diffs SET after=? WHERE id=?', (_kitapsiz(db, after)[:4000], row['id']))
    return _consider(db, row['id'])


def _consider(db, identity):
    row = db.execute('SELECT * FROM edit_diffs WHERE id=?', (identity,)).fetchone()
    mine = _features(row)
    if not mine:
        return None
    since = (_dt.now(_tz.utc) - _td(days=DIFF_WINDOW_DAYS)).isoformat(timespec='seconds')
    others = [r for r in db.execute('SELECT * FROM edit_diffs WHERE room=? AND agent=? AND id!=? AND created>=? '
                                    'ORDER BY created DESC LIMIT 200', (row['room'], row['agent'], identity, since))]
    alike = [r for r in others if _similar(mine, _features(r))]
    # Zaten bir kurala bağlanmış benzer düzeltme varsa bu da ona katılır (öneri bekliyorsa sayısı ve örneği tazelenir).
    joined = next((r['cluster'] for r in alike if r['cluster']), '')
    if joined:
        db.execute('UPDATE edit_diffs SET cluster=? WHERE id=?', (joined, identity))
        return _refresh(db, joined)
    free = [r for r in alike if not r['cluster']]
    if len(free) + 1 < DIFF_NEED:
        return None
    cluster = studio.identifier()
    for r in [row, *free]:
        db.execute('UPDATE edit_diffs SET cluster=? WHERE id=?', (cluster, r['id']))
    return _refresh(db, cluster)


def _surface(rows, stem):
    for r in rows:
        for w in _re.findall(r'\w{3,}', r['note'] + ' ' + r['before'] + ' ' + r['after']):
            if _stem(_fold(w)) == stem:
                return w
    return stem


def _shorten(text, size):
    text = ' '.join(str(text).split())
    return text if len(text) <= size else text[:size - 1].rstrip() + '…'


def ornek(before, after, size=260):
    """(önce, sonra): iki metnin ayrıldığı yerden kesit; başı aynı kalan uzun yazıda fark örneğin dışında kalmasın."""
    before, after = ' '.join(str(before).split()), ' '.join(str(after).split())
    at = next((i for i, (x, y) in enumerate(zip(before, after)) if x != y), min(len(before), len(after)))
    start = 0
    if at >= size // 2:
        ends = [m.end() for m in _re.finditer(r'[.!?…] ', before[:at])]
        start = ends[-1] if ends else before.rfind(' ', 0, at - 40) + 1
    lead = '… ' if start else ''
    return lead + _shorten(before[start:], size), lead + _shorten(after[start:], size)


def rule_from(rows):
    """Benzer düzeltmelerden somut kural + altın örnek (0 token). Döner: (kısa başlık, kural metni, örnek)."""
    feats = [_features(r) for r in rows]
    noted = [i for i, r in enumerate(rows) if r['note'].strip()]
    # Temsilci not: ötekilerle en çok öz paylaşan (eşitlikte en yeni) — sahibin kendi cümlesi, kutbu korunur.
    rep = max(noted, key=lambda i: (sum(len(feats[i] & f) for j, f in enumerate(feats) if j != i), rows[i]['created'])) \
        if noted else None
    lines = []
    head = ''
    if rep is not None:
        said = [_re.sub(r'^(?:Kullanıcı düzeltme talebi:\s*)?(?:(?:bunu|şunu|yazıyı)?\s*düzelt\w*\s*[,:;.–-]+\s*)?', '',
                        r['note'], flags=_re.I).strip() or r['note'].strip() for r in rows]
        head = _shorten(said[rep], 90)
        lines.append('Kural: ' + head.rstrip('.') + '.')
    count = len(rows)
    short = sum('~kisalt' in f for f in feats)
    longer = sum('~uzat' in f for f in feats)
    if short >= 2:
        ratios = [len(r['after']) / len(r['before']) for r in rows if r['before'] and r['after']]
        cut = round(100 * (1 - sum(ratios) / len(ratios))) if ratios else 0
        lines.append(f'Metni kısa tut: düzeltilen {short} işte metin ortalama %{max(cut, 0)} kısaldı.')
        head = head or 'Metni kısa tut'
    elif longer >= 2:
        lines.append(f'Metni kısa kesme: düzeltilen {longer} işte metin uzatıldı.')
        head = head or 'Metni kısa kesme'
    common = {}
    for f in feats:
        for x in f:
            if x[:1] in '+-':
                common[x] = common.get(x, 0) + 1
    dropped = [_surface(rows, x[1:]) for x, n in sorted(common.items()) if x[0] == '-' and n >= 2][:6]
    added = [_surface(rows, x[1:]) for x, n in sorted(common.items()) if x[0] == '+' and n >= 2][:6]
    if dropped:
        lines.append('Şunları kullanma: ' + ', '.join(dropped) + '.')
        head = head or ('Kullanma: ' + ', '.join(dropped[:3]))
    if added:
        lines.append('Şunları ekle: ' + ', '.join(added) + '.')
        head = head or ('Ekle: ' + ', '.join(added[:3]))
    others = list(dict.fromkeys(_shorten(t, 160) for t in said if t and _fold(t) != _fold(said[rep])))[:3] if noted else []
    if others:
        lines.append('Aynı yöndeki öteki düzeltmeler: ' + ' · '.join('“' + o + '”' for o in others))
    full = [r for r in rows if r['before'].strip() and r['after'].strip()]
    gold = max(full, key=lambda r: r['created']) if full else None
    example = 'Önce: {}\nSonra: {}'.format(*ornek(gold['before'], gold['after'])) if gold else ''
    return head or 'Düzeltme kuralı', '\n'.join(lines), example


_ONLY_HERE = _re.compile(r'\b(?:bu|sadece bu|yalniz bu|yalnizca bu)\s+(?:eser|bolum|kapak|sarki|video|klip|siir|metin|'
                         r'parca|gorsel|paylasim)\w*|\b(?:buna|bu esere|bu bolume) ozel\b|\byalniz(?:ca)? burada\b')


def scope_for(db, rows):
    """GEL-026-B2: kuralın kapsamı — "eser" (bu esere/kapağa özel düzeltme), "seri" ya da "oda" (kalıcı oda kuralı)."""
    import agent_skills
    works = sorted({r['work'] for r in rows if r['work']})
    text = ' '.join(_fold(r['note']) for r in rows)
    series = {agent_skills.series_of(db, w) for w in works}
    one_series = next(iter(series)) if len(series) == 1 else ''
    if one_series and (_re.search(r'\bseri\w*', text) or _fold(one_series) in text):
        return 'seri'
    if len(works) == 1:
        title = db.execute('SELECT title FROM works WHERE id=?', (works[0],)).fetchone()
        if _ONLY_HERE.search(text) or (title and len(title[0]) >= 3 and _fold(title[0]) in text):
            return 'eser'
    return 'oda'


def _room_work(db, room):
    """Esersiz düzeltmelerin oda geneli kuralı için o odanın açık olduğu en yeni eser (beceri bir esere yazılır)."""
    for row in db.execute('SELECT id, rooms FROM works ORDER BY created DESC LIMIT 200'):
        try:
            if room in json.loads(row['rooms']):
                return row['id']
        except (TypeError, ValueError):
            continue
    return ''


def _refresh(db, cluster):
    rows = [dict(r) for r in db.execute('SELECT * FROM edit_diffs WHERE cluster=? ORDER BY created', (cluster,))]
    if len(rows) < DIFF_NEED:
        return None
    room, agent = rows[-1]['room'], rows[-1]['agent']
    work = next((r['work'] for r in reversed(rows) if r['work']), '')
    head, rule, example = rule_from(rows)
    import agent_skills
    scope = scope_for(db, rows)
    if not work and scope == 'oda':
        work = _room_work(db, room)
    reach = {'oda': 'Kapsam: oda geneli — bu ajanın bütün eserlerinde uygulanır.',
             'seri': 'Kapsam: bu seri — ' + (agent_skills.series_of(db, work) or '') + ' serisinin eserlerinde uygulanır.',
             'eser': 'Kapsam: yalnız bu eser — başka eserlere taşınmaz.'}[scope]
    if scope == 'eser':
        title = db.execute('SELECT title FROM works WHERE id=?', (work,)).fetchone() if work else None
        reach = 'Kapsam: yalnız ' + (title[0] if title else 'bu eser') + ' — başka eserlere taşınmaz.'
    rule = rule + '\n' + reach
    name = _shorten(agent + ': ' + head, 100 - len(agent_skills.SCOPES[scope]) - 3) + ' (' + agent_skills.SCOPES[scope] + ')'
    instructions = (rule + ('\n\nAltın örnek (sahibin onayladığı hâl):\n' + example if example else '')
                    + f'\n\nDayanak: {len(rows)} benzer düzeltme (' + rows[0]['created'][:10] + ' – '
                    + rows[-1]['created'][:10] + ').')
    if len(instructions) < 60:
        instructions += '\nBu kuralı her teslimde uygula; uymayan teslimi göndermeden düzelt.'
    now = studio.stamp()
    known = db.execute('SELECT * FROM edit_rules WHERE cluster=?', (cluster,)).fetchone()
    if known:
        cand = db.execute('SELECT * FROM skill_growth_candidates WHERE id=?', (known['candidate'],)).fetchone()
        db.execute('UPDATE edit_rules SET rule=?,example=?,members=?,updated=?,scope=? WHERE cluster=?',
                   (rule, example, len(rows), now, scope, cluster))
        if cand and cand['state'] == 'pending' and not cand['proposal_id']:
            db.execute('UPDATE skill_growth_candidates SET skill_name=?,description=?,proposed_instructions=?,rationale=? '
                       'WHERE id=?',
                       (name, _shorten(rule.split('\n')[0], 280), instructions[:3500],
                        f'{len(rows)} benzer düzeltmenden çıkarıldı; onaylarsan kalıcı ajan kuralı olur.', cand['id']))
        return {'cluster': cluster, 'candidate': known['candidate'], 'members': len(rows), 'updated': True}
    if not work:
        return {'cluster': cluster, 'candidate': '', 'members': len(rows), 'waiting': 'eser'}
    try:
        studio.scope(db, {'work': work, 'room': room, 'agent': agent})
    except ValueError:
        return {'cluster': cluster, 'candidate': '', 'members': len(rows), 'waiting': 'erişim'}
    identity = studio.identifier()
    db.execute('INSERT INTO skill_growth_candidates VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)',
               (identity, work, room, agent, 'diff:' + cluster, 'ozel-kural-' + cluster[:12],
                name, _shorten(rule.split('\n')[0], 280), instructions[:3500],
                f'{len(rows)} benzer düzeltmenden çıkarıldı; onaylarsan kalıcı ajan kuralı olur.',
                'pending', '', now, ''))
    db.execute('INSERT INTO edit_rules(cluster,candidate,room,agent,work,rule,example,members,created,updated,scope) '
               'VALUES(?,?,?,?,?,?,?,?,?,?,?)',
               (cluster, identity, room, agent, work, rule, example, len(rows), now, now, scope))
    return {'cluster': cluster, 'candidate': identity, 'members': len(rows), 'scope': scope}


def withdraw_skill(db, candidate_id, reason=''):
    """Onaylanmış beceriyi (B1 kuralı dahil) kapatır; Bugün'deki "Geri al" ve B3 geri çekmesi buradan geçer."""
    row = db.execute('SELECT * FROM skill_growth_candidates WHERE id=?', (candidate_id,)).fetchone()
    if not row or row['state'] != 'approved':
        raise ValueError('Bu beceri etkin değil.')
    db.execute('UPDATE agent_skill_bindings SET enabled=0,updated=? WHERE work=? AND room=? AND agent=? AND skill=?',
               (studio.stamp(), row['work'], row['room'], row['agent'], row['skill_id']))
    db.execute("INSERT INTO agent_skill_events VALUES(?,?,?,?,?,'',0,?)",
               (studio.identifier(), row['work'], row['room'], row['agent'], row['skill_id'], studio.stamp()))
    db.execute("UPDATE skill_growth_candidates SET state='withdrawn',decided=? WHERE id=?", (studio.stamp(), candidate_id))
    return {'id': candidate_id, 'state': 'withdrawn', 'reason': reason}


def restore_skill(db, candidate_id):
    row = db.execute('SELECT * FROM skill_growth_candidates WHERE id=?', (candidate_id,)).fetchone()
    if not row or row['state'] != 'withdrawn':
        raise ValueError('Bu beceri geri getirilemez.')
    db.execute('UPDATE agent_skill_bindings SET enabled=1,updated=? WHERE work=? AND room=? AND agent=? AND skill=?',
               (studio.stamp(), row['work'], row['room'], row['agent'], row['skill_id']))
    db.execute("UPDATE skill_growth_candidates SET state='approved',decided=? WHERE id=?", (studio.stamp(), candidate_id))
    if _gates_ready(db):  # sahip geri getirdi: karar onun, kapı kapanır
        db.execute("UPDATE skill_gates SET state='sahip',decided=? WHERE candidate=?", (studio.stamp(), candidate_id))
    return {'id': candidate_id, 'state': 'approved'}



# ------------------------------------------------------------------ GEL-026-B3: 5-iş karne kapısı
# Etkinleşen her kural/beceri sonraki GATE_JOBS işte ölçülür (S18 ölçüm defteri `outcome_ledger`, 0 token):
# ilk denemede onay oranı etkinleşmeden önceki son işlere göre artmadıysa kural kendiliğinden geri çekilir ve
# Bugün özetinde tek satır söylenir ("Geri al" kuralı yeniden açar). Arttıysa sessizce kalıcı olur.
GATE_JOBS = 5          # sonraki iş sayısı
GATE_BASE = 10         # karşılaştırma için önceki en çok iş sayısı
_DECISIVE = ('clean', 'edited', 'fixed', 'revised', 'rejected')
_FINAL = ('clean', 'edited', 'fixed', 'rejected')


def _gates_ready(db):
    return bool(db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='skill_gates'").fetchone()) and \
        bool(db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='outcome_ledger'").fetchone())


def _subject_work(db, kind, sid):
    table = {'company_job': 'company_jobs', 'character_post': 'character_posts'}.get(kind)
    if not table or not db.execute("SELECT 1 FROM sqlite_master WHERE name=?", (table,)).fetchone():
        return ''
    row = db.execute(f'SELECT work FROM {table} WHERE id=?', (sid,)).fetchone()
    return (row['work'] or '') if row else ''


def _subjects(db, room, agent, *, work='', scope='oda'):
    """Oda × ajanın karara bağlanmış işleri, ilk kaydın zamanına göre: [(zaman, ilk denemede onay mı)]."""
    first, final = {}, set()
    for r in db.execute("SELECT subject_kind,subject_id,outcome,created FROM outcome_ledger WHERE room=? AND agent=? "
                        "AND historical=0 AND subject_kind IN ('company_job','character_post') ORDER BY created,rowid",
                        (room, agent)):
        if r['outcome'] not in _DECISIVE:
            continue
        key = (r['subject_kind'], r['subject_id'])
        first.setdefault(key, (r['created'], r['outcome'] == 'clean'))
        if r['outcome'] in _FINAL:
            final.add(key)
    out = []
    for key, (at, ok) in first.items():
        if key not in final:
            continue
        if scope != 'oda':
            sw = _subject_work(db, *key)
            if scope == 'eser' and sw != work:
                continue
            if scope == 'seri':
                import agent_skills
                if agent_skills.series_of(db, sw) != agent_skills.series_of(db, work):
                    continue
        out.append((at, ok))
    return sorted(out)


def gate_open(db, candidate_id):
    """Onaylanan beceri için karne kapısını açar (önceki işlerin ilk denemede onay oranı taban olur)."""
    if not _gates_ready(db):
        return None
    row = db.execute('SELECT * FROM skill_growth_candidates WHERE id=?', (candidate_id,)).fetchone()
    if not row:
        return None
    import agent_skills
    scope = agent_skills.scope_of(db, row['work'], row['room'], row['agent'], row['skill_id'])['scope']
    now = studio.stamp()
    before = [ok for at, ok in _subjects(db, row['room'], row['agent'], work=row['work'], scope=scope) if at < now][-GATE_BASE:]
    db.execute("INSERT OR REPLACE INTO skill_gates(candidate,work,room,agent,scope,activated,base_ok,base_n,state) "
               "VALUES(?,?,?,?,?,?,?,?,'olcum')",
               (candidate_id, row['work'], row['room'], row['agent'], scope, now, sum(before), len(before)))
    return {'candidate': candidate_id, 'base_ok': sum(before), 'base_n': len(before)}


def _pct(ok, n):
    return round(100 * ok / n) if n else 0


def gate_tick(db, room, agent):
    """Ölçüm defterine karar düştükçe açık kapıları tartar. Döner: geri çekilen aday kimlikleri."""
    if not room or not agent or not _gates_ready(db):
        return []
    withdrawn = []
    for g in db.execute("SELECT * FROM skill_gates WHERE room=? AND agent=? AND state='olcum'", (room, agent)).fetchall():
        after = [ok for at, ok in _subjects(db, room, agent, work=g['work'], scope=g['scope'])
                 if at >= g['activated']][:GATE_JOBS]
        db.execute('UPDATE skill_gates SET after_ok=?,after_n=? WHERE candidate=?', (sum(after), len(after), g['candidate']))
        if len(after) < GATE_JOBS:
            continue
        base_rate = g['base_ok'] / g['base_n'] if g['base_n'] else 0.0
        rate = sum(after) / len(after)
        line = (f"sonraki {len(after)} işte ilk denemede onay %{_pct(sum(after), len(after))} "
                f"(önceki {g['base_n']} işte %{_pct(g['base_ok'], g['base_n'])})")
        if rate > base_rate or rate == 1.0:
            db.execute("UPDATE skill_gates SET state='kalici',decided=?,note=? WHERE candidate=?",
                       (studio.stamp(), line, g['candidate']))
            continue
        cand = db.execute('SELECT * FROM skill_growth_candidates WHERE id=?', (g['candidate'],)).fetchone()
        if cand and cand['state'] == 'approved':
            withdraw_skill(db, g['candidate'], reason='Karne kapısı: ' + line)
            import owner_actions
            owner_actions.skill_withdrawn(db, g['candidate'], cand['skill_name'], line)
        db.execute("UPDATE skill_gates SET state='geri_cekildi',decided=?,note=? WHERE candidate=?",
                   (studio.stamp(), line, g['candidate']))
        withdrawn.append(g['candidate'])
    return withdrawn
