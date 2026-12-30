"""L11 (K8, Ö19, Ö20, Ö21, Ö23): kaynak süzgecinde tek karar.

Radarın elediği haber kaydedilmez; oda taraması, derin araştırma ve gündem döngüsü onu yeniden kaydetmez,
yeniden modele götürmez. Bugün'deki kaynak sayısı elenenleri de sayar. Kaynak kartı tekrarsız, yayıncı adıyla,
Türkçe tarihle; Bugün'de ham oda anahtarı görünmez. Fırsat yakalama Meczup'un kararına bağlı, RSS tarihi okunur."""
import json
import re
import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'sunucu'))
import atolye
import character_engine
import studio_automation
import test_workflow_operations as fixtures

GN = 'https://news.google.com/rss/articles/'
FEED = f"""<rss><channel>
<item><guid>a1</guid><title>Selena Gomez and Benny Blanco Spotted Kissing at LA Dinner - People</title>
  <link>{GN}selena</link><source url="https://people.com">People</source>
  <description>&lt;a href="x"&gt;Selena Gomez and Benny Blanco Spotted Kissing at LA Dinner&lt;/a&gt;&amp;nbsp;&amp;nbsp;&lt;font&gt;People&lt;/font&gt;</description>
  <pubDate>Mon, 14 Dec 2026 18:00:00 GMT</pubDate></item>
<item><guid>a2</guid><title>Ünlü şarkıcı ile oyuncu sevgili mi? - Magazin Haber</title>
  <link>{GN}sevgili</link><description>Ünlü şarkıcı ile oyuncu sevgili mi? Magazin Haber</description>
  <pubDate>Mon, 14 Dec 2026 17:00:00 GMT</pubDate></item>
<item><guid>a3</guid><title>Fed holds rates steady - Reuters</title>
  <link>{GN}fed</link><description>Fed holds rates steady Reuters</description>
  <pubDate>Mon, 14 Dec 2026 16:00:00 GMT</pubDate></item>
<item><guid>a4</guid><title>Bağımsız müzisyenler için 2027 üretim fonu başvuruları açıldı - Kültür Sanat</title>
  <link>{GN}fon</link><description>Fon başvuruları 31 Ocak'a kadar sürecek. Kültür Sanat</description>
  <pubDate>Mon, 14 Dec 2026 15:00:00 GMT</pubDate></item>
</channel></rss>""".encode()

JUNK = ('Selena', 'sevgili', 'Fed holds')


def radar_model(calls):
    def model(prompt):
        calls.append(prompt)
        found = re.findall(r'^(\d+)\. Başlık: (.+?) \|', prompt, re.M)
        return json.dumps({'items': [
            {'no': int(n), 'alaka': 8 if 'fonu' in title else 2, 'keep': True, 'rooms': ['Müzisyen'],
             'note': 'Üretim fonu.' if 'fonu' in title else 'Magazin/alakasız.'} for n, title in found]})
    return model


class L11Base(unittest.TestCase):
    def setUp(self):
        self.fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(self.fx.doCleanups)
        self.now = datetime(2026, 12, 15, 9, tzinfo=timezone.utc)

    def radar(self, calls, model=None, fetched=None):
        def fetch(url):
            if fetched is not None:
                fetched.append(url)
            return FEED
        return character_engine.tasari_radar_cycle(
            atolye.database, force=True, fetcher=fetch, free_model_call=model or radar_model(calls),
            now=self.now, root=atolye.asset_root())

    def titles(self):
        with atolye.database() as db:
            return [r[0] for r in db.execute('SELECT title FROM source_events')]


class RadarSingleDecision(L11Base):
    def test_filtered_news_is_never_saved_reread_or_counted_wrong(self):
        calls = []
        res = self.radar(calls)
        self.assertEqual((res['signals'], res['filtered'], res['routed']), (4, 3, 1))
        titles = self.titles()
        # (a) yalnız süzgeçten geçen haber kayıtlı; (b) derin araştırma aynı beslemeyi yeniden çekse de
        # elenenler kaydedilmedi; aynı fon haberi ikinci kez (oda adına) kaydedilmedi.
        self.assertEqual(titles, ['Bağımsız müzisyenler için 2027 üretim fonu başvuruları açıldı'])
        # (c) gündem döngüsü elenmiş haber için modele gitmedi.
        self.assertFalse([c for c in calls if 'Bulgular:' not in c and any(j in c for j in JUNK)])
        # (e) Bugün: 4 kaynak geldi, Meczup 3'ünü radarda eledi (okundu), fon gündem döngüsünde okundu.
        with atolye.database() as db:
            counts = studio_automation.source_counts(db, self.now.isoformat())
        self.assertEqual((counts['new'], counts['read']), (4, 4))

        # Oda taraması aynı haberleri getirse de elenmiş ve kayıtlı olan yeniden kaydedilmez.
        scan = character_engine.scan_room_open_research(atolye.database, rooms=['finance', 'Müzisyen'], force=True,
                                                        fetcher=lambda _u: FEED, now=self.now)
        self.assertEqual(scan['events'], 0)
        self.assertEqual(len(self.titles()), 1)

        # İkinci radar turu: hepsi biliniyor, modele hiçbir şey gitmez.
        calls.clear()
        res = self.radar(calls)
        self.assertEqual((res['signals'], res['filtered']), (0, 0))
        self.assertFalse([c for c in calls if 'Bulgular:' in c])

    def test_unread_news_waits_for_the_next_turn_instead_of_being_saved_blind(self):
        res = self.radar([], model=lambda _p: 'kota doldu')
        self.assertEqual((res['routed'], res['filtered']), (0, 0))
        self.assertEqual(self.titles(), [])
        with atolye.database() as db:
            self.assertFalse(db.execute('SELECT 1 FROM source_rejections').fetchone())
        calls = []
        res = self.radar(calls)
        self.assertEqual((res['signals'], res['filtered'], res['routed']), (0, 3, 1))  # sırada bekliyordu, yeniden taze sayılmaz

    def test_room_log_names_the_saved_news_not_a_filtered_one(self):
        self.radar([])
        other = FEED.replace(b'fon', b'hibe').replace(b'2027 \xc3\xbcretim', b'yeni \xc3\xbcretim')
        character_engine.scan_room_open_research(atolye.database, room='finance', force=True,
                                                 fetcher=lambda _u: other, now=self.now)
        with atolye.database() as db:
            logged = [r[0] for r in db.execute(
                "SELECT headline FROM character_radar_log WHERE source_kind='room_periodic'")]
        self.assertTrue(logged)
        self.assertFalse([h for h in logged if any(j in h for j in JUNK)])


class SourceCards(L11Base):
    def test_feed_date_publisher_and_body_are_clean(self):
        items = studio_automation.parse_feed(FEED)
        self.assertEqual(items[0]['title'], 'Selena Gomez and Benny Blanco Spotted Kissing at LA Dinner')
        self.assertEqual((items[0]['publisher'], items[0]['body'], items[0]['published']),
                         ('People', '', '2026-12-14'))
        self.assertEqual(items[3]['body'], "Fon başvuruları 31 Ocak'a kadar sürecek.")
        self.assertEqual(studio_automation.date_label('Mon, 14 Dec 2026 18:00:00 GMT'), '14 Aralık 2026')

    def test_same_news_is_one_card_with_rooms_and_publisher(self):
        item = {'key': 'k1', 'title': 'Akustik gece konseri duyuruldu - Kültür Sanat', 'url': 'https://example.org/k',
                'body': 'Konser ayrıntısı.', 'published': 'Mon, 14 Dec 2026 10:00:00 GMT'}
        with atolye.database() as db:
            studio_automation.ingest(db, {'id': 'room:Müzisyen', 'kind': 'Oda Araştırması'}, [item], room='Müzisyen')
            # Eski kurulumda aynı haber başka odaya da yazılmış olabilir: kart yine tek.
            db.execute("INSERT INTO source_events(id,feed,event_key,revision,published,seen,updated,title,url,body,kind,"
                       "work,room,opportunity,source_hash) SELECT 'eski',  'room:finance', event_key, 1, published, seen,"
                       " updated, title, url, body, kind, work, 'finance', NULL, source_hash FROM source_events")
            cards = studio_automation.listing(db, self.now.isoformat())['events']
        self.assertEqual(len(cards), 1)
        card = cards[0]
        self.assertEqual((card['title'], card['publisher'], card['published_label']),
                         ('Akustik gece konseri duyuruldu', 'Kültür Sanat', '14 Aralık 2026'))
        self.assertEqual(len(card['rooms']), 2)
        self.assertNotIn('finance', card['rooms'])

    def test_web_card_has_no_revision_or_duplicate_link_title(self):
        js = (Path(__file__).resolve().parents[1] / 'sunucu' / 'web' / 'project-center.js').read_text(encoding='utf-8')
        card = js[js.index('const renderEventCard'):js.index('const own=')]
        self.assertNotIn('revizyon', card)
        self.assertNotIn('Kanıt kaynağı', card)
        self.assertIn('data.events.filter(e=>e.own)', js)  # yalnız sahibin eklediği kaynak kart olur


class TodayRoomLabel(L11Base):
    def test_research_pitch_row_shows_room_name(self):
        with atolye.database() as db:
            db.execute(
                'INSERT INTO trend_project_pitches VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',
                ('p1', '', 'Müzisyen', 'Müzisyen', 'agenda:x', 'Fon için etüt', 'genel_gundem', '[]', '', '', '[]', '[]',
                 0, 'A', 'B', 'A', 'pending', '', '', self.now.isoformat(), ''))
        items = [i for i in self.fx.api('/api/bugun')['items'] if i['kind'] == 'research_pitch']
        self.assertEqual(items[0]['detail'], 'Müzik Atölyesi (Müzisyen)')


if __name__ == '__main__':
    unittest.main()
