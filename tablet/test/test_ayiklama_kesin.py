"""0.87-test.6, 3. madde: Python kesin olanı kendisi ayıklar (0 çağrı). Aynı olayın haberleri tek kayda iner; bayat haber, sürüm notu ve ne
olduğu bulunamayan etiket düşer; yanlış eşleşmeler düzelir. Emin olmadığını elemez."""
import unittest
from datetime import timedelta
from urllib.parse import quote

import atolye
import bir_gun
import character_engine as ce
import finance_desk
import platform_gundem
from test_ayiklama_yer import YerBase, haber


class Kesin(YerBase):
    def sorulan(self):
        return '\n'.join(c for c in self.calls if 'Bulgular:' in c)

    def gelen(self, *rows):
        """rows: (başlık, özet, yayın günü)."""
        raw = ('<rss><channel>' + ''.join(haber(t, abs(hash(t)), day).replace(f'{t} özeti.', b) for t, b, day in rows) + '</channel></rss>').encode()
        ce.tasari_radar_cycle(atolye.database, force=True, fetcher=lambda _u: raw, free_model_call=self.model, now=self.now, root=atolye.asset_root())
        self.now += timedelta(minutes=20)

    BUGUN = 'Wed, 16 Dec 2026 08:00:00 GMT'

    def test_ayni_olay_tek_kayda_iner(self):
        self.gelen(('Hatay’daki taş köprü selden sonra yeniden açıldı', '', self.BUGUN),
                   ('Selden sonra kapanan taş köprü yeniden açıldı', 'Hatay’daki taş köprü selden sonra bugün yeniden trafiğe açıldı.', self.BUGUN))
        self.assertEqual(self.sorulan().count('. Başlık:'), 1)
        self.gelen(('Hatay’da taş köprü selden sonra yeniden açıldı', '', self.BUGUN))  # sonraki turda üçüncü yayın
        self.assertEqual(self.sorulan().count('. Başlık:'), 1)

    def test_elenen_olay_baska_yayinda_gelince_yeniden_sorulmaz(self):
        self.model = lambda p, asil=self.model: self.calls.append(p) or '{"items":[{"no":1,"alaka":1,"keep":false,"note":"İlgisiz."}]}'
        self.gelen(('Ünlü oyuncu yazlık evini satışa çıkardı', '', self.BUGUN))
        self.gelen(('Ünlü oyuncu yazlık evini satışa çıkardı: fiyatı şaşırttı', '', self.BUGUN), ('Yazlık evini satışa çıkardı ünlü oyuncu', '', self.BUGUN))
        self.assertNotIn('Yazlık evini satışa çıkardı ünlü oyuncu', self.sorulan())

    def test_ayni_konunun_ayri_gelismeleri_birlesmez(self):
        ayri = [t for t in bir_gun.BASLIKLAR if t.startswith('Fon soruşturmasında')] + [
            'Merkez Bankası politika faizini 250 baz puan indirdi', 'Merkez Bankası politika faizini 250 baz puan artırdı',
            'Bursa sahaf çarşısı için 101 imza toplandı', 'Bursa sahaf çarşısı için 940 imza toplandı']
        for a, b in ((0, 1), (2, 3), (4, 5)):
            self.calls.clear()
            self.gelen((ayri[a], '', self.BUGUN), (ayri[b], '', self.BUGUN))
            self.assertEqual(self.sorulan().count('. Başlık:'), 2, (ayri[a], ayri[b]))

    def test_bayat_haber_sorulmaz_gunu_bilinmeyen_sorulur(self):
        self.gelen(('Köy okulunun damı akıyor', '', 'Mon, 02 Nov 2026 08:00:00 GMT'), ('Deniz feneri müze oldu', '', ''))
        self.assertNotIn('Köy okulu', self.sorulan())
        self.assertIn('Deniz feneri', self.sorulan())

    def test_surum_notu_sorulmaz_buyuk_surum_ve_urun_haberi_sorulur(self):
        self.gelen(('arize-phoenix: v23.5.0', 'Bug fixes.', self.BUGUN), ('LangGraph 1.9.2', '', self.BUGUN),
                   ('LangGraph 2.0.0', 'Kesilen iş kaldığı adımdan sürer.', self.BUGUN), ('Tabletlere gelen 26.4 güncellemesi pili uzatıyor', '', self.BUGUN))
        said = self.sorulan()
        for t in ('arize-phoenix', 'LangGraph 1.9.2'):
            self.assertNotIn(t, said)
        for t in ('LangGraph 2.0.0', '26.4 güncellemesi'):
            self.assertIn(t, said)


class Etiket(YerBase):
    def tara_etiket(self, ag, *titles):
        with atolye.database() as db:
            platform_gundem.initialize(db)
            for t in titles:
                db.execute('INSERT OR IGNORE INTO platform_agenda VALUES(?,?,?,?,0)', ('X', t, 'https://x.com/search?q=' + quote(t), self.now.isoformat()))

        def getir(url):
            if 'bing.com' in url or 'search?' in url:
                if not ag:
                    raise OSError('ağ yok')
                return ('<rss><channel>' + haber('Susuz yaz: baraj doluluğu dibe vurdu', 1) + '</channel></rss>').encode()
            return b'<rss><channel></channel></rss>'
        ce.tasari_radar_cycle(atolye.database, force=True, fetcher=getir, free_model_call=self.model, now=self.now, root=atolye.asset_root())
        return '\n'.join(c for c in self.calls if 'Bulgular:' in c)

    def test_ne_oldugu_bulunamayan_etiket_duser(self):
        said = self.tara_etiket(True, '#SusuzYaz', '#QwzTmr', 'Burak Vxz', '60 bin liralık su faturası nasıl geldi')
        self.assertIn('#SusuzYaz', said)
        self.assertNotIn('#QwzTmr', said)
        self.assertNotIn('Burak Vxz', said)
        self.assertIn('60 bin liralık', said)  # kendini anlatan söz etiket değildir

    def test_aga_ulasilamadiysa_etiket_elenmez(self):
        self.assertIn('#QwzTmr', self.tara_etiket(False, '#QwzTmr'))


class YanlisEslesme(unittest.TestCase):
    def test_fon_haberi_yarisma_sayilmaz(self):
        fon = [t for t in bir_gun.BASLIKLAR if 'fon' in t.lower()]
        self.assertEqual(len(fon), 3)
        for t in fon:
            self.assertNotEqual(ce.route_topic_to_specialist(t)['domain'], 'firsat_yarisma', t)
            self.assertNotIn('analysis', [r['room'] for r in ce.route_topic_to_specialists(t)], t)
        for t in ('Bağımsız sinemacılara fon desteği başvuruları açıldı', 'Kültür sanat projelerine yeni hibe fonu', 'Genç yazarlara fon çağrısı', 'fon'):
            self.assertEqual(ce.route_topic_to_specialist(t)['domain'], 'firsat_yarisma', t)

    def test_akaryakit_finansindir(self):
        t = next(t for t in bir_gun.BASLIKLAR if t.startswith('Akaryakıt'))
        self.assertEqual(ce.route_topic_to_specialist(t)['room'], 'finance')
        self.assertTrue(finance_desk.gundem_sozu(t))
        for t in ('Faizi sabit tuttular', 'Benzine zam', 'Enflasyonda son durum'):
            self.assertTrue(finance_desk.gundem_sozu(t), t)
        for t in ('Kriptografi sergisi açıldı', 'Köprünün altında kalan araç', 'Kurumuş göl', 'Fedakâr öğretmen'):
            self.assertFalse(finance_desk.gundem_sozu(t), t)


if __name__ == '__main__':
    unittest.main()
