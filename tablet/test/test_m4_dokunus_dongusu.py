"""M4 (sahip, 6 Aralık 2026): S28 döngüsü kapansın.

* owner_touch'ın kod gerektirmeyen önerileri (güven ver, onayı kaldır, bir adımı Meczup yapsın) Bugün'de
  "Kararını bekleyenler" altında tek dokunuş; uygulanınca özette Geri al satırı; Hayır 30 gün bekletir.
* Kod gerektirenler (mekanizması olmayan dokunuş grubu, M2c kod aracı önerisi) Sonraki tur kutusuna düşer.
* Bugün'ün başında "Bugünkü dokunuş N (dün M)" (Türkiye saatiyle; gezinme sayılmaz).
"""
import sqlite3
import unittest
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone

import atelier_hierarchy
import atolye
from sahte_model import setUpModule, tearDownModule  # noqa: F401 · L4: zincir mekaniği sahte modelle
import autonomy_policy
import desk_overview
import owner_actions
import owner_touch
import owner_waiting
import personal_runtime
import scope_brake
import stopped_runs
import test_workflow_operations as fixtures
from test_gel025_persistent_and_multiaccount import _reset_atolye_globals

TIMEOUT = 'Gemini 90 saniye içinde cevap vermedi (zaman aşımı).'
NOW = datetime(2026, 12, 6, 9, 0, tzinfo=timezone.utc)  # İstanbul 12:00


class LedgerAndSweep(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(':memory:')
        self.db.row_factory = sqlite3.Row
        owner_touch.initialize(self.db)
        owner_actions.initialize(self.db)
        scope_brake.initialize(self.db)
        autonomy_policy.initialize(self.db)

    def tearDown(self):
        self.db.close()

    @contextmanager
    def database(self):
        with self.db:
            yield self.db

    def _at(self, when, n, **kw):
        owner_touch.record(self.db, {'touches': [{'screen': 'Bugün', **kw} for _ in range(n)]})
        self.db.execute("UPDATE owner_touches SET at=? WHERE id IN (SELECT id FROM owner_touches ORDER BY id DESC LIMIT ?)",
                        (when.isoformat(timespec='seconds'), n))

    def test_daily_line_uses_turkey_day_and_skips_navigation(self):
        self.assertEqual(owner_touch.daily_line(self.db, NOW), '')
        self._at(NOW - timedelta(hours=1), 4, label='Onayla')              # bugün 11:00 (İstanbul)
        self._at(NOW - timedelta(hours=1), 3, label='Müzik', nav=True)     # gezinme sayılmaz
        self._at(datetime(2026, 12, 5, 22, 30, tzinfo=timezone.utc), 2, label='Geri al')  # İstanbul 6 Ara 01:30 → bugün
        self._at(datetime(2026, 12, 5, 20, 30, tzinfo=timezone.utc), 5, label='Kaydet')   # İstanbul 5 Ara 23:30 → dün
        self.assertEqual(owner_touch.daily(self.db, NOW), {'today': 6, 'yesterday': 5})
        self.assertEqual(owner_touch.daily_line(self.db, NOW), 'Bugünkü dokunuş 6 (dün 5).')

    def test_preview_send_counts_as_approval_and_becomes_one_touch_on_tablet(self):
        self.assertEqual(owner_touch.classify('Gemini’ye gönder', card='baglam-onizleme'), 'onay')
        self.assertEqual(owner_touch.classify('Gemini’ye gönder'), 'talimat')
        self._at(NOW - timedelta(days=1), 4, label='Bu içeriği modele gönder', card='baglam-onizleme')
        self.assertEqual(owner_actions.sweep(self.db, NOW), [])  # eşik 5
        self._at(NOW - timedelta(hours=2), 1, label='Gemini’ye gönder', card='baglam-onizleme')
        opened = owner_actions.sweep(self.db, NOW)
        self.assertEqual(len(opened), 1)
        self.assertEqual(owner_actions.sweep(self.db, NOW), [])  # açıkken ikinci kez açılmaz
        self.assertEqual(owner_actions.pending(self.db, 'phone'), [])  # ayar bu cihazda: telefonda görünmez
        item = owner_actions.pending(self.db, 'tablet')[0]
        self.assertEqual((item['remedy'], item['apply_label'], item['client_pref'], item['client_value']),
                         ('baglam_onizle', 'Önizleme kalksın', 'baglam-onizle', '0'))
        self.assertIn('5 kez', item['detail'])
        owner_actions.decide(self.db, item['key'], 'apply')
        self.assertEqual(owner_actions.pending(self.db, 'tablet'), [])
        notice = owner_actions.notices(self.db)[0]
        self.assertEqual((notice['kind'], notice['undo'], notice['client_value']), ('owner_action', True, '1'))
        out = owner_actions.decide(self.db, notice['id'], 'undo')
        self.assertIn('Geri alındı', out['text'])
        self.assertEqual(owner_actions.notices(self.db), [])
        self._at(NOW - timedelta(hours=1), 6, label='Gemini’ye gönder', card='baglam-onizleme')
        self.assertEqual(owner_actions.sweep(self.db, NOW), [])  # geri alınan 30 gün açılmaz
        self.assertEqual(len(owner_actions.sweep(self.db, NOW + timedelta(days=31, hours=1))), 0)  # dokunuşlar da eskidi

    def test_routine_comment_switch_off_owner_approves_routine_replies(self):
        autonomy_policy.update_policy(self.db, {'auto_reply_routine_comments': False})
        self.db.execute("""CREATE TABLE live_comments(id TEXT, approved_by TEXT, owner_reason TEXT, updated TEXT)""")
        for i in range(5):
            reason = 'Otomatik yorum yanıtı kapalı; sahip onayı bekleniyor.' if i < 4 else 'Her zaman onay: Acı gündem'
            self.db.execute('INSERT INTO live_comments VALUES(?,?,?,?)', (str(i), 'Sen', reason, NOW.isoformat()))
        self.assertEqual(owner_actions.sweep(self.db, NOW), [])  # S2 onayı sayılmaz
        self.db.execute('INSERT INTO live_comments VALUES(?,?,?,?)',
                        ('5', 'Sen', 'Otomatik yorum yanıtı kapalı; sahip onayı bekleniyor.', NOW.isoformat()))
        owner_actions.sweep(self.db, NOW)
        item = next(i for i in owner_actions.pending(self.db, 'phone') if i['remedy'] == 'yorum_rutin')
        self.assertEqual(item['apply_label'], 'Meczup yanıtlasın')
        owner_actions.decide(self.db, item['key'], 'apply')
        self.assertTrue(autonomy_policy.get_policy(self.db)['auto_reply_routine_comments'])
        owner_actions.decide(self.db, owner_actions.notices(self.db)[0]['id'], 'undo')
        self.assertFalse(autonomy_policy.get_policy(self.db)['auto_reply_routine_comments'])

    def test_decline_holds_thirty_days(self):
        self._at(NOW - timedelta(hours=1), 5, label='Gemini’ye gönder', card='baglam-onizleme')
        owner_actions.sweep(self.db, NOW)
        key = owner_actions.pending(self.db)[0]['key']
        owner_actions.decide(self.db, key, 'decline')
        with self.assertRaises(ValueError):
            owner_actions.decide(self.db, key, 'apply')
        self.assertEqual(owner_actions.notices(self.db), [])
        self.assertEqual(owner_actions.sweep(self.db, NOW + timedelta(days=2)), [])

    def test_weekly_sends_only_code_needing_groups_to_next_round(self):
        monday = datetime(2026, 12, 7, 9, 30).astimezone().astimezone(timezone.utc)
        when = monday - timedelta(days=1)
        self._at(when, 6, label='Onayla', card='yorum-onayi', room='social')         # güven / rutin yorum kapsamında
        self._at(when, 6, label='Gemini’ye gönder', card='baglam-onizleme')         # önizleme ayarı kapsamında
        self._at(when, 6, label='Klibi getir', card='flow-card', room='kurgu')       # mekanizma yok → kod
        out = owner_touch.weekly(self.database, now=monday)
        self.assertEqual([(c['card'], c['category']) for c in out], [('flow-card', 'elle')])
        ideas = [dict(r) for r in self.db.execute('SELECT text FROM next_round_ideas')]
        self.assertEqual(len(ideas), 1)
        self.assertNotIn('flow-card', ideas[0]['text'])  # iç anahtar ekrana çıkmaz (M9)


class EndToEnd(unittest.TestCase):
    """Bugün, telefon, bildirim ve duran iş: gerçek sunucu yoluyla."""

    def setUp(self):
        _reset_atolye_globals()
        self.fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(_reset_atolye_globals)
        self.addCleanup(self.fx.doCleanups)
        self.broken = True

    def model(self, *args):
        if self.broken:
            raise RuntimeError(TIMEOUT)
        return 'Kısa yazı: insanın anlam arayışı…'

    def launch(self, goal):
        launched = atelier_hierarchy.launch_chain(atolye.database, atolye.asset_root(),
                                                  {'goal': goal, 'route': 'meczup', 'work': self.fx.work},
                                                  api_key='k', default_gemini_model='gemini-3.8-flash')
        for _ in range(6):
            out = personal_runtime.cycle(atolye.database, atolye.asset_root(), worker='w', model_call=self.model)
            if out.get('kind') in ('blocked', 'idle', 'awaiting_owner_approval'):
                break
        return launched['run']

    def stopped(self, now=None):
        with atolye.database() as db:
            db.execute('BEGIN IMMEDIATE')
            return stopped_runs.cycle(db, now)

    def test_owner_retries_become_meczup_retry_with_undo(self):
        autonomy_policy.set_paid_gemini(False)
        self.addCleanup(autonomy_policy.set_paid_gemini, False)
        # M26 (sahip, 8 Aralık): ücretli anahtar yokken takılan işi Meczup varsayılan olarak kendisi yeniden dener.
        run = self.launch('antropoloji üzerine kısa bir yazı yaz 0')
        self.assertIn(('waiting', run), self.stopped())
        # Sahip kuralı açıkça kapattıysa (eski M4 satırında Geri al) karar yine sahibin; elle denemeye
        # devam ederse öneri yeniden gelir.
        with atolye.database() as db:
            owner_actions._set_rule(db, 'yeniden_ucretsiz', False)
        for i in range(1, 4):
            run = self.launch(f'antropoloji üzerine kısa bir yazı yaz {i}')
            self.assertIn(('gave_up', run), self.stopped())
            self.fx.api('/api/hiyerarsi-islem', {'action': 'stopped_retry', 'run': run})
            for _ in range(6):
                out = personal_runtime.cycle(atolye.database, atolye.asset_root(), worker='w', model_call=self.model)
                if out.get('kind') in ('blocked', 'idle'):
                    break
        with atolye.database() as db:
            owner_actions.sweep(db)
        today = self.fx.api('/api/bugun')
        item = next(i for i in today['items'] if i['kind'] == 'owner_action')
        self.assertEqual((item['lane'], item['status'], item['apply_label']),
                         ('approval', 'Otomasyon önerisi', 'Meczup denesin'))
        self.assertIn('3 kez', item['detail'])
        # Telefon ve bildirim aynı kaynaktan.
        phone = self.fx.api('/api/telefon-ozet')
        self.assertEqual([a['key'] for a in phone['owner_actions']], [item['id']])
        with atolye.database() as db:
            keys = [d['key'] for d in owner_waiting.decisions(db)]
        self.assertIn(item['id'], keys)
        self.fx.api('/api/telefon-karar', {'kind': 'owner_action', 'id': item['id'], 'decision': 'apply'})
        brief = self.fx.api('/api/bugun')['brief']
        notice = next(n for n in brief['model_notices'] if n['kind'] == 'owner_action')
        self.assertIn('Meczup kendisi yeniden deniyor', notice['text'])
        run = self.launch('antropoloji üzerine kısa bir yazı yaz 9')
        self.assertIn(('waiting', run), self.stopped())
        # Ücretli anahtar varken belirsiz durma yine sahibin kararı.
        autonomy_policy.set_paid_gemini(True)
        run2 = self.launch('antropoloji üzerine kısa bir yazı yaz 10')
        self.assertIn(('gave_up', run2), self.stopped())
        autonomy_policy.set_paid_gemini(False)
        # Geri al: kural kapanır.
        self.fx.api('/api/model-bildirim', {'id': notice['id'], 'action': 'undo'})
        with atolye.database() as db:
            self.assertFalse(owner_actions.rule_on(db, 'yeniden_ucretsiz'))
            self.assertTrue(owner_actions.rule_off(db, 'yeniden_ucretsiz'))

    def test_today_starts_with_touch_line_and_next_round_is_code(self):
        self.fx.api('/api/sahip-dokunusu', {'touches': [{'label': 'Onayla', 'screen': 'Bugün'}] * 3})
        lines = self.fx.api('/api/bugun')['brief']['lines']
        self.assertEqual(lines[0], 'Bugünkü dokunuş 3 (dün 0).')
        with atolye.database() as db:
            scope_brake.capture(db, 'Sonraki tur önerisi: altyazıyı yapan bir kod aracı yazılsın', source='Öğrenme · test')
        lines = self.fx.api('/api/bugun')['brief']['lines']
        self.assertIn('Sonraki tur kutusunda 1 yeni öneri (kod gerektirir).', lines)


if __name__ == '__main__':
    unittest.main()
