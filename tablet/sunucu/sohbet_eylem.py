"""M17-d · Sohbet eylem katmanı (sahip, 8–9 Aralık 2026; GEL-026-A3): form işi sohbetten, sahip komut bilmeden.

İki yol aynı ele (``_run``) gelir, ikisi de ek model çağrısı yapmaz:
* **d2 · doğal cümle (asıl yol):** Meczup'un ve oda/ajan sohbetinin zaten yapılan model çağrısının istemine kısa
  bir kural eklenir (``PROMPT_RULE``). Sahip "Eşik'te dublaj olmasın" derse model yanıtın sonuna gizli bir satır
  (⟦kaydet|karar|Eşik|dublaj olmasın⟧) koyar; ``from_reply`` satırı ekrandan siler, kaydı yapar ve tek satır onay
  ekler ("Eşik kararlarına ekledim: …"). Model emin değilse ⟦sor|…⟧ koyup tek satır sorar; sahibin "evet / hayır /
  eser adı / geri al" cevabı ``pending_reply`` ile 0 token sonuçlanır.
* **d1 · kalıp (arka plan eli):** "karar: …", "not al: …" gibi açık biçimli mesaj modelsiz de çalışır
  (``handle``). Sahibe öğretilmez, hiçbir cevapta kalıp ya da ekran yolu gösterilmez.

Türler: not (masa notu) · karar (eser ya da oda kararı, hemen geçerli) · kaynak (oda hafızası; odasızsa Esin
Atlası) · bağlantı (esere) · esin (Esin Atlası; Tasarı kapalıysa açılır) · seri · gündem (N gün) · fikir (Sonraki
tur) · hata (hata kaydı) · oda (esere oda açar) · referans (GEL-026-B7: beğenilen videodan/görselden teknik; ``referans.py``).
"""
import itertools
import json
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


NEEDS_WORK = 'Hangi esere ekleyeyim? Adını söylemen yeter.'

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
    ('error', r'^(?:hata kaydı|hata bildir(?:imi)?|github[’\']?a bildir)' + COLON),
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


def _undo_row(kind, **data):
    return {'kind': kind, **data}


def _run(db, kind, rest, *, work='', room='', agent=''):
    """Eylemi uygular → (tek satır cevap, geri alma bilgisi|None, eksik: ''|'work'|'room').

    Cevaplar doğal cümledir; sahibe kalıp, ekran ya da elle yol gösterilmez (sahip, 9 Aralık 2026)."""
    title = _work_title(db, work) if work else ''

    if kind == 'account':  # GEL-026-D1: "X'teki spor hesabım esprili konuşsun" — hesabın kimliği (eserden bağımsız)
        import hesap_kimligi
        reply, undo = hesap_kimligi.from_chat(db, rest)
        return reply, undo, ''

    if kind == 'note':
        import company_ops
        company_ops.change_desk_note(db, {'action': 'save', 'text': rest[:1000]})
        row = db.execute('SELECT max(id) FROM desk_notes').fetchone()
        return 'Masaya not aldım.', _undo_row('note', id=row[0]), ''

    if kind == 'decision':
        import karar_yeri
        import memory_unify
        if work.startswith((karar_yeri.SERI, karar_yeri.GENEL)):  # C14, açık not 32: serinin ya da her yerin kararı
            reply, undo = karar_yeri.kaydet(db, work, rest)
            return reply, undo, ''
        if not work and room not in studio.ROOMS:
            return karar_yeri.soru(rest), None, 'work'
        import memory_layers
        import tekrar
        before = memory_layers.gecerli(db, work=work, room='' if work else room, query=rest)
        saved = memory_unify.save_from_chat(db, {'work': work, 'room': room if not work else '', 'note': rest[:2000]})
        warned, replaced = [], []
        for old, whole in memory_layers.celisen(before, rest, title):  # B4: çelişki sessiz geçilmez
            said = f'Dikkat: {tekrar.ne_zaman(old["created"])} “{studio.clip(old["note"].strip().rstrip("."), 160)}” demiştin; bununla çelişiyor.'
            if whole and (old['scope_kind'], old['scope_key']) == (saved['scope_kind'], saved['scope_key']):
                memory_layers.yerine(db, old['id'], saved['id'])
                replaced.append(old['id'])
                said += ' Son sözünü geçerli saydım, eskisi kalktı. Yanlışsa “geri al” de.'
            else:
                said += f' İkisi de duruyor ({memory_layers.scope_text(old)}); eskisi geçersizse söyle.'
            warned.append(said)
        owner = title or ROOM_LABELS.get(room, '')
        return f'{owner} kararlarına ekledim: {saved["title"].rstrip(".")}.' + ''.join('\n' + w for w in warned[:2]), \
            _undo_row('decision', id=saved['id'], **({'eski': replaced} if replaced else {})), ''

    if kind == 'source':
        url, note = _split_url(rest)
        if not url:
            return None, None, ''
        if room not in studio.ROOMS:
            if not work:
                return NEEDS_WORK, None, 'work'
            return _run(db, 'atlas', rest, work=work, room=room, agent=agent)  # odasız kaynak → eserin Esin Atlası
        before = {r[0] for r in db.execute('SELECT id FROM memory')}
        studio.save_memory(db, {'work': work, 'room': room, 'agent': agent, 'kind': 'Kaynak',
                                'note': (note or url)[:3000], 'url': url})
        new = [r[0] for r in db.execute('SELECT id FROM memory') if r[0] not in before]
        return f'Kaynağı {ROOM_LABELS[room]} hafızasına ekledim.', _undo_row('memory', ids=new), ''

    if kind in ('link', 'atlas'):
        url, label = _split_url(rest)
        if not url:
            return None, None, ''
        if not work:
            return NEEDS_WORK, None, 'work'
        if kind == 'link':
            studio.work_row(db, work)
            identity = studio.identifier()
            db.execute('INSERT INTO assets VALUES (?,?,?,?,?,?)',
                       (identity, work, (label or url)[:200], 0, url, studio.stamp()))
            return f'Bağlantıyı {title} eserine ekledim.', _undo_row('asset', id=identity), ''
        import inspiration_atlas
        kept = db.execute('SELECT rooms FROM works WHERE id=?', (work,)).fetchone()
        opened = open_room(db, work, 'Tasarı')  # Esin Atlası Tasarı Odası'nın; kapalıysa kendisi açılır
        result = inspiration_atlas.source(db, {'work': work, 'url': url, 'kind': _atlas_kind(url),
                                               'access_state': 'link_only', 'title': (label or url)[:180]})
        if result.get('duplicate'):
            return f'Bu bağlantı {title} Esin Atlası’nda zaten var.', None, ''
        extra = ' (Tasarı Odası bu esere açıldı)' if opened else ''
        return f'{title} Esin Atlası’na ekledim{extra}.', _undo_row('atlas', id=result['id'], work=work, oda=bool(opened and kept)), ''

    if kind in ('series', 'series_name'):
        import memory_unify
        if not work:
            return NEEDS_WORK, None, 'work'
        try:  # C14: sahibin adıyla söylediği seri henüz yoksa bununla açılır
            linked = memory_unify.link_series(db, {'work': work, 'series': rest, 'confirmed': True, 'yeni': kind == 'series'})
        except ValueError as exc:
            return (None if kind == 'series_name' else str(exc)), None, ''  # cümle içi "… serisine bağla" sohbete kalır
        return ((f'“{linked["series"]}” serisini açtım; {title or "eser"} bu seride. Seriye vereceğin karar ona da gider.' if linked.get('yeni') else
                 f'{title or "Eser"} artık “{linked["series"]}” serisinin kararlarını alıyor.'),
                _undo_row('series', work=work), '')

    if kind == 'agenda':
        import memory_layers
        days = 7
        match = re.search(r'\((\d{1,2})\s*gün\)\s*$', rest)
        if match:
            days = max(1, min(90, int(match.group(1))))
            rest = rest[:match.start()].strip()
        parts = re.split(r'\s[—–-]\s', rest, maxsplit=1)
        head, note = parts[0].strip(), (parts[1].strip() if len(parts) > 1 else '')
        row = memory_layers.add_agenda(db, {'work': work, 'room': room if room in studio.ROOMS else '',
                                            'title': head[:140], 'note': note[:1500], 'days': days})
        return f'Gündeme ekledim: {head[:140]} · {days} gün geçerli.', _undo_row('agenda', id=row['id']), ''

    if kind == 'idea':
        import scope_brake
        try:
            row = scope_brake.add_manual(db, {'text': rest[:400]})
        except ValueError as exc:
            return str(exc), None, ''
        return 'Sonraki tur kutusuna ekledim.', _undo_row('idea', id=row['id']), ''

    if kind == 'error':
        import error_log
        saved, said = error_log.bildir(db, rest[:400])  # ADR-072: GitHub'a kendiliğinden
        return said, _undo_row('error', id=saved) if saved else None, ''

    if kind in ('room', 'room_name'):
        key = room_key(rest)
        if not key:
            return (None if kind == 'room_name' else 'Hangi odayı açayım?'), None, ''
        if not work:
            return NEEDS_WORK, None, 'work'
        if not open_room(db, work, key):
            return f'{ROOM_LABELS[key]} {title} eserinde zaten açık.', None, ''
        return f'{ROOM_LABELS[key]} {title} eserine açıldı.', _undo_row('room', work=work, key=key), ''
    return None, None, ''


def handle(db, message, *, work='', room='', agent='', root=None, kayit=None):
    """Mesaj kalıplı bir eylemse uygular ve tek satır cevap döner; değilse None (sohbet aynen sürer).
    ``kayit``: yapılan ya da cevap bekleyen kayıt buraya eklenir (``remember`` ile sohbet turuna bağlanır).

    Kalıp sahibe öğretilmez; Meczup'un arka plandaki elidir (d2: doğal cümle aynı ele ``from_reply`` ile gelir)."""
    kayit = [] if kayit is None else kayit
    parsed = parse(message)
    if not parsed:
        import eser_adi  # ADR-067: "bu eserin adını … yap"
        return eser_adi.sohbet(db, message, work, kayit) or None
    kind, rest = parsed
    if kind in ('decision', 'link', 'atlas'):  # A10: adı söylenen esere; emin değilse sorar
        import karar_yeri
        said = re.sub(r'https?://\S+', ' ', rest)
        found = karar_yeri.bul(db, said, kind=kind) or _hangi_eser(db, '', work, message=said, kind=kind)
        if found['soru'] and (kind == 'decision' or found['aday']):
            kayit.append({'kind': kind, 'work': found['work'], 'content': rest, 'state': 'needs_work',
                          'undo': {'soz': found['soz']}})
            return found['soru']
        work = found['work'] or work
    if kind == 'series_name':  # "Fener'i Kıyı serisine bağla": eser ve seri ayrı ayrı tanınır
        import karar_yeri
        named = karar_yeri.seri(db, message)
        said = message[:message.find(named['ad'])] if named and named['ad'] in message else ''
        found = _hangi_eser(db, '', '', message=said) if said.strip() else {'work': '', 'soru': ''}
        if named and not named['adaylar'] and found['work'] and not found['soru']:
            kind, rest, work = 'series', named['ad'], found['work']
    reply, undo, missing = _run(db, kind, rest, work=work, room=room, agent=agent)
    if missing == 'work':
        kayit.append({'kind': kind, 'work': '', 'content': rest, 'state': 'needs_work'})
    elif reply and undo:
        kayit.append({'kind': kind, 'work': work, 'content': rest, 'state': 'done', 'undo': undo})
    return reply


# ---------------------------------------------------------------- M17-d2: doğal cümle → eylem
# Sahip (9 Aralık 2026): "Eşik'te dublaj olmasın" dediğinde Meczup bunun karar olduğunu kendisi anlar, kaydeder,
# sohbette tek satır söyler; emin değilse tek satırla sorar. Anlama, zaten yapılan sohbet çağrısına biner
# (istemde kısa kural + yanıtın sonunda gizli satır); ayrı model çağrısı yoktur. Gizli satır ekrana çıkmaz.

KINDS = {
    'drive': 'drive', 'sahne': 'scenes', 'sanal işlem': 'trade', 'sanal': 'trade', 'eser': 'work',
    'sonuç': 'result', 'sonuc': 'result', 'kampanya': 'campaign', 'video': 'video', 'rapor': 'report',
    'karar': 'decision', 'not': 'note', 'kaynak': 'source', 'bağlantı': 'link', 'baglanti': 'link',
    'esin': 'atlas', 'gündem': 'agenda', 'gundem': 'agenda', 'fikir': 'idea', 'hata': 'error',
    'oda': 'room', 'seri': 'series', 'referans': 'reference', 'ödeme': 'payment', 'odeme': 'payment', 'tahsilat': 'payment', 'vade': 'payment',
    'eser adı': 'work_name', 'eser adi': 'work_name',  # ADR-067
    'hesap': 'account',  # GEL-026-D1: sosyal hesabın kimliği (D1-2 temeli)
}
TAG = re.compile(r'[⟦\[]{1,2}\s*(kaydet|sor)\s*\|([^⟧\]\n]{0,2100})[⟧\]]{1,2}', re.I)
PENDING_HOURS = 12

PROMPT_RULE = (
    'Kayıt (gizli satır): Sahibin YENİ MESAJI Atölye’ye kaydedilecek ya da Atölye’de yapılacak küçük bir iş söylüyorsa '
    '— bir eserin ya da odanın kararı (ör. “<eser>’de dublaj olmasın”), masaya not, kaynak ya da bağlantı, esin, süreli '
    'gündem, Atölye için sonraki tur fikri, hata bildirimi, esere oda açma, seriye bağlama, eser açma/güncelleme, eserin adını değiştirme, sahne '
    'listesini düzenleme, Drive’dan esere dosya alma, sanal portföy işlemi, son üretim sonucunu bir işe bağlama, '
    'kampanyaya yapılan harcama ya da gelen gelir, birinin ödeyeceği ya da bizim ödeyeceğimiz bir tutar (vade), bir YouTube videosunu esere bağlayıp takip etme, Google raporu '
    '(Search Console, AdSense, Google Ads, Gmail gelen kutusu) getirme, başkasının beğendiği bir videosunu ya da '
    'görselini (bağlantı ya da az önce eklediği dosya) örnek göstermesi (“şunun kurgusu çok iyi”, “buna benzer olsun”; '
    'kendi videosu değil), bir sosyal hesabının kimliği ya da üslubu (“X’teki spor hesabım kısa ve esprili konuşsun”) — '
    'bunu sen yaparsın: yanıtın en sonuna her biri için ayrı bir satır ekle: ⟦kaydet|tür|eser adı|içerik⟧. Türler: '
    'karar, not, kaynak, bağlantı, esin, gündem, fikir, hata, oda, seri, eser, eser adı, sahne, drive, sanal işlem, sonuç, '
    'kampanya, ödeme, video, rapor, referans, hesap. Eser '
    'adı bilinmiyorsa boş bırak; karar bir serinin tamamı içinse eser adı yerine “<seri adı> serisi”, bütün işler içinse “her yerde” yaz. İçerik sahibin sözünün kısa, açık hâlidir (bağlantıda önce https adresi; gündemde süre '
    'varsa sonda “(N gün)”; odada oda adı; seride seri adı; eserde “ad=…; tür=Video|Şarkı|Kitap|Araştırma|Diğer; '
    'odalar=Kurgu, Müzik”; eser adında yalnız yeni ad; sahnede “sil 3; taşı 3 son; ekle 2: tarif” gibi sıra numaralı adımlar; drive’da aranacak '
    'dosya adı; sanal işlemde “al BTC 0.01” ya da “sat ETH 2”; sonuçta bağlanacak işin ya da odanın adı; kampanyada “harcama 150 TL” ya da “gelir 300 TL”, '
    'kampanya adı biliniyorsa sonda; ödemede “Tahsilat ya da Ödeme; karşı taraf; tutar para birimi; YYYY-AA-GG” '
    '(Tahsilat: bize ödenecek; Ödeme: bizim ödeyeceğimiz; kapandıysa başına “ödendi”, tutar ya da tarih '
    'söylenmediyse boş bırak); videoda video adresi, takibi bırakmak için başına “durdur”; raporda hizmetin adı; referansta varsa önce https '
    'adresi, ardından sahibin neyi beğendiği; hesapta “<platform ya da hesap adı>: <nasıl konuşacağı>”; hatada neyin yanlış olduğu ve ne beklediği, sahibin '
    'sözüyle). Sahip Atölye’nin ya da senin bir şeyi yanlış yaptığını söyleyip düzeltilmesini ya da GitHub’a bildirilmesini istiyorsa tür hatadır; bir metnin ya da '
    'eserin düzeltilmesi hata bildirimi değildir. '
    'Sahip yalnız soruyor, '
    'tartışıyor ya da fikir yokluyorsa kaydetme. Kayıt mı değil mi emin değilsen kaydetme; ⟦sor|tür|eser adı|içerik⟧ '
    'satırı ekle ve yanıtın son cümlesi tek satırlık soru olsun (ör. “Bunu <eser> kararı olarak ekleyeyim mi?”). '
    'Gizli satırı açıklama, sahibe kayıt biçimi öğretme, kaydettiğini ayrıca yazma (onay satırını Atölye ekler).'
)

_AFFIRM = re.compile(r'^(?:evet|evt|olur|tamam|kaydet|ekle|doğru|dogru|aynen|uygun|ekleyebilirsin|kaydedebilirsin)'
                     r'(?:[\s,!.]+\S+){0,3}[\s.!]*$')
_DENY = re.compile(r'^(?:hayır|hayir|yok|gerek yok|kaydetme|ekleme|vazgeç|vazgec|bo[şs] ?ver|istemiyorum)'
                   r'(?:[\s,!.]+\S+){0,4}[\s.!]*$')
# L6 (K7): bekleyen dosya hiçbir esere ait değilse sahip "yeni eser" (isteğe bağlı adıyla) der.
_NEW_WORK = re.compile(r'^(?:bir\s+)?yeni\b(?:\s+bir)?(?:\s+(?:eser|çalışma|calisma|iş|is))?(?:\s+(?:aç|ac|olsun|oluştur|olustur))?'
                       r'(?:\s*[:,\-–]\s*|\s+adı\s+|\s+adi\s+)?(?P<title>.*)$')
_UNDO = re.compile(r'^(?:geri al|vazgeç|vazgec|kaydetme|o (?:bir )?karar değil\w*|karar değil\w*|yanlış anladın|'
                   r'yanlis anladin|onu sil|kaldır|kaldir|sil onu)(?:[\s,!.]+\S+){0,4}[\s.!]*$')


def prompt_rule():
    return PROMPT_RULE


def initialize(db):
    db.execute("""CREATE TABLE IF NOT EXISTS chat_actions (
        id TEXT PRIMARY KEY, conversation TEXT NOT NULL, turn TEXT NOT NULL DEFAULT '',
        kind TEXT NOT NULL, work TEXT NOT NULL DEFAULT '', room TEXT NOT NULL DEFAULT '',
        agent TEXT NOT NULL DEFAULT '', content TEXT NOT NULL, state TEXT NOT NULL,
        undo TEXT NOT NULL DEFAULT '', created TEXT NOT NULL)""")
    db.execute('CREATE INDEX IF NOT EXISTS chat_actions_latest ON chat_actions(conversation,created)')


def _resolve_work(db, name, context_work):
    """Tam adıyla yazılmış eser ("yeni eser aç" yolunda ad benzerliği yetmez: benzer adlı eser başka eserdir)."""
    name = str(name or '').strip(' “”"\'')
    if not name:
        return context_work
    import meczup_intent
    import meczup_routing
    import work_context
    hit = meczup_routing.match_work(work_context.folded(name), meczup_intent.works_for(db))
    return hit['id'] if hit else ''


def _hangi_eser(db, name, context_work, *, message='', kind=''):
    """A10: kaydın eseri → {'work', 'soru', 'aday': sorulan eser var mı, 'soz'}. ``soru`` doluysa kayıt yapılmaz, Meczup sorar.

    Sıra: sahibin bu sözde adıyla andığı eser · modelin yazdığı ad · konuşulan eser. Eser tanıma tek yerde: ``anlama``."""
    import anlama
    import meczup_intent
    works = meczup_intent.works_for(db)
    titles = {w['id']: w for w in works}
    name = str(name or '').strip(' “”"\'')
    said = anlama.adiyla(db, message, works) if message else {'eserler': [], 'belki': [], 'soz': '', 'bilinmeyen': ''}
    given = anlama.adiyla(db, name, works, ad=True)['eserler'] if name else []

    def sor(adaylar, soz='', head=''):
        labels = [f"“{a['etiket']}”" for a in list({a['work']: a for a in adaylar}.values())[:anlama.COK]]
        if len(labels) == 1:
            text = f'Bunu {labels[0]} için mi kaydedeyim, başka bir eser için mi?'
        elif labels:
            text = 'Hangi esere kaydedeyim: ' + ', '.join(f'{n} {anlama._mi(n)}' for n in labels) + '?'
        else:
            text = ('hangi' if head else 'Hangi') + ' esere ekleyeyim?'
        return {'work': adaylar[0]['work'] if len(labels) == 1 else '', 'soru': head + text, 'aday': bool(labels) or bool(head),
                'soz': soz}

    def bul(work):
        return {'work': work, 'soru': '', 'aday': False, 'soz': ''}
    aday = lambda work: [{'work': work, 'etiket': anlama.etiket(titles[work]['title'])}] if work in titles else []
    if said['eserler']:
        if len(said['eserler']) == 1:
            return bul(said['eserler'][0]['work'])
        both = {i['work'] for i in said['eserler']}  # "kedi ve köpek yazılarında": model her biri için ayrı satır koyar
        if len(given) == 1 and given[0]['work'] in both and name:
            return bul(given[0]['work'])
        return sor(said['eserler'], said['soz'])
    if said['bilinmeyen']:
        return sor([], head=f"“{said['bilinmeyen']}” diye bir eser bulamadım; ")
    if name:
        if len(given) != 1:
            return sor(given, head='' if given else f'“{name[:60]}” adında bir eser bulamadım; ')
        work = given[0]['work']
    else:
        work = context_work
        if said['belki'] and work not in {i['work'] for i in said['belki']}:
            return sor([*said['belki'], *aday(work)], said['soz'])
    if kind == 'payment' and message and work in titles and not anlama.gosteriyor(message):
        # "Deniz Otel bize 5.000 TL ödeyecek": konuşulan eserle ilgisi söylenmedi (adında "deniz" geçmesi ilgi değildir)
        return sor(aday(work))
    return bul(work)


def parse_tags(text):
    """Yanıttaki gizli satırlar → (temiz metin, [(yol, tür, eser, içerik)])."""
    found = []

    def take(match):
        fields = [f.strip() for f in match.group(2).split('|')]
        kind = KINDS.get(tr_lower(fields[0] if fields else '').strip())
        if kind and len(fields) >= 3 and fields[-1]:
            name = fields[1] if len(fields) >= 3 else ''
            content = '|'.join(fields[2:]).strip()
            found.append((match.group(1).lower(), kind, name, content))
        return ''

    clean = TAG.sub(take, str(text or ''))
    clean = re.sub(r'[ \t]+\n', '\n', clean)
    clean = re.sub(r'\n{3,}', '\n\n', clean).strip()
    return clean, found


# Kaydı bir esere bağlı olmayan türler (eser adı yazılsa da onu aramak kaydı durdurmaz).
ESERSIZ = ('note', 'idea', 'error', 'account', 'trade', 'report')
EXTERNAL = ('drive', 'trade', 'result', 'video', 'report', 'paylasim')  # dış servis ya da kendi işlemini açan işler: ``HOOKS`` ile
HOOKS = {}  # atolye.py doldurur: drive_search(text) · drive_import(work, file) · trade(work, side, symbol, qty) ·
#             result_link(work, room, agent, hint) → (cevap, bekleyen|None)


def _scene_ops(board_scenes, content):
    """"sil 3; taşı 3 son; ekle 2: gece sokağı" → yeni sahne listesi (sahibin sözünden; model yazar)."""
    import copy
    scenes = copy.deepcopy(board_scenes)
    for raw in re.split(r'\s*;\s*', str(content or '')):
        low = tr_lower(raw).strip()
        if not low:
            continue
        match = re.match(r'^sil\s+(\d+)$', low)
        if match:
            index = int(match.group(1)) - 1
            if not 0 <= index < len(scenes):
                raise ValueError(f'{index + 1}. sahne yok.')
            scenes.pop(index)
            continue
        match = re.match(r'^taşı\s+(\d+)\s+(\d+|son|başa|baş)$', low)
        if match:
            index = int(match.group(1)) - 1
            if not 0 <= index < len(scenes):
                raise ValueError(f'{index + 1}. sahne yok.')
            scene = scenes.pop(index)
            where = match.group(2)
            to = len(scenes) if where == 'son' else 0 if where in ('başa', 'baş') else int(where) - 1
            scenes.insert(max(0, min(len(scenes), to)), scene)
            continue
        match = re.match(r'^ekle(?:\s+(\d+|son|başa|baş))?\s*:\s*(.+)$', raw.strip(), re.I | re.S)
        if match:
            where = tr_lower(match.group(1) or 'son')
            to = len(scenes) if where == 'son' else 0 if where in ('başa', 'baş') else int(where)
            scenes.insert(max(0, min(len(scenes), to)),
                          {'asset': '', 'source_kind': 'flow_pending', 'duration_ms': 4000, 'camera': 'slow_breathe',
                           'atmosphere': scenes[0].get('atmosphere') or 'none' if scenes else 'none', 'transition': 'crossfade', 'lyric': '', 'show_caption': False,
                           'description': match.group(2).strip()[:600], 'audio': False, 'audio_note': ''})
            continue
        raise ValueError('Sahne değişikliğini anlayamadım.')
    return scenes


def _work_fields(content):
    out = {}
    for part in re.split(r'\s*;\s*', str(content or '')):
        if '=' in part:
            key, value = part.split('=', 1)
            out[tr_lower(key).strip()] = value.strip()
    return out


WORK_KINDS = {'kitap': 'Kitap', 'şarkı': 'Şarkı', 'sarki': 'Şarkı', 'video': 'Video', 'araştırma': 'Araştırma',
              'arastirma': 'Araştırma', 'diğer': 'Diğer', 'diger': 'Diğer'}


def _run_more(db, kind, rest, *, work, name='', room='', agent='', root=None):
    """d2b yerel işleri: sahne listesi, eser aç/güncelle → (cevap, geri alma, eksik)."""
    import json
    if kind == 'scenes':
        import cinecode_studio
        if not work:
            return NEEDS_WORK, None, 'work'
        boards = cinecode_studio.list_storyboards(db, work)
        if not boards:
            return 'Bu eserde henüz sahne planı yok; plan çıkınca sahneleri istediğin gibi düzenlerim.', None, ''
        board = boards[0]
        old = board['scenes']
        cinecode_studio.update_scenes(db, root, {'work': work, 'storyboard': board['id'],
                                                 'scenes': _scene_ops(old, rest)})
        return (f'{_work_title(db, work)} sahne listesini güncelledim.',
                _undo_row('scenes', work=work, board=board['id'], scenes=old), '')
    if kind == 'campaign':  # M22: kampanya harcaması / geliri (API'siz tutar sahibin sözünden)
        import kampanya_sonuc
        if not work:
            return NEEDS_WORK, None, 'work'
        reply, undo = kampanya_sonuc.record_amount(db, work, rest)
        return reply, undo, ''
    if kind == 'payment':  # M29: ödeme/tahsilat vadesi sahibin sözünden (yalnız kayıt)
        import vade
        if not work:
            return NEEDS_WORK, None, 'work'
        reply, undo = vade.from_chat(db, work, rest)
        return reply, undo, ''
    if kind == 'work_name':
        import eser_adi
        if not work:
            return eser_adi.HANGI, None, 'work'
        return *eser_adi.degistir(db, work, rest.strip(' “”"')), ''
    if kind == 'work':
        fields = _work_fields(rest)
        title = (fields.get('ad') or name or '').strip()[:110]
        target = _resolve_work(db, title, '') if title else work
        rooms = [room_key(r) for r in re.split(r'\s*,\s*|\s+ve\s+', fields.get('odalar', '')) if r.strip()]
        rooms = [r for r in rooms if r]
        kind_name = WORK_KINDS.get(tr_lower(fields.get('tür', '')).strip())
        if target:
            row = studio.work_row(db, target)
            old_rooms = json.loads(row['rooms'])
            studio.project(db, {'id': target, 'title': row['title'], 'kind': kind_name or row['kind'],
                                'rooms': list(dict.fromkeys([*old_rooms, *rooms]))})
            return (f'{row["title"]} eserini güncelledim.',
                    _undo_row('work_update', work=target, work_kind=row['kind'], rooms=old_rooms), '')
        if not title:
            return 'Yeni eserin adı ne olsun?', None, ''
        created = studio.project(db, {'title': title, 'kind': kind_name or 'Diğer', 'rooms': rooms or ['Tasarı']})
        return f'{title} eserini açtım.', _undo_row('work_new', work=created), ''
    return None, None, ''


def _apply(database, kind, content, *, work, name='', room='', agent='', root=None, conversation='meczup'):
    """Tek eylem (kendi işlemiyle) → (cevap, geri alma, eksik, bekleyen|None)."""
    if kind == 'reference':  # GEL-026-B7: kayıt 0 token; inceleme arka planda (HOOKS['reference_kick'])
        import referans  # C15: "geri al" referansı ve ondan çıkan önerileri kaldırır
        with database() as db:
            db.execute('BEGIN IMMEDIATE')
            reply, ref, missing = referans.capture(db, work=work, content=content, room=room, agent=agent,
                                                   conversation=conversation)
        if ref and HOOKS.get('reference_kick'):
            HOOKS['reference_kick']()
        return reply, _undo_row('reference', id=ref) if ref else None, missing, None
    if kind in EXTERNAL:
        if not work and kind not in ('result', 'report', 'trade'):  # L18: sanal portföy esere bağlı değil
            return NEEDS_WORK, None, 'work', None
        hook = HOOKS.get(kind)
        if not hook:
            return 'Bunu şu an yapamıyorum (bağlantı yok).', None, '', None
        reply, waiting = hook(work=work, content=content, room=room, agent=agent)
        return reply, None, '', waiting
    with database() as db:
        db.execute('BEGIN IMMEDIATE')
        if kind in ('scenes', 'work', 'work_name', 'campaign', 'payment'):
            reply, undo, missing = _run_more(db, kind, content, work=work, name=name, room=room, agent=agent, root=root)
        else:
            reply, undo, missing = _run(db, kind, content, work=work, room=room, agent=agent)
    return reply, undo, missing, None


def from_reply(database, text, *, conversation, work='', room='', agent='', root=None, message=''):
    """Model yanıtındaki gizli kayıt satırlarını uygular → (ekrana gidecek metin, bekleyen/yapılan kayıtlar).

    ``kaydet`` hemen uygulanır ve onayı metnin sonuna tek satır eklenir; ``sor`` sorusu modelin cümlesinde
    kalır, kayıt bir sonraki “evet”e kadar bekler (``remember``). Eser adı tanınmazsa ya da eksikse Meczup
    hangi eser olduğunu tek satırla sorar. Hiçbir durumda yeni model çağrısı yapılmaz. Her eylem kendi
    veritabanı işlemini açar (Drive gibi dış işler işlem dışında kalsın diye)."""
    clean, tags = parse_tags(text)
    if not tags:
        return clean, []
    lines, pending = [], []
    for mode, kind, name, content in tags[:4]:
        with database() as db:
            initialize(db)
            if kind == 'work':
                target = _resolve_work(db, name, work)
            elif kind in ESERSIZ:
                target = _resolve_work(db, name, work) or work
            else:  # A10: sahibin sözü (``message``) önce gelir; emin değilse Meczup sorar
                import karar_yeri
                found = karar_yeri.bul(db, message, name, kind) or _hangi_eser(db, name, work, message=message, kind=kind)
                target = found['work']
                if found['soru']:
                    pending.append({'kind': kind, 'work': target, 'content': content, 'state': 'needs_work',
                                    'undo': {'soz': found['soz']}})
                    lines.append(found['soru'])
                    continue
        if mode == 'sor':
            pending.append({'kind': kind, 'work': target, 'content': content, 'state': 'asked', 'name': name})
            continue
        try:
            reply, undo, missing, waiting = _apply(database, kind, content, work=target, name=name, room=room,
                                                   agent=agent, root=root, conversation=conversation)
        except (ValueError, OSError, RuntimeError) as exc:
            lines.append('Yapamadım: ' + str(exc)[:200])
            continue
        if missing == 'work':
            pending.append({'kind': kind, 'work': '', 'content': content, 'state': 'needs_work'})
        elif waiting:
            pending.append({'kind': kind, 'work': target, 'content': json.dumps(waiting, ensure_ascii=False),
                            'state': 'choose'})
        elif reply:
            pending.append({'kind': kind, 'work': target, 'content': content, 'state': 'done', 'undo': undo})
        if reply:
            lines.append(reply)
    if lines:
        clean = (clean + '\n\n' if clean else '') + '\n'.join(dict.fromkeys(lines))
    return clean, pending


def remember(db, conversation, turn, items, *, room='', agent=''):
    """from_reply'nin bıraktığı kayıtları sohbet turuna bağlar (soru bekleyenler, geri alınabilenler)."""
    import json
    if not items:
        return
    initialize(db)
    for item in items:
        db.execute('INSERT INTO chat_actions VALUES (?,?,?,?,?,?,?,?,?,?,?)',
                   (studio.identifier(), conversation, turn or '', item['kind'], item.get('work') or '', room, agent,
                    item['content'][:2100], item['state'], json.dumps(item.get('undo') or {}), studio.stamp()))


def _latest_turns(db, conversation, count=1):
    if conversation == 'meczup':
        rows = db.execute('SELECT id FROM meczup_conversation ORDER BY created DESC, rowid DESC LIMIT ?', (count,))
    else:
        parts = conversation.split(':', 3)
        if len(parts) != 4:
            return []
        rows = db.execute('SELECT id FROM conversation WHERE work=? AND room=? AND agent=? '
                          'ORDER BY created DESC, rowid DESC LIMIT ?', (*parts[1:], count))
    return [r[0] for r in rows]


def _latest_turn(db, conversation):
    turns = _latest_turns(db, conversation)
    return turns[0] if turns else ''


def _sessiz_turlar(db):
    """Meczup sohbetinin sonundaki bildirim turları: sahip onlardan sonra henüz bir şey yazmadı."""
    return [r[0] for r in itertools.takewhile(lambda r: r[1] == 'bildirim', db.execute(
        'SELECT id,mode FROM meczup_conversation ORDER BY created DESC,rowid DESC LIMIT 20'))]


def sorulan_karar(db):
    """Meczup'un sonradan sorduğu ve cevabını beklediği karar (açık not 24): aynı anda bir tane."""
    initialize(db)
    return next((dict(r) for turn in _sessiz_turlar(db) for r in db.execute(
        "SELECT * FROM chat_actions WHERE conversation='meczup' AND turn=? AND kind='decision' AND state IN ('asked','needs_work')", (turn,))), None)


def _undo(db, undo, root=None):
    kind = undo.get('kind')
    if kind == 'decision':
        import memory_layers
        memory_layers.revoke(db, {'id': undo['id'], 'note': 'Sahip sohbette geri aldı.'})
        for old in undo.get('eski') or []:  # B4: yerini aldığı karar yeniden geçerli
            memory_layers.geri_getir(db, old)
    elif kind == 'note':
        db.execute('DELETE FROM desk_notes WHERE id=?', (undo['id'],))
    elif kind == 'agenda':
        import memory_layers
        memory_layers.close_agenda(db, undo['id'])
    elif kind == 'idea':
        db.execute('DELETE FROM next_round_ideas WHERE id=?', (undo['id'],))
    elif kind == 'asset':
        db.execute('DELETE FROM assets WHERE id=? AND size=0 AND url<>""', (undo['id'],))
    elif kind == 'memory':
        for identity in undo.get('ids') or []:
            db.execute('DELETE FROM memory WHERE id=?', (identity,))
    elif kind == 'series':
        import memory_unify
        memory_unify.unlink_series(db, {'work': undo['work']})
    elif kind == 'atlas':  # C15
        if db.execute('SELECT 1 FROM inspiration_atoms WHERE source=?', (undo['id'],)).fetchone():
            return 'Bu kaynağa dayanan bir esin notu yazılmış; kaynağı silmedim.'
        if not db.execute('DELETE FROM inspiration_sources WHERE id=?', (undo['id'],)).rowcount:
            return False
        if undo.get('oda'):  # yalnız bu kaynak için açılan oda
            _undo(db, _undo_row('room', work=undo['work'], key='Tasarı'))
    elif kind == 'error':
        import error_log
        return error_log.geri(db, undo['id'])
    elif kind == 'reference':
        import referans
        return referans.geri(db, undo['id'])
    elif kind == 'room':
        import json
        row = studio.work_row(db, undo['work'])
        rooms = [r for r in json.loads(row['rooms']) if r != undo['key']]
        studio.project(db, {'id': undo['work'], 'title': row['title'], 'kind': row['kind'], 'rooms': rooms})
    elif kind == 'scenes':
        import cinecode_studio
        cinecode_studio.update_scenes(db, root, {'work': undo['work'], 'storyboard': undo['board'],
                                                 'scenes': undo['scenes']})
    elif kind == 'altyazi':  # C10b
        import kelime_altyazi
        return kelime_altyazi.geri(db, root, undo)
    elif kind == 'work_update':
        row = studio.work_row(db, undo['work'])
        studio.project(db, {'id': undo['work'], 'title': row['title'], 'kind': undo['work_kind'], 'rooms': undo['rooms']})
    elif kind == 'work_name':
        import eser_adi
        return eser_adi.geri(db, undo)
    elif kind == 'campaign_event':
        db.execute('DELETE FROM campaign_events WHERE id=?', (undo['id'],))
    elif kind == 'account':  # GEL-026-D1: hesap kimliği eski hâline
        import hesap_kimligi
        hesap_kimligi.undo(db, undo)
    elif kind == 'payment':  # M29: "geri al" kaydı siler
        db.execute('DELETE FROM work_payments WHERE id=?', (undo['id'],))
    elif kind == 'defter':  # C4: deftere söylenen söz geri alındı
        import defterler
        return defterler.undo(db, undo)
    elif kind == 'payment_fields':  # B13: düzeltmeyle yenilenen vade eski hâline
        import vade
        return vade.restore_fields(db, undo['id'], undo['fields'])
    elif kind == 'payment_settle':
        db.execute('UPDATE work_payments SET settled=NULL WHERE id=?', (undo['id'],))
    elif kind == 'work_new':
        if db.execute('SELECT 1 FROM assets WHERE work=?', (undo['work'],)).fetchone():
            return False  # içine bir şey girmiş eser sohbetten silinmez
        db.execute('DELETE FROM works WHERE id=?', (undo['work'],))
    else:
        return False
    return True


CHOICE_WORDS = {'birinci': 1, 'ilk': 1, 'ilki': 1, 'ikinci': 2, 'ikincisi': 2, 'üçüncü': 3, 'üçüncüsü': 3,
                'dördüncü': 4, 'beşinci': 5, 'sonuncu': -1, 'sonuncusu': -1}


def _pick(message, options):
    """"2", "ikincisi", ya da adın bir parçası → seçenek; anlaşılmazsa None."""
    low = tr_lower(message).strip(' .!')
    match = re.match(r'^(\d{1,2})\b', low)
    index = int(match.group(1)) if match else next((v for k, v in CHOICE_WORDS.items() if low.startswith(k)), 0)
    if index:
        index = len(options) if index == -1 else index
        return options[index - 1] if 0 < index <= len(options) else None
    hits = [o for o in options if len(low) >= 3 and low in tr_lower(o.get('name', ''))]
    return hits[0] if len(hits) == 1 else None


def _new_work_for_files(db, message, rows):
    """"yeni eser" / "yeni eser: Toplantı notları" → bekleyen dosyalar için yeni eser (oda bağlanmaz; ad verilmezse
    dosya adından Atölye verir, tek dokunuşla değişir) → eser kimliği ya da ''."""
    raw = str(message or '').strip().rstrip('.!')
    # Klavye ilk harfi büyütür ("Yeni eser"): eşleşme Türkçe küçük harfte, ad özgün metinden (uzunluk aynı).
    match = _NEW_WORK.match(tr_lower(raw))
    if not match:
        return ''
    import meczup_routing
    title = ' '.join(raw[match.start('title'):].strip(' “”"\'').split())[:110]
    named = bool(title)
    if not title:
        first = json.loads(rows[0]['content']).get('name') or ''
        title = re.sub(r'\.[^.]+$', '', first).replace('_', ' ').strip()[:90] or 'Yeni çalışma'
    work = studio.identifier()
    meczup_routing.initialize(db)
    db.execute('INSERT INTO works VALUES(?,?,?,?,?)', (work, title, 'Diğer', '[]', studio.stamp()))
    if not named:
        meczup_routing.mark_auto_named(db, work)
    return work


def pending_reply(database, message, conversation, *, work='', room='', agent='', root=None, kayit=None, satir=''):
    """Bir önceki turdaki kayıt sorusuna / seçimine / kaydına sahibin kısa cevabı (0 token) → tek satır ya da None.

    “evet” → bekleyen kayıt yapılır · “hayır” → yapılmaz · eser adı → eseri sorulan kayıt o esere yapılır ·
    “2” / “ikincisi” / adın parçası → sorulan seçenek (Drive dosyası, bağlanacak iş) · “geri al / karar değil”
    → az önce yapılan kayıt geri alınır. Başka her şey sohbete gider (model düzeltmeyi yeni gizli satırla yapar).
    ``satir``: cevap sohbette değil Bugün'de ya da telefonda verildi; yalnız o soruya aittir (açık not 33)."""
    with database() as db:
        initialize(db)
        latest = _latest_turn(db, conversation)
        rows = [dict(r) for r in db.execute(
            "SELECT * FROM chat_actions WHERE conversation=? AND turn=? AND state IN ('asked','needs_work','done',"
            "'choose') ORDER BY created", (conversation, latest))] if latest else []
        # GEL-026-B7: referans sorusu arka planda gelir; Meczup'un o sıradaki cevabı ondan sonra düşebilir
        rows += [dict(r) for r in db.execute(
            "SELECT * FROM chat_actions WHERE conversation=? AND kind='refkarar' AND state='asked' AND turn IN "
            "(" + ','.join('?' * len(_latest_turns(db, conversation, 2))) + ") AND turn<>? ORDER BY created",
            (conversation, *_latest_turns(db, conversation, 2), latest))] if latest else []
        # B13: ajanın açtığı vade kaydının satırından hemen sonra işin sonucu da düşer; "geri al" yine o kayda söylenmiştir
        quiet = [r[0] for r in itertools.takewhile(lambda r: r[1] == 'bildirim', db.execute(
            'SELECT id,mode FROM meczup_conversation ORDER BY created DESC,rowid DESC LIMIT 4'))] if conversation == 'meczup' else []
        rows += [dict(r) for turn in quiet if turn != latest for r in db.execute(
            "SELECT * FROM chat_actions WHERE conversation=? AND turn=? AND kind='payment' AND state='done'",
            (conversation, turn))]
        if quiet:  # C15: referansın incelemesi arkadan gelir; "geri al" yine o referansa söylenmiştir
            before = next((t for t in _latest_turns(db, conversation, len(quiet) + 1) if t not in quiet), '')
            rows += [dict(r) for r in db.execute("SELECT * FROM chat_actions WHERE conversation=? AND turn=? AND kind='reference' AND state='done'", (conversation, before))]
        held = sorulan_karar(db) if conversation == 'meczup' else None
        if held and held['turn'] != latest:  # sorudan sonra başka bir haber düştü; "evet" yine o soruya
            rows.append(held)
        import memory_layers
        limit = memory_layers.stamp(memory_layers.now() - memory_layers.timedelta(hours=PENDING_HOURS))
        if satir:
            rows, held = [dict(r) for r in db.execute("SELECT * FROM chat_actions WHERE id=? AND state IN ('asked','needs_work')", (satir,))], True
    if not rows or rows[-1]['created'] < limit and not held:  # sonradan sorulan karar, sahip bir şey yazana kadar bekler
        return None
    low = tr_lower(str(message or '')).strip()
    if not low or len(low) > 200:
        return None
    by = {state: [r for r in rows if r['state'] == state] for state in ('asked', 'needs_work', 'done', 'choose')}
    out = []

    def mark(row, state, **extra):
        with database() as db:
            db.execute('BEGIN IMMEDIATE')
            db.execute('UPDATE chat_actions SET state=?,work=?,undo=? WHERE id=?',
                       (state, extra.get('work', row['work']), json.dumps(extra.get('undo') or {}), row['id']))

    def run(row, target):
        try:
            reply, undo, missing, waiting = _apply(database, row['kind'], row['content'], work=target,
                                                   room=row['room'], agent=row['agent'], root=root,
                                                   conversation=conversation)
        except (ValueError, OSError, RuntimeError) as exc:
            mark(row, 'dropped')
            return 'Yapamadım: ' + str(exc)[:200]
        if waiting:
            with database() as db:
                db.execute('BEGIN IMMEDIATE')
                db.execute("UPDATE chat_actions SET state='choose',work=?,content=? WHERE id=?",
                           (target, json.dumps(waiting, ensure_ascii=False), row['id']))
        else:
            mark(row, 'needs_work' if missing == 'work' else 'done' if reply else 'dropped', work=target, undo=undo)
        return reply or 'Bunu yapamadım.'

    asked_refs = [r for r in by['asked'] if r['kind'] == 'refkarar']
    if asked_refs:  # GEL-026-B7: referans teknikleri — "evet" hepsi, "hayır" hiçbiri, "1 ve 3" yalnız seçilenler
        import referans
        chosen = referans.pick(message)
        if chosen is not None or _AFFIRM.match(low) or _DENY.match(low):
            replies = []
            for row in asked_refs:
                with database() as db:
                    db.execute('BEGIN IMMEDIATE')
                    replies.append(referans.decide(db, json.loads(row['content'])['ids'],
                                                   approve=bool(_AFFIRM.match(low)), chosen=chosen))
                mark(row, 'done')
            return '\n'.join(dict.fromkeys(replies))
    if by['choose']:
        row = by['choose'][-1]
        waiting = json.loads(row['content'])
        chosen = _pick(message, waiting.get('options') or [])
        if chosen:
            hook = HOOKS.get(waiting.get('then', ''))
            try:
                reply = hook(work=row['work'], choice=chosen, room=row['room'], agent=row['agent']) if hook else ''
            except (ValueError, OSError, RuntimeError) as exc:
                reply = 'Yapamadım: ' + str(exc)[:200]
            mark(row, 'done' if reply and not reply.startswith('Yapamadım') else 'dropped')
            return reply or 'Bunu yapamadım.'
        if _DENY.match(low):
            mark(row, 'dropped')
            return 'Tamam, almadım.'
    if by['needs_work']:
        import anlama
        import meczup_intent
        with database() as db:
            named = anlama.adiyla(db, message, meczup_intent.works_for(db), ad=True)['eserler']
            target = named[0]['work'] if len(named) == 1 else ''
            if all(r['kind'] == 'decision' for r in by['needs_work']):  # "Kıyı serisine", "her yerde"
                import karar_yeri
                target = karar_yeri.cevap(db, message) or target
            if not target and _AFFIRM.match(low) and len({r['work'] for r in by['needs_work']}) == 1:
                target = by['needs_work'][0]['work']  # "“X” için mi?" → "evet"
            soz = json.loads(by['needs_work'][0]['undo'] or '{}').get('soz')
            if target and named and soz:  # "kedi yazısı" deyince hangisi: aynı söz bir daha sorulmaz
                db.execute('BEGIN IMMEDIATE')
                anlama.initialize(db)
                anlama._ogren(db, soz, target)
            if not target and all(r['kind'] == 'paylasim' for r in by['needs_work']):
                target = _new_work_for_files(db, message, by['needs_work'])
        if target:
            return '\n'.join(run(row, target) for row in by['needs_work'])
        if len(named) > 1 and kayit is not None:
            for row in by['needs_work']:
                mark(row, 'dropped')
                kayit.append({'kind': row['kind'], 'work': '', 'content': row['content'], 'state': 'needs_work'})
            return 'Hangisi: ' + ', '.join(f"“{n['etiket']}” {anlama._mi(n['etiket'])}" for n in named[:anlama.COK]) + '?'
        if _AFFIRM.match(low) and kayit is not None and all(r['kind'] == 'decision' for r in by['needs_work']):
            for row in by['needs_work']:  # "karar olarak ekleyeyim mi, hangi esere?" → "evet": eser hâlâ belli değil
                mark(row, 'dropped')
                kayit.append({'kind': row['kind'], 'work': '', 'content': row['content'], 'state': 'needs_work'})
            return karar_yeri.soru(by['needs_work'][0]['content'])
    if by['asked'] and _AFFIRM.match(low):
        return '\n'.join(run(row, row['work'] or work) for row in by['asked'])
    if (by['asked'] or by['needs_work']) and _DENY.match(low):
        for row in by['asked'] + by['needs_work']:
            mark(row, 'dropped')
        return 'Tamam, kaydetmedim.'
    if by['done'] and _UNDO.match(low):
        undone, paid, why = 0, [], []
        for row in by['done']:
            try:
                with database() as db:
                    db.execute('BEGIN IMMEDIATE')
                    ok = _undo(db, json.loads(row['undo'] or '{}'), root=root)
            except ValueError:
                ok = False
            if isinstance(ok, str):  # geri alınamadı, nedeni var
                why.append(ok)
            elif ok:
                undone += 1
                if row['kind'] == 'payment' and (row['turn'] != latest or '"payment_fields"' in row['undo']):
                    paid.append(('Kayıt eski hâline döndü: ' if '"payment_fields"' in row['undo'] else 'Kaydı sildim: ')
                                + row['content'] + '.')
                mark(row, 'undone', undo=json.loads(row['undo'] or '{}'))
        return ' '.join([*(['Tamam, geri aldım.'] if undone else []), *paid, *why]) or None
    return None
