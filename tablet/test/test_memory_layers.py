"""S5 + S6: four-layer memory, scoped decisions, 0-token recall, starting memory."""
import json
import unittest
from datetime import timedelta

import atolye
import company_ops
import memory_layers
import memory_seed
import meczup_dialogue
import project_center
import work_context
import workspace_tools as studio
import test_workflow_operations as fixtures


class MemoryLayersTests(unittest.TestCase):
    def setUp(self):
        self.fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(self.fx.doCleanups)
        with atolye.database() as db:
            rooms = json.dumps(list(studio.ROOMS))
            db.execute('UPDATE works SET title=?, rooms=? WHERE id=?', ('Eşik', rooms, self.fx.work))
            self.esik = self.fx.work
            self.tecrit = self._work(db, 'Tecrit', rooms)
            self.iz = self._work(db, 'Barış Manço pilotu', rooms)
            self.series = self._work(db, 'Ses ve Yankı', rooms)
            project_center.profile(db, {'work': self.esik, 'parent': self.series, 'series': 'Ses ve Yankı'})
            project_center.profile(db, {'work': self.tecrit, 'parent': self.series, 'series': 'Ses ve Yankı'})
            project_center.profile(db, {'work': self.iz, 'series': 'İz ve Gölge'})

    @staticmethod
    def _work(db, title, rooms):
        identity = studio.identifier()
        db.execute('INSERT INTO works VALUES (?,?,?,?,?)', (identity, title, 'Video', rooms, studio.stamp()))
        return identity

    def _seed(self, db, exclude=()):
        return memory_seed.load(db, {'confirmed': True, 'exclude': list(exclude)})

    def _titles(self, found):
        return {d['title'] for d in found['decisions']}

    # ------------------------------------------------------------- S6 seed
    def test_seed_requires_confirmation_and_loads_with_scopes(self):
        with atolye.database() as db:
            state = memory_seed.state(db)
            self.assertEqual(state['state'], 'pending')
            self.assertEqual(len(state['items']), 17)
            with self.assertRaises(ValueError):
                memory_seed.load(db, {})
            self.assertEqual(memory_layers.list_decisions(db), [])
            result = self._seed(db, exclude=[17])
            self.assertEqual(result['loaded_now'], 16)
            self.assertEqual(result['state'], 'loaded')
            with self.assertRaises(ValueError):
                self._seed(db)
            rows = memory_layers.list_decisions(db)
            self.assertTrue(all(r['state'] == 'active' and r['origin'] == 'seed' for r in rows))
            kinds = {r['seed_no']: (r['scope_kind'], r['scope_key']) for r in rows}
            self.assertEqual(kinds[7], ('series', 'Ses ve Yankı'))
            self.assertEqual(kinds[12], ('work', 'Eşik'))
            self.assertEqual(kinds[16], ('book', 'Kitap'))
            self.assertNotIn(17, kinds)

    def test_seed_decline_is_final_and_loads_nothing(self):
        with atolye.database() as db:
            self.assertEqual(memory_seed.decline(db)['state'], 'declined')
            self.assertEqual(memory_layers.list_decisions(db), [])
            with self.assertRaises(ValueError):
                self._seed(db)

    def test_work_decision_never_leaks_to_another_work_or_series(self):
        with atolye.database() as db:
            self._seed(db)
            esik = memory_layers.recall(db, work=self.esik, room='Kurgu', agent='Video Kurgucusu',
                                        query='Bölüm 1 kapanış kartı')
            tecrit = memory_layers.recall(db, work=self.tecrit, room='Kurgu', agent='Video Kurgucusu',
                                          query='Bölüm 1 kapanış kartı')
            iz = memory_layers.recall(db, work=self.iz, room='Müzisyen', agent='Müzisyen', query='vokal rengi')
        self.assertIn('Kâğıt ve kapanış kartı', self._titles(esik))
        self.assertNotIn('Kâğıt ve kapanış kartı', self._titles(tecrit))
        # Series decision reaches both Ses ve Yankı works but never İz ve Gölge.
        self.assertIn('Vokal ve müzik rengi', self._titles(esik))
        self.assertIn('Vokal ve müzik rengi', self._titles(tecrit))
        self.assertNotIn('Vokal ve müzik rengi', self._titles(iz))
        self.assertIn('Format ve pilotlar', self._titles(iz))
        self.assertNotIn('Format ve pilotlar', self._titles(esik))

    def test_channel_decisions_only_for_their_topics_and_never_in_finance(self):
        with atolye.database() as db:
            self._seed(db)
            music = memory_layers.recall(db, work=self.esik, room='Müzisyen', agent='Aranjör',
                                         query='Piyano düzenlemesi hazırla')
            subtitles = memory_layers.recall(db, work=self.esik, room='Redaktör', agent='Editör',
                                             query='İngilizce altyazı dosyasını hazırla')
            finance = memory_layers.recall(db, room='finance', agent='Makro Analist',
                                           query='Yayın ve altyazı maliyetlerini değerlendir')
        self.assertNotIn('Altyazı ve dublaj', self._titles(music))
        self.assertIn('Altyazı ve dublaj', self._titles(subtitles))
        self.assertFalse(any(d['scope_kind'] in ('channel', 'book') for d in finance['decisions']))

    # -------------------------------------------- approval / supersede / revoke
    def test_proposals_need_owner_approval_and_old_decision_is_kept_as_invalid(self):
        with atolye.database() as db:
            first = memory_layers.add_decision(db, {
                'confirmed': True, 'scope_kind': 'work', 'scope_key': 'Eşik',
                'title': 'Ses hedefi', 'note': 'Ses hedefi -16 LUFS.'})
            proposal = memory_layers.propose_decision(db, {
                'scope_kind': 'work', 'scope_key': 'Eşik', 'title': 'Ses hedefi',
                'note': 'Ses hedefi -14 LUFS.', 'supersedes': first['id']})
            self.assertEqual(proposal['state'], 'proposed')
            before = memory_layers.recall(db, work=self.esik, room='Müzisyen', agent='Ses Prodüktörü', query='LUFS ses hedefi')
            self.assertEqual([d['id'] for d in before['decisions']], [first['id']])
            with self.assertRaises(ValueError):
                memory_layers.decide(db, {'id': proposal['id'], 'decision': 'approve'})
            memory_layers.decide(db, {'id': proposal['id'], 'decision': 'approve', 'confirmed': True})
            old = memory_layers.get_decision(db, first['id'])
            self.assertEqual(old['state'], 'superseded')
            self.assertEqual(old['superseded_by'], proposal['id'])
            after = memory_layers.recall(db, work=self.esik, room='Müzisyen', agent='Ses Prodüktörü', query='LUFS ses hedefi')
        self.assertEqual([d['id'] for d in after['decisions']], [proposal['id']])
        self.assertEqual(after['superseded_hits'][0]['id'], first['id'])
        self.assertEqual(after['superseded_hits'][0]['replaced_by'], proposal['id'])

    def test_revoke_is_one_tap_and_reversible(self):
        with atolye.database() as db:
            self._seed(db)
            target = next(d for d in memory_layers.list_decisions(db) if d['seed_no'] == 7)
            memory_layers.revoke(db, {'id': target['id']})
            gone = memory_layers.recall(db, work=self.esik, room='Müzisyen', agent='Aranjör', query='vokal')
            self.assertNotIn('Vokal ve müzik rengi', self._titles(gone))
            with self.assertRaises(ValueError):
                memory_layers.restore(db, {'id': target['id']})
            memory_layers.restore(db, {'id': target['id'], 'confirmed': True})
            back = memory_layers.recall(db, work=self.esik, room='Müzisyen', agent='Aranjör', query='vokal')
        self.assertIn('Vokal ve müzik rengi', self._titles(back))

    # ------------------------------------------------------------- F-03 / F-02
    def test_oldest_decision_is_found_among_many_newer_ones(self):
        with atolye.database() as db:
            memory_layers.add_decision(db, {'confirmed': True, 'scope_kind': 'series', 'scope_key': 'Ses ve Yankı',
                                            'title': 'Klavye sesi', 'note': 'Klavye sesi şarkının orijinal klavyesi.'})
            for index in range(25):
                memory_layers.add_decision(db, {'confirmed': True, 'scope_kind': 'series', 'scope_key': 'Ses ve Yankı',
                                                'title': f'Ara karar {index}', 'note': f'Sahne ışığı ayarı {index}.'})
            found = memory_layers.recall(db, work=self.tecrit, room='Müzisyen', agent='Aranjör',
                                         query='klavye sesi hakkında kararımız neydi?', limit=5)
            missing = memory_layers.recall(db, work=self.tecrit, room='Müzisyen', agent='Aranjör',
                                           query='trompet hakkında kararımız neydi?', limit=5)
        self.assertEqual(found['decisions'][0]['title'], 'Klavye sesi')
        self.assertEqual(found['missing'], '')
        # Scoped decisions still come back (scope is the filter), but none mention trompet.
        self.assertFalse(any('trompet' in d['note'].lower() for d in missing['decisions']))

    def test_missing_decision_is_reported_without_scope(self):
        with atolye.database() as db:
            found = memory_layers.recall(db, query='Trompet için ne karar vermiştik?')
        self.assertTrue(found['missing'])
        self.assertEqual(found['decisions'], [])

    def test_all_three_prompt_paths_share_the_same_recall(self):
        with atolye.database() as db:
            self._seed(db)
            built = work_context.build(db, work=self.esik, room='Müzisyen', agent='Aranjör',
                                       query='vokal düzenlemesi', include_personal=False)
            self.assertIn('Vokal ve müzik rengi', {d['başlık'] for d in built['memory_layers']['kararlar']})
            chat = studio.chat_context(db, {'work': self.esik, 'room': 'Müzisyen', 'agent': 'Aranjör',
                                            'message': 'Vokal düzenlemesini konuşalım'}, None)
            meczup = meczup_dialogue.context(db, {'message': 'Ses ve Yankı vokal kararımız neydi?',
                                                  'include_shared': True})
        self.assertIn('hafıza_katmanları', chat[-1])
        self.assertIn('Vokal ve müzik rengi', chat[-1])
        self.assertIn('Vokal ve müzik rengi', meczup['prompt'])

    # -------------------------------------------------------- pre-job check
    def test_conflicting_job_is_stopped_before_start_until_acknowledged(self):
        base = {'work': self.esik, 'room': 'Müzisyen', 'agent': 'Aranjör', 'title': 'Vokal denemesi',
                'brief': 'Nakaratta fısıltı ile söylenen bir vokal katmanı dene.'}
        with atolye.database() as db:
            self._seed(db)
            with self.assertRaises(ValueError) as caught:
                company_ops.make_job(db, dict(base), interactive=True)
            self.assertIn('Hafıza uyarısı', str(caught.exception))
            self.assertIn('Vokal ve müzik rengi', str(caught.exception))
            self.assertFalse(db.execute('SELECT 1 FROM company_jobs WHERE title=?', ('Vokal denemesi',)).fetchone())
            automated = company_ops.make_job(db, dict(base))  # background flows record, never crash
            self.assertTrue(memory_layers.job_checks(db, automated)[0]['conflicts'])
            job = company_ops.make_job(db, {**base, 'memory_ack': True}, interactive=True)
            checks = memory_layers.job_checks(db, job)
        self.assertEqual(len(checks), 1)
        self.assertEqual(checks[0]['acknowledged'], 1)
        self.assertEqual(checks[0]['conflicts'][0]['forbidden'], 'fısıltı')

    def test_negated_mention_and_unrelated_work_do_not_conflict(self):
        with atolye.database() as db:
            self._seed(db)
            job = company_ops.make_job(db, {'work': self.esik, 'room': 'Müzisyen', 'agent': 'Aranjör',
                                            'title': 'Vokal', 'brief': 'Sıcak orta bölge vokal, fısıltı yok.'})
            other = company_ops.make_job(db, {'work': self.iz, 'room': 'Müzisyen', 'agent': 'Aranjör',
                                              'title': 'Pilot', 'brief': 'Girişte fısıltı efekti.'})
            self.assertEqual(memory_layers.job_checks(db, job)[0]['conflicts'], [])
            self.assertEqual(memory_layers.job_checks(db, other)[0]['conflicts'], [])
            self.assertTrue(memory_layers.job_checks(db, job)[0]['decisions'])

    # ----------------------------------------------- corrections → lessons
    def test_owner_correction_becomes_lesson_and_second_one_a_skill_proposal(self):
        with atolye.database() as db:
            job = company_ops.make_job(db, {'work': self.esik, 'room': 'Redaktör', 'agent': 'Editör',
                                            'title': 'Altyazı', 'brief': 'TR altyazı taslağı.'})
            first = memory_layers.lesson_from_correction(db, work=self.esik, room='Redaktör', agent='Editör',
                                                         subject=job + ':v1', note='Satır başına 42 karakteri aşma.',
                                                         evidence='company_job:' + job + ':v1')
            self.assertIsNone(first['skill_candidate'])
            second = memory_layers.lesson_from_correction(db, work=self.esik, room='Redaktör', agent='Editör',
                                                          subject=job + ':v2', note='Noktalama sonda kalsın.',
                                                          evidence='company_job:' + job + ':v2')
            self.assertEqual(second['skill_candidate']['state'], 'pending')
            third = memory_layers.lesson_from_correction(db, work=self.esik, room='Redaktör', agent='Editör',
                                                         subject=job + ':v3', note='İsimleri kısaltma.',
                                                         evidence='company_job:' + job + ':v3')
            self.assertTrue(third['skill_candidate']['merged'])
            pending = db.execute("SELECT proposed_instructions FROM skill_growth_candidates WHERE state='pending'").fetchall()
            self.assertEqual(len(pending), 1)
            self.assertIn('İsimleri kısaltma.', pending[0][0])
            found = memory_layers.recall(db, work=self.esik, room='Redaktör', agent='Editör', query='altyazı satırı')
        self.assertTrue(any('42 karakter' in r['note'] for r in found['lessons']))

    # ----------------------------------------------------- agenda / digest
    def test_agenda_expires_by_itself(self):
        with atolye.database() as db:
            memory_layers.add_agenda(db, {'title': 'Anma haftası', 'note': 'Paylaşımlarda ölçülü ton.', 'days': 3})
            self.assertEqual(len(memory_layers.recall(db, room='social', query='anma paylaşımı')['agenda']), 1)
            later = memory_layers.now() + timedelta(days=4)
            self.assertEqual(memory_layers.recall(db, room='social', query='anma paylaşımı', at=later)['agenda'], [])
            with self.assertRaises(ValueError):
                memory_layers.add_agenda(db, {'title': 'x', 'days': 365})

    def test_weekly_digest_runs_once_a_week_and_survives_model_failure(self):
        with atolye.database() as db:
            self._seed(db)
        prompts = []
        def lite(prompt):
            prompts.append(prompt)
            return 'Bu hafta 17 karar yüklendi.'
        first = memory_layers.weekly_cycle(atolye.database, model_call=lite)
        self.assertEqual(first['model'], 'flash-lite')
        self.assertEqual(first['local']['active_decisions'], 17)
        self.assertIn('120 kelime', prompts[0])
        self.assertIsNone(memory_layers.weekly_cycle(atolye.database, model_call=lite))
        def broken(prompt):
            raise RuntimeError('bütçe')
        later = memory_layers.weekly_cycle(atolye.database, model_call=broken,
                                           at=memory_layers.now() + timedelta(days=8))
        self.assertEqual(later['summary'], '')
        self.assertEqual(later['local']['active_decisions'], 17)

    def test_api_round_trip(self):
        overview = self.fx.api('/api/hafiza-katmanlari')
        self.assertEqual(overview['seed']['state'], 'pending')
        self.fx.api('/api/hafiza-katmanlari', {'action': 'seed_load', 'confirmed': True, 'exclude': []})
        listed = self.fx.api('/api/hafiza-katmanlari')['decisions']
        self.assertEqual(len(listed), 17)
        revoked = self.fx.api('/api/hafiza-katmanlari', {'action': 'revoke', 'id': listed[0]['id']})
        self.assertEqual(revoked['decision']['state'], 'revoked')


if __name__ == '__main__':
    unittest.main()
