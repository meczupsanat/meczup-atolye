"""GEL-026-D2 · Aykırı başarı + yorum madenciliği + tek bölümden türevler + AEO/GEO künyesi (0 token).

* Esin Atlası'ndaki YouTube kanalının son yüklemelerinde kanal ortancasının ≥5 katı izlenen video kaydedilir ve
  Bugün'e bağımsız öneri olur (§6.2 soğuk başlangıç: kayıt + öneri); kanal günde bir kez okunur.
* Yorumlarda en az 3 kişinin dile getirdiği aynı soru/itiraz/talep kümelenir ve bir kez öneri olur.
* Bölüm yayın paketinde Sosyal Medya istemine türev kuralı + künye; X DİZİSİ / ALINTI KARTI / KESİT satırları
  sonuçtan ayrılır, eserde ``turevler.md`` ve schema.org künyesi olur, sonuca tek satır gelir.
"""
import json
import unittest
from datetime import datetime, timedelta, timezone

import atelier_hierarchy
import atolye
import aykiri_basari
import community_sync
import source_research
import turev
import yorum_madenciligi
from test_m26_is_sonuc import Fixture

NOW = datetime(2026, 12, 9, 12, 0, tzinfo=timezone.utc)
PACKAGE = '\n'.join([
    'YouTube açıklaması: Plak üzerine bir bölüm.',
    'X DİZİSİ:',
    '1/3 Plak döndükçe oda ağırlaşır.',
    '2/3 İğne, tozun hafızasını okur.',
    '3/3 Bölüm 2 yayında.',
    '',
    'ALINTI KARTI: Ses, ışıktan önce gelir @ 01:12',
    'KESİT: 00:40–01:15 — plağın ilk kez döndüğü an',
    'Instagram: kısa metin',
])


def _videos(views):
    base = NOW - timedelta(days=10)
    return [{'id': f'v{n:010d}', 'snippet': {'title': f'Video {n}', 'publishedAt': (base + timedelta(hours=n)).isoformat()
                                              .replace('+00:00', 'Z')}, 'statistics': {'viewCount': str(v)}}
            for n, v in enumerate(views)]


class FakeRead:
    def __init__(self, views):
        self.calls = []
        self.views = views

    def __call__(self, resource, params):
        self.calls.append(resource)
        if resource == 'channels' and 'forHandle' in params:
            return {'items': [{'id': 'UC' + 'a' * 22}]}
        if resource == 'channels':
            return {'items': [{'snippet': {'title': 'Plak Kanalı'},
                               'contentDetails': {'relatedPlaylists': {'uploads': 'UUx'}}}]}
        if resource == 'playlistItems':
            return {'items': [{'contentDetails': {'videoId': v['id']}} for v in _videos(self.views)]}
        return {'items': _videos(self.views)}


class Unit(unittest.TestCase):
    def test_median_ratio_and_young_videos_excluded(self):
        videos = [{'id': str(n), 'title': str(n), 'views': v, 'published': (NOW - timedelta(days=d)).isoformat()}
                  for n, (v, d) in enumerate([(100, 9), (120, 8), (90, 7), (110, 6), (950, 5), (5000, 0.5)])]
        mid, hits = aykiri_basari.outliers(videos, NOW)
        self.assertEqual(mid, 110)
        self.assertEqual([(h['id'], h['ratio']) for h in hits], [('4', 8.6)])  # 0,5 günlük video ölçülmez
        self.assertEqual(aykiri_basari.outliers(videos[:3], NOW), (0, []))  # az video: ortanca yok

    def test_comment_clusters_by_kind_and_shared_stems(self):
        comments = [{'platform': 'youtube', 'author': a, 'body': b} for a, b in (
            ('ali', 'Plak temizliği için hangi fırçayı kullanıyorsunuz?'),
            ('ayşe', 'Plak temizliği nasıl yapılır, fırçası ne?'),
            ('can', 'Plağın temizliği için fırça önerir misiniz?'),
            ('deniz', 'Harika olmuş, teşekkürler'))]
        groups = yorum_madenciligi.clusters(comments)
        self.assertEqual(len(groups), 1)
        self.assertEqual((groups[0]['kind'], groups[0]['people']), ('soru', 3))
        self.assertIn('temiz', groups[0]['stems'])

    def test_derivative_lines_split(self):
        body, got = turev.split(PACKAGE)
        self.assertEqual(body, 'YouTube açıklaması: Plak üzerine bir bölüm.\nInstagram: kısa metin')
        self.assertEqual(got['dizi'], ['Plak döndükçe oda ağırlaşır.', 'İğne, tozun hafızasını okur.', 'Bölüm 2 yayında.'])
        self.assertEqual(got['alinti'], [('Ses, ışıktan önce gelir', 72000)])
        self.assertEqual(got['kesit'], [(40000, 75000, 'plağın ilk kez döndüğü an')])


class D2Test(Fixture):
    def setUp(self):
        super().setUp()
        self.failing = False

    def add_source(self, url):
        import inspiration_atlas
        with atolye.database() as db:
            inspiration_atlas.initialize(db)
            db.execute("INSERT INTO inspiration_sources VALUES(?,?,?,'youtube','Plak','public','',?)",
                       (atolye.studio.identifier(), self.fx.work, url, atolye.studio.stamp()))

    def test_outlier_becomes_one_pitch_and_reaches_room_prompt(self):
        self.add_source('https://www.youtube.com/@plakkanali')
        read = FakeRead([100, 120, 90, 110, 130, 1200])
        self.assertEqual(aykiri_basari.cycle(atolye.database, None, now=NOW, read=read), 1)
        self.assertEqual(aykiri_basari.cycle(atolye.database, None, now=NOW, read=read), 0)  # günde bir kez
        self.assertEqual(aykiri_basari.cycle(atolye.database, None, now=NOW + timedelta(days=1, minutes=1),
                                             read=read), 0)  # aynı video ikinci kez önerilmez
        with atolye.database() as db:
            pitches = source_research.list_pitches(db, self.fx.work)
            self.assertEqual(len(pitches), 1)
            self.assertTrue(pitches[0]['title'].startswith('Aykırı başarı: “Video 5” (Plak Kanalı, kanal ortancasının '
                                                           '10,4 katı)'))
            signals = atelier_hierarchy.extract_inspiration_and_trends(db, self.fx.work)
        self.assertEqual(signals['aykiri_basarilar'][0]['kat'], 10.4)

    def test_comment_mining_pitches_once_for_three_people(self):
        with atolye.database() as db:
            community_sync.initialize(db)
            for n, body in enumerate(('Plak temizliği için hangi fırçayı kullanıyorsunuz?',
                                      'Plak temizliği nasıl yapılır, fırçası ne?',
                                      'Plağın temizliği için fırça önerir misiniz?')):
                db.execute('INSERT INTO live_comments(id,platform,account_id,remote_comment_id,author,body,created,'
                           'updated) VALUES(?,?,?,?,?,?,?,?)', (f'c{n}', 'youtube', 'a', f'r{n}', f'kişi{n}', body,
                                                                NOW.isoformat(), NOW.isoformat()))
        self.assertEqual(yorum_madenciligi.cycle(atolye.database, now=NOW, force=True), 1)
        self.assertEqual(yorum_madenciligi.cycle(atolye.database, now=NOW, force=True), 0)
        with atolye.database() as db:
            pitch = source_research.list_all_pending_pitches(db)[0]
        self.assertTrue(pitch['title'].startswith('Yorumlardan: 3 kişi aynı şeyi soruyor'))
        self.assertIn('Plak temizliği için hangi fırçayı', pitch['source_says'])

    def test_episode_package_derivatives_and_kunye(self):
        goal = 'Bölüm 2 için yayın paketini hazırla'
        with atolye.database() as db:
            part = turev.prompt_part(db, goal, 'social', self.fx.work)
            self.assertEqual(part['coklu_icerik'], turev.RULE)
            self.assertIn('Yaratıcı: Meczup (Meczup Sanat)', part['aeo_geo_kunye']['kunye'])
            self.assertEqual(turev.prompt_part(db, 'kısa bir yazı yaz', 'social', self.fx.work), {})
            self.assertEqual(turev.prompt_part(db, goal, 'Kurgu', self.fx.work), {})
        self.answer = PACKAGE
        self.launch(data={'goal': goal, 'rooms': ['social']})
        result = self.notices()[-1]
        self.assertNotIn('X DİZİSİ', result)
        self.assertNotIn('KESİT', result)
        self.assertIn('Türevler eserde: X dizisi (3 gönderi), 1 alıntı kartı, 1 kısa kesit. Künye eserde', result)
        with atolye.database() as db:
            names = {r['name']: r['id'] for r in db.execute('SELECT id,name FROM assets WHERE work=?', (self.fx.work,))}
            clips = turev.clips(db, self.fx.work)
        md = (atolye.asset_root() / names['turevler.md']).read_text()
        self.assertIn('1/3 Plak döndükçe oda ağırlaşır.', md)
        self.assertIn('- 00:40–01:15 plağın ilk kez döndüğü an', md)
        jsonld = next(n for n in names if n.endswith('-kunye.jsonld'))
        data = json.loads((atolye.asset_root() / names[jsonld]).read_text())
        self.assertEqual((data['@type'], data['creator']['name']), ('CreativeWork', 'Meczup'))
        self.assertEqual([(c['start_ms'], c['end_ms']) for c in clips], [(40000, 75000)])


if __name__ == '__main__':
    unittest.main()
