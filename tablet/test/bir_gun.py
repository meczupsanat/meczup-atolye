"""Bir günde kaç model çağrısı gidiyor? Aynı gün, aynı haberler; eski ve yeni kodda koşturulup yan yana yazılır.

``PYTHONPATH=sunucu:test python3 test/bir_gun.py`` (``tablet/`` içinden). Taklit modelledir: haber sayısı ve modelin seçiciliği varsayımdır,
gerçek sayı tablette ``Model kullanımı``'ndan okunur. Gün: 20 dakikada bir tarama (72 tur), arada gündem döngüsü.
"""
import html
import json
import re
import sys
from collections import Counter
from datetime import datetime, timedelta, timezone
from email.utils import format_datetime
from pathlib import Path
from unittest.mock import patch
from urllib.parse import quote

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'sunucu'))

import atolye
import character_engine
import test_workflow_operations as fixtures

GUN = datetime(2026, 12, 30, 5, tzinfo=timezone.utc)

# Tablette görülen 19 başlığın kurgu eşdeğerleri: aynı kuruluş, uydurma ad ve konu (gerçekleri yalnız yerelde denendi).
# Hangisinin istendiği denemenin varsayımıdır.
ISTENMEYEN = ("Korkmaz'dan genelge. Ulusal İş Sağlığı ve Güvenliği Konseyi kuruldu", 'Nurettin Karaova',
              "YENİ Dernek 'fon' raporu / Selami Tezgör iddiası",
              'Karşıyakalı çiniciler burada eğitim alıyor! Yüzde 50 tasarrufu öğreniyorlar')
ISTENEN = ('#SusuzYaz', '60 bin liralık su faturası', '#YönetilemeyenKooperatif')
OTEKILER = ('Yeni Yıl', 'arize-phoenix: v23.5.0', "Salih Bayır: Dün, Bugün ve Yarın Arasında: Bir Şaire Geç Kalmış Merhaba...",
            'ORMAN YANIYOR', 'Orman Ormancılara', 'Uzun menzilli araştırma gemisi ve keşif araçları limandan ayrıldı',
            'Fon soruşturmasında yeni gelişme. Eski 4. Daire Başkanı Ulutaş dahil 4 şüpheli tahliye edildi',
            "Fon soruşturmasında yeni gelişme... Danıştay'dan Cemil Oymak kararı: Soruşturma izni kesinleşti!",
            "Bakan Tuna'tan emeklilere nefes aldıracak mesaj", '67 yıldır süren kavga: Kıyı neden hedefte? - Tarık Uysal yazdı',
            'Akaryakıta önce indirim sonra zam geliyor! Fiyat yerinden oynayacak', "Başkan Korkmaz'dan kritik yapay zeka mesajı! Dünyada hakikat krizi")
BASLIKLAR = ISTENMEYEN + ISTENEN + OTEKILER

KONU = ('köy okulu', 'sahaf çarşısı', 'gece otobüsü', 'arı kovanı', 'balıkçı barınağı', 'şehir tiyatrosu', 'taş fırın', 'deniz feneri', 'halk kütüphanesi',
        'yaya köprüsü', 'dağ istasyonu', 'su kemeri', 'pamuk tarlası', 'müze deposu', 'liman vinci', 'çocuk parkı', 'fındık bahçesi', 'gözlemevi',
        'bisiklet yolu', 'maden ocağı')
OLAY = ('için {} imza toplandı', 'yeniden açılıyor, ilk gün {} kişi bekleniyor', 'hakkında {} sayfalık inceleme yayımlandı')


def haberler():
    """(dakika, başlık, özet, yayın günü geriye, yer): 60 ayrı olay, bir kısmı ikinci yayında da var, bir kısmı eski; 19 gerçek başlık araya dağılır."""
    out, n = [], 0
    for tur, olay in enumerate(OLAY):
        for k, konu in enumerate(KONU):
            n += 1
            dakika, il = n * 23 % 1400, ('Bursa', 'Sivas', 'İzmir', 'Hatay', 'Ordu', 'Konya', 'Mersin')[(n + tur) % 7]
            baslik = f"{il} {konu} {olay.format(100 + n)}"
            out.append((dakika, baslik, f'{konu} haberi.', 40 if n % 7 == 0 else 0, 'haber'))
            if n % 3 == 0:  # aynı olay, başka yayın
                out.append((dakika + 25, f'{baslik.split(",")[0]}', baslik + ' ayrıntılar.', 0, 'haber'))
    for k, baslik in enumerate(BASLIKLAR):
        yer = 'X' if baslik.startswith('#') or len(baslik.split()) <= 4 and ':' not in baslik else 'sürüm' if ': v' in baslik else 'haber'
        out.append((30 + k * 70, baslik, '', 0, yer))
    return sorted(out)


def rss(rows, now):
    return ('<rss><channel>' + ''.join(
        f'<item><guid>{quote(t)}</guid><title>{html.escape(t)}</title><link>https://example.org/{quote(t)}</link>'
        f'<description>{html.escape(b)}</description><pubDate>{format_datetime(now - timedelta(days=d))}</pubDate></item>'
        for t, b, d in rows) + '</channel></rss>').encode()


class Model:
    """Üçte birini seçen süzgeç: istenmeyenleri de seçer."""

    def __init__(self):
        self.calls = Counter()

    def __call__(self, prompt):
        if 'Bulgular:' in prompt:
            self.calls['süzgeç'] += 1
            items = []
            for n, title in re.findall(r'^(\d+)\. Başlık: (.+?) \|', prompt, re.M):
                k = sum(map(ord, title))
                keep = title in BASLIKLAR or k % 3 == 0
                hedef = 'is' if k % 4 == 0 else 'paylasim'
                items.append({'no': int(n), 'alaka': 7 if keep else 2, 'keep': keep, 'rooms': ['Tasarı'], 'hedef': [hedef], 'note': 'Söz alınabilir.'})
            return json.dumps({'items': items}, ensure_ascii=False)
        if 'bir kez derinleştir' in prompt:
            self.calls['oda yorumu'] += 1
            return 'Bu gelişmenin bir yüzü de insanların beklemeye alışması.'
        if '"option_a"' in prompt:
            self.calls['öneri'] += 1
            return json.dumps({'title': 'Öneri', 'commentary': 'Bakmaya değer.', 'option_a': 'Not yaz', 'option_b': 'Beklet'}, ensure_ascii=False)
        self.calls['paylaşım yazımı'] += 1
        return json.dumps({'tavir': 'Bekleyen kim?', 'social_copy': 'Bekleyen kim, bekleten kim?'}, ensure_ascii=False)


def gun(hazirla=None):
    """Bir günü oynatır. ``hazirla(db)``: masanın başlangıç hâli. Döner: Counter (çağrı türü → sayı)."""
    import meczup_sesi
    import platform_gundem
    fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
    fx.setUp()
    model, akis = Model(), haberler()
    try:
        with atolye.database() as db:
            platform_gundem.initialize(db)
            if hazirla:
                hazirla(db)
        verilen = set()
        for tur in range(72):
            now = GUN + timedelta(minutes=20 * tur)
            gelen = [r for r in akis if r[0] <= tur * 20 < r[0] + 240]  # haber kaynağın listesinde dört saat durur
            with atolye.database() as db:
                for _, t, _, _, yer in gelen:
                    if yer == 'X' and t not in verilen:
                        verilen.add(t)
                        db.execute('INSERT INTO platform_agenda VALUES(?,?,?,?,0)', ('X', t, 'https://x.com/search?q=' + quote(t), now.isoformat(timespec='seconds')))

            def getir(url):
                if 'releases.atom' in url or 'search' in url and 'topic' not in url and '%23' not in url and not any(quote(t)[:12] in url for t in BASLIKLAR):
                    return rss([], now)
                if 'bing.com' in url or '/search?' in url:  # etiketin ne olduğu aranıyor
                    return rss([(f'{meczup_sesi._kelimeler(t)} neden konuşuluyor', 'Haberin özeti.', 0) for t in ISTENEN + ISTENMEYEN + OTEKILER], now)
                return rss([(t, b, d) for _, t, b, d, yer in gelen if yer != 'X'], now)
            with patch.object(atolye.studio, 'stamp', lambda: now.isoformat(timespec='microseconds')), \
                    patch.object(meczup_sesi, '_oku', return_value={}), patch.object(meczup_sesi, 'tekrar', return_value=''):
                character_engine.tasari_radar_cycle(atolye.database, fetcher=getir, free_model_call=model, now=now, root=atolye.asset_root())
                character_engine.agenda_research_cycle(atolye.database, free_model_call=model, now=now + timedelta(minutes=11), root=atolye.asset_root())
        with atolye.database() as db:
            model.kalan = {'kart': db.execute("SELECT COUNT(DISTINCT source_evidence) FROM character_posts WHERE source_kind='gundem_otomatik'").fetchone()[0],
                           'öneri': db.execute('SELECT COUNT(*) FROM trend_project_pitches').fetchone()[0],
                           'yol': dict(Counter(r[0] for r in db.execute('SELECT state FROM research_routes')))}
        return model
    finally:
        fx.doCleanups()


def kart(db, n, title, state='pending_approval', neden='', yon=''):
    """Masadaki bir paylaşım kartı."""
    now = (GUN - timedelta(days=1)).isoformat()
    row = {'id': f'{n:032x}', 'card': f'{n:032x}', 'platform': 'X', 'title': title, 'topic': title, 'body': 'metin', 'state': state,
           'source_kind': 'gundem_otomatik', 'source_evidence': f'agenda_event:eski{n}', 'created': now, 'updated': now}
    for c in db.execute('PRAGMA table_info(character_posts)').fetchall():
        if c['name'] not in row and c['notnull'] and c['dflt_value'] is None:
            row[c['name']] = 0 if 'INT' in c['type'] else ''
    db.execute(f"INSERT INTO character_posts({','.join(row)}) VALUES({','.join('?' * len(row))})", tuple(row.values()))
    if yon:
        import ret_dersi
        ret_dersi.initialize(db)
        db.execute('INSERT INTO kart_ret VALUES(?,?,?,?,?,?)', (row['id'], title, 'gündem', neden, yon, now))


def dolu(db):
    """Tabletin 30 Aralık'taki hâli: üç kart karar bekliyor."""
    for n in range(3):
        kart(db, n + 1, f'Eski sürümün kartı {n + 1}')


def kararli(db):
    """Sahip kartlara karar verdi: istemediği dördünü konusu yüzünden geri çevirdi, istediği üçünü onayladı."""
    for n, t in enumerate(ISTENMEYEN):
        kart(db, n + 1, t, 'rejected', 'bu konu beni ilgilendirmiyor', 'konu')
    for n, t in enumerate(ISTENEN):
        kart(db, n + 11, t, 'approved')


if __name__ == '__main__':
    for ad, hazirla in (('üç kart beklerken', dolu), ('masa boşken', None), ('sahip karar verdikten sonra', kararli)):
        model = gun(hazirla)
        print(f'{ad}: {sum(model.calls.values())} çağrı · {dict(model.calls)} · {model.kalan}', flush=True)
