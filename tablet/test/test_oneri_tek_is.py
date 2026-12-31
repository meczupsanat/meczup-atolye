"""ADR-068: onaylanan öneri tek iş açar; eskiden kalan sahipsiz kopya kapanır. Yarıda kesilen cevap geniş sınırla bir kez kendiliğinden denenir."""
import json
import sqlite3
import unittest
import uuid
from datetime import datetime, timezone

import atolye
import model_usage
import source_research
import test_workflow_operations as fixtures
from deneme_duzeni import Atolye

YAZI = 'Kütüphanenin önünde nöbet tutan gençler geceyi türkülerle geçirdi. ' * 60


def oneri(db, **ek):
    names = [c[1] for c in db.execute('PRAGMA table_info(trend_project_pitches)')]
    row = {'id': uuid.uuid4().hex, 'room': 'Tasarı', 'agent': 'Araştırmacı', 'signal_key': uuid.uuid4().hex, 'state': 'pending',
           'title': 'Bağımsız öneri (Araştırmacı): Köy Kütüphanesi Nöbeti', 'source_says': 'Gençler nöbette.', 'commentary': 'Dayanışma örneği.',
           'option_a': 'Kısa dosya.', 'option_b': 'Beklet.', 'source_urls': '["https://example.org/h"]', 'pros': '[]', 'cons': '[]',
           'estimated_cost_micros': 0, 'created': datetime.now(timezone.utc).isoformat(timespec='microseconds'), **ek}
    db.execute(f"INSERT INTO trend_project_pitches({','.join(names)}) VALUES({','.join('?' * len(names))})", [row.get(n, '') for n in names])
    return row['id']


class TekIs(unittest.TestCase):
    def test_onaylanan_oneri_tek_is_acar(self):
        for yol, ek in (('/api/trend-radar-islem', {'action': 'decide', 'work': '', 'create_job': True, 'confirmed': True, 'launch_chain': True}),
                        ('/api/telefon-karar', {'kind': 'research_pitch'})):
            with self.subTest(yol), Atolye() as a:
                a.api('/api/bugun')
                db = sqlite3.connect(a.data / 'atolye.sqlite3', timeout=20)
                with db:
                    pid = oneri(db)
                db.close()
                a.api(yol, {'id': pid, 'decision': 'approved', **ek})
                self.assertTrue(a.bekle(lambda: a.oku("SELECT 1 FROM hierarchy_chains WHERE state='awaiting_owner_approval'"), 60))
                self.assertEqual([r[0] for r in a.oku('SELECT state FROM company_jobs')], ['Onay bekliyor'])
                self.assertEqual([i['lane'] for i in a.api('/api/bugun')['items']], ['approval'])


class Kayitlar(unittest.TestCase):
    def setUp(self):
        self.fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(self.fx.doCleanups)

    def test_is_baslayamazsa_oneri_karar_bekler(self):
        with atolye.database() as db:
            pid = oneri(db)
        eski, atolye.atelier_hierarchy.launch_chain = atolye.atelier_hierarchy.launch_chain, self.patlat
        try:
            with self.assertRaises(Exception):
                self.fx.api('/api/trend-radar-islem', {'action': 'decide', 'work': '', 'id': pid, 'decision': 'approved',
                                                       'create_job': True, 'confirmed': True, 'launch_chain': True})
        finally:
            atolye.atelier_hierarchy.launch_chain = eski
        with atolye.database() as db:
            self.assertEqual(db.execute('SELECT state FROM trend_project_pitches WHERE id=?', (pid,)).fetchone()[0], 'pending')

    @staticmethod
    def patlat(*_, **__):
        raise ValueError('Oda şu an iş alamıyor.')

    def test_eski_kopya_kapanir_gercek_is_kalir(self):
        import company_ops
        with atolye.database() as db:
            now = datetime.now(timezone.utc).isoformat(timespec='microseconds')
            jobs = {}
            for ad, zincir in (('kopya', True), ('tek', False)):
                work = source_research._new_research_work(db, {'title': ad, 'room': 'Tasarı'})
                jobs[ad] = company_ops.make_job(db, {'work': work, 'room': 'Tasarı', 'agent': 'Araştırmacı', 'title': ad, 'brief': 'x',
                                                     'review_criteria': 'x', 'route': 'meczup', 'explicit_room': True})
                oneri(db, work=work, state='approved', job=jobs[ad], decided=now, title=ad)
                if zincir:
                    db.execute("INSERT INTO hierarchy_chains(run,work,goal,entry_route,entry_target,state,created,updated) VALUES('r',?,'g','room','Tasarı','approved',?,?)", (work, now, now))
            source_research.initialize(db)
            state = {ad: db.execute('SELECT state FROM company_jobs WHERE id=?', (j,)).fetchone()[0] for ad, j in jobs.items()}
        self.assertEqual(state, {'kopya': 'Geri alındı', 'tek': 'Açık'})


class YaridaKesilen(unittest.TestCase):
    def test_genis_sinirla_bir_kez_kendisi_dener(self):
        with Atolye() as a:  # yalnız ücretsiz anahtar
            a.gemini.metin = lambda _: YAZI
            a.gemini.dusunce = lambda p: model_usage.OUTPUT_LIMIT - 100 if 'ajanısın' in p[:400] else 0
            _, _, geldi = a.ver('Kütüphane nöbeti üzerine kısa bir yazı yaz')
            self.assertTrue(geldi)
            self.assertIn(YAZI.strip()[-40:], a.oku('SELECT text FROM chain_results ORDER BY created DESC')[0][0])
            self.assertEqual(a.oku("SELECT COUNT(*) FROM personal_runs WHERE state='blocked'"), [(0,)])

    def test_genis_sinira_da_sigmazsa_ucuncu_kez_denenmez(self):
        with Atolye() as a:
            a.gemini.dusunce = lambda p: 60000 if 'ajanısın' in p[:400] else 0
            a.ver('Kütüphane nöbeti üzerine kısa bir yazı yaz', 1)
            self.assertTrue(a.bekle(lambda: a.oku("SELECT 1 FROM personal_runs WHERE state='blocked'"), 40))
            istem = [c['prompt'] for c in a.gemini.calls if 'ajanısın' in c['prompt'][:400]]
            self.assertEqual(max(istem.count(p) for p in istem), 2)

    def test_yeniden_dene_ilk_dokunusta_surdurur(self):
        with Atolye() as a:
            a.gemini.dusunce = lambda p: 60000 if 'ajanısın' in p[:400] else 0
            a.ver('Kütüphane nöbeti üzerine kısa bir yazı yaz', 1)
            self.assertTrue(a.bekle(lambda: a.oku("SELECT 1 FROM personal_runs WHERE state='blocked'"), 40))
            self.assertEqual({j['state'] for j in a.api('/api/atolye')['agentJobs'] if j['active']}, {'Durdu'})
            a.gemini.dusunce = None
            a.api('/api/hiyerarsi-islem', {'action': 'stopped_retry', 'run': a.oku('SELECT id FROM personal_runs')[0][0]})
            self.assertTrue(a.bekle(lambda: a.oku("SELECT 1 FROM hierarchy_chains WHERE state='awaiting_owner_approval'"), 60),
                            a.oku('SELECT state,error FROM personal_runs'))


class UcretliYokken(unittest.TestCase):
    def test_elle_secilen_pro_beklemez_ucretsizle_yurur(self):
        import model_catalog
        with Atolye() as a:
            a.gemini.tepki = lambda model: (0, 429 if model_catalog.paid_only(model) else 200)  # ücretsiz anahtarda Pro yok
            work = a.eser('Sessiz liman')
            a.api('/api/hiyerarsi-islem', {'action': 'launch', 'route': 'room', 'room': 'Redaktör', 'agent': 'Yazar', 'work': work, 'title': 'Sessiz liman',
                                           'instruction': 'Sessiz liman üzerine yaz', 'brief': 'x', 'model_choice': 'gemini-3.1-pro', 'request_id': 'pro1'})
            self.assertTrue(a.bekle(lambda: a.oku("SELECT 1 FROM hierarchy_chains WHERE state='awaiting_owner_approval'"), 60))
            self.assertEqual([c['model'] for c in a.gemini.calls if model_catalog.paid_only(c['model'])], [])


if __name__ == '__main__':
    unittest.main()
