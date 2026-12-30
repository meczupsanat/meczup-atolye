"""L23 (GEL-027 C-Ek): klasörlerdeki içerik kalıcı dizinde; oda işe başlarken önce kasaya bakar (ağ isteğin dışında)."""
import json
import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

import acik_veri
import atelier_hierarchy
import atolye
import autonomy_policy
import bilgi_kasasi as kasa
import character_engine
import memory_unify
import personal_runtime
import project_center
import studio_automation
import test_workflow_operations as fixtures
import workspace_tools as studio
from pdf_ornek import pdf_bytes
from test_gel025_persistent_and_multiaccount import _reset_atolye_globals

MODEL = 'gemini-3.8-flash'
RSS = b'''<?xml version="1.0"?><rss><channel><item><title>Zeytinya\xc4\x9f\xc4\xb1 ihracat\xc4\xb1nda yeni kota - Ajans</title>
<link>https://haber.example/kota</link><description>Kota ocakta de\xc4\x9fi\xc5\x9fiyor.</description></item></channel></rss>'''


class KasaFixture(unittest.TestCase):
    def setUp(self):
        _reset_atolye_globals()
        self.fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(_reset_atolye_globals)
        self.addCleanup(self.fx.doCleanups)
        self.addCleanup(kasa.AG.clear)
        kasa.AG.clear()
        offline = patch.object(acik_veri, 'getir', side_effect=OSError('testte ağ yok'))
        offline.start()
        self.addCleanup(offline.stop)
        self.root = atolye.asset_root()
        self.work = self.new_work('Zeytinyağı işi', 'Araştırma')

    def new_work(self, title, kind='Diğer', rooms=('Tasarı', 'Redaktör', 'analysis')):
        identity = studio.identifier()
        with atolye.database() as db:
            db.execute('INSERT INTO works VALUES(?,?,?,?,?)', (identity, title, kind, json.dumps(rooms), studio.stamp()))
        return identity

    def upload(self, work, name, text, room='', kind='Kaynaklar'):
        identity = studio.identifier()
        self.root.mkdir(parents=True, exist_ok=True)
        data = text if isinstance(text, bytes) else text.encode()
        (self.root / identity).write_bytes(data)
        with atolye.database() as db:
            db.execute('INSERT INTO assets VALUES(?,?,?,?,?,?)', (identity, work, name, len(data), None, studio.stamp()))
            if room:
                db.execute('INSERT INTO room_files VALUES(?,?,?,?)', (identity, room, '', kind))
        return identity

    def index(self, **kw):
        return kasa.dizinle(atolye.database, self.root, limit=50, **kw)

    def search(self, query, **kw):
        with atolye.database() as db:
            return kasa.ara(db, query, **kw)


class IndexTests(KasaFixture):
    def test_file_content_stays_in_a_permanent_index_and_turkish_suffixes_match(self):
        self.upload(self.work, 'notlar.md', 'Ayvalık hattında zeytinyağının ihracat maliyeti litre başına hesaplandı.')
        self.assertGreaterEqual(self.index(), 1)
        hits = self.search('zeytinyağı ihracatı', work=self.work, room='Tasarı')
        self.assertEqual([h['ad'] for h in hits], ['notlar.md'])
        with atolye.database() as db:  # geçici tablo değil: başka bağlantı da aynı dizini görür
            self.assertTrue(db.execute("SELECT 1 FROM main.sqlite_master WHERE name='kasa_fts'").fetchone())
        with patch.object(kasa, '_read', side_effect=AssertionError('değişmeyen dosya yeniden okunmaz')):
            self.assertEqual(self.index(), 0)

    def test_deleted_file_leaves_the_index_and_is_never_returned(self):
        asset = self.upload(self.work, 'eski.txt', 'Zeytinyağı ihracat listesi burada.')
        self.index()
        with atolye.database() as db:
            db.execute('DELETE FROM assets WHERE id=?', (asset,))
        self.assertEqual(self.search('zeytinyağı ihracat', work=self.work), [])  # temizlikten önce de gelmez
        with atolye.database() as db:
            kasa.temizle(db)
            self.assertEqual(db.execute('SELECT COUNT(*) FROM kasa_parca WHERE ref=?', ('dosya:' + asset,)).fetchone()[0], 0)
        self.assertEqual(self.search('zeytinyağı ihracat', work=self.work), [])

    def test_agent_drafts_and_internal_files_do_not_enter(self):
        self.upload(self.work, 'oda-denetimi-1.txt', 'Zeytinyağı ihracat denetimi.')
        with atolye.database() as db:
            project_center.save_file(db, self.root, self.work, 'taslak.md', 'Zeytinyağı ihracat taslağı.'.encode(),
                                     'Tasarı', 'Araştırmacı')
        self.index()
        self.assertEqual(self.search('zeytinyağı ihracat', work=self.work), [])

    def test_scope_room_folder_yes_other_works_no_protected_never(self):
        other = self.new_work('Başka iş')
        book = self.new_work('Asıldan Arta Kalan', 'Kitap')
        self.upload(other, 'oda.txt', 'Zeytinyağı ihracat rehberi, oda klasöründe.', room='Tasarı')
        self.upload(other, 'havuz.txt', 'Zeytinyağı ihracat notu, yalnız o eserin havuzunda.')
        self.upload(book, 'siir.txt', 'Zeytinyağı ihracat sözü kitapta.', room='Tasarı')
        self.index()
        with atolye.database() as db:
            self.assertTrue(autonomy_policy.text_protected(db, book))
        self.assertEqual([h['ad'] for h in self.search('zeytinyağı ihracat', work=self.work, room='Tasarı')], ['oda.txt'])
        self.assertEqual(self.search('zeytinyağı ihracat', work=self.work, room='Redaktör'), [])
        # Aynı seri (ya da iş sınıfı): eserler birbirinin içeriğini görür.
        with atolye.database() as db:
            memory_unify._write_series(db, self.work, 'Zeytin')
            memory_unify._write_series(db, other, 'Zeytin')
        self.assertEqual({h['ad'] for h in self.search('zeytinyağı ihracat', work=self.work, room='Redaktör')},
                         {'oda.txt', 'havuz.txt'})

    def test_approved_result_enters_and_leaves_when_approval_is_undone(self):
        now = studio.stamp()
        with atolye.database() as db:
            import chain_keeper
            chain_keeper.initialize(db)
            db.execute('INSERT INTO hierarchy_chains VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)',
                       ('r1', self.work, 'g1', 'meczup', 'Meczup', 'Meczup', '', 'approved', 1, '', '', now, now))
            db.execute("INSERT INTO chain_results(run,round,text,files,created,content) VALUES('r1',1,'x','[]',?,?)",
                       (now, 'Zeytinyağı ihracat özeti.'))
        self.index()
        self.assertEqual([h['tur'] for h in self.search('zeytinyağı ihracat', work=self.work)], ['sonuc'])
        with atolye.database() as db:
            db.execute("UPDATE hierarchy_chains SET state='cancelled' WHERE run='r1'")
            self.assertEqual(kasa.temizle(db), 1)
        self.assertEqual(self.search('zeytinyağı ihracat', work=self.work), [])

    def test_pdf_hit_names_the_page_and_a_broken_pdf_is_tried_once(self):
        self.upload(self.work, 'rapor.pdf', pdf_bytes(['zeytin ihracat raporu', 'navlun payi']))
        self.upload(self.work, 'bozuk.pdf', b'%PDF-1.4 bozuk')
        self.index()
        hit = self.search('zeytin ihracat', work=self.work)[0]
        self.assertEqual((hit['ad'], hit['yer']), ('rapor.pdf', 's. 1'))
        self.assertEqual(self.index(), 0)

    def test_works_without_fts5(self):
        with atolye.database() as db:
            db.execute('DROP TABLE kasa_fts')
        self.upload(self.work, 'notlar.md', 'Zeytinyağı ihracat maliyeti.')
        self.index()
        self.assertEqual(len(self.search('zeytinyağı ihracat', work=self.work)), 1)

    def test_long_text_is_split_without_losing_words(self):
        text = '\n\n'.join(f'Bölüm {i}. ' + 'kelime ' * 90 for i in range(12))
        parts = kasa.parcala([('', text)])
        self.assertTrue(all(len(p) <= kasa.CHUNK for _, p in parts))
        self.assertEqual(' '.join(' '.join(p for _, p in parts).split()), ' '.join(text.split()))


class SourceAndShelfLifeTests(KasaFixture):
    def test_unsourced_result_is_marked_and_a_sourced_one_is_not(self):
        with atolye.database() as db:
            kasa.yaz(db, 'sonuc:a', 'sonuc', [('', 'Zeytinyağı ihracat payı yüzde on.')], work=self.work, ad='A')
            kasa.yaz(db, 'sonuc:b', 'sonuc', [('', 'Zeytinyağı ihracat payı yüzde on (https://kaynak.example/rapor).')],
                     work=self.work, ad='B')
        self.upload(self.work, 'benim.txt', 'Zeytinyağı ihracat payı benim hesabım.')
        self.index()
        states = {h['ad']: h['durum'] for h in self.search('zeytinyağı ihracat payı', work=self.work)}
        self.assertEqual(states, {'A': 'doğrulanmalı', 'B': 'kaynaklı', 'benim.txt': 'kaynaklı'})

    def test_timed_information_has_an_expiry_day(self):
        now = datetime(2026, 12, 22, tzinfo=timezone.utc)
        day = now.isoformat()
        self.assertEqual(kasa.son_gecerlilik('haber', 'x', day), '2027-01-05')
        self.assertEqual(kasa.son_gecerlilik('belge', 'Navlun tarifesi 40 dolar.', day), '2027-03-22')
        self.assertEqual(kasa.son_gecerlilik('belge', 'Zeytin ağacı üzerine notlar.', day), '')
        self.assertEqual(kasa.son_gecerlilik('metin', 'Bu yıl 3 kez güncel kaldı.', day), '')  # eserin metni eskimez
        with atolye.database() as db:
            kasa.yaz(db, kasa.CANLI + '1', 'haber', [('', 'Zeytinyağı ihracat kotası haberi')], ad='Haber', created=day)
            kasa.yaz(db, 'sonuc:1', 'sonuc', [('', 'Zeytinyağı ihracat tarifesi 40 dolar (https://kaynak.example)')],
                     work=self.work, ad='Tarife', created=day)
        found = {h['ad']: h['durum'] for h in self.search('zeytinyağı ihracat', work=self.work, now=now)}
        self.assertEqual(found, {'Haber': 'kaynaklı', 'Tarife': 'kaynaklı'})
        later = {h['ad']: h['durum'] for h in self.search('zeytinyağı ihracat', work=self.work, now=now + timedelta(days=120))}
        self.assertEqual(later, {'Tarife': 'yeniden doğrulanmalı'})  # Meczup'un seçmediği eski haber hiç gelmez

    def test_claim_lines_leave_the_body(self):
        body, claims = kasa.iddia_ayir('Metin.\n\n- **DOĞRULA →** Pay yüzde on.\nDOĞRULA → Pay yüzde on.\nDoğrula: liste maddesi')
        self.assertEqual((body, claims), ('Metin.\n\nDoğrula: liste maddesi', ['Pay yüzde on.']))
        self.assertEqual(kasa.iddia_ayir('  Aynen kalır.\n'), ('  Aynen kalır.\n', []))


class BeforeWorkTests(KasaFixture):
    GOAL = 'zeytinyağı ihracat maliyetini araştır'

    def setUp(self):
        super().setUp()
        self.prompts = []

    def launch(self):
        return atelier_hierarchy.launch_chain(
            atolye.database, self.root, {'goal': self.GOAL, 'route': 'room', 'room': 'Tasarı', 'work': self.work},
            api_key='test-key', default_gemini_model=MODEL)

    def model(self, model, prompt, work, subject, cap, maximum):
        self.prompts.append(prompt)
        self.assertLessEqual(len(prompt.encode()), 10 ** 6)
        return ('KARAR: GEÇTİ\n- Uyumlu.' if 'son teslimini' in prompt[:400] else
                'Zeytinyağı ihracat maliyeti notlar.md dosyasındaki hesaba göre üç kalemden oluşuyor: üretim, şişe, navlun.')

    def drive(self):
        for _ in range(20):
            step = personal_runtime.cycle(atolye.database, self.root, worker='l23', model_call=self.model)
            if step.get('kind') in ('idle', 'awaiting_owner_approval', 'blocked'):
                return step

    def test_launch_request_never_touches_the_network(self):
        kasa.AG.set()
        with patch.object(studio_automation, 'fetch_feed', side_effect=AssertionError('istek içinde ağ yok')):
            self.launch()

    def test_room_sees_the_file_and_the_news_when_it_starts(self):
        self.launch()
        self.upload(self.work, 'notlar.md', 'Zeytinyağı ihracat maliyeti: navlun kalemi en büyük pay.')
        kasa.AG.set()
        calls = []
        with patch.object(studio_automation, 'fetch_feed', side_effect=lambda url: calls.append(url) or RSS):
            self.assertEqual(self.drive()['kind'], 'awaiting_owner_approval')
        first = self.prompts[0]
        self.assertIn('navlun kalemi en büyük pay', first)
        self.assertIn('anlik_guncel_web_arastirmasi', first)
        self.assertIn('https://haber.example/kota', first)
        self.assertEqual(len(calls), 1)
        with atolye.database() as db:
            logs = [r for r in character_engine.list_radar_log(db, limit=10) if r['source_kind'] == 'task_live_research']
            used = {r['ref'].split(':')[0]: r['kullanildi'] for r in db.execute('SELECT ref,kullanildi FROM kasa_kullanim')}
            args = [json.loads(r['args']) for r in db.execute('SELECT args FROM personal_tool_operations ORDER BY ordinal')]
        self.assertEqual(len(logs), 1)
        self.assertEqual(used, {'dosya': 1})  # teslim dosyayı adıyla andı
        self.assertTrue(all(a['_kasa_metni'] in p for a, p in zip([a for a in args if '_agent_step' in a], self.prompts)))
        # Aynı konuda haber altı saat içinde yeniden aranmaz; bulunan haber kasadan gelir.
        with patch.object(studio_automation, 'fetch_feed', side_effect=AssertionError('yeniden arama yok')):
            self.launch()
            self.drive()
        self.assertIn('https://haber.example/kota', self.prompts[-2])

    def test_unsourced_claim_is_shown_under_the_result_but_never_published(self):
        self.launch()
        answer = ('Zeytinyağı ihracat maliyeti üç kalemden oluşuyor: üretim, şişe ve navlun; en büyüğü navlun.\n'
                  'DOĞRULA → Navlun payı yüzde kırktır.')
        self.model = lambda model, prompt, *a: 'KARAR: GEÇTİ\n- Uyumlu.' if 'son teslimini' in prompt[:400] else (
            self.prompts.append(prompt) or answer)
        self.assertEqual(self.drive()['kind'], 'awaiting_owner_approval')
        self.assertIn('DOĞRULA →', self.prompts[0])  # kural istemde
        with atolye.database() as db:
            row = db.execute('SELECT text,content FROM chain_results').fetchone()
        self.assertIn('Doğrulanmalı (kaynağını bulamadım):\n• Navlun payı yüzde kırktır.', row['text'])
        self.assertNotIn('DOĞRULA', row['text'])
        self.assertNotIn('yüzde kırk', row['content'])

    def test_without_running_workers_no_network_and_errors_do_not_stop_the_job(self):
        with patch.object(studio_automation, 'fetch_feed', side_effect=AssertionError('ağ kapalı')):
            self.launch()
            self.assertEqual(self.drive()['kind'], 'awaiting_owner_approval')
        self.assertNotIn('kasa_kurali', self.prompts[0])
        self.launch()
        with patch.object(kasa, 'dizinle', side_effect=OSError('disk')):
            self.assertEqual(self.drive()['kind'], 'awaiting_owner_approval')

    def test_material_fits_the_reserved_budget(self):
        for i in range(12):
            self.upload(self.work, f'belge{i}.md', f'Zeytinyağı ihracat maliyeti {i}. ' + 'çğışöü ' * 400)
        self.launch()
        with atolye.database() as db:
            run = dict(db.execute('SELECT * FROM personal_runs').fetchone())
            args = json.loads(db.execute('SELECT args FROM personal_tool_operations ORDER BY ordinal').fetchone()[0])
        for _ in range(3):
            self.index()
        text = kasa.ise_basla(atolye.database, self.root, run, 0, args, '')
        self.assertIn('kasa_kurali', text)
        self.assertLessEqual(len(text.encode()), kasa.RESERVE_BYTES)


if __name__ == '__main__':
    unittest.main()
