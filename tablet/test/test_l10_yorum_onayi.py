"""L10 (K16) · Siyasi ya da gerçek kişi adı geçen yorum kalıp sayılmaz, onaya gider (Tur 5; 16 Aralık 2026).

"çok güzel, Erdoğan da böyle demişti" eskiden ``routine`` sayılıp kanal hesabından kendiliğinden teşekkür alıyordu:
``detect_sensitivity`` yalnız "siyaset / seçim" gibi kelimeleri yakalar. Sahip kararı: girift yorum onaylı, tartışmalı
gündem Meczup denetiminde. Düz övgüler ("Harika olmuş, emeğinize sağlık!") onaysız yanıtlanmayı sürdürür (✓ listesi).
"""
import unittest
from unittest.mock import patch

import atolye
import community_sync
import test_workflow_operations as fixtures
from test_gel025_persistent_and_multiaccount import _reset_atolye_globals


class Classification(unittest.TestCase):
    def test_political_and_named_comments_are_not_routine(self):
        cases = {
            'çok güzel, Erdoğan da böyle demişti': 'sensitive',
            'Harika, İmamoğlu da paylaşmıştı': 'sensitive',
            'Eline sağlık, CHP’nin mitinginde de çalındı': 'sensitive',
            'reis eline sağlık': 'sensitive',
            'Eline sağlık Ahmet abi': 'other',
            'Harika olmuş, Selena Gomez de dinliyor': 'other',
            '@komsu_ayse bak bu çok güzel': 'other',
            # ✓ olağan övgü kalıp kalır
            'Harika olmuş, emeğinize sağlık!': 'routine',
            'Harika olmuş, teşekkürler': 'routine',
            'beautiful 🔥': 'routine',
            'Love this, Amazing work 🔥': 'routine',
            'Meczup çok güzel olmuş': 'routine',
            'Eşik çok güzel': 'routine',
        }
        for body, category in cases.items():
            self.assertEqual(community_sync.classify_comment(body)[0], category, body)

    def test_learned_pattern_does_not_override_a_name(self):
        self.assertEqual(community_sync.classify_comment('Kolay gelsin', ['kolay gelsin'])[0], 'routine')
        self.assertEqual(community_sync.classify_comment('Kolay gelsin Bahçeli', ['kolay gelsin'])[0], 'sensitive')
        self.assertEqual(community_sync.classify_comment('Kolay gelsin Hüseyin', ['kolay gelsin'])[0], 'other')

    def test_work_titles_are_not_names(self):
        self.assertEqual(community_sync.classify_comment('Çok güzel, Gece Kuşu harika')[0], 'other')
        self.assertEqual(community_sync.classify_comment('Çok güzel, Gece Kuşu harika', known=['Gece Kuşu'])[0],
                         'routine')


class LiveIngest(unittest.TestCase):
    def setUp(self):
        _reset_atolye_globals()
        self.fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(_reset_atolye_globals)
        self.addCleanup(self.fx.doCleanups)

    def test_political_praise_waits_for_the_owner(self):
        self.fx.api('/api/otonomi-kurallari', {'action': 'policy', 'auto_reply_routine_comments': True})
        self.fx.api('/api/sosyal-hesaplar', {'action': 'save', 'provider': 'youtube', 'account_id': 'UC_L10',
                                             'label': 'Meczup YT', 'is_primary': True, 'access_token': 't',
                                             'expires_in': 3600})
        sent = []
        with patch.object(community_sync, 'send_remote_reply',
                          side_effect=lambda provider, account, token, rcid, text, **kw: sent.append(rcid) or 'r1'), patch.object(
                community_sync, 'draft_meczup_reply', return_value='Sağ ol.'), patch.object(community_sync.trust_system, 'dini_sor', return_value='yok'):
            ing = self.fx.api('/api/yorum-otomasyon', {
                'action': 'ingest', 'platform': 'youtube', 'account_id': 'UC_L10', 'send_live': True,
                'items': [{'id': 'c1', 'author': 'Ali', 'body': 'Harika olmuş, emeğinize sağlık!'},
                          {'id': 'c2', 'author': 'Veli', 'body': 'çok güzel, Erdoğan da böyle demişti'}]})
        self.assertEqual(sent, ['c1'])
        self.assertEqual(len(ing['pending_approval']), 1)
        with atolye.database() as db:
            row = db.execute("SELECT category,state FROM live_comments WHERE remote_comment_id='c2'").fetchone()
        self.assertEqual(tuple(row), ('sensitive', 'pending_approval'))


if __name__ == '__main__':
    unittest.main()
