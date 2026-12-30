"""L20 (Ö25, Ö26): oda ekranı ve ajan kartı bilgi verir; biçim dışı oda cevabı kaybolmaz."""
import json
import sqlite3
import unittest

import oda_karti
import trust_system
import workspace_tools as studio

ROLES = ['Müzisyen', 'Aranjör']


class LooseReplyTest(unittest.TestCase):
    def test_expected_format_is_unchanged(self):
        raw = '```json\n' + json.dumps([{'agent': 'Aranjör', 'text': 'Yaylı girsin.'}], ensure_ascii=False) + '\n```'
        self.assertEqual(studio.parse_replies(raw, ROLES), [{'agent': 'Aranjör', 'text': 'Yaylı girsin.'}])

    def test_plain_text_becomes_the_first_agents_reply(self):
        self.assertEqual(studio.parse_replies('Tempoyu biraz düşürelim.', ROLES),
                         [{'agent': 'Müzisyen', 'text': 'Tempoyu biraz düşürelim.'}])

    def test_broken_json_keeps_readable_parts(self):
        raw = '[{"agent":"Aranjör","text":"Girişi \\"boş\\" bırak."},{"agent":"Müzisyen","text":"Nakarat yarım ka'
        self.assertEqual(studio.parse_replies(raw, ROLES), [{'agent': 'Aranjör', 'text': 'Girişi "boş" bırak.'}])

    def test_unknown_agent_name_is_given_to_the_first_role(self):
        raw = json.dumps([{'agent': 'Bilinmeyen', 'text': 'Kısa tutalım.'}], ensure_ascii=False)
        self.assertEqual(studio.parse_replies(raw, ROLES), [{'agent': 'Müzisyen', 'text': 'Kısa tutalım.'}])

    def test_empty_answer_still_asks_to_retry(self):
        for raw in ('', '  ', '[]', '{}'):
            with self.assertRaisesRegex(RuntimeError, 'boş yanıt'):
                studio.parse_replies(raw, ROLES)


class RoomCardTest(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(':memory:')
        self.db.row_factory = sqlite3.Row
        self.addCleanup(self.db.close)

    def test_every_room_and_agent_has_a_plain_sentence(self):
        for room, agents in studio.ROOMS.items():
            self.assertTrue(oda_karti.card(self.db, room)['work'].endswith('.'))
            for agent in agents:
                self.assertTrue(oda_karti.card(self.db, room, agent)['work'].endswith('.'), agent)

    def test_unknown_room_or_agent_is_refused(self):
        for args in (('Yok',), ('finance', 'Şair')):
            with self.assertRaises(ValueError):
                oda_karti.card(self.db, *args)

    def test_record_and_findings_come_from_existing_tables(self):
        for outcome in ('clean', 'fixed', 'revised'):
            trust_system.record(self.db, domain='job', subject_kind='company_job', subject_id=outcome, outcome=outcome,
                                room='finance', agent='Makro Analist')
        self.assertEqual(oda_karti.card(self.db, 'finance')['record'], '2 iş onaylandı, 1 tanesi düzeltmesiz.')
        self.assertEqual(oda_karti.card(self.db, 'finance', 'Strateji Araştırmacısı')['record'], '')
        self.db.executescript('''CREATE TABLE source_events(id TEXT,title TEXT,url TEXT,publisher TEXT);
            CREATE TABLE research_routes(event TEXT,rooms TEXT,note TEXT,deep TEXT,created TEXT);''')
        for i, rooms in enumerate((['finance'], ['Müzisyen'], ['finance', 'Tasarı'])):
            self.db.execute('INSERT INTO source_events VALUES(?,?,?,?)', (str(i), f'Haber {i}', 'https://example.org/%d' % i, 'Yayın'))
            self.db.execute('INSERT INTO research_routes VALUES(?,?,?,?,?)', (str(i), json.dumps(rooms), 'not', '', f'2026-12-2{i}'))
        self.assertEqual([f['title'] for f in oda_karti.card(self.db, 'finance')['findings']], ['Haber 2', 'Haber 0'])


if __name__ == '__main__':
    unittest.main()
