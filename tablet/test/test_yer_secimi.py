"""Açık not 54, 58, 59 (ADR-041): haber başına tek onay kartı; Meczup nerede konuşacağını kendisi seçer (bir yer, birkaçı ya da
hepsi), her yerde kendi sözüyle; platformun kendi gündemi korunur; sahibin karttan çıkardığı yerden öğrenilir."""
import json
import unittest
from datetime import datetime, timedelta, timezone

import atolye
import ayiklama
import sahte_model
import character_engine
import deneme_duzeni
import social_accounts
import test_workflow_operations as fixtures
import trust_system
import yer_secimi
from deneme_duzeni import Atolye

TEK, BIRKAC, HEPSI = ('Kuantum sonrası şifrelemeye geçiş takvimi açıklandı', 'Kütüphaneler gece de açık kalsın tartışması büyüyor',
                      'Çocuklar için ilk yardım dersi zorunlu oluyor')
SOZLER = {  # Meczup'un her yerde söyleyeceği ayrı söz
    TEK: {'X': ('kilidin de ömrü olduğunu', 'Kilidin de ömrü var. Bugün açamadıkları mektubu yarın okuyacaklar.')},
    BIRKAC: {'X': ('gece açık yer sorusunu', 'Gece açık olan tek yer neden hep çay ocağı?'),
             'Threads': ('sınav gecesi anısını', 'Sınavdan önceki gece kalorifer dibinde ders çalışmıştım. Sizde de var mı böyle bir köşe?'),
             'Instagram': ('ışığı yanan pencereyi', 'Sokakta tek bir pencere yanıyor.\n\nİçeride biri sayfa çeviriyor.')},
    HEPSI: {'X': ('ellerin bilgisini', 'Kalp durunca ilk gelen ambulans değil, yanındaki çocuk.'),
            'Threads': ('kendi bilmezliğini', 'Kırk yaşımda öğrendim boğulan birine nasıl vurulacağını. Siz biliyor musunuz?'),
            'Instagram': ('küçük elleri', 'İki küçük el üst üste.\n\nOkulda öğretilen en sessiz ders bu olabilir.'),
            'YouTube': ('dersin nasıl yapılacağını', 'Bu videoda ilk yardım dersinin sınıfta nasıl işleneceği var; mankenle, oyunla.'),
            'TikTok': ('üç hareketi', 'Üç hareket, bir hayat.')},
}


class Meczup:
    """Taklit modelin seçimi: istemdeki konuya göre nerede söyleyeceği var."""

    def __init__(self, sozler, tur=None):
        self.sozler, self.tur = dict(sozler), tur or {}

    def konu(self, prompt):
        return next((k for k in self.sozler if k in prompt.split('SON KARTLARIN')[0].split('Son paylaşımların')[0]), None)

    def platform(self, platform, prompt):
        found = self.sozler.get(self.konu(prompt), {}).get(platform)
        return {'soz': found[0], 'metin': found[1]} if found else {'uymuyor': f'{platform} için ayrı sözüm yok'}

    def yer(self, prompt):
        konu = self.konu(prompt)
        return {'yer_nedeni': f"{' ve '.join(self.sozler.get(konu, {}))}: sözüm oradakilere.", 'konu_turu': self.tur.get(konu, 'gündem')}


def bagla(a, sozler, tur=None, hesap=('x', 'threads', 'instagram', 'youtube', 'tiktok')):
    meczup = Meczup(sozler, tur)
    a.gemini.haber = lambda _: ['paylasim']
    a.gemini.platform, a.gemini.yer = meczup.platform, meczup.yer
    a.hesap(*hesap)


def tara(a, *titles):
    deneme_duzeni.HABERLER[:] = titles
    return a.api('/api/karakter-akisi', {'action': 'radar_scan_now'})


def kartlar(a):
    """Bugün'deki paylaşım satırları (sahibin gördüğü onaylar)."""
    return [i for i in a.api('/api/bugun')['items'] if i['kind'] == 'character_post' and i['title'] in SOZLER]


def acik(a, title):
    return next((c for c in a.api('/api/karakter-akisi').get('cards', []) if c['title'] == title), None)


class Sohbetten(unittest.TestCase):
    def setUp(self):
        self.addCleanup(deneme_duzeni.HABERLER.clear)
        self.addCleanup(deneme_duzeni.GUNDEM.clear)

    def test_ayni_konunun_ikinci_haberi_ilk_kartta_toplanir(self):
        """ADR-080: etiketi başka, konusu aynı iki gündem tek karttır; yeni bilgi bekleyen kartın metnine girer. Aynı konu mu, Meczup karar verir."""
        ilk, ikinci, baska = '#FilistinİçinGalatadayız', 'FİLİSTİN KANIYOR', 'Kütüphaneler gece de açık kalsın tartışması büyüyor'
        soz = {ilk: {'X': 'Köprünün üstü bu sabah insan doluydu.', 'Threads': 'Galata’da yan yana durduk. Siz nereden izlediniz?'},
               ikinci: {'X': 'Köprünün üstü bu sabah insan doluydu; akşama meydan da doldu.'}, baska: {'X': 'Gece açık olan tek yer neden hep çay ocağı?'}}
        konu = lambda p: next((t for t in (baska, ikinci, ilk) if 'Kaynak başlık: ' + t in p), None)
        with Atolye(ag=True, sosyal=True) as a:
            a.gemini.haber = lambda _: ['paylasim']
            a.gemini.platform = lambda yer, p: {'soz': yer + ' sözü', 'metin': soz[konu(p)][yer]} if yer in soz.get(konu(p), {}) else {'uymuyor': yer + ' için sözüm yok'}
            a.gemini.yer = lambda p: {'yer_nedeni': 'Sözüm oradakilere.', 'konu_turu': 'gündem', 'ayni_kart': 1 if konu(p) == ikinci and ilk in p else 0}
            a.hesap('x', 'threads')
            tara(a, ilk)
            self.assertTrue(a.bekle(lambda: acik(a, ilk), 30))
            tara(a, ikinci)
            self.assertTrue(a.bekle(lambda: acik(a, ikinci), 30))
            self.assertIsNone(acik(a, ilk), 'aynı konuda iki kart açık')
            kart = acik(a, ikinci)
            self.assertEqual({p['platform']: p['body'] for p in kart['posts']}, {'X': soz[ikinci]['X'], 'Threads': soz[ilk]['Threads']})
            self.assertIn('aynı konu', kart['why'])
            self.assertEqual(a.oku("SELECT COUNT(*) FROM character_posts WHERE state='rejected'"), [(0,)])  # ret sayılmaz
            tara(a, baska)
            self.assertTrue(a.bekle(lambda: acik(a, baska), 30))
            self.assertTrue(acik(a, ikinci))

    def test_haber_basina_tek_kart_yerini_meczup_secer(self):
        with Atolye(ag=True, sosyal=True) as a:
            bagla(a, SOZLER)
            tara(a, TEK, BIRKAC)
            a.gun_gecsin(1, ('character_posts',))  # günde en çok iki gündem
            tara(a, HEPSI)
            rows = kartlar(a)
            print()
            for r in rows:
                print(f"  {r['title']} → {r['detail']}")
            self.assertEqual(sorted(r['title'] for r in rows), sorted(SOZLER))  # üç haber, üç kart
            for title, sozler in SOZLER.items():
                card = acik(a, title)
                self.assertEqual({p['platform']: p['body'] for p in card['posts']}, {p: t for p, (_, t) in sozler.items()})
                self.assertIn('sözüm oradakilere', card['why'])
            phone = a.api('/api/telefon-ozet')
            self.assertEqual(sorted(c['title'] for c in phone['character_posts'] if c['title'] in SOZLER), sorted(SOZLER))
            prompt = [p for p in a.istemler(HEPSI) if 'Son paylaşımların' in p][-1]  # son konuyu seçerken öncekileri gördü
            self.assertIn('Son paylaşımların', prompt)
            self.assertIn(TEK, prompt.split('Son paylaşımların')[1])

            # Sahip: Threads çıksın, X'in metni düzelsin, gerisi olduğu gibi; tek onay.
            card = acik(a, BIRKAC)
            ids = {p['platform']: p['id'] for p in card['posts']}
            bodies = {p['id']: p['body'] for p in card['posts']}
            blind = a.api('/api/karakter-akisi', {'action': 'decide', 'id': card['id'], 'decision': 'approve'})
            self.assertIn('hata', blind)  # görülmeyen metin onaylanmaz
            self.assertEqual(a.oku('SELECT COUNT(*) FROM publication')[0][0], 0)
            out = a.api('/api/karakter-akisi', {'action': 'decide', 'id': card['id'], 'decision': 'approve', 'cikar': [ids['Threads']],
                                                'texts': {ids['X']: 'Gece açık olan tek yer çay ocağı olmasın.', ids['Instagram']: bodies[ids['Instagram']]}})
            self.assertNotIn('hata', out)
            self.assertEqual(sorted(a.oku('SELECT platform,body FROM publication')),
                             [('Instagram', SOZLER[BIRKAC]['Instagram'][1]), ('X', 'Gece açık olan tek yer çay ocağı olmasın.')])
            self.assertIsNone(acik(a, BIRKAC))
            self.assertEqual(len(kartlar(a)), 2)

    def test_platformun_gundemi_kendi_yerinde_kalir(self):
        with Atolye(ag=True, sosyal=True) as a:
            konu = 'Sahaf Festivali'
            deneme_duzeni.GUNDEM.update({'X': [konu, 'Derbi'], 'YouTube': [f'Popüler video {n}' for n in range(12)]})
            deneme_duzeni.HABERLER[:] = ['Sahaf Festivali açıldı, eski kitapların arasından 1974 biletleri çıktı']  # etiketin ne olduğu buradan öğrenilir
            bagla(a, {konu: {'X': ('eski kitabı', 'Eski kitabın içinden bilet çıktı: 1974, ikinci mevki.')}})
            a.hesap('youtube')
            self.assertTrue(a.bekle(lambda: a.oku('SELECT COUNT(DISTINCT platform) FROM platform_agenda')[0][0] == 2, 100))
            a.gemini.haber = lambda t: ['paylasim'] if t == konu else []
            a.api('/api/karakter-akisi', {'action': 'radar_scan_now'})
            asked = '\n'.join(a.istemler('Bulgular:'))
            for platform in ('X', 'YouTube'):  # biri ötekini dışarıda bırakmaz
                self.assertIn(f'Platform gündemi: {platform}', asked)
            card = acik(a, konu)
            self.assertEqual([(p['platform'], p['body']) for p in card['posts']], [('X', 'Eski kitabın içinden bilet çıktı: 1974, ikinci mevki.')])


NOW = datetime(2026, 12, 24, 9, tzinfo=timezone.utc)


class KartDuzeni(unittest.TestCase):
    """Sunucusuz düzen: haber verir, kart açar."""

    def setUp(self):
        sahte_model.denetim_gecer(self)
        self.fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(self.fx.doCleanups)
        with atolye.database() as db:
            db.execute('UPDATE character_special_days SET enabled=0')
            for provider in ('x', 'threads', 'instagram', 'youtube', 'tiktok'):
                social_accounts.save_account(db, atolye.DB.parent, provider=provider, account_id='42', label='@meczupsanat',
                                             access_token='deneme', expires_in=90 * 86400)
        self.asked = []

    def model(self, metinler, tur='', neden='Sözüm orada.'):
        def call(prompt):
            self.asked.append(prompt)
            return json.dumps({'metinler': metinler, 'konu_turu': tur, 'yer_nedeni': neden}, ensure_ascii=False)
        return call

    def haber(self, no, title, call, platform=''):
        with atolye.database() as db:
            stamp = NOW.isoformat()
            db.execute("INSERT INTO source_events(id,feed,event_key,revision,published,seen,updated,title,url,body,kind,work,room,opportunity,"
                       "source_hash,publisher) VALUES(?,'radar:Tasarı',?,1,'',?,?,?,?,'Kısa özet.','','','Redaktör',NULL,'h','')",
                       (no, no, stamp, stamp, title, 'https://example.org/' + no))
            db.execute("INSERT INTO research_routes(event,rooms,targets,work,platform,score,note,deep,state,tried,created,updated) VALUES(?,"
                       "'[\"Redaktör\"]','[\"paylasim\"]','',?,8,'Söz alınabilir.','Not.','derinlesti','',?,?)", (no, platform, stamp, stamp))
            ev = {'event_key': 'ev:' + no, 'title': title, 'body': 'Kısa özet.', 'url': 'https://example.org/' + no, 'published': ''}
            out = character_engine._deliver_route(db, ev, character_engine._route_row(db, no), posts_left=2, pitches_left=0, platform='X',
                                                  free_model_call=call, now=NOW)
            state = db.execute('SELECT state FROM research_routes WHERE event=?', (no,)).fetchone()[0]
        return out['posts'], state

    def karar(self, **data):
        with atolye.database() as db:
            return yer_secimi.karar(db, data, decide_post=character_engine.decide_post, model_call=data.pop('model', None))

    def kart(self):
        with atolye.database() as db:
            return yer_secimi.kartlar(db)

    def iki(self, n):
        return {'X': {'soz': f'birinci söz {n}', 'metin': f'Kuşlar bugün erken döndü, saat {n}.'},
                'Threads': {'soz': f'ikinci bir düşünce {n}', 'metin': f'Balkonda çayım soğudu; {n} kere güldüm kendime.'}}


class Kart(KartDuzeni):
    """Zor durumlar: öğrenme, susma, tek metnin kapıya takılması, okunamayan cevap, eski sürümün kartı."""

    def test_karttan_cikarilan_yer_ogrenilir(self):
        for n, tur in enumerate(('futbol', 'futbol maçı', 'Futbol')):
            posts, _ = self.haber(f'e{n}', f'Derbi haberi {n}', self.model(self.iki(n), tur))
            ids = {p['platform']: p['id'] for p in posts}
            self.assertEqual(set(ids), {'X', 'Threads'}, n)
            self.karar(id=posts[0]['id'], decision='approve', texts={ids['X']: posts[0]['body']}, cikar=[ids['Threads']])
        self.assertIn('Derbi haberi 0 (futbol) → Threads', self.asked[1])  # daha birincisinde Meczup bunu görüyor
        posts, _ = self.haber('e5', 'Derbi haberi 5', self.model(self.iki(5), 'futbol'))
        self.assertEqual([p['platform'] for p in posts], ['X'])
        self.assertIn('Threads (bu türü (futbol) oradan 3 kez çıkardın)', posts[0]['pipeline_trace'][-1]['note'])
        posts, _ = self.haber('e6', 'Yeni şiir dergisi', self.model(self.iki(6), 'şiir'))  # başka tür etkilenmez
        self.assertEqual({p['platform'] for p in posts}, {'X', 'Threads'})
        with atolye.database() as db:  # sahip o türü orada bir kez onaylarsa ya da iki ay geçerse unutulur
            self.assertEqual(yer_secimi.cikarilan(db, 'Threads', 'futbol'), 3)
            self.assertEqual(yer_secimi.cikarilan(db, 'Threads', 'futbol', datetime.now(timezone.utc) + timedelta(days=61)), 0)
            self.assertEqual(yer_secimi.cikarilan(db, 'Threads', 'gündem'), 0)
            yer_secimi.ders(db, 'k', 'Threads', 'futbol', 'Derbi', kaldi=True)
            self.assertEqual(yer_secimi.cikarilan(db, 'Threads', 'futbol'), 0)

    def test_soz_yoksa_ya_da_ayniysa_susar(self):
        posts, _ = self.haber('e1', 'Fener onarımı', self.model({
            'X': {'soz': 'ışığın geri dönüşünü', 'metin': 'Kıyıda bir ışık yeniden yanacak.'},
            'Threads': {'soz': 'Işığın geri dönüşünü', 'metin': 'Bambaşka kurulmuş bir cümle ama söz aynı.'},
            'Instagram': {'soz': '', 'metin': 'Söyleyecek sözü olmadan yazılmış.'}, 'YouTube': {'uymuyor': 'video yok'},
            'TikTok': {'soz': 'dalganın sesini', 'metin': 'Kıyıda bir ışık yeniden yanacak.'}}))
        self.assertEqual([p['platform'] for p in posts], ['X'])
        note = posts[0]['pipeline_trace'][-1]['note']
        for part in ('Threads (aynı sözü öteki yerde söyledim)', 'Instagram (oraya ayrı bir sözüm yok)', 'YouTube (video yok)', 'TikTok (oraya özgü'):
            self.assertIn(part, note)

    def test_hicbir_yerde_sozu_yoksa_kart_acilmaz_ve_yeniden_sorulmaz(self):
        sus = {p: {'uymuyor': 'sözüm yok'} for p in ('X', 'Threads', 'YouTube', 'Instagram', 'TikTok')}
        self.assertEqual(self.haber('e1', 'Sıradan haber', self.model(sus)), ([], 'teslim'))
        for _ in range(3):  # günlük not da öyle: bir kez sorulur
            self.assertEqual(character_engine.proactive_cycle(atolye.database, model_call=self.model(sus), now=NOW), [])
        self.assertEqual(len(self.asked), 2)

    def test_okunamayan_secim_sustu_sayilmaz(self):
        self.assertEqual(self.haber('e1', 'Bozuk cevap', self.model({})), ([], 'derinlesti'))
        with atolye.database() as db:
            self.assertFalse(yer_secimi.susuldu(db, 'agenda_event:ev:e1'))

    def test_kendi_gundeminden_gelen_konu_orada_konusulur(self):
        answers = iter([json.dumps({'metinler': {'Threads': self.iki(1)['Threads']}, 'konu_turu': 'kitap'}, ensure_ascii=False),
                        json.dumps({'X': 'Sahafta eski bir bilet görmüşler, içim ısındı.'}, ensure_ascii=False)])

        def call(prompt):
            self.asked.append(prompt)
            return next(answers)
        posts, _ = self.haber('e1', 'Sahaf Festivali', call, platform='X')
        self.assertEqual([p['platform'] for p in posts], ['X', 'Threads'])
        self.assertIn('X gündeminden geldi', self.asked[0])

    def test_gundemde_gecmemesi_yasak_degil_bilgidir(self):
        with atolye.database() as db:
            db.execute("INSERT INTO platform_agenda VALUES('X','#Futbol','https://x.com/a',?,1)", (NOW.isoformat(timespec='seconds'),))
            db.execute("INSERT INTO platform_agenda_state VALUES('X',1,'okunuyor',?)", (NOW.isoformat(),))
        posts, _ = self.haber('e1', 'Kuantum şifreleme', self.model(self.iki(1)))
        self.assertIn('X', [p['platform'] for p in posts])
        self.assertIn('X gündeminde şimdi: #Futbol', self.asked[0])

    def test_kapiya_takilan_metin_kartta_kalir_guvenli_olan_gider(self):
        """Tek kart kapıyı gevşetmez: denetim her metnin kendisinedir."""
        with atolye.database() as db:
            for platform in ('X', 'Threads'):
                trust_system._ensure_unit(db, 'gundem', platform)
                trust_system.grant(db, {'unit': trust_system.unit_key('gundem', platform)})
        metin = {'X': {'soz': 'bir', 'metin': 'Kuşlar bugün erken döndü.'},
                 'Threads': {'soz': 'başka söz', 'metin': 'Ayşe Yılmaz bu işi yüzüne gözüne bulaştırdı, söyleyeyim.'}}
        call = self.model(metin)
        posts, _ = self.haber('e1', 'Göç yolları', lambda p: 'YOK' if 'DİNÎ HÜKÜM' in p else call(p))
        self.assertEqual({p['platform']: p['state'] for p in posts}, {'X': 'meczup_approved', 'Threads': 'pending_approval'})
        card = self.kart()[0]
        self.assertEqual((card['platforms'], card['gone']), (['Threads'], ['X']))
        self.assertIn('Gerçek kişi', card['owner_reason'])
        self.karar(id=card['id'], decision='approve')  # tek metin: eskisi gibi
        self.assertEqual(self.kart(), [])

    def test_kart_kararlari(self):
        posts, _ = self.haber('e1', 'Göç yolları', self.model(self.iki(1)))
        x, threads = posts
        card = x['id']
        for bad in ({}, {'texts': {x['id']: x['body']}}, {'cikar': [threads['id']]}, {'texts': {x['id']: x['body'], threads['id']: ' '}},
                    {'cikar': [x['id'], threads['id']]}):
            with self.assertRaises(ValueError, msg=bad):
                self.karar(id=card, decision='approve', **bad)
        self.assertEqual(len(self.kart()[0]['posts']), 2)  # hiçbiri yarım iş bırakmadı
        # "Threads'teki daha kısa olsun": yalnız o yazılır, X'te kutuda yaptığın değişiklik kaybolmaz
        out = self.karar(id=card, decision='revise', note='Threads’teki daha kısa olsun', texts={x['id']: 'Kuşlar erken döndü.'},
                         model=lambda p: json.dumps({'Threads': 'Çayım soğudu.'}))
        self.assertTrue(out['rewritten'])
        self.assertEqual({p['platform']: p['body'] for p in self.kart()[0]['posts']}, {'X': 'Kuşlar erken döndü.', 'Threads': 'Çayım soğudu.'})
        # model kopya verirse eski metin kalır, kart bozulmaz
        out = self.karar(id=card, decision='revise', note='Threads’teki olmamış', model=lambda p: json.dumps({'Threads': 'Kuşlar erken döndü.'}))
        self.assertFalse(out['rewritten'])
        self.assertEqual(self.kart()[0]['posts'][1]['body'], 'Çayım soğudu.')
        self.karar(id=threads['id'], decision='reject')  # kartın herhangi bir satırı bütün kartı gösterir
        self.assertEqual(self.kart(), [])
        with self.assertRaises(ValueError):
            self.karar(id=card, decision='approve', texts={x['id']: 'a', threads['id']: 'b'})
        with atolye.database() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM publication').fetchone()[0], 0)

    def test_gunluk_not_ve_ozel_gun_de_yerini_secer(self):
        made = character_engine.proactive_cycle(atolye.database, model_call=self.model({'X': {'uymuyor': 'söz yok'}, 'Threads': self.iki(1)['Threads']}), now=NOW)
        self.assertEqual([p['platform'] for p in made], ['Threads'])
        with atolye.database() as db:
            character_engine.add_special_day(db, {'month_day': '12-26', 'title': 'Deniz Feneri Günü'})
        made = character_engine.proactive_cycle(atolye.database, model_call=self.model(self.iki(2)), now=NOW)
        self.assertEqual({p['platform'] for p in made}, {'X', 'Threads'})
        self.assertEqual(len({p['card'] for p in made}), 1)
        self.assertEqual(len(self.kart()), 2)

    def test_eski_surumun_kartlari_acilir(self):
        with atolye.database() as db:
            for topic in ('Bir', 'İki'):
                character_engine.generate_post(db, {'topic': topic, 'platform': 'X', 'body': topic + ' metni.', 'source_kind': 'gundem'})
            db.execute("UPDATE character_posts SET card=''")
        cards = self.kart()
        self.assertEqual(len(cards), 2)
        self.karar(id=cards[0]['id'], decision='approve')
        self.assertEqual([c['id'] for c in self.kart()], [cards[1]['id']])

    def test_okunamayan_platform_basligi_kaybolmaz(self):
        with atolye.database() as db:
            db.execute("INSERT INTO platform_agenda VALUES('X','Sahaf Festivali','https://x.com/a',?,0)", (NOW.isoformat(timespec='seconds'),))
            db.execute('UPDATE character_agenda_feeds SET enabled=0')

        def dolu(_):
            raise RuntimeError('Gemini HTTP 429')

        def getir(url):  # etiketin ne olduğu haberde yazıyor
            return ('<rss><channel><item><title>Sahaf Festivali açıldı</title><link>https://example.org/s</link></item></channel></rss>'
                    if 'bing.com' in url else '<rss/>').encode()
        character_engine.tasari_radar_cycle(atolye.database, force=True, fetcher=getir, free_model_call=dolu, now=NOW, root=atolye.asset_root())
        with atolye.database() as db:
            self.assertEqual([i['title'] for i in ayiklama.bekleyenler(db)], ['Sahaf Festivali'])


if __name__ == '__main__':
    unittest.main()
