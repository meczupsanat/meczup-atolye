"""Paired-phone review of a pending, immutable delivery snapshot.

All decisions use company_ops.delivery_action in the caller's IMMEDIATE SQLite
transaction. Source documents and notes cannot create spending/publishing rights.
"""
import hashlib
import hmac
import json
import mimetypes
import tempfile

import company_ops as company
import delivery_review
import delivery_lineage
import project_center
import paid_requests
import workspace_tools as studio


def require_session(db, session):
    if not session or not db.execute('SELECT 1 FROM phone_session WHERE digest=?', (session,)).fetchone():
        raise PermissionError('Telefon eşleştirmesi geçerli değil. Yeniden eşleştir.')


def revision(db, job, delivery):
    review = db.execute('SELECT * FROM delivery_reviews WHERE job=? AND version=?', (job,delivery['version'])).fetchone()
    rule = db.execute('SELECT criteria FROM delivery_review_rules WHERE job=?', (job,)).fetchone()
    claims = studio.rows(db.execute('SELECT * FROM delivery_claims WHERE job=? AND version=? ORDER BY id', (job,delivery['version'])))
    value = {'delivery':dict(delivery),'review':dict(review) if review else None,'criteria':rule[0] if rule else '', 'claims':claims,
             'source_lineage':delivery_lineage.delivery_clip(db,job,delivery['version']),
             'bundle':project_center.bundle(db,job,delivery['version'])}
    if db.execute("SELECT 1 FROM sqlite_master WHERE name='media_review_results'").fetchone():
        value['media_reviews']=studio.rows(db.execute('SELECT id,source_sha256,report_asset,report_sha256 FROM media_review_results WHERE job=? AND version=? ORDER BY id',(job,delivery['version'])))
    return hashlib.sha256(json.dumps(value,sort_keys=True,ensure_ascii=False).encode()).hexdigest()


def listing(db, session):
    require_session(db,session)
    return pending(db)


def pending(db):
    """Onay bekleyen ekip teslimleri (S9: telefon Onay listesi ve özet sayısı aynı kaynaktan)."""
    import onay_sayisi  # L7 (K3): zincire bağlı ekip işinin onayı zincirin son onayıdır; ayrı kart olmaz
    items = []
    chained = (' AND NOT ' + onay_sayisi.chain_bound('j.id')) if onay_sayisi.ready(db) else ''
    for row in db.execute("SELECT j.*,w.title AS work_title,w.rooms FROM company_jobs j JOIN works w ON w.id=j.work "
                          "WHERE j.state='Onay bekliyor'" + chained + " ORDER BY j.created DESC"):
        if row['room'] not in json.loads(row['rooms']):
            continue
        current=company.latest_delivery(db,row['id'])
        if current:
            items.append({key:row[key] for key in ('id','work','work_title','room','agent','title')})
            items[-1].update(version=current['version'],created=current['created'],revision=revision(db,row['id'],current))
    return {'items':items}


def _file(db, root, work, asset, label, version=None, expected=None):
    row=db.execute('SELECT * FROM assets WHERE id=? AND work=? AND url IS NULL',(asset,work)).fetchone()
    if not row:
        raise ValueError('Teslim dosyası bu eserin yerel dosyası değil.')
    digest=company.file_digest(root/asset)
    if expected and digest!=expected:
        raise ValueError('Teslim veya girdi dosyasının içeriği değişmiş; dosyayı ana cihazda kontrol et.')
    size=(root/asset).stat().st_size
    if size!=row['size']:
        raise ValueError('Teslim dosyasının boyutu değişmiş.')
    # Only safe media/text types are previewed; everything else is download-only.
    mime=mimetypes.guess_type(row['name'])[0] or 'application/octet-stream'
    safe=('image/png','image/jpeg','image/webp','image/gif','audio/mpeg','audio/wav','audio/x-wav',
          'audio/ogg','video/mp4','video/webm','text/plain','text/vtt','text/markdown','text/csv')
    if mime not in safe:
        mime='text/plain' if row['name'].lower().endswith(('.srt','.txt','.md','.csv','.vtt')) else 'application/octet-stream'
    return {'asset':asset,'name':row['name'],'size':size,'digest':digest,'mime':mime,'label':label,'version':version}


def token(secret, session, snapshot):
    return hmac.new(secret.encode(),json.dumps({'session':session,'snapshot':snapshot},sort_keys=True,ensure_ascii=False).encode(),hashlib.sha256).hexdigest()


def snapshot(db, data, root, secret, session):
    require_session(db,session)
    identity=studio.field(data,'job',32)
    job=db.execute('SELECT * FROM company_jobs WHERE id=?',(identity,)).fetchone()
    if not job or job['state']!='Onay bekliyor':
        raise ValueError('Bu ekip teslimi artık onay beklemiyor. Listeyi yenile.')
    studio.scope(db,dict(job))
    current=company.latest_delivery(db,identity)
    if not current:
        raise ValueError('Bekleyen teslim sürümü bulunamadı.')
    delivery_lineage.guard(db,job,{'action':'approve'},root)
    # GET query strings carry versions as text; decisions require a JSON integer.
    if data.get('version') is not None and str(data['version'])!=str(current['version']):
        raise ValueError('Teslim sürümü değişti. Yeni sürümü açıp yeniden incele.')
    versions=[dict(current)]
    criteria=delivery_review.details(db,dict(job),versions)
    delivery=versions[0]
    files=[]
    package=project_center.verify_bundle(db,root,identity,current['version'])
    if package:
        for item in package['files']:files.append(_file(db,root,job['work'],item['asset'],item['role']+' · '+item['rights'],current['version'],item['sha256']))
    if current['asset'] and not any(item['asset']==current['asset'] for item in files):
        files.append(_file(db,root,job['work'],current['asset'],'Teslim',current['version'],current['digest']))
    clip=delivery_lineage.job_clip(db,identity)
    if clip and not any(item['asset']==clip['asset'] for item in files):
        files.append(_file(db,root,job['work'],clip['asset'],'Sabit ses girdisi',clip['version'],clip['digest']))
    source=None
    if job['parent']:
        inherited=db.execute('SELECT d.*,j.title FROM company_deliveries d JOIN company_jobs j ON j.id=d.job '
                             'WHERE d.job=? AND d.version=? AND j.work=?',(job['parent'],job['parent_version'],job['work'])).fetchone()
        if not inherited:
            raise ValueError('Devralınan teslim sürümü bulunamadı.')
        source=dict(inherited)
        if inherited['asset'] and not any(item['asset']==inherited['asset'] for item in files):
            files.append(_file(db,root,job['work'],inherited['asset'],'Devralınan girdi',inherited['version'],inherited['digest']))
    operations=studio.rows(db.execute('SELECT id,name,state,attempt,error,output,asset FROM workflow_operations WHERE job=? ORDER BY position',(identity,)))
    for operation in operations:
        if operation['asset'] and operation['state']=='Tamamlandı' and not any(item['asset']==operation['asset'] for item in files):
            files.append(_file(db,root,job['work'],operation['asset'],'İşlem çıktısı · '+operation['name']))
    import opportunity_campaigns
    campaign=opportunity_campaigns.job_context(db,identity)
    campaign_summary=None
    if campaign:
        pinned=campaign['snapshot']['audio']
        if not any(item['asset']==pinned['asset'] for item in files):
            files.append(_file(db,root,job['work'],pinned['asset'],'Kampanya ses girdisi',pinned['version'],pinned['digest']))
        campaign_summary={'brief':campaign['brief'],'source':campaign['snapshot']['source'],
                          'start':campaign['snapshot']['start'],'end':campaign['snapshot']['end'],
                          'status':db.execute('SELECT status FROM campaigns WHERE id=?',(campaign['campaign'],)).fetchone()[0]}
    can_approve=True;blocked=''
    try:delivery_review.require_pass(db,identity,current['version'])
    except ValueError as exc:can_approve=False;blocked=str(exc)
    stage=company.next_workflow_stage(db,identity)
    if campaign_summary and stage and stage['step']==1 and campaign_summary['status']!='Plan onaylandı':
        can_approve=False;blocked='Kampanya planı ayrı onay bekliyor. Planı ana cihazda onaylayıp teslimi yeniden aç.'
    work=studio.work_row(db,job['work'])
    payload={'job':identity,'work':job['work'],'work_title':work['title'],'room':job['room'],'agent':job['agent'],
        'title':job['title'],'brief':job['brief'],'version':current['version'],'delivery':delivery,'source':source,
        'files':files,'operations':operations,'criteria':criteria,'campaign':campaign_summary,
        'source_lineage':delivery_lineage.delivery_clip(db,identity,current['version']),
        'bundle':package,
        'can_approve':can_approve,'blocked':blocked,'revision':revision(db,identity,current)}
    import media_review
    payload['media_reviews']=media_review.listing(db,root,job['work'],identity,current['version'])['items']
    import episode_translation
    payload['translation']=episode_translation.phone_scope(db,root,identity,current['version'])
    return {**payload,'review':token(secret,session,payload)}


def checked_snapshot(db,data,root,secret,session):
    current=snapshot(db,data,root,secret,session)
    supplied=studio.field(data,'review',64)
    if not hmac.compare_digest(supplied,current['review']):
        raise ValueError('Görülen teslim, dosya veya denetim kaydı değişti. Yeniden incele; eski karar uygulanmadı.')
    return current


def decide(db,data,root,secret,session):
    require_session(db,session)
    allowed={'job','version','action','note','review','request_id','confirmed'}
    if set(data)-allowed or data.get('action') not in ('approve','revise') or data.get('confirmed') is not True:
        raise ValueError('Yalnız incelenen teslimi onayla veya gerekçeli düzeltme iste.')
    if type(data.get('version')) is not int or data['version']<1:
        raise ValueError('İncelenen teslim sürümünü belirt.')
    saved=paid_requests.begin(db,{**data,'phone_session':session},'Telefon ekip kararı')
    if saved is not None:
        return {**saved,'replayed':True}
    current=checked_snapshot(db,data,root,secret,session)
    result=company.delivery_action(db,{'job':current['job'],'version':current['version'],'action':data['action'],
        'note':studio.field(data,'note',3000,data['action']=='revise')},root)
    if data['action']=='approve' and current.get('translation'):
        import episode_translation
        episode_translation.accept_from_phone(db,root,current['job'],current['version'],current['translation'])
    company.event(db,current['work'],current['job'],'Telefondan ekip kararı',
                  'Sürüm '+str(current['version'])+' · '+data['action'])
    response={'job':current['job'],'version':current['version'],'action':data['action'],'result':result,'replayed':False}
    paid_requests.finish(db,data['request_id'],response)
    return response


def file_copy(db,data,root,secret,session):
    current=checked_snapshot(db,data,root,secret,session)
    asset=studio.field(data,'asset',32)
    selected=next((item for item in current['files'] if item['asset']==asset),None)
    if not selected:
        raise ValueError('Yalnız bu teslimin görülen dosyaları indirilebilir.')
    # Serve the same verified bytes, even if the original path changes during
    # transfer. Large files spool to disk instead of occupying phone-server RAM.
    copy=tempfile.SpooledTemporaryFile(max_size=1024*1024,mode='w+b')
    try:
        digest=hashlib.sha256();size=0
        with (root/asset).open('rb') as original:
            for chunk in iter(lambda:original.read(1024*1024),b''):
                digest.update(chunk);size+=len(chunk);copy.write(chunk)
        if digest.hexdigest()!=selected['digest'] or size!=selected['size']:
            raise ValueError('Dosya aktarım öncesinde değişti. Teslimi yeniden incele.')
        copy.seek(0)
        return selected,copy
    except Exception:
        copy.close();raise
