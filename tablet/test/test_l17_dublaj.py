"""L17 (Ö35): dublaj onaylanan bölüm çevirisinden kendiliğinden; varsayılan yalnız İz ve Gölge."""
import io
import struct
import unittest
import wave
from unittest.mock import patch

import atolye
import bolum_dublaj
import dubbing_studio
import test_episode_package as fixtures


def speech(ms, value=800):
    frames = 24 * ms
    buf = io.BytesIO()
    with wave.open(buf, 'wb') as out:
        out.setnchannels(1); out.setsampwidth(2); out.setframerate(24000)
        out.writeframes(struct.pack('<h', value) * frames)
    return buf.getvalue()


class BolumDublajTests(unittest.TestCase):
    def setUp(self):
        self.ep = fixtures.EpisodePackageTests()
        self.ep.setUp()
        self.addCleanup(self.ep.doCleanups)
        self.fx, self.work = self.ep.fx, self.ep.work
        self.calls = []

    def title(self, text):
        with atolye.database() as db:
            db.execute('UPDATE works SET title=? WHERE id=?', (text, self.work))

    def speak(self, text, voice, work, language):
        self.calls.append((text, voice, language))
        return speech(500), 500, 'gemini-3.8-flash-tts'

    def run_cycle(self, speak=None):
        with patch.object(atolye, 'dub_speak', speak or self.speak):
            return atolye.dub_cycle()

    def rows(self):
        with atolye.database() as db:
            return [dict(r) for r in db.execute('SELECT * FROM bolum_dublaj ORDER BY created')]

    def ready_now(self):
        with atolye.database() as db:
            db.execute("UPDATE bolum_dublaj SET next_at=''")

    def approve_translation(self, version=0, body='A voice at the threshold.'):
        item = self.ep.save('translation', 'en', body=body, version=version)
        self.ep.approve_artifact(item)
        return item

    def test_only_enabled_work_and_only_after_the_translation_is_approved(self):
        self.approve_translation()
        self.assertIsNone(self.run_cycle())  # Eşik: dublaj kapalı
        self.assertEqual(self.rows(), [])
        self.title('İz ve Gölge 3')
        draft = self.ep.save('translation', 'en', body='Second draft.', version=1)
        self.assertIsNone(self.run_cycle())  # son sürüm henüz onaylı değil
        self.ep.approve_artifact(draft)
        dub = self.run_cycle()
        self.assertEqual(self.calls, [('Second draft.', 'Orus', 'en')])
        self.assertEqual((dub['language'], dub['duration_ms']), ('en', 500))
        with atolye.database() as db:
            last = db.execute('SELECT answer,model FROM meczup_conversation ORDER BY created DESC LIMIT 1').fetchone()
        self.assertEqual(tuple(last), ('İz ve Gölge 3: İngilizce dublajı hazır (1 sn, Orus); dosyası eserde.', 'sonuc'))
        self.assertIsNone(self.run_cycle())  # bir kez
        self.assertEqual(len(self.calls), 1)

    def test_subtitle_is_preferred_and_later_approval_of_the_other_does_not_redo(self):
        self.title('İz ve Gölge 3')
        self.ep.ready()  # tr + en altyazı onaylı; kaynak dil seslendirilmez
        self.run_cycle()
        self.assertEqual([c[2] for c in self.calls], ['en'])
        self.approve_translation()
        self.assertIsNone(self.run_cycle())
        self.assertEqual(len(self.calls), 1)

    def test_plan_language_puts_the_dub_into_the_episode_for_review(self):
        self.title('İz ve Gölge 3')
        self.ep.act('plan', **{**self.ep.plan_data, 'version': 1, 'dubbing_languages': ['en']})
        self.approve_translation()
        self.run_cycle()
        dubs = [i for i in self.ep.state()['artifacts'] if i['content']['kind'] == 'dub']
        self.assertEqual([(d['state'], d['content']['voice_source']) for d in dubs], [('review_required', 'Gemini TTS · Orus')])

    def test_failure_waits_and_resumes_without_paying_for_finished_parts(self):
        self.title('İz ve Gölge 3')
        body = '\n\n'.join(f'Paragraph {n}. ' + 'word ' * 380 for n in range(3))
        self.approve_translation(body=body)
        done = []

        def flaky(text, voice, work, language):
            if len(done) == 1:
                done.append('kota')
                raise RuntimeError('Gemini ses üretimi: TTS modelleri yanıt vermedi (kota/hız sınırı).')
            done.append(text)
            return speech(500), 500, 'm'
        self.assertIsNone(self.run_cycle(flaky))
        [row] = self.rows()
        self.assertEqual((row['state'], row['attempts']), ('bekliyor', 1))
        self.assertIsNone(self.run_cycle(flaky))  # vakti gelmedi
        self.assertEqual(len(done), 2)
        self.ready_now()
        dub = self.run_cycle(flaky)
        self.assertEqual(dub['duration_ms'], 1500)
        self.assertEqual(len([d for d in done if d != 'kota']), 3)  # ilk parça ikinci kez üretilmedi
        self.assertEqual(list((atolye.asset_root().parent / 'dublaj-gecici').iterdir()), [])

    def test_owner_changes_the_voice_and_it_is_made_again(self):
        self.title('İz ve Gölge 3')
        self.approve_translation()
        self.run_cycle()
        self.fx.rejected('/api/dublaj', {'action': 'voice', 'work': self.work, 'language': 'en', 'voice_name': 'Yok'})
        saved = self.fx.api('/api/dublaj', {'action': 'voice', 'work': self.work, 'language': 'en', 'voice_name': 'Kore'})
        self.assertEqual(saved['notice'], 'İngilizce dublajını Kore sesiyle yeniden üretiyorum.')
        self.assertEqual(self.run_cycle()['voice_name'], 'Kore')
        [item] = self.fx.api('/api/dublaj?work=' + self.work)['bolum']['items']
        self.assertEqual((item['line'], item['voice']), ('İngilizce · hazır', 'Kore'))

    def test_timed_parts_start_at_their_cue(self):
        wav, duration = bolum_dublaj.join([(0, speech(500)), (2000, speech(500))])
        self.assertEqual(duration, 2500)
        late, duration = bolum_dublaj.join([(0, speech(3000)), (2000, speech(500))])
        self.assertEqual(duration, 3500)  # uzun konuşma kesilmez, sıradaki ardına gelir

    def test_ledger_and_budget_path_is_the_same_as_other_speech(self):
        with patch.object(dubbing_studio, 'synthesize', return_value=(b'', 0, 'm')) as call:
            atolye.dub_speak('Hello', 'Orus', self.work, 'en')
        self.assertIs(call.call_args.kwargs['database'], atolye.database)
        self.assertEqual(call.call_args.kwargs['purpose'], 'Dublaj (en)')


if __name__ == '__main__':
    unittest.main()
