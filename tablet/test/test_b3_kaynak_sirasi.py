"""B3 (ADR-030, Alak; GEL-027 §5): kaynaklar çelişince önce sahibin kararı, sonra resmî ve akademik kaynak, sonra haber.
Haberi ve resmî duyuruyu Araştırmacı getirir, soru sohbetten sorulur."""
import unittest

import atolye
import bilgi_kasasi
import deneme_duzeni
import modelsiz
import test_workflow_operations as fixtures
from deneme_duzeni import Atolye

HABER = 'Gölköy nüfusu patladı: Gölköy nüfusu 48 bin oldu, Gölköy esnafı nüfusun artmasına sevindi'
RESMI = ('Gölköy nüfusu 31 bin olarak açıklandı', 'https://www.tuik.gov.tr/golkoy-nufus')


class Sohbetten(unittest.TestCase):
    def test_resmi_kaynak_haberin_onunde(self):
        self.addCleanup(deneme_duzeni.HABERLER.clear)
        deneme_duzeni.HABERLER[:] = [HABER, RESMI]
        with Atolye(ag=True) as a:
            a.gemini.haber = lambda title: ['is']
            a.api('/api/karakter-akisi', {'action': 'radar_scan_now'})  # arka plan taraması az haberi biriktirir, elle tarama beklemez
            self.assertTrue(a.bekle(lambda: a.oku("SELECT COUNT(*) FROM kasa_kaynak WHERE tur='haber'")[0][0] == 2, 120), 'haberler kasaya girmedi')
            a.soyle('Gölköy nüfusu sence neden önemli?')
            prompt = a.istemler('"yeni_mesaj":"Gölköy nüfusu sence')[-1]
            vault = prompt[prompt.index('"kasa":'):]
            print('istemdeki kasa:', vault[:420])
            self.assertLess(vault.index('31 bin'), vault.index('48 bin'))
            self.assertIn('"derece":"resmî"', vault)
            self.assertRegex(prompt, r'(?i)çeliş')
            a.gemini.status = lambda _: 429
            reply = a.soyle('Gölköy nüfusu kaç?')['reply']
            print('> Gölköy nüfusu kaç?\n  <', reply)
            self.assertIn('31 bin', reply)
            self.assertIn('Kaynak: resmî kaynak', reply)
            self.assertIn('tuik.gov.tr', reply)
            self.assertNotIn('48 bin', reply)
            # Sahibin kararı ikisinin de önünde.
            a.eser('Gölköy belgeseli')
            print('  <', a.soyle('Karar: Gölköy belgeseli eserinde Gölköy nüfusu 30 bin diye geçsin')['reply'])
            reply = a.soyle('Gölköy nüfusu kaç?')['reply']
            print('> Gölköy nüfusu kaç?\n  <', reply)
            self.assertIn('30 bin', reply)


class Sira(unittest.TestCase):
    def setUp(self):
        fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        fx.setUp()
        self.addCleanup(fx.doCleanups)

    def yaz(self, db, ref, tur, text, url='', **more):
        bilgi_kasasi.yaz(db, ref, tur, [('', text)], ad=more.pop('ad', ref), url=url, imza='1', **more)

    def test_derece(self):
        for tur, url, want in (('haber', 'https://example.org/a', 'haber'), ('haber', 'https://www.tcmb.gov.tr/duyuru', 'resmî'),
                               ('okuma', 'https://resmigazete.gov.tr/x', 'resmî'), ('okuma', 'https://blog.example.com/x', 'web sayfası'),
                               ('okuma', 'https://tr.wikipedia.org/wiki/X', 'ansiklopedi'), ('okuma', 'https://doi.org/10.1/x', 'akademik'),
                               ('haber', 'https://sahte-gov.tr.example.com/a', 'haber'), ('haber', 'https://notgov.tr/a', 'haber'),
                               ('haber', 'https://example.org/?u=www.tuik.gov.tr', 'haber'), ('arxiv', 'https://arxiv.org/abs/1', 'akademik'),
                               ('okuma', 'https://www.boun.edu.tr/x', 'akademik'), ('haber', 'https://www.federalreserve.gov/x', 'resmî'),
                               ('wikipedia', 'https://tr.wikipedia.org/wiki/X', 'ansiklopedi'), ('belge', '', 'sahibin dosyası')):
            self.assertEqual(bilgi_kasasi.derece(tur, url), want, (tur, url))

    def test_ilgisiz_resmi_kaynak_one_gecmez(self):
        with atolye.database() as db:
            self.yaz(db, 'haber:1', 'haber', 'Kahve ithalatı için gümrük vergisi yeni yılda değişiyor', 'https://example.org/1')
            self.yaz(db, 'haber:2', 'haber', 'Kahve üreticileri için yeni bir toplantı duyurusu', 'https://www.tarim.gov.tr/2')
            found = [h['ref'] for h in bilgi_kasasi.ara(db, 'kahve ithalatı gümrük vergisi yeni')]
            self.assertEqual(found[0], 'haber:1')

    def test_akademik_haberin_onunde_tarihi_gecen_geride(self):
        with atolye.database() as db:
            self.yaz(db, 'haber:1', 'haber', 'Arı ölümü yüzde 80 arttı; arı ölümü haberleri arı üreticisini üzdü', 'https://example.org/1')
            self.yaz(db, 'openalex:1', 'openalex', 'Arı ölümü yüzde 34 olarak ölçüldü', 'https://doi.org/10.1/ari')
            self.assertEqual(bilgi_kasasi.ara(db, 'arı ölümü yüzde')[0]['ref'], 'openalex:1')
            self.assertIn('34', modelsiz.kasadan(db, 'arı ölümü yüzde kaç?'))
            self.yaz(db, 'okuma:1', 'okuma', 'Köprü geçiş ücreti 90 lira olarak belirlendi', 'https://www.kgm.gov.tr/1', created='2024-01-01T00:00:00+00:00')
            self.yaz(db, 'haber:3', 'haber', 'Köprü geçiş ücreti 140 lira oldu', 'https://example.org/3')
            self.assertEqual(bilgi_kasasi.ara(db, 'köprü geçiş ücreti')[0]['ref'], 'haber:3')  # resmî ama süresi dolmuş


if __name__ == '__main__':
    unittest.main()
