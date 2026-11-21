"""Evidence-based skill feedback. Proposed changes never activate themselves."""
import json
import workspace_tools as studio


def initialize(db):
    db.execute('''CREATE TABLE IF NOT EXISTS work_lessons(
      id TEXT PRIMARY KEY,work TEXT NOT NULL,room TEXT NOT NULL,agent TEXT NOT NULL,
      subject TEXT NOT NULL,kind TEXT NOT NULL,note TEXT NOT NULL,evidence TEXT NOT NULL,
      created TEXT NOT NULL,UNIQUE(work,subject,kind))''')


def record(db,*,work,room,agent,subject,kind,note,evidence):
    studio.scope(db,{'work':work,'room':room,'agent':agent})
    if kind not in ('failure','verified_result','human_feedback'):raise ValueError('Öğrenme kanıtı türü geçersiz.')
    if not evidence or not note:raise ValueError('Kanıt ve gerekçe gerekli.')
    identity=studio.identifier()
    db.execute('INSERT OR IGNORE INTO work_lessons VALUES(?,?,?,?,?,?,?,?,?)',
        (identity,work,room,agent,subject,kind,str(note)[:2000],str(evidence)[:2000],studio.stamp()))
    row=db.execute('SELECT * FROM work_lessons WHERE work=? AND subject=? AND kind=?',(work,subject,kind)).fetchone()
    source='lesson:'+row['id']
    if not db.execute('SELECT 1 FROM memory WHERE source=?',(source,)).fetchone():
        db.execute('INSERT INTO memory VALUES(?,?,?,?,?,?,?,?,?,?)',
            (studio.identifier(),work,room,agent,'Ajan notu',
             ('Önceki başarısız deneme: ' if kind=='failure' else 'Kanıtlı çalışma gözlemi: ')+row['note'],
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
    return {'lessons':lessons,'method_comparisons':versions,
            'notice':'Karşılaştırma yalnız kayıtlı insan değerlendirmelerine dayanır. Yöntem veya beceri otomatik değiştirilmez.'}


def propose(db,data):
    import agent_skills
    work,room,agent=studio.scope(db,data)
    lesson=db.execute('SELECT * FROM work_lessons WHERE id=? AND work=? AND room=? AND agent=?',(data.get('lesson'),work,room,agent)).fetchone()
    if not lesson:raise ValueError('Beceri önerisi için bu ajana ait gerçek ders kaydı seç.')
    # Delegate all version, scope and approval rules to the existing skill system.
    return agent_skills.propose(db,{**data,
        'instructions':studio.field(data,'instructions',2800)+'\n\nDayanak: '+lesson['id']+' · '+lesson['evidence'][:900]})
