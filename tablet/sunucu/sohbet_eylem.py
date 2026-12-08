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
tur) · hata (hata kaydı) · oda (esere oda açar).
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


def _undo_row(kind, **data):
    return {'kind': kind, **data}


def _run(db, kind, rest, *, work='', room='', agent=''):
    """Eylemi uygular → (tek satır cevap, geri alma bilgisi|None, eksik: ''|'work'|'room').

    Cevaplar doğal cümledir; sahibe kalıp, ekran ya da elle yol gösterilmez (sahip, 9 Aralık 2026)."""
    title = _work_title(db, work) if work else ''

    if kind == 'note':
        import company_ops
        company_ops.change_desk_note(db, {'action': 'save', 'text': rest[:1000]})
        row = db.execute('SELECT max(id) FROM desk_notes').fetchone()
        return 'Masaya not aldım.', _undo_row('note', id=row[0]), ''

    if kind == 'decision':
        import memory_unify
        if not work and room not in studio.ROOMS:
            return NEEDS_WORK, None, 'work'
        saved = memory_unify.save_from_chat(db, {'work': work, 'room': room if not work else '', 'note': rest[:2000]})
        owner = title or ROOM_LABELS.get(room, '')
        return f'{owner} kararlarına ekledim: {saved["title"]}.', _undo_row('decision', id=saved['id']), ''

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
        opened = open_room(db, work, 'Tasarı')  # Esin Atlası Tasarı Odası'nın; kapalıysa kendisi açılır
        result = inspiration_atlas.source(db, {'work': work, 'url': url, 'kind': _atlas_kind(url),
                                               'access_state': 'link_only', 'title': (label or url)[:180]})
        if result.get('duplicate'):
            return f'Bu bağlantı {title} Esin Atlası’nda zaten var.', None, ''
        extra = ' (Tasarı Odası bu esere açıldı)' if opened else ''
        return f'{title} Esin Atlası’na ekledim{extra}.', None, ''

    if kind in ('series', 'series_name'):
        import memory_unify
        if not work:
            return NEEDS_WORK, None, 'work'
        try:
            linked = memory_unify.link_series(db, {'work': work, 'series': rest, 'confirmed': True})
        except ValueError as exc:
            return (None if kind == 'series_name' else str(exc)), None, ''  # cümle içi "… serisine bağla" sohbete kalır
        return (f'{title or "Eser"} artık “{linked["series"]}” serisinin kararlarını alıyor.',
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
        error_log.record(db, origin='web', message=rest[:400], screen='Sohbet · sahip bildirdi')
        return 'Hata kaydına ekledim; düzeltme taslağı hazırlanıyor.', None, ''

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


def handle(db, message, *, work='', room='', agent='', root=None):
    """Mesaj kalıplı bir eylemse uygular ve tek satır cevap döner; değilse None (sohbet aynen sürer).

    Kalıp sahibe öğretilmez; Meczup'un arka plandaki elidir (d2: doğal cümle aynı ele ``from_reply`` ile gelir)."""
    parsed = parse(message)
    if not parsed:
        return None
    kind, rest = parsed
    reply, _undo, _missing = _run(db, kind, rest, work=work, room=room, agent=agent)
    return reply


# ---------------------------------------------------------------- M17-d2: doğal cümle → eylem
# Sahip (9 Aralık 2026): "Eşik'te dublaj olmasın" dediğinde Meczup bunun karar olduğunu kendisi anlar, kaydeder,
# sohbette tek satır söyler; emin değilse tek satırla sorar. Anlama, zaten yapılan sohbet çağrısına biner
# (istemde kısa kural + yanıtın sonunda gizli satır); ayrı model çağrısı yoktur. Gizli satır ekrana çıkmaz.

KINDS = {
    'karar': 'decision', 'not': 'note', 'kaynak': 'source', 'bağlantı': 'link', 'baglanti': 'link',
    'esin': 'atlas', 'gündem': 'agenda', 'gundem': 'agenda', 'fikir': 'idea', 'hata': 'error',
    'oda': 'room', 'seri': 'series',
}
TAG = re.compile(r'[⟦\[]{1,2}\s*(kaydet|sor)\s*\|([^⟧\]\n]{0,2100})[⟧\]]{1,2}', re.I)
PENDING_HOURS = 12

PROMPT_RULE = (
    'Kayıt (gizli satır): Sahibin YENİ MESAJI Atölye’ye kalıcı kaydedilecek bir şey söylüyorsa — bir eserin ya da '
    'odanın kararı (ör. “<eser>’de dublaj olmasın”), masaya not, kaynak ya da bağlantı, esin, süreli gündem, Atölye için '
    'sonraki tur fikri, hata bildirimi, esere oda açma, seriye bağlama — kaydı sen yaparsın: yanıtın en sonuna her kayıt '
    'için ayrı bir satır ekle: ⟦kaydet|tür|eser adı|içerik⟧. Türler: karar, not, kaynak, bağlantı, esin, gündem, '
    'fikir, hata, oda, seri. Eser adı bilinmiyorsa boş bırak. İçerik sahibin sözünün kısa, açık hâlidir (bağlantıda '
    'önce https adresi; gündemde süre varsa sonda “(N gün)”; odada oda adı; seride seri adı). Sahip yalnız soruyor, '
    'tartışıyor ya da fikir yokluyorsa kaydetme. Kayıt mı değil mi emin değilsen kaydetme; ⟦sor|tür|eser adı|içerik⟧ '
    'satırı ekle ve yanıtın son cümlesi tek satırlık soru olsun (ör. “Bunu <eser> kararı olarak ekleyeyim mi?”). '
    'Gizli satırı açıklama, sahibe kayıt biçimi öğretme, kaydettiğini ayrıca yazma (onay satırını Atölye ekler).'
)

_AFFIRM = re.compile(r'^(?:evet|evt|olur|tamam|kaydet|ekle|doğru|dogru|aynen|uygun|ekleyebilirsin|kaydedebilirsin)'
                     r'(?:[\s,!.]+\S+){0,3}[\s.!]*$')
_DENY = re.compile(r'^(?:hayır|hayir|yok|gerek yok|kaydetme|ekleme|vazgeç|vazgec|boşver|bosver|istemiyorum)'
                   r'(?:[\s,!.]+\S+){0,4}[\s.!]*$')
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
    name = str(name or '').strip(' “”"\'')
    if not name:
        return context_work
    import meczup_intent
    import meczup_routing
    import work_context
    hit = meczup_routing.match_work(work_context.folded(name), meczup_intent.works_for(db))
    return hit['id'] if hit else ''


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


def from_reply(db, text, *, conversation, work='', room='', agent=''):
    """Model yanıtındaki gizli kayıt satırlarını uygular → (ekrana gidecek metin, bekleyen sorular).

    ``kaydet`` hemen uygulanır ve onayı metnin sonuna tek satır eklenir; ``sor`` sorusu modelin cümlesinde
    kalır, kayıt bir sonraki “evet”e kadar bekler (``remember``). Eser adı tanınmazsa ya da eksikse Meczup
    hangi eser olduğunu tek satırla sorar. Hiçbir durumda yeni model çağrısı yapılmaz."""
    clean, tags = parse_tags(text)
    if not tags:
        return clean, []
    initialize(db)
    lines, pending = [], []
    for mode, kind, name, content in tags[:4]:
        target = _resolve_work(db, name, work)
        if name and not target:
            pending.append({'kind': kind, 'work': '', 'content': content, 'state': 'needs_work'})
            lines.append(f'“{name[:60]}” adında bir eser bulamadım; hangi esere ekleyeyim?')
            continue
        if mode == 'sor':
            pending.append({'kind': kind, 'work': target, 'content': content, 'state': 'asked'})
            continue
        try:
            reply, undo, missing = _run(db, kind, content, work=target, room=room, agent=agent)
        except ValueError as exc:
            lines.append('Kaydedemedim: ' + str(exc)[:200])
            continue
        if missing == 'work':
            pending.append({'kind': kind, 'work': '', 'content': content, 'state': 'needs_work'})
            lines.append(reply)
            continue
        if reply:
            lines.append(reply)
            pending.append({'kind': kind, 'work': target, 'content': content, 'state': 'done',
                            'undo': undo})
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


def _latest_turn(db, conversation):
    if conversation == 'meczup':
        row = db.execute('SELECT id FROM meczup_conversation ORDER BY created DESC, rowid DESC LIMIT 1').fetchone()
    else:
        parts = conversation.split(':', 3)
        if len(parts) != 4:
            return ''
        row = db.execute('SELECT id FROM conversation WHERE work=? AND room=? AND agent=? '
                         'ORDER BY created DESC, rowid DESC LIMIT 1', tuple(parts[1:])).fetchone()
    return row[0] if row else ''


def _undo(db, undo):
    kind = undo.get('kind')
    if kind == 'decision':
        import memory_layers
        memory_layers.revoke(db, {'id': undo['id'], 'note': 'Sahip sohbette geri aldı.'})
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
    elif kind == 'room':
        import json
        row = studio.work_row(db, undo['work'])
        rooms = [r for r in json.loads(row['rooms']) if r != undo['key']]
        studio.project(db, {'id': undo['work'], 'title': row['title'], 'kind': row['kind'], 'rooms': rooms})
    else:
        return False
    return True


def pending_reply(db, message, conversation, *, work='', room='', agent=''):
    """Bir önceki turdaki kayıt sorusuna / kaydına sahibin kısa cevabı (0 token) → tek satır ya da None.

    “evet” → bekleyen kayıt yapılır · “hayır” → yapılmaz · eser adı → eseri sorulan kayıt o esere yapılır ·
    “geri al / karar değil” → az önce yapılan kayıt geri alınır. Başka her şey sohbete gider (model düzeltmeyi
    yeni gizli satırla yapar)."""
    import json
    initialize(db)
    latest = _latest_turn(db, conversation)
    if not latest:
        return None
    rows = db.execute("SELECT * FROM chat_actions WHERE conversation=? AND turn=? AND state IN ('asked','needs_work','done') "
                      'ORDER BY created', (conversation, latest)).fetchall()
    if not rows:
        return None
    import memory_layers
    if rows[-1]['created'] < memory_layers.stamp(memory_layers.now() - memory_layers.timedelta(hours=PENDING_HOURS)):
        return None
    low = tr_lower(str(message or '')).strip()
    if not low or len(low) > 200:
        return None
    asked = [r for r in rows if r['state'] == 'asked']
    needs = [r for r in rows if r['state'] == 'needs_work']
    done = [r for r in rows if r['state'] == 'done']
    out = []
    if needs:
        target = _resolve_work(db, message, '')
        if target:
            for row in needs:
                reply, undo, _missing = _run(db, row['kind'], row['content'], work=target, room=row['room'],
                                             agent=row['agent'])
                db.execute("UPDATE chat_actions SET state=?,work=?,undo=? WHERE id=?",
                           ('done' if reply else 'dropped', target, json.dumps(undo or {}), row['id']))
                out.append(reply or 'Bunu kaydedemedim.')
            return '\n'.join(out)
    if asked and _AFFIRM.match(low):
        for row in asked:
            reply, undo, missing = _run(db, row['kind'], row['content'], work=row['work'] or work,
                                        room=row['room'], agent=row['agent'])
            if missing == 'work':
                db.execute("UPDATE chat_actions SET state='needs_work' WHERE id=?", (row['id'],))
            else:
                db.execute("UPDATE chat_actions SET state=?,undo=? WHERE id=?",
                           ('done' if reply else 'dropped', json.dumps(undo or {}), row['id']))
            out.append(reply or 'Bunu kaydedemedim.')
        return '\n'.join(out)
    if (asked or needs) and _DENY.match(low):
        db.executemany("UPDATE chat_actions SET state='dropped' WHERE id=?", [(r['id'],) for r in asked + needs])
        return 'Tamam, kaydetmedim.'
    if done and _UNDO.match(low):
        undone = 0
        for row in done:
            try:
                ok = _undo(db, json.loads(row['undo'] or '{}'))
            except ValueError:
                ok = False
            if ok:
                undone += 1
                db.execute("UPDATE chat_actions SET state='undone' WHERE id=?", (row['id'],))
        return 'Tamam, geri aldım.' if undone else None
    return None
