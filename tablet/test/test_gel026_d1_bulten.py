"""GEL-026-D1 (b) · Zamanlı iş + e-postayla giden teslim (bülten hattı; 0 token).

* Sohbette "her pazartesi sabah 8'de … bülteni hazırla, listeme gönder" denince iş zamanlı olur; Meczup tek satırla
  söyler. Vakti gelince aynı talimat Meczup işi olarak yeniden açılır; sonuç aynı sohbete gelir.
* Teslimdeki E-POSTA satırları sahibe giden metinden ayrılır; alıcı yoksa Meczup bir kez sorar (Bugün'e de düşer).
  Sahibin yazdığı adresler eserin listesine geçer; sonraki sayı yeniden sormaz.
* Gönderim yalnız "gönder / paylaş" ile (S2): her alıcıya ayrı Gmail taslağı + gönderim. "Teşekkürler" göndermez.
* "Bülteni durdur" zamanlı işi kapatır.
"""
import json
import unittest
from datetime import datetime, timezone
from unittest.mock import patch

import atolye
import chain_keeper
import dis_servisler
import eposta_teslim
import meczup_ihtiyac
import zamanli_is
from test_m26_is_sonuc import Fixture

ORDER = "Eşik için her pazartesi sabah 8'de kısa finans bülteni hazırla, listeme gönder"
LETTER = '\n'.join([
    'Merhaba,',
    'Bu hafta altın ve kur sakin; faiz kararı haftanın tek belirleyicisi.',
    'Sevgiyle, Meczup Sanat',
    'E-POSTA KONU: Haftalık finans bülteni',
])


class FakeGmail:
    def __init__(self):
        self.calls = []

    def __call__(self, method, url, token='', body=None, **_):
        self.calls.append((method, url.rsplit('/', 1)[-1], (body or {}).get('id', '')))
        return {'id': f'd{len(self.calls)}'}


class Unit(unittest.TestCase):
    def test_parse_describe_and_next_time(self):
        rule = zamanli_is.parse(ORDER)
        self.assertEqual(rule, {'every': 'hafta', 'weekday': 0, 'hour': 8, 'minute': 0})
        self.assertEqual(zamanli_is.describe(rule), 'her pazartesi 08:00')
        self.assertEqual(zamanli_is.parse('her gün akşam 7.30 özet yaz'),
                         {'every': 'gun', 'hour': 19, 'minute': 30})
        self.assertEqual(zamanli_is.parse('aylık rapor, ayın 5\'i')['day'], 5)
        self.assertEqual(zamanli_is.parse('cumaları kısa bir not')['weekday'], 4)
        self.assertIsNone(zamanli_is.parse('antropoloji üzerine kısa bir yazı yaz'))
        # Çarşamba 2026-12-09 20:00 İstanbul → sonraki pazartesi 08:00 İstanbul = 05:00 UTC
        after = datetime(2026, 12, 9, 17, 0, tzinfo=timezone.utc)
        self.assertEqual(zamanli_is.next_time(rule, after), '2026-12-14T05:00:00+00:00')
        self.assertEqual(zamanli_is.next_time({'every': 'gun', 'hour': 21, 'minute': 0}, after),
                         '2026-12-09T18:00:00+00:00')

    def test_mail_lines_and_rule_scope(self):
        body, fields = eposta_teslim.split('Merhaba\n**E-POSTA KONU:** Teklif\nE-POSTA KİME: Ali <ali@ornek.com>, '
                                           'x@y.org.\nSon')
        self.assertEqual(body, 'Merhaba\nSon')
        self.assertEqual(fields, {'konu': 'Teklif', 'kime': ['ali@ornek.com', 'x@y.org']})
        self.assertEqual(eposta_teslim.prompt_part(ORDER, 'finance', True), {'eposta_teslimi': eposta_teslim.RULE})
        self.assertEqual(eposta_teslim.prompt_part(ORDER, 'finance', False), {})
        self.assertEqual(eposta_teslim.prompt_part(ORDER, 'mail', False), {'eposta_teslimi': eposta_teslim.RULE})
        self.assertEqual(eposta_teslim.prompt_part('kısa yazı yaz', 'mail', True), {})


class D1bTest(Fixture):
    def setUp(self):
        super().setUp()
        self.failing = False
        self.answer = LETTER
        plan = {'odalar': [{'oda': 'finance', 'ajan': 'Makro Analist', 'neden': 'bülten', 'bekler': []}],
                'özet': 'Bülten'}
        config = patch.object(atolye, 'meczup_planner_config', lambda chosen='': {
            'models': ['gemini-3.1-pro-preview'], 'ask': lambda model, prompt: json.dumps(plan, ensure_ascii=False),
            'env': {'folder': None, 'gemini': True}})
        config.start()
        self.addCleanup(config.stop)
        key = patch.object(atolye, 'API_KEY', 'k')  # sohbetten başlayan iş de modelle çalışsın (cihazdaki gibi)
        key.start()
        self.addCleanup(key.stop)
        self.gmail = FakeGmail()
        for target, value in ((dis_servisler, 'http'), (dis_servisler, 'google_token')):
            p = patch.object(target, value, self.gmail if value == 'http' else (lambda *a, **k: 'tok'))
            p.start()
            self.addCleanup(p.stop)

    def issue(self):
        atolye.plan_wait_cycle()
        self.drive()

    def test_recurring_bulletin_asks_once_sends_on_approval_and_stops(self):
        reply = self.say(ORDER)
        self.assertTrue(reply['reply'].startswith('Tamam, başlıyorum.'))
        with atolye.database() as db:
            rows = zamanli_is.active(db)
        self.assertEqual(len(rows), 1)
        self.assertIn('Bunu her pazartesi 08:00 yeniden hazırlarım; sonucu buraya getiririm.', self.notices())
        self.issue()
        notes = self.notices()
        self.assertIn('altın ve kur sakin', notes[-2])
        self.assertNotIn('E-POSTA', notes[-2])
        self.assertTrue(notes[-2].endswith('E-posta hazır: “Haftalık finans bülteni”.'))
        self.assertEqual(notes[-1], '“Haftalık finans bülteni” kimlere gitsin? Adresleri yazman yeter.')
        with atolye.database() as db:
            row = meczup_ihtiyac.items(db)[0]
        self.assertEqual((row['need_kind'], row['apply_label'], row['needs_answer']),
                         (eposta_teslim.KIND, 'Adresleri kaydet', True))
        self.assertEqual(self.say('ali@ornek.com, Ayşe <ayse@ornek.org>')['reply'],
                         'Tamam, 2 alıcı (ali@ornek.com, ayse@ornek.org). Onaylarsan gönderirim.')
        self.assertEqual(self.gmail.calls, [])  # onaysız gönderim yok
        self.assertEqual(self.say('gönder')['reply'], '“Eşik”: E-postayı gönderdim: 2 alıcı (ali@ornek.com, ayse@ornek.org).')
        self.assertEqual([c[:2] for c in self.gmail.calls], [('POST', 'drafts'), ('POST', 'send')] * 2)
        with atolye.database() as db:
            drafts = db.execute('SELECT to_addr,state FROM gmail_drafts ORDER BY created').fetchall()
            self.assertEqual([tuple(d) for d in drafts], [('ali@ornek.com', 'gonderildi'),
                                                         ('ayse@ornek.org', 'gonderildi')])
            self.assertEqual(eposta_teslim.work_list(db, self.fx.work), ['ali@ornek.com', 'ayse@ornek.org'])
            # ikinci sayı: vakti geldi
            db.execute("UPDATE zamanli_isler SET next_run='2000-01-01T00:00:00+00:00'")
            self.assertEqual(zamanli_is.cycle(db), 1)
            self.assertEqual(zamanli_is.active(db)[0]['count'], 2)
        self.issue()
        notes = self.notices()
        self.assertTrue(notes[-1].endswith('E-posta hazır: “Haftalık finans bülteni” → 2 alıcı (ali@ornek.com, '
                                           'ayse@ornek.org). Onaylarsan gönderirim.'))  # yeniden sormadı
        self.assertEqual(self.say('teşekkürler')['reply'], "Rica ederim. “Eşik · her pazartesi sabah 8'de kısa finans bülteni…” işini kapattım.")
        self.assertEqual(len(self.gmail.calls), 4)  # teşekkür göndermez
        self.assertEqual(self.say('finans bültenini artık hazırlama')['reply'],
                         'Tamam, “Eşik için her pazartesi sabah 8\'de kısa finans bülteni hazırla, listeme gönder” '
                         'artık her pazartesi 08:00 kendiliğinden gelmeyecek.')
        with atolye.database() as db:
            self.assertEqual(zamanli_is.active(db), [])

    def test_failed_send_keeps_the_rest_for_next_approval(self):
        self.answer = LETTER + '\nE-POSTA KİME: ali@ornek.com, veli@ornek.com'
        self.launch(data={'goal': 'şu firmaya iş birliği teklifi yaz, mail at', 'rooms': ['mail']})
        self.assertTrue(self.notices()[-1].endswith('→ 2 alıcı (ali@ornek.com, veli@ornek.com). Onaylarsan '
                                                    'gönderirim.'))
        calls = []

        def flaky(method, url, token='', body=None, **_):
            calls.append(url)
            if len(calls) == 3:
                raise dis_servisler.ServiceError('Gmail geçici hata')
            return {'id': 'x'}
        with patch.object(dis_servisler, 'http', flaky):
            self.assertIn('E-posta gitmedi (1 alıcıya gitti; neden: Gmail geçici hata)', self.say('gönder')['reply'])
        with atolye.database() as db:
            run = db.execute('SELECT run FROM eposta_teslimleri').fetchone()[0]
            item = eposta_teslim.delivery(db, run, 1)
        self.assertEqual((item['state'], json.loads(item['note'])), ('hazir', ['ali@ornek.com']))
        line = eposta_teslim.send(atolye.database, atolye.DB.parent, run, 1)
        self.assertEqual(line, ' E-postayı gönderdim: 2 alıcı (ali@ornek.com, veli@ornek.com).')
        self.assertEqual(sum(1 for c in self.gmail.calls if c[1] == 'drafts'), 1)  # ali yeniden gitmedi

    def test_stop_needs_a_match_and_ordinary_jobs_do_not_repeat(self):
        with atolye.database() as db:
            self.assertIsNone(zamanli_is.reply(db, 'durdur'))  # zamanlı iş yok
            self.assertEqual(zamanli_is.capture(db, 'kısa bir yazı yaz', self.fx.work, 'meczup', 'r'), '')
            zamanli_is.capture(db, 'her gün sabah gündem özeti hazırla', self.fx.work, 'meczup', 'r1')
            zamanli_is.capture(db, 'her cuma müzik listesi hazırla', self.fx.work, 'meczup', 'r2')
            self.assertEqual(zamanli_is.capture(db, 'her gün sabah gündem özeti hazırla', '', 'meczup', 'r3'), '')
            self.assertIsNone(zamanli_is.reply(db, 'tamam kapat'))
            self.assertTrue(zamanli_is.reply(db, 'müzik listesini durdur').startswith('Tamam, “her cuma müzik'))
            self.assertEqual(len(zamanli_is.active(db)), 1)


if __name__ == '__main__':
    unittest.main()
