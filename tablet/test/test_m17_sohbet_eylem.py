"""M17-d (sahip, 8 Aralık 2026; GEL-026-A3): form işi Meczup'a ve oda/ajan sohbetine söylenerek, 0 token.

Komutlar açık biçimlidir ("komut: içerik"); sıradan sohbet yakalanmaz. Her komut gerçek kaydı yazar (form ile
aynı tablo), model çağrılmaz, cevap aynı sohbete tek satır gelir.
"""
import json
import unittest
from unittest.mock import patch

import atolye
import sohbet_eylem
import test_workflow_operations as fixtures
from test_gel025_persistent_and_multiaccount import _reset_atolye_globals


class Parse(unittest.TestCase):
    def test_plain_chat_is_never_caught(self):
        for message in ('merhaba', 'Bu şiir hakkında ne düşünüyorsun?', 'karar vermedim henüz', 'not almayı unuttum',
                        'Kaynak olarak ne önerirsin?', 'Pazarlama nasıl gidiyor?', 'gündem ne', ''):
            self.assertIsNone(sohbet_eylem.parse(message), message)

    def test_commands_and_turkish_case(self):
        self.assertEqual(sohbet_eylem.parse('NOT AL: Yarın mix'), ('note', 'Yarın mix'))
        self.assertEqual(sohbet_eylem.parse('Karar: Eşik’te dublaj yok'), ('decision', 'Eşik’te dublaj yok'))
        self.assertEqual(sohbet_eylem.parse('İz ve Gölge serisine bağla'), ('series_name', 'İz ve Gölge'))
        self.assertEqual(sohbet_eylem.parse('Pazarlama odasını aç'), ('room_name', 'Pazarlama'))
        self.assertEqual(sohbet_eylem.parse('Esin atlasına ekle: https://youtu.be/x Işık'), ('atlas', 'https://youtu.be/x Işık'))
        self.assertIsNone(sohbet_eylem.parse('kaynak: düz metin'))  # kaynak komutu bağlantı ister
        self.assertEqual(sohbet_eylem.room_key('Sosyal Medya'), 'social')
        self.assertEqual(sohbet_eylem.room_key('İş Birlikleri'), 'mail')


class ChatActions(unittest.TestCase):
    def setUp(self):
        _reset_atolye_globals()
        self.fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(_reset_atolye_globals)
        self.addCleanup(self.fx.doCleanups)
        self.calls = []
        patcher = patch.object(atolye, 'ask_gemini', side_effect=lambda *a, **k: self.calls.append(a) or '')
        patcher.start()
        self.addCleanup(patcher.stop)

    def room(self, message):
        self.fx.api('/api/sohbet', {'work': self.fx.work, 'room': 'Kurgu', 'agent': 'Video Kurgucusu',
                                    'mode': 'local', 'message': message})
        turns = self.fx.api('/api/sohbet?' + atolye.urllib.parse.urlencode(
            {'work': self.fx.work, 'room': 'Kurgu', 'agent': 'Video Kurgucusu'}))['turns']
        return turns[-1]['replies'][0]['text']

    def meczup(self, message):
        with atolye.database() as db:
            atolye.meczup_routing.set_context(db, 'work', self.fx.work)
        return self.fx.api('/api/meczup-sohbet', {'mode': 'local', 'message': message, 'include_shared': False,
                                                  'include_plan_status': False, 'auto_intent': True,
                                                  'request_id': atolye.studio.identifier()})

    def rows(self, sql, *args):
        with atolye.database() as db:
            return [dict(r) for r in db.execute(sql, args)]

    def test_room_chat_commands_write_real_records(self):
        self.assertIn('Masaya not', self.room('not al: Kurgu sesi kontrol edilecek'))
        self.assertEqual(self.rows('SELECT text FROM desk_notes')[-1]['text'], 'Kurgu sesi kontrol edilecek')
        self.assertIn('Eşik kararlarına ekledim', self.room('karar: Eşik videolarında altyazı beyaz olsun'))
        self.assertTrue(self.rows("SELECT 1 FROM memory_decisions WHERE scope_key=? AND state='active'", self.fx.work))
        self.assertIn('Görsel ve Kurgu hafızasına', self.room('kaynak: https://ornek.org/isik Işık notu'))
        self.assertTrue(self.rows("SELECT 1 FROM memory WHERE kind='Kaynak' AND url='https://ornek.org/isik'"))
        self.assertIn('Bağlantıyı Eşik eserine ekledim', self.room('bağlantı ekle: https://ornek.org/klip Klip'))
        self.assertTrue(self.rows('SELECT 1 FROM assets WHERE work=? AND url=?', self.fx.work, 'https://ornek.org/klip'))
        self.assertIn('Esin Atlası', self.room('esin atlasına ekle: https://youtu.be/abc Işık'))
        self.assertEqual(self.rows('SELECT kind,access_state FROM inspiration_sources')[0],
                         {'kind': 'youtube', 'access_state': 'link_only'})
        self.assertIn('3 gün', self.room('gündeme ekle: Festival haftası — afiş (3 gün)'))
        agenda = self.rows('SELECT title,note FROM memory_agenda')[0]
        self.assertEqual((agenda['title'], agenda['note']), ('Festival haftası', 'afiş'))
        self.assertIn('Sonraki tur', self.room('fikir: Kurgu önizlemesi telefonda da açılsın'))
        self.assertIn('Hata kaydına', self.room('hata kaydı: Önizleme sesi gecikiyor'))
        self.assertIn('Pazarlama Eşik eserine açıldı', self.room('Pazarlama odasını aç'))
        rooms = json.loads(self.rows('SELECT rooms FROM works WHERE id=?', self.fx.work)[0]['rooms'])
        self.assertIn('marketing', rooms)
        self.assertIn('zaten açık', self.room('oda aç: Pazarlama'))
        self.assertEqual(self.calls, [])  # 0 token: hiçbir komut modele gitmedi

    def test_plain_room_message_still_flows_as_chat(self):
        reply = self.room('Bu klip için ne düşünüyorsun?')
        self.assertNotIn('kaydettim', reply.lower())
        self.assertFalse(self.rows('SELECT 1 FROM desk_notes'))

    def test_meczup_chat_runs_the_same_commands(self):
        result = self.meczup('not al: Meczup notu')
        self.assertIn('Masaya not', json.dumps(result, ensure_ascii=False))
        self.assertEqual(self.rows('SELECT text FROM desk_notes')[-1]['text'], 'Meczup notu')
        result = self.meczup('fikir: Meczup sabah özetini sesli okusun')
        self.assertIn('Sonraki tur', json.dumps(result, ensure_ascii=False))
        self.assertEqual(self.calls, [])


class CallSites(unittest.TestCase):
    def test_both_chats_call_the_layer(self):
        server = (atolye.Path(atolye.__file__)).read_text(encoding='utf-8')
        self.assertIn("cmd_reply = sohbet_eylem.handle(db, data.get('message', ''), work=context[0] or '',", server)
        self.assertIn("work=meczup_routing.chat_binding(db)['context_work'],", server)


if __name__ == '__main__':
    unittest.main()
