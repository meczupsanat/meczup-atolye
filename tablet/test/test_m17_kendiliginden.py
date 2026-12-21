"""M17-c (sahip, 8 Aralık 2026): M17 listesinde "Kendiliğinden" işaretli öğeler elle düğme olarak kalmaz.

Her öğe için önce otomatiğin gerçekten var olduğu doğrulanır; sonra elle düğme kalkar. Bu dosya parça parça
büyür (M17-c1, c2 …); kalkan düğme geri gelmez.

* c1 · "Devir özetini şimdi yenile": özet zincir olaylarıyla zaten yenileniyordu; bölüm açılınca güncel özet
  yerel kayıtlardan (0 token) kendiliğinden gelir, yalnız "kopyala" kalır.
* c1 · "Coinbase fiyatını getir": fiyat sanal portföy bölümü açılınca ve parite değişince kendisi gelir.
* c2 · önizleme ve maliyet düğmeleri (10): önizlemeler yerel ve maliyetsiz (dışarıya çağrı, harcama yok —
  sunucuda yalnız veritabanı okur); seçim değişince `kendiligindenOnizle` kendisi yazar, kapalı bölümde açılınca
  çalışır. Ücretli ya da geri alınamaz adım önizlemenin altındaki tek onay düğmesinde kalır. 2.5D HTML önizleme
  tarz onayında sunucuda kendisi üretilir, sahne değişip düştüyse ekran açılınca yenilenir.
* c3 · "Dil paketini sabitle": son dil çıktısı da onaylanınca paket kendiliğinden sabitlenir (yerel, maliyetsiz).
* c3 · "Aynı videoyu kontrol et" ve "Kalan ölçüm dönemlerini sürdür": takılan (blocked) gizli video/dil işlemi
  işçi döngüsünde bir kez kendiliğinden kurtarılır (yeni POST yok), yedekten dönüşte duraklayan ölçüm (yalnız
  okuma) kendiliğinden sürer. Kasıtlı duruş (sahibin "durdur"u, yedekten dönüşteki dış yazma duraklatması) ve
  ikinci takılma kararı çiğnenmesin diye "Elle seçenekler" satırında kalır.
* c4 · kurtarma düğmeleri (M26 ilkesi): "Yerel müzik kaydını kurtar", "Yerel sonucu kurtar", "Bu kayıtlı sonucu
  yerelden kurtar" ve "Yerel kaydı ve işlem bağlantısını tamamla": diske inmiş müzik, döküm ve elle üretim sonucu
  raporlama işçisinde kendiliğinden kaydedilir (yeni çağrı yok, her kayıt süreç başına bir kez). Sonucu bir işe
  bağlamak sahibin seçimiyse "Elle seçenekler · sonucu bir işe bağla" altında kalır.
* c5 · dosya/kaynak: yüklenen dosya türüne ve eserin odalarına göre oda klasörüne kendisi yerleşir
  (`room_files.auto_place`; değiştirmek "Elle seçenekler · klasörü değiştir"); Fed duyurularını Meczup gündem
  döngüsünde kendisi okur (ders + Esin Atlası), "Kaynak notu oluştur" orada kalktı, sahibin kendi akademik
  aramasında form yerine tek dokunuş; kampanya işinin fırsat kaynağı teslimde kendisi bağlanır
  (`delivery_review.auto_claims`); ses aralığı seçilmezse ses bütünüyle kullanılır (bölüm seçmek Elle'de);
  üretimde sahne planı film tahtasında sesten kendisi çıkar (KURGU-01 denemesi Elle'de); 6 kare kolaj ve SRT
  süre denetimi kendiliğinden; çok dosyalı paket sahibin dosyalarıyla Elle'de, roller dosya türünden dolar.
* c6 · kayıt/hafıza: hesap–oda eşlemesi seçim değişince kendisi kaydedilir; Pazarlama erişimi iş verilince
  kendisi açılır (`ensureWorkRoom`); hata taslağı bölüm açılınca kendisi yazılır. Kendiliğinden olanların elle
  karşılıkları "Elle seçenekler" altında: seriye bağla (adı seriyi taşıyan eser `memory_unify.auto_link` ile
  kendisi bağlanır), gündeme kendin ekle (K9 gündem), kendi fikrini ekle (S21 kutu kendisi dolar), fırsatı kendin
  ekle (radar fırsatları kendisi işler), belirli bir konu için taslak (gündem taslakları kendisi yazılır).
"""
import unittest
from pathlib import Path

WEB = Path(__file__).resolve().parents[1] / 'sunucu' / 'web'


def source(name):
    return (WEB / name).read_text(encoding='utf-8')


class GoneButtons(unittest.TestCase):
    GONE = {
        'episode-studio.js': ('Devir özetini şimdi yenile',
                              'Bölümün yayın hedeflerini birlikte önizle', 'Parçaları ve toplam çeviri maliyetini gör',
                              'Seçili düzeltmenin yeni maliyetini gör', 'Tanıtım üretimini ve toplam maliyeti gör',
                              'Gerçek tanıtım yayın hedeflerini gör', '2.5D HTML önizleme üret (sıfır kredi)',
                              'Reklam planını önizle (harcama yapmaz)', 'Zamanlı yayını önizle (publishAt)',
                              'Kapak / seri değişikliğini önizle', 'Altyazı onarımını önizle',
                              'Dil paketini sabitle'),
        'calisma.js': ('Esere Pazarlama erişimi ekle', 'Coinbase fiyatını getir', 'Yerel müzik kaydını kurtar', 'Yerel kaydı ve işlem bağlantısını tamamla',
                       "writeMemory(null, '', item.title + '\\n' + item.date, 'Kaynak')", "companyDetails('Klasörü değiştir')"),
        'project-center.js': ('Yerel sonucu kurtar', 'Bu kayıtlı sonucu yerelden kurtar'),
        'cinecode-player.js': ('6 Kare Ön Kontrol Kolajı',),
        'kurgu.js': ('SRT sürelerini denetle ve ilk altyazıyı önizle',),
        'automation-studio.js': ('Oda eşlemesini kaydet',),
        'kayitlar.js': ("studioButton('Hata taslağı'",),
    }

    def test_manual_buttons_do_not_come_back(self):
        for name, labels in self.GONE.items():
            text = source(name)
            for label in labels:
                self.assertNotIn(label, text, f'{name}: {label}')

    def test_handoff_summary_loads_when_opened(self):
        text = source('episode-studio.js')
        self.assertIn("devir.addEventListener('toggle',()=>{if(devir.open)showBrief()", text)
        self.assertIn("api(queryPath('/api/devir-ozeti',{work:work.id}))", text)
        self.assertIn("'Devir özetini kopyala'", text)

    def test_price_comes_by_itself(self):
        # L18: elle fiyat/adet formu kalktı; sanal işlem fiyatı Atölye'nin kayıtlı serisinden kendisi alır.
        self.assertNotIn('/api/piyasa-fiyati', source('calisma.js'))
        self.assertIn('def price_usd(', (WEB.parent / 'sanal_portfoy.py').read_text(encoding='utf-8'))


class PreviewsComeByThemselves(unittest.TestCase):
    """c2: her önizleme yeri kendiliğinden çalışır; onay düğmeleri yerinde kalır."""
    APPROVALS = ('Listelenen yayın kapsamını tek kararla planla', 'Bu parçalı çeviri kapsamını başlat',
                 'Yalnız bu parça düzeltmelerini başlat', 'Bu kapsamla mevcut işlerde tanıtım üret',
                 'Bu tanıtım metni ve dosyalarını tek kararla planla', 'Sınırlı reklam planını mühürle (harcama yapmaz)',
                 'Zamanlı yayını onayla ve uygula', 'Kapak / seri işlemini onayla ve uygula',
                 'Tek dil altyazı onarımını uygula')

    def test_helper_waits_for_closed_section_and_debounces(self):
        text = source('calisma.js')
        self.assertIn('function kendiligindenOnizle(alan, onizle, {bekle = 500, hazir = () => true} = {})', text)
        self.assertIn("alan.closest('details:not([open])')", text)
        self.assertIn("kapali.addEventListener('toggle', yenile, {once: true})", text)

    def test_every_preview_site_uses_helper_and_keeps_its_approval(self):
        text = source('episode-studio.js')
        self.assertGreaterEqual(text.count('kendiligindenOnizle('), 9)
        for label in self.APPROVALS:
            self.assertIn(label, text, label)

    def test_previews_are_local_only(self):
        import ast, re
        root = WEB.parent
        targets = {'episode_release.py': ['preview'], 'episode_translation.py': ['preview', 'revision_preview'],
                   'promotion_production.py': ['preview', 'revision_preview', 'publication_preview'],
                   'youtube_extras.py': ['preview_schedule', 'preview_extras', 'preview_caption_repair']}
        for name, functions in targets.items():
            src = (root / name).read_text(encoding='utf-8')
            for node in ast.walk(ast.parse(src)):
                if isinstance(node, ast.FunctionDef) and node.name in functions:
                    body = ast.get_source_segment(src, node)
                    self.assertFalse(re.search(r'urlopen|requests\.|http\.client|ask_gemini|upload', body), name + ':' + node.name)

    def test_25d_preview_built_on_style_approval(self):
        server = (WEB.parent / 'atolye.py').read_text(encoding='utf-8')
        self.assertIn("board=cinecode_studio.approve_style_frames(db,data)", server)
        self.assertIn("cinecode_studio.build_film_html(db,asset_root(),board['work'],board['id'])", server)
        text = source('episode-studio.js')
        self.assertIn('cinecodeOnizlemeIstendi', text)


class StuckWorkRecoversItself(unittest.TestCase):
    """c3: takılan iş kendisi kurtarılır; kasıtlı duruş Elle seçeneklerde kalır."""

    def test_worker_runs_recovery_and_measurement_resume(self):
        server = (WEB.parent / 'atolye.py').read_text(encoding='utf-8')
        self.assertIn('youtube_recovery.automatic(db,asset_root());youtube_extras.automatic_feedback_resume(db)', server)

    def test_manual_rows_live_under_elle_secenekler(self):
        text = source('episode-studio.js')
        self.assertIn("companyDetails('Elle seçenekler · durdurulan işlemi aynı videoda yeniden kontrol et')", text)
        self.assertIn("companyDetails('Elle seçenekler · durdurduğun ölçümü sürdür')", text)
        release = (WEB.parent / 'episode_release.py').read_text(encoding='utf-8')
        self.assertIn('youtube_recovery.manual_needed(db,', release)

    def test_package_freezes_on_last_review(self):
        package = (WEB.parent / 'episode_package.py').read_text(encoding='utf-8')
        self.assertIn('frozen = freeze_when_ready(db, work, root)', package)


class LocalResultsRecoverThemselves(unittest.TestCase):
    def test_worker_calls_self_recovery(self):
        server = (WEB.parent / 'atolye.py').read_text(encoding='utf-8')
        self.assertIn('kendiliginden_kurtar()  # M17-c4', server)
        self.assertIn('KENDILIGINDEN_DENENDI.add(key)', server)

    def test_binding_choice_stays_under_elle(self):
        self.assertIn("companyDetails('Elle seçenekler · sonucu bir işe bağla')", source('calisma.js'))



class FilesAndSourcesPlaceThemselves(unittest.TestCase):
    """c5: dosya/kaynak öğeleri."""

    def setUp(self):
        import sqlite3, tempfile, sys
        sys.path.insert(0, str(WEB.parent))
        import room_files
        self.room_files = room_files
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name) / 'assets'
        self.root.mkdir()
        self.db = sqlite3.connect(':memory:')
        self.db.row_factory = sqlite3.Row
        self.db.executescript('CREATE TABLE works(id TEXT,title TEXT,kind TEXT,rooms TEXT,created TEXT);'
                              'CREATE TABLE assets(id TEXT,work TEXT,name TEXT,size INT,url TEXT,created TEXT);')
        room_files.initialize(self.db)
        self.db.execute("INSERT INTO works VALUES('w','Eşik','şiir','[\"Redaktör\",\"Kurgu\"]','')")

    def tearDown(self):
        self.db.close()
        self.tmp.cleanup()

    def add(self, identity, name):
        (self.root / identity).write_bytes(b'x')
        self.db.execute("INSERT INTO assets VALUES(?,?,?,1,NULL,'')", (identity, 'w', name))

    def placed(self, identity):
        row = self.db.execute('SELECT room,agent,kind FROM room_files WHERE asset=?', (identity,)).fetchone()
        return tuple(row) if row else None

    def test_upload_lands_in_room_by_type_and_open_rooms(self):
        a, b, c, d = 'a' * 32, 'b' * 32, 'c' * 32, 'd' * 32
        self.add(a, 'şiir.docx'); self.add(b, 'klip.mp4'); self.add(c, 'şarkı.wav'); self.add(d, 'veri.csv')
        for identity, name in ((a, 'şiir.docx'), (b, 'klip.mp4'), (c, 'şarkı.wav'), (d, 'veri.csv')):
            self.room_files.auto_place(self.db, self.root, 'w', identity, name)
        self.assertEqual(self.placed(a), ('Redaktör', '', 'Kaynaklar'))
        self.assertEqual(self.placed(b), ('Kurgu', '', 'Kaynaklar'))
        self.assertEqual(self.placed(c), ('Kurgu', '', 'Kaynaklar'))  # Müzisyen kapalı → sıradaki açık oda
        self.assertIsNone(self.placed(d))  # uygun oda açık değil → havuzda kalır
        self.assertTrue(self.room_files.filename(self.root, a, 'şiir.docx', self.placed(a)).is_file())

    def test_owner_choice_is_not_overwritten_and_agent_takes_auto_placed(self):
        a = 'e' * 32
        self.add(a, 'video.webm')
        self.room_files.auto_place(self.db, self.root, 'w', a, 'video.webm')
        old = self.room_files.filename(self.root, a, 'video.webm', self.placed(a))
        self.room_files.take_over(self.db, self.root, a, ('Kurgu', 'Video Kurgucusu', 'Taslaklar'))
        self.assertEqual(self.placed(a), ('Kurgu', 'Video Kurgucusu', 'Taslaklar'))
        self.assertFalse(old.exists())
        self.assertIsNone(self.room_files.auto_place(self.db, self.root, 'w', a, 'video.webm'))
        self.assertIsNone(self.room_files.take_over(self.db, self.root, a, ('Kurgu', '', 'Kaynaklar')))
        self.assertEqual(self.placed(a), ('Kurgu', 'Video Kurgucusu', 'Taslaklar'))

    def test_upload_and_archive_call_sites(self):
        server = (WEB.parent / 'atolye.py').read_text(encoding='utf-8')
        self.assertIn('room_files.auto_place(db, root, work, asset, name)  # M17-c5', server)
        archive = (WEB.parent / 'kurgu_webm_archive.py').read_text(encoding='utf-8')
        self.assertIn("room_files.take_over(db,root,record['video']['asset'],('Kurgu','Video Kurgucusu','Taslaklar'))", archive)
        self.assertIn("companyDetails('Elle seçenekler · klasörü değiştir')", source('calisma.js'))

    def test_campaign_source_binds_to_delivery(self):
        import delivery_review
        from unittest import mock
        self.db.executescript('CREATE TABLE delivery_claims(id TEXT,job TEXT,version INT,kind TEXT,claim TEXT,'
                              'source_url TEXT,source_date TEXT,checked_date TEXT,excerpt TEXT,created TEXT);')
        snapshot = {'source': {'title': 'Festival çağrısı', 'url': 'https://ornek.org/cagri', 'source_date': '2026-12-01',
                               'checked': '2026-12-02', 'note': 'Son başvuru 20 Aralık.'}}
        with mock.patch('opportunity_campaigns.job_context', return_value={'snapshot': snapshot}):
            self.assertEqual(len(delivery_review.auto_claims(self.db, 'j', 1)), 1)
            self.assertEqual(delivery_review.auto_claims(self.db, 'j', 1), [])  # aynı kaynak ikinci kez bağlanmaz
        claim = dict(self.db.execute('SELECT * FROM delivery_claims').fetchone())
        self.assertEqual((claim['kind'], claim['source_url'], claim['checked_date']), ('Olgu', 'https://ornek.org/cagri', '2026-12-02'))
        self.assertEqual(delivery_review.source_checks([claim])['findings'], [])
        with mock.patch('opportunity_campaigns.job_context', return_value={'snapshot': {'source': {'url': 'https://x.org'}}}):
            self.assertEqual(delivery_review.auto_claims(self.db, 'j', 2), [])  # kontrol tarihi/kesit yoksa bağlanmaz
        ops = (WEB.parent / 'company_ops.py').read_text(encoding='utf-8')
        self.assertIn('delivery_review.auto_claims(db, identity, version)  # M17-c5', ops)
        self.assertIn("companyDetails('Elle seçenekler · başka kaynak ekle')", source('calisma.js'))

    def test_manual_rows_and_automatic_previews(self):
        calisma = source('calisma.js')
        self.assertIn("companyDetails('Elle seçenekler · sesin yalnız bir bölümünü kullan')", calisma)
        self.assertIn("companyDetails('Elle seçenekler · ajan deneme okuması')", calisma)
        self.assertIn("saveSource(item.title + (info ? '\\n' + info : ''), item.url)", calisma)
        self.assertIn("companyDetails('Elle seçenekler · çok dosyalı teslim paketi')", source('project-center.js'))
        self.assertIn('role.value=guessRole(file)', source('project-center.js'))
        self.assertIn('try { drawContactSheet(); }', source('cinecode-player.js'))
        self.assertIn("checkCaptions().catch(", source('kurgu.js'))
        lineage = (WEB.parent / 'delivery_lineage.py').read_text(encoding='utf-8')
        self.assertIn('if not clip or data.get', lineage)  # aralık yoksa koruma yok: ses bütünüyle kullanılır



class RecordsAndMemoryCarryThemselves(unittest.TestCase):
    """c6: kayıt/hafıza öğeleri."""

    def test_automatic_paths_exist_in_code(self):
        server = WEB.parent
        self.assertIn('def auto_link(db):', (server / 'memory_unify.py').read_text(encoding='utf-8'))
        self.assertIn("'room': 'analysis',", (server / 'character_engine.py').read_text(encoding='utf-8'))  # fırsat yakalama
        self.assertIn('scope_brake.capture(', (server / 'company_ops.py').read_text(encoding='utf-8'))  # S21 kutu

    def test_choices_save_and_rooms_open_by_themselves(self):
        auto = source('automation-studio.js')
        self.assertIn("roomSel.addEventListener('change', () => studioAction(roomSel, async () => {", auto)
        calisma = source('calisma.js')
        self.assertIn('async function ensureWorkRoom(work, room) {', calisma)
        self.assertEqual(calisma.count("await ensureWorkRoom(work, 'marketing')"), 2)
        kayit = source('kayitlar.js')
        self.assertIn("companyDetails('GitHub hata taslağı')", kayit)
        self.assertIn("api('/api/hata-kaydi-karar', {action: 'draft', id: item.id})", kayit)

    def test_manual_counterparts_live_under_elle(self):
        for name, label in (('hafiza.js', 'Elle seçenekler · seriye bağla'), ('hafiza.js', 'Elle seçenekler · gündeme kendin ekle'),
                            ('kayitlar.js', 'Elle seçenekler · kendi fikrini ekle'),
                            ('calisma.js', 'Elle seçenekler · fırsatı kendin ekle ya da düzelt'),
                            ('automation-studio.js', 'Elle seçenekler · belirli bir konu için taslak')):
            self.assertIn(label, source(name), name)


if __name__ == '__main__':
    unittest.main()
