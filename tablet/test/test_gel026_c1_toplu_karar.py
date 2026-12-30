"""GEL-026-C1 · Taslağa kadar sorma + Toplu Karar Paketi + Bölüm Reçetesi (0 token).

* Ajan tercihi kendisi yapar, teslimin sonunda ★ satırıyla işaretler; ★ satırları sonucun gövdesinden ayrılır,
  sonucun altında tek numaralı liste olur (kalıp/yönerge yok).
* "2'yi değiştir …" düzeltmesi andığı kararın metnini ve odasını alır; "3 dakika olsun" gibi sayılar karar sayılmaz.
* Sonuç kabul edilince ara kararlar topluca eserin kararları olur (aynısı eklenmez); cevap tek cümle söyler.
* Seriye bağlı eserin onaylı zinciri Bölüm Reçetesi olur; aynı serinin başka bölümünde plana ve ajan istemine girer.
"""
import json
import unittest
from unittest.mock import patch

import atelier_hierarchy
import atolye
import meczup_planner
import toplu_karar
from test_m26_is_sonuc import Fixture

ANSWER = ('İnsan, anlam arayan bir canlıdır. Antropoloji bu arayışın izini köylerde ve ritüellerde sürer.\n\n'
          '★ Yazıyı 300 kelimede tuttum.\n★ Akademik değil, sohbet dili seçtim.')


class C1Test(Fixture):
    def setUp(self):
        super().setUp()
        self.failing = False
        self.answer = ANSWER

    def decisions(self, work):
        with atolye.database() as db:
            return [r[0] for r in db.execute("SELECT note FROM memory_decisions WHERE state='active' "
                                             "AND scope_kind='work' AND scope_key=? AND origin='toplu_karar'", (work,))]

    def test_agents_mark_choices_and_result_lists_them_once_without_any_formula(self):
        prompts = []
        real = self.model

        def model(*args):
            prompts.append(' '.join(str(a) for a in args))
            return real(*args)
        self.model = model
        run = self.launch()
        self.assertTrue(any(toplu_karar.STAR_RULE in p for p in prompts))
        self.assertIn(toplu_karar.STAR_RULE, atelier_hierarchy.NO_OWNER_QUESTION)
        note = self.notices()[-1]
        self.assertIn('Yolda kendim seçtiklerim:\n1. Yazıyı 300 kelimede tuttum.\n2. Akademik değil, sohbet dili seçtim.', note)
        self.assertEqual(note.count('★'), 0)  # gövdeden ayrıldı, iki kez görünmez
        self.assertNotIn('karar:', note.casefold())  # sahibe kalıp öğretilmez
        self.assertNotIn('söyle', note.split('Yolda kendim seçtiklerim')[1])
        with atolye.database() as db:
            self.assertEqual(len(toplu_karar.choices_of(db, run, 1)), 2)

    def test_numbered_reference_carries_the_choice_and_plain_numbers_do_not(self):
        run = self.launch()
        self.assertEqual(self.say("2'yi değiştir, akademik dil olsun")['reply'], 'Tamam, “Eşik” işini düzeltiyorum.')
        with atolye.database() as db:
            fb = db.execute('SELECT last_feedback FROM hierarchy_chains WHERE run=?', (run,)).fetchone()[0]
        self.assertIn('#2 “Akademik değil, sohbet dili seçtim.”', fb)
        self.assertEqual(toplu_karar.referenced('3 dakika olsun, 2. kıtayı kısalt', 3), [])
        self.assertEqual(toplu_karar.referenced("1 ve 3'ü değiştir", 3), [1, 3])
        self.assertEqual(toplu_karar.referenced('ikincisi olmasın', 3), [2])
        self.assertEqual(toplu_karar.referenced('son kararı değiştir', 3), [3])

    def test_accepting_the_result_turns_choices_into_work_decisions_once(self):
        run = self.launch()
        reply = self.say('Teşekkürler')
        self.assertEqual(reply['reply'], 'Rica ederim. “Eşik” işini kapattım. Yolda seçtiğim 2 kararı eserin kararlarına ekledim.')
        self.assertEqual(self.state(run)[0], 'approved')
        self.assertEqual(sorted(self.decisions(self.fx.work)),
                         ['Akademik değil, sohbet dili seçtim.', 'Yazıyı 300 kelimede tuttum.'])
        run2 = self.launch()  # aynı seçimler yeniden gelirse eklenmez
        self.assertEqual(self.say('Teşekkürler')['reply'], 'Rica ederim. “Eşik · Antropoloji” işini kapattım.')
        self.assertEqual(self.state(run2)[0], 'approved')
        self.assertEqual(len(self.decisions(self.fx.work)), 2)

    def test_approved_series_chain_becomes_recipe_for_the_next_episode(self):
        with atolye.database() as db:
            self.other = atolye.studio.identifier()
            db.execute('INSERT INTO works VALUES(?,?,?,?,?)', (self.other, 'Bölüm 2', 'Yazı',
                                                               json.dumps(list(atolye.studio.ROOMS)), atolye.studio.stamp()))
            for w in (self.fx.work, self.other):
                db.execute("INSERT OR REPLACE INTO project_profiles VALUES(?,NULL,'Kökler','Yazı','{}')", (w,))
        run = self.launch()
        with patch.object(atolye, 'API_KEY', 'k'):  # düzeltme turu da modelle (cihazdaki gibi)
            self.say('Biraz daha kısa olsun')
        self.drive()
        self.assertEqual(self.say('Teşekkürler')['reply'].split('.')[0], 'Rica ederim')
        with atolye.database() as db:
            self.assertIsNone(toplu_karar.recipe(db, self.fx.work))  # kendi bölümüne reçete olmaz
            found = toplu_karar.recipe(db, self.other)
            stage_room = json.loads(db.execute('SELECT contract FROM personal_runs WHERE id=?', (run,)).fetchone()[0])['stages'][0]['room']
            card = toplu_karar.room_card(db, self.other, stage_room)
            mat = meczup_planner.material(db, db.execute('SELECT * FROM works WHERE id=?', (self.other,)).fetchone(),
                                          'Bölüm 2 yazısını yaz')
        self.assertEqual(found['series'], 'Kökler')
        self.assertIn('Biraz daha kısa olsun', card['sahibin_duzeltmeleri'][0])
        self.assertIn('Yazıyı 300 kelimede tuttum.', card['onaylanan_ara_kararlar'])
        self.assertEqual(mat['bölüm_reçetesi']['odalar'][0]['oda'], stage_room)
        self.assertIn(toplu_karar.PLANNER_RULE, meczup_planner.prompt(mat))
        prompts = []
        self.model = lambda *args: prompts.append(' '.join(str(a) for a in args)) or ANSWER
        self.launch(work=self.other)
        self.assertTrue(any('bolum_recetesi' in p and 'Biraz daha kısa olsun' in p for p in prompts))


if __name__ == '__main__':
    unittest.main()
