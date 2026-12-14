"""GEL-027 C-Ek 1 (sahibin onayı, 15 Aralık 2026): yaşayan iş sınıfları ve konu kopuşu.

1. Sanat dışı yeni işe (araştırma, piyasa özeti…) Ses ve Yankı sahne/vokal anayasası yapışmaz;
   'genel' serbest başlangıç alır. Sanat türündeki eser ve seri kararında adı geçen eser eski
   varsayılanı korur; sahibin elle seçtiği anayasa hiç ezilmez ve tek dokunuşla değişir.
2. "Tek eser var" ya da "az önce Eşik konuşuldu" diye ilgisiz iş eski esere yamanmaz; süreklilik
   sözü ("bu", "devam", "bölüm") ya da ortak kelime varsa eski davranış sürer.
"""
import unittest
from datetime import datetime, timezone

import atelier_hierarchy
import atolye
import meczup_routing
import project_center
import workspace_tools as studio
import test_workflow_operations as fixtures
from test_gel025_persistent_and_multiaccount import _reset_atolye_globals


class _Base(unittest.TestCase):
    def setUp(self):
        _reset_atolye_globals()
        self.fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(_reset_atolye_globals)
        self.addCleanup(self.fx.doCleanups)

    def mk(self, title, kind):
        return self.fx.api('/api/eser', {'title': title, 'kind': kind, 'rooms': ['Redaktör', 'Tasarı']})['id']

    def dna(self, work):
        with atolye.database() as db:
            return atelier_hierarchy.get_work_dna(db, work)


class GenelAnayasaTests(_Base):
    def test_non_art_work_gets_general_not_stage_rules(self):
        finans = self.mk('Haftalık piyasa özeti', 'Araştırma')
        teklif = self.mk('Belediye teklif dosyası', 'Diğer')
        for work in (finans, teklif):
            dna = self.dna(work)
            self.assertEqual(dna['dna_id'], 'genel')
            self.assertEqual(dna['profile_key'], 'genel')
            self.assertNotIn('Vokal', ' '.join(dna['rules']))
            self.assertNotIn('amber lamba', ' '.join(dna['rules']))
        with atolye.database() as db:
            # Genel işte "fısıltı" geçen metin sahne kuralı yüzünden bayraklanmaz.
            audit = atelier_hierarchy.audit_text_against_dna(db, finans, 'Piyasada fısıltı gazetesi etkisi')
        self.assertFalse(audit.get('violations'))

    def test_art_works_keep_the_old_default(self):
        self.assertEqual(self.dna(self.mk('Yeni klip', 'Video'))['dna_id'], 'ses_ve_yanki')
        self.assertEqual(self.dna(self.mk('Gece şarkısı', 'Şarkı'))['dna_id'], 'ses_ve_yanki')
        self.assertEqual(self.dna(self.mk('Şiir notları', 'Diğer'))['dna_id'], 'ses_ve_yanki')
        self.assertEqual(self.dna(self.mk('Meczup — Bir Asıldan Arta Kalan', 'Kitap'))['dna_id'], 'muhurlu_kitap')

    def test_series_link_decides_even_for_research(self):
        arastirma = self.mk('Kaynak dosyası', 'Araştırma')
        with atolye.database() as db:
            project_center.profile(db, {'work': arastirma, 'series': 'Ses ve Yankı'})
        self.assertEqual(self.dna(arastirma)['dna_id'], 'ses_ve_yanki')

    def test_owner_choice_wins_and_empty_choice_means_general(self):
        klip = self.mk('Yeni klip', 'Video')
        finans = self.mk('Haftalık piyasa özeti', 'Araştırma')
        with atolye.database() as db:
            atelier_hierarchy.save_work_dna(db, {'work': finans, 'dna_id': 'ses_ve_yanki'})
            atelier_hierarchy.save_work_dna(db, {'work': klip, 'profile_key': ''})
        self.assertEqual(self.dna(finans)['dna_id'], 'ses_ve_yanki')   # elle seçim ezilmez
        self.assertEqual(self.dna(klip)['dna_id'], 'genel')            # "kalkan yok" artık Ses ve Yankı yazmaz

    def test_research_template_writes_no_series_constitution(self):
        self.assertFalse(atelier_hierarchy.PIPELINE_TEMPLATES['arastirma_tasari']['dna'])
        finans = self.mk('Haftalık piyasa özeti', 'Araştırma')
        with atolye.database() as db:
            row = dict(studio.work_row(db, finans))
            self.assertEqual(atelier_hierarchy._template_for_full('tüm süreci yürüt', row, db), 'arastirma_tasari')

    def test_ui_no_longer_offers_a_choice_that_saved_ses_ve_yanki(self):
        from pathlib import Path
        js = (Path(atolye.__file__).parent / 'web' / 'personal-studio.js').read_text(encoding='utf-8')
        self.assertNotIn("['','Özel kalkan yok']", js)
        self.assertIn('genel', atelier_hierarchy.CREATIVE_DNA)


class KonuKopusuTests(_Base):
    def talk(self, message, answer='Olur.'):
        with atolye.database() as db:
            db.execute('INSERT INTO meczup_conversation VALUES(?,?,?,?,?,?,?,?,?)',
                       (studio.identifier(), studio.identifier(), message, answer, 'local', '', 0, '',
                        datetime.now(timezone.utc).isoformat()))

    def choose(self, goal, **kw):
        with atolye.database() as db:
            return meczup_routing.choose_work(db, goal, **kw)

    def only_work(self, title, kind):
        with atolye.database() as db:
            db.execute('DELETE FROM works')
        return self.mk(title, kind)

    def test_single_art_work_does_not_swallow_unrelated_research(self):
        esik = self.only_work('Eşik', 'Video')
        picked = self.choose('Haftalık piyasa raporu için faiz verilerini araştır')
        self.assertEqual(picked['work'], '')
        self.assertEqual(picked['why'], meczup_routing.NAMED_WHY)
        # Aynı tek eser, süreklilik ya da sanat işinde yine seçilir.
        self.assertEqual(self.choose('Bu bölüm için kaynak araştır')['work'], esik)
        self.assertEqual(self.choose('kapak tasarla')['work'], esik)
        self.assertEqual(self.choose('müzik altlığını hazırla')['work'], esik)

    def test_recent_conversation_does_not_swallow_unrelated_research(self):
        esik = self.only_work('Eşik', 'Video')
        self.mk('Tecrit', 'Video')
        self.talk('Eşik’in finalini konuşalım')
        with atolye.database() as db:
            self.assertEqual(meczup_routing.conversation_work(db)['work'], esik)
        picked = self.choose('Haftalık piyasa raporu için faiz verilerini araştır')
        self.assertEqual((picked['work'], picked['source']), ('', 'new'))
        # Konuşmayla kelime paylaşan ya da süreklilik bildiren talimat yine o esere gider.
        self.assertEqual(self.choose('finalin kaynaklarını araştır')['work'], esik)
        self.assertEqual(self.choose('devam et, kaynak araştır')['work'], esik)
        self.assertEqual(self.choose('kapak hazırla')['work'], esik)

    def test_research_work_does_not_swallow_a_new_song(self):
        finans = self.only_work('Haftalık piyasa özeti', 'Araştırma')
        picked = self.choose('Yağmur üstüne yeni bir şarkı güftesi yaz')
        self.assertEqual(picked['work'], '')
        self.assertEqual(self.choose('Piyasa özetinin grafiklerini araştır')['work'], finans)

    def test_named_work_always_wins(self):
        esik = self.only_work('Eşik', 'Video')
        self.assertEqual(self.choose('Eşik için faiz verilerini araştır')['work'], esik)

    def test_short_goal_is_never_judged_a_break(self):
        esik = self.only_work('Eşik', 'Video')
        self.assertEqual(self.choose('araştır')['work'], esik)


if __name__ == '__main__':
    unittest.main()
