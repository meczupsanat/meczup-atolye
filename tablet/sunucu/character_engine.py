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

# All 10 rooms' default open-web research topics (100% generic across any current or future Meczup works)
ROOM_RESEARCH_PROFILES = (
    ('Müzisyen', 'Müzisyen', 'muzik', 'bağımsız müzik akustik beste vokal prodüksiyon'),
    ('Redaktör', 'Şair', 'edebiyat', 'çağdaş şiir edebiyat kitap anlatı sanat'),
    ('Kurgu', 'Görsel Yönetmen', 'gorsel_sinema', 'bağımsız sinema görsel anlatım kısa film kurgu'),
    ('Tasarı', 'Proje Yürütücüsü', 'yapay_zeka_teknoloji', 'yaratıcı sanat projeleri yeni medya yapay zeka'),
    ('social', 'Sosyal Medya Koordinatörü', 'pazarlama_pr', 'youtube shorts instagram reels içerik formatları'),
    ('marketing', 'Kampanya Stratejisti', 'pazarlama_pr', 'bağımsız sanatçı kitle büyümesi kültür sanat tanıtım'),
    ('analysis', 'Fırsat Takipçisi', 'firsat_yarisma', 'kültür sanat yarışma festival açık çağrı ödül'),
    ('finance', 'Makro Analist', 'ekonomi_kripto', 'ekonomi merkez bankası enflasyon piyasa kültür ekonomisi'),
    ('mail', 'İş Birliği Sorumlusu', 'pazarlama_pr', 'kültür sanat sponsorluk iş birliği telif hakları'),
    ('ledger', 'Bütçe Takipçisi', 'ekonomi_kripto', 'bağımsız sanatçı üretim bütçesi telif gelir modeli'),
)

DEFAULT_CADENCE = (
    ('YouTube', 1, 3, ['uzun_video', 'shorts', 'topluluk']),
    ('X', 4, 28, ['kisa_fikir', 'tartisma', 'anket', 'uzun_yazi']),
    ('Instagram', 3, 21, ['reels', 'alinti_karti', 'hikaye']),
    ('TikTok', 2, 14, ['dikey_kesit', 'siir_notu']),
)

# Domain specialist routing table (domain_key, keywords, room, agent, dedicated)
DOMAIN_ROUTES = (
    ('muzik', ('müzik', 'muzik', 'şarkı', 'sarki', 'güfte', 'gufte', 'vokal', 'gitar', 'piyano', 'beste', 'suno', 'aranjman', 'albüm', 'enstrüman'), 'Müzisyen', 'Müzisyen', True),
    ('edebiyat', ('şiir', 'siir', 'edebiyat', 'kitap', 'roman', 'yazar', 'şair', 'dize', 'mısra', 'sözlük', 'okuma'), 'Redaktör', 'Şair', True),
    ('ekonomi_kripto', ('ekonomi', 'kripto', 'bitcoin', 'btc', 'eth', 'borsa', 'faiz', 'enflasyon', 'tcmb', 'fed', 'dolar', 'altın', 'piyasa', 'hisse'), 'finance', 'Makro Analist', True),
    ('gorsel_sinema', ('sinema', 'film', 'görsel', 'resim', 'yağlı boya', 'animasyon', 'kamera', 'kurgu', 'sahne', 'estetik'), 'Kurgu', 'Görsel Yönetmen', True),
    ('pazarlama_pr', ('pazarlama', 'reklam', 'pr', 'kampanya', 'marka', 'büyüme', 'kitle', 'sponsor'), 'marketing', 'Kampanya Stratejisti', True),
    ('firsat_yarisma', ('yarışma', 'festival', 'çağrı', 'ödül', 'burs', 'fon'), 'analysis', 'Fırsat Takipçisi', True),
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
        last_scanned TEXT NOT NULL DEFAULT '',
        next_due TEXT NOT NULL DEFAULT '',
        findings_count INTEGER NOT NULL DEFAULT 0,
        lessons_count INTEGER NOT NULL DEFAULT 0,
        last_error TEXT NOT NULL DEFAULT '',
        updated TEXT NOT NULL
      );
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
    for r_room, r_agent, r_dom, r_queries in ROOM_RESEARCH_PROFILES:
        db.execute(
            "INSERT OR IGNORE INTO character_room_research VALUES(?,?,?,?,1,'','',0,0,'',?)",
            (r_room, r_agent, r_dom, r_queries, now_iso),
        )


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
        '  <line x1="110" y1="1685" x2="970" y2="1685" stroke="#e2a452" stroke-opacity="0.3" stroke-width="2"/>\n'
        '  <text x="110" y="1748" fill="#9fb0c7" font-family="DejaVu Sans, sans-serif" font-size="28">Meczup Atölye · Kurgu 9:16 Dikey Kart</text>\n'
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
        font_bold = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
        font_reg = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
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
        draw.line((110, 1685, 970, 1685), fill=(120, 96, 62), width=2)
        draw.text((110, 1720), 'Meczup Atölye · Kurgu 9:16 Reels', fill=(159, 176, 199), font=f_foot)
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
        )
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
                 work, media_asset_id, media_kind, pipeline_trace
               ) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)''',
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
            ),
        )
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

    if decision == 'approve':
        final_body = edited_body or row_d['body']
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
        if not revised:
            revised = f"{row_d['body']}\n\n[Düzeltme notu uygulandı: {note}]"[:3800]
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
        return dict(db.execute('SELECT * FROM character_posts WHERE id=?', (pid,)).fetchone())

    if decision == 'reject':
        db.execute("UPDATE character_posts SET state='rejected',revision_note=?,updated=? WHERE id=?",
                   (note, now_iso, pid))
        return dict(db.execute('SELECT * FROM character_posts WHERE id=?', (pid,)).fetchone())

    raise ValueError('Geçerli karar seç (approve, revise, reject).')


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
                work_row = db.execute('SELECT id, title, kind FROM works ORDER BY created DESC LIMIT 1').fetchone()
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
    return [
        {**dict(r), 'enabled': bool(r['enabled'])}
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


def scan_agenda_feeds(database, *, force=False, fetcher=None, now=None, limit=3):
    """0-token background RSS/Atom scanner for Meczup's living agenda feeds.
    Writes fresh items into `source_events` (feed='agenda:<id>') without disturbing manual `source_feeds`.
    """
    import studio_automation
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
        try:
            raw = fetch_fn(feed['url'])
            items = studio_automation.parse_feed(raw)
            err = ''
        except Exception as exc:
            items = []
            err = str(exc)[:300]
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


def _pick_work_for_domain(db, room):
    works = [dict(r) for r in db.execute('SELECT id, title, kind, rooms FROM works ORDER BY created DESC LIMIT 20').fetchall()]
    if not works:
        return None
    kind_pref = {
        'Müzisyen': ('Şarkı', 'Video'),
        'Redaktör': ('Kitap', 'Araştırma'),
        'Kurgu': ('Video', 'Şarkı'),
        'finance': ('Araştırma', 'Diğer'),
        'analysis': ('Araştırma', 'Diğer'),
    }.get(room, ())
    for w in works:
        try:
            rooms = json.loads(w['rooms'] or '[]')
        except Exception:
            rooms = []
        if w['kind'] in kind_pref and (not rooms or room in rooms):
            return w
    for w in works:
        try:
            rooms = json.loads(w['rooms'] or '[]')
        except Exception:
            rooms = []
        if room in rooms:
            return w
    return works[0]


def _compose_research_pitch(headline, excerpt, url, route_info, *, model_call=None):
    """Build an honest independent study/project pitch strictly separating facts from specialist proposal."""
    import hashlib
    agent = route_info['agent']
    domain = route_info['domain']
    default_title_tail, default_opt_a = _DOMAIN_STUDY_HINTS.get(
        domain,
        ('Bağımsız gündem araştırması ve içerik çalışması', 'Kaynakları inceleyip dar kapsamlı bir araştırma ve deneme taslağı başlat.'),
    )
    source_says = f"{headline}" + (f" — {excerpt[:500]}" if excerpt else '')
    if url:
        source_says += f" (Kaynak: {url})"
    title = f"Bağımsız öneri ({agent}): {headline[:82]}"
    commentary = f"{agent} kendi ilgi alanında bu gündemi yakaladı: {default_title_tail}. Onaylarsan doğrudan {route_info['room']} odasında araştırma ve taslak çalışması başlatılır."
    opt_a = default_opt_a
    opt_b = 'Şimdilik arşivde beklet; benzer ikinci bir gündem sinyali gelince yeniden değerlendir.'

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
                if isinstance(parsed, dict):
                    if parsed.get('title'):
                        title = f"Bağımsız öneri ({agent}): {str(parsed['title']).strip()[:82]}"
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
    }


def open_web_search_url(query):
    """0-USD, 0-API-key live HTTPS open-web news search feed URL for any room topic."""
    from urllib.parse import quote_plus
    q = ' '.join(str(query or '').strip().split())[:180]
    if not q:
        raise ValueError('Arama konusu boş olamaz.')
    return f'https://news.google.com/rss/search?q={quote_plus(q)}&hl=tr&gl=TR&ceid=TR:tr'


def list_room_research(db):
    if not db.execute("SELECT 1 FROM sqlite_master WHERE name='character_room_research'").fetchone():
        return []
    rows = [dict(r) for r in db.execute('SELECT * FROM character_room_research ORDER BY room').fetchall()]
    for r in rows:
        r['enabled'] = bool(r['enabled'])
        r['search_url'] = open_web_search_url(r['queries']) if (r.get('queries') or '').strip() else ''
    return rows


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
        if agent not in studio.ROOMS[room]:
            agent = studio.ROOMS[room][0]
        db.execute(
            'UPDATE character_room_research SET agent=?,domain=?,queries=?,enabled=?,updated=? WHERE room=?',
            (agent, domain, queries, enabled, now_iso, room),
        )
    else:
        agent = studio.field(data, 'agent', 80, False) or studio.ROOMS[room][0]
        if agent not in studio.ROOMS[room]:
            agent = studio.ROOMS[room][0]
        domain = studio.field(data, 'domain', 40, False) or 'genel_gundem'
        queries = studio.field(data, 'queries', 240, False) or room
        enabled = 1 if data.get('enabled', True) else 0
        db.execute(
            "INSERT INTO character_room_research VALUES(?,?,?,?,?,'','',0,0,'',?)",
            (room, agent, domain, queries, enabled, now_iso),
        )
    row = dict(db.execute('SELECT * FROM character_room_research WHERE room=?', (room,)).fetchone())
    row['enabled'] = bool(row['enabled'])
    row['search_url'] = open_web_search_url(row['queries']) if row['queries'] else ''
    return row


def scan_room_open_research(database, *, rooms_per_cycle=2, force=False, room='', fetcher=None, now=None):
    """0-USD, 0-token open-web domain research rotation across all 10 studio rooms.
    Each room queries open web search feeds for its own specialty keywords on a quota-friendly
    schedule (default 2 rooms per cycle, 12h cooldown per room) and ingests fresh findings into
    `source_events` with `feed='room:<room>'` so agents can specialize and Meczup can filter/route.
    """
    import studio_automation
    ref = now or datetime.now(timezone.utc)
    now_iso = ref.astimezone(timezone.utc).isoformat(timespec='microseconds')
    next_due = (ref + timedelta(hours=12)).astimezone(timezone.utc).isoformat(timespec='microseconds')
    with database() as db:
        if not db.execute("SELECT 1 FROM sqlite_master WHERE name='character_room_research'").fetchone():
            return {'rooms_scanned': 0, 'events': 0, 'rooms': [], 'errors': []}
        if room:
            targets = [dict(r) for r in db.execute(
                'SELECT * FROM character_room_research WHERE room=? AND enabled=1', (room,)
            ).fetchall()]
        elif force:
            targets = [dict(r) for r in db.execute(
                'SELECT * FROM character_room_research WHERE enabled=1 ORDER BY last_scanned ASC LIMIT ?',
                (max(1, min(10, int(rooms_per_cycle or 3))),),
            ).fetchall()]
        else:
            targets = [dict(r) for r in db.execute(
                "SELECT * FROM character_room_research WHERE enabled=1 AND (next_due='' OR next_due<=?) ORDER BY last_scanned ASC LIMIT ?",
                (now_iso, max(1, min(10, int(rooms_per_cycle or 2)))),
            ).fetchall()]

    fetch_fn = fetcher or studio_automation.fetch_feed
    scanned_rooms, events_total, errors = [], 0, []
    for prof in targets:
        q = (prof.get('queries') or '').strip()
        if not q:
            continue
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
        scanned_rooms.append(prof['room'])
        events_total += len(saved)
    return {
        'rooms_scanned': len(scanned_rooms),
        'events': events_total,
        'rooms': scanned_rooms,
        'errors': errors,
    }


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
    """Turn a real open-web/agenda finding into agent domain memory (`work_lessons` + `memory`)
    and automatically propose a Meczup-filtered `skill_growth_candidates` refinement once 2+ fresh
    research insights accumulate for that room/agent (strictly awaiting owner approval!).
    """
    import hashlib
    import learning_loop

    if not work_id or not headline or not url:
        return {'lesson_created': False, 'skill_proposed': False}
    if not db.execute("SELECT 1 FROM sqlite_master WHERE name='work_lessons'").fetchone():
        return {'lesson_created': False, 'skill_proposed': False}

    valid_room, valid_agent = _ensure_room_agent_for_learning(db, work_id, room, agent)
    digest = hashlib.sha256((url + '|' + headline).encode('utf-8')).hexdigest()[:12]
    subject = f'arastirma:{domain}:{digest}'[:80]
    already = db.execute(
        "SELECT id FROM work_lessons WHERE work=? AND subject=? AND kind='research_insight'",
        (work_id, subject),
    ).fetchone()
    if already:
        return {'lesson_created': False, 'skill_proposed': False}

    insight_note = f"{valid_agent} açık araştırmasında güncel gelişme kaydetti: {headline[:180]}" + (
        f" — {excerpt[:220]}" if excerpt else ''
    )
    if callable(free_model_call):
        prompt = (
            f"Sen Meczup Atölye'nin {valid_agent} uzmanısın ({valid_room} odası). "
            "Aşağıdaki gerçek kaynaktan kendi uzmanlığını geliştirecek 1-2 cümlelik somut, tekrar kullanılabilir yöntem/gözlem çıkar "
            "(hiçbir olgu uydurma, yalnız kaynakta olanı özetle).\n"
            f"Başlık: {headline}\nÖzet: {excerpt[:500]}\nKaynak: {url}"
        )
        try:
            ai_note = str(free_model_call(prompt) or '').strip()
            if ai_note:
                insight_note = ai_note[:600]
        except Exception:
            pass

    lesson = learning_loop.record(
        db,
        work=work_id,
        room=valid_room,
        agent=valid_agent,
        subject=subject,
        kind='research_insight',
        note=insight_note,
        evidence=f'{url} · {headline[:180]}',
    )
    if db.execute("SELECT 1 FROM sqlite_master WHERE name='character_room_research'").fetchone():
        db.execute(
            'UPDATE character_room_research SET lessons_count=lessons_count+1, updated=? WHERE room=?',
            (studio.stamp(), valid_room),
        )

    skill_proposed = False
    try:
        recent_lessons = db.execute(
            """SELECT id, note FROM work_lessons
               WHERE work=? AND room=? AND agent=? AND kind='research_insight'
               ORDER BY created DESC LIMIT 4""",
            (work_id, valid_room, valid_agent),
        ).fetchall()
        has_pending = db.execute(
            """SELECT 1 FROM skill_growth_candidates
               WHERE work=? AND room=? AND agent=? AND state='pending'""",
            (work_id, valid_room, valid_agent),
        ).fetchone()
        if len(recent_lessons) >= 2 and not has_pending:
            summary_bullets = '\n'.join(f"- {r['note'][:220]}" for r in recent_lessons[:3])
            learning_loop.extract_skill_candidate(db, {
                'work': work_id,
                'room': valid_room,
                'agent': valid_agent,
                'lesson': lesson['id'],
                'skill_id': f'ozel-arastirma-{digest[:8]}',
                'skill_name': f'{valid_agent} · Güncel Alan Uzmanlığı ({domain})',
                'description': f'{valid_agent} alan araştırmasından çıkarılan ve Meczup süzgecinden geçen uzmanlık kuralı.',
                'improvement': (
                    f'Güncel {domain} araştırmalarından öğrenilen ilkeler:\n{summary_bullets}\n'
                    'Yeni çalışmalarda bu güncel yaklaşımları kaynak göstererek uygula.'
                ),
                'rationale': f'Meczup süzgeci: {valid_agent} son {len(recent_lessons)} alan araştırmasından tekrar kullanılabilir uzmanlık notu biriktirdi.',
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
            "Hiçbir olgu uydurma. Türkçe, doğal, samimi bir sanatçı dili kullan.\n"
            "YALNIZCA geçerli JSON döndür: "
            '{"keep":true,"meczup_note":"Meczup neden seçti (1 cümle)","tasari_frame":"Tasarı yayın çerçevesi (1 cümle)",'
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
                    keep = parsed.get('keep', True) is not False
                    if parsed.get('meczup_note'):
                        meczup_note = str(parsed['meczup_note']).strip()[:320]
                    if parsed.get('tasari_frame'):
                        tasari_frame = str(parsed['tasari_frame']).strip()[:320]
                    if parsed.get('kurgu_angle'):
                        kurgu_angle = str(parsed['kurgu_angle']).strip()[:320]
                    if parsed.get('social_copy'):
                        social_copy = str(parsed['social_copy']).strip()[:1800]
        except Exception:
            pass

    trace = [
        {'step': 1, 'room': room_label, 'agent': agent, 'role': 'Alan Araştırması ve İçerik Özü', 'note': specialist_core[:240]},
        {'step': 2, 'room': 'Meczup', 'agent': 'Meczup', 'role': 'Süzgeç ve Odalar Arası Yönlendirme', 'note': meczup_note},
        {'step': 3, 'room': 'Tasarı ve Kurgu', 'agent': 'Proje Yürütücüsü + Görsel Yönetmen', 'role': 'Yayına Hazırlık ve Görsel Çerçeve', 'note': f'{tasari_frame} · {kurgu_angle}'[:360]},
        {'step': 4, 'room': 'Sosyal Medya', 'agent': 'Sosyal Medya Koordinatörü', 'role': f'{platform} Platform Uyarlaması', 'note': f'{platform} formatı, dil ve tek onay paketi hazırlandı.'},
    ]
    return {
        'keep': keep,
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

    def _pick_call(tier):
        if callable(model_call_by_tier):
            return lambda prompt: model_call_by_tier(tier, prompt)
        return None

    research_model_call = free_model_call or _pick_call('cheap')

    with database() as db:
        candidates = []
        if db.execute("SELECT 1 FROM sqlite_master WHERE name='source_events'").fetchone():
            for row in db.execute(
                'SELECT id, feed, title, url, body, published, updated FROM source_events ORDER BY updated DESC LIMIT 30'
            ).fetchall():
                if row['title'] and row['url']:
                    feed_name = str(row['feed'] or '')
                    candidates.append({
                        'event_key': 'ev:' + row['id'],
                        'feed': feed_name,
                        'origin_room': feed_name.split(':', 1)[1] if feed_name.startswith('room:') else '',
                        'title': str(row['title']).strip(),
                        'body': str(row['body'] or '').strip(),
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

            target_work = _pick_work_for_domain(db, route_info['room'])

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
            need_pitch = (
                has_pitches_table
                and bool(target_work)
                and pitches_today < max_pitches_per_day
                and not db.execute(
                    'SELECT 1 FROM trend_project_pitches WHERE work=? AND signal_key=?',
                    (target_work['id'], sig_key),
                ).fetchone()
            )
            pipe = None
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

            # A) Multi-room publishing post (`Uzman Oda → Meczup → Tasarı & Kurgu → Sosyal Medya`) -> Bugün & Phone approvals
            if need_post and pipe and pipe['keep']:
                det_sens, _ = autonomy_policy.detect_sensitivity(text_blob)
                topic_for_post = f"{ev['title']} ({ev['body'][:160]})" if ev['body'] else ev['title']
                res = generate_post(db, {
                    'topic': topic_for_post[:390],
                    'title': ev['title'][:108],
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
            if need_pitch and pipe and pipe['keep']:
                pitch = _compose_research_pitch(
                    ev['title'], ev['body'], ev['url'], route_info,
                    model_call=research_model_call,
                )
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
                        pid, target_work['id'], valid_room, route_info['agent'], sig_key,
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
            if has_opps_table and route_info['domain'] == 'firsat_yarisma' and ev['url'].startswith('https://'):
                if not db.execute('SELECT 1 FROM opportunities WHERE url=?', (ev['url'],)).fetchone():
                    try:
                        import opportunities as opp_mod
                        w_opt = _pick_work_for_domain(db, 'analysis')
                        opp_mod.change(db, {
                            'action': 'save',
                            'title': ev['title'][:155],
                            'url': ev['url'][:1950],
                            'checked': today_prefix,
                            'source_date': ev['published'] if len(ev['published']) == 10 else today_prefix,
                            'due': '',
                            'note': (ev['body'][:1400] or ev['title']) + ' [Otomatik açık araştırmadan yakalandı.]',
                            'work': w_opt['id'] if w_opt else '',
                            'room': 'analysis',
                            'reason': 'Fırsat Takipçisi açık gündem araştırmasında yarışma/çağrı/ödül sinyali yakaladı.',
                            'proposed': 'Şartname, son tarih ve AI/telif koşullarını inceleyip uygun eser için başvuru brifi aç.',
                            'signal_scope': 'Otomatik açık web / gündem taraması · ikincil kaynak teyidi gerekir.',
                            'priority': 'incelemeye_deger',
                            'eligibility_unknowns': 'Son başvuru tarihi, katılım ücreti, AI ve telif şartları orijinal kaynaktan teyit edilmeli.',
                        })
                        result['opportunities_created'] += 1
                    except Exception:
                        pass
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
        'pending_pitches': pending_pitches,
    }
