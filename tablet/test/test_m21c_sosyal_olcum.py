"""M21-c · Instagram/X/TikTok ölçümünü Atölye bağlı hesaptan kendisi çeker; elle ölçüm formu kalktı."""
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

import test_workflow_operations as fixtures
import atolye
import growth_studio
import social_accounts
import social_metrics


class FakeReader:
    def __init__(self):
        self.reads, self.fail, self.videos, self.media = [], 0, [], {}

    def read(self, platform, account, ref):
        self.reads.append((platform, ref))
        if self.fail:
            self.fail -= 1
            raise ValueError('hesap bağlantısı yenilenmeli')
        return {'views': 100 + len(self.reads), 'likes': 7, 'comments': None, 'shares': 2, 'saves': None}

    def find_instagram(self, account, shortcode):
        return self.media.get(shortcode, '')

    def list_tiktok(self, account):
        return list(self.videos)


class M21cSosyalOlcumTest(unittest.TestCase):
    def setUp(self):
        self.fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(self.fx.doCleanups)
        self.work = self.fx.work
        self.fx.api('/api/eser', {'id': self.work, 'title': 'Eşik', 'kind': 'Video', 'rooms': ['analysis', 'social']})
        self.reader = FakeReader()
        self.start = datetime.now(timezone.utc)

    def post(self, pid, platform, status, result, mode='manual'):
        now = datetime.now(timezone.utc).isoformat()
        with atolye.database() as db:
            db.execute("INSERT INTO publication(id,platform,account,title,body,work,due,status,created,mode,result) "
                       "VALUES(?,?,'hesap',?,'',?,?,?,?,?,?)",
                       (pid, platform, 'Eşik ' + pid, self.work, now, status, now, mode, result))

    def run_at(self, **delta):
        return social_metrics.cycle(atolye.database, atolye.asset_root(), self.reader,
                                    now=self.start + timedelta(**delta))

    def snapshots(self):
        with atolye.database() as db:
            return growth_studio.list_platform_metrics(db, self.work)

    def chat(self):
        with atolye.database() as db:
            return [r[0] for r in db.execute("SELECT answer FROM meczup_conversation WHERE mode='bildirim' ORDER BY created")]

    def test_atolye_posts_are_measured_on_day_one_and_seven(self):
        self.post('x1', 'X', 'Yayımlandı', 'https://x.com/i/web/status/1234567890', 'live')
        self.post('ig1', 'Instagram', 'Reels yayımlandı', 'Instagram medya kimliği · 98765', 'instagram_reel')
        self.assertEqual(self.run_at(hours=3), 0)
        self.assertEqual(self.reader.reads, [])
        self.assertEqual(self.run_at(days=1, hours=3), 2)
        self.assertEqual(sorted(self.reader.reads), [('Instagram', '98765'), ('X', '1234567890')])
        listed = self.snapshots()
        self.assertEqual({(m['platform'], m['period_days']) for m in listed}, {('X', 1), ('Instagram', 1)})
        self.assertIsNone(listed[0]['metrics']['comments'])  # veri yok, sıfır sayılmaz
        self.assertEqual(self.run_at(days=2), 0)
        self.assertEqual(self.run_at(days=7, hours=3), 2)
        with atolye.database() as db:
            self.assertEqual({r[0] for r in db.execute('SELECT state FROM social_metric_posts')}, {'done'})
            # Kanıt dosyası SHA'lı: seri öğrenmesi okur.
            asset = db.execute('SELECT evidence_asset,evidence_sha256 FROM platform_metrics_snapshots LIMIT 1').fetchone()
            self.assertTrue(asset[0] and len(asset[1]) == 64)
        self.assertEqual(self.chat(), [])  # sessiz

    def test_manual_links_are_resolved(self):
        self.post('ig2', 'Instagram', 'Elle yayımlandı', 'https://www.instagram.com/reel/AbCdEf123/')
        self.post('tt2', 'TikTok', 'Elle yayımlandı', 'https://www.tiktok.com/@meczup/video/7300000000001')
        self.reader.media['AbCdEf123'] = '5555'
        self.assertEqual(self.run_at(days=1, hours=3), 2)
        self.assertEqual(sorted(self.reader.reads), [('Instagram', '5555'), ('TikTok', '7300000000001')])

    def test_tiktok_inbox_video_is_matched_or_reported(self):
        self.post('tt3', 'TikTok', 'TikTok gelen kutusuna gönderildi', 'Düzenlemek ve paylaşmak için TikTok bildirimini aç.',
                  'tiktok_draft')
        self.post('tt4', 'TikTok', 'TikTok gelen kutusuna gönderildi', 'Düzenlemek ve paylaşmak için TikTok bildirimini aç.',
                  'tiktok_draft')
        self.reader.videos = [('eski', self.start - timedelta(days=3))]
        self.assertEqual(self.run_at(hours=1), 0)
        self.reader.videos.append(('v1', self.start + timedelta(days=2)))  # sahip iki gün sonra paylaştı
        self.run_at(days=2, hours=1)
        with atolye.database() as db:
            rows = dict(db.execute('SELECT publication,ref FROM social_metric_posts').fetchall())
            self.assertEqual(sorted(rows.values()), ['', 'v1'])  # aynı video iki gönderiye bağlanmaz
            due = db.execute("SELECT due FROM social_metric_checks c JOIN social_metric_posts s USING(publication) "
                             "WHERE s.ref='v1' AND c.days=1").fetchone()[0]
        self.assertGreater(datetime.fromisoformat(due), self.start + timedelta(days=3))  # günler paylaşımdan sayılır
        self.assertEqual(self.run_at(days=2, hours=4), 0)
        self.assertEqual(self.run_at(days=3, hours=4), 1)
        self.run_at(days=8)
        lines = self.chat()
        self.assertEqual(len(lines), 1)
        self.assertIn('TikTok’ta 7 gün içinde paylaşılmamış görünüyor', lines[0])

    def test_retries_then_one_line_reason(self):
        self.post('x5', 'X', 'Yayımlandı', 'https://x.com/i/web/status/42', 'live')
        self.reader.fail = 5
        self.run_at(days=1, hours=3)
        self.run_at(days=1, hours=5)  # 6 saat dolmadı, denemez
        self.assertEqual(len(self.reader.reads), 1)
        self.run_at(days=1, hours=10)
        self.run_at(days=1, hours=17)
        self.assertEqual(len(self.reader.reads), 3)
        lines = self.chat()
        self.assertEqual(lines, ['«Eşik x5» için X ölçümünü alamadım: hesap bağlantısı yenilenmeli.'])
        self.run_at(days=2)
        self.assertEqual(len(self.chat()), 1)

    def test_unpublished_or_workless_posts_are_ignored(self):
        self.post('x6', 'X', 'Planlandı', '')
        with atolye.database() as db:
            db.execute("INSERT INTO publication(id,platform,account,title,body,work,due,status,created,mode,result) "
                       "VALUES('x7','X','h','t','',NULL,'2026','Yayımlandı','2026','live','https://x.com/i/web/status/1')")
        self.run_at(days=8)
        self.assertEqual(self.reader.reads, [])

    def test_form_is_gone_and_scopes_allow_reading(self):
        source = (Path(atolye.__file__).parent / 'web' / 'episode-studio.js').read_text(encoding='utf-8')
        self.assertNotIn("studioButton('Ölçüm kaydı ekle'", source)
        self.assertIn('video.list', social_accounts.OAUTH_PROVIDERS['tiktok']['scopes'])
        self.assertIn('instagram_manage_insights', social_accounts.OAUTH_PROVIDERS['instagram']['scopes'])
        self.assertEqual(social_metrics.reference('Instagram', 'https://www.instagram.com/meczup/p/Xy_z-12/'),
                         ('shortcode', 'Xy_z-12'))
        self.assertEqual(social_metrics.reference('X', 'https://twitter.com/meczup/status/77'), ('id', '77'))


    def test_reader_parses_platform_answers(self):
        from unittest.mock import patch
        from urllib.error import HTTPError
        import social_posts
        reader = social_metrics.Reader(lambda platform, account: ('tok', '1784'))

        def meta(url, token, body=None, form=False):
            if '/insights' in url:
                raise HTTPError(url, 403, 'izin yok', {}, None)
            if '/media?' in url:
                return {'data': [{'id': '91', 'permalink': 'https://www.instagram.com/reel/AbC/'}]}
            if 'api.x.com' in url:
                return {'data': {'public_metrics': {'impression_count': 900, 'like_count': 12, 'reply_count': 3,
                                                    'retweet_count': 2, 'quote_count': 1, 'bookmark_count': 4}}}
            return {'like_count': 5, 'comments_count': 1}

        def tiktok(path, token, body=None):
            if path.startswith('video/list'):
                return {'videos': [{'id': 'v9', 'create_time': 1765000000}]}
            return {'videos': [{'id': 'v9', 'view_count': 300, 'like_count': 20, 'comment_count': 2, 'share_count': 1}]}

        with patch.object(social_posts, 'api_json', meta), patch.object(social_posts, 'tiktok', tiktok):
            self.assertEqual(reader.read('X', '', '1'),
                             {'views': 900, 'likes': 12, 'comments': 3, 'shares': 3, 'saves': 4})
            self.assertEqual(reader.read('Instagram', '', '91'),  # içgörü izni yoksa "veri yok"
                             {'views': None, 'likes': 5, 'comments': 1, 'shares': None, 'saves': None})
            self.assertEqual(reader.read('TikTok', '', 'v9')['views'], 300)
            self.assertEqual(reader.find_instagram('', 'AbC'), '91')
            self.assertEqual(reader.list_tiktok('')[0][0], 'v9')


if __name__ == '__main__':
    unittest.main()
