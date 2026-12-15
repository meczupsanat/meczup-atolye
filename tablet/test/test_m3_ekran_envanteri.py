"""M3 · Ekran envanteri ve otomatiğe alma.

Masa ve telefondaki her düğme, form, pencere ve tarayıcı onay penceresi `docs/m3_ekran_kararlari.json`
kurallarıyla sınıflanmış olmalı; M3'te kalkan düğmeler geri gelmemeli; rapor (`docs/M3_EKRAN_ENVANTERI.md`)
koddaki duruma uymalı. Yeni bir sahip düğmesi eklenince ya kurala girer (neden ekranda olduğu yazılır)
ya da bu test düşer.
"""
import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location('ekran_envanteri', ROOT / 'scripts' / 'ekran_envanteri.py')
envanter = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(envanter)


class EkranEnvanteriTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rules = envanter.load_rules()
        cls.items = envanter.inventory()
        cls.rows = envanter.classify(cls.items, cls.rules)

    def test_envanter_bos_degil_ve_her_dosyayi_kapsar(self):
        files = {row['dosya'] for row in self.rows}
        for name in ('web/index.html', 'web/calisma.js', 'web/telefon.js', 'web/meczup-dialogue.js'):
            self.assertIn(name, files)
        self.assertGreater(len(self.rows), 500)

    def test_her_oge_siniflanmis(self):
        missing = [f"{r['dosya']}:{r['satır']} {r['etiket']}" for r in self.rows if not r['karar']]
        self.assertEqual(missing, [], 'Sınıflanmamış ekran öğesi: docs/m3_ekran_kararlari.json içine kural ekle')

    def test_kararlar_tanimli_ve_sonrakiler_madde_tasir(self):
        allowed = set(self.rules['kararlar'])
        for rule in self.rules['kurallar']:
            self.assertIn(rule['karar'], allowed, rule)
            self.assertTrue(rule['gerekce'].strip(), rule)
            if rule['karar'] in ('sonraki', 'otomatik-adayı'):
                self.assertRegex(rule.get('madde', ''), r'^M\d+(-soru)?$', rule)

    def test_kalkan_dugmeler_geri_gelmedi(self):
        self.assertEqual(envanter.removed_still_present(self.items, self.rules), [])
        web = ROOT / 'tablet' / 'sunucu' / 'web'
        html = (web / 'index.html').read_text(encoding='utf-8')
        self.assertNotIn('id="today-refresh"', html)
        self.assertNotIn('id="example"', html)
        for name in ('calisma.js', 'atolye.js', 'stil.css'):
            text = (web / name).read_text(encoding='utf-8')
            self.assertNotIn('today-refresh', text, name)
            self.assertNotIn("byId('example')", text, name)
        auto = (web / 'automation-studio.js').read_text(encoding='utf-8')
        for action in ("'radar_scan_now'", "'room_research_scan_now'", "'agenda_scan_now'", "'sync_now'", "'refresh_now'"):
            self.assertNotIn(action, auto, action)

    def test_window_confirm_kalmadi(self):
        # M8: hepsi sayfa içi onay satırına (askInline) döndü (M3b-2'de 5 → 4, M8'de 4 → 0).
        confirms = [r for r in self.rows if r['tür'] == 'tarayıcı penceresi']
        self.assertEqual(confirms, [])

    def test_sahibin_karsisina_cikan_oge_sayisi_yalniz_azalir(self):
        # M3b (sahip, 21:35): her yeni öğe bir başkasının yerine gelir; sayı artarsa test düşer.
        history = [entry['sayı'] for entry in self.rules['tavan']]
        self.assertTrue(history, 'tavan geçmişi boş')
        self.assertEqual(history, sorted(history, reverse=True), 'tavan geçmişi artmamalı')
        self.assertEqual(len(set(history)), len(history), 'aynı sayı iki kez yazılmaz')
        self.assertLessEqual(len(self.rows), history[-1], 'öğe sayısı tavanı aştı')
        self.assertEqual(len(self.rows), history[-1],
                         'öğe sayısı azaldı: docs/m3_ekran_kararlari.json "tavan" listesine yeni sayıyı ekle')

    def test_ekran_butcesi_surum_basina(self):
        # Yol haritası 22: her sürümün pencere ve form sayısı yazılı; önceki sürümü gerekçesiz aşamaz.
        sys.path.insert(0, str(ROOT / 'tablet' / 'sunucu'))
        import build_info
        entries = self.rules.get('butce', [])
        self.assertTrue(entries, 'ekran bütçesi boş')
        self.assertEqual(len({e['sürüm'] for e in entries}), len(entries), 'bir sürüm bir kez yazılır')
        current = envanter.budget(self.items)
        last = entries[-1]
        self.assertEqual(last['sürüm'], build_info.VERSION,
                         'yeni sürüm: docs/m3_ekran_kararlari.json "butce" listesine bu sürümün sayısını ekle')
        self.assertEqual({k: last[k] for k in ('pencere', 'form')}, current,
                         'pencere ya da form sayısı değişti: "butce" listesindeki son kaydı güncelle')
        for before, after in zip(entries, entries[1:]):
            for key in ('pencere', 'form'):
                if after[key] > before[key]:
                    self.assertTrue(after.get('gerekce', '').strip(),
                                    f"{after['sürüm']}: {key} sayısı arttı ({before[key]} → {after[key]}); gerekçe yaz")

    def test_surum_yukseltmesi_butceye_yeni_kayit_ekler(self):
        import json
        import shutil
        sys.path.insert(0, str(ROOT / 'scripts'))
        import surum_yukselt
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'docs').mkdir()
            (root / 'scripts').mkdir()
            shutil.copy(envanter.KARARLAR, root / 'docs' / 'm3_ekran_kararlari.json')
            shutil.copy(ROOT / 'scripts' / 'ekran_envanteri.py', root / 'scripts' / 'ekran_envanteri.py')
            (root / 'tablet').symlink_to(ROOT / 'tablet')
            entry = surum_yukselt._budget_entry(root, '9.9-test.1', '2026-12-14')
            self.assertEqual({k: entry[k] for k in ('pencere', 'form')}, envanter.budget(self.items))
            self.assertIsNone(surum_yukselt._budget_entry(root, '9.9-test.1', '2026-12-14'))
            saved = json.loads((root / 'docs' / 'm3_ekran_kararlari.json').read_text(encoding='utf-8'))
            self.assertEqual(saved['butce'][-1]['sürüm'], '9.9-test.1')

    def test_rapor_guncel(self):
        # Satır numaraları kayabilir; öğeler, kararlar ve sayılar kaymamalı.
        import re
        strip = lambda text: re.sub(r'(\.(?:js|html)):\d+ \|', r'\1 |', text)
        expected = strip(envanter.report(self.rows, self.rules))
        actual = strip(envanter.RAPOR.read_text(encoding='utf-8'))
        self.assertEqual(actual, expected, 'Rapor eski: python3 scripts/ekran_envanteri.py --md')


class GeminiKatalogKendiligindenTest(unittest.TestCase):
    """'Gemini modellerini güncelle' düğmesinin yerine: günde bir kendiliğinden, hatada saatte bir."""

    def setUp(self):
        sys.path.insert(0, str(ROOT / 'tablet' / 'sunucu'))
        import atolye
        self.atolye = atolye
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.cache = Path(self.tmp.name) / 'gemini-katalog.json'
        patches = [
            mock.patch.object(atolye, '_gemini_catalog_cache_path', lambda: self.cache),
            mock.patch.object(atolye, '_gemini_catalog_tried', 0.0),
        ]
        for patch in patches:
            patch.start()
            self.addCleanup(patch.stop)

    def test_anahtar_yoksa_hic_cagirmaz(self):
        with mock.patch.object(self.atolye, 'API_KEY', ''), \
                mock.patch.object(self.atolye, 'refresh_gemini_catalog') as refresh:
            self.assertIsNone(self.atolye.gemini_catalog_tick(clock=lambda: 10_000_000))
        refresh.assert_not_called()

    def test_onbellek_yoksa_ya_da_eskiyse_gunceller_tazeyse_dokunmaz(self):
        calls = []
        with mock.patch.object(self.atolye, 'API_KEY', 'anahtar'), \
                mock.patch.object(self.atolye, 'refresh_gemini_catalog', side_effect=lambda key: calls.append(key)):
            self.assertTrue(self.atolye.gemini_catalog_tick(clock=lambda: 10_000_000))
            self.assertEqual(calls, ['anahtar'])
            self.cache.write_text('{}', encoding='utf-8')
            fresh = self.cache.stat().st_mtime
            # aynı gün içinde (ve deneme aralığı geçmiş olsa da) taze önbelleğe dokunmaz
            self.assertIsNone(self.atolye.gemini_catalog_tick(clock=lambda: fresh + 2 * 3600))
            self.assertEqual(len(calls), 1)
            # 24 saat sonra yeniden
            self.assertTrue(self.atolye.gemini_catalog_tick(clock=lambda: fresh + 25 * 3600))
            self.assertEqual(len(calls), 2)

    def test_hata_isciyi_durdurmaz_ve_saatte_birden_sik_denemez(self):
        refresh = mock.Mock(side_effect=RuntimeError('Gemini model listesi okunamadı.'))
        with mock.patch.object(self.atolye, 'API_KEY', 'anahtar'), \
                mock.patch.object(self.atolye, 'refresh_gemini_catalog', refresh):
            self.assertFalse(self.atolye.gemini_catalog_tick(clock=lambda: 10_000_000))
            self.assertIsNone(self.atolye.gemini_catalog_tick(clock=lambda: 10_000_000 + 600))
            self.assertEqual(refresh.call_count, 1)
            self.assertFalse(self.atolye.gemini_catalog_tick(clock=lambda: 10_000_000 + 3700))
            self.assertEqual(refresh.call_count, 2)


if __name__ == '__main__':
    unittest.main()
