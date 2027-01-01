"""ADR-078 · Paylaşımın biçimini de Meczup seçer: yazı, anket, etkinlik, görsel, hikâye (0 ek çağrı).

Sahip (16 Aralık 2026: "platformların kendi işleyişlerine göre içerik üretmeliyiz"; 1 Ocak 2027: içerik "bazen oylama, etkinlik de
olabilir"). Seçim ``yer_secimi``'nin aynı çağrısındadır; burada yalnız biçimin ne olduğu, metinde nasıl durduğu ve nereye nasıl
gittiği vardır. Sıra ya da sayı kuralı yoktur.

* **Anket** metnin kendisindedir: soru, altında 2–4 "- seçenek". Sahip ne görüyorsa o çıkar; metni düzeltirse anket de düzelir.
  X ve Threads'te gerçek anket açılır; koşulu tutmayan metin düz yazı olarak gider ve kartta anket yazmaz.
* **Etkinlik** takipçiyi sahibin adına çağırır: güven verilmiş olsa da hep sahibe sorulur.
* **Instagram görseli ve hikâyesi.** Meta fotoğrafı cihazdan almaz, açık bir adresten çeker. Görsel önce sahibin kendi Facebook
  Sayfası'na yayımlanmadan ve geçici olarak yüklenir, adresi oradan alınır. Soru kutusu (çıkartma) dışarıdan eklenemez: o hikâye
  sahibe elle paylaşmak üzere gelir.
"""
from __future__ import annotations

import json
import re

ANKET_YERI = ('X', 'Threads')
ANKET_DAKIKA = 1440
SECENEK_BOYU = 25
GORSEL, HIKAYE = 'instagram_gorsel', 'instagram_hikaye'
KIPLER = (GORSEL, HIKAYE)
DIKEY = ('hikaye', 'hikaye_soru')
# modelin sözü → kayıttaki biçim
ADLAR = {'X': {'yazi': 'kisa_fikir', 'anket': 'anket', 'etkinlik': 'etkinlik'},
         'Threads': {'yazi': 'sohbet', 'anket': 'anket', 'etkinlik': 'etkinlik'},
         'Instagram': {'gorsel': 'alinti_karti', 'hikaye': 'hikaye', 'soru': 'hikaye_soru', 'etkinlik': 'etkinlik', 'reels': 'reels'}}
ETIKET = {'hikaye': 'Hikâye · 24 saat kalır', 'hikaye_soru': 'Hikâye · soru kutusunu paylaşırken sen eklersin',
          'alinti_karti': 'Görselli gönderi', 'reels': 'Reels'}
_SECENEK = re.compile(r'^\s*[-•–]\s*(\S.*?)\s*$')


def _sade(text):
    import work_context
    return work_context.folded(str(text or '')).strip(' ."“”')


# ------------------------------------------------------------------ anket

def anket(platform, body):
    """Metin o platformda gerçek anket olarak açılabiliyorsa (soru, [seçenek]), yoksa None."""
    if platform not in ANKET_YERI:
        return None
    lines, options = str(body or '').rstrip().splitlines(), []
    while lines and _SECENEK.match(lines[-1]):
        options.insert(0, _SECENEK.match(lines.pop())[1])
    soru = '\n'.join(lines).strip()
    if not 2 <= len(options) <= 4 or not soru.endswith('?') or any(len(o) > SECENEK_BOYU for o in options) \
            or len({o.casefold() for o in options}) < len(options):
        return None
    return soru, options


def anket_metni(platform, soru, secenekler):
    """Soru ve seçenekler → paylaşım metni; anket kurulamıyorsa ''."""
    import yayin_plani
    options = [' '.join(str(o or '').split()).strip(' -•') for o in secenekler or [] if str(o or '').strip()][:4] if isinstance(secenekler, list) else []
    soru = str(soru or '').strip()
    soru = '\n'.join(line for line in soru.splitlines() if not _SECENEK.match(line)).strip()
    if soru and not soru.endswith('?'):
        soru = soru.rstrip('.… ') + '?'
    text = soru + '\n\n' + '\n'.join('- ' + o for o in options)
    return text if anket(platform, text) and len(text) <= yayin_plani.LIMITS[platform] else ''


def koru(platform, eski, yeni):
    """Denetimde yeniden yazılan anketin seçenekleri düşmez."""
    found = anket(platform, eski)
    return yeni if not found or anket(platform, yeni) else anket_metni(platform, yeni, found[1]) or eski


def gorsel_sozu(body, en_cok=190):
    """Görselin üstüne yazılacak söz: metnin ilk cümleleri; etiket, bağlantı ve kalanı açıklamada durur."""
    text = ' '.join(re.sub(r'https?://\S+|(?<!\w)#\w+', ' ', str(body or '')).split())
    out = ''
    for part in re.split(r'(?<=[.!?…])\s+', text):
        if out and len(out) + len(part) + 1 > en_cok:
            break
        out = f'{out} {part}'.strip()
    return out if len(out) <= en_cok * 2 else out[:en_cok * 2].rsplit(' ', 1)[0].rstrip(',;:') + '…'


def x_govdesi(body):
    found = anket('X', body)
    return {'text': found[0], 'poll': {'options': found[1], 'duration_minutes': ANKET_DAKIKA}} if found else {'text': body}


def threads_alanlari(body):
    found = anket('Threads', body)
    return {'text': found[0], 'poll_attachment': json.dumps(
        {'option_' + 'abcd'[n]: o for n, o in enumerate(found[1])}, ensure_ascii=False)} if found else {'text': body}


# ------------------------------------------------------------------ seçim

def _ffmpeg():
    import shutil
    return bool(shutil.which('ffmpeg'))


def instagram_gorsel(db):
    """Instagram'a görsel gidebiliyor mu: hesap, Facebook Sayfası ve oraya yükleme izni bağlı."""
    import social_accounts
    import yayin_plani
    if not yayin_plani._has(db, 'social_accounts'):
        return False
    row = db.execute("SELECT page_id FROM social_accounts WHERE provider='instagram' AND connected=1 ORDER BY is_primary DESC, updated DESC LIMIT 1").fetchone()
    return bool(row and row[0]) and 'pages_manage_posts' in social_accounts.granted_scopes(db, 'instagram')


def varsayilan(platform, bicim):
    """Biçim söylenmediyse: videosu yapılamayan cihazda Instagram'ın gönderisi görseldir."""
    return 'alinti_karti' if platform == 'Instagram' and bicim == 'reels' and not _ffmpeg() else bicim


_ANLAT = {
    'yazi': '"yazi": düz söz',
    'anket': '"anket": cevabını gerçekten merak ettiğin, insanların ayrı düşünebileceği bir soru; "metin" soruyla biter, "secenekler" 2–4 kısa söz '
             f'(her biri en çok {SECENEK_BOYU} harf)',
    'etkinlik': '"etkinlik": takipçiyi birlikte bir şeye çağırırsın (soru-cevap saati, bir cümleyi birlikte tamamlamak, aynı şarkıyı dinlemek…); '
                'sahibin adına gün ve saat sözü verme',
    'gorsel': '"gorsel": akışta kalan görselli gönderi',
    'hikaye': '"hikaye": bir gün görünüp giden kısa söz; "metin" görselin üstüne yazılır, en çok iki cümle',
    'soru': '"soru": hikâyede takipçiye açılan soru kutusu; "metin" yalnız sorudur',
    'reels': '"reels": dikey kısa video kartı'}


def istem(db, platforms):
    """Seçim kuralının biçim kısmı; seçilecek biçimi olmayan yerler için ''."""
    lines = []
    for p in platforms:
        names = [n for n in ADLAR.get(p, {}) if p != 'Instagram' or (_ffmpeg() if n == 'reels' else instagram_gorsel(db))]
        if len(names) > 1:
            lines.append(f'{p}: ' + ' · '.join(_ANLAT[n] for n in names))
    if not lines:
        return ''
    past = [f"{r['platform']} {_ad(r['platform'], r['format'])}" for r in db.execute(
        "SELECT platform,format FROM character_posts WHERE state!='rejected' ORDER BY created DESC,rowid DESC LIMIT 10")]
    return ('BİÇİMİ DE SEN SEÇ, her yere "bicim" olarak yaz. İnsan hep aynı biçimde konuşmaz: bazen söyler, bazen sorar, bazen çağırır. Konuya ve '
            'o yerdeki insana hangisi yakışıyorsa onu seç; sırf değişsin diye seçme. Ölüm, afet ve acı haberde anket ve etkinlik olmaz.\n'
            + '\n'.join(lines) + ('\nSon biçimlerin (yeniden eskiye): ' + ', '.join(past) + '.' if past else ''))


def _ad(platform, bicim):
    return next((n for n, f in ADLAR.get(platform, {}).items() if f == bicim), 'yazi')


def hazirla(inner):
    """Modelin {platform: {…}} cevabı → ({platform: biçim}, {platform: seçenekler}). Tanınmayan biçim düz yazıdır."""
    bicimler, secenekler = {}, {}
    for key, value in (inner or {}).items():
        platform = next((p for p in ADLAR if p.lower() == str(key).strip().lower()), '')
        if platform and isinstance(value, dict):
            bicim = ADLAR[platform].get(_sade(value.get('bicim')))
            if bicim:
                bicimler[platform] = bicim
            if bicim == 'anket':
                secenekler[platform] = value.get('secenekler')
    return bicimler, secenekler


def uygula(texts, bicimler, secenekler):
    """Anketin seçenekleri metne girer; kurulamayan anket düz söz olur."""
    for p in [p for p, b in bicimler.items() if b == 'anket' and p in texts]:
        made = anket_metni(p, texts[p], secenekler.get(p))
        if made:
            texts[p] = made
        else:
            del bicimler[p]
    return texts, {p: b for p, b in bicimler.items() if p in texts}


def etiket(platform, bicim, body):
    """Sahibin kartta gördüğü: bu metin orada ne olarak çıkacak ('' : düz gönderi)."""
    if anket(platform, body):
        return 'Anket · 1 gün açık kalır'
    if bicim == 'etkinlik':
        return 'Etkinlik · takipçiyi çağırıyor'
    return ETIKET.get(bicim, '') if platform == 'Instagram' else ''


# ------------------------------------------------------------------ Instagram görseli

def olcu(raw):
    """JPEG ya da PNG'nin (en, boy) ölçüsü; başka dosyada None."""
    import cizim
    if raw[:8] == b'\x89PNG\r\n\x1a\n' and len(raw) > 24:
        return int.from_bytes(raw[16:20], 'big'), int.from_bytes(raw[20:24], 'big')
    return cizim._jpeg_olcusu(raw)


def kip(db, root, asset, bicim=''):
    """Bu görsel Instagram'a hangi yoldan gider: yayın kipi ya da 'manual'. Henüz çizilmemiş kart biçimine göre sıraya girer."""
    if bicim == 'hikaye_soru' or not asset or not instagram_gorsel(db):
        return 'manual'
    if bicim in DIKEY:
        return HIKAYE
    path = root / asset if root is not None else None
    size = olcu(path.read_bytes()) if path and path.is_file() else None
    if not size:
        return GORSEL if bicim in ('alinti_karti', 'etkinlik') else 'manual'
    ratio = size[0] / size[1]
    return HIKAYE if ratio < .75 else GORSEL if ratio <= 1.91 else 'manual'


def instagram_basla(page, page_token, token, account, raw, caption, hikaye, *, call):
    """Görsel Sayfa'ya yayımlanmadan, geçici yüklenir; adresi Instagram'a verilir. Döner: kapsayıcının kimliği."""
    import dis_servisler
    from urllib.parse import urlencode, urlsplit
    png = raw[:4] == b'\x89PNG'
    body, kind = dis_servisler._multipart({'published': 'false', 'temporary': 'true'}, 'source', 'gorsel.png' if png else 'gorsel.jpg', raw,
                                          'image/png' if png else 'image/jpeg')
    photo = str(call('POST', dis_servisler.GRAPH + page + '/photos', page_token, body, headers={'Content-Type': kind}).get('id') or '')
    if not re.fullmatch(r'[0-9_]{1,64}', photo):
        raise ValueError('Görsel Facebook Sayfası’na yüklenemedi.')
    images = call('GET', dis_servisler.GRAPH + photo + '?' + urlencode({'fields': 'images'}), page_token).get('images') or []
    url = str((images[0] if images else {}).get('source') or '')
    target = urlsplit(url)
    if target.scheme != 'https' or not (target.hostname or '').endswith('.fbcdn.net'):
        raise ValueError('Yüklenen görselin adresi alınamadı.')
    fields = {'image_url': url, **({'media_type': 'STORIES'} if hikaye else {'caption': caption})}
    made = str(call('POST', dis_servisler.GRAPH + account + '/media', token, fields, form=True).get('id') or '')
    if not re.fullmatch(r'[0-9]{1,32}', made):
        raise ValueError('Instagram görseli kabul etmedi.')
    return made
