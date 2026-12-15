"""GEL-026-B7 · Referanstan mekanizma öğrenme (sahip, 9 Aralık 2026).

- Sahip beğendiği videoyu/görseli sohbette verir (bağlantı ya da eklediği dosya); Meczup bunu doğal cümleden anlar
  (aynı çağrıdaki gizli satır), kayıt 0 token, inceleme arka planda tek çağrı (ücretsiz katman).
- İçerik kopyalanmaz; onu etkili kılan teknik çıkar, kopya/belirsiz teknik düşer. Her teknik B1 hattında aday
  kural (Bugün Onayla/Hayır) ve Meczup sohbette sorar: "evet" hepsi, "hayır" hiçbiri, "yalnız 2" seçilen (0 token).
- Alınan ilgili Kurgu ajanının kuralı olur (B2 kapsamı sahibin sözünden, B3 karne kapısı açılır); alınmayan
  "alınmadı" kalır, benzeri bir daha önerilmez ve sonraki incelemenin istemine girer.
- Atölye'nin açamadığı bağlantıda Meczup dosyayı ister; sohbete eklenen dosya o referans olur.
"""
import json
from unittest.mock import patch
from urllib.parse import urlencode

import atolye
import learning_loop
import project_center
import referans
from test_m17_d2_dogal_cumle import Fixture

PNG = b'\x89PNG\r\n\x1a\n' + b'0' * 64


def found(*rows):
    return json.dumps({'teknikler': [{'eksen': a, 'teknik': t, 'neden': w, 'uygulama': u} for a, t, w, u in rows]},
                      ensure_ascii=False)


THREE = found(('kesme', 'Kesmeler müziğin vuruşlarına denk düşer, ortalama sahne 0,8 saniye.', 'ritim nabız gibi', 'sahne süresi 800 ms'),
              ('isik', 'Tek yönlü yan ışık, yüzün yarısı gölgede kalır.', 'gerilim', 'atmosfer amber_lamp'),
              ('yazi', 'Yazı kadrajın alt üçte birinde, sola yaslı ve kısa.', 'okunur', ''),
              ('renk', 'Bu videonun aynısını yap.', '', ''))  # kopya → düşer


class B7ReferenceTest(Fixture):
    def setUp(self):
        super().setUp()
        self.fx.api('/api/eser', {'id': self.fx.work, 'title': 'Eşik', 'kind': 'Video',
                                  'rooms': ['Müzisyen', 'Kurgu', 'social']})
        self.media, self.prompts, self.ref_answers = [], [], []
        plain = atolye.ask_gemini.side_effect

        def fake(model, prompt, *a, **k):
            if k.get('purpose') == 'Referans tekniği':
                self.prompts.append(prompt)
                self.media.append(k.get('media_parts'))
                return self.ref_answers.pop(0)
            return plain(model, prompt, *a, **k)
        atolye.ask_gemini.side_effect = fake
        self.kicked = []
        kick = patch.object(atolye, 'kick_reference',  # arka plan iş parçacığı yerine cevaptan sonra elle (analyze_now)
                            side_effect=lambda: self.kicked.append(1))
        kick.start()
        self.addCleanup(kick.stop)

    def analyze_now(self):
        return referans.analyze(atolye.database, atolye.asset_root(), atolye.reference_model)

    def give(self, url='https://youtu.be/abcdefghijk', words='kesmeleri çok iyi', answer=THREE):
        self.ref_answers.append(answer)
        self.answers = ['Güzel örnek.\n⟦kaydet|referans|Eşik|' + url + ' ' + words + '⟧']
        reply = self.meczup('Şu videonun ' + words + ' ' + url)
        self.analyze_now()
        return reply

    def last_turn(self):
        with atolye.database() as db:
            return db.execute('SELECT answer FROM meczup_conversation ORDER BY created DESC, rowid DESC LIMIT 1').fetchone()[0]

    def rows(self, sql, *args):
        with atolye.database() as db:
            return [dict(r) for r in db.execute(sql, args)]

    def candidates(self):
        return self.rows("SELECT * FROM skill_growth_candidates WHERE lesson_id LIKE 'ref:%' ORDER BY created")

    def test_link_becomes_technique_proposals_and_yes_makes_them_rules(self):
        reply = self.give()
        self.assertIn('Referansı aldım; içeriğini değil, onu etkili kılan tekniği', reply)
        self.assertNotIn('⟦', reply)
        self.assertEqual(self.media[0], [{'fileData': {'fileUri': 'https://youtu.be/abcdefghijk'}}])
        self.assertIn('kopyalamak DEĞİL', self.prompts[0])
        asked = self.last_turn()
        self.assertIn('İçeriğini değil, onu etkili kılan tekniği aldım', asked)
        self.assertIn('1) Kesme hızı — Kesmeler müziğin vuruşlarına denk', asked)
        self.assertIn('3) Yazı yerleşimi', asked)
        self.assertNotIn('aynısını', asked)
        self.assertTrue(asked.endswith('Bunları Görsel ve Kurgu’nun kuralı yapayım mı?'))
        got = self.candidates()
        self.assertEqual([(c['agent'], c['state']) for c in got],
                         [('Video Kurgucusu', 'pending'), ('Görsel Yönetmen', 'pending'), ('Video Kurgucusu', 'pending')])
        self.assertIn('Kopyalama yasağı', got[0]['proposed_instructions'])
        self.assertIn('Kapsam: oda geneli', got[0]['proposed_instructions'])
        calls = len(self.calls)
        self.assertEqual(self.meczup('evet'), '3 tekniği kural yaptım; sonraki işlerde uygulanır.')
        self.assertEqual(len(self.calls), calls)  # 0 token
        self.assertEqual({c['state'] for c in self.candidates()}, {'approved'})
        self.assertEqual({r['state'] for r in self.rows('SELECT state FROM referans_teknikleri')}, {'alindi'})
        self.assertEqual(len(self.rows("SELECT * FROM skill_gates WHERE state='olcum'")), 3)  # B3 ölçer
        again = self.give(answer=THREE)  # aynı referans yeniden incelenmez
        self.assertIn('daha önce inceledim', again)
        self.assertEqual(len(self.prompts), 1)

    def test_no_is_remembered_and_never_proposed_again(self):
        self.give()
        self.assertEqual(self.meczup('hayır'), 'Tamam, almadım; bir daha önermeyeceğim.')
        self.assertEqual({c['state'] for c in self.candidates()}, {'rejected'})
        self.assertEqual({r['state'] for r in self.rows('SELECT state FROM referans_teknikleri')}, {'alinmadi'})
        similar = found(('kesme', 'Kesmeler müziğin vuruşlarına denk düşüyor, sahne ortalama 0,8 saniye.', '', ''))
        self.give(url='https://www.youtube.com/watch?v=zyxwvutsrqp', words='buna benzer olsun', answer=similar)
        self.assertIn('Sahibin almadıkları:', self.prompts[1])
        self.assertIn('Kesme hızı: Kesmeler müziğin vuruşlarına', self.prompts[1].split('Sahibin almadıkları:')[1])
        self.assertIn('yeni bir teknik çıkmadı', self.last_turn())
        self.assertEqual(len(self.candidates()), 3)  # yeni aday yok, soru yok

    def test_owner_picks_one_and_scope_follows_his_words(self):
        self.give(words='yazısı çok iyi, yalnız bu eser için')
        self.assertIn('yalnız Eşik için Görsel ve Kurgu’nun kuralı', self.last_turn())
        self.assertEqual(self.meczup('yalnız 2'), '1 tekniği kural yaptım; kalanları almadım, bir daha önermeyeceğim.')
        states = [c['state'] for c in self.candidates()]
        self.assertEqual(states, ['rejected', 'approved', 'rejected'])
        chosen = self.candidates()[1]
        scope = self.rows('SELECT scope FROM agent_skill_scopes WHERE skill=?', chosen['skill_id'])
        self.assertEqual(scope[0]['scope'], 'eser')

    def test_today_card_decision_counts_too(self):
        self.give()
        for c in self.candidates():
            with atolye.database() as db:
                learning_loop.decide_skill_growth(db, {'work': c['work'], 'id': c['id'], 'decision': 'rejected'})
        self.assertEqual({r['state'] for r in self.rows('SELECT state FROM referans_teknikleri')}, {'alinmadi'})
        self.assertEqual(self.meczup('evet'), 'Bunlara zaten karar vermişsin.')

    def test_attached_image_is_the_reference_and_unseen_link_asks_for_the_file(self):
        with atolye.database() as db:
            project_center.save_file(db, atolye.asset_root(), self.fx.work, 'beğendiğim afiş.png', PNG)
        self.ref_answers.append(found(('yazi', 'Başlık kadrajın üst üçte birinde, ortalı ve tek satır.', '', '')))
        self.answers = ['Bakıyorum.\n⟦kaydet|referans|Eşik|bu afişin yazı yerleşimi çok iyi⟧']
        self.meczup('bu afişin yazı yerleşimi çok iyi')
        self.assertTrue(self.kicked)
        self.analyze_now()
        part = self.media[0][0]['inlineData']
        self.assertEqual(part['mimeType'], 'image/png')
        self.assertEqual(self.candidates()[0]['agent'], 'Ressam')  # görselde yazı Ressam'ın
        # Atölye'nin açamadığı bağlantı: model çağrısı yok, Meczup dosyayı ister; eklenen dosya o referans olur
        self.ref_answers.append(found(('kamera', 'Kamera yavaşça öne kayar, ilk iki saniye sabit kalır.', '', 'push_in')))
        self.answers = ['Güzel.\n⟦kaydet|referans|Eşik|https://www.instagram.com/reel/xyz ışığı çok iyi⟧']
        reply = self.meczup('şunun ışığı çok iyi https://www.instagram.com/reel/xyz')
        self.assertIn('içini göremiyorum; videoyu ya da görseli buraya eklersen', reply)
        self.assertEqual(len(self.prompts), 1)
        query = urlencode({'name': 'reel.mp4', 'chat_attach': '1', 'work': self.fx.work, 'request_id': 'd' * 32})
        result = self.fx.api('/api/eser-dosya?' + query, binary=b'\x00\x00\x00\x18ftypmp42' + b'0' * 64)
        self.assertIn('Referans olarak aldım', result['chat']['reply'])
        self.analyze_now()
        self.assertEqual(self.media[1][0]['inlineData']['mimeType'], 'video/mp4')
        self.assertIn('Kamera — Kamera yavaşça öne kayar', self.last_turn())

    def test_model_trouble_is_retried_then_said_once(self):
        self.ref_answers.extend(['bozuk', 'bozuk', 'bozuk'])
        self.answers = ['Bakarım.\n⟦kaydet|referans|Eşik|https://youtu.be/abcdefghijk ışık⟧']
        self.meczup('şunun ışığı https://youtu.be/abcdefghijk')
        self.analyze_now()
        with atolye.database() as db:
            row = dict(db.execute('SELECT state, attempts FROM referanslar').fetchone())
        self.assertEqual(row, {'state': 'hata', 'attempts': 1})
        self.assertNotIn('inceleyemedim', self.last_turn())
        for _ in range(2):
            self.analyze_now()
        self.assertIn('Referansı inceleyemedim', self.last_turn())
        self.analyze_now()
        self.assertEqual(len(self.prompts), 3)  # üçten fazla denenmez

    def test_given_in_an_agent_chat_the_rules_are_that_agents_and_the_answer_returns_there(self):
        import meczup_intent
        import sohbet_eylem
        key = meczup_intent.room_key(self.fx.work, 'Kurgu', 'Görsel Yönetmen')
        self.ref_answers.append(THREE)
        text, found = sohbet_eylem.from_reply(atolye.database, 'Bakarım.\n⟦kaydet|referans||https://youtu.be/abcdefghijk⟧',
                                              conversation=key, work=self.fx.work, room='Kurgu',
                                              agent='Görsel Yönetmen', root=atolye.asset_root())
        self.assertIn('Referansı aldım', text)
        self.analyze_now()
        self.assertEqual({c['agent'] for c in self.candidates()}, {'Görsel Yönetmen'})
        turn = self.rows("SELECT replies FROM conversation WHERE id LIKE 'bildirim:%'")
        self.assertIn('Görsel ve Kurgu’nun kuralı yapayım mı?', json.loads(turn[0]['replies'])[0]['text'])
        reply = sohbet_eylem.pending_reply(atolye.database, '1 ve 3', key, work=self.fx.work, room='Kurgu',
                                           agent='Görsel Yönetmen', root=atolye.asset_root())
        self.assertEqual(reply, '2 tekniği kural yaptım; kalanları almadım, bir daha önermeyeceğim.')

    def test_pick_understands_plain_answers(self):
        self.assertEqual(referans.pick('1 ve 3'), {1, 3})
        self.assertEqual(referans.pick('yalnız 2'), {2})
        self.assertEqual(referans.pick('1, 2'), {1, 2})
        self.assertIsNone(referans.pick('evet'))
        self.assertIsNone(referans.pick('2 tane daha üret'))


if __name__ == '__main__':
    import unittest
    unittest.main()
