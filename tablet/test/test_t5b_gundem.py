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
    """30 Aralık (sahip: "işe yaramayacak şey için kota dahi harcanmamalı"): Atölye'de ne değişeceği Meczup'un tek toplu
    okumasında söylenir. Söylenemiyorsa bulgu ilerlemez; yalnız gelişimle ilgili bulgu için oda ayrıca çağrılmaz."""

    def tara(self, oneri):
        calls, asil = [], filter_model([], oneri=oneri)

        def model(prompt):
            calls.append(prompt)
            return asil(prompt)
        res = character_engine.tasari_radar_cycle(atolye.database, force=True, fetcher=self.fetch([]), free_model_call=model,
                                                  now=self.now, root=atolye.asset_root(), max_signals=3)
        with atolye.database() as db:
            kutu = [r['text'] for r in db.execute("SELECT text FROM next_round_ideas WHERE source='Araştırmacı'")]
            yollar = [dict(r) for r in db.execute("SELECT * FROM research_routes WHERE targets LIKE '%gelisim%'")]
        oda = [c for c in calls if 'kendi alanından bir kez derinleştir' in c and 'ses modeli' in c]
        return res, kutu, yollar, oda

    def test_degisecek_bir_sey_yoksa_bulgu_ilerlemez_ve_oda_cagrilmaz(self):
        res, kutu, yollar, oda = self.tara('')
        self.assertEqual((kutu, yollar, oda), ([], [], []))
        self.assertEqual(res['filtered'], 2)  # magazin ve karşılığı olmayan gelişim haberi

    def test_somut_oneri_tek_okumada_gelir_oda_cagrilmaz(self):
        _, kutu, yollar, oda = self.tara('Şiir seslendirme tablette internetsiz çalışsın.')
        self.assertEqual(kutu, ['Şiir seslendirme tablette internetsiz çalışsın.'])
        self.assertEqual(oda, [])
        self.assertEqual([(r['deep'], r['state']) for r in yollar], [('Şiir seslendirme tablette internetsiz çalışsın.', 'teslim')])


class EskiOneriler(L21Base):
    """0.87-test.2 haber başlığıyla oda yorumunu öneri diye yazıyordu; o kayıtlar bir kez kapanır, geri getirilebilir."""

    def test_eski_bicim_bir_kez_kapanir_digerleri_kalir(self):
        def ekle(db, text, source='Araştırmacı'):
            return scope_brake.capture(db, f'{scope_brake.MARKER} {text}', source=source)[0]
        with atolye.database() as db:
            eski = ekle(db, 'arize-phoenix: v23; 5; 0 — Tasarı Odası: sürüm notu; izlenebilir')
            cift = ekle(db, 'Konyalı sanayiciler eğitim alıyor — Konyalı sanayiciler eğitim alıyor')
            somut = ekle(db, 'Şiir seslendirme tablette internetsiz çalışsın')
            saklanan = ekle(db, 'Başka bir haber — Analiz Masası: yorum')
            scope_brake.decide(db, {'id': saklanan, 'action': 'keep'})
            sohbet = ekle(db, 'Panel — Tasarı Odası: eklensin', source='Meczup')
            self.assertEqual(scope_brake.eskileri_kapat(db), 2)
            durum = {r['id']: r['state'] for r in scope_brake.listing(db)['items']}
            self.assertEqual([durum[i] for i in (eski, cift, somut, saklanan, sohbet)], ['dismissed', 'dismissed', 'new', 'kept', 'new'])
            self.assertEqual({r['id'] for r in scope_brake.listing(db)['items'] if r['eski']}, {eski, cift})
            for i in (eski, cift):
                scope_brake.decide(db, {'id': i, 'action': 'undo'})
            self.assertEqual(scope_brake.eskileri_kapat(db), 0)  # geri getirilen yeniden kapatılmaz
            self.assertEqual({r['state'] for r in scope_brake.listing(db)['items'] if r['id'] in (eski, cift)}, {'new'})
            self.assertFalse(any(r['eski'] for r in scope_brake.listing(db)['items']))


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
