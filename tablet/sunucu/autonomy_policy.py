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
   - Paid external generation that exceeds a provider's credit or adds an extra charge
     (6v, 4 Aralık 2026 kullanıcı kararı: Suno üretimi aylık Suno kredisi içinde onay beklemez —
     Katman 2, `suno_generation`; %80 kredide durup sorar; krediyi aşan ya da ek ücret çıkaran Suno işi
     Katman 3. Flow'un API'si yok: Atölye istemi hazırlar, üretim sahibin görevidir, onay değil.)
   - Over-cap spending
   - Editing/deleting the book's original (son hal / asıl nüsha) or master originals
   - Political or sensitive/controversial public content (NEVER banned — routed to owner!)
   * Rule-based Meczup approval: Routine interactions (e.g. thanking fans, greeting
     replies, preapproved routine posts) proceed under Meczup approval when enabled.
   * Unpublished poem exception: Once-per-work toggle (`allow_full_text_ai`), never
     nagging per message.

Kitap metni kuralları (3 Aralık 2026 kullanıcı kararı). "Mühürlü" yalnız kitabın son
halinin belge adıydı; koruma anlamı taşımaz. Kurallar ayrıldı:
  1. Asıl nüsha (son hal) değişmez — `sealed_book_edit` her zaman sahibe gider.
  2. Yapay zekâ tam metni görür, ama kitap metni taşıyan eserlerde metin yalnız
     ücretli (faturalı) kanaldan ya da yerel modelden gider; ücretsiz katmana gitmez
     (Google ücretsiz katmanda içeriği ürün geliştirmede kullanabilir).
  3. Kitap yayınlanana kadar kamuya açık metinde dize sınırı (`check_sealed_book_leak`):
     kitabın kendisinde, Ses ve Yankı serisine bağlı eserlerde (şiirleri kullanırlar)
     ve eski ad sezgisinin yakaladığı eserlerde.
  4. Ayrı "kitap eseri" onay sınıfı ve R3 yok; kitabı anan paylaşım "ana eser"dir.
Ayrım otomatiktir; elle yapılmış eser ayarları (`work_ai_permissions`) aynen geçerlidir.
"""
import re
import work_context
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
      -- Kitap metni kuralları: eski kalkandan açılan eserler bir kez bildirilir,
      -- tek dokunuşla geri alınabilir ('*' satırı tek seferlik geçiş işaretidir).
      CREATE TABLE IF NOT EXISTS work_text_policy(
        work TEXT PRIMARY KEY,
        state TEXT NOT NULL,
        decided TEXT NOT NULL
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
    _snapshot_text_policy_change(db)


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
        # L5: odalar ücretli modele en çok %80'e kadar geçer; kalan pay Meczup'un. Aşımı Meczup sorar.
        'warn': f'Aylık bütçenin %{int(ratio * 100)} kısmı kullanıldı; odalar bu ay yalnız ücretsiz kotayla '
                'çalışır, kalan pay Meczup\'un.',
        'over': 'Aylık bütçe doldu; ücretli çağrılar durdu. Gerekirse Meczup bu ay için aşımı sana sorar.',
    }
    return {'month': month, 'spent_micros': spent, 'cap_micros': cap,
            'base_cap_micros': int(pol['layer2_monthly_cap_micros']),
            'overage_micros': cap - int(pol['layer2_monthly_cap_micros']) if cap else 0,
            'spent_usd': round(spent / 1_000_000, 4), 'cap_usd': round(cap / 1_000_000, 4),
            'ratio': round(ratio, 4), 'level': level, 'message': messages[level]}


def room_paid_allowed(db, estimate_micros=0, month=None):
    """L5 (sahip, 16 Aralık 01:51): odalar ücretsiz kota bitince ücretliye geçer, aylık bütçenin en çok %80'ini
    harcar; kalan %20 Meczup'a kalır. Tavan kapalıysa (0) sınır yok."""
    status = budget_status(db, month)
    if status['cap_micros'] <= 0:
        return True
    return status['spent_micros'] + max(0, int(estimate_micros or 0)) <= status['cap_micros'] * BUDGET_WARN_RATIO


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


# ------------------------------------------------------------ kitap metni kuralları

BOOK_TITLE_KEYS = ('asildan arta kalan',)
BOOK_SERIES_KEYS = ('ses ve yanki',)
# 0.85 öncesi kalkanın ad sezgisi (katlanmış). Bu eserler artık tam kalkan değil;
# yalnız kamuya açık dize sınırı ve ücretli kanal kuralı sürer.
LEGACY_NAME_KEYS = ('meczup', 'kitap', 'siir', 'asildan')
SCOPE_LABELS = {
    'book': 'Kitabın kendisi (son hal)',
    'series': 'Ses ve Yankı eseri (kitabın şiirlerini kullanır)',
    'name': 'Adı kitapla ilgili eser',
    'manual': 'Elle ayarlandı',
    'none': 'Kitap metni taşımıyor',
}
BOOK_CHANNEL_MESSAGE = ('Bu eser kitap metni taşıyor: metin yalnız ücretli (faturalı) Gemini anahtarıyla ya da '
                        'yerel modelle gönderilir, ücretsiz katmana gitmez. Ayarlar → Gemini bölümünden ücretli '
                        'anahtarı ekle ya da yerel model bağla.')

# atolye.py anahtar durumunu buraya bildirir (anahtarın kendisi burada tutulmaz).
_CHANNELS = {'gemini_paid': False}


def set_paid_gemini(available):
    _CHANNELS['gemini_paid'] = bool(available)


def paid_gemini_ready():
    return _CHANNELS['gemini_paid']


def _fold(text):
    return work_context.folded(text or '').strip()


def _legacy_is_book(title, kind):
    blob = _fold(f'{title or ""} {kind or ""}')
    return any(k in blob for k in LEGACY_NAME_KEYS)


def text_scope(db, work):
    """Eserin kitap metniyle ilişkisi (0 token): book / series / name / none."""
    w = db.execute('SELECT title,kind FROM works WHERE id=?', (work,)).fetchone()
    if not w:
        return 'none'
    title = _fold(w['title'])
    if any(k in title for k in BOOK_TITLE_KEYS):
        return 'book'
    try:
        import memory_layers
        names, _ = memory_layers.work_lineage(db, work)
    except Exception:
        names = set()
    if any(k in n for n in names for k in BOOK_SERIES_KEYS) or any(k in title for k in BOOK_SERIES_KEYS):
        return 'series'
    if _legacy_is_book(w['title'], w['kind']):
        return 'name'
    return 'none'


def work_permission(db, work):
    if not work:
        return {'work': '', 'allow_full_text_ai': True, 'sealed_book_shield': False, 'max_public_excerpt_lines': 8,
                'paid_channel_only': False, 'is_book': False, 'source': 'none', 'scope': 'none',
                'scope_label': SCOPE_LABELS['none']}
    row = db.execute('SELECT * FROM work_ai_permissions WHERE work=?', (work,)).fetchone()
    scope = text_scope(db, work)
    if row:
        # Elle yapılmış ayar aynen geçerli; kalkan ya da kapalı tam metin ücretli kanal ister.
        d = dict(row)
        d['allow_full_text_ai'] = bool(d['allow_full_text_ai'])
        d['sealed_book_shield'] = bool(d['sealed_book_shield'])
        d.update({'paid_channel_only': d['sealed_book_shield'] or not d['allow_full_text_ai'] or scope != 'none',
                  'is_book': scope == 'book', 'source': 'manual', 'scope': scope,
                  'scope_label': SCOPE_LABELS['manual']})
        return d
    protected = scope != 'none'
    return {
        'work': work,
        'allow_full_text_ai': True,
        'sealed_book_shield': protected,  # = kamuya açık metinde dize sınırı
        'max_public_excerpt_lines': 8,
        'paid_channel_only': protected,
        'is_book': scope == 'book',
        'source': 'auto',
        'scope': scope,
        'scope_label': SCOPE_LABELS[scope],
        'auto_opened': _text_policy_state(db, work) in ('pending_notice', 'notified'),
    }


def text_protected(db, work):
    """Kitap metni taşıyan eser: metin yalnız ücretli ya da yerel kanaldan modele gider."""
    return bool(work) and bool(work_permission(db, work).get('paid_channel_only'))


def book_text_channel_ready(db):
    """Ücretli Gemini anahtarı ya da yerel (Ollama) model varsa kitap metni gönderilebilir."""
    if paid_gemini_ready():
        return True
    try:
        return bool(db.execute("SELECT 1 FROM text_provider_configs WHERE enabled=1 AND "
                               "(provider='local_openai' OR input_rate>0 OR output_rate>0) LIMIT 1").fetchone())
    except Exception:
        return False


def gateway_allows_book_text(config):
    """Yerel model ya da ücretli sağlayıcı: evet. Ücretsiz (0 tarifeli) barındırılan model: hayır."""
    if not config:
        return False
    if config.get('provider') == 'local_openai':
        return True
    return bool((config.get('input_rate') or 0) > 0 or (config.get('output_rate') or 0) > 0)


def _has(db, table):
    return bool(db.execute("SELECT 1 FROM sqlite_master WHERE name=?", (table,)).fetchone())


def _text_policy_state(db, work):
    if not _has(db, 'work_text_policy'):
        return ''
    row = db.execute('SELECT state FROM work_text_policy WHERE work=?', (work,)).fetchone()
    return row['state'] if row else ''


def _snapshot_text_policy_change(db):
    """Tek seferlik: eski ad sezgisiyle tam metni kapalı olan (elle ayarsız) eserler artık açık;
    bunlar bir kez bildirilmek üzere işaretlenir. Temiz kurulumda eser olmadığı için boş geçer."""
    if not _has(db, 'works') or db.execute("SELECT 1 FROM work_text_policy WHERE work='*'").fetchone():
        return
    now = studio.stamp()
    manual = {r[0] for r in db.execute('SELECT work FROM work_ai_permissions')}
    for w in db.execute('SELECT id,title,kind FROM works'):
        if w['id'] not in manual and _legacy_is_book(w['title'], w['kind']):
            db.execute('INSERT OR IGNORE INTO work_text_policy VALUES(?,?,?)', (w['id'], 'pending_notice', now))
    db.execute("INSERT OR IGNORE INTO work_text_policy VALUES('*','migrated',?)", (now,))


def announce_text_policy(db):
    """Açılışta bir kez: tam metni artık açılan eserler. Gösterilince 'notified' olur."""
    if not _has(db, 'work_text_policy'):
        return []
    out = []
    for r in db.execute("SELECT p.work, w.title FROM work_text_policy p JOIN works w ON w.id=p.work "
                        "WHERE p.state='pending_notice' ORDER BY w.created, w.id"):
        if db.execute('SELECT 1 FROM work_ai_permissions WHERE work=?', (r['work'],)).fetchone():
            continue  # bu arada elle ayarlandıysa bildirilecek bir otomatik değişiklik yok
        perm = work_permission(db, r['work'])
        out.append({'work': r['work'], 'title': r['title'], 'scope': perm['scope'],
                    'scope_label': perm['scope_label']})
    db.execute("UPDATE work_text_policy SET state='notified', decided=? WHERE state='pending_notice'",
               (studio.stamp(),))
    return out


def revert_text_policy(db, work):
    """Tek dokunuşla geri al: eser eski tam kalkana döner (elle ayar olarak saklanır)."""
    studio.work_row(db, work)
    db.execute('INSERT OR REPLACE INTO work_ai_permissions VALUES(?,?,?,?,?)', (work, 0, 1, 8, studio.stamp()))
    db.execute('INSERT INTO work_text_policy VALUES(?,?,?) ON CONFLICT(work) DO UPDATE SET state=excluded.state, '
               'decided=excluded.decided', (work, 'reverted', studio.stamp()))
    return work_permission(db, work)


def restore_auto_text_policy(db, work):
    """Elle ayarı kaldırıp otomatik kurala döner."""
    studio.work_row(db, work)
    db.execute('DELETE FROM work_ai_permissions WHERE work=?', (work,))
    db.execute('INSERT INTO work_text_policy VALUES(?,?,?) ON CONFLICT(work) DO UPDATE SET state=excluded.state, '
               'decided=excluded.decided', (work, 'auto', studio.stamp()))
    return work_permission(db, work)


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
                    content_type='', reply_text='', room='', agent='', category='', suno_job=None):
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
        # L5 (soru 7): eser başı tavan kalktı; yalnız aylık tavan.
        m_cap = pol['effective_monthly_cap_micros']
        m_used = monthly_spend_micros(db)
        if m_cap > 0 and (m_used + cost_micros) > m_cap:
            return {'tier': 3, 'decision': 'owner_required', 'sensitivity': eff_sens, 'hits': hits,
                    'reason': f'Aylık harcama tavanı (${m_cap/1e6:.2f}) aşılıyor; sahip onayı gerekir.'}
        return {'tier': 2, 'decision': 'auto', 'sensitivity': eff_sens, 'hits': hits,
                'reason': 'K4 Katman 2: Onaylı harcama tavanı içinde kendiliğinden ilerler ve Muhasebe’ye yazılır.'}

    # 6v (4 Aralık 2026): Suno üretimi onay beklemez (aylık Suno kredisi içinde Katman 2). %80 freni,
    # kalanı aşan ya da ek ücret çıkaran iş Katman 3. Kural tek yerde: suno_music.gate.
    if kind == 'suno_generation':
        import suno_music
        state, line = suno_music.gate(db, suno_job) if suno_job else ('ok', '')
        if state == 'ok':
            return {'tier': 2, 'decision': 'auto', 'sensitivity': eff_sens, 'hits': hits, 'suno_state': 'ok',
                    'reason': 'Suno: aylık kredi içinde Atölye kendisi üretir (%80’de durup sorar).'}
        return {'tier': 3, 'decision': 'owner_required', 'sensitivity': eff_sens, 'hits': hits, 'suno_state': state,
                'reason': line}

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
    """K13 guard: until the book is published, public posts carry only short excerpts of its poems.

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
            src_lines = set()
            for body in _book_source_bodies(db, work):
                src_lines |= {ln.strip().lower() for ln in body.splitlines() if len(ln.strip()) >= 12}
            if src_lines:
                pub_lines = {ln.lower() for ln in lines if len(ln) >= 12}
                if src_lines and pub_lines:
                    matched = len(src_lines & pub_lines)
                    doc_overlap = matched / max(1, min(len(src_lines), 16))
                    if matched > limit:
                        return {
                            'blocked': True,
                            'lines': matched,
                            'overlap': round(doc_overlap, 2),
                            'reason': f'Kitap yayın koruması: Kitabın metninden {matched} dize (sınır {limit}) kamuya açık metinde bulundu. Kitap yayınlanana kadar yalnız şarkıya giren kısa kesitler paylaşılabilir.',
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
            'reason': f'Kitap yayın koruması: Kamuya açık metin {len(short_verse_lines)} dize içeriyor (sınır {limit}); kitap yayınlanana kadar tam şiir yerine kısa kesit kullan.',
        }
    return {'blocked': False, 'lines': len(lines), 'overlap': round(doc_overlap, 2), 'reason': ''}


def _book_source_bodies(db, work):
    """Eserin kendi son metin sürümü + kitabın (son hal) son metin sürümü."""
    if not _has(db, 'document_versions'):
        return []
    targets = [work]
    for w in db.execute('SELECT id,title FROM works'):
        if w['id'] != work and any(k in _fold(w['title']) for k in BOOK_TITLE_KEYS):
            targets.append(w['id'])
    bodies = []
    for target in targets:
        doc = db.execute('SELECT body FROM document_versions WHERE work=? ORDER BY version DESC LIMIT 1',
                         (target,)).fetchone()
        if doc and doc['body']:
            bodies.append(doc['body'])
    return bodies


def log_decision(db, action_kind, tier, decision, *, work='', detail=''):
    db.execute(
        'INSERT INTO autonomy_audit_log VALUES(?,?,?,?,?,?,?)',
        (studio.identifier(), action_kind[:60], int(tier), decision[:40], work[:32], detail[:500], studio.stamp()),
    )
