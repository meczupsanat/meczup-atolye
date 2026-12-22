"""L23 (GEL-027 §3): benzer işler birikince iş sınıfı kendiliğinden belirginleşir; tek dokunuşla geri alınır (0 token)."""
import json
import unittest
from datetime import datetime, timedelta, timezone

import agent_skills
import atelier_hierarchy
import atolye
import bilgi_kasasi as kasa
import desk_overview
import is_siniflari as siniflar
import meczup_planner
import memory_layers
import memory_unify
import project_center
import workspace_tools as studio
from test_l23_bilgi_kasasi import KasaFixture

ESSAYS = ('göç üzerine kısa bir deneme yaz', 'yalnızlık üzerine kısa bir deneme yaz', 'dostluk üzerine kısa bir deneme yaz')
OIL = ('zeytinyağı ihracat maliyetini araştır', 'zeytinyağının etiketini tasarla', 'zeytinyağı satışı için teklif hazırla')
STAGES = [{'room': 'Redaktör', 'agent': 'Redaktör', 'why': 'deneme', 'waits_for': []}]


class SinifTests(KasaFixture):
    def job(self, goal, *, title='', kind='Diğer', state='approved'):
        work = self.new_work(title or goal[:40], kind)
        run, goal_id, now = studio.identifier(), studio.identifier(), studio.stamp()
        with atolye.database() as db:
            db.execute('INSERT INTO personal_runs VALUES(?,?,?,?,?,?,?,?,?,?)',
                       (run, work, goal_id, json.dumps({'goal': goal, 'stages': STAGES}), 'completed', '', '', now, '', now))
            db.execute('INSERT INTO hierarchy_chains VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)',
                       (run, work, goal_id, 'meczup', 'Meczup', 'Meczup', '', state, 0, '', '', now, now))
            columns = [r[1] for r in db.execute('PRAGMA table_info(autonomous_goals)')]
            values = {'id': goal_id, 'work': work, 'goal': goal}
            db.execute(f"INSERT INTO autonomous_goals({','.join(columns)}) VALUES({','.join('?' * len(columns))})",
                       [values.get(c, now if c in ('created', 'updated', 'deadline', 'started') else 0 if c in ('duration_seconds', 'revision') else '')
                        for c in columns])
        return work

    def turn(self, **kw):
        with atolye.database() as db:
            return siniflar.tur(db, **kw)

    def test_two_are_not_enough_three_become_a_class_by_topic_or_by_form(self):
        for goal in ESSAYS[:2] + OIL[:2]:
            self.job(goal)
        self.assertEqual(self.turn(), [])
        essay, oil = self.job(ESSAYS[2]), self.job(OIL[2])
        self.assertEqual(sorted(self.turn()), ['Deneme işleri', 'Zeytinyağı işleri'])
        self.assertEqual(self.turn(), [])
        with atolye.database() as db:
            self.assertEqual(len(siniflar.kardesler(db, essay)), 3)
            self.assertEqual(len(siniflar.kardesler(db, oil)), 3)
            # Seri değil: eserin profili ve tercih sürümü değişmez (yürüyen işin kilidi bozulmaz).
            self.assertEqual(agent_skills.series_of(db, essay), '')
            self.assertEqual(project_center.creative_preferences(db, essay)['version'], 0)

    def test_verbs_unapproved_art_series_and_protected_works_do_not_count(self):
        for goal in ('bütçeyi karşılaştır', 'takvimi karşılaştır', 'fırınları karşılaştır'):
            self.job(goal)
        for goal in ESSAYS:
            self.job(goal, state='cancelled')
        for goal in ('zeytin şarkısı', 'zeytin klibi', 'zeytin kitabı'):
            self.job(goal + ' hazırla', kind={'şarkısı': 'Şarkı', 'klibi': 'Video', 'kitabı': 'Kitap'}[goal.split()[1]])
        for goal in OIL:
            work = self.job(goal)
            with atolye.database() as db:
                memory_unify._write_series(db, work, 'Zeytin Serisi')
        self.assertEqual(self.turn(), [])

    def test_today_line_undo_dissolves_and_raises_the_threshold(self):
        works = [self.job(goal) for goal in OIL]
        self.turn()
        with atolye.database() as db:
            notices = desk_overview.daily_brief(db)['model_notices']
            line = next(n for n in notices if 'Zeytinyağı işleri' in n['text'])
        self.assertTrue(line['undo'])
        self.assertIn('Benzer işlerini “Zeytinyağı işleri” altında topladım', line['text'])
        answer = self.fx.api('/api/model-bildirim', {'id': line['id'], 'action': 'undo'})
        self.assertTrue(answer['undone'])
        self.job('zeytinyağı bülteni hazırla')
        self.assertEqual(self.turn(), [])  # aynı sınıf bir daha kurulmaz, işleri başka sözle de toplanmaz
        with atolye.database() as db:
            self.assertEqual(siniflar.kardesler(db, works[0]), set())
            self.assertEqual(siniflar.notices(db), [])
            self.assertEqual(siniflar.esik(db), 4)
        for goal in ESSAYS:
            self.job(goal)
        self.assertEqual(self.turn(), [])
        self.job('umut üzerine bir deneme yaz')
        self.assertEqual(self.turn(), ['Deneme işleri'])

    def test_threshold_drops_when_classes_settle(self):
        with atolye.database() as db:
            for i in range(3):
                db.execute("INSERT INTO is_siniflari(id,kok,ad,state,created) VALUES(?,?,?,'etkin',?)",
                           (f'c{i}', f'kok{i}', 'x', studio.stamp()))
            self.assertEqual(siniflar.esik(db), 3)
            self.assertEqual(siniflar.esik(db, now=datetime.now(timezone.utc) + timedelta(days=31)), 2)

    def test_done_closes_the_line_and_the_memory_list_removes_one_work(self):
        works = [self.job(goal) for goal in ESSAYS + ('umut üzerine bir deneme yaz',)]
        self.turn()
        with atolye.database() as db:
            identity = siniflar.notices(db)[0]['id']
        self.fx.api('/api/model-bildirim', {'id': identity, 'action': 'seen'})
        with atolye.database() as db:
            self.assertEqual(siniflar.notices(db), [])
            linked = [r for r in memory_unify.linked_works(db) if r['series'] == 'Deneme işleri']
            self.assertEqual({r['work'] for r in linked}, set(works))
            self.assertEqual(memory_unify.unlink_series(db, {'work': works[0]})['state'], 'declined')
            self.assertEqual(siniflar.kardesler(db, works[1]), set(works[1:]))
        self.turn()
        with atolye.database() as db:
            self.assertEqual(siniflar.kardesler(db, works[0]), set())  # çıkarılan iş geri alınmaz

    def test_next_similar_job_joins_and_starts_with_the_class_memory(self):
        works = [self.job(goal) for goal in ESSAYS]
        self.turn()
        self.upload(works[0], 'uslup.txt', 'Umut denemesi için üslup notu: kısa cümle, somut örnek.')
        self.index()
        with atolye.database() as db:
            memory_layers.lesson_from_correction(db, work=works[1], room='Redaktör', agent='Redaktör', subject='s1',
                                                 note='Girişi kısalt, ilk cümle soru olsun.', evidence='test')
            # Plan: sınıfta aynı planla düzeltmesiz onaylanmış üç iş var → yeni eser için modele sorulmaz.
            plan = meczup_planner.learned_plan(db, None, 'umut üzerine kısa bir deneme yaz')
            self.assertEqual((plan['rooms'], plan['learned']), (['Redaktör'], 3))
            self.assertIsNone(meczup_planner.learned_plan(db, None, 'kira sözleşmesini incele'))
        launched = atelier_hierarchy.launch_chain(
            atolye.database, self.root, {'goal': 'umut üzerine kısa bir deneme yaz', 'route': 'room', 'room': 'Redaktör',
                                         'work_choice': 'new'}, api_key='k', default_gemini_model='gemini-3.8-flash')
        with atolye.database() as db:
            self.assertEqual(len(siniflar.kardesler(db, launched['work'])), 4)
            prompt = json.loads(db.execute('SELECT args FROM personal_tool_operations WHERE run=? ORDER BY ordinal',
                                           (launched['run'],)).fetchone()[0])['prompt_snapshot']
            hits = kasa.ara(db, ['umut', 'deneme'], work=launched['work'], room='Redaktör')
        self.assertIn('Girişi kısalt, ilk cümle soru olsun.', prompt)
        self.assertEqual([h['ad'] for h in hits], ['uslup.txt'])


if __name__ == '__main__':
    unittest.main()
