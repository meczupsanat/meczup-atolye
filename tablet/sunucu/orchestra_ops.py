"""Meczup Atölye orchestra routing, verification matrix, 99% free-tier brake,
independent structured reviewer, and bounded advisor escalation.

Personal Meczup Atölye only. These rules govern local orchestration and model
cost discipline; they never auto-publish, spend without approval, or override
human creative/financial decisions.
"""
from datetime import datetime, timezone
import json
import math
import re

import company_ops
import model_catalog
import model_usage
import workspace_tools as studio

MODEL_TIERS = {
    'cheap': {
        'label': 'Ucuz / Mekanik',
        'role': 'lite',
        'rank': 1,
        'uses': ('basit_okuma', 'ozet', 'siniflama', 'bicimlendirme', 'tarama'),
        'description': 'Mekanik işler, basit okuma, özet, sınıflama ve biçimlendirme.',
    },
    'standard': {
        'label': 'Orta / Varsayılan',
        'role': 'flash',
        'rank': 2,
        'uses': ('uretim', 'arastirma', 'normal_denetim', 'metin', 'ceviri', 'plan'),
        'description': 'Normal üretim, araştırma, metin, çeviri ve standart denetim.',
    },
    'strong': {
        'label': 'Güçlü / Kritik',
        'role': 'pro',
        'rank': 3,
        'uses': ('gorsel_yon', 'guvenlik_denetimi', 'para_denetimi', 'veri_kaybi_denetimi'),
        'description': 'Görsel sanat yönü ile para, sır, yetki ve veri kaybı riski taşıyan denetimler.',
    },
    'advisor': {
        'label': 'Danışman / Derin Akıl',
        'role': 'advisor',
        'rank': 4,
        'uses': ('mimari_karar', 'tekrarlayan_hata', 'celiskili_bulgu', 'riskli_bitis'),
        'description': 'Yalnız belirsiz kritik karar, 3 kez tekrarlayan hata veya çelişkili bulgularda kısa danışma; iş yürütmez, dosya yazmaz.',
    },
}

def tier_model(tier):
    """S27: kademenin modeli canlı listeden (rolün en yeni kararlısı); sabit kimlik yok."""
    return model_catalog.pick(MODEL_TIERS[tier]['role'])


ADVISOR_TRIGGERS = {
    'ambiguous_architecture': 'Büyük veya riskli mimari/strateji kararı kilitlenmeden önce.',
    'repeated_error_3': 'Aynı hata veya komut 3 kez tekrarlandı (4. denemeden önce).',
    'contradictory_findings': 'Ajan bulguları çelişiyor ve sentez gerekiyor.',
    'pre_finish_risky': 'Riskli (R3) işte bitmeden önce tek seferlik danışma.',
    'unresolved_after_2_reviews': 'İş 2 düzeltme turunda çözülmedi.',
}

ADVISOR_MAX_PER_JOB = 2
ADVISOR_MAX_PER_SESSION = 6
ADVISOR_MAX_QUESTION_LINES = 8
ADVISOR_MAX_ANSWER_WORDS = 120
FREE_TIER_RATIO = 0.99

ENVIRONMENTS = ('E1', 'E2', 'E3')
RISKS = ('R1', 'R2', 'R3')


def initialize(db):
    db.executescript("""
        CREATE TABLE IF NOT EXISTS orchestra_free_limits (
            resource TEXT PRIMARY KEY,
            label TEXT NOT NULL,
            period TEXT NOT NULL,
            limit_units INTEGER NOT NULL,
            used_units INTEGER NOT NULL,
            updated TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS orchestra_reviews (
            id TEXT PRIMARY KEY,
            work TEXT NOT NULL,
            job TEXT NOT NULL,
            version INTEGER NOT NULL,
            round INTEGER NOT NULL,
            environment TEXT NOT NULL,
            risk TEXT NOT NULL,
            producer TEXT NOT NULL,
            reviewer TEXT NOT NULL,
            reviewer_tier TEXT NOT NULL,
            verdict TEXT NOT NULL,
            blockers TEXT NOT NULL,
            polishes TEXT NOT NULL,
            real_errors TEXT NOT NULL,
            neighbors TEXT NOT NULL,
            escalate_to_owner INTEGER NOT NULL,
            created TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS orchestra_reviews_job
            ON orchestra_reviews(job, version, round);
        CREATE TABLE IF NOT EXISTS orchestra_advisor_queries (
            id TEXT PRIMARY KEY,
            work TEXT NOT NULL,
            job TEXT NOT NULL,
            session_id TEXT NOT NULL,
            trigger_kind TEXT NOT NULL,
            executing_tier TEXT NOT NULL,
            advisor_model TEXT NOT NULL,
            question TEXT NOT NULL,
            answer TEXT NOT NULL,
            created TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS orchestra_advisor_scope
            ON orchestra_advisor_queries(job, session_id, created);
    """)


def route_model(task_kind, *, risk='R2', environment='E1', executing_tier=None):
    """Select the most economical sufficient model tier following Meczup orchestra rules."""
    if environment not in ENVIRONMENTS:
        raise ValueError('Ortam E1, E2 veya E3 olmalı.')
    if risk not in RISKS:
        raise ValueError('Risk düzeyi R1, R2 veya R3 olmalı.')
    kind = str(task_kind or '').strip().lower()
    if kind in MODEL_TIERS['cheap']['uses'] and risk == 'R1' and environment == 'E1':
        tier = 'cheap'
    elif kind in MODEL_TIERS['cheap']['uses'] and risk != 'R3':
        tier = 'cheap'
    elif kind in MODEL_TIERS['strong']['uses'] or (risk == 'R3' and environment == 'E2' and kind in ('denetim', 'normal_denetim', 'guvenlik_denetimi', 'para_denetimi')):
        tier = 'strong'
    elif kind == 'danisman' or kind in MODEL_TIERS['advisor']['uses']:
        tier = 'advisor'
    else:
        tier = 'standard'
    spec = MODEL_TIERS[tier]
    spec = {**spec, 'model': tier_model(tier)}
    if tier == 'advisor' and executing_tier:
        if executing_tier not in MODEL_TIERS:
            raise ValueError('Geçersiz yürütücü model kademesi.')
        if MODEL_TIERS[executing_tier]['rank'] >= spec['rank']:
            raise ValueError('Danışman modeli, işi yürüten modelden daha güçlü olmalı.')
    return {
        'tier': tier,
        'label': spec['label'],
        'model': spec['model'],
        'rank': spec['rank'],
        'estimated_1k_input_micros': model_usage.estimate(spec['model'], 1000, 0),
        'estimated_1k_output_micros': model_usage.estimate(spec['model'], 0, 1000),
        'environment': environment,
        'risk': risk,
        'task_kind': kind or 'standard',
    }


def verification_cell(environment, risk, *, files_changed=1, lines_changed=20):
    """Environment x Risk verification matrix (no unnecessary overhead, strict on R3)."""
    if environment not in ENVIRONMENTS:
        raise ValueError('Ortam E1, E2 veya E3 olmalı.')
    if risk not in RISKS:
        raise ValueError('Risk düzeyi R1, R2 veya R3 olmalı.')
    small_change = (type(files_changed) is int and files_changed <= 1 and
                    type(lines_changed) is int and lines_changed < 30)
    if environment == 'E3':
        return {
            'environment': environment, 'risk': risk,
            'reviewer_required': False, 'reviewer_tier': None,
            'max_review_rounds': 0, 'full_suite_required': False,
            'mutation_check_required': False, 'owner_publish_approval': False,
            'strategy': 'Yalnız canlı doğrulama: ilgili sayfayı/çıktıyı kontrol et, testleri tekrar koşma.',
        }
    if environment == 'E1':
        reviewer_required = (risk == 'R3')
        return {
            'environment': environment, 'risk': risk,
            'reviewer_required': reviewer_required,
            'reviewer_tier': 'standard' if reviewer_required else None,
            'max_review_rounds': 2 if reviewer_required else 0,
            'full_suite_required': False,
            'mutation_check_required': (risk == 'R3'),
            'owner_publish_approval': False,
            'strategy': 'İlgili testi 1 kez koş; R1/R2’de şef farka bakar, R3’te orta kademe bağımsız denetçi gerekir.',
        }
    # E2: going live / release candidate
    if small_change and risk == 'R1':
        reviewer_required = False
        reviewer_tier = None
        max_rounds = 0
    elif risk == 'R3':
        reviewer_required = True
        reviewer_tier = 'strong'
        max_rounds = 3
    else:
        reviewer_required = True
        reviewer_tier = 'standard'
        max_rounds = 2
    return {
        'environment': environment, 'risk': risk,
        'reviewer_required': reviewer_required,
        'reviewer_tier': reviewer_tier,
        'max_review_rounds': max_rounds,
        'full_suite_required': True,
        'mutation_check_required': (risk == 'R3'),
        'owner_publish_approval': (risk == 'R3'),
        'strategy': 'İlgili test + tam takım 1 kez; R2’de orta, R3’te güçlü bağımsız denetçi ve canlıya açmadan sahip onayı.',
    }


def save_free_limit(db, data):
    resource = studio.field(data, 'resource', 64)
    if not re.fullmatch(r'[A-Za-z0-9_.:-]{2,64}', resource):
        raise ValueError('Kaynak kimliği harf, rakam veya _ . : - içermeli.')
    label = studio.field(data, 'label', 120)
    period = studio.field(data, 'period', 32, False) or 'daily'
    limit_units = data.get('limit_units')
    used_units = data.get('used_units', 0)
    if type(limit_units) is not int or not 1 <= limit_units <= 1_000_000_000:
        raise ValueError('Ücretsiz sınır pozitif tam sayı olmalı.')
    if type(used_units) is not int or not 0 <= used_units <= limit_units:
        raise ValueError('Kullanılan miktar 0 ile üst sınır arasında olmalı.')
    now = studio.stamp()
    db.execute('INSERT OR REPLACE INTO orchestra_free_limits VALUES(?,?,?,?,?,?)',
               (resource, label, period, limit_units, used_units, now))
    ceiling = max(1, math.floor(limit_units * FREE_TIER_RATIO))
    return {'resource': resource, 'label': label, 'period': period,
            'limit_units': limit_units, 'hard_ceiling_99': ceiling,
            'used_units': used_units, 'remaining': max(0, ceiling - used_units)}


def _period_key(period, iso_stamp):
    p = str(period or 'daily').strip().lower()
    ts = str(iso_stamp or '')
    if p == 'hourly':
        return ts[:13]
    if p == 'monthly':
        return ts[:7]
    if p == 'daily':
        return ts[:10]
    return ''


def _effective_used(db, row, now_iso=None):
    """Reset used_units automatically when a new daily/monthly/hourly period starts."""
    import model_usage
    now_str = now_iso or studio.stamp()
    # B2: günlük kota Pasifik gece yarısı yenilenir; ekrana bakmak sayacı UTC'de erken sıfırlamasın (``reserve`` ile aynı gün)
    key = (lambda s: s and model_usage._day_key(row['resource'], s)) if str(row['period']).strip().lower() == 'daily' else \
        (lambda s: _period_key(row['period'], s))
    cur_key, prev_key = key(now_str), key(row['updated'])
    if cur_key and prev_key and cur_key != prev_key and row['used_units'] != 0:
        db.execute('UPDATE orchestra_free_limits SET used_units=0, updated=? WHERE resource=?',
                   (now_str, row['resource']))
        return 0
    return int(row['used_units'])


def consume_free_limit(db, resource, increment=1, *, now_iso=None):
    """Hard-stop at 99% of configured free tier so usage never spills to paid; resets automatically each period."""
    if type(increment) is not int or increment < 1:
        raise ValueError('Artış pozitif tam sayı olmalı.')
    row = db.execute('SELECT * FROM orchestra_free_limits WHERE resource=?', (resource,)).fetchone()
    if not row:
        return {'resource': resource, 'tracked': False}
    now_str = now_iso or studio.stamp()
    used = _effective_used(db, row, now_str)
    ceiling = max(1, math.floor(row['limit_units'] * FREE_TIER_RATIO))
    if used + increment > ceiling:
        raise ValueError(
            f"{row['label']} ücretsiz sınırının %99 tavanına ({ceiling}/{row['limit_units']}) ulaşıldı; ücretliye taşmadan durduruldu.")
    new_used = used + increment
    db.execute('UPDATE orchestra_free_limits SET used_units=?, updated=? WHERE resource=?',
               (new_used, now_str, resource))
    return {'resource': resource, 'tracked': True, 'used_units': new_used,
            'hard_ceiling_99': ceiling, 'limit_units': row['limit_units'],
            'remaining': ceiling - new_used}


def list_free_limits(db, *, now_iso=None):
    items = []
    now_str = now_iso or studio.stamp()
    for row in db.execute('SELECT * FROM orchestra_free_limits ORDER BY resource').fetchall():
        used = _effective_used(db, row, now_str)
        ceiling = max(1, math.floor(row['limit_units'] * FREE_TIER_RATIO))
        items.append({**dict(row), 'used_units': used, 'hard_ceiling_99': ceiling,
                      'remaining': max(0, ceiling - used),
                      'blocked': used >= ceiling})
    return items


def validate_advisor_question(question):
    lines = [line.strip() for line in str(question or '').splitlines() if line.strip()]
    if not lines or len(lines) > ADVISOR_MAX_QUESTION_LINES:
        raise ValueError(f'Danışman sorusu en çok {ADVISOR_MAX_QUESTION_LINES} satır olmalı.')
    joined = '\n'.join(lines)
    for token in ('Karar:', 'A:', 'B:', 'Bildiklerim:'):
        if token not in joined:
            raise ValueError(f'Danışman sorusunda "{token}" alanı bulunmalı.')
    return joined


def record_advisor_query(db, data):
    """Record a bounded advisor consultation without letting advisor execute or write work files."""
    work = studio.field(data, 'work', 32)
    studio.work_row(db, work)
    job_id = studio.field(data, 'job', 32)
    job = db.execute('SELECT * FROM company_jobs WHERE id=? AND work=?', (job_id, work)).fetchone()
    if not job:
        raise ValueError('Danışman kaydı için bu eserin mevcut bir işini seç.')
    session_id = studio.field(data, 'session_id', 64)
    trigger = studio.field(data, 'trigger', 64)
    if trigger not in ADVISOR_TRIGGERS:
        raise ValueError('Geçerli bir danışman çağrı gerekçesi seç.')
    executing_tier = studio.field(data, 'executing_tier', 32)
    route = route_model('danisman', risk='R3', environment='E2', executing_tier=executing_tier)
    advisor_model = studio.field(data, 'advisor_model', 100, False) or route['model']
    per_job = db.execute('SELECT COUNT(*) FROM orchestra_advisor_queries WHERE job=?', (job_id,)).fetchone()[0]
    if per_job >= ADVISOR_MAX_PER_JOB:
        raise ValueError(f'Bu iş için en çok {ADVISOR_MAX_PER_JOB} danışman sorusu sorulabilir.')
    per_session = db.execute('SELECT COUNT(*) FROM orchestra_advisor_queries WHERE session_id=?', (session_id,)).fetchone()[0]
    if per_session >= ADVISOR_MAX_PER_SESSION:
        raise ValueError(f'Bu oturumda en çok {ADVISOR_MAX_PER_SESSION} danışman sorusu sorulabilir.')
    question = validate_advisor_question(data.get('question', ''))
    answer = studio.field(data, 'answer', 1200)
    word_count = len(answer.split())
    if word_count > ADVISOR_MAX_ANSWER_WORDS:
        raise ValueError(f'Danışman yanıtı en çok {ADVISOR_MAX_ANSWER_WORDS} kelime olmalı ({word_count} kelime).')
    identity = studio.identifier()
    db.execute('INSERT INTO orchestra_advisor_queries VALUES(?,?,?,?,?,?,?,?,?,?)',
               (identity, work, job_id, session_id, trigger, executing_tier,
                advisor_model, question, answer, studio.stamp()))
    return {
        'id': identity, 'work': work, 'job': job_id, 'session_id': session_id,
        'trigger': trigger, 'advisor_model': advisor_model,
        'job_queries_used': per_job + 1, 'job_queries_max': ADVISOR_MAX_PER_JOB,
        'session_queries_used': per_session + 1, 'session_queries_max': ADVISOR_MAX_PER_SESSION,
        'notice': 'Danışman yalnız karar önerir; dosya yazmaz, komut koşmaz ve denetçinin yerine geçmez.',
    }


ADVISOR_PROMPT = ("Sen sınırlı karar Danışmanısın. Dosya yazma, komut çalıştırma, "
                  "yalnız A veya B seçeneğinden birini gerekçesiyle EN FAZLA 90 kelimede öner.\n")


def advisor_limit(db, job_id, session_id):
    """Danışman payı dolduysa nedeni, dolmadıysa ''."""
    per_job = db.execute('SELECT COUNT(*) FROM orchestra_advisor_queries WHERE job=?', (job_id,)).fetchone()[0]
    if per_job >= ADVISOR_MAX_PER_JOB:
        return 'job_limit_reached'
    per_session = db.execute('SELECT COUNT(*) FROM orchestra_advisor_queries WHERE session_id=?', (session_id,)).fetchone()[0]
    return 'session_limit_reached' if per_session >= ADVISOR_MAX_PER_SESSION else ''


def advisor_question(decision_summary, option_a, option_b, facts):
    def _line(txt, limit=180):
        return ' '.join(str(txt or '').split())[:limit] or '-'

    return '\n'.join([
        f"Karar: {_line(decision_summary, 200)}",
        f"A: {_line(option_a, 140)}",
        f"B: {_line(option_b, 140)}",
        f"Bildiklerim: {_line(facts, 220)}",
    ])


def consult_advisor_if_needed(db, *, work, job_id, session_id, trigger, executing_tier,
                              decision_summary, option_a, option_b, facts,
                              model_call=None, live_advisor_model=''):
    """Bounded advisor bridge: <=8-line prompt, <=120-word answer, max 2/job & 6/session.
    A16: yazma işlemi sürerken modele çıkılmaz; çağıran cevabı önceden alıp ``model_call`` ile verir. Cevap yoksa
    danışılmamış sayılır, yerine hazır cümle konmaz."""
    if trigger not in ADVISOR_TRIGGERS:
        return {'consulted': False, 'reason': 'invalid_trigger'}
    if executing_tier not in ('cheap', 'standard', 'strong'):
        executing_tier = 'standard'
    limited = advisor_limit(db, job_id, session_id)
    if limited:
        return {'consulted': False, 'reason': limited}
    question = advisor_question(decision_summary, option_a, option_b, facts)
    raw_answer = ''
    if callable(model_call):
        try:
            raw_answer = str(model_call(ADVISOR_PROMPT + question) or '').strip()
        except Exception:
            raw_answer = ''
    if not raw_answer:
        return {'consulted': False, 'reason': 'no_answer'}
    words = raw_answer.split()
    if len(words) > ADVISOR_MAX_ANSWER_WORDS:
        raw_answer = ' '.join(words[:ADVISOR_MAX_ANSWER_WORDS - 1]) + '…'
    rec = record_advisor_query(db, {
        'work': work, 'job': job_id, 'session_id': session_id, 'trigger': trigger,
        'executing_tier': executing_tier, 'advisor_model': live_advisor_model,
        'question': question, 'answer': raw_answer[:1200],
    })
    return {'consulted': True, **rec, 'answer': raw_answer[:1200], 'question': question}


def _clean_list(values, label, limit=20):
    if values is None:
        return []
    if not isinstance(values, list) or len(values) > limit:
        raise ValueError(f'{label} en fazla {limit} maddelik liste olmalı.')
    out = []
    for item in values:
        text = str(item or '').strip()
        if not text or len(text) > 500:
            raise ValueError(f'{label} maddeleri boş olamaz ve en fazla 500 karakter olmalı.')
        out.append(text)
    return out


def record_structured_review(db, data):
    """Independent structured JSON reviewer."""
    work = studio.field(data, 'work', 32)
    studio.work_row(db, work)
    job_id = studio.field(data, 'job', 32)
    job = db.execute('SELECT * FROM company_jobs WHERE id=? AND work=?', (job_id, work)).fetchone()
    if not job:
        raise ValueError('Denetim için bu eserin mevcut işini seç.')
    latest = company_ops.latest_delivery(db, job_id)
    version = data.get('version', latest['version'] if latest else 1)
    if type(version) is not int or version < 1:
        raise ValueError('Geçerli bir teslim sürümü seç.')
    environment = studio.field(data, 'environment', 8, False) or 'E2'
    risk = studio.field(data, 'risk', 8, False) or 'R2'
    cell = verification_cell(environment, risk)
    producer = studio.field(data, 'producer', 100, False) or (job['agent'] or '')
    reviewer = studio.field(data, 'reviewer', 100)
    if producer and producer.casefold().strip() == reviewer.casefold().strip():
        raise ValueError('İşi yapan ajan kendi işini onaylayamaz; bağımsız denetçi seç.')
    verdict = studio.field(data, 'karar', 16)
    if verdict not in ('ONAY', 'DUZELT'):
        raise ValueError('Denetçi kararı yalnız ONAY veya DUZELT olmalı.')
    blockers = _clean_list(data.get('engeller'), 'Engeller')
    polishes = _clean_list(data.get('cilalar'), 'Cilalar')
    real_errors = _clean_list(data.get('gercekHatalari'), 'Gerçek hatalar')
    if verdict == 'ONAY' and (blockers or real_errors):
        raise ValueError('Engel veya gerçek hata varken ONAY verilemez.')
    if verdict == 'DUZELT' and not (blockers or real_errors):
        raise ValueError('DUZELT kararında en az bir engel veya gerçek hata belirtilmeli.')
    neighbors = data.get('neighbors') or {}
    if not isinstance(neighbors, dict):
        raise ValueError('Dört komşu kontrolü nesne olmalı.')
    clean_neighbors = {
        key: str(neighbors.get(key, '')).strip()[:400]
        for key in ('kullananlar', 'ikizler', 'karsi_parca', 'sessiz_hata', 'bakiye')
    }
    previous_rounds = db.execute(
        'SELECT COUNT(*) FROM orchestra_reviews WHERE job=? AND version=?', (job_id, version)).fetchone()[0]
    round_no = previous_rounds + 1
    max_rounds = max(cell['max_review_rounds'], 2)
    escalate = (verdict == 'DUZELT' and round_no >= max_rounds)
    reviewer_tier = cell['reviewer_tier'] or 'standard'
    identity = studio.identifier()
    db.execute('INSERT INTO orchestra_reviews VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',
               (identity, work, job_id, version, round_no, environment, risk,
                producer, reviewer, reviewer_tier, verdict,
                json.dumps(blockers, ensure_ascii=False),
                json.dumps(polishes, ensure_ascii=False),
                json.dumps(real_errors, ensure_ascii=False),
                json.dumps(clean_neighbors, ensure_ascii=False),
                int(escalate), studio.stamp()))
    result = {
        'id': identity, 'work': work, 'job': job_id, 'version': version,
        'round': round_no, 'max_rounds': max_rounds, 'environment': environment,
        'risk': risk, 'reviewer': reviewer, 'reviewer_tier': reviewer_tier,
        'karar': verdict, 'engeller': blockers, 'cilalar': polishes,
        'gercekHatalari': real_errors, 'neighbors': clean_neighbors,
        'escalate_to_owner': escalate,
    }
    if escalate:
        result['owner_brief'] = brief_report(
            happened=f"{job['title']} v{version}, {round_no} denetim turunda çözülemedi ({len(blockers)} engel).",
            next_step='Kararınızla ya kapsamı daraltıp yeniden düzenleyelim ya da farklı yaklaşımla ilerleyelim.',
            option_a='Engelleri kapatıp yeni sürüm (v' + str(version + 1) + ') üret.',
            option_b='İşi durdurup kapsamı yeniden tanımla.',
            recommendation='A',
        )
    return result


def list_reviews(db, work, job=''):
    query = 'SELECT * FROM orchestra_reviews WHERE work=?'
    params = [work]
    if job:
        query += ' AND job=?'
        params.append(job)
    query += ' ORDER BY created DESC, round DESC LIMIT 50'
    items = []
    for row in db.execute(query, params):
        item = dict(row)
        item['engeller'] = json.loads(item.pop('blockers'))
        item['cilalar'] = json.loads(item.pop('polishes'))
        item['gercekHatalari'] = json.loads(item.pop('real_errors'))
        item['neighbors'] = json.loads(item['neighbors'])
        item['karar'] = item.pop('verdict')
        item['escalate_to_owner'] = bool(item['escalate_to_owner'])
        items.append(item)
    return items


def brief_report(*, happened, next_step, option_a='', option_b='', recommendation=''):
    """Concise <=5-line owner summary following chief-reporting discipline."""
    lines = [
        'Ne oldu: ' + str(happened).strip()[:220],
        'Sıradaki adım: ' + str(next_step).strip()[:220],
    ]
    if option_a and option_b:
        rec = f' Önerim {recommendation}.' if recommendation in ('A', 'B') else ''
        lines.append(f'Karar: A: {str(option_a).strip()[:120]} | B: {str(option_b).strip()[:120]}.{rec}')
    return {'lines': lines[:5], 'text': '\n'.join(lines[:5])}


_CHEAP_KEYWORDS = (
    'özet', 'ozet', 'sınıfla', 'sinifla', 'biçim', 'bicim', 'liste', 'yazım', 'yazim',
    'imla', 'etiket', 'tara', 'tarama', 'kısalt', 'kisalt', 'format', 'başlık listesi',
)
_STRONG_KEYWORDS = (
    'güvenlik', 'guvenlik', 'para', 'bütçe', 'butce', 'harcama', 'yetki', 'silme', 'veri kaybı',
    'görsel yön', 'gorsel yon', 'sanat yön', 'sanat yon', 'sahne süreklili', 'klip yönetmen',
    'yayın onayı', 'canlı yayın', 'finans', 'sözleşme', 'telif',
)


# Word-start matching: a bare substring test made "paragraf", "aparat" and
# "yetkin" strong and "tarafından" cheap (S14 incelemesi).
_WORD_EXCEPTIONS = {
    'para': r'para(?!g|t|l|z)',      # paragraf, parat-, paralel, paraziti değil
    'yetki': r'yetki(?!n)',          # yetkin değil
    'tara': r'tara(?!f)',            # taraf değil
    'liste': r'liste',
}


def _hit(lower, keywords):
    for token in keywords:
        pattern = _WORD_EXCEPTIONS.get(token, re.escape(token))
        if re.search(r'(?<![\w])' + pattern, lower):
            return True
    return False


def recommend_for_prompt(db, text, *, risk='R2', environment='E1'):
    """Recommend the most economical sufficient model tier from a user prompt/brief."""
    raw = str(text or '').strip()
    lower = raw.casefold()
    if _hit(lower, _STRONG_KEYWORDS):
        task_kind = 'guvenlik_denetimi' if _hit(lower, ('güvenlik', 'guvenlik', 'para', 'bütçe', 'yetki', 'silme', 'veri kaybı', 'finans')) else 'gorsel_yon'
        reason = 'Görsel sanat yönü, yetki, bütçe veya veri güvenliği riski içerdiği için Güçlü kademe önerildi.'
    elif raw and len(raw) <= 280 and _hit(lower, _CHEAP_KEYWORDS):
        task_kind = 'ozet'
        reason = 'Kısa özet, sınıflama veya mekanik biçimlendirme işi olduğu için en ekonomik kademe önerildi.'
    else:
        task_kind = 'uretim'
        reason = 'Standart üretim, araştırma, metin veya kurgu planı için Orta (varsayılan) kademe önerildi.'
    route = route_model(task_kind, risk=risk, environment=environment)
    limits = list_free_limits(db) if db is not None else []
    free_gate = next((item for item in limits if item['resource'] == 'gemini_free'), None)
    return {
        **route,
        'reason': reason,
        'free_gate': free_gate,
    }


def handoff_brief(db, work=''):
    """Generate an honest, concise DEVIR handoff package strictly from real DB records."""
    scope_work = None
    if work:
        scope_work = dict(studio.work_row(db, work))
    params = (work,) if work else ()
    work_filter = ' AND work=?' if work else ''

    active_tasks = [
        dict(r) for r in db.execute(
            f"SELECT id,title,state,assigned_role,work FROM tasks WHERE state IN ('Kuyrukta','Çalışıyor','Onay bekliyor'){work_filter} ORDER BY created DESC LIMIT 12",
            params,
        )
    ]
    open_jobs = [
        dict(r) for r in db.execute(
            f"SELECT id,work,room,agent,title,state FROM company_jobs WHERE state IN ('Açık','Çalışıyor'){work_filter} ORDER BY created DESC LIMIT 12",
            params,
        )
    ]
    runs_query = (
        "SELECT id,work,goal,state,error,created FROM personal_runs "
        "WHERE state IN ('running','queued','awaiting_review','awaiting_revision','blocked')"
        + work_filter + " ORDER BY created DESC LIMIT 12"
    )
    active_runs = [dict(r) for r in db.execute(runs_query, params)]
    open_blockers = [
        {
            'id': r['id'], 'work': r['work'], 'job': r['job'], 'round': r['round'],
            'reviewer': r['reviewer'], 'engeller': json.loads(r['blockers']),
        }
        for r in db.execute(
            f"SELECT id,work,job,round,reviewer,blockers FROM orchestra_reviews WHERE verdict='DUZELT'{work_filter} ORDER BY created DESC LIMIT 8",
            params,
        )
    ]
    # S5/S23 sonrası geçerli kararlar kapsamlı karar katmanında; eski "Karar" notlarından
    # yalnız henüz taşınmamış olanlar eklenir (taşınan not kararın kopyası olurdu).
    decisions = []
    if db.execute("SELECT 1 FROM sqlite_master WHERE name='memory_decisions'").fetchone():
        import memory_layers
        if work:
            scoped = memory_layers.recall(db, work=work, query='')['decisions']
        else:
            scoped = [d for d in memory_layers.list_decisions(db, include_inactive=False) if d['state'] == 'active']
        decisions = [{'id': d['id'], 'work': work, 'room': '', 'agent': '', 'scope': d['scope_kind'],
                      'note': d['title'] or d['note'], 'created': d['created']} for d in scoped[:6]]
    moved = set()
    if db.execute("SELECT 1 FROM sqlite_master WHERE name='memory_legacy_reviews'").fetchone():
        moved = {r[0] for r in db.execute("SELECT memory FROM memory_legacy_reviews WHERE state='moved'")}
    legacy = [
        dict(r) for r in db.execute(
            "SELECT m.id,m.work,m.room,m.agent,m.note,m.created FROM memory m "
            "WHERE m.kind='Karar' AND NOT EXISTS (SELECT 1 FROM memory newer WHERE newer.supersedes=m.id)"
            + (' AND m.work=?' if work else '') + " ORDER BY m.created DESC LIMIT 6",
            params,
        )
    ]
    decisions = sorted(decisions + [d for d in legacy if d['id'] not in moved], key=lambda d: d['created'], reverse=True)[:6]  # son söz önde
    lessons = [
        dict(r) for r in db.execute(
            "SELECT id,work,room,agent,subject,kind,note FROM work_lessons WHERE 1=1"
            + work_filter + " ORDER BY created DESC LIMIT 5",
            params,
        )
    ]
    free_limits = list_free_limits(db)

    if open_blockers:
        next_step = f"{len(open_blockers)} bağımsız denetçi engelini kapatıp yeni sürüm incelemesi yap."
    elif any(r['state'] == 'awaiting_review' for r in active_runs):
        next_step = 'İnceleme bekleyen otonom teslimleri toplu karar kutusundan gözden geçir.'
    elif any(t['state'] == 'Onay bekliyor' for t in active_tasks):
        next_step = 'Onay bekleyen Meczup görevlerini incele veya düzeltme iste.'
    elif open_jobs:
        next_step = f"Açık {len(open_jobs)} oda işinden sıradakini yürüt veya teslim al."
    else:
        next_step = 'Açık blokaj yok; yeni eser adımı veya cihaz/yayın kabulü başlatılabilir.'

    header = f"DEVİR ÖZETİ · {scope_work['title']}" if scope_work else 'DEVİR ÖZETİ · Tüm Atölye'
    lines = [
        header,
        f"Tarih: {studio.stamp()}",
        f"Etkin görev: {len(active_tasks)} | Açık oda işi: {len(open_jobs)} | Aktif/bekleyen üretim: {len(active_runs)} | Açık denetim engeli: {len(open_blockers)}",
    ]
    if open_blockers:
        b = open_blockers[0]
        lines.append(f"Öncelikli engel: {b['reviewer']} (tur {b['round']}) — {', '.join(b['engeller'][:2])}")
    if active_runs:
        lines.append('Üretim akışları: ' + '; '.join(f"{r['id']}={r['state']}" for r in active_runs[:4]))
    if open_jobs:
        lines.append('Açık oda işleri: ' + '; '.join(f"{j['room']}/{j['agent']}: {j['title']}" for j in open_jobs[:3]))
    if decisions:
        lines.append('Geçerli kararlar: ' + '; '.join(d['note'][:70] for d in decisions[:3]))
    if lessons:
        lines.append('Hata/öğrenme dersleri: ' + '; '.join(f"{l['agent']}: {l['note'][:60]}" for l in lessons[:2]))
    if free_limits:
        lines.append('Ücretsiz %99 sınırı: ' + '; '.join(f"{f['label']} {f['used_units']}/{f['hard_ceiling_99']}" for f in free_limits[:3]))
    lines.append('Sıradaki adım: ' + next_step)
    honesty_notice = 'Bu özet yalnızca yerel veritabanındaki gerçek kayıtlardan derlenmiştir; doğrulanmamış cihaz, canlı yayın veya sanat kabulü içermez.'
    lines.append('Dürüstlük sınırı: ' + honesty_notice)

    return {
        'work': work,
        'work_title': scope_work['title'] if scope_work else '',
        'generated_at': studio.stamp(),
        'counts': {
            'active_tasks': len(active_tasks),
            'open_jobs': len(open_jobs),
            'active_runs': len(active_runs),
            'open_blockers': len(open_blockers),
            'active_decisions': len(decisions),
            'active_lessons': len(lessons),
        },
        'active_tasks': active_tasks,
        'open_jobs': open_jobs,
        'active_runs': active_runs,
        'open_blockers': open_blockers,
        'decisions': decisions,
        'lessons': lessons,
        'free_limits': free_limits,
        'next_step': next_step,
        'honesty_notice': honesty_notice,
        'markdown': '\n'.join(lines),
    }


def overview(db, work=''):
    result = {
        'tiers': {name: {**spec, 'model': tier_model(name)} for name, spec in MODEL_TIERS.items()},
        'advisor_triggers': ADVISOR_TRIGGERS,
        'free_limits': list_free_limits(db),
    }
    if work:
        studio.work_row(db, work)
        result['reviews'] = list_reviews(db, work)
        result['advisor_queries'] = [
            dict(r) for r in db.execute(
                'SELECT * FROM orchestra_advisor_queries WHERE work=? ORDER BY created DESC LIMIT 20', (work,))
        ]
    return result
