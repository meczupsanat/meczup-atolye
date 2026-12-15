"""Cross-work series linking & learning, multi-platform read-only metrics,
community comment dossiers with approved draft replies, and budget-guarded ad proposals.

Personal Meczup Atölye only. Zero commercial SaaS or automatic ad spend.
Missing platform data is never converted to zero, country data is never relabeled
as audience language, and tampered SHA evidence is excluded from series learning.
"""
from datetime import datetime, timedelta, timezone
import hmac
import json
import re

import company_ops
import episode_package as episodes
import personal_runtime
import project_center as projects
import workspace_tools as studio

PLATFORMS = ('YouTube', 'Instagram', 'X', 'TikTok')
AD_CURRENCIES = ('TRY', 'USD', 'EUR')


def initialize(db):
    db.executescript('''
        CREATE TABLE IF NOT EXISTS work_series(
            id TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            description TEXT NOT NULL,
            brand_tone TEXT NOT NULL DEFAULT '',
            created TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS work_series_items(
            series TEXT NOT NULL,
            work TEXT NOT NULL,
            episode_number INTEGER NOT NULL,
            added TEXT NOT NULL,
            PRIMARY KEY(series, work)
        );
        CREATE TABLE IF NOT EXISTS platform_metrics_snapshots(
            id TEXT PRIMARY KEY,
            work TEXT NOT NULL,
            platform TEXT NOT NULL,
            account TEXT NOT NULL,
            post_ref TEXT NOT NULL,
            period_days INTEGER NOT NULL,
            metrics TEXT NOT NULL,
            countries TEXT NOT NULL,
            audience_language_supported INTEGER NOT NULL,
            audience_language_note TEXT NOT NULL,
            evidence_asset TEXT NOT NULL,
            evidence_sha256 TEXT NOT NULL,
            recorded TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS platform_metrics_work ON platform_metrics_snapshots(work, platform, recorded);
        CREATE TABLE IF NOT EXISTS community_comments(
            id TEXT PRIMARY KEY,
            work TEXT NOT NULL,
            platform TEXT NOT NULL,
            post_ref TEXT NOT NULL,
            author TEXT NOT NULL,
            language TEXT NOT NULL,
            body TEXT NOT NULL,
            draft_reply TEXT NOT NULL DEFAULT '',
            state TEXT NOT NULL,
            created TEXT NOT NULL,
            updated TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS community_comments_work ON community_comments(work, state, updated);
        CREATE TABLE IF NOT EXISTS ad_proposal_previews(
            id TEXT PRIMARY KEY,
            payload TEXT NOT NULL,
            created TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS ad_proposals(
            id TEXT PRIMARY KEY,
            work TEXT NOT NULL,
            platform TEXT NOT NULL,
            account TEXT NOT NULL,
            currency TEXT NOT NULL,
            budget_cap REAL NOT NULL,
            duration_days INTEGER NOT NULL,
            stop_loss_rule TEXT NOT NULL,
            target_audience TEXT NOT NULL,
            creative_asset TEXT NOT NULL,
            creative_sha256 TEXT NOT NULL,
            state TEXT NOT NULL,
            external_spend_executed INTEGER NOT NULL DEFAULT 0,
            contract TEXT NOT NULL,
            created TEXT NOT NULL,
            updated TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS ad_proposals_work ON ad_proposals(work, state, updated);
    ''')


# ---------------------------------------------------------------------------
# 1. Cross-Work Series Linking & Verified Learning
# ---------------------------------------------------------------------------

def create_series(db, data):
    title = studio.field(data, 'title', 140)
    description = studio.field(data, 'description', 600, False)
    brand_tone = studio.field(data, 'brand_tone', 300, False)
    identity = studio.identifier()
    now = studio.stamp()
    db.execute('INSERT INTO work_series VALUES(?,?,?,?,?)',
               (identity, title, description, brand_tone, now))
    return {'id': identity, 'title': title, 'description': description, 'brand_tone': brand_tone, 'created': now}


def link_work_to_series(db, data):
    series_id = studio.field(data, 'series', 32)
    work = studio.field(data, 'work', 32)
    studio.work_row(db, work)
    if not db.execute('SELECT 1 FROM work_series WHERE id=?', (series_id,)).fetchone():
        raise ValueError('Kayıtlı bir seri seç.')
    ep_num = data.get('episode_number', 1)
    if type(ep_num) is not int or not 1 <= ep_num <= 10000:
        raise ValueError('Bölüm numarası 1 ile 10000 arasında tam sayı olmalı.')
    now = studio.stamp()
    db.execute('INSERT OR REPLACE INTO work_series_items VALUES(?,?,?,?)', (series_id, work, ep_num, now))
    return {'series': series_id, 'work': work, 'episode_number': ep_num, 'added': now}


def series_insights(db, root, series_id):
    row = db.execute('SELECT * FROM work_series WHERE id=?', (series_id,)).fetchone()
    if not row:
        raise ValueError('Seri bulunamadı.')
    members = [dict(r) for r in db.execute('''
        SELECT i.work, i.episode_number, w.title
        FROM work_series_items i JOIN works w ON w.id=i.work
        WHERE i.series=? ORDER BY i.episode_number, i.added
    ''', (series_id,))]
    verified_points = []
    for member in members:
        work_id = member['work']
        # 1) Verified YouTube episode_feedback checks (SHA-checked!)
        if db.execute("SELECT 1 FROM sqlite_master WHERE name='episode_feedback_checks'").fetchone():
            for chk in db.execute('''SELECT c.days, c.report, c.report_sha256, f.publication
                    FROM episode_feedback_checks c JOIN episode_feedback f ON f.publication=c.publication
                    WHERE f.work=? AND c.state='ready' ''', (work_id,)):
                try:
                    rec = projects.asset(db, root, work_id, chk['report'])
                    if rec['sha256'] != chk['report_sha256']:
                        continue
                    rep = json.loads((root / rec['id']).read_bytes())
                    views = rep['measurement']['reported_totals']['views']
                    verified_points.append({
                        'work': work_id, 'work_title': member['title'], 'episode_number': member['episode_number'],
                        'platform': 'YouTube', 'days': chk['days'], 'views': views,
                        'evidence': rec['id'], 'sha256': rec['sha256'],
                        'audience_language_supported': False,
                    })
                except (OSError, ValueError, KeyError, TypeError):
                    continue
        # 2) Verified multi-platform metric snapshots (SHA-checked!)
        for snap in db.execute('SELECT * FROM platform_metrics_snapshots WHERE work=? ORDER BY recorded DESC LIMIT 20', (work_id,)):
            try:
                rec = projects.asset(db, root, work_id, snap['evidence_asset'])
                if rec['sha256'] != snap['evidence_sha256']:
                    continue
                metrics = json.loads(snap['metrics'])
                verified_points.append({
                    'work': work_id, 'work_title': member['title'], 'episode_number': member['episode_number'],
                    'platform': snap['platform'], 'days': snap['period_days'],
                    'views': metrics.get('views'), 'likes': metrics.get('likes'),
                    'comments': metrics.get('comments'), 'shares': metrics.get('shares'),
                    'evidence': rec['id'], 'sha256': rec['sha256'],
                    'audience_language_supported': bool(snap['audience_language_supported']),
                })
            except (OSError, ValueError, KeyError, TypeError):
                continue
    known_views = [p['views'] for p in verified_points if type(p.get('views')) is int]
    return {
        'series': dict(row),
        'members': members,
        'verified_measurements': verified_points,
        'summary': {
            'episode_count': len(members),
            'verified_point_count': len(verified_points),
            'average_views': round(sum(known_views) / len(known_views), 1) if known_views else None,
            'notice': 'Seri karşılaştırması yalnız SHA-256 doğrulamalı kanıtları içerir. Eksik veri sıfır sayılmaz; ülke kırılımı izleyici dili kabul edilmez ve nedensellik iddiası üretmez.',
        },
    }


def series_context_for_work(db, root, work):
    """Return SHA-verified cross-episode series observations for analysis previews.

    GEL-026-C3: eserin serisinin önceki bölümlerindeki açılış/kamera/geçiş/kapanış defteri (``usta.ledger``) her
    girdiye ``defter`` olarak eklenir; ölçüm yoksa yalnız defterli tek girdi döner (analist hangi sahne dilinin
    hangi ölçümle geldiğini görür)."""
    import usta
    rows = db.execute('SELECT series FROM work_series_items WHERE work=?', (work,)).fetchall()
    out = []
    for r in rows:
        info = series_insights(db, root, r[0])
        if info['verified_measurements']:
            out.append({
                'series_id': info['series']['id'],
                'series_title': info['series']['title'],
                'summary': info['summary'],
                'measurements': info['verified_measurements'][:12],
            })
    defter = usta.ledger(db, work)
    if defter:
        import agent_skills
        for item in out:
            item['defter'] = defter
        if not out:
            out.append({'series_id': '', 'series_title': agent_skills.series_of(db, work),
                        'summary': {'episode_count': len(defter) + 1, 'verified_point_count': 0, 'average_views': None},
                        'measurements': [], 'defter': defter})
    return out


# ---------------------------------------------------------------------------
# 2. Multi-Platform Read-Only Metrics Snapshots
# ---------------------------------------------------------------------------

def _optional_nonneg_int(data, key):
    val = data.get(key)
    if val is None or val == '':
        return None
    if type(val) is not int or val < 0:
        raise ValueError(f'{key} alanı negatif olmayan tam sayı veya boş (veri yok) olmalı.')
    return val


def record_platform_metrics(db, root, data):
    work = studio.field(data, 'work', 32)
    studio.work_row(db, work)
    platform = studio.field(data, 'platform', 24)
    if platform not in PLATFORMS:
        raise ValueError('Desteklenen platform seç: ' + ', '.join(PLATFORMS))
    account = studio.field(data, 'account', 120)
    post_ref = studio.field(data, 'post_ref', 300)
    period_days = data.get('period_days', 7)
    if type(period_days) is not int or not 1 <= period_days <= 90:
        raise ValueError('Ölçüm dönemi 1 ile 90 gün arasında olmalı.')
    metrics = {
        'views': _optional_nonneg_int(data, 'views'),
        'likes': _optional_nonneg_int(data, 'likes'),
        'comments': _optional_nonneg_int(data, 'comments'),
        'shares': _optional_nonneg_int(data, 'shares'),
        'saves': _optional_nonneg_int(data, 'saves'),
        'watch_seconds': _optional_nonneg_int(data, 'watch_seconds'),
    }
    countries = data.get('countries') or {}
    if not isinstance(countries, dict) or len(countries) > 40:
        raise ValueError('Ülke kırılımı en çok 40 anahtarlı nesne olmalı.')
    clean_countries = {}
    for code, count in countries.items():
        if not isinstance(code, str) or not re.fullmatch(r'[A-Z]{2}', code) or type(count) is not int or count < 0:
            raise ValueError('Ülke kodu 2 büyük harf (TR, US vb.) ve sayı negatif olmayan tam sayı olmalı.')
        clean_countries[code] = count
    # Honest audience-language boundary: country breakdown is NEVER audience language!
    lang_supported = bool(data.get('audience_language_supported', False))
    lang_data = data.get('audience_languages')
    if lang_supported and (not isinstance(lang_data, dict) or not lang_data):
        raise ValueError('İzleyici dili destekleniyor olarak işaretlendiyse gerçek dil kırılımı verisi (audience_languages) sağlanmalı; ülke verisi dil sayılmaz.')
    lang_note = (
        'Platform tarafından doğrulanmış izleyici dil kırılımı sağlandı.'
        if lang_supported else
        'Platform bu ölçümde gerçek izleyici dili kırılımı sunmadı; ülke verisi dil yerine kullanılmaz.'
    )
    payload = {
        'work': work, 'platform': platform, 'account': account, 'post_ref': post_ref,
        'period_days': period_days, 'metrics': metrics, 'countries': clean_countries,
        'audience_language_supported': lang_supported,
        'audience_languages': lang_data if lang_supported else None,
        'audience_language_note': lang_note,
        'recorded': studio.stamp(),
        'notice': 'Eksik alanlar None (veri yok) olarak korunur; sıfır sayılmaz.',
    }
    saved = projects.save_file(
        db, root, work, f'platform-olcum-{platform.lower()}-{period_days}g.json',
        episodes.canonical(payload).encode('utf-8'), room='analysis', agent='Performans Analisti',
    )
    identity = studio.identifier()
    db.execute('INSERT INTO platform_metrics_snapshots VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)',
               (identity, work, platform, account, post_ref, period_days,
                json.dumps(metrics, ensure_ascii=False), json.dumps(clean_countries, ensure_ascii=False),
                int(lang_supported), lang_note, saved['asset'], saved['sha256'], payload['recorded']))
    return {
        'id': identity, 'work': work, 'platform': platform, 'period_days': period_days,
        'metrics': metrics, 'countries': clean_countries,
        'audience_language_supported': lang_supported, 'audience_language_note': lang_note,
        'evidence_asset': saved['asset'], 'evidence_sha256': saved['sha256'],
    }


def list_platform_metrics(db, work):
    studio.work_row(db, work)
    out = []
    for row in db.execute('SELECT * FROM platform_metrics_snapshots WHERE work=? ORDER BY recorded DESC LIMIT 50', (work,)):
        item = dict(row)
        item['metrics'] = json.loads(item['metrics'])
        item['countries'] = json.loads(item['countries'])
        item['audience_language_supported'] = bool(item['audience_language_supported'])
        out.append(item)
    return out


# ---------------------------------------------------------------------------
# 3. Community & Comment Dossier + Human-Approved Draft Replies
# ---------------------------------------------------------------------------

def record_comment(db, data):
    work = studio.field(data, 'work', 32)
    studio.work_row(db, work)
    platform = studio.field(data, 'platform', 24)
    if platform not in PLATFORMS:
        raise ValueError('Desteklenen platform seç.')
    post_ref = studio.field(data, 'post_ref', 300)
    author = studio.field(data, 'author', 100)
    language = studio.field(data, 'language', 16, False) or 'tr'
    body = studio.field(data, 'body', 1500)
    identity = studio.identifier()
    now = studio.stamp()
    db.execute('INSERT INTO community_comments VALUES(?,?,?,?,?,?,?,?,?,?,?)',
               (identity, work, platform, post_ref, author, language, body, '', 'new', now, now))
    return dict(db.execute('SELECT * FROM community_comments WHERE id=?', (identity,)).fetchone())


def draft_comment_reply(db, data, *, model_call=None):
    work = studio.field(data, 'work', 32)
    w = studio.work_row(db, work)
    cid = studio.field(data, 'id', 32)
    row = db.execute('SELECT * FROM community_comments WHERE id=? AND work=?', (cid, work)).fetchone()
    if not row:
        raise ValueError('Bu eserin yorum kaydı bulunamadı.')
    reply = studio.field(data, 'draft_reply', 1000, False)
    if not reply.strip():
        if callable(model_call):
            try:
                prompt = (
                    f"Meczup Sanat '{w['title']}' eseri için {row['platform']} platformunda "
                    f"'{row['author']}' tarafından yazılan şu izleyici yorumuna ({row['language']} dilinde), "
                    "samimi, abartısız, edebi ağırlığı koruyan kısa bir yanıt taslağı yaz (yalnız yanıt metni):\n\n"
                    + row['body']
                )
                generated = str(model_call(prompt) or '').strip()
                if generated:
                    reply = generated[:950]
            except Exception:
                pass
        if not reply.strip():
            lang = (row['language'] or 'tr').lower()
            reply = (f"Thank you for listening closely to '{w['title']}' and sharing your reflection."
                     if lang.startswith('en')
                     else f"'{w['title']}'in sesine ve hikâyesine kulak verip düşüncenizi paylaştığınız için teşekkür ederiz.")
    db.execute("UPDATE community_comments SET draft_reply=?,state='draft_ready',updated=? WHERE id=?",
               (reply, studio.stamp(), cid))
    return dict(db.execute('SELECT * FROM community_comments WHERE id=?', (cid,)).fetchone())


def decide_comment_reply(db, data):
    work = studio.field(data, 'work', 32)
    cid = studio.field(data, 'id', 32)
    decision = studio.field(data, 'decision', 24)
    if decision not in ('approve', 'reject', 'archive'):
        raise ValueError('Yorum kararı approve, reject veya archive olmalı.')
    row = db.execute('SELECT * FROM community_comments WHERE id=? AND work=?', (cid, work)).fetchone()
    if not row:
        raise ValueError('Yorum kaydı bulunamadı.')
    if decision == 'approve':
        if not row['draft_reply'].strip():
            raise ValueError('Onaylanacak yanıt taslağı boş olamaz.')
        if data.get('confirmed') is not True:
            raise ValueError('Yanıt taslağını onaylamak için açık onay gerekli.')
        state = 'approved_for_reply'
    elif decision == 'reject':
        state = 'rejected'
    else:
        state = 'archived'
    db.execute('UPDATE community_comments SET state=?,updated=? WHERE id=?', (state, studio.stamp(), cid))
    return {**dict(db.execute('SELECT * FROM community_comments WHERE id=?', (cid,)).fetchone()),
            'external_posted': False,
            'notice': 'Yanıt taslağı onaylandı; platforma otomatik gönderilmedi, manuel veya yetkili platform yürütücüsüyle paylaşılabilir.' if state == 'approved_for_reply' else 'Yorum durumu güncellendi.'}


def list_comments(db, work):
    studio.work_row(db, work)
    return [dict(r) for r in db.execute('SELECT * FROM community_comments WHERE work=? ORDER BY updated DESC LIMIT 80', (work,))]


# ---------------------------------------------------------------------------
# 4. Budget-Guarded Ad Proposal (Zero Auto-Spend!)
# ---------------------------------------------------------------------------

def preview_ad_proposal(db, root, data, secret):
    work = studio.field(data, 'work', 32)
    studio.work_row(db, work)
    platform = studio.field(data, 'platform', 24)
    if platform not in PLATFORMS:
        raise ValueError('Reklam teklifi için desteklenen platform seç.')
    account = studio.field(data, 'account', 120)
    currency = studio.field(data, 'currency', 8, False) or 'TRY'
    if currency not in AD_CURRENCIES:
        raise ValueError('Para birimi TRY, USD veya EUR olmalı.')
    budget_cap = data.get('budget_cap')
    if not isinstance(budget_cap, (int, float)) or isinstance(budget_cap, bool) or not 1 <= float(budget_cap) <= 1_000_000:
        raise ValueError('Reklam bütçe tavanı 1 ile 1.000.000 arasında pozitif bir tutar olmalı.')
    duration_days = data.get('duration_days', 7)
    if type(duration_days) is not int or not 1 <= duration_days <= 30:
        raise ValueError('Reklam süresi 1 ile 30 gün arasında olmalı.')
    stop_loss_rule = studio.field(data, 'stop_loss_rule', 300)
    target_audience = studio.field(data, 'target_audience', 400)
    creative_asset = studio.field(data, 'creative_asset', 32)
    rec = projects.asset(db, root, work, creative_asset)
    if data.get('rights_confirmed') is not True:
        raise ValueError('Reklam kreatifi için kullanım ve yayın hakkını açıkça teyit et.')
    payload = {
        'id': studio.field(data, 'request_id', 32),
        'work': work, 'platform': platform, 'account': account, 'currency': currency,
        'budget_cap': round(float(budget_cap), 2), 'duration_days': duration_days,
        'stop_loss_rule': stop_loss_rule, 'target_audience': target_audience,
        'creative_asset': rec['id'], 'creative_sha256': rec['sha256'],
        'notice': f'{platform} ({account}) için {duration_days} günlük, en çok {round(float(budget_cap), 2)} {currency} tavanlı ve durdurma kurallı reklam planı onaylanacak. Canlı reklam ağı API’si bağlı olmadığı için bu onay otomatik para harcamaz; dış reklam yöneticisine aktarılacak sabit planı mühürler.',
    }
    db.execute('INSERT OR REPLACE INTO ad_proposal_previews VALUES(?,?,?)',
               (payload['id'], episodes.canonical(payload), studio.stamp()))
    return {**payload, 'approval': personal_runtime.signature(secret, payload)}


def approve_ad_proposal(db, root, data, secret):
    saved = db.execute('SELECT * FROM ad_proposal_previews WHERE id=?', (studio.field(data, 'preview', 32),)).fetchone()
    if not saved or datetime.fromisoformat(saved['created']) < datetime.now(timezone.utc) - timedelta(minutes=15):
        raise ValueError('Reklam planı önizlemesinin süresi doldu; yeniden önizle.')
    payload = json.loads(saved['payload'])
    if (data.get('work') != payload['work'] or data.get('confirmed') is not True or
            not hmac.compare_digest(str(data.get('approval', '')), personal_runtime.signature(secret, payload))):
        raise ValueError('Bütçe tavanı ve durdurma kuralı için açık onay gerekli.')
    existing = db.execute('SELECT * FROM ad_proposals WHERE id=?', (payload['id'],)).fetchone()
    if existing:
        return {**dict(existing), 'external_spend_executed': bool(existing['external_spend_executed']), 'replayed': True}
    rec = projects.asset(db, root, payload['work'], payload['creative_asset'])
    if rec['sha256'] != payload['creative_sha256']:
        raise ValueError('Reklam kreatif dosyası önizlemeden sonra değişti.')
    now = studio.stamp()
    db.execute('INSERT INTO ad_proposals VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',
               (payload['id'], payload['work'], payload['platform'], payload['account'],
                payload['currency'], payload['budget_cap'], payload['duration_days'],
                payload['stop_loss_rule'], payload['target_audience'],
                payload['creative_asset'], payload['creative_sha256'],
                'approved_plan', 0, episodes.canonical(payload), now, now))
    company_ops.event(db, payload['work'], payload['id'], 'Bütçe sınırlı reklam planı onaylandı (dış harcama yok)',
                      f"{payload['platform']} · tavan {payload['budget_cap']} {payload['currency']} · {payload['duration_days']} gün")
    return {**dict(db.execute('SELECT * FROM ad_proposals WHERE id=?', (payload['id'],)).fetchone()),
            'external_spend_executed': False}


def change_ad_proposal(db, data):
    work = studio.field(data, 'work', 32)
    pid = studio.field(data, 'id', 32)
    action = studio.field(data, 'action', 24)
    if action not in ('pause', 'cancel'):
        raise ValueError('Reklam planı için pause veya cancel seç.')
    row = db.execute('SELECT * FROM ad_proposals WHERE id=? AND work=?', (pid, work)).fetchone()
    if not row:
        raise ValueError('Reklam planı bulunamadı.')
    state = 'paused' if action == 'pause' else 'cancelled'
    db.execute('UPDATE ad_proposals SET state=?,updated=? WHERE id=?', (state, studio.stamp(), pid))
    return {**dict(db.execute('SELECT * FROM ad_proposals WHERE id=?', (pid,)).fetchone()),
            'external_spend_executed': False}


def overview(db, root, work):
    studio.work_row(db, work)
    all_series = [dict(r) for r in db.execute('SELECT * FROM work_series ORDER BY created DESC LIMIT 30')]
    return {
        'work': work,
        'series': all_series,
        'work_series_insights': series_context_for_work(db, root, work),
        'platform_metrics': list_platform_metrics(db, work),
        'comments': list_comments(db, work),
        'ad_proposals': [{**dict(r), 'external_spend_executed': bool(r['external_spend_executed'])}
                         for r in db.execute('SELECT * FROM ad_proposals WHERE work=? ORDER BY updated DESC LIMIT 30', (work,))],
    }
