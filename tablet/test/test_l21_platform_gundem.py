"""L21 (soru 5), ADR-041: platform ajanları kendi platformlarının gündemini getirir ve o konu önce orada konuşulur; nerede
konuşulacağını Meczup seçer (gündem bilgidir, yasak değil); bu tür orada tutmadıysa o platform sorulmaz."""
import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

import atolye
import sahte_model
import baglantilar
import character_engine
import platform_gundem
import social_accounts
import yayin_plani

NOW = datetime(2026, 12, 16, 14, tzinfo=timezone.utc)


def http(calls, x_forbidden=False):
    def call(url, token):
        calls.append(url)
        if 'youtube/v3/videos' in url:
            return {'items': [{'id': 'v1', 'snippet': {'title': 'Kuantum bilgisayarlar şifreleri kırabilir mi?'}},
                              {'id': 'v2', 'snippet': {'title': 'Derbi maçın özeti'}}]}
        if 'trends/by/woeid' in url:
            if x_forbidden:
                raise RuntimeError('HTTP Error 403: Forbidden')
            return {'data': [{'trend_name': '#Futbol'}, {'trend_name': 'Deprem'}]}
        raise AssertionError(url)
    return call


class PlatformAgenda(unittest.TestCase):
    def setUp(self):
        sahte_model.denetim_gecer(self)
        self.data = Path(self.enterContext(tempfile.TemporaryDirectory())) / 'Meczup'
        self.data.mkdir()
        self.enterContext(patch.object(atolye, 'DB', self.data / 'atolye.sqlite3'))
        atolye.initialize()
        with atolye.database() as db:
            for provider, acc in (('youtube', 'UC1'), ('x', '1'), ('instagram', '9')):
                social_accounts.save_account(db, self.data, provider=provider, account_id=acc, label='@meczup',
                                             access_token='t', remember=True)

    def test_each_agent_reads_what_its_platform_allows(self):
        calls = []
        out = platform_gundem.cycle(atolye.database, self.data, http_call=http(calls), now=NOW)
        self.assertEqual(out['YouTube'], 2)
        self.assertEqual(out['X'], 2)
        self.assertIn('izni vermiyor', out['Instagram'])
        self.assertNotIn('TikTok', out)  # bağlı değil
        # 3 saat dolmadan yeniden okunmaz.
        calls.clear()
        platform_gundem.cycle(atolye.database, self.data, http_call=http(calls), now=NOW + timedelta(hours=1))
        self.assertEqual(calls, [])
        with atolye.database() as db:
            rows = {r['key']: r for r in baglantilar.status(db, self.data)['items']}
        self.assertIn('Gündem: gündem okunuyor (2 başlık)', rows['google']['line'])
        self.assertIn('Gündem: gündem okunuyor', rows['x']['line'])
        self.assertIn('genel gündemle yetiniliyor', rows['instagram']['line'])

    def test_paid_api_level_missing_is_said_plainly(self):
        out = platform_gundem.cycle(atolye.database, self.data, http_call=http([], x_forbidden=True), now=NOW)
        self.assertIn('genel gündemle yetiniliyor', out['X'])
        with atolye.database() as db:
            self.assertEqual(platform_gundem.basliklar(db, 'X', NOW), [])
            self.assertIn('X', platform_gundem.choose(db)[0])  # veri yok = atlama yok

    def test_agenda_is_information_not_a_ban(self):
        """59-f: konu orada konuşulmuyor diye platform elenmez; Meczup gündemi görür, yerini kendisi seçer."""
        platform_gundem.cycle(atolye.database, self.data, http_call=http([]), now=NOW)
        with atolye.database() as db:
            self.assertEqual(platform_gundem.basliklar(db, 'X', NOW), ['#Futbol', 'Deprem'])
            self.assertEqual(platform_gundem.choose(db), (['YouTube', 'Instagram', 'X'], []))  # TikTok bağlı değil (K4)
            self.assertEqual(platform_gundem.choose(db, 'X')[0][0], 'X')  # geldiği yer başta

    def test_platform_agenda_reaches_the_one_scan_once(self):
        platform_gundem.cycle(atolye.database, self.data, http_call=http([]), now=NOW)
        first = platform_gundem.items_for_radar(atolye.database, NOW)
        self.assertEqual(len(first), 4)
        self.assertTrue(all(i['platform'] in ('YouTube', 'X') for i in first))
        self.assertTrue(all('gündemde' in i['body'] for i in first))
        self.assertEqual(platform_gundem.items_for_radar(atolye.database, NOW), [])
        prompts = []

        def model(prompt):
            prompts.append(prompt)
            return json.dumps({'items': []})
        platform_gundem.cycle(atolye.database, self.data, http_call=http([]), now=NOW + timedelta(hours=4))
        with atolye.database() as db:
            db.execute('UPDATE platform_agenda SET given=0')
            db.execute('UPDATE character_agenda_feeds SET enabled=0')
        character_engine.tasari_radar_cycle(atolye.database, force=True, fetcher=lambda _u: b'<rss/>',
                                            free_model_call=model, now=NOW, root=atolye.asset_root())
        self.assertIn('Platform gündemi: YouTube', prompts[0])

    def test_agenda_post_goes_to_every_fitting_platform_in_its_own_shape(self):
        platform_gundem.cycle(atolye.database, self.data, http_call=http([]), now=NOW)
        texts = {'YouTube': 'Bu videoda anahtarların neden eskidiği var.', 'Instagram': 'Şifrenin de bir ömrü var. ' * 100, 'TikTok': 'Kilidin de yaşı olur.'}
        with atolye.database() as db:
            db.execute("INSERT INTO source_events(id,feed,event_key,revision,published,seen,updated,title,url,body,kind,"
                       "work,room,opportunity,source_hash,publisher) VALUES('e1','radar:Tasarı','k',1,'',?,?,"
                       "'Kuantum şifreleme tartışması','https://example.org/k','Uzmanlar tartışıyor.','',"
                       "'','Redaktör',NULL,'h','')", (NOW.isoformat(), NOW.isoformat()))
            db.execute("INSERT INTO research_routes(event,rooms,targets,work,platform,score,note,deep,state,tried,"
                       "created,updated) VALUES('e1','[\"Redaktör\"]','[\"paylasim\"]','','',8,'Söz alınabilir.',"
                       "'Yazı Atölyesi: Geçiş uzun sürecek.','derinlesti','',?,?)", (NOW.isoformat(), NOW.isoformat()))
            social_accounts.save_account(db, self.data, provider='tiktok', account_id='7', label='@meczup', access_token='t', remember=True)  # K4: kart yalnız bağlı yere
            ev = {'event_key': 'ev:e1', 'title': 'Kuantum şifreleme tartışması', 'body': 'Uzmanlar tartışıyor.',
                  'url': 'https://example.org/k', 'published': ''}
            out = character_engine._deliver_route(
                db, ev, character_engine._route_row(db, 'e1'), posts_left=2, pitches_left=0, platform='X',
                free_model_call=lambda p: json.dumps({'metinler': {**texts, 'X': {'uymuyor': 'sözüm uzun'}}}, ensure_ascii=False), now=NOW)
            posts = {p['platform']: p for p in out['posts']}
            self.assertEqual(set(posts), {'YouTube', 'Instagram', 'TikTok'})
            trace = posts['YouTube']['pipeline_trace']
            self.assertIn('Atlananlar: X (sözüm uzun)', trace[-1]['note'])
            self.assertLessEqual(len(posts['Instagram']['body']), yayin_plani.LIMITS['Instagram'])
            self.assertEqual(posts['TikTok']['body'], texts['TikTok'])  # B7: her biri kendi metniyle
            self.assertEqual(db.execute("SELECT state FROM research_routes WHERE event='e1'").fetchone()[0], 'teslim')

    def test_x_body_fits_and_publication_records_the_kind(self):
        with atolye.database() as db:
            self.assertLessEqual(len(yayin_plani.body_for('X', 't', 'Uzun bir cümle. ' * 40)), 280)
            pub = character_engine._schedule_publication(db, 'X', '1', 'Başlık', 'Metin', kind='gundem')
            row = db.execute('SELECT kind, platform FROM share_platform_choices WHERE publication=?', (pub,)).fetchone()
        self.assertEqual((row['kind'], row['platform']), ('gundem', 'X'))


if __name__ == '__main__':
    unittest.main()
