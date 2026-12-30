"""GEL-026-B8 · Çapraz dilli anayasa kontrolü (meczup_final_read).

- Son okuma eserin/serinin geçerli Türkçe kararlarını ve yaratıcı anayasayı numaralı kontrol listesi olarak alır;
  bu işten açılan İngilizce Suno/Flow istemleri salt veri olarak yanına konur.
- Okumanın "ANAYASA: …" satırı ayrıştırılır; çelişki varsa okuma "Düzeltme öneriyor" olur ve satırda yazar.
- Model yokken ya da kaçırırsa 0 token sözlük ön kontrolü ("dublaj olmasın" ↔ "voiceover",
  "kadın vokal" ↔ "male vocals"); İngilizce olumsuzlama ("no voiceover") çelişki sayılmaz.
- "Tamam" yalnız okuma listeyi açıkça geçtiyse söylenir.
"""
import unittest

import atolye
from sahte_model import setUpModule, tearDownModule  # noqa: F401 · L4: zincir mekaniği sahte modelle
import meczup_final_read as final
import memory_unify
import workspace_tools as studio
import test_s25a_oda_ve_eser_secimi as s25a


class B8ConstitutionTest(unittest.TestCase):
    setUp = s25a.ChainAndWorkChoiceTests.setUp  # aynı düzen; o sınıfın testleri burada yeniden koşmaz
    launch = s25a.ChainAndWorkChoiceTests.launch

    def prepare(self, flow_prompt='Slow push-in on an old lamp, warm voiceover narration over the scene',
                style='male vocals, slow piano'):
        launched = self.launch(goal='Eşik için klip girişi hazırla')
        self.assertEqual(s25a._drive('b8')['kind'], 'awaiting_owner_approval')
        now = studio.stamp()
        with atolye.database() as db:
            memory_unify.save_from_chat(db, {'work': self.esik, 'note': 'Eşik’te dublaj olmasın'})
            memory_unify.save_from_chat(db, {'work': self.esik, 'note': 'Eşik şarkılarında kadın vokal olsun'})
            final.initialize(db)
            import flow_requests
            import suno_music
            flow_requests.initialize(db)
            suno_music.initialize(db)
            db.execute("INSERT INTO flow_requests(id,work,label,description,prompt,aspect,scene_ms,seconds,audio,source,"
                       "state,created,updated) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
                       (studio.identifier(), self.esik, 'Sahne 1', 'lamba', flow_prompt, '16:9', 4000, 8, 1, 'plan',
                        'bekliyor', now, now))
            db.execute("INSERT INTO suno_jobs(id,work,kind,state,style,created,updated) VALUES(?,?,?,?,?,?,?)",
                       (studio.identifier(), self.esik, 'uret', 'bekliyor', style, now, now))
        return launched

    def latest(self, run):
        with atolye.database() as db:
            return final.latest(db, run)

    def test_model_reads_the_numbered_list_against_english_prompts(self):
        launched = self.prepare()
        seen = {}

        def pro(prompt, work, subject):
            seen['prompt'] = prompt
            return ('KARAR: HAZIR\n- Hedef karşılanmış.\nANAYASA: #1 Flow istemi anlatıcı sesi istiyor; '
                    '#2 Suno stili erkek vokal')
        done = final.process(atolye.database, atolye.asset_root(), model_call=pro, model='gemini-3.1-pro-preview')
        self.assertEqual(done[0]['verdict'], 'DUZELT')  # anayasaya aykırıysa hazır diye gitmez
        for part in ('anayasa_kontrol_listesi', 'uretim_istemleri_salt_veri', 'warm voiceover narration',
                     'male vocals, slow piano', "ANLAMCA karşılaştır", 'yerel_on_kontrol'):
            self.assertIn(part, seen['prompt'])
        read = self.latest(launched['run'])
        self.assertNotIn('ANAYASA', read['text'])
        self.assertTrue(read['line'].startswith('Meczup okudu (Pro): Düzeltme öneriyor · Anayasa: 2 çelişki — #1'))
        self.assertIn('Eşik’te dublaj olmasın', seen['prompt'])
        self.assertIn('kadın vokal olsun', seen['prompt'])

    def test_model_missing_it_is_caught_by_the_zero_token_check(self):
        launched = self.prepare()
        final.process(atolye.database, atolye.asset_root(), model_call=lambda p, w, s: 'KARAR: HAZIR\n- İyi.\nANAYASA: TAMAM',
                      model='gemini-3.1-pro-preview')
        read = self.latest(launched['run'])
        self.assertEqual(read['verdict'], 'DUZELT')
        self.assertIn('Anayasa: 2 çelişki — #', read['line'])
        self.assertIn('“Eşik’te dublaj olmasın” ↔ Flow istemi 1: “voiceover”', read['constitution'])
        self.assertIn('“Eşik şarkılarında kadın vokal olsun” ↔ Suno stili 1: “male vocals”', read['constitution'])

    def test_rules_only_still_checks_and_never_claims_ok(self):
        launched = self.prepare()
        final.process(atolye.database, atolye.asset_root(), model_call=None, model='')
        read = self.latest(launched['run'])
        self.assertEqual(read['state'], 'rules')
        self.assertIn('Anayasa: 2 çelişki', read['line'])
        self.assertIn('“male vocals”', read['line'] + read['constitution'])

    def test_english_negation_and_clean_prompts_pass(self):
        launched = self.prepare(flow_prompt='Slow push-in on an old lamp, no voiceover, ambient room tone only',
                                style='female vocals, slow piano')
        final.process(atolye.database, atolye.asset_root(),
                      model_call=lambda p, w, s: 'KARAR: HAZIR\n- İyi.\nANAYASA: TAMAM', model='gemini-3.1-pro-preview')
        read = self.latest(launched['run'])
        self.assertEqual(read['verdict'], 'HAZIR')
        self.assertRegex(read['line'], r'Hazır · Anayasa: tamam \(\d+ madde\)$')

    def test_tek_bolumun_karari_baska_iste_olcu_olmaz(self):
        # Başlangıç kararı 12: "Bölüm 1 final: … vokalsiz". Eşik'in şarkısına "vocals" yazıldı diye çelişki sayılmaz.
        item = {'no': 1, 'madde': 'Bölüm 1 final biçimi: Bölüm 1 final: 16:9, vokalsiz.'}
        self.assertFalse(final._bolumun(item, 'Eşik için bölüm 2 şarkısını hazırla'))
        self.assertFalse(final._bolumun(item, 'Eşik için klip girişi hazırla'))
        for goal in ('Eşik bölüm 1 finalini hazırla', 'Eşik’in 1. bölümünün finali'):
            self.assertTrue(final._bolumun(item, goal), goal)
        self.assertTrue(final._bolumun({'no': 2, 'madde': 'Klip dublajsız kalsın'}, 'klip'))

    def test_lexicon_units(self):
        items = [{'no': 1, 'madde': 'Klip dublajsız kalsın'}, {'no': 2, 'madde': 'Yağmur sahnesi olmasın'},
                 {'no': 3, 'madde': 'Kadın vokal olsun'}]
        prompts = [{'ad': 'Flow istemi 1', 'metin': 'Night street, light rain on the window, female vocals'},
                   {'ad': 'Suno stili 1', 'metin': 'Narrated intro, dubbing in English'}]
        got = {c['no']: c['neden'] for c in final.local_conflicts(items, prompts)}
        self.assertEqual(set(got), {1, 2})
        self.assertIn('Suno stili 1: “Narrated”', got[1])
        self.assertIn('“rain”', got[2])
