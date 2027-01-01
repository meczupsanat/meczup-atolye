"""M17-a (GEL-026-A2/A3, sahip 8 Aralık 2026): ajana/odaya iş "Talimat + Model" tek kutusundan.

* Oda ve ajan sohbetinde emir kipi doğrudan iş olur (eskiden ⚡ düğmesi ve 6 kutulu görev formu vardı);
  sohbetteki model seçimi işe geçer ("Otomatik" = 0 token seçim). Sonuç aynı sohbete gelir (M26).
* "Bunu görev olarak al" son konuşmayı doğrudan işe çevirir (eskiden düzenlenecek taslak formu açılıyordu);
  Meczup sohbetinde de, oda sohbetinde de.
* Soru, öneri ve sohbet iş açmaz. Ayrı görev formu, "Bu ajana görev ver" ve "Odaya görev ver" ekranda yok;
  harita en geniş alan olarak kalır.
"""
import re
import unittest
from pathlib import Path
from unittest.mock import patch

import atelier_hierarchy
import atolye
import meczup_intent
from test_m26_is_sonuc import Fixture

WEB = Path(atolye.__file__).resolve().parent / 'web'


class RoomChatLaunches(Fixture):
    def room(self, message, agent='Sosyal Medya Koordinatörü', model='auto', mode='local'):
        payload = {'work': self.fx.work, 'room': 'social', 'agent': agent, 'mode': mode, 'model': model,
                   'message': message}
        if mode == 'gemini':  # gerçek akış: önizleme imzası + istek kimliği
            review = self.fx.api('/api/sohbet-onizle', payload)
            payload.update(approval=review['approval'], request_id=review['request_id'])
        return self.fx.api('/api/sohbet', payload)

    def launches(self, agent='Sosyal Medya Koordinatörü'):
        state = self.fx.api('/api/sohbet?' + atolye.urllib.parse.urlencode(
            {'work': self.fx.work, 'room': 'social', 'agent': agent}))
        return state, [launch for launch in state['launches'].values()]

    def test_imperative_in_agent_chat_launches_to_that_agent_with_chosen_model(self):
        seen = {}
        real = atelier_hierarchy.launch_chain

        def spy(database, root, data, **kwargs):
            seen.update(data)
            return real(database, root, data, **kwargs)
        cevap = '[{"agent":"Sosyal Medya Koordinatörü","text":"Hazırlıyorum.\\n⟦yap|iş|Eşik|Kısa bir tanıtım metni yaz⟧"}]'
        with patch.object(atelier_hierarchy, 'launch_chain', spy), patch.object(atolye, 'ask_gemini', return_value=cevap):
            self.room('Eşik için kısa bir tanıtım metni yaz', model='gemini-3.8-flash', mode='gemini')
        self.assertEqual((seen['route'], seen['room'], seen['agent']), ('agent', 'social', 'Sosyal Medya Koordinatörü'))
        self.assertEqual(seen['model_choice'], 'gemini-3.8-flash')
        state, launches = self.launches()
        self.assertEqual(len(launches), 1)
        self.assertEqual(launches[0]['state'], 'launched')
        reply = state['turns'][0]['replies'][0]['text']
        self.assertNotIn('form', reply.lower())

    def test_automatic_model_means_zero_token_choice(self):
        seen = {}
        real = atelier_hierarchy.launch_chain

        def spy(database, root, data, **kwargs):
            seen.update(data)
            return real(database, root, data, **kwargs)
        with patch.object(atelier_hierarchy, 'launch_chain', spy):
            self.room('Eşik için kısa bir tanıtım metni yaz', model='auto')
        self.assertEqual(seen['model_choice'], '')

    def test_questions_and_suggestions_do_not_launch(self):
        for message in ('Tanıtım metni yazabilir misin?', 'Bence tanıtım metni yazsak iyi olur', 'Merhaba'):
            self.room(message)
        _, launches = self.launches()
        self.assertEqual(launches, [])

    def test_take_this_as_task_converts_the_room_conversation(self):
        self.room('Eşik tanıtımında giriş cümlesi sade olsun, kapanış soruyla bitsin')
        self.room('Bunu görev olarak al')
        _, launches = self.launches()
        self.assertEqual(len(launches), 1)
        with atolye.database() as db:
            goal = db.execute("SELECT goal FROM meczup_chat_launches WHERE conversation LIKE 'room:%'").fetchone()[0]
        self.assertIn('kapanış soruyla bitsin', goal)
        self.assertNotIn('Bunu görev olarak al', goal)

    def test_take_this_as_task_in_meczup_chat_launches_without_a_draft_form(self):
        self.failing = False
        self.say('Eşik için bir sonbahar şiiri düşünüyorum, kısa olsun')
        with patch.object(atolye, 'CHAT_PLAN_IN_BACKGROUND', False):
            self.say('Konuştuklarımızı göreve çevir')
        with atolye.database() as db:
            rows = db.execute("SELECT goal,state FROM meczup_chat_launches WHERE conversation='meczup'").fetchall()
        self.assertEqual(len(rows), 1)
        self.assertIn('sonbahar şiiri', rows[0]['goal'])


class ExplicitConvert(unittest.TestCase):
    def test_phrases(self):
        for text in ('Bunu görev olarak al', 'konuştuklarımızı talimata çevir.', 'Bu konuşmadan iş çıkar',
                     'kararlaştırdığımızı göreve dönüştür'):
            self.assertTrue(meczup_intent.explicit_convert(text), text)
        for text in ('bunu görev olarak alalım mı?', 'görev nedir', 'bunu al'):
            self.assertFalse(meczup_intent.explicit_convert(text), text)


class NoTaskForm(unittest.TestCase):
    def test_task_form_and_assign_buttons_are_gone(self):
        html = (WEB / 'index.html').read_text(encoding='utf-8')
        for gone in ('id="task-form"', 'id="assign-agent"', 'id="assign-room"', 'Çalışma biçimi</label>'):
            self.assertNotIn(gone, html)
        self.assertIn('id="agent-chat"', html)
        scripts = '\n'.join((WEB / name).read_text(encoding='utf-8')
                            for name in ('atolye.js', 'calisma.js', 'meczup-dialogue.js'))
        for gone in ("byId('task-form')", 'görev olarak alsın', 'showComposer(', 'setTaskTarget(', 'meczupTaskDraft('):
            self.assertNotIn(gone, scripts)
        # Model köşede: oda/ajan sohbetinde "Otomatik" ilk seçenek.
        self.assertTrue(re.search(r"model\.prepend\(new Option\('Otomatik', 'auto'\)\)", scripts))


if __name__ == '__main__':
    unittest.main()
