"""Tur 1, madde 2 ve 3 (G2, G5): sohbet takılmaz, Helium tanınır, "Gemini bağlı" ancak cevap veriyorsa yeşildir.

Gerçek sunucu, taklit model; bekleme süreleri kısaltılır (``ILK_SOZ``), sıra ve davranış aynıdır."""
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path[:0] = [str(Path(__file__).resolve().parents[1] / 'sunucu'), str(Path(__file__).resolve().parent)]
import atolye
import deneme_duzeni
import model_catalog
import model_hali
import model_usage

HELIUM, HYDROGEN, FLASH = 'gemini-helium', 'gemini-4-hydrogen', 'gemini-3.8-flash'
KISA = "atolye.ILK_SOZ = (2, 2, 2)"
SOZ = 'Sence sabah erken kalkmak insana iyi gelir mi?'


class Duzen(deneme_duzeni.Atolye):
    """``Atolye``, ama ilk söz iki saniye beklenir ve Gemini'nin listesinde Helium da vardır."""

    def __init__(self, modeller=(HELIUM, *deneme_duzeni.MODELS), **kw):
        super().__init__(**kw)
        self.extra, self.modeller = [KISA], modeller

    def __enter__(self):
        kur = deneme_duzeni.FakeGemini.__init__

        def init(gemini):
            kur(gemini)
            gemini.modeller = self.modeller
        with patch.object(deneme_duzeni.FakeGemini, '__init__', init):
            return super().__enter__()

    def sohbet(self, message=SOZ):
        n, start = len(self.gemini.calls), time.monotonic()
        out = self.soyle(message)
        calls = [c for c in self.gemini.calls[n:] if '"yeni_mesaj"' in c['prompt']]
        print(f"> {message}\n  < {str(out.get('reply') or out)[:200]!r} · {time.monotonic() - start:.1f} sn · {[(c['model'], c['dusunme']) for c in calls]}")
        return out.get('reply', ''), time.monotonic() - start, calls

    def cubuk(self):
        return self.api('/api/atolye')['modelStatus']


class SohbetTakilmasin(unittest.TestCase):
    def test_helium_ilk_aday_ve_dusuk_dusunme(self):
        with Duzen() as a:
            reply, _, calls = a.sohbet()
            self.assertIn('Seni duydum', reply)
            self.assertEqual([(c['model'], c['dusunme']) for c in calls], [(HELIUM, {'thinkingLevel': 'LOW'})])
            self.assertEqual(a.cubuk()['level'], 'ok')

    def test_ilk_soz_gelmezse_yedege_erken_gecer_ve_hatirlar(self):
        with Duzen() as a:
            a.gemini.tepki = lambda model: (20 if model == HELIUM else 0, 200)
            reply, took, calls = a.sohbet()
            self.assertIn('Seni duydum', reply)
            self.assertLess(took, 12)  # olağanı 3-6 sn; ilk modelin 20 saniyesi beklenmedi (yavaş sunucuda da geçerli pay)
            self.assertEqual([c['model'] for c in calls], [HELIUM, FLASH])
            _, took, calls = a.sohbet('Peki akşamları ne yapmalı insan sence?')
            self.assertLess(took, 2)  # az önce geç kalan modelden yeniden başlanmaz
            self.assertNotEqual(calls[0]['model'], HELIUM)
            self.assertEqual(a.cubuk()['level'], 'ok')  # bir model cevap veriyor

    def test_yedek_denenirken_cubuk_cevap_vermiyor_demez(self):
        duzen = Duzen()
        duzen.extra = ['atolye.ILK_SOZ = (2, 12, 12)']  # yedek 3 saniyede cevap verir; 2 saniye tanınınca yavaş sunucuda o da geç sayılıyordu
        with duzen as a:
            a.gemini.tepki = lambda model: (8, 200) if model == HELIUM else (3, 200)
            is_ = threading.Thread(target=a.sohbet)
            is_.start()
            # Yedek model çağrıldı (ilk model düştü), henüz cevap vermedi.
            self.assertTrue(a.bekle(lambda: any(c['model'] == FLASH and '"yeni_mesaj"' in c['prompt'] for c in list(a.gemini.calls)), 15))
            state = a.cubuk()
            is_.join(20)
            self.assertEqual((state['level'], state['label']), ('ok', 'Gemini · yedek model deneniyor'))
            self.assertEqual(a.cubuk()['label'], 'Gemini bağlı')

    def test_hicbiri_cevap_vermezse_kendi_cevaplar_ve_cubuk_yesil_kalmaz(self):
        with Duzen() as a:
            a.gemini.tepki = lambda model: (8, 200)
            reply, took, calls = a.sohbet()
            self.assertLess(took, 12)  # üç model denenir (ADR-059)
            self.assertIn('Model şu an cevap vermiyor', reply)
            state = a.cubuk()
            self.assertEqual((state['level'], state['label']), ('warn', 'Gemini cevap vermiyor'))
            reply, _, calls = a.sohbet('Hala cevap vermiyor mu model')
            self.assertEqual(calls, [])
            self.assertIn('cevap vermiyor', reply)
            self.assertNotIn('kaynak', reply.lower())
            a.gemini.tepki = None
            reply, _, calls = a.sohbet('Bugün sana göre nasıl bir gün, anlatsana biraz?')
            self.assertIn('Seni duydum', reply)
            self.assertIn('süresinde cevap vermedi', calls[-1]['prompt'])  # Meczup kesintiden haberli
            self.assertEqual(a.cubuk()['level'], 'ok')

    def test_google_hatasi_ve_kota_yedege_gecirir(self):
        for code in (503, 429):
            with self.subTest(code=code), Duzen() as a:
                a.gemini.tepki = lambda model: (0, code if model == HELIUM else 200)
                reply, _, calls = a.sohbet()
                self.assertIn('Seni duydum', reply)
                self.assertEqual([c['model'] for c in calls], [HELIUM, HYDROGEN])

    def test_dusunme_ayarini_reddeden_model_ayarsiz_sorulur(self):
        with Duzen() as a:
            son = []
            a.gemini.tepki = lambda model: (0, 400 if a.gemini.calls[-1]['dusunme'] else 200)
            reply, _, calls = a.sohbet()
            self.assertIn('Seni duydum', reply)
            self.assertEqual([(c['model'], bool(c['dusunme'])) for c in calls], [(HELIUM, True), (HELIUM, False)])
            _, _, calls = a.sohbet('Peki ya öğle uykusu, onu sever misin?')
            self.assertEqual([bool(c['dusunme']) for c in calls], [False])  # öğrendi

    def test_oda_sohbeti_de_ayni_yolu_kullanir(self):
        with Duzen() as a:
            work = a.eser('Deniz feneri')
            a.gemini.tepki = lambda model: (20 if model == HELIUM else 0, 200)
            start = time.monotonic()
            a.odaya(work, 'Redaktör', '', 'Bu yazının girişi sence nasıl olmalı?')
            self.assertLess(time.monotonic() - start, 12)
            used = [(c['model'], c['dusunme']) for c in a.gemini.calls if 'girişi sence nasıl' in c['prompt']]
            self.assertEqual(used, [(HELIUM, {'thinkingLevel': 'LOW'}), (FLASH, {'thinkingLevel': 'LOW'})])

    def test_akista_ilk_sozden_sonra_acele_edilmez(self):
        """Düşünme parçası ilk söz sayılmaz; ilk söz geldikten sonra olağan süre işler."""
        class Yanit:
            def __init__(self, lines):
                self.lines = lines

            def __enter__(self):
                return self

            def __exit__(self, *_):
                return False

            def __iter__(self):
                for wait, part in self.lines:
                    time.sleep(wait)
                    yield ('data: ' + atolye.json.dumps({'candidates': [{'content': {'parts': [part]}}]}) + '\n').encode()
        thought, text = {'text': 'hımm', 'thought': True}, {'text': 'Selam'}

        def sor(lines, seen):
            with patch.object(atolye.urllib.request, 'urlopen', lambda *a, **k: Yanit(lines)), atolye.gemini_sohbet():
                atolye.GEMINI_SOHBET.ilk = .5
                return atolye.gemini_stream_request(HELIUM, {}, 'k', seen.append)
        seen = []
        sor([(.1, text), (.9, text)], seen)
        self.assertEqual(seen, ['Selam', 'Selam'])
        with self.assertRaises(atolye.GeminiTimeout) as late:
            sor([(.3, thought), (.3, thought), (.3, text)], [])
        self.assertFalse(late.exception.basladi)


class HeliumTaninir(unittest.TestCase):
    def test_rol_sira_ve_tek_model(self):
        for name in (HELIUM, 'gemini-4-helium'):
            self.assertEqual(model_catalog.role_of(name), 'free_agent')
            self.assertEqual(model_usage.rate_for(name), (150, 750))
            self.assertTrue(model_usage.price_verified(name))
        self.assertIsNone(model_catalog.role_of('gemini-helium-cyber-permissive'))
        live = {HELIUM, 'gemini-4-helium', HYDROGEN, FLASH, 'gemini-3.1-pro-preview', 'gemini-4-neon'}
        self.assertEqual(model_catalog.chain('free_agent', live), [HELIUM, HYDROGEN])
        self.assertEqual(model_catalog.chain('free_agent', live - {HELIUM}), ['gemini-4-helium', HYDROGEN])
        self.assertEqual(model_catalog.chain('free_agent', {HYDROGEN}), [HYDROGEN])
        self.assertEqual(model_catalog.chain('free_agent', live | {'gemini-5-hydrogen'})[0], 'gemini-5-hydrogen')  # yeni kuşak öne geçer
        self.assertEqual(model_catalog.chain('pro', live), ['gemini-3.1-pro-preview', 'gemini-4-neon', HELIUM, HYDROGEN, FLASH])
        self.assertEqual(model_catalog.unknown_models(live), [])
        self.assertEqual(model_catalog.next_after(HELIUM, live), HYDROGEN)

    def test_dusunme_seviyesi_modele_gore(self):
        self.assertEqual([model_catalog.dusunme(m, 'MINIMAL') for m in (HELIUM, HYDROGEN)], ['MINIMAL', ''])
        self.assertEqual([model_catalog.dusunme(m, 'LOW') for m in (HYDROGEN, FLASH, 'gemini-9-xenon')], ['LOW', 'LOW', ''])

    def test_kimlik_ekrana_cikmaz(self):
        import meczup_self
        self.assertEqual(meczup_self.screen_text('Bunu gemini-helium yazdı.'), 'Bunu Helium yazdı.')

    def test_elle_secilen_dusunen_model_dusurulmez(self):
        with atolye.gemini_sohbet():
            self.assertEqual(atolye._dusunme_ayari('gemini-4-carbon'), {})
            self.assertEqual(atolye._dusunme_ayari('gemini-3.1-pro-preview'), {})
        self.assertEqual(atolye._dusunme_ayari(HELIUM), {})  # sohbet dışındaki iş olağan seviyesiyle


class ModelHali(unittest.TestCase):
    def test_son_olay_ve_eskimesi(self):
        self.addCleanup(model_hali.sifirla)
        model_hali.sifirla()
        self.assertIsNone(model_hali.kesinti())
        model_hali.yaz(HELIUM, 'sure')
        self.assertEqual(model_hali.kesinti()['neden'], 'sure')
        model_hali.yaz(FLASH)
        self.assertIsNone(model_hali.kesinti())
        self.assertIn('Helium', model_hali.cumle())
        later = time.monotonic() + model_hali.SURER + 1
        with patch.object(model_hali.time, 'monotonic', lambda: later):
            self.assertIsNone(model_hali.son())
            self.assertFalse(model_hali.gec_kaldi(HELIUM))


if __name__ == '__main__':
    unittest.main()
