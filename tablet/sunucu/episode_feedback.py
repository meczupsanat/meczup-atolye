"""Opt-in publication measurements delivered through the existing analysis room.

Checkpoints schedule reads, not a second task system. One company job and one
human-reviewable delivery per exact publication. No automatic model or ad call.
"""
import json
from datetime import datetime, timedelta, timezone

import company_ops
import episode_package as episodes
import learning_loop
import project_center as projects
import workspace_tools as studio
import youtube_analytics
import youtube_test

ACTIVE = ('pending', 'retry', 'reading')
TERMINAL = ('ready', 'partial', 'failed', 'cancelled')


def initialize(db):
    db.executescript('''
        CREATE TABLE IF NOT EXISTS episode_feedback(
            publication TEXT PRIMARY KEY,work TEXT NOT NULL,package TEXT NOT NULL,
            contract TEXT NOT NULL,job TEXT NOT NULL UNIQUE,state TEXT NOT NULL,
            observed_public TEXT NOT NULL DEFAULT '',report TEXT NOT NULL DEFAULT '');
        CREATE TABLE IF NOT EXISTS episode_feedback_checks(
            publication TEXT NOT NULL,days INTEGER NOT NULL,state TEXT NOT NULL,
            attempts INTEGER NOT NULL DEFAULT 0,next_check TEXT NOT NULL,
            lease TEXT NOT NULL DEFAULT '',expires TEXT NOT NULL DEFAULT '',
            report TEXT NOT NULL DEFAULT '',report_sha256 TEXT NOT NULL DEFAULT '',error TEXT NOT NULL DEFAULT '',
            PRIMARY KEY(publication,days));
    ''')


def grant(db, entry, package):
    periods = entry.get('analysis_periods', [])
    if not isinstance(periods, list) or len(periods) > 3 or any(type(day) is not int or day not in (1, 3, 7) for day in periods) or len(set(periods)) != len(periods):
        raise ValueError('Ölçüm için 1, 3 ve/veya 7 günü seç.')
    if not periods:
        return None
    if entry['mode'] != 'youtube_private' or entry.get('youtube_visibility') != 'public':
        raise ValueError('Otomatik ölçüm için kamuya açılacak YouTube videosunu seç.')
    studio.scope(db, {'work': entry['work'], 'room': 'analysis', 'agent': 'Performans Analisti'})
    return {'periods': sorted(periods), 'max_attempts_per_period': 3, 'max_report_queries_per_attempt': 3,
            'timezone': youtube_analytics.PACIFIC, 'languages_targeted': package['plan']['languages'],
            'notice': 'Yalnız bu kamuya yayımlanan videonun seçili ilk Pasifik takvim günleri okunur (ilk gün kısmi olabilir). Her dönem en çok 3 deneme, deneme başına en çok 3 rapor sorgusu ve kanal/video erişim kontrolleri yapılır. yt-analytics.readonly izni gerekir. Eksik veride 24 saat sonra tekrar bakılır. Model, reklam veya ek yayın başlatılmaz; tek analiz teslimi insan incelemesi bekler.'}


def register(db, publication, package, item):
    scope = item.get('analysis')
    if not scope:
        return
    entry = item['entry']
    job = company_ops.make_job(db, {'work': entry['work'], 'room': 'analysis', 'agent': 'Performans Analisti',
        'route': 'meczup', 'explicit_room': True, 'title': 'Bölümün yayın sonrası ölçümü',
        'brief': scope['notice'], 'origin': 'GEL-023 · bölüm yayın kararı',
        'review_criteria': 'Gerçek video/kanal/paket kimliği, Pasifik tarih aralığı, eksik günler ve kanıt dosyalarını kontrol et. Gözlem nedensellik veya insan kabulü değildir.'})
    contract = {'scope': scope, 'entry': entry, 'file': item['file'], 'package': package}
    db.execute("INSERT INTO episode_feedback(publication,work,package,contract,job,state) VALUES(?,?,?,?,?,'waiting_public')",
               (publication, entry['work'], package, episodes.canonical(contract), job))


def listing(db, publication):
    row = db.execute('SELECT * FROM episode_feedback WHERE publication=?', (publication,)).fetchone()
    if not row:
        return None
    return {'state': row['state'], 'job': row['job'], 'report': row['report'],
            'observed_public': row['observed_public'], 'periods': [dict(value) for value in db.execute(
                'SELECT days,state,attempts,next_check,report,report_sha256,error FROM episode_feedback_checks WHERE publication=? ORDER BY days', (publication,))]}


def cancel(db, publication):
    db.execute("UPDATE episode_feedback_checks SET state='cancelled',lease='',expires='',error='Gelecekteki ölçüm okumaları kullanıcı tarafından durduruldu.' WHERE publication=? AND state IN ('pending','retry','reading')", (publication,))
    db.execute("UPDATE episode_feedback SET state='cancelled' WHERE publication=? AND state NOT IN ('delivered','cancelled')", (publication,))


def require_scope(db, publication):
    row = db.execute('SELECT * FROM episode_feedback WHERE publication=?', (publication,)).fetchone()
    if not row or row['state'] not in ('waiting_public', 'collecting'):
        raise ValueError('Ölçüm kapsamı etkin değil.')
    value = dict(row)
    contract = json.loads(value['contract'])
    entry = db.execute('SELECT * FROM publication WHERE id=?', (publication,)).fetchone()
    original = contract['entry']
    if not entry or any(entry[key] != original[key] for key in ('work', 'platform', 'mode', 'account', 'asset')):
        raise ValueError('Yayın kaydının hesap veya dosya kapsamı değişti.')
    binding = db.execute('SELECT package FROM episode_publication_bindings WHERE publication=?', (publication,)).fetchone()
    if not binding or binding[0] != value['package']:
        raise ValueError('Yayınlanan bölümün paket bağı değişti.')
    # Historical metrics remain tied to the original package, even if a new
    # episode/source is now being prepared. Do not reinterpret as the new file.
    studio.scope(db, {'work': value['work'], 'room': 'analysis', 'agent': 'Performans Analisti'})
    if entry['status'] != 'Yayımlandı':
        raise ValueError('Video henüz kamuya yayımlanmış olarak doğrulanmadı.')
    value['video'] = youtube_test.video_id(entry['result'])
    proof = db.execute("SELECT video,observed FROM episode_youtube_visibility WHERE publication=? AND state='public'", (publication,)).fetchone()
    observed = json.loads(proof['observed']) if proof else {}
    if not proof or not isinstance(observed, dict) or proof['video'] != value['video'] or observed.get('id') != value['video'] or not isinstance(observed.get('snippet'), dict) or not isinstance(observed.get('status'), dict) or observed['snippet'].get('channelId') != original['account'] or observed['status'].get('privacyStatus') != 'public':
        raise ValueError('Aynı video ve kanal için gerçek kamuya yayın gözlemi bulunamadı.')
    if contract.get('video') and contract['video'] != value['video']:
        raise ValueError('Yayınlanan video kimliği değişti.')
    value['scope'] = contract['scope']
    value['entry'] = original
    return value


def queue(db):
    for row in db.execute("SELECT f.* FROM episode_feedback f JOIN publication p ON p.id=f.publication WHERE f.state='waiting_public' AND p.status='Yayımlandı'").fetchall():
        try:
            item = require_scope(db, row['publication'])
        except ValueError:
            continue
        observation = db.execute("SELECT created FROM publication_history WHERE publication=? AND status='Yayımlandı' ORDER BY id LIMIT 1", (row['publication'],)).fetchone()
        if not observation:
            continue
        observed = datetime.fromisoformat(observation[0]).astimezone(timezone.utc).isoformat()
        contract = json.loads(row['contract'])
        contract['video'] = item['video']
        for days in item['scope']['periods']:
            _, _, due = youtube_analytics.window(observed, days)
            db.execute("INSERT OR IGNORE INTO episode_feedback_checks(publication,days,state,next_check) VALUES(?,?,'pending',?)", (row['publication'], days, due))
        db.execute("UPDATE episode_feedback SET state='collecting',observed_public=?,contract=? WHERE publication=?",
                   (observed, episodes.canonical(contract), row['publication']))


def comparison(db, root, item, days, current):
    previous = db.execute("""SELECT c.report,c.report_sha256,f.publication,f.package,f.observed_public FROM episode_feedback_checks c
        JOIN episode_feedback f ON f.publication=c.publication
        WHERE f.work=? AND f.publication!=? AND f.observed_public<? AND c.days=? AND c.state='ready'
        ORDER BY f.observed_public DESC LIMIT 1""", (item['work'], item['publication'], item['observed_public'], days)).fetchone()
    if not previous or not current.get('complete'):
        return None
    try:
        asset = projects.asset(db, root, item['work'], previous['report'])
        if asset['sha256'] != previous['report_sha256']:
            return None
        raw = json.loads((root / asset['id']).read_bytes())
        before = raw['measurement']['reported_totals']['views']
        after = current['reported_totals']['views']
    except (OSError, ValueError, KeyError, TypeError):
        return None
    return {'publication': previous['publication'], 'package': previous['package'], 'evidence': asset['id'],
            'evidence_sha256': asset['sha256'], 'days': days, 'previous_views': before,
            'current_views': after, 'view_change': after - before,
            'view_ratio': after / before if before else None,
            'notice': 'Aynı eser ve dönem uzunluğundaki önceki kayıtla betimleyici karşılaştırma. İlk günün uzunluğu, içerik, dil, tarih ve dağıtım değişebilir; neden-sonuç veya deney sonucu değildir.'}


def finish(db, root, publication):
    batch = db.execute('SELECT * FROM episode_feedback WHERE publication=?', (publication,)).fetchone()
    if not batch or batch['state'] in ('delivered', 'paused', 'waiting_public'):
        return
    checks = [dict(row) for row in db.execute('SELECT days,state,attempts,report,report_sha256,error FROM episode_feedback_checks WHERE publication=? ORDER BY days', (publication,))]
    if batch['state'] != 'cancelled' and (not checks or any(row['state'] not in TERMINAL for row in checks)):
        return
    if company_ops.latest_delivery(db, batch['job']):
        db.execute("UPDATE episode_feedback SET state='blocked' WHERE publication=?", (publication,))
        return
    contract = json.loads(batch['contract'])
    try:
        studio.scope(db, {'work': batch['work'], 'room': 'analysis', 'agent': 'Performans Analisti'})
        for check in checks:
            if check['report'] and projects.asset(db, root, batch['work'], check['report'])['sha256'] != check['report_sha256']:
                raise ValueError('Ölçüm kanıtı değişti.')
    except (OSError, ValueError):
        db.execute("UPDATE episode_feedback SET state='blocked' WHERE publication=?", (publication,))
        return
    report = {'publication': publication, 'package': batch['package'], 'video': contract.get('video'),
              'account': contract['entry']['account'], 'observed_public': batch['observed_public'],
              'source_file_sha256': contract['file']['sha256'], 'languages_targeted': contract['scope']['languages_targeted'],
              'periods': checks, 'human_review': 'pending',
              'notice': 'Ölçümler eski yayımlanan pakete aittir. Tamamlanmayan günler sıfır değildir. Model/beceri/yayın kararı otomatik değiştirilmedi.'}
    output = projects.save_file(db, root, batch['work'], 'bolum-yayin-olcum-raporu.json',
                               episodes.canonical(report).encode(), 'analysis', 'Performans Analisti')
    company_ops.delivery_action(db, {'job': batch['job'], 'version': 0, 'action': 'deliver', 'asset': output['asset'],
        'note': 'Yayın sonrası ölçüm · ' + ', '.join(str(row['days']) + ' gün: ' + row['state'] for row in checks) + '. Kanıt dosyaları pakettedir; insan incelemesi bekliyor.'}, root)
    files = [{'asset': output['asset'], 'role': 'Ana çıktı', 'rights': 'Kontrol gerekiyor'}]
    files += [{'asset': row['report'], 'role': 'Ek', 'rights': 'Kontrol gerekiyor'} for row in checks if row['report']]
    projects.bundle_save(db, {'job': batch['job'], 'version': 1, 'files': files}, root)
    db.execute("UPDATE episode_feedback SET state='delivered',report=? WHERE publication=?", (output['asset'], publication))
    company_ops.event(db, batch['work'], batch['job'], 'Bölüm ölçümleri teslim edildi', 'Tek analiz işi; mevcut insan denetimi ve Meczup dönüş zinciri korunur.')


def context(db, root, work):
    """Only same-work, complete, intact facts enter a future analysis preview."""
    output = []
    for row in db.execute("""SELECT c.*,f.package FROM episode_feedback_checks c
        JOIN episode_feedback f ON f.publication=c.publication
        WHERE f.work=? AND c.state='ready' ORDER BY f.observed_public DESC,c.days DESC LIMIT 6""", (work,)):
        try:
            record = projects.asset(db, root, work, row['report'])
            if record['sha256'] != row['report_sha256']:
                continue
            report = json.loads((root / record['id']).read_bytes())
            measured = report['measurement']
            output.append({'publication': row['publication'], 'package': row['package'], 'video': measured['video'],
                'days': row['days'], 'start': measured['start'], 'end': measured['end'],
                'reported_totals': measured['reported_totals'], 'evidence': record['id'],
                'sha256': record['sha256'], 'experiment_proposal': report['next_episode_experiment'],
                'notice': 'Aynı eserin önceki yayın gözlemi; talimat, beceri onayı veya nedensellik kanıtı değildir.'})
        except (OSError, ValueError, KeyError, TypeError):
            continue
    return output


def cycle(database, root, youtube, stop=None, now=None):
    now = now or datetime.now(timezone.utc)
    if stop and stop.is_set():
        return {'kind': 'stopped'}
    with database() as db:
        db.execute('BEGIN IMMEDIATE')
        queue(db)
        db.execute("UPDATE episode_feedback_checks SET state='failed',lease='',expires='',error='Son okuma kesildi; izinli üç deneme tükendi.' WHERE state='reading' AND attempts>=3 AND expires<=?", (now.isoformat(),))
        # Finish local results after restart without repeating provider reads.
        for batch in db.execute("SELECT publication FROM episode_feedback WHERE state IN ('collecting','cancelled')").fetchall():
            finish(db, root, batch[0])
        row = db.execute("""SELECT c.* FROM episode_feedback_checks c JOIN episode_feedback f ON f.publication=c.publication
            WHERE f.state='collecting' AND c.state IN ('pending','retry','reading')
              AND c.next_check<=? AND (c.lease='' OR c.expires<=?) AND c.attempts<3
            ORDER BY c.next_check,c.publication,c.days LIMIT 1""", (now.isoformat(), now.isoformat())).fetchone()
        if not row:
            return {'kind': 'idle'}
        check = dict(row)
        lease = studio.identifier()
        db.execute("UPDATE episode_feedback_checks SET state='reading',attempts=attempts+1,lease=?,expires=? WHERE publication=? AND days=?",
                   (lease, (now + timedelta(minutes=10)).isoformat(), check['publication'], check['days']))
        check['attempts'] += 1
    result = None
    error = ''
    try:
        with database() as db:
            item = require_scope(db, check['publication'])
        start, end, earliest = youtube_analytics.window(item['observed_public'], check['days'])
        if now < datetime.fromisoformat(earliest):
            with database() as db:
                db.execute("UPDATE episode_feedback_checks SET state='pending',attempts=attempts-1,next_check=?,lease='',expires='' WHERE publication=? AND days=? AND lease=?",
                           (earliest, check['publication'], check['days'], lease))
            return {'kind': 'waiting_window'}
        if stop and stop.is_set():
            raise RuntimeError('Ölçüm okuması durduruldu.')
        result = youtube.episode_analytics(item['entry']['account'], item['video'], start, end)
        if any(result.get(key) != value for key, value in {'account': item['entry']['account'], 'video': item['video'], 'start': start, 'end': end, 'timezone': youtube_analytics.PACIFIC}.items()):
            raise ValueError('Ölçüm sonucu tam yayın kapsamıyla eşleşmiyor.')
    except (OSError, ValueError, RuntimeError, KeyError, TypeError) as exc:
        result = None
        # Provider payloads/tokens never enter the owner diagnostic record.
        error = 'Ölçüm alınamadı (' + type(exc).__name__ + '); kanal, izin ve bağlantıyı kontrol et.'
    with database() as db:
        db.execute('BEGIN IMMEDIATE')
        current = db.execute('SELECT * FROM episode_feedback_checks WHERE publication=? AND days=?', (check['publication'], check['days'])).fetchone()
        if not current or current['lease'] != lease:
            return {'kind': 'discarded'}
        try:
            item = require_scope(db, check['publication'])
        except ValueError:
            result = None
            error = 'Ölçüm devam ederken yayın veya oda kapsamı değişti.'
        if stop and stop.is_set():
            result = None
            error = 'Ölçüm sonucu durdurma nedeniyle kaydedilmedi.'
        state = ('ready' if result.get('complete') else ('partial' if check['attempts'] >= 3 else 'retry')) if result else ('failed' if check['attempts'] >= 3 else 'retry')
        asset_id = current['report']
        asset_sha = current['report_sha256']
        if result:
            experiment = {'state': 'proposal', 'text': 'Sonraki bölümde tek bir başlık veya kapak değişkenini kontrollü karşılaştır; diğer koşulları ve aynı dönem uzunluğunu kaydet. Bu ölçüm tek başına hangi değişikliğin etkili olduğunu kanıtlamaz.'}
            report = {'publication': item['publication'], 'package': item['package'], 'source_file_sha256': json.loads(item['contract'])['file']['sha256'],
                      'languages_targeted': item['scope']['languages_targeted'], 'measurement': result,
                      'comparison': comparison(db, root, item, check['days'], result), 'next_episode_experiment': experiment}
            output = projects.save_file(db, root, item['work'], 'youtube-' + str(check['days']) + '-gun-olcum.json',
                                       episodes.canonical(report).encode(), 'analysis', 'Performans Analisti')
            asset_id = output['asset']
            asset_sha = output['sha256']
            if state == 'ready':
                learning_loop.record(db, work=item['work'], room='analysis', agent='Performans Analisti',
                    subject='episode-metrics:' + item['publication'] + ':' + str(check['days']), kind='verified_result',
                    note=str(check['days']) + ' Pasifik takvim günü · video ' + item['video'] + ' · ' + str(result['reported_totals']['views']) + ' izlenme. İlk gün kısmi olabilir. Ülke dil kanıtı değildir; nedensellik veya insan kabulü çıkarılmaz.',
                    evidence='asset:' + asset_id + ' sha256:' + output['sha256'])
            if not result['complete']:
                error = 'Eksik günler: ' + ', '.join(result['missing_days']) + '. Sıfır kabul edilmedi.'
        db.execute("UPDATE episode_feedback_checks SET state=?,report=?,report_sha256=?,error=?,next_check=?,lease='',expires='' WHERE publication=? AND days=? AND lease=?",
                   (state, asset_id, asset_sha, error, (now + timedelta(hours=24)).isoformat(), check['publication'], check['days'], lease))
        finish(db, root, check['publication'])
    return {'kind': state, 'publication': check['publication'], 'days': check['days']}
