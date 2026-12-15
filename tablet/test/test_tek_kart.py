"""Yol haritası 20: aynı olay Bugün listesinde tek kart olur; iki karar satırı birleşmez."""
import sqlite3
import unittest

import tek_kart


def db_with_links(links=(), parents=()):
    db = sqlite3.connect(':memory:')
    db.execute('CREATE TABLE company_task_links(task TEXT, job TEXT)')
    db.execute('CREATE TABLE tasks(id TEXT, parent TEXT)')
    db.executemany('INSERT INTO company_task_links VALUES(?,?)', links)
    db.executemany('INSERT INTO tasks VALUES(?,?)', parents)
    return db


def row(kind, identity, lane, title='İş', work='w1', status='', detail=''):
    return {'kind': kind, 'id': identity, 'lane': lane, 'title': title, 'work': work, 'status': status,
            'detail': detail}


class SameEventTests(unittest.TestCase):
    def test_team_job_and_its_agent_task_become_one_card(self):
        db = db_with_links(links=[('t1', 'j1')])
        items = [row('team', 'j1', 'next', 'Kapak', status='Açık', detail='gorsel'),
                 row('agent', 't1', 'blocked', 'Kapak tasarımı', status='Hata', detail='Görsel modeli yanıt vermedi')]
        out = tek_kart.group(db, items)
        self.assertEqual(len(out), 1)
        card = out[0]
        self.assertEqual((card['kind'], card['id'], card['lane']), ('agent', 't1', 'blocked'))
        self.assertEqual(card['also'][0]['id'], 'j1')
        self.assertEqual(card['detail'], 'Görsel modeli yanıt vermedi')

    def test_team_card_leads_when_lanes_tie_and_keeps_error_reason(self):
        db = db_with_links(links=[('t1', 'j1')])
        items = [row('agent', 't1', 'running', 'Kurgu', status='Çalışıyor'),
                 row('team', 'j1', 'running', 'Kurgu', status='Açık')]
        out = tek_kart.group(db, items)
        self.assertEqual([c['kind'] for c in out], ['team'])
        self.assertEqual(out[0]['also'][0]['kind'], 'agent')

    def test_retries_of_one_task_share_a_card(self):
        db = db_with_links(parents=[('t2', 'p'), ('t3', 'p')])
        out = tek_kart.group(db, [row('agent', 't2', 'running', 'A'), row('agent', 't3', 'blocked', 'B')])
        self.assertEqual(len(out), 1)
        self.assertEqual(out[0]['lane'], 'blocked')

    def test_same_title_same_work_info_rows_merge_but_other_work_does_not(self):
        db = db_with_links()
        items = [row('publication', 'p1', 'blocked', 'Bölüm 1 — YouTube'),
                 row('production', 'q1', 'blocked', 'bölüm 1 youtube'),
                 row('publication', 'p2', 'blocked', 'Bölüm 1 — YouTube', work='w2')]
        out = tek_kart.group(db, items)
        self.assertEqual(len(out), 2)
        self.assertEqual(len(out[0]['also']), 1)
        self.assertNotIn('also', out[1])

    def test_two_decisions_never_merge(self):
        db = db_with_links(links=[('t1', 'j1')])
        items = [row('team', 'j1', 'approval', 'Kapak', status='Onay bekliyor'),
                 row('agent', 't1', 'approval', 'Kapak', status='Onay bekliyor')]
        self.assertEqual(len(tek_kart.group(db, items)), 2)
        # Aynı başlıklı iki karar satırı da ayrı kalır.
        items = [row('character_post', 'c1', 'approval', 'Bölüm 1'), row('comment', 'c2', 'approval', 'Bölüm 1')]
        self.assertEqual(len(tek_kart.group(db, items)), 2)

    def test_a_decision_gathers_its_running_part(self):
        db = db_with_links(links=[('t1', 'j1')])
        items = [row('team', 'j1', 'approval', 'Kapak', status='Onay bekliyor'),
                 row('agent', 't1', 'running', 'Kapak', status='Çalışıyor')]
        out = tek_kart.group(db, items)
        self.assertEqual(len(out), 1)
        self.assertEqual(out[0]['lane'], 'approval')

    def test_unrelated_rows_and_missing_tables_pass_through(self):
        db = sqlite3.connect(':memory:')
        items = [row('agent', 't1', 'running', 'A'), row('team', 'j1', 'next', 'B')]
        self.assertEqual(tek_kart.group(db, items), items)


if __name__ == '__main__':
    unittest.main()
