"""Existing promotion jobs -> frozen model scope -> real files -> batch review.

No event permission becomes model or publication permission. Drafts stay out of
the original episode package, preserving its publication/measurement bindings.
"""
import hashlib
import io
import json
import math
import tempfile
import shutil
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

import autonomous_goals as goals
import autonomous_steps as steps
import company_ops as company
import episode_package as episodes
import episode_promotion as promotion
import episode_workflow as workflow
import kurgu_subtitles
import local_studio_tools as tools
import personal_runtime as runtime
import production_quality
import project_center as projects
import workspace_tools as studio

NOTICE = ('Yalnız seçili mevcut oda işleri ve diller için gösterilen bağlam/model çağrıları ve toplam üst maliyet. '
          'Seçilmişse kaynak videonun açık aralığından gerçek sesli ve incelenmiş dil altyazılı kesitler yerelde üretilir. '
          'Tek toplu insan incelemesi beklenir. Bu karar yayın, reklam, yorum veya yeni olayların ücretli üretimi değildir.')


def initialize(db):
    db.execute('''CREATE TABLE IF NOT EXISTS promotion_production_runs(
        run TEXT PRIMARY KEY,job TEXT NOT NULL UNIQUE,workflow TEXT NOT NULL,source TEXT NOT NULL)''')
    db.execute('''CREATE TABLE IF NOT EXISTS promotion_publication_bindings(
        publication TEXT PRIMARY KEY,run TEXT NOT NULL,job TEXT NOT NULL,version INTEGER NOT NULL,
        fingerprint TEXT NOT NULL,source TEXT NOT NULL)''')
    db.execute('''CREATE TABLE IF NOT EXISTS promotion_clip_results(
        run TEXT NOT NULL,language TEXT NOT NULL,shape TEXT NOT NULL,fingerprint TEXT NOT NULL,file TEXT NOT NULL,
        PRIMARY KEY(run,language,shape))''')
    db.execute('''CREATE TABLE IF NOT EXISTS promotion_publication_batches(
        id TEXT PRIMARY KEY,work TEXT NOT NULL,run TEXT NOT NULL,fingerprint TEXT NOT NULL UNIQUE,
        contract TEXT NOT NULL,created TEXT NOT NULL)''')


def input_scope(db, root, work, job, language):
    linked = db.execute('''SELECT b.*,s.id AS scope,s.work,s.contract,s.state FROM episode_promotion_bindings b
        JOIN episode_promotion_scopes s ON s.release=b.release WHERE b.job=? AND s.work=? AND s.state='active'
        ORDER BY s.created DESC LIMIT 1''', (job, work)).fetchone()
    if not linked:
        raise ValueError('Etkin yerel tanıtım kapsamındaki mevcut oda işini seç.')
    contract = json.loads(linked['contract'])
    if contract['expires'] <= studio.stamp():
        raise ValueError('Yerel tanıtım kapsamının süresi doldu.')
    current = promotion.release_scope(db, root, work, linked['release'])
    if any(current[key] != contract[key] for key in current):
        raise ValueError('Tanıtımın özgün yayın/paket kapsamı değişti.')
    if language not in contract['languages']:
        raise ValueError('Tanıtım dili mevcut bölüm planından seçilmeli.')
    job_row = db.execute('SELECT * FROM company_jobs WHERE id=? AND work=?', (job, work)).fetchone()
    studio.scope(db, dict(job_row))
    evidence = json.loads(linked['source']);dossier = evidence['dossier']
    asset = projects.asset(db, root, work, dossier['asset'], 8*1024*1024)
    if asset['sha256'] != dossier['sha256']:
        raise ValueError('Tanıtımın görev girdisi dosyası değişti.')
    content = json.loads((root/asset['id']).read_bytes())
    if content['release'] != linked['release'] or content['package'] != contract['package'] or content['package_sha256'] != current['package_sha256']:
        raise ValueError('Görev girdisinin bölüm kimliği değişti.')
    for measurement in evidence.get('measurements', []):
        if projects.asset(db, root, work, measurement['asset'])['sha256'] != measurement['sha256']:
            raise ValueError('Tanıtım üretiminin ölçüm kanıtı değişti.')
    public = None
    if linked['event'].split(':')[0] != 'package':
        item = next(item for item in contract['entries'] if item['publication'] == evidence['publication'])
        public = promotion.public_proof(db, item)
        if not public or any(public[key] != evidence[key] for key in public):
            raise ValueError('Tanıtımın kamuya yayın kanıtı değişti.')
    materials = [promotion.context_artifact(row) for row in content['source_artifacts'] if row['content']['language'] == language]
    value = {'work': work, 'job': job, 'scope': linked['scope'], 'release': linked['release'],
        'package': contract['package'], 'package_sha256': current['package_sha256'],
        'event': linked['event'], 'dossier': dossier, 'language': language,
        'platforms': contract['platforms'], 'timezone': contract['timezone'],
        'title': contract['title'], 'materials': materials, 'evidence': evidence,
        'public_url': public['url'] if public else '',
        'glossary': [row for row in episodes.plan(db, work)['glossary'] if row['language']==language]}
    if len(episodes.canonical(value).encode()) > 48000:
        raise ValueError('Tanıtım dil bağlamı 48 KB sınırını aşıyor; kaynak kapsamını daralt.')
    return value


def require_input(db, root, work, value):
    if input_scope(db, root, work, value['job'], value['language']) != value:
        raise ValueError('Önizlemedeki tanıtım kaynak kapsamı değişti.')


def require_run(db, root, identity):
    row = db.execute('SELECT * FROM promotion_production_runs WHERE run=?', (identity,)).fetchone()
    if not row:return
    source=json.loads(row['source'])
    for value in source['inputs']:require_input(db,root,value['work'],value)
    for row in db.execute('SELECT args FROM personal_tool_operations WHERE run=?',(identity,)):
        prior=json.loads(row['args']).get('_promotion_previous')
        if prior and projects.asset(db,root,source['work'],prior['asset'])['sha256']!=prior['sha256']:raise ValueError('Tanıtım düzeltmesinin önceki kaynak metni değişti.')
    for value in source.get('clip',{}).get('sources',[]):
        if projects.asset(db,root,source['work'],value['asset'],256*1024*1024)['sha256'] != value['sha256']:
            raise ValueError('Tanıtım kesitinin kaynak dosyası değişti.')


def validate_answer(value, answer):
    text = answer.strip().removeprefix('```json').removesuffix('```').strip()
    result = json.loads(text)
    if not isinstance(result,dict) or set(result)!={'language','summary','posts','experiment'} or result['language']!=value['language']:
        raise ValueError('Tanıtım yanıtı dil, özet, gönderiler ve deney alanlarını içermeli.')
    def clean(text,limit):
        from kurgu_captions import FORBIDDEN
        if not isinstance(text,str) or not text.strip() or len(text)>limit or FORBIDDEN.search(text):
            raise ValueError('Tanıtım metni boş veya sınır dışında.')
    clean(result['summary'],600);clean(result['experiment'],600)
    posts=result['posts']
    if not isinstance(posts,list) or len(posts)!=len(value['platforms']):
        raise ValueError('Her seçili platform için bir tanıtım metni gerekli.')
    seen=set()
    for post in posts:
        if not isinstance(post,dict) or set(post)!={'platform','body','offset_hours'} or post['platform'] not in value['platforms'] or post['platform'] in seen:
            raise ValueError('Tanıtım platform kapsamı değiştirilemez.')
        clean(post['body'],280 if post['platform']=='X' else 500)
        if type(post['offset_hours']) is not int or post['offset_hours'] not in (0,24,72):
            raise ValueError('Tanıtım takvimi yalnız 0/24/72 saat önerisi içerebilir.')
        if value['public_url'] and value['public_url'] not in post['body']:
            raise ValueError('Yayın sonrası metin aynı doğrulanmış bölüm bağlantısını içermeli.')
        # Additional URLs are not silently converted into calls to action.
        import re
        if any(url.rstrip('.,;)')!=value['public_url'] for url in re.findall(r'https?://\S+',post['body'])):
            raise ValueError('Tanıtım metni onaylanmamış başka bağlantı içeriyor.')
        seen.add(post['platform'])
    import unicodedata
    fold=lambda text:' '.join(unicodedata.normalize('NFC',text).casefold().replace('i\u0307','i').split())
    translated=fold(result['summary']+' '+ ' '.join(post['body'] for post in posts))
    for term in value['glossary']:
        if fold(term['source']) in fold(value['title']) and fold(term['target']) not in translated:
            raise ValueError('Tanıtımın zorunlu eser adı/terim eşlemesi eksik.')
    return result


def save_answer(db, root, work, value, answer, room, agent):
    require_input(db,root,work,value)
    checked=validate_answer(value,answer)
    return projects.save_file(db,root,work,'organik-'+value['language']+'-metin.json',episodes.canonical(checked).encode(),room,agent)


def goal_for(db, body, job):
    goals.create(db,request_id=body['goal_id'],work=body['work'],goal=body['goal'],
        acceptance=['Seçili tanıtım dilleri ve somut dosyalar aynı oda işinde incelenebilir.'],
        duration_seconds=body['duration_seconds'],permissions=['local_draft'])
    steps.plan(db,body['goal_id'],[{'title':body['goal'][:200],'room':body['room'],'agent':body['agent']}])
    goals.transition(db,body['goal_id'],'start');steps.link_job(db,body['goal_id'],0,job)


def clip_scope(db,root,work,data,languages,*,verify_media=True):
    if data is None:return {}
    if not isinstance(data,dict) or set(data)!={'asset','start_ms','end_ms'}:
        raise ValueError('Kesit dosyası ve açık başlangıç/bitiş gerekli.')
    record=projects.asset(db,root,work,data['asset'],256*1024*1024)
    start,end=data['start_ms'],data['end_ms']
    if type(start) is not int or type(end) is not int or not 0<=start<end or not 1000<=end-start<=90000:
        raise ValueError('Tanıtım kesiti 1–90 saniye olmalı.')
    if verify_media:
        media=tools.probe(root/record['id'])
        duration=float(media.get('format',{}).get('duration',0))
        if not math.isfinite(duration) or duration<=0 or not all(any(row.get('codec_type')==kind for row in media.get('streams',[])) for kind in ('video','audio')) or end>duration*1000+1:
            raise ValueError('Kesit gerçek görüntü/ses ve kaynak süresinde olmalı.')
    plan=episodes.plan(db,work);artifacts=episodes.listing(db,work,root)['artifacts'];subtitles={}
    sources=[{'asset':record['id'],'sha256':record['sha256']}]
    for language in languages:
        item=next((row for row in artifacts if row['slot']=='subtitle:'+language+':' and row['state']=='approved' and not row['stale']),None)
        if not item:raise ValueError('Her kesit dili için incelenmiş güncel altyazı gerekli.')
        file=item['content']['file'];sources.append({'asset':file['asset'],'sha256':file['sha256']})
        cues=production_quality.check_srt((root/file['asset']).read_bytes(),plan['duration_ms'])['cues']
        shifted=[{'start_ms':max(row['start_ms'],start)-start,'end_ms':min(row['end_ms'],end)-start,'text':row['text']} for row in cues if row['end_ms']>start and row['start_ms']<end]
        if not shifted:raise ValueError('Seçilen aralıkta her dilin gerçek altyazısı bulunmalı.')
        subtitles[language]=kurgu_subtitles.serialize(shifted).decode()
    if verify_media:
        with tempfile.TemporaryDirectory(prefix='meczup-promo-check-') as directory:
            directory=Path(directory);(directory/'captions.srt').write_text(subtitles[languages[0]])
            tools.native(['ffmpeg','-nostdin','-v','error','-y','-protocol_whitelist','file,pipe','-ss',str(start/1000),
                '-i',str(root/record['id']),'-t','0.1','-vf','scale=1280:720:force_original_aspect_ratio=decrease,pad=1280:720:(ow-iw)/2:(oh-ih)/2,subtitles=captions.srt',
                '-map','0:v:0','-map','0:a:0','-c:v','libx264','-threads','1','-c:a','aac',str(directory/'check.mp4')],timeout=30,cwd=directory)
    return {**data,'sources':sources,'subtitles':subtitles}


def preview(db,data,root,secret):
    if data.get('share_dossier') is not True:raise ValueError('Gösterilen görev girdilerinin modele aktarımını açıkça seç.')
    key=workflow.identity(data);work=studio.field(data,'work',32)
    jobs=data.get('jobs');languages=data['languages'] if 'languages' in data else episodes.plan(db,work)['languages']
    if not isinstance(jobs,list) or not 1<=len(jobs)<=25 or any(not isinstance(job,str) or len(job)!=32 for job in jobs) or len(set(jobs))!=len(jobs):raise ValueError('1–25 tekil mevcut oda işi seç.')
    if not isinstance(languages,list) or not 1<=len(languages)<=12 or any(not isinstance(tag,str) for tag in languages) or len(set(languages))!=len(languages):raise ValueError('1–12 tekil bölüm dili seç.')
    clip=clip_scope(db,root,work,data.get('clip'),languages)
    require_resources(db,root,work,clip,languages)
    tasks=[]
    for job in jobs:
        row=db.execute('SELECT * FROM company_jobs WHERE id=? AND work=?',(job,work)).fetchone()
        if not row or row['state']!='Açık' or company.latest_delivery(db,job) or db.execute('SELECT 1 FROM autonomous_goal_steps WHERE job=?',(job,)).fetchone():
            raise ValueError('Henüz çalıştırılmamış Açık tanıtım işini seç.')
        if db.execute("SELECT 1 FROM company_task_links l JOIN tasks t ON t.id=l.task WHERE l.job=? AND t.state IN ('Kuyrukta','Çalışıyor')",(job,)).fetchone():raise ValueError('Bu oda işi başka ajan çalışmasında; ikinci ücretli akış açılmadı.')
        inputs=[input_scope(db,root,work,job,tag) for tag in languages]
        run=hashlib.sha256((key+':'+job).encode()).hexdigest()[:32]
        body={'request_id':run,'goal_id':run,'work':work,'room':row['room'],'agent':row['agent'],
            'goal':row['title']+' · kaynak girdisinden özgün tanıtım üret',
            'duration_seconds':data.get('duration_seconds',3600),
            'operations':[{'tool':'model_draft','args':{'provider':data.get('provider','gemini'),'model':studio.field(data,'model',120),
                'promotion_job':job,'promotion_language':tag,**({'promotion_clip':data['clip']} if clip else {})}} for tag in languages]+[{'tool':'promotion_assemble','args':{}}]}
        # Preview existing-job linkage transactionally; no goal/job is created until consent.
        db.execute('SAVEPOINT promotion_quote')
        try:
            goal_for(db,body,job);shown=runtime.preview(db,body,root,secret)
            frozen=db.execute('SELECT payload,created FROM personal_run_previews WHERE id=?',(run,)).fetchone();frozen=tuple(frozen)
        finally:
            db.execute('ROLLBACK TO promotion_quote');db.execute('RELEASE promotion_quote')
        db.execute('INSERT OR REPLACE INTO personal_run_previews VALUES(?,?,?)',(run,*frozen))
        tasks.append({'role':'social' if row['room']=='social' else 'promotion','title':row['title'],'job':job,'body':body,'preview':shown,
            'source':{'work':work,'inputs':inputs,'clip':clip}})
    maximum=sum(task['preview']['maximum_model_micros'] for task in tasks)
    import episode_translation
    episode_translation.remaining_budget(db,work,maximum)
    plan=episodes.plan(db,work)
    payload={'id':key,'work':work,'plan_sha256':episodes.plan_fingerprint(db,work),'sources':plan['sources'],
        'creative_preferences':projects.creative_preferences(db,work),'tasks':tasks,'maximum_micros':maximum,'notice':NOTICE,'promotion':True}
    db.execute('INSERT OR REPLACE INTO episode_workflow_previews VALUES(?,?,?)',(key,episodes.canonical(payload),studio.stamp()))
    return {**payload,'approval':runtime.signature(secret,payload)}


def start(db,data,root,secret):
    value=workflow.prepared(db,data,secret)
    if value.get('promotion') is not True:raise ValueError('Tanıtım üretim kapsamı gerekli.')
    if db.execute('SELECT 1 FROM episode_workflows WHERE id=?',(value['id'],)).fetchone():return workflow.status(db,root,value['id'])
    workflow.require_sources(db,root,value['work'],value)
    import episode_translation
    episode_translation.remaining_budget(db,value['work'],value['maximum_micros'])
    for task in value['tasks']:
        require_resources(db,root,value['work'],task['source']['clip'],[source['language'] for source in task['source']['inputs']])
        for source in task['source']['inputs']:require_input(db,root,value['work'],source)
        if db.execute("SELECT 1 FROM company_task_links l JOIN tasks t ON t.id=l.task WHERE l.job=? AND t.state IN ('Kuyrukta','Çalışıyor')",(task['job'],)).fetchone():raise ValueError('Tanıtım işi başka ajan çalışmasına bağlandı.')
        if db.execute('SELECT 1 FROM autonomous_goal_steps WHERE job=?',(task['job'],)).fetchone() or company.latest_delivery(db,task['job']):raise ValueError('Tanıtım işi önizlemeden sonra başladı.')
        for source in task['source']['clip'].get('sources',[]):
            if projects.asset(db,root,value['work'],source['asset'],256*1024*1024)['sha256']!=source['sha256']:raise ValueError('Kesit girdisi değişti.')
    db.execute('INSERT INTO episode_workflows VALUES(?,?,?,?)',(value['id'],value['work'],episodes.canonical(value),studio.stamp()))
    for task in value['tasks']:
        goal_for(db,task['body'],task['job'])
        runtime.start(db,{**task['body'],'approval':task['preview']['approval'],'confirmed':True},root,secret)
        run=task['body']['request_id']
        db.execute('INSERT INTO episode_workflow_runs VALUES(?,?,?)',(value['id'],run,task['role']))
        db.execute('INSERT INTO promotion_production_runs VALUES(?,?,?,?)',(run,task['job'],value['id'],episodes.canonical(task['source'])))
    return workflow.status(db,root,value['id'])


def assemble(database,root,identity,room,agent):
    # Native work is outside write transactions; each completed clip is durable.
    with database() as db:
        require_run(db,root,identity)
        linked=db.execute('SELECT * FROM promotion_production_runs WHERE run=?',(identity,)).fetchone()
        if not linked:raise ValueError('Tanıtım birleştirme kayıtlı mevcut işe bağlı olmalı.')
        linked=dict(linked);source=json.loads(linked['source']);parts=[];proofs=[];outputs=[]
        require_resources(db,root,source['work'],source['clip'],[row['language'] for row in source['inputs']],identity)
        for op in db.execute("SELECT * FROM personal_tool_operations WHERE run=? AND tool='model_draft' ORDER BY ordinal",(identity,)):
            if op['state']!='done':raise ValueError('Bütün tanıtım dilleri tamamlanmalı.')
            args=json.loads(op['args']);file=json.loads(op['result'])['outputs'][0]
            actual=projects.asset(db,root,source['work'],file['asset'])
            if actual['sha256']!=file['sha256']:raise ValueError('Tanıtım model çıktısı değişti.')
            raw=(root/actual['id']).read_bytes();value=validate_answer(args['_promotion_input'],raw.decode())
            parts.append(value);proofs.append((value['language']+'.json',raw))
    clip=source['clip'];clips={}
    formats={('vertical' if platform in ('Instagram','TikTok') else 'wide') for platform in source['inputs'][0]['platforms']}
    if clip:
        for language,srt in clip['subtitles'].items():
            for shape in sorted(formats):
                tools.check_control();width,height=(720,1280) if shape=='vertical' else (1280,720)
                fingerprint=episodes.digest({'clip':clip,'language':language,'shape':shape,'size':[width,height],'encoder':'h264-aac-v1'})
                with database() as db:
                    require_run(db,root,identity)
                    cached=db.execute('SELECT * FROM promotion_clip_results WHERE run=? AND language=? AND shape=?',(identity,language,shape)).fetchone()
                    if cached:
                        saved=json.loads(cached['file'])
                        if cached['fingerprint']!=fingerprint or projects.asset(db,root,source['work'],saved['asset'])['sha256']!=saved['sha256']:
                            raise ValueError('Tamamlanmış tanıtım kesitinin dosyası veya kapsamı değişti.')
                if not cached:
                    with tempfile.TemporaryDirectory(prefix='meczup-promo-') as tmp:
                        tmp=Path(tmp);(tmp/'captions.srt').write_text(srt);out=tmp/'clip.mp4'
                        tools.native(['ffmpeg','-nostdin','-v','error','-y','-protocol_whitelist','file,pipe','-ss',str(clip['start_ms']/1000),
                            '-i',str(root/clip['asset']),'-t',str((clip['end_ms']-clip['start_ms'])/1000),
                            '-vf',f'scale={width}:{height}:force_original_aspect_ratio=decrease,pad={width}:{height}:(ow-iw)/2:(oh-ih)/2,setsar=1,subtitles=captions.srt',
                            '-map','0:v:0','-map','0:a:0','-c:v','libx264','-threads','1','-preset','veryfast','-pix_fmt','yuv420p','-c:a','aac','-fs',str(32*1024*1024),'-movflags','+faststart',str(out)],timeout=300,cwd=tmp)
                        media=tools.probe(out)
                        if abs(float(media['format']['duration'])*1000-(clip['end_ms']-clip['start_ms']))>250 or not all(any(row['codec_type']==kind for row in media['streams']) for kind in ('video','audio')) or any(abs(float(row.get('duration',media['format']['duration']))*1000-(clip['end_ms']-clip['start_ms']))>250 for row in media['streams'] if row['codec_type'] in ('video','audio')) or out.stat().st_size>32*1024*1024:
                            raise ValueError('Tanıtım kesiti görüntü/ses/süre sınırını geçmedi.')
                        tools.check_control()
                        with database() as db:
                            require_run(db,root,identity)
                            saved=projects.save_file(db,root,source['work'],'tanitim-'+language+'-'+shape+'.mp4',out.read_bytes(),room,agent)
                            db.execute('INSERT INTO promotion_clip_results VALUES(?,?,?,?,?)',(identity,language,shape,fingerprint,episodes.canonical(saved)))
                outputs.append(saved);clips[language+':'+shape]=saved
    posts=[]
    for part in parts:
        for post in part['posts']:
            shape='vertical' if post['platform'] in ('Instagram','TikTok') else 'wide'
            posts.append({**post,'language':part['language'],'media':clips.get(part['language']+':'+shape)})
    final={'run':identity,'job':linked['job'],'sources':source,'languages':parts,'posts':posts,'human_review':'required','publication':False}
    with database() as db:
        require_run(db,root,identity)
        result=projects.save_file(db,root,source['work'],'organik-tanitim-uretim.json',episodes.canonical(final).encode(),room,agent);outputs.append(result)
        packed=io.BytesIO()
        with ZipFile(packed,'w',ZIP_DEFLATED) as archive:
            for name,raw in proofs:archive.writestr(name,raw)
            archive.writestr('manifest.json',episodes.canonical(final))
        outputs.append(projects.save_file(db,root,source['work'],'organik-tanitim-kanitlari.zip',packed.getvalue(),room,agent))
    dossier=source['inputs'][0]['dossier'];outputs.append({**dossier,'role':'Kaynak'})
    return {'outputs':outputs,'promotion':{'asset':result['asset'],'sha256':result['sha256']},'human_review':'required'}


def require_active(db, identity):
    row=db.execute('SELECT source FROM promotion_production_runs WHERE run=?',(identity,)).fetchone()
    if not row:return
    source=json.loads(row[0]);scope=source['inputs'][0]['scope']
    current=db.execute('SELECT state,contract FROM episode_promotion_scopes WHERE id=?',(scope,)).fetchone()
    if not current or current['state']!='active' or json.loads(current['contract'])['expires']<=studio.stamp():
        raise ValueError('Tanıtım olay kapsamı durduruldu veya süresi doldu.')


def require_model(db, root, identity, args):
    if not args.get('_promotion_input'):return
    row=db.execute('SELECT job FROM promotion_production_runs WHERE run=?',(identity,)).fetchone()
    if not row or row[0]!=args['_promotion_input']['job']:
        raise ValueError('Tanıtım model çağrısı kayıtlı mevcut işe bağlı olmalı.')
    require_run(db,root,identity)
    source=json.loads(db.execute('SELECT source FROM promotion_production_runs WHERE run=?',(identity,)).fetchone()[0])
    require_resources(db,root,source['work'],source['clip'],[row['language'] for row in source['inputs']],identity)


def accepted_output(db,root,work,identity):
    row=db.execute('SELECT * FROM promotion_production_runs WHERE run=?',(identity,)).fetchone()
    if not row:raise ValueError('Kayıtlı tanıtım üretimini seç.')
    require_run(db,root,identity)
    job=db.execute('SELECT * FROM company_jobs WHERE id=? AND work=?',(row['job'],work)).fetchone()
    delivery=company.latest_delivery(db,row['job'])
    if not job or not delivery or job['state'] not in ('Onaylandı','Devredildi'):
        raise ValueError('Güncel tanıtım teslimini önce insan olarak incele.')
    import delivery_review
    delivery_review.require_pass(db,job['id'],delivery['version'])
    bundle=projects.verify_bundle(db,root,job['id'],delivery['version'])
    result=db.execute("SELECT result FROM personal_tool_operations WHERE run=? AND tool='promotion_assemble' AND state='done'",(identity,)).fetchone()
    info=json.loads(result[0])['promotion'] if result else None
    if not info or not bundle or not any(item['asset']==info['asset'] and item['sha256']==info['sha256'] for item in bundle['files']):
        raise ValueError('Tanıtımın incelenmiş somut çıktı paketi bulunamadı.')
    actual=projects.asset(db,root,work,info['asset'])
    if actual['sha256']!=info['sha256']:raise ValueError('İncelenen tanıtım metni değişti.')
    review=dict(db.execute('SELECT * FROM delivery_reviews WHERE job=? AND version=?',(job['id'],delivery['version'])).fetchone())
    scope={'job':job['id'],'version':delivery['version'],'digest':delivery['digest'],'bundle':bundle['manifest_sha256'],
           'review':review,'output':info}
    return {'fingerprint':episodes.digest(scope),'scope':scope,'output':json.loads((root/actual['id']).read_bytes())}


def publication_scope(db,data,root,accounts):
    work=studio.field(data,'work',32);run=studio.field(data,'run',32)
    rights=studio.field(data,'rights',30)
    if rights not in ('Kendi eserim','İzinli'):raise ValueError('Seçilen kaynak/türev paylaşım hakkını belirt.')
    accepted=accepted_output(db,root,work,run);output=accepted['output']
    targets=data.get('targets')
    if not isinstance(targets,list) or not 1<=len(targets)<=4 or any(not isinstance(row,dict) or not isinstance(row.get('platform'),str) for row in targets) or len({row['platform'] for row in targets})!=len(targets):
        raise ValueError('1–4 tekil tanıtım platformu/hesabı seç.')
    try:
        anchor=datetime.fromisoformat(studio.field(data,'anchor',50))
        if anchor.tzinfo is None or anchor<=datetime.now(timezone.utc):raise ValueError()
    except ValueError:raise ValueError('Tanıtım takvimi için gelecekte, saat dilimli başlangıç gerekli.') from None
    languages=data['languages'] if 'languages' in data else [part['language'] for part in output['languages']]
    if not isinstance(languages,list) or not languages or any(not isinstance(tag,str) for tag in languages) or len(set(languages))!=len(languages) or any(tag not in [part['language'] for part in output['languages']] for tag in languages):
        raise ValueError('İncelenen tanıtım dillerini seç.')
    selected=[]
    allowed={'YouTube':('manual','youtube_private'),'X':('manual','live'),'Instagram':('manual','instagram_reel'),'TikTok':('manual','tiktok_draft')}
    for target in targets:
        extra_keys=set(target)-{'platform','mode','account'} if isinstance(target,dict) else set()
        valid_shorts=(isinstance(target,dict) and target.get('platform')=='YouTube' and target.get('mode')=='youtube_private' and extra_keys<={'for_children','synthetic'})
        if not isinstance(target,dict) or (extra_keys and not valid_shorts) or target.get('platform') not in allowed or target.get('mode') not in allowed[target['platform']]:
            raise ValueError('Desteklenen tanıtım yayın yolunu seç.')
        posts=[post for post in output['posts'] if post['platform']==target['platform'] and post['language'] in languages]
        if len(posts)!=len(languages):raise ValueError('Seçilen platform/dil için incelenmiş tanıtım metni eksik.')
        for post in posts:
            entry={'work':work,'platform':target['platform'],'account':target['account'],'mode':target['mode'],
                'title':(output['sources']['inputs'][0]['title']+' · '+post['language'])[:100],
                'body':post['body'],'asset':post['media']['asset'] if post['media'] else '',
                'due':(anchor+timedelta(hours=post['offset_hours'])).astimezone(timezone.utc).isoformat(timespec='microseconds')}
            if target['platform']=='YouTube' and target['mode']=='youtube_private':
                if not post['media'] or not post['media'].get('asset'):
                    raise ValueError('YouTube Shorts özel yüklemesi için üretilmiş video kesiti gerekli.')
                entry['for_children']=bool(target.get('for_children',False))
                entry['synthetic']=bool(target.get('synthetic',False))
            # Reuse the actual publisher validator without leaving a draft behind.
            db.execute('SAVEPOINT promotion_publish_quote')
            try:
                draft=studio.save_publication(db,entry,accounts.get('X'),accounts.get('YouTube'),accounts.get('social',{}))
                normalized=db.execute('SELECT * FROM publication WHERE id=?',(draft,)).fetchone()
                entry={key:normalized[key] for key in ('work','platform','account','mode','title','body','asset','due')}
                entry['asset']=entry['asset'] or ''
                if target['platform']=='YouTube' and target['mode']=='youtube_private':
                    entry['for_children']=bool(target.get('for_children',False))
                    entry['synthetic']=bool(target.get('synthetic',False))
            finally:db.execute('ROLLBACK TO promotion_publish_quote');db.execute('RELEASE promotion_publish_quote')
            selected.append({'entry':entry,'language':post['language'],'media':post['media']})
    return {'work':work,'run':run,'rights':rights,'accepted':accepted['scope'],'fingerprint':accepted['fingerprint'],
            'package':output['sources']['inputs'][0]['package'],'entries':selected}


def publication_preview(db,data,root,secret,accounts):
    value=publication_scope(db,data,root,accounts);key=workflow.identity(data)
    payload={**value,'id':key,'request':{key:data[key] for key in ('work','run','anchor','targets','rights')},'type':'promotion_publication'}
    if 'languages' in data:payload['request']['languages']=data['languages']
    db.execute('INSERT OR REPLACE INTO personal_run_previews VALUES(?,?,?)',(key,episodes.canonical(payload),studio.stamp()))
    return {**payload,'approval':runtime.signature(secret,payload),
        'notice':'Listelenen gerçek metin/dosya, dil, hesap, zaman ve işlem türleri tek yayın kararına dahildir. X/Instagram herkese açık gönderi oluşturabilir; TikTok gelen kutusuna teslimdir; YouTube kesiti bölümün yolundan Shorts olarak gizli yüklenir (Dosyalı elle teslim seçilirse elle devir). Olay veya üretim izni bu yayın kararının yerine geçmez.'}


def publication_approve(db,data,root,secret,accounts):
    import hmac
    row=db.execute('SELECT * FROM personal_run_previews WHERE id=?',(data.get('preview'),)).fetchone()
    if not row or datetime.fromisoformat(row['created'])<datetime.now(timezone.utc)-timedelta(minutes=15):raise ValueError('Tanıtım yayın kararını yeniden önizle.')
    payload=json.loads(row['payload'])
    if payload.get('type')!='promotion_publication' or payload['work']!=data.get('work') or data.get('confirmed') is not True or not hmac.compare_digest(str(data.get('approval','')),runtime.signature(secret,payload)):
        raise ValueError('Tam tanıtım metni/dosyası, hesapları ve zamanları için açık yayın kararı gerekli.')
    fresh=publication_scope(db,payload['request'],root,accounts)
    if fresh!={key:value for key,value in payload.items() if key not in ('id','request','type')}:
        raise ValueError('Tanıtımın incelenmiş çıktısı veya yayın kapsamı değişti.')
    fingerprint=episodes.digest(fresh)
    existing=db.execute('SELECT id FROM promotion_publication_batches WHERE fingerprint=?',(fingerprint,)).fetchone()
    if existing:return publication_status(db,payload['work'],existing[0])
    db.execute('INSERT INTO promotion_publication_batches VALUES(?,?,?,?,?,?)',(payload['id'],payload['work'],payload['run'],fingerprint,episodes.canonical(payload),studio.stamp()))
    for item in fresh['entries']:
        entry=item['entry'];publication=studio.save_publication(db,entry,accounts.get('X'),accounts.get('YouTube'),accounts.get('social',{}))
        db.execute('INSERT INTO episode_publication_bindings VALUES(?,?)',(publication,fresh['package']))
        db.execute('INSERT INTO promotion_publication_bindings VALUES(?,?,?,?,?,?)',
            (publication,fresh['run'],fresh['accepted']['job'],fresh['accepted']['version'],fresh['fingerprint'],episodes.canonical({'batch':payload['id'],'entry':entry,'media':item['media'],'rights':fresh['rights']})))
        if not studio.publication_action(db,{'id':publication,'action':'approve','confirmed':True}):raise ValueError('Tanıtım yayın kaydı planlanamadı.')
    return publication_status(db,payload['work'],payload['id'])


def publication_status(db,work,key):
    row=db.execute('SELECT * FROM promotion_publication_batches WHERE id=? AND work=?',(key,work)).fetchone()
    if not row:raise ValueError('Bu eserin tanıtım yayın kararı bulunamadı.')
    entries=[]
    for linked in db.execute('SELECT * FROM promotion_publication_bindings WHERE run=?',(row['run'],)):
        if json.loads(linked['source'])['batch']==key:entries.append(dict(db.execute('SELECT * FROM publication WHERE id=?',(linked['publication'],)).fetchone()))
    return {'id':key,'work':work,'run':row['run'],'entries':entries}


def require_publication(db,root,entry):
    if not db.execute("SELECT 1 FROM sqlite_master WHERE name='promotion_publication_bindings'").fetchone():return
    linked=db.execute('SELECT * FROM promotion_publication_bindings WHERE publication=?',(entry['id'],)).fetchone()
    if not linked:return
    saved=json.loads(linked['source']);scope=accepted_output(db,root,entry['work'],linked['run'])
    if scope['fingerprint']!=linked['fingerprint'] or scope['scope']['version']!=linked['version']:
        raise ValueError('Tanıtımın insan inceleme kararı veya teslim sürümü değişti.')
    if any(entry[key]!=saved['entry'][key] for key in ('work','platform','mode','account','title','body','due')) or (entry['asset'] or '')!=saved['entry']['asset']:
        raise ValueError('Tanıtımın onaylı yayın metni/hesabı/zamanı değişti.')
    if saved['media'] and projects.asset(db,root,entry['work'],entry['asset'])['sha256']!=saved['media']['sha256']:
        raise ValueError('Tanıtımın onaylanan video dosyası değişti.')



def correction_scope(db,root,work,identity):
    linked=db.execute('SELECT * FROM promotion_production_runs WHERE run=?',(identity,)).fetchone()
    if not linked or json.loads(linked['source'])['work']!=work:raise ValueError('Bu eserin tanıtım üretimini seç.')
    require_run(db,root,identity)
    run=runtime.status(db,identity)
    job=db.execute('SELECT * FROM company_jobs WHERE id=?',(linked['job'],)).fetchone()
    if run['owner'] or run['goal_state']!='running' or goals.get(db,run['goal'])['deadline']<=studio.stamp() or run['state'] not in ('blocked','awaiting_review','awaiting_revision') or job['state'] not in ('Açık','Onay bekliyor','Düzeltme istendi'):
        raise ValueError('Tanıtım işi durmalı ve henüz kabul edilmemiş olmalı.')
    counts={}
    for row in db.execute('SELECT contract FROM personal_revision_history WHERE run=?',(identity,)):
        for tag in json.loads(row[0]).get('promotion_selected',[]):counts[tag]=counts.get(tag,0)+1
    return run,dict(job),counts


def revision_preview(db,data,root,secret):
    work=studio.field(data,'work',32);identity=studio.field(data,'run',32)
    run,job,counts=correction_scope(db,root,work,identity)
    languages=data.get('languages');feedback=studio.field(data,'feedback',1000)
    if not isinstance(languages,list) or not languages or any(not isinstance(tag,str) for tag in languages) or len(set(languages))!=len(languages):raise ValueError('Düzeltilecek dilleri seç.')
    operations=[];selected=[];pending=0
    for operation in run['operations']:
        if operation['tool']!='model_draft':continue
        tag=operation['args']['promotion_language']
        if tag not in languages:
            if operation['state']=='pending':pending+=operation['args']['maximum_micros']
            continue
        if counts.get(tag,0)>=2 or operation['state'] not in ('done','blocked'):raise ValueError('Her tanıtım dili için en çok iki ek düzeltme yapılabilir.')
        old=operation['args']
        args=runtime.model_context(db,work,job['room'],job['agent'],run['goal_title'],'model_draft',
            {'provider':old['provider'],'model':old['model'],'promotion_job':job['id'],'promotion_language':tag,
             'promotion_feedback':feedback,'promotion_run':identity,**({'promotion_clip':old['promotion_clip']} if old.get('promotion_clip') else {})},root)
        args['_creative_preferences']=projects.creative_preferences(db,work)
        operations.append({'position':0,'ordinal':operation['ordinal'],'tool':'model_draft','args':args})
        selected.append({'ordinal':operation['ordinal'],'args':old,'result':operation['result'],'generation':operation['generation'],'state':operation['state']})
    if len(operations)!=len(languages):raise ValueError('Diller bu tanıtım çalışmasının parçası olmalı.')
    maximum=sum(op['args']['maximum_micros'] for op in operations)
    import episode_translation
    episode_translation.remaining_budget(db,work,maximum+pending,exclude_run=identity)
    latest=company.latest_delivery(db,job['id'])
    payload={'request_id':workflow.identity(data),'type':'promotion_revision','run':identity,'work':work,'goal_id':run['goal'],
        'room':job['room'],'agent':job['agent'],'creative_preferences':projects.creative_preferences(db,work),
        'promotion_selected':languages,'selected_previous':selected,'delivery_version':latest['version'] if latest else 0,
        'operations':operations,'maximum_micros':maximum,'pending_micros':pending,'feedback':feedback,
        'notice':'Yalnız seçilen diller için birer yeni üst maliyetli çağrı; başarılı diğer metinler ve aynı kaynaklı gerçek kesitler korunur. Dil başına en çok iki ek düzeltme. Yeni teslim yine insan incelemesi bekler.'}
    db.execute('INSERT OR REPLACE INTO personal_run_previews VALUES(?,?,?)',(payload['request_id'],episodes.canonical(payload),studio.stamp()))
    return {**payload,'approval':runtime.signature(secret,payload)}


def revise(db,data,root,secret):
    import hmac
    saved=db.execute('SELECT * FROM personal_run_previews WHERE id=?',(data.get('preview'),)).fetchone()
    if not saved or datetime.fromisoformat(saved['created'])<datetime.now(timezone.utc)-timedelta(minutes=15):raise ValueError('Tanıtım düzeltmesini yeniden önizle.')
    value=json.loads(saved['payload'])
    if value.get('type')!='promotion_revision' or value['work']!=data.get('work') or data.get('confirmed') is not True or not hmac.compare_digest(str(data.get('approval','')),runtime.signature(secret,value)):
        raise ValueError('Seçili diller ve yeni üst maliyet için açık düzeltme kararı gerekli.')
    if db.execute('SELECT 1 FROM personal_revision_history WHERE request_id=?',(value['request_id'],)).fetchone():
        linked=db.execute('SELECT workflow FROM promotion_production_runs WHERE run=?',(value['run'],)).fetchone()
        return workflow.status(db,root,linked[0])
    run,job,counts=correction_scope(db,root,value['work'],value['run'])
    current=company.latest_delivery(db,job['id'])
    if (current['version'] if current else 0)!=value['delivery_version'] or any(counts.get(tag,0)>=2 for tag in value['promotion_selected']):raise ValueError('Düzeltilecek tanıtım teslimi değişti.')
    actual=[{'ordinal':op['ordinal'],'args':op['args'],'result':op['result'],'generation':op['generation'],'state':op['state']} for op in run['operations'] if op['tool']=='model_draft' and op['args']['promotion_language'] in value['promotion_selected']]
    if actual!=value['selected_previous']:raise ValueError('Düzeltilecek tanıtım metni önizlemeden sonra değişti.')
    runtime.validate_frozen(db,value,root)
    import episode_translation
    episode_translation.remaining_budget(db,value['work'],value['maximum_micros']+value['pending_micros'],exclude_run=value['run'])
    if current and job['state']=='Onay bekliyor':company.delivery_action(db,{'job':job['id'],'version':current['version'],'action':'revise','note':value['feedback']},root)
    previous=[dict(row) for row in db.execute('SELECT * FROM personal_tool_operations WHERE run=? ORDER BY ordinal',(value['run'],))]
    db.execute('INSERT INTO personal_revision_history VALUES(?,?,?,?,?,?)',(value['request_id'],value['run'],0,episodes.canonical(value),episodes.canonical(previous),studio.stamp()))
    for op in value['operations']:
        db.execute("UPDATE personal_tool_operations SET args=?,result='',state='pending',attempt=0,error='',generation=? WHERE run=? AND ordinal=?",
            (episodes.canonical(op['args']),value['request_id'],value['run'],op['ordinal']))
    db.execute("UPDATE personal_tool_operations SET result='',state='pending',attempt=0,error='',generation=? WHERE run=? AND tool='promotion_assemble'",(value['request_id'],value['run']))
    db.execute('DELETE FROM personal_stage_deliveries WHERE run=?',(value['run'],))
    db.execute("UPDATE personal_runs SET state='running',error='' WHERE id=?",(value['run'],))
    linked=db.execute('SELECT workflow FROM promotion_production_runs WHERE run=?',(value['run'],)).fetchone()
    return workflow.status(db,root,linked[0])



def short_status(db,identity):
    linked=db.execute('SELECT workflow,job FROM promotion_production_runs WHERE run=?',(identity,)).fetchone()
    if not linked:return None
    run=runtime.status(db,identity);counts={}
    for row in db.execute('SELECT contract FROM personal_revision_history WHERE run=?',(identity,)):
        for tag in json.loads(row[0]).get('promotion_selected',[]):counts[tag]=counts.get(tag,0)+1
    job=db.execute('SELECT state FROM company_jobs WHERE id=?',(linked['job'],)).fetchone()
    return {'run':identity,'workflow':linked['workflow'],'state':run['state'],'goal_state':run['goal_state'],'error':run['error'],
        'accepted':job[0] in ('Onaylandı','Devredildi'),
        'languages':[{'language':op['args']['promotion_language'],'state':op['state'],'corrections':counts.get(op['args']['promotion_language'],0)} for op in run['operations'] if op['tool']=='model_draft'],
        'publications':[dict(row) for row in db.execute("""SELECT p.id,p.platform,p.status,p.due FROM publication p
            JOIN promotion_publication_bindings b ON b.publication=p.id WHERE b.run=? ORDER BY p.created""",(identity,))]}


def cancel_publications(db,data):
    work=studio.field(data,'work',32);identity=studio.field(data,'run',32)
    row=db.execute('SELECT source FROM promotion_production_runs WHERE run=?',(identity,)).fetchone()
    if not row or json.loads(row[0])['work']!=work or data.get('confirmed') is not True:raise ValueError('Bu eserin bekleyen tanıtım yayınlarını durdurmayı doğrula.')
    count=0
    for item in db.execute('SELECT publication FROM promotion_publication_bindings WHERE run=?',(identity,)).fetchall():
        count+=bool(studio.publication_action(db,{'id':item[0],'action':'cancel'}))
    return {'cancelled':count,'run':identity}



def require_resources(db,root,work,clip,languages,identity=None):
    count=0
    if clip:
        if not shutil.which('ffmpeg') or not shutil.which('ffprobe'):raise ValueError('Tanıtım kesiti için yerel FFmpeg/ffprobe kurulu olmalı.')
        formats={('vertical' if platform in ('Instagram','TikTok') else 'wide') for platform in episodes.plan(db,work)['platforms']}
        count=len(languages)*len(formats)
        if identity:
            for row in db.execute('SELECT file FROM promotion_clip_results WHERE run=?',(identity,)):
                file=json.loads(row[0])
                if projects.asset(db,root,work,file['asset'])['sha256']!=file['sha256']:raise ValueError('Tamamlanmış tanıtım kesiti değişti; yeni ücretli çağrı yapılmadı.')
                count-=1
    if clip and shutil.disk_usage(tempfile.gettempdir()).free < 64*1024*1024:raise ValueError('Kesit için geçici çalışma alanı yetersiz; model çağrısı başlatılmadı.')
    if shutil.disk_usage(root).free < (count*32+34)*1024*1024:
        raise ValueError('Tanıtımın seçili çıktı üst sınırı ve çalışma alanı için boş depolama yetersiz; model çağrısı başlatılmadı.')
