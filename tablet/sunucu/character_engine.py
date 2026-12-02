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

# Built-in recurring Turkey national, cultural, remembrance, and international days (MM-DD)
SPECIAL_DAYS = (
    ('01-01', 'Yeni Yıl', 'kültür', 'normal', ('X', 'Instagram')),
    ('02-06', '6 Şubat Deprem Anması (İnsan ve Memleket)', 'afet', 'sensitive', ('YouTube', 'X', 'Instagram')),
    ('03-18', '18 Mart Çanakkale Zaferi ve Şehitleri Anma', 'tarih', 'normal', ('X', 'Instagram')),
    ('03-21', '21 Mart Dünya Şiir Günü', 'edebiyat', 'normal', ('YouTube', 'X', 'Instagram', 'TikTok')),
    ('04-23', '23 Nisan Ulusal Egemenlik ve Çocuk Bayramı', 'resmî gün', 'normal', ('X', 'Instagram')),
    ('05-19', '19 Mayıs Atatürk’ü Anma, Gençlik ve Spor Bayramı', 'resmî gün', 'normal', ('X', 'Instagram')),
    ('06-21', '21 Haziran Dünya Müzik Günü', 'müzik', 'normal', ('YouTube', 'X', 'Instagram', 'TikTok')),
    ('08-30', '30 Ağustos Zafer Bayramı', 'resmî gün', 'normal', ('X', 'Instagram')),
    ('10-29', '29 Ekim Cumhuriyet Bayramı', 'resmî gün', 'normal', ('YouTube', 'X', 'Instagram')),
    ('11-10', '10 Kasım Atatürk’ü Anma Günü', 'anma', 'normal', ('X', 'Instagram')),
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
        media_kind TEXT NOT NULL DEFAULT ''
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
    ''')
    cols = {row[1] for row in db.execute('PRAGMA table_info(character_posts)').fetchall()}
    if 'work' not in cols:
        db.execute("ALTER TABLE character_posts ADD COLUMN work TEXT NOT NULL DEFAULT ''")
    if 'media_asset_id' not in cols:
        db.execute("ALTER TABLE character_posts ADD COLUMN media_asset_id TEXT NOT NULL DEFAULT ''")
    if 'media_kind' not in cols:
        db.execute("ALTER TABLE character_posts ADD COLUMN media_kind TEXT NOT NULL DEFAULT ''")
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


def _kw_match(text, kw):
    import re
    if len(kw) <= 3:
        return bool(re.search(rf'(?<!\w){re.escape(kw)}(?!\w)', text))
    return kw in text


def route_topic_to_specialist(topic):
    """Apply strict K9 specialty discipline: dedicated specialist OR core triad."""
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
    # No dedicated specialist -> core triad: Gündem Editörü + Araştırmacı + Yazar
    suggested_domain, suggested_room, suggested_agent = 'genel_gundem', 'analysis', 'Gündem Analisti'
    for dom, kws, s_room, s_agent in UNCOVERED_DOMAINS:
        if any(_kw_match(low, k) for k in kws):
            suggested_domain, suggested_room, suggested_agent = dom, s_room, s_agent
            break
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

    route_info = route_topic_to_specialist(topic)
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

        db.execute(
            '''INSERT INTO character_posts(
                 id, platform, account_id, room, agent, used_core_triad, source_kind, format,
                 topic, title, body, poll_options, sensitivity, approval_tier, state,
                 scheduled_for, publication_id, source_evidence, revision_note, created, updated,
                 work, media_asset_id, media_kind
               ) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)''',
            (
                pid, platform, acc_id, route_info['room'], route_info['agent'],
                1 if route_info['used_core_triad'] else 0, source_kind, fmt,
                topic, title, body, json.dumps(poll_options, ensure_ascii=False),
                pol_decision['sensitivity'],
                'meczup' if state == 'meczup_approved' else 'owner',
                state, scheduled_for, pub_id,
                evidence or route_info['note'], '', now_iso, now_iso,
                work or '', media_asset_id, media_kind,
            ),
        )
        autonomy_policy.log_decision(
            db, 'character_post', pol_decision['tier'], pol_decision['decision'],
            work=work, detail=f'{platform}/{fmt}: {topic[:120]}',
        )
        created_posts.append(dict(db.execute('SELECT * FROM character_posts WHERE id=?', (pid,)).fetchone()))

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


def decide_post(db, data):
    """Owner approves (+ schedules in 1 click), revises with 1 sentence, or dismisses a character post."""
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
        revised = (edited_body or f"{row_d['body']}\n\n[Düzeltme notu uygulandı: {note}]")[:3800]
        db.execute(
            "UPDATE character_posts SET body=?,revision_note=?,state='pending_approval',updated=? WHERE id=?",
            (revised, note, now_iso, pid),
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
            m, d = (int(x) for x in r['month_day'].split('-'))
            cand = datetime(ref.year, m, d, tzinfo=timezone.utc)
            if cand.date() < ref.date():
                cand = datetime(ref.year + 1, m, d, tzinfo=timezone.utc)
            delta = (cand.date() - ref.date()).days
            if 0 <= delta <= days_ahead:
                upcoming.append({**r, 'platforms': json.loads(r['platforms']), 'days_left': delta, 'date': cand.date().isoformat()})
        except Exception:
            continue
    upcoming.sort(key=lambda x: x['days_left'])
    return upcoming


def add_special_day(db, data):
    md = studio.field(data, 'month_day', 5)
    if len(md) != 5 or md[2] != '-' or not (md[:2].isdigit() and md[3:].isdigit()):
        raise ValueError('Tarihi AA-GG biçiminde gir (ör. 05-19).')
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


def overview(db):
    posts = [dict(r) for r in db.execute('SELECT * FROM character_posts ORDER BY created DESC LIMIT 60')]
    for p in posts:
        p['poll_options'] = json.loads(p['poll_options'] or '[]')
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
    return {
        'posts': posts,
        'pending_count': sum(1 for p in posts if p['state'] == 'pending_approval'),
        'cadence': cadence,
        'special_days': special_days,
        'upcoming_days': upcoming_special_days(db, days_ahead=30),
        'specialist_suggestions': suggestions,
    }
