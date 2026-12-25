"""GEL-025 tests (K1, K4, K13):
- K4 3-tier autonomy classification (Layer 1 auto, Layer 2 budget cap + overrun escalation, Layer 3 always owner)
- K4 Layer-1 direct Meczup chat without HMAC friction (while legacy preview/HMAC still enforced when k4_direct omitted)
- K4 Ek B rule-based Meczup approval for routine actions vs political/sensitive routed to owner without ban
- K4 once-per-work unpublished poem AI toggle & K13 sealed-book full-poem leak guard
- K1 hybrid supervision (single-room direct return + Meczup CC; mid-flight escalate_to_meczup)
- K4 Ek A single publish + schedule approval in decide_owner_package
"""
import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

import atolye
from sahte_model import setUpModule, tearDownModule  # noqa: F401 · L4: zincir mekaniği sahte modelle
import autonomy_policy
import workspace_tools as studio
import personal_runtime
import test_workflow_operations as fixtures
from test_gel022 import identity


from test_gel025_persistent_and_multiaccount import _reset_atolye_globals


class Gel025AutonomyAndK1Tests(unittest.TestCase):
    def setUp(self):
        _reset_atolye_globals()
        self.fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(_reset_atolye_globals)
        self.addCleanup(self.fx.doCleanups)
        self.work = self.fx.api('/api/eser', {
            'title': 'Meczup Şiir Kitabı',
            'kind': 'Kitap',
            'rooms': ['Redaktör', 'Müzisyen', 'Kurgu', 'social', 'Tasarı'],
        })['id']

    def test_k4_three_tier_classification_and_budget_cap_enforcement(self):
        # Update K4 policy via API
        res = self.fx.api('/api/otonomi-kurallari', {
            'action': 'policy',
            'layer1_auto': True,
            'layer2_monthly_cap_micros': 5_000_000,  # $5.00
            'layer2_work_cap_micros': 2_000_000,     # $2.00
            'auto_reply_routine_comments': True,
            'auto_publish_routine_posts': True,
            'require_owner_political_sensitive': True,
            'single_publish_schedule_approval': True,
        })
        pol = res['policy']
        self.assertEqual(pol['layer2_monthly_cap_micros'], 5_000_000)

        with atolye.database() as db:
            # Tier 1: internal chat / local 2.5D video
            t1 = autonomy_policy.classify_action(db, 'chat')
            self.assertEqual(t1['tier'], 1)
            self.assertEqual(t1['decision'], 'auto')

            # Tier 2 within budget cap -> auto
            t2_ok = autonomy_policy.classify_action(db, 'paid_model_call', work=self.work, cost_micros=500_000)
            self.assertEqual(t2_ok['tier'], 2)
            self.assertEqual(t2_ok['decision'], 'auto')

            # L5 (soru 7): eser başı tavan kalktı; yalnız aylık tavan aşılınca sahip onayı.
            t2_work = autonomy_policy.classify_action(db, 'paid_model_call', work=self.work, cost_micros=2_500_000)
            self.assertEqual(t2_work['tier'], 2)
            t2_over = autonomy_policy.classify_action(db, 'paid_model_call', work=self.work, cost_micros=5_500_000)
            self.assertEqual(t2_over['tier'], 3)
            self.assertEqual(t2_over['decision'], 'owner_required')

            # Tier 3: artwork publication, sponsorship email, paid Suno/Flow, sealed book delete -> ALWAYS owner
            for kind in ('artwork_publish', 'external_email', 'paid_external_generation', 'sealed_book_edit'):
                t3 = autonomy_policy.classify_action(db, kind, work=self.work)
                self.assertEqual(t3['tier'], 3)
                self.assertEqual(t3['decision'], 'owner_required')

            # 6v: Suno üretimi kredi içinde onaysız (Katman 2); kuralı suno_music.gate verir.
            suno = autonomy_policy.classify_action(db, 'suno_generation', work=self.work)
            self.assertEqual((suno['tier'], suno['decision']), (2, 'auto'))

            # K4 Ek B: Routine comment -> Meczup approves; Political/Sensitive -> NEVER banned, routed to owner!
            routine = autonomy_policy.classify_action(db, 'routine_comment_reply', text='Çok güzel olmuş, emeğinize sağlık!', din='yok')
            self.assertEqual(routine['decision'], 'meczup_approved')
            # A8: yanıta bakılmadıysa rutin olsa da sahibe gelir.
            self.assertEqual(autonomy_policy.classify_action(
                db, 'routine_comment_reply', text='Çok güzel olmuş, emeğinize sağlık!')['decision'], 'owner_required')

            political = autonomy_policy.classify_action(db, 'routine_social_post', text='Seçim gündemi ve meclis tartışmaları üzerine notlar.')
            self.assertEqual(political['sensitivity'], 'sensitive')
            self.assertEqual(political['decision'], 'owner_required')

    def test_k4_direct_meczup_chat_without_hmac_and_legacy_hmac_preserved(self):
        atolye.API_KEY = 'AIza-direct-chat-test'
        atolye.GEMINI_CATALOG = {'gemini-3.1-pro-preview', 'gemini-3.8-flash', 'gemini-4-hydrogen'}
        calls = []

        def fake_gemini(model, prompt, *args, **kwargs):
            calls.append(model)
            return 'Doğrudan K4 Katman 1 yanıtı geldi.'

        with patch.object(atolye, 'ask_gemini', side_effect=fake_gemini):
            # 1. K4 direct chat succeeds in 1 call; S27: serbest sohbet ücretsiz katmanda Hydrogen.
            direct = self.fx.api('/api/meczup-sohbet', {
                'mode': 'gemini',
                'message': 'Merhaba Meczup, bugün Eşik üzerine konuşalım.',
                'include_shared': False,
                'k4_direct': True,
                'request_id': identity(),
            })
            self.assertIn('Doğrudan K4 Katman 1', direct['reply'])
            self.assertEqual(calls, ['gemini-4-hydrogen'])
            # Sohbette elle seçilen model (ör. Carbon değil, kataloğdaki Pro) aynen kullanılır.
            # L5 (Ö47): Pro ücretli anahtarla çalışır; anahtar yokken sohbet ücretsiz modelle sürer (429 yerine).
            self.fx.api('/api/meczup-sohbet', {
                'mode': 'gemini', 'model': 'gemini-3.1-pro-preview',
                'message': 'Bu ciddi bir konu, düşünerek yanıtla.', 'include_shared': False,
                'k4_direct': True, 'request_id': identity(),
            })
            self.assertEqual(calls[-1], 'gemini-4-hydrogen')
            with patch.object(atolye, 'API_KEY_PAID', 'paid-key'):
                self.fx.api('/api/meczup-sohbet', {
                    'mode': 'gemini', 'model': 'gemini-3.1-pro-preview',
                    'message': 'Bu ciddi bir konu, düşünerek yanıtla.', 'include_shared': False,
                    'k4_direct': True, 'request_id': identity(),
                })
            self.assertEqual(calls[-1], 'gemini-3.1-pro-preview')

            # 2. Legacy call WITHOUT k4_direct still rejects missing consent/HMAC!
            self.fx.rejected('/api/meczup-sohbet', {
                'mode': 'gemini',
                'model': 'hafif',
                'message': 'Onaysız çağrı reddedilmeli.',
                'include_shared': False,
                'request_id': identity(),
            })

    def test_k4_work_poem_toggle_and_k13_sealed_book_leak_guard(self):
        # 3 Aralık kitap kuralı: adı kitapla ilgili eser tam metni görür (yalnız ücretli kanal),
        # kamuya açık metinde dize sınırı sürer. A9: koruma eserin adına değil, içindeki metne bakar.
        info = self.fx.api('/api/otonomi-kurallari?work=' + self.work)
        self.assertFalse(info['work_permission']['paid_channel_only'])
        with atolye.database() as db:
            db.execute('''INSERT INTO document_versions(work,version,title,body,source,author,state,review,files,created)
                          VALUES (?,1,'Son hal',?,'{}','Meczup','Düzenleme','','[]',?)''',
                       (self.work, 'Gece iner pencereme ağır ağır\nEşikte bekler eski bir gölge', studio.stamp()))
        info = self.fx.api('/api/otonomi-kurallari?work=' + self.work)
        self.assertTrue(info['work_permission']['allow_full_text_ai'])
        self.assertTrue(info['work_permission']['sealed_book_shield'])
        self.assertTrue(info['work_permission']['paid_channel_only'])
        self.assertEqual(info['work_permission']['source'], 'auto')
        self.assertFalse(info['book_channel_ready'])

        # Owner toggles once-per-work AI full-text permission to True
        updated = self.fx.api('/api/otonomi-kurallari', {
            'action': 'work_permission',
            'work': self.work,
            'allow_full_text_ai': True,
            'sealed_book_shield': True,
            'max_public_excerpt_lines': 4,
        })
        self.assertTrue(updated['work_permission']['allow_full_text_ai'])
        self.assertEqual(updated['work_permission']['max_public_excerpt_lines'], 4)

        full_poem = '\n'.join([
            'Gece iner pencereme ağır ağır',
            'Eşikte bekler eski bir gölge',
            'Lambanın amberi duvarda titrer',
            'Sözler susar ama yürek anlatır',
            'Yolun sonunda yeniden başlar gece',
            'Kitabın mührü saklar tüm dizeleri',
        ])

        # Short excerpt (2 lines) passes K13 shield!
        ok_check = self.fx.api('/api/otonomi-kurallari', {
            'action': 'check_leak',
            'work': self.work,
            'text': 'Eşikte bekler eski bir gölge\nLambanın amberi duvarda titrer',
        })
        self.assertFalse(ok_check['blocked'])

        # Full poem (6 lines > 4 max_public_excerpt_lines) is BLOCKED by K13 shield!
        leak_check = self.fx.api('/api/otonomi-kurallari', {
            'action': 'check_leak',
            'work': self.work,
            'text': full_poem,
        })
        self.assertTrue(leak_check['blocked'])

    def test_k1_hybrid_direct_room_escalation_and_k4_single_publish_schedule(self):
        # Register a primary X account so scheduling works cleanly
        self.fx.api('/api/sosyal-hesaplar', {
            'action': 'save', 'provider': 'x', 'account_id': 'x_k4_1',
            'label': 'Meczup X', 'handle': '@meczupsanat', 'is_primary': True,
            'access_token': 'x-tok-k4', 'expires_in': 3600,
        })

        # 1. Single-room direct dispatch -> Room supervises directly + Meczup CC (K1)
        direct = self.fx.api('/api/hiyerarsi-islem', {
            'action': 'launch',
            'work': self.work,
            'route': 'room',
            'room': 'Redaktör',
            'title': 'Kısa Dize Redaksiyonu',
            'instruction': 'İki dizenin vezin ve imla bütünlüğünü gözden geçir.',
            'request_id': identity(),
        })
        self.assertEqual(direct['supervisor'], 'Yazı Atölyesi')
        self.assertTrue(direct['meczup_cc'])

        # Run the single-room stage to awaiting_owner
        for _ in range(8):
            step = personal_runtime.cycle(atolye.database, atolye.asset_root(), worker='test-k1')
            if isinstance(step, dict) and step.get('kind') == 'idle':
                break

        # 2. Mid-flight handoff to another room auto-escalates supervisor to Meczup (K1)!
        escalated = self.fx.api('/api/hiyerarsi-islem', {
            'action': 'escalate',
            'work': self.work,
            'chain': direct['id'],
            'next_room': 'Müzisyen',
            'note': 'Müzik odasına devir gerekiyor.',
        })
        self.assertEqual(escalated['supervisor'], 'Meczup')

        # Finish escalated stage so package awaits owner approval
        for _ in range(12):
            step = personal_runtime.cycle(atolye.database, atolye.asset_root(), worker='test-k1-esc')
            if isinstance(step, dict) and step.get('kind') == 'idle':
                break

        # 3. K4 Ek A: Single Publish + Schedule approval in one owner decision!
        import platform_metni
        with atolye.database() as db:  # B7: işin metni X'e sığmıyorsa oraya yazılmış metin gider, kesilmişi değil
            platform_metni.sakla(db, direct['id'], db.execute('SELECT revision_round FROM hierarchy_chains WHERE run=?', (direct['id'],)).fetchone()[0],
                                 {'X': 'Tek onayla zamanlı bir söz.'}, {})
        pub_time = (datetime.now(timezone.utc) + timedelta(days=2)).replace(microsecond=0).isoformat()
        approved = self.fx.api('/api/hiyerarsi-islem', {
            'action': 'decide',
            'work': self.work,
            'chain': direct['id'],
            'decision': 'approve',
            'confirmed': True,
            'publish_at': pub_time,
            'schedule_publications': True,
            'platforms': ['x'],
            'note': 'Tek onayla zamanlı yayına al.',
        })
        self.assertEqual(approved['state'], 'approved')
        self.assertTrue(approved.get('scheduled_publications'))


if __name__ == '__main__':
    unittest.main()
