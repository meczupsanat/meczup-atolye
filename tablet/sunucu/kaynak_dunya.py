"""GEL-026-C4 (a): Kaynak Dünya, boş süs yasağı ve sahibin kaydının korunması (0 token).

Sahip kararı (GEL-026 §4 C4): İz ve Gölge inceleme videolarında sahne dili konunun gerçek nesne dünyasından
kurulur (eski plak, nota kâğıdı, gazete kupürü…); anlam taşımayan boş süs efekti eklenmez; sahibin verdiği gerçek
vokal/konuşma kaydına izinsiz dokunulmaz — görüntü sese uyar.

* **Kaynak dünya** — İz ve Gölge eserinde Görsel ve Kurgu odasının ilk yazanı teslimin başına tek satır
  ``KAYNAK DÜNYA: <3–6 gerçek nesne, yer, doku>`` yazar; sahneleri bunlardan kurar. Eleştiren denetler ve taşır.
  Satır sonraki odaya ve Meczup'a gider, sahibe giden sonuçtan ayrılır (``strip``).
* **Boş süs yasağı** — Görsel ve Kurgu odasının her isteminde kural; teslimdeki süs izleri (lens parlaması,
  parçacık, rastgele glitch…) yerelde bulunur.
* **Sahibin kaydı** — sahibin yüklediği ses dosyaları (``sahip_dosyalari`` + oda ``Kaynaklar`` klasörüne kendiliğinden
  yerleşmiş ses) Görsel ve Kurgu ile Müzik Atölyesi isteminde adıyla ve "dokunma" kuralıyla yer alır; teslimde bu
  kayda kesme/hızlandırma/efekt gibi bir işlem anılırsa yerelde bulunur.

Yerel izler (``traces``) Meczup'un son okumasına ipucu olarak girer (B8'in ``yerel_on_kontrol``u gibi); karar
okumanındır. Soğuk başlangıç (§6.2): izler yalnız ipucu ve kayıt; kendiliğinden düzeltme turu açmaz."""
import re

import workspace_tools as studio

AUDIO = ('.wav', '.mp3', '.m4a', '.aac', '.ogg', '.flac')
OWNER_LIMIT = 8

WORLD_RULE = ("Bu eser bir İz ve Gölge incelemesi: sahne dilini konunun GERÇEK NESNE DÜNYASINDAN kur (ör. eski plak, "
              "nota kâğıdı, gazete kupürü, stüdyo, dönemin sokağı, enstrümanın kendisi). Teslimin EN BAŞINA (KLİŞE "
              "satırından önce) tek satır 'KAYNAK DÜNYA: <3–6 gerçek nesne, yer ya da doku, virgülle>' yaz ve her "
              "sahneyi bunlardan en az birine dayandır; dayanaksız sahne yazma.")
WORLD_CRITIQUE = ("'KAYNAK DÜNYA' satırı varsa sahnelerin gerçekten bu nesnelere dayandığına bak; '## Düzeltilmiş "
                  "teslim'in başına satırı (değiştirdiysen yenisini) taşı.")
ORNAMENT_RULE = ("Boş süs yasağı: anlam taşımayan efekt ekleme — lens parlaması, uçuşan parçacık/toz, rastgele "
                 "glitch, ışık sızıntısı, bokeh, sallantı, kendi kendine zoom, parıltı gibi. Her görsel öğe konunun bir "
                 "şeyini anlatsın; anlatmıyorsa çıkar.")
OWNER_RULE = ("Bunlar sahibin kendi verdiği gerçek ses kayıtları: DOKUNMA — kesme, kırpma, hızlandırma/yavaşlatma, "
              "ton/perde, gürültü temizleme, efekt ya da yeniden seslendirme yok; yalnız yerleştir ve sırala "
              "(nefes/boşluk aralığı kaydın dışında). Görüntü ve kurgu sese uyar, ses görüntüye uydurulmaz. Gerçekten "
              "dokunmak gerekiyorsa teslimde yapma; ilk satıra SORU yaz, Meczup sahibe sorar.")

_HEAD = r'^\s*(?:[-*•]\s*)?(?:\*\*)?\s*'
_TAIL = r'\s*(?:\*\*)?\s*[:：]\s*(?:\*\*)?\s*(.+?)\s*(?:\*\*)?\s*$'
_WORLD = re.compile(_HEAD + r'KAYNAK\s+D[ÜUüu]NYA(?:SI)?' + _TAIL, re.IGNORECASE)
_ORNAMENTS = (
    ('lens parlaması', r'lens ?flare|lens parlama\w*|lens yansima\w*'),
    ('parçacık', r'particle\w*|parcacik\w*|partikul\w*|ucusan toz|toz zerre\w*'),
    ('glitch', r'glitch\w*|rgb kayma\w*'),
    ('ışık sızıntısı', r'light ?leak\w*|isik sizinti\w*'),
    ('bokeh', r'bokeh'),
    ('sallantı', r'camera shake|kamera sallanti\w*|sarsinti efekt\w*'),
    ('parıltı', r'sparkle\w*|glitter\w*|parilti\w*|isilti\w*'),
    ('kendi kendine zoom', r'ken ?burns|rastgele zoom|otomatik zoom'),
)
_TOUCH = re.compile(r'kes(?:il|ip|ilir|ilsin|elim)?\b|kirp\w*|hizlandir\w*|yavaslat\w*|\btempo\w*|\bpitch\b|perde\w*|'
                    r'\bton(?:u|unu)?\s+(?:degis|yukselt|dusur)\w*|gurultu\w*|denoise|\breverb\w*|\becho\b|yanki ekle\w*|'
                    r'efekt\w*|filtre\w*|time ?stretch|yeniden seslendir\w*|uzat\w*|sikistir\w*')


def _has(db, table):
    return bool(db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (table,)).fetchone())


def _fold(text):
    return ' '.join(str(text or '').casefold().replace('i̇', 'i').translate(
        str.maketrans('çğıöşüâîû', 'cgiosuaiu')).split())


def initialize(db):
    db.execute("""CREATE TABLE IF NOT EXISTS sahip_dosyalari(
        asset TEXT PRIMARY KEY, work TEXT NOT NULL, name TEXT NOT NULL, created TEXT NOT NULL)""")


def mark_owner(db, work, asset, name):
    """Sahibin yüklediği dosya (yükleme yolu; 0 token). Döner: yazıldı mı."""
    initialize(db)
    return db.execute('INSERT OR IGNORE INTO sahip_dosyalari VALUES(?,?,?,?)',
                      (asset, work or '', str(name or '')[:200], studio.stamp())).rowcount > 0


def owner_recordings(db, work):
    """Eserde sahibin verdiği ses kayıtları: [{'id','name'}] (yeni → eski, en çok 8). Atölye'nin ürettiği dublaj
    ve oda teslimleri sayılmaz."""
    if not work:
        return []
    initialize(db)
    rows = db.execute(
        'SELECT a.id, a.name FROM assets a WHERE a.work=? AND a.url IS NULL AND ('
        ' a.id IN (SELECT asset FROM sahip_dosyalari)'
        ' OR a.id IN (SELECT asset FROM room_files WHERE kind=\'Kaynaklar\' AND agent=\'\')'
        ') ORDER BY a.created DESC LIMIT 40' if _has(db, 'room_files') else
        'SELECT a.id, a.name FROM assets a WHERE a.work=? AND a.url IS NULL AND '
        'a.id IN (SELECT asset FROM sahip_dosyalari) ORDER BY a.created DESC LIMIT 40', (work,)).fetchall()
    made = set()
    if _has(db, 'episode_dubs'):
        made = {r[0] for r in db.execute('SELECT asset_id FROM episode_dubs WHERE work=?', (work,))}
    out = []
    for r in rows:
        if str(r['name']).lower().endswith(AUDIO) and r['id'] not in made:
            out.append({'id': r['id'], 'name': r['name']})
    return out[:OWNER_LIMIT]


def is_inceleme(db, work):
    try:
        import atelier_hierarchy
        return atelier_hierarchy.get_work_dna(db, work)['dna_id'] == 'iz_ve_golge'
    except (ValueError, KeyError, TypeError):
        return False


def prompt_part(db, work, room, role):
    """Oda istemine giren kısım (0 token)."""
    part = {}
    if room == 'Kurgu':
        part['bos_sus_yasagi'] = ORNAMENT_RULE
        if is_inceleme(db, work):
            part['kaynak_dunya'] = WORLD_CRITIQUE if role == 'critique' else WORLD_RULE
    if room in ('Kurgu', 'Müzisyen'):
        owned = owner_recordings(db, work)
        if owned:
            part['sahibin_kayitlari'] = {'kural': OWNER_RULE, 'dosyalar': [o['name'] for o in owned]}
    return part


def split(text):
    """Teslimden KAYNAK DÜNYA satırı → (satırsız metin, satır|'')."""
    found, keep = '', []
    for line in str(text or '').split('\n'):
        hit = _WORLD.match(line)
        if hit:
            found = found or ' '.join(hit.group(1).split())[:300]
            continue
        keep.append(line)
    return '\n'.join(keep).strip(), found


def strip(text):
    return split(text)[0]


def ornaments(text):
    """Teslimdeki boş süs izleri (etiketler, sırayla, tekrarsız)."""
    folded = _fold(text)
    return [label for label, pattern in _ORNAMENTS if re.search(pattern, folded)]


def _stem(name):
    base = _fold(name).rsplit('.', 1)[0]
    return base if len(base) >= 3 else ''


def touches(text, owned):
    """Teslimde sahibin kaydı bir işlemle aynı satırda anılıyor mu → [kayıt adı]."""
    stems = [(o['name'], _stem(o['name'])) for o in owned]
    stems = [(n, s) for n, s in stems if s]
    found = []
    for line in str(text or '').split('\n'):
        folded = _fold(line)
        if not _TOUCH.search(folded):
            continue
        for name, stem in stems:
            if stem in folded and name not in found:
                found.append(name)
    return found


def traces(db, work, deliveries):
    """Meczup'un son okumasına yerel ipuçları (0 token): [tek satır]. ``deliveries``: [{'oda','teslim'}]
    (oda kimliği — ``Kurgu``, ``Müzisyen`` …)."""
    owned = owner_recordings(db, work)
    inceleme = is_inceleme(db, work)
    out = []
    for item in deliveries:
        room, text = item.get('oda'), str(item.get('teslim') or '')
        if room == 'Kurgu':
            found = ornaments(text)
            if found:
                out.append('Görsel ve Kurgu: boş süs izi — ' + ', '.join(found))
            if inceleme and not split(text)[1]:
                out.append('Görsel ve Kurgu: KAYNAK DÜNYA satırı yok (sahneler konunun gerçek nesnelerine dayanmıyor olabilir)')
        if room in ('Kurgu', 'Müzisyen') and owned:
            hit = touches(text, owned)
            if hit:
                out.append(f"{'Görsel ve Kurgu' if room == 'Kurgu' else 'Müzik Atölyesi'}: sahibin kaydına işlem "
                           f"anılıyor — {', '.join(hit[:3])}")
    return out[:6]


READ_RULE = ("(8) 'yerel_teknik_izler' yalnız ipucudur, teslimde doğrula: anlam taşımayan boş süs efekti, sahibin "
             "gerçek ses kaydına izinsiz işlem (kesme, hızlandırma, efekt) ya da İz ve Gölge'de gerçek nesne "
             "dünyasına dayanmayan sahne gerçekse KARAR: DÜZELT ve tek maddede söyle. ")
