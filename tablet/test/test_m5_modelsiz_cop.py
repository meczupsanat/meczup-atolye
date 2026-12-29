"""M5 (sahip, 5 Aralık 2026): model yokken çöp üretme.

Cihazda görüldü: Görsel Yönetmen'in "beceri önerisi" ham `<a href=…>` ve `gorsel_sinema` anahtarıyla geldi;
araştırmalar ilgisiz esere (Senfoni) bağlanıyordu; 9 boş öneri birikmişti. Kodda nedeni:

* `call_free_research_model` model yokken '' döndürüyor ama çağrılabilir; `_specialize_agent_from_research` bu
  durumda haber başlığını ("… açık araştırmasında güncel gelişme kaydetti: <başlık> — <ham RSS özeti>") ders sayıp
  2 dersten sonra "Meczup süzgecinden geçen" beceri adayı açıyordu (süzgeç hiç çalışmamıştı).
* `parse_feed` RSS özetini HTML'den arındırmıyordu (Google News `<a href=…>…</a>&nbsp;<font>…`).
* `_pick_work_for_domain` ilgisi olmayan eseri seçiyordu (tür eşleşmesi, yoksa en yeni eser).
"""
import json
import unittest

import atolye
import sahte_model
import character_engine
import learning_loop
import owner_actions
import studio_automation
import workspace_tools as studio
import test_workflow_operations as fixtures
from test_gel025_persistent_and_multiaccount import _reset_atolye_globals

GOOGLE_NEWS_RSS = """<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel>
  <item><guid>gn-1</guid>
    <title>Kısa filmde tek plan anlatı yeniden gündemde &amp;#39;bağımsız&amp;#39; - Sinema Dergisi</title>
    <link>https://news.google.com/rss/articles/abc</link>
    <description>&lt;a href="https://news.google.com/rss/articles/abc?oc=5" target="_blank"&gt;Kısa filmde tek plan anlatı&lt;/a&gt;&amp;nbsp;&amp;nbsp;&lt;font color="#6f6f6f"&gt;Sinema Dergisi&lt;/font&gt;</description>
  </item></channel></rss>""".encode('utf-8')


def _fake_model(prompt):
    if '"option_a"' in prompt:  # L4 (Ö22): öneri kartı yalnız modelin kendi okumasıyla açılır
        return json.dumps({'title': 'Tek plan anlatı etüdü', 'commentary': 'Tek plan anlatıda ritmi nefes belirler.',
                           'option_a': 'Kısa bir tek plan denemesi yaz', 'option_b': 'Beklet'}, ensure_ascii=False)
    return 'Tek plan anlatıda ritmi kamera hareketi değil oyuncunun nefesi belirler.'


class M5Base(unittest.TestCase):
    def setUp(self):
        sahte_model.denetim_gecer(self)
        _reset_atolye_globals()
        self.fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(_reset_atolye_globals)
        self.addCleanup(self.fx.doCleanups)
        self.esik = self.fx.work  # "Eşik" (Video)
        self.senfoni = self.fx.api('/api/eser', {'title': 'Senfoni', 'kind': 'Video',
                                                 'rooms': ['Kurgu', 'Müzisyen']})['id']

    def _spec(self, db, work, headline, excerpt='', model=None, url='https://example.org/a'):
        return character_engine._specialize_agent_from_research(
            db, work_id=work, room='Kurgu', agent='Görsel Yönetmen', domain='gorsel_sinema',
            headline=headline, excerpt=excerpt, url=url, free_model_call=model)


class CleanText(unittest.TestCase):
    def test_google_news_description_becomes_plain_text(self):
        items = studio_automation.parse_feed(GOOGLE_NEWS_RSS)
        # L11 (Ö20): yayıncı başlıktan ayrılır; özetin içindeki yayıncı adı da özetten düşer.
        self.assertEqual(items[0]['body'], 'Kısa filmde tek plan anlatı')
        self.assertEqual(items[0]['title'], "Kısa filmde tek plan anlatı yeniden gündemde 'bağımsız'")
        self.assertEqual(items[0]['publisher'], 'Sinema Dergisi')
        self.assertEqual(studio_automation.plain_text('<b>a</b>&nbsp;&amp; b'), 'a & b')


class RelatedWork(M5Base):
    def test_kind_or_room_match_is_not_relevance(self):
        with atolye.database() as db:
            self.assertIsNone(character_engine.related_work_for_finding(db, 'Kısa filmde tek plan anlatı yeniden gündemde'))
            self.assertEqual(character_engine.related_work_for_finding(db, 'Senfoni için yeni orkestra kaydı')['id'],
                             self.senfoni)
            # Sözcük sınırı: "Eşikte" Eşik eserini çağırmaz; "Eşik'in" çağırır.
            self.assertIsNone(character_engine.related_work_for_finding(db, 'Kapı eşikte bekledi'))
            self.assertEqual(character_engine.related_work_for_finding(db, "Eşik'in kurgusuna uygun bir teknik")['id'],
                             self.esik)

    def test_series_name_counts(self):
        with atolye.database() as db:
            if not db.execute("SELECT 1 FROM sqlite_master WHERE name='project_profiles'").fetchone():
                self.skipTest('project_profiles yok')
            cols = [r[1] for r in db.execute('PRAGMA table_info(project_profiles)')]
            row = {c: '' for c in cols}
            row.update(work=self.esik, series='Ses ve Yankı')
            db.execute(f"INSERT OR REPLACE INTO project_profiles({','.join(cols)}) VALUES({','.join('?' * len(cols))})",
                       [row[c] for c in cols])
            self.assertEqual(character_engine.related_work_for_finding(db, 'Ses ve Yankı dizisine benzer bir yapım')['id'],
                             self.esik)


class Specialize(M5Base):
    def test_no_model_no_lesson_no_skill_but_source_reaches_atlas(self):
        empty_model = lambda prompt: ''  # call_free_research_model model yokken böyle döner
        with atolye.database() as db:
            for i in range(3):
                res = self._spec(db, self.esik, f'Eşik için sahne {i}',
                                 '<a href="https://x.example">Eşik</a>&nbsp;<font>Kaynak</font>',
                                 model=empty_model, url=f'https://example.org/n{i}')
                self.assertEqual((res['lesson_created'], res['skill_proposed'], res.get('reason')),
                                 (False, False, 'model yok'))
            self.assertFalse(db.execute("SELECT 1 FROM work_lessons WHERE kind='research_insight'").fetchone())
            self.assertFalse(db.execute("SELECT 1 FROM skill_growth_candidates").fetchone())
            src = db.execute("SELECT evidence FROM inspiration_sources WHERE url='https://example.org/n0'").fetchone()
            self.assertIsNotNone(src)
            self.assertNotIn('<a', src['evidence'])
            self.assertNotIn('&nbsp;', src['evidence'])

    def test_no_work_writes_nothing(self):
        with atolye.database() as db:
            res = self._spec(db, '', 'Kısa film haberi', model=_fake_model)
            self.assertEqual(res['reason'], 'ilgili eser yok')
            self.assertFalse(db.execute('SELECT 1 FROM work_lessons').fetchone())

    def test_with_model_skill_is_turkish_and_honest(self):
        with atolye.database() as db:
            for i in range(2):
                res = self._spec(db, self.esik, f'Eşik için tek plan {i}', '<a href="https://x.example">x</a>&nbsp;',
                                 model=_fake_model, url=f'https://example.org/m{i}')
                self.assertTrue(res['lesson_created'])
            cand = db.execute('SELECT * FROM skill_growth_candidates').fetchone()
            self.assertEqual(cand['skill_name'], 'Görsel Yönetmen · güncel sinema ve görsel sanatlar bilgisi')
            text = cand['skill_name'] + cand['description'] + cand['proposed_instructions'] + cand['rationale']
            for bad in ('gorsel_sinema', 'Meczup süzgeci', '<a', '&nbsp;', character_engine.RESEARCH_FALLBACK_MARK):
                self.assertNotIn(bad, text)
            mem = db.execute("SELECT note FROM memory WHERE source LIKE 'lesson:%'").fetchall()
            self.assertTrue(mem and all('oyuncunun nefesi' in m['note'] for m in mem))

    def test_old_fallback_lessons_do_not_feed_new_skill(self):
        with atolye.database() as db:
            learning_loop.record(db, work=self.esik, room='Kurgu', agent='Görsel Yönetmen', subject='arastirma:eski',
                                 kind='research_insight', evidence='https://example.org/eski · eski',
                                 note='Görsel Yönetmen ' + character_engine.RESEARCH_FALLBACK_MARK + ' <a href="x">b</a>')
            self._spec(db, self.esik, 'Eşik için yeni', model=_fake_model, url='https://example.org/y')
            # Tek temiz ders var; eski kalıp ders sayılmaz → aday açılmaz.
            self.assertFalse(db.execute('SELECT 1 FROM skill_growth_candidates').fetchone())


class AgendaCycle(M5Base):
    def test_cycle_without_model_writes_no_post_pitch_or_lesson_and_cleans_old_html(self):
        character_engine.scan_room_open_research(atolye.database, force=True, room='Kurgu',
                                                 fetcher=lambda _u: GOOGLE_NEWS_RSS)
        res = character_engine.agenda_research_cycle(atolye.database, free_model_call=lambda p: '')
        self.assertEqual((res['posts_created'], res['pitches_created'], res['lessons_created'], res['skills_proposed']),
                         (0, 0, 0, 0))
        with atolye.database() as db:
            self.assertFalse(db.execute("SELECT 1 FROM character_posts WHERE source_kind='gundem_otomatik'").fetchone())
            # İlgisiz eserlere (Eşik, Senfoni) hiçbir şey bağlanmadı.
            self.assertFalse(db.execute('SELECT 1 FROM inspiration_sources WHERE url LIKE ?',
                                        ('https://news.google.com/%',)).fetchone())

    def test_cycle_with_model_still_works_and_links_nothing_unrelated(self):
        character_engine.scan_room_open_research(atolye.database, force=True, room='Kurgu',
                                                 fetcher=lambda _u: GOOGLE_NEWS_RSS)
        tier = lambda t, p: json.dumps({'alaka': 8, 'keep': True, 'meczup_note': 'Uygun.', 'social_copy': 'Tek plan üzerine not.'})
        res = character_engine.agenda_research_cycle(atolye.database, free_model_call=_fake_model,
                                                     model_call_by_tier=tier)
        self.assertGreaterEqual(res['posts_created'], 1)
        self.assertEqual(res['lessons_created'], 0)  # bulguda eser adı yok
        with atolye.database() as db:
            post = db.execute("SELECT * FROM character_posts WHERE source_kind='gundem_otomatik'").fetchone()
            self.assertEqual(post['work'] or '', '')
            self.assertNotIn('<a', post['body'])

    def test_old_raw_html_event_is_cleaned_and_named_work_gets_the_lesson(self):
        character_engine.scan_room_open_research(atolye.database, force=True, room='Kurgu',
                                                 fetcher=lambda _u: GOOGLE_NEWS_RSS)
        with atolye.database() as db:  # 0.86-test.1'in yazdığı gibi ham HTML özet
            db.execute("UPDATE source_events SET body=? WHERE url LIKE 'https://news.google.com/%'",
                       ('<a href="https://news.google.com/x" target="_blank">Eşik için tek plan</a>&nbsp;&nbsp;'
                        '<font color="#6f6f6f">Sinema Dergisi</font>',))
        res = character_engine.agenda_research_cycle(atolye.database, free_model_call=_fake_model)
        self.assertEqual(res['lessons_created'], 1)
        with atolye.database() as db:
            lesson = db.execute("SELECT * FROM work_lessons WHERE kind='research_insight'").fetchone()
            self.assertEqual(lesson['work'], self.esik)
            src = db.execute("SELECT evidence FROM inspiration_sources WHERE url LIKE 'https://news.google.com/%'").fetchone()
            self.assertEqual(src['evidence'], 'Radar özeti (RSS, okunmadı): Eşik için tek plan Sinema Dergisi')


class UnboundPitch(M5Base):
    """M24 (sahip, 6 Aralık: seçenek b): adı geçen eser yoksa bağımsız öneri eserden bağımsız açılır; onaylanınca
    kendi araştırma eseri olur. İlgisiz esere ne öneri ne iş ne oda eklenir."""

    TIER = staticmethod(lambda t, p: json.dumps({'alaka': 8, 'keep': True, 'meczup_note': 'Uygun.', 'social_copy': 'Not.'}))

    def _works(self):
        with atolye.database() as db:
            return {r['id']: (r['title'], r['kind'], r['rooms']) for r in db.execute('SELECT * FROM works')}

    def test_unbound_pitch_opens_its_own_research_work_on_approval(self):
        before = self._works()
        character_engine.scan_room_open_research(atolye.database, force=True, room='Kurgu',
                                                 fetcher=lambda _u: GOOGLE_NEWS_RSS)
        res = character_engine.agenda_research_cycle(atolye.database, free_model_call=_fake_model,
                                                     model_call_by_tier=self.TIER)
        self.assertEqual(res['pitches_created'], 1)
        pitch = res['pitches'][0]
        self.assertEqual(pitch['work'], '')
        phone = self.fx.api('/api/telefon-ozet')
        self.assertTrue(any(p['id'] == pitch['id'] for p in phone['research_pitches']))
        dec = self.fx.api('/api/telefon-karar', {'kind': 'research_pitch', 'id': pitch['id'],
                                                 'decision': 'approved', 'launch_chain': False})
        self.assertEqual(dec['state'], 'approved')
        after = self._works()
        new = set(after) - set(before)
        self.assertEqual(len(new), 1)
        new_id = new.pop()
        self.assertEqual(dec['work'], new_id)
        title, kind, rooms = after[new_id]
        self.assertEqual(kind, 'Araştırma')
        self.assertFalse(title.startswith('Bağımsız öneri'))
        self.assertEqual(json.loads(rooms), [pitch['room']])  # önerinin odası
        for wid, val in before.items():  # Eşik ve Senfoni'ye dokunulmadı (oda eklenmedi)
            self.assertEqual(after[wid], val)
        with atolye.database() as db:
            job = db.execute('SELECT work FROM company_jobs WHERE id=?', (dec['job'],)).fetchone()
            self.assertEqual(job['work'], new_id)

    def test_named_work_keeps_pitch_and_unbound_can_be_deferred(self):
        character_engine.scan_room_open_research(atolye.database, force=True, room='Kurgu',
                                                 fetcher=lambda _u: GOOGLE_NEWS_RSS)
        with atolye.database() as db:
            db.execute("UPDATE source_events SET body='Senfoni için tek plan kaydı' WHERE url LIKE 'https://news.google.com/%'")
        res = character_engine.agenda_research_cycle(atolye.database, free_model_call=_fake_model,
                                                     model_call_by_tier=self.TIER)
        self.assertEqual(res['pitches'][0]['work'], self.senfoni)
        with atolye.database() as db:
            db.execute("UPDATE trend_project_pitches SET work='' ")
        before = self._works()
        dec = self.fx.api('/api/trend-radar-islem', {'action': 'decide', 'work': '', 'id': res['pitches'][0]['id'],
                                                     'decision': 'deferred'})
        self.assertEqual((dec['state'], dec['work']), ('deferred', ''))
        self.assertEqual(self._works(), before)


class JunkClose(M5Base):
    """Cihazda birikmiş 9 boş öneri Bugün'de tek satırla kapanır; geri alınabilir."""

    def _seed(self, db, n=9):
        for i in range(n):
            lesson = learning_loop.record(
                db, work=self.senfoni, room='Kurgu', agent='Görsel Yönetmen', subject=f'arastirma:gorsel_sinema:{i}',
                kind='research_insight', evidence=f'https://example.org/j{i} · haber {i}',
                note=f'Görsel Yönetmen {character_engine.RESEARCH_FALLBACK_MARK} Haber {i} — <a href="https://x">x</a>&nbsp;')
            learning_loop.extract_skill_candidate(db, {
                'work': self.senfoni, 'room': 'Kurgu', 'agent': 'Görsel Yönetmen', 'lesson': lesson['id'],
                'skill_id': f'ozel-arastirma-{i:08d}', 'skill_name': 'Görsel Yönetmen · Güncel Alan Uzmanlığı (gorsel_sinema)',
                'description': 'Meczup süzgecinden geçen uzmanlık kuralı.',
                'improvement': f'- Görsel Yönetmen {character_engine.RESEARCH_FALLBACK_MARK} <a href="https://x">x</a>',
                'rationale': 'Meczup süzgeci: …'})
        good = learning_loop.record(db, work=self.esik, room='Kurgu', agent='Görsel Yönetmen', subject='arastirma:iyi',
                                    kind='research_insight', evidence='https://example.org/iyi · iyi',
                                    note='Tek planda ritmi oyuncu belirler.')
        learning_loop.extract_skill_candidate(db, {
            'work': self.esik, 'room': 'Kurgu', 'agent': 'Görsel Yönetmen', 'lesson': good['id'],
            'skill_id': 'ozel-arastirma-iyi00000', 'skill_name': 'Görsel Yönetmen · güncel sinema bilgisi',
            'description': 'Model notu.', 'improvement': '- Tek planda ritmi oyuncu belirler.', 'rationale': 'Model notu.'})

    def test_one_line_rejects_junk_keeps_good_and_undo_restores(self):
        with atolye.database() as db:
            self._seed(db)
            mem_before = db.execute('SELECT COUNT(*) FROM memory').fetchone()[0]
            opened = owner_actions.sweep(db)
            self.assertEqual(len(opened), 1)
            items = [i for i in owner_actions.pending(db) if i['remedy'] == 'bos_beceri']
            self.assertEqual(len(items), 1)
            self.assertEqual(items[0]['title'], 'Haber başlığından yazılmış 9 beceri önerisi reddedilsin mi?')
            self.assertIn('9 not', items[0]['detail'])
            self.assertEqual(items[0]['apply_label'], 'Hepsini reddet')
            # İkinci tur aynı satırı çoğaltmaz.
            self.assertEqual(owner_actions.sweep(db), [])
            owner_actions.decide(db, items[0]['key'], 'apply')
            states = dict(db.execute('SELECT skill_id, state FROM skill_growth_candidates').fetchall())
            self.assertEqual(sum(1 for s in states.values() if s == 'rejected'), 9)
            self.assertEqual(states['ozel-arastirma-iyi00000'], 'pending')
            self.assertEqual(db.execute("SELECT COUNT(*) FROM work_lessons WHERE kind='research_insight'").fetchone()[0], 1)
            self.assertEqual(db.execute('SELECT COUNT(*) FROM memory').fetchone()[0], mem_before - 9)
            note = [n for n in owner_actions.notices(db) if n['id'] == items[0]['key']][0]
            self.assertEqual(note['text'], '9 boş beceri önerisi reddedildi, 9 boş ajan notu kaldırıldı.')
            self.assertEqual(owner_actions.sweep(db), [])  # uygulanmış: yeniden açılmaz
            undone = owner_actions.decide(db, items[0]['key'], 'undo')
            self.assertIn('yine kararını bekliyor', undone['text'])
            self.assertEqual(db.execute("SELECT COUNT(*) FROM skill_growth_candidates WHERE state='pending'").fetchone()[0], 10)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM work_lessons WHERE kind='research_insight'").fetchone()[0], 10)
            self.assertEqual(db.execute('SELECT COUNT(*) FROM memory').fetchone()[0], mem_before)
            self.assertEqual(owner_actions.sweep(db), [])  # Geri al 30 gün bekletir

    def test_decline_holds_and_nothing_opens_without_junk(self):
        with atolye.database() as db:
            self.assertEqual(owner_actions.sweep(db), [])
            self._seed(db, n=2)
            key = 'oto:' + owner_actions.sweep(db)[0]
            owner_actions.decide(db, key, 'decline')
            self.assertEqual(db.execute("SELECT COUNT(*) FROM skill_growth_candidates WHERE state='pending'").fetchone()[0], 3)
            self.assertEqual(owner_actions.sweep(db), [])

    def test_line_reaches_today_and_phone(self):
        with atolye.database() as db:
            self._seed(db, n=3)
            owner_actions.sweep(db)
        bugun = self.fx.api('/api/bugun')
        blob = json.dumps(bugun, ensure_ascii=False)
        self.assertIn('Haber başlığından yazılmış 3 beceri önerisi reddedilsin mi?', blob)
        phone = json.dumps(self.fx.api('/api/telefon-ozet'), ensure_ascii=False)
        self.assertIn('Haber başlığından yazılmış 3 beceri önerisi', phone)


if __name__ == '__main__':
    unittest.main()
