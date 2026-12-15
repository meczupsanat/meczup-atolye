"""Pin an approved audio excerpt through edit deliveries and publication drafts."""
import json
import hashlib
import math
import wave

import company_ops as company
import delivery_review
import workspace_tools as studio


def initialize(db):
    db.executescript('''
        CREATE TABLE IF NOT EXISTS job_source_clips (job TEXT PRIMARY KEY, content TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS delivery_source_clips (
            job TEXT NOT NULL, version INTEGER NOT NULL, content TEXT NOT NULL,
            PRIMARY KEY(job,version));
        CREATE TABLE IF NOT EXISTS asset_source_clips (asset TEXT PRIMARY KEY, content TEXT NOT NULL);
    ''')


def job_clip(db,job):
    row=db.execute('SELECT content FROM job_source_clips WHERE job=?',(job,)).fetchone()
    return json.loads(row[0]) if row else None


def delivery_clip(db,job,version):
    row=db.execute('SELECT content FROM delivery_source_clips WHERE job=? AND version=?',(job,version)).fetchone()
    return json.loads(row[0]) if row else None


def validate(db,clip,root):
    row=db.execute('''SELECT d.*,j.work,j.room,j.agent,a.name,a.url FROM company_deliveries d
        JOIN company_jobs j ON j.id=d.job JOIN assets a ON a.id=d.asset AND a.work=j.work
        WHERE d.job=? AND d.version=?''',(clip['job'],clip['version'])).fetchone()
    if not row or row['asset']!=clip['asset'] or row['digest']!=clip['digest'] or row['url']:
        raise ValueError('Sabit ses girdisinin dosya/sürüm kaydı değişmiş.')
    studio.scope(db,dict(row));delivery_review.require_pass(db,clip['job'],clip['version'])
    try:digest=company.file_digest(root/row['asset'])
    except OSError:raise ValueError('Sabit ses dosyası açılamadı; teslim ve devir durduruldu.') from None
    if digest!=clip['digest']:
        raise ValueError('Sabit ses dosyası değişmiş; teslim ve devir durduruldu.')


def capture(db,work,parent,version,spec,root):
    if not isinstance(spec,dict):raise ValueError('Kaynak ses sürümünü ve zaman aralığını seç.')
    source=company.latest_delivery(db,parent)
    job=db.execute('SELECT * FROM company_jobs WHERE id=? AND work=?',(parent,work)).fetchone()
    if (not job or job['room']!='Müzisyen' or job['state'] not in ('Onaylandı','Devredildi') or
        not source or source['version']!=version or spec.get('job')!=parent or
        type(spec.get('version')) is not int or spec['version']!=version or spec.get('asset')!=source['asset'] or spec.get('digest')!=source['digest']):
        raise ValueError('Onaylı sesin dosya kimliği veya teslim sürümü uyuşmuyor.')
    start,end=spec.get('start_ms'),spec.get('end_ms')
    if type(start) is not int or type(end) is not int or not 0<=start<end<=86400000:
        raise ValueError('Kaynak ses aralığını geçerli milisaniyelerle belirt.')
    asset=db.execute('SELECT * FROM assets WHERE id=? AND work=? AND url IS NULL',(source['asset'],work)).fetchone()
    if not asset or not asset['name'].lower().endswith(('.wav','.mp3','.m4a','.aac','.ogg','.flac')):
        raise ValueError('Onaylı yerel ses dosyasını seç.')
    result={'job':parent,'version':version,'asset':source['asset'],'digest':source['digest'],
            'name':asset['name'],'start_ms':start,'end_ms':end,'duration_ms':None,
            'duration_check':'Süre yerelde ölçülmedi; aralık denetçi tarafından dinlenerek doğrulanmalı.'}
    validate(db,result,root)
    if asset['name'].lower().endswith('.wav'):
        try:
            with wave.open(str(root/source['asset']),'rb') as audio:
                duration=audio.getnframes()*1000/audio.getframerate()
                if end>duration:raise ValueError('Seçilen ses aralığı gerçek WAV süresini aşıyor.')
                result['duration_ms']=duration;result['duration_check']='WAV başlığı/kare sayısıyla kaynak sınırı doğrulandı.'
                rate=audio.getframerate();first=math.ceil(start*rate/1000);stop=end*rate//1000
                if first>=stop:raise ValueError('Ses aralığı bir PCM karesinden kısa.')
                audio.setpos(first);remaining=stop-first;digest=hashlib.sha256()
                while remaining:
                    count=min(16384,remaining);block=audio.readframes(count)
                    if len(block)!=count*audio.getnchannels()*audio.getsampwidth():raise ValueError('Seçilen ses aralığının verisi eksik.')
                    digest.update(block);remaining-=count
                result['pcm_read']={'first_frame':first,'end_frame_exclusive':stop,'frames_read':stop-first,'sha256':digest.hexdigest()}
        except (wave.Error,EOFError):raise ValueError('WAV süresi okunamadı; geçerli ses dosyası gerekli.') from None
    return result


def inherit(db,child,parent,version,data,root):
    target=db.execute('SELECT * FROM company_jobs WHERE id=?',(child,)).fetchone()
    clip=data.get('source_clip')
    if clip is not None:
        if target['room']!='Kurgu':raise ValueError('Ses aralığı yalnız Kurgu görevine devredilebilir.')
        if 'asset' in data and data['asset']!=clip.get('asset'):
            raise ValueError('Devir dosyası seçilen ses girdisiyle uyuşmuyor.')
        clip=capture(db,target['work'],parent,version,clip,root)
    else:
        previous=delivery_clip(db,parent,version)
        clip=previous['source_clip'] if previous else None
    if clip:
        validate(db,clip,root)
        db.execute('INSERT INTO job_source_clips VALUES (?,?)',(child,json.dumps(clip,ensure_ascii=False,sort_keys=True)))


def bind_existing(db,data,root):
    job=db.execute('SELECT * FROM company_jobs WHERE id=?',(studio.field(data,'job',32),)).fetchone()
    if not job or job['room']!='Kurgu' or job['state']!='Açık' or not job['parent']:
        raise ValueError('Devralınan sesle henüz teslim vermemiş açık Kurgu görevini seç.')
    studio.scope(db,dict(job))
    if company.latest_delivery(db,job['id']) or job_clip(db,job['id']):
        raise ValueError('Teslimin kaynak aralığı sonradan değiştirilemez; yeni görev aç.')
    inherit(db,job['id'],job['parent'],job['parent_version'],data,root)
    if not job_clip(db,job['id']):raise ValueError('Ses dosyasını ve zaman aralığını belirt.')
    return {'id':job['id'],'source_clip':job_clip(db,job['id'])}


def guard(db,job,data,root,auto=False,outputs=()):
    """``auto``: teslimi sahip değil Atölye'nin kendisi (ajan çalışması) veriyor. c5 kusuru (sahip, 9 Aralık): sahip
    ses aralığını sabitlediyse ajanın teslimi aralığı kendisi doğrular — sabit ses dosyası ve sürümü yerinde
    (``validate``), teslim ve çıktılarından hiçbiri sesin kendisi değil ve başka bir ses aralığına bağlı değil.
    Ajanın ana teslimi rapor/metin olabilir; video çıktısı varsa bağ ona da yazılır."""
    clip=job_clip(db,job['id'])
    if not clip or data.get('action') not in ('deliver','approve','handoff'):return
    validate(db,clip,root)
    if data['action']=='deliver' and auto and job['room']=='Kurgu':
        if data.get('source_clip') not in (None,clip):
            raise ValueError('Ajan teslimi sabit ses aralığından farklı bir aralık bildiriyor.')
        for asset in [studio.field(data,'asset',32,False),*outputs]:
            if not asset:continue
            if asset==clip['asset']:
                raise ValueError('Kurgu teslimi sabit sesin kendisi olamaz; sesten ayrı çıktı gerekir.')
            previous=db.execute('SELECT content FROM asset_source_clips WHERE asset=?',(asset,)).fetchone()
            if previous and json.loads(previous[0])!=clip:
                raise ValueError('Bu çıktı farklı ses sürümü/aralığına bağlı; yanlış çıktı devredilemez.')
        return
    if data['action']=='deliver':
        asset=studio.field(data,'asset',32)
        if job['room']=='Kurgu':
            if data.get('confirmed_source_clip') is not True or data.get('source_clip')!=clip:
                raise ValueError('Kurgu çıktısının sabit ses sürümü ve aralığıyla üretildiğini doğrula.')
            row=db.execute('SELECT name FROM assets WHERE id=? AND work=? AND url IS NULL',(asset,job['work'])).fetchone()
            if not row or not row['name'].lower().endswith(('.mp4','.webm','.mov')) or asset==clip['asset']:
                raise ValueError('Kurgu tesliminde sesten ayrı yerel video çıktısını seç.')
        else:
            parent=db.execute('SELECT * FROM company_deliveries WHERE job=? AND version=?',(job['parent'],job['parent_version'])).fetchone()
            if not parent or asset!=parent['asset']:
                raise ValueError('Yayın hazırlığında devralınan onaylı kurgu dosyasını kullan.')
        previous=db.execute('SELECT content FROM asset_source_clips WHERE asset=?',(asset,)).fetchone()
        if previous and json.loads(previous[0])!=clip:
            raise ValueError('Bu video farklı ses sürümü/aralığına bağlı; yanlış çıktı devredilemez.')
    else:
        current=company.latest_delivery(db,job['id'])
        evidence=delivery_clip(db,job['id'],current['version']) if current else None
        if not evidence or evidence['source_clip']!=clip or evidence['asset']!=current['asset'] or evidence['digest']!=current['digest']:
            raise ValueError('Kurgu tesliminin kaynak/sürüm bağı eksik veya uyuşmuyor.')


def record(db,job,version,asset,digest,outputs=()):
    clip=job_clip(db,job)
    if not clip:return
    for item in [asset,*outputs]:
        if item:db.execute('INSERT OR IGNORE INTO asset_source_clips VALUES (?,?)',(item,json.dumps(clip,ensure_ascii=False,sort_keys=True)))
    evidence={'source_clip':clip,'asset':asset,'digest':digest,'job':job,'version':version,
              'verification':'Kaynak bağı ve dosya özeti kaydedildi; gerçek görüntü/ses uyumu bağımsız denetim gerektirir.'}
    db.execute('INSERT INTO delivery_source_clips VALUES (?,?,?)',(job,version,json.dumps(evidence,ensure_ascii=False)))


def publication(db,job,version,root):
    clip=job_clip(db,job)
    if not clip:return None
    target=db.execute('SELECT * FROM company_jobs WHERE id=?',(job,)).fetchone()
    guard(db,target,{'action':'approve'},root)
    evidence=delivery_clip(db,job,version)
    if not evidence:raise ValueError('Yayın taslağının kurgu kaynak bağı bulunamadı.')
    return evidence
