"""M21-b · elle yayın modundaki gönderinin bağlantısını Meczup sorar; cevaptaki bağlantı kaydedilir."""
import unittest
from datetime import datetime, timezone
from unittest.mock import patch

import test_workflow_operations as fixtures
import atolye
import elle_yayin
import meczup_ihtiyac
from test_m21_video_takibi import FakeYouTube


class M21bElleYayinTest(unittest.TestCase):
    def setUp(self):
        self.fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(self.fx.doCleanups)
        self.work = self.fx.work
        self.fx.api('/api/eser', {'id': self.work, 'title': 'Eşik', 'kind': 'Video', 'rooms': ['analysis', 'social']})

    def waiting(self, pid, platform='Instagram'):
        now = datetime.now(timezone.utc).isoformat()
        with atolye.database() as db:
            db.execute("INSERT INTO publication(id,platform,account,title,body,work,due,status,created,mode) "
                       "VALUES(?,?,'hesap','Eşik kısa video','',?,?,'Elle yayın bekliyor',?,'manual')",
                       (pid, platform, self.work, now, now))

    def ask(self):
        with atolye.database() as db:
            db.execute('BEGIN IMMEDIATE')
            return elle_yayin.post_asks(db)

    def items(self):
        with atolye.database() as db:
            return [i for i in meczup_ihtiyac.items(db) if i['need_kind'] == 'publication_link']

    def status(self, pid):
        with atolye.database() as db:
            return tuple(db.execute('SELECT status,result FROM publication WHERE id=?', (pid,)).fetchone())

    def last_chat(self):
        with atolye.database() as db:
            return db.execute('SELECT answer FROM meczup_conversation ORDER BY created DESC, rowid DESC LIMIT 1').fetchone()[0]

    def test_meczup_asks_once_and_link_in_reply_is_recorded(self):
        self.waiting('p1')
        self.assertEqual(self.ask(), 1)
        self.assertEqual(self.ask(), 0)
        self.assertIn('«Eşik kısa video» için Instagram yayın saati geldi', self.last_chat())
        listed = self.items()
        self.assertEqual((listed[0]['apply_label'], listed[0]['needs_answer']), ('Bağlantıyı kaydet', True))
        self.assertIn('Instagram adresi değil', atolye.need_reply('https://x.com/meczup/status/1', 'meczup'))
        self.assertEqual(self.status('p1')[0], 'Elle yayın bekliyor')
        self.assertIn('adresini yazar mısın', atolye.need_reply('paylaştım', 'meczup'))
        reply = atolye.need_reply('paylaştım: https://www.instagram.com/p/ABC123/', 'meczup')
        self.assertEqual(reply, 'Kaydettim: «Eşik kısa video» Instagram’da yayımlandı.')
        self.assertEqual(self.status('p1'), ('Elle yayımlandı', 'https://www.instagram.com/p/ABC123/'))
        self.assertEqual(self.items(), [])

    def test_owner_did_not_post_and_today_answer(self):
        self.waiting('p2')
        self.waiting('p3', platform='TikTok')
        self.assertEqual(self.ask(), 2)
        first, second = sorted(self.items(), key=lambda i: i['title'])
        self.assertIn('bırakıyorum', atolye.need_decide(first['id'], 'decline'))
        self.assertEqual(self.ask(), 0)  # yeniden sorulmaz
        self.assertEqual(len(self.items()), 1)
        message = atolye.need_decide(self.items()[0]['id'], 'answer', 'https://www.tiktok.com/@meczup/video/1')
        self.assertIn('TikTok’da yayımlandı', message)

    def test_youtube_link_also_starts_tracking(self):
        self.waiting('p4', platform='YouTube')
        self.ask()
        with patch.object(atolye, 'YOUTUBE', FakeYouTube()):
            reply = atolye.need_reply('https://youtu.be/abcdefghijk', 'meczup')
        self.assertIn('Ölçümünü her gün kendim alıyorum.', reply)
        with atolye.database() as db:
            self.assertEqual(db.execute('SELECT video,enabled FROM youtube_tracking').fetchall()[0][:], ('abcdefghijk', 1))

    def test_no_separate_link_form(self):
        # L20 (Ö38): kart başına "elle yap" formu kalktı; bağlantı tek satırda yazılır ya da Meczup'un sorusuna cevaplanır.
        source = (atolye.Path(atolye.__file__).parent / 'web' / 'calisma.js').read_text(encoding='utf-8')
        self.assertNotIn('Yayın bağlantısını kaydet', source)
        self.assertIn("act('record', link.value.trim())", source)


if __name__ == '__main__':
    unittest.main()
