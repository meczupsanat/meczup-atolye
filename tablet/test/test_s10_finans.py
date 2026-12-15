"""S10 — Finans masası (SON_HAL 6y): günlük piyasa özeti, tarihli öngörü/öneri defteri ve isabet karnesi.

Ücretsiz kaynaklar (Coinbase, FRED, ECB) taklit edilir; dış ağ ve gerçek model çağrılmaz. Al-sat yok.
"""
import json
import math
import tempfile
import unittest
from contextlib import contextmanager
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

import chain_voice
import desk_overview
import finance_desk as fd
import meczup_dialogue
import trust_system
import workspace_tools as studio

TODAY = datetime.now(timezone.utc).date()
NOW = datetime(TODAY.year, TODAY.month, TODAY.day, 7, 30, tzinfo=timezone.utc)  # İstanbul 10:30


def coinbase_raw(start=40000.0, step=100.0, days=120, end=TODAY):
    rows = []
    for i in range(days):
        day = end - timedelta(days=i)
        ts = int(datetime(day.year, day.month, day.day, tzinfo=timezone.utc).timestamp())
        close = start + step * (days - i)
        rows.append([ts, close - 5, close + 5, close - 1, close, 10.0])
    return json.dumps(rows).encode()


def fred_raw(ident, start=4.0, step=0.01, days=120, end=TODAY):
    lines = [f'observation_date,{ident}']
    for i in range(days, -1, -1):
        day = end - timedelta(days=i)
        if day.weekday() >= 5:
            continue
        lines.append(f'{day.isoformat()},{start + step * (days - i):.4f}')
    lines.append(f'{(end - timedelta(days=200)).isoformat()},.')  # eksik gün
    return '\n'.join(lines).encode()


def ecb_raw(days=60, end=TODAY):
    cubes = []
    for i in range(days):
        day = end - timedelta(days=i)
        if day.weekday() >= 5:
            continue
        usd = 1.05 + 0.0005 * (days - i)
        lira = 36.0 + 0.05 * (days - i)
        cubes.append(f'<Cube time="{day.isoformat()}"><Cube currency="USD" rate="{usd:.4f}"/>'
                     f'<Cube currency="TRY" rate="{lira:.4f}"/><Cube currency="JPY" rate="160.1"/></Cube>')
    return ('<?xml version="1.0"?><gesmes:Envelope xmlns:gesmes="http://www.gesmes.org/xml/2002-08-01" '
            'xmlns="http://www.ecb.int/vocabulary/2002-08-01/eurofxref"><Cube>' + ''.join(cubes)
            + '</Cube></gesmes:Envelope>').encode()


def fake_fetch(fail=()):
    def fetch(url):
        for marker in fail:
            if marker in url:
                raise OSError('ağ yok')
        if 'coinbase' in url:
            return coinbase_raw(start=2000.0 if 'PAXG' in url else 40000.0)
        if 'fred' in url:
            ident = url.split('id=')[1].split('&')[0]
            return fred_raw(ident)
        if 'ecb' in url:
            return ecb_raw()
        raise AssertionError('beklenmeyen adres ' + url)
    return fetch


REPORT = """BAŞLIK: Faiz beklentisi doları destekliyor, kripto ivme kaybediyor
Gündem ve sebep-sonuç
Fed beklentisi yükseldikçe dolar güçleniyor.
Temel görünüm
Enflasyon verisi yolda.
Teknik görünüm
BTC SMA20 üstünde, RSI 70 civarı.
Dünden ders
İlk rapor.
ÖNGÖRÜ → varlık: BTC · yön: aşağı · ufuk: 7 gün · güven: orta · gerekçe: RSI aşırı alımda
ÖNERİ → varlık: Altın · tutum: artır · ufuk: 1 ay · güven: düşük · gerekçe: reel faiz zirveye yakın
- ÖNGÖRÜ -> varlık: ABD 10 yıllık · yön: yatay · ufuk: yarın · güven: yüksek · gerekçe: veri takvimi boş
ÖNGÖRÜ → varlık: TSLA · yön: yukarı · ufuk: 7 gün · gerekçe: listede yok, atlanmalı
"""


class DbBase(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.path = Path(temporary.name) / 'test.sqlite3'
        import sqlite3

        @contextmanager
        def database():
            db = sqlite3.connect(self.path, timeout=10, isolation_level=None)
            db.row_factory = sqlite3.Row
            try:
                yield db
                if db.in_transaction:
                    db.commit()
            except Exception:
                if db.in_transaction:
                    db.rollback()
                raise
            finally:
                db.close()
        self.database = database
        with database() as db:
            studio.init(db)
            trust_system.initialize(db)
            meczup_dialogue.initialize(db)
            fd.initialize(db)

    def run_cycle(self, body=REPORT, fail=(), now=NOW, force=False):
        call = (lambda prompt: (self.prompts.append(prompt), body)[1]) if body is not None else None
        return fd.cycle(self.database, fetch=fake_fetch(fail), model_call=call, model_name='gemini-4-hydrogen' if body else '',
                        now=now, force=force)

    prompts = None

    def setup_prompts(self):
        self.prompts = []


class ParserTests(unittest.TestCase):
    def test_free_source_parsers(self):
        cb = fd.parse_coinbase(coinbase_raw(days=3))
        self.assertEqual(sorted(cb), [(TODAY - timedelta(days=i)).isoformat() for i in (2, 1, 0)])
        self.assertEqual(cb[TODAY.isoformat()], 40300.0)
        fr = fd.parse_fred(fred_raw('DGS10', days=6))
        self.assertNotIn((TODAY - timedelta(days=200)).isoformat(), fr)  # "." atlanır
        self.assertTrue(all(date.fromisoformat(d).weekday() < 5 for d in fr))
        ecb = fd.parse_ecb(ecb_raw(days=5))
        day = max(ecb['USD'])
        self.assertAlmostEqual(ecb['USDTRY'][day], round(ecb['TRY'][day] / ecb['USD'][day], 6))

    def test_forecast_lines_tolerant_but_strict(self):
        items = fd.parse_lines(REPORT)
        self.assertEqual([(i['kind'], i['instrument'], i['direction'], i['horizon'], i['confidence']) for i in items],
                         [('öngörü', 'BTC', 'down', 7, 'orta'), ('öneri', 'ALTIN', 'up', 30, 'düşük'),
                          ('öngörü', 'ABD10Y', 'flat', 1, 'yüksek')])
        self.assertEqual(items[0]['rationale'], 'RSI aşırı alımda')
        # Biçimsiz, eksik alanlı ya da düz metin satırları kayda geçmez.
        self.assertEqual(fd.parse_lines('Bence BTC yükselir.\nÖNGÖRÜ → varlık: BTC · ufuk: 7 gün'), [])
        self.assertEqual(fd.parse_lines('**ÖNGÖRÜ** → varlık: usd/try · yön: yükselir · ufuk: 2 hafta · eşik: %1,2')[0]['band_override'], 1.2)
        self.assertEqual(fd.parse_lines('ÖNERİ: varlık: SP500 · tutum: hafiflet · ufuk: 3 ay')[0]['direction'], 'down')

    def test_bands_and_classification(self):
        self.assertEqual(fd.band_for('BTC', 7), 3.0)
        self.assertAlmostEqual(fd.band_for('BTC', 30), round(3.0 * math.sqrt(30 / 7), 3))
        self.assertEqual(fd.band_for('FED', 1), round(0.10 * 0.4, 3))
        self.assertEqual(fd.change_of('ABD10Y', 4.0, 4.25), 0.25)  # faizde puan
        self.assertEqual(fd.change_of('BTC', 100, 103), 3.0)
        self.assertEqual(fd.classify(3.1, 3.0), 'up')
        self.assertEqual(fd.classify(-2.9, 3.0), 'flat')

    def test_technical_summary_local(self):
        values = [100 + i for i in range(80)]
        self.assertIsNone(fd._sma(values, 81))
        self.assertEqual(fd._rsi(values), 100.0)
        down = list(reversed(values))
        self.assertLess(fd._rsi(down), 5)


class CycleTests(DbBase):
    def test_daily_report_once_with_forecasts_voice_and_card(self):
        self.setup_prompts()
        result = self.run_cycle()
        self.assertTrue(result['ok'])
        self.assertEqual(result['forecasts'], 3)  # TSLA listede yok
        prompt = self.prompts[0]
        self.assertIn('Al-sat emri verme', prompt)
        self.assertIn('"anahtar":"USDTRY"', prompt)
        self.assertIn('BIST 100', prompt)  # ücretsiz kaynağı olmayan söylenir
        with self.database() as db:
            report = db.execute('SELECT * FROM finance_reports').fetchone()
            self.assertEqual(report['day'], TODAY.isoformat())
            self.assertEqual(report['headline'], 'Faiz beklentisi doları destekliyor, kripto ivme kaybediyor')
            rows = db.execute('SELECT * FROM finance_forecasts ORDER BY created').fetchall()
            btc = next(r for r in rows if r['instrument'] == 'BTC')
            last = db.execute("SELECT day,value FROM finance_series WHERE instrument='BTC' ORDER BY day DESC LIMIT 1").fetchone()
            self.assertEqual((btc['baseline_day'], btc['baseline']), (last['day'], last['value']))  # taban kayıtlı seriden
            self.assertEqual(btc['due'], (date.fromisoformat(last['day']) + timedelta(days=7)).isoformat())
            self.assertEqual(btc['source'], 'rapor')
            self.assertEqual(btc['agent'], 'Makro Analist')
            # Silsileyle haber: Finans (Makro Analist) bildirdi; modele giden geçmişe girmez (bildirim turu).
            notice = db.execute("SELECT answer FROM meczup_conversation WHERE mode='bildirim'").fetchone()['answer']
            self.assertTrue(notice.startswith('Finans (Makro Analist) bildirdi · Piyasa: Günlük piyasa özeti hazır'))
            self.assertNotIn('Kararın kartta', notice)
            self.assertEqual(chain_voice.sync(db), 0)  # bir kez
            card = fd.brief(db)
            self.assertEqual(card['forecasts'], 3)
            self.assertIn('İsabet karnesi', card['karne_line'])
        # Aynı gün ikinci döngü rapor yazmaz.
        self.assertIsNone(self.run_cycle())

    def test_before_report_hour_and_offline_retry(self):
        early = NOW.replace(hour=4)  # İstanbul 07:00
        self.assertIsNone(self.run_cycle(now=early))
        everything = ('coinbase', 'fred', 'ecb')
        failed = self.run_cycle(fail=everything)
        self.assertFalse(failed['ok'])
        self.assertIsNone(self.run_cycle())  # 1 saat dolmadan yeniden denemez
        later = NOW + timedelta(minutes=61)
        partial = self.run_cycle(fail=('fred',), now=later)
        self.assertTrue(partial['ok'])
        with self.database() as db:
            note = db.execute('SELECT note FROM finance_reports').fetchone()['note']
            self.assertIn('Ulaşılamayan: ABD10Y', note)
            self.assertEqual(fd.overview(db)['last_error'], '')

    def test_no_model_numbers_only_and_no_forecasts(self):
        result = self.run_cycle(body=None)
        self.assertEqual(result['forecasts'], 0)
        with self.database() as db:
            row = db.execute('SELECT body,note FROM finance_reports').fetchone()
            self.assertIn('Model bağlı değil', row['body'])
            self.assertIn('Bitcoin (BTC/USD)', row['body'])

    def test_settlement_hit_miss_naive_and_ledger(self):
        self.setup_prompts()
        self.run_cycle()
        with self.database() as db:
            db.execute('BEGIN IMMEDIATE')
            btc = db.execute("SELECT * FROM finance_forecasts WHERE instrument='BTC'").fetchone()
            ten = db.execute("SELECT * FROM finance_forecasts WHERE instrument='ABD10Y'").fetchone()
            # BTC 7 gün sonra %5 düştü → "aşağı" isabet; 10Y bir gün sonra +0,2 puan → "yatay" ıska.
            db.execute("INSERT INTO finance_series VALUES('BTC',?,?,'coinbase','x')", (btc['due'], btc['baseline'] * 0.95))
            db.execute("INSERT INTO finance_series VALUES('ABD10Y',?,?,'fred','x')", (ten['due'], ten['baseline'] + 0.2))
            settled = fd.settle(db, date.fromisoformat(btc['due']))
        self.assertEqual({s['instrument']: s['outcome'] for s in settled}, {'BTC': 'hit', 'ABD10Y': 'miss'})
        with self.database() as db:
            row = db.execute("SELECT * FROM finance_forecasts WHERE instrument='BTC'").fetchone()
            self.assertEqual((row['state'], row['realized_class']), ('settled', 'down'))
            # Temel çizgi (momentum): önceki 7 günde yükselen BTC "yukarı" derdi → ıska.
            self.assertEqual(row['naive_hit'], 0)
            ledger = db.execute("SELECT outcome,room,agent,domain FROM outcome_ledger WHERE subject_kind='finance_forecast' "
                                "ORDER BY outcome").fetchall()
            self.assertEqual([tuple(r) for r in ledger], [('hit', 'finance', 'Makro Analist', 'forecast'),
                                                          ('miss', 'finance', 'Makro Analist', 'forecast')])
            card = fd.scorecard(db)
            self.assertEqual((card['settled'], card['hits'], card['rate']), (2, 1, 0.5))
            self.assertEqual(card['level'], 'veri')
            self.assertIn('en az 60', card['verdict'])
            self.assertEqual(trust_system.scorecard(db)['forecast']['settled'], 2)
            # Öngörüler oda karnesinin onay sütunlarını bozmaz (domain ayrı).
            self.assertEqual(trust_system.scorecard(db)['rooms'], [])

    def test_void_when_data_never_arrives(self):
        self.setup_prompts()
        self.run_cycle()
        with self.database() as db:
            db.execute('BEGIN IMMEDIATE')
            alt = db.execute("SELECT due FROM finance_forecasts WHERE instrument='ALTIN'").fetchone()
            db.execute("DELETE FROM finance_series WHERE instrument='ALTIN' AND day>=?", (alt['due'],))
            fd.settle(db, date.fromisoformat(alt['due']) + timedelta(days=15))
            state = db.execute("SELECT state FROM finance_forecasts WHERE instrument='ALTIN'").fetchone()['state']
            self.assertEqual(state, 'void')
            self.assertEqual(fd.scorecard(db)['void'], 3)  # hiçbirinin vadesinden sonra veri gelmedi
            self.assertEqual(fd.scorecard(db)['settled'], 0)  # geçersizler isabet oranına girmez

    def test_withdraw_only_before_due_and_report_undo(self):
        self.setup_prompts()
        result = self.run_cycle()
        with self.database() as db:
            db.execute('BEGIN IMMEDIATE')
            ten = db.execute("SELECT * FROM finance_forecasts WHERE instrument='ABD10Y'").fetchone()
            with patch.object(fd, 'datetime') as clock:
                clock.now.return_value = datetime.fromisoformat(ten['due'] + 'T12:00:00+00:00')
                clock.fromisoformat = datetime.fromisoformat
                with self.assertRaisesRegex(ValueError, 'Vadesi geldi'):
                    fd.withdraw(db, ten['id'])
            btc = db.execute("SELECT id FROM finance_forecasts WHERE instrument='BTC'").fetchone()['id']
            self.assertIn('geri çekildi', fd.withdraw(db, btc)['notice'])
            with self.assertRaisesRegex(ValueError, 'açık öngörü'):
                fd.withdraw(db, btc)
            undone = fd.undo_report(db, result['id'])
            self.assertIn('2 açık öngörüsü', undone['notice'])
            self.assertIsNone(fd.brief(db))
            card = fd.scorecard(db)
            self.assertEqual((card['withdrawn'], card['open']), (3, 0))

    def test_horizon_counts_from_today_when_last_data_is_older(self):
        # Hafta sonu: son FRED verisi Cuma; "yarın" öngörüsü bugün vadeli doğmamalı, geri çekilebilmeli.
        friday = (fd.local_now().date() - timedelta(days=3)).isoformat()
        with self.database() as db:
            db.execute('BEGIN IMMEDIATE')
            db.execute("INSERT INTO finance_series VALUES('ABD10Y',?,4.2,'fred',?)", (friday, studio.stamp()))
            saved = fd.record_forecasts(db, [{'kind': 'öngörü', 'instrument': 'ABD10Y', 'direction': 'flat', 'horizon': 1,
                                              'confidence': 'yüksek', 'rationale': 'takvim boş', 'line': 'x'}],
                                        source='test', origin='t', agent='Makro Analist', limit=5)
            self.assertEqual(saved[0]['baseline_day'], friday)
            self.assertEqual(saved[0]['due'], (fd.local_now().date() + timedelta(days=1)).isoformat())
            self.assertIn('geri çekildi', fd.withdraw(db, saved[0]['id'])['notice'])


class ChatTests(DbBase):
    def setUp(self):
        super().setUp()
        self.setup_prompts()
        self.run_cycle(body='BAŞLIK: Sakin gün\nKısa.')

    def test_finance_room_chat_gets_market_block_and_captures_lines(self):
        with self.database() as db:
            ctx = studio.chat_context(db, {'room': 'finance', 'message': 'Dolar/TL için ne düşünüyorsun?'}, Path('.'))
            prompt = ctx[-1]
            self.assertIn('"piyasa_masasi"', prompt)
            head, _, data = prompt.partition('Yanıt yalnızca')
            self.assertIn('ÖNGÖRÜ → varlık', head)  # kural talimat kısmında (veri bloğunda değil)
            self.assertNotIn('ÖNGÖRÜ → varlık', data)
            # Önizleme ile gönderim arasında aynı (imza bozulmaz).
            again = studio.chat_context(db, {'room': 'finance', 'message': 'Dolar/TL için ne düşünüyorsun?'}, Path('.'))
            self.assertEqual(prompt, again[-1])
            db.execute('BEGIN IMMEDIATE')
            answers = [{'agent': 'Makro Analist', 'text': 'Kur geçişkenliği sürüyor.\n'
                        'ÖNGÖRÜ → varlık: USDTRY · yön: yukarı · ufuk: 30 gün · güven: yüksek · gerekçe: faiz farkı'},
                       {'agent': 'Strateji Araştırmacısı', 'text': 'Katılıyorum.'}]
            turn = studio.save_turn(db, ctx, answers)
            row = db.execute("SELECT * FROM finance_forecasts WHERE source='sohbet'").fetchone()
            self.assertEqual((row['instrument'], row['origin'], row['agent'], row['horizon']), ('USDTRY', turn, 'Makro Analist', 30))
            other = studio.chat_context(db, {'room': 'Müzisyen', 'message': 'Dolar/TL?'}, Path('.'))
            self.assertNotIn('piyasa_masasi', other[-1])

    def test_meczup_chat_market_only_on_finance_topic_and_capture(self):
        with self.database() as db:
            plain = meczup_dialogue.context(db, {'message': 'Eşik için kapak fikri'})
            self.assertNotIn('piyasa_masasi', plain['prompt'])
            money = meczup_dialogue.context(db, {'message': 'Altın ve faiz hakkında ne düşünüyorsun?'})
            self.assertIn('piyasa_masasi', money['prompt'])
            db.execute('BEGIN IMMEDIATE')
            claim = {'context': money, 'request_id': 'a' * 32, 'mode': 'gemini', 'model': 'gemini-4-hydrogen'}
            db.execute("INSERT INTO meczup_conversation_requests(request_id,digest,state,turn,created) VALUES(?,?,?,?,?)",
                       ('a' * 32, 'x', 'pending', None, studio.stamp()))
            meczup_dialogue.complete(db, claim, 'Altında biriktirme dönemi.\n'
                                     'ÖNERİ → varlık: ALTIN · tutum: artır · ufuk: 90 gün · güven: orta · gerekçe: merkez bankası alımları')
            row = db.execute("SELECT * FROM finance_forecasts WHERE source='meczup'").fetchone()
            self.assertEqual((row['kind'], row['agent'], row['direction'], row['horizon']), ('öneri', 'Meczup', 'up', 90))

    def test_desk_brief_and_overview(self):
        with self.database() as db:
            brief = desk_overview.daily_brief(db)
            self.assertEqual(brief['finance']['headline'], 'Sakin gün')
            view = fd.overview(db)
            self.assertEqual(len(view['snapshot']), len([i for i in fd.INSTRUMENTS if i[3] != 'evds']))  # EVDS anahtarsız çekilmez
            self.assertIn('Al-sat yok', view['scope'])
            usd = next(s for s in view['snapshot'] if s['key'] == 'USDTRY')
            self.assertGreater(usd['w1'], 0)
            self.assertIsNotNone(usd['rsi14'])
            db.execute('BEGIN IMMEDIATE')
            fd.seen(db, view['report']['id'])
            self.assertIsNone(desk_overview.daily_brief(db)['finance'])


class HttpTests(unittest.TestCase):
    def setUp(self):
        import test_workflow_operations as fixtures
        self.fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(self.fx.doCleanups)

    def test_endpoint_and_phone_actions(self):
        import atolye
        result = fd.cycle(atolye.database, fetch=fake_fetch(), model_call=lambda p: REPORT, model_name='m', force=True)
        data = self.fx.api('/api/finans-masasi')
        self.assertEqual(data['report']['id'], result['id'])
        self.assertEqual(len(data['open']), 3)
        self.assertEqual(self.fx.api('/api/finans-masasi?report=' + result['id'])['headline'], data['report']['headline'])
        ozet = self.fx.api('/api/bugun')
        self.assertEqual(ozet['brief']['finance']['id'], result['id'])
        self.assertIn('/api/finans-masasi', atolye.PHONE_CHAT_ACTIONS)
        self.assertEqual(atolye.PHONE_CHAT_ACTIONS['/api/finans-masasi'], {'seen', 'undo', 'withdraw'})
        self.assertIn('3 açık öngörüsü geri çekildi', self.fx.api('/api/finans-masasi', {'action': 'undo', 'id': result['id']})['notice'])
        self.assertIn('Geçerli bir finans', self.fx.rejected('/api/finans-masasi', {'action': 'trade', 'id': result['id']}))


if __name__ == '__main__':
    unittest.main()
