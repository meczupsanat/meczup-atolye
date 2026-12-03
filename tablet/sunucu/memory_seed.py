"""S6 starting memory: owner-approved channel/series decisions (docs/BASLANGIC_HAFIZASI.md).

Nothing is loaded silently. On first open the owner sees the list and loads it
(optionally excluding items) with explicit confirmation, or declines. Each
decision is stored with its own scope so it never leaks into another work,
room or project. Every loaded decision can be revoked with one tap.

Book texts, drafts and notes are deliberately *not* part of this list: they
are uploaded only to the device's Atölye and never enter the repository.
"""
import json

import workspace_tools as studio
import memory_layers

SEED_VERSION = 1
SEED = (
    (1, 'channel', '', ['yayin', 'kredi', 'gorsel'], 'Meczup kimliği',
     'Meczup: kanalın adı, karakter ve mahlas; yüzü hiç görünmeyen gölge siluet.',
     ['yüzünü göster', 'yüzü görün']),
    (2, 'channel', '', ['altyazi', 'yayin'], 'Altyazı ve dublaj',
     'Kanal global: TR + EN altyazı. Dublaj proje ayarıdır; varsayılan yalnız İz ve Gölge\'de açık.', []),
    (3, 'channel', '', ['kredi', 'yayin'], 'Yapay zekâ beyanı ve kredi bloğu',
     'Yapay zekâyla yapılan her iş belirtilir. Onaylı kredi bloğu: "Söz, müzik, senaryo, karakter ve yönetim: '
     'Meczup; vokal kaynak kaydı: Meczup; stüdyo prodüksiyonu ve ses işleme: Suno (yapay zekâ); görsel: yapay '
     'zekâ destekli; kurgu ve renk: Meczup; kısmen yapay zekâ ile üretilmiştir."',
     ['beyansız', 'yapay zeka beyanı olmadan']),
    (4, 'channel', '', ['kredi', 'yayin'], 'Eserin sahipliği',
     'Şiir, söz, müzik, senaryo, karakter ve vokal kullanıcıya ait; Suno yalnız birleştirme ve stüdyo düzenlemesi.',
     []),
    (5, 'channel', '', ['gorsel'], 'Görsel üretim aracı',
     'Görseller Google Flow\'da üretilir; önce Google araçları tercih edilir.', []),
    (6, 'series', 'Ses ve Yankı', [], 'Eser sırası',
     'Altı eser sırası kitap bölümleriyle aynı: Eşik, Tecrit, İç Çöküş, İnsan ve Memleket, Vahdet ve Bekleyiş, Kalan Ses.',
     []),
    (7, 'series', 'Ses ve Yankı', [], 'Vokal ve müzik rengi',
     'Vokal: sıcak, net, orta bölge erkek sesi; fısıltı, pürüz, tizleşme yok; akustik gitar, piyano, hafif yaylı; '
     'duygu aynı sesin katmanlarıyla büyür.', ['fısıltı', 'pürüz', 'tizleş']),
    (8, 'series', 'Ses ve Yankı', [], 'Eser yapısı',
     'Her eser 14 bölüm: 10 şiir bölümü, güfte, beste ve sade icra, düzenleme ve kayıt, final. '
     'Altı eser sonunda tek film.', []),
    (9, 'series', 'Ses ve Yankı', [], 'Görsel dünya',
     'Bütün sahneler gece; dünya karanlığa yakın, karakter kimliksiz. Finalde karakter play\'e basar, '
     'üretim süreci duvara yansır.', ['gündüz', 'güneşli']),
    (10, 'series', 'Ses ve Yankı', [], 'Eşik → Tecrit geçişi',
     'Eşik → Tecrit geçiş cümlesi: "Zamanın sonsuzluğunu ararken…"', []),
    (11, 'series', 'Ses ve Yankı', [], 'Yayın sırası ve Shorts',
     '14 bölüm bitmeden yayın yok. Shorts süresi zorla kısaltılmaz; yalnız videoyu iyileştiriyorsa kısaltılır.',
     ['yayınla', 'yayına al']),
    (12, 'work', 'Eşik', [], 'Bölüm 1 final biçimi',
     'Bölüm 1 final: 16:9, 77,6 sn, TR+EN altyazılı, vokalsiz; Shorts: 9:16, 59,4 sn.', []),
    (13, 'work', 'Eşik', [], 'Bölüm 1 açılış dış sesi',
     'Bölüm 1 açılış dış sesi: "Güzel olan her şey biraz gerçeküstüdür ve şiir gerçek olamayacak kadar '
     'güzel olanın izini sürer."', []),
    (14, 'work', 'Eşik', [], 'Kâğıt ve kapanış kartı',
     'Kâğıtta yalnız iki dize okunur. Kapanış kartı biçimi: "EŞİK · 1/14 · Sıradaki: O Tek Virane".', []),
    (15, 'work', 'Eşik', [], 'Karakter, ses hedefi ve sıradaki bölüm',
     'Karakter: koyu mor gömlek, kıvırcık koyu saç. Ses hedefi -16 LUFS. Klavye sesi şarkının orijinal klavyesi. '
     'Sıradaki: Bölüm 2 "O Tek Virane".', []),
    (16, 'book', 'Kitap', [], 'Kitap · son hal',
     '"Meczup — Bir Asıldan Arta Kalan"; son hal (asıl nüsha) 15 Mayıs 2026; asıl asla değiştirilmez; kitap yayınlanana kadar şiirler kamuya yalnız kısa kesitle çıkar. Kitap metinleri, '
     'taslaklar ve notlar yalnız cihazdaki Atölye\'ye yüklenir, GitHub\'a girmez.',
     ['asıl metni değiştir', 'aslını değiştir', 'githuba yükle']),
    (17, 'series', 'İz ve Gölge', [], 'Format ve pilotlar',
     'Üç kişilik format planlı, şu an iki kişilik. Pilotlar: Barış Manço ve Kimseye Etmem Şikâyet. Dublaj açık.', []),
)


def items():
    return [{'seed_no': no, 'scope_kind': kind, 'scope_key': key, 'topics': topics, 'title': title,
             'note': note, 'forbids': forbids,
             'scope_label': memory_layers.SCOPE_LABELS[kind] + (' · ' + key if key and key != memory_layers.SCOPE_LABELS[kind] else '')}
            for no, kind, key, topics, title, note, forbids in SEED]


def state(db):
    if not memory_layers._ready(db):
        return {'state': 'unavailable', 'items': []}
    row = db.execute("SELECT * FROM memory_seed_state WHERE key='start'").fetchone()
    loaded = {r[0] for r in db.execute('SELECT seed_no FROM memory_decisions WHERE seed_no IS NOT NULL')}
    return {'state': row['state'] if row else 'pending', 'decided': row['decided'] if row else '',
            'version': SEED_VERSION, 'loaded': sorted(loaded),
            'items': items() if not row else [],
            'notice': 'Başka sohbetlerde verdiğin kararlar. Onaylarsan her biri kendi kapsamıyla geçerli karar '
                      'olarak yüklenir ve tek dokunuşla geri alınabilir. Kitap metinleri bu listede yok.'}


def load(db, data):
    if data.get('confirmed') is not True:
        raise ValueError('Başlangıç hafızasını yüklemek için açık onay gerekli.')
    if db.execute("SELECT 1 FROM memory_seed_state WHERE key='start'").fetchone():
        raise ValueError('Başlangıç hafızası zaten sonuçlandı.')
    exclude = data.get('exclude', [])
    if not isinstance(exclude, list) or any(type(x) is not int for x in exclude):
        raise ValueError('Hariç tutulacak kararları numarayla seç.')
    loaded = []
    for item in items():
        if item['seed_no'] in exclude:
            continue
        if db.execute('SELECT 1 FROM memory_decisions WHERE seed_no=?', (item['seed_no'],)).fetchone():
            continue
        identity = memory_layers._insert_decision(db, item, state='active', origin='seed',
                                                  proposer='Başlangıç hafızası', seed_no=item['seed_no'])
        memory_layers._event(db, identity, 'approved', 'Başlangıç hafızası sahip onayıyla yüklendi.')
        loaded.append(identity)
    db.execute('INSERT INTO memory_seed_state VALUES(?,?,?,?)',
               ('start', 'loaded', memory_layers.stamp(),
                json.dumps({'version': SEED_VERSION, 'excluded': sorted(exclude)})))
    return {**state(db), 'loaded_now': len(loaded)}


def decline(db):
    if db.execute("SELECT 1 FROM memory_seed_state WHERE key='start'").fetchone():
        raise ValueError('Başlangıç hafızası zaten sonuçlandı.')
    db.execute('INSERT INTO memory_seed_state VALUES(?,?,?,?)',
               ('start', 'declined', memory_layers.stamp(), '{}'))
    return state(db)
