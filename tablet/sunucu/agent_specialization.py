"""Approved Kurgu methods and scoped rules, using existing methods/memory rows.

No provider or permission dispatch lives here. Proposals are inert; approvals
append versions. Every use saves an immutable context alongside the usual task,
conversation or delivery record.
"""
import json
import hmac
import hashlib

import workspace_tools as studio

TOPICS = {'subtitles': 'Altyazı', 'opening': 'Açılış', 'delivery': 'Teslim', 'general': 'Çalışma biçimi'}
LEVELS = {'agent': 0, 'work': 1, 'task': 2}


def initialize(db):
    db.executescript('''
        CREATE TABLE IF NOT EXISTS agent_method_proposals (
            id TEXT PRIMARY KEY, work TEXT NOT NULL, room TEXT NOT NULL, agent TEXT NOT NULL,
            base_version INTEGER NOT NULL, content TEXT NOT NULL, state TEXT NOT NULL,
            approved_version INTEGER, created TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS agent_rule_bindings (
            memory TEXT PRIMARY KEY, scope TEXT NOT NULL, job TEXT NOT NULL, topic TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS agent_rule_proposals (
            id TEXT PRIMARY KEY, work TEXT NOT NULL, room TEXT NOT NULL, agent TEXT NOT NULL,
            scope TEXT NOT NULL, job TEXT NOT NULL, topic TEXT NOT NULL, previous TEXT,
            note TEXT NOT NULL, feedback TEXT NOT NULL, state TEXT NOT NULL,
            memory TEXT, created TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS agent_context_snapshots (
            kind TEXT NOT NULL, owner TEXT NOT NULL, agent TEXT NOT NULL, work TEXT NOT NULL,
            job TEXT NOT NULL, content TEXT NOT NULL, created TEXT NOT NULL,
            PRIMARY KEY(kind,owner,agent)
        );
        CREATE TABLE IF NOT EXISTS delivery_context_snapshots (
            job TEXT NOT NULL, version INTEGER NOT NULL, agent TEXT NOT NULL, content TEXT NOT NULL,
            PRIMARY KEY(job,version,agent)
        );
    ''')


def scope(db, data):
    work, room, agent = studio.scope(db, data)
    if room != 'Kurgu' or not agent:
        raise ValueError('Pilot için Görsel ve Kurgu odasından bir ajan seç.')
    return work, room, agent


def check_job(db, work, agent, job):
    if job:
        row = db.execute('SELECT * FROM company_jobs WHERE id=? AND work=? AND room=? AND agent=?',
                         (job, work, 'Kurgu', agent)).fetchone()
        if not row:
            raise ValueError('Bu eser ve ajana ait ekip görevini seç.')
    return job


def current_method(db, room, agent):
    row = db.execute("SELECT * FROM company_methods WHERE work='' AND room=? AND agent=? ORDER BY version DESC LIMIT 1",
                     (room, agent)).fetchone()
    return dict(row) if row else None


def rules(db, work, agent, job='', excluded=()):
    return [dict(row) for row in db.execute('''
        SELECT m.*,b.scope,b.job,b.topic FROM memory m JOIN agent_rule_bindings b ON b.memory=m.id
        WHERE m.room='Kurgu' AND m.agent=? AND
          (b.scope='agent' AND m.work='' OR b.scope='work' AND m.work=?
           OR b.scope='task' AND m.work=? AND b.job=? AND b.job!='')
          AND NOT EXISTS(SELECT 1 FROM memory next WHERE next.supersedes=m.id)
        ORDER BY m.created,m.id
    ''', (agent, work, work, job)) if row['id'] not in excluded]


def resolve(db, work, agent, job='', excluded=()):
    check_job(db, work, agent, job)
    candidates = rules(db, work, agent, job, excluded)
    by_topic = {}
    for item in candidates:
        by_topic.setdefault(item['topic'], []).append(item)
    effective, conflicts = [], []
    for topic, items in by_topic.items():
        ordered = sorted(items, key=lambda item: LEVELS[item['scope']], reverse=True)
        winner = ordered[0]
        effective.append(winner)
        if any(item['note'] != winner['note'] for item in ordered[1:]):
            conflicts.append({'topic': topic, 'selected': winner['id'], 'scope': winner['scope'],
                              'records': [{'id': item['id'], 'scope': item['scope'], 'note': item['note']} for item in ordered]})
    inputs = []
    if job:
        inherited = db.execute('''SELECT d.job,d.version,d.asset,d.digest,a.name FROM company_jobs child
            JOIN company_deliveries d ON d.job=child.parent AND d.version=child.parent_version
            JOIN assets a ON a.id=d.asset WHERE child.id=? AND a.work=?''', (job,work)).fetchone()
        if inherited: inputs.append(dict(inherited))
        import opportunity_campaigns
        campaign = opportunity_campaigns.job_context(db,job)
        if campaign:
            inputs.append({**campaign['snapshot']['audio'], 'start':campaign['snapshot']['start'], 'end':campaign['snapshot']['end']})
    if job:
        import delivery_lineage
        clip=delivery_lineage.job_clip(db,job)
        if clip:inputs.append({'source_clip':clip})
    return {'agent': agent, 'job': job, 'inputs': inputs, 'method': current_method(db, 'Kurgu', agent),
            'effective_rules': effective, 'conflicts': conflicts,
            'precedence': 'Görev talimatı / görev kuralı > eser tercihi > ajan varsayılanı. Tercihler yetki vermez.'}


def proposal(db, data):
    work, room, agent = scope(db, data)
    identity = studio.identifier()
    kind = data.get('kind')
    if kind == 'method':
        content = {key: studio.field(data, key, limit) for key, limit in (
            ('jobs', 600), ('inputs', 500), ('outputs', 500), ('ask_when', 500), ('checks', 700))}
        previous = current_method(db, room, agent)
        db.execute('INSERT INTO agent_method_proposals VALUES (?,?,?,?,?,?,?,NULL,?)',
                   (identity, work, room, agent, previous['version'] if previous else 0,
                    json.dumps(content, ensure_ascii=False), 'Onay bekliyor', studio.stamp()))
        return {'id': identity, 'kind': kind, 'current': previous, 'proposed': content}
    if (kind != 'rule' or not isinstance(data.get('scope'),str) or not isinstance(data.get('topic'),str)
            or data['scope'] not in LEVELS or data['topic'] not in TOPICS):
        raise ValueError('Kuralın kapsamını ve konusunu seç.')
    level, topic = data['scope'], data['topic']
    job = studio.field(data, 'job', 32, False)
    if level == 'task' and not job:
        raise ValueError('Bu görev kapsamı için açık ekip görevini seç.')
    check_job(db, work, agent, job)
    job = job if level == 'task' else ''
    previous = next((row for row in rules(db, work, agent, job)
                     if row['scope'] == level and row['topic'] == topic), None)
    note = studio.field(data, 'note', 1800)
    feedback = studio.field(data, 'feedback', 2500)
    db.execute('INSERT INTO agent_rule_proposals VALUES (?,?,?,?,?,?,?,?,?,?,?,NULL,?)',
               (identity, work, room, agent, level, job, topic, previous['id'] if previous else None,
                note, feedback, 'Onay bekliyor', studio.stamp()))
    return {'id': identity, 'kind': kind, 'current': previous, 'proposed': note, 'scope': level}


def approve(db, data):
    identity = studio.field(data, 'id', 32)
    if data.get('confirmed') is not True:
        raise ValueError('Değişikliği gördükten sonra onay kutusunu işaretle.')
    kind = data.get('kind')
    if kind not in ('method', 'rule'):
        raise ValueError('Onay türünü seç.')
    table = 'agent_method_proposals' if kind == 'method' else 'agent_rule_proposals'
    row = db.execute('SELECT * FROM ' + table + ' WHERE id=?', (identity,)).fetchone()
    if not row:
        raise ValueError('Değişiklik önerisi bulunamadı.')
    work, room, agent = scope(db, dict(row))
    if row['state'] == 'Onaylandı':
        return {'id': identity, 'version': row['approved_version']} if kind == 'method' else {'id': row['memory']}
    if kind == 'method':
        current = current_method(db, room, agent)
        if (current['version'] if current else 0) != row['base_version']:
            raise ValueError('İş tanımının güncel sürümü değişti; yeniden öneri hazırla.')
        content = json.loads(row['content'])
        note = '\n'.join(label + ': ' + content[key] for key, label in (
            ('jobs', 'İşler'), ('inputs', 'Girdiler'), ('outputs', 'Teslim'), ('ask_when', 'Karar beklenen durumlar')))
        version = row['base_version'] + 1
        db.execute('INSERT INTO company_methods VALUES (?,?,?,?,?,?,?)',
                   ('', room, agent, version, note, content['checks'], studio.stamp()))
        db.execute("UPDATE agent_method_proposals SET state='Onaylandı',approved_version=? WHERE id=?", (version, identity))
        return {'id': identity, 'version': version}
    current = next((item for item in rules(db, work, agent, row['job'])
                    if item['scope'] == row['scope'] and item['topic'] == row['topic']), None)
    if (current['id'] if current else None) != row['previous']:
        raise ValueError('Kuralın güncel metni değişti; yeni farkı görüp tekrar öner.')
    check_job(db, work, agent, row['job'])
    memory = studio.identifier()
    db.execute('INSERT INTO memory VALUES (?,?,?,?,?,?,?,?,?,?)',
               (memory, '' if row['scope'] == 'agent' else work, room, agent, 'Yöntem' if row['scope'] == 'agent' else 'Ajan notu',
                row['note'], row['previous'], None, '', studio.stamp()))
    db.execute('INSERT INTO agent_rule_bindings VALUES (?,?,?,?)', (memory, row['scope'], row['job'], row['topic']))
    db.execute("UPDATE agent_rule_proposals SET state='Onaylandı',memory=? WHERE id=?", (memory, identity))
    return {'id': memory}


def listing(db, data):
    work, room, agent = scope(db, data)
    job = studio.field(data, 'job', 32, False)
    context = resolve(db, work, agent, job)
    pending_methods = studio.rows(db.execute('SELECT * FROM agent_method_proposals WHERE room=? AND agent=? '
                                            "AND state='Onay bekliyor' ORDER BY created DESC LIMIT 20", (room, agent)))
    for row in pending_methods:
        row['proposed'] = json.loads(row.pop('content'))
        row['current'] = current_method(db, room, agent)
        row['stale'] = (row['current']['version'] if row['current'] else 0) != row['base_version']
    pending_rules = studio.rows(db.execute('SELECT * FROM agent_rule_proposals WHERE room=? AND agent=? '
        "AND (scope='agent' OR work=? AND (scope='work' OR job=?)) AND state='Onay bekliyor' ORDER BY created DESC LIMIT 20",
        (room, agent, work, job)))
    for row in pending_rules:
        previous = next((item for item in rules(db, work, agent, row['job'])
                         if item['scope'] == row['scope'] and item['topic'] == row['topic']), None)
        row['current'] = previous['note'] if previous else ''
        row['stale'] = (previous['id'] if previous else None) != row['previous']
    interview = db.execute("SELECT content FROM agent_method_proposals WHERE room=? AND agent=? AND state='Onaylandı' "
                           'ORDER BY approved_version DESC LIMIT 1', (room, agent)).fetchone()
    return {**context, 'interview': json.loads(interview[0]) if interview else {},
            'topics': TOPICS, 'method_proposals': pending_methods, 'rule_proposals': pending_rules,
            'rules': rules(db, work, agent, job)}


def record(db, kind, owner, work, job, agent, content):
    db.execute('INSERT INTO agent_context_snapshots VALUES (?,?,?,?,?,?,?)',
               (kind, owner, agent, work, job, json.dumps(content, ensure_ascii=False), studio.stamp()))


def snapshots(db, kind, owner):
    return [json.loads(row[0]) for row in db.execute(
        'SELECT content FROM agent_context_snapshots WHERE kind=? AND owner=? ORDER BY agent', (kind, owner))]


def task_bundle(db, data, roles, work, root):
    include = data.get('include_context', False)
    if type(include) is not bool:
        raise ValueError('Ajan bağlamı seçimini kontrol et.')
    chosen = data.get('skill_ids', [])
    if not isinstance(chosen, list):
        raise ValueError('Beceri seçimini kontrol et.')
    if chosen and (not work or not include):
        raise ValueError('Becerili görevde eser ve onaylanacak ajan bağlamını seç.')
    if not work or not include:
        return []
    personal = data.get('include_personal_context', False)
    if type(personal) is not bool:
        raise ValueError('Kişisel bağlam iznini kontrol et.')
    import company_ops
    import agent_skills
    skills_by_role = agent_skills.task_bundle(db, work, roles, chosen)
    results = []
    for role in roles:
        agent = 'Video Kurgucusu' if role == 'Kurgu' else 'Proje Yürütücüsü' if role == 'Tasarı' else role
        room = next((name for name, agents in studio.ROOMS.items() if agent in agents), '')
        # Previously only Kurgu had complete method snapshots. Preserve it.
        # Other agents may receive a task snapshot only when a skill is selected.
        if agent not in studio.ROOMS['Kurgu'] and role not in skills_by_role and not personal:
            continue
        if not room:
            raise ValueError('Seçilen ajan için oda bulunamadı.')
        chosen_for_role = skills_by_role.get(role, [])
        context = studio.chat_context(db, {'work': work, 'room': room, 'agent': agent,
            'message': studio.field(data, 'brief', 4000), 'job': studio.field(data, 'company_job', 32, False)
                if room == 'Kurgu' else '',
            'include_memory': True, 'include_history': False,
            'skill_ids': [item['id'] for item in chosen_for_role],
            'include_personal_context': personal}, root, company_ops.methods)
        spec = context[6]['specializations'].get(agent, {})
        results.append({'agent': agent, 'role': role, 'skills': chosen_for_role,
                        'personal_profile_version': context[6]['personal_profile_version'],
                        'method': spec.get('method'), 'effective_rules': spec.get('effective_rules', []),
                        'conflicts': spec.get('conflicts', []), 'job': spec.get('job',''),
                        'inputs': spec.get('inputs', []),
                        'references': context[5], 'files': context[6]['files'], 'methods': context[6]['methods'],
                        'prompt': context[-1]})
    return results


def signature(secret, data, roles, bundle):
    # The queue preview covers exactly the work text, target, provider model map,
    # reference versions and context that the worker will use.
    payload = {key: data.get(key) for key in ('title', 'brief', 'mode', 'work', 'route', 'room',
               'assigned_role', 'preferred_role', 'company_job', 'request_id', 'include_context', 'context_models', 'revision_of')}
    payload.update(roles=roles, bundle=bundle)
    return hmac.new(secret.encode(), json.dumps(payload, sort_keys=True, ensure_ascii=False).encode(), hashlib.sha256).hexdigest()


def bind_task(db, task, work, bundle, parent=None):
    if parent:
        for row in db.execute("SELECT * FROM agent_context_snapshots WHERE kind='task' AND owner=?", (parent,)).fetchall():
            record(db, 'task', task, row['work'], row['job'], row['agent'], json.loads(row['content']))
        return
    for item in bundle:
        job = db.execute('SELECT j.id FROM company_jobs j JOIN company_task_links l ON l.job=j.id '
                         'WHERE l.task=? AND j.agent=?', (task, item['agent'])).fetchone()
        record(db, 'task', task, work, job[0] if job else '', item['agent'], item)


def delivery_sources(db, job):
    return studio.rows(db.execute('SELECT kind,owner,agent,created FROM agent_context_snapshots '
        "WHERE job=? AND (kind='conversation' OR EXISTS(SELECT 1 FROM tasks WHERE id=owner AND result IS NOT NULL)) ORDER BY created DESC", (job,)))


def bind_delivery(db, job, version, data):
    kind = studio.field(data, 'context_kind', 16, False)
    owner = studio.field(data, 'context_owner', 32, False)
    if not kind and not owner:
        return  # A manual/external delivery has no asserted agent-method provenance.
    if kind not in ('task', 'conversation') or not owner:
        raise ValueError('Teslimin üretildiği ajan çalışmasını seç.')
    if kind == 'task' and not db.execute('SELECT 1 FROM tasks WHERE id=? AND result IS NOT NULL', (owner,)).fetchone():
        raise ValueError('Teslim bağlamı için sonuç üretmiş ajan çalışmasını seç.')
    found = db.execute('SELECT * FROM agent_context_snapshots WHERE kind=? AND owner=? AND job=?',
                       (kind, owner, job)).fetchall()
    if not found:
        raise ValueError('Bağlam kaydı bu ekip görevine ait değil.')
    for row in found:
        db.execute('INSERT INTO delivery_context_snapshots VALUES (?,?,?,?)',
                   (job, version, row['agent'], row['content']))


def delivery_context(db, job, version):
    return [json.loads(row[0]) for row in db.execute(
        'SELECT content FROM delivery_context_snapshots WHERE job=? AND version=? ORDER BY agent', (job, version))]
