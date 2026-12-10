"""M22 · kampanya sonucunu ve çıkarımını Meczup yazar, sahip yalnız onaylar (gerçek HTTP akışı; dış çağrı sahte)."""
import json
import unittest
from datetime import datetime, timedelta, timezone

import test_opportunity_campaigns as campaigns
import atolye
import kampanya_sonuc
import meczup_ihtiyac
import sohbet_eylem


class FakeYouTube:
    def __init__(self, metrics=None, error=None):
        self.metrics = metrics if metrics is not None else {'views': 1500, 'estimatedMinutesWatched': 300,
                                                            'subscribersGained': 12, 'subscribersLost': 1}
        self.error = error
        self.calls = 0

    def account(self):
        return {'id': 'UCkanal', 'title': 'Meczup'}

    def analytics(self, account, video):
        self.calls += 1
        if self.error:
            raise RuntimeError(self.error)
        return {'account': {'id': account}, 'title': 'Eşik Shorts', 'start': '2026-11-11', 'end': '2026-12-08',
                'metrics': self.metrics}


def ago(days):
    return (datetime.now(timezone.utc) - timedelta(days=days)).isoformat(timespec='microseconds')


class M22KampanyaSonucuTest(unittest.TestCase):
    def setUp(self):
        self.oc = campaigns.OpportunityCampaignTest('test_parallel_duplicate_creation_is_atomic_and_survives_restart_and_zip')
        self.oc.setUp()
        self.addCleanup(self.oc.doCleanups)
        self.api, self.work = self.oc.api, self.oc.work
        self.flow = self.oc.create()
        self.edit, self.social, self.video = self.oc.finish(self.flow)
        self.campaign = self.flow['campaign']

    def publish(self, days_ago=8):
        due = (datetime.now(timezone.utc) + timedelta(days=1)).isoformat()
        publication = self.api('/api/yayin', {
            'work': self.work, 'company_job': self.social, 'company_version': 1, 'asset': self.video,
            'platform': 'YouTube', 'account': 'UCkanal', 'mode': 'test', 'title': 'Eşik Shorts',
            'body': 'Yalnız test.', 'due': due, 'cadence': 0})['id']
        with atolye.database() as db:
            db.execute("UPDATE publication SET status='Yayımlandı',result=? WHERE id=?",
                       ('https://www.youtube.com/watch?v=abcdefghijk', publication))
            db.execute("UPDATE publication_history SET created=? WHERE publication=? AND status='Yayımlandı'",
                       (ago(days_ago), publication))
        return publication

    def set_brief(self, **values):
        with atolye.database() as db:
            brief = json.loads(db.execute('SELECT content FROM campaign_briefs WHERE campaign=?',
                                          (self.campaign,)).fetchone()[0])
            brief.update(values)
            db.execute('UPDATE campaign_briefs SET content=? WHERE campaign=?',
                       (json.dumps(brief, ensure_ascii=False), self.campaign))

    def items(self):
        with atolye.database() as db:
            return [i for i in meczup_ihtiyac.items(db) if i['need_kind'] == 'campaign_result']

    def last_chat(self):
        with atolye.database() as db:
            return db.execute('SELECT answer FROM meczup_conversation ORDER BY created DESC, rowid DESC LIMIT 1').fetchone()[0]

    def learnings(self):
        with atolye.database() as db:
            return [json.loads(r[0]) for r in db.execute('SELECT content FROM campaign_learnings WHERE campaign=?',
                                                         (self.campaign,))]

    def status(self):
        with atolye.database() as db:
            return db.execute('SELECT status FROM campaigns WHERE id=?', (self.campaign,)).fetchone()[0]

    def test_rules(self):
        self.assertEqual(kampanya_sonuc.period_days('İlk 7 günde %60'), 7)
        self.assertEqual(kampanya_sonuc.period_days('2 hafta içinde'), 14)
        self.assertEqual(kampanya_sonuc.period_days('bir ay'), 7)
        self.assertEqual(kampanya_sonuc.target_number('İlk 7 günde 1.000 izlenme'), 1000)
        self.assertEqual(kampanya_sonuc.target_number('İlk 7 günde %60'), None)
        self.assertEqual(kampanya_sonuc.target_number('3 günde 2 bin izlenme'), 2000)
        self.assertEqual(kampanya_sonuc.metric_kind('Geçişte izleyici tutunma oranı'), None)
        self.assertEqual(kampanya_sonuc.metric_kind('İzlenme sayısı'), 'views')
        self.assertEqual(kampanya_sonuc.money('evet, reklama 150 TL harcadım'), ('spend', 15000, 'TRY'))
        self.assertEqual(kampanya_sonuc.money('sponsordan 300,50 lira gelir geldi'), ('revenue', 30050, 'TRY'))
        self.assertIsNone(kampanya_sonuc.money('reklam yok, harcamadım'))
        self.assertIsNone(kampanya_sonuc.money('teşekkürler'))

    def test_meczup_measures_writes_asks_and_owner_approves_with_spend(self):
        self.set_brief(metric='İzlenme', target='İlk 7 günde 1.000 izlenme')
        self.publish(days_ago=2)
        youtube = FakeYouTube()
        self.assertEqual(kampanya_sonuc.cycle(atolye.database, youtube), 0)  # dönem dolmadı
        self.assertEqual(youtube.calls, 0)
        self.publish(days_ago=9)
        self.assertEqual(kampanya_sonuc.cycle(atolye.database, youtube), 1)
        self.assertEqual(kampanya_sonuc.cycle(atolye.database, youtube), 0)  # bir kez sorulur
        with atolye.database() as db:
            measured = db.execute('SELECT video,metrics FROM youtube_measurements WHERE work=?', (self.work,)).fetchone()
        self.assertEqual(measured['video'], 'abcdefghijk')
        question = self.last_chat()
        self.assertIn('1.500 izlenme', question)
        self.assertIn('Hipotez tuttu', question)
        self.assertIn('Esere böyle bağlayayım mı?', question)
        self.assertIn('Reklama harcadıysan', question)  # brifte reklam bütçesi var, harcama kaydı yok
        self.assertNotIn('⟦', question)
        listed = self.items()
        self.assertEqual(len(listed), 1)
        self.assertEqual((listed[0]['apply_label'], listed[0]['optional_answer']), ('Onayla', True))
        self.assertEqual(self.learnings(), [])  # sahip onaylamadan bağlanmaz
        reply = atolye.need_reply('evet, reklama 150 TL harcadım', 'meczup')
        self.assertIn('esere bağladım', reply)
        self.assertIn('harcama 150,00 TRY', reply)
        learned = self.learnings()
        self.assertEqual(len(learned), 1)
        self.assertTrue(learned[0]['available'])
        self.assertEqual(learned[0]['url'], 'https://www.youtube.com/watch?v=abcdefghijk')
        self.assertIn('%150', learned[0]['lesson'])
        self.assertEqual(self.status(), 'Kapandı')
        with atolye.database() as db:
            spent = db.execute("SELECT amount FROM campaign_events WHERE campaign=? AND kind LIKE '%Harcama kaydı'",
                               (self.campaign,)).fetchall()
        self.assertEqual([r[0] for r in spent], [15000])
        self.assertEqual(self.items(), [])
        self.assertIsNone(atolye.need_reply('evet', 'meczup'))  # kapanan soru yeniden yakalanmaz

    def test_unmeasurable_metric_and_owner_correction_from_today(self):
        self.publish(days_ago=9)  # fixture ölçütü tutunma oranı: rapordan çıkmaz
        kampanya_sonuc.cycle(atolye.database, FakeYouTube())
        self.assertIn('doğrulanmış sayılmaz', self.last_chat())
        need = self.items()[0]['id']
        message = atolye.need_decide(need, 'answer', 'Açılış işe yaradı ama kitle fazla dardı.')
        self.assertIn('senin cümlenle', message)
        self.assertEqual(self.learnings()[0]['lesson'], 'Açılış işe yaradı ama kitle fazla dardı.')

    def test_owner_declines_and_meczup_does_not_ask_again(self):
        self.publish(days_ago=9)
        kampanya_sonuc.cycle(atolye.database, FakeYouTube())
        self.assertIn('bağlamadım', atolye.need_reply('hayır', 'meczup'))
        self.assertEqual(self.learnings(), [])
        self.assertEqual(kampanya_sonuc.cycle(atolye.database, FakeYouTube()), 0)
        self.assertEqual(self.items(), [])

    def test_failed_measurement_retries_then_writes_no_data_result(self):
        self.publish(days_ago=9)
        youtube = FakeYouTube(error='HTTP 403')
        self.assertEqual(kampanya_sonuc.cycle(atolye.database, youtube), 0)
        with atolye.database() as db:
            draft = db.execute('SELECT * FROM campaign_result_drafts WHERE campaign=?', (self.campaign,)).fetchone()
            self.assertEqual((draft['state'], draft['failures']), ('measuring', 1))
            self.assertIn('Meczup ölçümü yeniden deneyecek', kampanya_sonuc.card_state(db, self.campaign))
        later = datetime.now(timezone.utc) + timedelta(hours=7)
        self.assertEqual(kampanya_sonuc.cycle(atolye.database, youtube, now=later), 0)
        self.assertEqual(kampanya_sonuc.cycle(atolye.database, youtube, now=later + timedelta(hours=7)), 1)
        self.assertEqual(youtube.calls, 3)
        self.assertIn('veri alınamadı', self.last_chat())
        atolye.need_reply('tamam teşekkürler', 'meczup')
        learned = self.learnings()[0]
        self.assertFalse(learned['available'])
        self.assertIn('HTTP 403', learned['limitation'])

    def test_no_youtube_video_waits_grace_then_no_data(self):
        self.assertEqual(kampanya_sonuc.cycle(atolye.database, FakeYouTube()), 0)
        with atolye.database() as db:
            db.execute('UPDATE company_events SET created=? WHERE subject=?', (ago(15), self.social))
        self.assertEqual(kampanya_sonuc.cycle(atolye.database, FakeYouTube()), 1)
        self.assertIn('YouTube’da yayımlanmadı', self.last_chat())

    def test_campaign_spend_from_natural_chat_and_undo(self):
        text, done = sohbet_eylem.from_reply(atolye.database, 'Not aldım. ⟦kaydet|kampanya|Eşik|harcama 200 TL⟧',
                                             conversation='meczup', work=self.work)
        self.assertNotIn('⟦', text)
        self.assertIn('harcama olarak 200,00 TRY yazdım', text)
        with atolye.database() as db:
            rows = db.execute("SELECT id,amount FROM campaign_events WHERE campaign=? AND kind='Harcama kaydı'",
                              (self.campaign,)).fetchall()
            self.assertEqual([r['amount'] for r in rows], [20000])
            self.assertTrue(sohbet_eylem._undo(db, done[0]['undo']))
            self.assertEqual(db.execute("SELECT COUNT(*) FROM campaign_events WHERE campaign=? AND kind='Harcama kaydı'",
                                        (self.campaign,)).fetchone()[0], 0)
        text, _ = sohbet_eylem.from_reply(atolye.database, '⟦kaydet|kampanya|Eşik|harcama 20 USD⟧',
                                          conversation='meczup', work=self.work)
        self.assertIn('TRY ile tutuluyor', text)

    def test_campaign_card_keeps_forms_only_under_manual(self):
        source = (atolye.Path(atolye.__file__).parent / 'web' / 'pazarlama.js').read_text(encoding='utf-8')
        self.assertIn('elleSecenekler(...manual)', source)
        self.assertIn("manual.push(campaignResultForm(", source)
        self.assertNotIn("card.append(campaignResultForm(", source)
        self.assertNotIn('card.append(log)', source)


if __name__ == '__main__':
    unittest.main()
