"""ADR-074, ADR-075: Meczup "vereyim mi?" deyip "ver" cevabını alınca iş gerçekten açılır; açılmamış işe "veriyorum" demez.

Sahibin 1 Ocak 2027 gecesi tablette yaşadığı konuşma (yılbaşı mesajını paylaşamadı)."""
import json
import unittest

import anlama
import meczup_intent
from deneme_duzeni import Atolye

AC = '**Merhaba** eseri altında açık bir iş görünmüyor.\n\nYeni yıl ve ilk merhaba metnini Yazı Atölyesi ile Sosyal Medya odasına şimdi açmamı ister misin?'
VER = 'Merhaba eseri için yeni yıl ve ilk merhaba taslaklarını şimdi Yazı ve Sosyal Medya odalarına vereyim mi?'
SOZ = 'Merhaba eserinin yeni yıl ve ilk merhaba metni için Yazı Atölyesi ile Sosyal Medya odasını devreye alıyorum. Taslaklar hazırlandığında masana gelecek.'
ISLER = 'SELECT g.goal,w.title FROM autonomous_goals g LEFT JOIN works w ON w.id=g.work'
ACIK = ('launched', 'waiting')  # waiting: iş alındı, planı arka planda kuruluyor


class Sohbet(unittest.TestCase):
    """Model bağlı: kararı model verir. Taklit model burada sahibin sözüne değil, kendisine verilen karara uyar."""
    acik = None

    def kapat(self):
        if self.acik:
            self.acik, a = None, self.acik
            a.__exit__(None, None, None)

    def tearDown(self):
        self.kapat()

    def ac(self, soru=''):
        self.kapat()
        self.acik = Atolye()
        a = self.acik.__enter__()
        a.gemini.anlar = False
        a.eser('Merhaba')
        a.eser('Başka bir eser')
        if soru:
            a.gemini.sohbet = lambda p: soru
            a.soyle('Yeni yıl için bir şey yapsak mı, ne dersin?')
        return a

    def test_model_anlarsa_isi_kendisi_acar(self):
        for soz in ('e hadi be adam, sabah oldu', 'Aç lan artık', 'ver', 'o dediğini işte', '3 mesaj önce kararlaştırdık ya'):
            with self.subTest(soz=soz):
                a = self.ac(VER)
                a.gemini.sohbet = lambda p: 'Hemen, odalarda.\n⟦yap|iş|Merhaba|Yeni yıl ve ilk merhaba için iki kısa paylaşım metni yaz⟧'
                cevap = a.soyle(soz)
                self.assertEqual(cevap['reply'], 'Hemen, odalarda.')
                self.assertIn((cevap.get('launch') or {}).get('state'), ACIK, cevap)
                isler = a.bekle(lambda: a.oku(ISLER), 30)
                self.assertEqual([t for _, t in isler], ['Merhaba'])
                self.assertEqual(isler[0][0].splitlines()[0], 'Yeni yıl ve ilk merhaba için iki kısa paylaşım metni yaz')

    def test_model_sohbet_derse_kalip_is_acmaz(self):
        a = self.ac(VER)
        a.gemini.sohbet = lambda p: 'Anladım, sonra bakarız.'
        for soz in ('ver bakalım şimdi bir mola', 'tamam', 'Yarın bir yazı yazar mısın diye düşünüyordum'):
            cevap = a.soyle(soz)
            self.assertEqual(cevap['reply'], 'Anladım, sonra bakarız.')
            self.assertIsNone(cevap.get('launch'), soz)
        self.assertEqual(a.oku(ISLER), [])

    def test_satiri_unutup_veriyorum_derse_sozunu_tutar(self):
        a = self.ac(VER)
        a.gemini.sohbet = lambda p: SOZ
        cevap = a.soyle('aynen öyle')
        self.assertIn((cevap.get('launch') or {}).get('state'), ACIK, cevap)
        self.assertEqual([t for _, t in a.bekle(lambda: a.oku(ISLER), 30)], ['Merhaba'])

    def test_getirdigi_isi_duzelttirir_silmeyi_sorar(self):
        a = self.ac()
        a.gemini.sohbet, a.gemini.anlar = None, True
        a.ver('Kuş evleri üzerine kısa bir yazı yaz')
        a.gemini.anlar = False
        a.gemini.sohbet = lambda p: 'Girişi değiştirtiyorum.\n⟦yap|düzelt|1|Giriş bir soruyla başlasın⟧'
        self.assertEqual(a.soyle('giriş beni içine çekmedi ya')['reply'], 'Girişi değiştirtiyorum.')
        self.assertTrue(a.bekle(lambda: a.oku('SELECT 1 FROM hierarchy_chains WHERE revision_round>1'), 60))
        a.bekle(lambda: a.oku("SELECT 1 FROM hierarchy_chains WHERE revision_round>1 AND state LIKE 'awaiting%'"), 60)
        a.gemini.sohbet = lambda p: 'Olur.\n⟦yap|sil|1|⟧'
        cevap = a.soyle('bunu görmek istemiyorum ben')
        self.assertIn('işini mi sileyim', cevap['reply'])
        self.assertEqual(a.oku("SELECT COUNT(*) FROM hierarchy_chains WHERE state='removed'"), [(0,)])

    def test_model_kapaliyken_kelime_kurali_yedektir(self):
        a = self.ac(VER)
        a.gemini.status = lambda p: 429
        cevap = a.soyle('ver')
        self.assertIn((cevap.get('launch') or {}).get('state'), ACIK, cevap)

    def test_satir_hic_gorunmez(self):
        for cevap, isler in (('Olur.\n⟦yap|iş|Eşik|Kapak yazısı\n- kısa\n- sade [1]⟧', [('launch', 'Eşik', 'Kapak yazısı\n- kısa\n- sade [1]')]),
                             ('Olur.\n⟦yap|iş||Kapak yazısı, kıs', [('launch', '', 'Kapak yazısı, kıs')]), ('Olur.\n⟦yap|düzelt|1|Girişi kal', []),
                             ('Olur. [yap|sil|2|]', [('delete', '2', '')]), ('Olur.\n⟦yap|iş|Eşik|⟧', [])):
            self.assertEqual(anlama.eller_oku(cevap), ('Olur.', isler), cevap)
            self.assertEqual(anlama.modelden(cevap), ('Olur.', ''), cevap)

    def test_oda_sohbetinde_de_ayni(self):
        a = self.ac()
        eser = a.eser('Deniz')
        a.gemini.metin = lambda p: '[{"agent":"Şair","text":"Kısaltıyorum.\\n⟦yap|iş|Deniz|Son kıtayı iki dizeye indir⟧"}]' if '"yeni_mesaj": "biraz uzamış' in p else ''
        a.odaya(eser, 'Redaktör', 'Şair', 'biraz uzamış sanki sonu')
        cevap = json.loads(a.oku('SELECT replies FROM conversation ORDER BY created DESC LIMIT 1')[0][0])
        self.assertEqual([r['text'] for r in cevap], ['Kısaltıyorum.'])
        isler = a.bekle(lambda: a.oku(ISLER), 30)
        self.assertEqual([(g.splitlines()[0], t) for g, t in isler], [('Son kıtayı iki dizeye indir', 'Deniz')])
        a.gemini.metin = lambda p: '[{"agent":"Şair","text":"Bence de güzel."}]' if '"yeni_mesaj": "bir şiir yazar' in p else ''
        a.odaya(eser, 'Redaktör', 'Şair', 'bir şiir yazar mıydın benim yerimde olsan')
        self.assertEqual(len(a.oku(ISLER)), 1)

    def test_model_kapaliyken_kayittan_cevap(self):
        a = self.ac()
        a.gemini.anlar = True
        a.ver('Kuş evleri üzerine kısa bir yazı yaz')
        a.gemini.status = lambda p: 429
        for soz in ('göster', 'Getir bakalım', 'oku'):
            self.assertIn('Kuş evleri”, son hâli', a.soyle(soz)['reply'], soz)
        for soz in ('ne bekliyor?', 'Neler bekliyor', 'bekleyen var mı?'):
            self.assertIn('Senden cevap bekleyen', a.soyle(soz)['reply'], soz)
        self.assertNotIn('son hâli', a.soyle('fotoğrafı göster')['reply'])
        a.soyle('kuş evleri yazısını onaylama')
        self.assertEqual(a.oku('SELECT state FROM hierarchy_chains'), [('awaiting_owner_approval',)])
        a.soyle('kuş evleri yazısını onayla')
        self.assertNotEqual(a.oku('SELECT state FROM hierarchy_chains'), [('awaiting_owner_approval',)])

    def test_model_istemeyen_is_kotayi_beklemez(self):
        a = self.ac()
        a.gemini.status = lambda p: 429
        self.assertNotIn('kota', a.soyle('Merhaba için bir kapak tasarla')['reply'])
        self.assertTrue(a.bekle(lambda: a.oku("SELECT 1 FROM personal_runs WHERE error LIKE 'Ekran açılınca%'"), 30))
        self.assertIn('kota', a.soyle('Merhaba için kısa bir tanıtım yazısı yaz')['reply'])

    def test_oda_kapaliyken_kayittaki_sonucu_gosterir(self):
        a = self.ac()
        eser = a.eser('Deniz')
        a.gemini.anlar = True
        a.odaya(eser, 'Redaktör', 'Şair', 'Kuş evleri üzerine kısa bir yazı yaz')
        self.assertTrue(a.bekle(lambda: a.oku("SELECT 1 FROM hierarchy_chains WHERE state LIKE 'awaiting%'"), 60))
        a.gemini.status = lambda p: 429
        a.odaya(eser, 'Redaktör', 'Şair', 'göster')
        self.assertIn('son hâli', json.loads(a.oku('SELECT replies FROM conversation ORDER BY created DESC,rowid DESC LIMIT 1')[0][0])[0]['text'])

    def test_model_gostermek_isterse_metin_kayittan_gelir(self):
        a = self.ac()
        a.gemini.anlar = True
        a.ver('Kuş evleri üzerine kısa bir yazı yaz')
        a.gemini.anlar, a.gemini.sohbet = False, lambda p: 'İşte.\n⟦yap|göster|1|⟧'
        self.assertRegex(a.soyle('hani nerede o')['reply'], r'^İşte\.\n\n“Kuş evleri”, son hâli')

    def test_istem_kaliba_degil_konusmaya_baktirir(self):
        a = self.ac(VER)
        a.soyle('ver')
        istem = a.istemler('ELLERİN')[-1]
        self.assertIn('kalıbından değil', istem)
        self.assertNotIn('⟦istek|', istem)
        self.assertNotIn('vereyim mi?")', istem)


class Soru(unittest.TestCase):
    def test_hangi_soru_is_teklifidir(self):
        for text, want in ((VER, 'Merhaba eseri için yeni yıl ve ilk merhaba taslaklarını şimdi Yazı ve Sosyal Medya odalarına ver'),
                           ('Olur.\n\nKapak metnini hazırlayayım mı?', 'Kapak metnini hazırla'), ('Kısa bir tanıtım yazısı yazmamı ister misin?', 'Kısa bir tanıtım yazısı yaz'),
                           ('Taslakları Yazı Atölyesi’ne doğrudan iş olarak kaydedeyim mi?', 'Taslakları Yazı Atölyesi’ne doğrudan iş olarak kaydet'),
                           ('İki klip için senaryo çıkarayım mı?', 'İki klip için senaryo çıkar')):
            self.assertEqual(meczup_intent.teklif(text), want)
        for text in ('Bunu paylaşayım mı?', 'Paylaşımı sileyim mi?', 'Metni yazayım mı, yoksa kapağı mı çizeyim?', 'Nasılsın?', 'Sana kısaca anlatayım mı?', 'Metni yazayım mı? Sen karar ver.',
                     'Pencereyi açayım mı?', 'Bunu Merhaba kararı olarak ekleyeyim mi?'):
            self.assertEqual(meczup_intent.teklif(text), '', text)

    def test_hangi_soz_onaydir(self):
        for soz in ('ver', 'evet', 'Aç lan artık', 'başlat hadi hızlı', 'tamam', 'olur yap', 'hadi başla ya', 'evet lütfen hemen', 'yaz bakalım', 'hala başlatmadın mı ?'):
            self.assertTrue(meczup_intent.onay(soz), soz)
        for soz in ('hayır', 'verme', 'artık', 'ver ama kısa olsun', 'evet mi hayır mı', 'ne dersin', 'başka zaman', 'tamam da sonra', 'vermeni istemedim'):
            self.assertFalse(meczup_intent.onay(soz), soz)


if __name__ == '__main__':
    unittest.main()
