"""GEL-025 (K9 + K4 + K10 + K13): Living Meczup Character, Proactive Agenda,
Holiday/Event Calendar, Specialist Routing & Multi-Platform Daily Content Engine.

Meczup is not just a file repository for Eşik or İz ve Gölge — Meczup is a
living cultural/artistic character touching everything in life:
- Arts, music, poetry, cinema, literature, economy/crypto, national & religious
  days, historical events, disasters, platform trends, and politics when relevant.
- Strict specialist discipline: each agent ONLY creates within its own specialty.
  When an important topic has no dedicated specialist, the core triad
  (`Gündem Editörü` + `Araştırmacı` + `Yazar`) collaborates and clearly notes it;
  after 3+ recurring items in an uncovered domain, Meczup proposes adding a new
  specialist agent to the owner.
- Respects K4 autonomy rules (routine posts may be Meczup-approved if enabled;
  political/sensitive content is NEVER banned — always routed to owner approval)
  and K13 sealed-book full-poem leak guard.
"""
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import textwrap
from xml.sax.saxutils import escape as xml_escape

import autonomy_policy
import social_accounts
import workspace_tools as studio
import trust_system

# Built-in recurring national/cultural/social days (MM-DD) + verified 2026–2027 Diyanet religious days (YYYY-MM-DD)
SPECIAL_DAYS = (
    ('01-01', 'Yeni Yıl', 'kültür', 'normal', ('X', 'Instagram')),
    ('02-06', '6 Şubat Deprem Anması (İnsan ve Memleket)', 'afet', 'sensitive', ('YouTube', 'X', 'Instagram')),
    ('03-08', '8 Mart Dünya Kadınlar Günü', 'toplum', 'normal', ('X', 'Instagram')),
    ('03-18', '18 Mart Çanakkale Zaferi ve Şehitleri Anma', 'tarih', 'normal', ('X', 'Instagram')),
    ('03-21', '21 Mart Dünya Şiir Günü', 'edebiyat', 'normal', ('YouTube', 'X', 'Instagram', 'TikTok')),
    ('03-27', '27 Mart Dünya Tiyatro Günü', 'kültür', 'normal', ('X', 'Instagram')),
    ('04-23', '23 Nisan Ulusal Egemenlik ve Çocuk Bayramı', 'resmî gün', 'normal', ('X', 'Instagram')),
    ('05-01', '1 Mayıs Emek ve Dayanışma Günü', 'toplum', 'normal', ('X', 'Instagram')),
    ('05-19', '19 Mayıs Atatürk’ü Anma, Gençlik ve Spor Bayramı', 'resmî gün', 'normal', ('X', 'Instagram')),
    ('06-21', '21 Haziran Dünya Müzik Günü', 'müzik', 'normal', ('YouTube', 'X', 'Instagram', 'TikTok')),
    ('08-30', '30 Ağustos Zafer Bayramı', 'resmî gün', 'normal', ('X', 'Instagram')),
    ('10-29', '29 Ekim Cumhuriyet Bayramı', 'resmî gün', 'normal', ('YouTube', 'X', 'Instagram')),
    ('11-10', '10 Kasım Atatürk’ü Anma Günü', 'anma', 'normal', ('X', 'Instagram')),
    ('11-24', '24 Kasım Öğretmenler Günü', 'toplum', 'normal', ('X', 'Instagram')),
    # Diyanet 2026–2027 Dinî Günler, Kandiller ve Bayramlar
    ('2026-12-10', 'Regaip Kandili (Üç Aylar Başlangıcı)', 'dinî gün', 'normal', ('X', 'Instagram')),
    ('2027-01-04', 'Miraç Kandili', 'dinî gün', 'normal', ('X', 'Instagram')),
    ('2027-01-22', 'Berat Kandili', 'dinî gün', 'normal', ('X', 'Instagram')),
    ('2027-02-08', 'Ramazan Ayı Başlangıcı', 'dinî gün', 'normal', ('X', 'Instagram')),
    ('2027-03-05', 'Kadir Gecesi', 'dinî gün', 'normal', ('X', 'Instagram')),
    ('2027-03-09', 'Ramazan Bayramı', 'dinî bayram', 'normal', ('YouTube', 'X', 'Instagram')),
    ('2027-05-16', 'Kurban Bayramı', 'dinî bayram', 'normal', ('YouTube', 'X', 'Instagram')),
    ('2027-06-06', 'Hicrî Yılbaşı', 'dinî gün', 'normal', ('X', 'Instagram')),
    ('2027-06-15', 'Aşure Günü', 'dinî gün', 'normal', ('X', 'Instagram')),
    ('2027-08-13', 'Mevlid Kandili', 'dinî gün', 'normal', ('X', 'Instagram')),
)

DEFAULT_AGENDA_FEEDS = (
    ('agenda-edebiyat', 'Edebiyat Haber (Edebiyat & Ödüller)', 'https://www.edebiyathaber.net/feed/', 'edebiyat'),
    ('agenda-sanat', 'Sanatatak (Çağdaş Sanat & Kültür)', 'https://www.sanatatak.com/feed/', 'gorsel_sinema'),
    ('agenda-muzik', 'Rolling Stone Müzik', 'https://www.rollingstone.com/music/feed/', 'muzik'),
    ('agenda-sinema', 'IndieWire (Sinema & Görsel Sanatlar)', 'https://www.indiewire.com/feed/', 'gorsel_sinema'),
    ('agenda-ekonomi', 'Fed Para Politikası Duyuruları', 'https://www.federalreserve.gov/feeds/press_monetary.xml', 'ekonomi_kripto'),
    ('agenda-teknoloji', 'Google Yapay Zekâ & Teknoloji Bloğu', 'https://blog.google/technology/ai/rss/', 'yapay_zeka_teknoloji'),
)

# All 10 rooms' default open-web research topics & default periodic hours (1, 3, or 5h; 100% generic across all works)
ALLOWED_ROOM_INTERVAL_HOURS = (1, 3, 5)
ALLOWED_RADAR_INTERVAL_MINUTES = (15, 20, 30, 60)
DEFAULT_TASARI_RADAR_INTERVAL_MIN = 20
DEFAULT_TASARI_RADAR_QUERIES = (
    'kültür sanat bağımsız müzik çağdaş şiir kısa film yarışma festival açık çağrı yeni medya'
)

ROOM_RESEARCH_PROFILES = (
    ('Müzisyen', 'Müzisyen', 'muzik', 'bağımsız müzik akustik beste vokal prodüksiyon', 3),
    ('Redaktör', 'Şair', 'edebiyat', 'çağdaş şiir edebiyat kitap anlatı sanat', 3),
    ('Kurgu', 'Görsel Yönetmen', 'gorsel_sinema', 'bağımsız sinema görsel anlatım kısa film kurgu', 3),
    ('Tasarı', 'Araştırmacı', 'yapay_zeka_teknoloji', 'yaratıcı sanat projeleri yeni medya yapay zeka kültür gündem', 1),
    ('social', 'Sosyal Medya Koordinatörü', 'pazarlama_pr', 'youtube shorts instagram reels içerik formatları', 1),
    ('marketing', 'Kampanya Stratejisti', 'pazarlama_pr', 'bağımsız sanatçı kitle büyümesi kültür sanat tanıtım', 1),
    ('analysis', 'Fırsat Takipçisi', 'firsat_yarisma', 'kültür sanat yarışma festival açık çağrı ödül', 1),
    ('finance', 'Makro Analist', 'ekonomi_kripto', 'ekonomi merkez bankası enflasyon piyasa kültür ekonomisi', 1),
    ('mail', 'İş Birliği Sorumlusu', 'pazarlama_pr', 'kültür sanat sponsorluk iş birliği telif hakları', 3),
    ('ledger', 'Bütçe Takipçisi', 'ekonomi_kripto', 'bağımsız sanatçı üretim bütçesi telif gelir modeli', 5),
)

DEFAULT_CADENCE = (
    ('YouTube', 1, 3, ['uzun_video', 'shorts', 'topluluk']),
    ('X', 4, 28, ['kisa_fikir', 'tartisma', 'anket', 'uzun_yazi']),
    ('Instagram', 3, 21, ['reels', 'alinti_karti', 'hikaye']),
    ('TikTok', 2, 14, ['dikey_kesit', 'siir_notu']),
)

# Domain specialist routing table (domain_key, keywords, room, agent, dedicated)
DOMAIN_ROUTES = (
    ('muzik', ('müzik', 'muzik', 'şarkı', 'sarki', 'güfte', 'gufte', 'vokal', 'gitar', 'piyano', 'beste', 'suno', 'aranjman', 'albüm', 'enstrüman', 'akustik'), 'Müzisyen', 'Müzisyen', True),
    ('edebiyat', ('şiir', 'siir', 'edebiyat', 'kitap', 'roman', 'yazar', 'şair', 'dize', 'mısra', 'sözlük', 'okuma', 'anlatı'), 'Redaktör', 'Şair', True),
    ('ekonomi_kripto', ('ekonomi', 'kripto', 'bitcoin', 'btc', 'eth', 'borsa', 'faiz', 'enflasyon', 'tcmb', 'fed', 'dolar', 'altın', 'piyasa', 'hisse'), 'finance', 'Makro Analist', True),
    ('gorsel_sinema', ('sinema', 'film', 'kısa film', 'görsel', 'resim', 'yağlı boya', 'animasyon', 'kamera', 'kurgu', 'sahne', 'estetik', 'video'), 'Kurgu', 'Görsel Yönetmen', True),
    ('pazarlama_pr', ('pazarlama', 'reklam', 'pr', 'kampanya', 'marka', 'büyüme', 'kitle', 'sosyal medya', 'shorts', 'reels'), 'marketing', 'Kampanya Stratejisti', True),
    ('firsat_yarisma', ('yarışma', 'festival', 'çağrı', 'ödül', 'burs', 'fon', 'başvuru'), 'analysis', 'Fırsat Takipçisi', True),
    ('isbirligi', ('sponsor', 'sponsorluk', 'iş birliği', 'işbirliği', 'ajans', 'basın bülteni'), 'mail', 'İş Birliği Sorumlusu', True),
    ('sosyal_akis', ('youtube', 'instagram', 'tiktok', 'twitter', 'topluluk', 'etkileşim', 'izleyici', 'yorum'), 'social', 'Sosyal Medya Koordinatörü', True),
)

UNCOVERED_DOMAINS = (
    ('siyaset_toplum', ('siyaset', 'siyasi', 'seçim', 'meclis', 'yasa', 'toplum', 'gündem', 'haber', 'kamuoyu'), 'analysis', 'Gündem ve Toplum Analisti'),
    ('yapay_zeka_teknoloji', ('yapay zeka', 'yapay zekâ', 'ai', 'model', 'yazılım', 'teknoloji', 'otomasyon', 'robot'), 'Tasarı', 'Teknoloji ve Yapay Zekâ Uzmanı'),
    ('telif_hukuk', ('telif', 'lisans', 'mesam', 'msg', 'hak ihlali', 'sözleşme', 'hukuk'), 'mail', 'Telif Takip Ajanı'),
    ('tarih_kultur', ('tarih', 'bayram', 'anma', 'ramazan', 'kurban', 'kandil', 'resmî gün', 'cumhuriyet', 'çanakkale'), 'Redaktör', 'Kültür ve Tarih Yazarı'),
    ('afet_dayanisma', ('deprem', 'afet', 'sel', 'yangın', '6 şubat', 'dayanışma'), 'analysis', 'Gündem Editörü'),
)

VIDEO_PLATFORMS = ('YouTube', 'Instagram', 'TikTok')


def initialize(db):
    db.executescript('''
      CREATE TABLE IF NOT EXISTS character_cadence(
        platform TEXT PRIMARY KEY,
        account_id TEXT NOT NULL DEFAULT '',
        daily_target INTEGER NOT NULL DEFAULT 1,
        weekly_target INTEGER NOT NULL DEFAULT 3,
        enabled INTEGER NOT NULL DEFAULT 1,
        formats TEXT NOT NULL DEFAULT '[]',
        updated TEXT NOT NULL
      );
      CREATE TABLE IF NOT EXISTS character_special_days(
        id TEXT PRIMARY KEY,
        month_day TEXT NOT NULL,
        title TEXT NOT NULL,
        category TEXT NOT NULL,
        sensitivity TEXT NOT NULL DEFAULT 'normal',
        platforms TEXT NOT NULL DEFAULT '[]',
        enabled INTEGER NOT NULL DEFAULT 1,
        created TEXT NOT NULL,
        UNIQUE(month_day, title)
      );
      CREATE TABLE IF NOT EXISTS character_posts(
        id TEXT PRIMARY KEY,
        platform TEXT NOT NULL,
        account_id TEXT NOT NULL DEFAULT '',
        room TEXT NOT NULL,
        agent TEXT NOT NULL,
        used_core_triad INTEGER NOT NULL DEFAULT 0,
        source_kind TEXT NOT NULL,
        format TEXT NOT NULL,
        topic TEXT NOT NULL,
        title TEXT NOT NULL,
        body TEXT NOT NULL,
        poll_options TEXT NOT NULL DEFAULT '[]',
        sensitivity TEXT NOT NULL DEFAULT 'normal',
        approval_tier TEXT NOT NULL DEFAULT 'owner',
        state TEXT NOT NULL DEFAULT 'pending_approval',
        scheduled_for TEXT NOT NULL DEFAULT '',
        publication_id TEXT NOT NULL DEFAULT '',
        source_evidence TEXT NOT NULL DEFAULT '',
        revision_note TEXT NOT NULL DEFAULT '',
        created TEXT NOT NULL,
        updated TEXT NOT NULL,
        work TEXT NOT NULL DEFAULT '',
        media_asset_id TEXT NOT NULL DEFAULT '',
        media_kind TEXT NOT NULL DEFAULT '',
        pipeline_trace TEXT NOT NULL DEFAULT '[]'
      );
      CREATE INDEX IF NOT EXISTS character_posts_state ON character_posts(state, created DESC);
      CREATE TABLE IF NOT EXISTS specialist_suggestions(
        id TEXT PRIMARY KEY,
        domain TEXT NOT NULL UNIQUE,
        count INTEGER NOT NULL DEFAULT 1,
        suggested_room TEXT NOT NULL,
        suggested_agent TEXT NOT NULL,
        state TEXT NOT NULL DEFAULT 'tracking',
        last_topic TEXT NOT NULL DEFAULT '',
        updated TEXT NOT NULL
      );
      CREATE TABLE IF NOT EXISTS character_agenda_feeds(
        id TEXT PRIMARY KEY,
        name TEXT NOT NULL,
        url TEXT NOT NULL UNIQUE,
        domain TEXT NOT NULL DEFAULT 'genel_gundem',
        enabled INTEGER NOT NULL DEFAULT 1,
        last_checked TEXT NOT NULL DEFAULT '',
        next_due TEXT NOT NULL DEFAULT '',
        last_error TEXT NOT NULL DEFAULT '',
        created TEXT NOT NULL
      );
      CREATE TABLE IF NOT EXISTS character_room_research(
        room TEXT PRIMARY KEY,
        agent TEXT NOT NULL,
        domain TEXT NOT NULL DEFAULT 'genel_gundem',
        queries TEXT NOT NULL DEFAULT '',
        enabled INTEGER NOT NULL DEFAULT 1,
        interval_hours INTEGER NOT NULL DEFAULT 3,
        last_scanned TEXT NOT NULL DEFAULT '',
        next_due TEXT NOT NULL DEFAULT '',
        findings_count INTEGER NOT NULL DEFAULT 0,
        lessons_count INTEGER NOT NULL DEFAULT 0,
        last_error TEXT NOT NULL DEFAULT '',
        updated TEXT NOT NULL
      );
      CREATE TABLE IF NOT EXISTS tasari_radar_state(
        id INTEGER PRIMARY KEY CHECK(id=1),
        enabled INTEGER NOT NULL DEFAULT 1,
        interval_minutes INTEGER NOT NULL DEFAULT 20,
        queries TEXT NOT NULL DEFAULT '',
        last_scanned TEXT NOT NULL DEFAULT '',
        next_due TEXT NOT NULL DEFAULT '',
        last_error TEXT NOT NULL DEFAULT '',
        signals_found INTEGER NOT NULL DEFAULT 0,
        routed_count INTEGER NOT NULL DEFAULT 0,
        updated TEXT NOT NULL
      );
      CREATE TABLE IF NOT EXISTS character_radar_log(
        id TEXT PRIMARY KEY,
        source_kind TEXT NOT NULL,
        source_room TEXT NOT NULL,
        headline TEXT NOT NULL,
        url TEXT NOT NULL DEFAULT '',
        meczup_verdict TEXT NOT NULL,
        meczup_note TEXT NOT NULL DEFAULT '',
        target_rooms TEXT NOT NULL DEFAULT '[]',
        findings_count INTEGER NOT NULL DEFAULT 0,
        lessons_count INTEGER NOT NULL DEFAULT 0,
        created TEXT NOT NULL
      );
      CREATE INDEX IF NOT EXISTS character_radar_log_created ON character_radar_log(created DESC);
    ''')
    cols = {row[1] for row in db.execute('PRAGMA table_info(character_posts)').fetchall()}
    if 'work' not in cols:
        db.execute("ALTER TABLE character_posts ADD COLUMN work TEXT NOT NULL DEFAULT ''")
    if 'media_asset_id' not in cols:
        db.execute("ALTER TABLE character_posts ADD COLUMN media_asset_id TEXT NOT NULL DEFAULT ''")
    if 'media_kind' not in cols:
        db.execute("ALTER TABLE character_posts ADD COLUMN media_kind TEXT NOT NULL DEFAULT ''")
    if 'pipeline_trace' not in cols:
        db.execute("ALTER TABLE character_posts ADD COLUMN pipeline_trace TEXT NOT NULL DEFAULT '[]'")
    rr_cols = {row[1] for row in db.execute('PRAGMA table_info(character_room_research)').fetchall()}
    if 'interval_hours' not in rr_cols:
        db.execute("ALTER TABLE character_room_research ADD COLUMN interval_hours INTEGER NOT NULL DEFAULT 3")
        for r_room, _r_ag, _r_dom, _r_q, r_hrs in ROOM_RESEARCH_PROFILES:
            db.execute('UPDATE character_room_research SET interval_hours=? WHERE room=?', (r_hrs, r_room))
    now_iso = studio.stamp()
    for plat, daily, weekly, fmts in DEFAULT_CADENCE:
        if not db.execute('SELECT 1 FROM character_cadence WHERE platform=?', (plat,)).fetchone():
            db.execute(
                'INSERT INTO character_cadence VALUES(?,?,?,?,?,?,?)',
                (plat, '', daily, weekly, 1, json.dumps(fmts, ensure_ascii=False), now_iso),
            )
    for md, title, cat, sens, plats in SPECIAL_DAYS:
        if not db.execute('SELECT 1 FROM character_special_days WHERE month_day=? AND title=?', (md, title)).fetchone():
            db.execute(
                'INSERT INTO character_special_days VALUES(?,?,?,?,?,?,1,?)',
                (studio.identifier(), md, title, cat, sens, json.dumps(list(plats)), now_iso),
            )
    for fid, fname, furl, fdom in DEFAULT_AGENDA_FEEDS:
        db.execute(
            'INSERT OR IGNORE INTO character_agenda_feeds VALUES(?,?,?,?,1,\'\',\'\',\'\',?)',
            (fid, fname, furl, fdom, now_iso),
        )
    for r_room, r_agent, r_dom, r_queries, r_hrs in ROOM_RESEARCH_PROFILES:
        db.execute(
            "INSERT OR IGNORE INTO character_room_research"
            "(room,agent,domain,queries,enabled,interval_hours,last_scanned,next_due,findings_count,lessons_count,last_error,updated) "
            "VALUES(?,?,?,?,1,?,'','',0,0,'',?)",
            (r_room, r_agent, r_dom, r_queries, r_hrs, now_iso),
        )
    db.execute(
        "INSERT OR IGNORE INTO tasari_radar_state"
        "(id,enabled,interval_minutes,queries,last_scanned,next_due,last_error,signals_found,routed_count,updated) "
        "VALUES(1,1,?,?, '', '', '', 0, 0, ?)",
        (DEFAULT_TASARI_RADAR_INTERVAL_MIN, DEFAULT_TASARI_RADAR_QUERIES, now_iso),
    )
    trust_system.initialize(db)  # S1: trust_unit / owner_reason / auto_by_trust columns


def _kw_match(text, kw):
    import re
    if len(kw) <= 3:
        return bool(re.search(rf'(?<!\w){re.escape(kw)}(?!\w)', text))
    return kw in text


def route_topic_to_specialist(topic, db=None):
    """Apply strict K9 specialty discipline: dedicated specialist (built-in or owner-accepted) OR core triad."""
    low = (topic or '').lower().replace('i\u0307', 'i')
    for domain, kws, room, agent, dedicated in DOMAIN_ROUTES:
        if any(_kw_match(low, k) for k in kws):
            return {
                'domain': domain,
                'room': room,
                'agent': agent,
                'dedicated': dedicated,
                'used_core_triad': False,
                'collaborators': [agent],
                'note': f'{agent} kendi uzmanlık alanında hazırladı.',
            }
    # Check uncovered domains AND activate any specialist already accepted by the owner!
    suggested_domain, suggested_room, suggested_agent = 'genel_gundem', 'analysis', 'Gündem Analisti'
    for dom, kws, s_room, s_agent in UNCOVERED_DOMAINS:
        if any(_kw_match(low, k) for k in kws):
            suggested_domain, suggested_room, suggested_agent = dom, s_room, s_agent
            break
    if db is not None:
        try:
            acc = db.execute(
                "SELECT suggested_room, suggested_agent FROM specialist_suggestions WHERE domain=? AND state='accepted'",
                (suggested_domain,),
            ).fetchone()
            if acc:
                return {
                    'domain': suggested_domain,
                    'room': acc['suggested_room'],
                    'agent': acc['suggested_agent'],
                    'dedicated': True,
                    'used_core_triad': False,
                    'collaborators': [acc['suggested_agent']],
                    'note': f"{acc['suggested_agent']} (onaylı uzman) kendi alanında hazırladı.",
                }
        except Exception:
            pass
    return {
        'domain': suggested_domain,
        'room': 'analysis',
        'agent': 'Gündem Editörü',
        'dedicated': False,
        'used_core_triad': True,
        'collaborators': ['Gündem Editörü', 'Araştırmacı', 'Yazar'],
        'suggested_room': suggested_room,
        'suggested_agent': suggested_agent,
        'note': 'Bu alanın özel uzmanı yok; Gündem Editörü + Araştırmacı + Yazar birlikte Meczup diliyle hazırladı.',
    }


def route_topic_to_specialists(topic, db=None, max_rooms=3):
    """Return 1..max_rooms matching specialist rooms for a topic (multi-room Meczup routing).
    Example: 'Uluslararası müzikli şiir ve kısa film yarışması' -> [Müzisyen, Redaktör, Kurgu / analysis].
    """
    low = (topic or '').lower().replace('i\u0307', 'i')
    scored = []
    seen_rooms = set()
    for domain, kws, room, agent, dedicated in DOMAIN_ROUTES:
        hits = sum(1 for k in kws if _kw_match(low, k))
        if hits > 0 and room not in seen_rooms:
            seen_rooms.add(room)
            scored.append((hits, {
                'domain': domain,
                'room': room,
                'agent': agent,
                'dedicated': dedicated,
                'used_core_triad': False,
                'collaborators': [agent],
                'note': f'{agent} kendi uzmanlık alanında inceledi.',
            }))
    for dom, kws, s_room, s_agent in UNCOVERED_DOMAINS:
        hits = sum(1 for k in kws if _kw_match(low, k))
        if hits > 0 and s_room not in seen_rooms:
            seen_rooms.add(s_room)
            accepted = None
            if db is not None:
                try:
                    accepted = db.execute(
                        "SELECT suggested_room, suggested_agent FROM specialist_suggestions "
                        "WHERE domain=? AND state='accepted'",
                        (dom,),
                    ).fetchone()
                except Exception:
                    accepted = None
            if accepted and (accepted['suggested_agent'] or '').strip():
                # Yol haritası 37: sahibin onayladığı uzman tek yollu akıştaki gibi korunur; odanın
                # ilk ajanıyla değiştirilmez.
                room = accepted['suggested_room'] if accepted['suggested_room'] in studio.ROOMS else s_room
                seen_rooms.add(room)
                agent = accepted['suggested_agent']
                scored.append((hits, {
                    'domain': dom,
                    'room': room,
                    'agent': agent,
                    'dedicated': True,
                    'used_core_triad': False,
                    'collaborators': [agent],
                    'note': f'{agent} (onaylı uzman) kendi alanında inceledi.',
                }))
                continue
            resolved_agent = s_agent
            if resolved_agent not in studio.ROOMS.get(s_room, ()):
                resolved_agent = studio.ROOMS.get(s_room, ('Gündem Editörü',))[0]
            scored.append((hits, {
                'domain': dom,
                'room': s_room,
                'agent': resolved_agent,
                'dedicated': False,
                'used_core_triad': False,
                'collaborators': [resolved_agent],
                'note': f'{resolved_agent} ilgili alan olarak yönlendirildi.',
            }))
    scored.sort(key=lambda pair: (-pair[0], pair[1]['room']))
    if scored:
        return [item for _score, item in scored[:max(1, int(max_rooms or 3))]]
    return [route_topic_to_specialist(topic, db=db)]



def _track_uncovered_domain(db, route_info, topic):
    if route_info.get('dedicated'):
        return None
    dom = route_info['domain']
    now_iso = studio.stamp()
    row = db.execute('SELECT * FROM specialist_suggestions WHERE domain=?', (dom,)).fetchone()
    if row:
        new_count = int(row['count']) + 1
        new_state = 'proposed' if (new_count >= 3 and row['state'] == 'tracking') else row['state']
        db.execute(
            'UPDATE specialist_suggestions SET count=?,state=?,last_topic=?,updated=? WHERE domain=?',
            (new_count, new_state, topic[:200], now_iso, dom),
        )
    else:
        db.execute(
            'INSERT INTO specialist_suggestions VALUES(?,?,?,?,?,?,?,?)',
            (studio.identifier(), dom, 1, route_info.get('suggested_room', 'analysis'),
             route_info.get('suggested_agent', 'Gündem Analisti'), 'tracking', topic[:200], now_iso),
        )
    return dict(db.execute('SELECT * FROM specialist_suggestions WHERE domain=?', (dom,)).fetchone())


def _default_format(platform, requested=''):
    allowed = {
        'YouTube': ('uzun_video', 'shorts', 'topluluk'),
        'X': ('kisa_fikir', 'tartisma', 'anket', 'uzun_yazi'),
        'Instagram': ('reels', 'alinti_karti', 'hikaye'),
        'TikTok': ('dikey_kesit', 'siir_notu'),
    }.get(platform, ('kisa_fikir',))
    if requested in allowed:
        return requested
    return allowed[0]


def _compose_post_text(topic, platform, fmt, route_info, *, model_call=None):
    """Compose authentic Meczup-voice post using Gemini if connected, else clean local draft."""
    if model_call is not None:
        prompt = (
            "Sen Meczup Sanat'ın yaşayan karakteri adına içerik hazırlayan uzmansın.\n"
            f"Hazırlayan: {', '.join(route_info['collaborators'])} ({route_info['note']})\n"
            f"Platform: {platform} · Biçim: {fmt}\n"
            f"Konu / Gündem: {topic}\n"
            "Üslup: Doğal, düşündüren, abartısız, tıklama tuzağı olmayan, özgün Meczup Türkçe dili.\n"
            "X kısa fikir/tartışma ise <= 270 karakter; anket ise ilk satır soru, sonraki 2–4 satır '- seçenek'; "
            "uzun yazı ise 3–5 paragraflık derin metin yaz. Yalnız paylaşılacak metni döndür."
        )
        try:
            text = (model_call(prompt) or '').strip()
            if text:
                return text[:3800]
        except Exception:
            pass

    low_topic = (topic or '').lower().replace('i\u0307', 'i')
    if any(k in low_topic for k in ('deprem', '6 şubat', 'anma', 'şehit', 'afet')):
        if platform == 'Instagram':
            return f"{topic}\n\nUnutmadık. Kömür karanlığında yanan sakin bir anı ışığı, derin saygı ve dayanışmayla anıyoruz."
        if platform == 'YouTube':
            return f"{topic} — Sessiz saygı, hafıza ve insanî dayanışma notu."
        return f"{topic} — Unutmadık; derin saygı ve sessiz dayanışmayla anıyoruz."[:275]

    if platform == 'X' and fmt == 'anket':
        return (
            f"{topic} üzerine ne düşünüyorsun?\n"
            "- Sanat ve insan merkeze alınmalı\n"
            "- Hız ve teknoloji yeni bir dil açıyor\n"
            "- İkisi arasında sakin bir denge kurulmalı"
        )
    if platform == 'X' and fmt == 'tartisma':
        return f"{topic}: Gürültünün içinde asıl gözden kaçan ayrıntı sence ne? Kısa değil, düşündüren bir cevap arıyorum."[:275]
    if platform == 'X' and fmt == 'uzun_yazi':
        return (
            f"{topic}\n\n"
            "Günün telaşı içinde herkes hızla hüküm veriyor; oysa bir meseleyi anlamak için önce durup dinlemek gerekiyor. "
            f"({route_info['note']})\n\n"
            "Meczup’un gözünden baktığımızda asıl soru şu: Bu gelişme insanın sesini çoğaltıyor mu, yoksa bastırıyor mu?"
        )
    if platform == 'Instagram':
        return f"{topic}\n\nKömür karanlığının ortasında sakin bir ışık arayanlar için bugünün notu. Senin gözünden bu mesele nasıl görünüyor?"
    if platform == 'YouTube':
        return f"{topic} — Meczup’un bakış açısıyla sakin, kaynaklı ve derin bir okuma. Yorumlarda kendi gözlemini paylaş."
    return f"{topic} — {route_info['note']}"[:275]


def _compose_multi_platform_posts(topic, platform_formats, route_info, *, model_call=None):
    """Token-saving batch composer: draft all target platforms in ONE single LLM call (~3x fewer tokens)."""
    if model_call is None or len(platform_formats) <= 1:
        return {}
    specs = ', '.join(f'"{p}" ({fmt})' for p, fmt in platform_formats)
    prompt = (
        "Sen Meczup Sanat'ın yaşayan karakteri adına içerik hazırlayan uzmansın.\n"
        f"Hazırlayan: {', '.join(route_info['collaborators'])} ({route_info['note']})\n"
        f"Konu / Gündem: {topic}\n"
        f"Hedef platformlar ve biçimler: {specs}\n"
        "Üslup: Doğal, düşündüren, abartısız, tıklama tuzağı olmayan, özgün Meczup Türkçe dili. "
        "X kısa ise <= 270 karakter; Instagram/TikTok dikey kart/Reels anlatısı; YouTube sakin okuma açıklaması.\n"
        "ÇIKTI BİÇİMİ: Yalnızca geçerli JSON nesnesi döndür, anahtarlar platform adları olsun "
        "(ör. {\"YouTube\": \"...\", \"X\": \"...\", \"Instagram\": \"...\"})."
    )
    try:
        raw = str(model_call(prompt) or '').strip()
    except Exception:
        return {}
    if not raw:
        return {}
    cleaned = raw
    if cleaned.startswith('```'):
        cleaned = cleaned.strip('`')
        if cleaned.lower().startswith('json'):
            cleaned = cleaned[4:].strip()
    start, end = cleaned.find('{'), cleaned.rfind('}')
    if start != -1 and end > start:
        cleaned = cleaned[start:end + 1]
    try:
        parsed = json.loads(cleaned)
    except Exception:
        # Plain text fallback: reuse the single model output safely across platforms without extra API calls!
        return {p: raw[:275 if p == 'X' else 3800] for p, _ in platform_formats}
    if not isinstance(parsed, dict):
        return {}
    low_map = {str(k).strip().lower(): str(v).strip() for k, v in parsed.items() if isinstance(v, str) and v.strip()}
    out = {}
    for p, _ in platform_formats:
        val = parsed.get(p) if isinstance(parsed.get(p), str) else low_map.get(p.lower(), '')
        if val and val.strip():
            out[p] = val.strip()[:3800]
    return out


# GEL-026-C5: 9:16 kartın alt satırı platform yazılarının (alttan %20) üstünde kalır.
CARD_FOOT_LINE = 1440
CARD_FOOT_TEXT = 1496


def _build_meczup_card_svg(title, body, platform):
    """Build a dignified 1080x1920 (9:16) Meczup charcoal-and-amber vertical SVG card (0 tokens)."""
    title_lines = textwrap.wrap(' '.join(str(title or '').split()), width=24)[:3] or ['Meczup Sanat']
    body_clean = ' '.join(str(body or '').split())[:420]
    body_lines = textwrap.wrap(body_clean, width=34)[:10]
    t_svg = ''.join(
        f'<text x="110" y="{540 + i * 74}" fill="#f3eee6" font-family="DejaVu Sans, sans-serif" '
        f'font-size="56" font-weight="700">{xml_escape(ln)}</text>'
        for i, ln in enumerate(title_lines)
    )
    b_start = 540 + len(title_lines) * 74 + 78
    b_svg = ''.join(
        f'<text x="110" y="{b_start + i * 58}" fill="#d6dce6" font-family="DejaVu Sans, sans-serif" '
        f'font-size="38" font-weight="400">{xml_escape(ln)}</text>'
        for i, ln in enumerate(body_lines)
    )
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="1920" viewBox="0 0 1080 1920">\n'
        '  <defs>\n'
        '    <linearGradient id="bg" x1="0" y1="0" x2="0.3" y2="1">\n'
        '      <stop offset="0%" stop-color="#0d1320"/>\n'
        '      <stop offset="55%" stop-color="#141e30"/>\n'
        '      <stop offset="100%" stop-color="#0a0f18"/>\n'
        '    </linearGradient>\n'
        '    <radialGradient id="amberGlow" cx="0.5" cy="0.24" r="0.48">\n'
        '      <stop offset="0%" stop-color="#e2a452" stop-opacity="0.22"/>\n'
        '      <stop offset="100%" stop-color="#0d1320" stop-opacity="0"/>\n'
        '    </radialGradient>\n'
        '  </defs>\n'
        '  <rect width="1080" height="1920" fill="url(#bg)"/>\n'
        '  <rect width="1080" height="1920" fill="url(#amberGlow)"/>\n'
        '  <rect x="74" y="74" width="932" height="1772" rx="28" fill="none" stroke="#e2a452" stroke-opacity="0.35" stroke-width="2"/>\n'
        '  <rect x="110" y="390" width="140" height="6" rx="3" fill="#e2a452"/>\n'
        f'  <text x="110" y="346" fill="#e2a452" font-family="DejaVu Sans, sans-serif" font-size="28" letter-spacing="5">MECZUP SANAT · {xml_escape(str(platform).upper())}</text>\n'
        f'  {t_svg}\n'
        f'  {b_svg}\n'
        f'  <line x1="110" y1="{CARD_FOOT_LINE}" x2="970" y2="{CARD_FOOT_LINE}" stroke="#e2a452" stroke-opacity="0.3" stroke-width="2"/>\n'
        f'  <text x="110" y="{CARD_FOOT_TEXT}" fill="#9fb0c7" font-family="DejaVu Sans, sans-serif" font-size="28">Meczup Atölye · Kurgu 9:16 Dikey Kart</text>\n'
        '</svg>\n'
    )


def _render_card_frame_for_ffmpeg(tmp_dir, title, body, platform):
    """Render a 1080x1920 PNG via Pillow (with Turkish DejaVuSans glyphs) or pure-Python PPM fallback."""
    try:
        from PIL import Image, ImageDraw, ImageFont
        img = Image.new('RGB', (1080, 1920), (13, 19, 32))
        draw = ImageDraw.Draw(img)
        for y in range(0, 1920, 4):
            t = y / 1920.0
            r = int(13 + 9 * (1.0 - abs(t - 0.45)))
            g = int(19 + 14 * (1.0 - abs(t - 0.45)))
            b = int(32 + 20 * (1.0 - abs(t - 0.45)))
            draw.rectangle((0, y, 1080, y + 4), fill=(r, g, b))
        draw.rounded_rectangle((74, 74, 1006, 1846), radius=28, outline=(226, 164, 82), width=3)
        draw.rectangle((110, 390, 250, 397), fill=(226, 164, 82))
        # GEL-026-C5: Türkçe harfleri kapsayan ilk yazı tipi (cihazda DejaVu yoksa Android sistem yazısı ya da
        # Atölye'nin kendi Cormorant'ı); hiçbiri yoksa varsayılan — kırık ğ/ş/ı olmasın.
        import production_quality
        here = Path(__file__).resolve().parent / 'web' / 'cormorant.ttf'
        text_all = f"{title} {body} {platform}"
        font_bold = production_quality.turkish_font(
            ('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', '/system/fonts/Roboto-Bold.ttf',
             '/system/fonts/NotoSans-Bold.ttf', str(here)), text_all)
        font_reg = production_quality.turkish_font(
            ('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', '/system/fonts/Roboto-Regular.ttf',
             '/system/fonts/NotoSans-Regular.ttf', str(here)), text_all)
        try:
            f_tag = ImageFont.truetype(font_bold, 28)
            f_title = ImageFont.truetype(font_bold, 54)
            f_body = ImageFont.truetype(font_reg, 36)
            f_foot = ImageFont.truetype(font_reg, 26)
        except OSError:
            f_tag = f_title = f_body = f_foot = ImageFont.load_default()
        draw.text((110, 325), f"MECZUP SANAT · {str(platform).upper()}", fill=(226, 164, 82), font=f_tag)
        y_cur = 460
        for ln in (textwrap.wrap(' '.join(str(title or '').split()), width=24)[:3] or ['Meczup Sanat']):
            draw.text((110, y_cur), ln, fill=(243, 238, 230), font=f_title)
            y_cur += 74
        y_cur += 52
        for ln in textwrap.wrap(' '.join(str(body or '').split())[:420], width=34)[:10]:
            draw.text((110, y_cur), ln, fill=(214, 220, 230), font=f_body)
            y_cur += 56
        draw.line((110, CARD_FOOT_LINE, 970, CARD_FOOT_LINE), fill=(120, 96, 62), width=2)  # GEL-026-C5: güvenli alan
        draw.text((110, CARD_FOOT_TEXT - 22), 'Meczup Atölye · Kurgu 9:16 Reels', fill=(159, 176, 199), font=f_foot)
        frame_path = Path(tmp_dir) / 'frame.png'
        img.save(frame_path, format='PNG')
        return frame_path
    except Exception:
        # Pure-stdlib PPM fallback (270x480 scaled cleanly by ffmpeg to 1080x1920)
        w, h = 270, 480
        buf = bytearray(f'P6\n{w} {h}\n255\n'.encode('ascii'))
        for y in range(h):
            is_bar = 96 <= y <= 99
            for x in range(w):
                if is_bar and 28 <= x <= 74:
                    buf.extend((226, 164, 82))
                elif (x in (18, w - 19) and 18 <= y <= h - 19) or (y in (18, h - 19) and 18 <= x <= w - 19):
                    buf.extend((155, 118, 66))
                else:
                    buf.extend((13 + (y * 10) // h, 19 + (y * 14) // h, 32 + (y * 18) // h))
        frame_path = Path(tmp_dir) / 'frame.ppm'
        frame_path.write_bytes(bytes(buf))
        return frame_path


def render_meczup_vertical_card(db, root, title, body, *, platform, work=''):
    """Kurgu agent 0-token visual tool: builds a 9:16 Meczup Reels MP4 (via FFmpeg if present)
    or a ready 1080x1920 SVG quote card (on tablet/environments without FFmpeg)."""
    if root is None:
        return None
    root_path = Path(root)
    root_path.mkdir(parents=True, exist_ok=True)
    plat_slug = ''.join(ch for ch in str(platform or 'kart').lower() if ch.isalnum()) or 'kart'
    asset_id = studio.identifier()
    now_iso = studio.stamp()
    ffmpeg_bin = shutil.which('ffmpeg')

    if ffmpeg_bin:
        try:
            with tempfile.TemporaryDirectory(prefix='meczup-card-') as tmp_dir:
                frame = _render_card_frame_for_ffmpeg(tmp_dir, title, body, platform)
                out_mp4 = Path(tmp_dir) / 'reels.mp4'
                proc = subprocess.run(
                    [
                        ffmpeg_bin, '-y', '-loglevel', 'error',
                        '-loop', '1', '-i', str(frame),
                        '-f', 'lavfi', '-i', 'anullsrc=r=44100:cl=stereo',
                        '-t', '5',
                        '-vf', 'scale=1080:1920,format=yuv420p',
                        '-c:v', 'libx264', '-preset', 'ultrafast', '-tune', 'stillimage',
                        '-c:a', 'aac', '-b:a', '96k',
                        '-movflags', '+faststart', '-shortest',
                        str(out_mp4),
                    ],
                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=25, check=False,
                )
                if proc.returncode == 0 and out_mp4.exists() and out_mp4.stat().st_size > 1024:
                    data_bytes = out_mp4.read_bytes()
                    (root_path / asset_id).write_bytes(data_bytes)
                    name = f'meczup-{plat_slug}-reels.mp4'
                    db.execute(
                        'INSERT INTO assets(id,work,name,size,url,created) VALUES(?,?,?,?,?,?)',
                        (asset_id, work or '', name, len(data_bytes), None, now_iso),
                    )
                    return {'asset_id': asset_id, 'kind': 'mp4', 'name': name, 'size': len(data_bytes)}
        except Exception:
            pass

    svg_bytes = _build_meczup_card_svg(title, body, platform).encode('utf-8')
    (root_path / asset_id).write_bytes(svg_bytes)
    name = f'meczup-{plat_slug}-kart.svg'
    db.execute(
        'INSERT INTO assets(id,work,name,size,url,created) VALUES(?,?,?,?,?,?)',
        (asset_id, work or '', name, len(svg_bytes), None, now_iso),
    )
    return {'asset_id': asset_id, 'kind': 'svg_card', 'name': name, 'size': len(svg_bytes)}


def generate_post(db, data, *, model_call=None, root=None):
    """Generate proactive character/agenda posts (single LLM call across multi-platform targets + Kurgu 9:16 visual card/MP4)."""
    topic = studio.field(data, 'topic', 400)
    _PLAT_MAP = {'x': 'X', 'youtube': 'YouTube', 'instagram': 'Instagram', 'tiktok': 'TikTok'}
    def _norm_plat(p):
        s = str(p or '').strip()
        return s if s in studio.PLATFORMS else _PLAT_MAP.get(s.lower(), '')
    platforms_raw = data.get('platforms')
    if isinstance(platforms_raw, list) and platforms_raw:
        platforms = list(dict.fromkeys(_norm_plat(p) for p in platforms_raw if _norm_plat(p)))
    else:
        single = _norm_plat(studio.field(data, 'platform', 30, False) or 'X')
        platforms = [single] if single else ['X']
    if not platforms:
        raise ValueError('En az bir geçerli platform seç (YouTube, Instagram, TikTok, X).')

    source_kind = studio.field(data, 'source_kind', 40, False) or 'gundem'
    requested_fmt = studio.field(data, 'format', 40, False)
    scheduled_for = studio.field(data, 'scheduled_for', 40, False)
    evidence = studio.field(data, 'source_evidence', 500, False)
    work = studio.field(data, 'work', 32, False)
    explicit_account = studio.field(data, 'account_id', 120, False)
    explicit_body = (data.get('body') or '').strip()[:3800]

    route_info = route_topic_to_specialist(topic, db=db)
    # S1: güven birimi = içerik türü × platform; S2 için özel günün türü (anma/afet) da denetlenir.
    content_type = trust_system.post_content_type(source_kind)
    special_category = ''
    if evidence.startswith('special_day:'):
        day_row = db.execute('SELECT category, sensitivity FROM character_special_days WHERE id=?',
                             (evidence.split(':')[1],)).fetchone()
        if day_row:
            special_category = day_row['category']
    suggestion = _track_uncovered_domain(db, route_info, topic)
    created_posts = []
    now_iso = studio.stamp()

    platform_formats = [(p, _default_format(p, requested_fmt)) for p in platforms]
    batch_texts = (
        _compose_multi_platform_posts(topic, platform_formats, route_info, model_call=model_call)
        if (not explicit_body and len(platform_formats) > 1 and model_call is not None)
        else {}
    )

    for platform, fmt in platform_formats:
        body = (
            explicit_body
            or batch_texts.get(platform)
            or _compose_post_text(topic, platform, fmt, route_info, model_call=model_call)
        )
        poll_options = []
        if fmt == 'anket':
            poll_options = [ln.lstrip('-• ').strip()[:60] for ln in body.splitlines()[1:] if ln.strip().startswith(('-', '•'))][:4]
        title = (studio.field(data, 'title', 110, False) or topic[:100]).strip()

        # K13 full-poem leak guard if linked to sealed book
        if work:
            leak = autonomy_policy.check_sealed_book_leak(db, work, body)
            if leak['blocked']:
                raise ValueError(leak['reason'])

        # K4 sensitivity + approval tier classification (NEVER bans political/sensitive topics!)
        pol_decision = autonomy_policy.classify_action(
            db, 'routine_social_post', work=work, text=f'{topic}\n{body}',
            sensitivity=studio.field(data, 'sensitivity', 20, False),
            platform=platform, content_type=content_type, room=route_info['room'],
            agent=route_info['agent'], category=special_category,
        )
        trust_info = pol_decision.get('trust') or {}
        provider = social_accounts.PROVIDER_BY_PLATFORM.get(platform, '')
        acc = (
            social_accounts.resolve_account_for_room(db, provider, route_info['room'])
            if provider and not explicit_account
            else None
        )
        acc_id = explicit_account or (acc['account_id'] if acc else '')

        # Kurgu agent auto-attaches a 9:16 Meczup Reels MP4 (or SVG quote card) for video platforms (0 LLM tokens!)
        media_asset_id, media_kind = '', ''
        if root is not None and platform in VIDEO_PLATFORMS:
            media_info = render_meczup_vertical_card(db, root, title, body, platform=platform, work=work)
            if media_info:
                media_asset_id = media_info['asset_id']
                media_kind = media_info['kind']

        state = 'meczup_approved' if pol_decision['decision'] == 'meczup_approved' else 'pending_approval'
        by_trust = state == 'meczup_approved' and bool(trust_info.get('trusted'))
        owner_reason = '' if state == 'meczup_approved' else pol_decision.get('reason', '')
        pid = studio.identifier()
        pub_id = ''
        if state == 'meczup_approved':
            pub_id = _schedule_publication(
                db, platform, acc_id, title, body, scheduled_for,
                work=work, media_asset_id=media_asset_id, media_kind=media_kind,
            )

        trace_list = data.get('pipeline_trace') if isinstance(data.get('pipeline_trace'), list) else []
        db.execute(
            '''INSERT INTO character_posts(
                 id, platform, account_id, room, agent, used_core_triad, source_kind, format,
                 topic, title, body, poll_options, sensitivity, approval_tier, state,
                 scheduled_for, publication_id, source_evidence, revision_note, created, updated,
                 work, media_asset_id, media_kind, pipeline_trace, trust_unit, owner_reason, auto_by_trust
               ) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)''',
            (
                pid, platform, acc_id, route_info['room'], route_info['agent'],
                1 if route_info['used_core_triad'] else 0, source_kind, fmt,
                topic, title, body, json.dumps(poll_options, ensure_ascii=False),
                pol_decision['sensitivity'],
                'meczup' if state == 'meczup_approved' else 'owner',
                state, scheduled_for, pub_id,
                evidence or route_info['note'], '', now_iso, now_iso,
                work or '', media_asset_id, media_kind,
                json.dumps(trace_list, ensure_ascii=False),
                trust_info.get('unit', ''), owner_reason, 1 if by_trust else 0,
            ),
        )
        if state == 'meczup_approved':
            trust_system.record(db, domain='content', subject_kind='character_post', subject_id=pid,
                                outcome='auto', unit=trust_info.get('unit', ''), room=route_info['room'],
                                agent=route_info['agent'], note=pol_decision.get('reason', ''))
        autonomy_policy.log_decision(
            db, 'character_post', pol_decision['tier'], pol_decision['decision'],
            work=work, detail=f'{platform}/{fmt}: {topic[:120]}',
        )
        created_row = dict(db.execute('SELECT * FROM character_posts WHERE id=?', (pid,)).fetchone())
        try:
            created_row['pipeline_trace'] = json.loads(created_row.get('pipeline_trace') or '[]')
        except Exception:
            created_row['pipeline_trace'] = []
        created_posts.append(created_row)

    return {
        'post': created_posts[0] if created_posts else None,
        'posts': created_posts,
        'routing': route_info,
        'specialist_suggestion': suggestion if (suggestion and suggestion['state'] == 'proposed') else None,
    }


def _schedule_publication(db, platform, account_id, title, body, scheduled_for='', work='', media_asset_id='', media_kind=''):
    """Insert an approved character post into the unified `publication` schedule (K4 single approval).
    Video-required platforms (YouTube/Instagram/TikTok) use automatic upload mode ONLY when a real .mp4
    asset is attached; otherwise fall back safely to 'manual' so start_social_publication never crashes.
    """
    due = scheduled_for or (datetime.now(timezone.utc) + timedelta(minutes=15)).isoformat()
    mode = social_accounts.OAUTH_PROVIDERS[social_accounts.PROVIDER_BY_PLATFORM[platform]]['mode']
    if platform == 'X' and account_id:
        pub_mode = 'live'
    elif platform in VIDEO_PLATFORMS and account_id and media_asset_id and media_kind == 'mp4':
        pub_mode = mode
    else:
        pub_mode = 'manual'
    pub_id = studio.identifier()
    now_iso = studio.stamp()
    pub_work = work if work else ('' if media_asset_id else None)
    db.execute(
        '''INSERT INTO publication(id,platform,account,title,body,work,asset,due,status,
           created,approved,series,result,mode)
           VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)''',
        (
            pub_id, platform, account_id or f'Meczup ({platform})', title[:110], body[:4000],
            pub_work, media_asset_id or None, due, 'Planlandı', now_iso, now_iso, None, None, pub_mode,
        ),
    )
    if pub_mode == 'youtube_private':
        db.execute(
            'INSERT OR IGNORE INTO publication_youtube(publication,for_children,synthetic) VALUES(?,0,1)',
            (pub_id,),
        )
    return pub_id


def decide_post(db, data, *, model_call=None, root=None):
    """Owner approves (+ schedules in 1 click), revises with 1 sentence (rewritten via AI when connected), or dismisses a character post."""
    pid = studio.field(data, 'id', 32)
    decision = studio.field(data, 'decision', 20)
    note = studio.field(data, 'note', 1000, False)
    scheduled_for = studio.field(data, 'scheduled_for', 40, False)
    edited_body = studio.field(data, 'body', 4000, False)

    row = db.execute('SELECT * FROM character_posts WHERE id=?', (pid,)).fetchone()
    if not row:
        raise ValueError('Günlük paylaşım taslağı bulunamadı.')
    now_iso = studio.stamp()
    row_d = dict(row)

    def _ledger(outcome):
        trust_system.record(
            db, domain='content', subject_kind='character_post', subject_id=pid, outcome=outcome,
            unit=row_d.get('trust_unit', ''), room=row_d['room'], agent=row_d['agent'],
            minutes=trust_system.minutes_between(row_d['created']), note=note,
            eligible=trust_system.counts_for_trust(row_d.get('owner_reason', '')))

    if decision == 'undo':
        return undo_post(db, pid)

    if row_d['state'] != 'pending_approval' and decision in ('approve', 'revise', 'reject'):
        raise ValueError('Bu paylaşım zaten karara bağlandı; otomatik gittiyse önce geri al.')

    if decision == 'approve':
        final_body = edited_body or row_d['body']
        edited = bool(edited_body) and edited_body.strip() != row_d['body'].strip()
        _ledger('edited' if edited else ('fixed' if row_d.get('revision_note') else 'clean'))
        if edited:  # GEL-026-B1: sahibin onay öncesi düzenlemesi (önce → sonra) öğrenme kaydına
            import learning_loop
            learning_loop.capture(db, work=row_d.get('work', ''), room=row_d['room'], agent=row_d['agent'],
                                  source='Paylaşım düzenlemesi', before=row_d['body'], after=final_body)
        pub_id = row_d['publication_id'] or _schedule_publication(
            db, row_d['platform'], row_d['account_id'], row_d['title'], final_body,
            scheduled_for or row_d['scheduled_for'],
            work=row_d.get('work', ''),
            media_asset_id=row_d.get('media_asset_id', ''),
            media_kind=row_d.get('media_kind', ''),
        )
        db.execute(
            "UPDATE character_posts SET body=?,state='approved',scheduled_for=?,publication_id=?,updated=? WHERE id=?",
            (final_body, scheduled_for or row_d['scheduled_for'], pub_id, now_iso, pid),
        )
        return dict(db.execute('SELECT * FROM character_posts WHERE id=?', (pid,)).fetchone())

    if decision == 'revise':
        if not note:
            raise ValueError('Nasıl bir düzeltme istediğini kısaca yaz.')
        revised = edited_body
        if not revised and callable(model_call):
            prompt = (
                "Sen Meczup Sanat'ın içerik uzmanısın. Aşağıdaki paylaşım taslağını kullanıcının düzeltme notuna göre "
                "doğal, sade, özgün Meczup Türkçe diliyle yeniden yaz. Yalnız son paylaşım metnini döndür.\n"
                f"Platform: {row_d['platform']} · Konu: {row_d['topic']}\n"
                f"Mevcut metin:\n{row_d['body']}\n\n"
                f"Düzeltme notu: {note}"
            )
            try:
                ai_out = str(model_call(prompt) or '').strip()
                if ai_out:
                    revised = ai_out[:3800]
            except Exception:
                revised = ''
        rewritten = bool(revised)
        if not revised:
            # Yol haritası 6: iç not paylaşım metnine eklenmez (onaylanırsa yayımlanırdı); not revision_note'ta kalır.
            revised = row_d['body']
        import learning_loop  # GEL-026-B1: düzeltme notu + (yeniden yazıldıysa) önce → sonra
        learning_loop.capture(db, work=row_d.get('work', ''), room=row_d['room'], agent=row_d['agent'],
                              source='Paylaşım düzeltmesi', before=row_d['body'],
                              after=revised if rewritten else '', note=note)
        new_media_id = row_d.get('media_asset_id', '')
        new_media_kind = row_d.get('media_kind', '')
        if root is not None and row_d['platform'] in VIDEO_PLATFORMS:
            media_info = render_meczup_vertical_card(
                db, root, row_d['title'], revised, platform=row_d['platform'], work=row_d.get('work', ''),
            )
            if media_info:
                new_media_id = media_info['asset_id']
                new_media_kind = media_info['kind']
        db.execute(
            "UPDATE character_posts SET body=?,revision_note=?,media_asset_id=?,media_kind=?,state='pending_approval',updated=? WHERE id=?",
            (revised, note, new_media_id, new_media_kind, now_iso, pid),
        )
        _ledger('revised')
        return {**dict(db.execute('SELECT * FROM character_posts WHERE id=?', (pid,)).fetchone()), 'rewritten': rewritten}

    if decision == 'reject':
        db.execute("UPDATE character_posts SET state='rejected',revision_note=?,updated=? WHERE id=?",
                   (note, now_iso, pid))
        _ledger('rejected')
        return dict(db.execute('SELECT * FROM character_posts WHERE id=?', (pid,)).fetchone())

    raise ValueError('Geçerli karar seç (approve, revise, reject, undo).')


def undo_post(db, pid):
    """S1: Meczup'un onayıyla (güven ya da K4 kuralı) giden paylaşımı tek dokunuşla geri alır.
    Yayın henüz çıkmadıysa takvimden düşer; paylaşım onay kutusuna döner ve bu türde onay sana
    geri gelir (olumsuz tepki)."""
    row = db.execute('SELECT * FROM character_posts WHERE id=?', (pid,)).fetchone()
    if not row:
        raise ValueError('Günlük paylaşım taslağı bulunamadı.')
    row_d = dict(row)
    if row_d['state'] != 'meczup_approved':
        raise ValueError('Yalnız Meczup onayıyla giden paylaşım geri alınabilir.')
    published = False
    if row_d['publication_id']:
        cancelled = studio.publication_action(db, {'id': row_d['publication_id'], 'action': 'cancel'})
        if not cancelled:
            pub = db.execute('SELECT status FROM publication WHERE id=?', (row_d['publication_id'],)).fetchone()
            published = bool(pub and pub['status'] != 'İptal edildi')
    now_iso = studio.stamp()
    reason = 'Sahip, Meczup onayıyla giden paylaşımı geri aldı.'
    db.execute(
        "UPDATE character_posts SET state='pending_approval',approval_tier='owner',publication_id=?,"
        "owner_reason=?,auto_by_trust=0,updated=? WHERE id=?",
        (row_d['publication_id'] if published else '', 'Geri alındı: bu türde onay yeniden sende.', now_iso, pid))
    trust_system.record(db, domain='content', subject_kind='character_post', subject_id=pid, outcome='undone',
                        unit=row_d.get('trust_unit', ''), room=row_d['room'], agent=row_d['agent'], note=reason)
    revoked = None
    if row_d.get('trust_unit'):
        revoked = trust_system.negative_signal(db, row_d['trust_unit'], reason=reason,
                                               subject_kind='character_post', subject_id=pid)
    result = dict(db.execute('SELECT * FROM character_posts WHERE id=?', (pid,)).fetchone())
    result['undo'] = {
        'published': published,
        'trust_revoked': revoked['label'] if revoked else '',
        'message': ('Paylaşım platformda yayımlanmış; oradan ayrıca kaldırman gerekir. ' if published else
                    'Paylaşım takvimden düştü ve onay kutuna döndü. ') +
                   (f"“{revoked['label']}” için onay yeniden sende." if revoked else ''),
    }
    return result


def upcoming_special_days(db, *, days_ahead=14, now=None):
    ref = now or datetime.now(timezone.utc)
    rows = [dict(r) for r in db.execute('SELECT * FROM character_special_days WHERE enabled=1 ORDER BY month_day')]
    upcoming = []
    for r in rows:
        try:
            parts = [int(x) for x in r['month_day'].split('-')]
            if len(parts) == 3:
                cand = datetime(parts[0], parts[1], parts[2], tzinfo=timezone.utc)
            elif len(parts) == 2:
                m, d = parts
                cand = datetime(ref.year, m, d, tzinfo=timezone.utc)
                if cand.date() < ref.date():
                    cand = datetime(ref.year + 1, m, d, tzinfo=timezone.utc)
            else:
                continue
            delta = (cand.date() - ref.date()).days
            if 0 <= delta <= days_ahead:
                upcoming.append({**r, 'platforms': json.loads(r['platforms']), 'days_left': delta, 'date': cand.date().isoformat()})
        except Exception:
            continue
    upcoming.sort(key=lambda x: x['days_left'])
    return upcoming


def add_special_day(db, data):
    md = studio.field(data, 'month_day', 10)
    is_mmdd = len(md) == 5 and md[2] == '-' and md[:2].isdigit() and md[3:].isdigit()
    is_ymd = len(md) == 10 and md[4] == '-' and md[7] == '-' and md[:4].isdigit() and md[5:7].isdigit() and md[8:10].isdigit()
    if not (is_mmdd or is_ymd):
        raise ValueError('Tarihi AA-GG veya YYYY-AA-GG biçiminde gir (ör. 05-19 veya 2027-03-09).')
    title = studio.field(data, 'title', 140)
    category = studio.field(data, 'category', 40, False) or 'özel gün'
    sens = studio.field(data, 'sensitivity', 20, False) or 'normal'
    plats = data.get('platforms') if isinstance(data.get('platforms'), list) else ['X', 'Instagram']
    plats = [p for p in plats if p in studio.PLATFORMS] or ['X']
    rec_id = studio.identifier()
    db.execute(
        'INSERT OR REPLACE INTO character_special_days VALUES(?,?,?,?,?,?,1,?)',
        (rec_id, md, title, category, sens, json.dumps(plats), studio.stamp()),
    )
    return dict(db.execute('SELECT * FROM character_special_days WHERE month_day=? AND title=?', (md, title)).fetchone())


def update_cadence(db, data):
    platform = studio.field(data, 'platform', 30)
    if platform not in studio.PLATFORMS:
        raise ValueError('Geçerli platform seç.')
    daily = max(0, min(20, int(data.get('daily_target', 1))))
    weekly = max(0, min(140, int(data.get('weekly_target', daily * 7))))
    enabled = 1 if data.get('enabled', True) else 0
    account_id = studio.field(data, 'account_id', 120, False)
    cur = db.execute('SELECT formats FROM character_cadence WHERE platform=?', (platform,)).fetchone()
    fmts = cur['formats'] if cur else '[]'
    db.execute(
        'INSERT OR REPLACE INTO character_cadence VALUES(?,?,?,?,?,?,?)',
        (platform, account_id, daily, weekly, enabled, fmts, studio.stamp()),
    )
    return dict(db.execute('SELECT * FROM character_cadence WHERE platform=?', (platform,)).fetchone())


def decide_specialist_suggestion(db, data):
    sid = studio.field(data, 'id', 32)
    decision = studio.field(data, 'decision', 20)
    if decision == 'approved':
        decision = 'accepted'
    if decision not in ('accepted', 'dismissed'):
        raise ValueError('Geçerli karar seç (accepted, dismissed).')
    db.execute('UPDATE specialist_suggestions SET state=?,updated=? WHERE id=?', (decision, studio.stamp(), sid))
    row = db.execute('SELECT * FROM specialist_suggestions WHERE id=?', (sid,)).fetchone()
    if not row:
        raise ValueError('Uzman önerisi bulunamadı.')
    return dict(row)


def proactive_cycle(database, *, model_call=None, model_call_by_tier=None, now=None, root=None):
    """Background cycle (0-token idle guard):
    1. Special days <= 2 days ahead (e.g. 6 Şubat): drafted ONCE per event date
       in ONE single batch call (Pro for sensitive/remembrance days, Flash for normal holidays),
       prioritizing connected platforms if any exist, never duplicated.
    2. Daily living-character post on ordinary days: drafted ONCE per day via Flash
       ONLY when at least 1 social account is connected and enabled in cadence.
    """
    ref = now or datetime.now(timezone.utc)
    today_prefix = ref.date().isoformat()
    created = []

    def _pick_call(tier):
        if callable(model_call_by_tier):
            return lambda prompt: model_call_by_tier(tier, prompt)
        return model_call

    with database() as db:
        connected_plats = [
            r['platform'] for r in db.execute(
                'SELECT DISTINCT platform FROM social_accounts WHERE connected=1'
            ).fetchall()
        ] if db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='social_accounts'").fetchone() else []

        # 1. Imminent special days (<= 2 days ahead) — deduplicated per event date (never repeats!)
        days = upcoming_special_days(db, days_ahead=2, now=ref)
        for day in days:
            event_date = day.get('date') or today_prefix
            marker = f"special_day:{day['id']}:{event_date}"
            if db.execute('SELECT 1 FROM character_posts WHERE source_evidence=?', (marker,)).fetchone():
                continue
            target_plats = list(day['platforms'])
            if connected_plats:
                overlap = [p for p in target_plats if p in connected_plats]
                if overlap:
                    target_plats = overlap
            tier = 'strong' if day.get('sensitivity', 'normal') != 'normal' else 'standard'
            res = generate_post(db, {
                'topic': day['title'],
                'platforms': target_plats,
                'source_kind': 'ozel_gun',
                'sensitivity': day['sensitivity'],
                'scheduled_for': f"{event_date}T09:00:00+03:00",
                'source_evidence': marker,
            }, model_call=_pick_call(tier), root=root)
            created.extend(res['posts'])

        # 2. Daily living-character cadence (ONLY when >=1 social account is connected & not yet drafted today)
        if not created and connected_plats and not db.execute(
            'SELECT 1 FROM character_posts WHERE source_evidence LIKE ?', (f'daily_auto:{today_prefix}:%',)
        ).fetchone():
            cadence_rows = [
                dict(r) for r in db.execute(
                    'SELECT platform, daily_target, enabled FROM character_cadence WHERE enabled=1 AND daily_target>0'
                ).fetchall()
            ]
            enabled_connected = [r['platform'] for r in cadence_rows if r['platform'] in connected_plats]
            preferred_order = ('X', 'Instagram', 'YouTube', 'TikTok')
            chosen_plat = next((p for p in preferred_order if p in enabled_connected), None)
            if chosen_plat:
                # Konu: son konuşulan ya da üzerinde çalışılan eser (en son açılan değil; serbest sohbet sayılmaz).
                import meczup_routing
                work_row = meczup_routing.daily_topic_work(db)
                if work_row:
                    topic = f"{work_row['title']} ve günün sanat/kültür atmosferi üzerine Meczup günlük notu"
                    work_id = work_row['id']
                else:
                    topic = 'Günün sanat, edebiyat ve müzik atmosferi üzerine Meczup günlük notu'
                    work_id = ''
                res = generate_post(db, {
                    'topic': topic,
                    'platform': chosen_plat,
                    'work': work_id,
                    'source_kind': 'gunluk_otomatik',
                    'sensitivity': 'normal',
                    'source_evidence': f'daily_auto:{today_prefix}:{chosen_plat}',
                }, model_call=_pick_call('standard'), root=root)
                created.extend(res['posts'])
    return created


def list_agenda_feeds(db):
    if not db.execute("SELECT 1 FROM sqlite_master WHERE name='character_agenda_feeds'").fetchone():
        return []
    import error_log
    return [
        {**dict(r), 'enabled': bool(r['enabled']), 'last_error': error_log.plain(r['last_error'])}
        for r in db.execute('SELECT * FROM character_agenda_feeds ORDER BY enabled DESC, name ASC').fetchall()
    ]


def save_agenda_feed(db, data):
    fid = studio.field(data, 'id', 64, False)
    if fid:
        existing = db.execute('SELECT * FROM character_agenda_feeds WHERE id=?', (fid,)).fetchone()
    else:
        existing = None
    if existing and 'enabled' in data and 'url' not in data and 'name' not in data:
        db.execute('UPDATE character_agenda_feeds SET enabled=? WHERE id=?', (1 if data.get('enabled') else 0, fid))
        row = dict(db.execute('SELECT * FROM character_agenda_feeds WHERE id=?', (fid,)).fetchone())
        row['enabled'] = bool(row['enabled'])
        return row
    url = studio.https_link({'url': data.get('url') or (existing['url'] if existing else '')})
    name = studio.field(data, 'name', 120, False) or (existing['name'] if existing else url[:80])
    domain = studio.field(data, 'domain', 40, False) or (existing['domain'] if existing else 'genel_gundem')
    enabled = 1 if data.get('enabled', True) else 0
    rec_id = fid or ('agenda-' + studio.identifier()[:12])
    now_iso = studio.stamp()
    db.execute(
        '''INSERT INTO character_agenda_feeds(id,name,url,domain,enabled,last_checked,next_due,last_error,created)
           VALUES(?,?,?,?,?,'','','',?)
           ON CONFLICT(url) DO UPDATE SET name=excluded.name,domain=excluded.domain,enabled=excluded.enabled''',
        (rec_id, name, url, domain, enabled, now_iso),
    )
    row = dict(db.execute('SELECT * FROM character_agenda_feeds WHERE url=?', (url,)).fetchone())
    row['enabled'] = bool(row['enabled'])
    return row


def delete_agenda_feed(db, feed_id):
    fid = studio.field({'id': feed_id}, 'id', 64)
    deleted = db.execute('DELETE FROM character_agenda_feeds WHERE id=?', (fid,)).rowcount
    if not deleted:
        raise ValueError('Gündem kaynağı bulunamadı.')
    return {'ok': True, 'id': fid}


def scan_agenda_feeds(database, *, force=False, fetcher=None, now=None, limit=3, stop=None):
    """0-token background RSS/Atom scanner for Meczup's living agenda feeds.
    Writes fresh items into `source_events` (feed='agenda:<id>') without disturbing manual `source_feeds`.
    """
    import studio_automation
    if stop is not None and stop.is_set():
        return {'scanned': 0, 'events': 0, 'errors': []}
    ref = now or datetime.now(timezone.utc)
    now_iso = ref.astimezone(timezone.utc).isoformat(timespec='microseconds')
    next_due = (ref + timedelta(minutes=60)).astimezone(timezone.utc).isoformat(timespec='microseconds')
    with database() as db:
        if not db.execute("SELECT 1 FROM sqlite_master WHERE name='character_agenda_feeds'").fetchone():
            return {'scanned': 0, 'events': 0, 'errors': []}
        if force:
            feeds = [dict(r) for r in db.execute(
                'SELECT * FROM character_agenda_feeds WHERE enabled=1 ORDER BY last_checked ASC LIMIT ?',
                (max(1, min(20, int(limit or 10))),),
            ).fetchall()]
        else:
            feeds = [dict(r) for r in db.execute(
                "SELECT * FROM character_agenda_feeds WHERE enabled=1 AND (next_due='' OR next_due<=?) ORDER BY last_checked ASC LIMIT ?",
                (now_iso, max(1, min(10, int(limit or 3)))),
            ).fetchall()]
    scanned, events_total, errors = 0, 0, []
    fetch_fn = fetcher or studio_automation.fetch_feed
    for feed in feeds:
        if stop is not None and stop.is_set():
            break
        try:
            raw = fetch_fn(feed['url'])
            items = studio_automation.parse_feed(raw)
            err = ''
        except Exception as exc:
            import error_log
            items = []
            err = error_log.plain(exc)[:300]  # L15 (Ö59): ekrana Türkçe neden, ham sistem metni değil
            errors.append({'feed': feed['id'], 'error': err})
        with database() as db:
            db.execute('BEGIN IMMEDIATE')
            saved = []
            if not err and items:
                saved = studio_automation.ingest(
                    db,
                    {'id': 'agenda:' + feed['id'], 'kind': 'Gündem'},
                    items[:10],
                    work='',
                    room='analysis',
                    now=now_iso,
                )
            db.execute(
                'UPDATE character_agenda_feeds SET last_checked=?,next_due=?,last_error=? WHERE id=?',
                (now_iso, next_due, err, feed['id']),
            )
        scanned += 1
        events_total += len(saved)
    return {'scanned': scanned, 'events': events_total, 'errors': errors}


_DOMAIN_STUDY_HINTS = {
    'muzik': ('Müzik gündeminden özgün beste / akustik etüt çalışması', 'Gündemdeki müzikal temadan 1 dakikalık akustik/vokal eskiz ve söz yönü brifi hazırla.'),
    'edebiyat': ('Edebiyat gündeminden özgün okuma / deneme ve dize çalışması', 'Meczup dilinde kaynaklı bir edebiyat değerlendirmesi ve kısa sesli okuma taslağı üret.'),
    'ekonomi_kripto': ('Makro gelişmenin bağımsız sanatçı ve piyasa etkileri araştırması', 'Veriye dayalı kısa makro etki özeti ve sanal portföy/bütçe senaryo notu çıkar.'),
    'gorsel_sinema': ('Görsel / sinema gündeminden 2.5D sahne ve kadraj çalışması', 'Kömür-amber estetiğine uyarlanabilecek tek sahnelik 2.5D görsel dil deneyi planla.'),
    'pazarlama_pr': ('Kitle ve dağıtım stratejisi saha deneyi', 'İzleyici geri dönüşünü ölçen küçük, sıfır bütçeli bir organik paylaşım deneyi kur.'),
    'firsat_yarisma': ('Yarışma / çağrı şartname incelemesi ve başvuru hazırlık brifi', 'Katılım şartlarını, son tarihi, AI/telif maddelerini doğrula ve uygun eser taslağı çıkar.'),
    'yapay_zeka_teknoloji': ('Yapay zekâ ve üretim araçları araştırması', 'Yeni aracın kişisel Atölye iş akışına güvenli ve ücretsiz katkısını test brifiyle değerlendir.'),
    'siyaset_toplum': ('Toplumsal gündem üzerine sakin ve derin okuma dosyası', 'Farklı kaynaklardan doğrulanmış olgularla Meczup bakış açısı notu derle.'),
    'tarih_kultur': ('Kültür ve tarih belleği araştırma notu', 'Kaynaklı kısa tarihsel arka plan ve çok kanallı kültürel anlatı taslağı hazırla.'),
}


# M5: alan anahtarları ekranda Türkçe ad olarak görünür (`gorsel_sinema` değil "sinema ve görsel sanatlar").
DOMAIN_LABELS = {
    'muzik': 'müzik ve beste',
    'edebiyat': 'edebiyat ve şiir',
    'gorsel_sinema': 'sinema ve görsel sanatlar',
    'ekonomi_kripto': 'ekonomi ve piyasa',
    'pazarlama_pr': 'pazarlama ve tanıtım',
    'firsat_yarisma': 'yarışma, festival ve çağrı',
    'isbirligi': 'iş birliği ve sponsorluk',
    'sosyal_akis': 'sosyal medya ve topluluk',
    'yapay_zeka_teknoloji': 'teknoloji ve yapay zekâ',
    'siyaset_toplum': 'toplum ve gündem',
    'telif_hukuk': 'telif ve hukuk',
    'tarih_kultur': 'tarih ve kültür',
    'afet_dayanisma': 'afet ve dayanışma',
    'genel_gundem': 'genel kültür ve gündem',
}

# M5: model bağlı değilken yazılan araştırma notunun kalıbı (eski kayıtları ayırt etmek için de kullanılır).
RESEARCH_FALLBACK_MARK = 'açık araştırmasında güncel gelişme kaydetti:'


def domain_label(domain):
    return DOMAIN_LABELS.get(str(domain or ''), 'genel kültür ve gündem')


def junk_research_note(text):
    """Modelsiz yazılmış (haber başlığı kalıbı) ya da ham HTML taşıyan araştırma notu."""
    import re
    text = str(text or '')
    return RESEARCH_FALLBACK_MARK in text or bool(re.search(r'<\s*(a|font|p|br|div|span|img)\b|&nbsp;|&lt;', text, re.I))


def related_work_for_finding(db, text):
    """M5: bulgu yalnız gerçekten ilgili esere bağlanır — eserin adı ya da serisinin adı bulgunun başlık/özetinde
    geçiyorsa (0 token). Tür ya da oda eşleşmesi ilgi sayılmaz (ör. sinema haberi "Senfoni"ye bağlanmaz)."""
    import re
    import work_context
    folded = work_context.folded(text or '')
    if not folded.strip():
        return None
    has_profiles = bool(db.execute("SELECT 1 FROM sqlite_master WHERE name='project_profiles'").fetchone())
    best, best_len = None, 0
    for w in db.execute('SELECT id, title, kind, rooms FROM works ORDER BY created DESC LIMIT 50').fetchall():
        names = [w['title']]
        if has_profiles:
            prof = db.execute('SELECT series FROM project_profiles WHERE work=?', (w['id'],)).fetchone()
            if prof and prof['series']:
                names.append(prof['series'])
        for name in names:
            key = work_context.folded(name or '').strip()
            if len(key) < 3:
                continue
            if re.search(r'(?<![a-z0-9])' + re.escape(key) + r'(?![a-z0-9])', folded) and len(key) > best_len:
                best, best_len = dict(w), len(key)
    return best


def _compose_research_pitch(headline, excerpt, url, route_info, *, model_call=None):
    """Build an honest independent study/project pitch strictly separating facts from specialist proposal."""
    import hashlib
    agent = route_info['agent']
    domain = route_info['domain']
    default_title_tail, default_opt_a = _DOMAIN_STUDY_HINTS.get(
        domain,
        ('Bağımsız gündem araştırması ve içerik çalışması', 'Kaynakları inceleyip dar kapsamlı bir araştırma ve deneme taslağı başlat.'),
    )
    # Yol haritası 6: özet başlığı tekrar ediyorsa iki kez yazılmaz; adres kartta ayrı, kısa bağlantı olarak durur.
    import room_files
    import work_context
    import re as _re
    head_key = _re.sub(r'[^a-z0-9]', '', work_context.folded(headline or ''))
    body_key = _re.sub(r'[^a-z0-9]', '', work_context.folded(excerpt or ''))
    if body_key and (body_key == head_key or head_key.startswith(body_key)):
        excerpt = ''
    elif headline and excerpt.startswith(headline):
        excerpt = excerpt[len(headline):].lstrip(' -—–:·.')
    source_says = f"{headline}" + (f" — {studio.clip(excerpt, 500)}" if excerpt else '')
    title = f"Bağımsız öneri ({agent}): {studio.clip(headline, 82)}"
    room_name = room_files.ROOM_NAMES.get(route_info['room'], route_info['room'])
    commentary = f"{agent} kendi ilgi alanında bu gündemi yakaladı: {default_title_tail}. Onaylarsan doğrudan {room_name} odasında araştırma ve taslak çalışması başlatılır."
    opt_a = default_opt_a
    opt_b = 'Şimdilik arşivde beklet; benzer ikinci bir gündem sinyali gelince yeniden değerlendir.'
    from_model = False

    if callable(model_call):
        prompt = (
            f"Sen Meczup Atölye'nin {agent} uzmanısın. Aşağıdaki gerçek gündem kaydını incele; "
            "hiçbir olgu uydurmadan bu konuda Meczup Atölye içinde yapabileceğimiz 1 bağımsız araştırma veya eser çalışması öner.\n"
            f"Başlık: {headline}\nÖzet: {excerpt[:600]}\nKaynak URL: {url}\n"
            "YALNIZCA geçerli JSON döndür: "
            '{"title":"kısa öneri başlığı","commentary":"neden önemli ve ne üreteceğiz (2-3 cümle)","option_a":"onaylanırsa odada başlayacak somut ilk çalışma","option_b":"bekleme / alternatif seçenek"}'
        )
        try:
            raw = str(model_call(prompt) or '').strip()
            if raw.startswith('```'):
                raw = raw.strip('`')
                if raw.lower().startswith('json'):
                    raw = raw[4:].strip()
            s, e = raw.find('{'), raw.rfind('}')
            if s != -1 and e > s:
                parsed = json.loads(raw[s:e + 1])
                if isinstance(parsed, dict) and parsed.get('commentary') and parsed.get('option_a'):
                    from_model = True  # L4 (Ö22): yorum modelin kendi okuması
                if isinstance(parsed, dict):
                    if parsed.get('title'):
                        title = f"Bağımsız öneri ({agent}): {studio.clip(str(parsed['title']).strip(), 82)}"
                    if parsed.get('commentary'):
                        commentary = str(parsed['commentary']).strip()[:1200]
                    if parsed.get('option_a'):
                        opt_a = str(parsed['option_a']).strip()[:380]
                    if parsed.get('option_b'):
                        opt_b = str(parsed['option_b']).strip()[:380]
        except Exception:
            pass
    return {
        'title': title[:140],
        'source_says': source_says[:2400],
        'commentary': commentary[:1500],
        'option_a': opt_a[:400],
        'option_b': opt_b[:400],
        'digest': hashlib.sha256((headline + '|' + url).encode('utf-8')).hexdigest()[:24],
        'from_model': from_model,
    }


def open_web_search_url(query):
    """0-USD, 0-API-key live HTTPS open-web news search feed URL for any room topic."""
    from urllib.parse import quote_plus
    q = ' '.join(str(query or '').strip().split())[:180]
    if not q:
        raise ValueError('Arama konusu boş olamaz.')
    return f'https://news.google.com/rss/search?q={quote_plus(q)}&hl=tr&gl=TR&ceid=TR:tr'


def _room_display_name(room):
    try:
        import room_files
        return room_files.ROOM_NAMES.get(room, room)
    except Exception:
        return room


def record_radar_log(
    db, *, source_kind, source_room, headline, url='',
    meczup_verdict='routed', meczup_note='', target_rooms=(),
    findings_count=0, lessons_count=0, now_iso=None,
):
    if not db.execute("SELECT 1 FROM sqlite_master WHERE name='character_radar_log'").fetchone():
        return None
    rid = studio.identifier()
    ts = now_iso or studio.stamp()
    rooms_list = [str(r) for r in (target_rooms or ()) if str(r)]
    db.execute(
        '''INSERT INTO character_radar_log
           (id,source_kind,source_room,headline,url,meczup_verdict,meczup_note,target_rooms,findings_count,lessons_count,created)
           VALUES(?,?,?,?,?,?,?,?,?,?,?)''',
        (
            rid, str(source_kind)[:40], str(source_room)[:40],
            str(headline or '')[:260], str(url or '')[:500],
            str(meczup_verdict or 'routed')[:30], str(meczup_note or '')[:420],
            json.dumps(rooms_list, ensure_ascii=False),
            int(findings_count or 0), int(lessons_count or 0), ts,
        ),
    )
    return rid


def list_radar_log(db, limit=25):
    if not db.execute("SELECT 1 FROM sqlite_master WHERE name='character_radar_log'").fetchone():
        return []
    rows = [dict(r) for r in db.execute(
        'SELECT * FROM character_radar_log ORDER BY created DESC LIMIT ?',
        (max(1, min(100, int(limit or 25))),),
    ).fetchall()]
    for r in rows:
        try:
            r['target_rooms'] = json.loads(r.get('target_rooms') or '[]')
        except Exception:
            r['target_rooms'] = []
    return rows


def get_radar_settings(db):
    if not db.execute("SELECT 1 FROM sqlite_master WHERE name='tasari_radar_state'").fetchone():
        return {
            'enabled': True, 'interval_minutes': DEFAULT_TASARI_RADAR_INTERVAL_MIN,
            'queries': DEFAULT_TASARI_RADAR_QUERIES, 'last_scanned': '', 'next_due': '',
            'last_error': '', 'signals_found': 0, 'routed_count': 0, 'updated': '',
        }
    row = db.execute('SELECT * FROM tasari_radar_state WHERE id=1').fetchone()
    if not row:
        return {
            'enabled': True, 'interval_minutes': DEFAULT_TASARI_RADAR_INTERVAL_MIN,
            'queries': DEFAULT_TASARI_RADAR_QUERIES, 'last_scanned': '', 'next_due': '',
            'last_error': '', 'signals_found': 0, 'routed_count': 0, 'updated': '',
        }
    d = dict(row)
    d['enabled'] = bool(d['enabled'])
    return d


def save_radar_settings(db, data):
    cur = get_radar_settings(db)
    enabled = 1 if data.get('enabled', cur['enabled']) else 0
    raw_min = data.get('interval_minutes', cur['interval_minutes'])
    try:
        iv = int(raw_min)
    except Exception:
        iv = DEFAULT_TASARI_RADAR_INTERVAL_MIN
    if iv not in ALLOWED_RADAR_INTERVAL_MINUTES:
        # Snap safely to closest allowed value (15, 20, 30, 60)
        iv = min(ALLOWED_RADAR_INTERVAL_MINUTES, key=lambda x: abs(x - iv))
    queries = studio.field(data, 'queries', 260, False) if 'queries' in data else cur['queries']
    if not queries:
        queries = DEFAULT_TASARI_RADAR_QUERIES
    now_iso = studio.stamp()
    next_due = cur.get('next_due') or ''
    if 'interval_minutes' in data and cur.get('last_scanned'):
        try:
            last_dt = datetime.fromisoformat(cur['last_scanned'].replace('Z', '+00:00'))
            next_due = (last_dt + timedelta(minutes=iv)).astimezone(timezone.utc).isoformat(timespec='microseconds')
        except Exception:
            next_due = ''
    db.execute(
        '''INSERT INTO tasari_radar_state
           (id,enabled,interval_minutes,queries,last_scanned,next_due,last_error,signals_found,routed_count,updated)
           VALUES(1,?,?,?, '', '', '', 0, 0, ?)
           ON CONFLICT(id) DO UPDATE SET
             enabled=excluded.enabled,
             interval_minutes=excluded.interval_minutes,
             queries=excluded.queries,
             next_due=?,
             updated=excluded.updated''',
        (enabled, iv, queries, now_iso, next_due),
    )
    return get_radar_settings(db)


def list_room_research(db):
    if not db.execute("SELECT 1 FROM sqlite_master WHERE name='character_room_research'").fetchone():
        return []
    rows = [dict(r) for r in db.execute('SELECT * FROM character_room_research ORDER BY room').fetchall()]
    for r in rows:
        r['enabled'] = bool(r['enabled'])
        r['interval_hours'] = int(r.get('interval_hours') or 3)
        r['search_url'] = open_web_search_url(r['queries']) if (r.get('queries') or '').strip() else ''
    return rows


def _normalize_interval_hours(value, default=3):
    try:
        hrs = int(value)
    except Exception:
        return default
    if hrs in ALLOWED_ROOM_INTERVAL_HOURS:
        return hrs
    return min(ALLOWED_ROOM_INTERVAL_HOURS, key=lambda x: abs(x - hrs))


def save_room_research(db, data):
    room = studio.field(data, 'room', 40)
    if room not in studio.ROOMS:
        raise ValueError('Geçerli bir oda seç.')
    existing = db.execute('SELECT * FROM character_room_research WHERE room=?', (room,)).fetchone()
    now_iso = studio.stamp()
    if existing:
        enabled = 1 if data.get('enabled', bool(existing['enabled'])) else 0
        queries = studio.field(data, 'queries', 240, False) if 'queries' in data else existing['queries']
        agent = studio.field(data, 'agent', 80, False) or existing['agent']
        domain = studio.field(data, 'domain', 40, False) or existing['domain']
        cur_hrs = int(existing['interval_hours'] or 3) if 'interval_hours' in existing.keys() else 3
        interval_hours = _normalize_interval_hours(data['interval_hours'], cur_hrs) if 'interval_hours' in data else cur_hrs
        next_due = existing['next_due']
        if 'interval_hours' in data and existing['last_scanned']:
            try:
                last_dt = datetime.fromisoformat(existing['last_scanned'].replace('Z', '+00:00'))
                next_due = (last_dt + timedelta(hours=interval_hours)).astimezone(timezone.utc).isoformat(timespec='microseconds')
            except Exception:
                next_due = ''
        if agent not in studio.ROOMS[room]:
            agent = studio.ROOMS[room][0]
        db.execute(
            '''UPDATE character_room_research
               SET agent=?,domain=?,queries=?,enabled=?,interval_hours=?,next_due=?,updated=?
               WHERE room=?''',
            (agent, domain, queries, enabled, interval_hours, next_due, now_iso, room),
        )
    else:
        agent = studio.field(data, 'agent', 80, False) or studio.ROOMS[room][0]
        if agent not in studio.ROOMS[room]:
            agent = studio.ROOMS[room][0]
        domain = studio.field(data, 'domain', 40, False) or 'genel_gundem'
        queries = studio.field(data, 'queries', 240, False) or room
        enabled = 1 if data.get('enabled', True) else 0
        interval_hours = _normalize_interval_hours(data.get('interval_hours', 3), 3)
        db.execute(
            "INSERT INTO character_room_research"
            "(room,agent,domain,queries,enabled,interval_hours,last_scanned,next_due,findings_count,lessons_count,last_error,updated) "
            "VALUES(?,?,?,?,?,?,'','',0,0,'',?)",
            (room, agent, domain, queries, enabled, interval_hours, now_iso),
        )
    row = dict(db.execute('SELECT * FROM character_room_research WHERE room=?', (room,)).fetchone())
    row['enabled'] = bool(row['enabled'])
    row['interval_hours'] = int(row.get('interval_hours') or 3)
    row['search_url'] = open_web_search_url(row['queries']) if row['queries'] else ''
    return row


def scan_room_open_research(database, *, rooms=None, room='', rooms_per_cycle=None, force=False, fetcher=None, now=None, stop=None):
    """0-USD, 0-token periodic & on-demand open-web domain research for studio rooms.
    Each active room runs on its OWN configurable 1 / 3 / 5 hour cadence (no artificial multi-day waiting).
    Supports scanning 1 room (`room=...`), multiple selected rooms (`rooms=[...]`), or all active rooms (`force=True`).
    """
    import studio_automation
    if stop is not None and stop.is_set():
        return {'rooms_scanned': 0, 'events': 0, 'rooms': [], 'errors': []}
    ref = now or datetime.now(timezone.utc)
    now_iso = ref.astimezone(timezone.utc).isoformat(timespec='microseconds')
    requested_rooms = []
    if rooms:
        for r in rooms:
            r_clean = str(r or '').strip()
            if r_clean in studio.ROOMS and r_clean not in requested_rooms:
                requested_rooms.append(r_clean)
    if room and room in studio.ROOMS and room not in requested_rooms:
        requested_rooms.append(room)

    with database() as db:
        if not db.execute("SELECT 1 FROM sqlite_master WHERE name='character_room_research'").fetchone():
            return {'rooms_scanned': 0, 'events': 0, 'rooms': [], 'errors': []}
        if requested_rooms:
            placeholders = ','.join('?' for _ in requested_rooms)
            sql = f'SELECT * FROM character_room_research WHERE room IN ({placeholders})'
            if not force:
                sql += ' AND enabled=1'
            targets = [dict(r) for r in db.execute(sql, requested_rooms).fetchall()]
        elif force:
            limit_n = max(1, min(10, int(rooms_per_cycle or 10)))
            targets = [dict(r) for r in db.execute(
                'SELECT * FROM character_room_research WHERE enabled=1 ORDER BY last_scanned ASC LIMIT ?',
                (limit_n,),
            ).fetchall()]
        else:
            limit_n = max(1, min(10, int(rooms_per_cycle or 3)))
            targets = [dict(r) for r in db.execute(
                "SELECT * FROM character_room_research WHERE enabled=1 AND (next_due='' OR next_due<=?) ORDER BY last_scanned ASC LIMIT ?",
                (now_iso, limit_n),
            ).fetchall()]

    fetch_fn = fetcher or studio_automation.fetch_feed
    scanned_rooms, events_total, errors = [], 0, []
    for prof in targets:
        if stop is not None and stop.is_set():
            break
        q = (prof.get('queries') or '').strip()
        if not q:
            continue
        iv_hours = _normalize_interval_hours(prof.get('interval_hours', 3), 3)
        next_due = (ref + timedelta(hours=iv_hours)).astimezone(timezone.utc).isoformat(timespec='microseconds')
        search_url = open_web_search_url(q)
        try:
            raw = fetch_fn(search_url)
            items = studio_automation.parse_feed(raw)
            err = ''
        except Exception as exc:
            items = []
            err = str(exc)[:300]
            errors.append({'room': prof['room'], 'error': err})
        with database() as db:
            db.execute('BEGIN IMMEDIATE')
            saved = []
            if not err and items:
                saved = studio_automation.ingest(
                    db,
                    {'id': 'room:' + prof['room'], 'kind': 'Oda Araştırması'},
                    items[:8],
                    work='',
                    room=prof['room'],
                    now=now_iso,
                )
            db.execute(
                '''UPDATE character_room_research
                   SET last_scanned=?, next_due=?, findings_count=findings_count+?, last_error=?, updated=?
                   WHERE room=?''',
                (now_iso, next_due, len(saved), err, now_iso, prof['room']),
            )
            if saved:
                # L11 (K8 d): günlükte odanın gerçekten kaydettiği haber yazar (elenmiş ilk sonuç değil).
                top = db.execute('SELECT title, url FROM source_events WHERE id=?', (saved[0],)).fetchone()
                top_title = (top['title'] if top else '') or prof['queries']
                top_url = (top['url'] if top else '') or ''
                record_radar_log(
                    db,
                    source_kind='room_periodic',
                    source_room=prof['room'],
                    headline=top_title,
                    url=top_url,
                    meczup_verdict='completed',
                    meczup_note=f"{_room_display_name(prof['room'])} ({iv_hours} saat periyot) kendi alanında {len(saved)} yeni bulgu topladı.",
                    target_rooms=[prof['room']],
                    findings_count=len(saved),
                    now_iso=now_iso,
                )
        scanned_rooms.append(prof['room'])
        events_total += len(saved)
    return {
        'rooms_scanned': len(scanned_rooms),
        'events': events_total,
        'rooms': scanned_rooms,
        'errors': errors,
    }


def deep_research_for_room(database, room, topic, *, source_url='', fetcher=None, free_model_call=None, now=None, stop=None):
    """Instant, topic-focused open-web deep dive executed by a specific room on demand (e.g. routed by Meczup
    from Tasarı Active Radar or triggered by a user chat instruction) WITHOUT waiting for its 1/3/5h periodic timer."""
    import re
    import studio_automation
    if stop is not None and stop.is_set():
        return {'room': room, 'findings': 0, 'lessons_created': 0, 'skills_proposed': 0, 'items': [], 'error': ''}
    if room not in studio.ROOMS:
        return {'room': room, 'findings': 0, 'lessons_created': 0, 'skills_proposed': 0, 'items': [], 'error': 'Geçersiz oda.'}
    ref = now or datetime.now(timezone.utc)
    now_iso = ref.astimezone(timezone.utc).isoformat(timespec='microseconds')
    with database() as db:
        prof = db.execute('SELECT * FROM character_room_research WHERE room=?', (room,)).fetchone()
        prof_d = dict(prof) if prof else {'room': room, 'agent': studio.ROOMS[room][0], 'domain': 'genel_gundem', 'queries': ''}
    # Build concise focused query: core words of the routed topic + 2 specialty anchor words of this room
    topic_clean = ' '.join(re.findall(r'[A-Za-zÇĞİÖŞÜçğıöşü0-9]+', str(topic or '')))[:110].strip()
    specialty_words = ' '.join(str(prof_d.get('queries') or '').split()[:2])
    focused_query = f"{topic_clean} {specialty_words}".strip()[:160] or prof_d.get('queries') or room
    fetch_fn = fetcher or studio_automation.fetch_feed
    items, err = [], ''
    try:
        raw = fetch_fn(open_web_search_url(focused_query))
        items = studio_automation.parse_feed(raw)
    except Exception as exc:
        err = str(exc)[:300]
    saved_count, lessons_created, skills_proposed = 0, 0, 0
    with database() as db:
        db.execute('BEGIN IMMEDIATE')
        # L11 (K8 b): Meczup'un radarda elediği haber derin araştırmada da kaydedilmez, ajana ders olmaz.
        items = [it for it in items if not studio_automation.is_rejected(db, it)]
        saved = []
        if not err and items:
            saved = studio_automation.ingest(
                db,
                {'id': 'room:' + room, 'kind': 'Oda Derin Araştırması'},
                items[:6],
                work='',
                room=room,
                now=now_iso,
            )
            saved_count = len(saved)
        # Odanın ajanı derin araştırma bulgularından hemen öğrenir — yalnız bulguda adı geçen esere (M5).
        if items:
            for it in items[:2]:
                if stop is not None and stop.is_set():
                    break
                target_work = related_work_for_finding(db, f"{topic_clean} {it.get('title') or ''} {it.get('body') or ''}")
                if not target_work:
                    continue
                sp = _specialize_agent_from_research(
                    db,
                    work_id=target_work['id'],
                    room=room,
                    agent=prof_d.get('agent') or studio.ROOMS[room][0],
                    domain=prof_d.get('domain') or 'genel_gundem',
                    headline=it.get('title') or topic_clean,
                    excerpt=it.get('body') or '',
                    url=it.get('url') or source_url,
                    free_model_call=free_model_call,
                )
                if sp.get('lesson_created'):
                    lessons_created += 1
                if sp.get('skill_proposed'):
                    skills_proposed += 1
        if db.execute("SELECT 1 FROM sqlite_master WHERE name='character_room_research'").fetchone():
            db.execute(
                'UPDATE character_room_research SET findings_count=findings_count+?, last_error=?, updated=? WHERE room=?',
                (saved_count, err, now_iso, room),
            )
    return {
        'room': room,
        'agent': prof_d.get('agent') or studio.ROOMS[room][0],
        'query': focused_query,
        'findings': saved_count,
        'lessons_created': lessons_created,
        'skills_proposed': skills_proposed,
        'items': items[:5],
        'error': err,
    }


# Yol haritası 7: alaka süzgeci puanlı. Model 0–10 "Meczup'un işiyle ilgili mi" puanı verir; eşiğin altı
# sahibe hiç gelmez. Puan yoksa ya da okunamazsa kart açılmaz (model gerçekten bakmamış sayılır).
RELEVANCE_MIN = 6
RELEVANCE_RULE = (
    "Önce 'alaka' alanına 0–10 tam sayı puan ver: bu gelişme Meczup Sanat'ın işiyle (şiir, müzik, görsel sanat, "
    "kurgu/sinema, Türk-İslam kültürü ve tasavvuf, sanat üretimi, sanatçının kendi eserleri ve izleyicisi) ne kadar "
    "ilgili? Ekonomi, siyaset, magazin, spor ya da yabancı pop haberi bu işe doğrudan dokunmuyorsa 0–3 ver; "
    "ilgiyi zorlama, süslü gerekçe uydurma. "
)


def _relevance(parsed):
    value = parsed.get('alaka')
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)) and 0 <= value <= 10:
        return value
    if isinstance(value, str) and value.strip().isdigit() and int(value.strip()) <= 10:
        return int(value.strip())
    return None


def _meczup_filter_radar_signal(db, headline, excerpt, *, free_model_call=None):
    """Meczup evaluates a fresh Tasarı radar signal, filters irrelevant noise, and picks 1..3 relevant rooms."""
    text_blob = f"{headline} {excerpt[:400]}".strip()
    routes = route_topic_to_specialists(text_blob, db=db, max_rooms=3)
    target_rooms = [r['room'] for r in routes if r['room'] in studio.ROOMS]
    if not target_rooms:
        target_rooms = ['analysis']
    low = text_blob.lower().replace('i\u0307', 'i')
    # Offline / heuristic noise filter: drop obvious clickbait/sports/celebrity gossip unrelated to studio domains
    noise_cues = ('maç skoru', 'süper lig', 'transfer haberi', 'burç yorumu', 'magazin skandal', 'çekiliş sonucu')
    if any(nc in low for nc in noise_cues):
        return {
            'keep': False,
            'rooms': [],
            'note': 'Meczup süzgeci: Atölye sanat/kültür/üretim odağıyla ilgisiz gürültü olduğu için elendi.',
        }
    room_labels = ', '.join(_room_display_name(r) for r in target_rooms)
    note = f"Tasarı radarı bulgusu Meczup süzgecinden geçti; detaylı inceleme için {room_labels} odalarına iletildi."
    if callable(free_model_call):
        work_list, principles = _studio_context_summary(db)
        valid_keys = ', '.join(studio.ROOMS.keys())
        prompt = (
            "Sen Meczup Atölye'nin baş koordinatörüsün. Tasarı Odası radarda aşağıdaki taze gelişmeyi yakaladı.\n"
            f"Mevcut eserler (örnek/bağlam): {work_list}." + (f" İlkeler: {principles}." if principles else '') + "\n"
            f"Başlık: {headline}\nÖzet: {excerpt[:350]}\n"
            f"Geçerli oda anahtarları: {valid_keys}\n"
            "Eğer bu gelişme sanat, kültür, üretim, fırsat, pazarlama veya finans açısından Meczup Atölye için değerliyse "
            "en uygun 1–3 odayı seç; alakasız gürültüyse keep=false döndür.\n" + RELEVANCE_RULE + "\n"
            'YALNIZCA geçerli JSON döndür: {"alaka":7,"keep":true,"rooms":["Müzisyen"],"note":"1 cümle Türkçe gerekçe"}'
        )
        try:
            raw = str(free_model_call(prompt) or '').strip()
            if raw.startswith('```'):
                raw = raw.strip('`')
                if raw.lower().startswith('json'):
                    raw = raw[4:].strip()
            s, e = raw.find('{'), raw.rfind('}')
            if s != -1 and e > s:
                parsed = json.loads(raw[s:e + 1])
                if isinstance(parsed, dict):
                    keep_val = bool(parsed.get('keep', True))
                    score = _relevance(parsed)
                    if score is not None and score < RELEVANCE_MIN:
                        keep_val = False
                    if not keep_val:
                        return {
                            'keep': False,
                            'rooms': [],
                            'note': studio.clip(str(parsed.get('note') or 'Meczup süzgeci: İlgisiz gündem elendi.').strip(), 320),
                        }
                    llm_rooms = [r for r in (parsed.get('rooms') or []) if r in studio.ROOMS]
                    if llm_rooms:
                        target_rooms = list(dict.fromkeys(llm_rooms))[:3]
                    if parsed.get('note'):
                        note = studio.clip(str(parsed['note']).strip(), 320)
        except Exception:
            pass
    return {'keep': True, 'rooms': target_rooms, 'note': note}


RADAR_BATCH_MAX = 8
# Yol haritası 25: bir radar turu (süzgeç + derin dalış) ve bir gündem sentezi turu en çok bu kadar model
# çağrısı yapar. Ölçüm: 20 taze kaynaklı ilk gündem turu kaynak başına 2 çağrıyla 40 çağrı yapıyordu.
# Tavan dolunca kalan adımlar yerel kurala düşer; okunamayan kaynak sonraki turda (10 dk sonra) okunur.
RADAR_CYCLE_MODEL_CAP = 12
AGENDA_CYCLE_MODEL_CAP = 12


class ModelCapReached(RuntimeError):
    pass


def _capped_calls(free_model_call, model_call_by_tier, cap):
    """Aynı tur içindeki ücretsiz ve katmanlı çağrıları tek sayaçta toplar; tavan dolunca çağrı gitmez."""
    used = {'calls': 0, 'capped': False}

    def take():
        if used['calls'] >= cap:
            used['capped'] = True
            raise ModelCapReached('Bu turun model çağrısı tavanı doldu; yerel kural kullanıldı.')
        used['calls'] += 1

    free = None
    if callable(free_model_call):
        def free(prompt):
            take()
            return free_model_call(prompt)
    tier = None
    if callable(model_call_by_tier):
        def tier(level, prompt):
            take()
            return model_call_by_tier(level, prompt)
    return free, tier, used


def _parse_json_object(raw):
    raw = str(raw or '').strip()
    if raw.startswith('```'):
        raw = raw.strip('`')
        if raw.lower().startswith('json'):
            raw = raw[4:].strip()
    s, e = raw.find('{'), raw.rfind('}')
    if s == -1 or e <= s:
        return None
    parsed = json.loads(raw[s:e + 1])
    return parsed if isinstance(parsed, dict) else None


def _meczup_filter_radar_batch(db, events, *, free_model_call=None):
    """Yol haritası 25: radar bulgularını tek model çağrısıyla toplu okur (eskiden her bulguya bir çağrı ve
    yalnız ilk ikisine bakılırdı). Her bulgu için {'keep','rooms','note','score'} döner; model cevap vermezse
    ya da bir bulguyu atlarsa o bulgu yerel kuralla değerlendirilir."""
    verdicts = [dict(_meczup_filter_radar_signal(db, ev['title'], ev['body']), score=None, reviewed=False)
                for ev in events]
    pending = [i for i, v in enumerate(verdicts) if v['keep']]
    if not callable(free_model_call) or not pending:
        return verdicts
    work_list, principles = _studio_context_summary(db)
    valid_keys = ', '.join(studio.ROOMS.keys())
    # Değişmeyen talimat başta, değişen bulgular sonda: Gemini aynı başlangıcı kendi önbelleğinden okur.
    lines = '\n'.join(
        f"{n}. Başlık: {studio.clip(events[i]['title'], 160)} | Özet: {studio.clip(events[i]['body'], 280)}"
        for n, i in enumerate(pending, 1))
    prompt = (
        "Sen Meczup Atölye'nin baş koordinatörüsün. Tasarı Odası radarda aşağıdaki taze gelişmeleri yakaladı. "
        "Her biri için ayrı karar ver: sanat, kültür, üretim, fırsat, pazarlama veya finans açısından Meczup Atölye "
        "için değerliyse en uygun 1–3 odayı seç; alakasız gürültüyse keep=false yaz.\n" + RELEVANCE_RULE + "\n"
        f"Geçerli oda anahtarları: {valid_keys}\n"
        f"Mevcut eserler (örnek/bağlam): {work_list}." + (f" İlkeler: {principles}." if principles else '') + "\n"
        'YALNIZCA geçerli JSON döndür: {"items":[{"no":1,"alaka":7,"keep":true,"rooms":["Müzisyen"],'
        '"note":"1 cümle Türkçe gerekçe"}]}\n'
        "Bulgular:\n" + lines
    )
    try:
        parsed = _parse_json_object(free_model_call(prompt))
    except Exception:
        return verdicts
    answers = (parsed or {}).get('items')
    if not isinstance(answers, list):
        return verdicts
    for item in answers:
        if not isinstance(item, dict):
            continue
        no = item.get('no')
        if type(no) is not int or not 1 <= no <= len(pending):
            continue
        i = pending[no - 1]
        score = _relevance(item)
        keep = bool(item.get('keep', True)) and not (score is not None and score < RELEVANCE_MIN)
        note = studio.clip(str(item.get('note') or '').strip(), 320)
        if not keep:
            verdicts[i] = {'keep': False, 'rooms': [], 'score': score, 'reviewed': True,
                           'note': note or 'Meczup süzgeci: İlgisiz gündem elendi.'}
            continue
        rooms = [r for r in (item.get('rooms') or []) if r in studio.ROOMS]
        verdicts[i] = {'keep': True, 'score': score, 'reviewed': True, 'rooms': list(dict.fromkeys(rooms))[:3] or verdicts[i]['rooms'],
                       'note': note or verdicts[i]['note']}
    return verdicts


def tasari_radar_cycle(
    database, *, force=False, fetcher=None, free_model_call=None,
    model_call_by_tier=None, now=None, root=None, max_signals=2, stop=None,
):
    """Tasarı Active Radar (default every 20 min, 0$ open web):
    1. Tasarı Odası (Araştırmacı) scans broad current developments.
    2. Passes fresh findings to Meczup.
    3. Meczup filters noise & routes worthwhile signals to 1..3 relevant rooms.
    4. Each routed room IMMEDIATELY runs focused deep research (`deep_research_for_room`) on that topic
       without waiting for its 1/3/5h periodic cycle, specializes its memory/skills, and feeds Meczup's approval pipeline!
    """
    import studio_automation
    if stop is not None and stop.is_set():
        return {'ran': False, 'reason': 'stopped', 'signals': 0, 'routed': 0, 'filtered': 0, 'deep_dives': []}
    synth_free, synth_tier = free_model_call, model_call_by_tier  # gündem sentezinin kendi tavanı var
    free_model_call, model_call_by_tier, usage = _capped_calls(free_model_call, model_call_by_tier,
                                                               RADAR_CYCLE_MODEL_CAP)
    ref = now or datetime.now(timezone.utc)
    now_iso = ref.astimezone(timezone.utc).isoformat(timespec='microseconds')
    with database() as db:
        cfg = get_radar_settings(db)
        if not cfg['enabled'] and not force:
            return {'ran': False, 'reason': 'disabled', 'signals': 0, 'routed': 0, 'filtered': 0, 'deep_dives': []}
        if not force and cfg.get('next_due') and cfg['next_due'] > now_iso:
            return {'ran': False, 'reason': 'not_due', 'signals': 0, 'routed': 0, 'filtered': 0, 'deep_dives': []}

    iv_min = int(cfg.get('interval_minutes') or DEFAULT_TASARI_RADAR_INTERVAL_MIN)
    next_due = (ref + timedelta(minutes=iv_min)).astimezone(timezone.utc).isoformat(timespec='microseconds')
    query = (cfg.get('queries') or DEFAULT_TASARI_RADAR_QUERIES).strip()
    fetch_fn = fetcher or studio_automation.fetch_feed
    items, err = [], ''
    if stop is not None and stop.is_set():
        return {'ran': False, 'reason': 'stopped', 'signals': 0, 'routed': 0, 'filtered': 0, 'deep_dives': []}
    try:
        raw = fetch_fn(open_web_search_url(query))
        items = studio_automation.parse_feed(raw)
    except Exception as exc:
        err = str(exc)[:300]

    # L11 (K8): haber önce Meczup'un süzgecinden geçer, sonra kaydedilir. Elenen kaydedilmez; yalnız "elendi"
    # izi kalır ki oda taramaları, derin araştırma ve gündem döngüsü onu yeniden kaydetmesin, yeniden okumasın.
    fresh_items = []
    with database() as db:
        db.execute('BEGIN IMMEDIATE')
        if not err and items:
            fresh_items = studio_automation.fresh(db, items[:8])
        db.execute(
            '''UPDATE tasari_radar_state
               SET last_scanned=?, next_due=?, last_error=?, signals_found=signals_found+?, updated=?
               WHERE id=1''',
            (now_iso, next_due, err, len(fresh_items), now_iso),
        )

    routed_count, filtered_count = 0, 0
    deep_dives = []
    batch = fresh_items[:RADAR_BATCH_MAX]
    verdicts = []
    if batch and not (stop is not None and stop.is_set()):
        with database() as db:
            verdicts = _meczup_filter_radar_batch(db, batch, free_model_call=free_model_call)
        # Model vardı ama bu haberi okuyamadıysa (kota, tavan, bozuk cevap) haber kaydedilmez, odaya gitmez;
        # bir sonraki radar turunda yeniden taze sayılır. Model hiç bağlı değilse eski yerel kural geçerli.
        if callable(free_model_call):
            for verdict in verdicts:
                if verdict['keep'] and not verdict.get('reviewed'):
                    verdict.update(keep=False, wait=True)
        with database() as db:
            db.execute('BEGIN IMMEDIATE')
            kept = [ev for ev, verdict in zip(batch, verdicts) if verdict['keep']]
            for ev, verdict in zip(batch, verdicts):
                if not verdict['keep'] and not verdict.get('wait'):
                    studio_automation.reject(db, ev, verdict['note'], now_iso)
            if kept:
                studio_automation.ingest(db, {'id': 'radar:Tasarı', 'kind': 'Tasarı Aktif Radarı'}, kept,
                                         work='', room='Tasarı', now=now_iso)
    # Toplu okumadan sonra en ilgili bulgular derin dalışa gider (puansızlar sonda); kalanlar gündem havuzunda.
    order = sorted(range(len(verdicts)), key=lambda i: (not verdicts[i]['keep'],
                                                         -(verdicts[i].get('score') or -1), i))
    routed_slots = max(1, int(max_signals or 2))
    for i in order:
        ev, verdict = batch[i], verdicts[i]
        if stop is not None and stop.is_set():
            break
        if verdict['keep'] and routed_count >= routed_slots:
            continue
        if verdict.get('wait'):
            continue
        if not verdict['keep']:
            filtered_count += 1
            with database() as db:
                record_radar_log(
                    db,
                    source_kind='tasari_radar',
                    source_room='Tasarı',
                    headline=ev['title'],
                    url=ev['url'],
                    meczup_verdict='filtered',
                    meczup_note=verdict['note'],
                    target_rooms=[],
                    findings_count=0,
                    lessons_count=0,
                    now_iso=now_iso,
                )
            continue
        routed_count += 1
        signal_findings, signal_lessons = 0, 0
        for target_room in verdict['rooms']:
            if stop is not None and stop.is_set():
                break
            dd = deep_research_for_room(
                database, target_room, ev['title'],
                source_url=ev['url'], fetcher=fetch_fn,
                free_model_call=free_model_call, now=ref, stop=stop,
            )
            deep_dives.append(dd)
            signal_findings += int(dd.get('findings') or 0)
            signal_lessons += int(dd.get('lessons_created') or 0)
        with database() as db:
            record_radar_log(
                db,
                source_kind='tasari_radar',
                source_room='Tasarı',
                headline=ev['title'],
                url=ev['url'],
                meczup_verdict='routed',
                meczup_note=verdict['note'],
                target_rooms=verdict['rooms'],
                findings_count=signal_findings,
                lessons_count=signal_lessons,
                now_iso=now_iso,
            )
            db.execute('UPDATE tasari_radar_state SET routed_count=routed_count+1, updated=? WHERE id=1', (now_iso,))

    synth = {}
    if routed_count > 0 and not (stop is not None and stop.is_set()):
        synth = agenda_research_cycle(
            database,
            model_call_by_tier=synth_tier,
            free_model_call=synth_free,
            now=ref,
            root=root,
        )
    return {
        'ran': True,
        'signals': len(fresh_items),
        'routed': routed_count,
        'filtered': filtered_count,
        'deep_dives': deep_dives,
        'error': err,
        'model_calls': usage['calls'] + int(synth.get('model_calls') or 0),
        'model_capped': usage['capped'] or bool(synth.get('model_capped')),
        **{k: v for k, v in synth.items() if k in ('posts_created', 'pitches_created', 'lessons_created', 'skills_proposed', 'opportunities_created')},
    }


_LIVE_RESEARCH_ROOMS = {'Tasarı', 'analysis', 'marketing', 'finance', 'mail'}
_LIVE_RESEARCH_CUES = (
    'güncel', 'guncel', 'trend', 'araştır', 'arastir', 'yarışma', 'yarisma',
    'festival', 'piyasa', 'haber', 'gündem', 'gundem', '2026', '2027', 'çağrı', 'cagri', 'ödül', 'odul',
)


def live_task_research_brief(db, room, agent, goal_text, stage_focus='', *, fetcher=None, now=None):
    """On-demand $0 live web grounding during real task execution in atelier_hierarchy.
    Triggers for research/strategy rooms or when goal asks for current/live info.
    Silently returns [] when offline or when external network is mocked/unavailable."""
    import re
    import studio_automation
    low = f"{goal_text} {stage_focus}".lower().replace('i\u0307', 'i')
    if room not in _LIVE_RESEARCH_ROOMS and not any(c in low for c in _LIVE_RESEARCH_CUES):
        return []
    words = re.findall(r'[A-Za-zÇĞİÖŞÜçğıöşü0-9]{3,}', str(goal_text or ''))
    stop = {'için', 'icin', 'olan', 'gibi', 'daha', 'kadar', 'üzerine', 'uzerine', 'hakkında', 'hakkinda', 'hazırla', 'hazirla', 'yaz', 'yap', 'lütfen', 'lutfen', 'eseri', 'eser'}
    keywords = [w for w in words if w.lower() not in stop][:7]
    if not keywords:
        return []
    q = ' '.join(keywords)[:140]
    fetch_fn = fetcher or studio_automation.fetch_feed
    try:
        raw = fetch_fn(open_web_search_url(q))
        items = studio_automation.parse_feed(raw)
    except Exception:
        return []
    brief = [
        {
            'baslik': str(it.get('title') or '')[:160],
            'ozet': str(it.get('body') or '')[:260],
            'kaynak_url': str(it.get('url') or '')[:300],
        }
        for it in (items or [])[:4]
        if it.get('title')
    ]
    if brief:
        now_iso = (now or datetime.now(timezone.utc)).astimezone(timezone.utc).isoformat(timespec='microseconds')
        try:
            record_radar_log(
                db,
                source_kind='task_live_research',
                source_room=room,
                headline=f"Görev anı canlı arama: {q}"[:240],
                url=brief[0]['kaynak_url'],
                meczup_verdict='completed',
                meczup_note=f"{_room_display_name(room)} ({agent}) görev sırasında {len(brief)} güncel kaynak çekti.",
                target_rooms=[room],
                findings_count=len(brief),
                now_iso=now_iso,
            )
        except Exception:
            pass
    return brief


_CHAT_ROOM_ALIASES = (
    ('Müzisyen', ('müzik atölyesi', 'müzik odası', 'muzik odasi', 'müzik', 'muzik', 'müzisyen', 'muzisyen', 'besteci', 'vokal')),
    ('Redaktör', ('yazı atölyesi', 'yazi atolyesi', 'yazı odası', 'yazi odasi', 'yazı', 'yazi', 'redaktör', 'redaktor', 'şair', 'sair', 'edebiyat')),
    ('Kurgu', ('görsel ve kurgu', 'gorsel ve kurgu', 'kurgu odası', 'kurgu', 'görsel yönetmen', 'gorsel yonetmen', 'görsel', 'sinema')),
    ('Tasarı', ('tasarı odası', 'tasari odasi', 'tasarı', 'tasari', 'araştırmacı', 'arastirmaci', 'proje yürütücüsü')),
    ('social', ('sosyal medya', 'sosyal', 'topluluk')),
    ('marketing', ('pazarlama', 'kampanya', 'büyüme', 'tanıtım')),
    ('analysis', ('analiz masası', 'analiz', 'fırsat takipçisi', 'performans analisti')),
    ('finance', ('finans', 'makro analist', 'piyasa')),
    ('mail', ('iş birlikleri', 'is birlikleri', 'iş birliği', 'is birligi', 'işbirlikleri', 'sponsorluk')),
    ('ledger', ('muhasebe', 'bütçe takipçisi', 'mali defter')),
)


def _extract_rooms_from_text(text):
    low = (text or '').lower().replace('i\u0307', 'i')
    found = []
    for room_key, aliases in _CHAT_ROOM_ALIASES:
        if any(_kw_match(low, a) for a in aliases):
            if room_key not in found:
                found.append(room_key)
    return found


def handle_research_chat_command(
    database, message, *, scope_room='', scope_agent='',
    fetcher=None, free_model_call=None, model_call_by_tier=None, root=None,
):
    """Natural-language research & radar controller for Meczup, Room, and Agent chats.
    Returns None for normal conversation so ordinary chat flows untouched.
    Handles:
      - Setting room periodic scan intervals (1 / 3 / 5 hours), incl. multi-clause sentences
      - Toggling room research or Tasarı Active Radar on/off
      - Changing Tasarı Active Radar interval (15 / 20 / 30 / 60 min)
      - Launching instant scan for 1 room, multiple rooms, all rooms, Tasarı radar, or a specific topic!
    """
    import re
    raw_msg = str(message or '').strip()
    if not raw_msg or len(raw_msg) > 600:
        return None
    low = raw_msg.lower().replace('i\u0307', 'i')

    # Must clearly relate to scanning/research/radar — never intercept generic chat ("merhaba", poems, etc.)
    research_noun_verb = any(
        w in low for w in (
            'tara', 'tarama', 'taramaya', 'tarasın', 'tarasin', 'tarasınlar', 'tarasinlar',
            'radar', 'radarı', 'radari', 'araştırmasını', 'arastirmasini',
            'araştırma yap', 'arastirma yap', 'araştırsın', 'arastirsin', 'araştırsınlar', 'arastirsinlar',
            'güncel gelişmeleri', 'guncel gelismeleri', 'kendi alanında', 'kendi alaninda',
        )
    )
    if not research_noun_verb:
        return None

    has_interval = bool(re.search(r'\b([1-9][0-9]?)\s*(saat|saatte|dk|dakika|dakikada)\b', low))
    has_toggle_off = any(w in low for w in ('kapat', 'durdur', 'duraklat', 'pasif yap', 'kapalı yap'))
    has_toggle_on = any(w in low for w in ('aç', 'ac', 'başlat', 'baslat', 'aktif yap', 'devam et')) and not has_toggle_off
    has_scan_now = any(
        w in low for w in (
            'şimdi', 'simdi', 'hemen', 'anlık', 'anlik', 'taramaya çık', 'taramaya cik',
            'tarasın', 'tarasin', 'tarasınlar', 'tarasinlar', 'tara', 'araştırma yap', 'arastirma yap',
            'araştırsın', 'arastirsin', 'araştırsınlar', 'arastirsinlar', 'çalıştır', 'calistir',
        )
    )
    if not (has_interval or has_toggle_off or has_toggle_on or has_scan_now):
        return None

    actions_done = []
    radar_mentioned = 'radar' in low

    # 1. Tasarı Active Radar interval or toggle
    if radar_mentioned and (has_interval or has_toggle_off or (has_toggle_on and not has_scan_now)):
        m_min = re.search(r'\b(\d{1,2})\s*(dk|dakika|dakikada)\b', low)
        patch_data = {}
        if m_min:
            patch_data['interval_minutes'] = int(m_min.group(1))
        if has_toggle_off:
            patch_data['enabled'] = False
        elif has_toggle_on and not m_min:
            patch_data['enabled'] = True
        if patch_data:
            with database() as db:
                saved = save_radar_settings(db, patch_data)
            state_txt = 'açık' if saved['enabled'] else 'kapalı'
            actions_done.append(f"Tasarı Aktif Radarı güncellendi ({state_txt} · {saved['interval_minutes']} dk).")

    # 2. Room interval / enable-disable (supports multi-clause like "Sosyal Medya 1 saatte bir, Müzik 3 saatte bir tarasın")
    if has_interval and not (radar_mentioned and re.search(r'\b\d{1,2}\s*(dk|dakika)\b', low) and not re.search(r'\b\d{1,2}\s*(saat|saatte)\b', low)):
        clauses = [c.strip() for c in re.split(r'[,;\n]+', raw_msg) if c.strip()]
        for cl in clauses:
            cl_low = cl.lower().replace('i\u0307', 'i')
            m_hr = re.search(r'\b([1-9])\s*(saat|saatte)\b', cl_low)
            if not m_hr:
                continue
            hrs = _normalize_interval_hours(int(m_hr.group(1)), 3)
            cl_rooms = _extract_rooms_from_text(cl)
            if not cl_rooms:
                if any(w in cl_low for w in ('tüm oda', 'tum oda', 'bütün oda', 'butun oda', 'hepsi')):
                    cl_rooms = list(studio.ROOMS.keys())
                elif scope_room in studio.ROOMS:
                    cl_rooms = [scope_room]
            if cl_rooms:
                with database() as db:
                    for rm in cl_rooms:
                        save_room_research(db, {'room': rm, 'interval_hours': hrs, 'enabled': True})
                names = ', '.join(_room_display_name(r) for r in cl_rooms)
                actions_done.append(f"{names} → {hrs} saatte bir periyodik taramaya ayarlandı.")

    if (has_toggle_off or (has_toggle_on and not has_scan_now and not has_interval)) and not radar_mentioned:
        target_rooms = _extract_rooms_from_text(raw_msg)
        if not target_rooms:
            if any(w in low for w in ('tüm oda', 'tum oda', 'bütün oda', 'butun oda', 'hepsi')):
                target_rooms = list(studio.ROOMS.keys())
            elif scope_room in studio.ROOMS:
                target_rooms = [scope_room]
        if target_rooms:
            enable_val = not has_toggle_off
            with database() as db:
                for rm in target_rooms:
                    save_room_research(db, {'room': rm, 'enabled': enable_val})
            names = ', '.join(_room_display_name(r) for r in target_rooms)
            actions_done.append(f"{names} alan taraması {'açıldı' if enable_val else 'kapatıldı'}.")

    # 3. Instant scan (Tasarı radar, topic deep dive, specific 1..N rooms, or all rooms)
    should_scan_now = has_scan_now and not (has_toggle_off or (has_interval and not any(w in low for w in ('şimdi', 'simdi', 'hemen', 'anlık', 'anlik'))))
    if should_scan_now:
        # Check for explicit topic after colon or quotes ("Şu konuyu ilgili odalar şimdi araştırsın: ...")
        topic_match = re.search(r'[:«"]([^»"\n]{4,180})', raw_msg)
        explicit_topic = topic_match.group(1).strip(' "\'».,') if topic_match else ''

        if radar_mentioned and not explicit_topic:
            res = tasari_radar_cycle(
                database, force=True, fetcher=fetcher,
                free_model_call=free_model_call, model_call_by_tier=model_call_by_tier, root=root,
            )
            actions_done.append(
                f"Tasarı Aktif Radarı şimdi çalıştırıldı: {res.get('signals', 0)} yeni sinyal, "
                f"{res.get('routed', 0)} konu Meczup üzerinden odalara iletildi, "
                f"{len(res.get('deep_dives') or [])} derin oda araştırması tamamlandı."
            )
        elif explicit_topic:
            target_rooms = _extract_rooms_from_text(raw_msg.split(':')[0] if ':' in raw_msg else raw_msg)
            if not target_rooms:
                if scope_room in studio.ROOMS:
                    target_rooms = [scope_room]
                else:
                    with database() as db:
                        target_rooms = [r['room'] for r in route_topic_to_specialists(explicit_topic, db=db, max_rooms=3)]
            total_f, total_l = 0, 0
            for rm in target_rooms:
                dd = deep_research_for_room(
                    database, rm, explicit_topic, fetcher=fetcher, free_model_call=free_model_call,
                )
                total_f += int(dd.get('findings') or 0)
                total_l += int(dd.get('lessons_created') or 0)
            synth = agenda_research_cycle(
                database, model_call_by_tier=model_call_by_tier, free_model_call=free_model_call, root=root,
            )
            with database() as db:
                record_radar_log(
                    db,
                    source_kind='chat_command',
                    source_room=scope_room or 'Meczup',
                    headline=explicit_topic,
                    meczup_verdict='routed',
                    meczup_note=f"Sohbet komutuyla {', '.join(_room_display_name(r) for r in target_rooms)} anında derin araştırmaya çıktı.",
                    target_rooms=target_rooms,
                    findings_count=total_f,
                    lessons_count=total_l + int(synth.get('lessons_created') or 0),
                )
            names = ', '.join(_room_display_name(r) for r in target_rooms)
            actions_done.append(
                f"{names} “{explicit_topic}” konusunda şimdi detaylı araştırmaya çıktı: "
                f"{total_f} bulgu, {total_l + int(synth.get('lessons_created') or 0)} uzmanlık dersi, "
                f"{synth.get('posts_created', 0)} yayın paketi ve {synth.get('pitches_created', 0)} çalışma önerisi hazırlandı."
            )
        else:
            all_rooms_asked = any(w in low for w in ('tüm oda', 'tum oda', 'bütün oda', 'butun oda', 'hepsi'))
            mentioned_rooms = _extract_rooms_from_text(raw_msg)
            if all_rooms_asked:
                scan_targets = None
            elif mentioned_rooms:
                scan_targets = mentioned_rooms
            elif scope_room in studio.ROOMS:
                scan_targets = [scope_room]
            else:
                scan_targets = None
            scan_res = scan_room_open_research(
                database, rooms=scan_targets, force=True, fetcher=fetcher,
            )
            synth = agenda_research_cycle(
                database, model_call_by_tier=model_call_by_tier, free_model_call=free_model_call, root=root,
            )
            scanned_names = ', '.join(_room_display_name(r) for r in (scan_res.get('rooms') or [])) or 'Aktif odalar'
            with database() as db:
                record_radar_log(
                    db,
                    source_kind='chat_command',
                    source_room=scope_room or 'Meczup',
                    headline=raw_msg[:180],
                    meczup_verdict='completed',
                    meczup_note=f"Sohbet komutuyla {scanned_names} anlık taramaya çıktı.",
                    target_rooms=scan_res.get('rooms') or [],
                    findings_count=int(scan_res.get('events') or 0),
                    lessons_count=int(synth.get('lessons_created') or 0),
                )
            actions_done.append(
                f"{scanned_names} şimdi alan taramasına çıktı: {scan_res.get('events', 0)} yeni bulgu, "
                f"{synth.get('lessons_created', 0)} uzmanlık dersi, {synth.get('posts_created', 0)} yayın paketi, "
                f"{synth.get('pitches_created', 0)} fikir önerisi (onay gerekenler Bugün ve Telefon kutuna eklendi)."
            )

    if not actions_done:
        return None
    who = f"{_room_display_name(scope_room)}" + (f" ({scope_agent})" if scope_agent else '') if scope_room else 'Meczup'
    return f"Tamam ({who}): " + ' '.join(actions_done)



def _studio_context_summary(db):
    """Read current active works and optional personal principles dynamically (never hardcodes any work title)."""
    works = [dict(r) for r in db.execute('SELECT title, kind FROM works ORDER BY created DESC LIMIT 10').fetchall()]
    work_list = ', '.join(f"{w['title']} ({w['kind']})" for w in works) if works else 'Genel Meczup Sanat üretimleri'
    principles = ''
    if db.execute("SELECT 1 FROM sqlite_master WHERE name='guide_profile'").fetchone():
        gp = db.execute('SELECT principles, aims FROM guide_profile ORDER BY version DESC LIMIT 1').fetchone()
        if gp:
            principles = ' · '.join(p for p in (gp['aims'], gp['principles']) if p)[:280]
    return work_list, principles


def _ensure_room_agent_for_learning(db, work_id, room, agent):
    """Pick a valid (room, agent) on the target work so learning_loop.record() never fails scope checks."""
    valid_room = room if room in studio.ROOMS else 'Tasarı'
    valid_agent = agent if agent in studio.ROOMS[valid_room] else studio.ROOMS[valid_room][0]
    wrow = db.execute('SELECT rooms FROM works WHERE id=?', (work_id,)).fetchone()
    if wrow:
        try:
            rooms = json.loads(wrow['rooms'] or '[]')
        except Exception:
            rooms = []
        if valid_room not in rooms:
            rooms.append(valid_room)
            db.execute('UPDATE works SET rooms=? WHERE id=?', (json.dumps(rooms, ensure_ascii=False), work_id))
    return valid_room, valid_agent


def _specialize_agent_from_research(
    db, *, work_id, room, agent, domain, headline, excerpt, url, free_model_call=None
):
    """Gerçek bir açık araştırma bulgusunu ajanın alan hafızasına çevirir (`work_lessons` + `memory`); aynı oda/ajan
    için modelin çıkardığı 2+ not birikince sahibin onayını bekleyen beceri gelişim adayı açar.

    M5 (sahip, 5 Aralık 2026) — model yokken çöp üretme:
    * Başlık ve özet HTML'den arınır (Google News `<a href=…>`).
    * Yalnız ilgili esere bağlanır: çağıran `related_work_for_finding` ile bulur; eser yoksa hiçbir şey yazılmaz.
    * Ders yalnız modelin çıkardığı not varsa yazılır; model yoksa ya da boş dönerse haber başlığı "uzmanlık"
      sayılmaz (yalnız Esin Atlası'na kaynak olarak düşer). Beceri adayı yalnız modelin yazdığı notlardan.
    """
    import hashlib
    import learning_loop
    import studio_automation

    empty = {'lesson_created': False, 'skill_proposed': False}
    headline = studio_automation.plain_text(headline)
    excerpt = studio_automation.plain_text(excerpt)
    if not work_id or not headline or not url:
        return {**empty, 'reason': 'ilgili eser yok' if not work_id else 'kaynak eksik'}
    if not db.execute("SELECT 1 FROM sqlite_master WHERE name='work_lessons'").fetchone():
        return empty

    valid_room, valid_agent = _ensure_room_agent_for_learning(db, work_id, room, agent)
    digest = hashlib.sha256((url + '|' + headline).encode('utf-8')).hexdigest()[:12]
    subject = f'arastirma:{domain}:{digest}'[:80]
    already = db.execute(
        "SELECT id FROM work_lessons WHERE work=? AND subject=? AND kind='research_insight'",
        (work_id, subject),
    ).fetchone()
    if already:
        return empty

    ai_note = ''
    if callable(free_model_call):
        prompt = (
            f"Sen Meczup Atölye'nin {valid_agent} uzmanısın ({_room_display_name(valid_room)}). "
            "Aşağıdaki gerçek kaynaktan kendi uzmanlığını geliştirecek 1-2 cümlelik somut, tekrar kullanılabilir yöntem/gözlem çıkar "
            "(hiçbir olgu uydurma, yalnız kaynakta olanı özetle). Yalnız Türkçe yaz.\n"
            f"Başlık: {headline}\nÖzet: {excerpt[:500]}\nKaynak: {url}"
        )
        try:
            ai_note = studio_automation.plain_text(free_model_call(prompt) or '')[:600]
        except Exception:
            ai_note = ''

    # ES-02 + S14: ilgili esere kaynak → taslak esin (modelden bağımsız; yalnız kaynağın kendisi).
    import inspiration_atlas
    inspiration_atlas.link_radar_finding(db, work_id, url=url, title=headline, excerpt=excerpt,
                                         room=_room_display_name(valid_room), note=ai_note)
    if not ai_note:
        return {**empty, 'reason': 'model yok'}

    lesson = learning_loop.record(
        db,
        work=work_id,
        room=valid_room,
        agent=valid_agent,
        subject=subject,
        kind='research_insight',
        note=ai_note,
        evidence=f'{url} · {headline[:180]}',
    )
    if db.execute("SELECT 1 FROM sqlite_master WHERE name='character_room_research'").fetchone():
        db.execute(
            'UPDATE character_room_research SET lessons_count=lessons_count+1, updated=? WHERE room=?',
            (studio.stamp(), valid_room),
        )

    skill_proposed = False
    try:
        recent_lessons = [r for r in db.execute(
            """SELECT id, note FROM work_lessons
               WHERE work=? AND room=? AND agent=? AND kind='research_insight'
               ORDER BY created DESC LIMIT 8""",
            (work_id, valid_room, valid_agent),
        ).fetchall() if not junk_research_note(r['note'])][:4]
        has_pending = db.execute(
            """SELECT 1 FROM skill_growth_candidates
               WHERE work=? AND room=? AND agent=? AND state='pending'""",
            (work_id, valid_room, valid_agent),
        ).fetchone()
        if len(recent_lessons) >= 2 and not has_pending:
            label = domain_label(domain)
            summary_bullets = '\n'.join(f"- {r['note'][:220]}" for r in recent_lessons[:3])
            learning_loop.extract_skill_candidate(db, {
                'work': work_id,
                'room': valid_room,
                'agent': valid_agent,
                'lesson': lesson['id'],
                'skill_id': f'ozel-arastirma-{digest[:8]}',
                'skill_name': f'{valid_agent} · güncel {label} bilgisi',
                'description': f'{valid_agent} son alan araştırmalarından modelin çıkardığı yöntem notları.',
                'improvement': (
                    f'Güncel {label} araştırmalarından öğrenilen ilkeler:\n{summary_bullets}\n'
                    'Yeni çalışmalarda bu yaklaşımları kaynağını belirterek uygula.'
                ),
                'rationale': f'{valid_agent} son {len(recent_lessons)} alan araştırmasından tekrar kullanılabilir not biriktirdi.',
            })
            skill_proposed = True
    except Exception:
        pass
    return {'lesson_created': True, 'skill_proposed': skill_proposed, 'lesson_id': lesson['id']}


def _run_meczup_creative_pipeline(
    db, *, headline, excerpt, url, route_info, platform, free_model_call=None, model_call_by_tier=None
):
    """Run the authentic multi-room Atölye workflow for an agenda/open-research signal:
    1. Uzman Oda (discovering specialist, $0 free/local or Flash-Lite): extracts authentic domain core.
    2. Meczup Süzgeci: checks alignment with current dynamic works & artistic line, filters noise,
       and decides Tasarı + Kurgu + Sosyal Medya handoff.
    3. Tasarı Atölyesi (+ Görsel ve Kurgu for visual/video platforms): shapes framing/angle & visual direction.
    4. Sosyal Medya Atölyesi: produces final platform-ready copy for ONE single owner approval card.
    """
    work_list, principles = _studio_context_summary(db)
    room_label = {
        'Müzisyen': 'Müzik Atölyesi',
        'Redaktör': 'Yazı Atölyesi',
        'Kurgu': 'Görsel ve Kurgu',
        'Tasarı': 'Tasarı Odası',
        'social': 'Sosyal Medya',
        'marketing': 'Pazarlama',
        'analysis': 'Analiz Masası',
        'finance': 'Finans',
        'mail': 'İş Birlikleri',
        'ledger': 'Muhasebe',
    }.get(route_info['room'], route_info['room'])
    agent = route_info['agent']
    domain = route_info['domain']

    # Step 1: Uzman Oda domain core (free/local model first, else cheap Flash-Lite, else grounded local)
    specialist_core = f"{headline}" + (f" — {excerpt[:220]}" if excerpt else '')
    research_call = free_model_call or (
        (lambda p: model_call_by_tier('cheap', p)) if callable(model_call_by_tier) else None
    )
    if callable(research_call):
        try:
            sp = str(research_call(
                f"Sen Meczup Atölye'nin {room_label} ({agent}) uzmanısın. "
                "Bu gerçek kaynaktan kendi uzmanlık gözünle 2 cümlelik net bir içerik özü çıkar (uydurma yok).\n"
                f"Başlık: {headline}\nÖzet: {excerpt[:500]}\nKaynak: {url}"
            ) or '').strip()
            if sp:
                specialist_core = sp[:480]
        except Exception:
            pass

    # Step 2 + 3 + 4 in ONE lean combined synthesis call (saving 3x tokens!) when a model is connected
    meczup_note = f"{room_label} bulgusu Meczup Sanat çizgisiyle uyumlu; Tasarı ve Sosyal Medya hattına aktarıldı."
    tasari_frame = f"Tasarı çerçevesi: Konuyu sade ve düşündüren bir anlatı açısıyla sun; ilgili eser/seri bağlantısını zorlamadan kur."
    kurgu_angle = (
        f"Kurgu görsel yönü: {platform} için 9:16 kömür-amber dikey sahne/kart hazırla."
        if platform in VIDEO_PLATFORMS
        else "Kurgu görsel notu: Metin odaklı sade paylaşım; gerekirse kapak alıntısı eklenebilir."
    )
    social_copy = (
        f"{headline}\n\n"
        f"{(excerpt[:180] + ' — ') if excerpt else ''}"
        f"{room_label} ({agent}) bakışıyla bugünün notu. Senin gözünden bu gelişme ne anlatıyor?"
    )[:900]
    keep = True
    relevance = None
    reviewed = False  # M5: Meczup süzgeci gerçekten (modelle) çalıştı mı

    synth_call = (
        (lambda p: model_call_by_tier('standard', p))
        if callable(model_call_by_tier)
        else free_model_call
    )
    if callable(synth_call):
        prompt = (
            "Sen Meczup Atölye çok odalı yayın hattısın (Meczup Süzgeci → Tasarı & Kurgu → Sosyal Medya). "
            "Mevcut eserler/bağlam (sadece örnek ve mevcut durum, zorunlu değil): "
            f"{work_list}." + (f" İlkeler: {principles}." if principles else '') + "\n"
            f"Uzman Oda ({room_label} · {agent}) özü: {specialist_core}\n"
            f"Kaynak başlık: {headline}\nKaynak URL: {url}\nHedef platform: {platform}\n"
            "Hiçbir olgu uydurma. Türkçe, doğal, samimi bir sanatçı dili kullan.\n" + RELEVANCE_RULE +
            f"Puan eşiği {RELEVANCE_MIN}; altındaysa keep=false döndür.\n"
            "YALNIZCA geçerli JSON döndür: "
            '{"alaka":7,"keep":true,"meczup_note":"Meczup neden seçti (1 cümle)","tasari_frame":"Tasarı yayın çerçevesi (1 cümle)",'
            '"kurgu_angle":"Görsel/Kurgu anlatım fikri (1 cümle)","social_copy":"Hedef platforma hazır son paylaşım metni"}'
        )
        try:
            raw = str(synth_call(prompt) or '').strip()
            if raw.startswith('```'):
                raw = raw.strip('`')
                if raw.lower().startswith('json'):
                    raw = raw[4:].strip()
            s, e = raw.find('{'), raw.rfind('}')
            if s != -1 and e > s:
                parsed = json.loads(raw[s:e + 1])
                if isinstance(parsed, dict):
                    reviewed = True
                    relevance = _relevance(parsed)
                    keep = parsed.get('keep', True) is not False and relevance is not None and relevance >= RELEVANCE_MIN
                    if parsed.get('meczup_note'):
                        meczup_note = studio.clip(str(parsed['meczup_note']).strip(), 320)
                    if parsed.get('tasari_frame'):
                        tasari_frame = studio.clip(str(parsed['tasari_frame']).strip(), 320)
                    if parsed.get('kurgu_angle'):
                        kurgu_angle = studio.clip(str(parsed['kurgu_angle']).strip(), 320)
                    if parsed.get('social_copy'):
                        social_copy = str(parsed['social_copy']).strip()[:1800]
        except Exception:
            pass

    trace = [
        {'step': 1, 'room': room_label, 'agent': agent, 'role': 'Alan Araştırması ve İçerik Özü', 'note': studio.clip(specialist_core, 240)},
        {'step': 2, 'room': 'Meczup', 'agent': 'Meczup', 'role': 'Süzgeç ve Odalar Arası Yönlendirme', 'note': meczup_note},
        {'step': 3, 'room': 'Tasarı ve Kurgu', 'agent': 'Proje Yürütücüsü + Görsel Yönetmen', 'role': 'Yayına Hazırlık ve Görsel Çerçeve', 'note': studio.clip(f'{tasari_frame} · {kurgu_angle}', 360)},
        {'step': 4, 'room': 'Sosyal Medya', 'agent': 'Sosyal Medya Koordinatörü', 'role': f'{platform} Platform Uyarlaması', 'note': f'{platform} formatı, dil ve tek onay paketi hazırlandı.'},
    ]
    return {
        'keep': keep,
        'relevance': relevance,
        'reviewed': reviewed,
        'attempted': callable(synth_call),  # M6: model çağrısı denendi mi (okuma beklemesi için)
        'specialist_core': specialist_core,
        'meczup_note': meczup_note,
        'tasari_frame': tasari_frame,
        'kurgu_angle': kurgu_angle,
        'social_copy': social_copy,
        'pipeline_trace': trace,
        'domain': domain,
    }


def agenda_research_cycle(
    database,
    *,
    model_call_by_tier=None,
    free_model_call=None,
    now=None,
    root=None,
    max_posts_per_day=2,
    max_pitches_per_day=2,
):
    """Autonomous multi-room open research, agent specialization, Meczup filter & publishing cycle:
    1. Reads fresh unprocessed findings from ALL 10 rooms' open-web scans (`feed='room:*'`),
       optional RSS feeds (`feed='agenda:*'`), and `feed_watch`.
    2. Routes each finding to its discovering/specialist room & agent (or accepted custom specialist).
    3. Grows agent expertise (`work_lessons` + `memory`) and proposes Meczup-filtered `skill_growth_candidates`
       after 2+ research insights (using free/local model or Flash-Lite first — never Pro!).
    4. Runs the full Meczup creative/publishing pipeline (`Uzman Oda → Meczup Süzgeci → Tasarı & Kurgu → Sosyal Medya`)
       into ONE clean owner approval card (`character_posts` with `pipeline_trace`) -> Bugün & Phone.
    5. Generates Tasarı & Kurgu enriched independent study/project proposals (`trend_project_pitches`) -> Bugün & Phone.
    6. Auto-captures competition/festival/grant calls (`firsat_yarisma`) into `opportunities`.
    """
    import hashlib
    ref = now or datetime.now(timezone.utc)
    today_prefix = ref.date().isoformat()
    result = {
        'posts_created': 0,
        'pitches_created': 0,
        'opportunities_created': 0,
        'lessons_created': 0,
        'skills_proposed': 0,
        'posts': [],
        'pitches': [],
    }

    free_model_call, model_call_by_tier, usage = _capped_calls(free_model_call, model_call_by_tier,
                                                               AGENDA_CYCLE_MODEL_CAP)
    result['model_calls'] = 0
    result['model_capped'] = False

    def _pick_call(tier):
        if callable(model_call_by_tier):
            return lambda prompt: model_call_by_tier(tier, prompt)
        return None

    research_model_call = free_model_call or _pick_call('cheap')
    import studio_automation

    with database() as db:
        candidates = []
        if db.execute("SELECT 1 FROM sqlite_master WHERE name='source_events'").fetchone():
            for row in db.execute(
                'SELECT id, feed, title, url, body, published, updated FROM source_events ORDER BY updated DESC LIMIT 30'
            ).fetchall():
                if row['title'] and row['url'] and not studio_automation.is_rejected(db, dict(row)):
                    feed_name = str(row['feed'] or '')
                    candidates.append({
                        'event_key': 'ev:' + row['id'],
                        'feed': feed_name,
                        'origin_room': feed_name.split(':', 1)[1] if feed_name.startswith('room:') else '',
                        # M5: eski kayıtlarda RSS özeti ham HTML olabilir.
                        'title': studio_automation.plain_text(row['title']),
                        'body': studio_automation.plain_text(row['body']),
                        'url': str(row['url']).strip(),
                        'published': str(row['published'] or row['updated'] or today_prefix)[:10],
                    })
        if db.execute("SELECT 1 FROM sqlite_master WHERE name='feed_watch'").fetchone():
            fw = db.execute("SELECT enabled, items FROM feed_watch WHERE name='fed'").fetchone()
            if fw and fw['enabled']:
                try:
                    for item in json.loads(fw['items'] or '[]')[:5]:
                        if item.get('title') and item.get('url'):
                            candidates.append({
                                'event_key': 'fed:' + hashlib.sha256(str(item['url']).encode()).hexdigest()[:16],
                                'feed': 'fed',
                                'origin_room': 'finance',
                                'title': str(item['title']).strip(),
                                'body': f"Fed para politikası duyurusu ({item.get('date', '')}).",
                                'url': str(item['url']).strip(),
                                'published': today_prefix,
                            })
                except Exception:
                    pass

        if not candidates:
            return result

        connected_plats = [
            r['platform'] for r in db.execute('SELECT DISTINCT platform FROM social_accounts WHERE connected=1').fetchall()
        ] if db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='social_accounts'").fetchone() else []
        preferred_order = ('X', 'Instagram', 'YouTube', 'TikTok')
        default_plat = next((p for p in preferred_order if p in connected_plats), 'X')

        posts_today = db.execute(
            "SELECT COUNT(*) FROM character_posts WHERE source_kind='gundem_otomatik' AND created LIKE ?",
            (today_prefix + '%',),
        ).fetchone()[0]
        has_pitches_table = bool(db.execute("SELECT 1 FROM sqlite_master WHERE name='trend_project_pitches'").fetchone())
        pitches_today = (
            db.execute(
                "SELECT COUNT(*) FROM trend_project_pitches WHERE signal_key LIKE 'agenda:%' AND created LIKE ?",
                (today_prefix + '%',),
            ).fetchone()[0]
            if has_pitches_table else 0
        )
        has_opps_table = bool(db.execute("SELECT 1 FROM sqlite_master WHERE name='opportunities'").fetchone())
        lessons_this_cycle = 0

        for ev in candidates:
            if posts_today >= max_posts_per_day and pitches_today >= max_pitches_per_day and lessons_this_cycle >= 4:
                break
            text_blob = f"{ev['title']} {ev['body'][:600]}"
            route_info = route_topic_to_specialist(text_blob, db=db)
            # If this item came from a specific room's open-web research and keyword routing was generic, honor the discovering room!
            origin_room = ev.get('origin_room') or ''
            if origin_room in studio.ROOMS and route_info['domain'] == 'genel_gundem':
                r_prof = db.execute(
                    'SELECT agent, domain FROM character_room_research WHERE room=?', (origin_room,)
                ).fetchone()
                route_info = {
                    **route_info,
                    'room': origin_room,
                    'agent': (r_prof['agent'] if r_prof else studio.ROOMS[origin_room][0]),
                    'domain': (r_prof['domain'] if r_prof else 'genel_gundem'),
                    'dedicated': True,
                    'used_core_triad': False,
                }

            # M5: bulgu yalnız adı geçen esere bağlanır; tür/oda eşleşmesi ilgi sayılmaz.
            target_work = related_work_for_finding(db, text_blob)

            # 0) Agent Specialization: record research insight into work_lessons + memory (and auto-propose skill growth at 2+ insights)
            if target_work and lessons_this_cycle < 4:
                spec_res = _specialize_agent_from_research(
                    db,
                    work_id=target_work['id'],
                    room=route_info['room'],
                    agent=route_info['agent'],
                    domain=route_info['domain'],
                    headline=ev['title'],
                    excerpt=ev['body'],
                    url=ev['url'],
                    free_model_call=research_model_call,
                )
                if spec_res.get('lesson_created'):
                    lessons_this_cycle += 1
                    result['lessons_created'] += 1
                if spec_res.get('skill_proposed'):
                    result['skills_proposed'] += 1

            # Run Meczup filter + multi-room creative/publishing pipeline once per fresh candidate if needed
            post_marker = f"agenda_event:{ev['event_key']}"
            need_post = (
                posts_today < max_posts_per_day
                and not db.execute('SELECT 1 FROM character_posts WHERE source_evidence LIKE ?', (post_marker + '%',)).fetchone()
            )
            sig_key = 'agenda:' + hashlib.sha256((ev['event_key'] + '|' + ev['url']).encode()).hexdigest()[:24]
            # M24 (sahip, 6 Aralık: seçenek b): bağımsız öneri yalnız adı geçen esere bağlanır; yoksa eserden
            # bağımsız açılır, onaylanınca kendi araştırma eseri olur. Model yoksa hiç açılmaz (`reviewed`).
            pitch_work_id = target_work['id'] if target_work else ''
            need_pitch = (
                has_pitches_table
                and pitches_today < max_pitches_per_day
                and not db.execute(
                    'SELECT 1 FROM trend_project_pitches WHERE signal_key=?', (sig_key,),
                ).fetchone()
            )
            pipe = None
            # M6: Meczup her kaynağı bir kez okur. Süzgecin elediği kaynak önceden her turda (dakikada bir)
            # yeniden modele gidiyordu; modele ulaşılamadıysa en erken 10 dakika sonra yeniden denenir.
            source_event = ev['event_key'][3:] if ev['event_key'].startswith('ev:') else ''
            if source_event and not studio_automation.needs_read(db, source_event, ref.isoformat()):
                need_post = need_pitch = False
            if need_post or need_pitch:
                pipe = _run_meczup_creative_pipeline(
                    db,
                    headline=ev['title'],
                    excerpt=ev['body'],
                    url=ev['url'],
                    route_info=route_info,
                    platform=default_plat,
                    free_model_call=research_model_call,
                    model_call_by_tier=model_call_by_tier,
                )
                if source_event and pipe.get('attempted'):  # hiç model çağrılamadıysa deneme sayılmaz
                    studio_automation.record_read(db, source_event, pipe.get('reviewed'), pipe.get('keep'),
                                                  pipe.get('meczup_note', ''), ref.isoformat())

            # A) Multi-room publishing post (`Uzman Oda → Meczup → Tasarı & Kurgu → Sosyal Medya`) -> Bugün & Phone approvals
            # M5: Meczup süzgeci (model) çalışmadıysa paylaşım taslağı da bağımsız öneri de açılmaz — haber
            # başlığı kalıp metinle sahibe "Meczup süzgecinden geçti" diye gelmez.
            if need_post and pipe and pipe['keep'] and pipe.get('reviewed'):
                det_sens, _ = autonomy_policy.detect_sensitivity(text_blob)
                topic_for_post = f"{ev['title']} ({studio.clip(ev['body'], 160)})" if ev['body'] else ev['title']
                res = generate_post(db, {
                    'topic': topic_for_post[:390],
                    'title': studio.clip(ev['title'], 108),
                    'body': pipe['social_copy'],
                    'platform': default_plat,
                    'source_kind': 'gundem_otomatik',
                    'sensitivity': det_sens,
                    'work': target_work['id'] if target_work else '',
                    'source_evidence': f"{post_marker} · {ev['url']}"[:495],
                    'pipeline_trace': pipe['pipeline_trace'],
                }, model_call=None, root=root)
                if res.get('posts'):
                    posts_today += 1
                    result['posts_created'] += len(res['posts'])
                    result['posts'].extend(res['posts'])

            # B) Independent specialist + Tasarı & Kurgu creative/study proposal -> trend_project_pitches -> Bugün & Phone
            if need_pitch and pipe and pipe['keep'] and pipe.get('reviewed'):
                pitch = _compose_research_pitch(
                    ev['title'], ev['body'], ev['url'], route_info,
                    model_call=research_model_call,
                )
                # L4 (Ö22): model okumadıysa şablon "uzman yorumu"yla kart açılmaz.
                if pitch.get('from_model'):
                    enriched_commentary = (
                        f"{pitch['commentary']}\n"
                        f"Meczup süzgeci: {pipe['meczup_note']}\n"
                        f"Tasarı & Kurgu fikri: {pipe['tasari_frame']} {pipe['kurgu_angle']}"
                    )[:1500]
                    pid = studio.identifier()
                    now_iso = studio.stamp()
                    valid_room = route_info['room'] if route_info['room'] in studio.ROOMS else 'analysis'
                    db.execute(
                        'INSERT INTO trend_project_pitches VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',
                        (
                            pid, pitch_work_id, valid_room, route_info['agent'], sig_key,
                            pitch['title'], route_info['domain'],
                            json.dumps([ev['url']], ensure_ascii=False),
                            pitch['source_says'], enriched_commentary,
                            json.dumps([
                                f"{route_info['agent']} uzmanlığında gerçek açık araştırmaya dayanır.",
                                'Meczup süzgecinden geçip Tasarı & Kurgu çerçevesiyle hazırlandı.',
                            ], ensure_ascii=False),
                            json.dumps([
                                'Dış yayın veya harcama olmadan yalnız iç araştırma/taslak üretir.',
                            ], ensure_ascii=False),
                            0, pitch['option_a'], pitch['option_b'], 'A',
                            'pending', '', '', now_iso, '',
                        ),
                    )
                    pitches_today += 1
                    result['pitches_created'] += 1
                    result['pitches'].append(dict(db.execute('SELECT * FROM trend_project_pitches WHERE id=?', (pid,)).fetchone()))

            # C) Auto-capture competitions / festivals / grants into Opportunities (zero manual copy-paste!)
            # L11 (Ö23): yalnız Meczup'un okuyup "işine yarar" dediği haber fırsat olur (anahtar kelime yetmez).
            meczup_kept = bool(pipe and pipe.get('reviewed') and pipe['keep'])
            if not meczup_kept and source_event:
                read_row = db.execute('SELECT reviewed, keep FROM source_event_reads WHERE event=?',
                                      (source_event,)).fetchone()
                meczup_kept = bool(read_row and read_row['reviewed'] and read_row['keep'])
            if (has_opps_table and meczup_kept and route_info['domain'] == 'firsat_yarisma'
                    and ev['url'].startswith('https://')):
                if not db.execute('SELECT 1 FROM opportunities WHERE url=?', (ev['url'],)).fetchone():
                    try:
                        import opportunities as opp_mod
                        w_opt = target_work  # M5: yalnız adı geçen eser; yoksa eserden bağımsız fırsat
                        try:
                            source_date = datetime.fromisoformat(str(ev["published"])[:10]).date().isoformat()
                        except ValueError:
                            source_date = today_prefix
                        body = ev['body'] if ev['body'] and ev['body'].strip() != ev['title'].strip() else ''
                        db.execute('SAVEPOINT opp_capture')
                        opp_mod.change(db, {
                            'action': 'save',
                            'title': ev['title'][:155],
                            'url': ev['url'][:1950],
                            'checked': today_prefix,
                            'source_date': source_date,
                            'due': '',
                            'note': body[:1400],
                            'work': w_opt['id'] if w_opt else '',
                            'room': route_info['room'] if route_info['room'] in studio.ROOMS else 'analysis',
                            'reason': (pipe or {}).get('meczup_note') or 'Meczup gündemde yarışma/çağrı/ödül sinyali yakaladı.',
                            'proposed': 'Şartname, son tarih ve AI/telif koşullarını inceleyip uygun eser için başvuru brifi aç.',
                            'signal_scope': 'Otomatik açık web / gündem taraması · ikincil kaynak teyidi gerekir.',
                            'priority': 'incelemeye_deger',
                            'eligibility_unknowns': 'Son başvuru tarihi, katılım ücreti, AI ve telif şartları orijinal kaynaktan teyit edilmeli.',
                        })
                        db.execute('RELEASE opp_capture')
                        result['opportunities_created'] += 1
                    except Exception as exc:
                        # Yarım kayıt kalmaz; neden hata kaydına düşer (yutulmaz).
                        db.execute('ROLLBACK TO opp_capture')
                        db.execute('RELEASE opp_capture')
                        try:
                            import error_log
                            error_log.record_exception(db, exc, origin='server', location='gündem · fırsat yakalama')
                        except Exception:
                            pass
    result['model_calls'], result['model_capped'] = usage['calls'], usage['capped']
    return result


def overview(db):
    posts = [dict(r) for r in db.execute('SELECT * FROM character_posts ORDER BY created DESC LIMIT 60')]
    for p in posts:
        p['poll_options'] = json.loads(p['poll_options'] or '[]')
        try:
            p['pipeline_trace'] = json.loads(p.get('pipeline_trace') or '[]')
        except Exception:
            p['pipeline_trace'] = []
    cadence = [dict(r) for r in db.execute('SELECT * FROM character_cadence ORDER BY platform')]
    for c in cadence:
        c['formats'] = json.loads(c['formats'] or '[]')
        c['enabled'] = bool(c['enabled'])
    suggestions = [dict(r) for r in db.execute(
        "SELECT * FROM specialist_suggestions WHERE state='proposed' ORDER BY count DESC LIMIT 10"
    )]
    special_days = [dict(r) for r in db.execute(
        'SELECT * FROM character_special_days WHERE enabled=1 ORDER BY month_day'
    )]
    pending_pitches = []
    if db.execute("SELECT 1 FROM sqlite_master WHERE name='trend_project_pitches'").fetchone():
        import source_research
        pending_pitches = source_research.list_all_pending_pitches(db, limit=25)
    return {
        'posts': posts,
        'pending_count': sum(1 for p in posts if p['state'] == 'pending_approval'),
        'cadence': cadence,
        'special_days': special_days,
        'upcoming_days': upcoming_special_days(db, days_ahead=30),
        'specialist_suggestions': suggestions,
        'agenda_feeds': list_agenda_feeds(db),
        'room_research': list_room_research(db),
        'radar_settings': get_radar_settings(db),
        'radar_log': list_radar_log(db, limit=25),
        'pending_pitches': pending_pitches,
    }
