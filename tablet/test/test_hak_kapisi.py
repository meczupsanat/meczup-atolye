"""Yol haritası 27 · Dİ-10: yayın öncesi hak kapısı — kaynağı bilinmeyen dış dosya yayını durdurur, Meczup sorar."""
import unittest
from datetime import datetime, timedelta, timezone

import atolye
import hak_kapisi
import meczup_ihtiyac
import test_episode_package as fixtures
from test_gel022 import identity


class HakKapisiTests(unittest.TestCase):
    def setUp(self):
        self.episode = fixtures.EpisodePackageTests()
        self.episode.setUp()
        self.addCleanup(self.episode.doCleanups)
        self.fx = self.episode.fx
        self.work = self.episode.work
        self.episode.act('plan', **{**self.episode.plan_data, 'version': 1, 'platforms': ['YouTube', 'X']})
        self.package = self.episode.package()['package']

    def entries(self):
        due = (datetime.now(timezone.utc) + timedelta(hours=1)).isoformat()
        return [{'platform': 'YouTube', 'mode': 'manual', 'account': 'sentetik-YouTube', 'asset': self.episode.master,
                 'due': due}]

    def preview(self):
        return {'work': self.work, 'action': 'preview', 'request_id': identity(), 'package': self.package,
                'entries': self.entries()}

    def mark_outside(self):
        with atolye.database() as db:
            hak_kapisi.initialize(db)
            db.execute("INSERT INTO asset_rights VALUES(?,?,'dis','','','',?)",
                       (self.episode.master, self.work, '2026-12-13T00:00:00+00:00'))

    def say(self, text):
        return self.fx.api('/api/meczup-sohbet', {'mode': 'local', 'message': text, 'request_id': identity()})

    def needs(self):
        with atolye.database() as db:
            return [dict(r) for r in db.execute("SELECT * FROM run_needs WHERE kind='release_rights' ORDER BY created")]

    def show(self):
        return self.fx.api('/api/bolum-yayin-islem', self.preview())

    def approve(self, shown):
        return self.fx.api('/api/bolum-yayin-islem', {
            'work': self.work, 'action': 'approve', 'request_id': identity(), 'preview': shown['id'],
            'approval': shown['approval'], 'confirmed': True})

    def test_approved_release_waits_for_the_answer_then_goes_on_by_itself(self):
        self.mark_outside()
        saved = self.approve(self.show())
        self.assertEqual([e['status'] for e in saved['entries']], ['Kaynak bekliyor'])
        self.assertEqual(len(self.needs()), 1)  # önizlemede bir kez soruldu, onayda ikinci soru yok
        reply = self.say('Pexels, ücretsiz lisans')['reply']
        self.assertEqual(reply, 'Kaynağı ve lisansı kaydettim; bekleyen YouTube gönderisi yeniden sırada.')
        with atolye.database() as db:
            self.assertEqual(db.execute('SELECT status FROM publication').fetchone()[0], 'Planlandı')

    def test_unknown_package_source_holds_even_if_the_published_file_is_own(self):
        with atolye.database() as db:
            hak_kapisi.initialize(db)
            other = next(v['asset'] for r, v in atolye.episode_package.plan(db, self.work)['sources'].items()
                         if v['asset'] != self.episode.master)
            db.execute("INSERT INTO asset_rights VALUES(?,?,'dis','','','',?)", (other, self.work, '2026-12-13T00:00:00+00:00'))
        saved = self.approve(self.show())
        self.assertEqual(saved['entries'][0]['status'], 'Kaynak bekliyor')
        self.say('kendi çizimim')
        with atolye.database() as db:
            self.assertEqual(db.execute('SELECT status FROM publication').fetchone()[0], 'Planlandı')

    def test_own_files_pass_without_any_question(self):
        self.assertTrue(self.fx.api('/api/bolum-yayin-islem', self.preview())['entries'])
        self.assertEqual(self.needs(), [])

    def test_unknown_outside_file_is_asked_once_at_preview(self):
        self.mark_outside()
        self.assertIn('kaynağı bilinmiyor; Meczup sohbette sordu', self.show()['notice'])
        self.show()
        [need] = self.needs()
        self.assertEqual(need['state'], 'waiting')
        self.assertIn('kaynağını bilmem gerek', need['text'])
        with atolye.database() as db:
            last = db.execute('SELECT answer FROM meczup_conversation ORDER BY created DESC LIMIT 1').fetchone()[0]
            self.assertIn('kaynağını bilmem gerek', last)
            self.assertEqual([i['need_kind'] for i in meczup_ihtiyac.items(db)], ['release_rights'])
            self.assertEqual(db.execute('SELECT COUNT(*) FROM publication').fetchone()[0], 0)

    def test_owner_answer_records_source_and_license_then_release_passes(self):
        self.mark_outside()
        self.show()
        self.say('Pexels, ücretsiz lisans')
        with atolye.database() as db:
            row = db.execute('SELECT origin,source,license FROM asset_rights WHERE asset=?',
                             (self.episode.master,)).fetchone()
        self.assertEqual(tuple(row), ('dis', 'Pexels, ücretsiz lisans', 'Pexels, ücretsiz lisans'))
        self.assertEqual(self.needs()[0]['state'], 'answered')
        self.assertTrue(self.fx.api('/api/bolum-yayin-islem', self.preview())['entries'])

    def test_kendi_answer_marks_own_and_unknown_keeps_it_closed(self):
        self.mark_outside()
        self.show()
        self.say('bilmiyorum')
        self.assertEqual(self.needs()[0]['state'], 'declined')
        self.show()
        self.say('kendi çekimim')
        with atolye.database() as db:
            self.assertEqual(db.execute('SELECT origin FROM asset_rights WHERE asset=?',
                                        (self.episode.master,)).fetchone()[0], 'kendi')
        self.assertTrue(self.fx.api('/api/bolum-yayin-islem', self.preview())['entries'])

    def test_outside_detection(self):
        with atolye.database() as db:
            self.assertTrue(hak_kapisi.outside(db, 'x', 'Baslik-Yazisi.TTF'))
            self.assertTrue(hak_kapisi.outside(db, 'x', 'pexels-photo-1234.jpg'))
            self.assertTrue(hak_kapisi.outside(db, 'x', 'Freepik arka plan.png'))
            self.assertFalse(hak_kapisi.outside(db, 'x', 'esik-vokal-kaydi.wav'))
            self.assertFalse(hak_kapisi.outside(db, 'x', 'IMG_2041.jpg'))

    def test_per_file_answers(self):
        files = [{'id': 'a', 'name': 'pexels-gece.jpg'}, {'id': 'b', 'name': 'Baslik.ttf'}]
        self.assertEqual(hak_kapisi._split('pexels-gece Pexels lisansı; Baslik Google Fonts OFL', files),
                         {'a': 'pexels-gece Pexels lisansı', 'b': 'Baslik Google Fonts OFL'})
        self.assertEqual(hak_kapisi._split('Envato aboneliği', files)['b'], 'Envato aboneliği')


if __name__ == '__main__':
    unittest.main()
