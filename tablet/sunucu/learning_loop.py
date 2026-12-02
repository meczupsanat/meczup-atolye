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
    ''')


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
    db.execute('UPDATE skill_growth_candidates SET state=?,proposal_id=?,decided=? WHERE id=?',
        (decision,proposal_id,studio.stamp(),candidate_id))
    out=dict(db.execute('SELECT * FROM skill_growth_candidates WHERE id=?',(candidate_id,)).fetchone())
    if activated:
        out['activated']=True
        out['skill_version']=activated.get('version')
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
    work_rows=[dict(r) for r in db.execute(
        'SELECT agent,kind,note,created FROM work_lessons WHERE work=? AND room=? ORDER BY created DESC LIMIT ?',
        (work,room,limit))]
    research_rows=[dict(r) for r in db.execute(
        "SELECT agent,kind,note,created FROM work_lessons WHERE room=? AND kind='research_insight' "
        "ORDER BY created DESC LIMIT ?",
        (room,limit))]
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



