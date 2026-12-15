"""GEL-026-D1 (c, d) · Kanıtlı iş birliği teklifi + hesap kimliği / X özgünlük kalkanı (0 token).

* Teklif işinde tarayan odaya KANIT kuralı (kendi kitlemizin şikâyet/istek yorumları salt veri), yazan odaya teklif
  kuralı; KANIT satırları sahibe giden sonuçta kalır; teklif e-postayla gidecekse e-posta teslimi devreye girer.
  Hiç KANIT yoksa Meczup'un okumasına yerel ipucu.
* D1-2 temeli: sahip hesabın kimliğini doğal dille söyler (gizli kayıt satırı ``hesap``), geri alınabilir;
  Sosyal Medya istemine bağlı hesaplar + kimlik + hesap kuralı girer; X metnindeki bot izi okumaya ipucu olur.
"""
import unittest

import atelier_hierarchy
import atolye
import community_sync
import hesap_kimligi
import sohbet_eylem
import social_accounts
import teklif
from test_m26_is_sonuc import Fixture

GOAL = 'kitapçıların şikâyetlerine bak, bir yayınevine iş birliği teklifi yaz, mail at'
OFFER = '\n'.join([
    'KANIT: Kitapçılar şiir kitabının raflarda kaybolduğunu söylüyor | kaynak: yorum | sıklık: çok',
    'KANIT: Okur imzalı baskı istiyor | kaynak: https://ornek.org/forum | sıklık: tek',
    'Sayın Yayınevi, şiir kitaplarını rafta görünür kılacak bir okuma gecesi öneriyoruz.',
    'E-POSTA KONU: Okuma gecesi iş birliği',
    'E-POSTA KİME: editor@yayinevi.com',
])


def _account(db, ident, platform, handle, room='', primary=0):
    social_accounts.initialize(db)
    now = atolye.studio.stamp()
    db.execute('INSERT INTO social_accounts(id,provider,platform,mode,account_id,label,handle,room,is_primary,'
               'created,updated) VALUES(?,?,?,?,?,?,?,?,?,?,?)',
               (ident, platform.lower(), platform, 'test', ident, handle, handle, room, primary, now, now))


class OfferTest(Fixture):
    def setUp(self):
        super().setUp()
        self.failing = False
        self.answer = OFFER

    def test_rules_audience_and_evidence_stays_in_result(self):
        self.assertTrue(teklif.is_offer(GOAL))
        self.assertFalse(teklif.is_offer('kısa bir yazı yaz'))
        with atolye.database() as db:
            community_sync.initialize(db)
            now = atolye.studio.stamp()
            for n, body in enumerate(('Keşke imzalı baskı olsa, çok isterdim', 'harika olmuş', 'ok')):
                db.execute('INSERT INTO live_comments(id,platform,account_id,remote_comment_id,body,created,updated) '
                           'VALUES(?,?,?,?,?,?,?)', (f'c{n}', 'youtube', 'a', f'r{n}', body, now, now))
            scan = teklif.prompt_part(db, GOAL, 'analysis')
            self.assertEqual(scan['teklif_kaniti'], teklif.EVIDENCE_RULE)
            self.assertEqual(scan['kitle_yorumlari'], [{'platform': 'youtube',
                                                        'yorum': 'Keşke imzalı baskı olsa, çok isterdim'}])
            self.assertEqual(teklif.prompt_part(db, GOAL, 'mail'), {'teklif_kurali': teklif.OFFER_RULE})
            self.assertEqual(teklif.prompt_part(db, 'kısa yazı yaz', 'mail'), {})
        self.launch(data={'goal': GOAL, 'rooms': ['analysis', 'mail']})
        result = self.notices()[-1]
        self.assertIn('KANIT: Kitapçılar şiir kitabının raflarda', result)  # dayanak sahibin önünde
        self.assertNotIn('E-POSTA', result)
        self.assertTrue(result.endswith('E-posta hazır: “Okuma gecesi iş birliği” → 1 alıcı (editor@yayinevi.com). '
                                        'Onaylarsan gönderirim.'))
        self.assertEqual(teklif.traces(GOAL, [{'oda': 'mail', 'teslim': 'Teklif metni'}]),
                         ['Teklif: KANIT satırı yok (iddialar dayanaksız olabilir)',
                          'Teklif: şikâyet/sektör taramasını yapan oda yok'])
        self.assertEqual(teklif.traces(GOAL, [{'oda': 'analysis', 'teslim': OFFER}]), [])


class AccountTest(Fixture):
    def test_identity_from_chat_tag_prompt_and_undo(self):
        with atolye.database() as db:
            _account(db, 'acc-x1', 'X', 'meczupspor', room='analysis')
            _account(db, 'acc-x2', 'X', 'meczupsanat', primary=1)
            _account(db, 'acc-ig', 'Instagram', 'meczup.sanat', primary=1)
            self.assertEqual(hesap_kimligi.from_chat(db, 'x: kısa konuşsun')[0], 'Hangi hesap: @meczupsanat, @meczupspor?')
            self.assertEqual(hesap_kimligi.from_chat(db, 'tiktok: kısa')[0], 'Bu adla bağlı bir hesap bulamadım.')
        text, done = sohbet_eylem.from_reply(atolye.database, 'Tamam.\n⟦kaydet|hesap||@meczupspor: kısa, esprili, '
                                             'yalnız spor⟧', conversation='meczup')
        self.assertEqual(text, 'Tamam.\n\n@meczupspor (X) artık şöyle konuşacak: kısa, esprili, yalnız spor')
        with atolye.database() as db:
            part = hesap_kimligi.prompt_part(db, 'social')
            self.assertEqual(part['hesap_kurali'], hesap_kimligi.RULE)
            spor = next(a for a in part['hesaplar'] if a['hesap'] == '@meczupspor')
            self.assertEqual((spor['oda'], spor['kimlik']), ('Analiz Masası', 'kısa, esprili, yalnız spor'))
            self.assertEqual(hesap_kimligi.prompt_part(db, 'Kurgu'), {})
            stage = {'room': 'social', 'agent': 'Sosyal Medya Koordinatörü', 'title': 'Sosyal', 'focus': 'paylaşım'}
            prompt = atelier_hierarchy._specialist_prompt(db, self.fx.work, stage, 'paylaşım metni yaz', 0, 1,
                                                          root=atolye.asset_root())
            self.assertIn('kısa, esprili, yalnız spor', prompt)
            sohbet_eylem._undo(db, done[0]['undo'])
            self.assertEqual([a['kimlik'] for a in hesap_kimligi.accounts(db) if a['id'] == 'acc-x1'], [None])

    def test_x_originality_shield_traces(self):
        delivery = ('YouTube:\nBölüm açıklaması 🚀🚀🚀🚀 burada kalabilir\n'
                    'X:\nİşte size yeni bölüm — biliyor muydunuz? — kaçırmayın — #şiir #müzik #meczup\n'
                    'Instagram:\nsakin bir metin')
        self.assertEqual(len(hesap_kimligi.x_parts(delivery)), 1)
        self.assertEqual(hesap_kimligi.traces([{'oda': 'social', 'teslim': delivery}]),
                         ['X özgünlük: bot izi — işte size, biliyor muydunuz, kaçırmayın, uzun tire yığını, '
                          'etiket yığını'])
        self.assertEqual(hesap_kimligi.traces([{'oda': 'social', 'teslim': 'X:\nBugün plak döndü, sesi eskidi.'}]), [])
        self.assertEqual(hesap_kimligi.traces([{'oda': 'Redaktör', 'teslim': delivery}]), [])


if __name__ == '__main__':
    unittest.main()
