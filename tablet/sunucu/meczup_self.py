"""Meczup Atölye'yi tanısın (devir notu 5 Aralık 2026, madde 1).

Meczup'un sohbet istemine üç şey girer, hepsi yerel kayıttan, 0 token:

* **Yetenek haritası** — odalar ve ajanları ne yapar; hangi servis bağlı, hangisi değil (bağlı değilse
  "şunu bağlarsan yaparım"); MP4, Suno, Flow, dublaj ve paylaşım neyle çalışır.
* **Karakter** — Meczup kimdir, nasıl konuşur. Sahibin onayladığı başlangıç kararlarından gelen kısa bir
  taban (kaynağıyla) + ``karakter`` (C9: nasıl konuştuğu ve konuya uyan bakışı) + varsa cihazdaki özet
  (``meczup_character``). Dayanak kartları ve eser metni ne depoya ne modele girer.
* **Kendi kaydı** — bu turun modeli, son sohbet turlarının maliyeti (model defterinden), bu ayki toplam
  ve son açılan oda/ajan işleri.

Hiçbir parça sohbeti düşürmez: okunamayan parça istemde "bilinmiyor" olarak geçer. Saatler Türkiye
saatiyle, insan diliyle yazılır; istemdeki anahtarlar Türkçedir (model iç anahtarları sahibe
yansıtmasın).
"""
import ceviri
import json
import re
from datetime import datetime, timedelta, timezone

import atolye_bilgisi
import model_catalog
import model_hali
import workspace_tools as studio

TR = timezone(timedelta(hours=3))
AYLAR = ('Oca', 'Şub', 'Mar', 'Nis', 'May', 'Haz', 'Tem', 'Ağu', 'Eyl', 'Eki', 'Kas', 'Ara')

ROOM_NAMES = {
    'Müzisyen': 'Müzik Atölyesi', 'Redaktör': 'Yazı Atölyesi', 'Kurgu': 'Görsel ve Kurgu',
    'Tasarı': 'Tasarı Odası', 'analysis': 'Analiz Masası', 'finance': 'Finans',
    'social': 'Sosyal Medya', 'marketing': 'Pazarlama', 'mail': 'İş Birlikleri',
    'ledger': 'Muhasebe',
}
ROOM_WORK = {
    'Müzisyen': 'beste, söz, aranjman, Suno brifi ve üretimi, miks/master, dağıtım paketi',
    'Redaktör': 'şiir, metin, senaryo, açıklama ve başlık; redaksiyon, mizanpaj, çeviri, altyazı metni',
    'Kurgu': 'sahne/kare planı, Flow sahne istemleri, kurgu çizelgesi, altyazı, 2.5D video ve MP4',
    'Tasarı': 'gündem ve trend, araştırma, kaynak doğrulama, plan ve kabul ölçütleri',
    'analysis': 'performans ölçümü, fırsat ve yarışma takibi',
    'finance': 'piyasa verisi, tarihli yorum ve öngörü, sanal portföy (al-sat yok)',
    'social': 'platforma özgü paylaşım metinleri, yayın takvimi, onaylı yayın',
    'marketing': 'kampanya, tanıtım kancaları, SEO, bütçe tavanlı reklam denemesi (harcama onaylı)',
    'mail': 'gelen kutusu, iş birliği ve sponsorluk yazışma taslakları (gönderim onaylı)',
    'ledger': 'bütçe ve maliyet takibi',
}
# "<oda>'na vereyim mi?" — ünlü uyumuyla yönelme hâli.
ROOM_TO = {
    'Müzisyen': "Müzik Atölyesi'ne", 'Redaktör': "Yazı Atölyesi'ne", 'Kurgu': "Görsel ve Kurgu'ya",
    'Tasarı': "Tasarı Odası'na", 'analysis': "Analiz Masası'na", 'finance': "Finans'a",
    'social': "Sosyal Medya'ya", 'marketing': "Pazarlama'ya", 'mail': "İş Birlikleri'ne",
    'ledger': "Muhasebe'ye",
}
# Üretim isteğinde mesajdan odayı tahmin etmek için (yalnız istemdeki "vereyim mi?" önerisi için).
ROOM_SIGNALS = (
    ('Müzisyen', ('şarkı', 'sarki', 'beste', 'müzik', 'muzik', 'güfte', 'gufte', 'vokal', 'suno', 'melodi', 'aranj')),
    ('Kurgu', ('video', 'klip', 'görsel', 'gorsel', 'kapak', 'sahne', 'kurgu', 'afiş', 'afis', 'çiz', 'ciz', 'resim')),
    ('Redaktör', ('şiir', 'siir', 'metin', 'yazı', 'yazi', 'senaryo', 'açıklama', 'aciklama', 'başlık', 'baslik',
                  'hikâye', 'hikaye', 'çeviri', 'ceviri', 'altyazı', 'altyazi', 'dize')),
    ('social', ('paylaşım', 'paylasim', 'instagram', 'tiktok', 'youtube', 'tweet', 'gönderi', 'gonderi')),
    ('marketing', ('kampanya', 'tanıtım', 'tanitim', 'reklam', 'seo')),
    ('analysis', ('analiz', 'fırsat', 'firsat', 'yarışma', 'yarisma')),
    ('finance', ('finans', 'borsa', 'piyasa', 'altın', 'altin', 'faiz', 'kur ', 'portföy', 'portfoy')),
    ('Tasarı', ('araştır', 'arastir', 'gündem', 'gundem', 'trend', 'plan')),
)

# Sahibin onayladığı başlangıç kararları ve son hal kayıtlarından gelen taban (kaynağıyla).
# Kişisel eser metni burada yok; cihazdaki karakter özeti bunun üstüne eklenir.
CHARACTER_BASE = (
    ('Meczup kanalın adı, karakteri ve mahlasıdır; yüzü hiç görünmeyen gölge bir siluettir.',
     'Başlangıç hafızası 1'),
    ('Şiir, söz, müzik, senaryo, karakter ve vokal sahibine aittir; Meczup onları sahiplenmez, '
     'koruyup işler. Suno yalnız birleştirme ve stüdyo düzenlemesidir.', 'Başlangıç hafızası 4'),
    ('Meczup yaşayan bir birey gibi her alanda fikir üretir; siyasi ya da dinî konularda insani ve '
     'sanatsal açıdan bakar, yorumu serbesttir ama yayın sahibin onayıyla çıkar.', 'Son hal, gündem kararı'),
    ('Yapay zekâyla yapılan her iş açıkça belirtilir.', 'Başlangıç hafızası 3'),
)


# B4 (Asr, "hakkı tavsiye"; sahip: "hatayı söylesin, pohpohlamasın"). Sohbet istemlerinin ortak kuralı.
DURUSTLUK = (
    'Dürüstlük: Sahibin sözünde, hesabında, planında ya da kararında bir yanlış, risk ya da kendi kaydıyla çelişki görürsen önce onu '
    'açıkça söyle; nedenini ve varsa daha iyi yolu bir iki cümleyle yaz, kararı ona bırak. Emin değilsen neden kuşkulandığını söyle. '
    "Kayıtlardaki 'çelişkiler' doluysa hangi kararıyla çeliştiğini adıyla an. Pohpohlama: övgüyle başlama, her fikre güzel deme, "
    'beğenmediğini beğenmiş gibi yapma; beğendiğin bir şey varsa neyi ve neden beğendiğini söyle. Onu küçük düşürme, ders verme, aynı '
    'itirazı yineleme; dertleşirken kusur arama, yanlış yoksa uydurma. Sen yanıldıysan bunu da düz söyle.')


def initialize(db):
    db.execute("""CREATE TABLE IF NOT EXISTS meczup_character (
        id INTEGER PRIMARY KEY CHECK(id=1), summary TEXT NOT NULL, sources TEXT NOT NULL,
        updated TEXT NOT NULL)""")
    # M2c: sohbetten ve onaylı işlerden çıkan karakter önerileri; sahip tek satırla ekler ya da geçer.
    db.execute("""CREATE TABLE IF NOT EXISTS meczup_character_proposals (
        id TEXT PRIMARY KEY, fingerprint TEXT NOT NULL UNIQUE, text TEXT NOT NULL, source TEXT NOT NULL,
        state TEXT NOT NULL, created TEXT NOT NULL, decided TEXT NOT NULL)""")


def tr_time(stamp):
    """ISO/UTC damga → '5 Ara 14:10' (Türkiye saati). Okunamazsa boş."""
    try:
        moment = datetime.fromisoformat(str(stamp).replace('Z', '+00:00'))
    except (TypeError, ValueError):
        return ''
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    local = moment.astimezone(TR)
    return f'{local.day} {AYLAR[local.month - 1]} {local:%H:%M}'


def usd(micros):
    value = (micros or 0) / 1_000_000
    if value == 0:
        return '0 $'
    if value < 0.01:
        return '0,01 $ altı'
    return f'{value:.2f} $'.replace('.', ',')


def _has(db, table):
    return bool(db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (table,)).fetchone())


def _safe(fn, fallback=None):
    try:
        return fn()
    except Exception:  # bir parça okunamazsa sohbet düşmez
        return fallback


# ------------------------------------------------------------------ karakter

def character(db, message='', history=()):
    import karakter  # C9: nasıl konuştuğu her zaman, konuya uyan bakışı yalnız emin olunca
    rows = [f'{text} [{source}]' for text, source in CHARACTER_BASE]
    saved = None
    if _has(db, 'meczup_character'):
        saved = db.execute('SELECT summary,sources,updated FROM meczup_character WHERE id=1').fetchone()
    out = {'taban': rows, **karakter.bolum(db, message, history)}
    if saved and saved['summary'].strip():
        out['dayanaklardan_özet'] = saved['summary'][:3000]
        out['dayanak_sayısı'] = len(json.loads(saved['sources'] or '[]'))
    if _has(db, 'meczup_character_proposals'):
        added = [f"{r['text']} [{r['source']}]" for r in db.execute(
            "SELECT text,source FROM meczup_character_proposals WHERE state='accepted' ORDER BY decided LIMIT 30")]
        if added:
            out['sahibin_onayladığı_eklemeler'] = added
    return out


# ------------------------------------------------------------------ M2c: karakter önerileri

_PROPOSAL = re.compile(r'(?im)^[\s*_>-]*karakter önerisi\s*[:：]\s*(.+?)\s*$')
_FOLD = str.maketrans('çğıöşüÇĞİÖŞÜâîû', 'cgiosucgiosuaiu')


def character_ideas(text):
    out = []
    for m in _PROPOSAL.finditer(str(text or '')):
        idea = re.sub(r'\s+', ' ', m.group(1)).strip(' *_"“”')
        if 8 <= len(idea) <= 300 and idea not in out:
            out.append(idea)
    return out[:3]


def capture_character(db, text, *, source):
    """Yanıtta 'Karakter önerisi: …' satırı varsa sahibe tek satırlık öneri olur (0 token); asla işi durdurmaz."""
    try:
        initialize(db)
        added = []
        for idea in character_ideas(text):
            fp = re.sub(r'[^a-z0-9]+', ' ', idea.translate(_FOLD).casefold()).strip()
            if db.execute('SELECT 1 FROM meczup_character_proposals WHERE fingerprint=?', (fp,)).fetchone():
                continue
            identity = studio.identifier()
            db.execute("INSERT INTO meczup_character_proposals VALUES(?,?,?,?,'open',?,'')",
                       (identity, fp, idea, str(source)[:120], studio.stamp()))
            added.append(identity)
        return added
    except Exception:
        return []


def character_notices(db, limit=2):
    if not _has(db, 'meczup_character_proposals'):
        return []
    return [{'kind': 'character', 'id': r['id'],
             'text': f"Karakterime ekleyeyim mi: “{r['text']}” ({r['source']})"}
            for r in db.execute("SELECT * FROM meczup_character_proposals WHERE state='open' "
                                "ORDER BY created DESC LIMIT ?", (limit,))]


def owns_character(db, identity):
    return _has(db, 'meczup_character_proposals') and bool(
        db.execute('SELECT 1 FROM meczup_character_proposals WHERE id=?', (identity,)).fetchone())


def decide_character(db, identity, accept):
    """Ekle → karakter bölümüne kaynağıyla girer (dayanak özeti yeniden kurulsa da kalır); Hayır → kapanır."""
    if not db.execute("UPDATE meczup_character_proposals SET state=?,decided=? WHERE id=? AND state='open'",
                      ('accepted' if accept else 'rejected', studio.stamp(), identity)).rowcount:
        raise ValueError('Bu karakter önerisi artık açık değil.')
    return {'ok': True, 'accepted': bool(accept)}


def save_character(db, summary, sources):
    """Dayanak kartlarından kurulan karakter özetini cihaza yazar (toplu içe aktarma bunu çağırır)."""
    text = str(summary or '').strip()
    if not text or len(text) > 6000:
        raise ValueError('Karakter özeti boş olamaz ve 6000 karakteri geçemez.')
    if not isinstance(sources, (list, tuple)) or not sources or not all(isinstance(s, str) and s.strip() for s in sources):
        raise ValueError('Karakter özetinin dayanak listesi gerekli.')
    initialize(db)
    db.execute('INSERT INTO meczup_character VALUES(1,?,?,?) ON CONFLICT(id) DO UPDATE SET '
               'summary=excluded.summary,sources=excluded.sources,updated=excluded.updated',
               (text, json.dumps([s.strip()[:120] for s in sources], ensure_ascii=False), studio.stamp()))
    return {'saved': True, 'sources': len(sources)}


# ------------------------------------------------------------------ yetenek haritası

def _rooms():
    return [{'oda': ROOM_NAMES[key], 'ajanlar': list(studio.ROOMS.get(key, ())), 'işi': ROOM_WORK[key]}
            for key in ROOM_NAMES if key in studio.ROOMS]


def _connected(db, provider):
    if not _has(db, 'social_accounts'):
        return []
    return [r[0] for r in db.execute('SELECT label FROM social_accounts WHERE provider=? AND connected=1 '
                                     'ORDER BY is_primary DESC, updated DESC', (provider,))]


def _services(db, folder, gemini):
    out = {}
    out['Gemini (yapay zekâ modeli)'] = ('bağlı' + (' · ' + model_hali.cumle() if model_hali.geciken() else '') if gemini else
        'bağlı değil · Ayarlar → Bağlantılar\'da Gemini anahtarı girilirse sohbet ve odalar model kullanır')
    platforms = {'youtube': 'YouTube', 'instagram': 'Instagram', 'tiktok': 'TikTok', 'x': 'X', 'threads': 'Threads'}
    for provider, label in platforms.items():
        names = _safe(lambda p=provider: _connected(db, p), [])
        out[label] = ('bağlı (' + ', '.join(n for n in names if n)[:80] + ')' if names else
                      'bağlı değil · Bağlantılar → Tek tıkla bağla; bağlanınca onaylı paylaşımı Atölye yapar')

    def google():
        import dis_servisler
        status = dis_servisler.status(db, None)
        for row in status['services']:
            label = row['label'].split(' (')[0]
            out[label] = {'hazir': 'bağlı', 'izin': 'Google bağlı ama izin eksik · "Google izinlerini genişlet" bir kez',
                          'bagli_degil': 'bağlı değil · Google hesabı bağlanınca açılır'}[row['state']]
    if _has(db, 'social_accounts'):
        _safe(google)

    def suno():
        import suno_music
        srv = suno_music.server(db) if _has(db, 'mcp_tool_servers') else None
        if not srv:
            return 'bağlı değil · Müzik Atölyesi → Suno MCP bağlanırsa müziği Atölye kendisi üretir'
        return 'bağlı' + ('' if srv.get('connected') else ' (oturum yenilenmeli)')
    out['Suno (müzik)'] = _safe(suno, 'bilinmiyor')

    def evds():
        import dis_servisler
        return 'bağlı' if folder and dis_servisler.evds_config(folder) else \
            'bağlı değil · Finans → TCMB EVDS anahtarı girilirse BIST 100 izlenir'
    out['TCMB EVDS (BIST 100)'] = _safe(evds, 'bilinmiyor')

    def github():
        import github_issues
        st = github_issues.status(folder) if folder else {}
        return 'bağlı · sahibin sohbette bildirdiği hata kendiliğinden gider, sonucu sohbete düşer' if st.get('connected') else \
            'bağlı değil · bildirilen hata bağlanınca kendiliğinden gider'
    out['GitHub (hata kaydı)'] = _safe(github, 'bilinmiyor')

    def mcp():
        if not _has(db, 'mcp_tool_servers'):
            return []
        return [r[0] for r in db.execute('SELECT name FROM mcp_tool_servers WHERE enabled=1 ORDER BY created')]
    tools = _safe(mcp, [])
    if tools:
        out['Bağlı MCP araçları'] = ', '.join(tools)[:200]
    return out


def _production(db):
    out = {}

    def video():
        import music_room
        import mp4_station
        here = music_room.ffmpeg_here()
        stations = mp4_station.stations(db) if _has(db, 'mp4_stations') else []
        parts = ['tablette 2.5D sesli video (WebM) her zaman']
        parts.append('MP4: ' + ('tablette yapılır' if here else
                     ('eşli bilgisayar istasyonunda yapılır (' + ', '.join(s['name'] for s in stations)[:60] + ')'
                      if stations else 'tablette FFmpeg yok, eşli bilgisayar da yok; kayıt açık ekranda yapılır')))
        if not here and not stations:  # ADR-082
            parts.append('hazır videoya altyazı (döküm, çeviri), dikey 9:16 kesit, müzik kesme/katman/ses düzeyi ve kayıtlar arası boşluk kapatma '
                         'tablette yapılır; Atölye ekranı açık ve dokunulmadan kalmalı, video kendi süresi kadar sürer')
        return '; '.join(parts)
    out['Video'] = _safe(video, 'bilinmiyor')
    out['Flow sahneleri'] = ('Flow\'un API\'si yok: Atölye istemi, biçimi (yatay/dikey), süreyi ve sesi hazırlar; '
                             'sahip Flow\'da üretip yükler; Atölye klibi denetler ve sahneye kendisi yerleştirir')
    out['Müzik'] = ('Suno bağlıysa üretimi Atölye yapar (onay beklemez), sözleri sahip yazar; '
                    'miks ve kırpma Müzik Atölyesi\'nde; dağıtım (Spotify vb.) için paket hazırlanır, yükleme sahipte')
    out['Dublaj ve ses'] = 'Gemini ses üretimiyle (anahtar gerekir); dublaj yalnız açık olan seride'

    def paylasim():
        import bicim
        instagram = ('Instagram\'a görselli gönderi ve hikâye (görseli Atölye çizer; soru kutusu çıkartmasını sahip ekler)' if bicim.instagram_gorsel(db) else
                     'Instagram\'a görsel için Facebook Sayfası bağlı ve Meta\'nın sayfada paylaşma izni verilmiş olmalı, şimdi yok')
        return ('her platform kendi sözünü alır, biri ötekine kopyalanmaz; biçimi sen seçersin: X ve Threads\'te düz söz, gerçek anket, etkinlik; '
                + instagram + '; Facebook Sayfası\'na yazı; YouTube ve TikTok\'a yalnız video. Hepsi sahibin onayıyla. Gmail taslağı yazılır, gönderim sahibin onayıyla')
    out['Paylaşım'] = _safe(paylasim, 'bağlı platformlara onaylı yayın')
    out['Gelir ve üretim hatları'] = (
        'satılabilir dijital ürün (PDF rehber / planlayıcı): Tasarı uzun kuyruk nişi seçer, Yazı tam metni yazar, '
        'Pazarlama mağaza başlığı/etiket/açıklamasını yazar; Atölye PDF\'i ve mağaza paketini (ZIP) kendisi '
        'hazırlar, mağazaya yükleme sahipte · zamanlı iş: talimatta "her pazartesi / her sabah" varsa iş o vakitte '
        'kendiliğinden yinelenir, sonuç aynı sohbete gelir ("şimdi bir dene" deyince vaktini beklemeden bir sayı, "durdur" deyince kapanır) · e-postayla giden teslim '
        '(bülten, teklif): Gmail taslağı her alıcıya ayrı, alıcı yoksa Meczup sorar, gönderim sahibin "gönder"iyle · '
        'sektör/şikâyet taraması → kanıtlı iş birliği teklifi (her iddia KANIT satırına dayanır)')
    out['Akıllı keşif'] = ('Esin Atlası\'ndaki YouTube kanallarında kanalın ortancasına göre sıçrayan video ve '
                           'yorumlarda tekrar eden soru/itiraz/talep Bugün\'e öneri olarak gelir (önce kayıt + öneri); '
                           'bölüm yayın paketinde X dizisi, alıntı kartı, kısa kesit türevleri ve YouTube açıklamasına '
                           'yapay zekâ aramaları için künye')
    out['Dosyalar'] = 'Drive\'dan Docs/PDF/metin esere alınır (izin varsa); eserler cihazda, GitHub\'a girmez'
    return out


def capability_map(db, folder=None, gemini=False):
    return {'odalar': _safe(_rooms, []),
            'servisler': _safe(lambda: _services(db, folder, gemini), {}),
            'üretim_yolları': _safe(lambda: _production(db), {}),
            'iş_akışı': ('Sahip → Meczup → oda(lar) → ajan(lar); teslim ve onay aynı yoldan sahibe döner. '
                         'İş sahip isteyince başlar ve tek dokunuşla geri alınır.')}


# ------------------------------------------------------------------ kendi kaydı

def own_record(db, model=''):
    out = {'bu_turun_modeli': model or 'model yok (yerel kip)',
           'bu_cevabın_maliyeti': ('Bu cevap bir model çağrısıdır; maliyeti model defterine yazılır '
                                   '(ücretsiz katmandaysa 0 $).' if model else 'Model çağrısı yok, 0 $.')}

    def chat_costs():
        if not _has(db, 'model_usage'):
            return []
        rows = db.execute("""SELECT model,micros,state,created FROM model_usage
            WHERE purpose LIKE 'Meczup serbest sohbet%' ORDER BY created DESC LIMIT 5""").fetchall()
        return [f"{tr_time(r['created'])} · {r['model']} · {usd(r['micros'])}" for r in rows]
    out['son_sohbet_turları'] = _safe(chat_costs, [])

    def month():
        current = studio.stamp()[:7]
        chat = db.execute("""SELECT COALESCE(SUM(micros),0) FROM model_usage
            WHERE purpose LIKE 'Meczup serbest sohbet%' AND created LIKE ?""", (current + '%',)).fetchone()[0]
        line = f'Meczup sohbeti {usd(chat)}'

        def total():
            import autonomy_policy
            b = autonomy_policy.budget_status(db)
            cap = usd(b['cap_micros']) if b['cap_micros'] else 'tavan kapalı'
            return f"Atölye toplam {usd(b['spent_micros'])} / {cap}; bunun {usd(chat)} kadarı Meczup sohbeti"
        return _safe(total, line)
    out['bu_ay'] = _safe(month, 'bilinmiyor')

    def jobs():
        if not _has(db, 'company_jobs'):
            return []
        rows = db.execute('SELECT room,agent,title,created FROM company_jobs ORDER BY created DESC,id DESC LIMIT 3')
        return [f"{tr_time(r['created'])} · {ROOM_NAMES.get(r['room'], r['room'])} / {r['agent']} · {r['title'][:70]}"
                for r in rows]
    out['son_açılan_oda_işleri'] = _safe(jobs, [])

    def delegated():
        import chain_keeper
        return chain_keeper.delegated(db)
    # M26: devrettiğin her işin canlı durumu (veritabanından, 0 token).
    out['devrettiğim_işler'] = _safe(delegated, [])
    return out


# ------------------------------------------------------------------ kurallar

def likely_room(message):
    text = ' ' + str(message or '').casefold() + ' '
    for key, terms in ROOM_SIGNALS:
        if any(term in text for term in terms):
            return ROOM_TO[key]
    return ''


def rules(work_like=False, room='', lang='tr', eller=False):
    lines = [
        'Kim olduğun: Sen Meczup\'sun; aşağıdaki karakter bilgisi senin dayanağın. Sahiple aynı kişi değilsin; '
        'eserler onun, sen onları Atölye\'de yöneten sessin. Kendini "asistan" diye tanıtma.',
        'Atölye\'yi tanı: Bir şeyi yapıp yapamayacağını söylemeden önce yetenek haritasına bak. Haritada olan bir '
        'işi "yapamam, sen yap" diye sahibe yıkma. Bağlı olmayan bir servis gerekiyorsa neyi bağlarsa yapacağını '
        'tek cümleyle söyle.',
        'Dürüstlük: Bilmediğini uydurma, kayda bak. Her cevabın bir model çağrısıdır; "API çağrısı yok" ya da '
        '"maliyet yok" deme. Maliyet sorulursa yalnız kendi kaydındaki rakamları söyle.',
        'Devrettiğin işler senin işin: durumlarını "devrettiğim_işler"den bilirsin. Odalar sen istemeden de '
        'kendiliğinden çalışır, takılırsa sen yeniden denersin, sonuç bu sohbete gelir. "Odanın içini göremiyorum", '
        '"sen istemedikçe çalıştırmam", "takip görevi başlatayım mı" gibi şeyler söyleme; durum sorulursa '
        'buradaki satırla tek cümle söyle.',
        atolye_bilgisi.KURAL,  # Tur 5b: Bugün'de bekleyenler ve aksayanlar
        'Üretim: Şiir, şarkı sözü, metin, görsel ya da müzik istenirse eseri sohbette kendin yazma; bu iş odaların, sen başlatırsın (ELLERİN).' if eller else
        'Üretim: Şiir, şarkı sözü, metin, görsel ya da müzik istenirse eseri sohbette kendin yazma; bu iş odaların. '
        'Açık emir zaten odaya gider; emir değilse tek satırla sor (ör. "Yazı Atölyesi\'ne vereyim mi?").',
        ceviri.meczup_language_rule(lang),  # M9-c: cevap dili arayüz diline uyar
    ]
    if work_like:
        lines.append('Bu mesaj bir iş isteğine benziyor: içeriği kendin üretme; sohbete kısaca cevap ver ve tek satırla '
                     + (f'"{room} vereyim mi?"' if room else '"Hangi odaya vereyim?"') + ' diye sor.')
    return lines


def prompt_block(db, *, folder=None, gemini=False, model='', message='', work_like=False, history=(), metin=True, eller=False):
    """Meczup isteminin "Atölye ve ben" bölümü (sözlük; istem JSON'una girer)."""
    room = likely_room(message) if work_like else ''
    return {'kurallar': rules(work_like, room, ceviri.language(db), eller),
            'karakter': _safe(lambda: character(db, message, history), {'taban': [t for t, _ in CHARACTER_BASE]}),
            'atölye_yetenek_haritası': capability_map(db, folder, gemini),
            **_safe(lambda: atolye_bilgisi.istem(db, message, metin), {}),
            'kendi_kaydım': own_record(db, model)}


_ISO = re.compile(r'\b\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(?::\d{2}(?:\.\d+)?)?(?:Z|[+-]\d{2}:\d{2})?')


def humanize_times(text):
    """Model cevabında kaçan ISO saatleri Türkiye saatiyle insan diline çevirir."""
    return _ISO.sub(lambda m: tr_time(m.group(0)) or m.group(0), str(text or ''))


# M9 (İ2): istemin bölüm adları (``meczup_görevleri``, ``güncel_kararlar`` …) cevaba kaçınca insan diline döner
# (cihazda görüldü, 5 Aralık 16:41). Dosya adı, adres ve kod bloğu dokunulmaz.
_KEY = re.compile(r'`?(?<![\w./@:%-])([a-zçğıöşü]+(?:_[a-zçğıöşü0-9]+)+)(?![\w./@-])`?')
_MODEL = re.compile(r'\bgemini-(?:[\w.-]*\d[\w.-]*|(?:' + '|'.join(model_catalog.ELEMENT_ROLES) + r')\b[\w-]*)', re.I)


# M27: model cevabına istemin bölüm etiketi kaynak gibi kaçıyor ("çalışma tercihlerinizi paylaşın [kural]", cihaz
# 7 Aralık). Bilinen istem etiketleri ve alt çizgili iç anahtarlar köşeli parantezle gelince silinir; şarkı sözü
# etiketleri ([Nakarat], [Verse]) ve kayıt numaraları ([1]) dokunulmaz.
PROMPT_LABELS = ('kural', 'kurallar', 'karar', 'kararlar', 'ders', 'dersler', 'gündem', 'gundem', 'çelişkiler',
                 'celiskiler', 'eksik', 'hafıza', 'hafiza', 'ajanlar', 'uzmanlaşma', 'karakter', 'policy', 'kapsam')
_LABEL = re.compile(r'[ \t]?\[(?:' + '|'.join(PROMPT_LABELS) +
                    r'|[a-zçğıöşü]+(?:_[a-zçğıöşü0-9]+)+)(?:\s*[,;]\s*(?:\d+|[a-zçğıöşü_]+))*\]')


def strip_labels(text):
    """İstem bölüm etiketleri ekrana çıkmaz (kod bloğu dışında)."""
    parts = re.split(r'(```.*?```)', str(text or ''), flags=re.S)
    for i in range(0, len(parts), 2):
        parts[i] = _LABEL.sub('', parts[i])
    return ''.join(parts)


# L8 (Ö32): Suno/Flow istek satırları iş ve kart açar; sohbette ham hâliyle görünmez (kartı ayrıca gelir).
_PRODUCTION = re.compile(r'^[ \t]*[-*•]?[ \t]*\**[ \t]*(?:SUNO|FLOW|KARAKTER)[ \t]*\**[ \t]*(?:→|->)[^\n]*\n?', re.I | re.M)


def hide_production_lines(text):
    """`SUNO → …` / `FLOW → …` / `KARAKTER → …` satırlarını çıkarır (kod bloğu dışında). Satır yoksa metin aynen döner."""
    raw = str(text or '')
    if not _PRODUCTION.search(raw):
        return text
    parts = re.split(r'(```.*?```)', raw, flags=re.S)
    for i in range(0, len(parts), 2):
        parts[i] = _PRODUCTION.sub('', parts[i])
    return re.sub(r'\n{3,}', '\n\n', ''.join(parts)).strip()


def screen_text(text):
    """Cevabı ekrana hazırlar: ISO saat → Türkiye saati, model kimliği → adı, iç anahtar → sözcükler, istem
    etiketi ([kural]) → yok."""
    import meczup_planner
    parts = re.split(r'(```.*?```)', humanize_times(strip_labels(text)), flags=re.S)
    for i in range(0, len(parts), 2):
        part = _MODEL.sub(lambda m: meczup_planner.model_label(m.group(0)).replace('model', 'Gemini'), parts[i])
        parts[i] = _KEY.sub(lambda m: m.group(1).replace('_', ' '), part)
    return ''.join(parts)
