"""GEL-026-C3 · Önce klişeyi yaz sonra yık + usta inisiyatifi + seri defteri (0 token).

* Yaratıcı odada ilk yazan ajan önce KLİŞE'yi, sonra en az üç YIKIM'ı yazar; satırlar sahibe giden sonuçtan ayrılır.
* Meczup'un mevcut son okuması (ek çağrı yok) gözden kaçan eksiği ve cesur yolu ayırır; sonuçtan sonra Meczup bunu
  tek mesajla söyler ve sorar. "Evet, dene" iş bu yolla yaratıcı odadan düzeltmeye döner; red ve teşekkür bozulmaz.
* Seriye bağlı eser kabul edilince açılış/kamera/geçiş/kapanış seçimleri seri defterine girer; aynı serinin diğer
  bölümünde yaratıcı istemde (Bölüm Reçetesi ile birlikte) ve analistin seri bağlamında görünür.
"""
import json
import unittest
from unittest.mock import patch

import atolye
import growth_studio
import meczup_final_read
import usta
from test_m26_is_sonuc import Fixture

MARKED = ('KLİŞE: sisli bir köy, hüzünlü piyano, "insan anlam arar" açılışı\n'
          'YIKIM: açılış → 1932 Malinowski defterinden bir satır (Trobriand saha notları)\n'
          'YIKIM: geçiş → köy kahvesinin sayacı gibi kısa bölümler (gerçek saha günlüğü düzeni)\n'
          'YIKIM: kapanış → okurun kendi mahallesine dönen soru (yazının konusu)\n'
          'İnsan, anlam arayan bir canlıdır. Antropoloji bu arayışın izini köylerde, şehirlerde ve ritüellerde sürer.')
READ = ('KARAR: HAZIR\n- Yazı hedefi karşılıyor.\nGÖZDEN KAÇAN: Yazıda tek bir kaynak adı yok\n'
        'CESUR YOL: Yazıyı bir saha günlüğünün üç gününe bölerek anlat')


class C3Test(Fixture):
    def setUp(self):
        super().setUp()
        self.failing = False
        self.answer = MARKED

    def read(self, answer=READ):
        prompts = []

        def call(prompt, work, subject, model=None):
            prompts.append(prompt)
            return answer
        done = meczup_final_read.process(atolye.database, atolye.asset_root(), model_call=call, model='pro')
        return done, prompts

    def feedback(self, run):
        with atolye.database() as db:
            return db.execute('SELECT last_feedback FROM hierarchy_chains WHERE run=?', (run,)).fetchone()[0]

    def stage_room(self, run):
        with atolye.database() as db:
            return json.loads(db.execute('SELECT contract FROM personal_runs WHERE id=?', (run,)).fetchone()[0]
                              )['stages'][0]['room']

    def test_creative_writer_breaks_the_cliche_and_owner_never_sees_the_lines(self):
        prompts = []
        real = self.model
        self.model = lambda *args: prompts.append(' '.join(str(a) for a in args)) or real(*args)
        run = self.launch()
        self.assertIn(self.stage_room(run), usta.CREATIVE_ROOMS)
        self.assertTrue(any(usta.CLICHE_RULE in p for p in prompts))
        note = self.notices()[-1]
        self.assertIn('Antropoloji bu arayışın izini', note)
        for word in ('KLİŞE', 'YIKIM', 'Malinowski'):
            self.assertNotIn(word, note)  # kalıp ve iç satır sahibe gitmez
        with atolye.database() as db:
            self.assertEqual(usta.prompt_part(db, self.fx.work, 'finance', 'solo'), {})
            self.assertEqual(usta.prompt_part(db, self.fx.work, 'Kurgu', 'critique'), {'klise_denetimi': usta.CRITIQUE_RULE})
            self.assertNotIn('klise_yikimi', usta.prompt_part(db, self.fx.work, 'Kurgu', 'owner_revision'))
        body, marks = usta.split(MARKED)
        self.assertEqual([usta.axis_of(b['eksen']) for b in marks['breaks']], ['açılış', 'geçiş', 'kapanış'])
        self.assertEqual(marks['breaks'][0]['dayanak'], 'Trobriand saha notları')
        self.assertTrue(body.startswith('İnsan, anlam'))

    def test_meczup_names_the_blind_spot_and_bold_way_once_without_extra_call(self):
        run = self.launch()
        done, prompts = self.read()
        self.assertEqual(len(prompts), 1)  # aynı tek okuma çağrısı
        self.assertIn(usta.INITIATIVE_RULE, prompts[0])
        self.assertEqual(done[0]['verdict'], 'HAZIR')
        with atolye.database() as db:
            text = db.execute('SELECT text FROM meczup_package_reads WHERE run=?', (run,)).fetchone()[0]
            self.assertEqual(usta.initiative(db, run, 1), {'eksik': 'Yazıda tek bir kaynak adı yok',
                                                           'cesur': 'Yazıyı bir saha günlüğünün üç gününe bölerek anlat'})
        self.assertNotIn('CESUR YOL', text)
        notes = self.notices()
        self.assertEqual(notes[-1], 'Bir de şunu gördüm: Yazıda tek bir kaynak adı yok. Daha cesur bir yol da var: '
                                    'Yazıyı bir saha günlüğünün üç gününe bölerek anlat. Deneyeyim mi?')
        self.assertIn('Antropoloji', notes[-2])  # önce sonuç, sonra usta gözü
        self.assertEqual(sum('Deneyeyim mi?' in n for n in self.notices()), 1)
        for word in ('karar:', 'söyle', 'yaz:'):
            self.assertNotIn(word, notes[-1].casefold())
        run2 = self.launch()  # okuma inisiyatif yazmadıysa mesaj yok
        self.read('KARAR: HAZIR\n- Tamam.')
        self.assertFalse(any('Deneyeyim' in n for n in self.notices()[-1:]))
        self.assertTrue(run2)

    def test_yes_runs_the_bold_way_from_the_creative_room(self):
        run = self.launch()
        self.read()
        self.notices()
        self.assertEqual(self.say('Evet, dene')['reply'], 'Tamam, “Eşik” işini düzeltiyorum.')
        fb = self.feedback(run)
        self.assertIn('cesur yolu dene: Yazıyı bir saha günlüğünün üç gününe bölerek anlat.', fb)
        self.assertIn('Gözden kaçan eksiği kapat', fb)

    def test_plain_yes_needs_the_question_last_but_naming_it_works_and_no_still_closes(self):
        run = self.launch()
        self.read()
        self.notices()
        with atolye.database() as db:
            found = {'run': run, 'round': 1}
            db.execute("INSERT INTO meczup_conversation VALUES(?,?,?,?,?,?,?,?,?)",
                       (atolye.studio.identifier(), 'bildirim:baska', '', 'Başka bir haber', 'bildirim', '', 0, '',
                        atolye.studio.stamp()))
            self.assertIsNone(usta.reply(db, found, 'evet'))  # soru artık son söz değil
            act = usta.reply(db, found, 'cesur olanı dene ama kısa tut')
            self.assertIn('Sahibin sözü: cesur olanı dene ama kısa tut', act['extra'])
            self.assertNotIn('Gözden kaçan', act['extra'])
            self.assertEqual(act['room'], self.stage_room(run))
            self.assertIsNone(usta.reply(db, found, 'cesur yola gerek yok'))
            self.assertIsNone(usta.reply(db, found, 'cesur yol ne demek?'))
        self.assertEqual(self.say('Cesur yola gerek yok, teşekkürler')['reply'], 'Rica ederim. “Eşik” işini kapattım.')
        self.assertEqual(self.state(run)[0], 'approved')

    def test_accepted_series_episode_fills_the_ledger_for_the_next_episode(self):
        with atolye.database() as db:
            other = atolye.studio.identifier()
            db.execute('INSERT INTO works VALUES(?,?,?,?,?)', (other, 'Bölüm 2', 'Yazı',
                                                               json.dumps(list(atolye.studio.ROOMS)), atolye.studio.stamp()))
            for w in (self.fx.work, other):
                db.execute("INSERT OR REPLACE INTO project_profiles VALUES(?,NULL,'Kökler','Yazı','{}')", (w,))
        run = self.launch()
        self.assertEqual(self.say('Teşekkürler')['reply'].split('.')[0], 'Rica ederim')
        with atolye.database() as db:
            self.assertEqual(usta.ledger(db, self.fx.work), [])  # kendi bölümü kendine defter olmaz
            book = usta.ledger(db, other)
            event = db.execute("SELECT note FROM hierarchy_events WHERE run=? AND kind='cliche_ledger'", (run,)).fetchone()
            context = growth_studio.series_context_for_work(db, atolye.asset_root(), other)
        self.assertEqual(book[0]['secimler']['açılış'], '1932 Malinowski defterinden bir satır')
        self.assertEqual(set(book[0]['secimler']), {'açılış', 'geçiş', 'kapanış'})
        self.assertIn(' 3 (en az 3) · seri defterine 3 seçim', event[0])
        self.assertEqual(context[0]['defter'], book)
        self.assertEqual(context[0]['series_title'], 'Kökler')
        prompts = []
        self.model = lambda *args: prompts.append(' '.join(str(a) for a in args)) or MARKED
        self.launch(work=other)
        first = next(p for p in prompts if usta.CLICHE_RULE in p)
        self.assertIn('seri_defteri', first)
        self.assertIn(usta.LEDGER_RULE, first)
        self.assertIn('bolum_recetesi', first)  # C1 reçetesiyle birlikte, çakışmadan
        self.assertIn('kahvesinin sayacı', first)


if __name__ == '__main__':
    unittest.main()
