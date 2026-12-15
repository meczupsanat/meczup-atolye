"""M27 · Ajan taslağa kadar sormasın + istem etiketi sızmasın (sahip, 8 Aralık 2026; cihaz 7 Aralık).

Cihazda Tasarı Odası sohbetinde Proje Yürütücüsü "onaylanmış plan / kayıtlı karar yok, çalışma tercihlerinizi
paylaşın [kural]" dedi. Nedenleri (kodda): oda sohbeti istemi "İşlem yapma, yalnızca tartış" diyordu ve hafıza
katmanının ``kural`` / ``eksik`` bölümleri kaynak gibi alıntılanıyordu.

* Oda sohbetinde ajan istenen şeyi taslak olarak yazar; plan/tercih yoksa sahibe soru atmaz.
* Zincirdeki ajan istemleri de aynı kuralı taşır (GEL-026-C1'in "taslağa kadar sorma" parçası).
* Model cevabındaki istem etiketleri ([kural] vb.) ekrana çıkmaz; [1] ve şarkı etiketleri ([Nakarat]) kalır.
* "Otomatik" / yerel kipte cevap model gerektiriyorsa ücretsiz modele çıkılır; işin durumu sorulursa kayıttan (0 token).
"""
import json
import unittest
from unittest.mock import patch

import atelier_hierarchy
import atolye
import meczup_self
import personal_runtime
import test_workflow_operations as fixtures
import workspace_tools as studio
from test_gel025_persistent_and_multiaccount import _reset_atolye_globals

LEAK = json.dumps([{'agent': 'Müzisyen',
                    'text': 'Onaylı plan yok; varsayımla yazdım [kural]. Kayıt [1] ve [eser_hafızası, 2] dayanak.\n'
                            '[Nakarat] bu dize kalır.'}], ensure_ascii=False)


class Fixture(unittest.TestCase):
    def setUp(self):
        _reset_atolye_globals()
        self.fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(_reset_atolye_globals)
        self.addCleanup(self.fx.doCleanups)

    def room(self, message, mode='local', **extra):
        self.fx.api('/api/sohbet', {'work': self.fx.work, 'room': 'Müzisyen', 'agent': 'Müzisyen',
                                    'mode': mode, 'message': message, **extra})
        turns = self.fx.api('/api/sohbet?' + atolye.urllib.parse.urlencode(
            {'work': self.fx.work, 'room': 'Müzisyen', 'agent': 'Müzisyen'}))['turns']
        return turns[-1]['replies'][0]['text']


class NoQuestionsBeforeDraft(Fixture):
    def test_room_chat_prompt_asks_for_a_draft_not_a_discussion(self):
        with atolye.database() as db:
            prompt = studio.chat_context(db, {'work': self.fx.work, 'room': 'Müzisyen', 'agent': 'Müzisyen',
                                              'message': 'antropoloji üzerine kısa bir yazı yaz'},
                                         atolye.asset_root(), atolye.company_ops.methods)[-1]
        self.assertNotIn('İşlem yapma, yalnızca tartış', prompt)
        self.assertIn('taslağı doğrudan bu yanıtta yaz', prompt)
        self.assertIn('sahibe soru olarak yöneltme', prompt)

    def test_chain_agent_prompts_carry_the_no_question_rule(self):
        launched = atelier_hierarchy.launch_chain(atolye.database, atolye.asset_root(),
                                                  {'goal': 'antropoloji üzerine kısa bir yazı yaz', 'route': 'meczup',
                                                   'work': self.fx.work},
                                                  api_key='k', default_gemini_model='gemini-3.8-flash')
        seen = []
        personal_runtime.cycle(atolye.database, atolye.asset_root(), worker='w',
                               model_call=lambda model, prompt, *a: seen.append(prompt) or 'Taslak metin.')
        self.assertTrue(seen, launched)
        self.assertIn(atelier_hierarchy.NO_OWNER_QUESTION, seen[0])


class PromptLabelsDoNotLeak(Fixture):
    def test_room_reply_is_cleaned_but_citations_and_song_tags_stay(self):
        with patch.object(atolye, 'API_KEY', 'k'), patch.object(atolye, 'free_agent_model', return_value=None), \
                patch.object(atolye, 'ask_gemini', return_value=LEAK):
            review = self.fx.api('/api/sohbet-onizle', {'work': self.fx.work, 'room': 'Müzisyen',
                                                         'agent': 'Müzisyen', 'mode': 'gemini',
                                                         'model': 'hafif', 'message': 'yazı hakkında ne düşünüyorsun?'})
            text = self.room('yazı hakkında ne düşünüyorsun?', mode='gemini', model='hafif', approval=review['approval'],
                             request_id=review['request_id'])
        self.assertNotIn('[kural]', text)
        self.assertNotIn('eser_hafızası', text)
        self.assertIn('[1]', text)
        self.assertIn('[Nakarat]', text)

    def test_meczup_answers_are_cleaned_too(self):
        self.assertEqual(meczup_self.screen_text('Tercihlerini paylaş [kural].'), 'Tercihlerini paylaş.')
        self.assertEqual(meczup_self.strip_labels('a [eksik, 3] b'), 'a b')
        self.assertEqual(meczup_self.strip_labels('```\n[kural]\n```'), '```\n[kural]\n```')


class AutoModeUsesFreeModel(Fixture):
    def test_local_mode_goes_to_free_model_when_available(self):
        calls = []

        def free(model, prompt, *a, **k):
            calls.append((model, k.get('purpose')))
            return LEAK
        with patch.object(atolye, 'free_agent_model', return_value='gemini-4-hydrogen'), \
                patch.object(atolye, 'free_tier_call', return_value=True), patch.object(atolye, 'ask_gemini', free):
            text = self.room('antropoloji üzerine kısa bir yazı nasıl olur?')  # M17: emir iş olur; burada sohbet
        self.assertEqual(calls, [('gemini-4-hydrogen', 'Sohbet (ücretsiz)')])
        self.assertIn('varsayımla yazdım', text)

    def test_without_free_tier_local_reading_stays(self):
        text = self.room('merhaba')  # fikstürde Gemini yok: ask_gemini çağrılırsa test düşer
        self.assertTrue(text)

    def test_free_model_failure_falls_back_with_one_line_reason(self):
        with patch.object(atolye, 'free_agent_model', return_value='gemini-4-hydrogen'), \
                patch.object(atolye, 'free_tier_call', return_value=True), \
                patch.object(atolye, 'ask_gemini', side_effect=RuntimeError("Gemini'ye ulaşılamadı (ağ).")):
            text = self.room('merhaba')
        self.assertTrue(text.startswith("Ücretsiz modele ulaşılamadı (Gemini'ye ulaşılamadı (ağ)); kayıtlı bağlam"), text)

    def test_gemini_mode_without_choice_prefers_free_model(self):
        with patch.object(atolye, 'API_KEY', 'k'), \
                patch.object(atolye, 'free_agent_model', return_value='gemini-4-hydrogen'), \
                patch.object(atolye, 'free_tier_call', return_value=True):
            review = self.fx.api('/api/sohbet-onizle', {'work': self.fx.work, 'room': 'Müzisyen',
                                                         'agent': 'Müzisyen', 'mode': 'gemini',
                                                         'model': '', 'message': 'merhaba'})
        self.assertEqual(review['model'], 'gemini-4-hydrogen')

    def test_status_question_is_answered_from_records_without_a_model(self):
        atelier_hierarchy.launch_chain(atolye.database, atolye.asset_root(),
                                       {'goal': 'antropoloji üzerine kısa bir yazı yaz', 'route': 'room',
                                        'room': 'Müzisyen', 'work': self.fx.work})
        with patch.object(atolye, 'free_agent_model', return_value='gemini-4-hydrogen'), \
                patch.object(atolye, 'free_tier_call', return_value=True):
            text = self.room('yazı ne durumda?')  # ask_gemini fikstürde yasak: model çağrılırsa düşer
        self.assertIn('“antropoloji üzerine kısa bir yazı yaz”: Çalışıyor', text)


if __name__ == '__main__':
    unittest.main()
