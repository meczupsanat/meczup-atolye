"""L10 (K6, K12) · "paylaş": hangi platforma, ne yayımlanır (sahip, 16 Aralık 2026; 0 token).

Tur 2'de bir deneme yazısı YouTube, X ve Instagram'a verildi (sabit liste); Tur 4'te yayın metni zincirin iç özeti
("Ne oldu: 1 aşama tamamlandı… Önerim A"), dosyası eserin en yeni ham MP4'ü oldu. Sahip: "yazıyı neden YouTube'a
yollasın?"; "varsayılan bütün platformlar, uymuyorsa platform ajanının verisiyle atla"; "şablon değil".

Bu yüzden kural sabit bir cevap değil, bir refleks:

* **Başlangıç davranışı.** Yayına işin kendi çıktısı gider: sonucun metni (son odanın teslimi, Meczup'un ek satırları
  değil) ve bu işin ürettiği video/görsel (eserin başka dosyaları değil). Varsayılan bütün platformlar; her birine o
  platformun yapısına göre hazırlanır (X tek gönderi ≤280, Instagram/TikTok altyazı, YouTube başlık + açıklama).
  Biçimi uymayan platform atlanır: video yoksa YouTube ve TikTok, görsel ya da video yoksa Instagram.
* **Ölçme.** Her gönderinin içerik türü kaydedilir; tepkisi platform ajanlarının ölçümünden (M21-c,
  ``social_post_reads``) okunur.
* **Kendini değiştirme.** Bir platformda aynı türden son üç ölçülmüş gönderi o platformun olağan tepkisinin üçte
  birinin altında kaldıysa o tür orada atlanır; her beş atlamada bir yeniden denenir (öğrenme kapanmaz).

Sahip platform adı söylerse ("X'te paylaş") o geçerli; yalnız biçim kuralı uygulanır. Ürün yoksa (sonuç boş ya da hiçbir
platforma uymuyor) paylaşıma verilmez; Meczup nedenini tek satırla söyler.
"""
from __future__ import annotations

import json
import re

import workspace_tools as studio

VIDEO = ('.mp4', '.webm', '.mov', '.m4v')
IMAGE = ('.jpg', '.jpeg', '.png', '.webp', '.gif')
AUDIO = ('.mp3', '.wav', '.m4a', '.ogg', '.flac', '.aac')
LIMITS = {'X': 280, 'Threads': 500, 'Instagram': 2200, 'TikTok': 2200, 'YouTube': 5000, 'Facebook': 3800}
# B7: kendi hesabı bağlıysa ve ayarı açıksa platformdur; X'in ya da Instagram'ın kopyası değil.
IKINCI = {'Threads': 'threads', 'Facebook': 'facebook'}
NEEDS = {'YouTube': ('video',), 'TikTok': ('video',), 'Instagram': ('video', 'image'),
         'X': ('video', 'image', 'text'), 'Threads': ('text',), 'Facebook': ('video', 'image', 'text')}
NEED_WORDS = {('video',): 'video gerekir', ('video', 'image'): 'görsel ya da video gerekir',
              ('text',): 'oraya yalnız yazı gönderebiliyorum'}
DATIVE = {'YouTube': 'YouTube’a', 'Instagram': 'Instagram’a', 'TikTok': 'TikTok’a', 'X': 'X’e',
          'Threads': 'Threads’e', 'Facebook': 'Facebook’a'}
KIND_WORDS = {'video': 'bir video', 'image': 'bir görsel', 'audio': 'bir ses kaydı', 'text': 'bir yazı'}
WEAK_WINDOW = 3          # aynı türden son kaç ölçülmüş gönderiye bakılır
WEAK_RATIO = 1 / 3       # platformun olağan tepkisine oranla "tutmadı" eşiği
BASELINE_POSTS = 20      # platformun olağan tepkisi bu kadar gönderinin ortancası
EXPLORE_EVERY = 5        # atlanan tür her bu kadar atlamada bir yeniden denenir


class NothingToShare(ValueError):
    """Paylaşılacak ürün yok ya da hiçbir platforma uymuyor; iş onaylanmaz, gönderi açılmaz."""


def initialize(db):
    db.execute("""CREATE TABLE IF NOT EXISTS share_platform_choices(
        publication TEXT PRIMARY KEY, platform TEXT NOT NULL, kind TEXT NOT NULL, work TEXT NOT NULL,
        created TEXT NOT NULL)""")
    db.execute("""CREATE TABLE IF NOT EXISTS share_platform_skips(
        platform TEXT NOT NULL, kind TEXT NOT NULL, skipped INTEGER NOT NULL DEFAULT 0,
        PRIMARY KEY(platform, kind))""")


def _has(db, table):
    return bool(db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (table,)).fetchone())


def _media_kind(name):
    low = str(name or '').lower()
    return 'video' if low.endswith(VIDEO) else 'image' if low.endswith(IMAGE) else 'audio' if low.endswith(AUDIO) else ''


def product(db, root, run_id, round_no):
    """İşin kendi çıktısı: {'text', 'media': [{'asset','name','kind'}], 'kind'} (kind: video/image/audio/text/'')."""
    import chain_keeper
    import personal_runtime
    chain_keeper.initialize(db)
    run = db.execute('SELECT goal,work FROM personal_runs WHERE id=?', (run_id,)).fetchone()
    if not run:
        return {'text': '', 'media': [], 'kind': ''}
    row = db.execute('SELECT text,content FROM chain_results WHERE run=? AND round=?',
                     (run_id, int(round_no or 1))).fetchone()
    if not row and root is not None:
        chain_keeper.capture(db, root, run_id, round_no)
        row = db.execute('SELECT text,content FROM chain_results WHERE run=? AND round=?',
                         (run_id, int(round_no or 1))).fetchone()
    text = (row['content'] or row['text']) if row else ''
    import cizim
    import hazir_video
    if cizim.is_notu(text) or hazir_video.is_notu(text):  # K1: "kapağı çizdim (1280×720, JPEG)…" sahibe yazılmış nottur; çizim işinin metni yoktur
        text = ''
    media, seen = [], set()
    import kendi_kurgu  # L17: Flow işinin çıktısı kurgulanan klip (tek tek sahne klipleri değil)
    film = kendi_kurgu.media(db, run_id)
    if film:
        media.append(film)
        seen.add(film['asset'])
    positions = [r[0] for r in db.execute('SELECT position FROM autonomous_goal_steps WHERE goal=? ORDER BY position',
                                          (run['goal'],))] if _has(db, 'autonomous_goal_steps') else []
    for pos in positions:
        for out in personal_runtime.stage_outputs(db, run_id, pos):
            asset, kind = str(out.get('asset') or ''), _media_kind(out.get('name'))
            if not kind or asset in seen:
                continue
            if not db.execute('SELECT 1 FROM assets WHERE id=? AND work=? AND url IS NULL', (asset, run['work'])).fetchone():
                continue
            if root is not None and not (root / asset).is_file():
                continue
            seen.add(asset)
            media.append({'asset': asset, 'name': str(out.get('name')), 'kind': kind})
    kinds = {m['kind'] for m in media}
    kind = next((k for k in ('video', 'image', 'audio') if k in kinds), 'text' if text.strip() else '')
    return {'text': text, 'media': media, 'kind': kind}


def _plain(text):
    text = re.sub(r'^\s*#{1,6}(?:\s+|$)', '', str(text or ''), flags=re.M)
    text = text.replace('**', '').replace('__', '')
    return re.sub(r'\n{3,}', '\n\n', text).strip()


def body_for(platform, title, text):
    """Platformun yapısına göre metin: X tek gönderi (≤280, cümle sınırında), ötekiler kendi sınırında."""
    body = _plain(text) or str(title or '')
    limit = LIMITS.get(platform, 2200)
    if len(body) <= limit:
        return body
    cut = body[:limit - 1]
    end = max(cut.rfind('. '), cut.rfind('! '), cut.rfind('? '), cut.rfind('\n'))
    if end >= limit // 3:
        return cut[:end + 1].rstrip()
    return cut.rsplit(' ', 1)[0].rstrip(' ,;:') + '…'


def _sade(text):
    """Karşılaştırmak için: etiket, noktalama ve büyük harf düşer."""
    import anlama
    return re.findall(r'\w+', anlama.kucuk(re.sub(r'#\w+|https?://\S+', ' ', str(text or ''))).replace('ı', 'i'))


def kopya_mi(a, b):
    """İki platform metni aynı yazı mı: aynısı, kısaltılmışı ya da ucuna bir şey eklenmişi."""
    from difflib import SequenceMatcher
    a, b = sorted((_sade(a), _sade(b)), key=len)
    if not a:
        return a == b
    if a == b:
        return True
    if len(a) < 4:
        return False
    same = sum(m.size for m in SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks() if m.size >= 3 or m.size == len(a))
    return same >= .8 * len(a)


def acik(db, platform):
    """Threads ya da Facebook'a gidilebilir mi: hesabı bağlı, ayarı açık."""
    import dis_servisler
    return dis_servisler.mirror_enabled(db, IKINCI[platform]) and dis_servisler._target_ready(db, IKINCI[platform])


def hepsi(db):
    """"Paylaş" denen işin varsayılan platformları; Meczup'un kendi paylaşımında adaylar (``yer_secimi``)."""
    return [*studio.PLATFORMS, *(p for p in IKINCI if acik(db, p))]


def saglayici(platform):
    import social_accounts
    return social_accounts.PROVIDER_BY_PLATFORM.get(platform, '')


def bagli(db):
    """Hesabı bağlı platformlar."""
    import social_accounts
    if not _has(db, 'social_accounts'):
        return []
    return [p for p in hepsi(db) if p in IKINCI or saglayici(p) and social_accounts.resolve_account_for_room(db, saglayici(p), '')]


def kartlik(db):
    """K4: Meczup'un kendi paylaşım kartının adayları: Atölye'nin kendisinin yayımlayabileceği yerler. TikTok ve YouTube yalnız video alır;
    kartın videosu FFmpeg olan cihazda yapılır. Instagram'a görsel de gider (ADR-078). Öyle bir yer yoksa bağlı olanlar, hiç hesap bağlı değilse hepsi (sahip elle paylaşır)."""
    import bicim
    import shutil
    own = bagli(db)
    return [p for p in own if 'text' in NEEDS[p] or shutil.which('ffmpeg') or p == 'Instagram' and bicim.instagram_gorsel(db)] or own or hepsi(db)


def _engagement(metrics):
    try:
        data = json.loads(metrics) if isinstance(metrics, str) else dict(metrics or {})
    except ValueError:
        return None
    values = [data.get(k) for k in ('likes', 'comments', 'shares', 'saves')]
    values = [int(v) for v in values if isinstance(v, (int, float))]
    return sum(values) if values else None


def _latest_reads(db, platform):
    """Platformdaki ölçülmüş gönderiler (en yeni önce): [(publication, kind, engagement)]."""
    if not (_has(db, 'social_post_reads') and _has(db, 'publication')):
        return []
    rows = db.execute("""SELECT p.id, c.kind, r.metrics FROM publication p
        JOIN social_post_reads r ON r.publication=p.id
        LEFT JOIN share_platform_choices c ON c.publication=p.id
        WHERE p.platform=? AND r.read_at=(SELECT MAX(read_at) FROM social_post_reads x WHERE x.publication=p.id)
        ORDER BY p.due DESC LIMIT ?""", (platform, BASELINE_POSTS)).fetchall()
    out = []
    for row in rows:
        value = _engagement(row['metrics'])
        if value is not None:
            out.append((row['id'], row['kind'] or '', value))
    return out


def weak(db, platform, kind):
    """Bu tür bu platformda tutmadı mı (son üç ölçülmüş gönderisi platformun olağanının üçte birinin altında)?"""
    initialize(db)
    reads = _latest_reads(db, platform)
    if len(reads) < WEAK_WINDOW + 1:
        return False
    values = sorted(v for _, _, v in reads)
    median = values[len(values) // 2]
    mine = [v for _, k, v in reads if k == kind][:WEAK_WINDOW]
    if median <= 0 or len(mine) < WEAK_WINDOW:
        return False
    if not all(v < median * WEAK_RATIO for v in mine):
        return False
    row = db.execute('SELECT skipped FROM share_platform_skips WHERE platform=? AND kind=?', (platform, kind)).fetchone()
    return bool(not row or (row['skipped'] + 1) % EXPLORE_EVERY)


def _pick(media, wanted):
    return next((m['asset'] for kind in ('video', 'image') if kind in wanted for m in media if m['kind'] == kind), None)


def plan(db, root, run_id, round_no, *, requested=None, title='', modelsiz=False):
    """Gönderiler: {'kind', 'entries': [{'platform','body','asset'}], 'eksik', 'skipped': [(platform, neden)], 'refusal'}.

    B7: işin metni bir yere ancak olduğu gibi sığıyorsa ve başka yere gitmiyorsa aynen gider (tek platform; birden çoksa X). Ötekilerin
    kendi metni ``platform_metni``'nden gelir; henüz yazılmamış olanlar ``eksik``'tir (``body`` None). ``modelsiz``: yazacak model
    yok; metin sığdığı ilk yere gider, ötekiler atlanır."""
    initialize(db)
    found = product(db, root, run_id, round_no)
    kind = found['kind']
    names = {p.lower(): p for p in (*studio.PLATFORMS, *IKINCI)}
    linked = bagli(db)
    asked = [names[str(p).strip().lower()] for p in requested or [] if str(p).strip().lower() in names]
    candidates = list(dict.fromkeys(asked)) or hepsi(db)
    entries, skipped = [], []
    if not kind:
        return {'kind': '', 'entries': [], 'skipped': [], 'eksik': [],
                'refusal': 'Paylaşacak bir şey yok: bu işten yayımlanacak metin ya da dosya çıkmadı.'}
    text = found['text'].strip()
    have = {m['kind'] for m in found['media']} | ({'text'} if text else set())
    import platform_metni
    own = platform_metni.oku(db, run_id, round_no)
    import bicim
    for platform in candidates:
        need = NEEDS[platform]
        ciz = platform == 'Instagram' and bool(text) and not have & set(need) and bicim.instagram_gorsel(db)  # ADR-078: yazının görselini Atölye çizer
        if platform in IKINCI and not acik(db, platform):
            skipped.append((platform, 'hesabı bağlı değil ya da Bağlantılar’da kapalı'))
        elif not have & set(need) and not ciz:
            skipped.append((platform, NEED_WORDS.get(need, 'uygun biçim yok')))
        elif not asked and linked and platform not in linked:  # K4: adını söylerse elle paylaşmak üzere hazırlanır
            skipped.append((platform, 'hesabı bağlı değil'))
        elif not asked and weak(db, platform, kind):
            skipped.append((platform, f'son {WEAK_WINDOW} {kind_word(kind)} gönderin orada tutmadı'))
        elif not asked and (own.get(platform) or {}).get('neden'):
            skipped.append((platform, own[platform]['neden']))
        else:
            entries.append({'platform': platform, 'body': (own.get(platform) or {}).get('metin') or None,
                            'asset': _pick(found['media'], need), 'ciz': ciz})
    whole = _plain(text) or str(title or '')
    own_words = text and _sade(text) != _sade(title)  # yalnız adı olan iş (klip) ve çizim metin sayılmaz; model yokken de adı metin diye gitmez
    fits = [e for e in entries if e['body'] is None and own_words and len(whole) <= LIMITS[e['platform']]]
    aynen = fits[:1] if len(entries) == 1 or modelsiz and not any(e['body'] for e in entries) \
        else [e for e in fits if e['platform'] == 'X']
    for entry in aynen:
        entry.update(body=whole, aynen=True)
    refusal = ''
    if not entries:
        refusal = ('Bunu paylaşıma vermedim: ' + ', '.join(f'{DATIVE.get(p, p)} {why}' for p, why in skipped)
                   + f'; elimdeki {KIND_WORDS.get(kind, "bir iş")}.')
    return {'kind': kind, 'entries': entries, 'skipped': skipped, 'refusal': refusal, 'metin': found['text'], 'altyazi': _ekrandaki_soz(db, run_id),
            'eksik': [e['platform'] for e in entries if e['body'] is None]}


def _ekrandaki_soz(db, run):
    """C10b: videoya basılan sözler (satır satır); kitap kapısı paylaşımda bunları da sayar."""
    if not db.execute("SELECT 1 FROM sqlite_master WHERE name='kendi_kurgu'").fetchone():
        return ''
    row = db.execute('SELECT board,work FROM kendi_kurgu WHERE run=? ORDER BY updated DESC LIMIT 1', (run,)).fetchone()
    if not row:
        return ''
    import cinecode_studio
    import kelime_altyazi
    try:
        return kelime_altyazi.tum_metin(cinecode_studio.get_storyboard(db, row['work'], row['board']))
    except ValueError:
        return ''


def kind_word(kind):
    return {'video': 'video', 'image': 'görsel', 'audio': 'ses', 'text': 'yazı'}.get(kind, 'iş')


def skipped_line(skipped):
    """'YouTube ve TikTok’a vermedim: video gerekir.' — atlananlar nedenlerine göre tek satır."""
    if not skipped:
        return ''
    groups = {}
    for platform, why in skipped:
        groups.setdefault(why, []).append(platform)
    parts = []
    for why, plats in groups.items():
        last = DATIVE.get(plats[-1], plats[-1])
        names = (', '.join(plats[:-1]) + ' ve ' + last) if len(plats) > 1 else last
        parts.append(f'{names} vermedim: {why}')
    return ' ' + '; '.join(parts) + '.'


def record(db, publication, platform, kind, work):
    """Ölçme: gönderinin içerik türü (tepkisi sonra social_post_reads'ten okunur)."""
    initialize(db)
    db.execute('INSERT OR REPLACE INTO share_platform_choices VALUES(?,?,?,?,?)',
               (publication, platform, kind, work or '', studio.stamp()))
    db.execute('UPDATE share_platform_skips SET skipped=0 WHERE platform=? AND kind=?', (platform, kind))


def note_skips(db, skipped, kind):
    """Öğrenilmiş atlama sayılır; her EXPLORE_EVERY atlamada bir yeniden denenir."""
    initialize(db)
    for platform, why in skipped:
        if 'tutmadı' in why:
            db.execute('INSERT INTO share_platform_skips VALUES(?,?,1) ON CONFLICT(platform,kind) '
                       'DO UPDATE SET skipped=skipped+1', (platform, kind))
