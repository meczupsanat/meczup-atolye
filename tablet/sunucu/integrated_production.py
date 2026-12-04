"""Bind an approved Meczup plan to the production ledger without a second workflow."""
import hmac
import hashlib
import json
import re

import autonomous_dispatch_queue
import autonomous_draft_reviews
import autonomous_drafts
import autonomous_goals
import autonomous_model_bridge
import autonomous_steps
import autonomous_work_leases
import company_ops
import delivery_review
import model_usage
import project_center
import workspace_tools as studio


def initialize(db):
    db.execute("""CREATE TABLE IF NOT EXISTS autonomous_plan_bindings (
        plan TEXT PRIMARY KEY, goal TEXT NOT NULL UNIQUE
    )""")


def binding(db, goal):
    row = db.execute('SELECT plan FROM autonomous_plan_bindings WHERE goal=?', (goal,)).fetchone()
    return row[0] if row else None


def attach(db, work, data, root):
    plan = studio.field(data, 'plan', 32)
    if data.get('confirm') is not True:
        raise ValueError('Onaylı planı hedef takibine ayrıca bağla.')
    row = db.execute(
        'SELECT a.goal,p.stages FROM meczup_approved_plans a '
        'JOIN company_workflows p ON p.id=a.plan AND p.work=a.work WHERE a.plan=? AND a.work=?',
        (plan, work)).fetchone()
    if not row:
        raise ValueError('Bu eserin onaylı Meczup planını seç.')
    existing = db.execute('SELECT goal FROM autonomous_plan_bindings WHERE plan=?', (plan,)).fetchone()
    if existing:
        return autonomous_goals.get(db, existing[0])
    stages = json.loads(row['stages'])
    checks = ['%d. %s' % (i + 1, stage['review_criteria'][:490]) for i, stage in enumerate(stages)]
    goal = studio.identifier()
    autonomous_goals.create(db, request_id=goal, work=work, goal=row['goal'],
                            acceptance=checks, duration_seconds=data.get('duration_seconds'),
                            permissions=['local_draft'])
    autonomous_steps.plan(db, goal, stages)
    db.execute('INSERT INTO autonomous_plan_bindings VALUES (?,?)', (plan, goal))
    autonomous_goals.transition(db, goal, 'start')
    sync(db, goal, root)
    return autonomous_goals.get(db, goal)


def verify_delivery(db, job, root):
    row = company_ops.latest_delivery(db, job)
    if not row:
        raise ValueError('Kayıtlı teslim bulunamadı.')
    delivery_review.require_pass(db, job, row['version'])
    project_center.verify_bundle(db, root, job, row['version'])
    if row['asset'] and company_ops.file_digest(root / row['asset']) != row['digest']:
        raise ValueError('Onaylı teslim dosyasının özeti değişti.')
    return row


def sync(db, goal, root):
    """Consume existing approved receipts. Only company_ops opens the next job."""
    plan = binding(db, goal)
    if not plan:
        raise ValueError('Bu hedef bir Meczup planına bağlı değil.')
    while True:
        next_step = autonomous_steps.next_action(db, goal)
        kind = next_step['kind']
        if kind == 'assign_existing_job':
            row = db.execute('SELECT job FROM company_job_steps WHERE plan=? AND step=?',
                             (plan, next_step['position'])).fetchone()
            if not row:
                break
            autonomous_steps.link_job(db, goal, next_step['position'], row[0])
        elif kind == 'verify_approved_delivery':
            row = verify_delivery(db, next_step['job'], root)
            evidence = 'Bağımsız denetimden geçen teslim v' + str(row['version'])
            if row['asset']:
                evidence += ' · dosya ' + row['asset'] + ' · SHA-256 ' + row['digest']
            autonomous_steps.complete(db, goal, next_step['position'], [evidence])
        else:
            break
    return autonomous_steps.report(db, goal)


def save_local_draft(db, goal, data):
    position = data.get('position')
    handoff = autonomous_steps.next_action(db, goal)
    if type(position) is not int or handoff.get('position') != position:
        raise ValueError('Hedefin sıradaki bağlı adımını seç.')
    job = handoff.get('job')
    row = db.execute('SELECT state,work,room,agent FROM company_jobs WHERE id=?', (job,)).fetchone()
    if not row or row[0] != 'Açık':
        raise ValueError('Taslak için açık görev gerekli.')
    studio.scope(db, dict(row))
    holder = 'yerel-' + studio.identifier()
    lease = autonomous_work_leases.claim(db, goal, position, holder)
    try:
        return autonomous_drafts.save(db, goal, position, holder, lease['token'],
                                      studio.field(data, 'content', 65536))
    finally:
        autonomous_work_leases.release(db, goal, position, holder, lease['token'])


def model_preview(db, data, model, secret):
    goal = studio.field(data, 'id', 128)
    work = studio.field(data, 'work', 32)
    request = studio.field(data, 'request_id', 32)
    position = data.get('position')
    if (not re.fullmatch('[a-f0-9]{32}', request) or type(position) is not int
            or autonomous_goals.get(db, goal)['work'] != work):
        raise ValueError('Hedefi ve tekil istek kimliğini kontrol et.')
    if not autonomous_goals.may_execute(db, goal, 'local_draft'):
        raise ValueError('Hedef taslak üretimine açık değil.')
    cap = model_usage.budget(db, work)
    if not cap:
        raise ValueError('Bu eser için pozitif Gemini USD bütçesi belirle.')
    if not model_usage.is_priced(model):
        raise ValueError('Tarifesi kayıtlı bir Gemini modeli seç.')
    candidate = next((row for row in autonomous_dispatch_queue.candidates(db, goal=goal)
                      if row['position'] == position), None)
    if not candidate:
        raise ValueError('Onaya uygun açık hedef adımı yok.')
    studio.scope(db, {**candidate, 'work':work})
    row = db.execute('SELECT state FROM company_jobs WHERE id=?', (candidate['job'],)).fetchone()
    if row[0] != 'Açık':
        raise ValueError('Yalnız açık görev için Gemini taslağı üretilebilir.')
    previous = autonomous_draft_reviews.latest(db, goal, position)
    feedback = previous.get('findings') if not previous.get('passed') else None
    prompt = autonomous_model_bridge.prompt(db, candidate, feedback=feedback)
    payload = {'goal': goal, 'work': work, 'job': candidate['job'], 'position': position,
               'prompt': prompt, 'model': model, 'request_id': request, 'deadline': candidate['deadline'],
               'budget_micros': cap, 'previous': previous, 'min_chars': data.get('min_chars', 40),
               'required_phrases': data.get('required_phrases', [])}
    approval = hmac.new(secret.encode(), json.dumps(payload, sort_keys=True).encode(), hashlib.sha256).hexdigest()
    return {**payload, 'approval': approval,
            'cost': 'Kesin tutar bilinmiyor. Eserin kayıtlı USD sınırı ve Gemini rezervasyonu uygulanır.',
            'scope': 'Gösterilen hedef, görev, ilgili izinli hafıza, onaylı ilkeler, beceriler ve önceki teslim özeti paylaşılır. Ekli medya ve ham sohbet geçmişi gönderilmez.'}
