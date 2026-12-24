"""L10 (K6, K12) · "paylaş" platformu içeriğe göre seçer, yayına işin kendi çıktısını koyar (16 Aralık 2026).

Tur 2: deneme yazısı sabit YouTube + X + Instagram'a verildi. Tur 4: yayın metni zincirin iç özeti ("Ne oldu: 1 aşama
tamamlandı…"), dosyası eserin en yeni ham MP4'ü oldu. Sahip: varsayılan bütün platformlar, her biri kendi yapısında;
uymuyorsa atla (şablon değil, refleks: başlangıç davranışı + ölçme + kendini değiştirme).
"""
import json
import unittest
from unittest.mock import patch

import atolye
import platform_metni
import yayin_plani
from test_m26_is_sonuc import ESSAY, Fixture


class ShareByContent(Fixture):
    def setUp(self):
        super().setUp()
        self.failing = False

    def publications(self):
        with atolye.database() as db:
            return [dict(r) for r in db.execute('SELECT platform,body,asset,status FROM publication WHERE work=? '
                                                'ORDER BY platform', (self.fx.work,))]

    def add_asset(self, name):
        asset = atolye.studio.identifier()
        (atolye.asset_root() / asset).write_bytes(b'0' * 64)
        with atolye.database() as db:
            db.execute('INSERT INTO assets VALUES (?,?,?,?,?,?)', (asset, self.fx.work, name, 64, None,
                                                                   atolye.studio.stamp()))
        return asset

    def test_essay_goes_only_where_text_fits_and_says_why_in_one_line(self):
        run = self.launch()
        self.add_asset('flow-sahne1.mp4')  # eserin en yeni ham MP4'ü: bu işin çıktısı değil
        reply = self.say('Paylaş')['reply']
        self.assertEqual(reply, '“Eşik” işini paylaşıma verdim: X. YouTube ve TikTok’a vermedim: video gerekir; '
                                'Instagram’a vermedim: görsel ya da video gerekir.')
        self.assertEqual(self.state(run)[0], 'approved')
        [pub] = self.publications()
        self.assertEqual((pub['platform'], pub['asset']), ('X', None))
        self.assertTrue(ESSAY.startswith(pub['body'].rstrip('…')[:60]), pub['body'])
        self.assertLessEqual(len(pub['body']), 280)
        self.assertNotIn('Ne oldu', pub['body'])
        self.assertNotIn('Önerim', pub['body'])
        with atolye.database() as db:
            self.assertEqual(tuple(db.execute('SELECT platform,kind FROM share_platform_choices').fetchone()),
                             ('X', 'text'))

    def test_named_platform_that_does_not_fit_is_refused_and_nothing_is_approved(self):
        run = self.launch()
        reply = self.say("YouTube'da paylaş")['reply']
        self.assertEqual(reply, '“Eşik”: Bunu paylaşıma vermedim: YouTube’a video gerekir; elimdeki bir yazı.')
        self.assertEqual(self.state(run)[0], 'awaiting_owner_approval')
        self.assertEqual(self.publications(), [])
        self.assertEqual(self.say("X'te paylaş")['reply'], '“Eşik” işini paylaşıma verdim: X.')

    def test_no_product_no_publication(self):
        run = self.launch()
        with atolye.database() as db:
            db.execute("UPDATE chain_results SET text='',content='' WHERE run=?", (run,))
            share = yayin_plani.plan(db, atolye.asset_root(), run, 1)
        self.assertEqual(share['entries'], [])
        self.assertEqual(share['refusal'], 'Paylaşacak bir şey yok: bu işten yayımlanacak metin ya da dosya çıkmadı.')

    def test_work_output_video_goes_everywhere_in_each_platforms_shape(self):
        run = self.launch()
        long_text = ('Gece iner. ' * 60).strip()
        made = {'text': long_text, 'media': [{'asset': 'klip', 'name': 'klip.mp4', 'kind': 'video'}], 'kind': 'video'}
        with atolye.database() as db, patch.object(yayin_plani, 'product', return_value=made):
            share = yayin_plani.plan(db, atolye.asset_root(), run, 1, title='Gece')
            self.assertEqual(share['eksik'], ['YouTube', 'Instagram', 'TikTok', 'X'])  # B7: kimseye kesik ya da kopya metin yok
            alone = yayin_plani.plan(db, atolye.asset_root(), run, 1, title='Gece', modelsiz=True)
            platform_metni.sakla(db, run, 1, {p: f'{p} kendi metni.' for p in share['eksik']}, {})
            share = yayin_plani.plan(db, atolye.asset_root(), run, 1, title='Gece')
        self.assertEqual([e['platform'] for e in share['entries']], ['YouTube', 'Instagram', 'TikTok', 'X'])
        self.assertTrue(all(e['asset'] == 'klip' for e in share['entries']))
        bodies = {e['platform']: e['body'] for e in share['entries']}
        self.assertEqual(bodies, {p: f'{p} kendi metni.' for p in bodies})
        self.assertEqual({e['platform']: e['body'] for e in alone['entries'] if e['body']}, {'YouTube': long_text})  # model yok: sığan ilk yer
        self.assertEqual((share['skipped'], share['eksik']), ([], []))


class PlatformReflex(Fixture):
    """Ölçülen tepkiyle kendini değiştirme: aynı tür son 3 gönderide tutmadıysa atlanır, her 5'te bir yeniden denenir."""

    def setUp(self):
        super().setUp()
        self.failing = False

    def measured(self, n, kind, likes):
        now = atolye.studio.stamp()
        with atolye.database() as db:
            yayin_plani.initialize(db)
            pid = atolye.studio.identifier()
            db.execute("INSERT INTO publication(id,platform,account,title,body,work,due,status,created,mode) "
                       "VALUES(?,'X','hesap','t','b',?,?,'Yayımlandı',?,'live')", (pid, self.fx.work, f'{now}{n:03d}', now))
            db.execute("INSERT INTO social_post_reads VALUES(?,?,?)", (pid, now, json.dumps({'likes': likes})))
            yayin_plani.record(db, pid, 'X', kind, self.fx.work)

    def test_weak_kind_is_skipped_then_retried(self):
        with atolye.database() as db:
            atolye.social_metrics.initialize(db)
        for i, likes in enumerate((90, 80, 100, 70)):
            self.measured(i, 'video', likes)
        for i in range(3):
            self.measured(10 + i, 'text', 3)
        run = self.launch()
        skips = []
        for _ in range(5):
            with atolye.database() as db:
                share = yayin_plani.plan(db, atolye.asset_root(), run, 1)
                yayin_plani.note_skips(db, share['skipped'], share['kind'])
            skips.append([p for p, _ in share['skipped'] if p == 'X'])
        self.assertEqual(skips, [['X'], ['X'], ['X'], ['X'], []])  # beşincide yeniden dener
        self.assertIn(('X', 'son 3 yazı gönderin orada tutmadı'), self.first_plan(run)['skipped'])
        self.assertIn('Bunu paylaşıma vermedim', self.first_plan(run)['refusal'])
        with atolye.database() as db:  # sahip adını söylerse ölçüm değil sahibin sözü geçer
            self.assertEqual([e['platform'] for e in yayin_plani.plan(db, atolye.asset_root(), run, 1,
                                                                       requested=['X'])['entries']], ['X'])

    def first_plan(self, run):
        with atolye.database() as db:
            db.execute('UPDATE share_platform_skips SET skipped=0')
            return yayin_plani.plan(db, atolye.asset_root(), run, 1)


class Shapes(unittest.TestCase):
    def test_x_body_is_one_post(self):
        text = '**Başlık**\n\n' + 'Uzun bir cümle ' * 40
        body = yayin_plani.body_for('X', 'B', text)
        self.assertLessEqual(len(body), 280)
        self.assertNotIn('**', body)
        self.assertTrue(body.endswith('…'))
        self.assertEqual(yayin_plani.body_for('X', 'Başlık', ''), 'Başlık')


if __name__ == '__main__':
    unittest.main()
