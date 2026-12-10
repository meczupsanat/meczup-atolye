"""S9 — Telefon: Meczup sohbeti + Onay (6h, 6k, 6w).

Eşli telefon masadaki sohbet bileşenine ve kart kararlarına ulaşır; ayar, bağlantı, anahtar ve diğer ana cihaz
işlemleri telefona kapalı kalır. Bildirimler (silsileyle haber) eski onay türlerini de kapsar ve modele giden
sohbet geçmişine girmez.
"""
import json
import unittest
from urllib.parse import urlencode
from unittest.mock import patch

import atolye
import chain_voice
import flow_requests
import meczup_dialogue
import meczup_intent
import meczup_routing
import workspace_tools as studio
import test_phone_deliveries
from test_s12_tasarim import _reset_atolye_globals
import test_workflow_operations as fixtures


class PhoneBase(unittest.TestCase):
    # Eşli telefon fikstürü (gerçek PhoneHandler) — test sınıfı miras alınmaz ki testleri ikinci kez koşmasın.
    def setUp(self):
        _reset_atolye_globals()
        self.addCleanup(_reset_atolye_globals)
        self.helper = test_phone_deliveries.PhoneDeliveriesTest('test_paired_phone_reviews_exact_audio_version_delivery_and_subtitle_files_only')
        self.helper.setUp()
        self.addCleanup(self.helper.doCleanups)
        self.fx, self.work, self.address, self.code = self.helper.fx, self.helper.work, self.helper.address, self.helper.code
        self.phone, self.rejected = self.helper.phone, self.helper.rejected
        self.pending, self.newer = self.helper.pending, self.helper.newer
        self.enterContext(patch.object(atolye, 'kick_suno', lambda: None))

    def say(self, message, **extra):
        return self.phone('/api/meczup-sohbet', {'mode': 'local', 'message': message, 'include_shared': False,
                                                 'include_plan_status': False, 'auto_intent': True,
                                                 'request_id': studio.identifier(), **extra})

    def notices(self):
        with atolye.database() as db:
            return [r['answer'] for r in db.execute(
                "SELECT answer FROM meczup_conversation WHERE mode='bildirim' ORDER BY created")]

    def flow_request(self):
        with atolye.database() as db:
            return flow_requests.create(db, work=self.work, label='Sahne 2', description='Siluet kapıyı açar',
                                        aspect='9:16', scene_ms=4000, audio=False)

    def upload(self, query, body=b'\x00\x00\x00\x18ftypmp42', code=None):
        headers = {'Authorization': 'Bearer ' + (code or self.code), 'Content-Type': 'application/octet-stream'}
        request = fixtures.Request(self.address + '/api/eser-dosya?' + urlencode(query), body, headers)
        with fixtures.urlopen(request, timeout=5) as response:
            return json.load(response)


class PhoneChatAccessTests(PhoneBase):
    def test_phone_reads_and_writes_the_same_meczup_chat(self):
        state = self.phone('/api/meczup-sohbet')
        self.assertIn('turns', state)
        self.assertIn('chat_context', state)  # "Kaldığımız yer" çipi
        result = self.say('Eşik için klip girişi hazırla')
        turns = self.phone('/api/meczup-sohbet')['turns']
        launched = [t for t in turns if t.get('launch')]
        self.assertTrue(launched, result)
        self.assertEqual(launched[0]['launch']['state'], 'launched')
        # Geri al (tek dokunuş) telefondan da çalışır.
        undone = self.phone('/api/hiyerarsi-islem', {'action': 'chat_undo', 'turn': launched[0]['id']})
        self.assertEqual(undone['state'], 'undone')
        # Çip: serbest sohbete geç ve geri dön.
        self.phone('/api/hiyerarsi-islem', {'action': 'chat_context', 'mode': 'free', 'work': '', 'focus': ''})
        self.assertEqual(self.phone('/api/meczup-sohbet')['chat_context']['mode'], 'free')

    def test_phone_actions_are_limited_to_chat_and_card_decisions(self):
        for path, data in (
                ('/api/hiyerarsi-islem', {'action': 'seed_load'}),
                ('/api/hiyerarsi-islem', {'action': 'launch', 'work': self.work, 'goal': 'x'}),
                ('/api/suno', {'action': 'monthly', 'value': 10000}),
                ('/api/suno', {'action': 'dismiss_studio'}),
                ('/api/flow-ses', {'action': 'eleven_connect', 'api_key': 'sk-test'}),
                ('/api/muzik-odasi', {'action': 'run'})):
            self.assertEqual(self.rejected(path, data, status=403), 'Bu işlem Atölye’nin ana cihazında yapılır.', path)
        # Allowlist dışındaki ana cihaz uçları telefona hiç açılmadı.
        self.rejected('/api/eserler', status=404)
        self.rejected('/api/model-baglantilari', {'action': 'save'}, status=403)
        # Geçersiz kodla sohbet okunmaz.
        self.rejected('/api/meczup-sohbet', code='x' * 43, status=401)

    def test_phone_upload_only_for_open_flow_request(self):
        request = self.flow_request()
        with self.assertRaises(fixtures.HTTPError) as raised:
            self.upload({'work': self.work, 'name': 'klip.mp4'})
        self.assertEqual(raised.exception.code, 403)
        with self.assertRaises(fixtures.HTTPError) as raised:
            self.upload({'work': self.work, 'name': 'notlar.txt', 'flow_request': request['id']})
        self.assertEqual(raised.exception.code, 400)
        saved = self.upload({'work': self.work, 'name': 'klip.mp4', 'flow_request': request['id'],
                             'request_id': studio.identifier()})
        with atolye.database() as db:
            self.assertTrue(db.execute('SELECT 1 FROM assets WHERE id=? AND work=?', (saved['id'], self.work)).fetchone())
        # İstek kapanınca (Gerek yok) telefon artık klip yükleyemez.
        self.phone('/api/flow-istek', {'action': 'cancel', 'id': request['id']})
        with self.assertRaises(fixtures.HTTPError) as raised:
            self.upload({'work': self.work, 'name': 'klip2.mp4', 'flow_request': request['id']})
        self.assertEqual(raised.exception.code, 403)

    def test_phone_summary_carries_brief_status_and_room_cards(self):
        job, _asset = self.pending()
        self.flow_request()
        summary = self.phone('/api/telefon-ozet')
        self.assertIn('lines', summary['brief'])
        self.assertEqual(len(summary['brief']['flow']['requests']), 1)
        self.assertEqual([t['id'] for t in summary['team_deliveries']], [job])
        self.assertTrue(summary['live']['label'].startswith('Sakin · '))
        self.assertTrue(summary['model']['label'])
        # Onay sayısı = görünen kartlar: 1 ekip teslimi + 1 Flow kartı
        self.assertEqual(summary['status']['pending_total'], 2)
        self.assertTrue(summary['chat_last'])  # teslim bildirimi sohbete düştü


class ChainVoiceS9Tests(PhoneBase):
    def test_old_approval_kinds_speak_once_with_neutral_card_line(self):
        job, _asset = self.pending()
        with atolye.database() as db:
            pub = studio.identifier()
            db.execute("INSERT INTO publication(id,platform,account,title,body,work,due,status,created,mode) "
                       "VALUES(?,?,?,?,?,?,?,?,?,?)", (pub, 'X', 'm', 'Eşik · tanıtım', 'Yakında.', self.work,
                                                      '2030-01-05T17:00:00+00:00', 'Onay bekliyor', studio.stamp(), 'test'))
            self.assertEqual(chain_voice.sync(db), 2)
            self.assertEqual(chain_voice.sync(db), 0)
        notes = self.notices()
        self.assertTrue(any(n.startswith('Görsel ve Kurgu (Video Kurgucusu) bildirdi · ') and '(v1)' in n for n in notes), notes)
        self.assertTrue(any(n.startswith('Sosyal Medya bildirdi · ') and 'yayın onayını bekliyor' in n for n in notes), notes)
        self.assertTrue(all(n.endswith('Kararın kartta.') for n in notes))
        self.assertFalse(any('Bugün’deki' in n for n in notes))
        # Yeni sürüm yeni haber (her sürüm bir kez)
        self.newer(job)
        with atolye.database() as db:
            self.assertEqual(chain_voice.sync(db), 1)

    def test_final_package_line_is_meczups_own(self):
        with atolye.database() as db:
            run = studio.identifier()
            db.execute("INSERT INTO hierarchy_chains(run,work,goal,entry_route,entry_target,state,created,updated) "
                       "VALUES(?,?,?,?,?,?,?,?)", (run, self.work, 'Eşik için klip girişi hazırla', 'meczup', 'Meczup',
                                                   'awaiting_owner_approval', studio.stamp(), studio.stamp()))
            chain_voice.sync(db)
        # M26: sonucun metni yoksa (kayıt dışı eski zincir) tek satır; "kararın kartta" yok.
        notes = [n for n in self.notices() if 'klip girişi' in n]
        self.assertEqual(len(notes), 1)
        self.assertNotIn('bildirdi', notes[0])
        self.assertEqual('Eşik: “Eşik için klip girişi hazırla” hazır; eserde.', notes[0])

    def test_notices_stay_out_of_model_history_offer_and_context(self):
        tecrit = self.fx.api('/api/eser', {'title': 'Tecrit', 'kind': 'Video', 'rooms': ['Kurgu']})['id']
        # "-alım" sorusu → arada bildirim(ler) → "evet" yine o soruya bağlanır.
        self.say('Eşik için klip girişi hazırlayalım')
        with atolye.database() as db:
            offer = meczup_intent.pending_offer(db)
            self.assertIsNotNone(offer)
            for index in range(3):
                chain_voice.post(db, f'test:{index}', chain_voice.line('Müzisyen', 'Tecrit', 'Örnek haber.'))
            self.assertEqual(meczup_intent.pending_offer(db)['turn'], offer['turn'])
            history = meczup_dialogue._turns(db)
            self.assertFalse(any('bildirdi' in t['answer'] for t in history))
            # Bildirim "az önce konuşulan eser" sayılmaz (Tecrit yalnız bildirimde geçti).
            self.assertNotEqual(meczup_routing.conversation_work(db), tecrit)


if __name__ == '__main__':
    unittest.main()
