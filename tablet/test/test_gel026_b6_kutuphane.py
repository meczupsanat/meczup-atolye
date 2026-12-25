"""GEL-026-B6 · Etiketli kütüphane + başarısız istem kara listesi (0 token).

- Esere kaydedilen dosya 4 eksende kendiliğinden etiketlenir (işlev, duygu, içerik, biçim); sahip etiket girmez.
- Kütüphane aynı serideki eserleri de kapsar; reddedilen dosya aramaya girmez.
- Sahibin reddettiği Suno denemesi tek satır (istem + neden) kalır; aynı denemeye ikinci kez kredi harcanmaz.
- Sahibin iki kez beğendiği istem kalıbı saklanır; Müzik/Kurgu ajanının istemine `kutuphane` kartı girer.
- Oda teslimi onayı/düzeltmesi bu işten açılan üretimi başarılı/reddedilmiş sayar (not o üretimi kastediyorsa).
- Reddedilen ağır dosya 7 gün sonra gece kalkar; istem ve nedeni kalır.
"""
import json
from datetime import datetime, timedelta, timezone

import atelier_hierarchy
import atolye
import company_ops
import kutuphane
import project_center
import suno_music
import workspace_tools as studio
import test_s26_suno_uretim as suno_tests

MP3 = suno_tests.MP3


class B6LibraryTest(suno_tests.SunoBase):
    def setUp(self):
        super().setUp()
        with atolye.database() as db:
            db.execute('UPDATE works SET title=? WHERE id=?', ('Eşik', self.work))
            self.other = studio.identifier()
            db.execute('INSERT INTO works VALUES(?,?,?,?,?)', (self.other, 'O Tek Virane', 'Şarkı',
                                                               json.dumps(list(studio.ROOMS)), studio.stamp()))
            for w in (self.work, self.other):
                db.execute("INSERT OR REPLACE INTO project_profiles VALUES(?,NULL,'Eşik Serisi','Şarkı','{}')", (w,))

    def save(self, work, name, room='Müzisyen', agent='Müzisyen', raw=MP3):
        with atolye.database() as db:
            return project_center.save_file(db, atolye.asset_root(), work, name, raw, room=room, agent=agent)['asset']

    def tags(self, asset):
        with atolye.database() as db:
            return dict(db.execute('SELECT * FROM asset_tags WHERE asset=?', (asset,)).fetchone())

    def test_saved_files_are_tagged_on_four_axes_and_series_library_is_searched(self):
        song = self.save(self.other, 'Gece · Suno üret 1.mp3')
        cover = self.save(self.work, 'Eşik kapak.png', room='Kurgu', agent='Video Kurgucusu', raw=b'\x89PNG' + b'0' * 64)
        with atolye.database() as db:
            kutuphane.tag(db, song, room='Müzisyen', text='melancholic piano, slow strings')
        got = self.tags(song)
        self.assertEqual((got['islev'], got['duygu'], got['bicim']), ('müzik', 'hüzünlü', 'ses'))
        self.assertEqual(got['icerik'], 'O Tek Virane · seri: Eşik Serisi')
        self.assertEqual((self.tags(cover)['islev'], self.tags(cover)['bicim']), ('kapak', 'görsel'))
        with atolye.database() as db:
            hits = kutuphane.search(db, self.work, islev='müzik', duygu='hüzünlü')
        self.assertEqual([(h['ad'], h['eser']) for h in hits], [('Gece · Suno üret 1.mp3', 'O Tek Virane')])

    def test_rejected_suno_attempt_is_one_line_and_never_spends_credit_again(self):
        self.connect()
        first = self.job()
        with atolye.database() as db:
            db.execute("UPDATE suno_jobs SET state='tamam',assets='[]',remote='{}' WHERE id=?", (first['id'],))
        self.fx.api('/api/suno', {'action': 'undo', 'id': first['id']})
        with atolye.database() as db:
            rows = [dict(r) for r in db.execute('SELECT * FROM istem_sonuclari')]
        self.assertEqual(len(rows), 1)
        self.assertEqual((rows[0]['outcome'], rows[0]['prompt'], rows[0]['reason']),
                         ('ret', 'akustik gitar, piyano', 'Sahip geri aldı'))
        again = self.job()                       # aynı stil + aynı söz = aynı deneme
        other = self.job(params={})              # aynı deneme ikinci kez
        with atolye.database() as db:
            db.execute("UPDATE suno_jobs SET style='piyano, akustik gitar' WHERE id=?", (other['id'],))  # sıra farkı aynı
        fresh_style = None
        with atolye.database() as db:
            fresh_style = suno_music.create(db, work=self.work, title='Eşik', style='yaylı, dingin',
                                            lyrics='Zamanın sonsuzluğunu ararken\nbir eşikte durdum.', lyrics_source='talimat')
        fake = suno_tests.FakeSuno()
        self.run_jobs(fake)
        for blocked in (again, other):
            row = self.state(blocked['id'])
            self.assertEqual(row['state'], 'hata')
            self.assertIn('daha önce reddedildi (Sahip geri aldı)', row['note'])
            self.assertEqual(row['spent'], 0)
        sent = [c[1]['style'] for c in fake.calls if c[0] == 'create_song']
        self.assertEqual(sent, ['yaylı, dingin'])  # yalnız yeni deneme Suno'ya gitti
        self.assertNotEqual(self.state(fresh_style['id'])['state'], 'hata')

    def test_twice_liked_pattern_is_kept_and_agent_prompt_carries_library_card(self):
        self.connect()
        for _ in range(2):
            job = self.job()
            self.run_jobs(suno_tests.FakeSuno())
            suno_music.choose(atolye.database, atolye.asset_root(), job['id'], 'c1', caller=suno_tests.FakeSuno(),
                              http=suno_tests.http_ok)
        with atolye.database() as db:
            self.assertEqual(kutuphane.patterns(db, 'suno', work=self.work),
                             [{'kalip': 'akustik gitar, piyano', 'basari': 2}])
            kutuphane.record(db, source='suno:eski', kind='suno', prompt='trap beat, autotune', fp='x', outcome='ret',
                             work=self.other, room='Müzisyen', reason='Meczup sesine yabancı')
            prompt = atelier_hierarchy._specialist_prompt(
                db, self.work, {'room': 'Müzisyen', 'agent': 'Müzisyen', 'title': 'Müzik', 'focus': 'Şarkı'},
                'Şarkıyı üret', 0, 1, root=atolye.asset_root())
            plain = atelier_hierarchy._specialist_prompt(
                db, self.work, {'room': 'Redaktör', 'agent': 'Redaktör', 'title': 'Metin', 'focus': 'Tanıtım'},
                'Tanıtım yaz', 0, 1, root=atolye.asset_root())
        self.assertIn('"kutuphane"', prompt)
        self.assertIn('Eşik · Suno üret 1.mp3 · müzik/ses · Eşik', prompt)
        self.assertIn('akustik gitar, piyano (2 kez beğenildi)', prompt)
        self.assertIn('trap beat, autotune → Meczup sesine yabancı', prompt)  # aynı serinin reddi
        self.assertNotIn('"kutuphane"', plain)

    def test_delivery_verdict_counts_generation_and_rejected_heavy_file_leaves_after_seven_days(self):
        with atolye.database() as db:
            job = company_ops.make_job(db, {'work': self.work, 'room': 'Müzisyen', 'agent': 'Müzisyen',
                                            'title': 'Eşik şarkısı', 'brief': 'Şarkıyı hazırla.'})
            company_ops.delivery_action(db, {'job': job, 'version': 0, 'action': 'deliver',
                                             'note': 'SUNO üret · akustik gitar, piyano'}, atolye.asset_root(), auto=True)
        asset = self.save(self.work, 'Eşik · Suno üret 1.mp3')
        made = self.job(job=job)
        with atolye.database() as db:
            db.execute("UPDATE suno_jobs SET state='tamam',assets=? WHERE id=?",
                       (json.dumps([{'asset': asset, 'name': 'x'}]), made['id']))
            version = db.execute('SELECT MAX(version) FROM company_deliveries WHERE job=?', (job,)).fetchone()[0]
            company_ops.delivery_action(db, {'job': job, 'version': version, 'action': 'revise',
                                             'note': 'Müzik fazla hareketli, tempo düşsün.'}, atolye.asset_root())
            row = dict(db.execute('SELECT * FROM istem_sonuclari').fetchone())
            self.assertEqual((row['outcome'], row['reason'], row['asset']),
                             ('ret', 'Müzik fazla hareketli, tempo düşsün.', asset))
            self.assertEqual(kutuphane.search(db, self.work, islev='müzik'), [])  # reddedilen arama dışı
            path = atolye.asset_root() / asset
            self.assertEqual(kutuphane.prune(db, atolye.asset_root()), 0)  # 7 gün dolmadı: Geri al payı
            self.assertTrue(path.exists())
            later = datetime.now(timezone.utc) + timedelta(days=kutuphane.KEEP_DAYS + 1)
            self.assertEqual(kutuphane.prune(db, atolye.asset_root(), later), 1)
            self.assertFalse(path.exists())
            self.assertIsNone(db.execute('SELECT 1 FROM assets WHERE id=?', (asset,)).fetchone())
            self.assertEqual(kutuphane.blacklist(db, 'suno', work=self.work),
                             ['akustik gitar, piyano → Müzik fazla hareketli, tempo düşsün.'])

    def test_text_only_correction_does_not_blacklist_music(self):
        with atolye.database() as db:
            job = company_ops.make_job(db, {'work': self.work, 'room': 'Müzisyen', 'agent': 'Müzisyen',
                                            'title': 'Eşik şarkısı', 'brief': 'Şarkıyı hazırla.'})
            company_ops.delivery_action(db, {'job': job, 'version': 0, 'action': 'deliver', 'note': 'Teslim'},
                                        atolye.asset_root(), auto=True)
        made = self.job(job=job)
        with atolye.database() as db:
            db.execute("UPDATE suno_jobs SET state='tamam' WHERE id=?", (made['id'],))
            version = db.execute('SELECT MAX(version) FROM company_deliveries WHERE job=?', (job,)).fetchone()[0]
            company_ops.delivery_action(db, {'job': job, 'version': version, 'action': 'revise',
                                             'note': 'Başlıktaki yazım hatasını düzelt.'}, atolye.asset_root())
            self.assertIsNone(db.execute('SELECT 1 FROM istem_sonuclari').fetchone())


if __name__ == '__main__':
    import unittest
    unittest.main()
