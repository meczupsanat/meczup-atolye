"""L18 (K15, Ö48, soru 6; L8 açık notu): tek sanal portföy esere bağlı değil; Meczup'un önerisi kendiliğinden sanal
işleme döner, getirisi "al ve tut" ve "hiç işlem yapmamak"la ölçülür; komisyon ve kayma düşülür; strateji denemesi
Atölye'nin tuttuğu seriyle; Finans işinin teslimindeki satırlar kayda geçer."""
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import patch

import atolye
import chain_keeper
import finance_desk
import sanal_portfoy

ROOT = Path(__file__).resolve().parents[1] / 'sunucu'


def oneri(varlik, tutum, guven='orta', ufuk='7 gün'):
    return f'ÖNERİ → varlık: {varlik} · tutum: {tutum} · ufuk: {ufuk} · güven: {guven} · gerekçe: deneme'


class L18(unittest.TestCase):
    def setUp(self):
        self.data = Path(self.enterContext(tempfile.TemporaryDirectory())) / 'Meczup'
        self.data.mkdir()
        self.enterContext(patch.object(atolye, 'DB', self.data / 'atolye.sqlite3'))
        atolye.initialize()
        self.day = date(2026, 12, 14)
        self.prices(BTC=100.0, ALTIN=50.0, USDTRY=40.0, GRAMALTIN=80.0, VIX=15.0)

    def prices(self, **values):
        with atolye.database() as db:
            finance_desk.initialize(db)
            finance_desk.store_series(db, {k: {self.day.isoformat(): v} for k, v in values.items()})

    def advise(self, *lines, source='rapor'):
        with atolye.database() as db:
            return finance_desk.record_forecasts(db, finance_desk.parse_lines('\n'.join(lines)), source=source,
                                                 origin='r1', agent='Makro Analist', limit=6)

    def state(self):
        with atolye.database() as db:
            return sanal_portfoy.state(db)

    def test_recommendation_becomes_a_trade_without_a_work(self):
        self.advise(oneri('BTC', 'artır', 'orta'))
        s = self.state()
        self.assertEqual(s['meczup_trades'], 1)
        # orta güven: başlangıcın %10'u, komisyon ve kayma dahil
        spent = s['start_cents'] - s['cash_cents']
        self.assertAlmostEqual(spent, 100_000, delta=5)
        self.assertGreater(s['cost_cents'], 0)
        self.assertLess(s['return_pct'], 0)  # yalnız maliyet kadar ekside
        with atolye.database() as db:
            self.assertFalse(db.execute('SELECT 1 FROM works').fetchone())

    def test_what_does_not_trade(self):
        self.advise(oneri('BTC', 'koru'), oneri('VIX', 'artır'), oneri('ALTIN', 'azalt'),
                    'ÖNGÖRÜ → varlık: BTC · yön: yukarı · ufuk: 7 gün · güven: yüksek · gerekçe: x')
        self.assertEqual(self.state()['trades'], [])

    def test_same_view_from_report_and_chat_trades_once_a_day(self):
        self.advise(oneri('BTC', 'artır'))
        self.advise(oneri('BTC', 'artır', ufuk='30 gün'), source='meczup')
        self.assertEqual(self.state()['meczup_trades'], 1)

    def test_reduce_sells_half_or_all(self):
        with atolye.database() as db:
            sanal_portfoy.owner_trade(db, 'BTC', 'al', '4')
        self.advise(oneri('BTC', 'azalt', 'orta'))
        self.assertEqual(self.state()['positions'][0]['units'], '2')

    def test_return_is_measured_against_hold_and_nothing(self):
        self.advise(oneri('BTC', 'artır', 'yüksek'))
        self.day += timedelta(days=7)
        self.prices(BTC=150.0, ALTIN=50.0, USDTRY=40.0, GRAMALTIN=80.0)
        s = self.state()
        self.assertAlmostEqual(s['return_pct'], 9.94, delta=0.1)     # %20 pay × %50, maliyet düşülmüş
        self.assertAlmostEqual(s['hold_pct'], 16.43, delta=0.1)      # üç araca eşit, yalnız BTC %50
        self.assertEqual(s['none_pct'], 0.0)
        with atolye.database() as db:
            line = sanal_portfoy.line(db)
        self.assertRegex(line, r'Sanal portföy %\+9,9 · al ve tut %\+16,4 · hiç işlem %0 · maliyet \d+,\d\d \$ \(1 işlem\)')

    def test_lira_instruments_are_converted(self):
        self.advise(oneri('GRAMALTIN', 'artır'))
        with atolye.database() as db:
            self.assertEqual(float(sanal_portfoy.price_usd(db, 'GRAMALTIN')[1]), 2.0)

    def test_withdraw_same_day_undoes_the_trade_but_old_ones_stay(self):
        saved = self.advise(oneri('BTC', 'artır'), oneri('ALTIN', 'artır'))
        with atolye.database() as db:
            db.execute("UPDATE sanal_portfoy_islem SET created='2026-01-01T00:00:00' WHERE instrument='ALTIN'")
            db.execute("UPDATE finance_forecasts SET due='2099-01-01'")
            self.assertIn('sanal işlemi de geri alındı', finance_desk.withdraw(db, saved[0]['id'])['notice'])
            self.assertNotIn('sanal işlemi', finance_desk.withdraw(db, saved[1]['id'])['notice'])
        self.assertEqual([t['instrument'] for t in self.state()['trades']], ['ALTIN'])

    def test_undo_keeps_a_trade_that_a_later_sale_needs(self):
        saved = self.advise(oneri('BTC', 'artır'))
        with atolye.database() as db:
            units = sanal_portfoy.state(db)['positions'][0]['units']
            sanal_portfoy.owner_trade(db, 'BTC', 'sat', units)
            self.assertEqual(sanal_portfoy.cancel(db, [saved[0]['id']]), 0)
        self.assertEqual(len(self.state()['trades']), 2)

    def test_owner_trade_from_chat(self):
        reply, _ = atolye.chat_trade('', 'al gram altın 10')
        self.assertIn('10 Gram altın alış', reply)
        with self.assertRaises(ValueError):
            atolye.chat_trade('', 'al VIX 1')
        with self.assertRaises(ValueError):
            atolye.chat_trade('', 'al BTC 100000')  # nakit yetmez

    def test_report_prompt_carries_the_portfolio(self):
        prompt = finance_desk.report_prompt('2026-12-14', [], [], finance_desk.scorecard(self._db()), [], [], 'Sanal portföy %+1,0')
        self.assertIn('Sanal portföy %+1,0', prompt)
        self.assertIn('al ve tut', prompt)

    def _db(self):
        return self.enterContext(atolye.database())

    def test_strategy_uses_the_kept_series(self):
        with atolye.database() as db:
            days = {(date(2026, 1, 1) + timedelta(days=i)).isoformat(): 100.0 + i for i in range(120)}
            finance_desk.store_series(db, {'ETH': days, 'ABD10Y': days})
            keys = [o['key'] for o in finance_desk.strategy_view(db)['options']]
            self.assertIn('ETH', keys)
            self.assertNotIn('BTC', keys)      # tek günlük kayıt
            self.assertNotIn('ABD10Y', keys)   # faiz alınıp tutulmaz
            out = finance_desk.strategy_test(db, {'instrument': 'ETH', 'fast': 5, 'slow': 20})
            self.assertEqual(out['result']['evaluated_bars'], 36)
            self.assertGreater(out['result']['net'], 0)
            self.assertEqual(finance_desk.strategy_view(db)['tests'][0]['instrument'], 'ETH')
            with self.assertRaises(ValueError):
                finance_desk.strategy_test(db, {'instrument': 'BTC', 'fast': 5, 'slow': 20})
        self.assertNotIn('strategy', atolye.PHONE_CHAT_ACTIONS['/api/finans-masasi'])

    def test_trade_stays_inside_the_callers_transaction(self):
        with atolye.database() as db:
            db.execute('BEGIN IMMEDIATE')
            finance_desk.capture(db, oneri('BTC', 'artır'), source='meczup', origin='x', agent='Meczup')
            db.execute('ROLLBACK')
        self.assertEqual(self.state()['trades'], [])

    def test_only_one_portfolio_on_screen_and_api(self):
        for path in ('/api/sanal-portfoy', '/api/sanal-islem', '/api/sanal-broker'):
            self.assertNotIn(path, atolye.STUDIO_GET)
            self.assertNotIn(path, atolye.STUDIO_POST)
        js = ''.join((ROOT / 'web' / n).read_text(encoding='utf-8') for n in ('calisma.js', 'personal-studio.js'))
        self.assertNotIn('sanal-', js)

    def test_finance_chain_delivery_is_recorded(self):
        src = (ROOT / 'chain_keeper.py').read_text(encoding='utf-8')
        self.assertLess(src.index("source='zincir'"), src.index('        body = _clean(body)\n        covers'))
        with atolye.database() as db:
            text = 'Kısa rapor.\n' + oneri('BTC', 'artır')
            finance_desk.capture(db, text, source='zincir', origin='run', agent='Makro Analist')
            shown = finance_desk.plain(text, db)
        self.assertIn('Öneri kayda geçti: Bitcoin artır, 7 gün.', shown)
        self.assertNotIn('ÖNERİ →', shown)
        self.assertEqual(self.state()['meczup_trades'], 1)


if __name__ == '__main__':
    unittest.main()
