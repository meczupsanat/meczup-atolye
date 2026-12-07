"""Small factual episode status and cost snapshots. No inference of publication."""
from decimal import Decimal, InvalidOperation
import hashlib
import json
import re

import episode_package as episodes
import workspace_tools as studio


def costs(db, work):
    studio.work_row(db, work)
    rows=[dict(row) for row in db.execute('SELECT * FROM model_usage WHERE work=?', (work,))]
    spent=sum(row['micros'] or 0 for row in rows if row['state'] in ('Tamamlandı','Elle teyit edildi','Üst sınırla kapandı'))
    held=sum(row['micros'] or 0 for row in rows if row['state'] in ('Çalışıyor','Belirsiz'))
    unknown=sum(row['micros'] is None for row in rows if row['state']!='Bütçe bekliyor')
    planned=0
    for row in db.execute('''SELECT o.*,r.id AS run_id FROM personal_tool_operations o JOIN personal_runs r ON r.id=o.run
                            WHERE r.work=? AND o.tool IN ('model_draft','agent_plan') AND o.state='pending' ''', (work,)):
        request=hashlib.sha256((row['run_id']+':'+str(row['ordinal'])+':'+row['generation']).encode()).hexdigest()[:32]
        if not db.execute('SELECT 1 FROM paid_requests WHERE id=?', (request,)).fetchone():
            planned+=json.loads(row['args']).get('maximum_micros',0)
    cap=db.execute('SELECT limit_micros FROM model_budgets WHERE work=?', (work,)).fetchone()
    ledger={}
    for row in db.execute('SELECT * FROM usage_records WHERE work=?', (work,)):
        currency=row['currency'];entry=ledger.setdefault(currency, {'estimate':Decimal(0),'reserved':Decimal(0),'confirmed':Decimal(0),'unknown_fields':0})
        for name in ('estimate','reserved','confirmed'):
            try:
                amount=Decimal(row[name])
                if not amount.is_finite() or amount<0:raise InvalidOperation()
                entry[name]+=amount
            except (InvalidOperation,TypeError,ValueError):entry['unknown_fields']+=1
    return {'currency':'USD','spent_micros':spent,'held_micros':held,'planned_unreserved_micros':planned,
            'unknown_amounts':unknown,'budget_micros':cap[0] if cap else None,
            'known_exposure_micros':spent+held+planned,
            'other_ledger':{currency:{key:(str(value) if isinstance(value,Decimal) else value) for key,value in values.items()} for currency,values in ledger.items()},
            'notice':'Model rezervasyon üst sınırı sağlayıcı faturası değildir. Diğer defter kalemleri ve para birimleri ayrıca gösterilir; çevrim veya çifte toplam yapılmaz.'}


def summary(db, work, root=None):
    record=studio.work_row(db,work)
    contract=episodes.plan(db,work)
    state=episodes.listing(db,work,root) if root is not None else None
    jobs=[dict(row) for row in db.execute('SELECT id,title,room,agent,state FROM company_jobs WHERE work=? ORDER BY created DESC,id DESC LIMIT 100', (work,))]
    publications=[dict(row) for row in db.execute('SELECT id,platform,status,result FROM publication WHERE work=? ORDER BY created DESC LIMIT 100', (work,))]
    analysis=[dict(row) for row in db.execute('SELECT publication,state,job,report FROM episode_feedback WHERE work=? ORDER BY rowid DESC LIMIT 100',(work,))]
    # Preserve literal platform states; upload/private/inbox is never public.
    counts={}
    for row in publications:counts[row['status']]=counts.get(row['status'],0)+1
    ready=bool(state and state['ready'])
    blockers=state['blockers'] if state else ['Dosya özetleri bu görünümde denetlenmedi.']
    pending=[row for row in jobs if row['state']=='Onay bekliyor']
    open_jobs=[row for row in jobs if row['state'] in ('Açık','Düzeltme istendi')]
    executing=[dict(row) for row in db.execute('''SELECT DISTINCT j.id,j.room,j.agent,o.tool FROM personal_runs r
        JOIN personal_tool_operations o ON o.run=r.id JOIN autonomous_goal_steps s ON s.goal=r.goal AND s.position=o.position
        JOIN company_jobs j ON j.id=s.job WHERE r.work=? AND r.owner!='' AND r.lease_until>? AND o.state='running' ''',(work,studio.stamp()))]
    if blockers:next_step=blockers[0]
    elif pending:next_step='Güncel teslimi incele · '+(pending[0]['title'] or 'ekip teslimi')
    elif ready:next_step='Dil paketini önizle veya mevcut yayın kaydını kontrol et.'
    else:next_step='Bölüm kaynak ve dil planını belirle.'
    language_counts={tag:{'approved':0,'stale':0,'review_required':0} for tag in (contract or {}).get('languages',[])}
    for item in (state or {}).get('artifacts',[]):
        if item['content']['language'] in language_counts:language_counts[item['content']['language']][item['state']]+=1
    message=record['title']+' · '+(', '.join((contract or {}).get('languages',[])) or 'dil planı yok')+'. '
    if state:message+=str(sum(row['state']=='approved' for row in state['artifacts']))+' güncel incelenmiş çıktı; '+str(sum(row['stale'] for row in state['artifacts']))+' güncelliğini kaybetmiş çıktı. '
    message+=str(len(open_jobs))+' açık ekip işi, '+str(len(pending))+' teslim inceleme bekliyor. '
    if executing:message+='Araç yürütücüsü: '+', '.join(dict.fromkeys(row['agent'] for row in executing))+'. '
    message+='Yayın kayıtları: '+(', '.join(name+' '+str(count) for name,count in counts.items()) if counts else 'henüz yok')+'. '
    if analysis:message+='Yayın ölçümü: '+str(sum(row['state'] in ('waiting_public','collecting') for row in analysis))+' bekleyen, '+str(sum(row['state']=='delivered' for row in analysis))+' analiz teslimi (insan kabulü ayrıca gerekli). '
    message+='Sıradaki adım: '+next_step
    return {'work':work,'title':record['title'],'ready_for_local_package':ready,
            'languages':language_counts,'blockers':blockers,'open_jobs':open_jobs,'executing':executing,'pending_deliveries':pending,
            'publication_states':counts,'publication_analysis':analysis,'next_step':next_step,'message':message,'cost':costs(db,work),
            'fingerprint':episodes.digest({'plan':contract,'languages':language_counts,'blockers':blockers,'jobs':jobs,'publications':publications,'analysis':analysis})}


def local_reply(db, root, message):
    import work_context
    folded=work_context.folded(message)
    if not any(phrase in folded for phrase in ('ne durumda','durumu','durumunu','neler bitti','hangi asamada','status')):return None
    matches=[row['id'] for row in db.execute('SELECT id,title FROM works') if re.search(r'(?<!\w)'+re.escape(work_context.folded(row['title']))+r'(?!\w)',folded)]
    if len(matches)!=1:return None
    return summary(db,matches[0],root)['message']
