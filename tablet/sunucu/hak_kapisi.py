"""Yol haritası 27 · Dİ-10 · Yayın öncesi hak kapısı (sahip onayı 10 Aralık; 13 Aralık sırası, 0 token).

Bölüm yayına çıkmadan önce paketteki her dosyanın kaynağına bakılır:

* **Kendiliğinden "kendi"** — sahibin yüklediği dosyalar (``sahip_dosyalari``), Suno ve Flow sonuçları, Atölye'nin
  kendi ürettikleri (kurgu, dublaj, MP4 istasyonu, oda dosyaları). Bunlar için kayıt ya da soru yoktur.
* **Dışarıdan gelen** — uzak araçtan gelen çıktı, yazı tipi dosyası (TTF/OTF/WOFF) ve adı bir hazır görsel/ses
  sitesini gösteren dosya (Pexels, Unsplash, Freepik…). Bunların kaynağı ve lisansı ``asset_rights``'a yazılır.

Kaynağı bilinmeyen dış dosya yayını durdurur; Meczup sohbette tek satırla sorar (``meczup_ihtiyac`` ``release_rights``).
Sahibin doğal cevabı ("Pexels, ücretsiz lisans", "kendi çekimim") kaydedilir; bir sonraki yayın önizlemesi geçer.
Mevcut kaynak makbuzlarıyla (``source_research`` okuma kanıtı, ``kurgu_webm_archive`` WebM bağlama makbuzu) çakışmaz:
onlar okuma ve kurgu kanıtıdır, lisans kaydı değildir; bu kapı yalnız yayına girecek dosyaya bakar.
"""
import json
import re

import workspace_tools as studio

NEED = 'release_rights'
FONT = ('.ttf', '.otf', '.woff', '.woff2')
STOCK = re.compile(r'pexels|unsplash|pixabay|freepik|shutterstock|istock|gettyimages|getty-images|adobestock|'
                   r'adobe-stock|envato|storyblocks|pond5|artlist|epidemicsound|epidemic-sound|vecteezy|depositphotos|'
                   r'123rf|dreamstime|canva-')
LIMIT = 12


def _has(db, table):
    return bool(db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (table,)).fetchone())


def initialize(db):
    db.execute("""CREATE TABLE IF NOT EXISTS asset_rights(
        asset TEXT PRIMARY KEY, work TEXT NOT NULL, origin TEXT NOT NULL, source TEXT NOT NULL DEFAULT '',
        license TEXT NOT NULL DEFAULT '', note TEXT NOT NULL DEFAULT '', updated TEXT NOT NULL)""")


def _fold(text):
    return ' '.join(str(text or '').casefold().replace('i̇', 'i').translate(
        str.maketrans('çğıöşüâîû', 'cgiosuaiu')).split())


def outside(db, asset, name):
    """Dosya dışarıdan mı geldi (kaydı gerekir)? Sahibin ve Atölye'nin kendi dosyaları için False."""
    low = _fold(name)
    if low.endswith(FONT) or STOCK.search(low.replace(' ', '-')):
        return True
    return bool(_has(db, 'remote_tool_uploads')
                and db.execute('SELECT 1 FROM remote_tool_uploads WHERE asset=?', (asset,)).fetchone())


def unknown(db, work, assets):
    """Kaynağı bilinmeyen dış dosyalar: [{'id','name'}] (sırayla, tekrarsız)."""
    initialize(db)
    out, seen = [], set()
    for asset in assets:
        if not asset or asset in seen:
            continue
        seen.add(asset)
        row = db.execute('SELECT id,name,url FROM assets WHERE id=? AND work=?', (asset, work)).fetchone()
        if not row:
            continue
        right = db.execute('SELECT origin,license FROM asset_rights WHERE asset=?', (asset,)).fetchone()
        if right:
            if right['origin'] == 'kendi' or right['license']:
                continue
        elif not outside(db, asset, row['name']):
            continue
        out.append({'id': asset, 'name': row['name']})
    return out[:LIMIT]


def package_assets(db, root, data):
    """Yayın önizlemesinin dokunduğu dosyalar: seçilen yayın dosyaları + bölüm paketinin kaynakları."""
    import episode_package as episodes
    work = studio.field(data, 'work', 32)
    package = episodes.require_package(db, root, work, studio.field(data, 'package', 32))
    assets = [str(e.get('asset') or '') for e in data.get('entries') or [] if isinstance(e, dict)]
    assets += [str(v.get('asset') or '') for v in (package['plan'].get('sources') or {}).values() if isinstance(v, dict)]
    assets += [str(i['content']['file'].get('asset') or '') for i in package['artifacts'] if i['content'].get('file')]
    return work, assets


def _question(files):
    names = ', '.join(f['name'] for f in files[:4]) + (f' ve {len(files) - 4} dosya daha' if len(files) > 4 else '')
    one = len(files) == 1
    return (f'Bölümü yayına çıkarmadan önce {"şu dosyanın" if one else "şu dosyaların"} kaynağını bilmem gerek: '
            f'{names}. {"Nereden geldi, lisansı ne" if one else "Nereden geldiler, lisansları ne"}? '
            '(Kendi çekiminse “kendi” demen yeter.)')


def ask(db, work, files):
    """Meczup'un tek satırlık sorusu (aynı dosyalar için açık soru varsa yenisi açılmaz) → soru metni."""
    import chain_voice
    import meczup_ihtiyac
    meczup_ihtiyac.initialize(db)
    ids = sorted(f['id'] for f in files)
    for need in db.execute("SELECT * FROM run_needs WHERE kind=? AND work=? AND state='waiting'", (NEED, work)):
        if sorted(f['id'] for f in json.loads(need['answer'] or '[]')) == ids:
            return need['text']
    text = _question(files)
    need, now = studio.identifier(), studio.stamp()
    db.execute("INSERT INTO run_needs(id,kind,run,work,position,room,agent,text,conversation,state,answer,created,updated) "
               "VALUES(?,?,?,?,-1,'','',?,'meczup','waiting',?,?,?)",
               (need, NEED, need, work, text, json.dumps(files, ensure_ascii=False), now, now))
    notice = chain_voice.say(db, 'meczup', f'hak:{need}', text)
    db.execute('UPDATE run_needs SET notice=? WHERE id=?', (notice, need))
    return text


def gate(database, root, data):
    """Yayın önizlemesinden önce: kaynağı bilinmeyen dış dosya varsa Meczup sorar ve ValueError ile durur.
    Soru ayrı bir işlemde kalıcı olur (önizleme işlemi geri sarılsa da)."""
    with database() as db:
        db.execute('BEGIN IMMEDIATE')
        work, assets = package_assets(db, root, data)
        files = unknown(db, work, assets)
        if not files:
            return
        ask(db, work, files)
    raise ValueError('Yayın durdu: ' + ', '.join(f['name'] for f in files[:4])
                     + (' dosyasının' if len(files) == 1 else ' dosyalarının')
                     + ' kaynağı bilinmiyor. Meczup sohbette sordu; cevabından sonra yeniden önizle.')


def record(db, work, asset, answer):
    """Sahibin cevabını kayda yazar: "kendi" → kendi; başka her cevap kaynak ve lisans olarak saklanır."""
    initialize(db)
    text = ' '.join(str(answer or '').split())[:300]
    origin = 'kendi' if re.search(r'\bkendi\w*', _fold(text)) else 'dis'
    db.execute('INSERT INTO asset_rights VALUES(?,?,?,?,?,?,?) ON CONFLICT(asset) DO UPDATE SET origin=excluded.origin,'
               'source=excluded.source,license=excluded.license,note=excluded.note,updated=excluded.updated',
               (asset, work, origin, text if origin == 'dis' else '', text if origin == 'dis' else '',
                'Sahip sohbette söyledi.', studio.stamp()))
    return origin


def _split(text, files):
    """"a.jpg Pexels; b.ttf Google Fonts" → dosya başına cevap; eşleşmeyen dosyalar bütün cevabı alır."""
    parts = [p.strip() for p in re.split(r'[;\n]+', text) if p.strip()]
    answers = {}
    for part in parts:
        low = _fold(part)
        for f in files:
            stem = _fold(f['name']).rsplit('.', 1)[0]
            if f['id'] not in answers and stem and (stem in low or _fold(f['name']) in low):
                answers[f['id']] = part
    return {f['id']: answers.get(f['id'], text) for f in files}


# ---------------------------------------------------------------- meczup_ihtiyac.OTHER arayüzü

def live(db, need):
    return need['state'] == 'waiting'


def explicit(text):
    return False


def _need(db, need_id):
    import meczup_ihtiyac
    meczup_ihtiyac.initialize(db)
    need = db.execute('SELECT * FROM run_needs WHERE id=? AND kind=?', (need_id, NEED)).fetchone()
    if not need or need['state'] != 'waiting':
        raise ValueError('Bu soru artık cevap beklemiyor.')
    return dict(need)


_UNKNOWN = re.compile(r'^(bilmiyorum|bilmem|emin degilim|hatirlamiyorum|bilinmiyor)\b')


def reply(database, need_id, text, *, via='sohbet', **_):
    import meczup_ihtiyac
    low = meczup_ihtiyac.fold(text)
    if not low:
        return None if via == 'sohbet' else 'Dosyanın nereden geldiğini ve lisansını yazman yeter.'
    if meczup_ihtiyac._DENY.match(low) or _UNKNOWN.match(_fold(text)):
        return decline(database, need_id, via=via)
    with database() as db:
        db.execute('BEGIN IMMEDIATE')
        need = _need(db, need_id)
        files = json.loads(need['answer'] or '[]')
        answers = _split(text, files)
        origins = [record(db, need['work'], f['id'], answers[f['id']]) for f in files]
        meczup_ihtiyac._finish(db, need, 'answered', need['answer'])
    mine = origins.count('kendi')
    if mine == len(origins):
        return 'Tamam, kendi dosyan olarak kaydettim; bölümü yeniden önizleyince yayın sürer.'
    return 'Kaynağı ve lisansı kaydettim; bölümü yeniden önizleyince yayın sürer.'


def decline(database, need_id, *, via='sohbet'):
    import meczup_ihtiyac
    with database() as db:
        db.execute('BEGIN IMMEDIATE')
        need = _need(db, need_id)
        meczup_ihtiyac._finish(db, need, 'declined')
    return 'Tamam; kaynağı bilinmeyen dosya bölümde kaldıkça yayın durur.'
