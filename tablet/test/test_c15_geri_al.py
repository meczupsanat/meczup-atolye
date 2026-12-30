"""C15 (ADR-036): sohbetten eklenen esin kaynağı, hata kaydı ve referans da "geri al" sözüyle geri alınır."""
import json
import unittest

from deneme_duzeni import Atolye

TEKNIK = {'teknikler': [{'eksen': 'kesme', 'teknik': 'Sahneler iki saniyede bir vuruşla değişiyor', 'neden': 'tempo', 'uygulama': 'cut'}]}


class GeriAl(unittest.TestCase):
    def soyle(self, a, said, cevap=None):
        a.gemini.sohbet = (lambda _: cevap) if cevap else None
        reply = a.soyle(said)
        self.assertNotIn('hata', reply, f'{said}: {reply}')
        print(f'> {said}\n  < {reply["reply"][:260]!r}')
        return reply['reply']

    def test_esin_ve_hata_kaydi(self):
        with Atolye() as a:
            work = a.eser('Kıyı')  # Tasarı Odası kapalı
            add = ('Kıyı için şu güzelmiş https://example.org/dalga', 'Ekledim. ⟦kaydet|esin|Kıyı|https://example.org/dalga dalga sesi⟧')
            self.assertIn('Esin Atlası', self.soyle(a, *add))
            self.assertEqual(a.oku('SELECT COUNT(*) FROM inspiration_sources'), [(1,)])
            self.assertIn('geri aldım', self.soyle(a, 'geri al'))
            self.assertEqual(a.oku('SELECT COUNT(*) FROM inspiration_sources'), [(0,)])
            self.assertNotIn('Tasarı', a.oku('SELECT rooms FROM works WHERE id=?', work)[0][0])  # onun için açılan oda da kapanır
            self.soyle(a, *add)  # yeniden eklenebilir
            self.assertEqual(a.oku('SELECT COUNT(*) FROM inspiration_sources'), [(1,)])
            bug = ('takvim açılmıyor', 'Yazdım. ⟦kaydet|hata||Takvim açılmıyor⟧')
            found = "SELECT count FROM app_errors WHERE message LIKE '%Takvim%'"
            self.assertIn('Hata kaydına', self.soyle(a, *bug))
            self.assertIn('geri aldım', self.soyle(a, 'geri al'))
            self.assertEqual(a.oku(found), [])
            self.soyle(a, *bug)
            self.soyle(a, *bug)
            self.assertEqual(a.oku(found), [(2,)])
            self.soyle(a, 'geri al')
            self.assertEqual(a.oku(found), [(1,)])  # önceki bildirim durur

    def test_referans(self):
        with Atolye() as a:
            a.eser('Kıyı', rooms=('Kurgu',))
            a.gemini.metin = None
            url = 'https://www.youtube.com/watch?v=abcdefghijk'
            take = (f'şunun kurgusu çok iyi {url}', f'Bakıyorum. ⟦kaydet|referans|Kıyı|{url} kurgusu⟧')
            a.gemini.status = lambda p: 503 if 'İnceleme' in p or 'referans videoyu inceliyorsun' in p else None  # inceleme henüz bitmedi
            self.assertIn('Referansı aldım', self.soyle(a, *take))
            self.assertIn('geri aldım', self.soyle(a, 'geri al'))
            self.assertEqual(a.oku('SELECT state FROM referanslar'), [('geri',)])
            a.gemini.status = None
            self.assertIn('Referansı aldım', self.soyle(a, *take))  # yeniden verilebilir
            self.assertEqual(sorted(r[0] for r in a.oku('SELECT state FROM referanslar') if r[0] == 'geri'), ['geri'])


class Inceleme(unittest.TestCase):
    """İncelemesi gelmiş ya da süren referans (gerçek işlevlerle; model yerine hazır cevap)."""

    def setUp(self):
        import test_workflow_operations as fixtures
        fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        fx.setUp()
        self.addCleanup(fx.doCleanups)

    def test_sonucu_gelmis_ve_suren_inceleme(self):
        import atolye
        import referans
        import sohbet_eylem
        import workspace_tools as studio
        with atolye.database() as db:
            work = studio.project(db, {'title': 'Kıyı', 'kind': 'Video', 'rooms': ['Kurgu']})
        tag = '⟦kaydet|referans|Kıyı|https://youtu.be/%s kurgusu⟧'

        def ver(code):
            text, items = sohbet_eylem.from_reply(atolye.database, tag % code, conversation='meczup', work=work)
            with atolye.database() as db:
                turn = studio.identifier()
                db.execute('INSERT INTO meczup_conversation VALUES(?,?,?,?,?,?,?,?,?)', (turn, turn, 'şuna bak', text, 'gemini', '', 0, '', studio.stamp()))
                sohbet_eylem.remember(db, 'meczup', turn, items)
        say = lambda said: sohbet_eylem.pending_reply(atolye.database, said, 'meczup', work=work)
        ver('aaaaaaaaaaa')
        referans.analyze(atolye.database, None, lambda *_: json.dumps(TEKNIK, ensure_ascii=False))
        with atolye.database() as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM skill_growth_candidates WHERE state='pending'").fetchone()[0], 1)
        self.assertIn('geri aldım', say('geri al'))  # soru gelmiş olsa da
        with atolye.database() as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM skill_growth_candidates WHERE state='pending'").fetchone()[0], 0)
        ver('bbbbbbbbbbb')

        def vazgec(*_):  # inceleme sürerken "geri al"
            self.assertIn('geri aldım', say('geri al'))
            return json.dumps(TEKNIK, ensure_ascii=False)
        referans.analyze(atolye.database, None, vazgec)
        with atolye.database() as db:
            self.assertEqual({r[0] for r in db.execute('SELECT state FROM referanslar')}, {'geri'})
            self.assertEqual(db.execute('SELECT COUNT(*) FROM referans_teknikleri').fetchone()[0], 0)


if __name__ == '__main__':
    unittest.main()
