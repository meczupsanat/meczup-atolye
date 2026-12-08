"""Versioned multilingual episode artifacts on existing work/assets.

No network calls or publication. Reviews, a local package decision and remote
platform visibility are distinct records. Dependencies are checked from bytes.
"""
from datetime import datetime, timedelta, timezone
import hashlib
import hmac
import io
import json
import re
from zipfile import ZipFile, ZIP_DEFLATED
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import project_center as projects
import production_quality
import workspace_tools as studio

KINDS = ('metadata', 'subtitle', 'dub', 'cut', 'thumbnail', 'social', 'translation', 'promotion')
ROLES = ('master', 'transcript', 'timing', 'cover')
PLATFORMS = ('YouTube', 'Instagram', 'TikTok', 'X')


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'))


def digest(value):
    return hashlib.sha256(canonical(value).encode()).hexdigest()


def initialize(db):
    db.executescript('''
      CREATE TABLE IF NOT EXISTS episode_plan_versions(
        work TEXT NOT NULL,version INTEGER NOT NULL,content TEXT NOT NULL,
        created TEXT NOT NULL,PRIMARY KEY(work,version));
      CREATE TABLE IF NOT EXISTS episode_artifacts(
        id TEXT PRIMARY KEY,work TEXT NOT NULL,slot TEXT NOT NULL,version INTEGER NOT NULL,
        content TEXT NOT NULL,dependencies TEXT NOT NULL,created TEXT NOT NULL,
        UNIQUE(work,slot,version));
      CREATE TABLE IF NOT EXISTS episode_artifact_reviews(
        artifact TEXT NOT NULL,version INTEGER NOT NULL,fingerprint TEXT NOT NULL,
        reviewer TEXT NOT NULL,verdict TEXT NOT NULL,note TEXT NOT NULL,created TEXT NOT NULL,
        PRIMARY KEY(artifact,version));
      CREATE TABLE IF NOT EXISTS episode_package_previews(
        id TEXT PRIMARY KEY,work TEXT NOT NULL,content TEXT NOT NULL,created TEXT NOT NULL);
      CREATE TABLE IF NOT EXISTS episode_packages(
        id TEXT PRIMARY KEY,work TEXT NOT NULL,content TEXT NOT NULL,sha256 TEXT NOT NULL,
        approved TEXT NOT NULL);
      CREATE TABLE IF NOT EXISTS episode_package_exports(
        asset TEXT PRIMARY KEY,package TEXT NOT NULL);
      CREATE TABLE IF NOT EXISTS episode_publication_bindings(
        publication TEXT PRIMARY KEY,package TEXT NOT NULL);
    ''')


def language(value):
    if not isinstance(value, str) or not re.fullmatch(r'[a-z]{2,3}(?:-[A-Za-z0-9]{2,8})*', value):
        raise ValueError('Geçerli dil etiketi seç: tr, en, de veya pt-BR gibi.')
    return value


def plan_fingerprint(db, work):
    return digest(plan(db, work))


def require_plan(db, work, expected):
    if expected is not None and expected != plan_fingerprint(db, work):
        raise ValueError('Bölümün kaynak/dil planı değişti. Güncel kapsamı yeniden hazırla.')


def model_context(db, work, root, *, include_text=False):
    contract = plan(db, work)
    if not contract: return None
    result = {'plan':contract, 'source_text_shared':False,
              'instruction':'Hedef dil başlık/açıklaması için metadata, altyazı için subtitle türünde episode_draft aracı kullan. '
                'Özgün güfteyi değiştirme. Her hedef dil ayrı çıktı; modelin dil kalitesi insan denetimi bekler. '
                'Dublaj üretme veya izin beyanı uydurma. Bölüm paketini kullanıcı kararı olmadan onaylama.'}
    result['tool_arguments'] = {'tool':'episode_draft', 'args':{'kind':'metadata veya subtitle veya social veya translation veya promotion',
        'language':'seçili dil etiketi', 'platform':'ortak çıktı için boş', 'version':'bu dil slotunun mevcut sürümü, yoksa 0',
        'title':'metadata başlığı', 'description':'metadata açıklaması', 'srt_text':'subtitle için kaynak zamanlarını koruyan UTF-8 SRT',
        'body':'social/translation/promotion metni'}}
    result['existing_artifacts'] = [{'id':row['id'], 'slot':row['slot'], 'version':row['version'],
                                    'stale':freshness(db, root, row)['stale']} for row in latest(db, work)] if root is not None else []
    if include_text:
        result['source_texts'] = []
        for role in ('transcript', 'timing'):
            source = contract['sources'].get(role)
            if not source: continue
            actual = projects.asset(db, root, work, source['asset'], 64 * 1024)
            if actual['sha256'] != source['sha256']: raise ValueError('Modele seçilen bölüm metninin sürümü değişti.')
            result['source_texts'].append({'role':role, 'sha256':actual['sha256'],
                                         'text':(root / actual['id']).read_bytes().decode('utf-8-sig')})
        if not result['source_texts']: raise ValueError('Bölümde modele dahil edilecek kaynak metin/SRT bulunmuyor.')
        result['source_text_shared'] = True
    return result


def plan(db, work):
    studio.work_row(db, work)
    row = db.execute('SELECT * FROM episode_plan_versions WHERE work=? ORDER BY version DESC LIMIT 1', (work,)).fetchone()
    return {**json.loads(row['content']), 'version':row['version']} if row else None


def media_duration(db, root, work, identity):
    import local_studio_tools as tools
    record = projects.asset(db, root, work, identity, 256 * 1024 * 1024)
    path = root / record['id']
    if record['name'].lower().endswith('.wav'):
        duration = tools.inspect_audio(path)['duration_ms']
    else:
        report = tools.probe(path)
        if not any(row.get('codec_type') in ('audio', 'video') for row in report.get('streams', [])):
            raise ValueError('Kaynakta doğrulanmış ses veya video akışı bulunamadı.')
        duration = round(float(report.get('format', {}).get('duration', 0)) * 1000)
    if not 0 < duration <= 7200000:
        raise ValueError('Bölüm süresi 0–7200 saniye arasında olmalı.')
    return record, duration


def save_plan(db, data, root):
    work = studio.field(data, 'work', 32)
    previous = plan(db, work)
    if type(data.get('version', 0)) is not int or data.get('version', 0) != (previous['version'] if previous else 0):
        raise ValueError('Bölüm planı değişti. Güncel sürümü aç.')
    languages = data.get('languages', ['tr', 'en'])
    if not isinstance(languages, list) or not 2 <= len(languages) <= 12:
        raise ValueError('Bölüm için 2–12 dil seç.')
    languages = [language(value) for value in languages]
    if len({value.casefold() for value in languages}) != len(languages):
        raise ValueError('Dil etiketleri yinelenemez.')
    original = language(data.get('source_language', languages[0]))
    if original not in languages:
        raise ValueError('Kaynak dili yayın dilleri arasında bulunmalı.')
    dubbing = data.get('dubbing_languages', [])
    if not isinstance(dubbing, list) or any(not isinstance(value, str) for value in dubbing) or len(dubbing) != len(set(dubbing)) or any(value not in languages or value == original for value in dubbing):
        raise ValueError('Dublaj dillerini seçili hedef dillerden belirle.')
    if dubbing:
        import dubbing_studio  # S11: dublaj proje ayarına bağlı
        state = dubbing_studio.setting(db, work)
        if not state['enabled']:
            raise ValueError('Bu eserde dublaj kapalı (' + state['line'] + '); dublaj dili seçilemez.')
    sources = data.get('sources', {})
    if not isinstance(sources, dict) or set(sources) - set(ROLES) or not sources.get('master'):
        raise ValueError('En az gerçek kaynak master dosyasını seç.')
    pinned = {}
    for role, identity in sources.items():
        if not identity:
            continue
        record = projects.asset(db, root, work, identity, 256 * 1024 * 1024)
        pinned[role] = {'asset':record['id'], 'sha256':record['sha256'], 'name':record['name'], 'bytes':record['size']}
    _, duration = media_duration(db, root, work, sources['master'])
    if 'timing' in pinned:
        production_quality.check_srt((root / pinned['timing']['asset']).read_bytes(), duration)
    if 'transcript' in pinned:
        record = projects.asset(db, root, work, pinned['transcript']['asset'], 256 * 1024)
        if not record['name'].lower().endswith(('.txt', '.md', '.srt', '.vtt')):
            raise ValueError('Kaynak metin için UTF-8 TXT/MD/SRT/VTT seç.')
        (root / record['id']).read_bytes().decode('utf-8-sig')
    timezone_name = studio.field(data, 'timezone', 100, False) or 'Europe/Istanbul'
    try: ZoneInfo(timezone_name)
    except (ZoneInfoNotFoundError, ValueError): raise ValueError('Geçerli saat dilimi seç.') from None
    targets = data.get('platforms', ['YouTube'])
    if not isinstance(targets, list) or not targets or len(targets) > 4 or any(value not in PLATFORMS for value in targets) or len(set(targets)) != len(targets):
        raise ValueError('Desteklenen hedef platformları tekil seç.')
    glossary = data.get('glossary', [])
    if not isinstance(glossary, list) or len(glossary) > 100 or any(not isinstance(row, dict) for row in glossary):
        raise ValueError('Terim sözlüğü en çok 100 eşleme olabilir.')
    glossary = [{'source':studio.field(row, 'source', 120), 'target':studio.field(row, 'target', 120),
                 'language':language(row.get('language'))} for row in glossary]
    if any(row['language'] not in languages for row in glossary):
        raise ValueError('Terim dili bölümün seçili dillerinden olmalı.')
    content = {'work':work, 'title':studio.field(data, 'title', 180), 'sources':pinned,
               'source_language':original, 'languages':languages, 'dubbing_languages':dubbing,
               'duration_ms':duration, 'platforms':targets, 'timezone':timezone_name,
               'series':studio.field(data, 'series', 180, False),
               'audience':studio.field(data, 'audience', 1200, False),
               'brand_tone':studio.field(data, 'brand_tone', 1200, False), 'glossary':glossary}
    if previous and {k:v for k,v in previous.items() if k != 'version'} == content:
        return previous
    version = (previous['version'] if previous else 0) + 1
    db.execute('INSERT INTO episode_plan_versions VALUES(?,?,?,?)', (work, version, canonical(content), studio.stamp()))
    return {**content, 'version':version}


def glossary_hash(contract, tag):
    return digest([row for row in contract['glossary'] if row['language'] == tag])


def latest(db, work):
    return [dict(row) for row in db.execute('''SELECT a.* FROM episode_artifacts a
        WHERE a.work=? AND a.version=(SELECT MAX(b.version) FROM episode_artifacts b WHERE b.work=a.work AND b.slot=a.slot)
        ORDER BY a.slot''', (work,))]


def artifact(db, identity, work):
    row = db.execute('SELECT * FROM episode_artifacts WHERE id=? AND work=?', (identity, work)).fetchone()
    if not row: raise ValueError('Çıktı bu bölüme ait değil.')
    return dict(row)


def cached_asset(db, root, work, identity, cache):
    key=(work,identity)
    if key not in cache: cache[key]=projects.asset(db,root,work,identity,256*1024*1024)
    return cache[key]


def freshness(db, root, row, *, current=None, visited=None, file_cache=None):
    current = current or plan(db, row['work'])
    file_cache={} if file_cache is None else file_cache
    visited = set(visited or ())
    if row['id'] in visited or len(visited) >= 40:
        raise ValueError('Bölüm bağımlılığı döngülü veya çok derin.')
    visited.add(row['id'])
    content = json.loads(row['content'])
    reasons = []
    if not current or content['language'] not in current['languages'] or (content['platform'] and content['platform'] not in current['platforms']):
        reasons.append('Dil/platform güncel bölüm kapsamında değil.')
    for dep in json.loads(row['dependencies']):
        if dep['type'] == 'source':
            now = current['sources'].get(dep['role']) if current else None
            if now != dep['value']:
                reasons.append('Kaynak sürümü değişti: ' + dep['role'])
            elif now:
                try:
                    actual = cached_asset(db, root, row['work'], now['asset'], file_cache)
                    if actual['sha256'] != now['sha256']: reasons.append('Kaynak dosyanın içeriği değişti: ' + dep['role'])
                except (ValueError, OSError): reasons.append('Kaynak dosya okunamadı: ' + dep['role'])
        elif dep['type'] == 'creative':
            if projects.creative_preferences(db, row['work']) != dep['value']:
                reasons.append('Yaratıcı tercih sürümü değişti.')
        elif dep['type'] == 'glossary':
            if not current or glossary_hash(current, content['language']) != dep['sha256']:
                reasons.append('Bu dilin onaylı terim sözlüğü değişti.')
        elif dep['type'] == 'artifact':
            linked = artifact(db, dep['id'], row['work'])
            newest = db.execute('SELECT id FROM episode_artifacts WHERE work=? AND slot=? ORDER BY version DESC LIMIT 1', (row['work'], linked['slot'])).fetchone()
            if not newest or newest['id'] != linked['id'] or freshness(db, root, linked, current=current, visited=visited,file_cache=file_cache)['stale']:
                reasons.append('Bağlı çıktı güncel değil: ' + linked['slot'])
            reviewed = db.execute('SELECT version,verdict FROM episode_artifact_reviews WHERE artifact=? ORDER BY version DESC LIMIT 1', (linked['id'],)).fetchone()
            if not reviewed or reviewed['verdict'] != 'approved' or reviewed['version'] != dep.get('review_version'):
                reasons.append('Bağlı çıktının inceleme kararı değişti: ' + linked['slot'])
    if content.get('file'):
        try:
            actual = cached_asset(db, root, row['work'], content['file']['asset'], file_cache)
            if actual['sha256'] != content['file']['sha256']: reasons.append('Çıktı dosyası değişti.')
        except (ValueError, OSError): reasons.append('Çıktı dosyası okunamadı.')
    return {'stale':bool(reasons), 'reasons':list(dict.fromkeys(reasons)),
            'fingerprint':digest({'content':content, 'dependencies':json.loads(row['dependencies'])})}


def save_artifact(db, data, root):
    work = studio.field(data, 'work', 32); contract = plan(db, work)
    if not contract: raise ValueError('Önce bölümün kaynak ve dil planını kaydet.')
    kind = studio.field(data, 'kind', 30); tag = language(data.get('language'))
    platform = studio.field(data, 'platform', 30, False)
    if kind not in KINDS or tag not in contract['languages'] or (platform and platform not in contract['platforms']):
        raise ValueError('Güncel planın çıktı türü/dil/platformunu seç.')
    slot = ':'.join((kind, tag, platform))
    old = db.execute('SELECT version FROM episode_artifacts WHERE work=? AND slot=? ORDER BY version DESC LIMIT 1', (work, slot)).fetchone()
    if type(data.get('version', 0)) is not int or data.get('version', 0) != (old['version'] if old else 0):
        raise ValueError('Dil çıktısının sürümü değişti. Güncel kaydı aç.')
    source_roles = {'master', 'creative'} if kind in ('subtitle', 'dub', 'cut') else {'creative'}
    if kind in ('metadata', 'social', 'translation', 'promotion', 'dub', 'subtitle'):
        source_roles.add('transcript' if 'transcript' in contract['sources'] else 'master')
    if kind == 'subtitle' and 'timing' in contract['sources']: source_roles.add('timing')
    if kind == 'thumbnail': source_roles.add('cover' if 'cover' in contract['sources'] else 'master')
    extra_roles = data.get('source_roles', [])
    if not isinstance(extra_roles, list) or any(value not in contract['sources'] for value in extra_roles):
        raise ValueError('Ek bağımlılıklar bu bölümün kaynaklarından olmalı.')
    source_roles.update(extra_roles)
    dependencies = [{'type':'creative', 'value':projects.creative_preferences(db, work)}]
    dependencies += [{'type':'source', 'role':role, 'value':contract['sources'][role]} for role in sorted(source_roles - {'creative'})]
    dependencies.append({'type':'glossary', 'sha256':glossary_hash(contract, tag)})
    inputs = data.get('input_artifacts', [])
    if not isinstance(inputs, list) or len(inputs) > 16 or any(not isinstance(value, str) for value in inputs) or len(set(inputs)) != len(inputs):
        raise ValueError('En çok 16 tekil bağlı dil çıktısı seç.')
    for identity in inputs:
        linked = artifact(db, identity, work)
        if linked['slot'] == slot: raise ValueError('Çıktı kendi önceki slotuna bağımlı olamaz.')
        if freshness(db, root, linked, current=contract)['stale']:
            raise ValueError('Güncelliğini kaybetmiş çıktı yeni türeve bağlanamaz.')
        newest = db.execute('SELECT id FROM episode_artifacts WHERE work=? AND slot=? ORDER BY version DESC LIMIT 1', (work, linked['slot'])).fetchone()
        if newest['id'] != identity: raise ValueError('Bağlı çıktının son sürümünü seç.')
        reviewed = db.execute('SELECT version,verdict FROM episode_artifact_reviews WHERE artifact=? ORDER BY version DESC LIMIT 1', (identity,)).fetchone()
        if not reviewed or reviewed['verdict'] != 'approved': raise ValueError('Bağlı çıktının incelemesini önce tamamla.')
        dependencies.append({'type':'artifact', 'id':identity, 'review_version':reviewed['version']})
    text = {key:studio.field(data, key, size, False) for key, size in
            (('title', 100), ('description', 5000), ('body', 12000), ('cover_text', 180), ('credits', 2000))}
    if kind == 'metadata' and (not text['title'] or not text['description']):
        raise ValueError('Her dil için başlık ve açıklama gerekli.')
    if kind in ('social', 'translation', 'promotion') and not text['body']:
        raise ValueError('Bu dil çıktısı için metin gerekli.')
    content = {'kind':kind, 'language':tag, 'platform':platform, **text, 'file':None, 'technical':{}}
    if kind=='translation' and data.get('asset'):
        record=projects.asset(db,root,work,data['asset'],512*1024)
        if not record['name'].lower().endswith('.txt'):raise ValueError('Uzun çeviri için UTF-8 metin dosyası seç.')
        (root/record['id']).read_bytes().decode('utf-8-sig')
        content['file']={k:record[v] for k,v in (('asset','id'),('sha256','sha256'),('name','name'),('bytes','size'))}
    if kind in ('subtitle', 'dub', 'cut', 'thumbnail'):
        record = projects.asset(db, root, work, data.get('asset'), 256 * 1024 * 1024)
        content['file'] = {k:record[v] for k,v in (('asset','id'), ('sha256','sha256'), ('name','name'), ('bytes','size'))}
        if kind == 'subtitle':
            if not record['name'].lower().endswith('.srt'): raise ValueError('Bu sürümde UTF-8 SRT altyazı seç.')
            content['technical'] = production_quality.check_srt((root / record['id']).read_bytes(), contract['duration_ms'])
        elif kind == 'dub':
            if tag not in contract['dubbing_languages']: raise ValueError('Bu dilde dublaj plan kapsamında seçilmemiş.')
            content['voice_source'] = studio.field(data, 'voice_source', 600)
            content['voice_permission'] = studio.field(data, 'voice_permission', 1200)
            content['performance'] = studio.field(data, 'performance', 20)
            if content['performance'] not in ('spoken', 'sung'): raise ValueError('Konuşma dublajı veya çevrilmiş şarkı icrasını açıkça seç.')
            _, duration = media_duration(db, root, work, record['id'])
            content['technical'] = {'duration_ms':duration, 'master_duration_ms':contract['duration_ms'],
                                    'difference_ms':duration - contract['duration_ms'], 'alignment':'human_review_required'}
        elif kind == 'thumbnail':
            if not record['name'].lower().endswith(('.png', '.jpg', '.jpeg', '.webp')): raise ValueError('Kapak için yerel görsel dosyası seç.')
            content['technical'] = {'image_and_readability':'human_review_required'}
        else:
            if not record['name'].lower().endswith(('.mp4', '.webm', '.mov', '.mkv')): raise ValueError('Kesit için gerçek video dosyası seç.')
            _, duration = media_duration(db, root, work, record['id'])
            content['technical'] = {'duration_ms':duration, 'meaning_and_safe_text_area':'human_review_required'}
    identity = studio.identifier(); version = (old['version'] if old else 0) + 1
    db.execute('INSERT INTO episode_artifacts VALUES(?,?,?,?,?,?,?)',
               (identity, work, slot, version, canonical(content), canonical(dependencies), studio.stamp()))
    return {'id':identity, 'slot':slot, 'version':version, 'state':'review_required', 'content':content}


def review(db, data, root):
    work = studio.field(data, 'work', 32)
    row = artifact(db, studio.field(data, 'artifact', 32), work)
    checked = freshness(db, root, row)
    if checked['stale']: raise ValueError('Güncel olmayan dil çıktısı onaylanamaz: ' + '; '.join(checked['reasons']))
    newest = db.execute('SELECT id FROM episode_artifacts WHERE work=? AND slot=? ORDER BY version DESC LIMIT 1', (work, row['slot'])).fetchone()
    if newest['id'] != row['id']: raise ValueError('Dil çıktısının son sürümünü incele.')
    verdict = studio.field(data, 'verdict', 30)
    if verdict not in ('approved', 'changes_requested'): raise ValueError('İnceleme kararını seç.')
    reviewer = studio.field(data, 'reviewer', 180); note = studio.field(data, 'note', 3000)
    count = db.execute('SELECT COUNT(*) FROM episode_artifact_reviews WHERE artifact=?', (row['id'],)).fetchone()[0]
    db.execute('INSERT INTO episode_artifact_reviews VALUES(?,?,?,?,?,?,?)',
               (row['id'], count + 1, checked['fingerprint'], reviewer, verdict, note, studio.stamp()))
    result = {'artifact':row['id'], 'verdict':verdict, 'review_version':count + 1}
    if verdict == 'approved' and data.get('_defer_freeze') is not True:  # toplu kabul en sonda bir kez sabitler
        frozen = freeze_when_ready(db, work, root)
        if frozen: result['package'] = frozen
    return result


def freeze_when_ready(db, work, root):
    """M17-c3 (sahip, 8 Aralık): son dil çıktısı da onaylanınca yerel paket kendiliğinden sabitlenir. Yerel ve
    maliyetsizdir; yayın ya da ücretli üretim başlatmaz. Aynı içerik ikinci kez sabitlenmez."""
    if not listing(db, work, root)['ready']:
        return None
    content = bundle_content(db, work, root); sha = digest(content)
    same = db.execute('SELECT id FROM episode_packages WHERE work=? AND sha256=?', (work, sha)).fetchone()
    if same: return same['id']
    identity = studio.identifier()
    db.execute('INSERT INTO episode_packages VALUES(?,?,?,?,?)', (identity, work, canonical(content), sha, studio.stamp()))
    return identity


def listing(db, work, root):
    contract = plan(db, work); items = [];file_cache={}
    for row in latest(db, work):
        checked = freshness(db, root, row, current=contract,file_cache=file_cache)
        reviewed = db.execute('SELECT * FROM episode_artifact_reviews WHERE artifact=? ORDER BY version DESC LIMIT 1', (row['id'],)).fetchone()
        approved = bool(reviewed and reviewed['verdict'] == 'approved' and reviewed['fingerprint'] == checked['fingerprint'] and not checked['stale'])
        items.append({**row, 'content':json.loads(row['content']), 'dependencies':json.loads(row['dependencies']),
                      **checked, 'review':dict(reviewed) if reviewed else None,
                      'state':'stale' if checked['stale'] else 'approved' if approved else 'review_required'})
    blockers = []
    if not contract: blockers.append('Bölüm kaynak ve dil planı eksik.')
    else:
        for role, source in contract['sources'].items():
            try:
                if cached_asset(db, root, work, source['asset'], file_cache)['sha256'] != source['sha256']:
                    blockers.append('Kaynak dosya değişmiş: ' + role)
            except (ValueError, OSError): blockers.append('Kaynak dosya okunamadı: ' + role)
        for tag in contract['languages']:
            for kind in ('metadata', 'subtitle') + (('dub',) if tag in contract['dubbing_languages'] else ()):
                matches = [item for item in items if item['content']['kind'] == kind and item['content']['language'] == tag and not item['content']['platform']]
                if not matches or matches[0]['state'] != 'approved': blockers.append(tag + ' · güncel ve incelenmiş ' + kind + ' eksik.')
    packages = [dict(row) for row in db.execute('SELECT id,sha256,approved FROM episode_packages WHERE work=? ORDER BY approved DESC', (work,))]
    return {'plan':contract, 'artifacts':items, 'ready':not blockers, 'blockers':blockers, 'packages':packages,
            'notice':'Hazırlanan dil dosyası, platforma yüklenmiş veya kamuya yayımlanmış içerik değildir.'}


def bundle_content(db, work, root):
    state = listing(db, work, root)
    if not state['ready']: raise ValueError('Bölüm paketi hazır değil: ' + '; '.join(state['blockers']))
    # Stale optional variants never silently enter an otherwise ready package.
    selected = [item for item in state['artifacts'] if item['state'] == 'approved']
    return {'schema':1, 'kind':'multilingual-episode', 'work':work, 'plan':state['plan'],
            'creative_preferences':projects.creative_preferences(db, work),
            'artifacts':[{k:item[k] for k in ('id', 'slot', 'version', 'content', 'dependencies', 'review', 'fingerprint')} for item in selected],
            'platform_state':{p:{tag:'prepared_only' for tag in state['plan']['languages']} for p in state['plan']['platforms']},
            'external_effect':False}


def preview(db, data, root, secret):
    work = studio.field(data, 'work', 32); identity = studio.field(data, 'request_id', 32)
    state = listing(db, work, root)
    if not state['ready']: return {**state, 'approval':None}
    content = bundle_content(db, work, root)
    prepared = {'id':identity, 'work':work, 'bundle':content, 'sha256':digest(content)}
    db.execute('INSERT OR REPLACE INTO episode_package_previews VALUES(?,?,?,?)', (identity, work, canonical(prepared), studio.stamp()))
    approval = hmac.new(secret.encode(), canonical(prepared).encode(), 'sha256').hexdigest()
    return {'ready':True, **prepared, 'approval':approval, 'notice':'Bu karar yerel bölüm paketini sabitler. Hesapta yayın veya ücretli üretim başlatmaz.'}


def approve(db, data, root, secret):
    work = studio.field(data, 'work', 32); identity = studio.field(data, 'preview', 32)
    row = db.execute('SELECT * FROM episode_package_previews WHERE id=? AND work=?', (identity, work)).fetchone()
    if not row or datetime.fromisoformat(row['created']) < datetime.now(timezone.utc) - timedelta(minutes=15):
        raise ValueError('Güncel bölüm önizlemesini yeniden aç.')
    prepared = json.loads(row['content'])
    signature = hmac.new(secret.encode(), canonical(prepared).encode(), 'sha256').hexdigest()
    if data.get('confirmed') is not True or not hmac.compare_digest(str(data.get('approval', '')), signature):
        raise ValueError('Bölüm paketinin kaynak/dil/inceleme kapsamını onayla.')
    if digest(bundle_content(db, work, root)) != prepared['sha256']:
        raise ValueError('Bölüm paketi önizlemeden sonra değişti.')
    old = db.execute('SELECT sha256 FROM episode_packages WHERE id=?', (identity,)).fetchone()
    if old and old['sha256'] != prepared['sha256']: raise ValueError('Bölüm paket kimliği farklı içerikle kullanıldı.')
    # M17-c3: aynı içerik son incelemeyle kendiliğinden sabitlendiyse o paket döner; ikinci kopya yazılmaz.
    same = db.execute('SELECT id FROM episode_packages WHERE work=? AND sha256=? AND id!=?', (work, prepared['sha256'], identity)).fetchone()
    if same and not old: identity = same['id']
    if not same or old:
        db.execute('INSERT OR IGNORE INTO episode_packages VALUES(?,?,?,?,?)',
                   (identity, work, canonical(prepared['bundle']), prepared['sha256'], studio.stamp()))
    return {'package':identity, 'sha256':prepared['sha256'], 'state':'prepared_approved', 'external_effect':False}


def require_package(db, root, work, identity):
    row = db.execute('SELECT * FROM episode_packages WHERE id=? AND work=?', (identity, work)).fetchone()
    if not row: raise ValueError('Bu bölümün onaylı yerel paketini seç.')
    if digest(bundle_content(db, work, root)) != row['sha256']:
        raise ValueError('Onaylı bölüm paketi güncelliğini kaybetti. Yeniden önizle.')
    return json.loads(row['content'])


def managed_asset(db, work, identity):
    if not work or not identity or not db.execute("SELECT 1 FROM sqlite_master WHERE name='episode_plan_versions'").fetchone():
        return False
    for row in db.execute('SELECT content FROM episode_plan_versions WHERE work=?', (work,)):
        if any(source['asset'] == identity for source in json.loads(row['content'])['sources'].values()): return True
    for row in db.execute('SELECT content FROM episode_artifacts WHERE work=?', (work,)):
        if (json.loads(row['content']).get('file') or {}).get('asset') == identity: return True
    return False


def asset_package(db, root, work, identity):
    if not managed_asset(db, work, identity): return None
    state = listing(db, work, root)
    for row in state['packages']:
        try: content = require_package(db, root, work, row['id'])
        except (ValueError, OSError): continue
        files = {source['asset'] for source in content['plan']['sources'].values()}
        files.update(item['content']['file']['asset'] for item in content['artifacts'] if item['content'].get('file'))
        if identity in files: return row['id']
    raise ValueError('Bu bölüm dosyası için güncel ve incelenmiş dil paketini önce sabitle.')


def bind_publication(db, root, publication, work, identity):
    package = asset_package(db, root, work, identity)
    if package:
        db.execute('INSERT INTO episode_publication_bindings VALUES(?,?)', (publication, package))


def require_publication(db, root, entry):
    import promotion_production
    promotion_production.require_publication(db,root,entry)
    if not db.execute("SELECT 1 FROM sqlite_master WHERE name='episode_publication_bindings'").fetchone(): return
    row = db.execute('SELECT package FROM episode_publication_bindings WHERE publication=?', (entry['id'],)).fetchone()
    if row:
        require_package(db, root, entry['work'], row['package'])
    elif managed_asset(db, entry['work'], entry['asset']):
        raise ValueError('Eski yayın taslağı bu bölümün dil paketine bağlı değil. Güncel kapsamla taslağı yeniden hazırla.')


def export(db, data, root):
    work = studio.field(data, 'work', 32); identity = studio.field(data, 'package', 32)
    content = require_package(db, root, work, identity)
    files = {item['content']['file']['asset']:item['content']['file'] for item in content['artifacts'] if item['content'].get('file')}
    files.update({row['asset']:row for row in content['plan']['sources'].values()})
    if sum(row['bytes'] for row in files.values()) > 256 * 1024 * 1024:
        raise ValueError('Yerel bölüm ZIP paketi 256 MB sınırını aşıyor.')
    output = io.BytesIO()
    with ZipFile(output, 'w', ZIP_DEFLATED) as zipped:
        zipped.writestr('manifest.json', json.dumps(content, ensure_ascii=False, indent=2))
        for source in files.values():
            record = projects.asset(db, root, work, source['asset'], 256 * 1024 * 1024)
            if record['sha256'] != source['sha256']: raise ValueError('Bölüm dosyası dışa aktarmadan önce değişti.')
            copied=hashlib.sha256();size=0
            with (root / record['id']).open('rb') as source_stream, zipped.open('files/' + record['id'],'w') as destination:
                for block in iter(lambda:source_stream.read(1024*1024),b''):
                    destination.write(block);copied.update(block);size+=len(block)
            if copied.hexdigest()!=source['sha256'] or size!=source['bytes']:
                raise ValueError('Bölüm dosyası ZIP yazımı sırasında değişti. Paket kaydedilmedi.')
        for item in content['artifacts']:
            if item['content']['kind'] == 'metadata':
                zipped.writestr('metadata/' + item['content']['language'] + ('-' + item['content']['platform'] if item['content']['platform'] else '') + '.json',
                                json.dumps(item['content'], ensure_ascii=False, indent=2))
    saved = projects.save_file(db, root, work, 'cok-dilli-bolum.zip', output.getvalue())
    db.execute('INSERT INTO episode_package_exports VALUES(?,?)', (saved['asset'], identity))
    return saved


def draft(db, data, root, *, room, agent):
    """A model may write drafts, never certify quality, voice rights or approval."""
    require_plan(db, data['work'], data.get('_episode_plan_sha256'))
    if data.get('kind') not in ('metadata', 'subtitle', 'social', 'translation', 'promotion'):
        raise ValueError('Modelin bölüm aracı yalnız metin/altyazı taslağı oluşturabilir.')
    values = dict(data)
    if values['kind'] == 'subtitle':
        text = studio.field(values, 'srt_text', 256 * 1024)
        contract = plan(db, data['work'])
        if not contract: raise ValueError('Bölüm planı eksik.')
        production_quality.check_srt(text.encode(), contract['duration_ms'])
        saved = projects.save_file(db, root, data['work'], language(values.get('language')) + '-taslak.srt', text.encode(), room, agent)
        values['asset'] = saved['asset']
    result = save_artifact(db, values, root)
    evidence = {'artifact':result, 'source':'model_or_tool_draft', 'human_review':'required', 'publication':False}
    proof = projects.save_file(db, root, data['work'], 'dil-ciktisi-taslagi.json', json.dumps(evidence, ensure_ascii=False, indent=2).encode(), room, agent)
    return {'outputs':[proof], **evidence}


def execute(db, data, root, secret):
    action = data.get('action')
    if action == 'plan': return save_plan(db, data, root)
    if action == 'artifact': return save_artifact(db, data, root)
    if action == 'review': return review(db, data, root)
    if action == 'preview': return preview(db, data, root, secret)
    if action == 'approve': return approve(db, data, root, secret)
    if action == 'export': return export(db, data, root)
    raise ValueError('Bölüm işlemi geçersiz.')
