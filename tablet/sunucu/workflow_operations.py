"""Persist individual team-job operations without rewriting deliveries or approvals.

Local demo execution never contacts a provider. External tools are tracked manually,
as with the existing Flow workflow; starting them waits for a recorded result.
"""
import hashlib
import hmac
import json

import production
import workspace_tools as studio


EDITABLE = ('Açık', 'Düzeltme istendi')
INTERRUPTED = 'Sunucu işlem sırasında kapandı. Sonucu kontrol edip yalnız bu işlemi yeniden dene.'


def initialize(db):
    db.executescript("""
        CREATE TABLE IF NOT EXISTS workflow_operations (
            id TEXT PRIMARY KEY, job TEXT NOT NULL, position INTEGER NOT NULL,
            name TEXT NOT NULL, mode TEXT NOT NULL, tool TEXT NOT NULL,
            paid INTEGER NOT NULL, estimate INTEGER, currency TEXT NOT NULL,
            config TEXT NOT NULL, state TEXT NOT NULL, attempt INTEGER NOT NULL DEFAULT 0,
            error TEXT NOT NULL DEFAULT '', output TEXT NOT NULL DEFAULT '', asset TEXT,
            created TEXT NOT NULL, UNIQUE(job,position)
        );
        CREATE TABLE IF NOT EXISTS workflow_operation_attempts (
            operation TEXT NOT NULL, attempt INTEGER NOT NULL, state TEXT NOT NULL,
            tool TEXT NOT NULL, estimate INTEGER, currency TEXT NOT NULL,
            approved TEXT, started TEXT NOT NULL, finished TEXT,
            error TEXT NOT NULL DEFAULT '', output TEXT NOT NULL DEFAULT '', asset TEXT,
            PRIMARY KEY(operation,attempt)
        );
    """)
    # Only a local runner can be interrupted by this server. A manual external
    # operation remains waiting: restarting the server must not run it again.
    interrupted = db.execute("SELECT id,attempt FROM workflow_operations WHERE state='Çalışıyor'").fetchall()
    for row in interrupted:
        db.execute("UPDATE workflow_operations SET state='Hata',error=? WHERE id=?", (INTERRUPTED, row['id']))
        db.execute("""UPDATE workflow_operation_attempts SET state='Hata',error=?,finished=?
                      WHERE operation=? AND attempt=?""", (INTERRUPTED, studio.stamp(), row['id'], row['attempt']))


def job_scope(db, identity):
    job = db.execute('SELECT * FROM company_jobs WHERE id=?', (identity,)).fetchone()
    if not job:
        raise ValueError('Ekip görevi bulunamadı.')
    studio.scope(db, dict(job))
    if job['state'] not in EDITABLE:
        raise ValueError('İşlem için açık veya düzeltme istenen ekip görevini seç.')
    return job


def create(db, data):
    job = job_scope(db, studio.field(data, 'job', 32))
    name = studio.field(data, 'name', 120)
    mode = data.get('mode')
    if mode not in ('demo', 'manual', 'mcp') or type(data.get('paid')) is not bool:
        raise ValueError('Çalışma biçimini ve ücret durumunu seç.')
    paid = data['paid']
    tool = studio.field(data, 'tool', 120) if mode == 'manual' else 'Yerel deneme'
    mcp = None
    if mode == 'mcp':  # D14(e): bağlı MCP aracı — onaydan sonra Atölye kendisi çalıştırır, sonucu kendisi kaydeder
        mcp = _mcp_target(db, job, data)
        tool = f"MCP · {mcp['server_name']} / {mcp['tool']}"[:120]
    raw_estimate = data.get('estimate', '')
    if paid and not isinstance(raw_estimate, str):
        raise ValueError('Tahmini maliyeti metin olarak gir veya bilinmiyorsa boş bırak.')
    estimate = production.credits(raw_estimate) if paid and raw_estimate else None
    currency = studio.field(data, 'currency', 40) if paid else ''
    if not paid:
        estimate = 0
    config = {}
    if mode == 'demo':
        config = {'name': studio.field(data, 'demo_name', 100),
                  'content': studio.field(data, 'demo_content', 6000)}
        if config['name'] in ('.', '..') or any(ord(c) < 32 or c in '/\\' for c in config['name']):
            raise ValueError('Deneme dosyasının adını kontrol et.')
    if mcp:
        config = mcp
    count = db.execute('SELECT COUNT(*) FROM workflow_operations WHERE job=?', (job['id'],)).fetchone()[0]
    if count >= 30:
        raise ValueError('Bir ekip görevinde en fazla 30 işlem kaydet.')
    identity = studio.identifier()
    db.execute("""INSERT INTO workflow_operations
                  (id,job,position,name,mode,tool,paid,estimate,currency,config,state,created)
                  VALUES (?,?,?,?,?,?,?,?,?,?,'Bekliyor',?)""",
               (identity, job['id'], count, name, mode, tool, paid, estimate, currency,
                json.dumps(config, ensure_ascii=False), studio.stamp()))
    return {'id': identity}


def _mcp_target(db, job, data):
    import mcp_tools
    server = db.execute('SELECT * FROM mcp_tool_servers WHERE id=? AND enabled=1', (data.get('server'),)).fetchone()
    if not server:
        raise ValueError('Bağlı ve etkin MCP sunucusunu seç.')
    tool = next((t for t in json.loads(server['tools']) if t['name'] == data.get('mcp_tool')), None)
    if not tool:
        raise ValueError('Bu MCP sunucusunda kayıtlı aracı seç.')
    mode = tool.get('_mode') or ('read_only' if (tool.get('annotations') or {}).get('readOnlyHint') is True else 'production')
    if mode == 'production' and not server['allow_production']:
        raise ValueError('Bu MCP sunucusunda üretim araçları etkin değil.')
    args = data.get('arguments', {})
    if not isinstance(args, dict):
        raise ValueError('MCP aracının alanları nesne olmalı.')
    mcp_tools.validate(tool['inputSchema'], args)
    return {'server': server['id'], 'server_name': server['name'], 'tool': tool['name'], 'arguments': args,
            'room': server['room'] or job['room'], 'agent': server['agent'] or job['agent']}


def mcp_candidates(db, tool_text):
    """D14(e): elle yazılan araç adı bağlı bir MCP aracına uyuyorsa öneri (ör. "Higgsfield" → higgsfield/generate)."""
    text = str(tool_text or '').casefold().strip()
    if len(text) < 3 or not db.execute("SELECT 1 FROM sqlite_master WHERE name='mcp_tool_servers'").fetchone():
        return []
    found = []
    for row in db.execute('SELECT id,name,tools FROM mcp_tool_servers WHERE enabled=1'):
        for tool in json.loads(row['tools'] or '[]'):
            hay = (row['name'] + ' ' + tool['name']).casefold()
            if any(word in hay for word in text.split() if len(word) >= 3):
                found.append({'server': row['id'], 'server_name': row['name'], 'tool': tool['name']})
    return found[:5]


def selection(db, data):
    operation = db.execute('SELECT * FROM workflow_operations WHERE id=?',
                           (studio.field(data, 'id', 32),)).fetchone()
    if not operation:
        raise ValueError('İşlem bulunamadı.')
    job = job_scope(db, operation['job'])
    if type(data.get('attempt')) is not int or data['attempt'] != operation['attempt']:
        raise ValueError('İşlem denemesi değişti. Kartı yeniden aç.')
    return job, operation


def runnable(db, operation):
    if operation['state'] not in ('Bekliyor', 'Hata'):
        raise ValueError('Yalnız bekleyen veya başarısız işlemi çalıştırabilirsin.')
    if db.execute("""SELECT 1 FROM workflow_operations
                     WHERE job=? AND position<? AND state!='Tamamlandı'""",
                  (operation['job'], operation['position'])).fetchone():
        raise ValueError('Önce önceki işlemi tamamla.')


def approval_signature(operation, secret):
    # An approval is valid for one exact operation, attempt, tool and cost.
    payload = [operation[key] for key in
               ('id', 'attempt', 'state', 'tool', 'paid', 'estimate', 'currency', 'config')]
    return hmac.new(secret.encode(), json.dumps(payload, ensure_ascii=False).encode(), hashlib.sha256).hexdigest()


def preview(db, data, secret):
    _, operation = selection(db, data)
    runnable(db, operation)
    return {'id': operation['id'], 'attempt': operation['attempt'], 'name': operation['name'],
            'tool': operation['tool'], 'paid': bool(operation['paid']),
            'estimate': operation['estimate'], 'currency': operation['currency'],
            'mode': operation['mode'], 'approval': approval_signature(operation, secret)}


def claim(db, data, secret):
    _, operation = selection(db, data)
    runnable(db, operation)
    if operation['paid']:
        approval = studio.field(data, 'approval', 64, False)
        if data.get('confirmed') is not True or not hmac.compare_digest(approval, approval_signature(operation, secret)):
            raise ValueError('Aracı ve tahmini maliyeti önizleyip bu denemeyi onayla.')
    attempt = operation['attempt'] + 1
    state = 'Çalışıyor' if operation['mode'] == 'demo' else 'Sonuç bekleniyor'
    started = studio.stamp()
    db.execute("UPDATE workflow_operations SET state=?,attempt=?,error='' WHERE id=?",
               (state, attempt, operation['id']))
    db.execute("""INSERT INTO workflow_operation_attempts
                  (operation,attempt,state,tool,estimate,currency,approved,started)
                  VALUES (?,?,?,?,?,?,?,?)""",
               (operation['id'], attempt, state, operation['tool'], operation['estimate'],
                operation['currency'], started if operation['paid'] else None, started))
    return {**dict(operation), 'attempt': attempt, 'state': state}


def finish(db, operation, output, asset=None):
    db.execute("""UPDATE workflow_operations SET state='Tamamlandı',output=?,asset=?,error=''
                  WHERE id=? AND attempt=?""", (output, asset, operation['id'], operation['attempt']))
    db.execute("""UPDATE workflow_operation_attempts
                  SET state='Tamamlandı',output=?,asset=?,finished=? WHERE operation=? AND attempt=?""",
               (output, asset, studio.stamp(), operation['id'], operation['attempt']))


def fail(db, operation, reason):
    # Retain any earlier output. Only this attempt's status and error change.
    db.execute("UPDATE workflow_operations SET state='Hata',error=? WHERE id=? AND attempt=?",
               (reason, operation['id'], operation['attempt']))
    db.execute("""UPDATE workflow_operation_attempts SET state='Hata',error=?,finished=?
                  WHERE operation=? AND attempt=?""",
               (reason, studio.stamp(), operation['id'], operation['attempt']))


def record(db, data, root):
    job, operation = selection(db, data)
    if operation['mode'] != 'manual' or operation['state'] != 'Sonuç bekleniyor':
        raise ValueError('Sonuç bekleyen bir dış araç işlemini seç.')
    if data.get('action') == 'fail':
        fail(db, operation, studio.field(data, 'error', 2000))
    elif data.get('action') == 'complete':
        output = studio.field(data, 'output', 3000)
        asset = studio.field(data, 'asset', 32, False)
        if asset:
            row = db.execute('SELECT id FROM assets WHERE id=? AND work=? AND url IS NULL',
                             (asset, job['work'])).fetchone()
            if not row or not (root / asset).is_file():
                raise ValueError('Bu esere ait yerel çıktı dosyasını seç.')
        finish(db, operation, output, asset or None)
    else:
        raise ValueError('İşlem sonucunu veya hata nedenini kaydet.')
    return {'id': operation['id']}


def execute_demo(operation):
    """Return an explicitly labelled local fixture, never a real provider result."""
    config = json.loads(operation['config'])
    return config['name'], config['content'].encode('utf-8')


def run(database, data, secret, root):
    # Commit the single-operation claim before execution. Concurrent clicks,
    # stale approvals and retried HTTP requests cannot start it twice.
    with database() as db:
        db.execute('BEGIN IMMEDIATE')
        operation = claim(db, data, secret)
    if operation['mode'] == 'manual':
        return {'id': operation['id'], 'state': operation['state']}
    if operation['mode'] == 'mcp':
        return _run_mcp(database, operation, root)
    identity = None
    target = None
    try:
        name, content = execute_demo(operation)
        identity = studio.identifier()
        root.mkdir(parents=True, exist_ok=True)
        target = root / identity
        with target.open('xb') as handle:
            handle.write(content)
        with database() as db:
            db.execute('BEGIN IMMEDIATE')
            job = db.execute('SELECT work FROM company_jobs WHERE id=?', (operation['job'],)).fetchone()
            db.execute('INSERT INTO assets VALUES (?,?,?,?,?,?)',
                       (identity, job['work'], name, len(content), None, studio.stamp()))
            finish(db, operation, 'Yerel deneme çıktısı · ' + name, identity)
    except Exception as exc:
        if target:
            target.unlink(missing_ok=True)
        reason = str(exc).strip()[:2000] or 'İşlem hata verdi; araç bir hata açıklaması döndürmedi.'
        with database() as db:
            fail(db, operation, reason)
        return {'id': operation['id'], 'state': 'Hata', 'error': reason}
    return {'id': operation['id'], 'state': 'Tamamlandı', 'asset': identity}


def _run_mcp(database, operation, root, requester=None):
    """Onaylı işlem: MCP çağrısı veritabanı işlemi dışında; dönen medya esere, makbuz JSON'u dosyaya; tek deneme
    (otomatik ücretli tekrar yok, S2)."""
    import mcp_tools
    import project_center
    config = json.loads(operation['config'])
    try:
        with database() as db:
            server = db.execute('SELECT * FROM mcp_tool_servers WHERE id=? AND enabled=1', (config['server'],)).fetchone()
            if not server:
                raise ValueError('MCP sunucusu artık bağlı değil; yeniden bağla.')
            tool = next((t for t in json.loads(server['tools']) if t['name'] == config['tool']), None)
            if not tool:
                raise ValueError('MCP aracı artık listede yok; araç listesini yenile.')
            work = db.execute('SELECT work FROM company_jobs WHERE id=?', (operation['job'],)).fetchone()['work']
        headers = mcp_tools.validate(tool['inputSchema'], config['arguments'])
        result = mcp_tools.authorized(config['server'], server['endpoint'], 'tools/call',
                                      {'name': tool['name'], 'arguments': config['arguments'], '_headers': headers},
                                      requester)
        if result.get('isError'):
            raise ValueError('MCP aracı hata bildirdi; otomatik tekrar yok.')
        value = {'work': work, 'server': config['server'], 'tool': tool, 'room': config['room'], 'agent': config['agent']}
        with database() as db:
            db.execute('BEGIN IMMEDIATE')
            media = mcp_tools._import_returned_media(db, root, value, result)
            texts = ' '.join(str(p.get('text', '')) for p in (result.get('content') or []) if isinstance(p, dict))
            receipt = project_center.save_file(db, root, work, 'mcp-islem-sonucu.json', json.dumps(
                {'operation': operation['id'], 'tool': tool['name'], 'server': config['server'],
                 'text': texts[:20000], 'imported_media': media, 'trusted': False}, ensure_ascii=False, indent=2).encode(),
                room=config['room'], agent=config['agent'])
            main = (media[0] if media else receipt)['asset']
            finish(db, operation, (f'MCP · {tool["name"]} · ' + (f'{len(media)} dosya' if media else texts[:200]))[:3000], main)
    except Exception as exc:
        reason = str(exc).strip()[:2000] or 'MCP işlemi hata verdi.'
        with database() as db:
            fail(db, operation, reason)
        return {'id': operation['id'], 'state': 'Hata', 'error': reason}
    return {'id': operation['id'], 'state': 'Tamamlandı', 'asset': main}


def listing(db, job):
    operations = studio.rows(db.execute("""
        SELECT o.*, a.name AS asset_name FROM workflow_operations o
        LEFT JOIN assets a ON a.id=o.asset WHERE o.job=? ORDER BY o.position
    """, (job['id'],)))
    source = db.execute("""
        SELECT d.note AS output,d.asset,a.name AS asset_name,j.title AS name
        FROM company_deliveries d JOIN company_jobs j ON j.id=d.job
        LEFT JOIN assets a ON a.id=d.asset WHERE d.job=? AND d.version=?
    """, (job['parent'], job['parent_version'])).fetchone() if job['parent'] else None
    last = dict(source) if source else None
    ready = True
    for operation in operations:
        operation.pop('config')
        operation['paid'] = bool(operation['paid'])
        operation['last_success'] = last
        operation['can_run'] = ready and job['state'] in EDITABLE and operation['state'] in ('Bekliyor', 'Hata')
        operation['attempts'] = studio.rows(db.execute(
            'SELECT * FROM workflow_operation_attempts WHERE operation=? ORDER BY attempt', (operation['id'],)))
        if operation['output']:
            last = {key: operation[key] for key in ('name', 'output', 'asset', 'asset_name')}
        ready = ready and operation['state'] == 'Tamamlandı'
    return operations


def require_complete(db, job):
    if db.execute("SELECT 1 FROM workflow_operations WHERE job=? AND state!='Tamamlandı'", (job,)).fetchone():
        raise ValueError('Teslimden önce bekleyen veya hatalı işlemi tamamla. Önceki çıktılar korunuyor.')
