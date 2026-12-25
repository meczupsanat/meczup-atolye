"""L23 (GEL-027 C-Ek): açık veri kapıları modelsiz arar, sonuç kasaya yazılır; kaynakların istek sınırlarına uyulur.
Gerçek ağa çıkılmaz: ``acik_veri.getir`` taklit edilir."""
import io
import json
import threading
import unittest
import urllib.error
from datetime import datetime, timedelta, timezone
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

import acik_veri
import atolye
import bilgi_kasasi as kasa
import studio_automation
import workspace_tools as studio
from test_l23_bilgi_kasasi import KasaFixture

REAL_FETCH = acik_veri.getir  # fikstür yamalamadan önce
WORDS = ['zeytinyağı', 'ihracat', 'maliyetini']
WIKI = {'query': {'pages': [
    {'pageid': 7, 'index': 2, 'title': 'Zeytin (anlam ayrımı)', 'extract': 'Zeytin sözcüğü şu anlamlara gelebilir ' * 3,
     'pageprops': {'disambiguation': ''}, 'fullurl': 'https://tr.wikipedia.org/wiki/Zeytin_(anlam)'},
    {'pageid': 5, 'index': 1, 'title': 'Zeytinyağı', 'fullurl': 'https://tr.wikipedia.org/wiki/Zeytinya%C4%9F%C4%B1',
     'extract': 'Zeytinyağı, zeytin ağacının meyvesinden elde edilen bitkisel yağdır.',
     'langlinks': [{'lang': 'en', 'title': 'Olive oil'}]}]}}
OPENALEX = {'results': [
    {'id': 'https://openalex.org/W1', 'doi': 'https://doi.org/10.1000/oil', 'display_name': 'Olive oil export costs',
     'publication_year': 2024, 'cited_by_count': 12, 'abstract_inverted_index': {'Costs': [0], 'of': [1], 'export': [2]}},
    {'id': 'https://openalex.org/W2', 'doi': None, 'display_name': 'Quantum error correction', 'publication_year': 2020}]}
CROSSREF = {'message': {'items': [
    {'DOI': '10.1000/zeytin', 'title': ['Zeytinyağı ihracatının <i>maliyeti</i>'], 'container-title': ['Tarım Dergisi'],
     'published': {'date-parts': [[2023]]}, 'abstract': '<jats:p>Navlun &amp; şişe.</jats:p>'},
    {'DOI': 'bozuk', 'title': ['Zeytinyağı ihracat']}]}}
ARXIV = b'''<?xml version="1.0"?><feed xmlns="http://www.w3.org/2005/Atom"><entry><id>http://arxiv.org/abs/2401.1v1</id>
<published>2024-01-02T00:00:00Z</published><title>Olive oil supply</title><summary>A model of olive oil trade.</summary>
</entry></feed>'''


class AcikVeriTests(KasaFixture):
    def setUp(self):
        super().setUp()
        kasa.AG.set()
        self.calls = []
        self.answers = {'tr.wikipedia.org': WIKI, 'en.wikipedia.org': {'query': {}}, 'www.wikidata.org': {'search': []},
                        'api.openalex.org': OPENALEX, 'api.crossref.org': CROSSREF, 'export.arxiv.org': ARXIV}
        self.sleeps = []
        for patcher in (patch.object(acik_veri, 'getir', side_effect=self.fetch),
                        patch.object(acik_veri.time, 'sleep', side_effect=self.sleeps.append)):
            patcher.start()
            self.addCleanup(patcher.stop)

    def fetch(self, url):
        host = urlsplit(url).hostname
        self.calls.append((host, parse_qs(urlsplit(url).query)))
        answer = self.answers[host]
        if isinstance(answer, Exception):
            raise answer
        return answer if isinstance(answer, bytes) else json.dumps(answer).encode()

    def hosts(self):
        return [h for h, _ in self.calls]

    def test_room_finds_cards_without_a_model_and_they_land_in_the_vault(self):
        found = acik_veri.oda_icin(atolye.database, 'Tasarı', self.work, 'zeytinyağı ihracat maliyetini araştır', WORDS)
        self.assertEqual(found, 4)
        self.assertEqual(self.hosts(), ['tr.wikipedia.org', 'api.openalex.org', 'api.crossref.org', 'export.arxiv.org'])
        # İngilizce ad Vikipedi'nin dil bağlantısından: arXiv ve OpenAlex onunla aranır (model yok).
        self.assertEqual(self.calls[1][1]['search'], ['Olive oil'])
        self.assertEqual(self.calls[3][1]['search_query'], ['all:Olive AND all:oil'])
        hits = {h['tur']: h for h in self.search(WORDS, work=self.work, room='Tasarı', limit=9)}
        self.assertEqual(set(hits), {'wikipedia', 'openalex', 'crossref', 'arxiv'})
        self.assertEqual(hits['crossref']['baglanti'], 'https://doi.org/10.1000/zeytin')
        self.assertIn('Navlun & şişe.', hits['crossref']['metin'])
        self.assertIn('Costs of export', hits['openalex']['metin'])
        self.assertTrue(all(h['durum'] == 'kaynaklı' for h in hits.values()))
        # Aynı konu başka işte: ağa ikinci kez çıkılmaz.
        self.calls.clear()
        acik_veri.oda_icin(atolye.database, 'Tasarı', self.work, 'zeytinyağı ihracat maliyetini araştır', WORDS)
        self.assertEqual(self.calls, [])

    def test_only_topic_words_leave_and_protected_or_creative_work_stays_home(self):
        acik_veri.oda_icin(atolye.database, 'Kurgu', self.work, 'zeytinyağı klibi hazırla', WORDS)
        acik_veri.oda_icin(atolye.database, 'Redaktör', self.work, 'zeytinyağı üzerine şiir yaz', WORDS)
        book = self.new_work('Asıldan Arta Kalan', 'Kitap')
        acik_veri.oda_icin(atolye.database, 'Tasarı', book, 'zeytinyağı kaynaklarını araştır', WORDS)
        self.assertEqual(self.calls, [])
        acik_veri.oda_icin(atolye.database, 'Kurgu', self.work, 'zeytinyağı klibi için kaynak araştır', WORDS)
        self.assertEqual(self.hosts(), ['tr.wikipedia.org'])  # Kurgu'nun başlangıç kapısı yalnız ansiklopedi

    def test_intervals_and_single_connection_are_kept_across_threads(self):
        active, peak, stamps, clock = [0], [0], [], [100.0]

        def slow(url):
            active[0] += 1
            peak[0] = max(peak[0], active[0])
            stamps.append(clock[0])
            active[0] -= 1
            return ARXIV

        acik_veri._SIRA['arxiv'][1] = 0.0
        self.addCleanup(acik_veri._SIRA['arxiv'].__setitem__, 1, 0.0)
        with patch.object(acik_veri, 'getir', side_effect=slow), \
                patch.object(acik_veri.time, 'monotonic', side_effect=lambda: clock[0]), \
                patch.object(acik_veri.time, 'sleep', side_effect=lambda s: clock.__setitem__(0, clock[0] + s)):
            threads = [threading.Thread(target=acik_veri._iste, args=(atolye.database, 'arxiv', 'u')) for _ in range(3)]
            for t in threads:
                t.start()
            for t in threads:
                t.join()
        self.assertEqual(peak[0], 1)
        self.assertEqual([round(b - a, 3) for a, b in zip(stamps, stamps[1:])], [3.0, 3.0])

    def test_daily_share_and_back_off(self):
        with atolye.database() as db:
            now = datetime.now(timezone.utc)
            self.assertEqual([acik_veri._izin(db, 'openalex', now) for _ in range(11)], [True] * 10 + [False])
            self.assertTrue(acik_veri._izin(db, 'openalex', now + timedelta(days=1)))
        self.answers['tr.wikipedia.org'] = acik_veri.Dinlen(120)
        acik_veri.ara(atolye.database, ('wikipedia', 'wikidata'), WORDS)
        self.assertEqual(self.hosts(), ['tr.wikipedia.org'])  # Wikidata aynı kurum: o da dinlenir
        with atolye.database() as db:
            until = datetime.fromisoformat(db.execute("SELECT dinlen FROM acik_veri_sinir WHERE kapi='wikidata'").fetchone()[0])
            self.assertFalse(db.execute("SELECT 1 FROM kasa_arama").fetchone())  # "arandı" sayılmaz
        self.assertAlmostEqual((until - datetime.now(timezone.utc)).total_seconds(), 120, delta=10)

    def test_http_errors_say_wait_or_give_up(self):
        def answer(code, headers):
            error = urllib.error.HTTPError('https://x', code, '', headers, io.BytesIO())
            opener = type('Opener', (), {'open': lambda self, *a, **k: (_ for _ in ()).throw(error)})()
            return patch.object(acik_veri.urllib.request, 'build_opener', return_value=opener)

        with answer(429, {'Retry-After': '9'}), self.assertRaises(acik_veri.Dinlen) as caught:
            REAL_FETCH('https://api.crossref.org/works')
        self.assertEqual(caught.exception.seconds, 9)
        with answer(503, {}), self.assertRaises(acik_veri.Dinlen) as caught:
            REAL_FETCH('https://api.crossref.org/works')
        self.assertIsNone(caught.exception.seconds)
        with answer(400, {}), self.assertRaises(ValueError):
            REAL_FETCH('https://api.crossref.org/works')

    def test_no_network_stops_at_the_first_gate_and_is_tried_again(self):
        self.answers['tr.wikipedia.org'] = OSError('ağ yok')
        self.assertEqual(acik_veri.ara(atolye.database, acik_veri.ODA_KAPILARI['Tasarı'], WORDS), 0)
        self.assertEqual(self.hosts(), ['tr.wikipedia.org'])
        self.answers['tr.wikipedia.org'] = WIKI
        self.assertGreater(acik_veri.ara(atolye.database, acik_veri.ODA_KAPILARI['Tasarı'], WORDS), 0)

    def test_broken_answers_do_not_raise(self):
        self.answers.update({'tr.wikipedia.org': b'<html>', 'api.openalex.org': [], 'api.crossref.org': {'message': None},
                             'export.arxiv.org': b'<!DOCTYPE x>', 'en.wikipedia.org': b'', 'www.wikidata.org': b'{'})
        self.assertEqual(acik_veri.ara(atolye.database, acik_veri.ODA_KAPILARI['Tasarı'], WORDS), 0)

    def test_unused_gate_is_skipped_and_retried_every_fifth_time(self):
        with atolye.database() as db:
            for i in range(acik_veri.WINDOW):
                for kapi, used in (('crossref', 0), ('wikipedia', int(i == 0))):
                    db.execute('INSERT INTO kasa_kullanim VALUES(?,?,?,?,?,1,?,?)',
                               (f'r{i}', 0, f'acik:{kapi}:{i}', 'Tasarı', kapi, used, studio.stamp()))
            seen = ['crossref' in acik_veri.kapilar(db, 'Tasarı') for _ in range(10)]
            self.assertEqual(seen, [False] * 4 + [True] + [False] * 4 + [True])
            self.assertIn('wikipedia', acik_veri.kapilar(db, 'Tasarı'))
            self.assertIn('crossref', acik_veri.kapilar(db, 'analysis'))  # ölçüm oda başına

    def test_waiting_rooms_are_searched_in_the_background_and_expired_cards_refreshed(self):
        now = studio.stamp()
        contract = {'goal': 'zeytinyağı ihracat maliyetini araştır', 'stages': [{'room': 'Tasarı'}]}
        with atolye.database() as db:
            db.execute('INSERT INTO personal_runs VALUES(?,?,?,?,?,?,?,?,?,?)',
                       ('r1', self.work, 'g1', json.dumps(contract), 'running', '', '', now, '', now))
            db.execute('INSERT INTO hierarchy_chains VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)',
                       ('r1', self.work, 'g1', 'meczup', 'Meczup', 'Meczup', '', 'running', 1, '', '', now, now))
        self.assertEqual(acik_veri.tur(atolye.database), 4)
        self.calls.clear()
        self.assertEqual(acik_veri.tur(atolye.database), 0)
        self.assertEqual(self.calls, [])
        with atolye.database() as db:
            db.execute("UPDATE kasa_kaynak SET gecerli='2026-01-01' WHERE tur='wikipedia'")
            db.execute("INSERT INTO kasa_kullanim SELECT 'r1',0,ref,'Tasarı',tur,1,1,? FROM kasa_kaynak WHERE tur='wikipedia'", (now,))
        self.assertEqual(acik_veri.tur(atolye.database), 1)
        with atolye.database() as db:
            self.assertGreater(db.execute("SELECT gecerli FROM kasa_kaynak WHERE tur='wikipedia'").fetchone()[0], now[:10])

    def test_cards_reach_the_prompt_and_feed_the_measure(self):
        run = {'id': 'r9', 'work': self.work, 'contract': json.dumps({'goal': 'zeytinyağı ihracat maliyetini araştır'})}
        args = {'_stage_meta': {'room': 'Tasarı', 'focus': ''}, '_agent_step': {'agent': 'Araştırmacı'}}
        with patch.object(studio_automation, 'fetch_feed', side_effect=OSError('haber yok')):
            text = kasa.ise_basla(atolye.database, self.root, run, 0, args, '')
        self.assertIn('https://doi.org/10.1000/zeytin', text)
        with atolye.database() as db:
            self.assertEqual(kasa.olc(db, 'r9', 0, 'Kaynak: https://doi.org/10.1000/zeytin'), 1)
            rows = {r['tur']: (r['olculdu'], r['kullanildi']) for r in db.execute('SELECT * FROM kasa_kullanim')}
        self.assertEqual(rows['crossref'], (1, 1))
        self.assertEqual(rows['arxiv'], (1, 0))

    def test_closed_when_workers_are_not_running(self):
        kasa.AG.clear()
        self.assertEqual(acik_veri.ara(atolye.database, acik_veri.ANSIKLOPEDI, WORDS), 0)
        self.assertEqual(acik_veri.tur(atolye.database), 0)
        self.assertEqual(self.calls, [])


if __name__ == '__main__':
    unittest.main()
