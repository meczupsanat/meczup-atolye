"""M28 · YouTube dışında da önce/sonra: Instagram/X/TikTok gönderisinin metni/kapağı değişince Atölye fark eder,
toplamların farkıyla karşılaştırır, Meczup sohbetine tek satır + Analiz odasına kanıtlı gözlem."""
import json
import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

import test_workflow_operations as fixtures
import atolye
import once_sonra
import social_metrics

START = datetime(2026, 12, 1, 12, 0, tzinfo=timezone.utc)


class FakeReader:
    """Toplamlar günde sabit artar: önce günde `before`, değişiklikten sonra günde `after`."""

    def __init__(self):
        self.text, self.cover = 'ilk metin', 'kapak-1'
        self.before, self.after, self.switch = 10, 25, None
        self.views = True
        self.fail = 0
        self.looks = []

    def total(self, now):
        days = (now - START).total_seconds() / 86400
        if self.switch is None or now <= self.switch:
            return round(days * self.before)
        return round((self.switch - START).total_seconds() / 86400 * self.before +
                     (now - self.switch).total_seconds() / 86400 * self.after)

    def look(self, platform, account, ref):
        self.looks.append((platform, ref))
        if self.fail:
            self.fail -= 1
            raise ValueError('hesap bağlantısı yenilenmeli')
        total = self.total(self.now)
        return {'metrics': {'views': total if self.views else None, 'likes': total // 10, 'comments': None,
                            'shares': None, 'saves': None},
                'text_sha': self.text, 'cover_sha': self.cover}


class M28SosyalOnceSonraTest(unittest.TestCase):
    def setUp(self):
        self.fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(self.fx.doCleanups)
        self.work = self.fx.work
        self.fx.api('/api/eser', {'id': self.work, 'title': 'Eşik', 'kind': 'Video', 'rooms': ['analysis', 'social']})
        self.reader = FakeReader()

    def post(self, pid, platform, ref, published=START):
        with atolye.database() as db:
            social_metrics.initialize(db)
            db.execute("INSERT INTO social_metric_posts(publication,work,platform,account,title,kind,ref,published,state,created) "
                       "VALUES(?,?,?,'hesap',?,'id',?,?,'active',?)",
                       (pid, self.work, platform, 'Eşik ' + pid, ref, published.isoformat(), published.isoformat()))

    def run_at(self, **delta):
        self.reader.now = START + timedelta(**delta)
        return once_sonra.social_cycle(atolye.database, self.reader, now=self.reader.now)

    def chat(self):
        with atolye.database() as db:
            return [r[0] for r in db.execute("SELECT answer FROM meczup_conversation WHERE mode='bildirim' ORDER BY created")]

    def changes(self):
        with atolye.database() as db:
            return [dict(r) for r in db.execute('SELECT * FROM social_changes')]

    def daily(self, until):
        for day in range(until + 1):
            self.run_at(days=day)

    def test_text_change_is_noticed_and_compared_by_totals(self):
        self.post('ig1', 'Instagram', '98765')
        self.daily(5)
        self.assertEqual(self.changes(), [])
        self.reader.text, self.reader.switch = 'yeni metin', START + timedelta(days=6)
        self.run_at(days=6)
        [change] = self.changes()
        self.assertEqual(json.loads(change['kinds']), ['metin'])
        self.assertEqual(json.loads(change['before_a'])['metrics']['views'], 0)  # yayım anı sıfır
        self.assertEqual(self.chat(), [])  # 7 gün dolmadan söylenmez
        self.run_at(days=12)
        self.assertEqual(self.chat(), [])
        lines = self.run_at(days=13)
        self.assertEqual(len(lines), 1)
        self.assertIn('«Eşik ig1» Instagram gönderisinde metin değişikliğinden sonraki 7 günde günlük izlenme %150 arttı', lines[0])
        self.assertIn('önceki 5 gün ort. 10 → 25', lines[0])
        self.assertIn('platform günlük kırılım vermediği için toplamların farkından', lines[0])
        self.assertEqual(self.chat(), lines)
        with atolye.database() as db:
            lesson = db.execute("SELECT room,agent,kind,evidence FROM work_lessons WHERE subject LIKE 'once-sonra:%'").fetchone()
        self.assertEqual((lesson['room'], lesson['agent'], lesson['kind']), ('analysis', 'Performans Analisti', 'verified_result'))
        self.assertEqual(json.loads(lesson['evidence'])['method'], 'toplam farkı')
        self.run_at(days=14)
        self.assertEqual(len(self.chat()), 1)

    def test_cover_change_on_tiktok_and_falls_back_to_likes(self):
        self.reader.views = False
        self.post('tt1', 'TikTok', '7300')
        self.daily(4)
        self.reader.cover, self.reader.switch = 'kapak-2', START + timedelta(days=4, hours=12)
        self.run_at(days=5)
        lines = self.run_at(days=12)
        self.assertEqual(len(lines), 1)
        self.assertIn('TikTok videosunda kapak değişikliğinden sonraki 7 günde günlük beğeni', lines[0])

    def test_young_post_or_long_gap_sets_no_comparison(self):
        self.post('x1', 'X', '111')
        self.run_at(days=0)
        self.reader.text = 'düzeltildi'
        self.run_at(days=1)  # önceki dönem 3 günden kısa
        self.assertEqual(self.changes(), [])
        self.post('x2', 'X', '222', START - timedelta(days=30))
        self.run_at(days=2)
        self.reader.text = 'yine değişti'
        self.run_at(days=11)  # 9 gün okunamadı: değişikliğin anı belirsiz
        self.assertEqual([c['publication'] for c in self.changes()], [])

    def test_second_change_merges_and_failures_end_with_one_line(self):
        self.post('ig2', 'Instagram', '555')
        self.daily(5)
        self.reader.text = 'ikinci'
        self.run_at(days=6)
        self.reader.cover = 'kapak-2'
        self.run_at(days=8)
        [change] = self.changes()
        self.assertEqual(json.loads(change['kinds']), ['kapak', 'metin'])
        self.reader.fail = 10  # günlük okuma da düşer
        self.run_at(days=15)
        self.run_at(days=15, hours=7)
        self.run_at(days=15, hours=14)
        lines = self.chat()
        self.assertEqual(len(lines), 1)
        self.assertIn('kapak ve metin değişikliğinin önce/sonra karşılaştırmasını kuramadım: hesap bağlantısı yenilenmeli.',
                      lines[0])

    def test_m21c_measurements_are_kept_as_points(self):
        with atolye.database() as db:
            social_metrics.initialize(db)
            social_metrics.note_reading(db, 'p', {'views': 5, 'likes': 1}, START)
            row = db.execute('SELECT metrics FROM social_post_reads').fetchone()
        self.assertEqual(json.loads(row[0])['views'], 5)

    def test_reader_reads_text_and_cover(self):
        import social_posts
        reader = social_metrics.Reader(lambda platform, account: ('tok', '1784'))

        def meta(url, token, body=None, form=False):
            if '/insights' in url:
                return {'data': [{'name': 'views', 'values': [{'value': 40}]}]}
            if 'api.x.com' in url:
                self.assertIn('text', url)
                return {'data': {'text': 'merhaba', 'public_metrics': {'impression_count': 9}}}
            self.assertIn('caption', url)
            return {'like_count': 5, 'comments_count': 1, 'caption': 'açıklama', 'media_type': 'VIDEO',
                    'thumbnail_url': 'https://scontent.cdninstagram.com/k.jpg'}

        def tiktok(path, token, body=None):
            self.assertIn('cover_image_url', path)
            return {'videos': [{'id': 'v9', 'view_count': 3, 'title': 'a', 'video_description': 'b',
                                'cover_image_url': 'https://evil.example.com/k.jpg'}]}

        with patch.object(social_posts, 'api_json', meta), patch.object(social_posts, 'tiktok', tiktok), \
                patch.object(social_metrics.Reader, 'cover_digest', lambda self, url: 'sha:' + url[-5:]):
            ig = reader.look('Instagram', '', '91')
            self.assertEqual((ig['metrics']['views'], ig['cover_sha']), (40, 'sha:k.jpg'))
            self.assertEqual(len(ig['text_sha']), 64)
            self.assertEqual(reader.look('X', '', '1')['cover_sha'], '')
        with patch.object(social_posts, 'tiktok', tiktok):
            self.assertEqual(reader.look('TikTok', '', 'v9')['cover_sha'], '')  # yabancı sunucu: özet alınmaz


if __name__ == '__main__':
    unittest.main()
