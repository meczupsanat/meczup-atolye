"""Kitap metni kuralları (3 Aralık 2026 kullanıcı kararı).

"Mühürlü" yalnız kitabın son halinin belge adıydı. Kurallar ayrıldı:
1. Asıl nüsha değişmez (sealed_book_edit sahibe gider).
2. Yapay zekâ tam metni görür; kitap metni taşıyan eserde metin yalnız ücretli
   anahtarla ya da yerel/ücretli sağlayıcıyla gider, ücretsiz katmana gitmez.
3. Kitap yayınlanana kadar kamuya açık metinde dize sınırı: kitap, Ses ve Yankı
   eserleri ve eski ad sezgisinin yakaladığı eserler.
4. Kitapla ilgili eser kendiliğinden S2 "her zaman onay" ya da R3 değildir.
Elle yapılmış ayar korunur; eski kalkandan açılan eserler bir kez bildirilir ve
tek dokunuşla geri alınır.
"""
import unittest
from unittest.mock import patch

import atolye
import atelier_hierarchy
import autonomy_policy
import kitap_metni
import orchestra_lifecycle
import project_center
import trust_system
import workspace_tools as studio
import test_workflow_operations as fixtures
from test_gel025_persistent_and_multiaccount import _reset_atolye_globals

BOOK_LINES = [
    'Gecenin en ince yerinden geçerken bir ses duydum, adı yoktu, yalnızca eski bir kapının gıcırtısına benziyordu ve beni çağırıyordu',
    'Eşikte durdum, ne içeri girebildim ne de geri dönebildim; zaman ayaklarımın altında bir halı gibi kayıp gidiyordu sessizce',
    'Lambanın amberi duvara düştüğünde anladım ki bekleyen ben değildim, beni bekleyen bir yarım cümleydi ve hiç bitmeyecekti',
]


class KitapMetniKurallariTests(unittest.TestCase):
    def setUp(self):
        _reset_atolye_globals()
        self.fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(_reset_atolye_globals)
        self.addCleanup(self.fx.doCleanups)
        mk = lambda title, kind: self.fx.api('/api/eser', {'title': title, 'kind': kind, 'rooms': ['Redaktör', 'social']})['id']
        self.book = mk('Meczup — Bir Asıldan Arta Kalan', 'Kitap')
        self.esik = mk('Eşik', 'Video')
        self.siir_notlari = mk('Şiir notları', 'Diğer')
        self.finans = mk('Haftalık piyasa özeti', 'Araştırma')
        with atolye.database() as db:
            project_center.profile(db, {'work': self.esik, 'series': 'Ses ve Yankı'})
            db.execute('''INSERT INTO document_versions(work,version,title,body,source,author,state,review,files,created)
                          VALUES (?,?,?,?,?,?,?,?,?,?)''',
                       (self.book, 1, 'Son hal', '\n'.join(BOOK_LINES), '{}', 'Meczup', 'Düzenleme', '', '[]', studio.stamp()))

    def perm(self, work):
        with atolye.database() as db:
            return autonomy_policy.work_permission(db, work)

    # --- 1-3: otomatik ayrım ---------------------------------------------

    def test_scopes_are_separated_automatically(self):
        book, esik, notlar, finans = (self.perm(w) for w in (self.book, self.esik, self.siir_notlari, self.finans))
        self.assertEqual((book['scope'], book['is_book']), ('book', True))
        self.assertEqual(esik['scope'], 'series')
        self.assertEqual(notlar['scope'], 'none')         # A9: adında "şiir" geçmesi koruma değildir
        self.assertEqual(finans['scope'], 'none')
        for p in (book, esik):
            self.assertTrue(p['allow_full_text_ai'])      # yapay zekâ tam metni görür
            self.assertTrue(p['sealed_book_shield'])      # kamuya açık dize sınırı sürer
            self.assertTrue(p['paid_channel_only'])       # ücretsiz katmana gitmez
            self.assertEqual(p['source'], 'auto')
        for p in (notlar, finans):
            self.assertFalse(p['sealed_book_shield'])
            self.assertFalse(p['paid_channel_only'])

    def belge(self, work, body, version=1):
        with atolye.database() as db:
            db.execute('''INSERT INTO document_versions(work,version,title,body,source,author,state,review,files,created)
                          VALUES (?,?,?,?,?,?,?,?,?,?)''',
                       (work, version, 'Metin', body, '{}', 'Meczup', 'Düzenleme', '', '[]', studio.stamp()))

    def test_owner_text_in_a_poem_named_work_is_asked_and_book_text_is_always_protected(self):
        # A9: adı kitaba benzeyen eserde sahibin metni var, kitaptan mı bilinmiyor → korunur ve sorulur.
        self.belge(self.siir_notlari, 'Pencerede unutulmuş bir çay bardağı duruyor\nİçinde dünden kalan iki parmak akşam')
        self.assertEqual(self.perm(self.siir_notlari)['scope'], 'name')
        self.assertTrue(self.perm(self.siir_notlari)['paid_channel_only'])
        with atolye.database() as db:
            self.assertEqual(kitap_metni.bekleme_nedeni(db, self.siir_notlari), kitap_metni.YOK_CEVAP)
            need = db.execute("SELECT id FROM run_needs WHERE kind='book_text'").fetchone()[0]
        kitap_metni.reply(atolye.database, need, 'hayır')
        self.assertEqual(self.perm(self.siir_notlari)['scope'], 'none')
        # Kitabın dizesi girince "hayır" cevabı onu açmaz.
        self.belge(self.siir_notlari, BOOK_LINES[1], version=2)
        self.assertEqual(self.perm(self.siir_notlari)['scope'], 'text')
        self.belge(self.finans, 'Not:\n' + BOOK_LINES[0].upper())  # adı ne olursa olsun
        self.assertTrue(self.perm(self.finans)['paid_channel_only'])

    def test_creative_dna_is_book_only_for_the_book(self):
        with atolye.database() as db:
            self.assertEqual(atelier_hierarchy.get_work_dna(db, self.book)['dna_id'], 'muhurlu_kitap')
            # 15 Aralık 2026 (sahip): seri anayasası yalnız açık seri bağıyla; bağsız eser 'genel'.
            self.assertEqual(atelier_hierarchy.get_work_dna(db, self.siir_notlari)['dna_id'], 'genel')
            self.assertEqual(atelier_hierarchy.get_work_dna(db, self.esik)['dna_id'], 'ses_ve_yanki')
            self.assertNotIn('Mühürlü', atelier_hierarchy.get_work_dna(db, self.book)['label'])

    def test_manual_setting_is_never_overridden(self):
        self.fx.api('/api/otonomi-kurallari', {'action': 'work_permission', 'work': self.esik,
                                               'allow_full_text_ai': False, 'sealed_book_shield': True})
        p = self.perm(self.esik)
        self.assertEqual(p['source'], 'manual')
        self.assertFalse(p['allow_full_text_ai'])
        self.assertTrue(p['paid_channel_only'])
        back = self.fx.api('/api/otonomi-kurallari', {'action': 'text_policy_auto', 'work': self.esik})
        self.assertEqual(back['work_permission']['source'], 'auto')
        self.assertTrue(back['work_permission']['allow_full_text_ai'])

    # --- bildirim + geri alma -------------------------------------------

    def test_upgrade_notice_is_shown_once_and_revert_is_one_tap(self):
        with atolye.database() as db:
            # Yükseltme anı: tek seferlik işaret yokken eski kalkanın kapattığı eserler işaretlenir.
            db.execute("DELETE FROM work_text_policy")
            autonomy_policy.initialize(db)
            first = autonomy_policy.announce_text_policy(db)
            second = autonomy_policy.announce_text_policy(db)
        titles = {o['title'] for o in first}
        self.assertEqual(titles, {'Meczup — Bir Asıldan Arta Kalan', 'Şiir notları'})  # Eşik eskiden açıktı
        self.assertEqual(second, [])
        self.assertTrue(self.perm(self.book)['auto_opened'])
        reverted = self.fx.api('/api/otonomi-kurallari', {'action': 'text_policy_revert', 'work': self.book})
        self.assertFalse(reverted['work_permission']['allow_full_text_ai'])
        self.assertEqual(reverted['work_permission']['source'], 'manual')
        # Hafıza paneli/şeridi bildirimi taşır; tekrar açılışta yeniden göstermez.
        overview = self.fx.api('/api/hafiza-katmanlari')
        self.assertEqual(overview['automatic']['text_opened'], [])

    def test_fresh_install_has_nothing_to_announce(self):
        with atolye.database() as db:
            self.assertEqual(autonomy_policy.announce_text_policy(db), [])

    # --- 2: ücretli kanal ------------------------------------------------

    def test_book_text_never_goes_to_the_free_key(self):
        with patch.object(atolye, 'API_KEY', 'free-key'), patch.object(atolye, 'API_KEY_PAID', ''):
            with self.assertRaises(RuntimeError) as ctx:
                atolye.gemini_key_for('gemini-3.8-flash', self.esik)
            self.assertIn('ücretsiz katmana gitmez', str(ctx.exception))
            self.assertEqual(atolye.gemini_key_for('gemini-3.8-flash', self.finans), 'free-key')
            self.assertEqual(atolye.gemini_key_for('gemini-3.1-pro-preview', ''), 'free-key')
        with patch.object(atolye, 'API_KEY', 'free-key'), patch.object(atolye, 'API_KEY_PAID', 'paid-key'):
            self.assertEqual(atolye.gemini_key_for('gemini-3.8-flash', self.book), 'paid-key')
            self.assertEqual(atolye.gemini_key_for('gemini-3.1-pro-preview', ''), 'paid-key')
            self.assertEqual(atolye.gemini_key_for('gemini-3.5-flash-lite', self.finans), 'free-key')

    def test_paid_key_slot_is_stored_and_reported(self):
        res = self.fx.api('/api/gemini-oturum', {'slot': 'paid', 'key': 'AIza-paid-test', 'remember': False})
        self.assertTrue(res['paid_enabled'])
        self.assertTrue(autonomy_policy.paid_gemini_ready())
        self.assertTrue(self.fx.api('/api/eserler')['gemini_paid'])
        self.fx.api('/api/gemini-oturum', {'slot': 'paid', 'key': '', 'remember': False})
        self.assertFalse(autonomy_policy.paid_gemini_ready())

    def test_gateway_channels(self):
        self.assertTrue(autonomy_policy.gateway_allows_book_text({'provider': 'local_openai'}))
        self.assertTrue(autonomy_policy.gateway_allows_book_text({'provider': 'anthropic', 'input_rate': 30, 'output_rate': 150}))
        self.assertFalse(autonomy_policy.gateway_allows_book_text({'provider': 'openrouter', 'input_rate': 0, 'output_rate': 0}))

    def test_specialist_prompt_reads_saved_text_versions(self):
        # Önceden hiç oluşturulmayan work_documents okunuyordu; kayıtlı sürüm ajana ulaşmıyordu.
        with atolye.database() as db:
            excerpts = atelier_hierarchy.extract_pool_source_excerpts(db, atolye.asset_root(), self.book)
            stage = {'room': 'Redaktör', 'agent': 'Editör', 'title': 'Biçim', 'focus': 'Dize kontrolü'}
            prompt = atelier_hierarchy._specialist_prompt(db, self.book, stage, 'Dizeleri incele', 0, 1,
                                                          root=atolye.asset_root())
        self.assertTrue(any(BOOK_LINES[0] in e['icerik'] for e in excerpts))
        self.assertIn('kitap_yayin_korumasi', prompt)

    # --- 3: yayın koruması (dize sınırı + kitapla satır eşleşmesi) -------

    def test_leak_check_matches_book_lines_in_series_work(self):
        self.fx.api('/api/otonomi-kurallari', {'action': 'work_permission', 'work': self.esik,
                                               'allow_full_text_ai': True, 'sealed_book_shield': True,
                                               'max_public_excerpt_lines': 2})
        # Uzun satırlar dize sayımına girmez; yakalayan yalnız kitapla satır eşleşmesidir.
        res = self.fx.api('/api/otonomi-kurallari', {'action': 'check_leak', 'work': self.esik,
                                                     'text': '\n'.join(BOOK_LINES)})
        self.assertTrue(res['blocked'])
        self.assertIn('Kitabın metninden 3 dize', res['reason'])
        ok = self.fx.api('/api/otonomi-kurallari', {'action': 'check_leak', 'work': self.esik,
                                                    'text': BOOK_LINES[0]})
        self.assertFalse(ok['blocked'])
        # A11: aynı dizeler başka eserden çıkınca da sayılır (o eserin sınırı 8; burada 3 dize var).
        with atolye.database() as db:
            self.assertEqual(kitap_metni.dize_sayisi(db, '\n'.join(BOOK_LINES)), 3)
        self.belge(self.book, '\n'.join(BOOK_LINES + [f'{n}. kapının önünde bekleyen bir gölge daha vardı' for n in
                                                      ('birinci', 'ikinci', 'üçüncü', 'dördüncü', 'beşinci', 'altıncı')]), 2)
        with atolye.database() as db:
            text = db.execute('SELECT body FROM document_versions WHERE work=? AND version=2', (self.book,)).fetchone()[0]
        free = self.fx.api('/api/otonomi-kurallari', {'action': 'check_leak', 'work': self.finans, 'text': text})
        self.assertTrue(free['blocked'])
        free = self.fx.api('/api/otonomi-kurallari', {'action': 'check_leak', 'work': self.finans, 'text':
                                                      '\n'.join(f'Bu {n} satır kitapta olmayan düz bir cümledir' for n in range(20))})
        self.assertFalse(free['blocked'])

    # --- 4: ayrı onay sınıfı / R3 yok ------------------------------------

    def test_book_related_work_is_not_auto_owner_or_r3(self):
        with atolye.database() as db:
            reasons = trust_system.always_reasons(db, text='Gece lambası altında yeni bir sahne.', work=self.esik)
            risk = orchestra_lifecycle.assess_risk(db, 'Gece sahnesi için ışık planı hazırla', work=self.book)
            edit = autonomy_policy.classify_action(db, 'sealed_book_edit', work=self.book)
        self.assertEqual(risk['risk'], 'R2')
        self.assertEqual(edit['decision'], 'owner_required')  # asıl nüsha değişmez
        self.assertNotIn('muhurlu_kitap', {r['key'] for r in reasons})


if __name__ == '__main__':
    unittest.main()
