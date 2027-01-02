"""0.87-test.6, 4. madde: Python sahipten öğrenir. Onaylanan kart, konusu yüzünden reddedilen kart, işe dönen bulgu ve sohbette söylenen yön
yerel sayıma girer; benzeri gelince Python bunlara bakar. Emin olduğuna model sorulmaz, kalanı toplu sorulur. Elenenlerin küçük bir payı
yine modele gider; hiçbir alan toptan kapanmaz."""
import json
import unittest
from datetime import timedelta

import atolye
import ayiklama
import bir_gun
import character_engine as ce
import ret_dersi
from test_ayiklama_yer import YerBase, haber

BENZER = ("Korkmaz'dan yeni genelge: Ulusal Su Konseyi kuruluyor", "Nurettin Karaova'dan açıklama", "Selami Tezgör'dan 'fon' raporu iddiasına yanıt",
          'Yukarıköylü çiniciler enerji tasarrufu eğitimi alıyor')


class Ogrenme(YerBase):
    def kararlar(self):
        with atolye.database() as db:
            bir_gun.kararli(db)
            db.execute('UPDATE kart_ret SET created=?', (self.now.isoformat(),))
            db.execute('UPDATE character_posts SET updated=?,created=?', (self.now.isoformat(), (self.now - timedelta(days=2)).isoformat()))

    def karar(self, title, body=''):
        with atolye.database() as db:
            return ayiklama.Sayim(db, self.now).karar(title)[0]

    def sorulan(self):
        return '\n'.join(c for c in self.calls if 'Bulgular:' in c)

    def test_karar_oncesi_hepsi_modele_gider(self):
        for t in bir_gun.BASLIKLAR + BENZER:
            self.assertEqual(self.karar(t), '', t)

    def test_19_baslik_karardan_sonra(self):
        self.kararlar()
        for t in bir_gun.ISTENMEYEN + BENZER:
            self.assertEqual(self.karar(t), 'ele', t)
        for t in bir_gun.ISTENEN + ('#SusuzYaz için baraj uyarısı', 'Bir su faturası daha: 60 bin lira'):
            self.assertNotEqual(self.karar(t), 'ele', t)
        for t in bir_gun.OTEKILER:  # hakkında karar olmayanlar Python'un işi değil
            self.assertEqual(self.karar(t), '', t)

    def test_benzeri_modelsiz_elenir_istenen_modelsiz_secilir(self):
        self.kararlar()
        self.tara(BENZER[0], BENZER[3])
        self.assertEqual(self.sorulan(), '')
        self.assertEqual(self.oku('SELECT COUNT(*) FROM source_events')[0][0], 0)
        self.tara('60 bin liralık su faturası mahkemede')
        self.assertEqual(self.sorulan(), '')
        self.assertEqual(self.oku('SELECT r.targets,s.keep FROM research_routes r JOIN source_event_reads s ON s.event=r.event'), [('["paylasim"]', 1)])

    def test_sebepsiz_ve_soyleyis_reddi_konuya_yorulmaz(self):
        with atolye.database() as db:
            for n, (yon, neden) in enumerate((('', ''), ('söyleyiş', 'haber kanalı gibi'))):
                bir_gun.kart(db, n + 1, 'Nurettin Karaova', 'rejected', neden, yon or 'x')
            db.execute("UPDATE kart_ret SET created=?,yon=CASE yon WHEN 'x' THEN '' ELSE yon END", (self.now.isoformat(),))
        self.assertEqual(self.karar('Nurettin Karaova'), '')

    def test_geri_alinan_ret_unutulur_ve_ret_60_gun_gecerlidir(self):
        self.kararlar()
        self.assertEqual(self.karar('Nurettin Karaova'), 'ele')
        with atolye.database() as db:
            for kart, in db.execute("SELECT kart FROM kart_ret WHERE konu='Nurettin Karaova'").fetchall():
                ret_dersi.geri(db, kart)
        self.assertEqual(self.karar('Nurettin Karaova'), '')
        self.now += timedelta(days=61)
        self.assertEqual(self.karar(bir_gun.ISTENMEYEN[0]), '')

    def test_ayni_alandan_baska_konu_kapanmaz(self):
        self.kararlar()
        for t in ("Korkmaz'dan emeklilere bayram ikramiyesi açıklaması", 'Çiniciler elektrik faturasından şikâyetçi', 'Karşıyakalı ustalar taş fırını onardı',
                  'Meclis’te iş güvenliği yasası görüşülüyor'):
            self.assertEqual(self.karar(t), '', t)

    def test_elenenlerin_kucuk_payi_modele_gider_yanlissa_ders_olur(self):
        self.kararlar()
        adlar = ('konuştu', 'gazetecilere anlattı', 'Ankara’da görüştü', 'soruları yanıtladı', 'yola çıktı')
        for ad in adlar[:5]:
            self.tara(f'Nurettin Karaova {ad}')
        self.assertEqual(self.sorulan().count('. Başlık:'), 1)  # dördü elenir, beşincisi sorulur
        self.assertEqual(self.karar('Nurettin Karaova yurda döndü'), '')  # model seçti: Python artık emin değil, sorar

    def test_onerisi_kabul_edilen_bulgu_olumlu_sayilir(self):
        self.hedef['Küçük matbaalar için yeni bir baskı yöntemi tanıtıldı'] = ['is']
        self.tara('Küçük matbaalar için yeni bir baskı yöntemi tanıtıldı')
        with atolye.database() as db:
            db.execute("UPDATE trend_project_pitches SET state='approved',decided=?", (self.now.isoformat(),))
        self.calls.clear()
        self.assertEqual(self.karar('Matbaalar için baskı yöntemi yarışıyor'), 'al')


class SohbettenYon(YerBase):
    def soyle(self, message):
        with atolye.database() as db:
            return ayiklama.sohbetten(db, message, self.now)

    def karar(self, title):
        with atolye.database() as db:
            return ayiklama.Sayim(db, self.now).karar(title)[0]

    def setUp(self):
        super().setUp()
        with atolye.database() as db:
            bir_gun.kart(db, 1, '#YönetilemeyenKooperatif')
            bir_gun.kart(db, 2, 'Köy okulunun damı akıyor')

    def test_yorum_getirebiliriz_olumlu_sayilir(self):
        self.assertTrue(self.soyle('Kooperatif meselesinde yorum getirebiliriz'))
        self.assertEqual(self.karar('#YönetilemeyenKooperatif yeniden gündemde'), 'al')

    def test_bu_konuya_girmeyelim_olumsuz_sayilir(self):
        self.assertTrue(self.soyle('kooperatif konusuna hiç girmeyelim'))
        self.assertEqual(self.karar('#YönetilemeyenKooperatif yeniden gündemde'), 'ele')

    def test_son_soz_gecerlidir(self):
        self.soyle('kooperatif konusuna hiç girmeyelim')
        self.now += timedelta(minutes=1)
        self.soyle('Kooperatif meselesinde yorum getirebiliriz')
        self.assertEqual(self.karar('#YönetilemeyenKooperatif'), 'al')

    def test_soru_belirsiz_ve_kartsiz_soz_sayilmaz(self):
        for m in ('Kooperatif meselesinde yorum getirebilir miyiz?', 'kooperatif nedir', 'balina konusunda yorum getirebiliriz', 'bu konuda konuşabiliriz',
                  'kooperatif kartında yorumu kısalt', 'Kooperatif metninde yorum yapma, kısa yaz'):
            self.assertFalse(self.soyle(m), m)
        self.assertEqual(self.karar('#YönetilemeyenKooperatif'), '')


class GercekSohbet(unittest.TestCase):
    """Söz sohbetten söylenir, kart masada kalır, Meczup her zamanki gibi cevap verir."""

    def test_bekleyen_kart_icin_soylenen_yon_sayilir(self):
        from deneme_duzeni import Atolye
        import deneme_duzeni
        import test_yer_secimi as yer
        self.addCleanup(deneme_duzeni.HABERLER.clear)
        with Atolye(ag=True, sosyal=True) as a:
            yer.bagla(a, yer.SOZLER)
            yer.tara(a, yer.BIRKAC)
            self.assertEqual(len(a.api('/api/karakter-akisi')['cards']), 1)
            self.assertTrue(a.soyle('kütüphaneler meselesinde yorum getirebiliriz')['reply'])
            self.assertEqual(a.oku('SELECT baslik,yon FROM ayiklama_yon'), [(yer.BIRKAC, 1)])
            self.assertEqual(len(a.api('/api/karakter-akisi')['cards']), 1)


class TopluSor(YerBase):
    def tur(self, *titles):
        raw = ('<rss><channel>' + ''.join(haber(t, abs(hash(t))) for t in titles) + '</channel></rss>').encode()
        with atolye.database() as db:
            db.execute("UPDATE tasari_radar_state SET next_due=''")
        out = ce.tasari_radar_cycle(atolye.database, fetcher=lambda _u: raw, free_model_call=self.model, now=self.now, root=atolye.asset_root())
        self.now += timedelta(minutes=20)
        return out

    def sorgu(self):
        return [c for c in self.calls if 'Bulgular:' in c]

    def test_az_haber_birikene_kadar_bekler_kaybolmaz(self):
        self.tur('Köy okulunun damı akıyor')
        self.tur('Deniz feneri müze oldu')
        self.assertEqual(self.sorgu(), [])
        self.tur()
        self.tur()  # bir saat doldu; haberler kaynağın listesinden düşse de sorulur
        self.assertEqual(len(self.sorgu()), 1)
        self.assertEqual(self.sorgu()[0].count('. Başlık:'), 2)
        self.tur()
        self.assertEqual(len(self.sorgu()), 1)

    def test_sekiz_olunca_ve_finansta_beklemez(self):
        self.tur(*(f'{ad} için imza toplandı' for ad in ('Köy okulu', 'Sahaf çarşısı', 'Taş fırın', 'Gözlemevi', 'Su kemeri', 'Balıkçı barınağı', 'Yaya köprüsü', 'Halk kütüphanesi')))
        self.assertEqual(len(self.sorgu()), 1)
        self.tur('Merkez Bankası faizi sabit tuttu')
        self.assertEqual(len(self.sorgu()), 2)

    def test_model_okuyamazsa_haber_kaybolmaz(self):
        asil, self.model = self.model, lambda p: 'kota doldu'
        self.tara('Köy okulunun damı akıyor')
        self.model = asil
        self.tara()
        self.assertIn('Köy okulunun', self.sorgu()[0])
        self.assertEqual(json.loads(self.oku('SELECT targets FROM research_routes')[0][0]), ['paylasim'])


if __name__ == '__main__':
    unittest.main()
