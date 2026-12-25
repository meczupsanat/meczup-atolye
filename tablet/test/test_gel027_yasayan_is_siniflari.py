"""GEL-027 C-Ek 1 (sahibin onayı, 15 Aralık 2026): yaşayan iş sınıfları ve konu kopuşu.

1. Seri anayasası türden ya da başlık kelimesinden değil, seriye aitlikten gelir ("şablonlara
   sıkıştırma atölyeyi", "tahminle de yürüsün"): Atölye aitliği seri bağından ya da seri kararının
   eseri adıyla anmasından kendisi bulur ve bağı kurar. Yalnız kavram benzerliği bağ kurmaz, sorulur.
   Bulamazsa sahip oluştururken seçer ya da sonradan bağlar. Başka her iş 'genel' ile başlar;
   sahibin elle seçtiği anayasa hiç ezilmez.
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

    def test_kind_or_title_alone_never_brings_series_rules(self):
        # Seri dışı yeni bir şarkı, klip, şiir ya da başka bir kitap da seri kurallarını almaz.
        for title, kind in (('Yeni klip', 'Video'), ('Gece şarkısı', 'Şarkı'), ('Şiir notları', 'Diğer'),
                            ('Başka bir kitap', 'Kitap'), ('Eski bir plak', 'Video')):
            self.assertEqual(self.dna(self.mk(title, kind))['dna_id'], 'genel', title)
        # Başlangıç kararı 17 "Barış Manço pilotu"nu adıyla anar: o eser seriye bu karar yüzünden bağlanır (B6).
        self.assertEqual(self.dna(self.mk('Barış Manço', 'Video'))['dna_id'], 'iz_ve_golge')
        self.assertEqual(self.dna(self.mk('Meczup — Bir Asıldan Arta Kalan', 'Kitap'))['dna_id'], 'muhurlu_kitap')

    def test_series_link_decides_for_any_kind(self):
        arastirma = self.mk('Kaynak dosyası', 'Araştırma')
        klip = self.mk('Yeni klip', 'Video')
        with atolye.database() as db:
            project_center.profile(db, {'work': arastirma, 'series': 'Ses ve Yankı'})
            project_center.profile(db, {'work': klip, 'series': 'İz ve Gölge'})
        self.assertEqual(self.dna(arastirma)['dna_id'], 'ses_ve_yanki')
        self.assertEqual(self.dna(klip)['dna_id'], 'iz_ve_golge')

    def test_series_chosen_at_creation(self):
        import memory_layers
        with atolye.database() as db:
            memory_layers.add_decision(db, {'scope_kind': 'series', 'scope_key': 'Ses ve Yankı', 'confirmed': True,
                                            'title': 'Görsel dünya', 'note': 'Amber lamba ve siluet.'})
        self.assertIn('Ses ve Yankı', self.fx.api('/api/eserler')['series_names'])
        work = self.fx.api('/api/eser', {'title': 'İç Çöküş', 'kind': 'Şarkı', 'rooms': ['Müzisyen'],
                                         'series': 'Ses ve Yankı'})['id']
        self.assertEqual(self.dna(work)['dna_id'], 'ses_ve_yanki')
        plain = self.fx.api('/api/eser', {'title': 'Başka şarkı', 'kind': 'Şarkı', 'rooms': ['Müzisyen']})['id']
        self.assertEqual(self.dna(plain)['dna_id'], 'genel')

    def test_owner_choice_wins_and_empty_choice_means_general(self):
        klip = self.mk('Yeni klip', 'Video')
        with atolye.database() as db:
            project_center.profile(db, {'work': klip, 'series': 'Ses ve Yankı'})
        finans = self.mk('Haftalık piyasa özeti', 'Araştırma')
        with atolye.database() as db:
            atelier_hierarchy.save_work_dna(db, {'work': finans, 'dna_id': 'ses_ve_yanki'})
            atelier_hierarchy.save_work_dna(db, {'work': klip, 'profile_key': ''})
        self.assertEqual(self.dna(finans)['dna_id'], 'ses_ve_yanki')   # elle seçim ezilmez
        self.assertEqual(self.dna(klip)['dna_id'], 'genel')            # "kalkan yok" artık Ses ve Yankı yazmaz

    def test_general_work_is_not_squeezed_into_a_template(self):
        self.assertFalse(atelier_hierarchy.PIPELINE_TEMPLATES['arastirma_tasari']['dna'])
        finans = self.mk('Haftalık piyasa özeti', 'Araştırma')
        with atolye.database() as db:
            row = dict(studio.work_row(db, finans))
            self.assertEqual(atelier_hierarchy._template_for_full('tüm süreci yürüt', row, db), '')
            plan = atelier_hierarchy.plan_rooms(db, row, 'Faiz verilerini uçtan uca yayına kadar hazırla')
        self.assertNotEqual(plan['mode'], 'template')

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

class SeriAitligiTahminiTests(_Base):
    def decide(self, series, title, note):
        import memory_layers
        with atolye.database() as db:
            memory_layers.add_decision(db, {'scope_kind': 'series', 'scope_key': series, 'confirmed': True,
                                            'title': title, 'note': note})

    def series_of(self, work):
        with atolye.database() as db:
            row = db.execute('SELECT series FROM project_profiles WHERE work=?', (work,)).fetchone()
        return (row['series'] if row else '') or ''

    def test_work_named_in_a_series_decision_is_inferred_and_linked(self):
        self.decide('Ses ve Yankı', 'Bölüm omurgası', 'Eşik, Tecrit, Kalan Ses bu serinin bölümleridir.')
        work = self.mk('Kalan Ses', 'Diğer')  # tür ne olursa olsun adı seriye bağlıyor
        self.assertEqual(self.dna(work)['dna_id'], 'ses_ve_yanki')
        self.assertEqual(self.series_of(work), 'Ses ve Yankı')  # bağ oluşturulur oluşturulmaz kuruldu

    def test_concept_overlap_alone_asks_instead_of_linking(self):
        import memory_unify
        self.decide('Ses ve Yankı', 'Görsel dünya', 'Yüzü görünmeyen siluet, amber lamba, lacivert oda.')
        work = self.mk('Siluet ve amber lamba denemesi', 'Video')
        self.assertEqual(self.dna(work)['dna_id'], 'genel')
        self.assertEqual(self.series_of(work), '')
        with atolye.database() as db:
            asked = [s for s in memory_unify.series_suggestions(db) if s['work'] == work]
        self.assertEqual([s['series'] for s in asked], ['Ses ve Yankı'])
        # Tek ortak kelime soru bile doğurmaz.
        other = self.mk('Lamba tamiri', 'Araştırma')
        with atolye.database() as db:
            self.assertFalse([s for s in memory_unify.series_suggestions(db) if s['work'] == other])

    def test_owner_answer_to_the_question_links_and_undo_holds(self):
        import memory_unify
        self.decide('Ses ve Yankı', 'Görsel dünya', 'Yüzü görünmeyen siluet, amber lamba, lacivert oda.')
        work = self.mk('Siluet ve amber lamba denemesi', 'Video')
        with atolye.database() as db:
            memory_unify.link_series(db, {'work': work, 'series': 'Ses ve Yankı', 'confirmed': True})
        self.assertEqual(self.dna(work)['dna_id'], 'ses_ve_yanki')
        with atolye.database() as db:
            memory_unify.unlink_series(db, {'work': work})
            memory_unify.auto_run(db)
        self.assertEqual(self.dna(work)['dna_id'], 'genel')  # geri alınan bağ kendiliğinden dönmez


if __name__ == '__main__':
    unittest.main()
