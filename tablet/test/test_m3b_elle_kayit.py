"""M3b-3 · Elle kayıt formlarının yerine Atölye'nin kendi kaydı (sahip, 21:35).

Model kullanımı: sağlayıcı kullanımı okunamayan (Belirsiz) çağrı için "Teyidi kaydet" formu kalktı;
kayıt 24 saat sonra çağrıdan önce ayrılan üst sınırla kendiliğinden kapanır ve harcamaya yazılır.
"""
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'sunucu'))
import atolye
import model_usage
import workspace_tools as studio

WEB = ROOT / 'sunucu' / 'web'


class BelirsizKullanimKendiligindenKapanirTest(unittest.TestCase):
    def setUp(self):
        data = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(patch.multiple(atolye, DB=Path(data) / 'atolye.sqlite3', API_KEY='test'))
        atolye.initialize()
        with atolye.database() as db:
            self.work = studio.project(db, {'title': 'Eşik', 'kind': 'Şarkı', 'rooms': ['Müzisyen']})

    def add(self, identity, state, micros, hours_ago):
        created = (datetime.now(timezone.utc) - timedelta(hours=hours_ago)).isoformat(timespec='microseconds')
        with atolye.database() as db:
            db.execute('INSERT INTO model_usage VALUES (?,?,?,?,?,?,?,?,?,?,?)',
                       (identity, self.work, '', 'Sohbet', 'm', state, micros, None, None, '', created))

    def state(self, identity):
        with atolye.database() as db:
            return tuple(db.execute('SELECT state,micros FROM model_usage WHERE id=?', (identity,)).fetchone())

    def test_24_saatten_eski_belirsiz_ust_sinirla_kapanir_tazesi_bekler(self):
        self.add('eski', 'Belirsiz', 40, 25)
        self.add('taze', 'Belirsiz', 30, 2)
        self.add('bitti', 'Tamamlandı', 5, 30)
        with atolye.database() as db:
            data = model_usage.management(db)
        self.assertEqual(self.state('eski'), (model_usage.SETTLED, 40))
        self.assertEqual(self.state('taze'), ('Belirsiz', 30))
        self.assertEqual(self.state('bitti'), ('Tamamlandı', 5))
        row = next(item for item in data['model_budgets'] if item['work'] == self.work)
        self.assertEqual((row['used'], row['held']), (45, 30))

    def test_tutari_bilinmeyen_kayit_kapaninca_butceyi_kilitlemez(self):
        with atolye.database() as db:
            model_usage.save_budget(db, {'work': self.work, 'micros': 1000})
        self.add('bilinmeyen', 'Belirsiz', None, 2)
        with self.assertRaisesRegex(RuntimeError, 'kendiliğinden kapanır'):
            with model_usage.reserve(atolye.database, self.work, '', 'Sohbet', 'm', 10):
                pass
        with atolye.database() as db:
            db.execute("UPDATE model_usage SET created=? WHERE id='bilinmeyen'",
                       ((datetime.now(timezone.utc) - timedelta(hours=25)).isoformat(timespec='microseconds'),))
        with model_usage.reserve(atolye.database, self.work, '', 'Sohbet', 'm', 10):
            pass
        self.assertEqual(self.state('bilinmeyen'), (model_usage.SETTLED, None))

    def test_arayuzde_elle_teyit_formu_yok(self):
        source = (WEB / 'calisma.js').read_text(encoding='utf-8')
        self.assertFalse("studioForm('Teyidi kaydet'" in source)
        self.assertFalse("'/api/model-kullanim-teyit'" in source)


if __name__ == '__main__':
    unittest.main()
