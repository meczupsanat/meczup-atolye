"""GEL-011: owner-approved Meczup plans over existing multi-room delivery workflows.

Planning does not invoke an AI model or external tool. The owner chooses the
actual rooms, agents, instructions and criteria. No work starts before a signed
preview is confirmed. Existing delivery approval gates control subsequent steps.
"""
import hashlib
import hmac
import json
import re

import company_ops
import instruction_snippets
import workspace_tools as studio


PREFERRED = {
    'Kurgu': 'Video Kurgucusu', 'Tasarı': 'Proje Yürütücüsü',
    'Müzisyen': 'Müzisyen', 'Redaktör': 'Redaktör',
    'marketing': 'Kampanya Stratejisti', 'analysis': 'Fırsat Takipçisi',
    'social': 'Sosyal Medya Koordinatörü', 'finance': 'Makro Analist',
    'mail': 'Gelen Kutusu Sorumlusu', 'ledger': 'Bütçe Takipçisi',
}
NOTICE = ('Bu planı ve odaları sen seçtin. Önizleme AI önerisi değildir. '
          'Onayla yalnız ilk oda işi açılır; sonraki oda ancak önceki teslim '
          'ayrı ayrı denetlenip onaylandığında açılır. Model, dış araç, yayın '
          'veya ücretli işlem otomatik çalıştırılmaz.')


def initialize(db):
    db.executescript("""
        CREATE TABLE IF NOT EXISTS meczup_approved_plans (
          request_id TEXT PRIMARY KEY,
          digest TEXT NOT NULL,
          work TEXT NOT NULL,
          plan TEXT NOT NULL,
          first_job TEXT NOT NULL,
          goal TEXT NOT NULL,
          created TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS meczup_approved_plans_work
          ON meczup_approved_plans(work, created);
        CREATE TABLE IF NOT EXISTS meczup_plan_sources (
          plan TEXT PRIMARY KEY, selection_version INTEGER NOT NULL, parts TEXT NOT NULL
        );
    """)


def prepare(db, data):
    work = studio.field(data, 'work', 32)
    row = studio.work_row(db, work)
    title = studio.field(data, 'title', 120)
    goal = studio.field(data, 'goal', 2000)
    request_id = studio.field(data, 'request_id', 32)
    if not re.fullmatch('[0-9a-f]{32}', request_id):
        raise ValueError('Tekil plan isteği kimliği geçersiz.')
    raw_stages = data.get('stages')
    if not isinstance(raw_stages, list) or not 2 <= len(raw_stages) <= 8:
        raise ValueError('Meczup planı için iki ile sekiz oda adımı seç.')
    allowed = json.loads(row['rooms'])
    stages = []
    for index, stage in enumerate(raw_stages):
        if not isinstance(stage, dict):
            raise ValueError('Oda adımını kontrol et.')
        room = studio.field(stage, 'room', 30)
        if room not in allowed or room not in studio.ROOMS:
            raise ValueError('Adım '+str(index + 1)+' için bu eser odasına erişim yok.')
        agent = studio.field(stage, 'agent', 64, False) or PREFERRED.get(room, studio.ROOMS[room][0])
        studio.scope(db, {'work':work, 'room':room, 'agent':agent})
        name = studio.field(stage, 'title', 120)
        brief = studio.field(stage, 'brief', 3000)
        criteria = studio.field(stage, 'review_criteria', 1200)
        stages.append({'room':room,'agent':agent,'title':name,
                       'brief':brief,'review_criteria':criteria,'due':''})
    if len({s['room'] for s in stages}) < 2:
        raise ValueError('Çok odalı planda en az iki farklı oda seç.')
    plan = {'request_id':request_id,'work':work, 'title':title,
            'goal':goal,'allowed_rooms':allowed,'stages':stages}
    if 'selection_version' in data:
        saved = db.execute(
            'SELECT s.selection_version,s.parts FROM meczup_plan_sources s '
            'JOIN meczup_approved_plans p ON p.plan=s.plan WHERE p.request_id=? AND p.work=?',
            (request_id, work)).fetchone()
        source = ({'version': saved[0], 'parts': json.loads(saved[1])} if saved
                  else instruction_snippets.snapshot(db, work, 'meczup'))
        if type(data['selection_version']) is not int or source['version'] != data['selection_version'] or not source['parts']:
            raise ValueError('Talimat seçimi değişti. Sohbetten yeniden derle ve planı önizle.')
        plan['instruction_source'] = source
    return plan


def digest(plan):
    return hashlib.sha256(json.dumps(plan,ensure_ascii=False,
                                     sort_keys=True,separators=(',',':')).encode()).hexdigest()


def signature(secret, plan):
    return hmac.new(secret.encode(),digest(plan).encode(),hashlib.sha256).hexdigest()


def preview(db, data, secret):
    plan = prepare(db, data)
    return {'request_id':plan['request_id'],'work':plan['work'],
            'title':plan['title'],'goal':plan['goal'],
            'stages':plan['stages'],'count':len(plan['stages']),
            'instruction_source':plan.get('instruction_source'),
            'approval':signature(secret,plan),'notice':NOTICE,
            'fee':'Bu plan önizlemesi ve ilk ekip işi oluşturma işlemi yereldir; API kredisi harcamaz.'}


def approve(db, data, secret):
    if data.get('confirmed') is not True:
        raise ValueError('Meczup planını tüm oda adımlarıyla açıkça onayla.')
    plan = prepare(db,data)
    token = studio.field(data,'approval',64)
    if not hmac.compare_digest(signature(secret,plan),token):
        raise ValueError('Plan, oda erişimi veya görev metni değişti. Yeniden önizle ve onayla.')
    current = digest(plan)
    existing = db.execute('SELECT * FROM meczup_approved_plans WHERE request_id=?',
                          (plan['request_id'],)).fetchone()
    if existing:
        if not hmac.compare_digest(existing['digest'], current):
            raise ValueError('Bu plan isteği farklı içerikle tekrar kullanılamaz.')
        return {'id':existing['first_job'],'plan':existing['plan'],
                'replayed':True,'notice':NOTICE}

    # The old workflow system already owns manual delivery, independent review,
    # approval and creating the next room's job. Reuse it rather than bypass it.
    created = company_ops.create_workflow(db, {
        'work':plan['work'],'title':plan['title'],'stages':plan['stages']}, meczup=True)
    source = plan.get('instruction_source')
    if source:
        db.execute('INSERT INTO meczup_plan_sources VALUES (?,?,?)',
                   (created['plan'], source['version'], json.dumps(source['parts'], ensure_ascii=False)))
    company_ops.event(db,plan['work'],created['plan'],'Meczup planı onaylandı',
                      'Odalar kullanıcı tarafından seçildi; yalnız ilk iş açıldı.')
    db.execute('INSERT INTO meczup_approved_plans VALUES(?,?,?,?,?,?,?)',
               (plan['request_id'],current,plan['work'],created['plan'],
                created['id'],plan['goal'],studio.stamp()))
    return {'id':created['id'],'plan':created['plan'],'replayed':False,'notice':NOTICE}


def listing(db, data):
    work = studio.field(data,'work',32)
    studio.work_row(db,work)
    rows = studio.rows(db.execute(
        'SELECT * FROM meczup_approved_plans WHERE work=? ORDER BY created DESC LIMIT 40',
        (work,)))
    existing = {p['id']:p for p in company_ops.workflow_overview(db,work)}
    for row in rows:
        row.pop('digest',None)
        row['workflow'] = existing.get(row['plan'])
    return {'items':rows,'notice':NOTICE}
