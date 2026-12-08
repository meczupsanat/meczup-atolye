"""M17-d · Sohbet eylem katmanı (sahip, 8 Aralık 2026; GEL-026-A3): form işini sohbetten yapan 0 token komutlar.

Meczup sohbetinde ve oda/ajan sohbetinde aynı komutlar çalışır; model çağrılmaz. Yalnız açık biçimli mesajı
yakalar ("komut: içerik" ya da "X odasını aç"); sıradan sohbet, şiir, soru hiç yakalanmaz (None döner, akış aynen
sürer). Sahibin kendi mesajı onayın kendisidir (sohbetten "Karar olarak kaydet" dokunuşu gibi). Sonuç tek satır
cevaptır; eksik bilgi varsa tek satırda ne gerektiği söylenir.

Komutlar (büyük/küçük harf fark etmez, iki nokta zorunlu):
  not al: …                       → masa notu
  karar: …                        → bu eserin (eser yoksa bu odanın) kararı, hemen geçerli
  kaynak: https://… [açıklama]    → oda hafızasına kaynak notu (oda sohbetinde)
  bağlantı ekle: https://… [ad]   → esere bağlantı
  esin atlasına ekle: https://… [başlık] → eserin Esin Atlası'na kaynak (yalnız bağlantı; okundu denmez)
  seriye bağla: Seri  · "Seri serisine bağla" → eseri seriye bağlar
  gündeme ekle: Başlık [— not] [(N gün)]     → süreli gündem kaydı (varsayılan 7 gün)
  sonraki tur: … · kutuya ekle: … · fikir: … → Sonraki tur kutusu
  hata kaydı: …                   → hata kaydı
  oda aç: Pazarlama · "Pazarlama odasını aç"  → esere oda erişimi
"""
import re

import workspace_tools as studio

ROOM_WORDS = (
    ('müzik atölyesi', 'Müzisyen'), ('müzik', 'Müzisyen'), ('yazı atölyesi', 'Redaktör'), ('yazı', 'Redaktör'),
    ('görsel ve kurgu', 'Kurgu'), ('kurgu', 'Kurgu'), ('görsel', 'Kurgu'), ('tasarı odası', 'Tasarı'),
    ('tasarı', 'Tasarı'), ('analiz masası', 'analysis'), ('analiz', 'analysis'), ('finans', 'finance'),
    ('sosyal medya', 'social'), ('sosyal', 'social'), ('pazarlama', 'marketing'), ('iş birlikleri', 'mail'),
    ('iş birliği', 'mail'), ('muhasebe', 'ledger'),
)
ROOM_LABELS = {
    'Müzisyen': 'Müzik Atölyesi', 'Redaktör': 'Yazı Atölyesi', 'Kurgu': 'Görsel ve Kurgu', 'Tasarı': 'Tasarı Odası',
    'analysis': 'Analiz Masası', 'finance': 'Finans', 'social': 'Sosyal Medya', 'marketing': 'Pazarlama',
    'mail': 'İş Birlikleri', 'ledger': 'Muhasebe',
}
URL = r'(https://\S+)'
COLON = r'\s*[:：]\s*'


def tr_lower(text):
    """Uzunluğu koruyan Türkçe küçük harf (eşleşme konumu özgün metne aynen uyar)."""
    return str(text).replace('İ', 'i').replace('I', 'ı').lower()


def room_key(name):
    low = tr_lower(name).strip(' .!')
    for word, key in ROOM_WORDS:
        if low == word or low.startswith(word + ' '):
            return key
    return ''


def _atlas_kind(url):
    low = url.lower()
    if 'youtube.com' in low or 'youtu.be' in low:
        return 'youtube'
    if 'github.com' in low:
        return 'github'
    if any(site in low for site in ('x.com', 'twitter.com', 'instagram.com', 'tiktok.com')):
        return 'social'
    return 'other'


def _split_url(rest):
    match = re.match(URL + r'\s*(.*)', rest, re.S)
    if not match:
        return '', ''
    return match.group(1).rstrip('.,;)'), match.group(2).strip(' —-')


def _work_title(db, work):
    row = db.execute('SELECT title FROM works WHERE id=?', (work,)).fetchone()
    return row['title'] if row else ''


def open_room(db, work, key):
    """Esere oda erişimini açar; zaten açıksa False (yerel kayıt, harcama yok)."""
    import json
    row = studio.work_row(db, work)
    rooms = json.loads(row['rooms'])
    if key in rooms:
        return False
    studio.project(db, {'id': work, 'title': row['title'], 'kind': row['kind'], 'rooms': [*rooms, key]})
    return True


NEEDS_WORK = 'Bunu hangi esere yapayım? Önce sohbeti bir esere bağla (◉) ya da eser sohbetinden yaz.'

# (kalıp tr_lower metinde aranır; grup 'rest' özgün metinden alınır)
PATTERNS = (
    ('note', r'^(?:not al|masaya not)' + COLON),
    ('decision', r'^karar(?:ım)?' + COLON),
    ('source', r'^kaynak(?: notu)?' + COLON + r'(?=https://)'),
    ('link', r'^(?:esere )?bağlantı ekle' + COLON),
    ('atlas', r'^esin atlası(?:na)? ekle' + COLON),
    ('series', r'^seriye bağla' + COLON),
    ('series_name', r'^(?P<name>.{1,120}?) serisine bağla[.!]?$'),
    ('agenda', r'^gündeme ekle' + COLON),
    ('idea', r'^(?:sonraki tur|kutuya ekle|fikir)' + COLON),
    ('error', r'^hata kaydı' + COLON),
    ('room', r'^oda (?:aç|erişimi aç)' + COLON),
    ('room_name', r'^(?P<name>.{2,40}?) odası(?:nı)? (?:aç|açılsın)[.!]?$'),
)


def parse(message):
    raw = str(message or '').strip()
    if not raw or len(raw) > 3000:
        return None
    low = tr_lower(raw)
    for kind, pattern in PATTERNS:
        match = re.match(pattern, low, re.S)
        if not match:
            continue
        if 'name' in match.groupdict():
            start, end = match.span('name')
            return kind, raw[start:end].strip()
        rest = raw[match.end():].strip()
        return (kind, rest) if rest else None
    return None


def handle(db, message, *, work='', room='', agent='', root=None):
    """Mesaj bir eylem komutuysa uygular ve tek satır cevap döner; değilse None (sohbet aynen sürer)."""
    parsed = parse(message)
    if not parsed:
        return None
    kind, rest = parsed
    title = _work_title(db, work) if work else ''
    where = f' ({title})' if title else ''

    if kind == 'note':
        import company_ops
        company_ops.change_desk_note(db, {'action': 'save', 'text': rest[:1000]})
        return 'Masaya not aldım.'

    if kind == 'decision':
        import memory_unify
        if not work and room not in studio.ROOMS:
            return 'Kararı hangi esere ya da odaya yazayım? Eser ya da oda sohbetinden yaz.'
        saved = memory_unify.save_from_chat(db, {'work': work, 'room': room, 'note': rest[:2000]})
        return f'Karar kaydedildi{where}: {saved["title"]}. Değiştirmek ya da geri çekmek Meczup’un Hafızası’nda.'

    if kind == 'source':
        url, note = _split_url(rest)
        if not url:
            return None
        if room not in studio.ROOMS:
            return 'Kaynak notu bir odaya yazılır; oda sohbetinden yaz ya da “esin atlasına ekle:” de.'
        studio.save_memory(db, {'work': work, 'room': room, 'agent': agent, 'kind': 'Kaynak',
                                'note': (note or url)[:3000], 'url': url})
        return f'Kaynak notu {ROOM_LABELS[room]} hafızasına eklendi{where}.'

    if kind in ('link', 'atlas'):
        url, label = _split_url(rest)
        if not url:
            return 'Bağlantıyı https:// ile başlayan tam adres olarak yaz.'
        if not work:
            return NEEDS_WORK
        if kind == 'link':
            studio.work_row(db, work)
            db.execute('INSERT INTO assets VALUES (?,?,?,?,?,?)',
                       (studio.identifier(), work, (label or url)[:200], 0, url, studio.stamp()))
            return f'Bağlantı esere eklendi{where}.'
        import inspiration_atlas
        opened = open_room(db, work, 'Tasarı')  # Esin Atlası Tasarı Odası'nın; kapalıysa kendisi açılır
        where += ' · Tasarı Odası bu esere açıldı' if opened else ''
        result = inspiration_atlas.source(db, {'work': work, 'url': url, 'kind': _atlas_kind(url),
                                               'access_state': 'link_only', 'title': (label or url)[:180]})
        if result.get('duplicate'):
            return f'Bu bağlantı Esin Atlası’nda zaten var{where}.'
        return f'Esin Atlası’na eklendi{where} (yalnız bağlantı; içerik okunmuş sayılmaz).'

    if kind in ('series', 'series_name'):
        import memory_unify
        if not work:
            return NEEDS_WORK
        try:
            linked = memory_unify.link_series(db, {'work': work, 'series': rest, 'confirmed': True})
        except ValueError as exc:
            return None if kind == 'series_name' else str(exc)  # cümle içi "… serisine bağla" sohbete kalır
        return f'{title or "Eser"} artık “{linked["series"]}” serisinin kararlarını alıyor.'

    if kind == 'agenda':
        import memory_layers
        days = 7
        match = re.search(r'\((\d{1,2})\s*gün\)\s*$', rest)
        if match:
            days = max(1, min(90, int(match.group(1))))
            rest = rest[:match.start()].strip()
        parts = re.split(r'\s[—–-]\s', rest, maxsplit=1)
        head, note = parts[0].strip(), (parts[1].strip() if len(parts) > 1 else '')
        memory_layers.add_agenda(db, {'work': work, 'room': room if room in studio.ROOMS else '',
                                      'title': head[:140], 'note': note[:1500], 'days': days})
        return f'Gündeme eklendi: {head[:140]} · {days} gün geçerli.'

    if kind == 'idea':
        import scope_brake
        try:
            scope_brake.add_manual(db, {'text': rest[:400]})
        except ValueError as exc:
            return str(exc)
        return 'Sonraki tur kutusuna ekledim.'

    if kind == 'error':
        import error_log
        error_log.record(db, origin='web', message=rest[:400], screen='Sohbet · sahip bildirdi')
        return 'Hata kaydına ekledim; Kayıtlar → Hata kaydı’nda taslağıyla duruyor.'

    if kind in ('room', 'room_name'):
        key = room_key(rest)
        if not key:
            return None if kind == 'room_name' else 'Hangi oda? Örnek: “oda aç: Pazarlama”.'
        if not work:
            return NEEDS_WORK
        if not open_room(db, work, key):
            return f'{ROOM_LABELS[key]} bu eserde zaten açık{where}.'
        return f'{ROOM_LABELS[key]} bu esere açıldı{where}.'
    return None
