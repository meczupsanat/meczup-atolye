"""One bounded preparation decision, existing per-room jobs, one human batch review.

This module links existing personal_runs; it does not invent a second task ledger.
No platform action, paid creative generator, automatic human verdict or model loop.
"""
import hashlib
import hmac
import json
import re
from datetime import datetime, timedelta, timezone

import autonomous_goals
import company_ops
import delivery_review
import episode_package as episodes
import personal_runtime as runtime
import project_center as projects
import workspace_tools as studio

ROLES = {
    'editorial': ('Dil ve altyazı hazırlığı', 'Redaktör', 'Editör'),
    'social': ('Platform paylaşım taslakları', 'social', 'Sosyal Medya Koordinatörü'),
    'promotion': ('Tanıtım ve deney planı', 'marketing', 'Kampanya Stratejisti'),
    'analysis': ('Ölçüm ve öğrenme planı', 'analysis', 'Performans Analisti'),
    'technical': ('Kaynak dosyalarının teknik envanteri', 'Kurgu', 'Video Kurgucusu'),
    'audio': ('Kaynak sesinin teknik ölçümü', 'Müzisyen', 'Ses Prodüktörü'),
}
NOTICE = ('Tek karar yalnız listelenen iç hazırlık ve üst maliyetleri kapsar. '
          'Özgün metin/SRT seçildiyse yalnız gösterilen modele aktarılır. '
          'Taslaklar insan incelemesi bekler. Yayın, reklam, mesaj, dublaj üretimi yok. '
          'Teknik envanter videoyu izleyen uzman görüşü değildir; gerçek kare/ses incelemesi ayrı kanıttır.')


def initialize(db):
    db.executescript('''
      CREATE TABLE IF NOT EXISTS episode_workflow_previews(
        id TEXT PRIMARY KEY,payload TEXT NOT NULL,created TEXT NOT NULL);
      CREATE TABLE IF NOT EXISTS episode_workflows(
        id TEXT PRIMARY KEY,work TEXT NOT NULL,contract TEXT NOT NULL,created TEXT NOT NULL);
      CREATE TABLE IF NOT EXISTS episode_workflow_runs(
        workflow TEXT NOT NULL,run TEXT NOT NULL UNIQUE,role TEXT NOT NULL,
        PRIMARY KEY(workflow,run));
      CREATE TABLE IF NOT EXISTS episode_workflow_decisions(
        workflow TEXT NOT NULL,fingerprint TEXT NOT NULL,reviewer TEXT NOT NULL,
        note TEXT NOT NULL,created TEXT NOT NULL,PRIMARY KEY(workflow,fingerprint));
    ''')


def identity(data):
    value=studio.field(data,'request_id',32)
    if not re.fullmatch('[a-f0-9]{32}',value):raise ValueError('Tekil bölüm çalışması kimliği gerekli.')
    return value


def require_sources(db,root,work,contract):
    episodes.require_plan(db,work,contract['plan_sha256'])
    projects.require_preferences(db,work,contract['creative_preferences'])
    for source in contract['sources'].values():
        try:actual=projects.asset(db,root,work,source['asset'],256*1024*1024)['sha256']
        except ValueError:raise ValueError('Bölüm kaynağının gerçek dosyası değişti veya açılamıyor.') from None
        if actual!=source['sha256']:
            raise ValueError('Bölüm kaynağının gerçek dosyası değişti. Yeni hazırlık kapsamı gerekli.')


def require_current(db,root,run):
    row=db.execute('''SELECT f.work,f.contract FROM episode_workflows f
        JOIN episode_workflow_runs r ON r.workflow=f.id WHERE r.run=?''',(run,)).fetchone()
    if row:
        require_sources(db,root,row['work'],json.loads(row['contract']))
        original=db.execute("SELECT args FROM personal_tool_operations WHERE run=? AND tool='agent_plan' LIMIT 1",(run,)).fetchone()
        scope=json.loads(original[0]).get('episode_scope') if original else None
        if scope:
            own={}
            for op in db.execute("SELECT result FROM personal_tool_operations WHERE run=? AND state='done'",(run,)):
                item=json.loads(op[0]).get('artifact') if op[0] else None
                if item:own[item['slot']]=item['id']
            for slot,version in scope['slots'].items():
                latest=db.execute('SELECT id,version FROM episode_artifacts WHERE work=? AND slot=? ORDER BY version DESC LIMIT 1',(row['work'],slot)).fetchone()
                if (slot in own and (not latest or latest['id']!=own[slot])) or (slot not in own and (latest['version'] if latest else 0)!=version):
                    raise ValueError('Hazırlığın dil çıktı slotu başka sürümle değişti; yeni model çağrısı yapılmadı.')


def normalize_scope(db,work,value):
    """Public scope can only narrow tool authority; slot versions come from server."""
    contract=episodes.plan(db,work)
    if not contract or not isinstance(value,dict) or set(value)!={'slots'}:
        raise ValueError('Dil aracı için açık bölüm çıktı kapsamı gerekli.')
    slots=value['slots']
    if not isinstance(slots,list) or not 1<=len(slots)<=12 or any(not isinstance(slot,str) for slot in slots) or len(set(slots))!=len(slots):
        raise ValueError('1–12 tekil bölüm çıktı slotu seç.')
    versions={row['slot']:row['version'] for row in episodes.latest(db,work)}
    for slot in slots:
        parts=slot.split(':') if isinstance(slot,str) else []
        if len(parts)!=3 or parts[0] not in ('metadata','subtitle','social','promotion','translation') or parts[1] not in contract['languages'] or (parts[2] and parts[2] not in contract['platforms']):
            raise ValueError('Bölüm çıktı kapsamı güncel dil ve platform planında olmalı.')
    return {'slots':{slot:versions.get(slot,0) for slot in slots}}


def validate_children(scope,ops):
    if not scope:return
    seen=set()
    for child in ops:
        if not isinstance(child,dict) or not isinstance(child.get('args',{}),dict):raise ValueError('Model bölüm araç girdisi geçersiz.')
        args=child.get('args',{}) if isinstance(child,dict) else {}
        slot=':'.join(str(args.get(key,'')) for key in ('kind','language','platform'))
        if child.get('tool')!='episode_draft' or slot not in scope['slots'] or slot in seen:
            raise ValueError('Model seçilen bölüm çıktı kapsamının dışında araç/slot önerdi.')
        if args.get('version',0)!=scope['slots'][slot] or args.get('input_artifacts') or args.get('source_roles'):
            raise ValueError('Model çıktı sürümünü veya onaylanmamış bağımlılığı değiştiremez.')
        seen.add(slot)
    if seen!=set(scope['slots']):raise ValueError('Model seçilen bölüm çıktılarının tümünü hazırlamadı.')


def preview(db,data,root,secret):
    key=identity(data);work=studio.field(data,'work',32);plan=episodes.plan(db,work)
    if not plan:raise ValueError('Önce kaynak ve dil planını kaydet.')
    roles=data.get('roles')
    if not isinstance(roles,list) or not roles or len(roles)>len(ROLES) or any(not isinstance(role,str) or role not in ROLES for role in roles) or len(set(roles))!=len(roles):
        raise ValueError('İlgili hazırlık odalarını seç.')
    share=data.get('include_episode_text',False)
    if type(share) is not bool:raise ValueError('Kaynak metni paylaşımı açık seçim olmalı.')
    if 'editorial' in roles and (not share or 'timing' not in plan['sources']):
        raise ValueError('Dil/altyazı üretimi için doğrulanmış kaynak SRT ve açık metin paylaşımı gerekli.')
    frozen={'plan_sha256':episodes.plan_fingerprint(db,work),'sources':plan['sources'],
            'creative_preferences':projects.creative_preferences(db,work)}
    require_sources(db,root,work,frozen)
    tasks=[]
    for role in roles:
        label,room,agent=ROLES[role];studio.scope(db,{'work':work,'room':room,'agent':agent})
        groups=[[tag] for tag in plan['languages']] if role in ('editorial','social','promotion') else [[]]
        for tags in groups:
            if role=='technical':ops=[{'tool':'inventory','args':{}}]
            elif role=='audio':
                ops=[{'tool':'audio_convert','args':{'asset':plan['sources']['master']['asset']}},
                     {'tool':'audio_analysis','args':{'asset_from':0}}]
            else:
                scope=None
                if role=='editorial':scope={'slots':[kind+':'+tags[0]+':' for kind in ('metadata','subtitle')]}
                elif role=='social':scope={'slots':['social:'+tags[0]+':'+platform for platform in plan['platforms']]}
                elif role=='promotion':scope={'slots':['promotion:'+tags[0]+':']}
                args={'provider':data.get('provider','gemini'),'model':studio.field(data,'model',120),
                      'include_episode_text':share}
                if scope:args['episode_scope']=scope
                ops=[{'tool':'agent_plan' if scope else 'model_draft','args':args}]
            title=plan['title']+' · '+label+(' · '+tags[0] if tags else '')
            goal=(title+'. Özgün eseri ve zamanlamayı koru. '+
                  ('Platforma uygun paylaşım; hedef dil, erişilebilirlik ve bağlantı gereksinimlerini belirt. ' if role=='social' else '')+
                  ('Ön duyuru, çıkış, takip ve hedef dil/ülke bazında ölçülebilir küçük deney planı; bütçe önerisi yetki değildir. ' if role=='promotion' else '')+
                  ('Gerçek sonuç yoksa ölçüm uydurma. Platform/gönderi kimliği, 1/3/7 gün ölçütleri, veri boşluğu ve sonraki bölüme hipotez planı hazırla. ' if role=='analysis' else '')+
                  'Dosyalı çıktı üret; insan incelemesi veya yayın olmuş gibi yazma.')
            request=hashlib.sha256((key+':'+role+':'+','.join(tags)).encode()).hexdigest()[:32]
            body={'request_id':request,'work':work,'room':room,'agent':agent,'goal':goal[:4000],
                  'duration_seconds':data.get('duration_seconds',3600),'operations':ops}
            shown=runtime.preview(db,body,root,secret)
            tasks.append({'role':role,'title':title,'body':body,'preview':shown})
    if len(tasks)>40:raise ValueError('Bir bölüm hazırlığında en çok 40 oda/dil çalışması olabilir.')
    maximum=sum(task['preview']['maximum_model_micros'] for task in tasks)
    import model_usage
    if maximum and maximum>model_usage.allowance(db,work):raise ValueError('Toplam hazırlık üst tahmini kalan model bütçesini aşıyor.')
    payload={'id':key,'work':work,**frozen,'tasks':tasks,'maximum_micros':maximum,'notice':NOTICE}
    db.execute('INSERT OR REPLACE INTO episode_workflow_previews VALUES(?,?,?)',(key,episodes.canonical(payload),studio.stamp()))
    return {**payload,'approval':runtime.signature(secret,payload)}


def prepared(db,data,secret):
    row=db.execute('SELECT * FROM episode_workflow_previews WHERE id=?',(studio.field(data,'preview',32),)).fetchone()
    if not row or datetime.fromisoformat(row['created'])<datetime.now(timezone.utc)-timedelta(minutes=15):
        raise ValueError('Bölüm hazırlığını yeniden önizle.')
    value=json.loads(row['payload'])
    if value['work']!=studio.field(data,'work',32) or data.get('confirmed') is not True or not hmac.compare_digest(str(data.get('approval','')),runtime.signature(secret,value)):
        raise ValueError('Listelenen oda, kaynak, model ve toplam maliyet kapsamını onayla.')
    return value


def start(db,data,root,secret):
    value=prepared(db,data,secret);key=value['id']
    existing=db.execute('SELECT 1 FROM episode_workflows WHERE id=?',(key,)).fetchone()
    if existing:return status(db,root,key)
    require_sources(db,root,value['work'],value)
    for row in db.execute('SELECT id FROM episode_workflows WHERE work=?',(value['work'],)):
        current=status(db,root,row[0])
        if any(task['state'] not in ('completed','cancelled','expired') for task in current['tasks']):
            raise ValueError('Bu bölümde açık hazırlık var. Mevcut hazırlığı incele veya iptal et.')
    # The enclosing HTTP transaction makes all linked starts atomic.
    for task in value['tasks']:
        runtime.validate_frozen(db,task['preview'],root)
    db.execute('INSERT INTO episode_workflows VALUES(?,?,?,?)',(key,value['work'],episodes.canonical(value),studio.stamp()))
    for task in value['tasks']:
        runtime.start(db,{**task['body'],'confirmed':True,'approval':task['preview']['approval']},root,secret)
        db.execute('INSERT INTO episode_workflow_runs VALUES(?,?,?)',(key,task['body']['request_id'],task['role']))
    company_ops.event(db,value['work'],key,'Bölüm hazırlığı başladı',str(len(value['tasks']))+' sınırlı oda/dil çalışması; yayın yetkisi yok.')
    return status(db,root,key)


def status(db,root,key):
    row=db.execute('SELECT * FROM episode_workflows WHERE id=?',(key,)).fetchone()
    if not row:raise ValueError('Bölüm hazırlığı bulunamadı.')
    contract=json.loads(row['contract']);error=''
    try:require_sources(db,root,row['work'],contract)
    except ValueError as exc:error=str(exc)
    tasks=[];artifacts=[]
    for linked in db.execute('SELECT * FROM episode_workflow_runs WHERE workflow=? ORDER BY rowid',(key,)):
        run=runtime.status(db,linked['run'])
        if run['goal_state'] in ('cancelled','expired'):run['state']=run['goal_state']
        task={'run':run['id'],'role':linked['role'],'title':run['goal_title'],
            'state':run['state'],'error':run['error'],'deliveries':run['deliveries'],'outputs':[]}
        for op in run['operations']:
            result=op.get('result') or {};task['outputs']+=result.get('outputs',[])
            if result.get('artifact'):artifacts.append(result['artifact']['id'])
        if db.execute('SELECT 1 FROM promotion_production_runs WHERE run=?',(run['id'],)).fetchone():
            assembled=next((op['result'] for op in run['operations'] if op['tool']=='promotion_assemble' and op['state']=='done'),None)
            if assembled:task['outputs']=assembled.get('outputs',[])
        for delivery in task['deliveries']:
            current=company_ops.latest_delivery(db,delivery['job'])
            delivery['current_version']=current['version'] if current else None
            delivery['current_asset']=current['asset'] if current else None
            delivery['current_digest']=current['digest'] if current else None
            delivery['job_state']=db.execute('SELECT state FROM company_jobs WHERE id=?',(delivery['job'],)).fetchone()[0]
        tasks.append(task)
    current_ids={item['id'] for item in episodes.latest(db,row['work'])}
    if any(value not in current_ids for value in artifacts):error=error or 'Hazırlığın bir dil çıktısı daha yeni sürümle değiştirildi.'
    ready=bool(tasks and not error and all(task['state'] in ('awaiting_review','expired') and len(task['deliveries'])==1 and
        task['deliveries'][0]['version']==task['deliveries'][0]['current_version'] and task['deliveries'][0]['job_state']=='Onay bekliyor' for task in tasks))
    return {'id':key,'work':row['work'],'tasks':tasks,'artifacts':list(dict.fromkeys(artifacts)),
            'ready_for_review':ready,'source_error':error,'maximum_micros':contract['maximum_micros'],
            'notice':NOTICE,'fingerprint':episodes.digest({'tasks':tasks,'artifacts':artifacts,'error':error})}


def review_preview(db,data,root,secret):
    result=status(db,root,studio.field(data,'workflow',32))
    if not result['ready_for_review']:raise ValueError('Bütün güncel oda teslimleri incelemeye gelmedi.')
    files=[]
    for task in result['tasks']:
        delivery=task['deliveries'][0]
        projects.verify_bundle(db,root,delivery['job'],delivery['version'])
        prior=db.execute('SELECT verdict FROM delivery_reviews WHERE job=? AND version=?',(delivery['job'],delivery['version'])).fetchone()
        if prior and prior[0]!='Geçti':raise ValueError('Bir oda tesliminin bağımsız incelemesi düzeltme istiyor; toplu kabul verilemez.')
        for output in task['outputs']:
            if projects.asset(db,root,result['work'],output['asset'],256*1024*1024)['sha256']!=output['sha256']:
                raise ValueError('Hazırlığın çıktı dosyası değişti.')
            files.append({'asset':output['asset'],'sha256':output['sha256']})
    language_state=episodes.listing(db,result['work'],root)
    reviewed=[]
    for value in result['artifacts']:
        item=next(item for item in language_state['artifacts'] if item['id']==value)
        if item['stale']:raise ValueError('Dil çıktısının kaynağı değişti.')
        reviewed.append({'id':value,'fingerprint':item['fingerprint'],'review':item['review']})
    payload={'workflow':result['id'],'work':result['work'],'fingerprint':result['fingerprint'],
             'files':files,'artifacts':reviewed}
    return {**payload,'tasks':result['tasks'],
            'artifact_details':[item for item in language_state['artifacts'] if item['id'] in result['artifacts']],
            'approval':runtime.signature(secret,payload),
            'notice':'Listelenen dosya ve teslimlerin tümünü inceleyerek bir insan kararı ver. Model önerisi kendiliğinden kabul değildir. Yerel paket/yayın kararı bu işleme dahil değildir.'}


def accept(db,data,root,secret):
    shown=review_preview(db,data,root,secret)
    if shown['work']!=studio.field(data,'work',32) or data.get('confirmed') is not True or not hmac.compare_digest(str(data.get('approval','')),shown['approval']):
        raise ValueError('Toplu teslim kapsamı değişti. Güncel dosyaları yeniden incele.')
    reviewer=studio.field(data,'reviewer',100);note=studio.field(data,'note',2500)
    for task in shown['tasks']:
        delivery=task['deliveries'][0]
        if not db.execute('SELECT 1 FROM delivery_reviews WHERE job=? AND version=?',(delivery['job'],delivery['version'])).fetchone():
            delivery_review.review(db,{'job':delivery['job'],'version':delivery['version'],'reviewer':reviewer,'note':note,'verdict':'Geçti'})
        company_ops.delivery_action(db,{'job':delivery['job'],'version':delivery['version'],'action':'approve'},root)
    for artifact in shown['artifacts']:
        episodes.review(db,{'work':shown['work'],'artifact':artifact['id'],'reviewer':reviewer,'note':note,'verdict':'approved','_defer_freeze':True},root)
    episodes.freeze_when_ready(db,shown['work'],root)  # M17-c3: toplu kabulde paket bir kez, en sonda sabitlenir.
    db.execute('INSERT INTO episode_workflow_decisions VALUES(?,?,?,?,?)',(shown['workflow'],shown['fingerprint'],reviewer,note,studio.stamp()))
    company_ops.event(db,shown['work'],shown['workflow'],'Toplu hazırlık incelendi',str(len(shown['tasks']))+' oda teslimi ve '+str(len(shown['artifacts']))+' dil çıktısı; yayın yapılmadı.')
    return status(db,root,shown['workflow'])


def execute(db,data,root,secret):
    action=data.get('action')
    if action=='preview':return preview(db,data,root,secret)
    if action=='start':return start(db,data,root,secret)
    if action=='review_preview':return review_preview(db,data,root,secret)
    if action=='accept':return accept(db,data,root,secret)
    if action=='cancel':
        current=status(db,root,studio.field(data,'workflow',32))
        if current['work']!=studio.field(data,'work',32):raise ValueError('Başka eserin hazırlığı seçilemez.')
        for task in current['tasks']:
            goal=autonomous_goals.get(db,task['run'])
            if goal['state'] not in ('completed','cancelled','expired'):autonomous_goals.transition(db,task['run'],'cancel')
        return status(db,root,current['id'])
    raise ValueError('Bölüm hazırlık işlemini seç.')
