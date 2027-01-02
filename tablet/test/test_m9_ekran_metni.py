"""M9-a (İ2): sunucunun ekrana verdiği metinde iç anahtar, model kimliği, ISO saat ve ham JSON yok.

Masa ve telefonun bütün ekranlarını tarayan test: ``m9_ekran_metni_browser.cjs`` (kalıplar ``ekran_metni.cjs``).
Bu dosya sunucu tarafını ve istemci süzgecinin kaynakta durduğunu sınar.
"""
import re
import sqlite3
import unittest
from pathlib import Path

import meczup_dialogue
import meczup_final_read
import meczup_self

WEB = Path(__file__).resolve().parents[1] / 'sunucu' / 'web'


class ScreenTextTest(unittest.TestCase):
    def test_reply_keys_models_and_times_become_words(self):
        text = meczup_self.screen_text(
            'Elimde `meczup_görevleri` ve güncel_kararlar var; gemini-3.1-pro-preview ile 2026-12-05T10:37:00+00:00.')
        self.assertEqual(text, 'Elimde meczup görevleri ve güncel kararlar var; Pro ile 5 Ara 13:37.')

    def test_reply_keeps_file_names_addresses_and_code(self):
        text = 'esik_bolum_2.wav ve https://ornek.org/a_b dosyası; ```kod_satiri = 1```'
        self.assertEqual(meczup_self.screen_text(text), text)

    def test_element_model_names(self):
        self.assertEqual(meczup_self.screen_text('gemini-4-hydrogen ve gemini-2.5-flash-lite'), 'Hydrogen ve Flash-Lite')

    def test_final_read_line_has_no_model_id(self):
        line = meczup_final_read.line({'state': 'done', 'model': 'gemini-3.1-pro-preview', 'verdict': 'HAZIR',
                                       'note': ''})
        self.assertEqual(line, 'Meczup okudu (Pro): Hazır')

    def test_old_stored_answers_are_cleaned_on_listing(self):
        db = sqlite3.connect(':memory:')
        db.row_factory = sqlite3.Row
        meczup_dialogue.initialize(db)
        db.execute("CREATE TABLE works(id TEXT)")
        db.execute("CREATE TABLE tasks(id TEXT, state TEXT)")
        db.execute("INSERT INTO meczup_conversation(id,request_id,message,answer,mode,model,shared_context,digest,created)"
                   " VALUES('t','r','Ne var?','uzman_işleri boş','gemini','gemini-4-hydrogen',0,'','2026-12-05T10:00:00+00:00')")
        self.assertEqual(meczup_dialogue.listing(db)['turns'][0]['answer'], 'uzman işleri boş')


class ClientFilterSourceTest(unittest.TestCase):
    def test_every_element_text_goes_through_the_filter(self):
        source = (WEB / 'atolye.js').read_text(encoding='utf-8')
        body = source[source.index('function element('):source.index('function button(')]
        self.assertIn('const text = ekranMetni(value);', body)  # ADR-070: süzülen metin yazılır, ham değer hiçbir dalda yazılmaz
        self.assertEqual(body.count('value'), 3)
        for key in ('daily_summary', 'deadline', 'awaiting_owner'):
            self.assertRegex(source, r"\b%s:'[A-ZÇĞİÖŞÜ]" % key)

    def test_no_raw_json_renderer(self):
        source = (WEB / 'project-center.js').read_text(encoding='utf-8')
        self.assertNotIn('JSON kanıtı', source)
        body = source[source.index('function projectJson'):source.index('function projectChoice')]
        self.assertNotIn('JSON.stringify', body)

    def test_no_internal_code_headings_in_sources(self):
        pattern = re.compile(r"""['"`](?:S|K|D|M)\d{1,2}(?:-[a-z0-9]+)? · |\((?:S|K)\d{1,2}(?: · (?:S|K)\d{1,2})*\)'""")
        hits = [f'{p.name}:{n}' for p in WEB.glob('*.js') if not p.name.startswith('three')
                for n, line in enumerate(p.read_text(encoding='utf-8').splitlines(), 1)
                if pattern.search(line) and not line.lstrip().startswith('//')]
        self.assertEqual(hits, [])

    def test_filter_drops_raw_ids_and_digests(self):
        # M9-b: dosya kartı, teslim ve analiz işi satırlarında ham kimlik ve SHA-256 değeri ekrana gelmez.
        source = (WEB / 'atolye.js').read_text(encoding='utf-8')
        self.assertIn('SHA-256', source[source.index('function ekranMetni'):source.index('function element(')])
        for path, gone in (('episode-studio.js', "release.id.slice(0,8)"), ('episode-studio.js', "' · iş '+entry.analysis.job"),
                           ('project-center.js', "'Teslim v'+v.version+' · '+v.job")):
            self.assertNotIn(gone, (WEB / path).read_text(encoding='utf-8'))

    def test_select_option_labels_go_through_the_filter(self):
        source = (WEB / 'calisma.js').read_text(encoding='utf-8')
        self.assertIn('new Option(ekranMetni(label), value)', source)

    def test_calendar_sync_uses_turkish_time(self):
        source = (WEB / 'dis-servisler.js').read_text(encoding='utf-8')
        self.assertIn("'Son eşitleme: ' + ekranSaat(cal.last)", source)


if __name__ == '__main__':
    unittest.main()
