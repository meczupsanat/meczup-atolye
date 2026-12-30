"""Tur 5b · 34 (tabletin hata kaydı: "Gündem ve yorum döngüsü: UNIQUE constraint failed") ve 36 (Sonraki tur kutusuna sürüm haberi).

Aynı haber arka plan turunda ve elle başlatılan turda birden işlenince ikinci tur düşüyor, o dakikanın yorum ve hafıza işi atlanıyordu.
Sonraki tur kutusuna yalnız Atölye'de ne değişeceği söylenebilen bulgu girer; gerisi Esin Atlası'nda kalır."""
import threading
import time
import unittest

import atolye
import character_engine
import error_log
import scope_brake
from test_l21_tek_tarama import L21Base, filter_model


class IkiTur(L21Base):
    def test_ayni_haber_iki_turda_birden_islenince_tur_dusmez(self):
        model = filter_model([])
        with atolye.database() as db:  # haberler okunmuş, derinleşmiş, teslim bekliyor
            asil, character_engine.agenda_research_cycle = character_engine.agenda_research_cycle, lambda *a, **k: {}
            self.addCleanup(setattr, character_engine, 'agenda_research_cycle', asil)
        self.radar([], max_signals=3)
        character_engine.agenda_research_cycle = asil

        def yavas(prompt):
            time.sleep(.4)
            return model(prompt)
        hata = []

        def tur():
            try:
                asil(atolye.database, free_model_call=yavas, now=self.now, root=atolye.asset_root())
            except Exception as exc:  # noqa: BLE001 — denemenin aradığı şey
                hata.append(f'{type(exc).__name__}: {exc}')
        turlar = [threading.Thread(target=tur) for _ in range(3)]
        for t in turlar:
            t.start()
        for t in turlar:
            t.join(60)
        self.assertEqual(hata, [])
        with atolye.database() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM trend_project_pitches').fetchone()[0], 1)
            self.assertEqual(db.execute('SELECT COUNT(DISTINCT COALESCE(NULLIF(card,\'\'),id)) FROM character_posts').fetchone()[0], 1)

    def test_tur_hatayla_biterse_sonraki_tur_calisir(self):
        with self.assertRaises(RuntimeError):
            def bozuk():
                raise RuntimeError('veritabanı yok')
            character_engine.agenda_research_cycle(bozuk)
        self.radar([], max_signals=3)
        with atolye.database() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM trend_project_pitches').fetchone()[0], 1)


class SonrakiTurKutusu(L21Base):
    def tara(self, satir):
        calls, asil = [], filter_model([])

        def model(prompt):
            calls.append(prompt)
            text = asil(prompt)
            return text + satir if 'kendi alanından bir kez derinleştir' in prompt and 'ses modeli' in prompt else text
        character_engine.tasari_radar_cycle(atolye.database, force=True, fetcher=self.fetch([]), free_model_call=model, now=self.now,
                                            root=atolye.asset_root(), max_signals=3)
        with atolye.database() as db:
            kutu = [r['text'] for r in db.execute("SELECT text FROM next_round_ideas WHERE source='Araştırmacı'")]
            deep = db.execute("SELECT deep FROM research_routes WHERE targets LIKE '%gelisim%'").fetchone()[0]
        return kutu, deep, calls

    def test_atolyede_ne_degisecegi_soylenemeyen_haber_girmez(self):
        kutu, deep, calls = self.tara('')
        self.assertEqual(kutu, [])
        self.assertTrue(deep)  # bulgu kaybolmaz: Esin Atlası'nda
        soran = [c for c in calls if 'kendi alanından bir kez derinleştir' in c and scope_brake.MARKER in c]
        self.assertEqual(len(soran), 1)  # yalnız gelişim bulgusunda sorulur
        self.assertIn('ses modeli', soran[0])

    def test_somut_oneri_girer_kendi_satiri_metinde_kalmaz(self):
        kutu, deep, _ = self.tara('\nSonraki tur önerisi: Şiir seslendirme tablette internetsiz çalışsın.')
        self.assertEqual(kutu, ['Şiir seslendirme tablette internetsiz çalışsın.'])
        self.assertNotIn('Sonraki tur önerisi', deep)


class GitHub(L21Base):
    def test_ayni_hata_iki_kez_gonderilmez(self):
        with atolye.database() as db:
            identity = error_log.record(db, origin='worker', message='Gece yedeği: bozuk', stack='a.py:1 f')
        gonderilen = []

        def istek(url, token, payload):
            gonderilen.append(payload['title'])
            return {'html_url': f'https://github.com/a/b/issues/{len(gonderilen)}', 'number': len(gonderilen)}
        import github_issues
        github_issues.configure(atolye.DB.parent, {'repo': 'a/b', 'token': 'github_pat_' + 'x' * 30})
        atolye.github_send({'action': 'send', 'kind': 'hata', 'id': identity}, requester=istek)
        with self.assertRaisesRegex(ValueError, 'zaten GitHub’da'):
            atolye.github_send({'action': 'send', 'kind': 'hata', 'id': identity}, requester=istek)
        self.assertEqual(len(gonderilen), 1)
        with atolye.database() as db:
            item = error_log.listing(db)['items'][0]
            self.assertEqual((item['issue_url'], item['state_label']), ('https://github.com/a/b/issues/1', 'GitHub’da'))
            error_log.decide(db, {'id': identity, 'action': 'ignore'})
            listed = error_log.listing(db)
        self.assertEqual((listed['items'], listed['ignored']), ([], 1))


if __name__ == '__main__':
    unittest.main()
