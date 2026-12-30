"""C5 (ADR-030 madde 8, ADR-040): kabulde sahibe düşen iş azdır; son iş Eşik'e bağlı değildir, küçük ve gerçek herhangi bir
iştir; kalanını Atölye kendisi denetler, denenmeyeni "evet" saymaz. (Panelin haritayı örtmediği `s16_kabul_browser`'da.)"""
import unittest

import atolye
import acceptance_wizard as wizard
import error_log
import kabul_adimlari
import kabul_kendisi
import test_workflow_operations as fixtures
from deneme_duzeni import Atolye
from test_gel025_persistent_and_multiaccount import _reset_atolye_globals


class Sahibe(unittest.TestCase):
    def cevap(self, a, step, answer='yes', note=''):
        return a.api('/api/kabul', {'action': 'answer', 'step': step, 'answer': answer, 'note': note, 'device': {'kind': 'Tablet'}})

    def test_uc_adim_ve_kucuk_gercek_bir_is(self):
        with Atolye() as a:
            asked, state = [], a.api('/api/kabul')
            print('sahibe düşen adım:', state['progress']['total'], '| Atölye’nin kendi denetimi:', state['progress'].get('own'))
            self.assertLessEqual(state['progress']['total'], 4)
            while state.get('current'):
                step = state['current']
                asked.append(step['id'])
                print(f"\n[{step['id']}] Yap: {step['do']}\n    Gördün mü? {step['see']}")
                for row in step.get('baglantilar') or []:
                    print('   ', '✓' if row['ok'] else '·', row['ad'], '—', row['line'])
                self.assertNotIn('Eşik', step['do'] + step['see'])
                self.assertNotIn('İyi miydi', step['see'])  # gerçek işte olan her şey tek tek sorulmaz
                if step['id'] == 'baglanti':
                    ok = {r['id']: r['ok'] for r in step['baglantilar']}
                    self.assertTrue(ok['s3-anahtar'])  # bağlanan kendiliğinden işaretli
                    self.assertFalse(ok['su-bagla'])
                if step['id'] == 's17-is':
                    self.assertTrue(a.ver('Kargo gecikti diye müşteriye kısa bir mesaj yaz')[2])
                    self.assertNotIn('Gerçek iş bitti', a.api('/api/kabul')['current']['do'])  # sonuç geldi, sahip daha bir şey demedi
                    a.soyle('teşekkürler')
                    step = a.api('/api/kabul')['current']
                    print('    iş bitince:', step['do'])
                    self.assertIn('Gerçek iş bitti', step['do'])
                    self.assertIn('Kargo', step['do'])
                state = self.cevap(a, step['id'])
                self.assertNotIn('hata', state, state)
                self.assertLessEqual(len(asked), 4)
            self.assertTrue(state.get('finished'))
            report = a.api('/api/kabul', {'action': 'report', 'session': state['finished']})['markdown']
            print('\n' + '\n'.join(report.splitlines()[:9]))
            self.assertRegex(report, r'○ \*\*k14-disari\*\* .*denenmedi')  # denenmeyen "evet" değildir
            self.assertRegex(report, r'✓ \*\*s25-oda\*\* .*Atölye doğruladı')  # gerçek işte görüldü, sorulmadı


class Kural(unittest.TestCase):
    def setUp(self):
        _reset_atolye_globals()
        self.fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(_reset_atolye_globals)
        self.addCleanup(self.fx.doCleanups)

    def test_her_adimin_kipi_var_ve_sahibe_dusenler_eser_adi_tasimaz(self):
        modes = {s['id']: kabul_kendisi.mode_of(s['id']) for s in kabul_adimlari.STEPS}
        self.assertEqual([i for i, m in modes.items() if m == 'owner'], ['baglanti', 's17-is', 'ekran-bakis'])
        for s in kabul_adimlari.STEPS:
            if modes[s['id']] == 'owner':
                self.assertNotRegex(s['do'] + s['see'], 'Eşik|Virane|İz ve Gölge|Ses ve Yankı')
        self.assertNotIn('Eşik', kabul_adimlari.GROUPS['S17'])

    def test_sorun_cikarsa_sorulur_bittikten_sonra_da(self):
        call = lambda **d: self.fx.api('/api/kabul', d)
        state = call(action='start')
        while state.get('current'):
            state = call(action='answer', step=state['current']['id'], answer='skip')
        self.assertTrue(state['finished'])
        self.assertIsNone(self.fx.api('/api/kabul')['session'])
        with atolye.database() as db:
            wizard.sweep_open(db, atolye.acceptance_context())
            self.assertIsNone(wizard.status(db)['session'])  # sorun yoksa panel geri gelmez
            db.execute("DELETE FROM acceptance_answers WHERE step='s20-kayit'")
            error_log.record(db, origin='web', message='TypeError: sonradan', stack='a.js:1')
            wizard.sweep_open(db, atolye.acceptance_context())
            back = wizard.status(db, atolye.acceptance_context())
        self.assertEqual(back['current']['id'], 's20-kayit')
        self.assertIn('sorun gördü', back['current']['do'])

    def test_yeni_kurulumda_yedek_parolasi_ayrica_sorun_sayilmaz(self):
        self.fx.api('/api/kabul', {'action': 'start'})
        with atolye.database() as db:
            db.execute("UPDATE nightly_backup SET last_error='Yedek parolası belirlenmedi.' WHERE id=1")
            if not db.execute('SELECT 1 FROM nightly_backup').fetchone():
                db.execute("INSERT INTO nightly_backup(id,last_error) VALUES(1,'Yedek parolası belirlenmedi.')")
        self.assertEqual(self.fx.api('/api/kabul')['progress']['total'], 3)

    def test_istege_bagli_adim_acilip_cevaplanabilir(self):
        call = lambda **d: self.fx.api('/api/kabul', d)
        call(action='start')
        state = call(action='goto', step='k14-disari')
        self.assertEqual(state['current']['id'], 'k14-disari')
        state = call(action='answer', step='k14-disari', answer='no', note='bağlanmadı')
        self.assertEqual(state['current']['id'], 'baglanti')  # sırası bozulmadı
        self.assertEqual(state['progress']['done'], 0)
        self.assertEqual(len(call(action='drafts')['items']), 1)


if __name__ == '__main__':
    unittest.main()
