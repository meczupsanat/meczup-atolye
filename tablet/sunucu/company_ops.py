"""Versioned internal handoffs and owner decisions."""
import hashlib
import json
from datetime import date

import agent_evaluation
import delivery_review
import delivery_lineage
import job_chain
import project_center
import editorial_records
import workspace_tools as studio
import workflow_operations


def initialize(db):
    db.executescript("""
        CREATE TABLE IF NOT EXISTS desk_notes (
            id INTEGER PRIMARY KEY AUTOINCREMENT, text TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS company_jobs (
            id TEXT PRIMARY KEY, work TEXT NOT NULL, room TEXT NOT NULL, agent TEXT NOT NULL,
            title TEXT NOT NULL, brief TEXT NOT NULL, due TEXT, state TEXT NOT NULL,
            parent TEXT, parent_version INTEGER, created TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS company_job_steps (
            job TEXT PRIMARY KEY, plan TEXT NOT NULL, step INTEGER NOT NULL,
            UNIQUE(plan, step)
        );
        CREATE TABLE IF NOT EXISTS company_workflows (
            id TEXT PRIMARY KEY, work TEXT NOT NULL, title TEXT NOT NULL, stages TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS company_deliveries (
            job TEXT NOT NULL, version INTEGER NOT NULL, note TEXT NOT NULL,
            asset TEXT, digest TEXT, created TEXT NOT NULL, PRIMARY KEY(job, version)
        );
        CREATE TABLE IF NOT EXISTS company_events (
            id INTEGER PRIMARY KEY, work TEXT NOT NULL, subject TEXT NOT NULL,
            action TEXT NOT NULL, note TEXT NOT NULL, created TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS company_publications (
            publication TEXT PRIMARY KEY, company_job TEXT NOT NULL, company_version INTEGER NOT NULL
        );
        CREATE TABLE IF NOT EXISTS company_methods (
            work TEXT NOT NULL, room TEXT NOT NULL, agent TEXT NOT NULL,
            version INTEGER NOT NULL, note TEXT NOT NULL, checks TEXT NOT NULL,
            created TEXT NOT NULL, PRIMARY KEY(work, room, agent, version)
        );
        CREATE TABLE IF NOT EXISTS company_budgets (
            work TEXT PRIMARY KEY, limit_cents INTEGER NOT NULL
        );
        CREATE TABLE IF NOT EXISTS company_costs (
            id TEXT PRIMARY KEY, work TEXT NOT NULL, cents INTEGER NOT NULL,
            note TEXT NOT NULL, created TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS company_assignments (
            job TEXT PRIMARY KEY, route TEXT NOT NULL, origin TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS company_task_links (
            task TEXT NOT NULL, job TEXT NOT NULL, PRIMARY KEY(task, job)
        );
    """)


    delivery_lineage.initialize(db)
    job_chain.initialize(db)


def desk_notes(db):
    return studio.rows(db.execute('SELECT * FROM desk_notes ORDER BY id DESC LIMIT 100'))


def change_desk_note(db, data):
    action = data.get('action')
    if action == 'save':
        if db.execute('SELECT COUNT(*) FROM desk_notes').fetchone()[0] >= 100:
            raise ValueError('Yeni bir not eklemek için önce bir notu sil.')
        text = studio.field(data, 'text', 1000)
        db.execute('INSERT INTO desk_notes(text) VALUES (?)', (text,))
    elif action == 'delete' and type(data.get('id')) is int and 0 < data['id'] <= 2**53 - 1:
        db.execute('DELETE FROM desk_notes WHERE id=?', (data['id'],))
    else:
        raise ValueError('Geçerli bir not işlemi seç.')
    return {'ok': True}


def event(db, work, subject, action, note=''):
    db.execute('INSERT INTO company_events(work,subject,action,note,created) VALUES (?,?,?,?,?)',
               (work, subject, action, note, studio.stamp()))


ROOM_AGENT_SIGNALS = {
    'Tasarı': (('Araştırmacı', ('araştır', 'kaynak', 'literatür', 'incele', 'doğrula', 'trend')),),
    'Kurgu': (
        ('Ressam', ('ressam', 'yağlı boya', 'tablo', 'boyama', 'illüstrasyon', 'görsel tarz')),
        ('Görsel Yönetmen', ('görsel yönetmen', 'kompozisyon', 'ışık', 'renk paleti', 'atmosfer', 'sahne tasar')),
    ),
    'Müzisyen': (
        ('Aranjör', ('aranje', 'enstrüman', 'düzenleme', 'akor', 'armoni')),
        ('Ses Prodüktörü', ('miks', 'master', 'prodüktör', 'lufs', 'eq', 'kayıt seviye')),
        ('Müzik Yayıncısı', ('müzik yayıncı', 'distrokid', 'spotify', 'isrc', 'telif')),
    ),
    'Redaktör': (
        ('Şair', ('şiir', 'dize', 'mısra', 'kafiye')),
        ('Mizanpajcı', ('mizanpaj', 'baskı', 'sayfa düzeni', 'kapak ölçüsü', 'pdf baskı')),
        ('Editör', ('editör', 'akış', 'bölüm kurgusu')),
        ('Yazar', ('yazar', 'hikâye', 'hikaye', 'roman', 'deneme', 'senaryo')),
        ('Kitap Yayıncısı', ('kitap yayıncı', 'isbn', 'yayınevi', 'baskı adedi')),
    ),
    'finance': (
        ('Strateji Araştırmacısı', ('strateji', 'backtest', 'tarihsel sınama', 'portföy', 'csv', 'sanal işlem')),
        ('Makro Analist', ('fed', 'tcmb', 'faiz', 'enflasyon', 'makro', 'ekonomi', 'kur', 'döviz', 'piyasa')),
    ),
    'analysis': (
        ('Gündem Editörü', ('gündem', 'trend', 'haber', 'akım')),
        ('Performans Analisti', ('performans', 'izlenme', 'erişim', 'analitik', 'ölçüm', 'rapor')),
        ('Fırsat Takipçisi', ('yarışma', 'fırsat', 'ödül', 'festival', 'çağrı', 'başvuru')),
    ),
    'marketing': (
        ('SEO ve GEO Uzmanı', ('seo', 'geo', 'anahtar kelime', 'arama')),
        ('ASO ve Mobil Reklam Uzmanı', ('aso', 'uygulama mağaza', 'mobil reklam')),
        ('Reklam ve Bütçe Uzmanı', ('reklam', 'bütçe', 'cpc', 'cpm')),
        ('AdSense ve Gelir Uzmanı', ('adsense', 'gelir', 'monetizasyon')),
        ('Tanıtım İş Birlikleri Uzmanı', ('iş birliği', 'ortak tanıtım', 'çapraz tanıtım')),
    ),
    'social': (
        ('YouTube', ('youtube', 'shorts')),
        ('Instagram', ('instagram', 'reels')),
        ('TikTok', ('tiktok',)),
        ('X', (' x ', 'twitter', 'tweet')),
        ('Sosyal Medya Yayıncısı', ('yayınla', 'paylaşım metni', 'başlık hazırla')),
    ),
    'mail': (
        ('Sponsorluk Sorumlusu', ('sponsor', 'teklif')),
        ('İş Birliği Sorumlusu', ('iş birliği', 'ortaklık', 'davet')),
    ),
}


def pick_room_agent(room, text=''):
    searchable = ' ' + str(text or '').lower().replace('i\u0307', 'i') + ' '
    allowed = studio.ROOMS.get(room, ())
    for agent, terms in ROOM_AGENT_SIGNALS.get(room, ()):
        if agent in allowed and any(term in searchable for term in terms):
            return agent
    preferred = {'Kurgu': 'Video Kurgucusu', 'Tasarı': 'Proje Yürütücüsü',
                 'marketing': 'Kampanya Stratejisti', 'analysis': 'Fırsat Takipçisi'}
    return preferred.get(room, allowed[0])


def assignment(db, data):
    """Resolve the three entry paths before writing the common team record."""
    route = data.get('route') or ('agent' if data.get('agent') else 'room')
    if route not in ('meczup', 'room', 'agent'):
        raise ValueError('Görevi Meczup’a, odaya veya ajana ver.')
    selected = dict(data)
    text = (str(data.get('title') or '') + ' ' + str(data.get('brief') or '')).casefold()
    if route == 'meczup' and selected.get('explicit_room') is True:
        # Only a user-approved multi-room plan uses this mode. The room and
        # agent are still checked against the work by studio.scope below.
        allowed = json.loads(studio.work_row(db, studio.field(data, 'work', 32))['rooms'])
        if studio.field(data, 'room', 30) not in allowed:
            raise ValueError('Onaylı planın odasına bu eserde erişim bulunmuyor.')
    elif route == 'meczup':
        allowed = json.loads(studio.work_row(db, studio.field(data, 'work', 32))['rooms'])
        text = (studio.field(data, 'title', 120) + ' ' + studio.field(data, 'brief', 4000)).casefold()
        signals = [('Kurgu', ('video', 'kurgu', 'görsel', 'klip', 'çekim')),
                   ('Müzisyen', ('ses', 'müzik', 'vokal', 'şarkı', 'güfte', 'beste')),
                   ('marketing', ('kampanya', 'pazarlama', 'reklam', 'seo')),
                   ('analysis', ('analiz', 'fırsat', 'performans')),
                   ('Redaktör', ('metin', 'şiir', 'kitap', 'redak')),
                   ('finance', ('finans', 'piyasa', 'borsa', 'tcmb', 'faiz', 'enflasyon', 'makro')),
                   ('social', ('sosyal medya', 'instagram', 'tiktok', 'youtube')),
                   ('mail', ('e-posta', 'e posta', 'sponsorluk', 'iş birliği')),
                   ('ledger', ('muhasebe', 'gider kaydı', 'gelir kaydı', 'fatura'))]
        mentions = [room for room, words in signals if any(word in text for word in words)]
        if len(mentions) > 1:
            raise ValueError('Talimat birden fazla odayı ilgilendiriyor: ' +
                             ', '.join(mentions) +
                             '. İşi odalara ayır veya açık bir ekip akışı oluştur.')
        if mentions and mentions[0] not in allowed:
            raise ValueError('Talimatın gerektirdiği ' + mentions[0] +
                             ' odasına bu eserde erişim yok. Oda yetkisini aç.')
        if mentions:
            selected['room'] = mentions[0]
        elif 'Tasarı' in allowed:
            selected['room'] = 'Tasarı'
        elif len(allowed) == 1:
            selected['room'] = allowed[0]
        else:
            raise ValueError('Talimatın odası belirsiz. Doğrudan bir oda seç.')
        selected['agent'] = ''
    elif route == 'room':
        selected['agent'] = ''
    elif not selected.get('agent'):
        raise ValueError('Doğrudan görev vereceğin ajanı seç.')
    work, room, agent = studio.scope(db, selected)
    if not agent:
        agent = pick_room_agent(room, text)
    return work, room, agent, route


def make_job(db, data, parent=None, parent_version=None, *, interactive=False):
    work, room, agent, route = assignment(db, data)
    title = studio.field(data, 'title', 120)
    brief = studio.field(data, 'brief', 4000)
    due = studio.field(data, 'due', 10, False)
    if due:
        due = date.fromisoformat(due).isoformat()
    identity = studio.identifier()
    # S5: recall scoped decisions/lessons locally (0 token) before the job starts.
    found = None
    if db.execute("SELECT 1 FROM sqlite_master WHERE name='memory_decisions'").fetchone():
        import memory_layers
        acknowledged = data.get('memory_ack') is True
        found = memory_layers.recall(db, work=work, room=room, agent=agent, query=title + '\n' + brief)
        if found['conflicts'] and interactive and not acknowledged:
            raise ValueError(memory_layers.conflict_message(found))
    db.execute('INSERT INTO company_jobs VALUES (?,?,?,?,?,?,?,?,?,?,?)',
               (identity, work, room, agent, title, brief, due or None, 'Açık', parent,
                parent_version, studio.stamp()))
    if found is not None:
        memory_layers.preflight(db, work=work, room=room, agent=agent, text=title + '\n' + brief,
                                subject=identity, acknowledged=data.get('memory_ack') is True)
        if found['conflicts']:
            event(db, work, identity, 'Hafıza uyarısı',
                  '; '.join(c['title'] + ': ' + c['forbidden'] for c in found['conflicts'])[:400])
    delivery_review.configure(db, identity, data)
    db.execute('INSERT INTO company_assignments VALUES (?,?,?)',
               (identity, route, studio.field(data, 'origin', 180, False) or ('Ekip devri' if parent else 'Kullanıcı talimatı')))
    job_chain.dispatch(db, identity, route=route, room=room, agent=agent)
    event(db, work, identity, 'Ekip görevi açıldı', title)
    if db.execute("SELECT 1 FROM sqlite_master WHERE name='orchestra_lifecycle'").fetchone():
        import orchestra_lifecycle
        orchestra_lifecycle.plan_job(db, identity)  # S14: risk + E×R + önerilen kademe (0 token)
    return identity


def create_workflow(db, data, *, meczup=False):
    work = studio.field(data, 'work', 32)
    title = studio.field(data, 'title', 120)
    stages = data.get('stages')
    if not isinstance(stages, list) or not 2 <= len(stages) <= 8:
        raise ValueError('İki ile sekiz görev adımı ekle.')
    normalized = []
    for stage in stages:
        if not isinstance(stage, dict):
            raise ValueError('Görev adımını kontrol et.')
        _, room, agent = studio.scope(db, {**stage, 'work': work})
        due = studio.field(stage, 'due', 10, False)
        if due:
            due = date.fromisoformat(due).isoformat()
        normalized.append({'room':room, 'agent':agent, 'title':studio.field(stage, 'title', 120),
                           'brief':studio.field(stage, 'brief', 3000), 'due':due,
                           'review_criteria':studio.field(stage, 'review_criteria', 1200, False)})
        if meczup:
            normalized[-1].update(route='meczup', explicit_room=True,
                                  origin='Meczup · kullanıcı onaylı çok odalı plan')
    plan = studio.identifier()
    db.execute('INSERT INTO company_workflows VALUES (?,?,?,?)',
               (plan, work, title, json.dumps(normalized, ensure_ascii=False)))
    job = make_job(db, {**normalized[0], 'work':work, 'memory_ack': data.get('memory_ack') is True},
                   interactive=True)
    db.execute('INSERT INTO company_job_steps VALUES (?,?,?)', (job, plan, 0))
    return {'id': job, 'plan': plan}


def next_workflow_stage(db, identity):
    row = db.execute("""
        SELECT p.id, p.title, p.stages, s.step FROM company_job_steps s
        JOIN company_workflows p ON p.id=s.plan WHERE s.job=?
    """, (identity,)).fetchone()
    if not row:
        return None
    stages = json.loads(row['stages'])
    return {'plan':row['id'], 'title':row['title'], 'step':row['step'], 'total':len(stages),
            'next':stages[row['step'] + 1] if row['step'] + 1 < len(stages) else None}


def workflow_overview(db, work):
    plans = studio.rows(db.execute(
        'SELECT * FROM company_workflows WHERE work=? ORDER BY rowid DESC LIMIT 40', (work,)))
    for plan in plans:
        jobs = {row['step']: dict(row) for row in db.execute("""
            SELECT s.step, j.id, j.state,
                (SELECT MAX(version) FROM company_deliveries WHERE job=j.id) AS version
            FROM company_job_steps s JOIN company_jobs j ON j.id=s.job WHERE s.plan=?
        """, (plan['id'],))}
        plan['stages'] = [
            {**stage, **jobs.get(index, {'state': 'Önceki teslimi bekliyor'})}
            for index, stage in enumerate(json.loads(plan['stages']))
        ]
    return plans


def latest_delivery(db, job):
    return db.execute('SELECT * FROM company_deliveries WHERE job=? ORDER BY version DESC LIMIT 1',
                      (job,)).fetchone()


def delivery_action(db, data, root, auto=False, outputs=(), yazi=None):
    """``auto``/``outputs``: teslimi Atölye'nin kendisi (ajan çalışması) veriyor; yalnız sunucu kodu geçirir.
    ``yazi`` (B13, ``chain_keeper.teslim``): ajanın yazdığı metin; ``not`` onun kısaltılmışıdır, kayıtlar tamamından."""
    identity = studio.field(data, 'job', 32)
    job = db.execute('SELECT * FROM company_jobs WHERE id=?', (identity,)).fetchone()
    if not job:
        raise ValueError('Ekip görevi bulunamadı.')
    work = job['work']
    studio.scope(db, dict(job))
    delivery_lineage.guard(db,job,data,root,auto=auto,outputs=outputs)
    # Campaigns pin their own approved audio as well as the immediate parent.
    import opportunity_campaigns
    opportunity_campaigns.guard_delivery(db, job, data, root)
    current = latest_delivery(db, identity)
    version = current['version'] if current else 0
    if type(data.get('version')) is not int or data['version'] != version:
        raise ValueError('Teslim sürümü değişti. Kartı yeniden aç.')
    action = data.get('action')
    new_child = None
    if action in ('deliver', 'approve') and job['parent']:
        source = db.execute('SELECT d.* FROM company_deliveries d JOIN company_jobs j ON j.id=d.job '
                            'WHERE d.job=? AND d.version=? AND j.work=?',
                            (job['parent'], job['parent_version'], work)).fetchone()
        if not source or (source['asset'] and file_digest(root / source['asset']) != source['digest']):
            raise ValueError('Devralınan teslimin dosyası değişmiş veya sürümü bulunamadı.')
    if action == 'deliver' and job['state'] in ('Açık', 'Düzeltme istendi'):
        workflow_operations.require_complete(db, identity)
        note = studio.field(data, 'note', 3000)
        asset = studio.field(data, 'asset', 32, False)
        import vade  # M29: İş Birlikleri / Pazarlama ajanı anlaşmadaki vadeyi kendisi kaydeder; gizli satır nottan silinir
        if yazi:
            vade.from_delivery(db, job, yazi['ham'], asset=yazi['dosya'])
        else:
            note = vade.from_delivery(db, job, note, root=root,
                                      asset=asset if asset and db.execute('SELECT 1 FROM assets WHERE id=? AND work=? AND url IS NULL',
                                                                          (asset, work)).fetchone() else None) or note
        digest = None
        if asset:
            row = db.execute('SELECT id, url FROM assets WHERE id=? AND work=?', (asset, work)).fetchone()
            if not row or row['url']:
                raise ValueError('Eserin yerel dosyalarından birini seç.')
            digest = file_digest(root / row['id'])
        version += 1
        db.execute('INSERT INTO company_deliveries VALUES (?,?,?,?,?,?)',
                   (identity, version, note, asset or None, digest, studio.stamp()))
        delivery_lineage.record(db,identity,version,asset,digest,
                                [o for o in outputs if o != asset] if auto else ())
        delivery_review.auto_claims(db, identity, version)  # M17-c5: kampanya kaynağı teslime kendisi bağlanır
        import learning_loop
        learning_loop.fill_after(db, identity, yazi['yazi'] if yazi else note)  # GEL-026-B1: düzeltmeden sonraki teslim "sonra" olur
        import scope_brake
        # S21. Ajanın yazısında yalnız işaretli satır: "uygulamaya … eklenebilir" cümlesi yazının kendi konusudur.
        scope_brake.capture(db, scope_brake.ayir(yazi['ham'])[1] if yazi else note, source='Oda teslimi', work=work,
                            room=job['room'], agent=job['agent'])
        import agent_specialization
        agent_specialization.bind_delivery(db, identity, version, data)
        state = 'Onay bekliyor'
        import studio_automation
        studio_automation.enqueue(db,'delivery:'+identity+':'+str(version),'delivery_notice',work,
                                  {'event':identity,'title':'Teslim incelemesi bekliyor','note':job['title']+' · v'+str(version)})
        event_note = f'Sürüm {version}'
        if db.execute("SELECT 1 FROM sqlite_master WHERE name='orchestra_lifecycle'").fetchone():
            import orchestra_lifecycle
            # S14: zincir dışı oda teslimi de E×R hücresi + bağımsız JSON denetçiden geçer (0 token).
            checked = orchestra_lifecycle.review_standalone_delivery(db, root, job, version, note)
            if checked:
                event_note += ' · Denetim ' + checked['review']['karar'] + ' (' + checked['cell']['environment'] + '×' + checked['cell']['risk'] + ')'
    elif action in ('approve', 'revise') and job['state'] == 'Onay bekliyor':
        if action == 'approve':
            project_center.verify_bundle(db,root,identity,version)
            delivery_review.require_pass(db, identity, version)
            if current['asset'] and file_digest(root / current['asset']) != current['digest']:
                raise ValueError('Onaya sunulan dosyanın içeriği değişmiş.')
        state = 'Onaylandı' if action == 'approve' else 'Düzeltme istendi'
        step = next_workflow_stage(db, identity) if action == 'approve' else None
        if step and step['next']:
            try:
                studio.scope(db, {**step['next'], 'work':work})
            except ValueError:
                raise ValueError('Sonraki oda erişimini yeniden açıp bu teslimi onayla.') from None
            child = make_job(db, {**step['next'], 'work':work}, identity, version)
            new_child = child
            db.execute('INSERT INTO company_job_steps VALUES (?,?,?)', (child, step['plan'], step['step'] + 1))
            event(db, work, identity, 'Otomatik ekip devri', f'Sürüm {version} · {child}')
            state = 'Devredildi'
        event_note = f'Sürüm {version}'
        if action == 'revise':
            correction = studio.field(data, 'note', 3000)
            event_note += ' · ' + correction
            if db.execute("SELECT 1 FROM sqlite_master WHERE name='work_lessons'").fetchone():
                import memory_layers
                memory_layers.lesson_from_correction(
                    db, work=work, room=job['room'], agent=job['agent'], subject=f'{identity}:v{version}',
                    note=correction, evidence=f'company_job:{identity}:v{version}',
                    job=identity, before=current['note'] or '', source='Oda teslimi düzeltmesi')  # GEL-026-B1
    elif action == 'handoff' and (job['state'] == 'Onaylandı' or (
            job['state']=='Devredildi' and job['room']=='Müzisyen' and data.get('source_clip') is not None and data.get('request_id'))):
        project_center.verify_bundle(db,root,identity,version)
        if current['asset'] and file_digest(root / current['asset']) != current['digest']:
            raise ValueError('Onaylanan dosyanın içeriği değişmiş. Devir durduruldu.')
        child = make_job(db, {**data, 'work': work}, identity, version)
        delivery_lineage.inherit(db,child,identity,version,data,root)
        event(db, work, identity, 'Ekipler arası devir', f'Sürüm {version} · {child}')
        db.execute("UPDATE company_jobs SET state='Devredildi' WHERE id=?", (identity,))
        return {'id': child}
    else:
        raise ValueError('Bu teslim için işlem artık geçerli değil.')
    db.execute('UPDATE company_jobs SET state=? WHERE id=?', (state, identity))
    if new_child:
        delivery_lineage.inherit(db,new_child,identity,version,data,root)
    event(db, work, identity, state, event_note)
    if action in ('approve', 'revise'):
        import kutuphane  # GEL-026-B6: işten açılan Suno/Flow üretimi başarılı ya da (not onu kastediyorsa) reddedildi
        kutuphane.on_delivery(db, identity, action == 'approve', correction if action == 'revise' else '')
    if action in ('approve', 'revise') and db.execute("SELECT 1 FROM sqlite_master WHERE name='outcome_ledger'").fetchone():
        import trust_system
        trust_system.record_job(db, job, action, version)  # S18 oda karnesi
    if action == 'approve' and state in ('Onaylandı', 'Devredildi'):
        if not job_chain.history(db, identity):
            # A job from an older database never recorded dispatch receipts.
            job_chain.recover_assignment(db, job)
        job_chain.report(db, identity, room=job['room'], agent=job['agent'],
                         note=current['note'], approved=True, version=version)
    return {'id': identity, 'version': version}


def save_method(db, data):
    work, room, agent = studio.scope(db, data)
    if not agent:
        raise ValueError('Yöntem için ajan seç.')
    note = studio.field(data, 'note', 2400)
    checks = studio.field(data, 'checks', 1200)
    row = db.execute('SELECT MAX(version) FROM company_methods WHERE work=? AND room=? AND agent=?',
                     (work, room, agent)).fetchone()
    version = (row[0] or 0) + 1
    db.execute('INSERT INTO company_methods VALUES (?,?,?,?,?,?,?)',
               (work, room, agent, version, note, checks, studio.stamp()))
    event(db, work, agent, 'Ajan yöntemi kaydedildi', f'Sürüm {version}')
    return {'version': version}


def cents(data):
    amount = data.get('cents')
    if type(amount) is not int or not 0 < amount <= 100_000_000_000:
        raise ValueError('Tutarı pozitif kuruş olarak gir.')
    return amount


def budget(db, data):
    work = studio.field(data, 'work', 32)
    studio.work_row(db, work)
    amount = cents(data)
    spent = db.execute('SELECT COALESCE(SUM(cents),0) FROM company_costs WHERE work=?', (work,)).fetchone()[0]
    if data.get('action') == 'limit':
        if amount < spent:
            raise ValueError('Bütçe, kayıtlı giderlerin altında olamaz.')
        db.execute('INSERT OR REPLACE INTO company_budgets VALUES (?,?)', (work, amount))
        event(db, work, work, 'Bütçe güncellendi', f'{amount} kuruş')
    elif data.get('action') == 'cost':
        limit = db.execute('SELECT limit_cents FROM company_budgets WHERE work=?', (work,)).fetchone()
        if not limit or spent + amount > limit[0]:
            raise ValueError('Bu gider için yeterli kayıtlı bütçe yok.')
        note = studio.field(data, 'note', 300)
        identity = studio.identifier()
        db.execute('INSERT INTO company_costs VALUES (?,?,?,?,?)', (identity, work, amount, note, studio.stamp()))
        event(db, work, identity, 'Gider kaydedildi', f'{amount} kuruş · {note}')
    else:
        raise ValueError('Bütçe işlemini seç.')
    return {'ok': True}


def overview(db, query):
    work = studio.field(query, 'work', 32)
    studio.work_row(db, work)
    selected = studio.field(query, 'job', 32, False)
    if selected:
        jobs = studio.rows(db.execute('SELECT * FROM company_jobs WHERE work=? AND id=?', (work, selected)))
        if not jobs:
            raise ValueError('Ekip görevi bulunamadı.')
    else:
        jobs = studio.rows(db.execute('SELECT * FROM company_jobs WHERE work=? ORDER BY created DESC LIMIT 100', (work,)))
    for job in jobs:
        job['chain'] = job_chain.history(db, job['id'])
        job['source_clip'] = delivery_lineage.job_clip(db,job['id'])
        job['versions'] = studio.rows(db.execute(
            'SELECT d.*, a.name AS asset_name FROM company_deliveries d LEFT JOIN assets a ON d.asset=a.id '
            'WHERE d.job=? ORDER BY d.version DESC', (job['id'],)))
        job['review_criteria'] = delivery_review.details(db, job, job['versions'])
        for version in job['versions']:version['bundle']=project_center.bundle(db,job['id'],version['version'])
        source = (db.execute('SELECT j.title, d.note, d.asset, d.digest, d.version, a.name AS asset_name FROM company_deliveries d '
                             'JOIN company_jobs j ON j.id=d.job LEFT JOIN assets a ON a.id=d.asset '
                             'WHERE d.job=? AND d.version=? AND j.work=?',
                             (job['parent'], job['parent_version'], work)).fetchone() if job['parent'] else None)
        job['source'] = dict(source) if source else None
        job['workflow'] = next_workflow_stage(db, job['id'])
        job['operations'] = workflow_operations.listing(db, job)
        import agent_specialization
        job['context_sources'] = agent_specialization.delivery_sources(db, job['id'])
        for delivered in job['versions']:
            delivered['contexts'] = agent_specialization.delivery_context(db, job['id'], delivered['version'])
            delivered['source_lineage'] = delivery_lineage.delivery_clip(db,job['id'],delivered['version'])
        assigned = db.execute('SELECT route,origin FROM company_assignments WHERE job=?', (job['id'],)).fetchone()
        job['assignment'] = dict(assigned) if assigned else None
        job['agent_tasks'] = studio.rows(db.execute(
            'SELECT t.id,t.state,t.result FROM tasks t JOIN company_task_links l ON l.task=t.id '
            'WHERE l.job=? ORDER BY t.created', (job['id'],)))
        import opportunity_campaigns
        job['campaign'] = opportunity_campaigns.job_context(db, job['id'])
    cap = db.execute('SELECT limit_cents FROM company_budgets WHERE work=?', (work,)).fetchone()
    return {**editorial_records.list_records(db, work), 'evaluations': agent_evaluation.list_cases(db, work),
            'jobs': jobs, 'workflows': [] if selected else workflow_overview(db, work), 'events': studio.rows(db.execute(
                'SELECT * FROM company_events WHERE work=? ORDER BY id DESC LIMIT 40', (work,))),
            'budget': cap[0] if cap else None,
            'spent': db.execute('SELECT COALESCE(SUM(cents),0) FROM company_costs WHERE work=?', (work,)).fetchone()[0],
            'methods': studio.rows(db.execute(
                'SELECT m.* FROM company_methods m JOIN (SELECT room, agent, MAX(version) AS version '
                'FROM company_methods WHERE work=? GROUP BY room, agent) latest USING(room,agent,version) '
                'WHERE m.work=? ORDER BY room,agent', (work, work)))}


def methods(db, work, room, roles):
    result = {}
    for agent in roles:
        row = db.execute(
            'SELECT work,version,note,checks FROM company_methods WHERE work IN (?,?) AND room=? AND agent=? '
            'ORDER BY (work=?) DESC,version DESC LIMIT 1', (work, '', room, agent, work)).fetchone()
        if row:
            result[agent] = dict(row)
    return result


def file_digest(path):
    checksum = hashlib.sha256()
    with path.open('rb') as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b''):
            checksum.update(chunk)
    return checksum.hexdigest()


def publication_source(db, data, root):
    import episode_package
    episode_package.asset_package(db,root,data.get('work'),data.get('asset'))
    previous = studio.field(data, 'id', 32, False)
    source = previous or studio.field(data, 'copy_source', 32, False)
    existing = db.execute('SELECT company_job, company_version FROM company_publications WHERE publication=?',
                          (source,)).fetchone() if source else None
    job = studio.field(data, 'company_job', 32, False)
    version = data.get('company_version')
    if existing:
        if job and (job, version) != tuple(existing):
            raise ValueError('Yayın taslağının kaynak teslimi değiştirilemez.')
        job, version = existing
    if not job:
        return None
    import opportunity_campaigns
    opportunity_campaigns.require_publication_stage(db, job)
    row = db.execute('SELECT j.work, j.state, d.* FROM company_jobs j JOIN company_deliveries d ON j.id=d.job '
                     'WHERE j.id=? AND d.version=? AND d.version=(SELECT MAX(version) FROM company_deliveries WHERE job=j.id)',
                     (job, version)).fetchone() if type(version) is int else None
    if not row or row['state'] not in ('Onaylandı', 'Devredildi') or row['work'] != data.get('work'):
        raise ValueError('Yayın için bu eserin onaylı teslimini seç.')
    if (row['asset'] or '') != (data.get('asset') or '') or data.get('cadence', 0):
        raise ValueError('Onaylı teslimde aynı dosyayı kullan ve tek seferlik taslak oluştur.')
    if row['asset'] and file_digest(root / row['asset']) != row['digest']:
        raise ValueError('Onaylanan dosyanın içeriği değişmiş.')
    delivery_review.require_pass(db, job, version)
    project_center.verify_bundle(db,root,job,version)
    delivery_lineage.publication(db,job,version,root)
    return job, version


def management(db):
    return {
        'works': studio.rows(db.execute("""
            SELECT w.id,w.title,
              (SELECT COUNT(*) FROM company_jobs j WHERE j.work=w.id AND j.state IN ('Açık','Düzeltme istendi')) AS active,
              (SELECT COUNT(*) FROM company_jobs j WHERE j.work=w.id AND j.state='Onay bekliyor') AS reviews,
              (SELECT COALESCE(SUM(cents),0) FROM company_costs c WHERE c.work=w.id) AS spent,
              (SELECT limit_cents FROM company_budgets b WHERE b.work=w.id) AS budget
            FROM works w ORDER BY w.created DESC
        """)),
        'deadlines': studio.rows(db.execute("""
            SELECT j.title,j.due,j.state,w.title AS work_title
            FROM company_jobs j JOIN works w ON w.id=j.work
            WHERE j.due IS NOT NULL AND j.state IN ('Açık','Düzeltme istendi','Onay bekliyor')
            ORDER BY j.due,j.created LIMIT 20
        """)),
        'publication_attention': db.execute("""
            SELECT COUNT(*) FROM publication
            WHERE status IN ('Teslim durumu belirsiz','YouTube yüklemesi doğrulanmadı')
        """).fetchone()[0],
        'publications': studio.rows(db.execute("""
            SELECT p.id,p.title,p.platform,p.due,p.status,p.result,s.next_check,s.check_failures
            FROM publication p LEFT JOIN publication_social s ON s.publication=p.id
            WHERE p.status IN ('Onay bekliyor','Planlandı','Bağlantı bekliyor',
                'Teslim durumu belirsiz','Platform işliyor','Durum sorgulanıyor','Gönderiliyor',
                'YouTube yüklemesi doğrulanmadı','Yayın hatası','Hata','Yayın saati geçti')
            ORDER BY CASE WHEN p.status IN ('Teslim durumu belirsiz','YouTube yüklemesi doğrulanmadı')
                THEN 0 WHEN p.status='Yayın saati geçti' THEN 1 ELSE 2 END, p.due LIMIT 20
        """)),
    }
