"""L21 (soru 3, Ö24): Araştırmacı'nın tek taraması.

Dört tarama (Meczup radarı, 10 odanın 1/3/5 saatlik taraması, gündem döngüsü, oda derin araştırması) teke indi.
Araştırmacı açık işlere ve genel gündeme bakar; Meczup her bulguyu bir kez süzer ve ilgili odayla gideceği yeri
seçer; oda bir kez derinleştirir; sonuç ara rapor olmadan gideceği yere iner. Ölçüt ve varsayılanlar sanata kodlu
değil."""
import json
import re
import sys
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'sunucu'))
import atolye
import sahte_model
import character_engine
import studio_automation
import test_workflow_operations as fixtures

ROOT = Path(__file__).resolve().parents[1] / 'sunucu'

GENEL = """<rss><channel>
<item><guid>g1</guid><title>Kuantum sonrası şifreleme için yeni standart tartışması büyüyor</title>
  <link>https://example.org/kuantum-sifre</link><description>RSA'nın geleceği uzmanlar arasında tartışılıyor.</description></item>
<item><guid>g2</guid><title>Ünlü oyuncu tatilde görüntülendi</title>
  <link>https://example.org/magazin</link><description>Magazin.</description></item>
<item><guid>g3</guid><title>Yeni açık kaynak ses modeli yerel cihazda çalışıyor</title>
  <link>https://example.org/ses-modeli</link><description>Tabletlerde çalışan ücretsiz konuşma modeli.</description></item>
<item><guid>g4</guid><title>Merkez bankası faizi sabit tuttu</title>
  <link>https://example.org/faiz</link><description>Piyasalar karara sakin tepki verdi.</description></item>
</channel></rss>""".encode()

EK = """<rss><channel><item><guid>e1</guid><title>Uzmanlar şifreleme göçünün takvimini anlattı</title>
  <link>https://example.org/ek-kaynak</link><description>Geçiş 2030'a kadar sürecek.</description></item></channel></rss>""".encode()


def filter_model(calls, notes=None, oneri='Şiir seslendirme tablette denensin.'):
    """Meczup'un tek kararı: kuantum → paylaşım (Redaktör), ses modeli → gelişim (Tasarı), faiz → iş (finans),
    magazin elenir. Oda derinleştirmesinde kısa bir bakış (finans öngörü satırıyla)."""
    def model(prompt):
        calls.append(prompt)
        if 'Bulgular:' in prompt:
            items = []
            for n, title in re.findall(r'^(\d+)\. Başlık: (.+?) \|', prompt, re.M):
                if 'Ünlü' in title:
                    items.append({'no': int(n), 'alaka': 1, 'keep': False, 'note': 'Magazin.'})
                elif 'Kuantum' in title:
                    items.append({'no': int(n), 'alaka': 8, 'keep': True, 'rooms': ['Redaktör'], 'hedef': ['paylasim'],
                                  'note': 'Meczup bu tartışmada söz alabilir.'})
                elif 'ses modeli' in title:
                    items.append({'no': int(n), 'alaka': 7, 'keep': True, 'rooms': ['Tasarı'], 'hedef': ['gelisim'],
                                  'note': 'Atölye seslendirmede kullanabilir.', 'oneri': oneri})
                else:
                    items.append({'no': int(n), 'alaka': 7, 'keep': True, 'rooms': ['finance'], 'hedef': ['is'],
                                  'note': 'Finans masasını ilgilendirir.'})
            return json.dumps({'items': items}, ensure_ascii=False)
        if 'kendi alanından bir kez derinleştir' in prompt:
            if 'Makro Analist' in prompt:
                return ('Faiz sabit kaldı; kısa vadede kur sakin.\n'
                        'ÖNGÖRÜ → varlık: usdtry · yön: yatay · ufuk: 7 gün · güven: düşük · gerekçe: karar beklenendi')
            return 'Geçiş yıllar sürecek; şimdiden konuşmak anlamlı.'
        if 'PLATFORM METİNLERİ' in prompt:
            return json.dumps({'social_copy': 'Şifrenin de bir ömrü var.', 'tasari_frame': 'Kısa düşünce.',
                               'kurgu_angle': 'Metin.'}, ensure_ascii=False)
        if '"option_a"' in prompt:
            return json.dumps({'title': 'Faiz kararı notu', 'commentary': 'Sabit faiz bütçe planını etkilemez.',
                               'option_a': 'Finans odasında kısa not', 'option_b': 'Arşivle'}, ensure_ascii=False)
        return ''
    return model


class L21Base(unittest.TestCase):
    def setUp(self):
        sahte_model.denetim_gecer(self)
        self.fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(self.fx.doCleanups)
        self.now = datetime(2026, 12, 16, 14, tzinfo=timezone.utc)  # kota penceresi dışında (TR 17:00)
        import finance_desk
        with atolye.database() as db:
            finance_desk.initialize(db)
            finance_desk.store_series(db, {'USDTRY': {'2026-12-15': 43.1, '2026-12-16': 43.2}})

    def fetch(self, fetched):
        def fetch(url):
            fetched.append(url)
            # Odanın derinleştirme araması bulgunun kendi sözcükleriyle yapılır.
            return EK if ('Kuantum' in url or 'kuantum' in url.lower()) else GENEL
        return fetch

    def radar(self, calls, fetched=None, **kw):
        return character_engine.tasari_radar_cycle(
            atolye.database, force=True, fetcher=self.fetch(fetched if fetched is not None else []),
            free_model_call=filter_model(calls), now=self.now, root=atolye.asset_root(), **kw)


class OneScan(L21Base):
    def test_one_decision_routes_deepens_and_delivers(self):
        calls, fetched = [], []
        res = self.radar(calls, fetched, max_signals=3)
        self.assertEqual((res['signals'], res['filtered'], res['routed']), (4, 1, 3))
        # Tek karar: bulgu başına bir süzgeç çağrısı yok, bir toplu okuma var.
        self.assertEqual(sum('Bulgular:' in c for c in calls), 1)
        # Kaynaklar: açık işlerden biri + genel gündem kaynakları; ek arama sorgusu boş.
        self.assertTrue(any('news.google.com/rss?hl=tr' in u or 'topic/' in u for u in fetched))
        with atolye.database() as db:
            titles = {r['title'] for r in db.execute('SELECT title FROM source_events')}
            self.assertNotIn('Ünlü oyuncu tatilde görüntülendi', titles)
            # Odanın ek kaynağı yalnız bağlam: kaydedilmez.
            self.assertNotIn('Uzmanlar şifreleme göçünün takvimini anlattı', titles)
            routes = {r['targets']: dict(r) for r in db.execute('SELECT * FROM research_routes')}
            self.assertEqual(set(routes), {'["paylasim"]', '["gelisim"]', '["is"]'})
            self.assertTrue(all(r['state'] == 'teslim' for r in routes.values()), routes)
            # Okundu (tek karar), gündem döngüsü yeniden okumaz.
            reads = db.execute('SELECT COUNT(*) FROM source_event_reads WHERE reviewed=1 AND keep=1').fetchone()[0]
            self.assertEqual(reads, 3)
            # Paylaşım: tek onay kartı, alaka yeniden sorulmadı, odanın bakışı uzman özü.
            post = db.execute("SELECT * FROM character_posts WHERE source_kind='gundem_otomatik'").fetchone()
            self.assertEqual(post['body'], 'Şifrenin de bir ömrü var.')
            trace = json.loads(post['pipeline_trace'])
            self.assertEqual(trace[0]['room'], 'Tasarı Odası')  # model Redaktör'ü seçti; şifreleme haberi şairin işi değildir (Tur 2, 10. madde)
            self.assertIn('Geçiş yıllar sürecek', trace[0]['note'])
            self.assertEqual(trace[1]['note'], 'Meczup bu tartışmada söz alabilir.')
            # Gelişim: kutuya haber değil, Atölye'de ne değişeceği girer (tek toplu okumada söylenir).
            self.assertEqual([r['text'] for r in db.execute("SELECT text FROM next_round_ideas WHERE source='Araştırmacı'")],
                             ['Şiir seslendirme tablette denensin.'])
            self.assertTrue(routes['["gelisim"]']['deep'])
            # İş (eser yok): bağımsız çalışma önerisi, odanın bakışıyla.
            pitch = db.execute('SELECT * FROM trend_project_pitches').fetchone()
            self.assertEqual(pitch['room'], 'finance')
            self.assertIn('Oda bakışı:', pitch['commentary'])
            # Finans: öngörü kayda geçti, not sade.
            fc = db.execute("SELECT * FROM finance_forecasts WHERE origin='research'").fetchone()
            self.assertIsNotNone(fc)
            route = routes['["is"]']
            self.assertNotIn('ÖNGÖRÜ →', route['deep'])
            self.assertIn('kayda geçti', route['deep'])
        self.assertFalse([c for c in calls if 'Ünlü oyuncu' in c and 'Bulgular:' not in c])
        self.assertFalse([c for c in calls if '"alaka"' in c and 'PLATFORM METİNLERİ' in c])

        # İkinci tur: hepsi biliniyor, modele hiçbir şey gitmez; gündem döngüsü teslim edileni yeniden yapmaz.
        calls.clear()
        res = self.radar(calls)
        self.assertEqual(res['signals'], 0)
        character_engine.agenda_research_cycle(atolye.database, free_model_call=filter_model(calls),
                                               now=self.now + timedelta(minutes=30), root=atolye.asset_root())
        self.assertEqual(calls, [])

    def test_beyond_the_turn_slots_findings_wait_and_deepen_next_turn(self):
        calls = []
        res = self.radar(calls, max_signals=1)
        self.assertEqual(res['routed'], 2)  # derinleşen bir bulgu + toplu okumada biten gelişim bulgusu (yer tutmaz)
        with atolye.database() as db:
            waiting = db.execute("SELECT COUNT(*) FROM research_routes WHERE state='bekliyor'").fetchone()[0]
        self.assertEqual(waiting, 1)
        self.now += timedelta(minutes=20)
        res = self.radar(calls, max_signals=1)
        self.assertEqual((res['signals'], res['routed']), (0, 1))
        with atolye.database() as db:
            waiting = db.execute("SELECT COUNT(*) FROM research_routes WHERE state='bekliyor'").fetchone()[0]
        self.assertEqual(waiting, 0)

    def test_quota_window_deepens_more(self):
        import kota_saati
        with patch.object(kota_saati, 'in_window', return_value=True):
            res = self.radar([], max_signals=1)
        self.assertEqual(res['routed'], 3)

    def test_unread_by_model_waits_without_saving(self):
        res = character_engine.tasari_radar_cycle(
            atolye.database, force=True, fetcher=self.fetch([]), free_model_call=lambda _p: 'kota doldu',
            now=self.now, root=atolye.asset_root())
        self.assertEqual((res['routed'], res['filtered']), (0, 0))
        with atolye.database() as db:
            self.assertFalse(db.execute('SELECT 1 FROM source_events').fetchone())
            self.assertFalse(db.execute('SELECT 1 FROM research_routes').fetchone())

    def test_delivery_waits_when_the_model_is_silent_then_retries(self):
        calls = []
        model = filter_model(calls)
        silent = {'on': True}

        def flaky(prompt):
            if silent['on'] and 'PLATFORM METİNLERİ' in prompt:
                return ''
            return model(prompt)
        character_engine.tasari_radar_cycle(atolye.database, force=True, fetcher=self.fetch([]), free_model_call=flaky,
                                            now=self.now, root=atolye.asset_root(), max_signals=3)
        with atolye.database() as db:
            row = db.execute("SELECT state FROM research_routes WHERE targets='[\"paylasim\"]'").fetchone()
            self.assertEqual(row['state'], 'derinlesti')
            self.assertFalse(db.execute("SELECT 1 FROM character_posts WHERE source_kind='gundem_otomatik'").fetchone())
        silent['on'] = False
        # 10 dakikadan önce yeniden denenmez.
        character_engine.agenda_research_cycle(atolye.database, free_model_call=flaky,
                                               now=self.now + timedelta(minutes=5), root=atolye.asset_root())
        with atolye.database() as db:
            self.assertFalse(db.execute("SELECT 1 FROM character_posts WHERE source_kind='gundem_otomatik'").fetchone())
        character_engine.agenda_research_cycle(atolye.database, free_model_call=flaky,
                                               now=self.now + timedelta(minutes=11), root=atolye.asset_root())
        with atolye.database() as db:
            self.assertTrue(db.execute("SELECT 1 FROM character_posts WHERE source_kind='gundem_otomatik'").fetchone())
            row = db.execute("SELECT state FROM research_routes WHERE targets='[\"paylasim\"]'").fetchone()
            self.assertEqual(row['state'], 'teslim')

    def test_open_work_is_one_of_the_sources_and_rotates(self):
        fetched = []
        self.fx.api('/api/eser', {'title': 'Taş köprüler', 'kind': 'Diğer', 'rooms': ['Redaktör']})  # "Eşik" kitap metni taşır, dışarıda aranmaz
        self.radar([], fetched)
        with atolye.database() as db:
            topics = character_engine.open_topics(db)
            self.assertTrue(topics)
            first = db.execute('SELECT topic FROM research_topic_cursor').fetchall()
        self.assertEqual(len(first), 1)
        self.assertTrue(any('search?q=' in u for u in fetched))

    def test_finding_for_an_open_work_teaches_that_work(self):
        calls = []
        work = self.fx.api('/api/eser', {'title': 'Şifre Denemesi', 'kind': 'Kitap', 'rooms': ['Redaktör']})['id']
        base = filter_model(calls)

        def model(prompt):
            if 'Bulgular:' in prompt:
                answer = json.loads(base(prompt))
                for item in answer['items']:
                    if item.get('rooms') == ['Redaktör']:
                        item['eser'] = 'Şifre Denemesi'
                        item['hedef'] = ['paylasim']
                return json.dumps(answer, ensure_ascii=False)
            return base(prompt)
        character_engine.tasari_radar_cycle(atolye.database, force=True, fetcher=self.fetch([]), free_model_call=model,
                                            now=self.now, root=atolye.asset_root(), max_signals=3)
        with atolye.database() as db:
            route = db.execute("SELECT * FROM research_routes WHERE work=?", (work,)).fetchone()
            self.assertEqual(json.loads(route['targets']), ['is', 'paylasim'])
            lesson = db.execute("SELECT note FROM work_lessons WHERE work=? AND kind='research_insight'", (work,)).fetchone()
            self.assertIn('Geçiş yıllar sürecek', lesson['note'])
            post = db.execute("SELECT work FROM character_posts WHERE source_kind='gundem_otomatik'").fetchone()
            self.assertEqual(post['work'], work)


class NoMoreFourScans(L21Base):
    def test_worker_runs_only_the_one_scan(self):
        src = (ROOT / 'atolye.py').read_text(encoding='utf-8')
        body = src[src.index('def research_worker('):src.index('KENDILIGINDEN_DENENDI')]
        self.assertIn('tasari_radar_cycle', body)
        self.assertNotIn('scan_room_open_research', body)
        self.assertNotIn('scan_agenda_feeds', body)

    def test_manual_room_scan_goes_through_the_same_filter(self):
        calls = []
        res = character_engine.scan_room_open_research(atolye.database, room='finance', force=True,
                                                       fetcher=lambda _u: GENEL, free_model_call=filter_model(calls),
                                                       now=self.now)
        self.assertEqual(res['events'], 3)
        with atolye.database() as db:
            titles = {r['title'] for r in db.execute('SELECT title FROM source_events')}
            self.assertNotIn('Ünlü oyuncu tatilde görüntülendi', titles)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM research_routes WHERE state='bekliyor'").fetchone()[0], 3)

    def test_room_setting_request_gets_an_honest_answer(self):
        reply = character_engine.handle_research_chat_command(atolye.database, 'Müzik odası 1 saatte bir tarasın')
        self.assertIn('sürekli taramıyor', reply)
        reply = character_engine.handle_research_chat_command(atolye.database, 'Finans odasının taramasını kapat')
        self.assertIn('sürekli taramıyor', reply)
        with atolye.database() as db:
            self.assertTrue(next(r for r in character_engine.list_room_research(db) if r['room'] == 'finance')['enabled'])

    def test_topic_research_answers_with_the_rooms_view(self):
        calls = []
        reply = character_engine.handle_research_chat_command(
            atolye.database, 'Finans odası şimdi araştırsın: faiz kararı', fetcher=lambda _u: EK,
            free_model_call=filter_model(calls))
        self.assertIn('Finans:', reply)
        self.assertIn('kayda geçti', reply)
        self.assertNotIn('uzmanlık dersi', reply)


class NotArtCoded(L21Base):
    def test_rule_and_defaults_are_general(self):
        for text in (character_engine.RELEVANCE_RULE, character_engine.DEFAULT_TASARI_RADAR_QUERIES,
                     ' '.join(q for *_x, q, _h in character_engine.ROOM_RESEARCH_PROFILES)):
            low = text.lower()
            for word in ('sanat', 'tasavvuf', 'şiir', 'festival'):
                self.assertNotIn(word, low, text)
        with atolye.database() as db:
            feeds = {r['id']: r for r in db.execute('SELECT * FROM character_agenda_feeds')}
        self.assertIn('gundem-turkiye', feeds)
        self.assertFalse([f for f in feeds if f.startswith('agenda-')])

    def test_old_defaults_migrate_but_owner_edits_stay(self):
        with atolye.database() as db:
            db.execute("INSERT INTO character_agenda_feeds VALUES('agenda-muzik','Rolling Stone Müzik',"
                       "'https://www.rollingstone.com/music/feed/','muzik',1,'','','',?)", (atolye.studio.stamp(),))
            db.execute("INSERT INTO character_agenda_feeds VALUES('agenda-sanat','Benim akışım',"
                       "'https://example.org/benim.xml','muzik',1,'','','',?)", (atolye.studio.stamp(),))
            db.execute("UPDATE character_room_research SET queries=? WHERE room='finance'",
                       (character_engine.OLD_ROOM_RESEARCH_QUERIES['finance'],))
            db.execute("UPDATE character_room_research SET queries='benim konularım' WHERE room='ledger'")
            db.execute('UPDATE tasari_radar_state SET queries=?', (character_engine.OLD_TASARI_RADAR_QUERIES,))
            character_engine.initialize(db)
            ids = {r['id'] for r in db.execute('SELECT id FROM character_agenda_feeds')}
            self.assertNotIn('agenda-muzik', ids)
            self.assertIn('agenda-sanat', ids)  # adresi sahibin: kalır
            rooms = {r['room']: r['queries'] for r in db.execute('SELECT room, queries FROM character_room_research')}
            self.assertEqual(rooms['finance'], 'ekonomi piyasa merkez bankası')
            self.assertEqual(rooms['ledger'], 'benim konularım')
            self.assertEqual(character_engine.get_radar_settings(db)['queries'], '')

    def test_screen_has_no_per_room_scan_controls(self):
        js = (ROOT / 'web' / 'automation-studio.js').read_text(encoding='utf-8')
        self.assertNotIn('tarama periyodu', js)
        self.assertNotIn('periyodik taraması', js)
        self.assertIn('Odalar sürekli taramaz', js)


if __name__ == '__main__':
    unittest.main()
