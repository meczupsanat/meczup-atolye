"""0.87-test.4 ve öncesi, seçilen her haber için odaya "Atölye neyi kullanabilir?" diye soruyordu; oda da her habere bir fayda uyduruyordu
("bir fincan ustasının zammı… Atölye'de kullanılabilir"). O yorumlar kayıtta kalır, işe başlayan odanın önüne kaynak, ders ya da esin diye çıkmaz.

Eski veriyi tabletteki sürümün (0.87-test.3) kendi kodu yazar; aynı veri bu sürümle açılır ve sahip sohbetten iş verir."""
import tempfile
import unittest
from pathlib import Path

import deneme_duzeni
from deneme_duzeni import Atolye, eski_kod

TABLETTEKI = '18f1e88a8d0e90160a5680b8d235265ea5043d11'  # v0.87-test.3
ZORLAMA = 'ZORLAMA-YORUM: Taş fırın ekmeği ustasının sözleri Atölye için uyarlanabilir.'
YENI = 'YENI-YORUM: Taş fırında odun ateşi ekmeğin kabuğunu kalın yapar.'
ESERSIZ, ESERLI = 'Taş fırın ekmeği ustaları kursta buluştu', 'Taş fırın ekmeği sergisi: Kabuk kitabı da rafta'
IS = 'Taş fırın ekmeği üzerine kısa bir yazı yaz'


def odaya(prompt, yorum):
    return yorum if 'uzmanısın' in prompt[:200] and 'Meczup bu bulguyu sana verdi' in prompt else ''


class EskiOdaYorumu(unittest.TestCase):
    def setUp(self):
        self.addCleanup(deneme_duzeni.HABERLER.clear)
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.data = Path(self.temp.name) / 'Meczup'

    def _tara(self, a, *haber):
        deneme_duzeni.HABERLER[:] = haber
        a.gemini.haber = lambda title: ['is'] if 'aş fırın' in title or 'odun' in title else []
        a.api('/api/karakter-akisi', {'action': 'radar_scan_now'})
        a.bekle(lambda: a.oku("SELECT COUNT(*) FROM research_routes WHERE deep!=''")[0][0] >= len(haber), 90)

    def test_eski_zorlama_yorum_odanin_onune_cikmaz_kaydi_durur(self):
        kod = eski_kod(TABLETTEKI, Path(self.temp.name) / 'kod')
        if kod is None:
            self.skipTest('Geçmişte 0.87-test.3 yok (sığ klon)')
        with Atolye(data=self.data, kod=kod, ag=True) as eski:
            eski.eser('Kabuk')  # haberde adı geçen eser: yorum onun dersine ve Esin Atlası'na da düşer
            eski.gemini.metin = lambda p: odaya(p, ZORLAMA)
            self._tara(eski, ESERSIZ, ESERLI)
            yorumlar = eski.oku("SELECT deep FROM research_routes WHERE deep LIKE '%ZORLAMA%'")
            self.assertEqual(len(yorumlar), 2, eski.oku('SELECT event,targets,state,deep FROM research_routes'))
            self.assertTrue(eski.oku("SELECT 1 FROM work_lessons WHERE note LIKE '%ZORLAMA%'"))
            once = [eski.oku('SELECT COUNT(*) FROM ' + t)[0][0] for t in ('source_events', 'research_routes', 'work_lessons', 'inspiration_atoms')]
        deneme_duzeni.HABERLER.clear()
        with Atolye(data=self.data, ag=True) as a:
            for soz in (IS, 'Kabuk eseri için taş fırın ekmeği üzerine bir tanıtım yazısı yaz', 'Kaldırım taşlarının tarihini araştır'):
                self.assertTrue(a.ver(soz)[2], soz)
            ajan = [c['prompt'] for c in a.gemini.calls if 'Bulgular:' not in c['prompt'] and '"yeni_mesaj"' not in c['prompt']]
            self.assertEqual([p[:160] for p in ajan if 'ZORLAMA' in p], [])
            self.assertEqual([p[:160] for p in ajan if ESERSIZ in p], [])  # haberin kendisi de o zorlama gerekçeyle seçilmişti
            self.assertEqual([a.oku('SELECT COUNT(*) FROM ' + t)[0][0] for t in ('source_events', 'research_routes', 'work_lessons', 'inspiration_atoms')], once)

    def test_bu_surumun_yorumu_odaya_gider(self):
        with Atolye(data=self.data, ag=True) as a:
            a.gemini.metin = lambda p: odaya(p, YENI)
            self._tara(a, 'Taş fırın ekmeği yeniden odun ateşinde')
            self.assertTrue(a.ver(IS)[2])
            self.assertTrue([1 for c in a.gemini.calls if 'YENI-YORUM' in c['prompt'] and 'ajanısın' in c['prompt'][:200]])


if __name__ == '__main__':
    unittest.main()
