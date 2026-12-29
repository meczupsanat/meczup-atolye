"""Tur 2, 6. madde (ADR-052): Meczup haberi önce kendisi okur, kendi sözünü söyler; model yalnız cümleyi kurar; yazılan metin yayından
önce denetlenir. Haber kanalı gibi duran, kaynakta olmayan bilgi taşıyan ya da anlaşılmayan metin bir kez yeniden yazdırılır, yine
kalırsa kart açılmaz.

Örneklerdeki haberler ve adlar uydurmadır; sahibin beğendiği ve beğenmediği metinlerin yalnız kuruluşu alındı."""
import time
import unittest

import deneme_duzeni
import karakter
from deneme_duzeni import Atolye
from test_yer_secimi import acik, tara

BASLIK = 'Kamu bankasının köprü kredisi Meclis gündeminde'
SAYFA = '''<html><head><meta property="og:description" content="Vekil Deniz Aral, denetim raporuna dayanarak konuştu."></head><body>
<nav><p>Son dakika haberleri için bizi takip edin, bildirimleri hemen şimdi açın.</p></nav><script>var x = "<p>kod kod kod kod kod kod kod kod kod kod kod</p>";</script>
<article><p>Vekil Deniz Aral, bir kamu bankasının yıllık satışı 12 bin avro olan bir şirkete 25 milyon avro kredi verdiğini söyledi.</p>
<p>Denetim raporuna göre 2019 yılının sonundan beri hiç ödeme yapılmadı. Banka açıklama yapmadı.</p></article></body></html>'''
ETIKET = '#KapatılamayanÇukurlar'
KANAL = ('Kullanıcılar #KapatılamayanÇukurlar etiketi altında belediyelerin yol politikasını ele alıyor. Kimi katılımcılar denetim eksikliğine işaret ederken '
         'kimileri bütçe sorunlarını savunuyor.')
KENDI = ('#KapatılamayanÇukurlar başlığına denk geldiniz mi? Her gün aynı çukurdan geçiyoruz, artık direksiyonu elimiz değil alışkanlığımız kırıyor. '
         'Benim aklım bunu dert etmeyi bırakanlarda. Siz hâlâ kızıyor musunuz, yoksa alıştınız mı?')
OFKE = ('Okurken ben utandım, yapan utanmamış. Yılda 12 bin avro satışı olan şirkete 25 milyon avro kredi vermişler, 2019’un sonundan beri tek kuruş ödeme '
        'yapılmamış. Bunu bir vekil, denetim raporuna dayanarak söylüyor. Kul hakkından da mı korkmaz oldunuz?')


def yaz(*metinler):
    """X'e sırayla bu metinleri yazan taklit model; öteki yerlerde sözü yoktur."""
    kalan = list(metinler)

    def platform(place, prompt):
        if place != 'X' or 'Kaynak başlık:' not in prompt and 'HABER (Meczup' not in prompt:  # arka plandaki günlük nota söz yok
            return {'uymuyor': 'sözüm yok'}
        return {'soz': 'kendi sözüm', 'metin': kalan.pop(0) if len(kalan) > 1 else kalan[0]}
    return platform


def kur(a, *metinler):
    a.gemini.haber = lambda _: ['paylasim']
    a.gemini.platform = yaz(*metinler)
    a.hesap('x', 'threads')


def yazma_istemleri(a):
    """Gündem paylaşımının yazma istemleri (arka planda yazılan günlük not sayılmaz)."""
    return [p for p in a.istemler('PLATFORM METİNLERİ') if 'YENİDEN YAZ' not in p and 'Kaynak başlık:' in p]


def yeniden(a):
    return [p for p in a.istemler('YENİDEN YAZ') if 'HABER: yok' not in p]


class Sohbetsiz(unittest.TestCase):
    def setUp(self):
        for box in (deneme_duzeni.HABERLER, deneme_duzeni.GUNDEM, deneme_duzeni.SAYFALAR, deneme_duzeni.MAKALELER):
            self.addCleanup(box.clear)

    def test_haberin_kendisini_okur(self):
        """Eskiden modele başlıkla "Kaynağın kısa özeti" ve odanın yorumu gidiyordu."""
        with Atolye(ag=True, sosyal=True) as a:
            kur(a, OFKE)
            deneme_duzeni.SAYFALAR[BASLIK] = SAYFA
            tara(a, BASLIK)
            asked = yazma_istemleri(a)[-1]
            for part in ('Deniz Aral', '12 bin avro', '25 milyon avro', '2019 yılının sonundan beri'):
                self.assertIn(part, asked)
            self.assertNotIn('bizi takip edin', asked)
            self.assertNotIn('kod kod', asked)
            self.assertEqual([p['body'] for p in acik(a, BASLIK)['posts']], [OFKE])  # öfke törpülenmez

    def test_etiketin_ne_oldugunu_ogrenmeden_konusmaz(self):
        with Atolye(ag=True, sosyal=True) as a:
            deneme_duzeni.GUNDEM['X'] = [ETIKET, '#BilinmeyenŞey']
            kur(a, KENDI)
            deneme_duzeni.HABERLER[:] = ['Kapatılamayan çukurlar için belediyeye tepki: Yolda kalan sürücüler anlattı']
            self.assertTrue(a.bekle(lambda: a.oku('SELECT COUNT(*) FROM platform_agenda')[0][0] == 2, 100))
            a.gemini.haber = lambda t: ['paylasim'] if t.startswith('#') else []
            a.api('/api/karakter-akisi', {'action': 'radar_scan_now'})
            secerken = next(p for p in a.istemler('Bulgular:') if ETIKET in p)
            self.assertIn('Yolda kalan sürücüler anlattı', secerken.split(ETIKET)[1].split('\n')[0])  # süzerken de biliyordu
            asked = [p for p in yazma_istemleri(a) if ETIKET in p.split('Son paylaşımların')[0]]
            self.assertIn('Yolda kalan sürücüler anlattı', asked[-1])
            self.assertEqual([p['body'] for p in acik(a, ETIKET)['posts']], [KENDI])
            self.assertIsNone(acik(a, '#BilinmeyenŞey'))  # ne konuşulduğunu bulamadı: susar
            self.assertFalse([p for p in yazma_istemleri(a) if 'Kaynak başlık: #BilinmeyenŞey' in p])

    def test_haber_kanali_gibi_duran_metin_yeniden_yazilir(self):
        with Atolye(ag=True, sosyal=True) as a:
            kur(a, KANAL, KENDI)
            tara(a, 'Çukurlar yine kapatılamadı')
            self.assertEqual([p['body'] for p in acik(a, 'Çukurlar yine kapatılamadı')['posts']], [KENDI])
            again = yeniden(a)
            self.assertEqual(len(again), 1)
            self.assertIn('haber kanalı', again[0])

    def test_yine_kalirsa_kart_acilmaz_ve_bir_daha_sorulmaz(self):
        with Atolye(ag=True, sosyal=True) as a:
            kur(a, KANAL)
            for _ in range(2):
                tara(a, 'Çukurlar yine kapatılamadı')
                self.assertIsNone(acik(a, 'Çukurlar yine kapatılamadı'))
            self.assertEqual(len(yeniden(a)), 1)
            self.assertEqual(len(yazma_istemleri(a)), 1)

    def test_meczup_okurken_begenmezse_nedeni_yazana_gider(self):
        with Atolye(ag=True, sosyal=True) as a:
            kur(a, 'Biz yıllardır aynı yoldayız. Ama gelmişler.', KENDI)
            a.gemini.denetim = lambda p: {'X': '“Ama gelmişler”: kim gelmiş, neye?'} if 'Ama gelmişler' in p else {}
            tara(a, 'Çukurlar yine kapatılamadı')
            self.assertIn('kim gelmiş, neye?', yeniden(a)[0])
            self.assertEqual([p['body'] for p in acik(a, 'Çukurlar yine kapatılamadı')['posts']], [KENDI])

    def test_ses_istemde_ve_kisaltma_talimati_yok(self):
        with Atolye(ag=True, sosyal=True) as a:
            kur(a, KENDI)
            tara(a, 'Çukurlar yine kapatılamadı')
            asked = yazma_istemleri(a)[-1]
            self.assertIn('haber hesabı değilsin', asked)
            self.assertIn('kim, kime, neyi, neye', asked)
            for eski in ('içerik hazırlayan uzman', 'abartısız', 'cümleyi bozarsın'):
                self.assertNotIn(eski, asked)

    def test_kart_duzeltmesi_sonraki_habere_gider(self):
        """Eskiden düzeltme, haberi hangi uzman hazırladıysa onun defterinde kalıyordu; gündem istemine hiç girmiyordu."""
        with Atolye(ag=True, sosyal=True) as a:
            kur(a, KENDI)
            tara(a, 'Çukurlar yine kapatılamadı')
            post = acik(a, 'Çukurlar yine kapatılamadı')['posts'][0]
            out = a.api('/api/karakter-akisi', {'action': 'decide', 'id': post['id'], 'decision': 'revise', 'note': 'ünlem işareti kullanma'})
            self.assertNotIn('hata', out)
            tara(a, 'Altın fiyatları yeni rekor kırdı')
            asked = [p for p in yazma_istemleri(a) if 'Altın fiyatları' in p.split('Son paylaşımların')[0]]
            self.assertIn('ünlem işareti kullanma', asked[-1])

    def test_arastirma_ancak_gercekten_bulunduysa(self):
        with Atolye(ag=True, sosyal=True) as a:
            deneme_duzeni.MAKALELER['çukurlar'] = [('Kapatılamayan çukurlar ve sürücü davranışı', 2021)]
            uydurma = 'Bir araştırmaya göre insan aynı çukura üç kez düşünce artık görmüyormuş. Ben hâlâ görüyorum. Siz görüyor musunuz?'
            kur(a, uydurma, KENDI)
            time.sleep(3)  # açık kaynak kapısı arka plan işçisiyle açılır
            tara(a, 'Çukurlar yine kapatılamadı')
            self.assertIn('Kapatılamayan çukurlar ve sürücü davranışı', yazma_istemleri(a)[-1])
            tara(a, 'Kuyruklar uzadı')
            self.assertIn('BULUNAN ARAŞTIRMA: yok', yazma_istemleri(a)[-1])


class Okuma(unittest.TestCase):
    """Açık haber aramasının gerçek biçimi (29 Aralık 2026'da bakıldı): bağlantı http ve yönlendirmeli, özet ayrı alanda."""
    RSS = ('<rss version="2.0"><channel><item><title>Belediye sahildeki ağaçları kesti</title><link>http://www.bing.com/news/apiclick.aspx?ref=FexRss&amp;aid=&amp;'
           'url=https%3a%2f%2fwww.example.com%2fhaber-1&amp;c=1</link><description>Sahildeki 41 ağaç kesildi, mahalleli karşı çıktı.</description>'
           '<pubDate>Fri, 25 Dec 2026 05:55:00 GMT</pubDate></item><item><title>Hava yarın ısınıyor</title><link>http://www.bing.com/news/apiclick.aspx?url='
           'https%3a%2f%2fwww.example.com%2fhava</link><description>Meteoroloji.</description></item></channel></rss>').encode()

    def test_yalniz_baslik_veren_kaynagin_haberini_bulur(self):
        """Genel gündem kaynakları yalnız başlık verir ve haberin sayfasına götürmez; haber aynı konudaki yayından okunur."""
        import tempfile
        from pathlib import Path
        from unittest.mock import patch
        import atolye
        import meczup_sesi
        asked = []

        def fetch(url):
            asked.append(url)
            if 'bing.com/news/search' in url:
                return self.RSS
            if url == 'https://www.example.com/haber-1':
                return '<article><p>Belediye, sahil yolunu genişletmek için 41 ağacı kesti.</p><p>Mahalleli iki gündür nöbet tutuyor, karar mecliste alınmıştı.</p></article>'.encode()
            raise ValueError('Kaynak HTTP 404')
        folder = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(patch.object(atolye, 'DB', Path(folder) / 'atolye.sqlite3'))
        atolye.initialize()
        item = {'title': 'Sahildeki ağaçlar kesildi, mahalleli ayakta', 'url': 'https://news.google.com/rss/articles/CBM', 'body': '', 'published': '2026-12-25'}
        for _ in range(2):
            meczup_sesi.oku(atolye.database, 'e1', item, fetcher=fetch)
        self.assertEqual(len(asked), 2)  # haber bir kez okunur, yönlendirme adresine gidilmez
        with atolye.database() as db:
            found = meczup_sesi.haber(db, 'ev:e1')
        for part in ('nöbet tutuyor', '41 ağaç kesildi', '2026-12-25'):
            self.assertIn(part, found.metin)
        self.assertNotIn('Meteoroloji', found.metin)


class YerelDenetim(unittest.TestCase):
    """0 token: sahibin beğendiği kuruluşlar geçer, şikâyet ettiği kuruluş kalır."""

    def kusur(self, metin, haber='', kaynak=2, arastirma=''):
        import meczup_sesi
        return meczup_sesi.kusur(metin, meczup_sesi.Haber(haber, kaynak, arastirma))

    def test_gecenler(self):
        haber = 'Vekil, yıllık satışı 12 bin avro olan şirkete 25 milyon avro kredi verildiğini, 2019 sonundan beri ödeme yapılmadığını söyledi.'
        for metin in (
                KENDI, OFKE, 'Tüyü bitmemiş yetimin hakkı var o parada ulan! Ar damarınız mı çatladı? Hiç mi yüzünüz kızarmıyor?',
                'Kimi “bu yol tıkandı” diyor, kimi “sokak öyle demiyor”. Benim aklım hiçbir şey demeyenlerde.',
                '….. etiketine baktığımızda klasik bir kısır döngü görüyoruz: eleştiriler yıpratma sayılıyor, savunmalar eskiyi koruma diye okunuyor. En son ne zaman aklettiniz arkadaşlar?',
                'Kime oy vereceğinizi söylemem, haddim değil. Ama sandığa giderken bunu unutmayın be kardeşim.',
                'Bak şimdi, derbide aynı kapıdan giremeyenler aynı köprüye çağırıyorlar hepimizi. Geç mi, evet, geç. Ama gelmişler, var olsunlar, daha çok görmeyi isteriz.',
                'Kilidin de ömrü var. Bugün açamadıkları mektubu yarın okuyacaklar.', 'Bu işi savunuyorum, çünkü başka yolunu görmedim.'):
            self.assertEqual(self.kusur(metin, haber), '', metin)

    def test_kalanlar(self):
        for metin, neden in (
                (KANAL, 'haber kanalı'), ('Konu sosyal medyada gündem oldu ve büyük ilgi gördü.', 'haber kanalı'),
                ('Yetkililerin konuya ilişkin açıklama yaptığı bildirildi.', 'haber kanalı'),
                ('Yüz binlerce insan yollara düştü, ben oturduğum yerden utandım.', 'yüz binlerce'), ('Tam 480 ev yıkılmış, içim almıyor.', '480'),
                ('Bir araştırmaya göre insan alışırmış. Ben alışamadım.', 'araştırma'), ('Bu işi yapanlara oy vermeyin arkadaşlar.', 'oy'),
                ('Bunu burada paylaştım çünkü içime dokundu.', 'paylaştım'), ('Biliyor muydunuz? Günümüzde herkes yorgun.', 'kalıp')):
            self.assertIn(neden, self.kusur(metin, 'Bir haber.'), metin)
        self.assertIn('iki görüş', self.kusur('Kimi haklı buluyor, kimi karşı çıkıyor. Ben ikisini de anlamadım.', 'Tek haber.', kaynak=1))

    def test_ses_metni(self):
        self.assertIn('açık cümle kurarsın', karakter.SES)
        self.assertNotIn('cümleyi bozarsın', karakter.SES)


if __name__ == '__main__':
    unittest.main()
