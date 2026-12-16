"""L9 (Ö3, Ö31, Ö45'in soru kısmı, Ö54, Tur 6 telefon küçüğü): "Meczup sorar" kalıbı.

Sahip kararı (9 Aralık): kayıt ya da bağlantı gerektiren bir eksik varsa Meczup sorar, sahip doğal dille cevaplar;
komut kalıbı ezberletilmez, Ayarlar'a yönlendirilmez.
- Gece yedeği parolası yoksa Meczup sohbette, Bugün'de ve telefon Onay'da sorar; parola sorunun altındaki gizli
  kutuya iki kez yazılır, kasaya gider. Sohbete yazılan parola sohbet kaydına düşmez ve parola sayılmaz.
- Parola varken Drive için Google bağlı değilse Meczup bağlamayı sorar. "Sonra" denirse üç gün sorulmaz.
- Bugün ve telefon özeti "Ayarlar → …" demez.
- Suno'nun söz sorusuna sohbetten düz cevap verilir; adında "söz" geçmeyen .txt de söz olur. Sonuç komutları
  ("sil", "düzelt") yutulmaz.
"""
import uuid
from datetime import datetime, timedelta, timezone
from unittest.mock import patch
import unittest

import atolye
import chain_voice
import meczup_ihtiyac
import nightly_backup
import suno_music
import yedek_sorusu
import test_workflow_operations as fixtures
from test_gel025_persistent_and_multiaccount import _reset_atolye_globals

PASSWORD = 'Uzun-Yedek-Parolasi-2026'


class Base(unittest.TestCase):
    def setUp(self):
        _reset_atolye_globals()
        self.fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(_reset_atolye_globals)
        self.addCleanup(self.fx.doCleanups)
        kicker = patch.object(atolye, 'kick_suno', lambda: None)
        kicker.start()
        self.addCleanup(kicker.stop)

    def say(self, message):
        return self.fx.api('/api/meczup-sohbet', {'mode': 'local', 'message': message,
                                                  'request_id': uuid.uuid4().hex})

    def needs(self, kind):
        with atolye.database() as db:
            return [i for i in meczup_ihtiyac.items(db) if i['need_kind'] == kind]


class BackupAsks(Base):
    def test_password_is_asked_in_chat_and_today_and_set_in_place(self):
        atolye.backup_questions()
        atolye.backup_questions()  # ikinci tur aynı soruyu yeniden açmaz
        items = self.needs('backup_password')
        self.assertEqual(len(items), 1)
        self.assertTrue(items[0]['tablet_only'])
        self.assertIn('gizli kutuya iki kez yaz', items[0]['title'])
        listed = self.fx.api('/api/meczup-sohbet')
        notice = [t for t in listed['turns'] if t['mode'] == 'bildirim' and 'Gece yedeği için' in t['answer']]
        self.assertEqual(len(notice), 1)
        self.assertEqual(listed['owner_asks'][notice[0]['request_id']]['need_kind'], 'backup_password')
        today = [i for i in self.fx.api('/api/bugun')['items'] if i.get('need_kind') == 'backup_password']
        self.assertEqual(len(today), 1)
        self.assertEqual(today[0]['lane'], 'approval')
        # Bugün ve telefon özeti Ayarlar'a yönlendirmez.
        nightly_backup.cycle(atolye.database, atolye.DB.parent)
        phone = self.fx.api('/api/telefon-ozet')
        lines = ' '.join(phone['brief'].get('lines') or [])
        self.assertIn('Gece yedeği henüz alınmadı (Yedek parolası belirlenmedi); Meczup soruyor.', lines)
        self.assertNotIn('Ayarlar', lines)
        self.assertEqual([n['need_kind'] for n in phone['owner_needs']], ['backup_password'])
        self.assertIn('need_reply', atolye.PHONE_CHAT_ACTIONS['/api/hiyerarsi-islem'])
        # Gizli kutu → doğrudan kasaya; soru kapanır, sıradaki eksik (Drive için Google) sorulur.
        self.fx.api('/api/gece-yedegi', {'action': 'password', 'password': PASSWORD, 'confirm': PASSWORD})
        self.assertEqual(nightly_backup.password(atolye.DB.parent), PASSWORD)
        self.assertEqual(self.needs('backup_password'), [])
        google = self.needs('backup_google')
        self.assertEqual(len(google), 1)
        self.assertEqual(google[0]['apply_label'], 'Google’ı bağla')
        with atolye.database() as db:
            chat = ' '.join(r[0] + r[1] for r in db.execute('SELECT message,answer FROM meczup_conversation'))
        self.assertNotIn(PASSWORD, chat)

    def test_password_typed_into_chat_is_not_kept_anywhere(self):
        atolye.backup_questions()
        self.say('merhaba')  # soru artık son söz değil; parola yine yakalanır
        reply = self.say(PASSWORD)
        self.assertIn('Parolayı sohbete yazma', str(reply))
        with atolye.database() as db:
            rows = [tuple(r) for r in db.execute('SELECT message,answer FROM meczup_conversation')]
            asked = [r[0] for r in db.execute('SELECT message FROM meczup_conversation_requests')]
        self.assertFalse(any(PASSWORD in m + a for m, a in rows), rows)
        self.assertFalse(any(PASSWORD in (m or '') for m in asked))
        self.assertIn(yedek_sorusu.REDACTED, [m for m, _ in rows])
        self.assertEqual(nightly_backup.password(atolye.DB.parent), '')  # sohbetten parola kaydedilmez
        # Başka söz yutulmaz: sohbet olağan akar.
        self.assertIsNone(atolye.need_reply('göç üzerine bir şey konuşalım', 'meczup'))

    def test_later_means_three_quiet_days(self):
        atolye.backup_questions()
        need = self.needs('backup_password')[0]['id']
        self.assertIn('3 gün sonra', atolye.need_decide(need, 'decline'))
        atolye.backup_questions()
        self.assertEqual(self.needs('backup_password'), [])
        later = datetime.now(timezone.utc) + timedelta(days=4)
        with atolye.database() as db:
            self.assertEqual(yedek_sorusu.sync(db, atolye.DB.parent, False, now=later), ['backup_password'])

    def test_no_owner_directions_to_settings_in_backup_texts(self):
        for text in (nightly_backup.NO_GOOGLE, yedek_sorusu.PASSWORD_TEXT, yedek_sorusu.GOOGLE_TEXT):
            self.assertNotIn('Ayarlar', text)
            self.assertNotIn('Bağlantılar', text)
        self.assertTrue(nightly_backup.needs_owner(nightly_backup.NO_GOOGLE))


class SunoLyricsInChat(Base):
    LYRICS = 'Gece iner sessizce\nyıldız düşer avuca'

    def waiting_job(self):
        with atolye.database() as db:
            suno_music.initialize(db)
            job = suno_music.create(db, work=self.fx.work, title='Gece Şarkısı', state='soru', reason='soz',
                                    note=suno_music.LYRICS_ASK)['id']
            chain_voice.sync(db)
        return job

    def row(self, job):
        with atolye.database() as db:
            return dict(db.execute('SELECT state,lyrics,lyrics_source FROM suno_jobs WHERE id=?', (job,)).fetchone())

    def test_plain_lyrics_in_chat_resume_the_job(self):
        job = self.waiting_job()
        self.assertNotIn('Söz:', suno_music.LYRICS_ASK)
        self.assertIsNone(atolye.suno_chat_lyrics('sil'))  # sonuç komutu yutulmaz
        self.assertIsNone(atolye.suno_chat_lyrics('bunu düzelt'))
        self.assertIsNone(atolye.suno_chat_lyrics('sözü sen mi yazacaksın?'))
        self.assertEqual(self.row(job)['state'], 'soru')
        reply = self.say(self.LYRICS)
        self.assertIn('sözleri aldım', str(reply))
        self.assertEqual(self.row(job), {'state': 'bekliyor', 'lyrics': self.LYRICS, 'lyrics_source': 'sohbet'})

    def test_lyrics_not_addressed_need_a_header(self):
        job = self.waiting_job()
        self.say('merhaba')  # soru artık son söz değil
        self.assertIsNone(atolye.suno_chat_lyrics('bugün hava çok güzel değil mi gerçekten'))
        self.assertEqual(self.row(job)['state'], 'soru')
        self.assertTrue(atolye.suno_chat_lyrics('Söz:\n' + self.LYRICS))
        self.assertEqual(self.row(job)['lyrics'], self.LYRICS)

    def test_txt_without_soz_in_its_name_is_lyrics(self):
        job = self.waiting_job()
        self.fx.asset('Gece Şarkısı.txt', (self.LYRICS + '\n').encode())
        self.assertEqual(self.row(job), {'state': 'bekliyor', 'lyrics': self.LYRICS,
                                         'lyrics_source': 'dosya: Gece Şarkısı.txt'})


if __name__ == '__main__':
    unittest.main()
