"""M19 · önce/sonra karşılaştırmasını Atölye kurar: değişikliği kendisi fark eder, iki dönemi ölçer, tek satır söyler."""
import json
import unittest
from datetime import date, datetime, timedelta, timezone

import test_workflow_operations as fixtures
import atolye
import once_sonra

VIDEO = 'abcdefghijk'
START = datetime(2026, 12, 1, 20, 0, tzinfo=timezone.utc)  # Pasifik 1 Aralık öğlen


class FakeYouTube:
    def __init__(self):
        self.title, self.description, self.thumb = 'Eşik · Bölüm 1', 'İlk açıklama', 'kapak-1'
        self.public = True
        self.before, self.after = 12, 19
        self.error = None
        self.analytics_calls = []

    def account(self):
        return {'id': 'UCkanal'}

    def episode_metadata(self, account, video):
        return {'snippet': {'title': self.title, 'description': self.description, 'publishedAt': '2026-11-10T10:00:00Z',
                            'thumbnails': {'medium': {'url': 'https://i.ytimg.com/vi/x/mqdefault.jpg'}}},
                'status': {'privacyStatus': 'public' if self.public else 'private'}}

    def thumbnail_digest(self, url):
        return self.thumb

    def episode_analytics(self, account, video, start, end):
        self.analytics_calls.append((start, end))
        if self.error:
            raise RuntimeError(self.error)
        first, last = date.fromisoformat(start), date.fromisoformat(end)
        views = self.before if last < date(2026, 12, 5) else self.after
        days = [(first + timedelta(days=i)).isoformat() for i in range((last - first).days + 1)]
        return {'daily': [{'day': d, 'views': views, 'estimatedMinutesWatched': views * 2} for d in days],
                'missing_days': []}


class M19OnceSonraTest(unittest.TestCase):
    def setUp(self):
        self.fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(self.fx.doCleanups)
        self.work = self.fx.work
        self.fx.api('/api/eser', {'id': self.work, 'title': 'Eşik', 'kind': 'Video', 'rooms': ['analysis', 'social', 'Kurgu']})
        with atolye.database() as db:
            db.execute('INSERT INTO youtube_tracking (work,account,video,enabled,revision,next_check) VALUES (?,?,?,1,?,?)',
                       (self.work, 'UCkanal', VIDEO, 'r1', '2099-01-01'))
        self.yt = FakeYouTube()

    def run_at(self, moment):
        return once_sonra.cycle(atolye.database, self.yt, now=moment)

    def changes(self):
        with atolye.database() as db:
            return [dict(r) for r in db.execute('SELECT * FROM video_changes ORDER BY created')]

    def chat(self):
        with atolye.database() as db:
            return [r[0] for r in db.execute("SELECT answer FROM meczup_conversation WHERE mode='bildirim' ORDER BY created")]

    def test_line_wording(self):
        self.assertEqual(once_sonra.compare_line('Eşik', ['kapak'], 12, 19, 7),
                         '«Eşik» videosunda kapak değişikliğinden sonraki 7 günde günlük izlenme %58 arttı '
                         '(önceki 7 gün ort. 12 → 19).')
        self.assertIn('%25 azaldı', once_sonra.compare_line('Eşik', ['başlık'], 20, 15, 7))
        self.assertIn('neredeyse değişmedi', once_sonra.compare_line('Eşik', ['açıklama'], 100, 101, 7))
        self.assertIn('kapak ve başlık değişikliğinden', once_sonra.compare_line('E', ['kapak', 'başlık'], 1, 2, 7))
        for bad in ('https://example.org/kapak.jpg', 'http://i.ytimg.com/vi/x/mqdefault.jpg', ''):
            with self.assertRaises(ValueError):  # belirteçsiz ve yalnız YouTube görsel sunucusu
                atolye.YOUTUBE.thumbnail_digest(bad)

    def test_cover_change_is_noticed_measured_and_said_once(self):
        self.assertEqual(self.run_at(START), [])  # taban
        self.assertEqual(self.changes(), [])
        self.assertEqual(self.run_at(START + timedelta(hours=5)), [])  # 20 saat dolmadan yeniden okunmaz
        self.yt.thumb = 'kapak-2'  # sahip kapağı YouTube Studio'da değiştirdi
        self.run_at(START + timedelta(days=1))
        change = self.changes()[0]
        self.assertEqual(json.loads(change['kinds']), ['kapak'])
        self.assertEqual((change['before_start'], change['before_end']), ('2026-11-24', '2026-11-30'))
        self.assertEqual((change['after_start'], change['after_end']), ('2026-12-03', '2026-12-09'))
        self.assertEqual(self.run_at(START + timedelta(days=9)), [])  # sonraki dönem kapanmadı
        self.assertEqual(self.yt.analytics_calls, [])
        lines = self.run_at(START + timedelta(days=12))
        self.assertEqual(lines, ['«Eşik · Bölüm 1» videosunda kapak değişikliğinden sonraki 7 günde günlük izlenme '
                                 '%58 arttı (önceki 7 gün ort. 12 → 19).'])
        self.assertEqual(self.chat(), lines)
        self.assertEqual(self.run_at(START + timedelta(days=13)), [])  # bir kez
        with atolye.database() as db:
            lesson = db.execute("SELECT room,agent,kind,note FROM work_lessons WHERE subject LIKE 'once-sonra:%'").fetchone()
        self.assertEqual((lesson['room'], lesson['agent'], lesson['kind']), ('analysis', 'Performans Analisti', 'verified_result'))
        self.assertEqual(lesson['note'], lines[0])

    def test_second_change_in_after_window_merges(self):
        self.run_at(START)
        self.yt.title = 'Eşik · Ham vokalden düzenlemeye'
        self.run_at(START + timedelta(days=1))
        self.yt.description = 'Yeni açıklama'
        self.run_at(START + timedelta(days=3))
        changes = self.changes()
        self.assertEqual(len(changes), 1)
        self.assertEqual(json.loads(changes[0]['kinds']), ['başlık', 'açıklama'])
        self.assertEqual((changes[0]['before_end'], changes[0]['after_start']), ('2026-11-30', '2026-12-05'))
        self.assertIn('başlık ve açıklama değişikliğinden', self.run_at(START + timedelta(days=14))[0])

    def test_unknown_gap_and_new_video_and_private_are_not_compared(self):
        self.run_at(START)
        self.yt.thumb = 'kapak-2'
        self.run_at(START + timedelta(days=9))  # cihaz 9 gün kapalıydı: değişikliğin günü belirsiz
        self.assertEqual(self.changes(), [])
        self.yt.public = False
        self.yt.thumb = 'kapak-3'
        self.run_at(START + timedelta(days=10))
        self.assertEqual(self.changes(), [])

    def test_failed_measurement_retries_then_one_line_reason(self):
        self.run_at(START)
        self.yt.thumb = 'kapak-2'
        self.run_at(START + timedelta(days=1))
        self.yt.error = 'HTTP 403'
        moment = START + timedelta(days=12)
        self.assertEqual(self.run_at(moment), [])
        self.assertEqual(self.run_at(moment + timedelta(hours=1)), [])  # 6 saat dolmadan yeniden denenmez
        self.assertEqual(len(self.yt.analytics_calls), 1)
        self.assertEqual(self.run_at(moment + timedelta(hours=7)), [])
        lines = self.run_at(moment + timedelta(hours=14))
        self.assertEqual(len(lines), 1)
        self.assertIn('karşılaştırmasını kuramadım: HTTP 403', lines[0])
        self.assertEqual(self.changes()[0]['state'], 'failed')

    def test_atelier_publication_is_watched_and_no_youtube_means_nothing(self):
        with atolye.database() as db:
            db.execute('DELETE FROM youtube_tracking')
            db.execute("INSERT INTO publication(id,platform,account,title,body,work,due,status,created,mode,result) "
                       "VALUES('p1','YouTube','UCkanal','Eşik','',?,?,'Yayımlandı',?,'test',?)",
                       (self.work, START.isoformat(), START.isoformat(), 'https://www.youtube.com/watch?v=' + VIDEO))
            self.assertEqual([w['video'] for w in once_sonra.watched(db, 'UCkanal')], [VIDEO])
        self.assertEqual(once_sonra.cycle(atolye.database, None, now=START), [])


if __name__ == '__main__':
    unittest.main()
