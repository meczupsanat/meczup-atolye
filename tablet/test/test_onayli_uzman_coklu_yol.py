"""Yol haritası 37: sahibin onayladığı uzman çoklu oda yönlendirmesinde ezilmez."""
import sqlite3
import unittest

import character_engine
import workspace_tools as studio


class OnayliUzmanTest(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(':memory:'); self.db.row_factory = sqlite3.Row
        self.addCleanup(self.db.close)
        character_engine.initialize(self.db)

    def accept(self, domain, room, agent):
        self.db.execute("INSERT INTO specialist_suggestions(id,domain,count,suggested_room,suggested_agent,state,updated) "
                        "VALUES(?,?,3,?,?,'accepted','2026-12-14')", (domain, domain, room, agent))

    def routes(self, topic):
        return {r['domain']: r for r in character_engine.route_topic_to_specialists(topic, db=self.db, max_rooms=3)}

    def test_accepted_specialist_is_kept_in_multi_route(self):
        agent = 'Teknoloji ve Yapay Zekâ Uzmanı'
        self.assertNotIn(agent, studio.ROOMS.get('Tasarı', ()))   # eski kod tam da bu yüzden eziyordu
        self.accept('yapay_zeka_teknoloji', 'Tasarı', agent)
        got = self.routes('Yapay zeka ile otomasyon ve yeni yazılım modeli')['yapay_zeka_teknoloji']
        self.assertEqual((got['room'], got['agent'], got['dedicated']), ('Tasarı', agent, True))
        self.assertIn('onaylı uzman', got['note'])

    def test_without_acceptance_room_default_stays(self):
        got = self.routes('Yapay zeka ile otomasyon ve yeni yazılım modeli')['yapay_zeka_teknoloji']
        self.assertIn(got['agent'], studio.ROOMS['Tasarı'])
        self.assertFalse(got['dedicated'])

    def test_single_and_multi_route_agree(self):
        agent = 'Kültür ve Tarih Yazarı'
        self.accept('tarih_kultur', 'Redaktör', agent)
        single = character_engine.route_topic_to_specialist('Cumhuriyet bayramı ve anma töreni tarihi', db=self.db)
        multi = self.routes('Cumhuriyet bayramı ve anma töreni tarihi')['tarih_kultur']
        self.assertEqual(single['agent'], multi['agent'])
        self.assertEqual(single['room'], multi['room'])


if __name__ == '__main__':
    unittest.main()
