"""S14 — Rues orkestra döngüsü ana akışta.

Önceden yalnız "Orkestra" panelinden elle açılan dört araç her işin yaşam
döngüsüne kendiliğinden bağlanır (hepsi yerel, 0 token):

* ``recommend_for_prompt`` + risk sezgisi → iş/aşama açılırken **orkestra planı**
  (önerilen kademe, risk R1–R3, ortam E1/E2).
* ``verification_cell`` (E×R matrisi) → her teslimde **doğrulama hücresi**;
  bağımsız JSON denetçinin kademesi ve tur sınırı buradan gelir.
* ``brief_report`` → sahibe giden her durakta (son onay paketi, duran iş)
  **5 satırlık rapor**.
* ``handoff_brief`` → zincir son onaya geldiğinde, onaylandığında ya da
  durduğunda eserin **DEVİR özeti** kendiliğinden yenilenir.

Hiçbiri iş durdurmaz, para harcamaz ya da yayın yapmaz; yalnız kayıt düşer ve
mevcut denetçiye doğru ortam/risk bilgisini verir. Orkestra paneli bu kayıtları
incelemek için kalır.
"""
import json

import orchestra_ops
import workspace_tools as studio

RISK_RANK = {'R1': 1, 'R2': 2, 'R3': 3}
# S2 "her zaman onay" sınıflarından iç üretimde gerçekten risk taşıyanlar
# (para, sır, yetki, veri kaybı, hukuki/kamusal hassasiyet). "Gerçek kişi" ve
# "takipçiye söz" yalnız kamuya açık metinde anlamlı; iç taslakta gürültü üretir.
R3_KEYS = ('para', 'muhurlu_kitap', 'telif', 'aci_gundem', 'siyasi_dini', 'hesap')
TIER_LABELS = {'cheap': 'ucuz', 'standard': 'orta', 'strong': 'güçlü'}
KINDS = ('plan', 'verify', 'brief', 'blocked', 'handoff')


def initialize(db):
    db.executescript("""
        CREATE TABLE IF NOT EXISTS orchestra_lifecycle(
            subject_kind TEXT NOT NULL,
            subject TEXT NOT NULL,
            kind TEXT NOT NULL,
            version INTEGER NOT NULL,
            work TEXT NOT NULL,
            payload TEXT NOT NULL,
            created TEXT NOT NULL,
            PRIMARY KEY(subject_kind, subject, kind, version));
        CREATE INDEX IF NOT EXISTS orchestra_lifecycle_work ON orchestra_lifecycle(work, created);
    """)


def _ready(db):
    return bool(db.execute("SELECT 1 FROM sqlite_master WHERE name='orchestra_lifecycle'").fetchone())


def _save(db, subject_kind, subject, kind, version, work, payload):
    if not _ready(db):
        return payload
    db.execute('INSERT OR REPLACE INTO orchestra_lifecycle VALUES(?,?,?,?,?,?,?)',
               (subject_kind, str(subject), kind, int(version or 0), work or '',
                json.dumps(payload, ensure_ascii=False), studio.stamp()))
    return payload


def records(db, *, work='', subject_kind='', subject='', kind='', limit=40):
    if not _ready(db):
        return []
    sql, params = 'SELECT * FROM orchestra_lifecycle WHERE 1=1', []
    for column, value in (('work', work), ('subject_kind', subject_kind), ('subject', subject), ('kind', kind)):
        if value:
            sql += f' AND {column}=?'
            params.append(value)
    sql += ' ORDER BY created DESC, version DESC LIMIT ?'
    params.append(int(limit))
    out = []
    for row in db.execute(sql, params):
        item = dict(row)
        item['payload'] = json.loads(item['payload'])
        out.append(item)
    return out


def latest(db, subject_kind, subject, kind):
    found = records(db, subject_kind=subject_kind, subject=subject, kind=kind, limit=1)
    return found[0]['payload'] if found else None


# ---------------------------------------------------------------- risk (0 token)

def assess_risk(db, text, *, work='', tier=''):
    """R3: para/sır/yetki/telif/acı gündem/siyasi-dinî/mühürlü kitap · R1: mekanik iş · R2: diğer."""
    import trust_system
    reasons = []
    folded = trust_system._folded(str(text or ''))
    for key in R3_KEYS:
        for pattern in trust_system.TEXT_RULES.get(key, ()):
            match = pattern.search(folded)
            if match:
                reasons.append({'key': key, 'label': trust_system.ALWAYS_LABELS.get(key, key),
                                'detail': match.group(0).strip()[:60]})
                break
    if work and not any(r['key'] == 'muhurlu_kitap' for r in reasons):
        try:
            import autonomy_policy
            if autonomy_policy.work_permission(db, work).get('sealed_book_shield'):
                reasons.append({'key': 'muhurlu_kitap', 'label': trust_system.ALWAYS_LABELS['muhurlu_kitap'],
                                'detail': 'eser'})
        except Exception:
            pass
    recommendation = orchestra_ops.recommend_for_prompt(None, text)
    if reasons:
        risk = 'R3'
    elif tier == 'cheap' or recommendation['tier'] == 'cheap':
        risk = 'R1'
    else:
        risk = 'R2'
    return {'risk': risk, 'reasons': reasons, 'recommended_tier': recommendation['tier'],
            'recommendation_reason': recommendation['reason']}


def _higher(a, b):
    return a if RISK_RANK.get(a, 2) >= RISK_RANK.get(b, 2) else b


def cell_line(environment, risk, cell, reasons=()):
    why = ' (' + ', '.join(r['label'] for r in reasons[:2]) + ')' if reasons else ''
    if cell['reviewer_required']:
        reviewer = (TIER_LABELS.get(cell['reviewer_tier'], cell['reviewer_tier'])
                    + ' kademe bağımsız denetçi · en çok ' + str(cell['max_review_rounds']) + ' tur')
    else:
        reviewer = 'Meczup farka bakar'
    extra = ' · canlıya/yayına sahip onayıyla' if cell['owner_publish_approval'] else ''
    return f'{environment}×{risk}{why}: {reviewer}{extra}'


# ---------------------------------------------------------------- plan (iş açılırken)

def stage_plan(db, *, work, stage, goal_text, index, total):
    """Orchestra plan for one chain stage: risk, environment, matrix cell, recommended tier."""
    text = '\n'.join(t for t in (stage.get('focus'), stage.get('title'), goal_text) if t)
    risk = assess_risk(db, text, work=work, tier=stage.get('model_tier') or '')
    environment = 'E2' if index + 1 >= total else 'E1'
    cell = orchestra_ops.verification_cell(environment, risk['risk'])
    return {
        'risk': risk['risk'], 'environment': environment,
        'reasons': [r['label'] for r in risk['reasons']],
        'recommended_tier': risk['recommended_tier'],
        'reviewer_tier': cell['reviewer_tier'], 'max_review_rounds': cell['max_review_rounds'],
        'owner_publish_approval': cell['owner_publish_approval'],
        'line': cell_line(environment, risk['risk'], cell, risk['reasons']),
        'tokens': 0,
    }


def record_chain_plan(db, *, run, work, stages):
    payload = {'stages': [{'position': i, 'room': s['room'], 'agent': s['agent'], **(s.get('orchestra') or {})}
                          for i, s in enumerate(stages)]}
    _save(db, 'run', run, 'plan', 0, work, payload)
    return payload


def plan_line(stages, room_names):
    parts = []
    for i, s in enumerate(stages):
        o = s.get('orchestra') or {}
        label = room_names.get(s['room'], s['room'])
        reason = ' · ' + ', '.join(o['reasons'][:1]) if o.get('reasons') else ''
        parts.append(f"{i + 1}. {label} {o.get('environment', 'E1')}×{o.get('risk', 'R2')}{reason}")
    return 'Orkestra planı (0 token): ' + ' | '.join(parts)


def plan_job(db, job_id):
    """Plan for a single room job (outside a chain) — recorded once at creation."""
    if not _ready(db):
        return None
    job = db.execute('SELECT * FROM company_jobs WHERE id=?', (job_id,)).fetchone()
    if not job:
        return None
    risk = assess_risk(db, f"{job['title']}\n{job['brief']}", work=job['work'])
    environment = 'E2'  # tek başına oda işi doğrudan sahibe teslim edilir
    cell = orchestra_ops.verification_cell(environment, risk['risk'])
    payload = {'risk': risk['risk'], 'environment': environment,
               'reasons': [r['label'] for r in risk['reasons']],
               'recommended_tier': risk['recommended_tier'],
               'recommendation_reason': risk['recommendation_reason'],
               'line': cell_line(environment, risk['risk'], cell, risk['reasons']), 'tokens': 0}
    return _save(db, 'job', job_id, 'plan', 0, job['work'], payload)


# ---------------------------------------------------------------- doğrulama (her teslimde)

def verify(db, *, work, job_id, version, plan=None, text='', final=True):
    """E×R cell for a delivered version; the independent reviewer follows it."""
    plan = plan or latest(db, 'job', job_id, 'plan') or {}
    assessed = assess_risk(db, text, work=work) if text else {'risk': 'R1', 'reasons': []}
    risk = _higher(plan.get('risk') or 'R2', assessed['risk'])
    reasons = list(plan.get('reasons') or [])
    for r in assessed['reasons']:
        if r['label'] not in reasons:
            reasons.append(r['label'])
    environment = 'E2' if final else 'E1'
    cell = orchestra_ops.verification_cell(environment, risk)
    payload = {'environment': environment, 'risk': risk, 'reasons': reasons, **cell,
               'line': cell_line(environment, risk, cell, [{'label': r} for r in reasons]), 'tokens': 0}
    return _save(db, 'job', job_id, 'verify', version, work, payload)


def review_standalone_delivery(db, root, job, version, note=''):
    """Independent JSON reviewer for a room job that is not part of a Meczup chain.

    Chain stages are reviewed by ``atelier_hierarchy.auto_supervise_stage``; this
    covers the other jobs so every delivery gets the same 0-token check.
    """
    if not _ready(db):
        return None
    if db.execute("SELECT 1 FROM sqlite_master WHERE name='autonomous_goal_steps'").fetchone() and \
            db.execute('SELECT 1 FROM autonomous_goal_steps WHERE job=?', (job['id'],)).fetchone():
        return None
    if db.execute('SELECT 1 FROM orchestra_reviews WHERE job=? AND version=?', (job['id'], version)).fetchone():
        return None
    import atelier_hierarchy
    text = str(note or '')
    current = db.execute('SELECT asset FROM company_deliveries WHERE job=? AND version=?',
                         (job['id'], version)).fetchone()
    if current and current['asset'] and root is not None:
        path = root / current['asset']
        try:
            if path.is_file() and path.stat().st_size <= 128000:
                text += '\n' + path.read_text(encoding='utf-8', errors='ignore')
        except OSError:
            pass
    cell = verify(db, work=job['work'], job_id=job['id'], version=version, text=text, final=True)
    dna = atelier_hierarchy.audit_text_against_dna(db, job['work'], text, stage_room=job['room'])
    verdict = 'DUZELT' if dna['warnings'] else 'ONAY'
    reviewer = 'Meczup Denetçisi' if str(job['agent']).strip().casefold() != 'meczup denetçisi' else 'Bağımsız Sanat Denetçisi'
    try:
        review = orchestra_ops.record_structured_review(db, {
            'work': job['work'], 'job': job['id'], 'version': int(version),
            'producer': job['agent'] or '', 'reviewer': reviewer,
            'environment': cell['environment'], 'risk': cell['risk'], 'karar': verdict,
            'engeller': dna['warnings'][:5],
            'cilalar': [] if dna['warnings'] else [f"Kanıt: teslim v{version}"],
            'neighbors': {'kullananlar': f"{job['room']} / {job['agent']} teslimi",
                          'ikizler': f"DNA: {dna['dna_id']}", 'karsi_parca': f'teslim v{version}',
                          'sessiz_hata': '; '.join(dna['warnings'][:2]) or 'Temiz',
                          'bakiye': 'Sahip onayı'},
        })
    except ValueError:
        return None
    return {'cell': cell, 'review': review}


# ---------------------------------------------------------------- rapor ve devir

def chain_reviews(db, run):
    """Latest independent review per job of this chain (blockers carry to the owner package)."""
    out = []
    rows = db.execute(
        """SELECT s.position, s.room, s.agent, s.job FROM autonomous_goal_steps s
           JOIN personal_runs r ON r.goal=s.goal WHERE r.id=? AND s.job IS NOT NULL ORDER BY s.position""",
        (run,)).fetchall()
    for row in rows:
        review = db.execute(
            'SELECT * FROM orchestra_reviews WHERE job=? ORDER BY version DESC, round DESC LIMIT 1',
            (row['job'],)).fetchone()
        if not review:
            continue
        out.append({'position': row['position'], 'room': row['room'], 'agent': row['agent'], 'job': row['job'],
                    'version': review['version'], 'environment': review['environment'], 'risk': review['risk'],
                    'karar': review['verdict'], 'engeller': json.loads(review['blockers']),
                    'reviewer_tier': review['reviewer_tier']})
    return out


def final_brief(db, *, run, work, revision, room_names, stage_count, direct_room=False, publish_hint=False):
    reviews = chain_reviews(db, run)
    flagged = [r for r in reviews if r['karar'] == 'DUZELT']
    risky = [r for r in reviews if r['risk'] == 'R3']
    happened = f'{stage_count} aşama tamamlandı'
    if flagged:
        happened += f'; {len(flagged)} aşamada bağımsız denetçi uyarısı var'
    if risky:
        happened += f'; {len(risky)} aşama R3 (yüksek risk)'
    happened += '.'
    who = 'Oda' if direct_room else 'Meczup'
    option_a = 'Onayla' + (' ve yayını planla' if publish_hint else '') + '.'
    if flagged:
        first = flagged[0]
        label = room_names.get(first['room'], first['room'])
        option_b = f"{label} aşamasını uyarıya göre düzelttir ({first['engeller'][0][:60] if first['engeller'] else 'uyarı'})."
        recommendation = 'B'
    else:
        option_b = 'Tek cümleyle düzeltme iste.'
        recommendation = 'A'
    report = orchestra_ops.brief_report(
        happened=happened,
        next_step=f'{who} son onay paketini sana sundu; teslimleri okuyup karar ver.',
        option_a=option_a, option_b=option_b, recommendation=recommendation)
    lines = list(report['lines'])
    for r in flagged[:2]:
        label = room_names.get(r['room'], r['room'])
        lines.append(f"Denetim: {label} ({r['environment']}×{r['risk']}) DUZELT — "
                     + '; '.join(e[:80] for e in r['engeller'][:2]))
    report = {'lines': lines[:5], 'text': '\n'.join(lines[:5]), 'reviews': reviews, 'tokens': 0}
    _save(db, 'run', run, 'brief', revision, work, report)
    return report


def blocked_brief(db, *, run, work, error, stage_label=''):
    where = f'{stage_label} aşaması' if stage_label else 'Çalışma'
    report = orchestra_ops.brief_report(
        happened=f'{where} durdu: {str(error)[:160]}',
        next_step='Engeli gider (kota, bağlantı ya da dosya) ve çalışmayı sürdür; gerekirse kapsamı daralt.',
        option_a='Engeli giderip aynı adımı yeniden dene.',
        option_b='Kapsamı daraltıp düzeltme iste.',
        recommendation='A')
    report['tokens'] = 0
    count = db.execute("SELECT COUNT(*) FROM orchestra_lifecycle WHERE subject_kind='run' AND subject=? AND kind='blocked'",
                       (run,)).fetchone()[0] if _ready(db) else 0
    _save(db, 'run', run, 'blocked', count + 1, work, report)
    return report


def snapshot_handoff(db, work, reason):
    """Refresh the work's DEVİR summary from real records (0 token)."""
    if not _ready(db) or not work:
        return None
    try:
        brief = orchestra_ops.handoff_brief(db, work)
    except (ValueError, KeyError):
        return None
    payload = {'reason': reason, 'markdown': brief['markdown'], 'counts': brief['counts'],
               'next_step': brief['next_step'], 'generated_at': brief['generated_at']}
    return _save(db, 'work', work, 'handoff', 0, work, payload)


def overview(db, work):
    """Everything the lifecycle recorded for one work, for the review-only Orkestra panel."""
    items = records(db, work=work, limit=60)
    handoff = next((i['payload'] for i in items if i['kind'] == 'handoff'), None)
    return {'records': [i for i in items if i['kind'] != 'handoff'], 'handoff': handoff}
