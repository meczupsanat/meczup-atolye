"""ADR-066: Bugün'ün özeti sayaç göstermez; harcama yalnız bütçenin %80'i geçilince yazar; "sakin" yalnız gerçekten boşken denir."""
import json
import unittest
from datetime import datetime, timedelta, timezone

import atolye
import desk_overview
import test_workflow_operations as fixtures

SAYAC = ('dokunuş', 'teslim geldi', 'model harcaması', 'model çağrısı')


class BugunOzetiTest(unittest.TestCase):
    def setUp(self):
        self.fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(self.fx.doCleanups)
        self.now = datetime.now(timezone.utc)
        self.fx.api('/api/sahip-dokunusu', {'touches': [{'label': 'Onayla', 'screen': 'Bugün'}] * 3})

    def ekle(self, db, table, **values):
        names = [c[1] for c in db.execute(f'PRAGMA table_info({table})')]
        row = {n: values.get(n, self.now.isoformat() if n == 'created' else '') for n in names}
        db.execute(f"INSERT OR REPLACE INTO {table}({','.join(row)}) VALUES({','.join('?' * len(row))})", list(row.values()))

    def harca(self, db, usd):
        db.execute('PRAGMA foreign_keys=OFF')
        self.ekle(db, 'model_usage', id='u', micros=int(usd * 1_000_000), state='tamam')

    def ozet(self, db):
        return desk_overview.daily_brief(db)

    def test_sayac_yok_faturalama_uyarisi_gorunur(self):
        with atolye.database() as db:
            db.execute('PRAGMA foreign_keys=OFF')
            self.ekle(db, 'company_deliveries', id='t')
            self.harca(db, 1)
            self.ekle(db, 'character_special_days', id='q', month_day=(self.now + timedelta(days=2)).strftime('%m-%d'), title='Örnek gün',
                      category='x', enabled=1, platforms='[]', sensitivity='normal')
            self.ekle(db, 'publication', id='p', platform='X', account='@m', title='Örnek paylaşım', body='m', status='Onaylandı', mode='x',
                      due=(self.now + timedelta(days=1)).isoformat(), work=None, asset=None, series=None)
            self.ekle(db, 'memory_agenda', id='g', title='Örnek gündem', state='active', expires=(self.now + timedelta(days=5)).isoformat())
            self.ekle(db, 'atelier_prefs', key='free_key_billing', value=json.dumps({'state': 'billed'}))
            lines = self.ozet(db)['lines']
            db.rollback()
        text = ' '.join(lines)
        for word in SAYAC:
            self.assertNotIn(word, text)
        self.assertIn('faturalama açık', text)

    def test_harcama_yalniz_yuzde_seksenden_sonra(self):
        with atolye.database() as db:
            cap = desk_overview_cap(db)
            self.harca(db, cap * .79)
            self.assertNotIn('model harcaması', ' '.join(self.ozet(db)['lines']))
            self.harca(db, cap * .8)
            self.assertIn('Bu ay model harcaması', ' '.join(self.ozet(db)['lines']))
            db.rollback()

    def test_onay_beklerken_sakin_denmez(self):
        with atolye.database() as db:
            brief = self.ozet(db)
            db.rollback()
        self.assertFalse([l for l in brief['lines'] if 'sakin' in l])
        self.assertFalse(desk_overview.sakin(brief, [{'lane': 'approval'}]))
        self.assertTrue(desk_overview.sakin({'flow': {'requests': [], 'offer': None}, 'suno': [], 'music': [], 'finance': None}, []))
        self.assertFalse(desk_overview.sakin({'flow': {'requests': [1]}, 'suno': [], 'music': [], 'finance': None}, []))


def desk_overview_cap(db):
    import autonomy_policy
    return autonomy_policy.budget_status(db)['cap_usd']


if __name__ == '__main__':
    unittest.main()
