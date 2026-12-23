"""L10 (K13) · Hak kapısı bütün yayın yollarında (yol haritası 27; kurulum öncesi inceleme Tur 4, 16 Aralık 2026).

Eskiden ``hak_kapisi.gate`` yalnız bölüm yayın önizlemesinde çalışıyordu; sohbetteki "paylaş", yayın takvimi ve yayın
döngüsü kapıdan geçmiyordu. "kendi değil, Pexels" cevabı "kendi" okunuyor, Android paylaşımıyla gelen (başkasının
olabilecek) dosya sahibin yüklemesi sayılıyordu.
"""
import unittest
from datetime import datetime, timedelta, timezone

import atolye
import hak_kapisi
import meczup_ihtiyac
import test_paylasim
from test_m26_is_sonuc import Fixture


class OwnAnswerReading(unittest.TestCase):
    def test_negated_kendi_is_not_own(self):
        self.assertTrue(hak_kapisi.own('kendi çekimim'))
        self.assertTrue(hak_kapisi.own('ben çektim'))
        self.assertTrue(hak_kapisi.own('kendi çekimim, başkasının değil'))
        self.assertFalse(hak_kapisi.own('kendi değil, Pexels ücretsiz lisans'))
        self.assertFalse(hak_kapisi.own('benim kendi çekimim değil, arkadaşımın'))
        self.assertFalse(hak_kapisi.own('kendim çekmedim'))
        self.assertTrue(hak_kapisi.says_nothing('kendi değil'))
        self.assertFalse(hak_kapisi.says_nothing('kendi değil, Unsplash'))


class PublicationGate(Fixture):
    def setUp(self):
        super().setUp()
        self.failing = False

    def stock_asset(self, name='pexels-gece-sokak.mp4'):
        asset = atolye.studio.identifier()
        atolye.asset_root().mkdir(parents=True, exist_ok=True)
        (atolye.asset_root() / asset).write_bytes(b'0' * 64)
        with atolye.database() as db:
            db.execute('INSERT INTO assets VALUES (?,?,?,?,?,?)', (asset, self.fx.work, name, 64, None,
                                                                   atolye.studio.stamp()))
        return asset

    def planned(self, asset, due=None, status='Planlandı'):
        pid = atolye.studio.identifier()
        due = due or datetime.now(timezone.utc).isoformat(timespec='microseconds')
        with atolye.database() as db:
            db.execute("INSERT INTO publication(id,platform,account,title,body,work,asset,due,status,created,mode) "
                       "VALUES(?,'Instagram','hesap','Gece','Gece iner.',?,?,?,?,?,'manual')",
                       (pid, self.fx.work, asset, due, status, atolye.studio.stamp()))
        return pid

    def status(self, pid):
        with atolye.database() as db:
            return db.execute('SELECT status FROM publication WHERE id=?', (pid,)).fetchone()[0]

    def needs(self):
        with atolye.database() as db:
            return [dict(r) for r in db.execute("SELECT * FROM run_needs WHERE kind='release_rights' ORDER BY created")]

    def test_publication_loop_holds_unknown_file_and_answer_releases_it(self):
        pid = self.planned(self.stock_asset())
        atolye.publication_tick()
        self.assertEqual(self.status(pid), 'Kaynak bekliyor')  # elle yayına bile düşmedi
        [need] = self.needs()
        self.assertTrue(need['text'].startswith('Gönderiyi yayına çıkarmadan önce şu dosyanın kaynağını'))
        atolye.publication_tick()
        self.assertEqual(len(self.needs()), 1)  # bir kez sorar
        self.assertEqual(self.say('kendi değil')['reply'], 'Peki nereden geldi, lisansı ne? (Site adı ve lisans yeter.)')
        self.assertEqual(self.status(pid), 'Kaynak bekliyor')
        reply = self.say('Pexels, ücretsiz lisans')['reply']  # soru son söz değil; açık kaynak cevabı yine ona gider
        self.assertEqual(reply, 'Kaynağı ve lisansı kaydettim; bekleyen Instagram gönderisi yeniden sırada.')
        self.assertEqual(self.status(pid), 'Planlandı')
        atolye.publication_tick()
        self.assertEqual(self.status(pid), 'Elle yayın bekliyor')

    def test_far_future_post_is_not_asked_yet_and_own_files_pass(self):
        later = (datetime.now(timezone.utc) + timedelta(days=5)).isoformat(timespec='microseconds')
        far = self.planned(self.stock_asset(), due=later)
        own = self.planned(self.stock_asset('gece-klibi.mp4'))
        atolye.publication_tick()
        self.assertEqual(self.status(far), 'Planlandı')
        self.assertEqual(self.status(own), 'Elle yayın bekliyor')
        self.assertEqual(self.needs(), [])

    def test_chat_share_is_held_when_the_works_file_is_unknown(self):
        run = self.launch()
        asset = self.stock_asset('freepik-kapak.png')
        made = {'text': 'Gece iner.', 'media': [{'asset': asset, 'name': 'freepik-kapak.png', 'kind': 'image'}],
                'kind': 'image'}
        with unittest.mock.patch.object(atolye.yayin_plani, 'product', return_value=made):
            reply = self.say("Instagram'da paylaş")['reply']
        self.assertEqual(reply, '“Eşik” işini paylaşıma verdim: Instagram. Instagram gönderisi bekliyor: dosyanın kaynağını sordum.')
        self.assertEqual(self.state(run)[0], 'approved')
        with atolye.database() as db:
            self.assertEqual(db.execute('SELECT status FROM publication WHERE work=?', (self.fx.work,)).fetchone()[0],
                             'Kaynak bekliyor')
            self.assertEqual([i['need_kind'] for i in meczup_ihtiyac.items(db)], ['release_rights'])

    def test_calendar_draft_asks_right_away(self):
        asset = self.stock_asset('unsplash-deniz.jpg')
        due = (datetime.now(timezone.utc) + timedelta(days=2)).isoformat(timespec='microseconds')
        self.fx.api('/api/yayin', {'platform': 'Instagram', 'title': 'Deniz', 'body': 'Deniz.', 'work': self.fx.work,
                                   'asset': asset, 'due': due, 'mode': 'manual', 'account': 'hesap', 'cadence': 0})
        self.assertEqual(len(self.needs()), 1)

    def test_cancel_works_while_waiting_for_source(self):
        pid = self.planned(self.stock_asset())
        atolye.publication_tick()
        with atolye.database() as db:
            self.assertEqual(atolye.studio.publication_action(db, {'id': pid, 'action': 'cancel'}), 1)


class SharedFileIsNotOwn(test_paylasim.PaylasimTest):
    def test_android_share_marks_the_file_and_its_source_is_asked_before_release(self):
        self.share('Eşik IMG-20261215-WA0007.jpg')
        with atolye.database() as db:
            asset, work = db.execute('SELECT id,work FROM assets').fetchone()
            self.assertEqual(hak_kapisi.unknown(db, work, [asset]), [{'id': asset, 'name': 'Eşik IMG-20261215-WA0007.jpg'}])
            hak_kapisi.record(db, work, asset, 'kendi çekimim')
            self.assertEqual(hak_kapisi.unknown(db, work, [asset]), [])

    def test_held_share_marks_after_the_owner_names_the_work(self):
        self.share('IMG-20261213-WA0004.jpg')
        self.say('Kuyu')
        with atolye.database() as db:
            asset = db.execute('SELECT id FROM assets').fetchone()[0]
            self.assertEqual(db.execute('SELECT origin FROM asset_rights WHERE asset=?', (asset,)).fetchone()[0],
                             'paylasim')


if __name__ == '__main__':
    unittest.main()
