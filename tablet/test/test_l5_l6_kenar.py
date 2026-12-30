"""L5/L6 kenar durumları (16 Aralık, dış inceleme notu).

- L6: tablet/telefon klavyesi ilk harfi büyütür; "Yeni eser: Toplantı notları" da bekleyen dosyaya yeni eser açar,
  ad özgün yazımıyla kalır.
- L5: bütçe sorusu sohbetin son turuyken sahip içinde sayı geçen başka bir iş yazarsa ("Bölüm 3 için kapak yap")
  bu tutar sayılmaz, bütçe açılmaz; kısa tutar cevabı ("3 dolar", "olur, 3 dolar aç") yine tutar.
"""
import json
import unittest

import autonomy_policy
import butce_asimi
import sohbet_eylem
from test_l5_model_kademesi_butce import L5Base
import atolye


class CapitalNewWork(L5Base):
    def test_capitalised_new_work_matches_and_keeps_the_title(self):
        rows = [{'content': json.dumps({'name': 'not.txt'})}]
        for text, title in (('Yeni eser: Toplantı Notları', 'Toplantı Notları'), ('YENİ ESER aç', 'not'),
                            ('yeni eser', 'not')):
            with atolye.database() as db:
                work = sohbet_eylem._new_work_for_files(db, text, rows)
                self.assertTrue(work, text)
                self.assertEqual(db.execute('SELECT title FROM works WHERE id=?', (work,)).fetchone()[0], title, text)
        with atolye.database() as db:
            self.assertEqual(sohbet_eylem._new_work_for_files(db, 'Yenisini sonra söylerim', rows), '')


class BudgetChatReply(L5Base):
    def test_other_message_with_a_number_is_not_an_amount(self):
        self.spend(10_000_000)
        with atolye.database() as db:
            butce_asimi.ask(db)
        self.assertIsNone(atolye.need_reply('Bölüm 3 için kapak yap', 'meczup'))
        with atolye.database() as db:
            self.assertEqual(autonomy_policy.budget_status(db)['cap_usd'], 10.0)
            self.assertTrue(db.execute("SELECT 1 FROM run_needs WHERE kind='budget_overage' AND state='waiting'")
                            .fetchone())
        self.assertIn('3 $ açtım', atolye.need_reply('3 dolar', 'meczup'))
        with atolye.database() as db:
            self.assertEqual(autonomy_policy.budget_status(db)['cap_usd'], 13.0)


if __name__ == '__main__':
    unittest.main()
