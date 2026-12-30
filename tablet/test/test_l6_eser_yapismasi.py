"""L6 (kurulum öncesi düzeltme listesi, 16 Aralık 2026): konu ve eser yapışması (K4, K7, K9, Ö30, Ö39).

Yeni iş eski esere yalnız eserin adı geçiyorsa, "bu / devam" deniyorsa, iş eserin bir parçasıysa ("kapak hazırla")
ya da konusu eserin adı, serisi, son konuşma veya son işiyle anlamlı bir kelime paylaşıyorsa bağlanır; tür ipucu
olmasa da, tür aynı olsa da. Meczup'un getirdiği son paket tek başına bağlam değildir. Sohbetten eklenen dosya
bağlamı yoksa son esere sessizce girmez, Meczup tek satırla sorar. "Adını değiştir" yalnız Atölye'nin ad verdiği
işin satırında çıkar.
"""
import json
import sys
import tempfile
import unittest
import uuid
from datetime import datetime, timezone
from pathlib import Path
from threading import Thread
from unittest.mock import patch
from urllib.parse import urlencode
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'sunucu'))

import atolye
import meczup_intent
import meczup_routing
import paylasim
import workspace_tools as studio

WEB = ROOT / 'sunucu' / 'web'


class _Server(unittest.TestCase):
    def setUp(self):
        data = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(patch.multiple(atolye, DB=Path(data) / 'atolye.sqlite3', API_KEY='', API_KEY_PAID=''))
        atolye.initialize()
        server = atolye.ThreadingHTTPServer(('127.0.0.1', 0), atolye.Handler)
        Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        self.address = f'http://127.0.0.1:{server.server_port}'

    def call(self, path, body=None, content='application/json'):
        raw = None if body is None else json.dumps(body).encode() if content == 'application/json' else body
        headers = {'Authorization': f'Bearer {atolye.TOKEN}'}
        if raw is not None:
            headers['Content-Type'] = content
        with urlopen(Request(self.address + path, raw, headers), timeout=20) as response:
            return json.load(response)

    def work(self, title, kind='Diğer', rooms=('Redaktör',)):
        with atolye.database() as db:
            return studio.project(db, {'title': title, 'kind': kind, 'rooms': list(rooms)})

    def talk(self, message, answer='Olur.', work=''):
        """Sohbet turu; ``work`` verilirse o tur bir işi başlatmış sayılır (sohbetten verilen iş)."""
        turn, stamp = studio.identifier(), datetime.now(timezone.utc).isoformat()
        with atolye.database() as db:
            db.execute('INSERT INTO meczup_conversation VALUES(?,?,?,?,?,?,?,?,?)',
                       (turn, studio.identifier(), message, answer, 'local', '', 0, '', stamp))
            if work:
                meczup_intent.initialize(db)
                db.execute('INSERT INTO meczup_chat_launches(turn,intent,state,work,run,summary,goal,reason,created,'
                           "updated) VALUES(?,'instruction','launched',?,'','','',?,?,?)",
                           (turn, work, message, stamp, stamp))
        return turn

    def choose(self, goal, **kw):
        with atolye.database() as db:
            return meczup_routing.choose_work(db, goal, **kw)


class KonuTests(_Server):
    def test_same_form_new_subject_opens_a_new_work(self):
        # K4: "göç üzerine deneme" bitti; "yalnızlık üzerine…" ve "dostluk üzerine…" Göç'e yapışmaz.
        goc = self.work('Göç üzerine kısa bir deneme')
        self.talk('göç üzerine kısa bir deneme yaz', 'Tamam, işi başlattım.', work=goc)
        for goal in ('yalnızlık üzerine kısa bir deneme yaz', 'dostluk üzerine bir deneme yaz'):
            picked = self.choose(goal)
            self.assertEqual((picked['work'], picked['why']), ('', meczup_routing.NAMED_WHY), goal)
        # Süreklilik, parça işi ve ortak konu yine Göç'e gider.
        for goal in ('bunu biraz kısalt ve yeniden yaz', 'devam et', 'kapağını hazırla',
                     'göç denemesinin ikinci bölümünü yaz', 'göçmenlerin dilini biraz daha aç'):
            self.assertEqual(self.choose(goal)['work'], goc, goal)

    def test_same_kind_does_not_glue(self):
        # Eskiden iki sanat türü (Video ↔ Şarkı) "uyumlu" sayılıyor, yeni şarkı tek Video esere bağlanıyordu.
        esik = self.work('Eşik', 'Video', ('Kurgu',))
        self.assertEqual(self.choose('Yağmur üstüne yeni bir şarkı güftesi yaz')['work'], '')
        self.assertEqual(self.choose('müzik altlığını hazırla')['work'], esik)  # parça işi
        self.assertEqual(self.choose('Eşik için yağmur sesi ekle')['work'], esik)  # adı geçiyor

    def test_focus_does_not_swallow_a_new_subject(self):
        esik = self.work('Eşik', 'Video', ('Kurgu',))
        self.work('Kuyu', 'Şarkı', ('Müzisyen',))
        self.assertEqual(self.choose('antropoloji üzerine kısa bir yazı yaz', focus=esik)['work'], '')
        self.assertEqual(self.choose('kapak hazırla', focus=esik)['work'], esik)

    def test_package_from_outside_chat_does_not_become_the_context(self):
        # K9: ajana doğrudan verilen işin paketi sohbetin eserini kaydırmaz (eskiden "son getirdiğim paketin eseri").
        sabah = self.work('Sabah üzerine kısa bir paragraf')
        self.work('Eşik', 'Video', ('Kurgu',))
        with atolye.database() as db:
            db.execute("INSERT INTO hierarchy_chains(run,work,goal,entry_route,entry_target,state,created,updated) "
                       "VALUES(?,?,?,'agent','Yazar','awaiting_owner_approval',?,?)",
                       (studio.identifier(), sabah, 'sabah üzerine kısa bir paragraf yaz', studio.stamp(),
                        studio.stamp()))
            self.assertIsNone(meczup_routing.conversation_work(db))
            state = meczup_routing.context_state(db)
        self.assertEqual(state['work'], '')
        self.assertEqual(self.choose('kapak hazırla')['work'], '')

    def test_chat_binding_applies_the_rule_in_the_chat_path(self):
        # Sohbetteki niyet sınıflaması da aynı kuralı kullanır (eskiden bağlam eseri doğrudan seçiliyordu).
        goc = self.work('Göç üzerine kısa bir deneme')
        self.work('Eşik', 'Video', ('Kurgu',))
        self.talk('göç üzerine kısa bir deneme yaz', 'Tamam, işi başlattım.', work=goc)
        with atolye.database() as db:
            fresh = meczup_routing.chat_binding(db, message='yalnızlık üzerine kısa bir deneme yaz')
            same = meczup_routing.chat_binding(db, message='bunu biraz kısalt')
            plain = meczup_routing.chat_binding(db)
            works = meczup_intent.works_for(db)
        self.assertEqual((fresh['context_work'], fresh['new']), ('', True))
        self.assertEqual((same['context_work'], same['new']), (goc, False))
        self.assertEqual(plain['context_work'], goc)  # form komutları için bağlam eseri değişmedi
        intent = meczup_intent.classify('yalnızlık üzerine kısa bir deneme yaz', works, '',
                                        context_work=fresh['context_work'], new_work=fresh['new'])
        self.assertEqual((intent['kind'], intent['work'], intent['work_why']),
                         ('instruction', '', meczup_routing.NAMED_WHY))


class AdTests(_Server):
    def test_rename_shows_only_on_the_launch_that_named_the_work(self):
        work = self.work('Göç üzerine kısa bir deneme')
        with atolye.database() as db:
            meczup_routing.mark_auto_named(db, work)
        first = self.talk('göç üzerine kısa bir deneme yaz', work=work)
        later = self.talk('göç denemesini kısalt', work=work)
        with atolye.database() as db:
            db.execute('UPDATE meczup_chat_launches SET created=? WHERE turn=?', ('2026-12-16T09:00:00+00:00', first))
            db.execute('UPDATE meczup_chat_launches SET created=? WHERE turn=?', ('2026-12-16T09:30:00+00:00', later))
            rows = meczup_intent.for_turns(db, [first, later])
        self.assertTrue(rows[first].get('auto_named'))
        self.assertFalse(rows[later].get('auto_named'))


class DosyaTests(_Server):
    def attach(self, name, body=b'Toplanti notu', work=''):
        query = {'name': name, 'chat_attach': '1', 'request_id': uuid.uuid4().hex}
        if work:
            query['work'] = work
        return self.call('/api/eser-dosya?' + urlencode(query), body, 'application/octet-stream')

    def assets(self):
        with atolye.database() as db:
            return [(r['work'], r['name']) for r in db.execute('SELECT work,name FROM assets ORDER BY created')]

    def test_unclear_attachment_waits_and_asks_instead_of_last_work(self):
        # K7: toplantı notu son esere (Göç) sessizce girmiyordu → artık bekler, Meczup sorar.
        self.work('Göç üzerine kısa bir deneme')
        result = self.attach('toplanti.txt')
        self.assertTrue(result['held'])
        self.assertEqual(self.assets(), [])
        self.assertIn('Eklediğin dosyayı hangi esere ekleyeyim?', result['chat']['reply'])
        self.assertIn('“yeni eser”', result['chat']['reply'])
        reply = self.call('/api/meczup-sohbet', {'mode': 'local', 'message': 'yeni eser: Toplantı notları',
                                                 'request_id': uuid.uuid4().hex, 'auto_intent': True})
        with atolye.database() as db:
            row = db.execute("SELECT id,rooms FROM works WHERE title='Toplantı notları'").fetchone()
        self.assertIsNotNone(row, reply)
        self.assertEqual(json.loads(row['rooms']), [])
        self.assertEqual(self.assets(), [(row['id'], 'toplanti.txt')])
        held = atolye.asset_root() / paylasim.FOLDER
        self.assertEqual(sorted(held.iterdir()) if held.is_dir() else [], [])

    def test_named_new_work_answer_without_title_is_auto_named(self):
        self.work('Eşik', 'Video', ('Kurgu',))
        self.assertTrue(self.attach('toplanti_notlari.txt')['held'])
        self.call('/api/meczup-sohbet', {'mode': 'local', 'message': 'yeni eser', 'request_id': uuid.uuid4().hex,
                                         'auto_intent': True})
        with atolye.database() as db:
            row = db.execute("SELECT id FROM works WHERE title='toplanti notlari'").fetchone()
            self.assertIsNotNone(row)
            self.assertEqual(meczup_routing.auto_named(db, [row['id']]), {row['id']})

    def test_conversation_or_owner_choice_still_attaches_directly(self):
        esik = self.work('Eşik', 'Video', ('Kurgu',))
        kuyu = self.work('Kuyu', 'Şarkı', ('Müzisyen',))
        self.talk('Eşik’in finalini konuşalım')
        self.assertFalse(self.attach('final.txt').get('held'))
        self.assertFalse(self.attach('kuyu-soz.txt', work=kuyu).get('held'))
        self.assertEqual(self.assets(), [(esik, 'final.txt'), (kuyu, 'kuyu-soz.txt')])


class EkranTests(unittest.TestCase):
    def test_screens_do_not_preselect_the_last_work(self):
        masa = (WEB / 'masa.js').read_text(encoding='utf-8')
        self.assertNotIn('else if (works.length) work.value = works[0].id;', masa)
        atlas = (WEB / 'gel005.js').read_text(encoding='utf-8')
        self.assertNotIn('permitted[0].id;\n  picker.addEventListener', atlas)
        self.assertIn("'Hangi eser için? Seç'", atlas)
        chat = (WEB / 'meczup-dialogue.js').read_text(encoding='utf-8')
        self.assertIn("studioButton('Dosya ekle', () => chatFile.click())", chat)  # tablette de sohbete ek
        self.assertNotIn("const work = state.chat_context?.work ||", chat)

    def test_new_work_is_not_bound_to_every_room(self):
        source = (ROOT / 'sunucu' / 'atelier_hierarchy.py').read_text(encoding='utf-8')
        start = source.index('if create and not work_id:')
        self.assertNotIn('json.dumps(list(studio.ROOMS))', source[start:start + 1200])


if __name__ == '__main__':
    unittest.main()
