"""Opt-in local promotion handoffs driven by exact episode evidence.

Existing campaigns, jobs and delivery bundles remain the ledgers. This module
only binds their event provenance. It never calls a model or publishes a post.
"""
import hmac
import json
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import company_ops as company
import episode_package as episodes
import marketing
import personal_runtime
import project_center as projects
import workspace_tools as studio
import youtube_test

NOTICE = ('Yalnız bu yayın kararının mevcut dosya/paket kapsamı izlenir. Yerel organik plan, '
          'aynı video/kanalda doğrulanan kamuya yayın sonrası sosyal hazırlık ve doğrulanmış ölçüm '
          'sonrası pazarlama değerlendirmesi mevcut oda işlerine kaynak paketi olarak bağlanır. Model çağrısı, '
          'paylaşım, yorum gönderme, reklam veya harcama yetkisi verilmez. Takvim önerileri yayın kaydı değildir. Kamuya yayın olayı şimdilik YouTube gözlemiyle doğrulanır; diğer platformların olay adaptörleri açık kalır.')


def initialize(db):
    db.executescript('''
      CREATE TABLE IF NOT EXISTS episode_promotion_previews(
        id TEXT PRIMARY KEY,payload TEXT NOT NULL,created TEXT NOT NULL);
      CREATE TABLE IF NOT EXISTS episode_promotion_scopes(
        id TEXT PRIMARY KEY,work TEXT NOT NULL,release TEXT NOT NULL,campaign TEXT NOT NULL,
        contract TEXT NOT NULL,state TEXT NOT NULL,error TEXT NOT NULL,created TEXT NOT NULL,checked TEXT NOT NULL);
      CREATE UNIQUE INDEX IF NOT EXISTS episode_promotion_active ON episode_promotion_scopes(release) WHERE state='active';
      CREATE TABLE IF NOT EXISTS episode_promotion_bindings(
        release TEXT NOT NULL,event TEXT NOT NULL,job TEXT NOT NULL,source TEXT NOT NULL,
        PRIMARY KEY(release,event));
    ''')


def release_scope(db, root, work, release):
    row = db.execute('SELECT * FROM episode_releases WHERE id=? AND work=?', (release, work)).fetchone()
    if not row:
        raise ValueError('Bu eserin kayıtlı bölüm yayın kararını seç.')
    for room, agent in (('marketing', 'Kampanya Stratejisti'), ('social', 'Sosyal Medya Koordinatörü')):
        studio.scope(db, {'work': work, 'room': room, 'agent': agent})
    package = episodes.require_package(db, root, work, row['package'])
    entries = []
    for binding in db.execute('SELECT * FROM episode_release_entries WHERE release=? ORDER BY publication', (release,)):
        original = json.loads(binding['snapshot'])['entry']
        current = db.execute('SELECT * FROM publication WHERE id=?', (binding['publication'],)).fetchone()
        if not current or any(current[key] != original[key] for key in ('work', 'platform', 'mode', 'account', 'asset', 'title', 'body', 'due')):
            raise ValueError('Tanıtımın bağlı olduğu yayın kapsamı değişti.')
        linked = db.execute('SELECT package FROM episode_publication_bindings WHERE publication=?', (current['id'],)).fetchone()
        if not linked or linked[0] != row['package']:
            raise ValueError('Tanıtımın yayın/paket bağı değişti.')
        if current['status'] in ('İptal edildi', 'Düzenlendi'):
            raise ValueError('Bağlı yayın iptal edildi veya düzenlendi.')
        entries.append({'publication': current['id'], 'entry': original})
    if not entries:
        raise ValueError('Yayın kararında bağlı kayıt yok.')
    return {'work': work, 'release': release, 'package': row['package'], 'package_sha256': episodes.digest(package),
            'languages': package['plan']['languages'], 'platforms': package['plan']['platforms'],
            'title': package['plan']['title'], 'timezone': package['plan']['timezone'], 'entries': entries}


def preview(db, root, data, secret):
    scope = release_scope(db, root, studio.field(data, 'work', 32), studio.field(data, 'release', 32))
    days = data.get('days', 30)
    if type(days) is not int or not 1 <= days <= 90:
        raise ValueError('Yerel olay takibini 1–90 günle sınırla.')
    payload = {**scope, 'id': studio.field(data, 'request_id', 32),
               'expires': (datetime.now(timezone.utc) + timedelta(days=days)).isoformat(),
               'maximum_jobs': 1 + 2 * len(scope['entries']), 'notice': NOTICE}
    db.execute('INSERT OR REPLACE INTO episode_promotion_previews VALUES(?,?,?)',
               (payload['id'], episodes.canonical(payload), studio.stamp()))
    return {**payload, 'approval': personal_runtime.signature(secret, payload)}


def approve(db, root, data, secret):
    saved = db.execute('SELECT * FROM episode_promotion_previews WHERE id=?', (data.get('preview'),)).fetchone()
    created = datetime.fromisoformat(saved['created']) if saved else None
    if not created or created.tzinfo is None or created < datetime.now(timezone.utc) - timedelta(minutes=15):
        raise ValueError('Organik tanıtım kapsamını yeniden önizle.')
    payload = json.loads(saved['payload'])
    if data.get('confirmed') is not True or payload['work'] != data.get('work') or not hmac.compare_digest(str(data.get('approval', '')), personal_runtime.signature(secret, payload)):
        raise ValueError('Gösterilen sınırlı yerel tanıtım kapsamını onayla.')
    current = release_scope(db, root, payload['work'], payload['release'])
    if any(current[key] != payload[key] for key in current):
        raise ValueError('Tanıtımın dosya veya yayın kapsamı değişti.')
    existing = db.execute("SELECT id FROM episode_promotion_scopes WHERE release=? AND state='active'", (payload['release'],)).fetchone()
    if existing:
        return status(db, payload['work'], existing[0])
    if db.execute('SELECT 1 FROM episode_promotion_scopes WHERE id=?', (payload['id'],)).fetchone():
        return status(db, payload['work'], payload['id'])
    campaign = marketing.save(db, {'work': payload['work'], 'title': ('Organik bölüm · ' + payload['title'])[:120],
        'area': 'Genel kampanya', 'goal': 'Aynı bölümün kanıtlı olaylarından organik hazırlığı takip et.',
        'channel': ', '.join(payload['platforms']), 'metric': 'Dosya/yayın/ölçüm kanıtına bağlı mevcut oda teslimleri.',
        'plan': NOTICE, 'currency': 'USD', 'budget': '0'})
    marketing.change(db, {'id': campaign, 'action': 'approve'})
    db.execute("INSERT INTO episode_promotion_scopes VALUES(?,?,?,?,?,'active','',?,?)",
        (payload['id'], payload['work'], payload['release'], campaign, episodes.canonical(payload), studio.stamp(), ''))
    return status(db, payload['work'], payload['id'])


def status(db, work, identity):
    studio.work_row(db, work)
    row = db.execute('SELECT * FROM episode_promotion_scopes WHERE id=? AND work=?', (identity, work)).fetchone()
    if not row:
        raise ValueError('Bu eserin organik tanıtım kapsamını seç.')
    value = dict(row)
    contract = json.loads(value['contract'])
    value['contract'] = {key: contract[key] for key in ('package', 'package_sha256', 'languages', 'platforms', 'expires', 'maximum_jobs')}
    value['events'] = [dict(item) for item in db.execute('''SELECT b.event,b.job,b.source,j.state,j.title FROM episode_promotion_bindings b
        JOIN company_jobs j ON j.id=b.job WHERE b.release=? ORDER BY b.rowid''', (value['release'],))]
    import promotion_production
    for event in value['events']:
        run=db.execute('SELECT run FROM promotion_production_runs WHERE job=?',(event['job'],)).fetchone()
        event['production']=promotion_production.short_status(db,run[0]) if run else None
    return value


def listing(db, work):
    studio.work_row(db, work)
    return [status(db, work, row[0]) for row in db.execute('SELECT id FROM episode_promotion_scopes WHERE work=? ORDER BY rowid DESC LIMIT 30', (work,))]


def public_proof(db, item):
    """Do not reinterpret private uploads, inbox delivery or a manual label as public."""
    import re
    original = item['entry']
    row = db.execute('SELECT * FROM publication WHERE id=?', (item['publication'],)).fetchone()
    if row['status'] != 'Yayımlandı':
        return None
    if original['platform'] == 'YouTube' and original['mode'] == 'youtube_private':
        proof = db.execute("SELECT * FROM episode_youtube_visibility WHERE publication=? AND state='public'", (row['id'],)).fetchone()
        if not proof:
            return None
        value = json.loads(proof['observed'])
        video = youtube_test.video_id(row['result'])
        if not isinstance(value, dict) or not isinstance(value.get('snippet'), dict) or not isinstance(value.get('status'), dict):
            raise ValueError('Kamuya yayın gözlemi okunamadı.')
        if proof['video'] != video or value.get('id') != video or value.get('snippet', {}).get('channelId') != original['account'] or value.get('status', {}).get('privacyStatus') != 'public':
            raise ValueError('Organik tanıtım için aynı video/kanal kamuya yayın kanıtı eşleşmiyor.')
        return {'publication': row['id'], 'platform': 'YouTube', 'video': video, 'account': original['account'],
                'url': 'https://www.youtube.com/watch?v=' + video, 'observation_sha256': episodes.digest(value)}
    if original['platform'] == 'X' and original['mode'] == 'live':
        url = str(row['result'] or '').strip()
        if re.fullmatch(r'https://(?:x\.com|twitter\.com)/[^/\s]+/status/[0-9]{5,25}', url):
            return {'publication': row['id'], 'platform': 'X', 'account': original['account'],
                    'url': url, 'observation_sha256': episodes.digest({'publication': row['id'], 'url': url, 'account': original['account']})}
    if original['platform'] == 'Instagram' and original['mode'] == 'instagram_reel':
        url = str(row['result'] or '').strip()
        if re.fullmatch(r'https://(?:www\.)?instagram\.com/(?:reel|p)/[A-Za-z0-9_-]{5,60}/?', url):
            return {'publication': row['id'], 'platform': 'Instagram', 'account': original['account'],
                    'url': url, 'observation_sha256': episodes.digest({'publication': row['id'], 'url': url, 'account': original['account']})}
    return None


def context_artifact(item):
    content=dict(item['content']);technical=dict(content.get('technical',{}))
    if 'cues' in technical:
        technical['cue_count']=len(technical.pop('cues'))
        technical['text_scope']='File reference only; selected clip cues are quoted separately.'
    content['technical']=technical
    return {'id':item['id'],'version':item['version'],'content':content}


def handoff(db, root, scope, event, evidence, room, agent, title, created):
    contract = json.loads(scope['contract'])
    if db.execute('SELECT 1 FROM episode_promotion_bindings WHERE release=? AND event=?', (scope['release'], event)).fetchone():
        return
    studio.scope(db, {'work': scope['work'], 'room': room, 'agent': agent})
    job = company.make_job(db, {'work': scope['work'], 'room': room, 'agent': agent, 'title': title,
        'brief': NOTICE, 'due': datetime.now(ZoneInfo(contract['timezone'])).date().isoformat(), 'route': 'meczup', 'explicit_room': True,
        'origin': 'GEL-023 · bölüm olayı', 'review_criteria': 'Gerçek kaynak, hedef diller, olay ve takvim önerilerini karşılaştır. Taslak yayın veya uzman kalite kabulü değildir.'})
    package = episodes.require_package(db, root, scope['work'], contract['package'])
    outputs = [context_artifact(item) for item in package['artifacts']
               if item['content']['kind'] in ('metadata', 'social', 'promotion', 'cut', 'subtitle')]
    body = {'event': event, 'release': scope['release'], 'package': contract['package'],
        'package_sha256': contract['package_sha256'], 'languages': contract['languages'],
        'source_artifacts': outputs, 'evidence': evidence,
        'calendar_proposals': [{'after_public_hours': hours, 'purpose': purpose} for hours, purpose in
             ((0, 'Bölüm duyurusu'), (24, 'Altyazılı kesit ve hedef dil uyumu'), (72, 'Topluluk geri bildirimi için hazırlık'))],
        'human_review': 'not_a_delivery', 'expert_output': 'pending', 'external_actions': False, 'notice': NOTICE}
    output = projects.save_file(db, root, scope['work'], 'organik-tanitim-' + event.split(':')[0] + '.json', episodes.canonical(body).encode(), room, agent)
    created.append(output['asset'])
    # An event dossier is task input, not an expert's completed work. Keep the
    # job open; only actual agent output may create a reviewed delivery later.
    source = {**evidence, 'dossier': {'asset': output['asset'], 'name': output['name'], 'sha256': output['sha256']}}
    db.execute('UPDATE company_jobs SET brief=? WHERE id=?',
        (NOTICE + '\nYerel kaynak dosyası: ' + output['asset'] + '\nSHA-256: ' + output['sha256'] +
         '\nBu dosya görev girdisidir. Uzman çalışma ve teslimi henüz üretilmedi.', job))
    db.execute('INSERT INTO episode_promotion_bindings VALUES(?,?,?,?)', (scope['release'], event, job, episodes.canonical(source)))
    marketing.event(db, scope['campaign'], 'Bölüm olayı · oda hazırlık girdisi', event + ' · iş ' + job)


def cycle(database, root, stop=None):
    if stop is not None and stop.is_set():
        return {'kind': 'stopped'}
    with database() as db:
        db.execute('BEGIN IMMEDIATE')
        row = db.execute("SELECT * FROM episode_promotion_scopes WHERE state='active' ORDER BY checked,created,id LIMIT 1").fetchone()
        if not row:
            return {'kind': 'idle'}
        scope = dict(row)
        created = []
        db.execute('SAVEPOINT promotion_event')
        try:
            contract = json.loads(scope['contract'])
            if contract['expires'] <= studio.stamp():
                db.execute("UPDATE episode_promotion_scopes SET state='expired' WHERE id=?", (scope['id'],))
                db.execute('RELEASE promotion_event')
                return {'kind': 'expired'}
            current = release_scope(db, root, scope['work'], scope['release'])
            if any(current[key] != contract[key] for key in current):
                raise ValueError('Organik tanıtımın kaynak kapsamı değişti.')
            campaign = db.execute('SELECT status FROM campaigns WHERE id=?', (scope['campaign'],)).fetchone()
            if not campaign or campaign[0] != 'Plan onaylandı':
                raise ValueError('Organik kampanya etkin değil.')
            handoff(db, root, scope, 'package', {'package': contract['package']}, 'marketing', 'Kampanya Stratejisti', 'Bölümün organik tanıtım hazırlığı', created)
            for item in contract['entries']:
                proof = public_proof(db, item)
                if not proof:
                    continue
                handoff(db, root, scope, 'public:' + item['publication'], proof, 'social', 'Sosyal Medya Koordinatörü', 'Yayımlanan bölümün çok dilli sosyal hazırlığı', created)
                feedback = db.execute("SELECT * FROM episode_feedback WHERE publication=? AND state='delivered'", (item['publication'],)).fetchone()
                if feedback:
                    checks = list(db.execute("SELECT * FROM episode_feedback_checks WHERE publication=? AND state='ready'", (item['publication'],)))
                    if not checks:
                        continue
                    evidence = []
                    for check in checks:
                        asset = projects.asset(db, root, scope['work'], check['report'])
                        if asset['sha256'] != check['report_sha256']:
                            raise ValueError('Tanıtımın ölçüm kanıtı değişti.')
                        report = json.loads((root / asset['id']).read_bytes())
                        if report.get('publication') != item['publication'] or report.get('package') != contract['package'] or report.get('measurement', {}).get('video') != proof['video'] or report['measurement'].get('account') != proof['account']:
                            raise ValueError('Ölçümün bölüm/video/hesap kaynağı eşleşmiyor.')
                        evidence.append({'days': check['days'], 'asset': asset['id'], 'sha256': asset['sha256']})
                    handoff(db, root, scope, 'measurement:' + item['publication'], {**proof, 'measurements': evidence, 'analysis_job': feedback['job'], 'human_review': 'pending'},
                        'marketing', 'Kampanya Stratejisti', 'Bölüm ölçümünden sonraki organik deneme', created)
            db.execute('RELEASE promotion_event')
            db.execute('UPDATE episode_promotion_scopes SET checked=? WHERE id=?', (studio.stamp(), scope['id']))
            return {'kind': 'checked', 'scope': scope['id']}
        except (ValueError, OSError, KeyError, TypeError) as exc:
            db.execute('ROLLBACK TO promotion_event');db.execute('RELEASE promotion_event')
            for identity in created:
                (root / identity).unlink(missing_ok=True)
            db.execute("UPDATE episode_promotion_scopes SET state='blocked',error=?,checked=? WHERE id=?", (str(exc)[:500], studio.stamp(), scope['id']))
            return {'kind': 'blocked', 'scope': scope['id'], 'error': str(exc)}


def execute(db, data, root, secret):
    action = data.get('action')
    if action == 'preview':
        return preview(db, root, data, secret)
    if action == 'approve':
        return approve(db, root, data, secret)
    if action == 'cancel':
        value = status(db, studio.field(data, 'work', 32), studio.field(data, 'scope', 32))
        if data.get('confirmed') is not True:
            raise ValueError('Gelecekteki yerel tanıtım işlerini durdurma kararını doğrula.')
        db.execute("UPDATE episode_promotion_scopes SET state='cancelled' WHERE id=?", (value['id'],))
        return status(db, value['work'], value['id'])
    raise ValueError('Organik tanıtım işlemini seç.')
