"""ADR-030, madde 6 · Ajan birleştirme (36 → 30). Eski veriyi eski sürümün **kendi kodu** yazar (tabletteki 0.86-test.2 ve
birleştirmeden önceki son hâl), işler ve düzeltmeler sohbetten verilir; sonra aynı veri bu sürümle açılır. Kayıp yok, iş kaldığı
yerden sürer, ders yeni sahibinin defterinde uygulanır, eski adıyla sorulan yeni sahibini bulur."""
import collections
import json
import os
import sqlite3
import tempfile
import unittest
from pathlib import Path

import atolye
import ajan_birlesimi
import company_ops
import defterler
import room_agents
import room_files
import test_workflow_operations as fixtures
import workspace_tools as studio
from deneme_duzeni import Atolye, eski_kod

ONCE = '1ef63e79641f821d1697252db40d3f8810d2d6ec'  # birleştirmeden önceki son kod (36 ajan, defterli)
TABLET = 'bce5ef41e760725965b9099ca7e75fff4c283c6e'  # 0.86-test.2: tablette kurulu olan
BITEN = {
    'Sponsorluk Sorumlusu': ('mail', 'Kahve fuarı için sponsorluk mektubu yaz'),
    'Tanıtım İş Birlikleri Uzmanı': ('marketing', 'Mahalle esnafı için ortak tanıtım metni yaz'),
    'Sosyal Medya Yayıncısı': ('social', 'Açılış günü için duyuru metni yaz'),
    'Kitap Yayıncısı': ('Redaktör', 'Tarif kitapçığı için künye sayfası yaz'),
    'ASO ve Mobil Reklam Uzmanı': ('marketing', 'Sipariş uygulaması için vitrin metni yaz'),
    'Gündem Editörü': ('analysis', 'Kahve haberleri üzerine kısa bir yazı yaz'),
}


def sayim(folder):
    """Tablo başına satır sayısı ve değişmemesi gereken metinler."""
    db = sqlite3.connect((Path(folder) / 'atolye.sqlite3').as_uri() + '?mode=ro', uri=True)
    try:
        names = [r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table' AND sql NOT LIKE '%VIRTUAL%' AND name NOT LIKE 'kasa_fts%'")]
        return {n: db.execute(f'SELECT COUNT(*) FROM "{n}"').fetchone()[0] for n in names}
    finally:
        db.close()


class EskiVeri(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def eski(self, commit, name='Veri', **kw):
        code = eski_kod(commit, self.root / commit) if not (self.root / commit).exists() else self.root / commit / 'tablet' / 'sunucu'
        if code is None:
            self.assertFalse(os.environ.get('CI'), f'{commit} CI kopyasında olmalı (fetch-depth: 0)')
            self.skipTest(f'{commit} bu kopyanın geçmişinde yok')
        self.data = self.root / name / 'Meczup'
        return Atolye(data=self.data, kod=code, **kw)

    def isler(self, a, agents=BITEN):
        work = a.eser('Kahve dükkânı', rooms=('Redaktör', 'analysis', 'social', 'marketing', 'mail'))
        for agent in agents:
            room, message = BITEN[agent]
            before = a.sonuc_sayisi()
            a.odaya(work, room, agent, message)
            if a.key:
                self.assertTrue(a.bekle(lambda: a.sonuc_sayisi() > before, 90), agent)
        return work

    def tasindi(self, a, before):
        """Açılıştan sonra: 30 ajan, sahipsiz iş yok, hiçbir tabloda satır eksilmedi."""
        rows = a.oku('SELECT room,agent,title FROM company_jobs')
        for room, agent, title in rows:
            print('  iş:', title, '→', room_files.ROOM_NAMES[room], '/', agent)
            self.assertIn(agent, studio.ROOMS[room])
        after = sayim(a.data)
        self.assertEqual({n: (c, after.get(n)) for n, c in before.items() if after.get(n, 0) < c
                          and n != 'character_agenda_feeds'}, {})  # L21: sanata kodlu eski hazır kaynak listesi yenilenir
        return rows

    def test_birlestirmeden_onceki_veri(self):
        with self.eski(ONCE) as a:
            work = self.isler(a)
            for agent, note in (('Sponsorluk Sorumlusu', 'düzelt, emoji kullanma'), ('Gündem Editörü', 'düzelt, soru işareti kullanma')):
                before = a.sonuc_sayisi()
                a.odaya(work, BITEN[agent][0], agent, note)
                self.assertTrue(a.bekle(lambda: a.sonuc_sayisi() > before, 90), note)
            a.bekle(lambda: not a.oku("SELECT 1 FROM personal_runs WHERE state='running'"), 20)
            agents = a.api('/api/eserler')['rooms']
            self.assertEqual(sum(map(len, agents.values())), 36)
        before = sayim(self.data)
        kept = self.data.parent / 'Meczup Havuzu' if (self.data.parent / 'Meczup Havuzu').is_dir() else self.data / 'Meczup Havuzu'
        own = next(p for p in kept.rglob('Sponsorluk Sorumlusu') if p.is_dir())
        (own / 'kendi notum.txt').write_text('elle konan dosya')
        with Atolye(data=self.data) as a:
            self.assertEqual(sum(map(len, a.api('/api/eserler')['rooms'].values())), 30)
            self.tasindi(a, before)
            self.assertFalse(own.exists())
            self.assertEqual(next(kept.rglob('kendi notum.txt')).parent.name, 'İş Birliği Sorumlusu')
            left = [p for p in kept.rglob('*') if p.name in studio.BIRLESEN]
            self.assertEqual(left, [])
            # Dersi yeni sahibinin isteminde; eski adıyla da sorulur.
            for old, ders in (('Sponsorluk Sorumlusu', 'emoji kullanma'), ('Gündem Editörü', 'soru işareti kullanma')):
                said = a.soyle(f'{old}’nun defterinde ne var?' if 'Sorum' in old else f'{old}’nün defterinde ne var?')['reply']
                print('---', old, 'defteri:', said.replace('\n', ' ')[:110], '…', said[-40:].strip())
                self.assertIn(ders, said)
                self.assertIn(studio.BIRLESEN[old][2], said)
            before = a.sonuc_sayisi()
            a.odaya(work, 'mail', 'İş Birliği Sorumlusu', 'Fırın için iş birliği mektubu yaz')
            self.assertTrue(a.bekle(lambda: a.sonuc_sayisi() > before, 90))
            asked = [p for p in a.istemler('Fırın için') if 'İş Birliği Sorumlusu ajanısın' in p[:200]]
            self.assertIn('emoji kullanma', asked[-1])
            # Açılıştan önce bekleyen iş yerinde düzeltilir ve onaylanır; oda değişmişse de.
            before = a.sonuc_sayisi()
            a.odaya(work, 'Tasarı', 'Araştırmacı', 'düzelt, son cümle daha net olsun')
            self.assertTrue(a.bekle(lambda: a.sonuc_sayisi() > before, 90))
            self.assertIn('Araştırmacı ajanısın', a.istemler('son cümle daha net')[-1][:200])
            a.odaya(work, 'Tasarı', 'Araştırmacı', 'teşekkürler')
            self.assertEqual(a.oku("SELECT state FROM hierarchy_chains WHERE entry_target='Araştırmacı'"), [('approved',)])

    def test_model_beklerken_kalan_is_yeni_surumde_biter(self):
        with self.eski(ONCE, key=False) as a:
            self.isler(a, ('Gündem Editörü', 'Tanıtım İş Birlikleri Uzmanı'))
            self.assertTrue(a.bekle(lambda: len(a.oku("SELECT 1 FROM personal_runs WHERE state='blocked'")) == 2, 60))
            self.assertEqual(a.sonuc_sayisi(), 0)
        before = sayim(self.data)
        with Atolye(data=self.data) as a:
            self.assertTrue(a.bekle(lambda: len(a.oku('SELECT 1 FROM chain_results')) == 2, 120), a.oku('SELECT state,error FROM personal_runs'))
            self.tasindi(a, before)
            for agent in ('Araştırmacı', 'İş Birliği Sorumlusu'):
                self.assertTrue(any(agent + ' ajanısın' in p[:200] for p in a.istemler('ajanısın')), agent)

    def test_tabletteki_surumun_verisi(self):
        with self.eski(TABLET) as a:
            self.isler(a)
            a.bekle(lambda: not a.oku("SELECT 1 FROM personal_runs WHERE state='running'"), 20)
        before = sayim(self.data)
        with Atolye(data=self.data) as a:
            self.assertEqual(sum(map(len, a.api('/api/eserler')['rooms'].values())), 30)
            self.assertEqual(len(self.tasindi(a, before)), 6)
            self.assertTrue(a.ver('Bakır cezveler üzerine kısa bir yazı yaz')[2])
        first = a.data
        with Atolye(data=first) as a:  # ikinci açılış: taşınacak bir şey yok
            self.assertEqual(a.oku("SELECT COUNT(*) FROM ajan_tasinan WHERE tablo='bitti'"), [(1,)])


class Tasima(unittest.TestCase):
    """Aynı anahtarın iki ajanda da durduğu ender hâller: hiçbiri silinmez, ikisi de kullanılır."""

    def setUp(self):
        fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        fx.setUp()
        self.addCleanup(fx.doCleanups)

    def test_cakisan_kayitlar(self):
        now, old, new = studio.stamp(), 'Sponsorluk Sorumlusu', 'İş Birliği Sorumlusu'
        with atolye.database() as db:
            work = studio.project(db, {'title': 'Fuar', 'kind': 'Diğer', 'rooms': ['mail', 'analysis']})
            db.execute('DELETE FROM ajan_tasinan')
            for agent, note, day in ((new, 'yeni sahibinin yöntemi', '2026-12-01'), (old, 'katılanın yöntemi', '2026-12-05')):
                db.execute('INSERT INTO company_methods VALUES(?,?,?,?,?,?,?)', (work, 'mail', agent, 1, note, '[]', day))
                db.execute('INSERT INTO agent_skill_versions VALUES(?,?,?,?,?,?,?,?,?,?)', (work, 'mail', agent, 'ozel-mektup', 1, agent, 'a', note, 'x', now))
                db.execute('INSERT INTO agent_skill_bindings VALUES(?,?,?,?,?,?,?)', (work, 'mail', agent, 'ozel-mektup', 'x', 1, now))
                db.execute('INSERT INTO learning_levels VALUES(?,?,?,?,?,?,?,?)', ('mail', agent, 'genel', 1, 0, 0, 0, now))
                case = studio.identifier()
                db.execute('INSERT INTO agent_evaluation_cases VALUES(?,?,?,?,?,?,?,?)', (case, work, 'mail', agent, 't', 'i', 'e', now))
                db.execute('INSERT INTO agent_evaluation_runs VALUES(?,?,?,?,?,?,?,?)', (studio.identifier(), case, 1, 'm', note, 'v', '', now))
            defterler._yaz(db, 'ajan', 'mail', new, new, 'genel', work, 'emoji kullan', 'a')
            defterler._yaz(db, 'ajan', 'mail', old, old, 'genel', work, 'emoji kullanma', 'b')
            defterler._yaz(db, 'ajan', 'mail', old, old, 'genel', work, 'daha kısa yaz', 'c')
            counts = lambda: {t: db.execute(f'SELECT COUNT(*) FROM {t}').fetchone()[0] for t in (
                'company_methods', 'agent_skill_versions', 'agent_skill_bindings', 'defter', 'agent_evaluation_runs')}
            before = counts()
            print('taşınan:', ajan_birlesimi.tasi(db))
            self.assertEqual(counts(), before)
            self.assertEqual([tuple(r) for r in db.execute("SELECT version,note FROM company_methods WHERE agent=? ORDER BY version", (new,))],
                             [(1, 'katılanın yöntemi'), (2, 'yeni sahibinin yöntemi')])
            self.assertEqual({r[0]: r[1] for r in db.execute('SELECT output,method_version FROM agent_evaluation_runs')},
                             {'katılanın yöntemi': 1, 'yeni sahibinin yöntemi': 2})
            self.assertEqual({r[0] for r in db.execute('SELECT skill FROM agent_skill_bindings WHERE agent=?', (new,))}, {'ozel-mektup', 'ozel-mektup-2'})
            stored = [json.loads(r[0]) for r in db.execute("SELECT satir FROM ajan_tasinan WHERE tablo='learning_levels'")]
            self.assertEqual([r['agent'] for r in stored], [old])
            self.assertEqual({r['ders'] for r in defterler._satirlar(db, "kimin='ajan' AND agent=?", new)}, {'emoji kullanma', 'daha kısa yaz'})

    def test_katilan_dersler_isteme_sigar(self):
        with atolye.database() as db:
            work = studio.project(db, {'title': 'Fuar', 'kind': 'Diğer', 'rooms': ['mail']})
            konular = ('emoji', 'ünlem', 'unvan', 'tablo', 'dipnot', 'parantez', 'alıntı', 'slogan', 'başlık', 'özet', 'imza', 'tarih',
                       'adres', 'selam', 'övgü', 'argo', 'link', 'sayı', 'renk', 'çerçeve')
            for n, word in enumerate(konular):
                defterler._yaz(db, 'ajan', 'mail', 'İş Birliği Sorumlusu', '', 'genel', work, f'{word} kullanma', str(n))
            self.assertEqual(len(defterler.okut(db, work, 'mail', 'İş Birliği Sorumlusu')['defterin']), len(konular))

    def test_isin_ehli_yeni_sahibidir(self):
        for room, said, agent in (('mail', 'fuar için sponsorluk teklifi hazırla', 'İş Birliği Sorumlusu'),
                                  ('mail', 'gazeteye basın duyurusu yaz', 'İş Birliği Sorumlusu'),
                                  ('Redaktör', 'yayınevi için dosya ve ISBN başvurusu hazırla', 'Mizanpajcı'),
                                  ('marketing', 'uygulama mağazası için açıklama yaz', 'Reklam ve Bütçe Uzmanı'),
                                  ('social', 'yarınki paylaşım metni', 'Sosyal Medya Koordinatörü'),
                                  ('Tasarı', 'haftalık gündem ve trend özeti', 'Araştırmacı')):
            self.assertEqual(company_ops.pick_room_agent(room, said), agent, said)
        names = [a for agents in studio.ROOMS.values() for a in agents]
        self.assertEqual(len(names), 30)
        self.assertEqual(collections.Counter(names).most_common(1)[0][1], 1)
        for old, (_, room, new) in studio.BIRLESEN.items():
            self.assertNotIn(old, names)
            self.assertIn(new, studio.ROOMS[room])
        used = {a for signals in room_agents.SIGNALS.values() for a, _ in signals} | {a for s in company_ops.ROOM_AGENT_SIGNALS.values() for a, _ in s}
        self.assertLessEqual(used, set(names))


if __name__ == '__main__':
    unittest.main()
