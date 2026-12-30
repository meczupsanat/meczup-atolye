"""S14 — Rues orkestra döngüsü ana akışta.

recommend_for_prompt, E×R doğrulama matrisi, 5 satırlık rapor ve DEVİR özeti
her işin yaşam döngüsüne kendiliğinden bağlanır (0 token); panel yalnız inceler.
"""
import json
import unittest
from unittest.mock import patch

import atelier_hierarchy
import atolye
from sahte_model import setUpModule, tearDownModule  # noqa: F401 · L4: zincir mekaniği sahte modelle
import company_ops
import memory_layers
import orchestra_lifecycle
import orchestra_ops
import personal_runtime
import test_workflow_operations as fixtures
import workspace_tools as studio
from test_gel025_persistent_and_multiaccount import _reset_atolye_globals


def _drive(worker, limit=12):
    last = None
    for _ in range(limit):
        last = personal_runtime.cycle(atolye.database, atolye.asset_root(), worker=worker)
        if isinstance(last, dict) and last.get('kind') in ('idle', 'awaiting_owner_approval', 'blocked'):
            break
    return last


class S14OrchestraLifecycleTest(unittest.TestCase):
    def setUp(self):
        _reset_atolye_globals()
        self.fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(_reset_atolye_globals)
        self.addCleanup(self.fx.doCleanups)
        self.work = self.fx.work

    # --- 0-token sezgiler -------------------------------------------------

    def test_recommendation_matches_word_starts_not_substrings(self):
        tier = lambda text: orchestra_ops.recommend_for_prompt(None, text)['tier']
        # Önceden "paragraf", "aparat", "yetkin" Güçlü; "tarafından" Ucuz çıkıyordu.
        self.assertEqual(tier('Bu paragrafı akıcı hale getir ve yeni sahne kur'), 'standard')
        self.assertEqual(tier('Aparat ve kamera planı'), 'standard')
        self.assertEqual(tier('Yetkin bir anlatımla hikâye yaz'), 'standard')
        self.assertEqual(tier('Meczup tarafından yazılan şiire klip fikri üret'), 'standard')
        # Gerçek anahtarlar hâlâ yakalanır.
        self.assertEqual(tier('Reklam için para harcama planı'), 'strong')
        self.assertEqual(tier('Kullanıcı yetkisi kontrolü'), 'strong')
        self.assertEqual(tier('Kaynakları tara'), 'cheap')

    def test_risk_r3_for_s2_classes_r1_for_mechanical_r2_otherwise(self):
        with atolye.database() as db:
            r3 = orchestra_lifecycle.assess_risk(db, 'Cover şarkı için telif kontrolü yap', work=self.work)
            r1 = orchestra_lifecycle.assess_risk(db, 'Bu listeyi kısaca özetle', work=self.work)
            r2 = orchestra_lifecycle.assess_risk(db, 'Gece sahnesi için ışık planı hazırla', work=self.work)
            person = orchestra_lifecycle.assess_risk(db, 'Ahmet Kaya üslubunda sakin aranjman', work=self.work)
        self.assertEqual(r3['risk'], 'R3')
        self.assertIn('Başka eser / telifli malzeme', [r['label'] for r in r3['reasons']])
        self.assertEqual(r1['risk'], 'R1')
        self.assertEqual(r2['risk'], 'R2')
        # Gerçek kişi kuralı kamuya açık paylaşım içindir; iç üretimde riski yükseltmez.
        self.assertEqual(person['risk'], 'R2')

    # --- Meczup zinciri: plan → doğrulama → rapor → devir ------------------

    def test_chain_gets_plan_cell_reviewer_brief_and_handoff_automatically(self):
        launched = self.fx.api('/api/hiyerarsi-islem', {
            'action': 'launch', 'work': self.work, 'route': 'room', 'room': 'Müzisyen',
            'goal': 'Cover şarkı için telif kontrolü yapıp sakin akustik aranjman hazırla.',
        })
        stage = launched['stages'][0]
        self.assertEqual(stage['orchestra']['risk'], 'R3')
        self.assertEqual(stage['orchestra']['environment'], 'E2')  # tek aşama sahibe gider
        self.assertEqual(stage['orchestra']['reviewer_tier'], 'strong')
        self.assertEqual(stage['orchestra']['tokens'], 0)

        result = _drive('s14-chain')
        self.assertEqual(result['kind'], 'awaiting_owner_approval')
        with atolye.database() as db:
            kinds = [r['kind'] for r in db.execute(
                'SELECT kind FROM hierarchy_events WHERE run=? ORDER BY sequence', (launched['id'],))]
            self.assertIn('orchestra_plan', kinds)
            self.assertIn('verification_cell', kinds)
            review = orchestra_ops.list_reviews(db, self.work)[0]
            self.assertEqual((review['environment'], review['risk'], review['reviewer_tier']), ('E2', 'R3', 'strong'))
            chain = db.execute('SELECT final_summary FROM hierarchy_chains WHERE run=?', (launched['id'],)).fetchone()
            self.assertTrue(chain['final_summary'].startswith('Ne oldu: 1 aşama tamamlandı'))
            self.assertIn('Sıradaki adım:', chain['final_summary'])
            brief = orchestra_lifecycle.latest(db, 'run', launched['id'], 'brief')
            self.assertLessEqual(len(brief['lines']), 5)
            handoff = orchestra_lifecycle.latest(db, 'work', self.work, 'handoff')
            self.assertEqual(handoff['reason'], 'Son onay paketi hazır')
            self.assertIn('DEVİR ÖZETİ', handoff['markdown'])

        listed = self.fx.api(f'/api/hiyerarsi?work={self.work}')
        chain = next(c for c in listed['chains'] if c['id'] == launched['id'])
        self.assertEqual(chain['orchestra']['plan'][0]['risk'], 'R3')
        self.assertTrue(chain['owner_package']['brief'][0].startswith('Ne oldu:'))

        panel = self.fx.api(f'/api/orkestra?work={self.work}')
        kinds = {r['kind'] for r in panel['lifecycle']['records']}
        self.assertTrue({'plan', 'verify', 'brief'} <= kinds)
        self.assertIn('DEVİR ÖZETİ', panel['lifecycle']['handoff']['markdown'])

        # Sahip onayı DEVİR özetini kendiliğinden yeniler.
        self.fx.api('/api/hiyerarsi-islem', {'action': 'decide', 'run': launched['id'],
                                            'decision': 'approve', 'confirmed': True})
        with atolye.database() as db:
            self.assertEqual(orchestra_lifecycle.latest(db, 'work', self.work, 'handoff')['reason'], 'Zincir onaylandı')

    def test_intermediate_stage_uses_e1_and_its_blocker_reaches_the_owner_brief(self):
        launched = self.fx.api('/api/hiyerarsi-islem', {
            'action': 'launch', 'work': self.work, 'route': 'meczup',
            'goal': 'Eşik için müzik, kurgu ve sosyal paylaşım planı hazırla.',
        })
        stages = launched['stages']
        self.assertGreaterEqual(len(stages), 2)
        self.assertEqual([s['orchestra']['environment'] for s in stages],
                         ['E1'] * (len(stages) - 1) + ['E2'])
        _drive('s14-multi', limit=40)
        with atolye.database() as db:
            envs = {r['environment'] for r in orchestra_ops.list_reviews(db, self.work)}
            self.assertEqual(envs, {'E1', 'E2'})
            # Ara aşamada bir DUZELT uyarısı kalmışsa son rapor onu taşır ve B'yi önerir.
            first_job = db.execute(
                """SELECT s.job, s.room FROM autonomous_goal_steps s JOIN personal_runs r ON r.goal=s.goal
                   WHERE r.id=? ORDER BY s.position LIMIT 1""", (launched['id'],)).fetchone()
            latest = company_ops.latest_delivery(db, first_job['job'])
            orchestra_ops.record_structured_review(db, {
                'work': self.work, 'job': first_job['job'], 'version': latest['version'],
                'producer': 'Ajan', 'reviewer': 'Meczup Denetçisi', 'environment': 'E1', 'risk': 'R3',
                'karar': 'DUZELT', 'engeller': ['Fısıltı vokal Ses ve Yankı kararına aykırı'],
            })
            brief = orchestra_lifecycle.final_brief(
                db, run=launched['id'], work=self.work, revision=1,
                room_names={}, stage_count=len(stages))
        self.assertIn('bağımsız denetçi uyarısı', brief['lines'][0])
        self.assertIn('Önerim B', brief['lines'][2])
        self.assertTrue(any(line.startswith('Denetim:') and 'Fısıltı' in line for line in brief['lines']))

    def test_blocked_chain_gets_five_line_report_and_devir_snapshot(self):
        launched = self.fx.api('/api/hiyerarsi-islem', {
            'action': 'launch', 'work': self.work, 'route': 'room', 'room': 'Müzisyen',
            'goal': 'Sakin akustik gitar ve piyano aranjmanı hazırla.',
        })
        with patch.object(atelier_hierarchy, 'local_specialist_synthesis',
                          side_effect=ValueError('Kaynak dosya okunamadı')):
            result = _drive('s14-blocked')
        self.assertEqual(result['kind'], 'blocked')
        with atolye.database() as db:
            report = orchestra_lifecycle.latest(db, 'run', launched['id'], 'blocked')
            self.assertIn('durdu: Kaynak dosya okunamadı', report['lines'][0])
            self.assertTrue(report['lines'][1].startswith('Sıradaki adım:'))
            self.assertEqual(orchestra_lifecycle.latest(db, 'work', self.work, 'handoff')['reason'], 'Çalışma durdu')
        chain = next(c for c in self.fx.api(f'/api/hiyerarsi?work={self.work}')['chains'] if c['id'] == launched['id'])
        self.assertIn('Kaynak dosya okunamadı', chain['orchestra']['blocked']['lines'][0])

    # --- Zincir dışı oda işi --------------------------------------------

    def test_standalone_room_job_gets_plan_and_independent_review_on_delivery(self):
        with atolye.database() as db:
            job = company_ops.make_job(db, {
                'work': self.work, 'room': 'Kurgu', 'agent': 'Video Kurgucusu',
                'title': 'Anma günü kısa kurgusu', 'brief': 'Deprem anma günü için sade kurgu',
            })
            plan = orchestra_lifecycle.latest(db, 'job', job, 'plan')
            self.assertEqual(plan['risk'], 'R3')
            self.assertIn('Acı gündem', plan['reasons'])
            company_ops.delivery_action(db, {'job': job, 'version': 0, 'action': 'deliver',
                                             'note': 'Sade, siyah zeminli kurgu taslağı.'}, atolye.asset_root())
            reviews = orchestra_ops.list_reviews(db, self.work, job)
            self.assertEqual(len(reviews), 1)
            self.assertEqual((reviews[0]['environment'], reviews[0]['risk'], reviews[0]['karar']), ('E2', 'R3', 'ONAY'))
            event = db.execute("SELECT note FROM company_events WHERE subject=? AND action='Onay bekliyor'",
                               (job,)).fetchone()
            self.assertIn('Denetim ONAY (E2×R3)', event['note'])
            # Aynı sürüm ikinci kez denetlenmez.
            self.assertIsNone(orchestra_lifecycle.review_standalone_delivery(
                db, atolye.asset_root(), db.execute('SELECT * FROM company_jobs WHERE id=?', (job,)).fetchone(), 1))

    # --- ES-02: radar bulgusu Esin Atlası'na kendiliğinden bağlanır -------

    def test_radar_finding_links_to_atlas_as_unread_source_and_draft_atom(self):
        import character_engine
        rss = """<rss><channel><item><guid>s14-radar-1</guid>
          <title>Akustik gitar kayitlarinda yeni oda mikrofonu yaklasimi</title>
          <link>https://example.org/akustik-mikrofon</link>
          <description>Tek mikrofonla oda sesi kaydi one cikiyor; Eşik gibi kisa videolarda da kullaniliyor.</description></item></channel></rss>""".encode('utf-8')
        # M5: bulgu yalnız adı geçen esere bağlanır (burada "Eşik").
        for _ in range(2):  # ikinci tarama aynı bulguyu çoğaltmaz
            character_engine.deep_research_for_room(atolye.database, 'Müzisyen', 'Akustik gitar kaydı',
                                                    fetcher=lambda _url: rss)
        with atolye.database() as db:
            sources = db.execute("SELECT * FROM inspiration_sources WHERE url='https://example.org/akustik-mikrofon'").fetchall()
            self.assertEqual(len(sources), 1)
            self.assertEqual(sources[0]['access_state'], 'link_only')
            self.assertIn('Radar özeti (RSS, okunmadı)', sources[0]['evidence'])
            atoms = db.execute('SELECT * FROM inspiration_atoms WHERE source=?', (sources[0]['id'],)).fetchall()
            self.assertEqual(len(atoms), 1)
            self.assertEqual((atoms[0]['state'], atoms[0]['locator']), ('draft', 'radar'))
            self.assertIn('kaynak okunmadan karar verilmez', atoms[0]['risk'])

    # --- DEVİR özeti kapsamlı kararları okur -----------------------------

    def test_handoff_reads_scoped_decisions_and_skips_moved_legacy_notes(self):
        with atolye.database() as db:
            memory_layers.add_decision(db, {
                'confirmed': True, 'scope_kind': 'work', 'scope_key': self.work,
                'title': 'KAPSAMLI_KARAR: Eşik gece sahnesinde kalır', 'note': 'Bütün sahneler gece.',
            })
            legacy = studio.identifier()
            db.execute('INSERT INTO memory VALUES(?,?,?,?,?,?,?,?,?,?)',
                       (legacy, self.work, 'Kurgu', 'Video Kurgucusu', 'Karar',
                        'TASINMIS_NOT: eski karar', None, 'test', '', studio.stamp()))
            db.execute("INSERT INTO memory_legacy_reviews VALUES(?,?,?,?)", (legacy, 'moved', 'x', studio.stamp()))
            brief = orchestra_ops.handoff_brief(db, self.work)
        notes = [d['note'] for d in brief['decisions']]
        self.assertTrue(any('KAPSAMLI_KARAR' in n for n in notes))
        self.assertFalse(any('TASINMIS_NOT' in n for n in notes))
        self.assertIn('KAPSAMLI_KARAR', brief['markdown'])


if __name__ == '__main__':
    unittest.main()
