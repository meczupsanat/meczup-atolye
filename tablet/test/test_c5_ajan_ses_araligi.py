"""c5 kusuru (sahip, 9 Aralık 2026): sahip Kurgu işinin ses aralığını sabitlediyse ajanın otomatik teslimi
düşmesin — teslimi Atölye kendisi doğrular (sabit ses dosyası/sürümü yerinde, çıktı sesin kendisi değil,
başka bir aralığa bağlı değil). Sahibin elle teslimi ve dışarıdan gelen istek eskisi gibi açık onay ister."""
import hashlib
import unittest

import atolye
import company_ops
import delivery_lineage
import test_gel020 as g
from kurgu01_sample import sample_wave


class AgentDeliveryVerifiesPinnedClip(g.IntegratedProductionTest):
    def pinned_edit_job(self):
        approved, goal = self.attach()
        audio = sample_wave()
        asset = self.plan.fx.asset('izinli.wav', audio)
        self.api('/api/ekip-teslim', {'job': approved['id'], 'version': 0, 'action': 'deliver', 'asset': asset,
                                     'note': 'İzinli ses seçimi.'})
        self.review(approved['id'], 1, source_clip={'job': approved['id'], 'version': 1, 'asset': asset,
                    'digest': hashlib.sha256(audio).hexdigest(), 'start_ms': 3000, 'end_ms': 15000})
        second = self.goal('sync_plan', id=goal)['steps'][1]['job']
        self.assertTrue(self.plan.fx.details(second)['source_clip'])
        return second, asset

    def deliver(self, job, asset, **kw):
        with atolye.database() as db:
            return company_ops.delivery_action(db, {'job': job, 'version': 0, 'action': 'deliver', 'asset': asset,
                                                    'note': 'Ajan teslimi.'}, atolye.asset_root(), **kw)

    def test_agent_delivery_passes_and_records_lineage(self):
        job, _ = self.pinned_edit_job()
        report = self.plan.fx.asset('meczup-calisma-sonucu.json', b'{"ok": true}')
        extra = self.plan.fx.asset('kurgu-plani.md', b'# plan')
        self.deliver(job, report, auto=True, outputs=[extra])
        with atolye.database() as db:
            evidence = delivery_lineage.delivery_clip(db, job, 1)
            clip = delivery_lineage.job_clip(db, job)
            bound = {r[0] for r in db.execute('SELECT asset FROM asset_source_clips')}
        self.assertEqual(evidence['source_clip'], clip)
        self.assertTrue({report, extra} <= bound)
        self.review(job, 1)  # onay: kaynak bağı kanıtı tutarlı

    def test_agent_cannot_deliver_the_pinned_audio_itself(self):
        job, audio = self.pinned_edit_job()
        with self.assertRaisesRegex(ValueError, 'sabit sesin kendisi'):
            self.deliver(job, audio, auto=True)

    def test_owner_and_api_still_need_explicit_confirmation(self):
        job, _ = self.pinned_edit_job()
        report = self.plan.fx.asset('rapor.json', b'{}')
        with self.assertRaisesRegex(ValueError, 'sabit ses sürümü ve aralığıyla'):
            self.deliver(job, report)
        self.reject('/api/ekip-teslim', {'job': job, 'version': 0, 'action': 'deliver', 'asset': report,
                                        'note': 'x', 'auto': True})


for _name in [n for n in dir(g.IntegratedProductionTest) if n.startswith('test_')]:
    setattr(AgentDeliveryVerifiesPinnedClip, _name, None)
del _name


if __name__ == '__main__':
    unittest.main()
