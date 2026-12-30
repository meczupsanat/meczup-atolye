"""L20 (Ö30, soru 4): esin taraması Araştırmacı'nın tek taramasına katılır; Esin Atlası kendiliğinden dolar."""
import json
import unittest
from datetime import datetime, timedelta, timezone

import atolye
import character_engine
import esin_kaynaklari as esin
from test_m5_modelsiz_cop import M5Base

NOW = datetime(2026, 12, 22, 9, 0, tzinfo=timezone.utc)
EMPTY = b'<rss><channel></channel></rss>'


def atom(repo, *titles):
    entries = ''.join(
        f'<entry><id>tag:github.com,2008:{repo}/{n}</id><updated>2026-12-2{n}T08:00:00Z</updated>'
        f'<link rel="alternate" type="text/html" href="https://github.com/{repo}/releases/tag/{n}"/>'
        f'<title>{title}</title><content type="html">&lt;p&gt;Kesilen iş kaldığı adımdan sürer.&lt;/p&gt;</content></entry>'
        for n, title in enumerate(titles))
    return f'<feed xmlns="http://www.w3.org/2005/Atom">{entries}</feed>'.encode()


class EsinTests(M5Base):
    def setUp(self):
        super().setUp()
        self.urls = []

    def fetch(self, url):
        self.urls.append(url)
        if url.endswith('/releases.atom'):
            return atom(url.split('github.com/')[1][:-len('/releases.atom')], '2.0.0rc1', '1.9 sürümü')
        return EMPTY

    def test_one_project_per_turn_and_each_waits_its_turn(self):
        first = esin.items_for_radar(atolye.database, self.fetch, NOW)
        second = esin.items_for_radar(atolye.database, self.fetch, NOW + timedelta(minutes=20))
        self.assertEqual(len(self.urls), 2)
        self.assertNotEqual(*self.urls)
        self.assertEqual(first[0]['title'], 'LangGraph 1.9 sürümü')  # ön sürüm atlanır, proje adı başlıkta
        self.assertTrue(second[0]['title'].startswith('Letta '))

    def test_after_a_full_round_it_waits_three_days(self):
        for n in range(len(esin.PROJECTS)):
            self.assertTrue(esin.items_for_radar(atolye.database, self.fetch, NOW + timedelta(minutes=n)))
        self.assertEqual(esin.items_for_radar(atolye.database, self.fetch, NOW + timedelta(hours=5)), [])
        self.assertTrue(esin.items_for_radar(atolye.database, self.fetch, NOW + timedelta(days=3, minutes=1)))

    def test_network_error_is_noted_and_does_not_stop_the_scan(self):
        def broken(url):
            raise OSError('ağ yok')
        self.assertEqual(esin.items_for_radar(atolye.database, broken, NOW), [])
        with atolye.database() as db:
            self.assertTrue(db.execute('SELECT last_error FROM esin_watch').fetchone()[0])

    def run_radar(self, keep):
        prompts = []

        def model(prompt):
            prompts.append(prompt)
            if 'baş koordinatörü' in prompt:
                return json.dumps({'items': [{'no': 1, 'alaka': 8, 'keep': keep, 'rooms': ['Tasarı'], 'hedef': ['gelisim'],
                                              'note': 'Yarıda kalan işi sürdürme yöntemi.',
                                              'oneri': 'Onay bekleyen işte aynı yöntem denensin.'}]}, ensure_ascii=False)
            return json.dumps({'note': 'Onay bekleyen işte aynı yöntem denenebilir.'}, ensure_ascii=False)
        character_engine.tasari_radar_cycle(atolye.database, force=True, fetcher=self.fetch, free_model_call=model, now=NOW)
        return prompts

    def test_useful_release_reaches_the_atlas_by_itself(self):
        prompts = self.run_radar(True)
        self.assertIn('İzlenen açık proje', prompts[0])
        data = self.fx.api('/api/esin-taramasi')
        self.assertEqual([f['title'] for f in data['findings']], ['LangGraph 1.9 sürümü'])
        self.assertEqual(data['findings'][0]['use'], 'Atölye’nin gelişimi')
        self.assertEqual(data['findings'][0]['url'], 'https://github.com/langchain-ai/langgraph/releases/tag/1')

    def test_filtered_release_is_not_kept(self):
        self.run_radar(False)
        self.assertEqual(self.fx.api('/api/esin-taramasi')['findings'], [])
        with atolye.database() as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM source_events WHERE url LIKE '%github.com%'").fetchone()[0], 0)


if __name__ == '__main__':
    unittest.main()
