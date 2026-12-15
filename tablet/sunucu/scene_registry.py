"""Versioned visual references and reproducible shot recipes for personal work."""
import json
import hashlib
import re
import project_center
import workspace_tools as studio


def initialize(db):
    db.executescript('''
      CREATE TABLE IF NOT EXISTS visual_references(
        work TEXT NOT NULL,identity TEXT NOT NULL,version INTEGER NOT NULL,
        name TEXT NOT NULL,kind TEXT NOT NULL,asset TEXT NOT NULL,sha256 TEXT NOT NULL,
        description TEXT NOT NULL,created TEXT NOT NULL,
        PRIMARY KEY(work,identity,version));
      CREATE TABLE IF NOT EXISTS scene_recipes(
        id TEXT PRIMARY KEY,work TEXT NOT NULL,version INTEGER NOT NULL,
        title TEXT NOT NULL,content TEXT NOT NULL,created TEXT NOT NULL);
    ''')


def reference(db,data,root):
    work=studio.field(data,'work',32);studio.scope(db,{'work':work,'room':'Kurgu'})
    identity=studio.field(data,'identity',64)
    if not re.fullmatch('[a-zA-Z0-9_-]{1,64}',identity):raise ValueError('Karakter/mekân kimliği geçersiz.')
    base=data.get('base_version')
    current=db.execute('SELECT MAX(version) FROM visual_references WHERE work=? AND identity=?',(work,identity)).fetchone()[0] or 0
    if type(base) is not int or base!=current:raise ValueError('Referans sürümü değişti.')
    if data.get('confirmed') is not True:raise ValueError('Görsel referansı ve kimliğini onayla.')
    kind=data.get('kind')
    if kind not in ('character','location','costume','style'):raise ValueError('Referans türü geçersiz.')
    asset=project_center.asset(db,root,work,data.get('asset'))
    version=current+1
    db.execute('INSERT INTO visual_references VALUES(?,?,?,?,?,?,?,?,?)',
        (work,identity,version,studio.field(data,'name',120),kind,asset['id'],asset['sha256'],
         studio.field(data,'description',2000,False),studio.stamp()))
    return {'identity':identity,'version':version,'sha256':asset['sha256']}


def recipe(db,data,root):
    work=studio.field(data,'work',32);studio.scope(db,{'work':work,'room':'Kurgu'})
    title=studio.field(data,'title',120);shots=data.get('shots')
    if not isinstance(shots,list) or not 1<=len(shots)<=120:raise ValueError('1–120 sahne tarifi gerekli.')
    previous=0;normalized=[]
    for shot in shots:
        if not isinstance(shot,dict):raise ValueError('Sahne nesne olmalı.')
        start,end=shot.get('start_ms'),shot.get('end_ms')
        if type(start) is not int or type(end) is not int or not previous<=start<end<=7200000:raise ValueError('Sahne zamanları geçersiz.')
        refs=shot.get('references',[])
        if not isinstance(refs,list) or len(refs)>12:raise ValueError('Görsel referans listesi geçersiz.')
        pinned=[]
        for ref in refs:
            if not isinstance(ref,dict):raise ValueError('Referans nesne olmalı.')
            row=db.execute('SELECT * FROM visual_references WHERE work=? AND identity=? AND version=?',
                (work,ref.get('identity'),ref.get('version'))).fetchone()
            if not row:raise ValueError('Sahnenin görsel kimlik sürümü bulunamadı.')
            actual=project_center.asset(db,root,work,row['asset'])
            if actual['sha256']!=row['sha256']:raise ValueError('Görsel referans değişti.')
            pinned.append(dict(row))
        frame=None
        if shot.get('previous_frame'):
            frame=project_center.asset(db,root,work,shot['previous_frame'])
        normalized.append({'start_ms':start,'end_ms':end,
            'prompt':studio.field(shot,'prompt',4000),'references':pinned,'previous_frame':frame,
            'model':studio.field(shot,'model',100,False),'seed':studio.field(shot,'seed',100,False),
            'artistic_review':'pending'})
        previous=end
    identity=studio.identifier()
    version=(db.execute('SELECT MAX(version) FROM scene_recipes WHERE work=? AND title=?',(work,title)).fetchone()[0] or 0)+1
    db.execute('INSERT INTO scene_recipes VALUES(?,?,?,?,?,?)',(identity,work,version,title,json.dumps(normalized,ensure_ascii=False),studio.stamp()))
    return {'id':identity,'version':version,'shots':normalized,
            'notice':'Kimlik/sürüm reçetesi kaydedildi. Görsel benzerlik ve sanat kalitesi insan incelemesi bekliyor.'}


def listing(db,work):
    studio.scope(db,{'work':work,'room':'Kurgu'})
    return {'references':[dict(r) for r in db.execute('SELECT * FROM visual_references WHERE work=? ORDER BY identity,version DESC',(work,))],
        'recipes':[{**dict(r),'content':json.loads(r['content'])} for r in db.execute('SELECT * FROM scene_recipes WHERE work=? ORDER BY created DESC LIMIT 100',(work,))]}
