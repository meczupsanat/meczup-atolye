"""L10 (K5) · Sonuç komutları açık sorudan önce gelir (kurulum öncesi inceleme, 16 Aralık 2026).

Tur 2'de "paylaş"tan sonra açılan "gönderinin bağlantısını yaz" sorusu sahibin "sil" cevabını yuttu
(`elle_yayin.reply`: "Gönderinin bağlantısını göremedim…"). Artık kesin bir sonuç komutu (sil · kısa "paylaş" ·
açık teşekkür · "düzelt …") açık sorudan önce sonuca gider; "paylaşıldıktan sonra sil" de işi ve henüz çıkmamış
gönderileri geri çeker, "geri al" hepsini geri getirir. Sorunun kendi cevapları ("paylaştım: <bağlantı>", "tamam")
soruya gitmeye devam eder.
"""
import unittest

import atolye
import chain_keeper
import elle_yayin
import meczup_ihtiyac
from test_m26_is_sonuc import Fixture


class ResultCommandFirst(Fixture):
    def setUp(self):
        super().setUp()
        self.failing = False

    def publications(self):
        with atolye.database() as db:
            return [tuple(r) for r in db.execute('SELECT platform,status FROM publication WHERE work=? ORDER BY platform',
                                                 (self.fx.work,))]

    def manual_due(self):
        """Hesap bağlı değil: gönderi elle yayına düşer, Meczup bağlantıyı sorar (Tur 2'deki durum)."""
        with atolye.database() as db:
            db.execute('BEGIN IMMEDIATE')
            atolye.studio.advance_publications(db)
            return elle_yayin.post_asks(db)

    def link_questions(self):
        with atolye.database() as db:
            return [n for n in meczup_ihtiyac.waiting(db, conversation='meczup') if n['kind'] == 'publication_link']

    def test_delete_after_share_is_not_swallowed_by_the_link_question(self):
        run = self.launch()
        self.assertEqual(self.say("X'te paylaş")['reply'], '“Eşik” işini paylaşıma verdim: X.')
        self.assertEqual(self.manual_due(), 1)
        self.assertEqual(len(self.link_questions()), 1)
        reply = self.say('sil')['reply']
        self.assertEqual(reply, '“Eşik” işini sildim. X gönderisini de iptal ettim. İstersen “geri al” de.')
        self.assertEqual(self.state(run), ('removed', 'cancelled'))
        self.assertEqual(self.publications(), [('X', 'İptal edildi')])
        self.assertEqual(self.link_questions(), [])  # gönderi iptal: soru kendiliğinden kapanır
        self.assertEqual(self.say('geri al')['reply'], '“Eşik” işini geri getirdim.')
        self.assertEqual(self.state(run), ('approved', 'completed'))
        self.assertEqual(self.publications(), [('X', 'Elle yayın bekliyor')])

    def test_link_answer_still_goes_to_the_question(self):
        self.launch()
        self.say("X'te paylaş")
        self.manual_due()
        reply = self.say('paylaştım: https://x.com/meczup/status/1')['reply']
        self.assertEqual(reply[:10], 'Kaydettim:')
        self.assertEqual(self.publications(), [('X', 'Elle yayımlandı')])

    def test_already_published_post_is_named_not_cancelled(self):
        self.launch()
        self.say("X'te paylaş")
        self.manual_due()
        self.say('https://x.com/meczup/status/2')
        reply = self.say('bunu sil')['reply']
        self.assertEqual(reply, '“Eşik” işini sildim. X gönderisi çıkmıştı; onu platformdan kaldırmak sende. İstersen “geri al” de.')
        self.assertEqual(self.publications(), [('X', 'Elle yayımlandı')])

    def test_thanks_reaches_the_result_while_an_older_link_question_is_open(self):
        first = self.launch()
        self.say("X'te paylaş")
        self.manual_due()
        second = self.launch()  # yeni sonuç geldi; eski bağlantı sorusu hâlâ açık
        with atolye.database() as db:
            db.execute("UPDATE meczup_conversation SET created='9999' WHERE id=(SELECT notice FROM run_needs "
                       "WHERE kind='publication_link')")  # soru sohbetin son sözü
        self.assertEqual(self.say('Teşekkürler')['reply'], 'Rica ederim. “Eşik · Antropoloji” işini kapattım.')
        self.assertEqual(self.state(second)[0], 'approved')
        self.assertEqual(self.state(first)[0], 'approved')
        self.assertEqual(len(self.link_questions()), 1)  # soru yerinde

    def test_only_firm_commands_jump_the_queue(self):
        self.assertEqual(chain_keeper.command('sil'), ('delete', None))
        self.assertEqual(chain_keeper.command('paylaş')[0], 'share')
        self.assertEqual(chain_keeper.command('eline sağlık')[0], 'approve')
        self.assertEqual(chain_keeper.command('düzelt: başlığı kısalt')[0], 'revise')
        self.assertIsNone(chain_keeper.command('paylaştım'))  # bağlantı sorusunun cevabı
        self.assertIsNone(chain_keeper.command('gönderdik'))
        self.assertIsNone(chain_keeper.command('tamam'))  # oda önerisine "evet"
        self.assertIsNone(chain_keeper.command('Gece iner, yerine yıldız olsun'))  # Suno sözü
        self.assertIsNone(chain_keeper.command('teşekkürler ama girişi uzat'))  # düzeltme; soru yoksa M26 okur

    def test_delete_after_a_day_does_not_reach_an_old_decision(self):
        run = self.launch()
        self.say('Teşekkürler')
        with atolye.database() as db:
            db.execute("UPDATE chain_results SET decided='2000-01-01T00:00:00+00:00' WHERE run=?", (run,))
            self.assertIsNone(chain_keeper.recent_decided(db, 'meczup'))
        self.assertEqual(self.state(run)[0], 'approved')

    def test_delete_with_nothing_to_delete_falls_through(self):
        with atolye.database() as db:
            self.assertIsNone(chain_keeper.recent_decided(db, 'meczup'))
        self.assertIsNone(atolye.Handler.result_command_first(None, 'sil', 'meczup'))


if __name__ == '__main__':
    unittest.main()
