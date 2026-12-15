"""M21-a · Atölye'den yayımlanan YouTube videosu kendiliğinden esere bağlanır ve takibe girer; başka video sohbette."""
import unittest
from datetime import datetime, timezone
from unittest.mock import patch

import test_workflow_operations as fixtures
import atolye
import sohbet_eylem
import work_reporting

VIDEO = 'abcdefghijk'


class FakeYouTube:
    def __init__(self):
        self.error = None
        self.calls = []

    def account(self):
        return {'id': 'UCkanal', 'title': 'Meczup'}

    def analytics(self, account, video=None):
        self.calls.append(video)
        if self.error:
            raise RuntimeError(self.error)
        return {'account': {'id': account}, 'title': 'Eşik · Bölüm 1', 'start': '2026-11-11', 'end': '2026-12-08',
                'metrics': {'views': 1234, 'estimatedMinutesWatched': 300, 'subscribersGained': 4, 'subscribersLost': 1}}


class M21VideoTakibiTest(unittest.TestCase):
    def setUp(self):
        self.fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(self.fx.doCleanups)
        self.work = self.fx.work
        self.fx.api('/api/eser', {'id': self.work, 'title': 'Eşik', 'kind': 'Video', 'rooms': ['analysis', 'social']})
        self.yt = FakeYouTube()

    def publish(self, video=VIDEO, status='Yayımlandı'):
        now = datetime.now(timezone.utc).isoformat()
        with atolye.database() as db:
            db.execute("INSERT INTO publication(id,platform,account,title,body,work,due,status,created,mode,result) "
                       "VALUES(?,'YouTube','UCkanal','Eşik','',?,?,?,?,'test',?)",
                       ('p-' + video, self.work, now, status, now, 'https://www.youtube.com/watch?v=' + video))

    def tracking(self):
        with atolye.database() as db:
            return [dict(r) for r in db.execute('SELECT video,enabled FROM youtube_tracking WHERE work=?', (self.work,))]

    def test_published_video_is_linked_and_tracked_once_and_owner_stop_is_kept(self):
        self.publish()
        self.publish('zzzzzzzzzzz', status='Özel video yüklendi')  # henüz kamuya açılmadı: takibe girmez
        self.assertEqual(work_reporting.auto_track(atolye.database, self.yt), 1)
        self.assertEqual(self.tracking(), [{'video': VIDEO, 'enabled': 1}])
        with atolye.database() as db:
            self.assertEqual(len(work_reporting.measurements(db, self.work)), 1)
        self.assertEqual(work_reporting.auto_track(atolye.database, self.yt), 0)
        with atolye.database() as db:
            work_reporting.set_tracking(db, self.work, 'UCkanal', VIDEO, False)  # sahip durdurdu
        self.assertEqual(work_reporting.auto_track(atolye.database, self.yt), 0)
        self.assertEqual(self.tracking(), [{'video': VIDEO, 'enabled': 0}])
        self.assertEqual(self.yt.calls, [VIDEO])

    def test_failure_waits_before_retry_and_no_channel_does_nothing(self):
        self.publish()
        self.yt.error = 'HTTP 403'
        self.assertEqual(work_reporting.auto_track(atolye.database, self.yt), 0)
        self.assertEqual(work_reporting.auto_track(atolye.database, self.yt), 0)
        self.assertEqual(len(self.yt.calls), 1)  # 6 saat dolmadan yeniden denenmez
        self.assertEqual(self.tracking(), [])
        self.assertEqual(work_reporting.auto_track(atolye.database, None), 0)

    def test_video_from_natural_chat_is_linked_and_can_be_stopped(self):
        with patch.object(atolye, 'YOUTUBE', self.yt):
            text, _ = sohbet_eylem.from_reply(atolye.database, 'Tamam. ⟦kaydet|video|Eşik|https://youtu.be/abcdefghijk⟧',
                                              conversation='meczup', work=self.work)
            self.assertNotIn('⟦', text)
            self.assertIn('“Eşik · Bölüm 1” videosunu Eşik eserine bağladım; her gün kendim ölçüyorum '
                          '(son 28 gün: 1.234 izlenme).', text)
            self.assertEqual(self.tracking(), [{'video': VIDEO, 'enabled': 1}])
            text, _ = sohbet_eylem.from_reply(atolye.database, '⟦kaydet|video|Eşik|durdur https://youtu.be/abcdefghijk⟧',
                                              conversation='meczup', work=self.work)
            self.assertIn('takibini durdurdum', text)
            self.assertEqual(self.tracking(), [{'video': VIDEO, 'enabled': 0}])
            text, _ = sohbet_eylem.from_reply(atolye.database, '⟦kaydet|video|Eşik|şu video⟧',
                                              conversation='meczup', work=self.work)
            self.assertIn('bağlantısını bulamadım', text)

    def test_rule_mentions_video_kind(self):
        self.assertIn('video', sohbet_eylem.PROMPT_RULE)
        self.assertEqual(sohbet_eylem.KINDS['video'], 'video')


if __name__ == '__main__':
    unittest.main()
