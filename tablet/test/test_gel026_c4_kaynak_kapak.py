"""GEL-026-C4 · Kaynak dünya + kapak son seçimi + ses kimliği (0 token).

* İz ve Gölge'de Görsel ve Kurgu istemine kaynak dünya kuralı; her Kurgu isteminde boş süs yasağı; sahibin yüklediği
  ses kaydı Kurgu/Müzik isteminde "dokunma" kuralıyla adıyla yer alır. Boş süs, kayda işlem ve kaynak dünyasız sahne
  Meczup'un son okumasına yerel ipucu olarak girer. KAYNAK DÜNYA satırı sahibe gitmez.
* Yayın paketindeki KAPAK satırları sonuçtan ayrılır; Meczup adayları aynı sohbete bir kez sorar (Bugün'e de düşer).
  "2" / "kapak ilki olsun" seçer; "sen seç" Meczup'un ilk adayını alır; seçilen kapak yüklenmiş YouTube videosuna
  kendiliğinden takılır; "üretilecek" kare seçildiyse esere gelen ilk uygun görsel kapak olur.
* Onaylanan işin dublaj sesi dilin ses kimliği olur; sonraki dublaj (serinin öteki bölümünde de) o sesle üretilir.
"""
import io
import struct
import unittest
import wave

import atelier_hierarchy
import atolye
import chain_keeper
import dubbing_studio
import kapak
import kaynak_dunya
import meczup_final_read
import meczup_ihtiyac
from test_m26_is_sonuc import ESSAY, Fixture

COVERED = (ESSAY + '\n'
           'KAPAK: plak.png — eski plağın yakın planı konuyu tek karede söylüyor\n'
           'KAPAK: nota.jpg — nota kâğıdı, dönemin dokusu\n'
           'KAPAK: üretilecek → stüdyoda tek mikrofon, sıcak lamba, yatay 16:9')


def _png(size=900):
    return b'\x89PNG\r\n\x1a\n' + b'0' * (size - 8)


def _wav():
    buf = io.BytesIO()
    with wave.open(buf, 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(24000)
        w.writeframes(struct.pack('<h', 0) * 2400)
    return buf.getvalue()


class FakeYouTube:
    def __init__(self):
        self.calls = []

    def set_thumbnail(self, account, video, content, mime):
        self.calls.append((account, video, len(content), mime))
        return {'ok': True}


class C4Test(Fixture):
    def setUp(self):
        super().setUp()
        self.failing = False
        self.answer = COVERED

    def add_file(self, name, content, owner=False, work=None):
        work = work or self.fx.work
        with atolye.database() as db:
            asset = atolye.studio.identifier()
            root = atolye.asset_root()
            root.mkdir(parents=True, exist_ok=True)
            (root / asset).write_bytes(content)
            db.execute('INSERT INTO assets VALUES (?,?,?,?,?,?)', (asset, work, name, len(content), None,
                                                                    atolye.studio.stamp()))
            if owner:
                kaynak_dunya.mark_owner(db, work, asset, name)
            elif kapak.on_image(db, work, asset, name):
                pass
        return asset

    def inceleme(self):
        with atolye.database() as db:
            atelier_hierarchy.save_work_dna(db, {'work': self.fx.work, 'dna_id': 'iz_ve_golge'})

    # ------------------------------------------------------------------ kaynak dünya

    def test_kurgu_prompt_carries_source_world_no_ornament_and_owner_recording_rules(self):
        self.add_file('A-konusmaci.wav', _wav(), owner=True)
        with atolye.database() as db:
            part = kaynak_dunya.prompt_part(db, self.fx.work, 'Kurgu', 'draft')
            self.assertEqual(part['bos_sus_yasagi'], kaynak_dunya.ORNAMENT_RULE)
            self.assertNotIn('kaynak_dunya', part)  # yalnız İz ve Gölge incelemesinde
            self.assertEqual(part['sahibin_kayitlari']['dosyalar'], ['A-konusmaci.wav'])
            self.assertEqual(set(kaynak_dunya.prompt_part(db, self.fx.work, 'Müzisyen', 'draft')), {'sahibin_kayitlari'})
            self.assertEqual(kaynak_dunya.prompt_part(db, self.fx.work, 'Redaktör', 'draft'), {})
        self.inceleme()
        with atolye.database() as db:
            self.assertEqual(kaynak_dunya.prompt_part(db, self.fx.work, 'Kurgu', 'draft')['kaynak_dunya'],
                             kaynak_dunya.WORLD_RULE)
            self.assertEqual(kaynak_dunya.prompt_part(db, self.fx.work, 'Kurgu', 'critique')['kaynak_dunya'],
                             kaynak_dunya.WORLD_CRITIQUE)
            stage = {'room': 'Kurgu', 'agent': 'Video Kurgucusu', 'title': 'Kurgu', 'focus': 'kurgu'}
            prompt = atelier_hierarchy._specialist_prompt(db, self.fx.work, stage, 'inceleme', 0, 1,
                                                          root=atolye.asset_root())
        self.assertIn('bos_sus_yasagi', prompt)
        self.assertIn('A-konusmaci.wav', prompt)
        body, world = kaynak_dunya.split('**KAYNAK DÜNYA:** eski plak, nota kâğıdı, gazete kupürü\nSahne 1: plak döner')
        self.assertEqual((body, world), ('Sahne 1: plak döner', 'eski plak, nota kâğıdı, gazete kupürü'))

    def test_dub_and_generated_files_are_not_owner_recordings_and_traces_reach_the_read(self):
        self.inceleme()
        own = self.add_file('B-ses.wav', _wav(), owner=True)
        with atolye.database() as db:
            db.execute("INSERT INTO episode_dubs(id,work,language,strategy,source_text,voice_name,asset_id,created,"
                       "updated) VALUES('d1',?,'en','dub_and_subtitle','x','Orus',?,?,?)",
                       (self.fx.work, own, atolye.studio.stamp(), atolye.studio.stamp()))
            self.assertEqual(kaynak_dunya.owner_recordings(db, self.fx.work), [])  # dublaj sahibin kaydı değil
            db.execute("DELETE FROM episode_dubs WHERE id='d1'")
            owned = kaynak_dunya.owner_recordings(db, self.fx.work)
            izler = kaynak_dunya.traces(db, self.fx.work, [
                {'oda': 'Kurgu', 'teslim': 'Sahne 2: lens flare ve uçuşan toz\nB-ses.wav kaydını %10 hızlandır'},
                {'oda': 'Redaktör', 'teslim': 'glitch kelimesi yazıda geçebilir'}])
        self.assertEqual(owned[0]['name'], 'B-ses.wav')
        self.assertEqual(izler, ['Görsel ve Kurgu: boş süs izi — lens parlaması, parçacık',
                                 'Görsel ve Kurgu: KAYNAK DÜNYA satırı yok (sahneler konunun gerçek nesnelerine '
                                 'dayanmıyor olabilir)',
                                 'Görsel ve Kurgu: sahibin kaydına işlem anılıyor — B-ses.wav'])
        self.assertEqual(kaynak_dunya.touches('B-ses.wav sırası: önce A sonra B', owned), [])  # yalnız yerleştirme
        self.assertEqual(kaynak_dunya.ornaments('KAYNAK DÜNYA: plak\nplak ağır döner, iğne iner'), [])

    def test_meczup_read_gets_local_traces_only_when_there_are_any(self):
        run = self.launch()
        with atolye.database() as db:
            run_row = db.execute('SELECT * FROM personal_runs WHERE id=?', (run,)).fetchone()
            chain_row = db.execute('SELECT * FROM hierarchy_chains WHERE run=?', (run,)).fetchone()
            clean = meczup_final_read.build_prompt(db, atolye.asset_root(), run_row, chain_row, room_names={})
            self.assertNotIn('yerel_teknik_izler', clean)
            self.assertNotIn(kaynak_dunya.READ_RULE, clean)
            original = kaynak_dunya.traces
            kaynak_dunya.traces = lambda *a: ['Görsel ve Kurgu: boş süs izi — glitch']
            try:
                marked = meczup_final_read.build_prompt(db, atolye.asset_root(), run_row, chain_row, room_names={})
            finally:
                kaynak_dunya.traces = original
        self.assertIn('yerel_teknik_izler', marked)
        self.assertIn(kaynak_dunya.READ_RULE, marked)

    # ------------------------------------------------------------------ kapak

    def test_cover_lines_leave_the_result_and_meczup_asks_once_then_two_picks(self):
        self.add_file('plak.png', _png())
        self.add_file('nota.jpg', b'\xff\xd8\xff' + b'1' * 600)
        run = self.launch()
        notes = self.notices()
        self.assertIn('Antropoloji bu arayışın izini', notes[-2])
        self.assertNotIn('KAPAK', notes[-2])
        self.assertEqual(notes[-1], 'Kapak için 3 aday hazırladım; son seçim senin: 1) plak.png — eski plağın yakın '
                                    'planı konuyu tek karede söylüyor; 2) nota.jpg — nota kâğıdı, dönemin dokusu; '
                                    '3) Üretilecek kare: stüdyoda tek mikrofon, sıcak lamba, yatay 16:9. Hangisi olsun?')
        self.assertEqual(sum('Kapak için' in n for n in self.notices()), 1)
        with atolye.database() as db:
            waiting = meczup_ihtiyac.waiting(db)
        self.assertEqual([w['kind'] for w in waiting], [kapak.KIND])  # Bugün / telefon Onay'a da düşer
        self.assertEqual(self.say('2')['reply'], 'Kapak 2 oldu: nota.jpg.')
        self.assertEqual(self.state(run)[0], 'awaiting_owner_approval')  # sonuç kararı ayrı: kapak onu kapatmaz
        with atolye.database() as db:
            sec = kapak.chosen(db, self.fx.work)
            self.assertEqual((sec['label'], sec['state']), ('nota.jpg', 'secildi'))
            self.assertEqual(meczup_ihtiyac.waiting(db), [])
        reply = self.say('Paylaş')['reply']
        self.assertTrue(reply.startswith('“Eşik” işini paylaşıma verdim'))
        self.assertNotIn('Kapak için seçimini bekliyorum', reply)

    def test_explicit_cover_answer_later_and_share_note_when_not_chosen(self):
        self.add_file('plak.png', _png())
        self.launch()
        self.notices()
        reply = self.say('Paylaş')['reply']
        # L10 (K6): sonuç bir yazı; YouTube'a gitmez, kapak notu da gelmez. Not, YouTube'a giden paylaşımda çıkar.
        self.assertNotIn('Kapak için', reply)
        with atolye.database() as db:
            self.assertEqual(kapak.share_note(db, self.fx.work, ['YouTube']),
                             ' Kapak için seçimini bekliyorum; seçince videoya ben takarım.')
        self.assertIsNone(kapak.pick([{'no': 1, 'label': 'plak.png', 'asset': 'x'}], 'tamam', last=False))
        self.assertEqual(self.say('kapak ilki olsun')['reply'], 'Kapak 1 oldu: plak.png.')

    def test_chosen_cover_goes_on_the_uploaded_video_and_waiting_frame_takes_the_next_image(self):
        self.add_file('plak.png', _png())
        run = self.launch()
        self.notices()
        self.assertEqual(self.say('3')['reply'], 'Hangisi olsun: 1 ya da 2?')
        self.assertEqual(self.say('2')['reply'], 'Kapak 2 olsun: Üretilecek kare: stüdyoda tek mikrofon, sıcak '
                                                 'lamba, yatay 16:9. Bu kare henüz yok; esere ilk gelen yatay görseli '
                                                 'kapak yaparım.')  # nota.jpg yok: aday 2'ye kaydı
        youtube = FakeYouTube()
        with atolye.database() as db:
            db.execute("INSERT INTO publication(id,platform,account,title,body,work,due,status,created,mode,result) "
                       "VALUES('p1','YouTube','acc','B','b',?,?,'Özel video yüklendi',?,'youtube_private',"
                       "'https://youtu.be/abcdefghijk')", (self.fx.work, atolye.studio.stamp(), atolye.studio.stamp()))
            self.assertEqual(kapak.apply(db, atolye.asset_root(), youtube), [])  # kare henüz yok
        frame = self.add_file('studyo.png', _png(1200))
        with atolye.database() as db:
            self.assertEqual(kapak.chosen(db, self.fx.work)['asset'], frame)
            self.assertEqual(kapak.apply(db, atolye.asset_root(), youtube), ['Kapak takıldı: studyo.png'])
            self.assertEqual(kapak.apply(db, atolye.asset_root(), youtube), [])  # bir kez
            self.assertEqual(kapak.status(db, self.fx.work)['uygulama'][0]['state'], 'tamam')
        self.assertEqual(youtube.calls, [('acc', 'abcdefghijk', 1200, 'image/png')])
        self.assertTrue(run)

    def test_today_decline_lets_meczup_pick_and_answer_applies_on_youtube(self):
        self.add_file('plak.png', _png())
        self.launch()
        self.notices()
        with atolye.database() as db:
            need = meczup_ihtiyac.waiting(db)[0]['id']
        self.assertEqual(kapak.decline(atolye.database, need, via='Bugün'), 'Tamam, ben seçtim. Kapak 1 oldu: plak.png.')
        with self.assertRaises(ValueError):
            kapak.reply(atolye.database, need, '2')  # seçim yapıldı, soru kapandı

    def test_cover_reply_ignores_revisions_and_unrelated_numbers(self):
        cands = [{'no': 1, 'label': 'plak.png', 'asset': 'a'}, {'no': 2, 'label': 'nota.jpg', 'asset': 'b'}]
        self.assertIsNone(kapak.pick(cands, "2'yi değiştir", last=True))
        self.assertIsNone(kapak.pick(cands, 'ikisi de olmaz', last=True))
        self.assertIsNone(kapak.pick(cands, '2', last=False))
        self.assertEqual(kapak.pick(cands, 'sonuncusu', last=True)['no'], 2)
        self.assertEqual(kapak.pick(cands, 'nota olsun', last=False)['no'], 2)  # dosya adı her zaman
        self.assertTrue(kapak.explicit('2'))
        self.assertFalse(kapak.explicit('2 kişi gelecek'))
        body, raws = kapak.split('Metin\n- **KAPAK 1:** plak.png — neden\nSon')
        self.assertEqual((body, raws), ('Metin\nSon', ['plak.png — neden']))
        with atolye.database() as db:
            self.assertEqual(kapak.prompt_part(db, self.fx.work, 'Kurgu'), {})
            self.assertEqual(kapak.prompt_part(db, self.fx.work, 'social')['kapak_adaylari']['kural'], kapak.RULE)

    # ------------------------------------------------------------------ ses kimliği

    def test_accepted_dub_voice_becomes_the_language_identity_for_the_series(self):
        with atolye.database() as db:
            other = atolye.studio.identifier()
            db.execute('INSERT INTO works VALUES(?,?,?,?,?)', (other, 'İz ve Gölge 2', 'Video',
                                                               '[]', atolye.studio.stamp()))
            for w in (self.fx.work, other):
                db.execute("INSERT OR REPLACE INTO project_profiles VALUES(?,NULL,'İz ve Gölge','Video','{}')", (w,))
                dubbing_studio.set_setting(db, w, True) if not dubbing_studio.setting(db, w)['enabled'] else None
        tts = lambda text, language, voice: (_wav(), 100)
        made = dubbing_studio.generate_dub_track(atolye.database, atolye.asset_root(),
                                                 {'work': self.fx.work, 'language': 'en', 'voice_name': 'Puck',
                                                  'text': 'Hello'}, tts_requester=tts)
        self.assertEqual(made['voice_name'], 'Puck')
        self.assertIn('iş onaylanınca bu ses bu dilin kimliği olur', made['notice'])
        run = self.launch()
        self.assertEqual(self.say('Teşekkürler')['reply'].split('.')[0], 'Rica ederim')
        with atolye.database() as db:
            event = db.execute("SELECT note FROM hierarchy_events WHERE run=? AND kind='voice_identity'", (run,)).fetchone()
            self.assertEqual(dubbing_studio.identities(db, other), {'en': 'Puck'})
        self.assertEqual(event[0], 'Ses kimliği: en → Puck')
        second = dubbing_studio.generate_dub_track(atolye.database, atolye.asset_root(),
                                                   {'work': other, 'language': 'en', 'voice_name': 'Fenrir',
                                                    'text': 'Hi'}, tts_requester=tts)
        self.assertEqual(second['voice_name'], 'Puck')  # onaylı kimlik korunur
        self.assertEqual(second['notice'], 'Dublaj üretildi; onaylı ses kimliği korundu: Puck.')
        with atolye.database() as db:
            self.assertEqual(dubbing_studio.freeze_identity(db, other), [])  # ilk kimlik değişmez
            self.assertEqual(dubbing_studio.listing(db, other)['ses_kimligi'], {'en': 'Puck'})
            self.assertEqual(chain_keeper.result(db, run, 1)['choices'], [])


if __name__ == '__main__':
    unittest.main()
