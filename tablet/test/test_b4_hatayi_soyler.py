"""B4 (ADR-030, Asr: hakkı tavsiye): Meczup hatayı söyler, pohpohlamaz. Sahibin yeni sözü kayıtlı kararıyla çelişiyorsa
sessiz kalmaz; model açıkken bunu kural ve kayıtla bilir, karar kaydedilirken modelsiz söyler. Hepsi sohbetten."""
import unittest

import atolye
import meczup_self
import sohbet_eylem
import test_workflow_operations as fixtures
from deneme_duzeni import Atolye


class Sohbetten(unittest.TestCase):
    def soyle(self, a, said):
        reply = a.soyle(said)
        self.assertNotIn('hata', reply, f'{said}: {reply}')
        print(f'> {said}\n  < {reply["reply"][:300]}')
        return reply['reply']

    def gecerli(self, a):
        return [r[0] for r in a.oku("SELECT note FROM memory_decisions WHERE state='active' AND origin='chat' ORDER BY created")]

    def test_celisen_karari_soyler_son_soz_gecer_geri_alinir(self):
        with Atolye(key=False) as a:
            a.eser('Kıyı')
            self.assertNotIn('demiştin', self.soyle(a, 'Karar: Kıyı eserinde dublaj olmasın'))
            self.assertNotIn('demiştin', self.soyle(a, 'Karar: Kıyı eserinde altyazı beyaz olsun'))
            reply = self.soyle(a, 'Karar: Kıyı eserinde dublaj olsun')
            self.assertIn('“Kıyı eserinde dublaj olmasın” demiştin', reply)
            self.assertEqual(self.gecerli(a), ['Kıyı eserinde altyazı beyaz olsun', 'Kıyı eserinde dublaj olsun'])
            self.soyle(a, 'geri al')
            self.assertEqual(self.gecerli(a), ['Kıyı eserinde dublaj olmasın', 'Kıyı eserinde altyazı beyaz olsun'])
            self.soyle(a, 'Karar: Kıyı eserinde yazılar en çok iki paragraf olsun')
            self.assertIn('en çok iki paragraf olsun” demiştin', self.soyle(a, 'Karar: Kıyı eserinde yazılar en çok beş paragraf olsun'))

    def test_model_kayitli_karari_ve_kurali_bilir(self):
        with Atolye() as a:
            a.eser('Kıyı')
            a.eser('Bozkır')
            self.soyle(a, 'Karar: Kıyı eserinde dublaj olmasın')
            self.soyle(a, 'Karar: Bozkır eserinde rakam olmasın')
            for n in range(7):  # karar eski konuşmada kalsın: geçmişten değil kayıttan bilinmeli
                a.soyle(('bugün hava güzel', 'çay koydum', 'kitap okudum', 'yürüdüm biraz', 'yemek yedim', 'dinlendim', 'müzik açtım')[n])
            self.soyle(a, 'Kıyı için İngilizce dublaj yapsak harika olur bence')
            prompt = a.istemler('dublaj yapsak harika olur bence')[-1]
            self.assertIn(meczup_self.DURUSTLUK, prompt)
            memory = prompt[prompt.index('"hafıza_katmanları"'):prompt.index('"uzman_işleri"')]
            print('istemdeki çelişki:', memory[memory.index('"çelişkiler"'):][:200])
            self.assertRegex(memory, r'"çelişkiler":\[\{[^]]*dublaj')
            self.assertIn('Kıyı eserinde dublaj olmasın', memory)
            self.assertNotIn('Bozkır eserinde rakam', memory)


class Kayit(unittest.TestCase):
    def setUp(self):
        self.fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(self.fx.doCleanups)

    def kaydet(self, *notes):
        """Kararları sırayla kaydeder → (son cevap, geçerli kararlar)."""
        with atolye.database() as db:
            db.execute('DELETE FROM memory_decisions')
            for note in notes:
                reply, _, _ = sohbet_eylem._run(db, 'decision', note, work=self.fx.work)
            return reply, [r[0] for r in db.execute("SELECT note FROM memory_decisions WHERE state='active' ORDER BY created")]

    def test_tersi_soylenen(self):
        for old, new in (('dublaj olmasın', 'dublaj olsun'), ('her videoda altyazı olsun', 'videolarda altyazı olmasın'),
                         ('metinler kısa olsun', 'metinler uzun olsun'), ('bölümler 8 dakika olsun', 'bölümler 12 dakika olsun'),
                         ('emoji kullanılmasın', 'emoji kullanılsın')):
            reply, active = self.kaydet(old, new)
            self.assertIn(f'“{old}” demiştin', reply, (old, new))
            self.assertEqual(active, [new])

    def test_celismeyen_karara_uyari_yok(self):
        for old, new in (('dublaj olmasın', 'altyazı olsun'), ('metinler kısa olsun', 'başlıklar büyük harf olsun'), ('dublaj olmasın', 'dublaj hiç olmasın'),
                         ('bölümler 8 dakika olsun', 'tanıtım 30 saniye olsun'), ('kapak mavi olsun', 'müzik piyano olsun'),
                         ('yüz görünmesin', 'eller görünsün'), ('ilk sahne karanlık olsun', 'son sahne aydınlık olsun'),
                         ('Instagram için 3 görsel olsun', 'X için 1 görsel olsun')):
            reply, active = self.kaydet(old, new)
            self.assertNotIn('demiştin', reply, (old, new))
            self.assertEqual(active, [old, new])

    def test_bir_kismi_celisen_karar_silinmez(self):
        old = 'dublaj olmasın, altyazı iki dilde olsun'
        reply, active = self.kaydet(old, 'dublaj olsun')
        self.assertIn('demiştin', reply)
        self.assertIn('İkisi de duruyor', reply)
        self.assertEqual(active, [old, 'dublaj olsun'])


if __name__ == '__main__':
    unittest.main()
