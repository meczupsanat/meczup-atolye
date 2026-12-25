"""GEL-026-C5 · 0-token yayın öncesi teknik kontrol.

* Dikey 9:16'da altyazı platform yazılarının (Shorts / Reels / TikTok) altında kalmaz: yer tek kaynaktan
  (``production_quality.caption_layout``), önizleme HTML'i ve oynatıcı onu çizer; 9:16 kartın alt satırı da güvenli alanda.
* Kırık Türkçe harf: yanlış kodlanmış ğ/ş/ı/İ/ö/ü/ç bulunur; kart yazı tipi Türkçe harfleri kapsayan ilk yazıdan seçilir
  (cmap okunur, bağımlılık yok).
* Vurgu kelimesi o anda ekrandaki altyazıda mı; altyazı kontrastı (WCAG, en kötü arka plan); hareketsiz kare eşiği.
* Bulgular Meczup'un son okumasına "Teknik kontrol" satırı olarak girer; VURGU satırı sahibe gitmez.
"""
import json
import re
from pathlib import Path

import atolye
import character_engine
import chain_keeper
import cinecode_studio
import meczup_final_read
import production_quality as pq
from test_m26_is_sonuc import ESSAY, Fixture

WEB = Path(__file__).resolve().parents[1] / 'sunucu' / 'web'


def _board(work, aspect='9:16', scenes=None):
    scenes = scenes or [
        {'index': 0, 'source_kind': 'flow_pending', 'description': 'plak', 'start_ms': 0, 'end_ms': 4000,
         'duration_ms': 4000, 'camera': 'dolly_in', 'transition': 'cut', 'atmosphere': 'none',
         'lyric': 'Sabır bir plak gibi döner', 'action': '', 'show_caption': True, 'asset': '', 'asset_name': '',
         'asset_sha256': ''},
        {'index': 1, 'source_kind': 'painted_frame', 'start_ms': 4000, 'end_ms': 11000, 'duration_ms': 7000,
         'camera': 'still_hold', 'transition': 'cut', 'atmosphere': 'none', 'lyric': '', 'action': '',
         'show_caption': False, 'asset': 'x' * 32, 'asset_name': 'kare.png', 'asset_sha256': ''},
    ]
    identity = atolye.studio.identifier()
    now = atolye.studio.stamp()
    with atolye.database() as db:
        db.execute('INSERT INTO cinecode_storyboards(id,work,title,aspect,fps,audio_asset,audio_sha256,loudness_profile,'
                   'beat_grid,scenes,style_frames_approved,approved_frame_indices,style_note,preview_html_asset,'
                   'rendered_mp4_asset,version,created,updated) VALUES(?,?,?,?,30,\'\',\'\',\'music\',\'\',?,1,\'[]\','
                   '\'\',\'\',\'\',1,?,?)', (identity, work, 'Kesit', aspect, json.dumps(scenes), now, now))
    return identity


class C5Test(Fixture):
    def setUp(self):
        super().setUp()
        self.failing = False
        self.answer = ESSAY

    def test_vertical_caption_and_card_stay_inside_the_platform_safe_zone(self):
        old = pq.CAPTIONS['default']['box']
        self.assertEqual(pq.safe_zone('9:16', [('Altyazı', old)]),
                         ['Altyazı 9:16 güvenli alanın dışında (alttan %14, sağdan %4; platform yazıları üstüne biner)'])
        self.assertEqual(pq.safe_zone('9:16', [('Altyazı', pq.caption_layout('9:16')['box'])]), [])
        self.assertEqual(pq.safe_zone('16:9', [('Altyazı', old)]), [])  # yatayda kalıcı arayüz yok
        self.assertEqual(pq.caption_layout('16:9'), pq.CAPTIONS['default'])
        svg = character_engine._build_meczup_card_svg('Sabır ve plak', 'Uzun bir açıklama ' * 40, 'Instagram')
        ys = [int(y) for y in re.findall(r'<text x="\d+" y="(\d+)"', svg)]
        self.assertTrue(ys)
        zone = pq.SAFE_ZONES['9:16']
        for y in ys:  # metin satırları üstten %13 ile alttan %20 arasında
            self.assertTrue(zone['top'] * 1920 < y - 40 and y < (1 - zone['bottom']) * 1920, y)

    def test_player_spec_and_preview_draw_the_caption_where_the_check_says(self):
        board = _board(self.fx.work)
        with atolye.database() as db:
            first = json.loads(db.execute('SELECT scenes FROM cinecode_storyboards WHERE id=?', (board,)).fetchone()[0])[0]
            db.execute('UPDATE cinecode_storyboards SET scenes=? WHERE id=?', (json.dumps([first]), board))
            spec = cinecode_studio.storyboard_player_spec(db, atolye.asset_root(), self.fx.work, board)
            self.assertEqual(spec['caption'], pq.caption_layout('9:16'))
            built = cinecode_studio.build_film_html(db, atolye.asset_root(), self.fx.work, board)
            html = (atolye.asset_root() / built['preview']['asset']).read_text()
        self.assertIn('altyaziCiz(ctx,canvas.width,canvas.height,FILM.caption,s.altyazi', html)  # C10b: çizim oynatıcıyla ortak işlevde
        self.assertIn((WEB / 'altyazi.js').read_text(), html)
        self.assertIn('"caption": {"box": [0.08, 0.62, 0.86, 0.72]', html)
        player = (WEB / 'cinecode-player.js').read_text()
        self.assertIn('const cap = spec.caption ||', player)
        self.assertNotIn('canvas.height * 0.84', player)

    def test_broken_turkish_letters_and_font_coverage(self):
        self.assertEqual(pq.broken_turkish('ÅŸehir gÃ¼zel Ä±ÅŸÄ±k'), ['ÅŸ', 'Ã¼', 'Ä±'])
        self.assertTrue(pq.broken_turkish('g�zel'))
        self.assertTrue(pq.broken_turkish('İstanbul'.casefold()))  # noktalı i (birleşik nokta)
        self.assertEqual(pq.broken_turkish('Şehir güzel ışık İzmir çağ öykü'), [])
        self.assertEqual(pq.missing_glyphs(WEB / 'cormorant.ttf'), [])
        self.assertTrue(pq.missing_glyphs(WEB / 'meczup-imza.ttf'))  # yalnız imza harfleri
        self.assertEqual(pq.turkish_font(['/yok.ttf', str(WEB / 'meczup-imza.ttf'), str(WEB / 'cormorant.ttf')]),
                         str(WEB / 'cormorant.ttf'))
        self.assertEqual(pq.turkish_font(['/yok.ttf']), '')

    def test_emphasis_contrast_and_static_frame(self):
        scenes = [{'start_ms': 0, 'end_ms': 4000, 'duration_ms': 4000, 'show_caption': True, 'lyric': 'Sabır bir plak'},
                  {'start_ms': 4000, 'end_ms': 4500, 'duration_ms': 500, 'show_caption': True, 'lyric': 'İz'}]
        marks = pq.emphasis_marks('- **VURGU:** sabır @ 00:01\nVURGU: gölge @ 00:02,5\nVURGU: iz @ 00:04.2')
        self.assertEqual(marks, [('sabır', 1000), ('gölge', 2500), ('iz', 4200)])
        self.assertEqual(pq.emphasis(scenes, marks), ['Vurgu “gölge” 00:02\'de ekrandaki altyazıda yok',
                                                       'Vurgu “iz” 00:04\'de 500 ms görünüyor (en az 800 ms)'])
        self.assertEqual(pq.strip_marks('Metin\nVURGU: sabır @ 00:01\nSon'), 'Metin\nSon')
        self.assertGreaterEqual(pq.caption_contrast(), pq.MIN_CONTRAST)
        self.assertLess(pq.caption_contrast((150, 150, 150), (120, 120, 120, 0.5)), pq.MIN_CONTRAST)
        moves = cinecode_studio.CAMERA_MOVES
        self.assertEqual(pq.static_frames([{'index': 2, 'source_kind': 'painted_frame', 'camera': 'still_hold',
                                            'duration_ms': 7000}], moves), ['Sahne 3: 7.0 sn hareketsiz kare (eşik 5 sn)'])
        self.assertEqual(pq.static_frames([{'index': 0, 'source_kind': 'painted_frame', 'camera': 'dolly_in',
                                            'duration_ms': 9000},
                                           {'index': 1, 'source_kind': 'flow_clip', 'camera': 'still_hold',
                                            'duration_ms': 9000}], moves), [])

    def test_prepublish_findings_reach_meczup_read_and_marks_leave_the_result(self):
        self.answer = ESSAY + '\nVURGU: sabır @ 00:01\nVURGU: gölge @ 00:02'
        _board(self.fx.work)
        run = self.launch()
        note = self.notices()[-1]
        self.assertIn('Antropoloji', note)
        self.assertNotIn('VURGU', note)
        with atolye.database() as db:
            found = pq.prepublish(db, self.fx.work, [{'teslim': self.answer + '\nÅŸehir'}])
            run_row = db.execute('SELECT * FROM personal_runs WHERE id=?', (run,)).fetchone()
            chain_row = db.execute('SELECT * FROM hierarchy_chains WHERE run=?', (run,)).fetchone()
            prompt = meczup_final_read.build_prompt(db, atolye.asset_root(), run_row, chain_row, room_names={})
            self.assertEqual(chain_keeper.result(db, run, 1)['choices'], [])
        self.assertFalse(found['passed'])
        self.assertEqual(found['findings'], [
            'Teknik kontrol: Sahne 2: 7.0 sn hareketsiz kare (eşik 5 sn)',
            "Teknik kontrol: Vurgu “gölge” 00:02'de ekrandaki altyazıda yok",
            'Teknik kontrol: Kırık Türkçe harf: ÅŸ'])
        self.assertEqual(found['checked'], ['hareketsiz kare', 'güvenli alan', 'kontrast', 'vurgu karesi', 'Türkçe harf'])
        self.assertIn('Teknik kontrol: Sahne 2: 7.0 sn hareketsiz kare', prompt)
        self.assertIn(pq.READ_RULE, prompt)

    def test_clean_work_passes_without_any_trace(self):
        run = self.launch()
        with atolye.database() as db:
            self.assertEqual(pq.prepublish(db, self.fx.work, [{'teslim': ESSAY}]),
                             {'passed': True, 'findings': [], 'checked': ['Türkçe harf']})
            run_row = db.execute('SELECT * FROM personal_runs WHERE id=?', (run,)).fetchone()
            chain_row = db.execute('SELECT * FROM hierarchy_chains WHERE run=?', (run,)).fetchone()
            prompt = meczup_final_read.build_prompt(db, atolye.asset_root(), run_row, chain_row, room_names={})
        self.assertNotIn(pq.READ_RULE, prompt)
        self.assertNotIn('Teknik kontrol', prompt)


if __name__ == '__main__':
    import unittest
    unittest.main()
