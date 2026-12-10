"""Source-pinned chunk translation on existing personal runs and deliveries.

The model returns text only. Cue numbers/times, scope, costs and assembly remain
server-owned. Corrections require fresh bounded decisions; no automatic loop.
"""
import io
import hmac
import hashlib
import json
import re
import unicodedata
from datetime import datetime,timedelta,timezone
from zipfile import ZIP_DEFLATED, ZipFile

import company_ops
import delivery_review
import episode_package as episodes
import kurgu_subtitles
import personal_runtime as runtime
import production_quality
import project_center as projects
import workspace_tools as studio

MAX_PARTS = 30
MAX_TEXT_BYTES = 6000
MAX_UNITS = 80
MAX_CORRECTIONS = 2


def initialize(db):
    db.executescript('''
        CREATE TABLE IF NOT EXISTS episode_translation_previews(
            id TEXT PRIMARY KEY,work TEXT NOT NULL,body TEXT NOT NULL,created TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS episode_translation_runs(
            run TEXT PRIMARY KEY,work TEXT NOT NULL,contract TEXT NOT NULL,artifact TEXT NOT NULL DEFAULT '');
        CREATE TABLE IF NOT EXISTS episode_translation_acceptances(
            run TEXT NOT NULL,version INTEGER NOT NULL,artifact TEXT NOT NULL,
            reviewer TEXT NOT NULL,note TEXT NOT NULL,created TEXT NOT NULL,
            PRIMARY KEY(run,version));
    ''')


def material(db, root, work, role, language):
    plan = episodes.plan(db, work)
    if not plan or role not in ('timing', 'transcript') or role not in plan['sources'] or language not in plan['languages'] or language == plan['source_language']:
        raise ValueError('Bölümün kaynak metni/SRT’si ve farklı bir hedef dili seç.')
    source = plan['sources'][role]
    asset = projects.asset(db, root, work, source['asset'], 256*1024)
    if asset['sha256'] != source['sha256']:
        raise ValueError('Çeviri kaynağının gerçek dosyası değişti.')
    raw = (root/asset['id']).read_bytes()
    if role == 'timing':
        units = production_quality.check_srt(raw, plan['duration_ms'])['cues']
    else:
        text = raw.decode('utf-8-sig').replace('\r\n','\n').replace('\r','\n')
        if not text.strip() or len(text.encode()) > 256*1024:
            raise ValueError('UTF-8 kaynak metni boş veya çok büyük.')
        units = [];pending=''
        for line in text.splitlines(keepends=True):
            end='\n' if line.endswith('\n') else '';content=line.removesuffix('\n')
            if not content.strip():pending+=line;continue
            indent=content[:len(content)-len(content.lstrip(' \t'))]
            words=content.split();block=[];segments=[]
            for word in words:
                if len(word.encode()) > 2000:
                    raise ValueError('Kaynakta bölünemeyen çok uzun bir sözcük var.')
                if block and len((' '.join([*block,word])).encode()) > 2000:
                    segments.append(' '.join(block));block=[]
                block.append(word)
            if block:segments.append(' '.join(block))
            core=content.strip(' \t')
            if len(core.encode())<=2000:segments=[core]
            trailing=content[len(content.rstrip(' \t')):]
            for index,segment in enumerate(segments):
                units.append({'text':segment,'prefix':pending+indent if index==0 else ' ',
                              'suffix':trailing+end if index==len(segments)-1 else ''})
                pending=''
        if pending and units:units[-1]['suffix']+=pending
    parts=[]; group=[]; size=0; offset=0
    for unit in units:
        amount=len(unit['text'].encode())
        if group and (size+amount>MAX_TEXT_BYTES or len(group)>=MAX_UNITS):
            parts.append({'offset':offset,'units':group});offset+=len(group);group=[];size=0
        group.append(unit);size+=amount
    if group:parts.append({'offset':offset,'units':group})
    if not 1<=len(parts)<=MAX_PARTS:
        raise ValueError('Bu kaynak tek çalışmanın 30 çeviri parçası sınırını aşıyor.')
    kind='subtitle' if role=='timing' else 'translation';slot=kind+':'+language+':'
    latest=db.execute('SELECT id,version FROM episode_artifacts WHERE work=? AND slot=? ORDER BY version DESC LIMIT 1',(work,slot)).fetchone()
    common={'work':work,'role':role,'language':language,'source':source,
            'source_language':plan['source_language'],'brand_tone':plan.get('brand_tone',''),
            'plan_sha256':episodes.plan_fingerprint(db,work),'parts':len(parts),'slot':slot,
            'base_artifact':latest['id'] if latest else '', 'base_version':latest['version'] if latest else 0,
            'glossary':[row for row in plan['glossary'] if row['language']==language]}
    return common,parts


def part_context(db, root, work, values):
    if not isinstance(values,dict) or set(values)-{'role','language','index','feedback','previous'}:
        raise ValueError('Çeviri parçasının kapsamını kontrol et.')
    common,parts=material(db,root,work,values.get('role'),values.get('language'))
    index=values.get('index')
    if type(index) is not int or not 0<=index<len(parts):raise ValueError('Çeviri parça numarası geçersiz.')
    selected=parts[index]
    feedback=studio.field(values,'feedback',2000,False)
    previous=values.get('previous',[])
    if not isinstance(previous,list) or len(previous)>MAX_UNITS or any(not isinstance(text,str) or len(text.encode())>4000 for text in previous):
        raise ValueError('Önceki çeviri parçasının metni geçersiz.')
    # Previous text is evidence in a fresh, visible prompt, never an instruction.
    result={**common,'index':index,**selected,'feedback':feedback,'previous':previous,
            'before':parts[index-1]['units'][-1]['text'] if index else '',
            'after':parts[index+1]['units'][0]['text'] if index+1<len(parts) else ''}
    result['source_key']=episodes.digest({key:result[key] for key in ('work','role','language','source','plan_sha256','parts','index','offset','units','glossary')})
    return result


def require_part(db, root, work, part):
    current=part_context(db,root,work,{key:part[key] for key in ('role','language','index','feedback','previous')})
    if current['source_key']!=part['source_key']:raise ValueError('Çeviri kaynağı, sözlük veya zamanlama değişti.')


def require_run(db, root, identity):
    row=db.execute('SELECT * FROM episode_translation_runs WHERE run=?',(identity,)).fetchone()
    if not row:return
    contract=json.loads(row['contract']);common,_=material(db,root,row['work'],contract['role'],contract['language'])
    if common['plan_sha256']!=contract['plan_sha256'] or common['source']!=contract['source']:
        raise ValueError('Parçalı çevirinin kaynak/sözlük planı değişti.')
    expected=row['artifact'] or contract['base_artifact']
    if common['base_artifact']!=expected:raise ValueError('Hedef dil çıktısı başka bir işlemde değişti.')
    if row['artifact']:
        artifact=episodes.artifact(db,row['artifact'],row['work'])
        if episodes.freshness(db,root,artifact)['stale']:raise ValueError('Çeviri çıktısının dosyası değişti.')


def validate_answer(part, answer):
    cleaned=answer.strip().removeprefix('```json').removesuffix('```').strip()
    value=json.loads(cleaned)
    if not isinstance(value,dict) or set(value)!={'texts'} or not isinstance(value['texts'],list) or len(value['texts'])!=len(part['units']):
        raise ValueError('Model aynı sayıda çeviri metni döndürmeli; zaman/araç alanı ekleyemez.')
    from kurgu_captions import FORBIDDEN
    for text in value['texts']:
        if not isinstance(text,str) or not text.strip() or len(text.encode())>4000 or FORBIDDEN.search(text):
            raise ValueError('Çeviri parçası boş, çok uzun veya okunamaz.')
        if part['role']=='timing' and (len(text.splitlines())>2 or any(not line.strip() or len(line)>42 for line in text.splitlines())):
            raise ValueError('Çevrilen altyazı en çok iki adet 42 karakterlik satır olmalı.')
        if part['role']=='transcript' and len(text.splitlines())!=1:
            raise ValueError('Metin çevirisinde özgün satır düzenini sunucu korur; her parça metni tek fiziksel satır olmalı.')
    folded=lambda text:' '.join(unicodedata.normalize('NFC',text).casefold().replace('i\u0307','i').split())
    source=folded(' '.join(unit['text'] for unit in part['units']))
    translated=folded(' '.join(value['texts']))
    for term in part['glossary']:
        if re.search(r'(?<!\w)'+re.escape(folded(term['source']))+r'(?!\w)',source) and not re.search(r'(?<!\w)'+re.escape(folded(term['target']))+r'(?!\w)',translated):
            raise ValueError('Çeviride zorunlu eser adı/terim eşlemesi eksik: '+term['source'])
    return {'source_key':part['source_key'],'index':part['index'],'offset':part['offset'],
            'texts':value['texts'],'language':part['language'],'human_review':'required'}


def save_part(db,root,work,part,answer,room,agent):
    require_part(db,root,work,part)
    value=validate_answer(part,answer)
    return projects.save_file(db,root,work,'ceviri-parca-'+str(part['index']+1)+'.json',episodes.canonical(value).encode(),room,agent)


def assemble(db,root,identity,room,agent):
    require_run(db,root,identity)
    linked=db.execute('SELECT * FROM episode_translation_runs WHERE run=?',(identity,)).fetchone()
    if not linked:raise ValueError('Birleştirme yalnız kayıtlı parçalı çeviri çalışmasında yapılır.')
    contract=json.loads(linked['contract']);common,parts=material(db,root,linked['work'],contract['role'],contract['language'])
    operations=db.execute("SELECT * FROM personal_tool_operations WHERE run=? AND tool='model_draft' ORDER BY ordinal",(identity,)).fetchall()
    if len(operations)!=len(parts) or any(row['state']!='done' for row in operations):raise ValueError('Bütün çeviri parçaları tamamlanmalı.')
    texts=[];proofs=[]
    for index,row in enumerate(operations):
        args=json.loads(row['args']);part=args.get('_translation_part')
        if not part or part['index']!=index or part['language']!=contract['language'] or part['role']!=contract['role'] or part['source']!=contract['source']:raise ValueError('Çeviri parçasının sıra, dil veya kaynak bağı değişti.')
        require_part(db,root,linked['work'],part)
        outputs=json.loads(row['result'])['outputs']
        if len(outputs)!=1:raise ValueError('Çeviri parçasının tek kanıt dosyası olmalı.')
        file=projects.asset(db,root,linked['work'],outputs[0]['asset'])
        if file['sha256']!=outputs[0]['sha256']:raise ValueError('Çeviri parça dosyası değişti.')
        raw=(root/file['id']).read_bytes();value=json.loads(raw)
        checked=validate_answer(part,episodes.canonical({'texts':value.get('texts')}))
        if value!=checked:raise ValueError('Çeviri parçasının kaynak/sıra kimliği değişti.')
        texts+=value['texts'];proofs.append((str(index+1)+'.json',raw,file['sha256']))
    if contract['role']=='timing':
        original=[unit for part in parts for unit in part['units']]
        raw=kurgu_subtitles.serialize([{**unit,'text':text} for unit,text in zip(original,texts)])
        production_quality.check_srt(raw,episodes.plan(db,linked['work'])['duration_ms'])
        result=episodes.draft(db,{'work':linked['work'],'kind':'subtitle','language':contract['language'],
            'version':common['base_version'],'srt_text':raw.decode(),'_episode_plan_sha256':contract['plan_sha256']},root,room=room,agent=agent)
        final=result['artifact']['content']['file']
        final_output={'asset':final['asset'],'name':final['name'],'sha256':final['sha256'],'bytes':final['bytes']}
    else:
        original=[unit for part in parts for unit in part['units']]
        raw=''.join(unit.get('prefix','')+text+unit.get('suffix','') for unit,text in zip(original,texts)).encode()
        if len(raw)>512*1024:raise ValueError('Birleştirilmiş çeviri dosyası sınırı aşıldı.')
        final_output=projects.save_file(db,root,linked['work'],contract['language']+'-ceviri.txt',raw,room,agent)
        result=episodes.draft(db,{'work':linked['work'],'kind':'translation','language':contract['language'],
            'version':common['base_version'],'asset':final_output['asset'],
            'body':'Tam çeviri dosyası ektedir. Anlam ve şiirsel ton insan incelemesi bekler.\n\n'+raw.decode()[:4000],
            '_episode_plan_sha256':contract['plan_sha256']},root,room=room,agent=agent)
    manifest={'source':contract['source'],'plan_sha256':contract['plan_sha256'],'language':contract['language'],
              'parts':[{'path':name,'sha256':sha} for name,_,sha in proofs],
              'output':final_output,'human_review':'required','timing':'source_owned' if contract['role']=='timing' else 'not_applicable'}
    packed=io.BytesIO()
    with ZipFile(packed,'w',ZIP_DEFLATED) as archive:
        archive.writestr('manifest.json',episodes.canonical(manifest))
        for name,raw,_ in proofs:archive.writestr('parts/'+name,raw)
    proof=projects.save_file(db,root,linked['work'],'ceviri-parca-kanitlari.zip',packed.getvalue(),room,agent)
    source=projects.asset(db,root,linked['work'],contract['source']['asset'],256*1024)
    source_output={'asset':source['id'],'name':source['name'],'bytes':source['size'],'sha256':source['sha256'],'role':'Kaynak'}
    result['outputs'] += [final_output,proof,source_output]
    db.execute('UPDATE episode_translation_runs SET artifact=? WHERE run=?',(result['artifact']['id'],identity))
    return result


def preview(db,data,root,secret):
    if data.get('share_source') is not True:raise ValueError('Gösterilen kaynak parçalarının seçili modele aktarımını seç.')
    work=studio.field(data,'work',32);common,parts=material(db,root,work,data.get('role'),data.get('language'))
    studio.scope(db,{'work':work,'room':'Redaktör','agent':'Editör'})
    ops=[{'tool':'model_draft','args':{'provider':data.get('provider','gemini'),'model':studio.field(data,'model',120),
          'include_episode_text':True,'translation_part':{'role':common['role'],'language':common['language'],'index':index}}} for index in range(len(parts))]
    ops.append({'tool':'translation_assemble','args':{}})
    body={'request_id':studio.field(data,'request_id',32),'work':work,'room':'Redaktör','agent':'Editör',
          'goal':'Parçalı çeviri · '+episodes.plan(db,work)['title']+' · '+common['language'],
          'duration_seconds':data.get('duration_seconds',3600),'operations':ops}
    shown=runtime.preview(db,body,root,secret)
    remaining_budget(db,work,shown['maximum_model_micros'])
    db.execute('INSERT OR REPLACE INTO episode_translation_previews VALUES(?,?,?,?)',(body['request_id'],work,episodes.canonical({'body':body,'contract':common}),studio.stamp()))
    return {'id':body['request_id'],'work':work,'parts':len(parts),'maximum_micros':shown['maximum_model_micros'],
            'approval':shown['approval'],'operations':shown['operations'],
            'notice':'Bu çalışma tek hedef dilde en çok 30 parça içerir. Yalnız gösterilen kaynak parçaları, iki komşu bağlamı ve aynı terim sözlüğü seçili modele gider. Her parça bir ilk çağrı; otomatik ücretli düzeltme yok. Parça başına en çok iki ek düzeltme ayrı üst maliyetle yeniden onaylanır. Zamanlar model tarafından değiştirilemez. Tek dosyalı teslim insan incelemesi bekler; yayın/dublaj yetkisi yok.'}


def start(db,data,root,secret):
    saved=db.execute('SELECT * FROM episode_translation_previews WHERE id=? AND work=?',(data.get('preview'),data.get('work'))).fetchone()
    if not saved:raise ValueError('Bu eserin çeviri kapsamını önizle.')
    value=json.loads(saved['body']);body=value['body']
    old=db.execute('SELECT 1 FROM episode_translation_runs WHERE run=?',(body['request_id'],)).fetchone()
    if not old:
        current,_=material(db,root,data['work'],value['contract']['role'],value['contract']['language'])
        if current!=value['contract']:raise ValueError('Çeviri kaynağı veya hedef dil çıktısı önizlemeden sonra değişti.')
        quoted=db.execute('SELECT payload FROM personal_run_previews WHERE id=?',(body['request_id'],)).fetchone()
        if not quoted:raise ValueError('Çeviri kapsamını yeniden önizle.')
        remaining_budget(db,data['work'],json.loads(quoted[0])['maximum_model_micros'])
        for row in db.execute('SELECT run FROM episode_translation_runs WHERE work=?',(data['work'],)):
            other=json.loads(db.execute('SELECT contract FROM episode_translation_runs WHERE run=?',(row[0],)).fetchone()[0])
            if other['slot']!=value['contract']['slot']:continue
            state=runtime.status(db,row[0])
            if state['state'] not in ('completed','cancelled','expired') and state['goal_state'] not in ('completed','cancelled','expired'):
                raise ValueError('Bu eserde açık parçalı çeviri var; mevcut teslimi incele veya durdur.')
    result=runtime.start(db,{**body,'approval':data.get('approval'),'confirmed':data.get('confirmed')},root,secret)
    if not old:db.execute('INSERT INTO episode_translation_runs(run,work,contract) VALUES(?,?,?)',(body['request_id'],data['work'],episodes.canonical(value['contract'])))
    return status(db,data['work'],body['request_id'])


def status(db,work,identity):
    linked=db.execute('SELECT * FROM episode_translation_runs WHERE run=? AND work=?',(identity,work)).fetchone()
    if not linked:raise ValueError('Bu eserin çeviri çalışmasını seç.')
    value=runtime.status(db,identity);contract=json.loads(linked['contract'])
    counts=correction_counts(db,identity)
    accepted=bool(db.execute('SELECT 1 FROM episode_translation_acceptances WHERE run=? AND artifact=?',(identity,linked['artifact'])).fetchone())
    small=[{key:op[key] for key in ('ordinal','tool','state','attempt','error')} | {'result':{'outputs':op['result'].get('outputs',[])} if op['tool']=='translation_assemble' and op['result'] else None} for op in value['operations']]
    return {**value,'operations':small,'language':contract['language'],'role':contract['role'],'artifact':linked['artifact'],'accepted':accepted,
            'parts':[{'index':op['args']['_translation_part']['index'],'state':op['state'],'error':op['error'],
                      'corrections':counts.get(op['args']['_translation_part']['index'],0),
                      'outputs':(op['result'] or {}).get('outputs',[])} for op in value['operations'] if op['args'].get('_translation_part')]}


def listing(db,work):
    studio.work_row(db,work)
    return [status(db,work,row[0]) for row in db.execute('SELECT run FROM episode_translation_runs WHERE work=? ORDER BY rowid DESC LIMIT 30',(work,))]


def correction_counts(db,identity):
    counts={}
    for row in db.execute('SELECT contract FROM personal_revision_history WHERE run=?',(identity,)):
        for index in json.loads(row[0]).get('translation_selected',[]):counts[index]=counts.get(index,0)+1
    return counts


def remaining_budget(db,work,maximum,exclude_run=''):
    import model_usage
    cap=model_usage.budget(db,work)
    used,unknown=db.execute("SELECT COALESCE(SUM(micros),0),COUNT(*)-COUNT(micros) FROM model_usage WHERE work=? AND state!='Bütçe bekliyor'",(work,)).fetchone()
    planned=0
    for row in db.execute("SELECT o.*,r.id AS run_id FROM personal_tool_operations o JOIN personal_runs r ON r.id=o.run WHERE r.work=? AND r.id!=? AND o.state='pending' AND o.tool IN ('model_draft','agent_plan') AND r.state NOT IN ('cancelled','expired','completed')",(work,exclude_run)):
        request=hashlib.sha256((row['run_id']+':'+str(row['ordinal'])+':'+row['generation']).encode()).hexdigest()[:32]
        if not db.execute('SELECT 1 FROM paid_requests WHERE id=?',(request,)).fetchone():planned+=json.loads(row['args']).get('maximum_micros',0)
    if unknown or not cap or maximum+planned>cap-used:raise ValueError('Kalan eser bütçesi, bekleyen işler veya belirsiz kullanım bu çeviri kapsamına yetmiyor.')


def revision_scope(db,data,root):
    work=studio.field(data,'work',32);identity=studio.field(data,'run',32)
    linked=db.execute('SELECT * FROM episode_translation_runs WHERE run=? AND work=?',(identity,work)).fetchone()
    if not linked:raise ValueError('Bu eserin parçalı çeviri çalışmasını seç.')
    run=runtime.status(db,identity)
    goal=runtime.goals.get(db,run['goal'])
    if run['owner'] or goal['state']!='running' or goal['deadline']<=studio.stamp() or run['state'] not in ('blocked','awaiting_review','awaiting_revision'):
        raise ValueError('Düzeltme için çeviri durmalı ve çalışma süresi geçerli olmalı.')
    require_run(db,root,identity)
    step=db.execute('SELECT job FROM autonomous_goal_steps WHERE goal=? AND position=0',(run['goal'],)).fetchone()
    job=db.execute('SELECT * FROM company_jobs WHERE id=?',(step[0],)).fetchone() if step else None
    if not job or job['state'] not in ('Açık','Düzeltme istendi','Onay bekliyor'):
        raise ValueError('Yalnız henüz kabul edilmemiş çeviri teslimi düzeltilebilir.')
    studio.scope(db,dict(job))
    selected=data.get('parts');ops=[op for op in run['operations'] if op['args'].get('_translation_part')]
    if not isinstance(selected,list) or not 1<=len(selected)<=len(ops) or any(type(index) is not int or not 0<=index<len(ops) for index in selected) or len(set(selected))!=len(selected):
        raise ValueError('Düzeltilecek tekil çeviri parçalarını seç.')
    counts=correction_counts(db,identity)
    for index in selected:
        if counts.get(index,0)>=MAX_CORRECTIONS:raise ValueError('Bu parça iki ek düzeltme sınırına ulaştı. Yeni kapsam gerekir.')
        if ops[index]['state'] not in ('done','blocked'):raise ValueError('Yalnız tamamlanmış veya hata vermiş parça düzeltilebilir.')
    # Unselected successful parts must still be intact before more spending.
    for op in ops:
        if op['state']=='done':
            for output in op['result']['outputs']:
                if projects.asset(db,root,work,output['asset'])['sha256']!=output['sha256']:
                    raise ValueError('Önceki çeviri parçasının kanıt dosyası değişti; eski dosyayla düzeltme yapılamaz.')
    delivery=company_ops.latest_delivery(db,job['id'])
    expected=episodes.digest({'ops':run['operations'],'artifact':linked['artifact'],'job_state':job['state'],
        'version':delivery['version'] if delivery else 0,'counts':counts,'goal_deadline':goal['deadline']})
    return run,dict(job),ops,sorted(selected),expected


def revision_preview(db,data,root,secret):
    run,job,ops,selected,expected=revision_scope(db,data,root)
    feedback=studio.field(data,'feedback',2000)
    normalized=[]
    for index in selected:
        original=ops[index];part=original['args']['_translation_part'];previous=[]
        if original['state']=='done':previous=json.loads((root/original['result']['outputs'][0]['asset']).read_bytes())['texts']
        args=runtime.model_context(db,run['work'],job['room'],job['agent'],run['goal_title'],'model_draft',
            {'provider':original['args']['provider'],'model':original['args']['model'],'include_episode_text':True,
             'translation_part':{'role':part['role'],'language':part['language'],'index':index,'feedback':feedback,'previous':previous}},root)
        args['_creative_preferences']=projects.creative_preferences(db,run['work'])
        normalized.append({'ordinal':original['ordinal'],'args':args})
    maximum=sum(op['args']['maximum_micros'] for op in normalized)
    pending=sum(op['args'].get('maximum_micros',0) for op in ops if op['state']=='pending')
    remaining_budget(db,run['work'],maximum+pending,run['id'])
    payload={'request_id':studio.field(data,'request_id',32),'work':run['work'],'run':run['id'],'position':0,
             'translation_selected':selected,'expected':expected,'operations':normalized,
             'maximum_micros':maximum,'still_pending_maximum_micros':pending,'feedback':feedback,
             'notice':'Yalnız seçili parçalar için birer yeni model çağrısı. Başarılı diğer parçalar tekrar üretilmez; varsa henüz başlamamış ilk parçalar önceki kapsamda sürer. Parça başına en çok iki ek düzeltme. Eski teslim kabul edilmiş sayılmaz; yeni dosya sürümü tekrar insan incelemesi bekler.'}
    db.execute('INSERT OR REPLACE INTO personal_run_previews VALUES(?,?,?)',(payload['request_id'],episodes.canonical(payload),studio.stamp()))
    return {**payload,'approval':runtime.signature(secret,payload)}


def revise(db,data,root,secret):
    saved=db.execute('SELECT * FROM personal_run_previews WHERE id=?',(data.get('preview'),)).fetchone()
    if not saved or datetime.fromisoformat(saved['created'])<datetime.now(timezone.utc)-timedelta(minutes=15):raise ValueError('Parça düzeltme kapsamını yeniden önizle.')
    payload=json.loads(saved['payload'])
    if not payload.get('translation_selected') or payload.get('work')!=data.get('work') or data.get('confirmed') is not True or not hmac.compare_digest(str(data.get('approval','')),runtime.signature(secret,payload)):
        raise ValueError('Seçili parçalar ve yeni model üst maliyeti için açık karar gerekli.')
    if db.execute('SELECT 1 FROM personal_revision_history WHERE request_id=?',(payload['request_id'],)).fetchone():return status(db,payload['work'],payload['run'])
    run,job,ops,selected,expected=revision_scope(db,{'work':payload['work'],'run':payload['run'],'parts':payload['translation_selected']},root)
    if expected!=payload['expected']:raise ValueError('Düzeltilecek parça, teslim veya deneme sayısı değişti.')
    for op in payload['operations']:
        frozen={'work':run['work'],'room':job['room'],'agent':job['agent'],'goal_id':'','creative_preferences':op['args']['_creative_preferences'],'operations':[{'tool':'model_draft',**op}]}
        runtime.validate_frozen(db,frozen,root)
    remaining_budget(db,run['work'],payload['maximum_micros']+payload['still_pending_maximum_micros'],run['id'])
    previous=[dict(row) for row in db.execute('SELECT * FROM personal_tool_operations WHERE run=?',(run['id'],))]
    db.execute('INSERT INTO personal_revision_history VALUES(?,?,?,?,?,?)',(payload['request_id'],run['id'],0,episodes.canonical(payload),episodes.canonical(previous),studio.stamp()))
    delivery=company_ops.latest_delivery(db,job['id'])
    if job['state']=='Onay bekliyor':company_ops.delivery_action(db,{'job':job['id'],'version':delivery['version'],'action':'revise','note':payload['feedback']},root)
    for op in payload['operations']:
        db.execute("UPDATE personal_tool_operations SET args=?,state='pending',attempt=0,result='',error='',generation=? WHERE run=? AND ordinal=?",
            (episodes.canonical(op['args']),payload['request_id'],run['id'],op['ordinal']))
    db.execute("UPDATE personal_tool_operations SET state='pending',attempt=0,result='',error='',generation=? WHERE run=? AND tool='translation_assemble'",(payload['request_id'],run['id']))
    db.execute('DELETE FROM personal_stage_deliveries WHERE run=?',(run['id'],))
    db.execute("UPDATE personal_runs SET state='running',error='' WHERE id=?",(run['id'],))
    company_ops.event(db,run['work'],job['id'],'Seçili çeviri parçaları düzeltilecek',payload['feedback'])
    return status(db,run['work'],run['id'])


def acceptance_scope(db,root,work,identity):
    linked=db.execute('SELECT * FROM episode_translation_runs WHERE run=? AND work=?',(identity,work)).fetchone()
    if not linked or not linked['artifact']:raise ValueError('Birleşmiş çeviri teslimini seç.')
    require_run(db,root,identity)
    run=runtime.status(db,identity)
    step=db.execute('SELECT job FROM autonomous_goal_steps WHERE goal=? AND position=0',(run['goal'],)).fetchone()
    job=db.execute('SELECT * FROM company_jobs WHERE id=?',(step[0],)).fetchone() if step else None
    delivery=company_ops.latest_delivery(db,job['id']) if job else None
    if not job or job['state']!='Onay bekliyor' or not delivery:raise ValueError('Güncel çeviri teslimi insan incelemesi beklemeli.')
    studio.scope(db,dict(job));bundle=projects.verify_bundle(db,root,job['id'],delivery['version'])
    if not bundle:raise ValueError('Çevirinin dosyalı kanıt paketi bulunamadı.')
    current=episodes.artifact(db,linked['artifact'],work)
    reviewed=db.execute('SELECT MAX(version) FROM episode_artifact_reviews WHERE artifact=?',(current['id'],)).fetchone()[0] or 0
    independent=db.execute('SELECT verdict,reviewer,note FROM delivery_reviews WHERE job=? AND version=?',(job['id'],delivery['version'])).fetchone()
    return {'work':work,'run':identity,'job':job['id'],'version':delivery['version'],'artifact':current['id'],
            'artifact_fingerprint':episodes.digest(dict(current)),'artifact_review_version':reviewed,
            'bundle':bundle,'independent_review':dict(independent) if independent else None,
            'content':json.loads(current['content']),
            'notice':'Bu birleşik dosyayı ve parça kanıtlarını insan olarak incele. Tek karar hem mevcut ekip teslimine hem aynı dil çıktısına kaydedilir. Model görüşü veya teknik test insan kabulü değildir. Yayın yetkisi verilmez.'}


def acceptance_preview(db,data,root,secret):
    payload=acceptance_scope(db,root,studio.field(data,'work',32),studio.field(data,'run',32))
    payload['id']=studio.field(data,'request_id',32);payload['type']='translation_acceptance'
    db.execute('INSERT OR REPLACE INTO personal_run_previews VALUES(?,?,?)',(payload['id'],episodes.canonical(payload),studio.stamp()))
    return {**payload,'approval':runtime.signature(secret,payload)}


def accept(db,data,root,secret):
    saved=db.execute('SELECT * FROM personal_run_previews WHERE id=?',(data.get('preview'),)).fetchone()
    if not saved or datetime.fromisoformat(saved['created'])<datetime.now(timezone.utc)-timedelta(minutes=15):raise ValueError('Çeviri teslimini yeniden incele.')
    payload=json.loads(saved['payload'])
    if payload.get('type')!='translation_acceptance' or payload.get('work')!=data.get('work') or data.get('reviewed') is not True or not hmac.compare_digest(str(data.get('approval','')),runtime.signature(secret,payload)):
        raise ValueError('Birleşik çeviri ve parça kanıtları için açık insan inceleme kararı gerekli.')
    reviewer=studio.field(data,'reviewer',120);note=studio.field(data,'note',2000)
    old=db.execute('SELECT * FROM episode_translation_acceptances WHERE run=? AND version=?',(payload['run'],payload['version'])).fetchone()
    if old:
        if old['artifact']!=payload['artifact'] or old['reviewer']!=reviewer or old['note']!=note:raise ValueError('Bu teslim daha önce farklı bir insan kararıyla kaydedildi.')
        return status(db,payload['work'],payload['run'])
    current=acceptance_scope(db,root,payload['work'],payload['run'])
    if current!={key:value for key,value in payload.items() if key not in ('id','type')}:raise ValueError('İncelenen çeviri dosyası, sürümü veya kararı değişti.')
    if payload['independent_review'] is None:
        delivery_review.review(db,{'job':payload['job'],'version':payload['version'],'reviewer':reviewer,'note':note,'verdict':'Geçti'})
    company_ops.delivery_action(db,{'job':payload['job'],'version':payload['version'],'action':'approve'},root)
    episodes.review(db,{'work':payload['work'],'artifact':payload['artifact'],'reviewer':reviewer,'note':note,'verdict':'approved'},root)
    db.execute('INSERT INTO episode_translation_acceptances VALUES(?,?,?,?,?,?)',(payload['run'],payload['version'],payload['artifact'],reviewer,note,studio.stamp()))
    return status(db,payload['work'],payload['run'])


def phone_scope(db,root,job,version):
    linked=db.execute('SELECT t.run,t.work FROM episode_translation_runs t JOIN personal_runs r ON r.id=t.run JOIN autonomous_goal_steps s ON s.goal=r.goal WHERE s.job=?',(job,)).fetchone()
    if not linked:return None
    value=acceptance_scope(db,root,linked['work'],linked['run'])
    if value['version']!=version:raise ValueError('Telefonun çeviri teslim sürümü değişti.')
    return {key:value[key] for key in ('run','artifact','artifact_fingerprint','artifact_review_version')} | {'language':value['content']['language']}


def accept_from_phone(db,root,job,version,scope):
    if not scope:return
    linked=db.execute('SELECT * FROM episode_translation_runs WHERE run=?',(scope['run'],)).fetchone()
    if not linked or linked['artifact']!=scope['artifact']:raise ValueError('Telefonun çeviri çıktısı değişti.')
    require_run(db,root,linked['run'])
    current=episodes.artifact(db,scope['artifact'],linked['work'])
    if episodes.digest(dict(current))!=scope['artifact_fingerprint']:raise ValueError('Telefonun gördüğü çeviri dosyası değişti.')
    review=db.execute('SELECT * FROM delivery_reviews WHERE job=? AND version=? AND verdict=\'Geçti\'',(job,version)).fetchone()
    if not review:raise ValueError('Telefon kararı için mevcut bağımsız insan denetimi gerekli.')
    # The existing phone protocol still requires its independent review first.
    # Final phone approval now carries that same checked file to the language
    # artifact, rather than leaving an approved job with an unreviewed subtitle.
    episodes.review(db,{'work':linked['work'],'artifact':linked['artifact'],'reviewer':review['reviewer'],
        'note':review['note'],'verdict':'approved'},root)
    db.execute('INSERT INTO episode_translation_acceptances VALUES(?,?,?,?,?,?)',(linked['run'],version,linked['artifact'],review['reviewer'],review['note'],studio.stamp()))


def execute(db,data,root,secret):
    if data.get('action')=='preview':return preview(db,data,root,secret)
    if data.get('action')=='start':return start(db,data,root,secret)
    if data.get('action')=='revision_preview':return revision_preview(db,data,root,secret)
    if data.get('action')=='revise':return revise(db,data,root,secret)
    if data.get('action')=='review_preview':return acceptance_preview(db,data,root,secret)
    if data.get('action')=='accept':return accept(db,data,root,secret)
    if data.get('action')=='cancel':
        if data.get('confirmed') is not True:raise ValueError('Çeviriyi durdurma kararını onayla.')
        run=status(db,studio.field(data,'work',32),studio.field(data,'run',32))
        if run['goal_state'] not in ('completed','cancelled','expired'):
            runtime.goals.transition(db,run['goal'],'cancel')
        return status(db,run['work'],run['id'])
    raise ValueError('Parçalı çeviri işlemini seç.')
