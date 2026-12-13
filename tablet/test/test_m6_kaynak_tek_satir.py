"""M6 (sahip, 5 Aralık 2026): "Kaynak olayı" kartları tek satıra.

Kodda görülen: `studio_automation.ingest` her kaynak için bir "Kaynak olayı" bildirimi yazıyordu; Rutinler'de her biri
"Özel önizleme gizli; ilgili eserden incele." + Okundu / Bir saat ertele kartı oluyordu, en yenisi de masada "Yaklaşan
fırsat veya takvim uyarısı" diye öne çıkıyordu. Kaynağı okuyan da yoktu: `agenda_research_cycle` Meczup süzgecinin
elediği kaynağı her turda (dakikada bir) yeniden modele gönderiyordu (kaynak başına tur başına 2 çağrı).

Şimdi: kaynak başına bildirim yok; Bugün'de ve Rutinler'de tek satır ("Bu hafta N yeni kaynak · Meczup R'sini okudu,
K'si işine yarar"); Meczup her kaynağı bir kez okur, modele ulaşılamadıysa en erken 10 dakika sonra yeniden dener (hiç model
çağrılamadıysa deneme sayılmaz).
"Bu kaynağı şimdi tara" kalktı; kaynak kartında rutin açık/kapalı durumu yazar.
"""
import json
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

import atolye
import atelier_hierarchy
import character_engine
import desk_overview
import studio_automation as auto
from test_m5_modelsiz_cop import M5Base, GOOGLE_NEWS_RSS

WEB = Path(__file__).resolve().parents[1] / 'sunucu' / 'web'
FEED = (b'<rss><channel><item><guid>e1</guid><title>Kurul karari</title><link>https://www.example.org/e1</link>'
        b'<description>Ilk</description></item><item><guid>e2</guid><title>Ikinci karar</title>'
        b'<link>https://www.example.org/e2</link><description>Iki</description></item></channel></rss>')


class Line(M5Base):
    def _feed(self, enabled=True):
        return self.fx.api('/api/rutin-islem', {'action': 'feed', 'name': 'Kurul', 'url': 'https://www.example.org/rss',
                                                'kind': 'Resmi veri', 'region': 'TR', 'enabled': enabled})['id']

    def test_scan_writes_no_per_source_notice_and_one_line_appears(self):
        identity = self._feed()
        with patch.object(auto, 'fetch_feed', return_value=FEED):
            self.fx.api('/api/rutin-islem', {'action': 'scan', 'id': identity})
        listed = self.fx.api('/api/rutinler')
        self.assertEqual(len(listed['events']), 2)  # arşiv aynen
        self.assertEqual(listed['notices'], [])
        self.assertEqual(listed['sources_line'], 'Bu hafta 2 yeni kaynak · Meczup henüz okumadı.')
        with atolye.database() as db:
            self.assertFalse(db.execute("SELECT 1 FROM studio_notices WHERE kind='Kaynak olayı'").fetchone())
            brief = desk_overview.daily_brief(db)
        self.assertIn('Bu hafta 2 yeni kaynak · Meczup henüz okumadı.', brief['lines'])

    def test_old_source_notices_close_and_do_not_lead_the_desk(self):
        with atolye.database() as db:
            auto.notice(db, 'event:eski', '', 'eski', 'Kaynak olayı', 'Rastgele haber başlığı', 'gövde')
            self.assertEqual([p['title'] for p in atelier_hierarchy.capabilities_matrix(db, atolye.DB.parent)['priorities']
                              if p['kind'] == 'deadline'], [])
        atolye.initialize()
        with atolye.database() as db:
            self.assertEqual(db.execute("SELECT read FROM studio_notices WHERE dedupe='event:eski'").fetchone()[0], 1)
            # Sahibin kendi hatırlatması yine kart olur (Okundu / Bir saat ertele kalır).
            auto.notice(db, 'reminder:1', '', '', 'deadline', 'Hatırlatma', 'Sözleşmeye bak')
        listed = self.fx.api('/api/rutinler')
        self.assertEqual([n['title'] for n in listed['notices']], ['Hatırlatma'])


class ReadOnce(M5Base):
    def _scan(self):
        character_engine.scan_room_open_research(atolye.database, force=True, room='Kurgu',
                                                 fetcher=lambda _u: GOOGLE_NEWS_RSS)

    def test_filtered_source_goes_to_the_model_once(self):
        self._scan()
        calls = []
        tier = lambda t, p: (calls.append(p), json.dumps({'keep': False, 'meczup_note': 'İlgisiz.'}))[1]
        free = lambda p: (calls.append(p), 'Öz.')[1]
        for _ in range(3):
            character_engine.agenda_research_cycle(atolye.database, free_model_call=free, model_call_by_tier=tier)
        self.assertEqual(len(calls), 2)  # uzman özü + süzgeç, bir kez
        with atolye.database() as db:
            self.assertEqual(auto.sources_line(db), 'Bu hafta 1 yeni kaynak · Meczup hepsini okudu, hiçbiri işine yaramıyor.')

    def test_useful_source_is_counted_and_not_reread(self):
        self._scan()
        calls = []
        tier = lambda t, p: (calls.append(p), json.dumps({'alaka': 8, 'keep': True, 'meczup_note': 'Uygun.', 'social_copy': 'Not.'}))[1]
        res = character_engine.agenda_research_cycle(atolye.database, free_model_call=lambda p: 'Öz.', model_call_by_tier=tier)
        self.assertGreaterEqual(res['posts_created'], 1)
        character_engine.agenda_research_cycle(atolye.database, free_model_call=lambda p: 'Öz.', model_call_by_tier=tier)
        self.assertEqual(len(calls), 1)
        with atolye.database() as db:
            self.assertEqual(auto.sources_line(db), 'Bu hafta 1 yeni kaynak · Meczup hepsini okudu, hepsi işine yarar.')

    def test_unreachable_model_is_not_a_read_and_retries_after_ten_minutes(self):
        self._scan()
        now = datetime.now(timezone.utc)
        calls = []
        silent = lambda t, p: (calls.append(p), '')[1]  # modele ulaşılamadı
        character_engine.agenda_research_cycle(atolye.database, free_model_call=lambda p: '', model_call_by_tier=silent, now=now)
        character_engine.agenda_research_cycle(atolye.database, free_model_call=lambda p: '', model_call_by_tier=silent,
                                               now=now + timedelta(minutes=5))
        self.assertEqual(len(calls), 1)
        with atolye.database() as db:
            self.assertEqual(auto.sources_line(db, now.isoformat()), 'Bu hafta 1 yeni kaynak · Meczup henüz okumadı.')
        tier = lambda t, p: json.dumps({'alaka': 8, 'keep': True, 'meczup_note': 'Uygun.', 'social_copy': 'Not.'})
        character_engine.agenda_research_cycle(atolye.database, free_model_call=lambda p: 'Öz.', model_call_by_tier=tier,
                                               now=now + timedelta(minutes=11))
        with atolye.database() as db:
            self.assertTrue(auto.sources_line(db, now.isoformat()).endswith('Meczup hepsini okudu, hepsi işine yarar.'))


    def test_no_model_at_all_is_not_an_attempt(self):
        self._scan()
        character_engine.agenda_research_cycle(atolye.database)  # model hiç bağlı değil
        tier = lambda t, p: json.dumps({'alaka': 8, 'keep': True, 'meczup_note': 'Uygun.', 'social_copy': 'Not.'})
        character_engine.agenda_research_cycle(atolye.database, free_model_call=lambda p: 'Öz.', model_call_by_tier=tier)
        with atolye.database() as db:
            self.assertTrue(auto.sources_line(db).endswith('Meczup hepsini okudu, hepsi işine yarar.'))


class Wording(unittest.TestCase):
    def test_number_suffixes(self):
        cases = {1: ("1'i", "1'ini"), 2: ("2'si", "2'sini"), 3: ("3'ü", "3'ünü"), 5: ("5'i", "5'ini"),
                 6: ("6'sı", "6'sını"), 9: ("9'u", "9'unu"), 10: ("10'u", "10'unu"), 34: ("34'ü", "34'ünü"),
                 40: ("40'ı", "40'ını"), 60: ("60'ı", "60'ını"), 100: ("100'ü", "100'ünü"), 2000: ("2000'i", "2000'ini")}
        for n, (own, acc) in cases.items():
            self.assertEqual(auto.number_with(n), own, n)
            self.assertEqual(auto.number_with(n, True), acc, n)

    def test_line_shape(self):
        with patch.object(auto, 'source_counts', return_value={'new': 34, 'read': 6, 'useful': 3}):
            self.assertEqual(auto.sources_line(None), "Bu hafta 34 yeni kaynak · Meczup 6'sını okudu, 3'ü işine yarar.")
        with patch.object(auto, 'source_counts', return_value={'new': 0, 'read': 0, 'useful': 0}):
            self.assertEqual(auto.sources_line(None), '')

    def test_scan_now_button_is_gone_and_state_is_shown(self):
        text = (WEB / 'project-center.js').read_text(encoding='utf-8')
        self.assertNotIn('Bu kaynağı şimdi tara', text)
        self.assertIn('Yarım saatte bir kendiliğinden taranıyor', text)
        self.assertIn('data.sources_line', text)


if __name__ == '__main__':
    unittest.main()
