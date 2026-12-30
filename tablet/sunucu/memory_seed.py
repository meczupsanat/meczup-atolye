"""S6 starting memory: owner-approved channel/series decisions (docs/BASLANGIC_HAFIZASI.md).

The owner approved the list on 3 December 2026; the first open loads it on its
own, without asking again (B6). Each decision is stored with its own scope so it
never leaks into another work, room or project, and can be revoked with one tap
or in chat.

Book texts, drafts and notes are deliberately *not* part of this list: they
are uploaded only to the device's Atölye and never enter the repository.
"""
import json

import workspace_tools as studio
import memory_layers

SEED_VERSION = 1
APPROVED = '2026-12-03T00:00:{:02d}.000000+00:00'  # docs/BASLANGIC_HAFIZASI.md; saniye karar sırasıdır: eserin kararı kanalınkinden önce gelir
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
        return {'state': 'unavailable'}
    row = db.execute("SELECT * FROM memory_seed_state WHERE key='start'").fetchone()
    loaded = {r[0] for r in db.execute('SELECT seed_no FROM memory_decisions WHERE seed_no IS NOT NULL')}
    return {'state': row['state'] if row else 'pending', 'decided': row['decided'] if row else '',
            'version': SEED_VERSION, 'loaded': sorted(loaded)}


def load(db):
    """B6: ilk açılışta kendiliğinden, bir kez. Sahibin daha önce verdiği cevap (yükledi ya da reddetti) geçerli kalır.

    Kararlar onaylandıkları günün tarihini taşır: sahibin sonradan söylediği söz hep önce gelir. Tersini söylediği karar
    geri alınmış olarak yazılır; istenirse Hafıza'dan açılır. Döner: geçerli yazılan karar sayısı."""
    if not memory_layers._ready(db) or db.execute("SELECT 1 FROM memory_seed_state WHERE key='start'").fetchone():
        return 0
    own = [memory_layers._decision_row(r, db) for r in db.execute("SELECT * FROM memory_decisions WHERE state='active' AND seed_no IS NULL")]
    count, skipped = 0, []
    for item in items():
        if db.execute('SELECT 1 FROM memory_decisions WHERE seed_no=?', (item['seed_no'],)).fetchone():
            continue
        near = [d for d in own if d['scope_kind'] == item['scope_kind'] and d['scope_key'].casefold() == item['scope_key'].casefold()]
        later = [d for d, _ in memory_layers.celisen(near, item['note'])]
        identity = memory_layers._insert_decision(db, item, state='revoked' if later else 'active', origin='seed',
                                                  proposer='Başlangıç hafızası', seed_no=item['seed_no'])
        day = APPROVED.format(item['seed_no'])
        db.execute('UPDATE memory_decisions SET created=?,approved=?,revoked=? WHERE id=?',
                   (day, day, memory_layers.stamp() if later else '', identity))
        memory_layers._event(db, identity, 'revoked' if later else 'approved', 'Sonradan söylediğin söz geçerli: ' + later[0]['note'][:200] if later
                             else 'Sahibin 3 Aralık 2026’da onayladığı karar; ilk açılışta kendiliğinden yüklendi.')
        count += not later
        skipped += [item['seed_no']] if later else []
    db.execute('INSERT INTO memory_seed_state VALUES(?,?,?,?)', ('start', 'loaded', memory_layers.stamp(),
                                                                 json.dumps({'version': SEED_VERSION, 'excluded': skipped})))
    return count
