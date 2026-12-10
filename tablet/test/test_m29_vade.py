"""M29 · Ödeme/tahsilat vadesi formsuz: ajan teslimindeki vadeyi kendisi kaydeder, sahibin sözü sohbetten kaydedilir,
vade yaklaşınca/geçince Meczup tek satır hatırlatır. Para hareketi yok, yalnız kayıt."""
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

import test_workflow_operations as fixtures
import atolye
import autonomous_model_bridge
import company_ops
import sohbet_eylem
import vade

NOW = datetime(2026, 12, 9, 9, 0, tzinfo=timezone.utc)  # İstanbul 9 Aralık öğlen


class M29VadeTest(unittest.TestCase):
    def setUp(self):
        self.fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(self.fx.doCleanups)
        self.work = self.fx.work
        self.fx.api('/api/eser', {'id': self.work, 'title': 'Eşik', 'kind': 'Video',
                                  'rooms': ['mail', 'marketing', 'Kurgu']})

    def payments(self):
        with atolye.database() as db:
            return [dict(r) for r in db.execute('SELECT * FROM work_payments WHERE work=? ORDER BY due', (self.work,))]

    def chat(self):
        with atolye.database() as db:
            return [r[0] for r in db.execute("SELECT answer FROM meczup_conversation WHERE mode='bildirim' ORDER BY created")]

    def job(self, room, agent):
        with atolye.database() as db:
            return company_ops.make_job(db, {'work': self.work, 'room': room, 'agent': agent,
                                             'title': 'Sponsorluk anlaşması', 'brief': 'Teklifi işle.'})

    def deliver(self, job, note, version=0):
        with atolye.database() as db:
            return company_ops.delivery_action(db, {'job': job, 'version': version, 'action': 'deliver', 'note': note},
                                               atolye.asset_root(), auto=True)

    # ------------------------------------------------------------------ çözümleme
    def test_parse_structured_and_sentence(self):
        got = vade.parse('Tahsilat; Kuzey Markası; 5.000 TL; 2026-12-20; Sponsorluk ilk taksit', NOW)
        self.assertEqual((got['kind'], got['counterparty'], got['amount'], got['currency'], got['due'], got['title']),
                         ('Tahsilat', 'Kuzey Markası', 500000, 'TRY', '2026-12-20', 'Sponsorluk ilk taksit'))
        got = vade.parse("Kuzey markası 20 Aralık'ta 5.000 TL ödeyecek", NOW)
        self.assertEqual((got['kind'], got['counterparty'], got['amount'], got['due']),
                         ('Tahsilat', 'Kuzey markası', 500000, '2026-12-20'))
        got = vade.parse('stüdyoya 15 Ocak’ta 600 TL ödeyeceğim', NOW)
        self.assertEqual((got['kind'], got['amount'], got['due']), ('Ödeme', 60000, '2027-01-15'))
        self.assertIsNone(vade.parse('Ödeme; Stüdyo; 2026-12-20', NOW)['amount'])

    # ------------------------------------------------------------------ (2) sahibin sözü
    def test_owner_says_it_in_chat_and_can_undo(self):
        text, done = sohbet_eylem.from_reply(
            atolye.database, 'Tamam. ⟦kaydet|ödeme|Eşik|Tahsilat; Kuzey Markası; 5.000 TL; 2026-12-20⟧',
            conversation='meczup', work=self.work)
        self.assertNotIn('⟦', text)
        self.assertIn('Kuzey Markası tarafından 20 Aralık 2026 vadeli 5.000 TRY tahsilat kaydettim', text)
        [row] = self.payments()
        self.assertEqual((row['kind'], row['amount'], row['due'], row['currency']), ('Tahsilat', 500000, '2026-12-20', 'TRY'))
        with atolye.database() as db:
            self.assertTrue(sohbet_eylem._undo(db, done[0]['undo']))
        self.assertEqual(self.payments(), [])

    def test_missing_amount_or_date_asks_one_line(self):
        text, _ = sohbet_eylem.from_reply(atolye.database, '⟦kaydet|ödeme|Eşik|Ödeme; Stüdyo; 2026-12-20⟧',
                                          conversation='meczup', work=self.work)
        self.assertTrue(text.endswith('Tutar ne kadar?'))
        text, _ = sohbet_eylem.from_reply(atolye.database, '⟦kaydet|ödeme|Eşik|Ödeme; Stüdyo; 600 TL⟧',
                                          conversation='meczup', work=self.work)
        self.assertTrue(text.endswith('Vade hangi gün?'))
        text, pending = sohbet_eylem.from_reply(atolye.database, '⟦kaydet|ödeme||Ödeme; Stüdyo; 600 TL; 2026-12-20⟧',
                                                conversation='meczup', work='')
        self.assertEqual(pending[0]['state'], 'needs_work')  # eser bilinmiyorsa tek satır sorar
        self.assertEqual(self.payments(), [])

    def test_settled_in_chat_closes_record(self):
        with atolye.database() as db:
            db.execute('BEGIN IMMEDIATE')
            vade.from_chat(db, self.work, 'Tahsilat; Kuzey Markası; 5000 TL; 2026-12-20', NOW)
            reply, undo = vade.from_chat(db, self.work, 'ödendi; Kuzey')
        self.assertIn('kapandı', reply)
        self.assertTrue(self.payments()[0]['settled'])

    def test_rule_is_in_chat_prompt(self):
        self.assertIn('ödeme', sohbet_eylem.PROMPT_RULE)
        self.assertEqual(sohbet_eylem.KINDS['ödeme'], 'payment')

    # ------------------------------------------------------------------ (1) ajan kendisi açar
    def test_mail_agent_delivery_opens_payment_and_strips_line(self):
        job = self.job('mail', 'Sponsorluk Sorumlusu')
        self.deliver(job, 'Anlaşma taslağı hazır.\n⟦vade|Tahsilat|Kuzey Markası|5.000 TL|2026-12-20|Sponsorluk⟧')
        [row] = self.payments()
        self.assertEqual((row['kind'], row['counterparty'], row['title']), ('Tahsilat', 'Kuzey Markası', 'Sponsorluk'))
        with atolye.database() as db:
            note = db.execute('SELECT note FROM company_deliveries WHERE job=?', (job,)).fetchone()[0]
        self.assertEqual(note, 'Anlaşma taslağı hazır.')
        [line] = self.chat()
        self.assertIn('İş Birlikleri (Sponsorluk Sorumlusu) · Eşik: Kuzey Markası tarafından 20 Aralık 2026 vadeli', line)
        # Sahip hemen ardından "geri al" derse silinir.
        self.assertEqual(sohbet_eylem.pending_reply(atolye.database, 'geri al', 'meczup', root=atolye.asset_root()),
                         'Tamam, geri aldım.')
        self.assertEqual(self.payments(), [])

    def test_marketing_revision_does_not_duplicate_and_incomplete_is_skipped(self):
        job = self.job('marketing', 'Tanıtım İş Birlikleri Uzmanı')
        tag = '⟦vade|Ödeme|Matbaa|1.200 TL|2026-12-15|Afiş baskısı⟧'
        self.deliver(job, 'Teklif.\n' + tag + '\n⟦vade|Ödeme||300 TL|2026-12-16|eksik⟧')
        with atolye.database() as db:
            db.execute("UPDATE company_jobs SET state='Düzeltme istendi' WHERE id=?", (job,))
        self.deliver(job, 'Teklif v2.\n' + tag, version=1)
        self.assertEqual([p['counterparty'] for p in self.payments()], ['Matbaa'])

    def test_other_rooms_do_not_open_payments(self):
        job = self.job('Kurgu', 'Video Kurgucusu')
        self.deliver(job, 'Kurgu notu.\n⟦vade|Ödeme|Stüdyo|600 TL|2026-12-20|kiralama⟧')
        self.assertEqual(self.payments(), [])

    def test_agent_prompt_has_rule_only_for_mail_and_marketing(self):
        source = Path(autonomous_model_bridge.__file__).read_text(encoding='utf-8')
        self.assertIn('vade").RULE] if step["room"] in ("mail","marketing")', source)
        self.assertIn('⟦vade|', vade.RULE)

    # ------------------------------------------------------------------ (3) hatırlatma
    def test_reminders_soon_and_overdue_once(self):
        with atolye.database() as db:
            db.execute('BEGIN IMMEDIATE')
            vade.from_chat(db, self.work, 'Tahsilat; Kuzey Markası; 5000 TL; 2026-12-11', NOW)
            vade.from_chat(db, self.work, 'Ödeme; Matbaa; 1200 TL; 2026-12-30', NOW)
        self.assertEqual(vade.cycle(atolye.database, now=NOW), 1)
        self.assertEqual(self.chat(), ['Eşik: Kuzey Markası tarafından 11 Aralık 2026 vadeli 5.000 TRY tahsilat vadesi 2 gün sonra.'])
        self.assertEqual(vade.cycle(atolye.database, now=NOW + timedelta(hours=5)), 0)
        self.assertEqual(vade.cycle(atolye.database, now=NOW + timedelta(days=4)), 1)
        self.assertIn('vadesi 2 gün önce geçti; kapanmış görünmüyor.', self.chat()[-1])
        with atolye.database() as db:
            db.execute('BEGIN IMMEDIATE')
            vade.from_chat(db, self.work, 'ödendi Matbaa')
        self.assertEqual(vade.cycle(atolye.database, now=NOW + timedelta(days=20)), 0)  # kapanan hatırlatılmaz

    def test_form_stays_under_manual(self):
        source = (Path(atolye.__file__).parent / 'web' / 'calisma.js').read_text(encoding='utf-8')
        self.assertIn('Takibe ekle', source)


if __name__ == '__main__':
    unittest.main()
