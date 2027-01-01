"""GEL-025 (K9 + K4 + K10 + K13): Living Meczup Character, Proactive Agenda,
Holiday/Event Calendar, Specialist Routing & Multi-Platform Daily Content Engine.

Meczup is not just a file repository for Eşik or İz ve Gölge — Meczup is a
living cultural/artistic character touching everything in life:
- Arts, music, poetry, cinema, literature, economy/crypto, national & religious
  days, historical events, disasters, platform trends, and politics when relevant.
- Strict specialist discipline: each agent ONLY creates within its own specialty.
  When an important topic has no dedicated specialist, the core triad
  (`Araştırmacı` + `Yazar`) collaborates and clearly notes it;
  after 3+ recurring items in an uncovered domain, Meczup proposes adding a new
  specialist agent to the owner.
- Respects K4 autonomy rules (routine posts may be Meczup-approved if enabled;
  political/sensitive content is NEVER banned — always routed to owner approval)
  and K13 sealed-book full-poem leak guard.
"""
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import re
import shutil
import threading
import subprocess
import tempfile
import textwrap
from xml.sax.saxutils import escape as xml_escape

import autonomy_policy
import bicim
import dis_servisler
import karakter
import kitap_metni
import meczup_sesi
import platform_metni
import ret_dersi
import social_accounts
import sanat
import yayin_plani
import yer_secimi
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

# L21 (Ö24, soru 3): varsayılan kaynaklar genel gündem (sanata kodlu liste değil). Sahibin işleri ayrıca açık işlerden
# kurulan aramayla izlenir; sanat, eserler açıkken ve onlar üzerinden gelir.
_GN_TOPIC = 'https://news.google.com/rss/headlines/section/topic/{}?hl=tr&gl=TR&ceid=TR:tr'
DEFAULT_AGENDA_FEEDS = (
    ('gundem-turkiye', 'Türkiye gündemi (manşetler)', 'https://news.google.com/rss?hl=tr&gl=TR&ceid=TR:tr', 'genel_gundem'),
    ('gundem-dunya', 'Dünya', _GN_TOPIC.format('WORLD'), 'genel_gundem'),
    ('gundem-teknoloji', 'Teknoloji', _GN_TOPIC.format('TECHNOLOGY'), 'yapay_zeka_teknoloji'),
    ('gundem-bilim', 'Bilim', _GN_TOPIC.format('SCIENCE'), 'genel_gundem'),
    ('gundem-ekonomi', 'Ekonomi', _GN_TOPIC.format('BUSINESS'), 'ekonomi_kripto'),
)
# 0.86 ve öncesinin sanata kodlu varsayılanları: adresi değişmemişse (sahip eklememiş) açılışta kalkar.
OLD_DEFAULT_AGENDA_FEEDS = (
    ('agenda-edebiyat', 'https://www.edebiyathaber.net/feed/'),
    ('agenda-sanat', 'https://www.sanatatak.com/feed/'),
    ('agenda-muzik', 'https://www.rollingstone.com/music/feed/'),
    ('agenda-sinema', 'https://www.indiewire.com/feed/'),
    ('agenda-ekonomi', 'https://www.federalreserve.gov/feeds/press_monetary.xml'),
    ('agenda-teknoloji', 'https://blog.google/technology/ai/rss/'),
)

# All 10 rooms' default open-web research topics & default periodic hours (1, 3, or 5h; 100% generic across all works)
ALLOWED_ROOM_INTERVAL_HOURS = (1, 3, 5)
ALLOWED_RADAR_INTERVAL_MINUTES = (15, 20, 30, 60)
DEFAULT_TASARI_RADAR_INTERVAL_MIN = 20
# L21: Araştırmacı'nın ek arama konusu boş: genel gündem kaynaklardan, sahibin işleri açık işlerden gelir.
DEFAULT_TASARI_RADAR_QUERIES = ''
OLD_TASARI_RADAR_QUERIES = 'kültür sanat bağımsız müzik çağdaş şiir kısa film yarışma festival açık çağrı yeni medya'

# L21 (soru 3): odalar sürekli taramaz. Buradaki sözcükler odanın uzmanlık çapası: Araştırmacı'nın bulgusunu oda
# derinleştirirken aramaya eklenir. Sanata kodlu değil (Ö24); son sütun (saat) yalnız eski kurulumla uyum için.
ROOM_RESEARCH_PROFILES = (
    ('Müzisyen', 'Müzisyen', 'muzik', 'müzik beste prodüksiyon', 3),
    ('Redaktör', 'Şair', 'edebiyat', 'edebiyat yazı dil', 3),
    ('Kurgu', 'Görsel Yönetmen', 'gorsel_sinema', 'görsel anlatım video kurgu', 3),
    ('Tasarı', 'Araştırmacı', 'yapay_zeka_teknoloji', 'gündem araştırma yöntem', 1),
    ('social', 'Sosyal Medya Koordinatörü', 'pazarlama_pr', 'sosyal medya platform içerik', 1),
    ('marketing', 'Kampanya Stratejisti', 'pazarlama_pr', 'kitle tanıtım kampanya', 1),
    ('analysis', 'Fırsat Takipçisi', 'firsat_yarisma', 'çağrı başvuru fırsat', 1),
    ('finance', 'Makro Analist', 'ekonomi_kripto', 'ekonomi piyasa merkez bankası', 1),
    ('mail', 'İş Birliği Sorumlusu', 'pazarlama_pr', 'iş birliği ortaklık sözleşme', 3),
    ('ledger', 'Bütçe Takipçisi', 'ekonomi_kripto', 'bütçe gelir gider', 5),
)
OLD_ROOM_RESEARCH_QUERIES = {
    'Müzisyen': 'bağımsız müzik akustik beste vokal prodüksiyon',
    'Redaktör': 'çağdaş şiir edebiyat kitap anlatı sanat',
    'Kurgu': 'bağımsız sinema görsel anlatım kısa film kurgu',
    'Tasarı': 'yaratıcı sanat projeleri yeni medya yapay zeka kültür gündem',
    'social': 'youtube shorts instagram reels içerik formatları',
    'marketing': 'bağımsız sanatçı kitle büyümesi kültür sanat tanıtım',
    'analysis': 'kültür sanat yarışma festival açık çağrı ödül',
    'finance': 'ekonomi merkez bankası enflasyon piyasa kültür ekonomisi',
    'mail': 'kültür sanat sponsorluk iş birliği telif hakları',
    'ledger': 'bağımsız sanatçı üretim bütçesi telif gelir modeli',
}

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
    ('ekonomi_kripto', ('ekonomi', 'kripto', 'bitcoin', 'btc', 'eth', 'borsa', 'faiz', 'enflasyon', 'tcmb', 'fed', 'dolar', 'altın', 'piyasa', 'hisse',
                        'merkez bankası', 'gram altın', 'altın fiyat', 'döviz', 'akaryakıt', 'benzin', 'motorin', 'asgari ücret', 'vergi', 'ihracat', 'kredi'), 'finance', 'Makro Analist', True),
    ('gorsel_sinema', ('sinema', 'film', 'kısa film', 'görsel', 'resim', 'yağlı boya', 'animasyon', 'kamera', 'kurgu', 'sahne', 'estetik', 'video'), 'Kurgu', 'Görsel Yönetmen', True),
    ('pazarlama_pr', ('pazarlama', 'reklam', 'pr', 'kampanya', 'marka', 'büyüme', 'kitle', 'sosyal medya', 'shorts', 'reels'), 'marketing', 'Kampanya Stratejisti', True),
    ('firsat_yarisma', ('yarışma', 'festival', 'çağrı', 'ödül', 'burs', 'fon', 'fon desteği', 'hibe', 'başvuru'), 'analysis', 'Fırsat Takipçisi', True),
    ('isbirligi', ('sponsor', 'sponsorluk', 'iş birliği', 'işbirliği', 'ajans', 'basın bülteni'), 'mail', 'İş Birliği Sorumlusu', True),
    ('sosyal_akis', ('youtube', 'instagram', 'tiktok', 'twitter', 'topluluk', 'etkileşim', 'izleyici', 'yorum'), 'social', 'Sosyal Medya Koordinatörü', True),
)

UNCOVERED_DOMAINS = (
    ('siyaset_toplum', ('siyaset', 'siyasi', 'seçim', 'meclis', 'yasa', 'toplum', 'gündem', 'haber', 'kamuoyu'), 'Tasarı', 'Araştırmacı'),
    ('yapay_zeka_teknoloji', ('yapay zeka', 'yapay zekâ', 'ai', 'model', 'yazılım', 'teknoloji', 'otomasyon', 'robot'), 'Tasarı', 'Teknoloji ve Yapay Zekâ Uzmanı'),
    ('telif_hukuk', ('telif', 'lisans', 'mesam', 'msg', 'hak ihlali', 'sözleşme', 'hukuk'), 'mail', 'Telif Takip Ajanı'),
    ('tarih_kultur', ('tarih', 'bayram', 'anma', 'ramazan', 'kurban', 'kandil', 'resmî gün', 'cumhuriyet', 'çanakkale'), 'Redaktör', 'Kültür ve Tarih Yazarı'),
    ('afet_dayanisma', ('deprem', 'afet', 'sel', 'yangın', '6 şubat', 'dayanışma'), 'Tasarı', 'Araştırmacı'),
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
      CREATE TABLE IF NOT EXISTS character_post_waits(marker TEXT PRIMARY KEY, tried TEXT NOT NULL);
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
    for col in ('card', 'why', 'konu_turu'):  # ADR-041: haber başına tek kart, yerin nedeni, konunun türü
        if col not in cols:
            db.execute(f"ALTER TABLE character_posts ADD COLUMN {col} TEXT NOT NULL DEFAULT ''")
    yer_secimi.initialize(db)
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
    # L21 (Ö24): eski sanata kodlu varsayılanlar (adresi değişmemişse) kalkar; yerine genel gündem.
    for fid, furl in OLD_DEFAULT_AGENDA_FEEDS:
        db.execute('DELETE FROM character_agenda_feeds WHERE id=? AND url=?', (fid, furl))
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
    for r_room, r_old in OLD_ROOM_RESEARCH_QUERIES.items():
        r_new = next(q for rm, _a, _d, q, _h in ROOM_RESEARCH_PROFILES if rm == r_room)
        db.execute('UPDATE character_room_research SET queries=? WHERE room=? AND queries=?', (r_new, r_room, r_old))
    db.execute("UPDATE tasari_radar_state SET queries='' WHERE queries=?", (OLD_TASARI_RADAR_QUERIES,))
    # L21 (soru 3): Araştırmacı'nın tek kararı. Meczup'un "işine yarar" dediği her haber için: hangi oda(lar)
    # derinleştirir, nereye gider (iş, paylaşım, Atölye'nin gelişimi, ajanın becerisi), odanın derinleştirmesi.
    db.executescript('''
      CREATE TABLE IF NOT EXISTS research_routes(
        event TEXT PRIMARY KEY,
        rooms TEXT NOT NULL DEFAULT '[]',
        targets TEXT NOT NULL DEFAULT '[]',
        work TEXT NOT NULL DEFAULT '',
        platform TEXT NOT NULL DEFAULT '',
        score INTEGER,
        note TEXT NOT NULL DEFAULT '',
        deep TEXT NOT NULL DEFAULT '',
        state TEXT NOT NULL DEFAULT 'bekliyor',
        tried TEXT NOT NULL DEFAULT '',
        created TEXT NOT NULL,
        updated TEXT NOT NULL
      );
      CREATE INDEX IF NOT EXISTS research_routes_state ON research_routes(state, created);
      CREATE TABLE IF NOT EXISTS research_topic_cursor(
        topic TEXT PRIMARY KEY,
        last_searched TEXT NOT NULL
      );
    ''')
    db.execute(
        "INSERT OR IGNORE INTO tasari_radar_state"
        "(id,enabled,interval_minutes,queries,last_scanned,next_due,last_error,signals_found,routed_count,updated) "
        "VALUES(1,1,?,?, '', '', '', 0, 0, ?)",
        (DEFAULT_TASARI_RADAR_INTERVAL_MIN, DEFAULT_TASARI_RADAR_QUERIES, now_iso),
    )
    meczup_sesi.initialize(db)
    ret_dersi.initialize(db)
    trust_system.initialize(db)  # S1: trust_unit / owner_reason / auto_by_trust columns


# Kelimenin başına uyan ama başka söz olanlar: "ateş altında" altın, "Bursa" burs, "yorumladı" yorum değildir.
_TUZAK = {'altın': r'(?:da|dan|a|ı)|[^.]{0,3}(?:madalya|çocuk|kural|vuruş|çağ|günler)', 'burs': 'a', 'dize': r'l(?!er)', 'piyasa': r'ya (?:çık|sür|sun)', 'yasa': 'k', 'marka': 'j', 'roman': 'y', 'hisse': '[dt]', 'yorum': 'l'}
# Her haberde geçebilen söz: tek başına haberin uzmanını seçmez ("5 milyon dolarlık yardım", "Anadolu Ajansı"). Kısa konuda seçer.
_ZAYIF = frozenset(('dolar', 'yorum', 'ajans', 'video', 'görsel', 'ödül', 'marka', 'kitle', 'model', 'haber', 'gündem', 'toplum', 'tarih', 'fon'))  # "fon soruşturması" yarışma değildir
KISA_KONU = 4  # kelime


def _kw_match(text, kw):
    if len(kw) <= 3:
        return bool(re.search(rf'(?<!\w){re.escape(kw)}(?!\w)', text))
    trap = _TUZAK.get(kw)
    return bool(re.search(rf'(?<!\w){re.escape(kw)}' + (f'(?!{trap})' if trap else ''), text))


def _uzmanlik(text):
    """Metnin değdiği alanlar, en güçlüsü önce: [(güçlü söz, zayıf söz, alan satırı)]. Eşitlikte tablodaki sıra."""
    low = (text or '').lower().replace('i\u0307', 'i')
    out = []
    for route in (*DOMAIN_ROUTES, *UNCOVERED_DOMAINS):
        hits = [k for k in route[1] if _kw_match(low, k)]
        hits = [k for k in hits if not any(k != other and k in other for other in hits)]  # "kısa film" bir sözdür, "film" ayrıca sayılmaz
        if hits:
            weak = sum(k in _ZAYIF for k in hits)
            out.append((len(hits) - weak, weak, route))
    return sorted(out, key=lambda x: (-x[0], -x[1]))


def _alani(text):
    """Haberin alanı: tablodaki satır ya da None (hiçbirinin işi değil, genel gündem)."""
    found = _uzmanlik(text)
    return found[0][2] if found and (found[0][0] or len(str(text).split()) <= KISA_KONU) else None


def haber_odasi(text, rooms):
    """Modelin seçtiği odalardan haberin gerçekten işi olanlar; hiçbiri değilse haberin kendi odası (genel gündemde Tasarı)."""
    own = {room for _, _, room, _, _ in DOMAIN_ROUTES}
    fit = {route[2] for strong, _, route in _uzmanlik(text) if strong}
    return [r for r in rooms if r not in own or r in fit] or [route_topic_to_specialist(text)['room']]


def route_topic_to_specialist(topic, db=None):
    """Apply strict K9 specialty discipline: dedicated specialist (built-in or owner-accepted) OR core triad."""
    low = (topic or '').lower().replace('i\u0307', 'i')
    best = _alani(topic)
    if best in DOMAIN_ROUTES:
        domain, _, room, agent, dedicated = best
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
    suggested_domain, suggested_room, suggested_agent = 'genel_gundem', 'Tasarı', 'Araştırmacı'
    for dom, kws, s_room, s_agent in ([best] if best else []) or UNCOVERED_DOMAINS:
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
        'room': 'Tasarı',
        'agent': 'Araştırmacı',
        'dedicated': False,
        'used_core_triad': True,
        'collaborators': ['Araştırmacı', 'Yazar'],
        'suggested_room': suggested_room,
        'suggested_agent': suggested_agent,
        'note': 'Bu alanın özel uzmanı yok; Araştırmacı ve Yazar birlikte Meczup diliyle hazırladı.',
    }


def _guclu(low, kws):
    """Alanın metinde geçen söz sayısı; yalnız "fon" geçiyorsa (uzun metinde) 0."""
    hits = [k for k in kws if _kw_match(low, k)]
    return 0 if hits == ['fon'] and len(low.split()) > KISA_KONU else len(hits)


def route_topic_to_specialists(topic, db=None, max_rooms=3):
    """Return 1..max_rooms matching specialist rooms for a topic (multi-room Meczup routing).
    Example: 'Uluslararası müzikli şiir ve kısa film yarışması' -> [Müzisyen, Redaktör, Kurgu / analysis].
    """
    low = (topic or '').lower().replace('i\u0307', 'i')
    scored = []
    seen_rooms = set()
    for domain, kws, room, agent, dedicated in DOMAIN_ROUTES:
        hits = _guclu(low, kws)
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
        hits = _guclu(low, kws)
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
                resolved_agent = studio.ROOMS.get(s_room, ('Araştırmacı',))[0]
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
    if route_info.get('dedicated') or route_info.get('suggested_agent') in studio.ROOMS.get(route_info.get('suggested_room'), ()):
        return None  # gündemin sahibi belli: Araştırmacı; yeni uzman önerilmez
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
            (studio.identifier(), dom, 1, route_info.get('suggested_room', 'Tasarı'),
             route_info.get('suggested_agent', 'Araştırmacı'), 'tracking', topic[:200], now_iso),
        )
    return dict(db.execute('SELECT * FROM specialist_suggestions WHERE domain=?', (dom,)).fetchone())


def _default_format(platform, requested=''):
    allowed = {
        'YouTube': ('uzun_video', 'shorts', 'topluluk'),
        'X': ('kisa_fikir', 'tartisma', 'anket', 'uzun_yazi', 'etkinlik'),
        'Instagram': ('reels', 'alinti_karti', 'hikaye', 'hikaye_soru', 'etkinlik'),
        'TikTok': ('dikey_kesit', 'siir_notu'),
        'Threads': ('sohbet', 'anket', 'etkinlik'),
        'Facebook': ('sayfa_yazisi',),
    }.get(platform, ('kisa_fikir',))
    if requested in allowed:
        return requested
    return bicim.varsayilan(platform, allowed[0])


class ModelSilent(RuntimeError):
    """A16, C11: model cevap vermedi ya da hiç bağlı değil; paylaşım kalıp metinle açılmaz, bekler."""

    def __init__(self, message='Modele ulaşamadım; paylaşımı yazmadım. Biraz sonra yeniden dene.'):
        super().__init__(message)


def _unlocked(db, call):
    """A16: modele sorulurken yazma kilidi tutulmaz; o ana kadar yazılanlar önce kaydedilir."""
    def run(*args):
        db.commit()
        return call(*args)
    return run if callable(call) else call


# Paylaşımdaki söz Meczup'undur: düzeltmesi, haberi hangi uzman hazırlamış olursa olsun hep aynı deftere düşer, oradan okunur (ADR-052).
SES_DEFTERI = ('social', 'Sosyal Medya Koordinatörü')


def _ses_defteri(db, work, route_info):
    import defterler
    own = (route_info.get('room', ''), route_info.get('agent', ''))
    return defterler.istem(db, work, *SES_DEFTERI) + (defterler.istem(db, work, *own) if own != SES_DEFTERI else '')


def _son_sozler(db, haric=''):
    """Meczup'un son sekiz kartının metinleri, yeniden eskiye: önce kart başına bir metin, sonra o kartların öteki yerlere yazılanları. Bitişi
    alışkanlığa, sözü kalıba dönmesin. Kitabın dizesini taşıyan metin isteme girmez. ``haric``: şimdi düzeltilen kart."""
    cards = {}
    for r in db.execute(f"SELECT {yer_secimi.ANAHTAR} AS kart,body FROM character_posts WHERE state!='rejected' ORDER BY created DESC,rowid LIMIT 60"):
        if r['kart'] != haric and (r['kart'] in cards or len(cards) < 8):
            cards.setdefault(r['kart'], []).append(r['body'])
    texts = [c[0] for c in cards.values()] + [t for c in cards.values() for t in c[1:]]
    return [t for t in dict.fromkeys(texts) if t.strip() and not kitap_metni.tasiyor(db, t)][:14]


def _compose_post_text(topic, platform, fmt, route_info, *, model_call=None):
    """Meczup'un sözünü model yazar. Model cevap vermediyse ya da hiç bağlı değilse ``ModelSilent``: onun yerine kalıp metin yazılmaz (C11)."""
    if model_call is None:
        raise ModelSilent('Model bağlı değil; Meczup adına kalıp metin yazmıyorum. Metni kendin yazarsan paylaşımı açarım, '
                          'model bağlanınca da kendim yazarım.')
    prompt = (
        "Meczup’un paylaşımını yazıyorsun.\n"
        f"Platform: {platform} · Biçim: {fmt}\n{platform_metni.satirlar([platform])}\n"
        f"Konu / Gündem: {topic}\n"
        + route_info.get('ses', '') +
        "X kısa fikir/tartışma ise <= 270 karakter; anket ise ilk satır soru, sonraki 2–4 satır '- seçenek'; "
        "uzun yazı ise 3–5 paragraflık derin metin yaz. Yalnız paylaşılacak metni döndür."
    ) + route_info.get('defter', '')
    try:
        text = (model_call(prompt) or '').strip()
    except Exception as exc:
        raise ModelSilent() from exc
    if not text:
        raise ModelSilent()
    return text[:3800]


def _compose_multi_platform_posts(topic, platform_formats, route_info, *, model_call=None, secim=''):
    """Token-saving batch composer: draft all target platforms in ONE single LLM call (~3x fewer tokens).
    ``secim`` (``yer_secimi.istem``): yeri de Meczup seçer; o zaman modelin ham cevabı döner."""
    if model_call is None or len(platform_formats) <= 1 and not secim:
        return {}
    specs = ', '.join(f'"{p}" ({fmt})' for p, fmt in platform_formats)
    prompt = (
        "PLATFORM METİNLERİ\n"
        "Meczup’un paylaşımını yazıyorsun.\n"
        f"Konu / Gündem: {topic}\n"
        f"Hedef platformlar ve biçimler: {specs}\n{platform_metni.satirlar(p for p, _ in platform_formats)}\n{platform_metni.KURAL}\n"
        + route_info.get('ses', '') +
        "X kısa ise <= 270 karakter; Instagram/TikTok dikey kart/Reels anlatısı; YouTube sakin okuma açıklaması.\n"
        + (secim + '\nÇIKTI BİÇİMİ: Yalnızca geçerli JSON nesnesi döndür: {"metinler":{' + ','.join(f'"{p}":…' for p, _ in platform_formats)
           + '},"yer_nedeni":"…","konu_turu":"…"}' if secim else
           "ÇIKTI BİÇİMİ: Yalnızca geçerli JSON nesnesi döndür, anahtarlar platform adları olsun "
           "(ör. {\"YouTube\": \"...\", \"X\": \"...\", \"Instagram\": \"...\"}).")
    ) + route_info.get('defter', '')
    try:
        raw = str(model_call(prompt) or '').strip()
    except Exception:
        return {}
    if not raw or secim:
        return raw or {}
    return platform_metni.ayikla(raw, [p for p, _ in platform_formats])[0]  # B7: düz metin ya da kopya platformlara dağıtılmaz


# GEL-026-C5: 9:16 kartın alt satırı platform yazılarının (alttan %20) üstünde kalır.
CARD_FOOT_LINE = 1440
CARD_FOOT_TEXT = 1496


def _build_meczup_card_svg(title, body, platform, look=None):
    """Build a dignified 1080x1920 (9:16) vertical SVG card (0 tokens). C1: kömür-amber yalnız sanat konusunda."""
    look = look or sanat.kart()
    accent, ground = look['vurgu'], look['zemin']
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
        f'      <stop offset="0%" stop-color="{ground[0]}"/>\n'
        f'      <stop offset="55%" stop-color="{ground[1]}"/>\n'
        f'      <stop offset="100%" stop-color="{ground[2]}"/>\n'
        '    </linearGradient>\n'
        '    <radialGradient id="amberGlow" cx="0.5" cy="0.24" r="0.48">\n'
        f'      <stop offset="0%" stop-color="{accent}" stop-opacity="0.22"/>\n'
        f'      <stop offset="100%" stop-color="{ground[0]}" stop-opacity="0"/>\n'
        '    </radialGradient>\n'
        '  </defs>\n'
        '  <rect width="1080" height="1920" fill="url(#bg)"/>\n'
        '  <rect width="1080" height="1920" fill="url(#amberGlow)"/>\n'
        f'  <rect x="74" y="74" width="932" height="1772" rx="28" fill="none" stroke="{accent}" stroke-opacity="0.35" stroke-width="2"/>\n'
        f'  <rect x="110" y="390" width="140" height="6" rx="3" fill="{accent}"/>\n'
        f'  <text x="110" y="346" fill="{accent}" font-family="DejaVu Sans, sans-serif" font-size="28" letter-spacing="5">{look['ad']} · {xml_escape(str(platform).upper())}</text>\n'
        f'  {t_svg}\n'
        f'  {b_svg}\n'
        f'  <line x1="110" y1="{CARD_FOOT_LINE}" x2="970" y2="{CARD_FOOT_LINE}" stroke="{accent}" stroke-opacity="0.3" stroke-width="2"/>\n'
        f'  <text x="110" y="{CARD_FOOT_TEXT}" fill="#9fb0c7" font-family="DejaVu Sans, sans-serif" font-size="28">Meczup Atölye · Kurgu 9:16 Dikey Kart</text>\n'
        '</svg>\n'
    )


def _render_card_frame_for_ffmpeg(tmp_dir, title, body, platform, look=None):
    """Render a 1080x1920 PNG via Pillow (with Turkish DejaVuSans glyphs) or pure-Python PPM fallback."""
    look = look or sanat.kart()
    accent, (red, green, blue) = _rgb(look['vurgu']), _rgb(look['zemin'][0])
    try:
        from PIL import Image, ImageDraw, ImageFont
        img = Image.new('RGB', (1080, 1920), (red, green, blue))
        draw = ImageDraw.Draw(img)
        for y in range(0, 1920, 4):
            t = y / 1920.0
            r = int(red + 9 * (1.0 - abs(t - 0.45)))
            g = int(green + 14 * (1.0 - abs(t - 0.45)))
            b = int(blue + 20 * (1.0 - abs(t - 0.45)))
            draw.rectangle((0, y, 1080, y + 4), fill=(r, g, b))
        draw.rounded_rectangle((74, 74, 1006, 1846), radius=28, outline=accent, width=3)
        draw.rectangle((110, 390, 250, 397), fill=accent)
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
        draw.text((110, 325), f"{look['ad']} · {str(platform).upper()}", fill=accent, font=f_tag)
        y_cur = 460
        for ln in (textwrap.wrap(' '.join(str(title or '').split()), width=24)[:3] or ['Meczup Sanat']):
            draw.text((110, y_cur), ln, fill=(243, 238, 230), font=f_title)
            y_cur += 74
        y_cur += 52
        for ln in textwrap.wrap(' '.join(str(body or '').split())[:420], width=34)[:10]:
            draw.text((110, y_cur), ln, fill=(214, 220, 230), font=f_body)
            y_cur += 56
        draw.line((110, CARD_FOOT_LINE, 970, CARD_FOOT_LINE), fill=tuple(c * 6 // 10 for c in accent), width=2)  # GEL-026-C5: güvenli alan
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
                    buf.extend(accent)
                elif (x in (18, w - 19) and 18 <= y <= h - 19) or (y in (18, h - 19) and 18 <= x <= w - 19):
                    buf.extend(tuple(c * 7 // 10 for c in accent))
                else:
                    buf.extend((red + (y * 10) // h, green + (y * 14) // h, blue + (y * 18) // h))
        frame_path = Path(tmp_dir) / 'frame.ppm'
        frame_path.write_bytes(bytes(buf))
        return frame_path


def _rgb(color):
    return tuple(int(color[i:i + 2], 16) for i in (1, 3, 5))


def render_meczup_vertical_card(db, root, title, body, *, platform, work='', domain='', bicim_adi=''):
    """Kurgu agent 0-token visual tool: builds a 9:16 Meczup Reels MP4 (via FFmpeg if present)
    or a ready 1080x1920 SVG quote card (on tablet/environments without FFmpeg)."""
    if root is None:
        return None
    root_path = Path(root)
    root_path.mkdir(parents=True, exist_ok=True)
    plat_slug = ''.join(ch for ch in str(platform or 'kart').lower() if ch.isalnum()) or 'kart'
    asset_id = studio.identifier()
    now_iso = studio.stamp()
    gorsel = platform == 'Instagram' and bicim_adi not in ('', 'reels')  # ADR-078: Meczup görsel ya da hikâye seçti
    ffmpeg_bin = None if gorsel else shutil.which('ffmpeg')
    look = sanat.kart(domain, sanat.seri(db, work))  # C1

    if ffmpeg_bin:
        try:
            with tempfile.TemporaryDirectory(prefix='meczup-card-') as tmp_dir:
                frame = _render_card_frame_for_ffmpeg(tmp_dir, title, body, platform, look)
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

    svg_bytes = _build_meczup_card_svg(title, body, platform, look).encode('utf-8')
    (root_path / asset_id).write_bytes(svg_bytes)
    name = f'meczup-{plat_slug}-kart.svg'
    db.execute(
        'INSERT INTO assets(id,work,name,size,url,created) VALUES(?,?,?,?,?,?)',
        (asset_id, work or '', name, len(svg_bytes), None, now_iso),
    )
    import cizim  # C8: FFmpeg'siz cihazda kart, ekran açıkken aynı dosya kimliğiyle JPEG olur
    cizim.kart_iste(db, asset_id, title, bicim.gorsel_sozu(body) if gorsel else body, platform, look, work=work, sanat_mi=look == sanat.kart('muzik'),
                    boy=1350 if gorsel and bicim_adi not in bicim.DIKEY else 1920, yalin=gorsel)
    return {'asset_id': asset_id, 'kind': 'svg_card', 'name': name, 'size': len(svg_bytes)}


def generate_post(db, data, *, model_call=None, root=None, denetci=None):
    """Generate proactive character/agenda posts (single LLM call across multi-platform targets + Kurgu 9:16 visual card/MP4)."""
    topic = studio.field(data, 'topic', 400)
    _PLAT_MAP = {'x': 'X', 'youtube': 'YouTube', 'instagram': 'Instagram', 'tiktok': 'TikTok'}
    def _norm_plat(p):
        s = str(p or '').strip()
        return s if s in studio.PLATFORMS or s in yayin_plani.IKINCI else _PLAT_MAP.get(s.lower(), '')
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
    uzman = data.get('uzman') if isinstance(data.get('uzman'), dict) else None
    if uzman and uzman['agent'] != route_info['agent']:  # gündem: kartta yazan, haberi gerçekten hazırlayan odadır
        route_info = {**route_info, **uzman, 'collaborators': [uzman['agent']], 'note': f"{uzman['agent']} hazırladı."}
    # S1: güven birimi = içerik türü × platform; S2 için özel günün türü (anma/afet) da denetlenir.
    content_type = trust_system.post_content_type(source_kind)
    special_category = ''
    if evidence.startswith('special_day:'):
        day_row = db.execute('SELECT category, sensitivity FROM character_special_days WHERE id=?',
                             (evidence.split(':')[1],)).fetchone()
        if day_row:
            special_category = day_row['category']
    created_posts = []
    now_iso = studio.stamp()

    haber = data.get('haber') if isinstance(data.get('haber'), meczup_sesi.Haber) else meczup_sesi.YOK
    son = _son_sozler(db)
    route_info = {**route_info, 'ses': karakter.paylasim(topic, haber.metin, son) + (meczup_sesi.istem(haber, etiket=str(topic).startswith('#')) if haber.metin else ''),
                  'defter': str(data.get('konu_kurali') or '') + _ses_defteri(db, work, route_info)}
    platform_formats = [(p, _default_format(p, requested_fmt)) for p in platforms]
    # A16: önce bütün metinler (kilitsiz), sonra yazma.
    model_call = _unlocked(db, model_call)
    # ADR-041: ``yer_sec`` → platformlar yalnız adaydır, yeri Meczup seçer. ``secilen`` (gündem): yerler ve metinler zaten seçildi.
    secilen = data.get('secilen') if isinstance(data.get('secilen'), dict) else None
    yazilan, uzun = {}, ()  # modelin şimdi yazdığı metinler: Meczup'un denetiminden geçer
    if data.get('yer_sec') and model_call is not None:
        raw = _compose_multi_platform_posts(topic, platform_formats, route_info, model_call=model_call, secim=yer_secimi.istem(db, platforms))
        secilen = yer_secimi.sec(db, raw, platforms)
        yazilan, uzun = dict(secilen['metinler']), meczup_sesi.uzunlar(_parse_json_object(raw) if isinstance(raw, str) else raw)
        if not secilen['metinler'] and all(why == yer_secimi.CIKMADI for why in secilen['susan'].values()):
            raise ModelSilent()  # cevap yok ya da okunamadı: sustu sayılmaz, yeniden sorulur
    batch_texts = (
        _compose_multi_platform_posts(topic, platform_formats, route_info, model_call=model_call)
        if (not explicit_body and not secilen and len(platform_formats) > 1 and model_call is not None)
        else {}
    )

    # B7: iki platforma aynı metin yazılmaz. Verilmiş metin ilk platformundur; ötekiler modelden kendi metnini alır.
    bodies = dict(secilen['metinler']) if secilen else {}
    for platform, fmt in platform_formats if not secilen else ():
        if explicit_body and bodies and model_call is None:
            break
        body = (explicit_body if not bodies else '') or batch_texts.get(platform) or _compose_post_text(topic, platform, fmt, route_info, model_call=model_call)
        if not any(yayin_plani.kopya_mi(body, other) for other in bodies.values()):
            bodies[platform] = body
            if body != explicit_body:
                yazilan[platform] = body
    sahip_istedi = not data.get('yer_sec')
    denetim_notu = ''
    if yazilan and model_call is not None:
        try:
            gecen, kalan = meczup_sesi.son_hali(model_call, yazilan, haber, ses=route_info['ses'] + route_info['defter'] + '\n', uzun=uzun, son=son, konu=topic)
        except meczup_sesi.Okunamadi as exc:
            if not sahip_istedi:
                raise ModelSilent() from exc
            gecen, kalan = yazilan, {}
        if sahip_istedi:  # sahip bu konuyu kendisi istedi: kart yine açılır, kusuru kartta yazar
            denetim_notu = ' '.join(f'{p} metni {why}.' for p, why in kalan.items())
            gecen, kalan = {**{p: yazilan[p] for p in kalan}, **gecen}, {}
        bodies = {p: bicim.koru(p, t, gecen.get(p, t)) for p, t in bodies.items() if p not in kalan}
        if secilen:
            secilen = {**secilen, 'metinler': bodies, 'susan': {**secilen['susan'], **kalan}, 'neden': secilen['neden'] if bodies else ''}
    secilen_bicim = (secilen or {}).get('bicimler') or {}
    platform_formats = [(p, _default_format(p, secilen_bicim.get(p, fmt))) for p, fmt in platform_formats if p in bodies]

    def classify(platform, body, din=''):
        # K4 sensitivity + approval tier classification (NEVER bans political/sensitive topics!)
        return autonomy_policy.classify_action(
            db, 'routine_social_post', work=work, text=f'{topic}\n{body}',
            sensitivity=studio.field(data, 'sensitivity', 20, False),
            platform=platform, content_type=content_type, room=route_info['room'],
            agent=route_info['agent'], category=special_category, din=din,
        )

    # A8: güvenle kendiliğinden gidecek yazılara yayından önce bakılır (tek çağrı; yazma başlamadan, kilitsiz).
    going = [body for platform, body in bodies.items() if classify(platform, body).get('din_bekler')]
    din = trust_system.dini_sor(_unlocked(db, denetci) or model_call, going) if going else ''
    suggestion = _track_uncovered_domain(db, route_info, topic)
    card = ''

    for platform, fmt in platform_formats:
        body = bodies[platform]
        found = bicim.anket(platform, body)
        poll_options = found[1] if found else []
        fmt = 'anket' if found else _default_format(platform) if fmt == 'anket' else fmt
        title = (studio.field(data, 'title', 110, False) or topic[:100]).strip()

        # K13, A11: kitabın dizeleri hangi eserden (ya da esersiz) çıkarsa çıksın sayılır
        leak = autonomy_policy.check_sealed_book_leak(db, work, body)
        if leak['blocked']:
            raise ValueError(leak['reason'])

        pol_decision = classify(platform, body, din)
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
            media_info = render_meczup_vertical_card(db, root, title, body, platform=platform, work=work, domain=route_info['domain'], bicim_adi=fmt)
            if media_info:
                media_asset_id = media_info['asset_id']
                media_kind = media_info['kind']

        # Tek kart, tek onay: metinlerden biri sahibi bekliyorsa ötekiler yine kendi güveniyle gider (denetim her metnin kendisinedir).
        state = 'meczup_approved' if pol_decision['decision'] == 'meczup_approved' else 'pending_approval'
        if data.get('bilgi') is True:  # Meczup'un sözü değil, kaynaktan alınmış bilgi: güven verilmiş olsa da sorulur
            state, pol_decision = 'pending_approval', {**pol_decision, 'decision': 'owner_required', 'reason': 'Modele ulaşamadım; yorumsuz, yalnız bilgi notu.'}
        if fmt == 'etkinlik' and state == 'meczup_approved':  # takipçiyi sahibin adına çağırır
            state, pol_decision = 'pending_approval', {**pol_decision, 'decision': 'owner_required', 'reason': 'Takipçiyi çağırıyor; söz senin adına.'}
        by_trust = state == 'meczup_approved' and bool(trust_info.get('trusted'))
        owner_reason = '' if state == 'meczup_approved' else pol_decision.get('reason', '')
        pid = studio.identifier()
        card = card or pid
        pub_id = ''
        if state == 'meczup_approved':
            pub_id = _schedule_publication(
                db, platform, acc_id, title, body, scheduled_for,
                work=work, media_asset_id=media_asset_id, media_kind=media_kind,
                kind='gundem' if source_kind.startswith('gundem') else '', bicim_adi=fmt, root=root,
            )

        trace_list = data.get('pipeline_trace') if isinstance(data.get('pipeline_trace'), list) else []
        db.execute(
            '''INSERT INTO character_posts(
                 id, platform, account_id, room, agent, used_core_triad, source_kind, format,
                 topic, title, body, poll_options, sensitivity, approval_tier, state,
                 scheduled_for, publication_id, source_evidence, revision_note, created, updated,
                 work, media_asset_id, media_kind, pipeline_trace, trust_unit, owner_reason, auto_by_trust, card, why, konu_turu
               ) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)''',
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
                card, (secilen or {}).get('neden', '') or denetim_notu, (secilen or {}).get('tur', ''),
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
        'susan': (secilen or {}).get('susan', {}),
        'routing': route_info,
        'specialist_suggestion': suggestion if (suggestion and suggestion['state'] == 'proposed') else None,
    }


def _schedule_publication(db, platform, account_id, title, body, scheduled_for='', work='', media_asset_id='', media_kind='',
                          kind='', bicim_adi='', root=None):
    """Insert an approved character post into the unified `publication` schedule (K4 single approval).
    Video-required platforms (YouTube/Instagram/TikTok) use automatic upload mode ONLY when a real .mp4
    asset is attached; otherwise fall back safely to 'manual' so start_social_publication never crashes.
    """
    leak = autonomy_policy.check_sealed_book_leak(db, work, body)  # sonradan düzeltilen metin de
    if leak['blocked']:
        raise ValueError(leak['reason'])
    due = scheduled_for or (datetime.now(timezone.utc) + timedelta(minutes=15)).isoformat()
    if platform in yayin_plani.IKINCI:
        pub_mode, acc = dis_servisler.yayin_yolu(db, platform)
        account_id = acc['account_id'] if acc else account_id
    elif platform == 'X' and account_id:
        pub_mode = 'live'
    elif platform in VIDEO_PLATFORMS and account_id and media_asset_id and media_kind == 'mp4':
        pub_mode = social_accounts.OAUTH_PROVIDERS[social_accounts.PROVIDER_BY_PLATFORM[platform]]['mode']
    elif platform == 'Instagram' and account_id and media_kind in ('jpeg', 'svg_card'):
        pub_mode = bicim.kip(db, Path(root) if root else None, media_asset_id, bicim_adi)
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
    if kind:  # L21 (soru 5): gündem paylaşımının tepkisi platform ölçümünden okunur (L10 refleksi)
        yayin_plani.record(db, pub_id, platform, kind, work)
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
            if root is not None and row_d.get('media_kind') in ('svg_card', 'jpeg'):  # ADR-078: görselin üstündeki söz de sahibin düzelttiği olur
                fresh = render_meczup_vertical_card(
                    db, root, row_d['title'], final_body, platform=row_d['platform'], work=row_d.get('work', ''),
                    domain=route_topic_to_specialist(row_d['topic'], db=db)['domain'], bicim_adi=row_d['format'])
                if fresh:
                    row_d.update(media_asset_id=fresh['asset_id'], media_kind=fresh['kind'])
                    db.execute('UPDATE character_posts SET media_asset_id=?,media_kind=? WHERE id=?', (fresh['asset_id'], fresh['kind'], pid))
        pub_id = row_d['publication_id'] or _schedule_publication(
            db, row_d['platform'], row_d['account_id'], row_d['title'], final_body,
            scheduled_for or row_d['scheduled_for'],
            work=row_d.get('work', ''),
            media_asset_id=row_d.get('media_asset_id', ''),
            media_kind=row_d.get('media_kind', ''),
            kind='gundem' if str(row_d.get('source_kind')).startswith('gundem') else '', bicim_adi=row_d['format'], root=root,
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
                "Aşağıdaki paylaşımı sahibinin düzeltme notuna göre Meczup’un ağzıyla yeniden yaz. Yalnız son paylaşım metnini döndür.\n"
                + karakter.paylasim(row_d['topic'], son=_son_sozler(db, row_d['card'] or pid)) +
                f"Platform: {row_d['platform']} · Konu: {row_d['topic']}\n"
                f"Mevcut metin:\n{row_d['body']}\n\n"
                f"Düzeltme notu: {note}"
            )
            try:
                ai_out = str(model_call(prompt) or '').strip()
                if ai_out:
                    revised = bicim.koru(row_d['platform'], row_d['body'], ai_out[:3800])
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
        import defterler
        defterler.duzeltme(db, work=row_d.get('work', ''), room=SES_DEFTERI[0], agent=SES_DEFTERI[1], note=note,
                           dayanak=f'paylasim:{pid}:{now_iso}', konu=row_d['topic'])  # C4
        new_media_id = row_d.get('media_asset_id', '')
        new_media_kind = row_d.get('media_kind', '')
        if root is not None and row_d['platform'] in VIDEO_PLATFORMS:
            media_info = render_meczup_vertical_card(
                db, root, row_d['title'], revised, platform=row_d['platform'], work=row_d.get('work', ''),
                domain=route_topic_to_specialist(row_d['topic'], db=db)['domain'], bicim_adi=row_d['format'],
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
    ref = (now or datetime.now(timezone.utc)).astimezone(timezone(timedelta(hours=3)))  # gün Türkiye'de döner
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


def daily_topic(db, now):
    """C2: günlük notun konusu sabit değil. Elde ne varsa ondan: üzerinde çalışılan iş, Araştırmacı'nın son bulduğu ve
    Meczup'un seçtiği haber; hiçbiri yoksa ya da hepsi yakında yazıldıysa konuyu Meczup seçer. Bir haftada aynı konuya
    dönülmez; sırayla gidilir. Sahibin sebepsiz reddi konuya da türe de yorulmaz (``ret_dersi``). Haberden çıkan not gündem sayılır: onayı da
    gündemin kuralına bağlıdır."""
    import meczup_routing
    since = f'daily_auto:{(now - timedelta(days=7)).date().isoformat()}'
    past = db.execute("SELECT source_kind,topic FROM character_posts "
                      "WHERE source_evidence LIKE 'daily_auto:%' AND source_evidence>=? GROUP BY source_evidence "  # bir kart bir karardır
                      'ORDER BY source_evidence DESC', (since,)).fetchall()
    done = {r['topic'] for r in past}
    found = []
    work = meczup_routing.daily_topic_work(db, now)
    if work:
        found.append({'topic': f"{work['title']} üzerine Meczup’un günlük notu", 'work': work['id'], 'source_kind': 'gunluk_otomatik'})
    spoken = {r[0] for r in db.execute('SELECT topic FROM character_posts WHERE created>=?', ((now - timedelta(days=30)).isoformat(),))}
    for r in db.execute("SELECT headline FROM character_radar_log WHERE meczup_verdict='routed' AND created>=? ORDER BY created DESC LIMIT 12",
                        ((now - timedelta(hours=36)).isoformat(),)):
        if r['headline'] and r['headline'] not in spoken:
            found.append({'topic': r['headline'], 'work': '', 'source_kind': 'gundem_gunluk', 'haber': meczup_sesi.haber(db, item={'title': r['headline']})})
            break
    found = [f for f in found if f['topic'] not in done]
    last = past[0]['source_kind'] if past else ''
    found.sort(key=lambda f: f['source_kind'] == last)
    return found[0] if found else {
        'topic': 'Meczup’un günlük notu', 'work': '', 'source_kind': 'gunluk_otomatik',
        'konu_kurali': '\nKonuyu sen seç: gündelik hayattan tek ve somut bir gözlem ya da düşünce; belli bir alana bağlı kalma.'
                       + (' Son günlerde yazılanlara dönme: ' + ' · '.join(sorted(done)) + '.' if done else '')}


def bilgi_notu(database, title):
    """C11: özel gün için modelsiz, yorumsuz bilgi: günün ansiklopedideki tanımı ve kaynağı; bulunamazsa ''. Meczup adına söz söylemez.
    Maddenin adı günün adının bütününü taşımalıdır: "Dünya Su Günü" için "Dünya Günü" maddesi alınmaz."""
    import acik_veri
    import anlama
    import hatirlama
    import modelsiz
    words = [w for w, _, _, _ in anlama.kelimeler(title)][:6]
    if not words:
        return ''
    modelsiz._ara(acik_veri, database, words)
    with database() as db:
        for hit in hatirlama.kasa(db, title, dosyalar=False, limit=10):
            name = [w for w, _, _, _ in anlama.kelimeler(hit['ad'])]
            if hit['tur'] not in acik_veri.ANSIKLOPEDI or len(name) > len(words) + 1 or not all(any(anlama.ayni(w, n, 2) for n in name) for w in words):
                continue
            text = ' '.join(s.rstrip('.') + '.' for s in modelsiz._cumleler(hit['metin'])[:2])
            if text and not trust_system.dini_hukum(text):
                return f"{studio.clip(text, 400)}\n\nKaynak: {hit['kaynak']}"
    return ''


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
    created, sessiz = [], []

    def _pick_call(tier):
        if callable(model_call_by_tier):
            return lambda prompt: model_call_by_tier(tier, prompt)
        return model_call

    def _draft(db, data, call):
        """A16: model cevap vermezse kalıp metin açılmaz; aynı paylaşım 10 dakika sonra yeniden denenir."""
        marker = data['source_evidence']
        row = db.execute('SELECT tried FROM character_post_waits WHERE marker=?', (marker,)).fetchone()
        if row and datetime.fromisoformat(row['tried']) + DELIVERY_RETRY > ref:
            return []
        try:
            made = generate_post(db, data, model_call=call, root=root)
        except ModelSilent:
            db.execute('INSERT OR REPLACE INTO character_post_waits VALUES(?,?)', (marker, ref.isoformat()))
            if data.get('gun_geldi'):
                sessiz.append(data)
            return []
        posts = made['posts']
        if not posts:
            yer_secimi.sustu(db, marker, data['topic'], made['susan'])
        db.execute('DELETE FROM character_post_waits WHERE marker=?', (marker,))
        return posts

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
            if db.execute('SELECT 1 FROM character_posts WHERE source_evidence=?', (marker,)).fetchone() or yer_secimi.susuldu(db, marker):
                continue
            tier = 'strong' if day.get('sensitivity', 'normal') != 'normal' else 'standard'
            call = _pick_call(tier)
            # Yeri Meczup seçer (ADR-041): hesap bağlıysa bağlı yerlerden, hiç bağlı değilse hepsinden.
            target_plats = yayin_plani.kartlik(db)
            created.extend(_draft(db, {
                'topic': day['title'],
                'platforms': target_plats,
                'yer_sec': True,
                'source_kind': 'ozel_gun',
                'sensitivity': day['sensitivity'],
                'scheduled_for': f"{event_date}T09:00:00+03:00",
                'source_evidence': marker,
                'gun_geldi': day['days_left'] == 0,
            }, call))

        # 2. Daily living-character cadence (ONLY when >=1 social account is connected & not yet drafted today)
        daily = f'daily_auto:{today_prefix}'
        if not created and connected_plats and not ret_dersi.birikti(db) and not yer_secimi.susuldu(db, daily) and not db.execute(
            'SELECT 1 FROM character_posts WHERE source_evidence=? OR source_evidence LIKE ?', (daily, daily + ':%')
        ).fetchone():
            cadence_rows = [
                dict(r) for r in db.execute(
                    'SELECT platform, daily_target, enabled FROM character_cadence WHERE enabled=1 AND daily_target>0'
                ).fetchall()
            ]
            enabled_connected = [r['platform'] for r in cadence_rows if r['platform'] in connected_plats]
            preferred_order = ('X', 'Instagram', 'YouTube', 'TikTok')
            places = [p for p in preferred_order if p in enabled_connected]
            places += [p for p in yayin_plani.IKINCI if yayin_plani.acik(db, p)]
            fit = yayin_plani.kartlik(db)  # K4
            places = [p for p in places if p in fit] or places
            call = _pick_call('standard')
            if places:
                created.extend(_draft(db, {
                    **daily_topic(db, ref),
                    'platforms': places,  # yeri Meczup seçer
                    'yer_sec': True,
                    'sensitivity': 'normal',
                    'source_evidence': daily,
                }, call))
    for data in sessiz:  # C11: gün geldi, model hâlâ yok: tek yere, yorumsuz bilgi notu; her zaman sahibin onayına. Ağa kilitsiz çıkılır.
        body = bilgi_notu(database, data['topic'])
        if body:
            place = next((p for p in ('X', 'Threads') if p in data['platforms']), data['platforms'][0])
            with database() as db:
                if not db.execute('SELECT 1 FROM character_posts WHERE source_evidence=?', (data['source_evidence'],)).fetchone():
                    created.extend(generate_post(db, {**data, 'platforms': [place], 'yer_sec': False, 'body': yayin_plani.body_for(place, '', body),
                                                      'bilgi': True}, root=root)['posts'])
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


def scan_agenda_feeds(database, *, force=False, fetcher=None, now=None, limit=3, stop=None, free_model_call=None):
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
            db.execute(
                'UPDATE character_agenda_feeds SET last_checked=?,next_due=?,last_error=? WHERE id=?',
                (now_iso, next_due, err, feed['id']),
            )
        if not err and items:
            saved = screen_and_ingest(database, items[:10], {'id': 'agenda:' + feed['id'], 'kind': 'Gündem'},
                                      room='analysis', free_model_call=free_model_call, now_iso=now_iso)
        scanned += 1
        events_total += len(saved)
    return {'scanned': scanned, 'events': events_total, 'errors': errors}


def screen_and_ingest(database, items, feed, *, room='analysis', free_model_call=None, now_iso=None):
    """L21 (soru 3): elle başlatılan tarama da (bir kaynağı şimdi tara, bir oda şimdi tarasın) Araştırmacı'nın
    taramasıyla aynı tek karardan geçer: Meczup süzer, elenen kaydedilmez, kalan yol kaydıyla iner. Model bağlı
    değilse yerel kural (bariz gürültü elenir); karar verilmediği için okunmuş sayılmaz."""
    import studio_automation
    now_iso = now_iso or studio.stamp()
    with database() as db:
        fresh = studio_automation.fresh(db, items)
    ask, taken, _ = _ayikla(database, fresh, datetime.fromisoformat(now_iso), now_iso)
    fresh = ask[:RADAR_BATCH_MAX]
    if not fresh and not taken:
        return []
    with database() as db:
        verdicts = _meczup_filter_radar_batch(db, fresh, free_model_call=free_model_call) if fresh else []
    fresh, verdicts = fresh + [ev for ev, _ in taken], verdicts + [v for _, v in taken]
    saved = []
    with database() as db:
        db.execute('BEGIN IMMEDIATE')
        for ev, verdict in zip(fresh, verdicts):
            if callable(free_model_call) and not verdict.get('reviewed'):
                continue  # okunamadı: kaydedilmez, sonra yeniden taze sayılır
            if not verdict['keep']:
                studio_automation.reject(db, ev, verdict['note'], now_iso)
                continue
            got = studio_automation.ingest(db, feed, [ev], work='', room=room, now=now_iso)
            if got and verdict.get('reviewed'):
                studio_automation.record_read(db, got[0], True, True, verdict['note'], now_iso)
                _save_route(db, got[0], verdict, ev.get('platform', ''), now_iso)
            saved.extend(got)
    return saved


_DOMAIN_STUDY_HINTS = {
    'muzik': ('Müzik gündeminden özgün beste / akustik etüt çalışması', 'Gündemdeki müzikal temadan 1 dakikalık akustik/vokal eskiz ve söz yönü brifi hazırla.'),
    'edebiyat': ('Edebiyat gündeminden özgün okuma / deneme ve dize çalışması', 'Meczup dilinde kaynaklı bir edebiyat değerlendirmesi ve kısa sesli okuma taslağı üret.'),
    'ekonomi_kripto': ('Makro gelişmenin piyasaya etkileri araştırması', 'Veriye dayalı kısa makro etki özeti ve sanal portföy/bütçe senaryo notu çıkar.'),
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
    place = room_name + ('’nda' if room_name.endswith('Odası') else ' odasında')
    commentary = f"{agent} kendi ilgi alanında bu gündemi yakaladı: {default_title_tail}. Onaylarsan doğrudan {place} araştırma ve taslak çalışması başlatılır."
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


def scan_room_open_research(database, *, rooms=None, room='', rooms_per_cycle=None, force=False, fetcher=None, now=None, stop=None, free_model_call=None):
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
        saved = []
        if not err and items:
            saved = screen_and_ingest(database, items[:8], {'id': 'room:' + prof['room'], 'kind': 'Oda Araştırması'},
                                      room=prof['room'], free_model_call=free_model_call, now_iso=now_iso)
        with database() as db:
            db.execute('BEGIN IMMEDIATE')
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


GELISIM_KURALI = ("gelisim yalnız bu bulgu yüzünden Atölye'de sahibin göreceği somut bir şey değişmeliyse yazılır; o zaman 'oneri' alanına "
                  "ne değişsin ve sahibin ne işine yarar, tek sade Türkçe cümleyle yaz. Siyasetçi sözü, yerel sanayi ya da kurs haberi, bir "
                  "yazılımın sürüm notu, düzeltmesi ya da iç ayrıntısı gelisim değildir; değişecek somut bir şey yoksa gelisim yazma, 'oneri' boş kalsın.")


def deep_research_for_room(database, room, topic, *, source_url='', event='', excerpt='', work='', fetcher=None,
                           free_model_call=None, now=None, stop=None):
    """L21 (soru 3) · Odada derinleştirme: Meczup'un seçtiği oda bulguyu bir kez derinleştirir.

    Kendi bakışı (ücretsiz modelle tek çağrı), gerekirse tek ek kaynak (odanın uzmanlık sözcükleriyle bir arama;
    kaydedilmez, yalnız bağlam), finansta öngörü kaydı. Eskiden bu arama altı haberi süzgeçsiz kaydediyor, her biri
    için ayrı model çağrısı yapıyordu (K8 b). Sonuç ara rapor olmadan gideceği yere iner; ilgili eser varsa ajanın
    alan hafızasına (ders, Esin Atlası) aynı not yazılır, ikinci çağrı yapılmaz."""
    import re
    import studio_automation
    empty = {'room': room, 'findings': 0, 'lessons_created': 0, 'skills_proposed': 0, 'items': [], 'error': '', 'note': ''}
    if stop is not None and stop.is_set():
        return empty
    if room not in studio.ROOMS:
        return {**empty, 'error': 'Geçersiz oda.'}
    ref = now or datetime.now(timezone.utc)
    now_iso = ref.astimezone(timezone.utc).isoformat(timespec='microseconds')
    with database() as db:
        prof = db.execute('SELECT * FROM character_room_research WHERE room=?', (room,)).fetchone()
        prof_d = dict(prof) if prof else {'room': room, 'agent': studio.ROOMS[room][0], 'domain': 'genel_gundem', 'queries': ''}
    agent = prof_d.get('agent') if prof_d.get('agent') in studio.ROOMS[room] else studio.ROOMS[room][0]
    topic_clean = ' '.join(re.findall(r'[A-Za-zÇĞİÖŞÜçğıöşü0-9]+', str(topic or '')))[:110].strip()
    specialty_words = ' '.join(str(prof_d.get('queries') or '').split()[:2])
    focused_query = f"{topic_clean} {specialty_words}".strip()[:160] or prof_d.get('queries') or room
    fetch_fn = fetcher or studio_automation.fetch_feed
    items, err = [], ''
    try:
        items = studio_automation.parse_feed(fetch_fn(open_web_search_url(focused_query)))
    except Exception as exc:
        import error_log
        err = error_log.plain(exc)[:300]
    with database() as db:
        # L11 (K8 b): Meczup'un elediği haber ek kaynak olmaz; asıl haber ikinci kez gelmez.
        extra = next((it for it in items if str(it.get('url') or '') != source_url
                      and not studio_automation.is_rejected(db, it)), None)
    note = ''
    if callable(free_model_call) and topic_clean:
        is_finance = room == 'finance'
        prompt = (
            f"Sen Meczup Atölye'nin {agent} uzmanısın ({_room_display_name(room)}). Meczup bu bulguyu sana verdi; "
            "kendi alanından bir kez derinleştir: 2–3 cümle, senin bakışın (ne anlama geliyor). Atölye'nin kullanacağı somut bir şey "
            "yoksa Atölye'den söz etme; kullanım uydurma, uzatma. "
            "Ek kaynak verildiyse yalnız oradan doğrulanan bilgiyi kat. Hiçbir olgu uydurma; Türkçe yaz.\n"
            f"Bulgu: {studio_automation.plain_text(topic)[:200]}\nÖzet: {studio_automation.plain_text(excerpt)[:400]}\n"
            f"Kaynak: {source_url}\n"
            + (f"Ek kaynak: {studio_automation.plain_text(extra.get('title'))[:160]} — "
               f"{studio_automation.plain_text(extra.get('body'))[:300]} ({extra.get('url')})\n" if extra else '')
            + ("Piyasaya dair bir öngörün varsa ayrı satırda yaz.\n" + _finance_rule() if is_finance else '')
        )
        try:
            note = str(free_model_call(prompt) or '').strip()[:1200]
        except Exception:
            note = ''
    import scope_brake
    note = scope_brake.ayir(note)[0]  # öneri burada istenmez; model yine yazarsa metinde kalmaz
    lessons_created = skills_proposed = 0
    with database() as db:
        db.execute('BEGIN IMMEDIATE')
        if note and room == 'finance':
            import finance_desk
            finance_desk.capture(db, note, source='Araştırmacı bulgusu', origin='research', agent=agent)
            note = finance_desk.plain(note, db)
        # Modelin cevabı dış kaynağı yankılayabilir: HTML atılır, iç satırlar (gizli kayıt vb.) etkisizleşir.
        note = '\n'.join(filter(None, (studio_automation.plain_text(line) for line in note.splitlines())))[:900]
        # Odanın ajanı yalnız bulguda adı geçen (ya da Meczup'un seçtiği) esere öğrenir (M5); not aynıdır.
        sources = ([{'title': topic, 'body': excerpt, 'url': source_url}] if source_url else []) + ([extra] if extra else [])
        for it in sources[:2]:
            if stop is not None and stop.is_set():
                break
            target_work = ({'id': work} if work and db.execute('SELECT 1 FROM works WHERE id=?', (work,)).fetchone()
                           else related_work_for_finding(db, f"{topic_clean} {it.get('title') or ''} {it.get('body') or ''}"))
            if not target_work:
                continue
            sp = _specialize_agent_from_research(
                db, work_id=target_work['id'], room=room, agent=agent, domain=prof_d.get('domain') or 'genel_gundem',
                headline=it.get('title') or topic_clean, excerpt=it.get('body') or '', url=it.get('url') or source_url,
                free_model_call=(lambda _p, n=note: n) if note else None,
            )
            lessons_created += int(bool(sp.get('lesson_created')))
            skills_proposed += int(bool(sp.get('skill_proposed')))
            break  # aynı not bir kez ders olur (iki kaynak iki ders sayılmaz)
        found = int(bool(note)) + int(bool(extra))
        db.execute('UPDATE character_room_research SET findings_count=findings_count+?, last_scanned=?, last_error=?, '
                   'updated=? WHERE room=?', (found, now_iso, err, now_iso, room))
    return {
        'room': room, 'agent': agent, 'query': focused_query, 'findings': found, 'event': event,
        'lessons_created': lessons_created, 'skills_proposed': skills_proposed,
        'items': [extra] if extra else [], 'error': err, 'note': note,
    }


def _finance_rule():
    import finance_desk
    return finance_desk.RULE


# Yol haritası 7: alaka süzgeci puanlı. Model 0–10 "Meczup'un işiyle ilgili mi" puanı verir; eşiğin altı
# sahibe hiç gelmez. Puan yoksa ya da okunamazsa kart açılmaz (model gerçekten bakmamış sayılır).
RELEVANCE_MIN = 6
RELEVANCE_RULE = (
    # L21 (Ö24): ölçüt sanata kodlu değil. Atölye'nin açık işleri ve hedefleri, bir de Meczup'un kendi sesiyle söz
    # alabileceği genel gündem (sahip: "twit de atacağız, post da atacağız… gündemi de takip etmek zorundayız").
    "Önce 'alaka' alanına 0–10 tam sayı puan ver: bu gelişme ya Atölye'nin açık işlerine ve hedeflerine dokunuyor mu, "
    "ya da Meczup'un düşünen, kendi sesi olan bir hesap olarak söz alabileceği genel gündemden mi (bilim, teknoloji, "
    "kültür, toplum, ekonomi, düşünce)? Magazin, ünlü dedikodusu, spor skoru, tık tuzağı ve kimsenin üzerine "
    "söyleyecek sözü olmayan kısa haber 0–3; ilgiyi zorlama, süslü gerekçe uydurma. "
    # ADR-071 (sahip, 31 Aralık 2026)
    "Çok konuşulması tek başına değer değildir, neden konuşulduğuna bak: bir dizinin, programın, kanalın ya da markanın kendi tanıtımıysa ilgilenmezsin. "
    "Gündemi gerçekten meşgul eden gündelik bir konu (yılbaşında burç yorumları gibi) hayatın gerçeğine bağlanabiliyorsa ilgilenebilirsin. "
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
            'note': 'Meczup süzgeci: Atölye’nin işleri ve gündemiyle ilgisiz gürültü olduğu için elendi.',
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
            "Eğer bu gelişme Atölye'nin açık işleri ya da Meczup'un söz alabileceği gündem açısından değerliyse "
            "en uygun 1–3 odayı seç; alakasız gürültüyse keep=false döndür.\n" + RELEVANCE_RULE + "\n"
            'YALNIZCA geçerli JSON döndür: {"alaka":7,"keep":true,"rooms":["oda anahtarı"],"note":"1 cümle Türkçe gerekçe"}'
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


RESEARCH_TARGETS = ('is', 'paylasim', 'gelisim', 'beceri')
TARGET_WORDS = {'is': 'açık iş ya da oda', 'paylasim': 'Meczup’un paylaşımı', 'gelisim': 'Atölye’nin gelişimi',
                'beceri': 'ajanın becerisi'}


# Talimatın kendisine dair sözler: "ikinci bölümü kısalt" dışarıda aranacak bir konu söylemez.
_TALIMAT = re.compile(r'(?:bolum|kisalt|uzat|genislet|anlat|slogan|sahne|sayfa|cumle|kelime|kontrol|guncelle|ekle|degistir|paylas|gonder|yayin|tamamla|bitir|devam|'
                      r'surum|versiyon|gorsel|resim|resm|renk|isim|ismi|baslat|surdur|bitis|dosya|kayit|kayd|tablo|sunum|mektup|mektub|teklif|instagram|youtube|tiktok|threads)\w*')


def _arama_sozleri(goal, title):
    """İşin dışarıda aranacak konu kelimeleri. Tek kelimelik eser adı ("Eşik") konu değildir; ancak talimatta küçük harfle, sıradan bir söz
    gibi geçiyorsa konudur ("zeytinyağı"). Konusu bilinmeyen iş aranmaz."""
    import bilgi_kasasi
    import work_context
    name = bilgi_kasasi.konu_kelimeleri('', title)
    words = bilgi_kasasi.konu_kelimeleri(goal) or name
    if len(name) == 1:
        own = work_context.folded(name[0])
        words = [w for w in words if w[0].islower() or not work_context.folded(w).startswith(own)]
    return [w for w in words if not _TALIMAT.fullmatch(work_context.folded(w))][:4]


def open_topics(db, limit=6):
    """L21 (soru 3): Araştırmacı'nın bakacağı açık işler ve hedefler (0 token): yürüyen hedefler, son 30 günde
    üzerinde çalışılan eserler, yoksa en yeni eserler. [{'topic', 'work', 'title', 'goal', 'words'}]; ``words`` boşsa dışarıda aranmaz
    (konusu bilinmiyor ya da eserin metni korunuyor)."""
    import autonomy_policy
    import work_context
    seen, out = set(), []

    def add(topic, work='', title='', goals=()):
        key = work_context.folded(topic or '').strip()
        if len(key) >= 3 and key not in seen and len(out) < limit:
            seen.add(key)
            goal, words = '', []
            if not autonomy_policy.text_protected(db, work):  # son talimat bir düzeltmeyse konuyu önceki söyler
                goal, words = next(((g, w) for g in (*goals, '') for w in [_arama_sozleri(g, title or topic)] if w), ('', []))
            out.append({'topic': studio.clip(str(topic).strip(), 120), 'work': work, 'title': title or topic, 'goal': goal, 'words': words})

    if db.execute("SELECT 1 FROM sqlite_master WHERE name='autonomous_goals'").fetchone():
        for row in db.execute("SELECT g.goal, g.work, COALESCE(w.title,'') AS title FROM autonomous_goals g "
                              "LEFT JOIN works w ON w.id=g.work WHERE g.state IN ('active','running','Etkin','Çalışıyor') "
                              "ORDER BY g.created_at DESC LIMIT 4"):
            add(row['goal'], row['work'], row['title'] or row['goal'], (row['goal'],))
    since = (datetime.now(timezone.utc) - timedelta(days=30)).isoformat()
    recent, goals = [], {}
    if db.execute("SELECT 1 FROM sqlite_master WHERE name='personal_runs'").fetchone():
        for r in db.execute("SELECT work, contract FROM personal_runs WHERE work!='' AND created>=? ORDER BY created DESC LIMIT 60", (since,)):
            if r['work'] not in goals:
                goals[r['work']] = []
                recent.append(r['work'])
            try:
                goals[r['work']].append(str(json.loads(r['contract'] or '{}').get('goal') or ''))
            except (ValueError, AttributeError):
                pass
    rows = {r['id']: r for r in db.execute('SELECT id, title FROM works ORDER BY created DESC LIMIT 12')}
    for wid in recent[:6] + list(rows):
        if wid in rows:
            add(rows[wid]['title'], wid, rows[wid]['title'], goals.get(wid, ()))
    return out


def _next_topic(db, topics, now_iso):
    """Açık işlerden konusu bilinen ve en uzun süredir aranmayanı seçer (her turda bir tane; ağ ve kota ölçülü)."""
    topics = [t for t in topics if t['words']]
    if not topics:
        return None
    last = {r['topic']: r['last_searched'] for r in db.execute('SELECT * FROM research_topic_cursor')}
    pick = min(topics, key=lambda t: last.get(t['topic'], ''))
    db.execute('INSERT INTO research_topic_cursor VALUES(?,?) ON CONFLICT(topic) DO UPDATE SET last_searched=excluded.last_searched',
               (pick['topic'], now_iso))
    return pick


def _meczup_filter_radar_batch(db, events, *, free_model_call=None):
    """Yol haritası 25: radar bulgularını tek model çağrısıyla toplu okur (eskiden her bulguya bir çağrı ve
    yalnız ilk ikisine bakılırdı). Her bulgu için {'keep','rooms','note','score','targets','work'} döner; model cevap
    vermezse ya da bir bulguyu atlarsa o bulgu yerel kuralla değerlendirilir.

    L21 (soru 3): Meczup'un tek kararı. Bulgu bir kez süzülür; kararda ilgili oda (bulgu başına bir, gerekirse iki)
    ve gideceği yer de seçilir: açık iş ya da oda, Meczup'un paylaşımı (gündem), Atölye'nin gelişimi (yeni araç,
    model, yöntem, servis → Sonraki tur), ajanın becerisi."""
    verdicts = [dict(_meczup_filter_radar_signal(db, ev['title'], ev['body']), score=None, reviewed=False,
                     targets=[], work='')
                for ev in events]
    pending = [i for i, v in enumerate(verdicts) if v['keep']]
    if not callable(free_model_call) or not pending:
        return verdicts
    topics = open_topics(db)
    topic_line = '; '.join(t['title'] for t in topics) or 'açık iş yok'
    principles = _studio_context_summary(db)[1]
    valid_keys = ', '.join(studio.ROOMS.keys())
    # Değişmeyen talimat başta, değişen bulgular sonda: Gemini aynı başlangıcı kendi önbelleğinden okur.
    lines = '\n'.join(
        f"{n}. Başlık: {studio.clip(events[i]['title'], 160)} | Özet: {studio.clip(events[i]['body'], 280)}"
        + (f" | Platform gündemi: {events[i]['platform']}" if events[i].get('platform') else '')
        + (f" | İzlenen açık proje; Atölye'deki karşılığı: {events[i]['esin']}" if events[i].get('esin') else '')
        for n, i in enumerate(pending, 1))
    prompt = (
        "Sen Meczup Atölye'nin baş koordinatörüsün. Tasarı Odası'ndaki Araştırmacı aşağıdaki taze gelişmeleri getirdi. "
        "Her biri için ayrı karar ver. Değerliyse keep=true, en ilgili odayı seç (bir; gerçekten gerekiyorsa iki) ve "
        "nereye gideceğini 'hedef' listesinde yaz: is = açık bir işe ya da odanın kendi işine yarar; "
        "paylasim = Meczup bu gündemde kendi sesiyle söz alabilir; gelisim = Atölye'nin kendisi için yeni araç, model, "
        "yöntem ya da servis; beceri = bir ajanın becerisini geliştirir. Bir işe yarıyorsa 'eser' alanına o işin adını "
        "aynen yaz. Alakasız gürültüyse keep=false yaz.\n" + GELISIM_KURALI + "\n" + RELEVANCE_RULE + "\n" + ret_dersi.istem(db) +
        f"Geçerli oda anahtarları: {valid_keys}\n"
        f"Açık işler ve hedefler: {topic_line}." + (f" İlkeler: {principles}." if principles else '') + "\n"
        "Odayı haberin konusu seçtirir: savaş, afet, siyaset, toplum ve hiçbir odanın işi olmayan genel gündem Tasarı'nındır.\n"
        'YALNIZCA geçerli JSON döndür: {"items":[{"no":1,"alaka":7,"keep":true,"rooms":["oda anahtarı"],'
        '"hedef":["paylasim"],"eser":"","oneri":"","note":"1 cümle Türkçe gerekçe"}]}\n'
        "Bulgular:\n" + lines
    )
    try:
        parsed = _parse_json_object(free_model_call(prompt))
    except Exception:
        return verdicts
    answers = (parsed or {}).get('items')
    if not isinstance(answers, list):
        return verdicts
    titles = {t['title'].casefold(): t['work'] for t in topics if t['work']}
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
            verdicts[i] = {'keep': False, 'rooms': [], 'score': score, 'reviewed': True, 'targets': [], 'work': '',
                           'note': note or 'Meczup süzgeci: İlgisiz gündem elendi.'}
            continue
        rooms = [r for r in (item.get('rooms') or []) if r in studio.ROOMS]
        raw_targets = item.get('hedef') or []
        targets = [t for t in RESEARCH_TARGETS if isinstance(raw_targets, list) and t in raw_targets]
        work = titles.get(str(item.get('eser') or '').strip().casefold(), '')
        if work and 'is' not in targets:
            targets.insert(0, 'is')
        rooms = list(dict.fromkeys(rooms))[:2] or verdicts[i]['rooms'][:2]
        oneri = _oneri(item.get('oneri')) if 'gelisim' in targets else ''
        if 'gelisim' in targets and not oneri:  # Atölye'de ne değişeceği söylenemedi: ne çağrı ne kayıt
            targets.remove('gelisim')
            if not targets:
                verdicts[i] = {'keep': False, 'rooms': [], 'score': score, 'reviewed': True, 'targets': [], 'work': '',
                               'note': 'Atölye’de değişecek somut bir şey söylenmedi.'}
                continue
        if targets == ['paylasim']:  # yalnız gündem: işi olmayan uzman haberi hazırlamaz
            rooms = haber_odasi(f"{events[i]['title']} {str(events[i]['body'])[:600]}", rooms)
        verdicts[i] = {'keep': True, 'score': score, 'reviewed': True,
                       'rooms': rooms,
                       'targets': targets or ['is'], 'work': work, 'oneri': oneri,
                       'note': note or verdicts[i]['note']}
    return verdicts


def _collect_radar_items(database, cfg, fetch_fn, ref, now_iso, stop=None):
    """L21 (soru 3): Araştırmacı'nın tek taraması bir turda şunlara bakar: sahibin verdiği ek konu (varsa), açık
    işlerden biri (sırayla) ve vakti gelen genel gündem kaynakları (en çok iki). Platform ajanlarının getirdiği
    platform gündemi de buraya katılır. Her kaynaktan en yeni birkaç haber; aynı haber bir kez."""
    import studio_automation
    sources = []  # (tür, adres, ad)
    query = (cfg.get('queries') or '').strip()
    if query:
        sources.append(('query', open_web_search_url(query), ''))
    with database() as db:
        db.execute('BEGIN IMMEDIATE')
        topic = _next_topic(db, open_topics(db), now_iso)
        feeds = [dict(r) for r in db.execute(
            "SELECT * FROM character_agenda_feeds WHERE enabled=1 AND (next_due='' OR next_due<=?) "
            "ORDER BY last_checked ASC LIMIT 2", (now_iso,))]
    if topic:
        sources.append(('topic', open_web_search_url(' '.join(topic['words'])), topic['topic']))
        import acik_veri  # açık arşivler de (0 çağrı); buldukları kasada, iş başlayınca odanın önünde
        try:
            acik_veri.oda_icin(database, 'Tasarı', topic['work'], topic['goal'] or ' '.join(topic['words']), topic['words'], count=False)
        except (OSError, ValueError, RuntimeError):
            pass  # arşive ulaşılamadı; tarama sürer
    for feed in feeds:
        sources.append(('feed:' + feed['id'], feed['url'], feed['name']))
    lists, errors, per_source = [], [], RADAR_BATCH_MAX
    for kind, url, _label in sources:
        if stop is not None and stop.is_set():
            break
        try:
            got = studio_automation.parse_feed(fetch_fn(url))[:per_source]
            err = ''
        except Exception as exc:
            import error_log
            got, err = [], error_log.plain(exc)[:300]
            errors.append(err)
        if kind.startswith('feed:'):
            with database() as db:
                db.execute('UPDATE character_agenda_feeds SET last_checked=?,next_due=?,last_error=? WHERE id=?',
                           (now_iso, (ref + timedelta(minutes=60)).astimezone(timezone.utc).isoformat(timespec='microseconds'),
                            err, kind[5:]))
        lists.append(got if kind.startswith('feed:') else [{**item, 'arama': True} for item in got])
    try:
        import platform_gundem
        lists.append(platform_gundem.items_for_radar(database, now=ref))
    except ImportError:
        pass
    # L20 (soru 4): esin taraması ayrı değil, bu turun içinde (izlenen açık projelerden sırası gelenin son sürümü).
    import esin_kaynaklari
    lists.append(esin_kaynaklari.items_for_radar(database, fetch_fn, ref, stop=stop))
    # Kaynaklar sırayla harmanlanır: tek bir kaynak turun bütün okuma payını doldurmasın.
    items = [lst[i] for i in range(max((len(x) for x in lists), default=0)) for lst in lists if i < len(lst)]
    unique, keys = [], set()
    for item in items:
        k = studio_automation.source_keys(item)
        if k and keys.intersection(k):
            continue
        keys.update(k)
        unique.append(item)
    return unique, '; '.join(dict.fromkeys(errors))

GUNLUK_KART = 2      # Meczup'un kendi gündem paylaşımı, günde
GUNLUK_ONERI = 2     # bağımsız çalışma önerisi, günde
GUNDEM_GUN = 3       # gündem eskir: bundan eski haber paylaşım kartı olmaz (kaydı kasada durur)


def _bos_yer(db, ref, kart=GUNLUK_KART, oneri=GUNLUK_ONERI):
    """(kaç kart, kaç öneri daha açılabilir, masa dolu mu). Günlük sınır gündem başınadır; aynı gündemin platform sürümleri tek sayılır (L21).
    Üç kart karar bekliyorsa yenisi (8. madde), yarım iş birikmişse yeni öneri (B1) açılmaz."""
    import owner_waiting
    day = ref.date().isoformat() + '%'
    posts = db.execute("SELECT COUNT(DISTINCT source_evidence) FROM character_posts WHERE source_kind='gundem_otomatik' AND state!='birlesti' AND created LIKE ?",
                       (day,)).fetchone()[0]
    has = db.execute("SELECT 1 FROM sqlite_master WHERE name='trend_project_pitches'").fetchone()
    pitches = db.execute("SELECT COUNT(*) FROM trend_project_pitches WHERE signal_key LIKE 'agenda:%' AND created LIKE ?", (day,)).fetchone()[0] if has else oneri
    held = owner_waiting.oneri_dursun(db)
    return 0 if ret_dersi.birikti(db) else max(0, kart - posts), max(0, oneri - pitches), held


def _eskimis(published, ref, days=GUNDEM_GUN):
    """Yayın günü bilinen ve ``days`` günden eski haber."""
    try:
        when = datetime.fromisoformat(str(published or '').strip()[:10]).date()
    except ValueError:
        return False
    return (ref.date() - when).days > days


def _firsat_mi(db, ev):
    """Son tarihi olan çağrı (yarışma, burs, fon): yer beklemez, kaydedilmediyse Fırsatlar'a düşer."""
    return ev['url'].startswith('https://') and route_topic_to_specialist(f"{ev['title']} {ev['body'][:600]}", db=db)['domain'] == 'firsat_yarisma' \
        and not db.execute('SELECT 1 FROM opportunities WHERE url=?', (ev['url'],)).fetchone()


def _sirala(db, queue, ref):
    """Odaya hangi bulgu gider (0 token). Kartta, öneride ya da bir işte yeri olmayan bulguya model çağrılmaz (sahip, 30 Aralık 2026):
    öneri yeri açılana dek sırasını korur; paylaşım yeri yoksa ya da haber eskidiyse bulgu kaydıyla kapanır, sonradan paylaşılmaz.
    Finansın öngörü kaydı yer aramaz. ``queue``: [(event, haber, karar)], sırası korunur → odaya gidecekler, kapananlar."""
    kart, oneri, held = _bos_yer(db, ref)
    for row in db.execute("SELECT targets,work FROM research_routes WHERE state='derinlesti'").fetchall():  # teslim sırasında bekleyenlerin yeri
        targets = json.loads(row['targets'] or '[]')
        kart, oneri = kart - ('paylasim' in targets), oneri - ('is' in targets and not row['work'])
    acik = _bos_yer(db, ref)[0] > 0
    odaya, kapanan = [], []
    for event, ev, verdict in queue:
        if _route_row(db, event) is None:  # model hiç bakmadı (bağlı değil): eski yerel yol
            odaya.append((event, ev, verdict))
            continue
        targets, paylasim = verdict['targets'], 'paylasim' in verdict['targets'] and not _eskimis(ev.get('published'), ref)
        yeni_is = 'is' in targets and not verdict.get('work')
        if 'finance' in verdict['rooms'] or verdict.get('work') or related_work_for_finding(db, f"{ev['title']} {ev.get('body') or ''}") \
                or paylasim and kart > 0 or yeni_is and not held and oneri > 0:
            kart, oneri = kart - paylasim, oneri - yeni_is
            odaya.append((event, ev, verdict))
        elif yeni_is or paylasim and acik:  # yer var ama bu turda doldu ya da öneri sırasını bekliyor
            if 'paylasim' in targets and not (paylasim and acik):  # paylaşım payı kapandı, öneri bekler
                db.execute('UPDATE research_routes SET targets=? WHERE event=?', (json.dumps([t for t in targets if t != 'paylasim']), event))
            if yeni_is and held:
                import owner_waiting
                owner_waiting.bekleyeni_hatirlat(db)
            if _firsat_mi(db, ev):
                _capture_opportunity(db, ev, route_topic_to_specialist(ev['title'], db=db), verdict['note'], '', ref)
        else:
            kapanan.append((event, ev, verdict))
    return odaya, kapanan


DEEPEN_PER_TURN = 2          # bir turda derinleştirilen bulgu (kota penceresinde daha çok)
DEEPEN_IN_QUOTA_WINDOW = 6   # L5 kota saati: kalan kotayla, yenilenmeden önce


def _oneri(value):
    """Toplu okumanın gelişim cümlesi: tek satır; "yok" gibi boş cevaplar öneri sayılmaz."""
    import studio_automation
    text = studio_automation.plain_text(value or '')
    text = re.sub(r'[.!?…]+\s+', '; ', text)  # kutu cümle cümle okur: tek kayıt kalsın
    return studio.clip(text, 300) if len(text) >= 12 else ''


def _ayikla(database, items, ref, now_iso):
    """Modelden önce Python (``ayiklama``): (modele sorulacaklar, [(haber, karar)] öğrenerek seçilenler, elenen sayısı). Elenenin izi kalır."""
    import ayiklama
    import studio_automation
    if not items:
        return [], [], 0
    with database() as db:
        db.execute('BEGIN IMMEDIATE')
        left, sure = ayiklama.kesin(db, items, ref)
        ask, taken, learned = ayiklama.ogrenilen(db, left, ref)
        for ev, why in sure + learned:
            studio_automation.reject(db, ev, why, now_iso)
        for ev, why in learned:
            record_radar_log(db, source_kind='tasari_radar', source_room='Tasarı', headline=ev['title'], url=ev['url'],
                             meczup_verdict='filtered', meczup_note=why, target_rooms=[], now_iso=now_iso)
    return ask, [(ev, {'keep': True, 'reviewed': True, 'score': 8, 'targets': [target], 'work': '', 'oneri': '', 'note': why,
                       'rooms': haber_odasi(f"{ev['title']} {str(ev.get('body') or '')[:600]}", ['Tasarı'])}) for ev, target, why in taken], len(sure) + len(learned)


def _route_row(db, event):
    row = db.execute('SELECT * FROM research_routes WHERE event=?', (event,)).fetchone()
    if not row:
        return None
    out = dict(row)
    out['rooms'] = json.loads(out['rooms'] or '[]')
    out['targets'] = json.loads(out['targets'] or '[]')
    return out


def _save_route(db, event, verdict, platform, now_iso):
    db.execute('INSERT INTO research_routes(event,rooms,targets,work,platform,score,note,deep,state,tried,created,updated) '
               "VALUES(?,?,?,?,?,?,?,'','bekliyor','',?,?) ON CONFLICT(event) DO NOTHING",
               (event, json.dumps(verdict['rooms'], ensure_ascii=False), json.dumps(verdict['targets']),
                verdict.get('work') or '', platform or '', verdict.get('score'), verdict.get('note') or '', now_iso, now_iso))


def _deepen_slots(database, max_signals, ref):
    slots = max(1, int(max_signals or DEEPEN_PER_TURN))
    try:
        import kota_saati
        with database() as db:
            if kota_saati.in_window(db, ref):
                return max(slots, DEEPEN_IN_QUOTA_WINDOW)
    except Exception:
        pass
    return slots


def tasari_radar_cycle(
    database, *, force=False, fetcher=None, free_model_call=None,
    model_call_by_tier=None, now=None, root=None, max_signals=DEEPEN_PER_TURN, stop=None,
):
    """L21 (soru 3) · Araştırmacı'nın tek taraması (Tasarı Odası; varsayılan 20 dk, 0 $ açık web).

    Eskiden dört ayrı tarama vardı (bu radar, 10 odanın 1/3/5 saatlik taraması, gündem döngüsü, oda derin
    araştırması); haber süzgeçten önce kaydediliyor, aynı haber birkaç kez okunuyordu (K8). Şimdi:
    1. Araştırmacı açık işlerden birine, vakti gelen genel gündem kaynaklarına ve platform gündemine bakar.
    2. Meczup her bulguyu bir kez süzer; elenen hiçbir yere kaydedilmez. Karar ilgili odayı (bir, gerekirse iki) ve
       gideceği yeri de seçer (iş/oda, paylaşım, Atölye'nin gelişimi, ajanın becerisi).
    3. O oda bulguyu bir kez derinleştirir (`deep_research_for_room`): kendi bakışı, gerekirse tek ek kaynak,
       finansta öngörü kaydı. Bir turda en çok iki bulgu; L5 kota penceresinde daha çok.
    4. Sonuç ara rapor olmadan gideceği yere iner (`agenda_research_cycle`).
    Odalar sürekli taramaz; bir işte gerekince o iş için arar (`live_task_research_brief`).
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
    fetch_fn = fetcher or studio_automation.fetch_feed
    items, err = _collect_radar_items(database, cfg, fetch_fn, ref, now_iso, stop=stop)
    if stop is not None and stop.is_set():
        return {'ran': False, 'reason': 'stopped', 'signals': 0, 'routed': 0, 'filtered': 0, 'deep_dives': []}

    # L11 (K8): haber önce Meczup'un süzgecinden geçer, sonra kaydedilir. Elenen kaydedilmez; yalnız "elendi"
    # izi kalır ki hiçbir yol onu yeniden kaydetmesin, yeniden okumasın.
    fresh_items = []
    with database() as db:
        db.execute('BEGIN IMMEDIATE')
        if items:
            fresh_items = studio_automation.fresh(db, items)
        db.execute(
            '''UPDATE tasari_radar_state
               SET last_scanned=?, next_due=?, last_error=?, signals_found=signals_found+?, updated=?
               WHERE id=1''',
            (now_iso, next_due, err if not items else '', len(fresh_items), now_iso),
        )

    # Önce Python ayıklar; emin olunamayanlar birikip toplu sorulur (``ayiklama``). Elle başlatılan tarama beklemez.
    import ayiklama
    with database() as db:
        waiting = ayiklama.bekleyenler(db)
    held = {ayiklama._anahtar(ev) for ev in waiting}
    fresh_items = [ev for ev in fresh_items if ayiklama._anahtar(ev) not in held]
    ask, taken, filtered_count = _ayikla(database, waiting + fresh_items, ref, now_iso)
    known = []
    for ev in ask:  # etiketin adı tek başına bir şey söylemez: Meczup süzmeden önce ne konuşulduğuna bakar
        if ev.get('platform') and not ev.get('bakildi'):
            near = meczup_sesi.baglam(ev, fetcher=fetch_fn, now=ref)
            if near == '' and ayiklama.etiket_mi(ev):
                filtered_count += 1  # ne olduğu bulunamadı; iki gün sonra hâlâ gündemdeyse yeniden bakılır
                continue
            ev = {**ev, 'bakildi': near is not None, 'body': studio.clip(f"{ev['body']} Haberlerde: {near}", 1200) if near else ev['body']}
        known.append(ev)
    with database() as db:
        ayiklama.beklet(db, known, now_iso)
        due = known and (force or not callable(free_model_call) or ayiklama.sorulsun(db, ref))
    batch = known[:RADAR_BATCH_MAX] if due and not (stop is not None and stop.is_set()) else []
    verdicts = []
    kept_events = []  # (event_id, item, verdict)
    hazir = 0  # toplu okumada biten gelişim bulguları: odaya ayrıca sorulmaz
    if batch or taken:
        with database() as db:
            verdicts = _meczup_filter_radar_batch(db, batch, free_model_call=free_model_call) if batch else []
        # Model vardı ama bu haberi okuyamadıysa (kota, tavan, bozuk cevap) haber kaydedilmez, odaya gitmez;
        # sırada kalır, bir sonraki turda yeniden sorulur. Model hiç bağlı değilse eski yerel kural geçerli.
        if callable(free_model_call):
            for verdict in verdicts:
                if not verdict.get('reviewed') and verdict['keep']:
                    verdict.update(keep=False, wait=True)
        with database() as db:
            db.execute('BEGIN IMMEDIATE')
            ayiklama.beklet(db, [ev for ev, v in zip(batch, verdicts) if v.get('wait')] + known[len(batch):], now_iso)
            for ev, verdict in zip(batch, verdicts):
                if verdict.get('reviewed'):
                    ayiklama.denetlendi(db, ev, verdict['keep'], now_iso)
            batch, verdicts = batch + [ev for ev, _ in taken], verdicts + [v for _, v in taken]
            for ev, verdict in zip(batch, verdicts):
                if verdict.get('wait'):
                    continue
                if not verdict['keep']:
                    studio_automation.reject(db, ev, verdict['note'], now_iso)
                    filtered_count += 1
                    record_radar_log(db, source_kind='tasari_radar', source_room='Tasarı', headline=ev['title'],
                                     url=ev['url'], meczup_verdict='filtered', meczup_note=verdict['note'],
                                     target_rooms=[], now_iso=now_iso)
                    continue
                saved = studio_automation.ingest(db, {'id': 'radar:Tasarı', 'kind': 'Tasarı Aktif Radarı'}, [ev],
                                                 work='', room=(verdict['rooms'] or ['Tasarı'])[0], now=now_iso)
                if not saved:
                    continue
                if verdict.get('reviewed'):
                    # Tek karar: Meczup okudu ve "işine yarar" dedi; gündem döngüsü yeniden süzmez.
                    studio_automation.record_read(db, saved[0], True, True, verdict['note'], now_iso)
                    _save_route(db, saved[0], verdict, ev.get('platform', ''), now_iso)
                if verdict.get('oneri'):  # Tur 5b (36): kutuya haber değil, Atölye'de ne değişeceği girer
                    import scope_brake
                    scope_brake.capture(db, f"{scope_brake.MARKER} {verdict['oneri']}", source='Araştırmacı',
                                        room=(verdict['rooms'] or ['Tasarı'])[0])
                    if verdict['targets'] == ['gelisim']:
                        db.execute("UPDATE research_routes SET deep=?, state='derinlesti' WHERE event=? AND state='bekliyor'",
                                   (verdict['oneri'], saved[0]))
                        record_radar_log(db, source_kind='tasari_radar', source_room='Tasarı', headline=ev['title'], url=ev['url'],
                                         meczup_verdict='routed', meczup_note=verdict['note'], target_rooms=verdict['rooms'],
                                         now_iso=now_iso)
                        db.execute('UPDATE tasari_radar_state SET routed_count=routed_count+1, updated=? WHERE id=1', (now_iso,))
                        hazir += 1
                        continue
                kept_events.append((saved[0], ev, verdict))

    # Derinleştirme sırası: önce önceki turlardan bekleyenler, sonra bu turun en ilgilileri (puansızlar sonda).
    slots = _deepen_slots(database, max_signals, ref)
    queue = []
    with database() as db:
        for row in db.execute("SELECT r.event, e.title, e.url, e.body, e.published FROM research_routes r JOIN source_events e "
                              "ON e.id=r.event WHERE r.state='bekliyor' AND r.created<? ORDER BY r.created", (now_iso,)).fetchall():
            route = _route_row(db, row['event'])
            queue.append((row['event'], {'title': row['title'], 'url': row['url'], 'body': row['body'], 'published': row['published']},
                          {'keep': True, 'rooms': route['rooms'], 'note': route['note'], 'work': route['work'], 'targets': route['targets']}))
    queue.extend(sorted(kept_events, key=lambda k: -(k[2].get('score') or -1)))
    routed_count, deep_dives = hazir, []
    if queue:
        with database() as db:
            db.execute('BEGIN IMMEDIATE')
            queue, kapanan = _sirala(db, queue, ref)
            for event_id, ev, verdict in kapanan:  # model çağrılmaz; fırsatsa Fırsatlar'a düşer, gerisi kasada durur
                _deliver_route(db, {'event_key': 'ev:' + event_id, **ev, 'body': ev.get('body') or ''}, _route_row(db, event_id),
                               posts_left=0, pitches_left=0, platform='', now=ref)
                record_radar_log(db, source_kind='tasari_radar', source_room='Tasarı', headline=ev['title'], url=ev['url'], meczup_verdict='routed',
                                 meczup_note=verdict['note'], target_rooms=verdict['rooms'], now_iso=now_iso)
            routed_count += len(kapanan)

    for event_id, ev, verdict in queue[:slots]:
        if stop is not None and stop.is_set():
            break
        routed_count += 1
        signal_findings, signal_lessons, notes = 0, 0, []
        meczup_sesi.oku(database, event_id, ev, fetcher=fetch_fn, now=ref)  # önce haberin kendisi
        for target_room in verdict['rooms'] or ['Tasarı']:
            if stop is not None and stop.is_set():
                break
            dd = deep_research_for_room(
                database, target_room, ev['title'], source_url=ev['url'], event=event_id,
                excerpt=ev.get('body') or '', work=verdict.get('work') or '',
                fetcher=fetch_fn, free_model_call=free_model_call, now=ref, stop=stop,
            )
            deep_dives.append(dd)
            signal_findings += int(dd.get('findings') or 0)
            signal_lessons += int(dd.get('lessons_created') or 0)
            if dd.get('note'):
                notes.append(f"{_room_display_name(target_room)}: {dd['note']}")
        with database() as db:
            if notes or not callable(free_model_call):
                db.execute("UPDATE research_routes SET deep=?, state='derinlesti', updated=? WHERE event=? AND state='bekliyor'",
                           ('\n'.join(notes)[:2400], now_iso, event_id))
            record_radar_log(
                db, source_kind='tasari_radar', source_room='Tasarı', headline=ev['title'], url=ev['url'],
                meczup_verdict='routed', meczup_note=verdict['note'], target_rooms=verdict['rooms'],
                findings_count=signal_findings, lessons_count=signal_lessons, now_iso=now_iso,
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
        'error': err if not items else '',
        'model_calls': usage['calls'] + int(synth.get('model_calls') or 0),
        'model_capped': usage['capped'] or bool(synth.get('model_capped')),
        **{k: v for k, v in synth.items() if k in ('posts_created', 'pitches_created', 'lessons_created', 'skills_proposed', 'opportunities_created')},
    }


_LIVE_RESEARCH_ROOMS = {'Tasarı', 'analysis', 'marketing', 'finance', 'mail'}
_LIVE_RESEARCH_CUES = (
    'güncel', 'guncel', 'trend', 'araştır', 'arastir', 'yarışma', 'yarisma',
    'festival', 'piyasa', 'haber', 'gündem', 'gundem', '2026', '2027', 'çağrı', 'cagri', 'ödül', 'odul',
)


def wants_live_research(room, goal_text, stage_focus=''):
    """Bu iş güncel haber ister mi: araştırma/strateji odası ya da talimatta güncellik ipucu (0 token)."""
    low = f"{goal_text} {stage_focus}".lower().replace('i\u0307', 'i')
    return room in _LIVE_RESEARCH_ROOMS or any(c in low for c in _LIVE_RESEARCH_CUES)


def live_task_research_brief(db, room, agent, goal_text, stage_focus='', *, fetcher=None, now=None):
    """On-demand $0 live web grounding during real task execution (L23: ``bilgi_kasasi.ise_basla``, odanın
    yürütücüsünde; işi başlatan istekte ve yazma kilidinde değil).
    Triggers for research/strategy rooms or when goal asks for current/live info.
    Silently returns [] when offline or when external network is mocked/unavailable."""
    import re
    import studio_automation
    if not wants_live_research(room, goal_text, stage_focus):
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

    # A4 (ADR-031): yalnız Atölye'nin kendi taramasına söylenen söz; "şunu araştır" iştir, "tarafından" sohbettir.
    import anlama
    if not anlama.tarama_mi(raw_msg, oda=scope_room in studio.ROOMS, oda_adi=bool(_extract_rooms_from_text(raw_msg))):
        return None

    has_interval = bool(re.search(r'\b([1-9][0-9]?)\s*(saat|saatte|dk|dakika|dakikada)\b', low))
    has_toggle_off = bool(re.search(r'\b(kapat|durdur|duraklat|pasif yap|kapalı yap)', low))
    has_toggle_on = bool(re.search(r'\b(aç|ac|açık|acik|başlat|baslat|aktif yap|devam et)\b', low)) and not has_toggle_off
    has_scan_now = any(
        w in low for w in (
            'şimdi', 'simdi', 'hemen', 'anlık', 'anlik', 'tara', 'araştırma yap', 'arastirma yap',
            'araştırsın', 'arastirsin', 'çalıştır', 'calistir',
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
            actions_done.append(f"Araştırmacı’nın taraması güncellendi ({state_txt} · {saved['interval_minutes']} dk).")

    # 2. L21 (soru 3): odalar sürekli taramaz; süre ya da aç/kapat isteğine dürüst tek cümle (ayar değişmez).
    room_setting_asked = (
        (has_interval and not re.search(r'\b\d{1,2}\s*(dk|dakika|dakikada)\b', low))
        or ((has_toggle_off or (has_toggle_on and not has_scan_now)) and not radar_mentioned)
    )
    if room_setting_asked and not radar_mentioned:
        actions_done.append(
            'Odalar artık kendi başına sürekli taramıyor: taramayı Tasarı Odası’nda Araştırmacı yapıyor, bulguyu '
            'Meczup’un seçtiği oda bir kez derinleştiriyor; oda bir işte gerekince o iş için arıyor. '
            'Bir odanın şimdi bakmasını istersen “… şimdi tarasın” demen yeter.')

    # 3. Instant scan (Tasarı radar, topic deep dive, specific 1..N rooms, or all rooms)
    should_scan_now = has_scan_now and not (has_toggle_off or (has_interval and not any(w in low for w in ('şimdi', 'simdi', 'hemen', 'anlık', 'anlik'))))
    if should_scan_now:
        # Check for explicit topic after colon or quotes ("Şu konuyu ilgili odalar şimdi araştırsın: ...")
        topic_match = re.search(r'[:«"]([^»"\n]{4,180})', raw_msg)
        explicit_topic = topic_match.group(1).strip(' "\'».,') if topic_match else ''

        all_rooms_asked = bool(re.search(r'\b(odalar|hepsi|hepiniz)', low))
        scan_targets = [] if all_rooms_asked else _extract_rooms_from_text(raw_msg) or (
            [scope_room] if scope_room in studio.ROOMS else [])
        if not explicit_topic and (radar_mentioned or not scan_targets):
            # 16 Aralık kararı: taramayı tek oda (Araştırmacı) yapar; oda söylenmediyse on oda taramaya çıkmaz.
            res = tasari_radar_cycle(
                database, force=True, fetcher=fetcher,
                free_model_call=free_model_call, model_call_by_tier=model_call_by_tier, root=root,
            )
            actions_done.append(
                f"Araştırmacı şimdi taradı: {res.get('signals', 0)} yeni haber, Meczup {res.get('filtered', 0)} tanesini "
                f"eledi, {res.get('routed', 0)} bulguyu ilgili odaya derinleştirmeye verdi."
            )
        elif explicit_topic:
            target_rooms = _extract_rooms_from_text(raw_msg.split(':')[0] if ':' in raw_msg else raw_msg)
            if not target_rooms:
                if scope_room in studio.ROOMS:
                    target_rooms = [scope_room]
                else:
                    with database() as db:
                        target_rooms = [r['room'] for r in route_topic_to_specialists(explicit_topic, db=db, max_rooms=3)]
            total_f, total_l, found_notes = 0, 0, []
            for rm in target_rooms:
                dd = deep_research_for_room(
                    database, rm, explicit_topic, fetcher=fetcher, free_model_call=free_model_call,
                )
                total_f += int(dd.get('findings') or 0)
                total_l += int(dd.get('lessons_created') or 0)
                if dd.get('note'):
                    found_notes.append(f"{_room_display_name(rm)}: {dd['note']}")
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
            # L21: sonuç (odanın bakışı) doğrudan sohbete; sayaç dökümü yok.
            actions_done.append(
                '\n'.join(found_notes) if found_notes else
                (f"{names} “{explicit_topic}” konusunda baktı; söyleyecek yeni bir şey bulamadı."
                 if callable(free_model_call) else 'Model bağlı değil; “' + explicit_topic + '” konusuna bağlanınca bakarız.')
            )
        else:
            scan_res = scan_room_open_research(
                database, rooms=scan_targets, force=True, fetcher=fetcher, free_model_call=free_model_call,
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
    db, *, headline, excerpt, url, route_info, platform, free_model_call=None, model_call_by_tier=None,
    specialist_core=None, decided_note='', platforms=None, geldigi='', now=None, haber=None,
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
    # L21: Araştırmacı'nın tek kararından gelen bulguyu oda zaten derinleştirdi; uzman özü odanın notudur,
    # Meczup yeniden süzmez (alaka sorulmaz), yalnız paylaşım metnini yazar.
    decided = specialist_core is not None
    specialist_core = specialist_core or f"{headline}" + (f" — {excerpt[:220]}" if excerpt else '')
    research_call = None if decided else free_model_call or (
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
    meczup_note = decided_note or f"{room_label} bulgusu Meczup çizgisiyle uyumlu; Tasarı ve Sosyal Medya hattına aktarıldı."
    tasari_frame = f"Tasarı çerçevesi: Konuyu sade ve düşündüren bir anlatı açısıyla sun; ilgili eser/seri bağlantısını zorlamadan kur."
    kurgu_angle = (
        f"Kurgu görsel yönü: {platform} için 9:16 {'kömür-amber ' if domain in sanat.SANAT_ALANI else ''}dikey sahne/kart hazırla."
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
    secilen = {'metinler': {}, 'susan': {}, 'neden': '', 'tur': ''}  # ADR-041: yeri Meczup seçer, her yerin kendi metni
    reviewed = False  # M5: Meczup süzgeci gerçekten (modelle) çalıştı mı

    konular = yer_secimi.acik_konular(db, now) if platforms else []
    synth_call = (
        (lambda p: model_call_by_tier('standard', p))
        if callable(model_call_by_tier)
        else free_model_call
    )
    haber = haber or meczup_sesi.Haber(headline + (f'\n{excerpt}' if excerpt else ''), 1, '')
    son = _son_sozler(db)
    ses = karakter.paylasim(headline, haber.metin, son) + _ses_defteri(db, '', route_info).lstrip('\n') + '\n'
    if callable(synth_call):
        prompt = (
            "Meczup’un gündem paylaşımını yazıyorsun. Atölye'nin açık işleri (yalnız bilgi, bağ kurmak zorunda değilsin): "
            f"{work_list}." + (f" İlkeler: {principles}." if principles else '') + "\n"
            f"Kaynak başlık: {headline}\nKaynak URL: {url}\n" + ('' if platforms else f"Hedef platform: {platform}\n") + meczup_sesi.istem(haber, etiket=url.startswith('https://x.com/search')) +
            (f"{room_label} odasının notu ({agent}; haber değil, bir görüş; metne taşımak zorunda değilsin): {specialist_core}\n" if specialist_core != headline else '')
            + ses + yer_secimi.ayni_istem(konular) + (
                "Meczup bu bulguyu zaten seçti; alaka puanı verme, yalnız paylaşımı hazırla.\n" if decided else
                RELEVANCE_RULE + f"Puan eşiği {RELEVANCE_MIN}; altındaysa keep=false döndür.\n") +
            "YALNIZCA geçerli JSON döndür: "
            + ('{' if decided else '{"alaka":7,"keep":true,"meczup_note":"Meczup neden seçti (1 cümle)",') +
            '"olay":"haberde kim, ne yaptı, nerede, ne zaman (bir cümle; yazmayanı ekleme)","tavir":"bu haber karşısında benim sözüm (bir cümle); yoksa boş bırak",'
            '"tasari_frame":"Tasarı yayın çerçevesi (1 cümle)",'
            '"kurgu_angle":"Görsel/Kurgu anlatım fikri (1 cümle)",' + ('"ayni_kart":0,' if konular else '') + (
                '"metinler":{' + ','.join(f'"{p}":…' for p in platforms) + '},"yer_nedeni":"…","konu_turu":"…"}\nPLATFORM METİNLERİ\n' + platform_metni.satirlar(platforms) + '\n'
                + platform_metni.KURAL + '\n' + yer_secimi.istem(db, platforms, geldigi=geldigi, now=now)
                if platforms else '"social_copy":"Hedef platforma hazır son paylaşım metni"}')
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
                    keep = decided or (parsed.get('keep', True) is not False and relevance is not None
                                       and relevance >= RELEVANCE_MIN)
                    if parsed.get('meczup_note') and not decided:
                        meczup_note = studio.clip(str(parsed['meczup_note']).strip(), 320)
                    if parsed.get('tasari_frame'):
                        tasari_frame = studio.clip(str(parsed['tasari_frame']).strip(), 320)
                    if parsed.get('kurgu_angle'):
                        kurgu_angle = studio.clip(str(parsed['kurgu_angle']).strip(), 320)
                    if parsed.get('social_copy'):
                        social_copy = str(parsed['social_copy']).strip()[:1800]
                    if platforms and not str(parsed.get('tavir', '-') or '').strip():
                        secilen['susan'] = {p: 'bu haber üzerine kendi sözüm yok' for p in platforms}
                    elif platforms:
                        secilen = {**yer_secimi.sec(db, {**parsed, 'metinler': parsed.get('metinler') or {}}, platforms, now), 'ayni': yer_secimi.ayni_kart(parsed, konular)}
                        if parsed.get('social_copy') and all(why == yer_secimi.CIKMADI for why in secilen['susan'].values()) and not secilen['metinler']:
                            secilen['metinler'] = {platforms[0]: yayin_plani.body_for(platforms[0], headline, social_copy)}
                            secilen['susan'].pop(platforms[0])
                        if keep and geldigi in platforms and secilen['susan'].get(geldigi) == yer_secimi.CIKMADI:
                            # L21: konu bu platformun gündeminden geldi; orada sözü olduğu seçilmişti, metni bir kez daha istenir.
                            own, _ = platform_metni.yaz(synth_call, [geldigi], headline, haber.metin, digerleri=secilen['metinler'], istendi=True, ses=ses)
                            if own:
                                secilen['metinler'] = {**own, **secilen['metinler']}
                                secilen['susan'].pop(geldigi)
                        if decided and not secilen['metinler'] and all(why == yer_secimi.CIKMADI for why in secilen['susan'].values()):
                            reviewed = False  # seçim okunamadı: sustu sayılmaz, 10 dakika sonra yeniden sorulur
                        if keep and secilen['metinler']:
                            gecen, kalan = meczup_sesi.son_hali(synth_call, secilen['metinler'], haber, ses=ses, uzun=meczup_sesi.uzunlar(parsed), son=son, konu=headline)
                            gecen = {p: bicim.koru(p, secilen['metinler'].get(p, ''), t) for p, t in gecen.items()}
                            secilen = {**secilen, 'metinler': gecen, 'susan': {**secilen['susan'], **kalan}, 'neden': secilen['neden'] if gecen else ''}
        except meczup_sesi.Okunamadi:
            reviewed = False  # denetlenmemiş metin karta çıkmaz; sonra yeniden denenir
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
        'secilen': secilen,
        'pipeline_trace': trace,
        'domain': domain,
    }


DELIVERY_RETRY = timedelta(minutes=10)


def _tek_kart(db, ev, pipe, skipped, *, uzman, work='', root=None, denetci=None):
    """Bir haberin paylaşımı: Meczup'un seçtiği yerler ve her birinin metni tek kartta. Hiçbir yerde sözü yoksa boş."""
    secilen = pipe['secilen']
    marker = f"agenda_event:{ev['event_key']}"
    silent = [*skipped, *secilen['susan'].items()]
    yayin_plani.note_skips(db, skipped, 'gundem')
    ayni = secilen.get('ayni')
    if ayni and not ayni['bekliyor']:  # ADR-080: bu konuda sözü onaylanmış; ikinci kart açılmaz
        silent, secilen = [('Gündem', f"bu konuda kart var: {ayni['title']}")], {**secilen, 'metinler': {}}
    if not secilen['metinler']:
        yer_secimi.sustu(db, marker, ev['title'], dict(silent))
        return []
    if ayni:
        for p, (text, fmt) in ayni['bekleyen'].items():  # yeni sözü olmayan yerdeki metin kaybolmaz
            if p not in secilen['metinler']:
                secilen['metinler'][p], secilen['bicimler'] = text, {**(secilen.get('bicimler') or {}), p: fmt}
        silent = [(p, why) for p, why in silent if p not in secilen['metinler']]
        secilen['neden'] = f"{secilen['neden']} “{studio.clip(ayni['title'], 80)}” ile aynı konu; ikisini bu kartta topladım.".strip()
    platforms = list(secilen['metinler'])
    pipe['pipeline_trace'][-1]['note'] = ('Platformlar: ' + ', '.join(platforms) + '.' + (
        ' Atlananlar: ' + '; '.join(f'{p} ({why})' for p, why in silent) + '.' if silent else ''))
    sensitivity, _ = autonomy_policy.detect_sensitivity(f"{ev['title']} {ev['body'][:600]}")
    made = generate_post(db, {
        'topic': (f"{ev['title']} ({studio.clip(ev['body'], 160)})" if ev['body'] else ev['title'])[:390],
        'title': studio.clip(ev['title'], 108), 'platforms': platforms, 'secilen': secilen,
        'uzman': {k: uzman[k] for k in ('room', 'agent', 'domain')}, 'source_kind': 'gundem_otomatik', 'sensitivity': sensitivity, 'work': work,
        'source_evidence': f"{marker} · {ev['url']}"[:495], 'pipeline_trace': pipe['pipeline_trace'],
    }, model_call=None, root=root, denetci=denetci).get('posts') or []
    if made and ayni:  # eski kartın yerini bu kart alır; ret sayılmaz, ders çıkmaz
        db.execute(f"UPDATE character_posts SET state='birlesti',updated=? WHERE {yer_secimi.ANAHTAR}=? AND state='pending_approval'", (studio.stamp(), ayni['kart']))
    return made


def _deliver_route(db, ev, route, *, posts_left, pitches_left, platform, free_model_call=None,
                   model_call_by_tier=None, root=None, now=None):
    """L21: derinleştirilmiş bulgu gideceği yere iner (ara rapor yok). Paylaşım → tek onay kartı (Meczup sesiyle,
    yeniden süzme yok); iş → ilgili eser yoksa bağımsız çalışma önerisi (eser varsa ders zaten yazıldı);
    gelişim → Esin Atlası (somut öneri toplu okumada Sonraki tur kutusuna düştü); fırsat sinyali → Fırsatlar. Model o an cevap vermezse 10 dk sonra yeniden denenir."""
    import hashlib
    ref = now or datetime.now(timezone.utc)
    out = {'posts': [], 'pitches': [], 'opportunities': 0}
    if route.get('tried') and datetime.fromisoformat(route['tried']) + DELIVERY_RETRY > ref:
        return out
    rooms = [r for r in route['rooms'] if r in studio.ROOMS] or ['Tasarı']
    room = (rooms if route['work'] else haber_odasi(f"{ev['title']} {ev['body'][:600]}", rooms))[0]
    prof = db.execute('SELECT agent, domain FROM character_room_research WHERE room=?', (room,)).fetchone()
    route_info = {'room': room, 'agent': prof['agent'] if prof else studio.ROOMS[room][0],
                  'domain': (prof['domain'] if prof else 'genel_gundem'), 'dedicated': True, 'used_core_triad': False}
    core = route['deep'] or ev['title']
    targets = route['targets']
    pending = False
    # B1 (İnşirah): yarım iş birikmişse yeni iş önerilmez; bulgunun öteki yerleri sürer, öneri masa boşalınca gelir. Günün öneri payı
    # dolduysa da sırasını bekler.
    import owner_waiting
    opportunity = _firsat_mi(db, ev)
    masa = 'is' in targets and not route['work'] and owner_waiting.oneri_dursun(db)
    held = masa or 'is' in targets and not route['work'] and pitches_left <= 0
    if held:
        if masa:
            owner_waiting.bekleyeni_hatirlat(db)
        if targets == ['is'] and not opportunity:
            return out
        targets = [t for t in targets if t != 'is']
    if _eskimis(ev.get('published'), ref):
        posts_left = 0
    if 'paylasim' in targets and posts_left > 0:
        # ADR-041: platformlar adaydır; Meczup sözü olan yeri seçer. Bu tür orada tutmadıysa (L10) o yer sorulmaz. Konunun
        # geldiği platform (kendi gündemi, L21) her zaman adaydır.
        import platform_gundem
        own = route.get('platform') or ''
        haber = meczup_sesi.haber(db, route['event'], ev)
        platforms, skipped = platform_gundem.choose(db, own)
        if not haber.metin:  # ne olduğunu bilmediği etikete söz söylemez
            yer_secimi.sustu(db, f"agenda_event:{ev['event_key']}", ev['title'], {own or 'Gündem': meczup_sesi.BULAMADIM})
            platforms = []
        if platform in platforms and own not in platforms:  # tek metin gelirse bağlı hesabın yeri
            platforms.insert(0, platforms.pop(platforms.index(platform)))
        pipe = None
        if platforms:
            pipe = _run_meczup_creative_pipeline(
                db, headline=ev['title'], excerpt=ev['body'], url=ev['url'], route_info=route_info,
                platform=platforms[0], platforms=platforms, free_model_call=free_model_call, model_call_by_tier=model_call_by_tier,
                specialist_core=core, decided_note=route['note'], geldigi=own if own in platforms else '', now=ref, haber=haber)
            pending = not pipe.get('reviewed')
    # A16: öneri de model ister; paylaşım yazılmadan önce sorulur (yarım teslim ve kilit olmaz).
    pitch, sig_key = None, 'agenda:' + hashlib.sha256((ev['event_key'] + '|' + ev['url']).encode()).hexdigest()[:24]
    if 'is' in targets and not route['work'] and pitches_left > 0 and not pending and not db.execute(
            'SELECT 1 FROM trend_project_pitches WHERE signal_key=?', (sig_key,)).fetchone():
        pitch = _compose_research_pitch(ev['title'], ev['body'], ev['url'], route_info, model_call=free_model_call)
        pending = not pitch.get('from_model')  # hiçbiri yazılmaz; yeniden denemede paylaşım iki kez açılmaz
    if 'paylasim' in targets and posts_left > 0:
        if pipe and pipe.get('reviewed') and not pending:
            out['posts'].extend(_tek_kart(db, ev, pipe, skipped, uzman=route_info, work=route['work'], root=root, denetci=free_model_call))
    if pitch and not pending:
        pid = studio.identifier()
        commentary = (f"{pitch['commentary']}\nMeczup süzgeci: {route['note']}\n"
                      f"Oda bakışı: {studio.clip(core, 600)}")[:1500]
        db.execute('INSERT INTO trend_project_pitches VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)', (
            pid, '', room, route_info['agent'], sig_key, pitch['title'], route_info['domain'],
            json.dumps([ev['url']], ensure_ascii=False), pitch['source_says'], commentary,
            json.dumps([f"{route_info['agent']} Araştırmacı'nın bulgusunu derinleştirdi."], ensure_ascii=False),
            json.dumps(['Dış yayın veya harcama olmadan yalnız iç araştırma/taslak üretir.'], ensure_ascii=False),
            0, pitch['option_a'], pitch['option_b'], 'A', 'pending', '', '', studio.stamp(), ''))
        out['pitches'].append(dict(db.execute('SELECT * FROM trend_project_pitches WHERE id=?', (pid,)).fetchone()))
    if opportunity:
        out['opportunities'] += _capture_opportunity(db, ev, route_info, route['note'], route['work'], ref)
    state = 'derinlesti' if pending or held else 'teslim'
    if held and not pending:  # öteki yerlere indi; yalnız öneri bekliyor
        db.execute("UPDATE research_routes SET targets=?, state=?, tried='', updated=? WHERE event=?",
                   (json.dumps(['is']), state, studio.stamp(), route['event']))
        return out
    db.execute('UPDATE research_routes SET state=?, tried=?, updated=? WHERE event=?',
               (state, ref.astimezone(timezone.utc).isoformat(timespec='microseconds'), studio.stamp(), route['event']))
    return out


def _capture_opportunity(db, ev, route_info, reason, work, ref):
    """Meczup'un "işine yarar" dediği yarışma/çağrı/fon haberi Fırsatlar'a (yarım kayıt kalmaz, hata yutulmaz)."""
    import opportunities as opp_mod
    today = ref.date().isoformat()
    try:
        source_date = datetime.fromisoformat(str(ev.get('published') or '')[:10]).date().isoformat()
    except ValueError:
        source_date = today
    body = ev['body'] if ev['body'] and ev['body'].strip() != ev['title'].strip() else ''
    db.execute('SAVEPOINT opp_capture')
    try:
        opp_mod.change(db, {
            'action': 'save', 'title': ev['title'][:155], 'url': ev['url'][:1950], 'checked': today,
            'source_date': source_date, 'due': opp_mod.son_gun(f"{ev['title']}. {body}", ref), 'note': body[:1400], 'work': work or '',
            'room': route_info['room'] if route_info['room'] in studio.ROOMS else 'analysis',
            'reason': reason or 'Meczup gündemde yarışma/çağrı/ödül sinyali yakaladı.',
            'proposed': 'Şartname, son tarih ve AI/telif koşullarını inceleyip uygun eser için başvuru brifi aç.',
            'signal_scope': 'Otomatik açık web / gündem taraması · ikincil kaynak teyidi gerekir.',
            'priority': 'incelemeye_deger',
            'eligibility_unknowns': 'Son başvuru tarihi, katılım ücreti, AI ve telif şartları orijinal kaynaktan teyit edilmeli.',
        })
        db.execute('RELEASE opp_capture')
        return 1
    except Exception as exc:
        db.execute('ROLLBACK TO opp_capture')
        db.execute('RELEASE opp_capture')
        try:
            import error_log
            error_log.record_exception(db, exc, origin='server', location='gündem · fırsat yakalama')
        except Exception:
            pass
        return 0


_GUNDEM_TURU = threading.Lock()


def agenda_research_cycle(database, **options):
    """Aynı anda tek gündem turu: arka plan turu ve elle başlatılan tur aynı haberi iki kez işlemez (ikinci tur birincinin yazdığını
    görür). Süren tur çok uzarsa bu tur boş döner; bir dakika sonra yenisi gelir."""
    if not _GUNDEM_TURU.acquire(timeout=GUNDEM_BEKLE):
        return {'posts_created': 0, 'pitches_created': 0, 'opportunities_created': 0, 'lessons_created': 0, 'skills_proposed': 0,
                'posts': [], 'pitches': [], 'model_calls': 0, 'model_capped': False}
    try:
        return _agenda_research_cycle(database, **options)
    finally:
        _GUNDEM_TURU.release()


GUNDEM_BEKLE = 120


def _agenda_research_cycle(
    database,
    *,
    model_call_by_tier=None,
    free_model_call=None,
    now=None,
    root=None,
    max_posts_per_day=GUNLUK_KART,
    max_pitches_per_day=GUNLUK_ONERI,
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
    import platform_gundem
    import studio_automation

    with database() as db:
        # A16: bulgudan bulguya geçerken yazılanlar kaydedilir; modele sorulurken kilit tutulmaz.
        research_model_call = _unlocked(db, research_model_call)
        tier_call = _unlocked(db, model_call_by_tier)
        candidates = []
        if db.execute("SELECT 1 FROM sqlite_master WHERE name='source_events'").fetchone():
            # Teslim sırasındaki bulgu (en eskisi önce) araya kaç haber girerse girsin sırasını korur.
            for row in db.execute(
                "SELECT e.* FROM source_events e JOIN research_routes r ON r.event=e.id WHERE r.state='derinlesti' ORDER BY r.created"
            ).fetchall() + db.execute(
                "SELECT * FROM source_events WHERE id NOT IN (SELECT event FROM research_routes WHERE state='derinlesti') ORDER BY updated DESC LIMIT 30"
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

        has_pitches_table = bool(db.execute("SELECT 1 FROM sqlite_master WHERE name='trend_project_pitches'").fetchone())
        # 8. madde: önce masadakiler; bu haberler sonradan da paylaşılmaz (gündem eskir)
        posts_left, pitches_left, held = _bos_yer(db, ref, max_posts_per_day, max_pitches_per_day)
        posts_today, pitches_today = max_posts_per_day - posts_left, max_pitches_per_day - pitches_left
        has_opps_table = bool(db.execute("SELECT 1 FROM sqlite_master WHERE name='opportunities'").fetchone())
        lessons_this_cycle = 0

        for ev in candidates:
            text_blob = f"{ev['title']} {ev['body'][:600]}"
            # L21 (soru 3): Araştırmacı'nın tek kararından gelen bulgu yeniden süzülmez; oda derinleştirdiyse
            # gideceği yere iner (paylaşım, iş, Atölye'nin gelişimi), derinleştirme bekliyorsa sırasını bekler.
            routed = _route_row(db, ev['event_key'][3:]) if ev['event_key'].startswith('ev:') else None
            if routed:
                if routed['state'] == 'derinlesti':
                    delivered = _deliver_route(
                        db, ev, routed, posts_left=max_posts_per_day - posts_today,
                        pitches_left=(max_pitches_per_day - pitches_today) if has_pitches_table else 0,
                        platform=default_plat, free_model_call=research_model_call,
                        model_call_by_tier=tier_call, root=root, now=ref)
                    posts_today = max_posts_per_day if delivered['posts'] and ret_dersi.birikti(db) else posts_today + int(bool(delivered['posts']))
                    pitches_today += len(delivered['pitches'])
                    for key in ('posts', 'pitches'):
                        result[key + '_created'] += len(delivered[key])
                        result[key].extend(delivered[key])
                    result['opportunities_created'] += delivered['opportunities']
                continue
            if posts_today >= max_posts_per_day and pitches_today >= max_pitches_per_day and lessons_this_cycle >= 4:
                break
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
                and not yer_secimi.susuldu(db, post_marker)
            )
            sig_key = 'agenda:' + hashlib.sha256((ev['event_key'] + '|' + ev['url']).encode()).hexdigest()[:24]
            # M24 (sahip, 6 Aralık: seçenek b): bağımsız öneri yalnız adı geçen esere bağlanır; yoksa eserden
            # bağımsız açılır, onaylanınca kendi araştırma eseri olur. Model yoksa hiç açılmaz (`reviewed`).
            pitch_work_id = target_work['id'] if target_work else ''
            need_pitch = (
                has_pitches_table and not held
                and pitches_today < max_pitches_per_day
                and not db.execute(
                    'SELECT 1 FROM trend_project_pitches WHERE signal_key=?', (sig_key,),
                ).fetchone()
            )
            pipe = pitch = None
            # M6: Meczup her kaynağı bir kez okur. Süzgecin elediği kaynak önceden her turda (dakikada bir)
            # yeniden modele gidiyordu; modele ulaşılamadıysa en erken 10 dakika sonra yeniden denenir.
            # Fed duyurusunun kaydı yoktur; okunduğu kendi anahtarıyla tutulur (yoksa her turda yeniden soruluyordu).
            source_event = ev['event_key'].removeprefix('ev:')
            if source_event and not studio_automation.needs_read(db, source_event, ref.isoformat()):
                need_post = need_pitch = False
            if need_post or need_pitch:
                platforms, skipped = platform_gundem.choose(db) if need_post else ([], [])
                if default_plat in platforms:
                    platforms.insert(0, platforms.pop(platforms.index(default_plat)))
                pipe = _run_meczup_creative_pipeline(
                    db,
                    headline=ev['title'],
                    excerpt=ev['body'],
                    url=ev['url'],
                    route_info=route_info,
                    platform=default_plat,
                    platforms=platforms,
                    free_model_call=research_model_call,
                    model_call_by_tier=tier_call,
                    now=ref,
                    haber=meczup_sesi.haber(db, ev['event_key'], ev),
                )
                if need_pitch and pipe['keep'] and pipe.get('reviewed'):  # A16: bu bulgunun bütün soruları yazmadan önce
                    pitch = _compose_research_pitch(ev['title'], ev['body'], ev['url'], route_info,
                                                    model_call=research_model_call)
                if source_event and pipe.get('attempted'):  # hiç model çağrılamadıysa deneme sayılmaz
                    studio_automation.record_read(db, source_event, pipe.get('reviewed'), pipe.get('keep'),
                                                  pipe.get('meczup_note', ''), ref.isoformat())

            # A) Multi-room publishing post (`Uzman Oda → Meczup → Tasarı & Kurgu → Sosyal Medya`) -> Bugün & Phone approvals
            # M5: Meczup süzgeci (model) çalışmadıysa paylaşım taslağı da bağımsız öneri de açılmaz — haber
            # başlığı kalıp metinle sahibe "Meczup süzgecinden geçti" diye gelmez.
            if need_post and pipe and pipe['keep'] and pipe.get('reviewed'):
                made = _tek_kart(db, ev, pipe, skipped, uzman=route_info, work=target_work['id'] if target_work else '', root=root, denetci=research_model_call)
                if made:
                    posts_today = max_posts_per_day if ret_dersi.birikti(db) else posts_today + 1
                    result['posts_created'] += len(made)
                    result['posts'].extend(made)

            # B) Independent specialist + Tasarı & Kurgu creative/study proposal -> trend_project_pitches -> Bugün & Phone
            if pitch:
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
                            'due': opp_mod.son_gun(f"{ev['title']}. {body}"),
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
    cards = yer_secimi.kartlar(db)  # haber başına tek onay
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
        'cards': cards,
        'pending_count': len(cards),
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
