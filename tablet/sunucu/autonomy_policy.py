"""GEL-025 (K4 + K13): Three-tier Autonomy Policy, Rule-Based Meczup Approval,
Once-Per-Work Unpublished Poem Consent, and Sealed-Book Full-Text Leak Guard.

K4 Layers:
1. Tier 1 (Auto): All internal Atelier work (Meczup/Room/Agent chats, drafts,
   files, subtitles/translations, local 2.5D video, free-tier %99-guarded brain calls).
2. Tier 2 (Auto within cap, ask on overrun): Paid model/credit usage inside the
   owner's monthly or per-work budget ceiling; always recorded in accounting.
3. Tier 3 (Always owner approval — EXCEPT owner-preapproved routine rules):
   - Major artwork/video publishing & visibility changes (single approval + schedule
     covers both private upload and timed publish!)
   - Sending external emails / collaborations / sponsorships
   - Dispatching paid external generation jobs (Suno / Flow)
   - Over-cap spending
   - Editing/deleting sealed book or master originals
   - Political or sensitive/controversial public content (NEVER banned — routed to owner!)
   * Rule-based Meczup approval: Routine interactions (e.g. thanking fans, greeting
     replies, preapproved routine posts) proceed under Meczup approval when enabled.
   * Unpublished poem exception: Once-per-work toggle (`allow_full_text_ai`), never
     nagging per message.
"""
import re
import workspace_tools as studio

SENSITIVE_KEYWORDS = (
    'siyaset', 'siyasi', 'seçim', 'secim', 'meclis', 'hükümet', 'hukumet',
    'iktidar', 'muhalefet', 'parti', 'cumhurbaşkan', 'bakanlık', 'yasa', 'anayasa',
    'protesto', 'deprem', 'afet', '6 şubat', '6 subat', 'şehit', 'savaş', 'savas',
    'telif', 'dava', 'sponsor', 'reklam teklifi', 'iş birliği', 'fiyat teklifi',
    'ücret', 'hakaret', 'küfür', 'şikayet', 'boykot',
)

DEFAULT_SETTINGS = {
    'layer1_auto': 1,
    'layer2_monthly_cap_micros': 10_000_000,  # S4: $10.00 = Google AI Pro monthly Cloud credit
    'layer2_work_cap_micros': 2_000_000,      # $2.00 default per-work cap
    'auto_reply_routine_comments': 1,         # K4: Meczup approves simple fan replies
    'auto_publish_routine_posts': 0,          # Owner can toggle ON if desired
    'require_owner_political_sensitive': 1,   # Political/sensitive never banned, routed to owner
    'single_publish_schedule_approval': 1,    # K4: 1 approval covers upload + timed publish
}


def initialize(db):
    db.executescript('''
      CREATE TABLE IF NOT EXISTS autonomy_settings(
        id INTEGER PRIMARY KEY,
        layer1_auto INTEGER NOT NULL DEFAULT 1,
        layer2_monthly_cap_micros INTEGER NOT NULL DEFAULT 10000000,
        layer2_work_cap_micros INTEGER NOT NULL DEFAULT 2000000,
        auto_reply_routine_comments INTEGER NOT NULL DEFAULT 1,
        auto_publish_routine_posts INTEGER NOT NULL DEFAULT 0,
        require_owner_political_sensitive INTEGER NOT NULL DEFAULT 1,
        single_publish_schedule_approval INTEGER NOT NULL DEFAULT 1,
        updated TEXT NOT NULL
      );
      CREATE TABLE IF NOT EXISTS work_ai_permissions(
        work TEXT PRIMARY KEY,
        allow_full_text_ai INTEGER NOT NULL DEFAULT 0,
        sealed_book_shield INTEGER NOT NULL DEFAULT 1,
        max_public_excerpt_lines INTEGER NOT NULL DEFAULT 8,
        updated TEXT NOT NULL
      );
      CREATE TABLE IF NOT EXISTS autonomy_audit_log(
        id TEXT PRIMARY KEY,
        action_kind TEXT NOT NULL,
        tier INTEGER NOT NULL,
        decision TEXT NOT NULL,
        work TEXT NOT NULL DEFAULT '',
        detail TEXT NOT NULL DEFAULT '',
        created TEXT NOT NULL
      );
    ''')
    columns = {row[1] for row in db.execute('PRAGMA table_info(autonomy_settings)')}
    if 'overage_month' not in columns:
        db.execute("ALTER TABLE autonomy_settings ADD COLUMN overage_month TEXT NOT NULL DEFAULT ''")
    if 'overage_extra_micros' not in columns:
        db.execute('ALTER TABLE autonomy_settings ADD COLUMN overage_extra_micros INTEGER NOT NULL DEFAULT 0')
    if not db.execute('SELECT 1 FROM autonomy_settings WHERE id=1').fetchone():
        db.execute(
            '''INSERT INTO autonomy_settings(id,layer1_auto,layer2_monthly_cap_micros,layer2_work_cap_micros,
                auto_reply_routine_comments,auto_publish_routine_posts,require_owner_political_sensitive,
                single_publish_schedule_approval,updated) VALUES(1,?,?,?,?,?,?,?,?)''',
            (
                DEFAULT_SETTINGS['layer1_auto'],
                DEFAULT_SETTINGS['layer2_monthly_cap_micros'],
                DEFAULT_SETTINGS['layer2_work_cap_micros'],
                DEFAULT_SETTINGS['auto_reply_routine_comments'],
                DEFAULT_SETTINGS['auto_publish_routine_posts'],
                DEFAULT_SETTINGS['require_owner_political_sensitive'],
                DEFAULT_SETTINGS['single_publish_schedule_approval'],
                studio.stamp(),
            ),
        )


def get_policy(db):
    row = db.execute('SELECT * FROM autonomy_settings WHERE id=1').fetchone()
    if not row:
        initialize(db)
        row = db.execute('SELECT * FROM autonomy_settings WHERE id=1').fetchone()
    d = dict(row)
    d['layer1_auto'] = bool(d['layer1_auto'])
    d['auto_reply_routine_comments'] = bool(d['auto_reply_routine_comments'])
    d['auto_publish_routine_posts'] = bool(d['auto_publish_routine_posts'])
    d['require_owner_political_sensitive'] = bool(d['require_owner_political_sensitive'])
    d['single_publish_schedule_approval'] = bool(d['single_publish_schedule_approval'])
    d['monthly_cap_usd'] = round(d['layer2_monthly_cap_micros'] / 1_000_000, 4)
    d['work_cap_usd'] = round(d['layer2_work_cap_micros'] / 1_000_000, 4)
    d['effective_monthly_cap_micros'] = effective_monthly_cap(db, d)
    return d


BUDGET_WARN_RATIO = 0.8


def effective_monthly_cap(db, policy=None, month=None):
    """S4: monthly cap plus the owner's one-time overage for the current month only."""
    row = policy if policy is not None else dict(db.execute('SELECT * FROM autonomy_settings WHERE id=1').fetchone() or {})
    cap = int(row.get('layer2_monthly_cap_micros') or 0)
    if cap <= 0:
        return 0
    month = month or studio.stamp()[:7]
    extra = int(row.get('overage_extra_micros') or 0) if row.get('overage_month') == month else 0
    return cap + max(0, extra)


def budget_status(db, month=None):
    """S4: spend vs. cap with a warning level at 80% and a hard stop at 100%."""
    month = month or studio.stamp()[:7]
    pol = get_policy(db)
    cap = effective_monthly_cap(db, pol, month)
    spent = int(db.execute(
        "SELECT COALESCE(SUM(micros),0) FROM model_usage WHERE created LIKE ? AND state NOT IN ('Bütçe bekliyor','cancelled')",
        (month + '%',)).fetchone()[0] or 0)
    ratio = (spent / cap) if cap > 0 else 0.0
    level = 'off' if cap <= 0 else ('over' if ratio >= 1 else ('warn' if ratio >= BUDGET_WARN_RATIO else 'ok'))
    messages = {
        'off': 'Aylık harcama tavanı kapalı.',
        'ok': 'Aylık bütçe içinde.',
        'warn': f'Aylık bütçenin %{int(ratio * 100)} kısmı kullanıldı; Meczup bu ay odalara otomatik Pro izni vermez.',
        'over': 'Aylık tavana ulaşıldı; ücretli çağrılar durdu. Gerekirse bu ay için tek seferlik aşım onayı ver.',
    }
    return {'month': month, 'spent_micros': spent, 'cap_micros': cap,
            'base_cap_micros': int(pol['layer2_monthly_cap_micros']),
            'overage_micros': cap - int(pol['layer2_monthly_cap_micros']) if cap else 0,
            'spent_usd': round(spent / 1_000_000, 4), 'cap_usd': round(cap / 1_000_000, 4),
            'ratio': round(ratio, 4), 'level': level, 'message': messages[level]}


def grant_overage(db, extra_usd, month=None):
    """S4: owner-only, one-time extra budget valid until the end of the current month."""
    try:
        extra = int(round(float(extra_usd) * 1_000_000))
    except (TypeError, ValueError):
        raise ValueError('Aşım tutarını dolar olarak yaz.')
    if not 0 < extra <= 100_000_000:
        raise ValueError('Tek seferlik aşım 0 ile 100 dolar arasında olmalı.')
    month = month or studio.stamp()[:7]
    db.execute('UPDATE autonomy_settings SET overage_month=?, overage_extra_micros=?, updated=? WHERE id=1',
               (month, extra, studio.stamp()))
    log_decision(db, 'budget_overage', 3, 'owner_approved', detail=f'{month} için +${extra / 1_000_000:.2f}')
    return budget_status(db, month)


def update_policy(db, data):
    cur = get_policy(db)
    def _b(key):
        val = data.get(key)
        return int(bool(val)) if val is not None else int(cur[key])

    def _cap(micro_key, usd_key):
        if micro_key in data and data[micro_key] is not None:
            v = int(data[micro_key])
        elif usd_key in data and data[usd_key] not in (None, ''):
            v = int(round(float(data[usd_key]) * 1_000_000))
        else:
            v = int(cur[micro_key])
        if not 0 <= v <= 10_000_000_000:
            raise ValueError('Bütçe tavanı geçersiz.')
        return v

    monthly = _cap('layer2_monthly_cap_micros', 'monthly_cap_usd')
    per_work = _cap('layer2_work_cap_micros', 'work_cap_usd')
    db.execute(
        '''UPDATE autonomy_settings
           SET layer1_auto=?,layer2_monthly_cap_micros=?,layer2_work_cap_micros=?,
               auto_reply_routine_comments=?,auto_publish_routine_posts=?,
               require_owner_political_sensitive=?,single_publish_schedule_approval=?,updated=?
           WHERE id=1''',
        (_b('layer1_auto'), monthly, per_work,
         _b('auto_reply_routine_comments'), _b('auto_publish_routine_posts'),
         _b('require_owner_political_sensitive'), _b('single_publish_schedule_approval'),
         studio.stamp()),
    )
    return get_policy(db)


def work_permission(db, work):
    if not work:
        return {'work': '', 'allow_full_text_ai': True, 'sealed_book_shield': False, 'max_public_excerpt_lines': 8}
    row = db.execute('SELECT * FROM work_ai_permissions WHERE work=?', (work,)).fetchone()
    if row:
        d = dict(row)
        d['allow_full_text_ai'] = bool(d['allow_full_text_ai'])
        d['sealed_book_shield'] = bool(d['sealed_book_shield'])
        return d
    # Check if work looks like the sealed poetry book (Meczup / Kitap / Şiir)
    w = db.execute('SELECT title,kind FROM works WHERE id=?', (work,)).fetchone()
    blob = f"{(w['title'] if w else '')} {(w['kind'] if w else '')}".lower()
    is_book = any(k in blob for k in ('meczup', 'kitap', 'şiir', 'siir', 'asıldan', 'asildan'))
    return {
        'work': work,
        'allow_full_text_ai': not is_book,
        'sealed_book_shield': is_book,
        'max_public_excerpt_lines': 8,
    }


def set_work_permission(db, work, *, allow_full_text_ai=None, sealed_book_shield=None, max_public_excerpt_lines=None):
    studio.work_row(db, work)
    cur = work_permission(db, work)
    allow_ai = int(cur['allow_full_text_ai'] if allow_full_text_ai is None else bool(allow_full_text_ai))
    shield = int(cur['sealed_book_shield'] if sealed_book_shield is None else bool(sealed_book_shield))
    max_lines = int(cur['max_public_excerpt_lines'] if max_public_excerpt_lines is None else max(2, min(40, int(max_public_excerpt_lines))))
    db.execute(
        'INSERT OR REPLACE INTO work_ai_permissions VALUES(?,?,?,?,?)',
        (work, allow_ai, shield, max_lines, studio.stamp()),
    )
    return work_permission(db, work)


def detect_sensitivity(text):
    """Detect political, disaster, legal, or sensitive content (NEVER blocks, only classifies)."""
    low = (text or '').lower().replace('i\u0307', 'i')
    hits = [kw for kw in SENSITIVE_KEYWORDS if kw in low]
    return ('sensitive' if hits else 'normal'), hits[:5]


def monthly_spend_micros(db):
    month_prefix = studio.stamp()[:7]
    row = db.execute(
        "SELECT COALESCE(SUM(micros),0) FROM model_usage WHERE created LIKE ? AND state!='cancelled'",
        (month_prefix + '%',),
    ).fetchone()
    return int(row[0] or 0) if row else 0


def work_spend_micros(db, work):
    if not work:
        return 0
    row = db.execute(
        "SELECT COALESCE(SUM(micros),0) FROM model_usage WHERE work=? AND state!='cancelled'",
        (work,),
    ).fetchone()
    return int(row[0] or 0) if row else 0


def classify_action(db, kind, *, work='', cost_micros=0, text='', sensitivity='', platform='',
                    content_type='', reply_text='', room='', agent='', category=''):
    """Classify any Atelier action according to the K4 3-tier policy (+ S1 trust, S2 always-approval)."""
    pol = get_policy(db)
    det_sens, hits = detect_sensitivity(text)
    eff_sens = sensitivity or det_sens

    # Layer 1 — Internal Atelier work & free-tier brain calls
    if kind in ('chat', 'room_chat', 'agent_chat', 'internal_draft', 'file_organize',
                'subtitle_draft', 'translation_draft', 'local_25d_video', 'research_draft'):
        if cost_micros <= 0:
            return {'tier': 1, 'decision': 'auto', 'sensitivity': eff_sens, 'hits': hits,
                    'reason': 'K4 Katman 1: Atölye içi iş kendiliğinden ilerler.'}
        # Paid brain call falls through to Layer 2 budget ceiling check
        kind = 'paid_model_call'

    # Layer 2 — Paid usage within owner's cap
    if kind == 'paid_model_call':
        m_cap = pol['effective_monthly_cap_micros']
        w_cap = pol['layer2_work_cap_micros']
        m_used = monthly_spend_micros(db)
        w_used = work_spend_micros(db, work)
        if m_cap > 0 and (m_used + cost_micros) > m_cap:
            return {'tier': 3, 'decision': 'owner_required', 'sensitivity': eff_sens, 'hits': hits,
                    'reason': f'Aylık harcama tavanı (${m_cap/1e6:.2f}) aşılıyor; sahip onayı gerekir.'}
        if work and w_cap > 0 and (w_used + cost_micros) > w_cap:
            return {'tier': 3, 'decision': 'owner_required', 'sensitivity': eff_sens, 'hits': hits,
                    'reason': f'Eser bütçe tavanı (${w_cap/1e6:.2f}) aşılıyor; sahip onayı gerekir.'}
        return {'tier': 2, 'decision': 'auto', 'sensitivity': eff_sens, 'hits': hits,
                'reason': 'K4 Katman 2: Onaylı harcama tavanı içinde kendiliğinden ilerler ve Muhasebe’ye yazılır.'}

    # S1 + S2: public posts and comment replies. S2 always reaches the owner, even under trust;
    # otherwise a trusted unit (content type x platform) proceeds under Meczup approval.
    if kind in ('routine_comment_reply', 'routine_social_post'):
        import trust_system
        is_comment = kind == 'routine_comment_reply'
        ctype = content_type or ('yorum_rutin' if is_comment else 'paylasim')
        ev = trust_system.evaluate(
            db, content_type=ctype, platform=platform, text=text, reply_text=reply_text, work=work,
            room=room, agent=agent, category=category, sensitivity=eff_sens, sensitive_hits=hits,
            require_sensitive=pol['require_owner_political_sensitive'])
        base = {'sensitivity': eff_sens, 'hits': hits, 'trust': ev}
        if ev['reasons']:
            return {'tier': 3, 'decision': 'owner_required', **base,
                    'reason': trust_system.reason_line(ev['reasons'])}
        if is_comment and ctype == 'yorum_rutin':
            if not pol['auto_reply_routine_comments']:
                return {'tier': 3, 'decision': 'owner_required', **base,
                        'reason': 'Otomatik yorum yanıtı kapalı; sahip onayı bekleniyor.'}
            if ev['trusted']:
                return {'tier': 2, 'decision': 'meczup_approved', **base,
                        'reason': 'Rutin yorum yanıtı: Meczup + Sosyal Medya koordinatörü denetiminden geçti.'}
            return {'tier': 3, 'decision': 'owner_required', **base,
                    'reason': ev['label'] + ': olumsuz tepki sonrası onay sende.'}
        if ev['trusted']:
            return {'tier': 2, 'decision': 'meczup_approved', **base,
                    'reason': 'Güven: ' + ev['label'] + ' · tek dokunuşla geri alınır.'}
        if not is_comment and pol['auto_publish_routine_posts']:
            return {'tier': 2, 'decision': 'meczup_approved', **base,
                    'reason': 'K4 Kural Defteri: Rutin günlük paylaşım Meczup onayıyla takvime alınır.'}
        return {'tier': 3, 'decision': 'owner_required', **base,
                'reason': trust_system.waiting_line(db, ev)}

    # Layer 3 — Irreversible / External actions always require owner approval
    return {'tier': 3, 'decision': 'owner_required', 'sensitivity': eff_sens, 'hits': hits,
            'reason': 'K4 Katman 3: Dışarı çıkan veya geri alınamayan eylem sahip onayı ister.'}


def check_sealed_book_leak(db, work, public_text):
    """K13 guard: ensure videos/posts never leak full poems from the sealed Meczup book.

    Allows selected excerpts/verses used in songs (default <= 8 poetic lines),
    while warning/blocking full-poem publication to protect 'yayımlanmamış eser' status.
    """
    perm = work_permission(db, work) if work else {'sealed_book_shield': False, 'max_public_excerpt_lines': 8}
    if not perm.get('sealed_book_shield'):
        return {'blocked': False, 'lines': 0, 'reason': ''}
    lines = [ln.strip() for ln in (public_text or '').splitlines() if ln.strip() and not ln.strip().startswith('#')]
    limit = int(perm.get('max_public_excerpt_lines') or 8)
    # Also check overlap against stored book document revisions if present
    doc_overlap = 0.0
    if work:
        try:
            doc = db.execute(
                'SELECT content FROM document_versions WHERE work=? ORDER BY version DESC LIMIT 1',
                (work,),
            ).fetchone()
            if doc and doc['content']:
                src_lines = {ln.strip().lower() for ln in doc['content'].splitlines() if len(ln.strip()) >= 12}
                pub_lines = {ln.lower() for ln in lines if len(ln) >= 12}
                if src_lines and pub_lines:
                    matched = len(src_lines & pub_lines)
                    doc_overlap = matched / max(1, min(len(src_lines), 16))
                    if matched > limit:
                        return {
                            'blocked': True,
                            'lines': matched,
                            'overlap': round(doc_overlap, 2),
                            'reason': f'K13 Kitap Kalkanı: Mühürlü kitaptan {matched} dize (sınır {limit}) kamuya açık metinde bulundu. Yalnız şarkıya giren kısa kesitler paylaşılabilir.',
                        }
        except Exception:
            pass
    # Heuristic check for long verse blocks exceeding owner's configured excerpt line limit
    short_verse_lines = [ln for ln in lines if 8 <= len(ln) <= 90]
    if len(short_verse_lines) > limit:
        return {
            'blocked': True,
            'lines': len(short_verse_lines),
            'overlap': round(doc_overlap, 2),
            'reason': f'K13 Kitap Kalkanı: Kamuya açık metin {len(short_verse_lines)} dize içeriyor (sınır {limit}); tam şiir paylaşımı yerine kısa kesit kullan.',
        }
    return {'blocked': False, 'lines': len(lines), 'overlap': round(doc_overlap, 2), 'reason': ''}


def log_decision(db, action_kind, tier, decision, *, work='', detail=''):
    db.execute(
        'INSERT INTO autonomy_audit_log VALUES(?,?,?,?,?,?,?)',
        (studio.identifier(), action_kind[:60], int(tier), decision[:40], work[:32], detail[:500], studio.stamp()),
    )
