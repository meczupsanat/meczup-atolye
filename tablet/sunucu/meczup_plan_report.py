"""GEL-013: a real, read-only return path from approved rooms to Meczup.

This report derives strictly from SQLite delivery, review and agent step records.
It does NOT impersonate a room review, read original media or call an AI model.
The actual delivery/review workflow remains the only authority for advancement.
"""
import hashlib
import json

import workspace_tools as studio
import job_chain

FINAL = ('Onaylandı', 'Devredildi')
ACTIVE = ('Açık', 'Düzeltme istendi')


def brief(text, limit=1200):
    return text[:limit] + ('…' if len(text) > limit else '') if text else ''


def stage_status(db, plan_id, index, stage):
    record = db.execute("""SELECT j.*, a.route, a.origin FROM company_job_steps s
        JOIN company_jobs j ON j.id=s.job
        LEFT JOIN company_assignments a ON a.job=j.id
        WHERE s.plan=? AND s.step=?""", (plan_id,index)).fetchone()
    default={'index':index,'room':stage['room'],'agent':stage['agent'],
             'title':stage['title'],'criteria':stage.get('review_criteria',''),
             'state':'Önceki teslimi bekliyor','job':None,'version':None,
             'delivery':None,'review':None,'agent_notes':[],
             'next_action':'Önceki aşamanın insan tarafından incelenip onaylanması bekleniyor.'}
    if not record:
        return default
    job=dict(record)
    result={**default,'room':job['room'],'agent':job['agent'],'title':job['title'],
            'job':job['id'],'state':job['state'],
            'route':job['route'] or 'unknown','origin':job['origin'] or '',
            'next_action':''}
    result['chain'] = [{key: entry[key] for key in ('sender','recipient','kind','version')}
                       for entry in job_chain.history(db, job['id'])]
    delivered=db.execute("""SELECT * FROM company_deliveries WHERE job=?
        ORDER BY version DESC LIMIT 1""",(job['id'],)).fetchone()
    if delivered:
        row=dict(delivered)
        attachment=None
        if row['asset']:
            actual=db.execute("SELECT name,size,url FROM assets WHERE id=? AND work=?",
                              (row['asset'],job['work'])).fetchone()
            if actual:
                attachment={'id':row['asset'],'name':actual['name'],
                            'size':actual['size'],'sha256':row['digest'],
                            'local':actual['url'] is None}
        result['version']=row['version']
        result['delivery']={'version':row['version'],'note':brief(row['note']),
                            'created':row['created'],'asset':attachment}
        review=db.execute("""SELECT reviewer,verdict,note,created FROM delivery_reviews
            WHERE job=? AND version=?""",(job['id'],row['version'])).fetchone()
        if review:
            result['review']={'reviewer':brief(review['reviewer'],100),
                              'verdict':review['verdict'],
                              'note':brief(review['note']),
                              'created':review['created']}
    # Read only already-completed agent results. A task still in progress or
    # awaiting a separate human decision is not an approved delivery.
    agents=db.execute("""SELECT t.id,t.state,t.result,t.created FROM company_task_links l
        JOIN tasks t ON t.id=l.task WHERE l.job=?
        ORDER BY t.created DESC,t.id DESC LIMIT 3""",(job['id'],)).fetchall()
    result['agent_notes']=[
      {'id':a['id'],'state':a['state'],'excerpt':brief(a['result'],700)
       if a['state'] in ('Onay bekliyor','Onaylandı') else ''}
      for a in agents
    ]
    if job['state']=='Açık':
        result['next_action']='Oda/ajan görevini yürüt; esere ait çıktıyı ayrı teslim et.'
    elif job['state']=='Düzeltme istendi':
        result['next_action']='İstenen düzeltmeyi bu aşamada yap; yeni teslim sürümü oluştur.'
    elif job['state']=='Onay bekliyor':
        result['next_action']=('Teslimi bağımsız incele, kaynaklarını/dosya sürümünü doğrula; '
                               'sonra onayla veya düzeltme iste.')
    elif job['state']=='Devredildi':
        result['next_action']='Bu teslim onaylandı ve sonraki odaya devredildi.'
    elif job['state']=='Onaylandı':
        result['next_action']='Son teslim onaylandı; planı tamamlamadan önce çıktıyı kullanıcı olarak değerlendir.'
    else:
        result['next_action']='Bu aşamanın durumunu kullanıcıyla kontrol et.'
    # A review cannot be treated as acceptance until workflow state confirms it.
    result['review_passed']=bool(result['review'] and result['review']['verdict']=='Geçti'
                                  and job['state'] in FINAL)
    return result


def status(stages):
    if not stages:
        return 'Boş plan'
    if all(s['state'] in FINAL and s['review_passed'] for s in stages):
        return 'Teslim ve denetim tamamlandı · kullanıcı son kararına hazır'
    if any(s['state']=='Düzeltme istendi' for s in stages):
        return 'Düzeltme gerekiyor'
    if any(s['state']=='Onay bekliyor' for s in stages):
        return 'Kullanıcı teslim incelemesini bekliyor'
    if any(s['state']=='Açık' for s in stages):
        return 'Oda çalışması gerekiyor'
    return 'Önceki teslim bekleniyor'


def listing(db, data):
    work = studio.field(data,'work',32)
    studio.work_row(db,work)
    plan_id = studio.field(data,'plan',32)
    source=db.execute("""SELECT p.*,w.title AS work_title,a.goal,a.first_job
       FROM company_workflows p JOIN works w ON w.id=p.work
       JOIN meczup_approved_plans a ON a.plan=p.id AND a.work=p.work
       WHERE p.id=? AND p.work=?""",(plan_id,work)).fetchone()
    if not source:
        raise ValueError('Bu eserin Meczup planı bulunamadı.')
    plan=json.loads(source['stages'])
    if not isinstance(plan,list) or not 2 <= len(plan)<=8:
        raise ValueError('Plan aşamaları bulunamadı.')
    # Old plan rooms are not silently assumed valid if the owner changed the
    # work permissions. Historic status is visible, but action is blocked.
    current=json.loads(db.execute('SELECT rooms FROM works WHERE id=?',(work,)).fetchone()[0])
    stages=[stage_status(db,plan_id,i,step) for i,step in enumerate(plan)]
    restricted=[s['index']+1 for s in stages if s['room'] not in current or
                s['agent'] not in studio.ROOMS.get(s['room'],())]
    overview=status(stages)
    pending=next((s for s in stages if s['state'] not in FINAL),None)
    completed=sum(1 for s in stages if s['state'] in FINAL and s['review_passed'])
    if restricted:
        next_action='Eserin oda/ajan erişimini yeniden kontrol et. Yetkisi kapanan oda adımları: '+', '.join(map(str,restricted))+'.'
    elif pending:
        next_action=pending['room']+' → '+pending['agent']+': '+pending['next_action']
    else:
        next_action='Tüm oda teslimleri onaylandı. Nihai eseri dinle/izle; yayın kararı ayrıca sana ait.'
    # This is a computed report, not proof of audio or video being examined.
    content={'plan':plan_id,'work':work,'work_title':source['work_title'],
         'title':source['title'],'goal':source['goal'],'state':overview,
         'completed':completed,'total':len(stages),'stages':stages,
         'blocked_rooms':restricted,'next_action':next_action,
         'owner_approval_required':True,'external_actions_started':False,
         'limitations':'Meczup kayıtlı oda/ajan/teslim/denetim izlerini özetledi. '
           'Bu rapor ayrı bir Gemini değerlendirmesi, gerçek ses/video/dosya doğrulaması, '
           'yayın veya kullanıcı sanatsal onayı DEĞİLDİR.'}
    content['fingerprint']=hashlib.sha256(json.dumps(
        content,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()
    return content
