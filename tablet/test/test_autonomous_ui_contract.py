"""M3b-2: Ekip akışındaki elle hedef tezgâhı kalktı; hedefleri Meczup'un zinciri yürütür.

Eski sözleşme (elle taslak üretme ve teslimde açık onay) artık arayüzde yok; ücretli çağrı onayı
sunucuda kalır (`consent_required`, M3-soru (2)). Bu test elle tezgâhın geri gelmediğini denetler.
"""
import unittest
from pathlib import Path

WEB = Path(__file__).resolve().parents[1] / "sunucu" / "web"


class AutonomousUIContractTests(unittest.TestCase):
    def setUp(self):
        self.source = (WEB / "calisma.js").read_text(encoding="utf-8")

    def test_elle_hedef_tezgahi_geri_gelmez(self):
        # 'create', 'plan', 'complete' başka özelliklerde de geçer; yalnız hedef tezgâhına özgü olanlar aranır.
        for action in ("action:'link_job'", "action:'create_step_job'",
                       "action:'save_local_draft'", "action:'review_draft'", "action:'preview_draft_delivery'",
                       "action:'submit_draft_delivery'", "action:'preview_model_draft'", "action:'run_model_draft'",
                       "action:'complete_step'", "action:'checkpoint'", "action:'sync_plan'"):
            self.assertFalse(action in self.source, action)

    def test_durum_ve_sahibin_kararlari_kalir(self):
        panel = self.source[self.source.index("async function autonomousGoalPanel("):
                            self.source.index("async function showCompany(")]
        for label in ("'Başlat'", "'Duraklat'", "'Sürdür'", "'İptal'", "approvalResolution(", "'Hedef adımları'"):
            self.assertTrue(label in panel, label)
        self.assertIn("addEventListener('toggle'", panel)

    def test_elle_zincir_ve_islem_formlari_yok(self):
        for name in ("function workflowForm(", "function operationForm(", "'/api/ekip-islem'", "'/api/ekip-islem-sonuc'",
                     "'/api/ekip-yontem'", "'/api/ekip-olcum'", "'/api/ekip-hafiza-bakim'", "'/api/ajan-ornek'",
                     "'/api/ajan-degerlendir'", "'/api/ekip-butce'"):
            self.assertFalse(name in self.source, name)


if __name__ == "__main__":
    unittest.main()
